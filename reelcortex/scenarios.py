"""Évolution d'une catégorie : ce que l'usager a appris se voit dans une petite scène qui se construit.

Prototype : le camp de bushcraft (catégorie camping / plein air). Chaque étape (nœud, bâche, feu, abri…) se
débloque quand une fiche en parle; sa date est celle de la première fiche qui l'a débloquée, ce qui permet de
« rejouer » la construction du camp depuis le premier jour. Aucun appel à l'IA : on lit les titres, résumés,
mots-clés et sous-catégories des fiches.
"""
from __future__ import annotations

import re
import unicodedata

from .config import Config
from .fiches import lire_entete
from .langue import marquer as _t, t as tl
from .recherche import fiches_du_cerveau

# id, nom affiché, ce que fait le personnage, mots qui débloquent (sans accents, minuscules)
CAMPING = [
    ("noeud", _t("Les nœuds"), _t("Il tend une corde entre deux arbres."),
     ["noeud", "knot", "corde", "paracorde", "cordage", "brelage", "amarrage", "chaise", "cabestan", "rope"]),
    ("bache", _t("La bâche"), _t("La bâche se tend sur la corde : premier toit du camp."),
     ["bache", "tarp", "toile", "hamac", "poncho"]),
    ("feu", _t("Le feu"), _t("Il allume le feu de camp."),
     ["feu", "allumer", "allumage", "briquet", "ferro", "silex", "foyer", "braise", "amadou", "fire"]),
    ("bois", _t("Le bois et la hache"), _t("Il fend du bois : une pile se forme près du feu."),
     ["hache", "bois", "fendre", "batonnage", "scie", "couteau", "buche", "machette", "hachette", "wood", "axe", "saw", "knife"]),
    ("eau", _t("L'eau"), _t("Une marmite d'eau bout sur le feu."),
     ["eau", "filtr", "purif", "gourde", "bouillir", "potable", "source", "water", "boil"]),
    ("abri", _t("L'abri"), _t("Il construit un abri en branches."),
     ["abri", "cabane", "lean-to", "shelter", "bivouac", "tente", "lit de camp", "appentis", "tent"]),
    ("cuisine", _t("La cuisine au camp"), _t("Il cuisine sur le feu."),
     ["cuisson", "cuire", "bannique", "pain", "poele", "gamelle", "griller", "recette", "repas", "cooking", "cook", "meal"]),
    ("orientation", _t("S'orienter"), _t("Une boussole et une carte sur la souche."),
     ["orientation", "orienter", "boussole", "carte", "gps", "navigation", "nord", "etoile", "map", "compass"]),
    ("nuit", _t("La nuit en forêt"), _t("Une lanterne éclaire le camp."),
     ["lampe", "lanterne", "frontale", "nuit", "lumiere", "dormir", "sac de couchage", "lamp", "headlamp", "lantern", "night", "sleeping bag"]),
]
# Variantes : d'autres façons de faire une même compétence. Chacune ouvre un nouveau coin de la carte, où le campeur
# va marcher pour la construire (id, étape, nom, mots).
VARIANTES_CAMPING = [
    ("sous_terre", "abri", _t("Abri sous terre"), ["sous terre", "souterrain", "terrier", "dugout", "creuse", "creuser", "enterre"]),
    ("tipi", "abri", _t("Tipi"), ["wigwam", "abri tipi", "tente tipi", "tipi en toile", "tipi de toile", "tipi en ecorce"]),
    ("neige", "abri", _t("Abri de neige"), ["neige", "quinzee", "quinzhee", "igloo", "hiver"]),
    ("hamac", "abri", _t("Hamac"), ["hamac", "hammock"]),
    ("peche", "eau", _t("Coin de pêche"), ["peche", "pecher", "poisson", "canne", "hamecon", "fishing"]),
    ("piege", "cuisine", _t("Pièges"), ["piege", "collet", "trappe", "snare"]),
    ("fumoir", "cuisine", _t("Fumoir"), ["fumoir", "fumer", "fume", "sechage", "jerky", "pemmican"]),
]
# Façons : les différentes manières apprises de faire une même étape (clic sur l'objet dans le camp).
# Seules les façons vues dans une fiche apparaissent. (id, nom, mots)
FACONS_CAMPING = {
    "bache": [("a", _t("En A (tente)"), ["a-frame", "a frame", "en forme de a", "toit en a", "faitiere", "ridgeline", "ridge line"]),
              ("appentis", _t("En appentis"), ["appentis", "lean-to", "lean to", "un seul pan", "en pente"]),
              ("diamant", _t("En diamant"), ["diamant", "diamond"]),
              ("fermee", _t("Tente fermée"), ["pup tent", "tente canadienne", "tente fermee", "plow point", "adirondack", "baker"])],
    "feu": [("tipi", _t("En tipi"), ["tipi", "teepee"]),
            ("cabane", _t("En cabane de bûches"), ["cabane de buches", "log cabin", "en carre", "feu en cabane", "cabane en bois"]),
            ("etoile", _t("En étoile"), ["feu en etoile", "star fire", "en etoile"]),
            ("dakota", _t("Trou dakota"), ["dakota", "trou de feu", "feu enterre"]),
            ("suedois", _t("Bûche suédoise"), ["suedois", "suedoise", "swedish", "torche finlandaise"]),
            ("ferro", _t("Pierre à feu"), ["ferro", "pierre a feu", "firesteel", "magnesium"]),
            ("archet", _t("Archet / friction"), ["archet", "bow drill", "friction", "foret a main"])],
    "noeud": [("chaise", _t("Nœud de chaise"), ["chaise", "bowline"]),
              ("cabestan", _t("Cabestan"), ["cabestan", "clove hitch"]),
              ("tendeur", _t("Tendeur (taut-line)"), ["taut", "tendeur", "autobloquant"]),
              ("prusik", _t("Prusik"), ["prusik"]),
              ("camionneur", _t("Camionneur"), ["camionneur", "trucker"]),
              ("brelage", _t("Brelage"), ["brelage", "lashing", "amarrage"])],
    "eau": [("bouillir", _t("Faire bouillir"), ["bouillir", "ebullition"]),
            ("filtre", _t("Filtre"), ["filtre", "filtrer", "filtration", "paille"]),
            ("pastille", _t("Pastilles / chlore"), ["pastille", "comprime", "chlore", "javel"]),
            ("solaire", _t("Au soleil"), ["solaire", "sodis", "alambic"])],
    "bois": [("batonnage", _t("Bâtonnage"), ["batonnage", "batoning"]),
             ("plumes", _t("Bâton à plumes"), ["plume", "feather stick", "copeaux"]),
             ("scie", _t("À la scie"), ["scie", "saw"]),
             ("hache", _t("À la hache"), ["hache", "hachette", "axe"])],
    "abri": [("appentis", _t("Appentis de branches"), ["lean-to", "appentis"]),
             ("debris", _t("Hutte de débris"), ["debris", "feuilles mortes", "hutte"])],
    "cuisine": [("bannique", _t("Bannique"), ["bannique", "bannock", "pain"]),
                ("broche", _t("Sur broche"), ["broche", "brochette", "baton"]),
                ("papillote", _t("En papillote"), ["papillote", "papier alu", "aluminium"]),
                ("fonte", _t("Poêle en fonte"), ["fonte", "poele"])],
    "orientation": [("boussole", _t("Boussole"), ["boussole", "compass"]),
                    ("etoiles", _t("Les étoiles"), ["etoile polaire", "polaire", "etoiles"]),
                    ("soleil", _t("Le soleil"), ["soleil", "ombre", "montre"]),
                    ("carte", _t("Carte"), ["carte", "topographique"])],
    "nuit": [("frontale", _t("Lampe frontale"), ["frontale"]),
             ("lanterne", _t("Lanterne"), ["lanterne"]),
             ("couchage", _t("Sac de couchage"), ["sac de couchage", "dormir"])],
}
SCENARIOS = {"camping": CAMPING}
FACONS = {"camping": FACONS_CAMPING}
VARIANTES = {"camping": VARIANTES_CAMPING}
NIVEAUX = [_t("Débutant perdu en forêt"), _t("Campeur du dimanche"), _t("Coureur des bois"), _t("Trappeur"),
           _t("Maître du bois")]  # textes traduits au rendu


