"""Mondes : chaque catégorie a sa pièce, à son image (une cuisine pour les recettes, un gym pour l'entraînement,
une salle de serveurs pour l'informatique…). Chaque poste de la pièce correspond à ce que tes fiches enseignent;
le personnage va au poste et fait le geste. Tout est personnalisable : type de monde, couleurs, personnage, et
l'IA peut proposer un monde sur mesure pour une catégorie (elle propose, tu décides).

Aucun appel à l'IA pour classer : on lit les titres, résumés, mots-clés et sous-catégories des fiches (comme le
camp de `scenarios.py`). Les réglages vont dans `.s2b/mondes.json`; les fiches ne sont jamais modifiées.
"""
from __future__ import annotations

import json
import re
import tempfile
import time
import unicodedata
from pathlib import Path

from . import charte
from .config import Config
from .fiches import lire_entete
from .langue import langue_ia, marquer as _t, t as tl
from .recherche import fiches_du_cerveau

MIN_POSTES, MAX_POSTES = 4, 9  # bornes de la charte des mondes (docs/CHARTE_MONDES.md)

# Ce que le moteur 3D sait dessiner et animer (l'IA ne peut choisir que dans ces listes).
OBJETS = [
    # cuisine
    "plan_travail", "cuisiniere", "four", "evier", "frigo", "table_dressage", "etagere_epices",
    # gym
    "banc_muscu", "tapis_course", "tapis_yoga", "barre_traction", "kettlebells", "coin_nutrition", "sac_frappe",
    # informatique
    "baie_serveurs", "bureau_ecrans", "poste_hacker", "mur_ecrans", "armoire_reseau", "robot",
    # général
    "table", "etagere", "ecran", "machine", "plante", "etabli", "tableau", "fauteuil", "feu_camp", "tente", "arbre",
    "chevalet", "micro", "coffre",
    # dehors (TASK-039)
    "ruisseau", "souche_carte", "billot", "marmite_feu", "corde_noeuds", "canne_peche", "trousse", "bac_compost",
    "arbre_fruitier", "carre_potager",
]
GESTES = ["couper", "remuer", "enfourner", "laver", "ouvrir", "dresser", "soulever", "courir", "etirer", "tirer",
          "balancer", "boire", "frapper", "taper", "inspecter", "brancher", "lire", "ecrire", "arroser", "marteler",
          "presenter", "peindre", "chanter", "compter", "puiser", "pecher", "nouer"]
TENUES = ["chef", "sportif", "hacker", "scientifique", "jardinier", "campeur", "employe", "artisan", "artiste"]
# Noms affichés des tenues (les identifiants ci-dessus ne changent jamais); traduits au rendu.
NOMS_TENUES = {"chef": _t("Chef"), "sportif": _t("Sportif"), "hacker": _t("Hacker"), "scientifique": _t("Scientifique"),
               "jardinier": _t("Jardinier"), "campeur": _t("Campeur"), "employe": _t("Employé"),
               "artisan": _t("Artisan"), "artiste": _t("Artiste")}


def _p(ident, nom, objet, geste, action, mots):
    return {"id": ident, "nom": nom, "objet": objet, "geste": geste, "action": action, "mots": mots}


