"""Le cerveau vu comme un réseau : fiches = neurones, catégories = régions, liens = synapses.

Structure renvoyée au navigateur :
- un noyau (la cellule d'origine du cerveau) ;
- une région par catégorie qui contient au moins une fiche, reliée au noyau ;
- un neurone par fiche, relié à sa région ;
- des synapses entre fiches qui partagent au moins 2 mots-clés ou synonymes
  (au plus 6 par neurone, les plus fortes).
"""
from __future__ import annotations

import hashlib
import logging
import os
from pathlib import Path

from . import lobes
from .config import PALETTE, Config
from .fiches import lire_entete
from .langue import marquer as _t, t as tl
from .recherche import _liste, MOTS_VIDES, est_fiche, fiches_du_cerveau, normaliser

# Un cerveau grandit pendant des années (TASK-144). Les quatre premiers seuils sont ceux du premier jour : l'apparence du
# cerveau en dépend et ne change pas. Après le dernier, un niveau de plus à chaque nouvelle tranche : jamais de plafond.
SEUILS = [1, 10, 50, 200, 500, 1000, 2500, 5000, 10000, 25000]
SEUILS_DU_DEBUT = [1, 10, 50, 200]  # écrits dans les cerveaux créés avant : ils suivent la nouvelle échelle
NOMS_STADES = [_t("Cellule"), _t("Amas de neurones"), _t("Réseau"), _t("Jeune cerveau"), _t("Cerveau éveillé"), _t("Cerveau curieux"),
               _t("Cerveau actif"), _t("Cerveau cultivé"), _t("Cerveau savant"), _t("Cerveau mature"), _t("Grande bibliothèque")]  # traduits au rendu
MAX_SYNAPSES = 6
MIN_TERMES_COMMUNS = 2


# Sigles gardés en majuscules dans les noms de dossiers (« 05_DIY_HOME » → « DIY home »)
SIGLES = {"DIY", "VPN", "API", "USB", "GPS", "BBQ", "SQL", "CSS", "HTML", "IOS", "MCP", "LLM", "NAS", "ESP", "DNS", "SEO"}

PETITS_MOTS = {"ET", "DE", "DU", "LA", "LE", "EN", "AU", "OU", "OF", "IN", "TO", "ON", "AT", "OR", "A"}


def nom_affiche(dossier: str) -> str:
    """« 04_IA_TECHNOLOGIE » -> « IA technologie » ; « 06_SPORT_ENTRAINEMENT » -> « Sport entrainement »."""
    if dossier == "98_BOITE_A_OUTILS_IA":
        return tl("Boîte à outils IA")
    mots = dossier.split("_")
    if mots and mots[0].isdigit():
        mots = mots[1:]
    if not mots:
        return dossier
    sortie = [m if (len(m) <= 2 and m not in PETITS_MOTS) or m in SIGLES else m.lower() for m in mots]
    if sortie[0].islower():
        sortie[0] = sortie[0][:1].upper() + sortie[0][1:]
    return " ".join(sortie)


def couleur_region(nom: str, index: int) -> str:
    if index < len(PALETTE):
        return PALETTE[index]
    h = int(hashlib.sha1(nom.encode()).hexdigest(), 16)
    return PALETTE[h % len(PALETTE)]


def seuils_stades(cfg: Config) -> list[int]:
    """L'échelle du cerveau : la sienne si la personne l'a changée, sinon celle du programme."""
    v = cfg.data.get("visuel", {}).get("seuils_stades")
    propre = [int(s) for s in v if isinstance(s, (int, float)) and s > 0] if isinstance(v, list) else []
    return sorted(set(propre)) if propre and propre != SEUILS_DU_DEBUT else list(SEUILS)


def nom_stade(niveau: int) -> str:
    return tl(NOMS_STADES[max(0, min(niveau, len(NOMS_STADES) - 1))])


