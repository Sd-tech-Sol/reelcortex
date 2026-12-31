"""Écrire sans jamais abîmer ce qui existe (TASK-133, révision de Codex : B01, B02, B13, D02).

- `remplacer` : le nouveau contenu est écrit à côté, vidé sur le disque, relu, puis mis à la place d'un seul coup. Une panne
  ou un disque plein laisse l'ancien fichier intact.
- `creer_si_libre`, `copier_sans_ecraser`, `deplacer_sans_ecraser` : un fichier prend un nom libre d'un seul coup; deux ajouts simultanés donnent deux fichiers.
- `est_un_lien` : lien symbolique ou jonction Windows (qui mène ailleurs), sans confondre avec les fichiers de OneDrive.
"""
from __future__ import annotations

import os
import secrets
import stat
import shutil
import time
from pathlib import Path

_JONCTION = 0xA0000003  # IO_REPARSE_TAG_MOUNT_POINT; OneDrive et les autres nuages ont leurs propres marques


def est_un_lien(p: Path | str) -> bool:
    try:
        s = os.lstat(p)
    except (OSError, ValueError):
        return False
    return stat.S_ISLNK(s.st_mode) or getattr(s, "st_reparse_tag", 0) == _JONCTION


def _a_cote(cible: Path, contenu: str | bytes) -> Path:
    donnees = contenu.encode("utf-8") if isinstance(contenu, str) else contenu
    tmp = cible.with_name(f".{cible.name[:80]}.{secrets.token_hex(4)}.tmp")
    try:
        with tmp.open("xb") as f:
            f.write(donnees)
            f.flush()
            os.fsync(f.fileno())
        if tmp.stat().st_size != len(donnees):
            raise OSError(f"écriture incomplète : {cible.name}")
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return tmp


def remplacer(cible: Path, contenu: str | bytes) -> None:
    cible = Path(cible)
    tmp = _a_cote(cible, contenu)
    try:
        for essai in range(10):
            try:
                os.replace(tmp, cible)
                return
            except PermissionError:  # Windows : un autre programme lit le fichier à cet instant (antivirus, nuage)
                if os.name != "nt" or essai == 9:
                    raise
                time.sleep(0.05)
    finally:
        tmp.unlink(missing_ok=True)


def _poser_sans_ecraser(tmp: Path, cible: Path) -> bool:
    """Donne son nom définitif au fichier; faux si le nom est déjà pris, même pris à l'instant par un autre programme."""
    if os.name == "nt":
        try:
            os.rename(tmp, cible)  # sous Windows, échoue si le nom existe
            return True
        except FileExistsError:
            return False
    try:
        os.link(tmp, cible)
    except FileExistsError:
        return False
    except OSError:  # disque sans liens physiques (clé USB) : réserver le nom, puis y mettre le contenu
        try:
            cible.open("xb").close()
        except FileExistsError:
            return False
        try:
            os.replace(tmp, cible)
        except BaseException:
            cible.unlink(missing_ok=True)  # seulement notre réservation vide
            raise
        return True
    tmp.unlink(missing_ok=True)
    return True


def creer_si_libre(cible: Path, contenu: str | bytes) -> bool:
    """Crée ce fichier s'il n'existe pas. Faux si le nom est pris, même pris à l'instant par un autre programme."""
    tmp = _a_cote(cible, contenu)
    try:
        return _poser_sans_ecraser(tmp, cible)
    finally:
        tmp.unlink(missing_ok=True)


def noms(base: str, suffixe: str = ""):
    """`base`, `base-2`, `base-3`…"""
    yield f"{base}{suffixe}"
    i = 2
    while True:
        yield f"{base}-{i}{suffixe}"
        i += 1


def copier_sans_ecraser(source: Path, dossier: Path, base: str, suffixe: str) -> Path:
    dossier.mkdir(parents=True, exist_ok=True)
    tmp = dossier / f".{secrets.token_hex(6)}.tmp"
    try:
        shutil.copy2(source, tmp)
        if tmp.stat().st_size != Path(source).stat().st_size:
            raise OSError(f"copie incomplète : {base}{suffixe}")
        for nom in noms(base, suffixe):
            if not os.path.lexists(dossier / nom) and _poser_sans_ecraser(tmp, dossier / nom):
                return dossier / nom
    finally:
        tmp.unlink(missing_ok=True)
    raise AssertionError


def deplacer_sans_ecraser(source: Path, dossier: Path, base: str, suffixe: str) -> Path:
    """Déplace un fichier sous un nom libre; d'un disque à l'autre, l'original ne part qu'une fois la copie complète."""
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in noms(base, suffixe):
        if os.path.lexists(dossier / nom):
            continue
        try:
            if _poser_sans_ecraser(source, dossier / nom):
                return dossier / nom
        except OSError:
            break
    cible = copier_sans_ecraser(source, dossier, base, suffixe)
    Path(source).unlink()
    return cible