# Mondes de base. decor : sol, murs, accent; ext = extérieur (pas de murs, ciel).
TYPES: dict[str, dict] = {
    "cuisine": {
        "nom": _t("Cuisine"), "icone": "🍳", "tenue": "chef", "nom_perso": _t("Le chef"),
        "decor": {"sol": "#b9a384", "murs": "#efe8dc", "accent": "#d9663b"},
        "perso": {"haut": "#f5f5f2", "bas": "#2b2f3a", "chapeau": "#ffffff"},
        "niveaux": [_t("Commis"), _t("Cuisinier"), _t("Chef de partie"), _t("Sous-chef"), _t("Chef étoilé")],
        "postes": [
            _p("decoupe", _t("La découpe"), "plan_travail", "couper", _t("Il émince sur la planche."),
               ["couper", "coupe", "couteau", "emincer", "hacher", "trancher", "julienne", "brunoise", "decoupe", "eplucher"]),
            _p("cuisson", _t("À la poêle"), "cuisiniere", "remuer", _t("Il fait sauter dans la poêle."),
               ["poele", "sauter", "frire", "friture", "griller", "saisir", "cuisson", "wok", "revenir", "dorer"]),
            _p("mijoter", _t("Soupes et sauces"), "cuisiniere", "remuer", _t("Il remue la marmite qui mijote."),
               ["soupe", "sauce", "bouillon", "mijoter", "potage", "ragout", "chili", "mijote", "fond de"]),
            _p("four", _t("Au four"), "four", "enfourner", _t("Il enfourne le plat."),
               ["four", "rotir", "roti", "gratin", "lasagne", "pizza", "cuire au four", "air fryer", "friteuse a air"]),
            _p("patisserie", _t("Pâtisserie"), "table_dressage", "remuer", _t("Il fouette la pâte."),
               ["gateau", "patisserie", "biscuit", "muffin", "pate", "dessert", "chocolat", "fouet", "pain", "brownie", "tarte"]),
            _p("epices", _t("Épices et saveurs"), "etagere_epices", "inspecter", _t("Il choisit ses épices."),
               ["epice", "assaisonn", "marinade", "herbe", "sel", "poivre", "saveur", "vinaigrette"]),
            _p("conservation", _t("Garder et préparer d'avance"), "frigo", "ouvrir", _t("Il range au frigo."),
               ["frigo", "congel", "conserver", "conservation", "meal prep", "restes", "lunch", "bocal"]),
            _p("dressage", _t("Le dressage"), "table_dressage", "dresser", _t("Il dresse l'assiette."),
               ["dresser", "dressage", "servir", "presentation", "assiette", "recevoir", "plat principal"]),
        ],
    },
    "gym": {
        "nom": _t("Gym"), "icone": "🏋️", "tenue": "sportif", "nom_perso": _t("L'athlète"),
        "decor": {"sol": "#3a3d46", "murs": "#d8dbe2", "accent": "#e8b23a"},
        "perso": {"haut": "#2f80ed", "bas": "#1f2430", "chapeau": "#eb5757"},
        "niveaux": [_t("Débutant"), _t("Régulier"), _t("Athlète"), _t("Compétiteur"), _t("Légende")],
        "postes": [
            _p("muscu", _t("Musculation"), "banc_muscu", "soulever", _t("Il pousse la barre au développé couché."),
               ["muscu", "haltere", "developpe", "banc", "biceps", "triceps", "pectoraux", "epaule", "barre", "charge"]),
            _p("cardio", _t("Cardio"), "tapis_course", "courir", _t("Il court sur le tapis."),
               ["course", "courir", "cardio", "velo", "tapis", "marathon", "endurance", "hiit", "interval"]),
            _p("corps", _t("Au poids du corps"), "tapis_yoga", "soulever", _t("Il enchaîne les squats."),
               ["pompe", "squat", "gainage", "planche", "burpee", "fente", "abdos", "poids du corps", "calisthen"]),
            _p("traction", _t("Tractions"), "barre_traction", "tirer", _t("Il monte à la barre."),
               ["traction", "pull up", "dos", "suspension", "dorsaux"]),
            _p("mobilite", _t("Mobilité et étirements"), "tapis_yoga", "etirer", _t("Il s'étire en douceur."),
               ["etir", "yoga", "mobilite", "souplesse", "stretch", "echauffement", "posture"]),
            _p("kettlebell", _t("Kettlebell et fonctionnel"), "kettlebells", "balancer", _t("Il balance la kettlebell."),
               ["kettlebell", "swing", "crossfit", "fonctionnel", "circuit"]),
            _p("combat", _t("Combat et boxe"), "sac_frappe", "frapper", _t("Il frappe le sac."),
               ["boxe", "frappe", "combat", "muay", "kick", "sac de frappe", "jab"]),
            _p("nutrition", _t("Nutrition et récupération"), "coin_nutrition", "boire", _t("Il boit son shake."),
               ["proteine", "nutrition", "repas", "glucide", "creatine", "recuperation", "sommeil", "hydrat", "calorie"]),
        ],
    },
    "serveurs": {
        "nom": _t("Salle de serveurs"), "icone": "🖥️", "tenue": "hacker", "nom_perso": _t("La hackeuse"),
        "decor": {"sol": "#1c2230", "murs": "#2a3142", "accent": "#36e2b4"},
        "perso": {"haut": "#232733", "bas": "#151821", "chapeau": "#232733"},
        "niveaux": [_t("Stagiaire"), _t("Technicien"), _t("Analyste"), _t("Expert"), _t("Légende du terminal")],
        "postes": [
            _p("intrusion", _t("Attaque et tests d'intrusion"), "poste_hacker", "taper", _t("Elle lance un test d'intrusion."),
               ["hack", "pentest", "intrusion", "exploit", "attaque", "phishing", "faille", "vulnerab", "ctf", "red team"]),
            _p("defense", _t("Défense"), "mur_ecrans", "inspecter", _t("Elle surveille les alertes."),
               ["defense", "antivirus", "edr", "detection", "soc", "pare-feu", "firewall", "protection", "blue team", "siem"]),
            _p("reseau", _t("Réseau"), "armoire_reseau", "brancher", _t("Elle branche les câbles réseau."),
               ["reseau", "routeur", "vpn", "port", "wifi", "dns", "ip", "switch", "tcp", "vlan"]),
            _p("serveurs", _t("Serveurs et cloud"), "baie_serveurs", "inspecter", _t("Elle vérifie la baie de serveurs."),
               ["serveur", "linux", "docker", "cloud", "backup", "sauvegarde", "virtualis", "kubernetes", "nas", "homelab"]),
            _p("code", _t("Code et scripts"), "bureau_ecrans", "taper", _t("Elle écrit un script."),
               ["code", "script", "python", "programm", "javascript", "api", "git", "terminal", "bash", "powershell"]),
            _p("donnees", _t("Données et vie privée"), "coffre", "ouvrir", _t("Elle met les données en lieu sûr."),
               ["chiffr", "mot de passe", "password", "vie privee", "donnees", "2fa", "authentif", "cle", "coffre"]),
            _p("forensique", _t("Enquête"), "bureau_ecrans", "lire", _t("Elle épluche les journaux."),
               ["forensique", "forensic", "enquete", "analyse", "logs", "journal", "incident", "osint"]),
            _p("ia", _t("IA et automatisation"), "robot", "presenter", _t("Elle donne des ordres au robot."),
               ["ia", "intelligence artificielle", "llm", "agent", "automatis", "gpt", "claude", "modele", "prompt", "machine learning"]),
        ],
    },
    # ---- bibliothèque : d'autres mondes (étape 2)
    "labo": {
        "nom": _t("Laboratoire"), "icone": "🧪", "tenue": "scientifique", "nom_perso": _t("La chercheuse"),
        "decor": {"sol": "#d9dee6", "murs": "#f2f5f9", "accent": "#7b61ff"},
        "perso": {"haut": "#ffffff", "bas": "#3b4252", "chapeau": "#3b4252"},
        "niveaux": [_t("Curieux"), _t("Assistant"), _t("Chercheur"), _t("Docteur"), _t("Génie")],
        "postes": [
            _p("experiences", _t("Expériences"), "machine", "inspecter", _t("Elle observe l'expérience."), ["experience", "test", "essai", "mesure", "observ"]),
            _p("calculs", _t("Calculs et modèles"), "tableau", "ecrire", _t("Elle écrit au tableau."), ["calcul", "math", "formule", "statist", "modele"]),
            _p("ia", _t("IA et robots"), "robot", "presenter", _t("Elle programme le robot."), ["ia", "robot", "llm", "agent", "automatis", "gpt", "claude"]),
            _p("lecture", _t("Lectures"), "etagere", "lire", _t("Elle lit une publication."), ["etude", "article", "recherche", "livre", "lecture", "science"]),
            _p("ecran", _t("Outils numériques"), "bureau_ecrans", "taper", _t("Elle code son analyse."), ["outil", "logiciel", "application", "code", "donnees"]),
            _p("plantes", _t("Vivant"), "plante", "arroser", _t("Elle arrose ses cultures."), ["plante", "biologie", "vivant", "cellule", "sante"]),
        ],
    },
    "foret": {
        "nom": _t("Forêt"), "icone": "🌲", "tenue": "campeur", "nom_perso": _t("Le campeur"), "ext": True,
        "decor": {"sol": "#4f7f3e", "murs": "#bfe0f5", "accent": "#e07a2f"},
        "perso": {"haut": "#b23a2e", "bas": "#34384f", "chapeau": "#2c6e8f"},
        "niveaux": [_t("Perdu en forêt"), _t("Campeur du dimanche"), _t("Coureur des bois"), _t("Trappeur"), _t("Maître du bois")],
        "postes": [
            # TASK-039 : tout est dehors et fidèle au camping (un ruisseau, pas un lavabo; une souche, pas une table)
            _p("feu", _t("Le feu"), "feu_camp", "remuer", _t("Il attise le feu."), ["feu", "allumer", "foyer", "braise"]),
            _p("abri", _t("L'abri"), "tente", "marteler", _t("Il plante les piquets."), ["abri", "tente", "bache", "cabane", "bivouac"]),
            _p("bois", _t("Le bois"), "billot", "marteler", _t("Il fend des bûches sur le billot."), ["hache", "bois", "scie", "couteau", "buche"]),
            _p("eau", _t("L'eau"), "ruisseau", "puiser", _t("Il puise l'eau du ruisseau et la filtre."), ["eau", "filtr", "purif", "gourde", "ruisseau"]),
            _p("orientation", _t("S'orienter"), "souche_carte", "lire", _t("Il lit la carte et la boussole sur une souche."), ["carte", "boussole", "orientation", "gps"]),
            _p("cuisine", _t("Cuisine au camp"), "marmite_feu", "remuer", _t("Il remue le chaudron sur le feu."), ["cuisine", "cuire", "repas", "bannique"]),
            _p("noeuds", _t("Les nœuds"), "corde_noeuds", "nouer", _t("Il fait un nœud sur la corde de la bâche."), ["noeud", "corde", "paracorde", "attache", "nouer", "brelage"]),
            # la pêche a son propre monde (« peche ») : on ne mélange pas les catégories (demande de OWNER)
            _p("secours", _t("Premiers soins"), "trousse", "ouvrir", _t("Il ouvre la trousse de premiers soins."), ["secours", "soin", "blessure", "trousse", "urgence"]),
        ],
    },
    "peche": {  # TASK-050 : bord de l'eau, à part du camping
        "nom": _t("Bord de l'eau"), "icone": "🎣", "tenue": "campeur", "nom_perso": _t("Le pêcheur"), "ext": True,
        "decor": {"sol": "#6f8f4e", "murs": "#bfe3f2", "accent": "#2f80ed"},
        "perso": {"haut": "#3f6f4f", "bas": "#3b4252", "chapeau": "#d9b44a"},
        "niveaux": [_t("Ligne emmêlée"), _t("Pêcheur du quai"), _t("Lanceur"), _t("Guide de pêche"), _t("Maître pêcheur")],
        "postes": [
            _p("lancer", _t("Le lancer"), "canne_peche", "pecher", _t("Il lance sa ligne vers le large."), ["lancer", "canne", "moulinet", "lancer leger", "mouche", "ligne"]),
            _p("noeuds", _t("Nœuds de pêche"), "corde_noeuds", "nouer", _t("Il attache l'hameçon avec un nœud de pêche."), ["noeud", "hamecon", "bas de ligne", "emerillon", "palomar", "clinch"]),
            _p("appats", _t("Leurres et appâts"), "coffre", "ouvrir", _t("Il choisit un leurre dans son coffre."), ["leurre", "appat", "ver", "cuillere", "jig", "mouche"]),
            _p("especes", _t("Les poissons"), "ruisseau", "puiser", _t("Il observe les poissons dans l'eau claire."), ["poisson", "truite", "dore", "brochet", "achigan", "saumon", "espece"]),
            _p("prise", _t("Préparer la prise"), "billot", "couper", _t("Il nettoie et lève les filets."), ["filet", "nettoyer", "vider", "ecailler", "fileter"]),
            _p("cuisson", _t("Cuisson au bord de l'eau"), "feu_camp", "remuer", _t("Il fait griller le poisson sur le feu."), ["griller", "cuire", "poele", "feu", "recette"]),
            _p("spots", _t("Lire l'eau"), "souche_carte", "lire", _t("Il repère les bons coins sur la carte."), ["spot", "carte", "profondeur", "courant", "meteo", "saison", "lac", "riviere"]),
            _p("regles", _t("Règles et sécurité"), "trousse", "ouvrir", _t("Il vérifie son permis et sa veste de flottaison."), ["permis", "reglement", "limite", "securite", "veste", "flottaison"]),
        ],
    },
    "atelier": {
        "nom": _t("Atelier"), "icone": "🔧", "tenue": "artisan", "nom_perso": _t("L'artisan"),
        "decor": {"sol": "#8a7560", "murs": "#d9cbb5", "accent": "#f2994a"},
        "perso": {"haut": "#4a6fa5", "bas": "#3b3b3b", "chapeau": "#f2c94c"},
        "niveaux": [_t("Bricoleur"), _t("Apprenti"), _t("Compagnon"), _t("Maître artisan"), _t("Légende de l'atelier")],
        "postes": [
            _p("bois", _t("Menuiserie"), "etabli", "marteler", _t("Il assemble une planche."), ["bois", "menuis", "scie", "planche", "meuble"]),
            _p("reparer", _t("Réparations"), "machine", "brancher", _t("Il répare l'appareil."), ["repar", "reparation", "panne", "electri", "fil", "soud"]),
            _p("outils", _t("Outils"), "etagere", "inspecter", _t("Il choisit l'outil."), ["outil", "perceuse", "visseuse", "cle", "tournevis"]),
            _p("plans", _t("Plans et mesures"), "tableau", "ecrire", _t("Il trace le plan."), ["plan", "mesure", "dessin", "projet", "renov"]),
            _p("imprimante", _t("Impression 3D et électronique"), "machine", "inspecter", _t("Il surveille l'imprimante 3D."), ["3d", "imprimante", "arduino", "raspberry", "electronique"]),
            _p("peinture", _t("Finition"), "chevalet", "peindre", _t("Il peint la pièce."), ["peinture", "finition", "vernis", "teinture"]),
        ],
    },
    "jardin": {
        "nom": _t("Jardin"), "icone": "🌻", "tenue": "jardinier", "nom_perso": _t("La jardinière"), "ext": True,
        "decor": {"sol": "#6b8f3a", "murs": "#cfe8ff", "accent": "#f2c94c"},
        "perso": {"haut": "#6fcf97", "bas": "#5d4632", "chapeau": "#e9c46a"},
        "niveaux": [_t("Pouce brun"), _t("Semeur"), _t("Jardinier"), _t("Maraîcher"), _t("Main verte")],
        "postes": [
            _p("semis", _t("Semis"), "plante", "arroser", _t("Elle arrose les semis."), ["semis", "semer", "graine", "germ"]),
            _p("potager", _t("Potager"), "carre_potager", "arroser", _t("Elle soigne le potager."), ["potager", "legume", "tomate", "recolte"]),
            _p("arbres", _t("Arbres et taille"), "arbre_fruitier", "couper", _t("Elle taille l'arbre fruitier."), ["arbre", "taille", "verger", "fruit"]),
            _p("compost", _t("Sol et compost"), "bac_compost", "balancer", _t("Elle retourne le compost."), ["compost", "sol", "terre", "engrais", "paillis"]),
            _p("outils", _t("Outils du jardin"), "etabli", "inspecter", _t("Elle range ses outils."), ["outil", "pelle", "rateau", "secateur"]),
        ],
    },
    "bureau": {
        "nom": _t("Bureau"), "icone": "💼", "tenue": "employe", "nom_perso": _t("La pro"),
        "decor": {"sol": "#9aa3b0", "murs": "#eef1f5", "accent": "#2f80ed"},
        "perso": {"haut": "#ffffff", "bas": "#2d3446", "chapeau": "#2d3446"},
        "niveaux": [_t("Stagiaire"), _t("Employé"), _t("Gestionnaire"), _t("Directeur"), _t("Patron")],
        "postes": [
            _p("argent", _t("Argent et budget"), "coffre", "compter", _t("Elle compte le budget."), ["argent", "budget", "epargne", "impot", "fiscal", "finance", "placement", "reer", "celi"]),
            _p("carriere", _t("Carrière"), "bureau_ecrans", "taper", _t("Elle peaufine son CV."), ["cv", "emploi", "carriere", "entrevue", "salaire", "linkedin", "travail"]),
            _p("reunions", _t("Réunions et présentations"), "tableau", "presenter", _t("Elle présente au tableau."), ["reunion", "presentation", "equipe", "gestion", "leadership"]),
            _p("productivite", _t("Productivité"), "table", "ecrire", _t("Elle planifie sa semaine."), ["productiv", "organis", "agenda", "habitude", "focus", "temps"]),
            _p("lecture", _t("Lectures"), "etagere", "lire", _t("Elle lit un rapport."), ["livre", "lecture", "rapport", "apprendre"]),
            _p("pause", _t("Pause café"), "fauteuil", "boire", _t("Elle prend un café."), ["stress", "pause", "bien-etre", "sante mentale", "cafe"]),
        ],
    },
    "bibliotheque": {
        "nom": _t("Bibliothèque"), "icone": "📚", "tenue": "employe", "nom_perso": _t("Le lecteur"),
        "decor": {"sol": "#6e4b34", "murs": "#e8dcc6", "accent": "#b5651d"},
        "perso": {"haut": "#7a3b2e", "bas": "#2f2a26", "chapeau": "#2f2a26"},
        "niveaux": [_t("Curieux"), _t("Lecteur"), _t("Érudit"), _t("Savant"), _t("Sage")],
        "postes": [
            _p("lire", _t("Lectures"), "etagere", "lire", _t("Il lit au calme."), ["livre", "lecture", "histoire", "roman"]),
            _p("notes", _t("Notes"), "table", "ecrire", _t("Il prend des notes."), ["note", "resume", "apprendre", "memoire"]),
            _p("ecran", _t("Recherches"), "ecran", "taper", _t("Il cherche une référence."), ["recherche", "source", "internet"]),
            _p("fauteuil", _t("Réflexion"), "fauteuil", "lire", _t("Il réfléchit dans le fauteuil."), ["philosoph", "idee", "reflexion", "psycho"]),
        ],
    },
    "studio": {
        "nom": _t("Studio"), "icone": "🎙️", "tenue": "artiste", "nom_perso": _t("L'artiste"),
        "decor": {"sol": "#2b2235", "murs": "#3a2f4a", "accent": "#ff5fa2"},
        "perso": {"haut": "#ff5fa2", "bas": "#1d1b26", "chapeau": "#1d1b26"},
        "niveaux": [_t("Amateur"), _t("Créateur"), _t("Artiste"), _t("Pro"), _t("Star")],
        "postes": [
            _p("musique", _t("Musique"), "micro", "chanter", _t("Elle enregistre au micro."), ["musique", "chanson", "chanter", "micro", "son", "audio", "podcast"]),
            _p("video", _t("Vidéo"), "ecran", "taper", _t("Elle monte sa vidéo."), ["video", "montage", "camera", "youtube", "tiktok", "reel"]),
            _p("dessin", _t("Dessin et peinture"), "chevalet", "peindre", _t("Elle peint sur la toile."), ["dessin", "peinture", "art", "illustr", "design"]),
            _p("photo", _t("Photo"), "tableau", "presenter", _t("Elle accroche ses photos."), ["photo", "lumiere", "cadrage", "objectif"]),
            _p("ecriture", _t("Écriture"), "table", "ecrire", _t("Elle écrit son texte."), ["ecrire", "ecriture", "scenario", "histoire", "texte"]),
        ],
    },
}
# Mots-clés anglais des postes (fiches écrites en anglais) : ajoutés aux mots français, qui restent.
MOTS_EN: dict[str, dict[str, list[str]]] = {
    "cuisine": {"decoupe": ["cut", "knife", "chop", "slice", "dice", "peel"],
                "cuisson": ["fry", "frying", "stir fry", "sear", "saute", "grill", "skillet"],
                "mijoter": ["soup", "stew", "broth", "simmer"],
                "four": ["oven", "bake", "baking", "roast", "casserole"],
                "patisserie": ["cake", "pastry", "cookie", "dough", "bread", "whisk", "muffin"],
                "epices": ["spice", "seasoning", "salt", "pepper", "flavor", "flavour", "herb", "dressing"],
                "conservation": ["fridge", "freez", "leftover", "storage", "preserv", "canning"],
                "dressage": ["plating", "serving", "garnish"]},
    "gym": {"muscu": ["weight", "dumbbell", "bench press", "barbell", "strength", "lifting"],
            "cardio": ["running", "runner", "jogging", "cycling", "treadmill"],
            "corps": ["push up", "pushup", "plank", "lunge", "bodyweight", "situp", "sit up", "crunch"],
            "traction": ["pullup", "chin up", "chinup"],
            "mobilite": ["mobility", "flexibility", "warm up", "warmup"],
            "kettlebell": ["functional"],
            "combat": ["boxing", "punch", "martial", "sparring"],
            "nutrition": ["protein", "meal", "carb", "recovery", "sleep"]},
    "serveurs": {"intrusion": ["attack", "penetration", "hacking"],
                 "defense": ["malware", "security", "threat"],
                 "reseau": ["network", "router"],
                 "serveurs": ["server", "self host", "selfhost", "virtualiz"],
                 "code": ["coding", "developer"],
                 "donnees": ["encrypt", "privacy", "data", "passkey"],
                 "forensique": ["investigat"],
                 "ia": ["artificial intelligence", "automation", "chatbot", "openai"]},
    "labo": {"experiences": ["experiment", "measure"],
             "calculs": ["formula", "equation"],
             "ia": ["artificial intelligence", "automation"],
             "lecture": ["study", "paper", "book", "reading"],
             "ecran": ["software", "tool"],
             "plantes": ["plant", "biology", "living", "health"]},
    "foret": {"feu": ["fire", "campfire", "ember"],
              "abri": ["shelter", "tent", "tarp", "hammock"],
              "bois": ["axe", "wood", "saw", "knife", "firewood"],
              "eau": ["water", "filter", "bottle"],
              "orientation": ["map", "compass", "navigat"],
              "cuisine": ["cooking", "cook", "meal", "bannock"],
              "noeuds": ["knot", "rope", "paracord", "lashing"],
              "peche": ["fishing", "fish", "rod", "bait", "lure"],
              "secours": ["first aid", "injury", "wound", "emergency"]},
    "atelier": {"bois": ["wood", "carpentry", "saw", "plank", "furniture"],
                "reparer": ["repair", "fix", "broken", "solder", "wire"],
                "outils": ["tool", "drill", "wrench", "screwdriver"],
                "plans": ["measur", "drawing", "blueprint"],
                "imprimante": ["printer", "3d print"],
                "peinture": ["paint", "varnish", "stain", "finish"]},
    "jardin": {"semis": ["seed", "sowing"],
               "potager": ["vegetable", "garden", "harvest", "tomato"],
               "arbres": ["tree", "prun", "orchard"],
               "compost": ["soil", "fertiliz", "mulch"],
               "outils": ["tool", "shovel", "rake", "pruner"]},
    "bureau": {"argent": ["money", "saving", "tax", "invest"],
               "carriere": ["job", "career", "interview", "salary"],
               "reunions": ["meeting", "team", "management"],
               "productivite": ["habit", "schedul", "time management"],
               "lecture": ["book", "reading", "report"],
               "pause": ["break", "wellbeing", "mental health", "coffee"]},
    "bibliotheque": {"lire": ["book", "reading", "novel", "history"],
                     "notes": ["summary", "learn", "memory"],
                     "ecran": ["research"],
                     "fauteuil": ["idea", "thinking"]},
    "studio": {"musique": ["music", "song", "sing"],
               "video": ["editing"],
               "dessin": ["drawing", "painting"],
               "photo": ["light", "framing", "lens"],
               "ecriture": ["writing", "write", "story", "script"]},
}
for _ident, _postes in MOTS_EN.items():
    for _poste in TYPES[_ident]["postes"]:
        _poste["mots"] = _poste["mots"] + [m for m in _postes.get(_poste["id"], []) if m not in _poste["mots"]]