def stade(nb_fiches: int, seuils: list[int]) -> dict:
    niveau, depuis = 0, 0
    for s in seuils:
        if nb_fiches < s:
            return {"niveau": niveau, "nom": nom_stade(niveau), "fiches": nb_fiches, "depuis": depuis, "prochain_seuil": s, "prochain_nom": nom_stade(niveau + 1)}
        niveau, depuis = niveau + 1, s
    tranche = seuils[-1] if seuils else 1  # au-delà de l'échelle : un niveau de plus à chaque tranche
    tours = max(1, nb_fiches // tranche)
    niveau += tours - 1
    return {"niveau": niveau, "nom": nom_stade(niveau), "fiches": nb_fiches, "depuis": tours * tranche, "prochain_seuil": (tours + 1) * tranche,
            "prochain_nom": nom_stade(niveau + 1)}


def _termes(entete: dict) -> set[str]:
    bruts = _liste(entete.get("mots_cles")) + _liste(entete.get("aliases")) + _liste(entete.get("tags"))
    termes = set()
    for t in bruts:
        n = " ".join(normaliser(str(t)).replace("-", " ").split())
        if len(n) > 2:
            termes.add(n)
    return termes


def _mots(termes: set[str]) -> set[str]:
    return {m for t in termes for m in t.split() if len(m) >= 4 and m not in MOTS_VIDES}


_dernier_calcul: tuple = (None, [])  # (termes, réglages) → synapses : rien à refaire tant qu'aucun mot-clé ne change


def synapses(termes: dict[str, set[str]], maximum: int = MAX_SYNAPSES,
             minimum: float = MIN_TERMES_COMMUNS) -> list[dict]:
    """Liens entre neurones. Poids = termes communs + 0,5 par mot commun (« sauce soja » et
    « sauce teriyaki » partagent le mot « sauce »). Lien si poids >= 2 ; plafond par neurone.

    Seules les fiches qui partagent un terme ou un mot sont comparées (index inversé, TASK-113) : comparer toutes les
    paires prenait 10 s à 6000 fiches. Même résultat, dans le même ordre."""
    global _dernier_calcul
    cle = (maximum, minimum, {k: frozenset(v) for k, v in termes.items()})
    connu, resultat = _dernier_calcul
    if connu != cle:
        resultat = _calculer_synapses(termes, maximum, minimum)
        _dernier_calcul = (cle, resultat)
    return [{**x, "communs": list(x["communs"])} for x in resultat]


def _calculer_synapses(termes: dict[str, set[str]], maximum: int, minimum: float) -> list[dict]:
    ids = sorted(termes)
    mots = [_mots(termes[i]) for i in ids]
    par_terme: dict[str, list[int]] = {}
    par_mot: dict[str, list[int]] = {}
    par_poids: dict[int, list[tuple[int, int]]] = {}  # poids doublé (entier) → paires, déjà dans l'ordre des noms
    for b, nom in enumerate(ids):  # b croissant : les listes ne contiennent que des fiches déjà vues (a < b)
        compte: dict[int, int] = {}
        for t in termes[nom]:
            liste = par_terme.setdefault(t, [])
            for a in liste:
                compte[a] = compte.get(a, 0) + 2
            liste.append(b)
        for m in mots[b]:
            liste = par_mot.setdefault(m, [])
            for a in liste:
                compte[a] = compte.get(a, 0) + 1
            liste.append(b)
        for a, double in compte.items():
            if double >= 2 * minimum:
                par_poids.setdefault(double, []).append((a, b))
    degre = [0] * len(ids)
    gardes = []
    for double in sorted(par_poids, reverse=True):
        for a, b in sorted(par_poids[double]):
            if degre[a] >= maximum or degre[b] >= maximum:
                continue
            degre[a] += 1
            degre[b] += 1
            x, y = ids[a], ids[b]
            gardes.append({"source": x, "target": y, "poids": round(double / 2, 1),
                           "communs": sorted((termes[x] & termes[y]) | (mots[a] & mots[b]))[:5]})
    return gardes


EXT_APERCU = (".webp", ".png", ".jpg", ".jpeg")


def image_apercu(cerveau: Path, fiche: Path) -> str:
    """Première image de la fiche (img/<nom-de-la-fiche>/01.webp…), pour l'aperçu au survol. "" si aucune."""
    dossier = fiche.parent / "img" / fiche.stem
    if not dossier.is_dir():
        return ""
    images = sorted(p for p in dossier.iterdir() if p.suffix.lower() in EXT_APERCU and p.is_file())
    return images[0].relative_to(cerveau).as_posix() if images else ""


class _Memoire:
    """Entête, termes et image de chaque fiche, relus seulement quand la fiche (ou son dossier d'images) a changé.

    Rouvrir 1200 fiches à chaque affichage prenait plus d'une seconde sous Windows (TASK-130)."""

    def __init__(self):
        self._entetes: dict[str, tuple] = {}
        self._images: dict[str, tuple] = {}

    def entete(self, f: Path) -> tuple[dict, set[str]]:
        cle, s = str(f), f.stat()
        marque = (s.st_mtime_ns, s.st_size)
        connu = self._entetes.get(cle)
        if connu is None or connu[0] != marque:
            e, _ = lire_entete(f)
            connu = self._entetes[cle] = (marque, e, _termes(e))
        return connu[1], connu[2]

    def image(self, cerveau: Path, f: Path) -> str:
        cle = str(f)
        try:
            marque = (f.parent / "img" / f.stem).stat().st_mtime_ns  # ajouter ou retirer une image change la date du dossier
        except OSError:
            self._images.pop(cle, None)
            return ""
        connu = self._images.get(cle)
        if connu is None or connu[0] != marque:
            connu = self._images[cle] = (marque, image_apercu(cerveau, f))
        return connu[1]

    def garder(self, cerveau: Path, vues: set[str]) -> None:
        """Oublie les fiches de ce cerveau qui n'existent plus."""
        racine = str(cerveau) + os.sep
        for d in (self._entetes, self._images):
            for cle in [k for k in list(d) if k.startswith(racine) and k not in vues]:
                d.pop(cle, None)


_memoire = _Memoire()


def construire(cfg: Config) -> dict:
    cerveau = cfg.cerveau
    categories = cfg.categories
    ordre = {nom: i for i, nom in enumerate(categories)}
    neurones, termes, vues = [], {}, set()
    for f in fiches_du_cerveau(cerveau):
        e, mots = _memoire.entete(f)
        vues.add(str(f))
        rel = f.relative_to(cerveau).as_posix()
        cat = rel.split("/")[0]
        neurones.append({
            "id": rel,
            "image": _memoire.image(cerveau, f),
            "titre": str(e.get("titre") or f.stem),
            "categorie": cat,
            "type": str(e.get("type") or ""),
            "sous_categorie": str(e.get("sous_categorie") or "")[:40],
            "resume": str(e.get("resume") or ""),
            "date": str(e.get("date_ajout") or ""),
        })
        if e.get("type") == "element_ia":  # élément de la boîte à outils IA : son étage s'affiche
            neurones[-1].update(etat=str(e.get("etat") or "a_essayer"), genre_ia=str(e.get("genre") or ""),
                                alerte=bool(e.get("alerte")))
            if not neurones[-1]["sous_categorie"]:  # rangé par genre puis domaine dans le tableau des fiches (TASK-087)
                from .boite import LIBELLES, _genre
                dom = str(e.get("domaine") or f.parent.name)
                neurones[-1]["sous_categorie"] = f"{tl(LIBELLES[_genre(e.get('genre'))])} · {nom_affiche(dom)}"[:40]
        termes[rel] = mots
    _memoire.garder(cerveau, vues)

    liens = synapses(termes)
    degre: dict[str, int] = {}
    for s in liens:
        degre[s["source"]] = degre.get(s["source"], 0) + 1
        degre[s["target"]] = degre.get(s["target"], 0) + 1
    for n in neurones:
        n["degre"] = degre.get(n["id"], 0)

    compte: dict[str, int] = {}
    for n in neurones:
        compte[n["categorie"]] = compte.get(n["categorie"], 0) + 1
    regions = []
    for cat in sorted(compte, key=lambda c: (ordre.get(c, 999), c)):
        idx = ordre.get(cat, len(ordre) + len(regions))
        regions.append({
            "id": f"region:{cat}",
            "nom": cat,
            "libelle": nom_affiche(cat),
            "description": categories.get(cat, ""),
            "couleur": couleur_region(cat, idx),
            "fiches": compte[cat],
        })

    seuils = seuils_stades(cfg)
    from .atlas_identite import graine

    return {
        "atlas_graine": graine(cfg.interne),
        "noyau": {"id": "noyau", "titre": "Noyau"},
        "regions": regions,
        "neurones": neurones,
        "synapses": liens,
        "stade": stade(len(neurones), seuils),
        "lobes": lobes.resume_graphe(cfg),
    }


def entetes(cfg: Config):
    """(chemin, entête) de chaque fiche, relus seulement quand la fiche a changé."""
    for f in fiches_du_cerveau(cfg.cerveau):
        try:
            yield f.relative_to(cfg.cerveau).as_posix(), _memoire.entete(f)[0]
        except OSError:
            continue


def preparer(cfg: Config) -> None:
    """Lit les fiches d'avance, en arrière-plan au démarrage. Un échec n'empêche rien : `construire` refera le travail."""
    try:
        construire(cfg)
    except Exception as e:
        logging.getLogger(__name__).warning("lecture d'avance des fiches : %s", e)


def fiche_valide(cerveau: Path, chemin: str) -> Path | None:
    """Chemin relatif -> fichier de fiche, seulement s'il est bien une fiche DANS le cerveau."""
    try:
        racine = cerveau.resolve()
        f = (cerveau / chemin).resolve()
        rel = f.relative_to(racine)
    except (ValueError, OSError):
        return None
    if f.suffix.lower() != ".md" or not f.is_file():
        return None
    # mêmes règles que `fiches_du_cerveau`, sur ce seul chemin : avant, ouvrir UNE fiche relisait tout le cerveau
    # (et copier 1200 fiches sur un téléphone le relisait 1200 fois)
    return f if est_fiche(cerveau, rel.as_posix()) else None
