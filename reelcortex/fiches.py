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
    src = entete["source"]
    lignes.append(t("Source : [{0}]({1})", video.auteur or t("vidéo originale", _code=code), src, _code=code)
                  if src.startswith("http") else t("Source : fichier vidéo « {0} »", Path(src).name, _code=code))
    if trans.texte:
        lignes += ["", t("<details><summary>Transcription de la vidéo</summary>", _code=code), "", trans.texte, "", "</details>"]
    chemin = dossier_cat / f"{nom}.md"
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return chemin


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
