"""Charte des mondes (TASK-047) : le catalogue DÉCRIT de tout ce qu'un monde peut contenir, et les règles que toute
proposition doit suivre — celles de nos mondes, et celles qu'on impose à l'IA de l'usager pour une nouvelle
catégorie. L'IA n'écrit jamais de code : une recette JSON, validée et corrigée ici. Le guide donné à l'IA est
GÉNÉRÉ à partir de ce catalogue : un objet ajouté ici est aussitôt connu de toutes les IA, avec ses règles.
"""
from __future__ import annotations

import re
import unicodedata

# objet → (lieu, gestes permis, description). lieu : « dedans », « dehors » ou « partout ».
OBJETS_INFO: dict[str, tuple[str, tuple[str, ...], str]] = {
    "plan_travail": ("dedans", ("couper", "dresser", "inspecter"), "plan de travail de cuisine avec planche et couteau"),
    "cuisiniere": ("dedans", ("remuer", "inspecter"), "cuisinière avec poêle et marmite"),
    "four": ("dedans", ("enfourner", "ouvrir", "inspecter"), "four de cuisine"),
    "evier": ("dedans", ("laver",), "évier d'intérieur avec robinet (jamais dehors)"),
    "frigo": ("dedans", ("ouvrir",), "réfrigérateur"),
    "table_dressage": ("dedans", ("dresser", "remuer"), "table où l'on dresse les assiettes"),
    "etagere_epices": ("dedans", ("inspecter",), "étagère à épices"),
    "banc_muscu": ("dedans", ("soulever",), "banc de musculation avec barre"),
    "tapis_course": ("dedans", ("courir",), "tapis de course"),
    "tapis_yoga": ("partout", ("etirer", "soulever"), "tapis de yoga ou d'exercice au sol"),
    "barre_traction": ("partout", ("tirer",), "barre de traction"),
    "kettlebells": ("partout", ("balancer", "soulever"), "kettlebells sur un support"),
    "coin_nutrition": ("dedans", ("boire",), "table avec shaker et fruits"),
    "sac_frappe": ("partout", ("frapper",), "sac de frappe suspendu"),
    "baie_serveurs": ("dedans", ("inspecter", "brancher"), "baie de serveurs aux voyants clignotants"),
    "bureau_ecrans": ("dedans", ("taper", "lire"), "bureau avec plusieurs écrans"),
    "poste_hacker": ("dedans", ("taper",), "poste sombre au code vert"),
    "mur_ecrans": ("dedans", ("inspecter", "presenter"), "mur d'écrans de surveillance"),
    "armoire_reseau": ("dedans", ("brancher", "inspecter"), "armoire réseau et câbles"),
    "robot": ("partout", ("presenter", "inspecter"), "petit robot"),
    "table": ("partout", ("ecrire", "lire", "inspecter", "compter"), "table de travail simple"),
    "etagere": ("dedans", ("lire", "inspecter"), "étagère de livres ou d'objets"),
    "ecran": ("dedans", ("taper", "lire"), "écran sur une table"),
    "machine": ("dedans", ("inspecter", "brancher"), "machine ou appareil (imprimante 3D, instrument)"),
    "plante": ("partout", ("arroser", "inspecter"), "plante en pot"),
    "etabli": ("partout", ("marteler", "inspecter"), "établi avec outils"),
    "tableau": ("dedans", ("ecrire", "presenter"), "tableau blanc"),
    "fauteuil": ("dedans", ("lire", "boire"), "fauteuil confortable"),
    "feu_camp": ("dehors", ("remuer",), "feu de camp entouré de pierres"),
    "tente": ("dehors", ("marteler",), "tente"),
    "arbre": ("dehors", ("marteler", "couper"), "sapin avec souche"),
    "chevalet": ("partout", ("peindre",), "chevalet de peintre"),
    "micro": ("dedans", ("chanter",), "micro de studio"),
    "coffre": ("partout", ("ouvrir", "compter"), "coffre"),
    "ruisseau": ("dehors", ("puiser", "laver"), "ruisseau avec cailloux, gourde et filtre (l'eau dehors)"),
    "souche_carte": ("dehors", ("lire",), "carte et boussole posées sur une souche"),
    "billot": ("dehors", ("marteler", "couper"), "billot, hache et bûches cordées"),
    "marmite_feu": ("dehors", ("remuer",), "chaudron sur trépied au-dessus du feu"),
    "corde_noeuds": ("dehors", ("nouer",), "corde tendue entre deux arbres, bâche"),
    "canne_peche": ("dehors", ("pecher",), "canne à pêche au bord de l'eau, rocher"),
    "trousse": ("partout", ("ouvrir",), "trousse de premiers soins"),
    "bac_compost": ("dehors", ("balancer", "ouvrir"), "bac à compost en bois et fourche"),
    "arbre_fruitier": ("dehors", ("couper", "inspecter"), "arbre fruitier avec panier"),
    "carre_potager": ("dehors", ("arroser", "inspecter"), "carré potager surélevé avec légumes et arrosoir"),
}
GESTES_INFO: dict[str, str] = {
    "couper": "couper ou émincer", "remuer": "remuer, attiser", "enfourner": "enfourner", "laver": "laver, rincer",
    "ouvrir": "ouvrir une porte ou un couvercle", "dresser": "disposer avec soin", "soulever": "soulever une charge",
    "courir": "courir", "etirer": "s'étirer", "tirer": "se hisser à une barre", "balancer": "balancer un poids, retourner",
    "boire": "boire", "frapper": "frapper", "taper": "taper au clavier", "inspecter": "examiner",
    "brancher": "brancher, réparer à genoux", "lire": "lire", "ecrire": "écrire", "arroser": "arroser",
    "marteler": "marteler, fendre", "presenter": "présenter, montrer", "peindre": "peindre", "chanter": "chanter",
    "compter": "compter", "puiser": "s'accroupir pour puiser de l'eau", "pecher": "pêcher à la ligne",
    "nouer": "faire un nœud",
}
# BrainCraft : matériaux (blocs) et genres de bâtiments que le monde à blocs sait construire
BLOCS = ("planches", "planches_sombres", "rondin", "brique", "pierre", "pierre_taillee", "verre", "tuile", "laine",
         "sable", "gravier", "neige", "neon", "lanterne", "terre")
