"""Petit coffre local pour les secrets : clé API et fichier de cookies.

Rangé dans le dossier de réglages de l'utilisateur (config.dossier_config_utilisateur : %APPDATA%\\shorts2brain
sous Windows, ~/.config/shorts2brain sous Linux, ~/Library/Application Support/shorts2brain sous macOS), JAMAIS dans le cerveau : un cerveau peut être copié sur une clé,
un cloud ou partagé, ses secrets non. Le programme écrit les secrets mais ne les réaffiche jamais :
l'interface sait seulement s'ils sont présents.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from .config import dossier_config_utilisateur
from .langue import t

FICHIER = "coffre.json"
MAX_COOKIES = 2 * 1024 * 1024  # un vrai fichier cookies.txt pèse quelques Ko


def _chemin() -> Path:
    return dossier_config_utilisateur() / FICHIER


def _lire() -> dict:
    f = _chemin()
    if not f.exists():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _ecrire(data: dict) -> None:
    f = _chemin()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)  # sans effet sous Windows, où AppData est déjà propre à l'utilisateur
    except OSError:
        pass
    tmp.replace(f)


def cle_anthropic(variable: str = "ANTHROPIC_API_KEY") -> str:
    """La variable d'environnement a priorité (usage avancé), sinon la clé enregistrée dans l'interface."""
    return os.environ.get(variable, "") or str(_lire().get("anthropic_cle", ""))


def enregistrer_cle_anthropic(cle: str) -> None:
    data = _lire()
    cle = cle.strip()
    if cle:
        data["anthropic_cle"] = cle
    else:
        data.pop("anthropic_cle", None)
    _ecrire(data)


def cle_enregistree() -> bool:
    return bool(_lire().get("anthropic_cle"))


def ressemble_a_des_cookies(debut: bytes) -> bool:
    """Vérifie seulement l'en-tête du format Netscape (aucune valeur de cookie n'est lue)."""
    premiere = debut.lstrip(b"\xef\xbb\xbf").split(b"\n", 1)[0].strip().lower()
    return premiere.startswith(b"# netscape http cookie file") or premiere.startswith(b"# http cookie file")


def enregistrer_cookies(octets: bytes) -> Path:
    if len(octets) > MAX_COOKIES:
        raise ValueError(t("Fichier trop gros pour un fichier de cookies."))
    if not ressemble_a_des_cookies(octets[:200]):
        raise ValueError(t("Ce n'est pas un fichier cookies.txt (format Netscape) exporté du navigateur."))
    d = dossier_config_utilisateur()
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"cookies_{datetime.now():%Y%m%d_%H%M%S}.txt"
    f.write_bytes(octets)
    try:
        os.chmod(f, 0o600)
    except OSError:
        pass
    return f
