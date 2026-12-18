"""Pas de fenêtres de console qui s'ouvrent pendant l'apprentissage (TASK-089).

OWNER : « il y a plein de fenêtres de terminal qui rouvrent durant qu'il apprend ». L'appli Windows tourne sans
console; chaque programme en console qu'elle lance (`claude`, `codex`, `ffmpeg`, `git`…) recevait donc sa propre
fenêtre, une ou plusieurs par fiche. Sous Windows, tout lancement de programme reçoit CREATE_NO_WINDOW, sauf ceux
qui demandent exprès une fenêtre (CREATE_NEW_CONSOLE : la mise à jour, l'ouverture d'un terminal pour l'usager) ou
qui se détachent (DETACHED_PROCESS). Ailleurs : rien.
"""
from __future__ import annotations

import subprocess
import sys

CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_CONSOLE = 0x00000010
DETACHED_PROCESS = 0x00000008


def drapeaux(actuels: int) -> int:
    """Les drapeaux de création à utiliser : CREATE_NO_WINDOW en plus, sauf fenêtre voulue."""
    actuels = int(actuels or 0)
    if actuels & (CREATE_NEW_CONSOLE | DETACHED_PROCESS):
        return actuels
    return actuels | CREATE_NO_WINDOW


def installer(plateforme: str | None = None) -> bool:
    """Une fois pour tout le programme. Renvoie True si l'interception est en place."""
    if (plateforme or sys.platform) != "win32":
        return False
    if getattr(subprocess.Popen, "_s2b_sans_fenetre", False):
        return True
    origine = subprocess.Popen.__init__

    def __init__(self, *args, **kw):
        if len(args) < 13:  # creationflags n'est pas passé en position (jamais dans ce programme)
            kw["creationflags"] = drapeaux(kw.get("creationflags", 0))
        origine(self, *args, **kw)

    subprocess.Popen.__init__ = __init__  # type: ignore[method-assign]
    subprocess.Popen._s2b_sans_fenetre = True  # type: ignore[attr-defined]
    return True
