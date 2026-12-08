"""Accès par Internet sans rien installer chez le visiteur (TASK-048) : aide pour Tailscale Funnel.

Tailscale Funnel publie un service local de CET ordi à une adresse https://<machine>.<réseau>.ts.net avec un vrai
certificat : le visiteur n'a besoin que d'un navigateur (pas de Tailscale, pas de certificat à installer). Tout
reste chez l'hôte : l'ordi sert le cerveau, Tailscale ne fait que relayer.

Ce module ne fait que LIRE l'état de Tailscale (`tailscale status --json`, `tailscale funnel status --json`) et
proposer les commandes exactes; il ne lance `tailscale funnel` que si l'usager clique (commande fixe, seul le port
change). Aucune donnée personnelle n'est gardée : seulement le nom public choisi, dans les réglages des appareils.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

CHEMINS = {
    "win32": [r"C:\Program Files\Tailscale\tailscale.exe", r"C:\Program Files (x86)\Tailscale\tailscale.exe"],
    "darwin": ["/Applications/Tailscale.app/Contents/MacOS/Tailscale", "/usr/local/bin/tailscale",
               "/opt/homebrew/bin/tailscale"],
}
_RE_LIEN = re.compile(r"https://login\.tailscale\.com/[^\s\"'<>]+")


def executable() -> str | None:
    trouve = shutil.which("tailscale")
    if trouve:
        return trouve
    for c in CHEMINS.get(sys.platform, []):
        if Path(c).is_file():
            return c
    return None


def _lancer(args: list[str], delai: float = 6.0) -> tuple[int, str]:
    exe = executable()
    if not exe:
        return 127, ""
    drapeaux = {}
    if sys.platform == "win32":
        drapeaux["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        p = subprocess.run([exe, *args], capture_output=True, text=True, timeout=delai, encoding="utf-8",
                           errors="replace", env=dict(os.environ), **drapeaux)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        sortie = (e.stdout or b"") if isinstance(e.stdout, bytes) else (e.stdout or "").encode()
        sortie += (e.stderr or b"") if isinstance(e.stderr, bytes) else (e.stderr or "").encode()
        return 124, sortie.decode("utf-8", errors="replace")
    except OSError as e:
        return 126, str(e)


def commandes(port: int) -> dict:
    cible = f"https+insecure://localhost:{int(port)}"
    return {"activer": f"tailscale funnel --bg {cible}", "desactiver": "tailscale funnel --https=443 off",
            "etat": "tailscale funnel status"}


def lire_funnel(texte: str, nom: str, port: int) -> bool:
    """Le Funnel de ce nom pointe-t-il vers le port du réseau local ? (sortie JSON de `funnel status --json`)"""
    try:
        d = json.loads(texte or "{}")
    except json.JSONDecodeError:
        return False
    if not isinstance(d, dict):
        return False
    permis = {k for k, v in (d.get("AllowFunnel") or {}).items() if v}
    for hote_port, web in (d.get("Web") or {}).items():
        if hote_port not in permis or not hote_port.split(":")[0].lower() == nom:
            continue
        for h in ((web or {}).get("Handlers") or {}).values():
            proxy = str((h or {}).get("Proxy") or "")
            if re.search(rf"://(localhost|127\.0\.0\.1):{int(port)}/?$", proxy):
                return True
    return False


def etat(port: int) -> dict:
    """Tailscale installé ? connecté ? nom public ? Funnel déjà en place vers ce port ?"""
    sortie = {"installe": False, "connecte": False, "nom": "", "funnel": False, "commandes": commandes(port)}
    if not executable():
        return sortie
    sortie["installe"] = True
    code, texte = _lancer(["status", "--json"])
    if code != 0:
        return sortie
    try:
        d = json.loads(texte)
    except json.JSONDecodeError:
        return sortie
    soi = d.get("Self") or {}
    sortie["connecte"] = d.get("BackendState") == "Running"
    sortie["nom"] = str(soi.get("DNSName") or "").rstrip(".").lower()
    if sortie["nom"]:
        code, texte = _lancer(["funnel", "status", "--json"])
        sortie["funnel"] = code == 0 and lire_funnel(texte, sortie["nom"], port)
    return sortie


def activer(port: int) -> dict:
    """Lance `tailscale funnel --bg …`. Rend {ok, sortie, lien} (lien : page Tailscale à approuver la 1re fois)."""
    code, texte = _lancer(["funnel", "--bg", f"https+insecure://localhost:{int(port)}"], delai=20)
    lien = _RE_LIEN.search(texte or "")
    return {"ok": code == 0, "code": code, "sortie": (texte or "")[-1500:], "lien": lien.group(0) if lien else ""}


def desactiver() -> dict:
    code, texte = _lancer(["funnel", "--https=443", "off"], delai=10)
    return {"ok": code == 0, "code": code, "sortie": (texte or "")[-1500:]}