# Choix automatique du monde d'après le nom de la catégorie (sans accents, minuscules; français et anglais).
AUTO = [
    ("cuisine", ["cuisine", "recette", "restaur", "patiss", "boulang", "cuisson", "nourriture", "repas", "food",
                 "cooking", "recipe", "baking", "kitchen"]),
    ("gym", ["sport", "entrain", "gym", "fitness", "muscu", "conditionnement", "course", "physique", "yoga", "exercice",
             "workout", "training", "exercis"]),
    ("serveurs", ["securite", "informatique", "cyber", "hack", "serveur", "reseau", "outils ia", "boite a outils", "dev",
                  "programm", "security", "computer", "network", "server", "ai toolbox"]),
    ("labo", ["ia", "science", "technolog", "recherche", "sante", "medec", "bio", "health", "medic"]),
    ("peche", ["peche", "pecheur", "fishing", "angling"]),  # avant la forêt : la pêche n'est pas le camping
    ("foret", ["camping", "plein air", "plein_air", "bushcraft", "survie", "chasse", "randonn",
               "outdoor", "hiking", "hunting", "surviv"]),
    ("atelier", ["bricol", "renov", "maison", "diy", "menuis", "mecani", "auto", "electron",
                 "repair", "home improvement", "woodwork"]),
    ("jardin", ["jardin", "potager", "plante", "agricul", "garden", "plant", "farm"]),
    ("bureau", ["emploi", "carriere", "financ", "fiscal", "argent", "business", "entreprise", "travail", "productiv",
                "career", "money", "job", "work"]),
    ("studio", ["musique", "video", "art", "photo", "creat", "dessin", "design", "music", "drawing"]),
]
from .mondes_en import etendre as _etendre_en  # noqa: E402  mots anglais (fiches écrites en anglais)

