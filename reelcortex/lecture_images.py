"""Lire le texte des images d'un lobe (TASK-111) : photos de documents, captures d'écran, PDF numérisés.

Tout se passe sur cet ordinateur : RapidOCR (Apache-2.0) avec les modèles livrés dans son paquet, sur onnxruntime, déjà
là pour la transcription. Aucun fichier n'est envoyé ni téléchargé; les documents du lobe sont seulement lus.

L'indexation reste rapide : elle range d'abord les noms et les textes. Cette lecture vient après, en arrière-plan :
- un document à la fois, page par page pour un PDF, enregistré aussitôt : fermée, elle reprend où elle était;
- les vrais documents d'abord, les archives et fichiers temporaires ensuite;
- un contenu identique (SHA-256) n'est lu qu'une fois, peu importe le nombre de copies;
- la moitié des cœurs au plus, et elle cède la place dès que l'indexeur a du nouveau.

Le texte lu est ajouté à l'index du lobe : la recherche de l'appli et celle des IA branchées le trouvent, dans les
mêmes limites de partage. `lus_images` marque ces documents : un texte lu dans une image peut contenir des erreurs.
"""
from __future__ import annotations

import hashlib
import logging
import os
import threading
import time
from pathlib import Path, PurePosixPath
from typing import Callable

from . import lobes, recherche_ia
from .config import Config

EXT_LUES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
MAX_OCTETS = 150 * 1024 ** 2
MAX_PIXELS = 120_000_000      # au-delà : image refusée (garde contre une « bombe »)
COTE = 2000                   # grand côté donné au lecteur (environ 200 points par pouce pour une page)
BANDE = 1.8                   # une capture plus haute que 1,8 fois sa largeur est lue par bandes
PAGE_SANS_TEXTE = 80          # moins de caractères que ça et une image : la page est numérisée
CONFIANCE = 0.6

_moteur, _verrou = None, threading.Lock()


def disponible() -> bool:
    from importlib.util import find_spec
    return find_spec("rapidocr") is not None and find_spec("onnxruntime") is not None


