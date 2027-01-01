"""Copie des fiches d'un appareil jumelé, par manifeste (chemin, sha256, date) : lobe réseau et copie synchronisée.

Deux usages :
- « miroir » : le cache d'un LOBE RÉSEAU (`<cerveau>/.s2b/lobes_reseau/<id>/`), en lecture seule pour l'usager,
  que reelcortex tient à l'image de l'autre appareil (c'est un cache : on peut le refaire à tout moment);
- « copie » : une copie synchronisée dans un dossier choisi par l'usager. Règles (R-027) :
  * une fiche modifiée des DEUX côtés depuis la dernière fois (ou différente sans historique) → conflit : la
    version locale reste telle quelle, celle de l'autre appareil est écrite à côté, « (conflit <appareil> <date>) »;
  * une fiche supprimée sur l'autre appareil n'est JAMAIS supprimée ici : elle est seulement proposée;
    l'usager peut la mettre de côté (déplacée dans 00_SYNCHRO_MIS_DE_COTE, rien n'est effacé).

Tout ce qui vient du réseau est vérifié : chemins relatifs sans « .. » ni dossier caché, extensions de fiches et
d'images seulement, taille bornée, contenu contrôlé par son SHA-256 avant d'être écrit (écriture atomique).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
from datetime import datetime
from pathlib import Path

from . import ecriture
from .fiches import RESERVES_WINDOWS
from .recherche import sous_un_refus

ETAT = ".s2b-synchro.json"
DE_COTE = "00_SYNCHRO_MIS_DE_COTE"
EXTENSIONS = {".md", ".webp", ".png", ".jpg", ".jpeg", ".gif"}
MAX_FICHIER = 25 * 1024 ** 2
MAX_FICHIERS = 50_000
DELAI_LISTE = 300  # secondes
_SEGMENT = re.compile(r"^[^\x00-\x1f<>:\"|?*\\/]{1,120}$")


def chemin_sur(chemin) -> str | None:
    """Un chemin relatif venu de l'autre appareil, ou None s'il pourrait sortir du dossier ou viser autre chose."""
    if not isinstance(chemin, str) or not chemin or len(chemin) > 400:
        return None
    parties = chemin.split("/")
    for p in parties:
        if p.split(".")[0].strip().lower() in RESERVES_WINDOWS:  # « nul.md » : refusé partout, la copie doit marcher sous Windows
            return None
        if p in ("", ".", "..") or p.startswith(".") or p.endswith((" ", ".")) or not _SEGMENT.match(p):
            return None
    if re.match(r"^[A-Za-z]:", parties[0]) or parties[0] == DE_COTE:
        return None
    if Path(parties[-1]).suffix.lower() not in EXTENSIONS:
        return None
    return chemin


def _sha(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()


def _ecrire(f: Path, octets: bytes, mtime: float | None = None, seulement_si: str | None = None) -> bool:
    """`seulement_si` : l'empreinte que le fichier doit encore avoir (« » : il n'existe pas). Faux, et rien n'est écrit, sinon."""
    f.parent.mkdir(parents=True, exist_ok=True)
    if seulement_si == "":
        if not ecriture.creer_si_libre(f, octets):
            return False
    elif seulement_si is not None:
        avant = f.read_bytes() if f.is_file() else None
        if avant is None or hashlib.sha256(avant).hexdigest() != seulement_si or not ecriture.remplacer(f, octets, attendu=avant):
            return False
    else:
        ecriture.remplacer(f, octets)
    if mtime:
        try:
            os.utime(f, (mtime, mtime))
        except OSError:
            pass
    return True


def _lire_etat(dossier: Path) -> dict:
    try:
        d = json.loads((dossier / ETAT).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) and isinstance(d.get("fichiers"), dict) else {"fichiers": {}}
    except (OSError, json.JSONDecodeError):
        return {"fichiers": {}}


def _sauver_etat(dossier: Path, etat: dict) -> None:
    _ecrire(dossier / ETAT, json.dumps(etat, ensure_ascii=False, indent=1).encode("utf-8"))


