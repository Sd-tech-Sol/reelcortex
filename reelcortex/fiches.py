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
import re
import unicodedata
from datetime import date
from pathlib import Path

from PIL import Image

from .images import ImageCle
from .langue import code_de, t
from .telechargement import Video
from .transcription import Transcription

LIGATURES = str.maketrans({"œ": "oe", "Œ": "OE", "æ": "ae", "Æ": "AE", "ß": "ss", "’": "'"})


def sans_accents(texte: str) -> str:
    texte = texte.translate(LIGATURES)
    return "".join(c for c in unicodedata.normalize("NFKD", texte) if not unicodedata.combining(c))


def slug(texte: str, longueur: int = 60) -> str:
    """Nom de fichier lisible, coupé entre deux mots (jamais au milieu d'un mot)."""
    s = re.sub(r"[^a-z0-9]+", "-", sans_accents(texte).lower()).strip("-")
    if len(s) > longueur:
        coupe = s[: longueur + 1].rfind("-")
        s = s[:coupe] if coupe > longueur // 2 else s[:longueur]
    return s.rstrip("-") or "fiche"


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
           categories: dict[str, str], conf_images: dict, source: str, langue: str | None = None) -> Path:
    """`langue` : langue des fiches du cerveau (« français », « English »…) pour les quelques textes fixes."""
    code = code_de(langue) if langue else None
    titre = str(analyse.get("titre") or video.titre or t("Sans titre", _code=code)).strip()
    cat = _categorie(analyse, categories)
    dossier_cat = cerveau / cat
    dossier_cat.mkdir(parents=True, exist_ok=True)

    base = slug(titre)
    nom = base
    i = 2
    while (dossier_cat / f"{nom}.md").exists():
        nom = f"{base}-{i}"
        i += 1

    # --- images choisies par l'IA -> WebP compressés ---
    par_nom = {im.nom: im for im in images}
    remplacements: dict[str, str] = {}
    legendes: dict[str, str] = {}
    choisies = [c for c in analyse.get("images", []) if isinstance(c, dict) and c.get("fichier") in par_nom]
    choisies = choisies[: int(conf_images.get("max_fiche", 8))]
    if choisies:
        dossier_img = dossier_cat / "img" / nom
        dossier_img.mkdir(parents=True, exist_ok=True)
        for n, c in enumerate(choisies, 1):
            dest = dossier_img / f"{n:02d}.webp"
            with Image.open(par_nom[c["fichier"]].chemin) as im:
                im = im.convert("RGB")
                largeur = int(conf_images.get("largeur", 480))
                if im.width > largeur:
                    im = im.resize((largeur, round(im.height * largeur / im.width)), Image.Resampling.LANCZOS)
                im.save(dest, "WEBP", quality=int(conf_images.get("qualite_webp", 60)), method=6)
            remplacements[c["fichier"]] = f"img/{nom}/{n:02d}.webp"
            legendes[c["fichier"]] = str(c.get("legende") or "").strip()

    corps = str(analyse.get("contenu_markdown") or "").strip()
    places = set()

    def remplacer(m: re.Match) -> str:
        f = m.group(1).strip()
        if f in places:  # une image n'apparaît qu'une seule fois
            return ""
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
    }
    lignes = ["---"] + [f"{k}: {_yaml(v)}" for k, v in entete.items()] + ["---", "", f"# {titre}", ""]
    if entete["resume"]:
        lignes += [f"> {entete['resume']}", ""]
    if entete["quantites_estimees"]:
        lignes += [t("> [!note] Quantités estimées", _code=code),
                   t("> La vidéo ne donnait pas toutes les quantités. Celles marquées ≈ ont été estimées par l'IA.",
                     _code=code), ""]
    lignes += [corps, ""]
    if analyse.get("fiabilite"):
        lignes += [t("> [!warning] À vérifier", _code=code), f"> {str(analyse['fiabilite']).strip()}", ""]
    lignes += ["---", ""]
    lignes += ligne_source(entete, code)
    if trans.texte and not (video.extra or {}).get("document"):  # un document reste à sa place : pas recopié ici
        lignes += ["", t("<details><summary>Transcription de la vidéo</summary>", _code=code), "", trans.texte, "", "</details>"]
    chemin = dossier_cat / f"{nom}.md"
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return chemin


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
    txt = chemin.read_text(encoding="utf-8", errors="replace")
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
