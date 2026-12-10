"""Mots anglais des mondes : choix automatique du monde et des postes quand catégories et fiches sont en anglais.

Ajoutés aux listes françaises de `mondes.py` au chargement (module séparé : branchement minimal dans mondes.py).
"""
from __future__ import annotations

# Préfixes de 4 lettres ou plus en général, choisis pour ne pas attraper de mots français voisins (« jar » attraperait « jardin »).
AUTO_EN = {
    "cuisine": ["cook", "recipe", "kitchen", "baking"], "gym": ["workout", "training"],
    "serveurs": ["security", "network", "ai tool"], "labo": ["technolog", "artificial", "health"],
    "foret": ["outdoor", "hiking", "survival", "hunting"], "peche": ["fishing", "angling"], "atelier": ["repair", "home", "woodwork"],
    "jardin": ["garden"], "bureau": ["career", "money", "job"], "studio": ["music"],
}
POSTES_EN = {
    "cuisine": {"decoupe": ["chop", "slice", "knife", "dice", "peel", "mince"],
                "cuisson": ["skillet", "frying", "stir-fry", "stir fry", "sear", "saute"],
                "mijoter": ["soup", "stew", "broth", "simmer"], "four": ["oven", "roast", "bake", "baking", "casserole"],
                "patisserie": ["cake", "cookie", "pastry", "dough", "bread", "chocolate", "whisk"],
                "epices": ["spice", "seasoning", "herb", "flavor", "dressing"],
                "conservation": ["fridge", "freez", "leftover", "canning", "mason jar", "pickl"],
                "dressage": ["plating", "garnish", "serving"]},
    "peche": {"lancer": ["cast", "rod", "reel", "fly fishing", "line"], "noeuds": ["knot", "hook", "leader", "swivel"],
              "appats": ["lure", "bait", "worm", "spoon", "jig"], "especes": ["fish", "trout", "walleye", "pike", "bass", "salmon"],
              "prise": ["fillet", "clean", "scale"], "cuisson": ["grill", "cook", "pan"], "spots": ["spot", "map", "depth", "current", "weather", "lake", "river"],
              "regles": ["license", "regulation", "limit", "safety", "life jacket"]},
    "foret": {"feu": ["fire", "ember", "tinder", "kindling", "ferro"], "abri": ["shelter", "tent", "tarp", "hammock"],
              "bois": ["axe", "saw", "knife", "wood", "baton"], "eau": ["water", "filter", "bottle"],
              "orientation": ["map", "compass", "navigat"], "cuisine": ["cook", "meal", "bannock"]},
    "serveurs": {"intrusion": ["attack", "scam"], "defense": ["malware", "detect", "update", "patch"],
                 "reseau": ["network", "router", "wi-fi"], "serveurs": ["server", "self-host", "home lab"],
                 "code": ["command", "shell"], "donnees": ["encrypt", "privacy", "passkey", "authenticat", "data"],
                 "forensique": ["investigat"], "ia": ["artificial intelligence", "chatbot", "automat"]},
    "labo": {"experiences": ["experiment", "measur"], "calculs": ["formula", "statistic", "model"],
             "ia": ["prompt", "chatbot", "ollama", "artificial", "whisper", "transcri"],
             "lecture": ["study", "paper", "research", "book", "reading"],
             "ecran": ["software", "tool", "spreadsheet", "extension"], "plantes": ["plant", "biology", "health"]},
    "atelier": {"bois": ["wood", "saw", "plank", "furniture", "lumber"],
                "reparer": ["repair", "fix", "leak", "electric", "wire", "solder"],
                "outils": ["tool", "drill", "screwdriver", "wrench"], "plans": ["measur", "layout", "renovat"],
                "imprimante": ["printer"], "peinture": ["paint", "finish", "stain", "varnish", "caulk"]},
}


def etendre(auto: list, types: dict) -> list:
    """Ajoute les mots anglais aux postes de `types` (sur place) et renvoie la liste AUTO complétée."""
    for ident, mots in POSTES_EN.items():
        for poste in types.get(ident, {}).get("postes", []):
            ajout = [m for m in mots.get(poste["id"], []) if m not in poste["mots"]]
            poste["mots"] = poste["mots"] + ajout
    return [(ident, mots + [m for m in AUTO_EN.get(ident, []) if m not in mots]) for ident, mots in auto]
