"""Gestes propres à chaque système : ouvrir un fichier, le montrer dans l'explorateur, choisir un dossier.

Windows (explorer), macOS (open, Finder) et Linux (xdg-open, gio, gestionnaire de fichiers). Toujours une liste
d'arguments, jamais de shell : un chemin ne peut pas devenir une commande. Si le système n'a pas l'outil voulu,
une erreur claire (OSError) remonte et le serveur la montre telle quelle.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from .langue import t


def _lancer(args: list[str]) -> None:
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _ouvreur_linux() -> list[str] | None:
    for nom, args in (("xdg-open", []), ("gio", ["open"]), ("kde-open", []), ("gnome-open", [])):
        exe = shutil.which(nom)
        if exe:
            return [exe, *args]
    return None


def ouvrir_document(f: Path, plateforme: str | None = None, lancer=_lancer) -> None:
    """Ouvre un fichier (ou un dossier) avec son programme habituel. L'appelant a vérifié ce qu'il ouvre."""
    plateforme = plateforme or sys.platform
    if plateforme == "win32":
        if lancer is _lancer and hasattr(os, "startfile"):
            os.startfile(str(f))  # type: ignore[attr-defined]
        else:
            lancer(["explorer", str(f)])
    elif plateforme == "darwin":
        lancer(["open", str(f)])
    else:
        ouvreur = _ouvreur_linux() if lancer is _lancer else ["xdg-open"]
        if not ouvreur:
            raise OSError(t("Aucun programme pour ouvrir les fichiers (installe xdg-utils). Chemin : {0}", str(f)))
        lancer([*ouvreur, str(f)])


def _montrer_linux(f: Path, lancer) -> None:
    """Sélectionne le fichier si le gestionnaire de fichiers sait le faire (Nautilus, Dolphin, Nemo, Caja),
    sinon ouvre simplement son dossier."""
    if f.is_file() and lancer is _lancer:
        for nom, args in (("nautilus", ["--select"]), ("dolphin", ["--select"]), ("nemo", []), ("caja", ["--select"])):
            exe = shutil.which(nom)
            if exe:
                lancer([exe, *args, str(f)])
                return
    ouvrir_document(f.parent if f.is_file() else f, "linux", lancer)


def montrer_dans_explorateur(f: Path, plateforme: str | None = None, lancer=_lancer) -> None:
    """Explorateur Windows (fichier sélectionné), Finder sur macOS (révélé), gestionnaire de fichiers ailleurs."""
    plateforme = plateforme or sys.platform
    if plateforme == "win32":
        lancer(["explorer", f"/select,{f}"])
    elif plateforme == "darwin":
        lancer(["open", "-R", str(f)])
    else:
        _montrer_linux(f, lancer)


# ---------- « Parcourir… » : fenêtre de choix de dossier, sur l'ordi où tourne le serveur
def _choisir_tkinter(titre: str, depart: Path, doit_exister: bool) -> str | None:
    import tkinter
    from tkinter import filedialog

    racine = tkinter.Tk()
    try:
        racine.withdraw()
        racine.attributes("-topmost", True)
        return filedialog.askdirectory(parent=racine, title=titre, initialdir=str(depart),
                                       mustexist=doit_exister) or ""
    finally:
        racine.destroy()


def _choisir_mac(titre: str, depart: Path, _doit_exister: bool) -> str | None:
    script = (f'POSIX path of (choose folder with prompt "{titre.replace(chr(34), "")}" '
              f'default location POSIX file "{str(depart).replace(chr(34), "")}")')
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=600)
    if r.returncode != 0:  # « Annuler » donne aussi un code d'erreur
        return ""
    return r.stdout.strip()


def _choisir_linux(titre: str, depart: Path, _doit_exister: bool) -> str | None:
    if shutil.which("zenity"):
        args = ["zenity", "--file-selection", "--directory", f"--title={titre}", f"--filename={depart}/"]
    elif shutil.which("kdialog"):
        args = ["kdialog", "--getexistingdirectory", str(depart), "--title", titre]
    else:
        raise OSError("ni zenity ni kdialog")
    r = subprocess.run(args, capture_output=True, text=True, timeout=600)
    return r.stdout.strip() if r.returncode == 0 else ""


class ChoixImpossible(RuntimeError):
    """Aucune fenêtre de choix sur ce système : l'interface demande de taper le chemin."""


def choisir_dossier(titre: str, depart: Path | None = None, doit_exister: bool = False,
                    plateforme: str | None = None, essais=None) -> str | None:
    """Chemin choisi, None si annulé. Essaie tkinter, puis l'outil natif (osascript, zenity/kdialog)."""
    plateforme = plateforme or sys.platform
    depart = depart if depart and depart.exists() else Path.home()
    if essais is None:
        essais = [_choisir_tkinter]
        if plateforme == "darwin":
            essais.append(_choisir_mac)
        elif plateforme not in ("win32", "cygwin"):
            essais.append(_choisir_linux)
    for essai in essais:
        try:
            chemin = essai(titre, depart, doit_exister)
        except Exception:  # noqa: BLE001 - outil absent ou sans écran : on passe au suivant
            continue
        return str(Path(chemin)) if chemin else None
    raise ChoixImpossible(t("Fenêtre de choix indisponible : tape le chemin du dossier."))
