"""Configuration : un fichier TOML rangé dans le cerveau lui-même (.s2b/config.toml).

Le cerveau est donc autonome : on peut le copier sur une clé, un autre ordi
ou un cloud, et il garde ses réglages et son historique de traitement.
"""
from __future__ import annotations

import copy
import json
import os
import re
import secrets
import threading
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .ecriture import remplacer

DOSSIER_INTERNE = ".s2b"

# Couleurs des régions du cerveau (une par catégorie, dans l'ordre des dossiers).
PALETTE = [
    "#F2994A",  # orangé (cuisine)
    "#5DD39E",  # vert (camping)
    "#EF5B5B",  # rouge (sécurité)
    "#9B7BFF",  # violet (IA)
    "#F2C94C",  # jaune (bricolage)
    "#4FC3F7",  # bleu ciel
    "#FF7EB6",  # rose
    "#7BE0D6",  # turquoise
    "#C7A27C",  # sable
    "#A8E063",  # lime
    "#B39DDB",  # lavande
    "#FFB74D",  # ambre
]

DEFAUTS: dict = {
    "general": {
        "langue_fiches": "français",
        # Pour adapter unités, prix et mises en garde légales
        "region": "Québec, Canada",
        # true = l'IA crée elle-même une nouvelle catégorie quand aucune ne convient
        "creer_categories": True,
        # Regarder (au plus une fois par jour) si une nouvelle version existe; rien d'autre n'est envoyé
        "verifier_mises_a_jour": True,
        # Dossier (nom) -> description utilisée par l'IA pour choisir où classer.
        "categories": {
            "01_CUISINE_RECETTES": "recettes, cuisine, techniques culinaires, conservation des aliments",
            "02_CAMPING_PLEIN_AIR": "camping, nœuds, bâches, feu, survie, randonnée, équipement plein air",
            "03_SECURITE_INFORMATIQUE": "cybersécurité, vie privée, mots de passe, réseaux, hacking éthique, arnaques",
            "04_IA_TECHNOLOGIE": "intelligence artificielle, outils IA, logiciels, applis, informatique, gadgets",
            "05_BRICOLAGE_ASTUCES": "bricolage, réparation, maison, auto, astuces pratiques du quotidien",
            "99_AUTRE": "tout ce qui ne rentre pas ailleurs",
        },
    },
    "moteur": {
        # claude-code | codex | anthropic | ollama | factice (tests)
        "nom": "claude-code",
        # Empêcher l'ordinateur de se mettre en veille pendant que la file apprend (l'écran peut s'éteindre)
        "garder_eveille": True,
        # La file coupée en plein travail (programme fermé, ordinateur redémarré) reprend toute seule à l'ouverture
        "reprendre_au_demarrage": True,
    },
    "claude_code": {
        "commande": "claude",
        "modele": "",  # vide = modèle par défaut de ton Claude Code
        "delai_secondes": 600,
    },
    "codex": {
        "commande": "codex",
        "modele": "",  # vide = modèle par défaut de ton Codex
        "delai_secondes": 600,
    },
    "anthropic": {
        "modele": "claude-sonnet-5-5",
        "variable_cle": "ANTHROPIC_API_KEY",
    },
    "ollama": {
        "url": "http://localhost:11434",
        "modele": "qwen2.5vl:7b",
    },
    "video": {
        "hauteur_max": 720,
        # Pour les vidéos privées : "firefox", "edge", "chrome"... ou un fichier cookies.txt
        "cookies_navigateur": "",
        "cookies_fichier": "",
        "garder_video": False,
        # Vidéos déposées à la main dans la boîte de dépôt : False = déplacées
        # dans 03_VIDEOS_TRAITEES (tu vides quand tu veux), True = supprimées.
        "supprimer_videos_deposees": False,
    },
    "transcription": {
        "modele_whisper": "small",  # tiny, base, small, medium, large-v3, turbo
        "appareil": "auto",  # auto, cpu, cuda
        "langue": "",  # vide = détection automatique
    },
    "lobes": {
        # Toutes les combien de minutes vérifier les cerveaux reliés pendant que le cerveau est ouvert (0 = jamais)
        "surveillance_minutes": 2,
        "lire_images": True,  # lire le texte des photos, captures et PDF numérisés, sur cet ordinateur (TASK-111)
    },
    "recherche": {
        # Trouver aussi par le sens, pas seulement par les mots (TASK-121). Éteint : rien n'est téléchargé ni calculé
        "par_le_sens": False,
    },
    "doublons": {
        # Avant d'ajouter une fiche, vérifier si le cerveau détient déjà la même information
        "verifier": True,
        # Ressemblance (0 à 1) à partir de laquelle l'IA compare les deux fiches
        "seuil": 0.5,
    },
    "boite": {
        # Tirer des vidéos les prompts, skills, plugins, modes et serveurs MCP dans la boîte à outils IA
        "active": True,
        # Rappeler de revérifier un élément adopté après ce nombre de mois (0 = jamais)
        "fraicheur_mois": 6,
        # Permettre d'aller chercher sur Internet la source complète d'un élément (sur clic seulement)
        "reseau": False,
    },
    "labo": {
        # Labo des mutations (TASK-033) : qui code la mutation dans la copie du programme.
        # "" = le moteur choisi s'il sait coder (Claude Code, Codex); "claude-code", "codex" ou "commande"
        "agent": "",
        # Agent personnalisé : {dossier} = la copie du programme, {consigne} = le fichier CONSIGNE_LABO.md
        "commande": "",
        "delai_agent_min": 30,
        "delai_tests_min": 15,
    },
    "tri": {
        # Une liste d'au moins ce nombre de liens passe d'abord par le tri rapide (0 = jamais automatiquement)
        "seuil": 20,
        # Critères en mots simples (vides = critères par défaut du programme)
        "garder": "",
        "ecarter": "",
    },
    "visuel": {
        # Nombre de fiches pour passer au niveau suivant, de la cellule à la grande bibliothèque; ensuite, un niveau de plus
        # tous les 25 000 (graphe.py). Changer la liste change l'échelle de ce cerveau.
        "seuils_stades": [1, 10, 50, 200, 500, 1000, 2500, 5000, 10000, 25000],
        "port": 8765,
    },
    "images": {
        "max_analyse": 16,  # images envoyées à l'IA
        "max_fiche": 8,  # images gardées dans la fiche
        "largeur": 480,  # pixels, plus petit = plus léger
        "qualite_webp": 60,
    },
}


