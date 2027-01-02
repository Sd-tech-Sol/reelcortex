"""Écrire sans jamais abîmer ce qui existe (TASK-133, révision de Codex : B01, B02, B13, D02).

- `remplacer` : le nouveau contenu est écrit à côté, vidé sur le disque, relu, puis mis à la place d'un seul coup. Une panne
  ou un disque plein laisse l'ancien fichier intact.
- `modifier` : changer une partie d'un texte. Si un autre programme y a touché entre la lecture et l'écriture, on repart de sa
  version (TASK-151).
- `creer_si_libre`, `copier_sans_ecraser`, `deplacer_sans_ecraser` : un fichier prend un nom libre d'un seul coup; deux ajouts simultanés donnent deux fichiers.
- `est_un_lien` : lien symbolique ou jonction Windows (qui mène ailleurs), sans confondre avec les fichiers de OneDrive.
"""
from __future__ import annotations

import errno
import os
import secrets
import stat
import shutil
import time
from pathlib import Path
from typing import Callable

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


def _patiemment(action: Callable[[], None]) -> None:
    """Sous Windows, un autre programme lit parfois le fichier à cet instant (antivirus, nuage) : on insiste une demi-seconde."""
    for essai in range(10):
        try:
            return action()
        except PermissionError:
            if os.name != "nt" or essai == 9:
                raise
            time.sleep(0.05)


def lire_ou_rien(f: Path) -> bytes | None:
    """None seulement si le fichier n'existe pas. Illisible (pris par un autre programme), ce n'est PAS vide : OSError."""
    lu: list[bytes] = []
    try:
        _patiemment(lambda: lu.append(Path(f).read_bytes()))
    except FileNotFoundError:
        return None
    return lu[0]


def mettre_de_cote(f: Path) -> None:
    """Un fichier abîmé est gardé à côté avant d'être remplacé par un neuf."""
    f = Path(f)
    _patiemment(lambda: os.replace(f, f.with_name(f"{f.stem}.abime-{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}{f.suffix}")))


def remplacer(cible: Path, contenu: str | bytes, attendu: bytes | None = None) -> bool:
    """`attendu` : ce que le fichier contenait à la lecture. Faux, et rien n'est écrit, s'il a changé depuis."""
    cible = Path(cible)
    tmp = _a_cote(cible, contenu)
    fait = [True]

    def poser():
        if attendu is not None and cible.read_bytes() != attendu:
            fait[0] = False
        else:
            os.replace(tmp, cible)
    try:
        _patiemment(poser)
        return fait[0]
    finally:
        tmp.unlink(missing_ok=True)


def modifier(cible: Path, changer: Callable[[str], str]) -> None:
    cible = Path(cible)
    for essai in range(20):
        avant = cible.read_bytes()
        if remplacer(cible, changer(avant.decode("utf-8").replace("\r\n", "\n")), attendu=avant):
            return
        time.sleep(0.01 * essai)
    from .langue import t
    raise OSError(t("« {0} » est modifiée sans arrêt par un autre programme : rien n'a été changé. Réessaie dans un instant.",
                    cible.name))


def _poser_sans_ecraser(tmp: Path, cible: Path) -> bool:
    """Donne son nom définitif au fichier; faux si le nom est déjà pris, même pris à l'instant par un autre programme."""
    if os.name == "nt":
        try:
            _patiemment(lambda: os.rename(tmp, cible))  # sous Windows, échoue si le nom existe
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
    try:
        os.unlink(tmp)
    except FileNotFoundError:
        pass
    except OSError:
        cible.unlink(missing_ok=True)  # l'original ne peut pas partir : jamais deux exemplaires
        raise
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


def _pareils(a: Path, b: Path) -> bool:
    with open(a, "rb") as x, open(b, "rb") as y:
        while True:
            p, q = x.read(1 << 20), y.read(1 << 20)
            if p != q:
                return False
            if not p:
                return True


def deplacer_sans_ecraser(source: Path, dossier: Path, base: str, suffixe: str) -> Path:
    """Déplace un fichier sous un nom libre. Ouvert dans un autre programme, il reste où il est, sans copie (TASK-151).
    D'un disque à l'autre, l'original ne part qu'une fois la copie complète et encore pareille à lui."""
    source = Path(source)
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in noms(base, suffixe):
        if os.path.lexists(dossier / nom):
            continue
        try:
            if _poser_sans_ecraser(source, dossier / nom):
                return dossier / nom
        except OSError as e:
            if e.errno != errno.EXDEV:
                raise
            break
    for _ in range(10):
        cible = copier_sans_ecraser(source, dossier, base, suffixe)
        try:
            if _pareils(source, cible):
                source.unlink()
                return cible
        except BaseException:
            cible.unlink(missing_ok=True)
            raise
        cible.unlink()  # corrigé pendant la copie : on recopie la version corrigée
    raise OSError(errno.EBUSY, f"modifié sans arrêt : {source.name}")


def deplacer_dossier(source: Path, cible: Path) -> None:
    """Un dossier entier, d'un seul coup; ouvert ailleurs, il reste où il est."""
    try:
        _patiemment(lambda: os.rename(source, cible))
    except OSError as e:
        if e.errno != errno.EXDEV:
            raise
        shutil.copytree(source, cible)
        shutil.rmtree(source, ignore_errors=True)