GENRES_BATIMENT = {"peche": "cabane de pêche sur pilotis", "camping": "cabane en rondins, feu, tente, lac",
                   "cuisine": "maison de briques, cheminée, potager", "cyber": "tour de pierre et néons",
                   "labo": "labo de verre", "arene": "arène de sport", "serre": "serre de jardin",
                   "atelier": "atelier en planches", "maison": "maison"}
REGLES = [
    "Un monde « dehors » (forêt, jardin, plage, montagne) n'utilise aucun objet « dedans » (pas d'évier, de frigo, "
    "de bureau à écrans); un monde « dedans » n'utilise aucun objet « dehors » (pas de feu de camp, de ruisseau).",
    "Chaque poste a un geste permis pour son objet (liste ci-dessous).",
    "4 à 9 postes, chacun lié à un vrai thème qui revient dans les fiches; ses mots-clés apparaissent dans les fiches.",
    "Couleurs en #rrggbb, lisibles (sol, murs, accent; haut, bas, chapeau du personnage).",
    "Aucune marque, aucun personnage, nom, logo ou élément d'un jeu, d'un film ou d'une œuvre existants.",
    "Noms et actions dans la langue de l'usager; mots-clés dans la langue des fiches.",
    "Le bâtiment BrainCraft suit le sujet : un genre de la liste et des matériaux de la liste.",
]


def _plat(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(s).lower()) if not unicodedata.combining(c))


def lieu_permis(lieu_objet: str, dehors: bool) -> bool:
    return lieu_objet == "partout" or lieu_objet == ("dehors" if dehors else "dedans")


