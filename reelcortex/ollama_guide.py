"""Ollama sans terminal : savoir s'il est installé et lancé, et télécharger le modèle depuis l'application.

Ollama lui-même s'installe depuis son site officiel (l'application ouvre seulement la page : rien n'est installé à
l'insu de l'usager). Le modèle, lui, se télécharge par l'API locale d'Ollama (`POST /api/pull`), qui renvoie sa
progression ligne par ligne; on la garde ici pour la barre de progression de l'interface. Seul le modèle des réglages
peut être demandé : la page ne choisit pas ce qu'on télécharge.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import threading
import urllib.request
from pathlib import Path

from .moteurs import ollama_ici

LIEN = "https://ollama.com/download"
MODELE_DEFAUT = "qwen2.5vl:7b"


def _conf(cfg) -> tuple[str, str]:
    o = (cfg.data.get("ollama") or {}) if cfg is not None else {}
    return (o.get("url") or "http://localhost:11434").rstrip("/"), o.get("modele") or MODELE_DEFAUT


def installe() -> bool:
    """Le programme est-il sur cet ordi? (même si l'application a été lancée avant son installation)"""
    if shutil.which("ollama"):
        return True
    candidats = []
    if sys.platform == "win32" and os.environ.get("LOCALAPPDATA"):
        candidats.append(Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Ollama" / "ollama.exe")
    if sys.platform == "darwin":
        candidats += [Path("/Applications/Ollama.app"), Path.home() / "Applications" / "Ollama.app"]
    if sys.platform.startswith("linux"):
        candidats += [Path("/usr/local/bin/ollama"), Path("/usr/bin/ollama")]
    return any(c.exists() for c in candidats)


def modeles(url: str) -> list[str] | None:
    """Les modèles déjà téléchargés, ou None si Ollama ne répond pas."""
    try:
        with urllib.request.urlopen(url + "/api/tags", timeout=3) as r:
            return [m.get("name", "") for m in json.loads(r.read()).get("models", [])]
    except Exception:
        return None


def present(modele: str, noms: list[str]) -> bool:
    base = modele.split(":")[0]
    return any(n == modele or n.split(":")[0] == base for n in noms)


class Telechargement:
    """Un seul téléchargement à la fois; l'état est lu par l'interface toutes les secondes."""

    def __init__(self):
        self._verrou = threading.Lock()
        self.etat = {"actif": False, "modele": "", "pct": 0, "statut": "", "erreur": "", "fini": False}

    def lire(self) -> dict:
        with self._verrou:
            return dict(self.etat)

    def _maj(self, **k):
        with self._verrou:
            self.etat.update(k)

    def demarrer(self, url: str, modele: str) -> bool:
        with self._verrou:
            if self.etat["actif"]:
                return False
            self.etat = {"actif": True, "modele": modele, "pct": 0, "statut": "", "erreur": "", "fini": False}
        threading.Thread(target=self._tirer, args=(url, modele), daemon=True, name="ollama-pull").start()
        return True

    def _tirer(self, url: str, modele: str) -> None:
        req = urllib.request.Request(url + "/api/pull", data=json.dumps({"model": modele, "stream": True}).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                for brut in r:
                    try:
                        ligne = json.loads(brut)
                    except ValueError:
                        continue
                    if ligne.get("error"):
                        raise RuntimeError(str(ligne["error"])[:300])
                    total, fait = ligne.get("total") or 0, ligne.get("completed") or 0
                    pct = int(fait * 100 / total) if total else None
                    self._maj(statut=str(ligne.get("status", ""))[:120], **({"pct": pct} if pct is not None else {}))
                    if ligne.get("status") == "success":
                        self._maj(pct=100, fini=True)
            if not self.lire()["fini"]:
                raise RuntimeError("téléchargement interrompu")
        except Exception as e:  # réseau coupé, disque plein, modèle inconnu : l'usager le voit et peut réessayer
            self._maj(erreur=str(e)[:300])
        finally:
            self._maj(actif=False)


TELECHARGEMENT = Telechargement()


def etat(cfg) -> dict:
    url, modele = _conf(cfg)
    noms = modeles(url)
    return {"installe": installe() or noms is not None, "en_marche": noms is not None, "modele": modele,
            "modele_pret": bool(noms) and present(modele, noms), "lien": LIEN,
            "ailleurs": "" if ollama_ici(url) else url, "telechargement": TELECHARGEMENT.lire()}


def telecharger(cfg) -> dict:
    url, modele = _conf(cfg)
    if modeles(url) is None:
        raise RuntimeError("Ollama ne répond pas : installe-le ou lance-le d'abord.")
    TELECHARGEMENT.demarrer(url, modele)
    return etat(cfg)
