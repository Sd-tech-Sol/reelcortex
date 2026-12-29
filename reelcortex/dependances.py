"""Dépendances nouvelles d'une mutation, pour une version installée (TASK-036, DEC-032).

Rien ici n'exécute de code tiers ni n'installe quoi que ce soit : on lit des roues (fichiers zip) téléchargées
par le conteneur, on les compare à ce que l'ordinateur peut installer et à ce que PyPI publie, et on calcule la
liste exacte des paquets à ajouter. L'installation elle-même se fait hors ligne, sans résolution (`--no-deps`).
"""
from __future__ import annotations

import hashlib
import importlib.metadata as im
import json
import sys
import urllib.request
import zipfile
from email.parser import Parser
from pathlib import Path

from packaging import tags as _tags
from packaging.markers import default_environment
from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import InvalidWheelFilename, canonicalize_name, parse_wheel_filename
from packaging.version import InvalidVersion, Version

from . import __version__
from .langue import t

LIMITE_TOTALE = 1024 * 1024 * 1024  # 1 Gio de roues au plus
TOURS = 3


class ErreurDependances(Exception):
    pass


# ---------------------------------------------------------------------------------------------- l'ordinateur
def cible_hote() -> dict:
    """Ce que l'ordinateur peut installer : étiquettes de roues (ordre de préférence) et marqueurs."""
    etiquettes = [str(x) for x in _tags.sys_tags()]
    plateformes, abis = [], []
    for e in etiquettes:
        _, abi, plat = e.split("-", 2)
        if plat not in plateformes:
            plateformes.append(plat)
        if abi not in abis:
            abis.append(abi)
    return {"python": f"{sys.version_info[0]}{sys.version_info[1]}", "implementation": _tags.interpreter_name(),
            "abis": abis, "plateformes": plateformes, "etiquettes": etiquettes,
            "marqueurs": dict(default_environment())}


def resume_cible(cible: dict) -> dict:
    return {"python": cible["python"], "implementation": cible["implementation"],
            "plateforme": next((p for p in cible.get("plateformes") or [] if not p.startswith("linux_")),
                               (cible.get("plateformes") or ["?"])[0]),
            "systeme": cible["marqueurs"].get("sys_platform")}


def installes(chemins: list[str] | None = None) -> dict[str, str]:
    """Paquets en service (nom normalisé → version), lus dans les dossiers donnés (par défaut sys.path)."""
    out = {}
    for d in im.distributions(path=chemins) if chemins is not None else im.distributions():
        nom = d.metadata.get("Name")
        if nom and canonicalize_name(nom) not in out:
            out[canonicalize_name(nom)] = d.version
    return out


# ---------------------------------------------------------------------------------------------- exigences
def exigence(texte: str) -> Requirement:
    """Une exigence PyPI valide, sinon ErreurDependances (rien qui ressemble à une option pip ou à une adresse)."""
    s = (texte or "").strip()
    if not s or s.startswith("-") or "\n" in s or "\r" in s:
        raise ErreurDependances(t("Dépendance invalide : « {0} »", s[:80]))
    try:
        r = Requirement(s)
    except InvalidRequirement as e:
        raise ErreurDependances(t("Dépendance invalide : « {0} »", s[:80])) from e
    if r.url:
        raise ErreurDependances(t("Dépendance hors PyPI « {0} » : interdite au labo", s[:80]))
    return r


def _vaut(marqueur, env: dict, extras=("",)) -> bool:
    if marqueur is None:
        return True
    return any(marqueur.evaluate({**env, "extra": e}) for e in (extras or ("",)))


def utiles(exigences: list[str], env: dict) -> list[Requirement]:
    """Les exigences qui s'appliquent à cet ordinateur (marqueur vrai)."""
    return [r for r in (exigence(x) for x in exigences) if _vaut(r.marker, env)]


def contraintes(deja: dict[str, str]) -> list[str]:
    """Les versions en service, imposées au téléchargement (jamais ReelCortex lui-même)."""
    out = []
    for nom, version in sorted(deja.items()):
        if nom == "reelcortex":
            continue
        try:
            Version(version)
        except InvalidVersion:
            continue
        out.append(f"{nom}=={version}")
    return out


