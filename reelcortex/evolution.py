"""Registre d'évolution du cerveau : .s2b/evolution.jsonl (une ligne JSON par événement).

Types d'événements :
- naissance : la cellule d'origine apparaît (création du cerveau) ;
- neurone   : une fiche vient d'être apprise ;
- region    : une catégorie reçoit son premier neurone (ou vient d'être créée par l'IA) ;
- stade     : le cerveau passe au niveau suivant (de la cellule à la grande bibliothèque, puis sans plafond);
- jalon     : un jalon vient d'être atteint (TASK-144).

Les jalons se calculent à partir de ce que le cerveau contient : rien à gagner en trichant, rien à perdre en s'arrêtant.

Le serveur surveille ce fichier pour faire naître les neurones en direct dans l'interface.
"""
from __future__ import annotations

import json
import logging
import threading
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from .config import Config
from .ecriture import remplacer
from .fiches import lire_entete
from .graphe import entetes, nom_affiche, nom_stade, seuils_stades, stade
from .recherche import fiches_du_cerveau
from .langue import marquer as _t, t, t as tl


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


_seuils = seuils_stades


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
                       date: str | None = None, creee_par_ia: bool = False, par: str = "") -> list[dict]:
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
                                "texte": t("{0} a ajouté « {1} »", par, titre) if par else t("Nouveau neurone : {0}", titre), "date": date}))
    avant, apres = stade(total - 1, _seuils(cfg)), stade(total, _seuils(cfg))
    if apres["niveau"] > avant["niveau"]:
        sortie.append(_ecrire(cfg, {"type": "stade", "stade": apres["niveau"], "nom": apres["nom"],
                                    "texte": t("Le cerveau grandit : {0} ({1} fiches)", apres['nom'], total),
                                    "date": date}))
    return sortie


def neurone(cfg: Config, fiche: Path, creee_par_ia: bool = False, par: str = "") -> list[dict]:
    """À appeler après chaque fiche réussie. `par` : l'IA branchée qui l'a ajoutée."""
    assurer(cfg)
    rel = fiche.relative_to(cfg.cerveau).as_posix()
    connus = [e for e in lire(cfg) if e.get("chemin") == rel]
    if connus and connus[-1].get("type") != "corbeille":  # mise à la corbeille, sa place est libre : celle-ci est une autre fiche
        return []
    e, _ = lire_entete(fiche)
    total = sum(1 for _ in fiches_du_cerveau(cfg.cerveau))
    regions_vues = {ev.get("categorie") for ev in lire(cfg) if ev.get("type") == "region"}
    return _consigner_neurone(cfg, rel, e, total, regions_vues, creee_par_ia=creee_par_ia, par=par)


# ---------------------------------------------------------------------- niveaux et jalons (TASK-144)
def histoire(cfg: Config) -> list[dict]:
    """Le registre, tel qu'on le montre : les niveaux portent leur nom d'aujourd'hui, et ceux qui n'existaient pas encore quand
    le cerveau les a passés (500, 1000 fiches…) reprennent leur place. Rien n'est réécrit dans le registre."""
    seuils, tout, sortie, compte = seuils_stades(cfg), lire(cfg), [], 0
    ecrits = {int(e.get("stade") or 0) for e in tout if e.get("type") == "stade"}
    for e in tout:
        if e.get("type") == "stade":
            n = int(e.get("stade") or 0)
            if 0 < n <= len(seuils):
                e = {**e, "nom": nom_stade(n), "texte": t("Le cerveau grandit : {0} ({1} fiches)", nom_stade(n), seuils[n - 1])}
        sortie.append(e)
        if e.get("type") == "neurone":
            compte += 1
            n = seuils.index(compte) + 1 if compte in seuils else 0
            if n and n not in ecrits:
                sortie.append({"n": e.get("n"), "date": e.get("date"), "type": "stade", "stade": n, "nom": nom_stade(n),
                               "texte": t("Le cerveau grandit : {0} ({1} fiches)", nom_stade(n), compte)})
    return sortie


def _sorte_de_source(e: dict) -> str | None:
    if e.get("type") == "element_ia":
        return None  # compté dans la boîte à outils
    source = str(e.get("source") or "").strip()
    if source.startswith("http"):
        hote = (urlsplit(source).hostname or "").lower()
        return next((nom for nom, cles in (("youtube", ("youtube.", "youtu.be")), ("tiktok", ("tiktok.",)), ("instagram", ("instagram.",)),
                                           ("facebook", ("facebook.", "fb."))) if any(c in hote for c in cles)), "web")
    fin = Path(source).suffix.lower()
    return None if not source else "document" if fin in (".pdf", ".docx", ".odt", ".txt", ".md", ".rtf") else "fichier"


