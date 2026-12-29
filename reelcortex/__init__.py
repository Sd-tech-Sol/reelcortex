"""reelcortex : des vidéos courtes vers un cerveau numérique de fiches."""

__version__ = "0.11.14"

# Sous Windows : aucun programme lancé (claude, codex, ffmpeg…) n'ouvre de fenêtre de console (TASK-089).
from . import fenetres as _fenetres  # noqa: E402

_fenetres.installer()