AUTO = _etendre_en(AUTO, TYPES)
RE_COULEUR = re.compile(r"^#[0-9a-fA-F]{6}$")


def _plat(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if unicodedata.category(c) != "Mn").replace("_", " ")


def type_auto(categorie: str) -> str:
    c = _plat(re.sub(r"^\d+_", "", categorie))
    for ident, mots in AUTO:
        if any(re.search(r"(?<![a-z])" + re.escape(m), c) for m in mots):
            return ident
    return "bibliotheque"


# ------------------------------------------------------------------ réglages (.s2b/mondes.json)
def _fichier(cfg: Config) -> Path:
    return cfg.interne / "mondes.json"


def lire_reglages(cfg: Config) -> dict:
    try:
        d = json.loads(_fichier(cfg).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _ecrire(cfg: Config, d: dict) -> None:
    f = _fichier(cfg)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)


def _texte(v, n: int = 60) -> str:
    return " ".join(str(v or "").split())[:n]


def _couleurs(d, cles) -> dict:
    d = d if isinstance(d, dict) else {}
    return {k: str(d[k]) for k in cles if isinstance(d.get(k), str) and RE_COULEUR.match(d[k])}


def personnaliser(cfg: Config, categorie: str, choix: dict) -> dict:
    """Enregistre les choix d'une catégorie (type, couleurs, personnage). Valeurs hors liste ignorées."""
    tout = lire_reglages(cfg)
    r = dict(tout.get(categorie) or {})
    if "type" in choix:
        t = str(choix.get("type") or "")
        if t in TYPES or (t == "ia" and r.get("recette")):
            r["type"] = t
        elif t in ("", "auto"):
            r.pop("type", None)
    if "decor" in choix:
        r["decor"] = _couleurs(choix["decor"], ("sol", "murs", "accent"))
    if "perso" in choix:
        r["perso"] = _couleurs(choix["perso"], ("haut", "bas", "chapeau", "peau"))
    if "tenue" in choix:
        t = str(choix.get("tenue") or "")
        if t in TENUES:
            r["tenue"] = t
        else:
            r.pop("tenue", None)
    if "nom_perso" in choix:
        n = _texte(choix.get("nom_perso"), 30)
        if n:
            r["nom_perso"] = n
        else:
            r.pop("nom_perso", None)
    if r:
        tout[categorie] = r
    else:
        tout.pop(categorie, None)
    _ecrire(cfg, tout)
    return r


