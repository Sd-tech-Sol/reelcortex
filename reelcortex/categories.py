"""Catégories du cerveau : choisir la bonne, ou en créer une nouvelle toute seule.

Quand l'IA juge qu'aucune catégorie ne convient (ex. une vidéo de musculation), elle propose
une nouvelle catégorie. Le programme :
  1. nettoie le nom (majuscules, sans accents, mots séparés par _) ;
  2. réutilise une catégorie existante au nom équivalent (pas de doublon) ;
  3. sinon, lui donne le prochain numéro libre (06_, 07_... avant 99_AUTRE),
     crée le dossier et l'enregistre dans .s2b/config.toml.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import versions
from .ecriture import deplacer_dossier, deplacer_sans_ecraser, modifier, noms
from .config import Config
from .fiches import sans_accents, slug
from .langue import t as tl

MAX_CATEGORIES = 40  # garde-fou : au-delà, on range dans la dernière catégorie (autre)


def nom_propre(nom: str) -> str:
    """« Sport & entraînement » -> « SPORT_ENTRAINEMENT » (sans numéro)."""
    nom = re.sub(r"^\d+_", "", str(nom).strip())
    return re.sub(r"[^A-Z0-9]+", "_", sans_accents(nom).upper()).strip("_")[:40]


def _sans_numero(dossier: str) -> str:
    return re.sub(r"^\d+_", "", dossier)


def existante(voulu: str, categories: dict[str, str]) -> str | None:
    """Retrouve une catégorie existante, même écrite approximativement par l'IA."""
    voulu = str(voulu or "").strip()
    if voulu in categories:
        return voulu
    cle = slug(voulu)
    if not cle or cle == "fiche":
        return None
    for nom in categories:
        s = slug(nom)
        if cle == s or cle == slug(_sans_numero(nom)) or s.endswith(cle):
            return nom
    return None


def _prochain_numero(categories: dict[str, str]) -> int:
    nums = [int(m.group(1)) for c in categories if (m := re.match(r"^(\d+)_", c)) and int(m.group(1)) < 99]
    return max(nums, default=0) + 1


def resoudre(analyse: dict, cfg: Config) -> tuple[str, bool]:
    """Renvoie (dossier de catégorie, True si elle vient d'être créée)."""
    categories = cfg.categories
    trouvee = existante(analyse.get("categorie", ""), categories)
    if trouvee:
        return trouvee, False

    # Repli : la catégorie « autre » si elle existe encore; sinon, rien ne convient -> hors sujet (pas de fiche)
    autre = next((c for c in categories if _sans_numero(c) in ("AUTRE", "AUTRES", "DIVERS", "OTHER", "OTHERS", "MISC")), None)
    proposition = analyse.get("nouvelle_categorie")
    if not cfg["general"].get("creer_categories", True) or not isinstance(proposition, dict):
        return autre, False
    base = nom_propre(proposition.get("nom", ""))
    if not base:
        return autre, False

    # Doublon : la catégorie existe déjà sous un autre numéro (ou l'IA l'a mal recopiée).
    for nom in categories:
        if _sans_numero(nom) == base:
            return nom, False
    dossier = creer(cfg, base, str(proposition.get("description") or ""))
    return (dossier, True) if dossier else (autre, False)


def creer(cfg: Config, nom: str, description: str = "") -> str:
    """Une catégorie neuve, au prochain numéro libre. Rend son dossier, ou « » s'il n'y a plus de place (ou pas de nom)."""
    categories, base = cfg.categories, nom_propre(nom)
    numero = _prochain_numero(categories)
    if not base or len(categories) >= MAX_CATEGORIES or numero >= 99:
        return ""
    dossier = f"{numero:02d}_{base}"
    description = str(description or base.replace("_", " ").lower()).strip()[:200]

    # Insérer avant les catégories 99_ (autre) pour garder l'ordre des dossiers.
    nouvelles: dict[str, str] = {}
    for c, desc in categories.items():
        if c.startswith("99_") and dossier not in nouvelles:
            nouvelles[dossier] = description
        nouvelles[c] = desc
    nouvelles.setdefault(dossier, description)
    cfg.data["general"]["categories"] = nouvelles
    cfg.sauver()
    (cfg.cerveau / dossier).mkdir(parents=True, exist_ok=True)
    return dossier


