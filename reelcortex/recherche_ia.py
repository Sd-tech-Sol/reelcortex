"""Recherche pour les IA branchées (TASK-110) : une seule liste, juste, à travers le cerveau et ses lobes partagés.

Pourquoi pas les recherches existantes : `Index.chercher` et `lobes.chercher` classent chacune leur propre index, et
leurs scores ne se comparent pas. Mises bout à bout, les fiches du cerveau prenaient toutes les places. Ici :
- chaque mot de la question pèse selon sa rareté dans la source; un document vaut surtout par la PART de la question
  qu'il couvre (comparable d'une source à l'autre), puis par la proximité des mots entre eux (un gros export où ils
  sont éparpillés passe après une note qui les réunit), leur présence dans le titre, et son score BM25;
- un mot court est cherché en entier (« cour » ne ramène pas « courriel »), un mot long par son début;
- les noms de dossiers et de fichiers d'un lobe comptent aussi;
- fichiers techniques, archives et copies passent après les vrais documents, sans être cachés;
- chaque source qui répond aussi bien que les autres garde des places; le compte par source est toujours rendu.

Ce module ne décide pas de ce qui est partagé : il reçoit les catégories et la règle `permis` de `partage_ia`, et ce
qui n'est pas permis n'entre ni dans les résultats, ni dans les comptes.
"""
from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path, PurePosixPath
from typing import Callable

from . import lobes
from .config import Config
from .fiches import lire_entete
from .recherche import MOTS_VIDES, Index, nettoyer_extrait, normaliser

VIDES = MOTS_VIDES | set(
    "c d l m n s t y ai as ont ete etait etais suis es est sont etre il elle on nous tu me te lui moi toi quand ou "
    "cette cet mettons deja plus tres dit dire was is are did does do my i when where which who in at for and or".split())
MAX_MOTS = 12
VOISINAGE = 12
TECHNIQUES = {".py", ".js", ".ts", ".json", ".jsonl", ".csv", ".tsv", ".log", ".ps1", ".psm1", ".cmd", ".bat", ".sh",
              ".xml", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".css", ".sql"}
_DOSSIER_SECOND = re.compile(r"^(archives?|backups?|sauvegardes?|tmp|temp|cache|logs?|manifests?|exports?|node_modules)$")
POIDS_TECHNIQUE, POIDS_SECOND = 0.55, 0.6


def mots_de(requete: str) -> list[str]:
    tous = list(dict.fromkeys(m for m in re.findall(r"\w+", normaliser(requete)) if m.strip("_")))
    utiles = [m for m in tous if m not in VIDES and (len(m) > 1 or m.isdigit())]
    return (utiles or tous)[:MAX_MOTS]


def _formes(mot: str) -> tuple[list[str], bool]:
    """(formes à chercher, début de mot?) Court ou chiffre : mot entier et ses pluriels. Long : par son début."""
    racine = mot[:-1] if len(mot) > 3 and mot[-1] in "sx" else mot
    if mot.isdigit():
        return [mot], False
    if len(racine) <= 4:
        return list(dict.fromkeys([mot, racine, racine + "s", racine + "x"])), False
    return [racine], True


def _expression(mot: str) -> str:
    formes, debut = _formes(mot)
    return " OR ".join(f'"{f}"' + ("*" if debut else "") for f in formes)


def _voisins(a: str, b: str) -> str:
    """Les deux mots à VOISINAGE mots au plus l'un de l'autre, dans n'importe quel ordre."""
    fa, da = _formes(a)
    fb, db = _formes(b)
    return " OR ".join(f'NEAR("{x}"{"*" if da else ""} "{y}"{"*" if db else ""}, {VOISINAGE})' for x in fa for y in fb)


def _dans_chemin(mot: str, morceaux: list[str]) -> bool:
    formes, debut = _formes(mot.strip("_"))
    if "_" in mot:
        return mot.strip("_") in "_".join(morceaux)
    return any(m.startswith(f) if debut else m == f for f in formes for m in morceaux)


