"""Garder l'ordinateur éveillé pendant que la file apprend (TASK-089).

OWNER : « je veux que ça roule toute la nuit, tout seul ». Si Windows met l'ordinateur en veille, l'apprentissage
s'arrête jusqu'au réveil. Tant que l'ouvrier travaille (y compris quand il attend la reprise d'une limite d'IA),
on demande au système de ne pas s'endormir. L'écran, lui, peut s'éteindre comme d'habitude. Dès que la file est
vide ou mise en pause, la demande est retirée.

- Windows : SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED) sur le fil de l'ouvrier;
- macOS : `caffeinate -i -w <pid>` le temps du travail;
- ailleurs : rien (aucun outil standard sûr).
Réglage : `moteur.garder_eveille` (vrai par défaut). Rien n'est envoyé nulle part.
"""
from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import sys
from typing import Callable, Iterator

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def _noyau():  # isolé pour les tests
    import ctypes
    return ctypes.windll.kernel32  # type: ignore[attr-defined]


def commencer(plateforme: str | None = None) -> Callable[[], None]:
    """Demande au système de rester éveillé; renvoie la fonction qui retire la demande."""
    plateforme = plateforme or sys.platform
    if plateforme == "win32":
        k = _noyau()
        if k.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED):
            return lambda: k.SetThreadExecutionState(ES_CONTINUOUS)
        return lambda: None
    if plateforme == "darwin":
        exe = shutil.which("caffeinate")
        if exe:
            p = subprocess.Popen([exe, "-i", "-w", str(os.getpid())], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return p.terminate
    return lambda: None


@contextlib.contextmanager
def garder_eveille(actif: bool = True) -> Iterator[None]:
    """`with garder_eveille():` — jamais bloquant : une erreur ici n'empêche pas d'apprendre."""
    annuler: Callable[[], None] = lambda: None
    if actif:
        try:
            annuler = commencer()
        except Exception:  # noqa: BLE001
            annuler = lambda: None
    try:
        yield
    finally:
        try:
            annuler()
        except Exception:  # noqa: BLE001
            pass
