"""Documents à apprendre (TASK-086) : un PDF, un Word (.docx) ou un OpenDocument (.odt) donné à « + Apprendre »
devient une fiche, comme une vidéo. Le texte est lu page par page (repère [p. N]) et les images utiles du PDF
(schémas, photos) sont proposées à l'IA comme les images clés d'une vidéo. Le document lui-même n'est pas copié
dans la fiche : seul ce qu'il faut retenir, avec ses meilleures images compressées.

Lecture locale seulement (pypdf, déjà requis par les lobes); rien n'est envoyé ailleurs qu'au moteur IA choisi.
"""
from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from .images import ImageCle, _dhash, _distance
from .langue import t
from .telechargement import Video
from .transcription import Transcription

EXTENSIONS_DOCUMENT = {".pdf", ".docx", ".odt"}
MAX_PAGES = 600
MAX_CARACTERES = 1_500_000      # au-delà, la fin du document est ignorée (et la fiche le dit)
MIN_COTE_IMAGE = 160            # plus petit : icône, puce, logo de pied de page
MAX_IMAGES_PDF = 40             # candidates examinées (l'IA en reçoit au plus max_analyse)


@dataclass
class ImagePage(ImageCle):
    page: int = 0


class TexteDocument(Transcription):
    """Le texte d'un document, page par page : la consigne y voit des repères [p. N] au lieu de [m:ss]."""

    def horodatee(self) -> str:
        return "\n".join(f"[p. {int(a)}] {txt}" for a, _, txt in self.segments)


def est_document(chemin: str | Path) -> bool:
    return Path(chemin).suffix.lower() in EXTENSIONS_DOCUMENT


def _propre(texte: str) -> str:
    texte = re.sub(r"[ \t ]+", " ", texte or "")
    texte = re.sub(r"-\n(\w)", r"\1", texte)           # mot coupé en fin de ligne
    texte = re.sub(r"(?<![.!?:;])\n(?!\n)", " ", texte)  # retour de ligne au milieu d'une phrase
    return re.sub(r"\n{2,}", "\n", texte).strip()


def _sans_balises(xml: str) -> str:
    import html
    return html.unescape(re.sub(r"<[^>]+>", " ", xml))


def _images_pdf(page, n_page: int, dossier: Path, deja: list[int], sortie: list[ImagePage]) -> None:
    try:
        candidates = list(page.images)
    except Exception:  # image d'un format que pypdf ne décode pas : on passe
        return
    for im in candidates:
        if len(sortie) >= MAX_IMAGES_PDF:
            return
        try:
            img = Image.open(io.BytesIO(im.data))
            img.load()
        except Exception:
            continue
        if min(img.size) < MIN_COTE_IMAGE:
            continue
        img = img.convert("RGB")
        h = _dhash(img)
        if any(_distance(h, x) < 20 for x in deja):  # la même image répétée (en-tête, logo)
            continue
        deja.append(h)
        img.thumbnail((1024, 1024))
        dest = dossier / f"img_{len(sortie) + 1:02d}.jpg"
        img.save(dest, "JPEG", quality=86)
        sortie.append(ImagePage(chemin=dest, seconde=float(n_page), page=n_page))


def lire(chemin: Path, dossier: Path, max_images: int = 16) -> tuple[Video, TexteDocument, list[ImagePage]]:
    """Texte page par page, images utiles (PDF) et informations du document."""
    dossier.mkdir(parents=True, exist_ok=True)
    ext = chemin.suffix.lower()
    segments: list[tuple[float, float, str]] = []
    images: list[ImagePage] = []
    titre, auteur, pages = chemin.stem, "", 0
    if ext == ".pdf":
        from pypdf import PdfReader

        lecteur = PdfReader(str(chemin))
        if lecteur.is_encrypted:
            try:
                lecteur.decrypt("")
            except Exception as e:
                raise RuntimeError(t("PDF protégé par un mot de passe : ouvre-le et enregistre une copie sans protection.")) from e
        pages = len(lecteur.pages)
        meta = lecteur.metadata or {}
        titre = str(meta.get("/Title") or "").strip() or titre
        auteur = str(meta.get("/Author") or "").strip()
        total, empreintes = 0, []
        lu_jusqua = MAX_PAGES if pages > MAX_PAGES else 0
        for n, page in enumerate(lecteur.pages[:MAX_PAGES], 1):
            texte = _propre(page.extract_text() or "")
            if texte and total < MAX_CARACTERES:
                segments.append((n, n, texte)); total += len(texte)
            elif texte:
                lu_jusqua = lu_jusqua or n - 1
            _images_pdf(page, n, dossier, empreintes, images)
    else:
        lu_jusqua = 0
        interne = "word/document.xml" if ext == ".docx" else "content.xml"
        with zipfile.ZipFile(chemin) as z:
            info = z.getinfo(interne)
            if info.file_size > 50 * 1024 ** 2:  # garde contre une « bombe » de décompression
                raise RuntimeError(t("Document trop gros une fois décompressé."))
            xml = z.read(info).decode("utf-8", errors="replace")
        # pas de pages dans un .docx : un repère toutes les ~3000 caractères, comme une page imprimée
        paragraphes = [p.strip() for p in _sans_balises(re.sub(r"</w:p>|</text:p>|</text:h>", "\n", xml)).splitlines() if p.strip()]
        bloc, n = [], 1
        for p in paragraphes:
            bloc.append(p)
            if sum(map(len, bloc)) > 3000:
                segments.append((n, n, " ".join(bloc))); bloc = []; n += 1
        if bloc:
            segments.append((n, n, " ".join(bloc)))
        pages = len(segments)
    if not segments and not images:
        raise RuntimeError(t("Aucun texte lisible dans ce document (PDF scanné ? Une version avec texte fonctionne mieux)."))
    if len(images) > max_images:  # réparties sur tout le document
        pas = len(images) / max_images
        images = [images[int(i * pas)] for i in range(max_images)]
    texte = TexteDocument(texte="\n".join(s for _, _, s in segments), langue="", segments=segments)
    video = Video(chemin=chemin, titre=titre, auteur=auteur, duree=0.0, url=str(chemin),
                  extra={"document": True, "pages": pages, **({"lu_jusqua": lu_jusqua} if lu_jusqua else {})})
    return video, texte, images
