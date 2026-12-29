"""Démarrer avec Windows (TASK-119) : ReelCortex s'ouvre en silence à l'ouverture de la session, pour que le téléphone
puisse le joindre sans qu'on ait à penser à l'ouvrir. Désactivé tant que la personne ne coche pas la case.

Une seule valeur, « ReelCortex », dans la clé « Run » de l'usager (HKEY_CURRENT_USER) : pas besoin d'administrateur, rien
pour les autres usagers, et elle se voit dans Windows (Paramètres › Applications › Démarrage). Si la personne l'éteint là,
Windows le note à part et on le respecte : on le dit, on ne le rallume pas en cachette.

Aussi : la mémoire des ports. ReelCortex demande 8765; si un autre programme l'occupe, il prend le suivant. Au démarrage de
Windows, tout s'ouvre en même temps : sans mémoire, ReelCortex prendrait la place de cet autre programme. Un port vu
occupé une fois est donc laissé à l'autre pour de bon, et l'adresse de ReelCortex ne change plus d'une ouverture à l'autre.
"""
from __future__ import annotations

import json
import sys
import sysconfig
from pathlib import Path

NOM = "ReelCortex"
CLE = r"Software\Microsoft\Windows\CurrentVersion\Run"
CLE_WINDOWS = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"  # l'interrupteur de Windows
ETENDUE = 10  # les ports essayés à partir du port demandé (serveur.reserver_socket)


def disponible() -> bool:
    return sys.platform == "win32"


def commande() -> str:
    """Ce que Windows lancera : l'exécutable sans console de CETTE installation, en mode silencieux."""
    if getattr(sys, "frozen", False):  # installeur : ReelCortex.exe
        return f'"{sys.executable}" --silencieux'
    dossiers = [Path(sys.executable).parent, Path(sysconfig.get_path("scripts") or ".")]
    for d in dossiers:
        for nom in ("s2b-app.exe", "reelcortex-app.exe"):
            if (d / nom).is_file():
                return f'"{d / nom}" --silencieux'
    python = Path(sys.executable).with_name("pythonw.exe")
    return f'"{python if python.is_file() else sys.executable}" -m reelcortex.app --silencieux'


def _lire(cle: str):
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, cle) as k:
            return winreg.QueryValueEx(k, NOM)[0]
    except OSError:
        return None


def etat() -> dict:
    """actif : ReelCortex est inscrit; eteint_windows : la personne l'a éteint dans Windows; autre_copie : c'est une autre
    installation qui démarre."""
    if not disponible():
        return {"disponible": False, "actif": False, "eteint_windows": False, "autre_copie": False}
    valeur = _lire(CLE)
    marque = _lire(CLE_WINDOWS)
    eteint = bool(valeur) and isinstance(marque, bytes) and bool(marque) and marque[0] & 1 == 1  # 02 allumé, 03 éteint
    return {"disponible": True, "actif": bool(valeur), "eteint_windows": eteint,
            "autre_copie": bool(valeur) and str(valeur).lower() != commande().lower()}


def regler(actif: bool) -> dict:
    if not disponible():
        raise ValueError("Windows seulement")
    import winreg

    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, CLE, 0, winreg.KEY_SET_VALUE) as k:
        if actif:
            winreg.SetValueEx(k, NOM, 0, winreg.REG_SZ, commande())
        else:
            try:
                winreg.DeleteValue(k, NOM)
            except FileNotFoundError:
                pass
    return etat()


# ------------------------------------------------------------------ la mémoire des ports
def _fichier() -> Path:
    from .config import dossier_config_utilisateur

    return dossier_config_utilisateur() / "ports.json"


def memoire() -> dict:
    """{"dernier": port de la dernière ouverture ou None, "pris": ports où un AUTRE programme a déjà été vu}."""
    try:
        d = json.loads(_fichier().read_text(encoding="utf-8"))
        bon = lambda p: isinstance(p, int) and not isinstance(p, bool) and 0 < p < 65536  # noqa: E731
        return {"dernier": d.get("dernier") if bon(d.get("dernier")) else None, "pris": [p for p in d.get("pris", []) if bon(p)][:50]}
    except (OSError, ValueError, AttributeError, TypeError):
        return {"dernier": None, "pris": []}


def noter(demande: int, reel: int) -> None:
    """Après la réservation : le port obtenu, et ceux d'avant, donc occupés par un autre programme (sauf notre dernier
    port : là, c'était plutôt un ReelCortex mal refermé)."""
    m = memoire()
    pris = (set(m["pris"]) | (set(range(demande, reel)) - {m["dernier"]})) - {reel}
    if reel == demande and demande in m["pris"]:
        pris.add(demande)  # libre cette fois seulement : l'autre programme n'était pas ouvert
    f = _fichier()
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f.name + ".tmp")
        tmp.write_text(json.dumps({"dernier": reel, "pris": sorted(pris)}), encoding="utf-8")
        tmp.replace(f)
    except OSError:
        pass  # sans mémoire, on repart simplement du port demandé


def ports_connus(demande: int) -> list[int]:
    """Où ReelCortex roule peut-être déjà : son dernier port, puis le port demandé (sauf s'il est à un autre programme)."""
    m = memoire()
    p = [m["dernier"]] if m["dernier"] else []
    if demande not in m["pris"] or not p:
        p.append(demande)
    return list(dict.fromkeys(p))


def port_a_prendre(demande: int) -> int:
    """Le même port que la dernière fois, jamais celui d'un autre programme connu."""
    m = memoire()
    libres = [p for p in range(demande, demande + ETENDUE) if p not in m["pris"]]
    return m["dernier"] if m["dernier"] in libres else (libres[0] if libres else demande)
