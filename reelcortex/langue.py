"""Langue de l'interface : anglais par défaut, français au choix, « auto » = langue du système.

Les textes sont écrits en français dans le code (c'est la clé, comme le msgid de gettext) ; leur traduction
anglaise vit dans `langues/en.json`. `t("Texte {0}", x)` rend le texte dans la langue active.

Le choix (auto | en | fr) est un réglage de l'usager (pas du cerveau) : il vaut avant même qu'un cerveau existe.
La variable d'environnement S2B_LANGUE (en | fr) a priorité (tests, essais).
"""
from __future__ import annotations

import json
import locale
import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from .ecriture import remplacer

LANGUES = ("en", "fr")
CHOIX = ("auto", "en", "fr")
DOSSIER = Path(__file__).parent / "langues"
_memo: dict = {}


def _fichier_choix() -> Path:
    from .config import dossier_config_utilisateur
    return dossier_config_utilisateur() / "langue.txt"


def _code(brut: str | None) -> str | None:
    """« fr_CA.UTF-8 », « fr-FR », « French_Canada » → fr ; une autre langue connue → en ; rien → None."""
    if not brut:
        return None
    b = brut.strip().lower()
    if b in ("c", "posix", "c.utf-8"):
        return None
    return "fr" if b.startswith(("fr", "french")) else "en"


def _windows() -> str | None:
    try:
        import ctypes
        ident = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return locale.windows_locale.get(ident)
    except Exception:  # pragma: no cover - dépend de Windows
        return None


def _mac() -> str | None:
    try:  # pragma: no cover - dépend de macOS
        r = subprocess.run(["defaults", "read", "-g", "AppleLanguages"], capture_output=True, text=True, timeout=3)
        for ligne in r.stdout.splitlines():
            ligne = ligne.strip().strip('",()')
            if ligne:
                return ligne
    except Exception:  # pragma: no cover
        pass
    return None


def langue_systeme(env: dict | None = None, plateforme: str | None = None) -> str:
    """Langue du système d'exploitation, ramenée à en ou fr (anglais si inconnue)."""
    env = os.environ if env is None else env
    plateforme = plateforme or sys.platform
    if plateforme == "win32":
        code = _code(_windows())
        if code:
            return code
    elif plateforme == "darwin":
        code = _code(_mac())
        if code:
            return code
    for nom in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        valeur = (env.get(nom) or "").split(":")[0]
        code = _code(valeur)
        if code:
            return code
    if env is os.environ:
        try:
            code = _code(locale.getlocale()[0])
            if code:
                return code
        except Exception:  # pragma: no cover
            pass
    return "en"


def choix() -> str:
    """Le réglage de l'usager : auto, en ou fr."""
    if "choix" in _memo:
        return _memo["choix"]
    c = "auto"
    try:
        f = _fichier_choix()
        if f.is_file():
            lu = f.read_text(encoding="utf-8").strip()
            if lu in CHOIX:
                c = lu
    except OSError:
        pass
    _memo["choix"] = c
    return c


def choisir(valeur: str) -> str:
    if valeur not in CHOIX:
        raise ValueError(t("langue inconnue : {0}", valeur))
    f = _fichier_choix()
    f.parent.mkdir(parents=True, exist_ok=True)
    remplacer(f, valeur)
    _memo.clear()
    return active()


def active() -> str:
    force = os.environ.get("S2B_LANGUE", "").strip().lower()
    if force in LANGUES:
        return force
    if "active" not in _memo:
        c = choix()
        _memo["active"] = langue_systeme() if c == "auto" else c
    return _memo["active"]


@lru_cache(maxsize=None)
def dictionnaire(code: str = "en") -> dict[str, str]:
    """Traductions : texte français → texte dans la langue `code` (vide pour le français)."""
    if code == "fr":
        return {}
    f = DOSSIER / f"{code}.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def t(texte: str, *args, _code: str | None = None, **kw) -> str:
    """Texte dans la langue active. Paramètres : {0}, {1}… (positionnels) ou {nom}.

    `_code` (en | fr) force une langue : ex. le texte écrit dans une fiche suit la langue des fiches du cerveau.
    """
    code = _code if _code in LANGUES else active()
    s = dictionnaire(code).get(texte, texte) if code != "fr" else texte
    if args or kw:
        try:
            s = s.format(*args, **kw)
        except (IndexError, KeyError, ValueError):
            s = texte.format(*args, **kw)
    return s


def marquer(texte: str) -> str:
    """Marque un texte fixe (catalogue, liste de conseils) à traduire plus tard, au rendu, avec t().

    Rend le texte tel quel. On l'importe sous le nom `_t` pour que outils/i18n/cles.py le repère.
    """
    return texte


def langue_ia() -> str:
    """Nom de la langue active, à glisser dans une consigne d'IA (« réponds en {langue} »)."""
    return "français" if active() == "fr" else "anglais (English)"


def code_de(nom_langue: str | None) -> str:
    """« français », « French », « fr-CA » → fr ; toute autre langue → en (la seule autre traduction)."""
    n = (nom_langue or "").strip().lower()
    return "fr" if n.startswith(("fr", "fra")) else "en"


def langue_des_fiches() -> str:
    """Valeur par défaut de `general.langue_fiches` pour un nouveau cerveau."""
    return "français" if active() == "fr" else "English"


def pour_interface() -> dict:
    code = active()
    return {"code": code, "choix": choix(), "systeme": langue_systeme(),
            "dico": dictionnaire(code) if code != "fr" else {}}