def oublier(cfg: Config, categorie: str) -> None:
    tout = lire_reglages(cfg)
    if tout.pop(categorie, None) is not None:
        _ecrire(cfg, tout)


# ------------------------------------------------------------------ le monde d'une catégorie
def _fiches(cfg: Config, categorie: str) -> list[dict]:
    out = []
    for f in fiches_du_cerveau(cfg.cerveau):
        rel = f.relative_to(cfg.cerveau).as_posix()
        if rel.split("/")[0] != categorie:
            continue
        e = lire_entete(f)[0]
        texte = _plat(" ".join(str(e.get(k) or "") for k in ("titre", "resume", "sous_categorie")) + " "
                      + " ".join(map(str, (e.get("mots_cles") or []) + (e.get("tags") or []))))
        brut = " ".join([str(e.get("titre") or ""), " ".join(map(str, e.get("mots_cles") or [])), str(e.get("resume") or "")])
        out.append({"chemin": rel, "titre": str(e.get("titre") or f.stem), "date": str(e.get("date_ajout") or ""),
                    "texte": texte, "brut": brut})
    out.sort(key=lambda x: (x["date"], x["chemin"]))
    return out


def _libelle(mot: str, fiches: list[dict]) -> str:
    """Le mot tel qu'il est écrit dans les fiches (avec ses accents) : « emincer » → « Émincer »."""
    if " " not in mot:
        vus: dict[str, int] = {}
        for x in fiches:
            for t in re.findall(r"[\w’'-]+", x["brut"]):
                if _plat(t).startswith(mot) and len(t) <= len(mot) + 6:
                    vus[t.lower()] = vus.get(t.lower(), 0) + 1
        if vus:
            mot = max(vus, key=lambda k: (vus[k], -len(k)))
    return mot[:1].upper() + mot[1:]


