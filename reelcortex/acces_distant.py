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
    force = os.environ.get("S2B_TAILSCALE")  # les essais : « 0 » = jamais, ou le chemin d'un faux; le vrai n'est alors pas cherché
    if force is not None:
        return force if force != "0" and Path(force).is_file() else None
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
    cible = f"http://127.0.0.1:{int(port)}"  # le point d'entrée Internet de ReelCortex (127.0.0.1 seulement)
    return {"activer": f"tailscale funnel --bg {cible}", "desactiver": "tailscale funnel --https=443 --set-path=/ off",
            "etat": "tailscale funnel status"}


def lire_funnel(texte: str, nom: str, port: int) -> bool | None:
    """La racine publique https://<nom>:443/ vise-t-elle 127.0.0.1:<port> par Funnel ?
    True / False si la sortie de `funnel status --json` est lisible; None si l'état est inconnu."""
    p = port_443(texte, nom)
    if p is None:
        return None
    return p["public"] and re.fullmatch(rf"https?(\+insecure)?://(localhost|127\.0\.0\.1):{int(port)}/?", p["racine"]) is not None


def port_443(texte: str, nom: str) -> dict | None:
    """Tout ce que Tailscale fait du port 443 de ce nom (revue 048-6 : Funnel rend public le port ENTIER) :
    {racine : cible de « / » ('' si rien; 'texte:' / 'fichier:' / 'autre:' si pas un relais), autres : autres chemins
    montés, tcp_etranger : redirection TCP sur 443, public : Funnel activé pour ce port, ailleurs : un autre port est
    public}. None si inexploitable."""
    if not nom or not (texte or "").strip():
        return None
    try:
        d = json.loads(texte)
    except json.JSONDecodeError:
        return None
    if not isinstance(d, dict):
        return None
    permis, web, tcp = d.get("AllowFunnel", {}), d.get("Web", {}), d.get("TCP", {})
    if not all(isinstance(x, dict) for x in (permis, web, tcp)):  # types vérifiés AVANT d'interpréter l'absence
        return None
    cle = f"{nom}:443"
    site = web.get(cle, {})
    t443 = tcp.get("443", {})
    if not isinstance(site, dict) or not isinstance(t443, dict) or not isinstance(permis.get(cle, False), bool):
        return None
    handlers = site.get("Handlers", {})
    if not isinstance(handlers, dict) or not all(isinstance(h, dict) for h in handlers.values()):
        return None

    def cible(h: dict) -> str:
        if h.get("Proxy"):
            return str(h["Proxy"])
        if h.get("Text"):
            return "texte:"
        if h.get("Path"):
            return "fichier:"
        return "autre:" if h else ""

    racine = cible(handlers["/"]) if "/" in handlers else ""
    autres = sorted(k for k in handlers if k != "/")
    tcp_etranger = any(t443.get(k) for k in ("TCPForward", "TerminateTLS"))
    p = {"racine": racine, "autres": autres, "tcp_etranger": tcp_etranger, "public": bool(permis.get(cle)),
         "ailleurs": any(v is True and k != cle for k, v in permis.items())}
    fenetres = d.get("Foreground") or {}  # `tailscale funnel` lancé dans une fenêtre : la même forme, à part
    if not isinstance(fenetres, dict):
        return None
    for f in fenetres.values():
        q = port_443(json.dumps({k: v for k, v in f.items() if k != "Foreground"}), nom) if isinstance(f, dict) else None
        if q is None:
            return None
        p["ailleurs"] = p["ailleurs"] or q["ailleurs"]
        p["public"] = p["public"] or q["public"]
        p["tcp_etranger"] = p["tcp_etranger"] or q["tcp_etranger"]
        p["autres"] = sorted({*p["autres"], *q["autres"], *(["/"] if q["racine"] and p["racine"] and q["racine"] != p["racine"] else [])})
        p["racine"] = p["racine"] or q["racine"]
    return p


def etat(port: int) -> dict:
    """Tailscale installé ? connecté ? nom public ? Relais public vers CE port : True, False ou None (inconnu).
    `autre` : la racine sert autre chose; `port_occupe` : le port 443 sert d'autres choses (chemins, TCP), qui
    deviendraient publiques avec Funnel — on n'active jamais alors; `public_autres` : d'autres choses y sont publiques;
    `racine_port` : le port de cet ordinateur que vise la racine, peu importe lequel."""
    sortie = {"installe": False, "connecte": False, "nom": "", "funnel": None, "autre": False, "port_occupe": None,
              "public_autres": False, "public": False, "public_ailleurs": False, "racine_port": 0, "commandes": commandes(port)}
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
    soi = d.get("Self") or {} if isinstance(d, dict) else {}
    sortie["connecte"] = isinstance(d, dict) and d.get("BackendState") == "Running"
    sortie["nom"] = str(soi.get("DNSName") or "").rstrip(".").lower() if isinstance(soi, dict) else ""
    if sortie["nom"]:
        code, texte = _lancer(["funnel", "status", "--json"])
        p = port_443(texte, sortie["nom"]) if code == 0 else None
        if p is not None:
            sortie["funnel"] = lire_funnel(texte, sortie["nom"], port)
            notre = re.fullmatch(rf"https?(\+insecure)?://(localhost|127\.0\.0\.1):{int(port)}/?", p["racine"]) is not None
            sortie["autre"] = bool(p["racine"]) and not notre
            sortie["public"], sortie["public_ailleurs"] = p["public"], p["ailleurs"]
            vise = re.fullmatch(r"https?(?:\+insecure)?://(?:localhost|127\.0\.0\.1):(\d{1,5})/?", p["racine"])
            sortie["racine_port"] = int(vise.group(1)) if vise else 0
            sortie["port_occupe"] = sortie["autre"] or bool(p["autres"]) or p["tcp_etranger"]
            sortie["public_autres"] = p["public"] and (bool(p["autres"]) or p["tcp_etranger"])
    return sortie


def activer(port: int) -> dict:
    """Lance `tailscale funnel --bg …`. Rend {ok, sortie, lien} (lien : page Tailscale à approuver la 1re fois)."""
    code, texte = _lancer(["funnel", "--bg", f"http://127.0.0.1:{int(port)}"], delai=20)
    lien = _RE_LIEN.search(texte or "")
    return {"ok": code == 0, "code": code, "sortie": (texte or "")[-1500:], "lien": lien.group(0) if lien else ""}


def desactiver() -> dict:
    """Retire SEULEMENT la racine « / » de https://…:443 (jamais les autres montages du port) (revue 048-5)."""
    code, texte = _lancer(["funnel", "--https=443", "--set-path=/", "off"], delai=10)
    return {"ok": code == 0, "code": code, "sortie": (texte or "")[-1500:]}