# ------------------------------------------------------------------ retirer une catégorie
ECARTEES = "00_BOITE_DEPOT/05_FICHES_ECARTEES"


def fiches_de(cfg: Config, categorie: str) -> list[str]:
    d = cfg.cerveau / categorie
    if not d.is_dir():
        return []
    return sorted(f.relative_to(cfg.cerveau).as_posix() for f in d.rglob("*.md")
                  if "img" not in f.relative_to(d).parts and not f.name.startswith("00_"))


def _changer_categorie(fiche, nouvelle: str) -> None:
    import json as _json

    def changer(txt: str) -> str:
        fin = txt.find("\n---", 4)
        if not txt.startswith("---\n") or fin == -1:
            return txt
        ligne = f"categorie: {_json.dumps(nouvelle, ensure_ascii=False)}"
        return "---\n" + re.sub(r"(?m)^categorie:.*$", lambda _: ligne, txt[4:fin], count=1) + txt[fin:]
    modifier(fiche, changer)


def deplacer_avec_images(src: Path, dest_dir: Path) -> Path:
    """La fiche et son dossier d'images, sous un nom libre des deux côtés; ses liens d'images suivent. Si l'un des deux ne
    peut pas partir (ouvert dans un autre programme), rien ne bouge (TASK-151)."""
    images = src.parent / "img" / src.stem
    base = src.stem
    if images.is_dir():
        base = next(n for n in noms(src.stem) if not (dest_dir / "img" / n).exists() and not (dest_dir / f"{n}{src.suffix}").exists())
    dest = deplacer_sans_ecraser(src, dest_dir, base, src.suffix)
    if images.is_dir():
        (dest_dir / "img").mkdir(exist_ok=True)
        try:
            deplacer_dossier(images, dest_dir / "img" / dest.stem)
        except BaseException:
            deplacer_sans_ecraser(dest, src.parent, src.stem, src.suffix)
            raise
        if dest.stem != src.stem:
            modifier(dest, lambda txt: txt.replace(f"img/{src.stem}/", f"img/{dest.stem}/"))
    return dest


def deplacer_fiche(cfg: Config, rel: str, dossier_dest: str, nouvelle_categorie: str | None) -> str:
    """Déplace une fiche ET ses images (img/<nom>/) vers un autre dossier du cerveau. Rien n'est supprimé."""
    src = (cfg.cerveau / rel).resolve()
    src.relative_to(cfg.cerveau.resolve())  # jamais hors du cerveau
    dest = deplacer_avec_images(src, cfg.cerveau / dossier_dest)
    if nouvelle_categorie:
        _changer_categorie(dest, nouvelle_categorie)
    nouveau = dest.relative_to(cfg.cerveau).as_posix()
    versions.suivre(cfg, rel, nouveau)
    return nouveau


def retirer(cfg: Config, categorie: str, destinations: dict[str, str] | None = None, defaut: str = "") -> dict:
    """Retire une catégorie : chaque fiche va dans une autre catégorie ou dans les fiches écartées (récupérables),
    puis la catégorie sort de la liste (l'IA ne l'utilisera plus). Le dossier n'est retiré que s'il est vide."""
    from . import structure
    if categorie not in cfg.categories:
        raise KeyError(categorie)
    destinations = destinations or {}
    autres = set(cfg.categories) - {categorie}
    deplacees = {}
    for rel in fiches_de(cfg, categorie):
        vers = destinations.get(rel, defaut)
        if vers and vers not in autres:
            raise ValueError(tl("Destination inconnue : {0}", vers))
        if vers:
            deplacees[rel] = deplacer_fiche(cfg, rel, vers, vers)
        else:
            deplacees[rel] = deplacer_fiche(cfg, rel, f"{ECARTEES}/{categorie}", None)
        structure.journaliser(cfg.cerveau, "catégorie retirée", deplacees[rel], rel)
    cfg.data["general"]["categories"] = {k: v for k, v in cfg.categories.items() if k != categorie}
    cfg.sauver()
    dossier = cfg.cerveau / categorie
    restants = [p for p in dossier.rglob("*") if p.is_file()] if dossier.exists() else []
    if dossier.exists() and not restants:
        for p in sorted(dossier.rglob("*"), reverse=True):
            p.rmdir()
        dossier.rmdir()
    return {"deplacees": deplacees, "dossier_garde": bool(restants)}
