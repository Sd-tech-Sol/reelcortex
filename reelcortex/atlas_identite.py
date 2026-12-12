"""Graine décorative locale par cerveau. Ne sert jamais aux autorisations."""
from pathlib import Path
import os
import re
import tempfile
from threading import Lock
import uuid

_NOM = "atlas-graine-v1"
_HEX = re.compile(r"[0-9a-f]{32}")
_INITIALISATION = Lock()


def _lire(cible: Path) -> str | None:
    if cible.is_symlink():
        return None
    try:
        with cible.open("rb") as f:
            texte = f.read(34).decode("ascii").strip()
    except (OSError, UnicodeError):
        return None
    return texte if _HEX.fullmatch(texte) else None


def graine(interne: Path) -> str | None:
    """Stable si le cerveau se déplace. Aucune donnée des fiches, chemins ou comptes."""
    cible = interne / _NOM
    trouvee = _lire(cible)
    if trouvee:
        return trouvee
    # Plusieurs vues, notamment la veille multiécran, ouvrent le même cerveau
    # ensemble. Seule la création passe par le verrou; les lectures restent libres.
    with _INITIALISATION:
        return _initialiser(interne, cible)


def _initialiser(interne: Path, cible: Path) -> str | None:
    trouvee = _lire(cible)
    if trouvee:
        return trouvee
    if not interne.is_dir() or cible.is_symlink():
        return None
    if cible.exists():
        return _lire(cible)  # un autre processus a pu publier le lien entre-temps
    valeur = uuid.uuid4().hex
    temporaire = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", dir=interne,
                                         prefix=".atlas-", delete=False) as f:
            temporaire = Path(f.name)
            f.write(valeur + "\n")
        try:
            # L’autre appareil ne verra jamais un fichier à moitié écrit.
            os.link(temporaire, cible)
            return valeur
        except FileExistsError:
            return _lire(cible)
        except OSError:
            # FAT / supports sans liens physiques. Ne jamais écraser une graine existante.
            with cible.open("x", encoding="ascii") as f:
                f.write(valeur + "\n")
            return valeur
    except FileExistsError:
        return _lire(cible)
    except OSError:
        return None  # cerveau en lecture seule : repli décoratif du navigateur
    finally:
        if temporaire is not None:
            try:
                temporaire.unlink(missing_ok=True)
            except OSError:
                pass