def _plat(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if unicodedata.category(c) != "Mn")


def scenario_de(categorie: str) -> str | None:
    c = _plat(categorie)
    if any(m in c for m in ("camping", "plein_air", "bushcraft", "survie", "plein air", "outdoor", "wilderness")):
        return "camping"
    return None


def evolution(cfg: Config, categorie: str) -> dict | None:
    nom = scenario_de(categorie)
    if not nom:
        return None
    fiches = []
    for f in fiches_du_cerveau(cfg.cerveau):
        rel = f.relative_to(cfg.cerveau).as_posix()
        if rel.split("/")[0] != categorie:
            continue
        e = lire_entete(f)[0]
        texte = _plat(" ".join(str(e.get(k) or "") for k in ("titre", "resume", "sous_categorie")) + " "
                      + " ".join(map(str, (e.get("mots_cles") or []) + (e.get("tags") or []))))
        fiches.append({"chemin": rel, "titre": str(e.get("titre") or f.stem), "date": str(e.get("date_ajout") or ""),
                       "texte": texte})
    fiches.sort(key=lambda x: (x["date"], x["chemin"]))
    etapes = []
    for ident, nom_etape, action, mots in SCENARIOS[nom]:
        motifs = [re.compile(r"(?<![a-z])" + re.escape(m)) for m in mots]
        trouvees = [x for x in fiches if any(p.search(x["texte"]) for p in motifs)]
        facons = []
        for fid, fnom, fmots in FACONS.get(nom, {}).get(ident, []):
            fm = [re.compile(r"(?<![a-z])" + re.escape(m)) for m in fmots]
            avec = [x for x in trouvees if any(p.search(x["texte"]) for p in fm)]
            if avec:
                facons.append({"id": fid, "nom": tl(fnom), "nb": len(avec), "date": avec[0]["date"],
                               "fiches": [x["chemin"] for x in avec[:30]]})
        facons.sort(key=lambda f: (f["date"], f["id"]))
        etapes.append({"id": ident, "nom": tl(nom_etape), "action": tl(action), "debloque": bool(trouvees), "facons": facons,
                       "date": trouvees[0]["date"] if trouvees else None,
                       "fiches": [{k: x[k] for k in ("chemin", "titre", "date")} for x in trouvees[:30]],
                       "nb": len(trouvees)})
    variantes = []
    for ident, etape, nom_v, mots in VARIANTES.get(nom, []):
        motifs = [re.compile(r"(?<![a-z])" + re.escape(m)) for m in mots]
        trouvees = [x for x in fiches if any(p.search(x["texte"]) for p in motifs)]
        if trouvees:
            variantes.append({"id": ident, "etape": etape, "nom": tl(nom_v), "date": trouvees[0]["date"], "nb": len(trouvees),
                              "fiches": [{k: x[k] for k in ("chemin", "titre", "date")} for x in trouvees[:30]]})
    variantes.sort(key=lambda v: (v["date"], v["id"]))
    faites = sum(e["debloque"] for e in etapes)
    niveau = min(len(NIVEAUX) - 1, faites * len(NIVEAUX) // (len(etapes) + 1))
    return {"scenario": nom, "categorie": categorie, "etapes": etapes, "variantes": variantes, "faites": faites, "total": len(etapes),
            "niveau": tl(NIVEAUX[niveau]), "fiches": len(fiches),
            "debut": fiches[0]["date"] if fiches else None}