# Catégories de départ d'un NOUVEAU cerveau quand la langue active est l'anglais (les cerveaux existants gardent
# les leurs : elles sont écrites dans leur config.toml).
CATEGORIES_EN = {
    "01_COOKING_RECIPES": "recipes, cooking, culinary techniques, food preservation",
    "02_CAMPING_OUTDOORS": "camping, knots, tarps, fire, survival, hiking, outdoor gear",
    "03_CYBERSECURITY": "cybersecurity, privacy, passwords, networks, ethical hacking, scams",
    "04_AI_TECHNOLOGY": "artificial intelligence, AI tools, software, apps, computing, gadgets",
    "05_DIY_TIPS": "DIY, repairs, home, car, practical everyday tips",
    "99_OTHER": "anything that doesn't fit elsewhere",
}


def defauts_nouveau() -> dict:
    """Réglages d'un cerveau qui n'a pas encore de config.toml : suivent la langue active (en | fr).

    En français : exactement DEFAUTS (fiches en français, région Québec). En anglais : fiches en anglais,
    catégories en anglais, région vide (l'IA donne alors métrique + impérial et renvoie à la règle locale).
    """
    from . import langue

    d = copy.deepcopy(DEFAUTS)
    d["general"]["langue_fiches"] = langue.langue_des_fiches()
    if langue.active() != "fr":
        d["general"]["region"] = ""
        d["general"]["categories"] = dict(CATEGORIES_EN)
    return d


def _fusion(base: dict, ajout: dict) -> dict:
    res = copy.deepcopy(base)
    for k, v in ajout.items():
        if isinstance(v, dict) and isinstance(res.get(k), dict) and k != "categories":
            res[k] = _fusion(res[k], v)
        else:
            res[k] = v
    return res