def _facons(mots: list[str], trouvees: list[dict]) -> list[dict]:
    """Les différentes façons apprises pour un même poste : une par mot-clé retrouvé dans les fiches."""
    out = []
    for m in mots:
        mp = _plat(m)
        motif = re.compile(r"(?<![a-z])" + re.escape(mp))
        avec = [x for x in trouvees if motif.search(x["texte"])]
        if avec:
            out.append({"nom": _libelle(mp, avec), "nb": len(avec), "date": avec[0]["date"], "fiches": [x["chemin"] for x in avec[:40]]})
    vus, uniques = set(), []
    for f in sorted(out, key=lambda f: (-f["nb"], f["date"])):
        if f["nom"].lower() not in vus:
            vus.add(f["nom"].lower()); uniques.append(f)
    return uniques[:8] if len(uniques) > 1 else []


def type_traduit(ident: str) -> dict:
    """Un monde de base avec ses textes affichés dans la langue active (les identifiants ne changent pas)."""
    base = TYPES.get(ident) or TYPES["bibliotheque"]
    return {**base, "nom": tl(base["nom"]), "nom_perso": tl(base["nom_perso"]),
            "niveaux": [tl(n) for n in base.get("niveaux") or []],
            "postes": [{**p, "nom": tl(p["nom"]), "action": tl(p["action"])} for p in base["postes"]]}


def definition(cfg: Config, categorie: str) -> dict:
    """Le monde tel qu'il sera dessiné : type de base + recette de l'IA + personnalisation."""
    reg = lire_reglages(cfg).get(categorie) or {}
    ident = reg.get("type") or type_auto(categorie)
    if ident == "ia" and isinstance(reg.get("recette"), dict):
        base = type_traduit(reg["recette"].get("base") or "bibliotheque")
        rec = reg["recette"]
        d = {**base, "nom": rec.get("nom") or base["nom"], "icone": rec.get("icone") or "✨", "postes": rec.get("postes") or base["postes"],
             "decor": {**base["decor"], **(rec.get("decor") or {})}, "perso": {**base["perso"], **(rec.get("perso") or {})},
             "tenue": rec.get("tenue") or base["tenue"], "nom_perso": rec.get("nom_perso") or base["nom_perso"]}
        if isinstance(rec.get("dehors"), bool):
            d["ext"] = rec["dehors"]
    else:
        if ident not in TYPES:
            ident = type_auto(categorie)
        d = type_traduit(ident)
    d = {**d, "decor": {**d["decor"], **(reg.get("decor") or {})}, "perso": {**d["perso"], **(reg.get("perso") or {})},
         "tenue": reg.get("tenue") or d["tenue"], "nom_perso": reg.get("nom_perso") or d["nom_perso"]}
    return {"type": ident, "auto": "type" not in reg, "ia_dispo": isinstance(reg.get("recette"), dict), **d}


