"""Apparence du cerveau : paramètres visuels BORNÉS, stockés dans .s2b/apparence.json.

C'est le « corps » que l'auto-évolution peut modifier sans jamais exécuter de code :
une mutation graphique propose de nouvelles valeurs, toujours filtrées et limitées ici.
Chaque version appliquée est conservée pour pouvoir revenir en arrière.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from .config import Config

COULEUR = re.compile(r"^#[0-9a-fA-F]{6}$")
FORMES = ("sphere", "cristal", "anneau", "diamant")

# nom -> (défaut, minimum, maximum, description)
NUMERIQUES: dict[str, tuple[float, float, float, str]] = {
    "lueur_force": (1.1, 0.0, 2.5, "intensité de la lueur (thème sombre)"),
    "lueur_rayon": (0.55, 0.0, 1.0, "étalement de la lueur"),
    "taille_halo": (1.0, 0.4, 2.5, "taille du halo autour des neurones"),
    "taille_neurones": (1.0, 0.5, 2.0, "taille des neurones"),
    "pulsation": (1.0, 0.0, 2.5, "amplitude de la respiration des neurones"),
    "particules": (2, 0, 6, "nombre de particules qui circulent sur les synapses"),
    "vitesse_particules": (1.0, 0.2, 3.0, "vitesse des particules"),
    "courbure_synapses": (0.28, 0.0, 0.8, "courbure des synapses"),
    "opacite_liens": (0.32, 0.05, 1.0, "opacité des liens"),
}
TEXTES: dict[str, tuple[str, str]] = {
    "fond_sombre": ("#04060c", "couleur de fond du thème sombre"),
    "fond_clair": ("#f3f0e8", "couleur de fond du thème clair"),
    "couleur_noyau": ("#c9b8ff", "couleur du noyau"),
    "couleur_accent": ("#9b7bff", "couleur des boutons et de l'interface"),
}


def defauts() -> dict:
    d = {k: v[0] for k, v in NUMERIQUES.items()}
    d.update({k: v[0] for k, v in TEXTES.items()})
    d["forme_neurone"] = "sphere"
    d["palette"] = {}
    d["jeu_couleurs"] = ""
    return d


def valider(proposition: dict, base: dict | None = None) -> dict:
    """Garde seulement les clés connues, aux bonnes bornes. Tout le reste est ignoré."""
    sortie = dict(base or defauts())
    if not isinstance(proposition, dict):
        return sortie
    for k, (_, mini, maxi, _) in NUMERIQUES.items():
        if k in proposition:
            try:
                v = float(proposition[k])
            except (TypeError, ValueError):
                continue
            v = min(maxi, max(mini, v))
            sortie[k] = int(round(v)) if k == "particules" else round(v, 3)
    for k in TEXTES:
        v = proposition.get(k)
        if isinstance(v, str) and COULEUR.match(v):
            sortie[k] = v.lower()
    if isinstance(proposition.get("jeu_couleurs"), str) and re.match(r"^[a-z_]{0,24}$", proposition["jeu_couleurs"]):
        sortie["jeu_couleurs"] = proposition["jeu_couleurs"]  # nom d'une palette toute faite (dessinée par l'interface)
    if proposition.get("forme_neurone") in FORMES:
        sortie["forme_neurone"] = proposition["forme_neurone"]
    if isinstance(proposition.get("palette"), dict):
        pal = {str(c)[:60]: v.lower() for c, v in proposition["palette"].items()
               if isinstance(v, str) and COULEUR.match(v)}
        sortie["palette"] = {**sortie.get("palette", {}), **dict(list(pal.items())[:40])}
    return sortie


def schema_texte() -> str:
    """Description des réglages permis, pour la consigne de l'IA."""
    lignes = [f"- {k} : nombre de {mini} à {maxi} (actuel par défaut {d}) — {desc}"
              for k, (d, mini, maxi, desc) in NUMERIQUES.items()]
    lignes += [f"- {k} : couleur #RRGGBB — {desc}" for k, (_, desc) in TEXTES.items()]
    lignes.append(f"- forme_neurone : une de {', '.join(FORMES)}")
    lignes.append("- palette : objet {\"NOM_DU_DOSSIER_DE_CATEGORIE\": \"#RRGGBB\"} pour recolorer des régions")
    return "\n".join(lignes)


def _fichier(cfg: Config) -> Path:
    return cfg.interne / "apparence.json"


def _versions(cfg: Config) -> Path:
    return cfg.interne / "apparence_versions"


def lire(cfg: Config) -> dict:
    f = _fichier(cfg)
    if f.exists():
        try:
            return valider(json.loads(f.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            pass
    return defauts()


def ecrire(cfg: Config, nouvelle: dict, raison: str) -> dict:
    """Sauvegarde l'apparence actuelle dans l'historique, puis écrit la nouvelle."""
    v = _versions(cfg)
    v.mkdir(parents=True, exist_ok=True)
    actuelle = lire(cfg)
    numero = len(list(v.glob("*.json"))) + 1
    (v / f"{numero:04d}.json").write_text(json.dumps(
        {"date": datetime.now().isoformat(timespec="seconds"), "remplacee_par": raison, "apparence": actuelle},
        ensure_ascii=False, indent=2), encoding="utf-8")
    propre = valider(nouvelle)
    _fichier(cfg).write_text(json.dumps(propre, ensure_ascii=False, indent=2), encoding="utf-8")
    return propre


def revenir(cfg: Config) -> dict | None:
    """Revient à la version précédente (annule la dernière mutation graphique)."""
    v = _versions(cfg)
    fichiers = sorted(v.glob("*.json")) if v.exists() else []
    if not fichiers:
        return None
    dernier = fichiers[-1]
    ancienne = json.loads(dernier.read_text(encoding="utf-8"))["apparence"]
    _fichier(cfg).write_text(json.dumps(valider(ancienne), ensure_ascii=False, indent=2), encoding="utf-8")
    dernier.unlink()
    return ancienne