def _meme_fichier(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def _nom_conflit(f: Path, appareil: str) -> Path:
    propre = re.sub(r"[^\w\- ]+", "_", appareil, flags=re.UNICODE).strip()[:30] or "appareil"
    quand = datetime.now().strftime("%Y-%m-%d %H%M")
    cible = f.with_name(f"{f.stem} (conflit {propre} {quand}){f.suffix}")
    i = 2
    while cible.exists():
        cible = f.with_name(f"{f.stem} (conflit {propre} {quand} {i}){f.suffix}")
        i += 1
    return cible


def tirer(client, dossier: Path, appareil_nom: str, mode: str = "copie") -> dict:
    """Ramène ici les fiches de l'appareil distant. `client` : client_appareil.Client épinglé et jumelé."""
    if mode not in ("copie", "miroir"):
        raise ValueError("mode inconnu")
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    racine = dossier.resolve()
    # la première fois, l'autre ordinateur lit toutes ses fiches et ses images pour en calculer l'empreinte (TASK-142) : un appareil
    # éteint se voit tout de suite, mais un appareil qui travaille a le temps de finir
    client.patience = DELAI_LISTE
    try:
        m = client.json("GET", "/api/lan/manifeste")
    finally:
        client.patience = None
    fichiers = m.get("fichiers") if isinstance(m, dict) else None
    if not isinstance(fichiers, list) or len(fichiers) > MAX_FICHIERS:
        raise ValueError("Manifeste invalide")
    illisibles = [x for x in m.get("illisibles") or [] if isinstance(x, str)]  # ne s'ouvre pas là-bas : rien ne dit que c'est effacé
    etat = _lire_etat(dossier)
    avant: dict[str, str] = etat["fichiers"]
    apres: dict[str, str] = {}
    annonces: set[str] = set()  # tout ce que l'autre appareil dit avoir, même refusé ici : rien de cela n'est « supprimé »
    rapport = {"dossier": str(dossier), "fichiers": 0, "nouveaux": 0, "mis_a_jour": 0, "identiques": 0, "gardees_ici": 0,
               "conflits": [], "suppressions_proposees": [], "supprimes_du_cache": 0, "refuses": [], "ecrits": []}
    for e in fichiers:
        if not isinstance(e, dict):
            continue
        chemin = chemin_sur(e.get("chemin"))
        sha = e.get("sha256")
        taille = e.get("taille")
        if chemin:
            annonces.add(chemin)
        if not chemin or not (isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha)) \
                or not isinstance(taille, int) or not 0 <= taille <= MAX_FICHIER:
            rapport["refuses"].append(str(e.get("chemin"))[:200])
            continue
        local = (dossier / chemin)
        try:
            local.resolve().relative_to(racine)
        except ValueError:
            rapport["refuses"].append(chemin)
            continue
        rapport["fichiers"] += 1
        apres[chemin] = sha
        if local.is_symlink():
            rapport["refuses"].append(chemin)
            continue
        sha_local = _sha(local) if local.is_file() else None
        if sha_local == sha:
            rapport["identiques"] += 1
            continue
        if sha_local is not None and mode == "copie" and avant.get(chemin) == sha:
            rapport["gardees_ici"] += 1  # changée seulement ici depuis la dernière fois : la tienne reste
            continue
        statut, octets = client.requete("GET", "/api/lan/fichier", params={"chemin": chemin}, max_octets=MAX_FICHIER)
        if statut != 200 or hashlib.sha256(octets).hexdigest() != sha:
            rapport["refuses"].append(chemin)  # contenu différent de ce qu'annonce le manifeste : jamais écrit
            apres.pop(chemin, None)
            if chemin in avant:
                apres[chemin] = avant[chemin]
            continue
        mtime = e.get("mtime") if isinstance(e.get("mtime"), (int, float)) else None
        # entre la comparaison et l'écriture, la fiche a pu être créée ou corrigée ici : alors les deux versions restent (TASK-151)
        simple = sha_local is None or mode == "miroir" or avant.get(chemin) == sha_local
        if simple and _ecrire(local, octets, mtime, None if mode == "miroir" else sha_local or ""):
            rapport["nouveaux" if sha_local is None else "mis_a_jour"] += 1
            rapport["ecrits"].append(chemin)
        else:
            copie = _nom_conflit(local, appareil_nom)
            _ecrire(copie, octets, mtime)  # les deux versions sont gardées; la locale ne bouge pas
            rapport["conflits"].append({"chemin": chemin, "copie": copie.relative_to(dossier).as_posix()})
    plies = {c.casefold(): c for c in apres}
    for chemin in sorted(set(avant) - set(apres)):
        local = dossier / chemin
        if chemin_sur(chemin) is None or not local.is_file():
            continue
        if chemin in annonces or sous_un_refus(chemin, illisibles):  # refusée cette fois-ci (taille, contenu) : la version d'ici reste
            apres[chemin] = avant[chemin]
            continue
        jumeau = plies.get(chemin.casefold())
        if jumeau is not None and _meme_fichier(local, dossier / jumeau):  # « Pain.md » devenu « pain.md » : le même fichier
            continue
        if mode == "miroir":
            local.unlink()  # cache d'un lobe réseau : il suit l'autre appareil
            rapport["supprimes_du_cache"] += 1
        else:
            rapport["suppressions_proposees"].append(chemin)
            apres[chemin] = avant[chemin]  # reste connu tant que l'usager n'a pas décidé
    etat.update({"appareil": appareil_nom, "derniere": datetime.now().isoformat(timespec="seconds"), "fichiers": apres,
                 "proposees": rapport["suppressions_proposees"]})
    _sauver_etat(dossier, etat)
    return rapport


def mettre_de_cote(dossier: Path, chemins: list) -> dict:
    """Déplace des fiches proposées à la suppression dans 00_SYNCHRO_MIS_DE_COTE/<date>/ (rien n'est effacé)."""
    dossier = Path(dossier)
    etat = _lire_etat(dossier)
    proposees = set(etat.get("proposees") or [])
    cote = dossier / DE_COTE / (datetime.now().strftime("%Y-%m-%d_%H%M%S-") + secrets.token_hex(2))  # jamais deux fois le même
    deplaces = 0
    for c in chemins if isinstance(chemins, list) else []:
        c = chemin_sur(c)
        if not c or c not in proposees:
            continue  # seulement ce que la synchronisation a proposé
        f = dossier / c
        if f.is_file() and not f.is_symlink():
            cible = cote / c
            cible.parent.mkdir(parents=True, exist_ok=True)
            os.replace(f, cible)
            deplaces += 1
        etat["fichiers"].pop(c, None)
        proposees.discard(c)
    etat["proposees"] = sorted(proposees)
    _sauver_etat(dossier, etat)
    return {"deplaces": deplaces, "corbeille": str(cote)}