def monde(cfg: Config, categorie: str) -> dict:
    d = definition(cfg, categorie)
    fiches = _fiches(cfg, categorie)
    pris: set[str] = set()
    classement: dict[str, str] = {}  # chemin de chaque fiche → son poste (sert à l'atlas pour poser le bon objet)
    postes = []
    for p in d["postes"]:
        motifs = [re.compile(r"(?<![a-z])" + re.escape(_plat(m))) for m in p.get("mots") or []]
        trouvees = [x for x in fiches if motifs and any(m.search(x["texte"]) for m in motifs)]
        pris.update(x["chemin"] for x in trouvees)
        for x in trouvees:
            classement.setdefault(x["chemin"], p["id"])
        postes.append({k: p[k] for k in ("id", "nom", "objet", "geste", "action")} | {
            "debloque": bool(trouvees), "nb": len(trouvees), "date": trouvees[0]["date"] if trouvees else None,
            "facons": _facons(p.get("mots") or [], trouvees),
            "fiches": [{k: x[k] for k in ("chemin", "titre", "date")} for x in trouvees[:40]]})
    autres = [{k: x[k] for k in ("chemin", "titre", "date")} for x in fiches if x["chemin"] not in pris]
    faites = sum(p["debloque"] for p in postes)
    niveaux = d.get("niveaux") or type_traduit("bibliotheque")["niveaux"]
    niveau = niveaux[min(len(niveaux) - 1, faites * len(niveaux) // (len(postes) + 1))] if postes else niveaux[0]
    base = d["type"] if d["type"] in TYPES else (lire_reglages(cfg).get(categorie, {}).get("recette") or {}).get("base", "bibliotheque")
    return {"categorie": categorie, "decorType": base, **{k: d[k] for k in ("type", "auto", "ia_dispo", "nom", "icone", "tenue", "nom_perso", "decor", "perso")},
            "ext": bool(d.get("ext")), "postes": postes, "debut": fiches[0]["date"] if fiches else None, "classement": classement, "autres": autres[:60], "nb_autres": len(autres), "fiches": len(fiches),
            "faites": faites, "niveau": niveau}


def catalogue(cfg: Config, categories: list[str]) -> dict:
    reg = lire_reglages(cfg)
    return {"types": [{"id": k, "nom": tl(v["nom"]), "icone": v["icone"]} for k, v in TYPES.items()],
            "tenues": TENUES, "noms_tenues": {k: tl(v) for k, v in NOMS_TENUES.items()}, "objets": OBJETS, "gestes": GESTES,
            "categories": [{"categorie": c, "type": (reg.get(c) or {}).get("type") or type_auto(c), "auto": "type" not in (reg.get(c) or {}),
                            "batiment": ((reg.get(c) or {}).get("recette") or {}).get("batiment") if (reg.get(c) or {}).get("type") == "ia" else None,
                            "proposition": _proposition_valide((reg.get(c) or {}).get("proposition"))}
                           for c in categories]}


# ------------------------------------------------------------------ l'IA propose un monde (tu décides)
CONSIGNE = """Tu conçois une petite pièce 3D (un « monde ») qui illustre une catégorie de fiches de connaissances,
et le bâtiment de cette catégorie dans BrainCraft (le cerveau en monde à blocs). Tu suis la charte de l'application.
Catégorie : « {categorie} ». Quelques fiches de cette catégorie :
{fiches}

CHARTE DES MONDES
{guide}

Réponds UNIQUEMENT en JSON, sans texte autour, avec ce format exact :
{{"nom": "nom court du lieu (ex. Cuisine du chef)", "icone": "un seul emoji",
 "base": un de {types}, "dehors": true si le lieu est à l'extérieur, sinon false,
 "batiment": {{"genre": un genre de bâtiment BrainCraft, "mur": un matériau, "toit": un matériau, "coin": un matériau}},
 "tenue": une de {tenues}, "nom_perso": "nom court du personnage",
 "decor": {{"sol": "#rrggbb", "murs": "#rrggbb", "accent": "#rrggbb"}},
 "perso": {{"haut": "#rrggbb", "bas": "#rrggbb", "chapeau": "#rrggbb"}},
 "postes": [{{"nom": "nom du poste", "objet": un de {objets}, "geste": un de {gestes},
   "action": "phrase courte : ce que fait le personnage", "mots": ["mots-clés minuscules qui reviennent dans les fiches"]}}]}}
Entre 4 et 9 postes, chacun lié à un vrai thème qui revient dans ces fiches, avec 3 à 10 mots-clés. Pas de marque.
Écris le nom du lieu, du personnage, des postes et les actions en {langue}; les mots-clés dans la langue des fiches.{souhait}"""


def _ligne(x: dict) -> str:
    return "- " + " ".join(x["titre"].split())[:110]


def valider_recette(rep: dict, textes: list[str] | None = None) -> dict:
    """Garde seulement ce que le moteur sait dessiner, selon la charte (TASK-047) : lieu cohérent (dedans/dehors),
    geste permis pour l'objet, mots-clés présents dans les fiches, bâtiment BrainCraft du catalogue. Refuse une
    réponse inutilisable. Les corrections faites sont gardées (« corrections ») pour que l'usager les voie."""
    if not isinstance(rep, dict):
        raise ValueError(tl("Réponse de l'IA illisible."))
    base = rep.get("base") if rep.get("base") in TYPES else "bibliotheque"
    dehors = rep["dehors"] if isinstance(rep.get("dehors"), bool) else bool(TYPES[base].get("ext"))
    postes, vus, corrections = [], set(), []
    for p in (rep.get("postes") or [])[:MAX_POSTES]:
        if not isinstance(p, dict):
            continue
        nom = _texte(p.get("nom"), 40)
        mots = [_plat(_texte(m, 30)) for m in (p.get("mots") or []) if _texte(m, 30)][:12]
        if textes is not None:
            mots = charte.mots_presents(mots, textes)
        if not nom or not mots or nom.lower() in vus:
            continue
        corrige, notes = charte.corriger_poste({"objet": p.get("objet"), "geste": p.get("geste")}, dehors)
        corrections += [f"{nom} : {n}" for n in notes]
        if corrige is None:
            continue
        vus.add(nom.lower())
        ident = re.sub(r"[^a-z0-9]+", "_", _plat(nom)).strip("_")[:24] or f"p{len(postes)}"
        postes.append({"id": ident, "nom": nom, "objet": corrige["objet"], "geste": corrige["geste"],
                       "action": _texte(p.get("action"), 90) or tl("Le personnage s'occupe de : {0}.", nom.lower()), "mots": mots})
    if len(postes) < MIN_POSTES:  # la charte : 4 à 9 postes (revue 047)
        raise ValueError(tl("L'IA n'a pas proposé assez de postes. Réessaie plus tard."))
    icone = str(rep.get("icone") or "✨")[:2]
    return {"nom": _texte(rep.get("nom"), 40) or tl("Monde sur mesure"), "icone": icone,
            "base": base, "dehors": dehors, "batiment": charte.batiment(rep.get("batiment")), "corrections": corrections[:20],
            "tenue": rep.get("tenue") if rep.get("tenue") in TENUES else None,
            "nom_perso": _texte(rep.get("nom_perso"), 30) or None,
            "decor": _couleurs(rep.get("decor"), ("sol", "murs", "accent")),
            "perso": _couleurs(rep.get("perso"), ("haut", "bas", "chapeau")), "postes": postes}


def proposer(cfg: Config, categorie: str, moteur, souhait: str = "") -> dict:
    """Demande un monde sur mesure à l'IA. Gardé comme proposition : rien ne change tant que tu ne l'appliques pas.
    `souhait` (TASK-050) : ce que l'usager veut (300 caractères au plus), suivi dans les limites de la charte; la
    réponse passe toujours par `valider_recette` (objets, gestes, couleurs et lieu bornés)."""
    voeu = " ".join(str(souhait or "").split())[:300]
    fiches = _fiches(cfg, categorie)
    if len(fiches) < 3:
        raise ValueError(tl("Il faut au moins 3 fiches dans la catégorie pour que l'IA imagine son monde."))
    ech = fiches if len(fiches) <= 80 else fiches[:: max(1, len(fiches) // 80)][:80]
    with tempfile.TemporaryDirectory(prefix="s2b_monde_") as d:
        rep = moteur.analyser(Path(d), CONSIGNE.format(
            categorie=re.sub(r"^\d+_", "", categorie).replace("_", " ").title(), fiches="\n".join(_ligne(x) for x in ech),
            types=", ".join(TYPES), tenues=", ".join(TENUES), objets=", ".join(OBJETS), gestes=", ".join(GESTES),
            langue=langue_ia(), guide=charte.guide(OBJETS),
            souhait=("\nSouhait de l'usager, à suivre seulement dans les limites de la charte et des listes ci-dessus : « "
                     + voeu.replace("{", "(").replace("}", ")") + " »") if voeu else ""), [])
    recette = valider_recette(rep, [x["brut"] for x in fiches])
    recette["quand"] = time.time()
    tout = lire_reglages(cfg)
    r = dict(tout.get(categorie) or {})
    r["proposition"] = recette
    tout[categorie] = r
    _ecrire(cfg, tout)
    return recette


def appliquer_proposition(cfg: Config, categorie: str) -> dict:
    tout = lire_reglages(cfg)
    r = dict(tout.get(categorie) or {})
    prop = r.pop("proposition", None)
    if not _proposition_valide(prop):  # absente, ou trop ancienne pour la charte (4 à 9 postes) : demander une nouvelle
        raise FileNotFoundError(tl("Aucune proposition à appliquer."))
    r["recette"] = prop
    r["type"] = "ia"
    if prop.get("tenue"):
        r.setdefault("tenue", prop["tenue"])
    tout[categorie] = r
    _ecrire(cfg, tout)
    return r


def _proposition_valide(p) -> bool:
    """Revue 047-2 : une proposition gardée par une version précédente, hors des bornes de la charte, n'est plus offerte."""
    return isinstance(p, dict) and MIN_POSTES <= len(p.get("postes") or []) <= MAX_POSTES


def proposition(cfg: Config, categorie: str) -> dict | None:
    p = (lire_reglages(cfg).get(categorie) or {}).get("proposition")
    return p if _proposition_valide(p) else None


# ------------------------------------------------------------------ nouvelles catégories (TASK-047)
def a_proposer(cfg: Config, categories: list[str]) -> list[str]:
    """Catégories sans monde choisi ni proposé, avec au moins 3 fiches : l'IA peut leur imaginer un monde."""
    reg = lire_reglages(cfg)
    out = []
    for c in categories:
        r = reg.get(c) or {}
        if r.get("type") or r.get("recette") or r.get("proposition") or r.get("ia_tentee"):
            continue
        if type_auto(c) != "bibliotheque":  # un de nos mondes lui va déjà : rien à inventer
            continue
        if len(_fiches(cfg, c)) >= 3:
            out.append(c)
    return out


def proposer_nouveaux(cfg: Config, categories: list[str], fabrique, maximum: int = 2) -> list[str]:
    """Prépare une proposition pour les nouvelles catégories (au plus `maximum` à la fois, une seule tentative
    chacune). Rien n'est appliqué : l'usager voit « Nouveau monde proposé » et décide."""
    faites = []
    for c in a_proposer(cfg, categories)[:maximum]:
        tout = lire_reglages(cfg)
        r = dict(tout.get(c) or {})
        r["ia_tentee"] = time.time()
        tout[c] = r
        _ecrire(cfg, tout)
        try:
            proposer(cfg, c, fabrique())
            faites.append(c)
        except Exception:  # noqa: BLE001 — une IA absente ou une réponse refusée ne bloque rien
            continue
    return faites