# ---------------------------------------------------------------------------------------------- les roues
def _sha(f: Path) -> str:
    h = hashlib.sha256()
    with f.open("rb") as fh:
        for bloc in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def lire_roue(f: Path, cible: dict) -> dict:
    """Nom, version, exigences et fichiers d'une roue; ErreurDependances si elle ne peut pas aller sur cet
    ordinateur ou contient ce qu'on refuse (`.pth`, fichiers de ReelCortex, chemins hors du dossier)."""
    try:
        nom, version, _, etiquettes = parse_wheel_filename(f.name)
    except (InvalidWheelFilename, InvalidVersion) as e:
        raise ErreurDependances(t("Nom de roue invalide : {0}", f.name)) from e
    nom = canonicalize_name(nom)
    if nom == "reelcortex":
        raise ErreurDependances(t("Une dépendance ne peut pas s'appeler reelcortex."))
    if not {str(x) for x in etiquettes} & set(cible["etiquettes"]):
        raise ErreurDependances(t("La roue {0} ne convient pas à cet ordinateur.", f.name))
    meta = None
    try:
        with zipfile.ZipFile(f) as z:
            for i in z.infolist():
                n = i.filename
                if i.is_dir():
                    continue
                if n.startswith("/") or "\\" in n or ".." in n.split("/"):
                    raise ErreurDependances(t("Chemin refusé dans {0} : {1}", f.name, n[:120]))
                tete = n.split("/", 1)[0]
                if n.endswith(".pth"):
                    raise ErreurDependances(t("La roue {0} contient un fichier .pth (code lancé au démarrage de "
                                              "Python) : refusée.", f.name))
                if tete == "reelcortex" or (tete.startswith("reelcortex-") and tete.endswith(".dist-info")) or \
                        n.startswith(tete + "/purelib/reelcortex/") or n.startswith(tete + "/platlib/reelcortex/"):
                    raise ErreurDependances(t("La roue {0} remplacerait des fichiers de ReelCortex : refusée.", f.name))
                if tete.endswith(".dist-info") and n.endswith("/METADATA") and n.count("/") == 1:
                    meta = z.read(i).decode("utf-8", "replace")
    except (OSError, zipfile.BadZipFile) as e:
        raise ErreurDependances(t("Roue illisible : {0}", f.name)) from e
    if meta is None:
        raise ErreurDependances(t("Roue sans métadonnées : {0}", f.name))
    requises = Parser().parsestr(meta).get_all("Requires-Dist") or []
    return {"nom": nom, "version": str(version), "fichier": f.name, "sha256": _sha(f), "taille": f.stat().st_size,
            "requises": requises}


