"""« Tester mon ordi » : ce que l'ordinateur peut faire, et ce qu'on conseille.

Les seuils du mode 100 % local viennent d'estimations publiques pour qwen2.5vl:7b (modèle par défaut
d'Ollama ici) : environ 6 Go de mémoire vidéo en quantification Q4_K_M (llmconfigurator.com,
bestllmfor.com, consultés le 2026-11-27). On conseille donc une carte NVIDIA de 8 Go et 16 Go de mémoire.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from .langue import t

VRAM_MIN_LOCAL = 6
VRAM_CONSEIL_LOCAL = 8
RAM_MIN_LOCAL = 16
DISQUE_MIN_GO = 5


def memoire_go() -> float | None:
    try:
        if sys.platform == "win32":
            import ctypes

            class Etat(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            e = Etat()
            e.dwLength = ctypes.sizeof(Etat)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e))  # type: ignore[attr-defined]
            return e.ullTotalPhys / 1024 ** 3
        if Path("/proc/meminfo").exists():
            for ligne in Path("/proc/meminfo").read_text().splitlines():
                if ligne.startswith("MemTotal:"):
                    return int(ligne.split()[1]) / 1024 ** 2
        if sys.platform == "darwin":
            r = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=5)
            return int(r.stdout.strip()) / 1024 ** 3
    except Exception:
        return None
    return None


def cartes_nvidia() -> list[dict]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    try:
        r = subprocess.run([exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10)
    except Exception:
        return []
    cartes = []
    for ligne in r.stdout.strip().splitlines():
        nom, _, mo = ligne.rpartition(",")
        try:
            cartes.append({"nom": nom.strip(), "vram_go": round(int(mo.strip()) / 1024, 1)})
        except ValueError:
            continue
    return cartes


def outil(nom: str) -> str | None:
    return shutil.which(nom)


def analyser(dossier: Path | None = None) -> dict:
    ram = memoire_go()
    cartes = cartes_nvidia()
    vram = max((c["vram_go"] for c in cartes), default=0.0)
    try:
        libre = shutil.disk_usage(dossier or Path.home()).free / 1024 ** 3
    except OSError:
        libre = None
    try:
        from .telechargement import ffmpeg_exe

        ffmpeg = bool(ffmpeg_exe())
    except Exception:
        ffmpeg = False
    outils = {n: bool(outil(n)) for n in ("claude", "codex", "ollama")}

    conseils: list[dict] = []
    # Moteur 100 % local
    if vram >= VRAM_CONSEIL_LOCAL and (ram or 0) >= RAM_MIN_LOCAL:
        local = ("ok", t("Le mode 100 % local devrait bien marcher (carte {0:g} Go, mémoire {1:.0f} Go). "
                         "Qualité des fiches un peu moins bonne qu'avec Claude.", vram, ram))
    elif vram >= VRAM_MIN_LOCAL:
        local = ("attention", t("Mode local possible mais juste (carte {0:g} Go; {1} Go conseillés).", vram, VRAM_CONSEIL_LOCAL))
    else:
        local = ("deconseille", t("Mode local déconseillé : pas de carte NVIDIA d'au moins "
                                  "{0} Go. Il marcherait sur le processeur, mais très lentement.", VRAM_MIN_LOCAL))
    conseils.append({"sujet": t("Moteur 100 % local (Ollama)"), "niveau": local[0], "texte": local[1]})
    # Transcription de la voix
    if cartes:
        conseils.append({"sujet": t("Transcription de la voix"), "niveau": "ok",
                         "texte": t("Ta carte NVIDIA accélère la transcription : la qualité « small » ou « medium » "
                                    "reste rapide.")})
    else:
        conseils.append({"sujet": t("Transcription de la voix"), "niveau": "attention",
                         "texte": t("Pas de carte NVIDIA : la transcription utilise le processeur. Garde « small » "
                                    "(ou « base » si c'est lent).")})
    if libre is not None and libre < DISQUE_MIN_GO:
        conseils.append({"sujet": t("Espace disque"), "niveau": "attention",
                         "texte": t("Il reste {0:.1f} Go : libère de la place (les vidéos sont gardées "
                                    "seulement le temps du traitement).", libre)})
    if not ffmpeg:
        conseils.append({"sujet": "ffmpeg", "niveau": "deconseille",
                         "texte": t("ffmpeg manque : relance l'installation (INSTALLER.cmd).")})
    return {
        "systeme": {"win32": "Windows", "linux": "Linux", "darwin": "macOS"}.get(sys.platform, sys.platform),
        "processeurs": os.cpu_count(),
        "memoire_go": round(ram, 1) if ram else None,
        "cartes": cartes,
        "disque_libre_go": round(libre, 1) if libre is not None else None,
        "outils": {**outils, "ffmpeg": ffmpeg},
        "conseils": conseils,
    }
