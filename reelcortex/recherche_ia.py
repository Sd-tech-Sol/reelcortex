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
from .recherche import MOTS_VIDES, Index, est_fiche, nettoyer_extrait, normaliser, separer_transcription

VIDES = MOTS_VIDES | set(
    "c d l m n s t y ai as ont ete etait etais suis es est sont etre il elle on nous tu me te lui moi toi quand ou "
    "cette cet mettons deja plus tres dit dire was is are did does do my i when where which who in at for and or".split())
MAX_MOTS = 12
VOISINAGE = 12
MAX_LUS = 3000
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
             par_chemin: bool, colonnes: str) -> list[dict]:
    """Tous les documents permis qui répondent à au moins un mot, du meilleur au moins bon. `colonnes` : les seules
    consultées (la transcription des vidéos n'en fait jamais partie, TASK-134)."""
    chemins = {rowid: chemin for rowid, chemin in db.execute(f"SELECT rowid, chemin FROM {table}") if permis(chemin)}
    if not chemins:
        return []
    morceaux = {r: re.findall(r"[^\W_]+", normaliser(c)) for r, c in chemins.items()} if par_chemin else {}
    total, trouve, somme, titres = len(chemins), {}, {}, {}
    poids_mots: dict[str, float] = {}
    for mot in mots:
        la = {}
        for rowid, x in db.execute(f"SELECT rowid, bm25({table}, {poids_bm25}) FROM {table} WHERE {table} MATCH ?",
                                   (f"{{{colonnes}}} : ({_expression(mot)})",)):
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
        for rowid, in db.execute(f"SELECT rowid FROM {table} WHERE {table} MATCH ?",
                                 (" OR ".join(f"{{{colonnes}}} : {x}" for x in _voisins(a, b).split(" OR ")),)):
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


def _sans_copies(lignes: list[dict], voulu: int, regrouper: bool, lire: Callable[[dict], str | None]) -> list[dict]:
    """Les `voulu` premiers. `lire` rend le texte ACTUEL du document, ou None s'il n'existe plus, n'est plus permis ou ne
    répond plus : il est alors écarté (TASK-134). `regrouper` (lobes) : un même texte n'y est qu'une fois, avec le compte
    de ses copies; on descend dans la liste jusqu'à avoir assez de textes DIFFÉRENTS."""
    vus, gardes = {}, []
    for i, r in enumerate(lignes[:MAX_LUS]):
        if len(gardes) >= voulu and (not regrouper or i >= voulu * 8):
            break
        corps = lire(r)
        if corps is None:
            continue
        cle = hashlib.sha1((" ".join(corps.split()) or PurePosixPath(r["chemin"]).name).encode("utf-8", "replace")).digest()
        if regrouper and cle in vus:
            vus[cle]["copies"] = vus[cle].get("copies", 0) + 1
            continue
        if len(gardes) >= voulu:
            continue
        vus[cle] = r
        r["texte"] = corps
        gardes.append(r)
    return gardes


def _position(texte: str, mots: list[str]) -> int:
    """Où commence le premier mot trouvé dans ce texte (normalisé, même longueur que l'original), ou -1."""
    trouves = []
    for mot in mots:
        formes, debut = _formes(mot)
        for f in formes:
            m = re.search(rf"(?<!\w){re.escape(f)}" + ("" if debut else r"(?!\w)"), texte)
            if m:
                trouves.append(m.start())
    return min(trouves, default=-1)


def _pareil(texte: str) -> str:
    """Normalisé caractère par caractère, pour garder les positions."""
    return "".join((normaliser(c) or " ")[0] for c in texte)


def _extrait(texte: str, mots: list[str]) -> str:
    """Un passage du texte actuel autour du premier mot trouvé; sinon le début."""
    texte = " ".join(texte.split())
    p = _position(_pareil(texte), mots)
    if p < 0:
        return texte[:200]
    d = max(0, p - 90)
    if d:
        d = texte.find(" ", d, p) + 1 or d
    return ("… " if d else "") + texte[d:d + 240].rsplit(" ", 1)[0] + (" …" if len(texte) > d + 240 else "")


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
            lignes = _classer(idx.db, "fiches", "0, 10.0, 5.0, 4.0, 1.0, 0, 0, 0", mots, lambda c: c.split("/")[0] in cats, False,
                              "titre mots questions corps")

            def lire_fiche(r: dict) -> str | None:
                if not est_fiche(cfg.cerveau, r["chemin"]):
                    return None
                try:
                    e, corps = lire_entete(cfg.cerveau / r["chemin"])
                except OSError:
                    return None
                r["entete"], corps = e, nettoyer_extrait(separer_transcription(corps)[0])
                tout = " ".join(map(str, (e.get("titre"), e.get("mots_cles"), e.get("aliases"), e.get("tags"), e.get("questions"), corps)))
                return corps if _position(_pareil(tout), mots) >= 0 else None
            trouves.append({"cerveau": cfg.cerveau.name, "documents": len(lignes)})
            gardes = _sans_copies(lignes, n, False, lire_fiche)
            for r in gardes:
                e = r["entete"]
                r["rendu"] = {"id": f"fiche:{r['chemin']}", "titre": e.get("titre") or Path(r["chemin"]).stem,
                              "sujet": r["chemin"].split("/")[0], "resume": str(e.get("resume") or ""),
                              "extrait": _extrait(r["texte"], mots)}
            sources.append(gardes)
        finally:
            idx.db.close()
    for l in lobes.lister(cfg):
        if l["id"] not in ids_lobes or not lobes._fichier_index(cfg, l["id"]).exists():
            continue
        db = lobes._base(cfg, l["id"])
        try:
            lignes = _classer(db, "textes", "0, 8.0, 1.0", mots, lambda c, i=l["id"]: permis(i, c), True, "titre corps")
            trouves.append({"cerveau": l["nom"], "documents": len(lignes)})
            gardes = _sans_copies(lignes, n, True, lambda r, l=l, db=db: lobes.texte_actuel(cfg, l, db, r["chemin"]))
            for r in gardes:
                titre = db.execute("SELECT titre FROM textes WHERE rowid = ?", (r["rowid"],)).fetchone()[0]
                r["rendu"] = {"id": f"lobe:{l['id']}:{r['chemin']}", "titre": titre, "sujet": l["nom"],
                              "dossier": r["chemin"].rpartition("/")[0],
                              "resume": "", "extrait": _extrait(r["texte"], mots)}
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

