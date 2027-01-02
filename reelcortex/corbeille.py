"""Mettre une fiche à la corbeille de l'ordinateur (TASK-153). L'usager le fait depuis la fiche ouverte; une IA branchée, seulement
après son accord à chaque fois (`gestes_ia`).

La fiche et ses images partent dans la corbeille du système (Windows, macOS, Linux), d'où l'on peut les reprendre à leur
place. Certains disques n'ont pas de corbeille (réseau, clé USB, corbeille éteinte) : là, Windows effacerait pour de bon sans
le dire. La fiche est alors rangée dans les fiches écartées du cerveau. Jamais un effacement définitif.
"""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from . import categories, ecriture, evolution, graphe, structure
from .config import Config
from .fiches import lire_entete
from .langue import t
from .recherche import Index

_log = logging.getLogger(__name__)
_EXPLORATEUR = r"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume"
_POLITIQUE = r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer"
DISQUE_FIXE = 3


class SansCorbeille(OSError):
    """Ce disque n'a pas de corbeille : rien n'a bougé."""


def _registre(racine: str, cle: str, nom: str):
    import winreg

    try:
        with winreg.OpenKey(getattr(winreg, racine), cle) as k:
            return winreg.QueryValueEx(k, nom)[0]
    except OSError:
        return None


def _volume(f: Path) -> tuple[int, str]:
    """(genre du disque, son identifiant), comme Windows les donne."""
    import ctypes

    k, racine, nom = ctypes.windll.kernel32, ctypes.create_unicode_buffer(1024), ctypes.create_unicode_buffer(64)
    if not k.GetVolumePathNameW(str(f), racine, 1024):
        return 0, ""
    genre = k.GetDriveTypeW(racine.value)
    return genre, nom.value if k.GetVolumeNameForVolumeMountPointW(racine.value, nom, 64) else ""


def windows_reprendrait(f: Path, taille: int, volume=_volume, registre=_registre) -> bool:
    """Windows mettrait-il ce fichier dans sa corbeille ? Dans le doute, non."""
    try:
        genre, nom = volume(f)
        if genre != DISQUE_FIXE or "{" not in nom:
            return False
        if any(registre(r, _POLITIQUE, "NoRecycleFiles") for r in ("HKEY_CURRENT_USER", "HKEY_LOCAL_MACHINE")):
            return False
        cle = f"{_EXPLORATEUR}\\{nom[nom.index('{'):].rstrip(chr(92))}"
        maximum = registre("HKEY_CURRENT_USER", cle, "MaxCapacity")  # en Mo
        return not registre("HKEY_CURRENT_USER", cle, "NukeOnDelete") and (maximum is None or taille < int(maximum) * 1_000_000)
    except Exception as e:  # noqa: BLE001
        _log.warning("corbeille : état inconnu (%s)", e)
        return False


def _taille(chemins: list[Path]) -> int:
    return sum(x.stat().st_size for c in chemins for x in ([c] if c.is_file() else c.rglob("*")) if x.is_file())


def _jeter(f: Path) -> None:
    faux = os.environ.get("S2B_CORBEILLE")  # les essais ne touchent jamais la vraie corbeille de l'ordinateur
    if faux:
        if faux == "0":
            raise SansCorbeille("pas de corbeille")
        d = Path(faux)
        d.mkdir(parents=True, exist_ok=True)
        os.rename(f, next(x for n in ecriture.noms(f.stem) if not (x := d / f"{n}{f.suffix}").exists()))
        return
    try:
        from send2trash import send2trash
        from send2trash.exceptions import TrashPermissionError
    except ImportError as e:
        raise SansCorbeille(str(e)) from e
    try:
        send2trash(str(f))
    except TrashPermissionError as e:
        raise SansCorbeille(str(e)) from e
    except PermissionError:
        raise
    except OSError as e:
        if getattr(e, "winerror", None) in (5, 32, 33):
            raise PermissionError(*e.args) from e
        raise SansCorbeille(str(e)) from e


def mettre(cfg: Config, rel: str, par: str = "") -> dict:
    """`par` : l'IA qui l'a fait, avec l'accord de l'usager. {titre, ou : « corbeille » ou « ecartees »}. PermissionError : ouverte dans un autre programme, et rien n'a bougé."""
    f = cfg.cerveau / rel
    titre = str(lire_entete(f)[0].get("titre") or f.stem)
    images = f.parent / "img" / f.stem
    avec = [images] if images.is_dir() and not ecriture.est_un_lien(images) else []
    ou = "corbeille"
    try:
        if sys.platform == "win32" and not os.environ.get("S2B_CORBEILLE") and not windows_reprendrait(f, _taille([f, *avec])):
            raise SansCorbeille(t("Ce disque n'a pas de corbeille."))
        _jeter(f)  # la fiche d'abord : si elle est ouverte ailleurs, ses images ne bougent pas
        if f.exists():
            raise PermissionError(13, "toujours là", str(f))
        for d in avec:
            try:
                _jeter(d)
            except OSError as e:  # une image ouverte ailleurs : elle reste à sa place, et la fiche la retrouvera si elle revient
                _log.warning("images d'une fiche mise à la corbeille : restées en place (%s)", type(e).__name__)
    except SansCorbeille as e:
        if not f.is_file():
            raise
        _log.info("corbeille impossible (%s) : fiche rangée dans les fiches écartées", type(e).__name__)
        categories.deplacer_fiche(cfg, rel, f"{categories.ECARTEES}/{rel.split('/')[0]}", None)
        ou = "ecartees"
    index = Index(cfg.interne / "index.sqlite")
    try:
        index.retirer(rel)
    finally:
        index.db.close()
    structure.journaliser(cfg.cerveau, "mise à la corbeille" if ou == "corbeille" else "écartée", "", rel)
    structure.regenerer_index(cfg.cerveau, cfg.categories, graphe.entetes(cfg))
    evolution.evenement(cfg, "corbeille", **({"par": par} if par else {}), texte=t("{0} a mis « {1} » à la corbeille", par, titre) if par and ou == "corbeille"
                        else t("Mise à la corbeille : « {0} »", titre) if ou == "corbeille" else t("Rangée dans les fiches écartées : « {0} »", titre), chemin=rel, categorie=rel.split("/")[0])
    return {"titre": titre, "ou": ou}