def _poids_document(chemin: str, mots: list[str]) -> float:
    p = PurePosixPath(chemin)
    poids = POIDS_TECHNIQUE if p.suffix.lower() in TECHNIQUES else 1.0
    for d in p.parts[:-1]:
        if any(_DOSSIER_SECOND.match(m) for m in re.split(r"[\W_]+", normaliser(d)) if m):
            if not any(_dans_chemin(m, re.split(r"[\W_]+", normaliser(d))) for m in mots):  # demandé par son nom
                return poids * POIDS_SECOND
    return poids


def _classer(db, table: str, poids_bm25: str, mots: list[str], permis: Callable[[str], bool],
             par_chemin: bool) -> list[dict]:
    """Tous les documents permis qui répondent à au moins un mot, du meilleur au moins bon."""
    chemins = {rowid: chemin for rowid, chemin in db.execute(f"SELECT rowid, chemin FROM {table}") if permis(chemin)}
    if not chemins:
        return []
    morceaux = {r: re.findall(r"[^\W_]+", normaliser(c)) for r, c in chemins.items()} if par_chemin else {}
    total, trouve, somme, titres = len(chemins), {}, {}, {}
    poids_mots: dict[str, float] = {}
    for mot in mots:
        la = {}
        for rowid, x in db.execute(f"SELECT rowid, bm25({table}, {poids_bm25}) FROM {table} WHERE {table} MATCH ?",
                                   (_expression(mot),)):
            if rowid in chemins:
                la[rowid] = max(0.0, -x)
        au_titre = {rowid for rowid, in db.execute(f"SELECT rowid FROM {table} WHERE {table} MATCH ?",
                                                   (f"titre : ({_expression(mot)})",))}
        for rowid, m in morceaux.items():
            if _dans_chemin(mot, m):
                la.setdefault(rowid, 0.0)
                au_titre.add(rowid)
        poids_mots[mot] = math.log(1 + total / max(1, len(la)))
        for rowid, x in la.items():
            trouve.setdefault(rowid, set()).add(mot)
            somme[rowid] = somme.get(rowid, 0.0) + x
        for rowid in au_titre:
            titres[rowid] = titres.get(rowid, 0.0) + poids_mots[mot]
    if not trouve:
        return []
    paires = [(a, b) for i, a in enumerate(mots) for b in mots[i + 1:i + 4]]
    proches: dict[int, float] = {}
    for a, b in paires:
        for rowid, in db.execute(f"SELECT rowid FROM {table} WHERE {table} MATCH ?", (_voisins(a, b),)):
            proches[rowid] = proches.get(rowid, 0.0) + poids_mots[a] * poids_mots[b]
    toutes = sum(poids_mots[a] * poids_mots[b] for a, b in paires)
    entier, meilleur = sum(poids_mots.values()), max(somme.values()) or 1.0
    sortie = []
    for rowid, m in trouve.items():
        couvert = sum(poids_mots[x] for x in m) / entier
        proche = proches.get(rowid, 0.0) / toutes if paires else 1.0
        note = (couvert ** 2 * (0.3 + 0.3 * somme[rowid] / meilleur + 0.4 * proche)
                * (1 + 0.5 * titres.get(rowid, 0.0) / entier) * _poids_document(chemins[rowid], mots))
        sortie.append({"rowid": rowid, "chemin": chemins[rowid], "couvert": couvert, "note": note})
    sortie.sort(key=lambda r: (-r["note"], r["chemin"]))
    return sortie


def _sans_copies(db, table: str, lignes: list[dict], voulu: int, regrouper: bool) -> list[dict]:
    """Les `voulu` premiers. `regrouper` (lobes) : un même texte n'y est qu'une fois, avec le compte de ses copies."""
    vus, gardes = {}, []
    for r in lignes[:voulu * 8 if regrouper else voulu]:
        corps = db.execute(f"SELECT corps FROM {table} WHERE rowid = ?", (r["rowid"],)).fetchone()[0] or ""
        cle = hashlib.sha1((" ".join(corps.split()) or PurePosixPath(r["chemin"]).name).encode("utf-8", "replace")).digest()
        if regrouper and cle in vus:
            vus[cle]["copies"] = vus[cle].get("copies", 0) + 1
            continue
        if len(gardes) >= voulu:
            continue
        vus[cle] = r
        r["debut"] = " ".join(corps[:400].split())[:200]
        gardes.append(r)
    return gardes