_VERROU_REGLAGES = threading.RLock()


def _reporter(avant: dict, apres: dict, sur: dict) -> None:
    """Applique à `sur` les différences entre `avant` et `apres`, clé par clé."""
    for k in list(avant):
        if k not in apres:
            sur.pop(k, None)
    for k, v in apres.items():
        if k in avant and avant[k] == v:
            continue
        if isinstance(v, dict) and isinstance(avant.get(k), dict) and isinstance(sur.get(k), dict):
            _reporter(avant[k], v, sur[k])
        else:
            sur[k] = copy.deepcopy(v)
    ordre = [k for k in apres if k in sur]  # l'ordre compte (la dernière catégorie est « autre »)
    ajouts = [k for k in sur if k not in apres]
    ordre[max(0, len(ordre) - 1):0] = ajouts if ordre else []
    if ordre:
        sur_copie = {k: sur[k] for k in ordre}
        sur.clear()
        sur.update(sur_copie)


def identite_cerveau(cerveau: Path) -> str:
    """Un identifiant durable, gardé dans le cerveau : les accès (téléphones, invités) valent pour CE cerveau (TASK-134).
    Un cerveau déplacé garde le sien; une copie, tant que l'original existe, en reçoit un neuf."""
    f = Path(cerveau) / DOSSIER_INTERNE / "identite.json"
    ici = str(Path(cerveau).resolve())

    def lire(x: Path) -> dict:
        try:
            d = json.loads(x.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) and re.fullmatch(r"[0-9a-f]{16}", str(d.get("id"))) else {}
        except (OSError, ValueError):
            return {}
    with _VERROU_REGLAGES:
        d = lire(f)
        if d and d.get("chemin") == ici:
            return d["id"]
        original = Path(d["chemin"]) if d.get("chemin") else None
        copie = bool(original and lire(original / DOSSIER_INTERNE / "identite.json").get("id") == d["id"])
        d = {"id": secrets.token_hex(8) if copie or not d else d["id"], "chemin": ici}
        f.parent.mkdir(parents=True, exist_ok=True)
        remplacer(f, json.dumps(d))
        return d["id"]


def _toml_valeur(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_toml_valeur(x) for x in v) + "]"
    s = str(v).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{s}"'


COMMENTAIRES = {
    "moteur": "# nom = claude-code (abonnement Claude), codex (abonnement ChatGPT), anthropic (clé API), ollama (100 % local)",
    "video": "# cookies_navigateur : pour les vidéos privées. Sur Windows, \"firefox\" marche le mieux.",
    "transcription": "# modele_whisper : tiny/base (rapide) ... small (bon compromis) ... large-v3 (précis, lent)",
    "images": "# Réglages qui contrôlent la place prise par chaque fiche.",
    "labo": "# agent = \"\" (le moteur s'il sait coder), claude-code, codex ou commande (avec {dossier} et {consigne})",
}


def vers_toml(conf: dict) -> str:
    lignes = ["# Configuration de reelcortex (s2b). Modifie et sauvegarde, c'est tout.", ""]
    for section, valeurs in conf.items():
        lignes.append(f"[{section}]")
        if section in COMMENTAIRES:
            lignes.append(COMMENTAIRES[section])
        sous = []
        for k, v in valeurs.items():
            if isinstance(v, dict):
                sous.append((k, v))
            else:
                lignes.append(f"{k} = {_toml_valeur(v)}")
        lignes.append("")
        for k, d in sous:
            lignes.append(f"[{section}.{k}]")
            if k == "categories":
                lignes.append("# nom du dossier = ce qui va dedans (ajoute ou renomme à ton goût)")
            for kk, vv in d.items():
                lignes.append(f"{_toml_valeur(kk)} = {_toml_valeur(vv)}")
            lignes.append("")
    return "\n".join(lignes)


NOM_APPLI = "reelcortex"
ANCIEN_NOM = "shorts2brain"  # nom avant la 0.3.0 : ses réglages sont copiés une fois (jamais supprimés)


