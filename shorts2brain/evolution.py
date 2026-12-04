"""Registre d'évolution du cerveau : .s2b/evolution.jsonl (une ligne JSON par événement).

Types d'événements :
- naissance : la cellule d'origine apparaît (création du cerveau) ;
- neurone   : une fiche vient d'être apprise ;
- region    : une catégorie reçoit son premier neurone (ou vient d'être créée par l'IA) ;
- stade     : le cerveau passe au stade suivant (cellule -> amas -> réseau -> cerveau -> mature).

Le serveur surveille ce fichier pour faire naître les neurones en direct dans l'interface.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .config import Config
from .fiches import lire_entete
from .graphe import nom_affiche, stade
from .recherche import fiches_du_cerveau
from .langue import t


def fichier(cfg: Config) -> Path:
    return cfg.interne / "evolution.jsonl"


def lire(cfg: Config, depuis: int = 0) -> list[dict]:
    f = fichier(cfg)
    if not f.exists():
        return []
    evenements = []
    for ligne in f.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne:
            continue
        try:
            e = json.loads(ligne)
        except json.JSONDecodeError:
            continue
        if int(e.get("n", 0)) > depuis:
            evenements.append(e)
    return evenements


def _ecrire(cfg: Config, evenement: dict) -> dict:
    f = fichier(cfg)
    f.parent.mkdir(parents=True, exist_ok=True)
    n = len(lire(cfg)) + 1
    evenement = {"n": n, "date": evenement.pop("date", None) or datetime.now().isoformat(timespec="seconds"),
                 **evenement}
    with open(f, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(evenement, ensure_ascii=False) + "\n")
    return evenement


def evenement(cfg: Config, genre: str, **champs) -> dict:
    """Inscrit un événement quelconque (ex. « mutation »)."""
    assure = lire(cfg)
    if not assure:
        assurer(cfg)
    return _ecrire(cfg, {"type": genre, **champs})


def _seuils(cfg: Config) -> list[int]:
    return list(cfg.data.get("visuel", {}).get("seuils_stades", [1, 10, 50, 200]))


def assurer(cfg: Config) -> None:
    """Crée le registre s'il n'existe pas, en reconstituant l'histoire des fiches déjà présentes."""
    if lire(cfg):
        return
    fiches = []
    for f in fiches_du_cerveau(cfg.cerveau):
        e, _ = lire_entete(f)
        fiches.append((str(e.get("date_ajout") or ""), f, e))
    fiches.sort(key=lambda x: x[0])
    premiere = fiches[0][0] if fiches and fiches[0][0] else None
    _ecrire(cfg, {"type": "naissance", "texte": t("Le cerveau naît : une seule cellule."), "date": premiere})
    vues: set[str] = set()
    for i, (d, f, e) in enumerate(fiches, start=1):
        _consigner_neurone(cfg, f.relative_to(cfg.cerveau).as_posix(), e, i, vues, date=d or None)


def _consigner_neurone(cfg: Config, rel: str, entete: dict, total: int, regions_vues: set[str],
                       date: str | None = None, creee_par_ia: bool = False) -> list[dict]:
    cat = rel.split("/")[0]
    titre = str(entete.get("titre") or Path(rel).stem)
    sortie = []
    if cat not in regions_vues:
        regions_vues.add(cat)
        texte = (t("Nouvelle région créée par l'IA : {0}", nom_affiche(cat)) if creee_par_ia
                 else t("Une nouvelle région s'éveille : {0}", nom_affiche(cat)))
        sortie.append(_ecrire(cfg, {"type": "region", "categorie": cat, "texte": texte,
                                    "creee_par_ia": creee_par_ia, "date": date}))
    sortie.append(_ecrire(cfg, {"type": "neurone", "chemin": rel, "categorie": cat, "titre": titre,
                                "texte": t("Nouveau neurone : {0}", titre), "date": date}))
    avant, apres = stade(total - 1, _seuils(cfg)), stade(total, _seuils(cfg))
    if apres["niveau"] > avant["niveau"]:
        sortie.append(_ecrire(cfg, {"type": "stade", "stade": apres["niveau"], "nom": apres["nom"],
                                    "texte": t("Le cerveau grandit : {0} ({1} fiches)", apres['nom'], total),
                                    "date": date}))
    return sortie


def neurone(cfg: Config, fiche: Path, creee_par_ia: bool = False) -> list[dict]:
    """À appeler après chaque fiche réussie."""
    assurer(cfg)
    rel = fiche.relative_to(cfg.cerveau).as_posix()
    if any(e.get("chemin") == rel for e in lire(cfg)):
        return []
    e, _ = lire_entete(fiche)
    total = sum(1 for _ in fiches_du_cerveau(cfg.cerveau))
    regions_vues = {ev.get("categorie") for ev in lire(cfg) if ev.get("type") == "region"}
    return _consigner_neurone(cfg, rel, e, total, regions_vues, creee_par_ia=creee_par_ia)
