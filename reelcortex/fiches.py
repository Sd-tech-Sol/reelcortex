"""Écriture d'une fiche Markdown + ses petites images WebP dans le cerveau.

Disposition :
    01_CUISINE_RECETTES/
        pain-bannique-sur-le-feu.md
        img/pain-bannique-sur-le-feu/01.webp, 02.webp ...

Les fiches sont du Markdown standard : lisibles dans Obsidian (ordi et
téléphone), VS Code, GitHub, ou n'importe quel éditeur de texte.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import unicodedata
from datetime import date
from pathlib import Path

from PIL import Image

from .ecriture import creer_si_libre, noms
from .images import ImageCle
from .langue import code_de, t
from .telechargement import Video
from .transcription import Transcription

LIGATURES = str.maketrans({"œ": "oe", "Œ": "OE", "æ": "ae", "Æ": "AE", "ß": "ss", "’": "'"})


def sans_accents(texte: str) -> str:
    texte = texte.translate(LIGATURES)
    return "".join(c for c in unicodedata.normalize("NFKD", texte) if not unicodedata.combining(c))


JETON_NOM = "\x00nom\x00"  # remplacé par le vrai nom de la fiche au moment de l'écrire


def slug(texte: str, longueur: int = 60) -> str:
    """Nom de fichier lisible, coupé entre deux mots (jamais au milieu d'un mot)."""
    s = re.sub(r"[^a-z0-9]+", "-", sans_accents(texte).lower()).strip("-")
    if len(s) > longueur:
        coupe = s[: longueur + 1].rfind("-")
        s = s[:coupe] if coupe > longueur // 2 else s[:longueur]
    s = s.rstrip("-") or "fiche"
    return f"{s}-fiche" if s in RESERVES_WINDOWS else s


# noms que Windows garde pour lui (un fichier « nul.md » n'y est pas un vrai fichier)
RESERVES_WINDOWS = {"con", "prn", "aux", "nul", *(f"{x}{i}" for x in ("com", "lpt") for i in range(1, 10))}


def _yaml(v) -> str:
    return json.dumps(v, ensure_ascii=False)  # le JSON est du YAML valide


def _sous(analyse: dict) -> str:
    from .sous_categories import nom_propre
    s = nom_propre(analyse.get("sous_categorie"))
    return "" if s.lower() in ("autre", "aucune", "null", "none") else s


def _categorie(analyse: dict, categories: dict[str, str]) -> str:
    voulu = str(analyse.get("categorie", "")).strip()
    if voulu in categories:
        return voulu
    # tolérance : l'IA a écrit « CUISINE » ou « cuisine recettes »
    cle = slug(voulu)
    for nom in categories:
        if cle and (cle in slug(nom) or slug(nom).endswith(cle)):
            return nom
    return list(categories)[-1]


def ecrire(cerveau: Path, analyse: dict, video: Video, trans: Transcription, images: list[ImageCle],
           categories: dict[str, str], conf_images: dict, source: str, langue: str | None = None, noter=None) -> Path:
    """`langue` : langue des fiches du cerveau (« français », « English »…) pour les quelques textes fixes.
    `noter(chemin, source)` : appelé juste avant que la fiche prenne ce nom."""
    code = code_de(langue) if langue else None
    titre = str(analyse.get("titre") or video.titre or t("Sans titre", _code=code)).strip()
    cat = _categorie(analyse, categories)
    dossier_cat = cerveau / cat
    dossier_cat.mkdir(parents=True, exist_ok=True)

    # --- images choisies par l'IA -> WebP compressés ---
    par_nom = {im.nom: im for im in images}
    choisies = [c for c in analyse.get("images", []) if isinstance(c, dict) and c.get("fichier") in par_nom]
    choisies = choisies[: int(conf_images.get("max_fiche", 8))]
    a_part = dossier_cat / "img" / f".{secrets.token_hex(6)}"  # images prêtes d'abord; elles prennent le nom de la fiche à la fin
    try:
        return _composer(cerveau, analyse, video, trans, choisies, par_nom, dossier_cat, a_part, cat, titre, conf_images, source, code, noter)
    finally:
        shutil.rmtree(a_part, ignore_errors=True)


def _composer(cerveau, analyse, video, trans, choisies, par_nom, dossier_cat, a_part, cat, titre, conf_images, source, code, noter=None) -> Path:
    remplacements: dict[str, str] = {}
    legendes: dict[str, str] = {}
    if choisies:
        a_part.mkdir(parents=True)
        for n, c in enumerate(choisies, 1):
            dest = a_part / f"{n:02d}.webp"
            with Image.open(par_nom[c["fichier"]].chemin) as im:
                im = im.convert("RGB")
                largeur = int(conf_images.get("largeur", 480))
                if im.width > largeur:
                    im = im.resize((largeur, round(im.height * largeur / im.width)), Image.Resampling.LANCZOS)
                im.save(dest, "WEBP", quality=int(conf_images.get("qualite_webp", 60)), method=6)
            remplacements[c["fichier"]] = f"img/{JETON_NOM}/{n:02d}.webp"
            legendes[c["fichier"]] = str(c.get("legende") or "").strip()

    corps = str(analyse.get("contenu_markdown") or "").strip()
    places = set()
    sans_video = bool(analyse.get("ajoute_par"))  # écrite par une IA branchée : même fiche, sans vidéo derrière (TASK-153)

    def remplacer(m: re.Match) -> str:
        f = m.group(1).strip()
        if f in places:  # une image n'apparaît qu'une seule fois
            return ""
        if sans_video and not re.fullmatch(r"img_[\w-]+\.\w+", f):  # {{ nom }} d'un gabarit cité, pas une image
            return m.group(0)
        if f in remplacements:
            places.add(f)
            leg = legendes.get(f) or t("Image {0}", f, _code=code)
            return f"\n![{leg}]({remplacements[f]})" + (f"\n*{leg}*" if legendes.get(f) else "") + "\n"
        return ""

    corps = re.sub(r"\{\{\s*([\w.-]+)\s*\}\}", remplacer, corps)
    corps = re.sub(r"\n{3,}", "\n\n", corps)
    restantes = [f for f in remplacements if f not in places]
    if restantes:
        corps += "\n\n" + t("## Images clés", _code=code) + "\n\n" + "\n\n".join(
            f"![{legendes[f] or f}]({remplacements[f]})" + (f"\n*{legendes[f]}*" if legendes[f] else "") for f in restantes
        )

    mots = [str(m) for m in analyse.get("mots_cles", [])]
    tags = sorted({slug(m, 40) for m in mots if slug(m, 40) != "fiche"})
    entete = {
        "titre": titre,
        "type": analyse.get("type", ""),
        "categorie": cat,
        **({"sous_categorie": _sous(analyse)} if _sous(analyse) else {}),
        "resume": analyse.get("resume", ""),
        "tags": tags,
        "mots_cles": mots,
        "aliases": [str(s) for s in analyse.get("synonymes", [])],
        "questions": [str(q) for q in analyse.get("questions", [])],
        "quantites_estimees": bool(analyse.get("quantites_estimees")),
        "source": source if source.startswith("http") else Path(source).name,
        "auteur": video.auteur,
        "duree_s": round(video.duree or 0),
        **({"date_publication": video.date_publication} if video.date_publication else {}),
        **({"pages": int(video.extra["pages"])} if (video.extra or {}).get("pages") else {}),
        **({"taille_octets": _taille(video.chemin)} if not source.startswith("http") and _taille(video.chemin) else {}),
        "date_ajout": date.today().isoformat(),
        **({"ajoute_par": str(analyse["ajoute_par"])} if sans_video else {}),  # dans l'entête seulement : rien ne se voit dans la fiche
    }
    lignes = ["---"] + [f"{k}: {_yaml(v)}" for k, v in entete.items()] + ["---", "", f"# {titre}", ""]
    if entete["resume"]:
        lignes += [f"> {entete['resume']}", ""]
    if entete["quantites_estimees"]:
        lignes += [t("> [!note] Quantités estimées", _code=code),
                   t("> Certaines quantités n'étaient pas connues. Celles marquées ≈ ont été estimées par l'IA.", _code=code) if sans_video else
                   t("> La vidéo ne donnait pas toutes les quantités. Celles marquées ≈ ont été estimées par l'IA.",
                     _code=code), ""]
    lignes += [corps, ""]
    if analyse.get("fiabilite"):
        lignes += [t("> [!warning] À vérifier", _code=code), f"> {str(analyse['fiabilite']).strip()}", ""]
    lu = (video.extra or {}).get("lu_jusqua")
    if lu:  # rien n'est passé sous silence : la fiche dit ce qui n'a pas été lu (TASK-133)
        lignes += [t("> [!warning] Document lu en partie", _code=code),
                   t("> Seulement les pages 1 à {0} sur {1} ont été lues. Le document d'origine est gardé.", lu,
                     (video.extra or {}).get("pages") or "?", _code=code), ""]
    manque = (video.extra or {}).get("parties_non_lues")
    if manque:
        lignes += [t("> [!warning] Contenu lu en partie", _code=code),
                   t("> L'IA n'a rien rendu pour {0} partie(s) de ce contenu : il peut manquer des informations.", manque, _code=code), ""]
    coupe = (video.extra or {}).get("parties_coupees")
    if coupe:
        lignes += [t("> [!warning] Contenu lu en partie", _code=code),
                   t("> Ce contenu est très long : les notes de {0} partie(s) ont été coupées, il peut manquer des détails.", coupe, _code=code), ""]
    if entete["source"] or not sans_video:
        lignes += ["---", ""]
    lignes += ligne_source(entete, code)
    if trans.texte and not (video.extra or {}).get("document"):  # un document reste à sa place : pas recopié ici
        lignes += ["", t("<details><summary>Transcription de la vidéo</summary>", _code=code), "", trans.texte, "", "</details>"]
    texte = "\n".join(lignes) + "\n"
    for nom in noms(slug(titre)):  # un nom libre, pris d'un seul coup : deux ajouts simultanés donnent deux fiches (TASK-133)
        chemin, dossier_img = dossier_cat / f"{nom}.md", dossier_cat / "img" / nom
        if os.path.lexists(chemin) or os.path.lexists(dossier_img):
            continue
        if choisies:
            try:
                a_part.rename(dossier_img)
            except OSError:
                if os.path.lexists(dossier_img):
                    continue
                raise
        try:
            if noter:
                noter(chemin, entete["source"])
            if creer_si_libre(chemin, texte.replace(JETON_NOM, nom)):
                _place_neuve(cerveau, chemin)
                return chemin
        except BaseException:
            if choisies:
                dossier_img.rename(a_part)
            raise
        if choisies:
            dossier_img.rename(a_part)
    raise AssertionError


def _place_neuve(cerveau: Path, chemin: Path) -> None:
    """Une fiche neuve n'hérite pas des versions d'une autre qui portait ce nom. Jamais une raison de perdre la fiche."""
    from . import versions
    try:
        versions.place_neuve(Path(cerveau), Path(chemin).relative_to(cerveau).as_posix())
    except OSError:
        pass


def _taille(chemin) -> int:
    try:
        return Path(chemin).stat().st_size if chemin and Path(chemin).is_file() else 0
    except OSError:
        return 0


def duree_lisible(s: float) -> str:
    s = round(s or 0)
    if s <= 0:
        return ""
    h, m, sec = s // 3600, s // 60 % 60, s % 60
    return f"{h} h {m:02d} min" if h else (f"{m} min {sec:02d} s" if m else f"{sec} s")


def taille_lisible(n: int, code: str | None = None) -> str:
    if not n:
        return ""
    unites = (t("o", _code=code), t("Ko", _code=code), t("Mo", _code=code), t("Go", _code=code))
    for i, unite in enumerate(unites):
        if n < 1024 or i == len(unites) - 1:
            return f"{n:.0f} {unite}" if i == 0 else f"{n:.1f} {unite}".replace(".0 ", " ")
        n /= 1024
    return ""


def ligne_source(entete: dict, code: str | None = None) -> list[str]:
    """Bas de fiche : d'où vient la fiche, avec le lien en clair (TASK-086). Pour un fichier : nom, durée, poids."""
    src = str(entete.get("source") or "")
    if not src:
        return []
    pages = int(entete.get("pages") or 0)
    details = [x for x in (duree_lisible(entete.get("duree_s") or 0),
                           (t("{0} pages", pages, _code=code) if pages > 1 else t("1 page", _code=code)) if pages else "",
                           t("publiée le {0}", entete["date_publication"], _code=code) if entete.get("date_publication") else "",
                           taille_lisible(int(entete.get("taille_octets") or 0), code)) if x]
    if src.startswith("http"):
        auteur = str(entete.get("auteur") or "") or t("vidéo originale", _code=code)
        lignes = [t("Source : {0}", auteur, _code=code) + (" · " + " · ".join(details) if details else ""),
                  "", t("Lien : <{0}>", src, _code=code)]
    else:
        lignes = [t("Source : fichier « {0} »", Path(src).name, _code=code) + (" · " + " · ".join(details) if details else "")
                  + " · " + t("ajouté le {0}", entete.get("date_ajout") or date.today().isoformat(), _code=code)]
    return lignes


def lire_entete(chemin: Path) -> tuple[dict, str]:
    """Relit l'entête (format écrit par ce programme) et le corps d'une fiche."""
    return decouper_entete(chemin.read_text(encoding="utf-8", errors="replace"))


def decouper_entete(txt: str) -> tuple[dict, str]:
    entete: dict = {}
    corps = txt
    if txt.startswith("---\n"):
        fin = txt.find("\n---", 4)
        if fin != -1:
            for ligne in txt[4:fin].splitlines():
                if ":" in ligne:
                    k, v = ligne.split(":", 1)
                    try:
                        entete[k.strip()] = json.loads(v.strip())
                    except json.JSONDecodeError:
                        entete[k.strip()] = v.strip().strip('"')
            corps = txt[fin + 4 :]
    return entete, corps