def guide(objets: list[str] | None = None) -> str:
    """Le guide donné à l'IA : règles, puis le catalogue complet, généré à partir de ce module."""
    objets = objets or list(OBJETS_INFO)
    l = ["RÈGLES (obligatoires) :"] + [f"- {r}" for r in REGLES]
    l.append("OBJETS (nom — lieu — gestes permis — ce que c'est) :")
    l += [f"- {o} — {OBJETS_INFO[o][0]} — {', '.join(OBJETS_INFO[o][1])} — {OBJETS_INFO[o][2]}" for o in objets if o in OBJETS_INFO]
    l.append("GESTES : " + "; ".join(f"{g} ({d})" for g, d in GESTES_INFO.items()))
    l.append("BÂTIMENTS BrainCraft (genre — style) : " + "; ".join(f"{g} ({d})" for g, d in GENRES_BATIMENT.items()))
    l.append("MATÉRIAUX BrainCraft : " + ", ".join(BLOCS))
    return "\n".join(l)


def corriger_poste(p: dict, dehors: bool) -> tuple[dict | None, list[str]]:
    """Applique les règles à un poste : objet du bon lieu, geste permis. None si rien ne convient."""
    notes = []
    objet = p.get("objet")
    if objet not in OBJETS_INFO:
        objet = "table"
        notes.append("objet inconnu → table")
    lieu, gestes, _ = OBJETS_INFO[objet]
    if not lieu_permis(lieu, dehors):
        remplace = {"evier": "ruisseau", "table": "souche_carte", "etagere": "souche_carte", "frigo": "coffre",
                    "cuisiniere": "marmite_feu", "four": "marmite_feu", "feu_camp": "cuisiniere", "ruisseau": "evier",
                    "souche_carte": "table", "marmite_feu": "cuisiniere", "billot": "etabli", "tente": "fauteuil",
                    "arbre": "plante", "arbre_fruitier": "plante", "bac_compost": "coffre", "corde_noeuds": "table",
                    "canne_peche": "table", "bureau_ecrans": "souche_carte", "ecran": "souche_carte",
                    "tableau": "souche_carte", "fauteuil": "souche_carte", "micro": "table",
                    "machine": "etabli", "baie_serveurs": "coffre", "poste_hacker": "souche_carte",
                    "mur_ecrans": "souche_carte", "armoire_reseau": "coffre", "banc_muscu": "tapis_yoga",
                    "tapis_course": "tapis_yoga", "coin_nutrition": "table", "plan_travail": "table",
                    "table_dressage": "table", "etagere_epices": "table"}.get(objet)
        if remplace and lieu_permis(OBJETS_INFO[remplace][0], dehors):
            notes.append(f"{objet} ne va pas {'dehors' if dehors else 'dedans'} → {remplace}")
            objet = remplace
            lieu, gestes, _ = OBJETS_INFO[objet]
        else:
            return None, [f"{objet} ne va pas {'dehors' if dehors else 'dedans'} : poste retiré"]
    geste = p.get("geste") if p.get("geste") in gestes else ("inspecter" if "inspecter" in gestes else gestes[0])
    if geste != p.get("geste"):
        notes.append(f"geste {p.get('geste')} → {geste} pour {objet}")
    return {**p, "objet": objet, "geste": geste}, notes


def mots_presents(mots: list[str], textes: list[str]) -> list[str]:
    """Garde les mots-clés qui apparaissent vraiment dans les fiches (début de mot, sans accents)."""
    if not textes:
        return mots
    corps = " ".join(_plat(t) for t in textes)
    return [m for m in mots if re.search(r"(?<![a-z])" + re.escape(_plat(m)), corps)]


def batiment(rep) -> dict | None:
    """La partie BrainCraft d'une recette, bornée au catalogue."""
    if not isinstance(rep, dict):
        return None
    out = {}
    if rep.get("genre") in GENRES_BATIMENT:
        out["genre"] = rep["genre"]
    for k in ("mur", "toit", "coin", "sol"):
        if rep.get(k) in BLOCS:
            out[k] = rep[k]
    return out or None


if __name__ == "__main__":  # python -m reelcortex.charte : régénère docs/CHARTE_MONDES.md
    from pathlib import Path

    from . import mondes
    doc = Path(__file__).resolve().parent.parent / "docs" / "CHARTE_MONDES.md"
    tete = doc.read_text(encoding="utf-8").split("```text")[0] if doc.is_file() else "# Charte des mondes\n\n"
    doc.write_text(tete + "```text\n" + guide(mondes.OBJETS) + "\n```\n", encoding="utf-8")