def lire_roues(d: Path, cible: dict) -> tuple[dict[str, list[dict]], list[str]]:
    """Toutes les roues d'un dossier, par nom; et les refus (une roue refusée n'est jamais utilisée)."""
    par_nom, refus, total = {}, [], 0
    for f in sorted(d.glob("*")):
        if f.is_symlink() or not f.is_file():
            refus.append(t("Fichier inattendu : {0}", f.name))
            continue
        if f.suffix != ".whl":
            refus.append(t("Fichier inattendu : {0}", f.name))
            continue
        total += f.stat().st_size
        try:
            r = lire_roue(f, cible)
        except ErreurDependances as e:
            refus.append(str(e))
            continue
        par_nom.setdefault(r["nom"], []).append(r)
    if total > LIMITE_TOTALE:
        refus.append(t("Dépendances trop volumineuses ({0} Mo).", total // (1024 * 1024)))
    return par_nom, refus


def requises_de(chemins: list[str] | None = None):
    """Exigences déclarées par les paquets en service (lues dans les mêmes dossiers que `installes`)."""
    table = {}
    for d in im.distributions(path=chemins) if chemins is not None else im.distributions():
        nom = d.metadata.get("Name")
        if nom and canonicalize_name(nom) not in table:
            table[canonicalize_name(nom)] = list(d.requires or [])
    return lambda nom: table.get(canonicalize_name(nom), [])


def _exigence_installee(texte: str) -> Requirement | None:
    """Exigence lue dans un paquet DÉJÀ installé : on la suit si elle est lisible (une adresse directe y est
    tolérée, on ne télécharge rien d'après elle : seul son nom compte)."""
    try:
        return Requirement(texte)
    except InvalidRequirement:
        return None


def fermeture(exigences: list[Requirement], roues: dict[str, list[dict]], deja: dict[str, str], env: dict,
              requises_installees=None) -> dict:
    """Ce qu'il faut ajouter pour satisfaire `exigences` sur cet ordinateur.

    Un paquet déjà en service qui convient est gardé tel quel, MAIS ses propres exigences sont suivies aussi (une
    dépendance peut lui manquer sur cet ordinateur, revue 036 B1); un paquet en service qui ne convient pas est un
    conflit (on ne change jamais une version existante); un paquet absent doit venir d'une roue téléchargée.
    Retourne {"ajouts": [roue…], "manquants": [exigence…], "conflits": [texte…]}."""
    requises_installees = requises_installees or requises_de()
    choisis: dict[str, dict] = {}
    manquants, conflits, vus = [], [], set()
    pile = [(r, tuple(sorted(r.extras)) or ("",)) for r in exigences]
    while pile:
        req, extras = pile.pop()
        nom = canonicalize_name(req.name)
        cle = (nom, str(req.specifier), extras)
        if cle in vus:
            continue
        vus.add(cle)
        if nom == "reelcortex":
            continue
        if nom in deja:
            try:
                ok = req.specifier.contains(Version(deja[nom]), prereleases=True)
            except InvalidVersion:
                ok = False
            if not ok:
                conflits.append(t("{0} {1} est en service; l'amélioration demande {2}", nom, deja[nom], str(req)))
                continue
            for x in requises_installees(nom):  # ses exigences, avec les marqueurs de CET ordinateur
                r2 = _exigence_installee(x)
                if r2 is not None and _vaut(r2.marker, env, extras):
                    if r2.url:
                        if canonicalize_name(r2.name) not in deja:
                            manquants.append(r2.name)
                        continue
                    pile.append((r2, tuple(sorted(r2.extras)) or ("",)))
            continue
        if nom in choisis:
            if not req.specifier.contains(Version(choisis[nom]["version"]), prereleases=True):
                conflits.append(t("Versions incompatibles demandées pour {0}", nom))
                continue
            roue = choisis[nom]
        else:
            candidates = [r for r in roues.get(nom, [])
                          if req.specifier.contains(Version(r["version"]), prereleases=True)]
            if not candidates:
                extras_txt = "[" + ",".join(sorted(req.extras)) + "]" if req.extras else ""
                manquants.append(f"{req.name}{extras_txt}{req.specifier}")
                continue
            roue = max(candidates, key=lambda r: Version(r["version"]))
            choisis[nom] = roue
        for x in roue["requises"]:
            r2 = exigence(x)
            if _vaut(r2.marker, env, extras):
                pile.append((r2, tuple(sorted(r2.extras)) or ("",)))
    return {"ajouts": sorted(choisis.values(), key=lambda r: r["nom"]), "manquants": sorted(set(manquants)),
            "conflits": sorted(set(conflits))}


# ---------------------------------------------------------------------------------------------- PyPI
def lire_pypi(nom: str, version: str) -> dict:
    url = f"https://pypi.org/pypi/{nom}/{version}/json"
    req = urllib.request.Request(url, headers={"User-Agent": f"reelcortex/{__version__} (labo)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read(20 * 1024 * 1024))


def verifier_pypi(roue: dict, lire=lire_pypi) -> str | None:
    """None si PyPI publie exactement ce fichier (même nom, même empreinte); sinon la raison."""
    try:
        data = lire(roue["nom"], roue["version"])
    except Exception as e:  # noqa: BLE001 — réseau, JSON : la roue reste invérifiable, donc refusée
        return t("Empreinte de {0} impossible à vérifier auprès de PyPI : {1}", roue["fichier"], str(e)[:120])
    for u in data.get("urls") or []:
        if u.get("filename") == roue["fichier"]:
            if (u.get("digests") or {}).get("sha256") == roue["sha256"]:
                return None
            return t("L'empreinte de {0} ne correspond pas à celle publiée par PyPI : refusée.", roue["fichier"])
    return t("PyPI ne publie pas le fichier {0} : refusé.", roue["fichier"])


# ---------------------------------------------------------------------------------------------- après l'installation
def en_service(roues: list[Path], chemins: list[str] | None = None) -> bool:
    """Chaque paquet ajouté est en service à la bonne version, avec exactement les octets de sa roue."""
    for f in roues:
        if not f.is_file():
            return False
        nom, version, _, _ = parse_wheel_filename(f.name)
        dists = [d for d in (im.distributions(path=chemins) if chemins is not None else im.distributions())
                 if canonicalize_name(d.metadata.get("Name") or "") == canonicalize_name(nom)]
        if not dists or dists[0].version != str(version):
            return False
        with zipfile.ZipFile(f) as z:
            for i in z.infolist():
                n = i.filename
                tete = n.split("/", 1)[0]
                if i.is_dir() or tete.endswith((".dist-info", ".data")):
                    continue
                cible = Path(dists[0].locate_file(n))
                if not cible.is_file() or cible.is_symlink() or \
                        hashlib.sha256(cible.read_bytes()).hexdigest() != hashlib.sha256(z.read(i)).hexdigest():
                    return False
    return True
