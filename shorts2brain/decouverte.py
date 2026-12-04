"""Découverte des autres shorts2brain du Wi-Fi : balise UDP maison (zeroconf est LGPL, hors licences permises).

Seulement si l'usager a activé le réseau local ET « Me montrer et voir les autres » (opt-in, désactivé par défaut).
Toutes les 5 secondes, un petit JSON est diffusé sur le réseau local (port 8767) :
    {"s2b": 1, "id": "<hasard>", "nom": "<nom affiché>", "port": 8766, "empreinte": "<sha256 de l'AC locale>"}
Rien de personnel : ni nom d'ordi, ni nom d'usager, ni contenu du cerveau. L'adresse vient de l'expéditeur du paquet.
Une balise n'est PAS une preuve d'identité : le jumelage exige le code affiché sur l'autre écran, et l'empreinte
est montrée pour comparaison (épinglée ensuite).
"""
from __future__ import annotations

import json
import os
import re
import socket
import threading
import time

from . import appareils
from .certificats import _ip_permise, lisible

INTERVALLE = 5.0
EXPIRATION = 30.0
MAX_VOISINS = 50
MAX_PAQUET = 1024


def lire_paquet(octets: bytes, adresse: str) -> dict | None:
    """Paquet reçu → voisin, ou None s'il est invalide (tout est vérifié : c'est une donnée du réseau)."""
    if len(octets) > MAX_PAQUET or not _ip_permise(adresse):
        return None
    try:
        d = json.loads(octets.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(d, dict) or d.get("s2b") != 1:
        return None
    ident, port, emp = d.get("id"), d.get("port"), d.get("empreinte")
    if not (isinstance(ident, str) and re.fullmatch(r"[0-9a-f]{16}", ident)):
        return None
    if not isinstance(port, int) or isinstance(port, bool) or not 1024 <= port <= 65535:
        return None
    if not (isinstance(emp, str) and re.fullmatch(r"[0-9a-f]{64}", emp)):
        return None
    try:
        nom = appareils.nom_valide(d.get("nom"))
    except ValueError:
        nom = "shorts2brain"
    return {"id": ident, "nom": nom, "adresse": adresse, "port": port, "empreinte": emp,
            "empreinte_lisible": lisible(emp)}


def _cibles() -> list[tuple[str, int]]:
    """Où diffuser. S2B_BALISE_CIBLES="127.0.0.1:18767,…" pour les essais; sinon diffusion sur le réseau local."""
    brut = os.environ.get("S2B_BALISE_CIBLES", "").strip()
    if brut:
        sortie = []
        for x in brut.split(","):
            h, _, p = x.strip().rpartition(":")
            if h and p.isdigit():
                sortie.append((h, int(p)))
        return sortie
    return [("255.255.255.255", appareils.PORT_BALISE)]


class Balise:
    def __init__(self, info: callable, port: int | None = None):
        self.info = info
        self.port = port or int(os.environ.get("S2B_BALISE_PORT", appareils.PORT_BALISE))
        self._arret = threading.Event()
        self._voisins: dict[str, dict] = {}
        self._v = threading.Lock()
        self._fils: list[threading.Thread] = []
        self.erreur = ""

    def demarrer(self) -> None:
        self._arret.clear()
        for cible in (self._ecouter, self._emettre):
            f = threading.Thread(target=cible, name=f"s2b-balise-{cible.__name__}", daemon=True)
            f.start()
            self._fils.append(f)

    def arreter(self) -> None:
        self._arret.set()
        for f in self._fils:
            f.join(2)
        self._fils = []

    def voisins(self) -> list[dict]:
        m = time.monotonic()
        moi = appareils.lire()["id"]
        with self._v:
            self._voisins = {k: v for k, v in self._voisins.items() if m - v["_vu"] < EXPIRATION}
            return [{k: x for k, x in v.items() if k != "_vu"} for v in self._voisins.values() if v["id"] != moi]

    def paquet(self) -> bytes:
        i = self.info()
        return json.dumps({"s2b": 1, "id": i["id"], "nom": i["nom"], "port": i["port"], "empreinte": i["empreinte"]},
                          ensure_ascii=False).encode("utf-8")

    def _emettre(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            while not self._arret.is_set():
                try:
                    p = self.paquet()
                    for c in _cibles():
                        s.sendto(p, c)
                except OSError as e:
                    self.erreur = str(e)
                self._arret.wait(INTERVALLE)

    def _ecouter(self) -> None:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if hasattr(socket, "SO_REUSEPORT"):
                try:
                    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
                except OSError:
                    pass
            s.bind(("", self.port))
            s.settimeout(1.0)
        except OSError as e:
            self.erreur = str(e)
            return
        with s:
            while not self._arret.is_set():
                try:
                    octets, (adresse, _) = s.recvfrom(MAX_PAQUET + 1)
                except (socket.timeout, OSError):
                    continue
                v = lire_paquet(octets, adresse)
                if v:
                    with self._v:
                        if v["id"] in self._voisins or len(self._voisins) < MAX_VOISINS:
                            self._voisins[v["id"]] = v | {"_vu": time.monotonic()}