def _extrait(db, table: str, colonne: int, mots: list[str], r: dict) -> str:
    x = db.execute(f"SELECT snippet({table}, {colonne}, '', '', ' … ', 28) FROM {table} WHERE {table} MATCH ? AND rowid = ?",
                   (" OR ".join(_expression(m) for m in mots), r["rowid"])).fetchone()
    return " ".join((x[0] if x and x[0] else r["debut"]).split())


def rechercher(cfg: Config, requete: str, n: int, categories: list[str], ids_lobes: list[str],
               permis: Callable[[str, str], bool]) -> dict:
    """{"resultats": [...], "trouves": [{"cerveau", "documents"}]} dans les catégories et les lobes donnés."""
    mots, sources, trouves = mots_de(requete), [], []
    if not mots:
        return {"resultats": [], "trouves": []}
    if categories:
        idx = Index(cfg.interne / "index.sqlite")
        try:
            cats = set(categories)
            lignes = _classer(idx.db, "fiches", "0, 10.0, 5.0, 4.0, 1.0", mots, lambda c: c.split("/")[0] in cats, False)
            trouves.append({"cerveau": cfg.cerveau.name, "documents": len(lignes)})
            gardes = _sans_copies(idx.db, "fiches", lignes, n, False)
            for r in gardes:
                e = _entete(cfg.cerveau / r["chemin"])
                r["rendu"] = {"id": f"fiche:{r['chemin']}", "titre": e.get("titre") or Path(r["chemin"]).stem,
                              "sujet": r["chemin"].split("/")[0], "resume": str(e.get("resume") or ""),
                              "extrait": nettoyer_extrait(_extrait(idx.db, "fiches", 4, mots, r))}
            sources.append(gardes)
        finally:
            idx.db.close()
    for l in lobes.lister(cfg):
        if l["id"] not in ids_lobes or not lobes._fichier_index(cfg, l["id"]).exists():
            continue
        db = lobes._base(cfg, l["id"])
        try:
            lignes = _classer(db, "textes", "0, 8.0, 1.0", mots, lambda c, i=l["id"]: permis(i, c), True)
            trouves.append({"cerveau": l["nom"], "documents": len(lignes)})
            gardes = _sans_copies(db, "textes", lignes, n, True)
            for r in gardes:
                titre = db.execute("SELECT titre FROM textes WHERE rowid = ?", (r["rowid"],)).fetchone()[0]
                r["rendu"] = {"id": f"lobe:{l['id']}:{r['chemin']}", "titre": titre, "sujet": l["nom"],
                              "dossier": r["chemin"].rpartition("/")[0],
                              "resume": "", "extrait": _extrait(db, "textes", 2, mots, r)}
            sources.append(gardes)
        finally:
            db.close()
    choisis = _partager_les_places([s for s in sources if s], n)
    return {"resultats": [dict(r["rendu"], **({"copies": r["copies"]} if r.get("copies") else {})) for r in choisis],
            "trouves": trouves}


def _partager_les_places(sources: list[list[dict]], n: int) -> list[dict]:
    """Les meilleurs, toutes sources confondues. Une source dont le meilleur document couvre presque autant la question
    que le meilleur de tous garde au moins un cinquième des places (au moins une)."""
    if not sources:
        return []
    sommet = max(s[0]["couvert"] for s in sources)
    reserves = []
    for s in sources:
        if s[0]["couvert"] >= 0.7 * sommet:
            reserves += s[:max(1, n // 5)]
    reserves = sorted(reserves, key=lambda r: -r["note"])[:n]
    pris = {id(r) for r in reserves}
    reste = sorted((r for s in sources for r in s if id(r) not in pris), key=lambda r: -r["note"])
    return sorted(reserves + reste[:n - len(reserves)], key=lambda r: -r["note"])


def _entete(f: Path) -> dict:
    try:
        return lire_entete(f)[0]
    except OSError:
        return {}