# clé, titre, ce qu'il compte, paliers. L'ordre est celui de l'écran.
JALONS = [
    ("curiosite", _t("Curiosité"), _t("Sujets avec au moins 5 fiches"), [1, 3, 5, 10, 15, 20, 30, 50]),
    ("profondeur", _t("Profondeur"), _t("Fiches dans ton sujet le plus rempli"), [10, 25, 50, 100, 250, 500, 1000, 2500]),
    ("temps", _t("Au fil du temps"), _t("Mois où tu as appris quelque chose. Un mois sans rien ne fait rien perdre."), [1, 3, 6, 12, 24, 36, 60, 120]),
    ("sources", _t("Sources variées"), _t("Endroits d’où viennent tes fiches : YouTube, TikTok, documents…"), [1, 2, 3, 4, 5, 6]),
    ("outils", _t("Boîte à outils"), _t("Prompts, skills et outils gardés"), [1, 10, 25, 50, 100, 250, 500]),
    ("relies", _t("Cerveaux reliés"), _t("Dossiers de connaissances branchés au tien"), [1, 2, 3, 5, 10]),
    ("ameliore", _t("Auto-amélioration"), _t("Améliorations acceptées et mises en place"), [1, 3, 5, 10, 25, 50, 100]),
]

# ce que dit l'annonce, au singulier puis au pluriel
ANNONCES = {
    "curiosite": (_t("un premier sujet exploré"), _t("{0} sujets explorés")),
    "profondeur": ("", _t("{0} fiches dans un même sujet")),
    "temps": (_t("ton premier mois d’apprentissage"), _t("{0} mois d’apprentissage")),
    "sources": (_t("une première source"), _t("{0} sortes de sources")),
    "outils": (_t("un premier outil gardé"), _t("{0} outils gardés")),
    "relies": (_t("un premier cerveau relié"), _t("{0} cerveaux reliés")),
    "ameliore": (_t("une première amélioration en place"), _t("{0} améliorations en place")),
}


def _valeurs(cfg: Config) -> dict[str, int]:
    from . import lobes

    par_sujet: dict[str, int] = {}
    mois, sources, outils = set(), set(), 0
    for rel, e in entetes(cfg):
        if e.get("type") == "element_ia":
            outils += 1
        else:
            sujet = rel.split("/")[0]
            par_sujet[sujet] = par_sujet.get(sujet, 0) + 1
        quand = str(e.get("date_ajout") or "")[:7]
        if len(quand) == 7 and quand[4] == "-":
            mois.add(quand)
        sorte = _sorte_de_source(e)
        if sorte:
            sources.add(sorte)
    etats: dict[str, str] = {}
    for ev in lire(cfg):
        if ev.get("type") == "mutation" and ev.get("identifiant"):
            etats[str(ev["identifiant"])] = str(ev.get("statut") or "")
    return {"curiosite": sum(1 for n in par_sujet.values() if n >= 5), "profondeur": max(par_sujet.values(), default=0), "temps": len(mois),
            "sources": len(sources), "outils": outils, "relies": len(lobes.lister(cfg)),
            "ameliore": sum(1 for s in etats.values() if s in ("appliquee", "integree"))}


def jalons(cfg: Config) -> list[dict]:
    v, sortie = _valeurs(cfg), []
    for cle, titre, quoi, paliers in JALONS:
        n, paliers = v[cle], list(paliers)
        while n >= paliers[-1] and cle != "sources":  # il reste toujours un palier devant; seules les sortes de sources ont une fin
            paliers.append(paliers[-1] * 2)
        atteints = sum(1 for p in paliers if n >= p)
        sortie.append({"cle": cle, "titre": tl(titre), "quoi": tl(quoi), "valeur": n, "atteints": atteints, "paliers": paliers,
                       "depuis": paliers[atteints - 1] if atteints else 0, "prochain": paliers[atteints] if atteints < len(paliers) else None})
    return sortie


def bilan(cfg: Config) -> dict:
    total = sum(1 for _ in fiches_du_cerveau(cfg.cerveau))
    return {"stade": stade(total, seuils_stades(cfg)), "jalons": jalons(cfg)}


FAIT_GRANDIR = ("neurone", "outil_ia", "mutation")
_verrou_jalons = threading.Lock()


def annoncer(cfg: Config) -> list[dict]:
    """Inscrit les jalons franchis depuis la dernière fois. La première fois, sur un cerveau déjà grand : on retient où il en est, en
    silence. Un jalon n'est annoncé qu'une fois, même si des fiches sont retirées puis remises."""
    f = cfg.interne / "jalons.json"
    with _verrou_jalons:
        try:
            try:
                connus = json.loads(f.read_text(encoding="utf-8"))
                connus = connus if isinstance(connus, dict) else None
            except (OSError, json.JSONDecodeError):
                connus = None
            ici, sortie = jalons(cfg), []
            nouveaux = {j["cle"]: max(j["atteints"], int((connus or {}).get(j["cle"]) or 0)) for j in ici}
            if nouveaux == connus:
                return []
            remplacer(f, json.dumps(nouveaux))  # d'abord noté : un arrêt entre les deux se tait, il ne répète pas
            for j in ici if connus is not None else []:
                if j["atteints"] > int(connus.get(j["cle"]) or 0):
                    un, plusieurs = ANNONCES[j["cle"]]
                    quoi = tl(un) if j["depuis"] == 1 and un else tl(plusieurs, j["depuis"])
                    sortie.append(_ecrire(cfg, {"type": "jalon", "jalon": j["cle"], "palier": j["atteints"],
                                                "texte": t("Jalon « {0} » atteint : {1}", j["titre"], quoi)}))
            return sortie
        except Exception as e:  # un jalon n'empêche jamais d'apprendre
            logging.getLogger(__name__).warning("jalons : %s", e)
            return []