def _platformdirs():
    try:
        import platformdirs
        return platformdirs
    except ImportError:  # vieil environnement pas encore mis à jour : mêmes chemins qu'avant
        return None


def _ancien_dossier_xdg(nom_appli: str = NOM_APPLI) -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / nom_appli


def migrer_ancien_dossier(ancien: Path, nouveau: Path) -> bool:
    """Copie unique (jamais de suppression) de l'ancien dossier de réglages vers le nouveau.

    Ne fait rien si l'ancien n'existe pas ou si le nouveau contient déjà quelque chose."""
    try:
        if not ancien.is_dir() or ancien.resolve() == nouveau.resolve():
            return False
        if nouveau.exists() and any(nouveau.iterdir()):
            return False
        import shutil
        shutil.copytree(ancien, nouveau, dirs_exist_ok=True)
        (nouveau / "migre_depuis.txt").write_text(str(ancien), encoding="utf-8")
        return True
    except OSError:
        return False


def dossier_config_utilisateur(plateforme: str | None = None) -> Path:
    """Réglages de l'usager; au premier usage sous le nom ReelCortex, copie unique de ceux de l'ancien nom."""
    force = os.environ.get("S2B_DOSSIER_REGLAGES")
    if force:
        return Path(force).expanduser()
    nouveau = _dossier_config(NOM_APPLI, plateforme)
    migrer_ancien_dossier(_dossier_config(ANCIEN_NOM, plateforme), nouveau)
    return nouveau


def _dossier_config(nom_appli: str, plateforme: str | None = None) -> Path:
    """Réglages de l'usager (coffre, cerveau mémorisé, langue…), jamais dans le cerveau.

    - Windows : %APPDATA%\\reelcortex (comme avant);
    - Linux : $XDG_CONFIG_HOME/reelcortex, sinon ~/.config/reelcortex (comme avant);
    - macOS : ~/Library/Application Support/reelcortex (une copie unique de l'ancien ~/.config/reelcortex
      est faite au premier usage, l'ancien reste en place). $XDG_CONFIG_HOME, s'il est défini, garde la priorité.
    S2B_DOSSIER_REGLAGES remplace tout (essais, installation portable)."""
    plateforme = plateforme or sys.platform
    pd = _platformdirs()
    if plateforme == "win32":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / nom_appli
        if pd and sys.platform == "win32":
            return Path(pd.user_config_dir(nom_appli, appauthor=False, roaming=True))
        return Path.home() / "AppData" / "Roaming" / nom_appli
    if plateforme == "darwin":
        if os.environ.get("XDG_CONFIG_HOME"):
            return _ancien_dossier_xdg(nom_appli)
        nouveau = Path.home() / "Library" / "Application Support" / nom_appli
        if pd and sys.platform == "darwin":
            nouveau = Path(pd.user_config_dir(nom_appli, appauthor=False))
        migrer_ancien_dossier(_ancien_dossier_xdg(nom_appli), nouveau)
        return nouveau
    if pd and sys.platform == plateforme:
        return Path(pd.user_config_dir(nom_appli, appauthor=False))
    return _ancien_dossier_xdg(nom_appli)


def dossier_cache_utilisateur(plateforme: str | None = None) -> Path:
    """Fichiers jetables (ex. dernière version connue). Windows : %LOCALAPPDATA%\\reelcortex\\Cache;
    Linux : ~/.cache/reelcortex; macOS : ~/Library/Caches/reelcortex. S2B_DOSSIER_CACHE remplace tout."""
    force = os.environ.get("S2B_DOSSIER_CACHE")
    if force:
        return Path(force).expanduser()
    plateforme = plateforme or sys.platform
    pd = _platformdirs()
    if plateforme == "win32":
        local = os.environ.get("LOCALAPPDATA")
        if local:
            return Path(local) / NOM_APPLI / "Cache"
    elif plateforme == "darwin":
        if os.environ.get("XDG_CACHE_HOME"):
            return Path(os.environ["XDG_CACHE_HOME"]) / NOM_APPLI
        if not (pd and sys.platform == "darwin"):
            return Path.home() / "Library" / "Caches" / NOM_APPLI
    if pd and sys.platform == plateforme:
        return Path(pd.user_cache_dir(NOM_APPLI, appauthor=False))
    if plateforme == "win32":
        return Path.home() / "AppData" / "Local" / NOM_APPLI / "Cache"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / NOM_APPLI