def _lecteur():
    """Le moteur, chargé une seule fois. Modèles du paquet seulement : jamais de téléchargement."""
    global _moteur
    with _verrou:
        if _moteur is None:
            import rapidocr
            modeles = Path(rapidocr.__file__).parent / "models"
            if not any(modeles.glob("*rec*.onnx")):
                raise RuntimeError("modèles de lecture absents du paquet rapidocr")
            fils = max(1, min(6, (os.cpu_count() or 2) // 2))
            _moteur = rapidocr.RapidOCR(params={
                "Global.text_score": CONFIANCE, "Global.log_level": "critical",
                "EngineConfig.onnxruntime.intra_op_num_threads": fils,
                "EngineConfig.onnxruntime.inter_op_num_threads": 1})
            logging.getLogger("RapidOCR").setLevel(logging.CRITICAL)
        return _moteur


def liberer() -> None:
    """Rend la mémoire des modèles quand il n'y a plus rien à lire."""
    global _moteur
    with _verrou:
        _moteur = None


# ------------------------------------------------------------------ une image, un PDF
def _bandes(largeur: int, hauteur: int) -> list[tuple[int, int]]:
    """Découpe une longue capture en bandes qui se chevauchent, pour garder les petites lettres lisibles."""
    if hauteur <= largeur * BANDE * 1.25:
        return [(0, hauteur)]
    haut = int(largeur * BANDE)
    recouvre = max(40, haut // 12)
    sortie, y = [], 0
    while True:
        bas = min(hauteur, y + haut)
        sortie.append((y, bas))
        if bas >= hauteur:
            return sortie
        y = bas - recouvre


def _en_lignes(boites, textes) -> list[str]:
    """Remet ensemble les morceaux d'une même ligne, de gauche à droite."""
    morceaux = []
    for b, x in zip(boites, textes):
        if str(x).strip():
            ys = [float(p[1]) for p in b]
            morceaux.append(((min(ys) + max(ys)) / 2, max(ys) - min(ys), min(float(p[0]) for p in b), str(x).strip()))
    morceaux.sort()
    lignes: list[list] = []
    for m in morceaux:
        if lignes and abs(m[0] - lignes[-1][0][0]) < 0.4 * min(m[1], lignes[-1][0][1]):
            lignes[-1].append(m)
        else:
            lignes.append([m])
    return [" ".join(x[3] for x in sorted(l, key=lambda x: x[2])) for l in lignes]


def lire_image(image) -> str:
    """Texte d'une image Pillow, dans l'ordre de lecture. Chaîne vide s'il n'y en a pas."""
    import numpy as np
    from PIL import Image

    image = image.convert("RGB")
    lignes: list[str] = []
    for haut, bas in _bandes(*image.size):
        bande = image.crop((0, haut, image.width, bas)) if (haut, bas) != (0, image.height) else image
        if max(bande.size) > COTE:
            bande = bande.copy() if bande is image else bande
            bande.thumbnail((COTE, COTE), Image.LANCZOS)
        r = _lecteur()(np.asarray(bande)[:, :, ::-1])
        nouvelles = _en_lignes(r.boxes, r.txts) if r.txts else []
        if haut and lignes:  # lignes vues deux fois dans le chevauchement
            fin = lignes[-6:]
            while nouvelles and nouvelles[0] in fin:
                nouvelles.pop(0)
        lignes += nouvelles
    return "\n".join(lignes)


def _lire_fichier_image(f: Path) -> str:
    from PIL import Image, ImageOps

    with Image.open(f) as im:
        if im.width * im.height > MAX_PIXELS:
            return ""
        return lire_image(ImageOps.exif_transpose(im) or im)


class Pages:
    """Pages déjà lues d'un PDF. Ici en mémoire; dans une passe, gardées dans l'index au fur et à mesure."""

    def __init__(self):
        self.connues: dict[int, str] = {}

    def noter(self, i: int, texte: str) -> None:
        self.connues[i] = texte


def _lire_pdf(f: Path, arret: Callable[[], bool], pages: Pages) -> str:
    """Seulement les pages numérisées (une image et presque pas de texte), avec leur numéro de page. Interrompue, la
    lecture reprend à la page suivante, et chaque essai lit au moins une page : même un très gros PDF finit."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as brut

    pdf, avance = pdfium.PdfDocument(str(f)), False
    try:
        for i in range(min(len(pdf), lobes.MAX_PAGES_PDF)):
            if i in pages.connues:
                continue
            if avance and arret():
                raise Interrompu
            page = pdf[i]
            try:
                if len(" ".join(page.get_textpage().get_text_bounded().split())) >= PAGE_SANS_TEXTE:
                    continue
                if next(iter(page.get_objects(filter=[brut.FPDF_PAGEOBJ_IMAGE])), None) is None:
                    continue
                texte = lire_image(page.render(scale=COTE / max(page.get_size())).to_pil())
            finally:
                page.close()
            pages.noter(i, texte)
            avance = True
    finally:
        pdf.close()
    return "\n\n".join(f"[Page {i + 1}, texte lu dans l'image]\n{x}" for i, x in sorted(pages.connues.items()) if x)


class Interrompu(Exception):
    pass


def lire_fichier(f: Path, arret: Callable[[], bool] = lambda: False, pages: Pages | None = None) -> str:
    return _lire_pdf(f, arret, pages or Pages()) if f.suffix.lower() == ".pdf" else _lire_fichier_image(f)


# ------------------------------------------------------------------ la passe d'un lobe
def _se_lit(chemin: str, taille: int) -> bool:
    ext = PurePosixPath(chemin).suffix.lower()
    return (ext in EXT_LUES or ext == ".pdf") and taille <= MAX_OCTETS


def _a_lire(db) -> list[tuple[int, str]]:
    """(rowid, chemin) des documents à lire, dans l'ordre d'intérêt."""
    lignes = []
    for rowid, chemin, taille, mtime in db.execute(
            "SELECT t.rowid, d.chemin, d.taille, d.mtime FROM textes t JOIN docs d ON d.chemin = t.chemin "
            "LEFT JOIN lus_images l ON l.chemin = d.chemin WHERE l.chemin IS NULL"):
        if _se_lit(chemin, taille):
            lignes.append((-recherche_ia._poids_document(chemin, []), not chemin.lower().endswith(".pdf"), -mtime, rowid,
                           chemin))
    return [(x[3], x[4]) for x in sorted(lignes)]


def avancement(cfg: Config, lobe: dict) -> dict:
    """{"lus", "avec_texte", "reste"} pour l'écran des lobes."""
    if not lobes._fichier_index(cfg, lobe["id"]).exists():
        return {"lus": 0, "avec_texte": 0, "reste": 0}
    db = lobes._base(cfg, lobe["id"])
    try:
        lus, avec = db.execute("SELECT COUNT(*), COALESCE(SUM(caracteres > 0), 0) FROM lus_images").fetchone()
        reste = sum(_se_lit(c, t) for c, t in db.execute(
            "SELECT chemin, taille FROM docs WHERE chemin NOT IN (SELECT chemin FROM lus_images)"))
        return {"lus": lus, "avec_texte": avec, "reste": reste}
    finally:
        db.close()


def est_lu(cfg: Config, ident: str, chemin: str) -> bool:
    """Ce document a-t-il du texte lu dans une image?"""
    db = lobes._base(cfg, ident)
    try:
        return db.execute("SELECT 1 FROM lus_images WHERE chemin = ? AND caracteres > 0", (chemin,)).fetchone() is not None
    finally:
        db.close()


def _empreinte(f: Path) -> str:
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        while morceau := fh.read(1 << 20):
            h.update(morceau)
    return h.hexdigest()


class _PagesGardees(Pages):
    """Les pages d'un PDF en cours de lecture, dans l'index du lobe, sous « empreinte#page »."""

    def __init__(self, cfg: Config, ident: str, empreinte: str):
        super().__init__()
        self.cfg, self.ident, self.empreinte = cfg, ident, empreinte
        db = lobes._base(cfg, ident)
        try:
            for cle, texte in db.execute("SELECT empreinte, texte FROM textes_images WHERE empreinte GLOB ?",
                                         (empreinte + "#*",)):
                self.connues[int(cle.rsplit("#", 1)[1])] = texte
        finally:
            db.close()

    def noter(self, i: int, texte: str) -> None:
        super().noter(i, texte)
        if not lobes._fichier_index(self.cfg, self.ident).exists():  # lobe délié : on ne recrée pas son index
            raise Interrompu
        db = lobes._base(self.cfg, self.ident)
        try:
            db.execute("INSERT OR REPLACE INTO textes_images VALUES (?, ?)", (f"{self.empreinte}#{i}", texte))
            db.commit()
        finally:
            db.close()


def passe(cfg: Config, lobe: dict, arret: Callable[[], bool] = lambda: False,
          progres: Callable[[int, int], None] | None = None) -> dict:
    """Lit ce qui ne l'a pas encore été. La base n'est ouverte que le temps d'écrire : rien n'est verrouillé."""
    fichier_index = lobes._fichier_index(cfg, lobe["id"])
    bilan = {"lus": 0, "avec_texte": 0, "copies": 0, "illisibles": 0, "complet": True}
    if lobe.get("genre") == "reseau" or not fichier_index.exists():
        return bilan
    db = lobes._base(cfg, lobe["id"])
    try:
        file = _a_lire(db)
    finally:
        db.close()
    for i, (rowid, chemin) in enumerate(file):
        if arret() or not fichier_index.exists():  # délié pendant la lecture : on ne recrée pas son index
            bilan["complet"] = False
            break
        if progres:
            progres(i, len(file))
        f = lobes.fichier_valide(cfg, lobe, chemin)
        if not f:
            continue
        try:
            avant = f.stat()
            empreinte = _empreinte(f)
            db = lobes._base(cfg, lobe["id"])
            connu = db.execute("SELECT texte FROM textes_images WHERE empreinte = ?", (empreinte,)).fetchone()
            db.close()
            texte = connu[0] if connu else lobes._texte_propre(
                lire_fichier(f, arret, _PagesGardees(cfg, lobe["id"], empreinte)))
            bilan["copies"] += bool(connu)
            apres = f.stat()
            if (avant.st_mtime, avant.st_size) != (apres.st_mtime, apres.st_size):
                continue  # modifié pendant la lecture : la prochaine passe le reprendra
        except Interrompu:
            bilan["complet"] = False
            break
        except MemoryError:
            raise
        except Exception:  # noqa: BLE001 — image abîmée, PDF protégé : on n'y revient pas tant qu'il ne change pas
            empreinte, texte = "", ""
            bilan["illisibles"] += 1
        if not fichier_index.exists():
            bilan["complet"] = False
            break
        _enregistrer(cfg, lobe["id"], rowid, chemin, empreinte, texte)
        bilan["lus"] += 1
        bilan["avec_texte"] += bool(texte)
    return bilan


def _enregistrer(cfg: Config, ident: str, rowid: int, chemin: str, empreinte: str, texte: str) -> None:
    db = lobes._base(cfg, ident)
    try:
        r = db.execute("SELECT corps FROM textes WHERE rowid = ? AND chemin = ?", (rowid, chemin)).fetchone()
        if r is None:  # réindexé ou retiré entre-temps
            return
        if texte:
            db.execute("UPDATE textes SET corps = ? WHERE rowid = ?",
                       ("\n\n".join(x for x in (r[0], texte) if x)[:lobes.MAX_CARACTERES], rowid))
        if empreinte:
            db.execute("INSERT OR IGNORE INTO textes_images VALUES (?, ?)", (empreinte, texte))
            db.execute("DELETE FROM textes_images WHERE empreinte GLOB ?", (empreinte + "#*",))  # le document est complet
        db.execute("INSERT OR REPLACE INTO lus_images VALUES (?, ?, ?)", (chemin, empreinte, len(texte)))
        db.commit()
    finally:
        db.close()


def essai() -> str:
    """Pour la vérification du paquet Windows : le lecteur est là et lit un mot, sans réseau."""
    from PIL import Image, ImageDraw, ImageFont

    im = Image.new("RGB", (640, 160), "white")
    ImageDraw.Draw(im).text((30, 40), "Bonjour 2031", font=ImageFont.load_default(64), fill="black")
    debut, lu = time.time(), lire_image(im)
    assert "2031" in lu and "onjour" in lu, f"lu : {lu!r}"
    import pypdfium2
    return f"{lu} · {time.time() - debut:.1f} s · pdfium {pypdfium2.PYPDFIUM_INFO}"