def memoriser_cerveau(chemin: Path) -> None:
    d = dossier_config_utilisateur()
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f"cerveau.txt.{os.getpid()}.tmp"  # écriture atomique : jamais un choix à moitié écrit
    tmp.write_text(str(chemin.resolve()), encoding="utf-8")
    os.replace(tmp, d / "cerveau.txt")


def cerveau_par_defaut() -> Path | None:
    env = os.environ.get("S2B_CERVEAU")
    if env:
        return Path(env).expanduser()
    f = dossier_config_utilisateur() / "cerveau.txt"
    if f.exists():
        txt = f.read_text(encoding="utf-8").strip()
        if txt:
            return Path(txt)
    return None


def _signature(f: Path) -> tuple | None:
    try:
        s = f.stat()
    except OSError:
        return None
    return s.st_mtime_ns, s.st_size


@dataclass
class Config:
    cerveau: Path
    data: dict
    origine: dict | None = None  # les réglages tels que lus : sert à n'enregistrer que les changements
    vu: tuple | None = field(default=None, compare=False)  # date et taille de config.toml à la dernière lecture

    @property
    def interne(self) -> Path:
        return self.cerveau / DOSSIER_INTERNE

    @property
    def fichier(self) -> Path:
        return self.interne / "config.toml"

    def __getitem__(self, section: str) -> dict:
        return self.data[section]

    @property
    def categories(self) -> dict[str, str]:
        return self.data["general"]["categories"]

    @classmethod
    def charger(cls, cerveau: Path) -> "Config":
        cerveau = Path(cerveau).expanduser()
        f = cerveau / DOSSIER_INTERNE / "config.toml"
        vu = _signature(f)
        data = defauts_nouveau()  # nouveau cerveau : selon la langue active
        if f.exists():  # cerveau existant : ses réglages, complétés par DEFAUTS (inchangés)
            with open(f, "rb") as fh:
                data = _fusion(DEFAUTS, tomllib.load(fh))
        return cls(cerveau=cerveau, data=data, origine=copy.deepcopy(data) if f.exists() else None, vu=vu)

    def rafraichir(self) -> None:
        """Relit config.toml s'il a changé sur le disque : une IA branchée, dans un autre programme, a pu créer une catégorie
        (TASK-154). Ce que cette copie a changé sans l'enregistrer est gardé. Illisible à l'instant : on garde ce qu'on a."""
        if self.origine is None or (vu := _signature(self.fichier)) is None or vu == self.vu:
            return
        with _VERROU_REGLAGES:
            try:
                with open(self.fichier, "rb") as fh:
                    actuel = _fusion(DEFAUTS, tomllib.load(fh))
            except (OSError, ValueError):
                return
            lu = copy.deepcopy(actuel)
            _reporter(self.origine, self.data, actuel)
            self.data, self.origine, self.vu = actuel, lu, vu  # d'un seul coup : aucun lecteur ne voit des réglages vides

    def sauver(self) -> None:
        """Enregistre seulement ce que CETTE copie a changé, par-dessus ce qui est sur le disque : deux fenêtres (ou
        l'apprentissage en cours) qui enregistrent en même temps ne s'effacent plus l'une l'autre (TASK-133)."""
        self.interne.mkdir(parents=True, exist_ok=True)
        with _VERROU_REGLAGES:
            if self.origine is not None and self.fichier.exists():
                with open(self.fichier, "rb") as fh:
                    actuel = _fusion(DEFAUTS, tomllib.load(fh))
                _reporter(self.origine, self.data, actuel)
                self.data.clear()
                self.data.update(actuel)
            remplacer(self.fichier, vers_toml(self.data))
            self.origine, self.vu = copy.deepcopy(self.data), _signature(self.fichier)
