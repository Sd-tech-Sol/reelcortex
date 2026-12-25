"""Sauvegarde du cerveau dans un dossier synchronisé avec un nuage (TASK-103).

OWNER (2026-12-25) : « que tous les fichiers du cerveau… il y ait une copie sur son PC et sur Internet ». ReelCortex ne
parle à aucun service de nuage : il copie le cerveau dans un dossier que la personne choisit (celui de OneDrive,
Google Drive, Dropbox, iCloud Drive, une clé USB…) et c'est ce service qui l'envoie dans son nuage. Rien ne passe par
un serveur à nous.

- Copie incrémentale : seulement ce qui a changé depuis la dernière fois (taille et date).
- Les bases internes vivantes (`.s2b/etat.sqlite`, `tri.sqlite`) sont copiées par l'API de sauvegarde de SQLite, donc
  toujours cohérentes; l'index de recherche se reconstruit et n'est pas copié; le labo et les fichiers temporaires non
  plus; les fichiers vidéo seulement si on le demande (ils sont lourds).
- Chiffrement facultatif (AES-256-GCM, clé tirée du mot de passe par scrypt) : le contenu ET les noms des fichiers
  sont illisibles dans le nuage. Sans le mot de passe, la sauvegarde chiffrée ne peut pas être restaurée.
- Un fichier effacé du cerveau n'est jamais effacé de la sauvegarde : il passe dans `anciens/` (ou reste chiffré,
  noté comme retiré), et la restauration ne le ramène pas.
- La restauration écrit dans un dossier vide, jamais par-dessus un cerveau.
"""
from __future__ import annotations

import base64
import json
import os
import re
import secrets
import shutil
import sqlite3
import struct
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path, PurePosixPath

from .config import DOSSIER_INTERNE, dossier_config_utilisateur
from .langue import t

FICHIER = "sauvegarde.json"            # réglages, dans .s2b du cerveau
RACINE = "ReelCortex-sauvegarde"        # dossier créé dans la destination
FREQUENCES = (1, 6, 24, 168)            # heures
DEFAUT = {"actif": False, "dossier": "", "frequence_h": 24, "videos": False, "chiffrer": False,
          "derniere": "", "bilan": {}, "erreur": ""}
VIDEOS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv", ".m4v", ".flv", ".mpg", ".mpeg", ".3gp"}
BASES_VIVANTES = {"etat.sqlite", "tri.sqlite"}
SAUTER_INTERNE = {FICHIER, "labo", "index.sqlite", "lobes", "lobes_reseau", "apercus", "cache", "tmp"}
SAUTER_NOMS = {".git", "__pycache__", "node_modules", ".DS_Store", "Thumbs.db", "desktop.ini"}
MORCEAU = 1 << 20                       # 1 Mio par morceau chiffré
ENTETE = b"RCS1"
JETON = b"reelcortex-sauvegarde"
SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1}

_verrou = threading.Lock()


# ------------------------------------------------------------------ réglages
def _fichier(cerveau: Path) -> Path:
    return Path(cerveau) / DOSSIER_INTERNE / FICHIER


def reglages(cerveau: Path) -> dict:
    d = dict(DEFAUT)
    try:
        d.update(json.loads(_fichier(cerveau).read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    return d


def _ecrire(cerveau: Path, d: dict) -> None:
    f = _fichier(cerveau)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)


def _cle_coffre(cerveau: Path) -> str:
    return str(Path(cerveau).resolve())


def _coffre() -> Path:
    return dossier_config_utilisateur() / "sauvegardes.json"


def _lire_coffre() -> dict:
    try:
        return json.loads(_coffre().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _ecrire_coffre(d: dict) -> None:
    f = _coffre()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(f)


def a_un_mot_de_passe(cerveau: Path) -> bool:
    return _cle_coffre(cerveau) in _lire_coffre()


def _deriver(mot_de_passe: str, sel: bytes) -> bytes:
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    return Scrypt(salt=sel, length=32, **SCRYPT).derive(mot_de_passe.encode("utf-8"))


def definir_mot_de_passe(cerveau: Path, mot_de_passe: str) -> None:
    """Clé tirée du mot de passe, gardée sur cet ordi (hors du cerveau et de la sauvegarde); le mot de passe, jamais."""
    if len(mot_de_passe) < 8:
        raise ValueError(t("Le mot de passe doit avoir au moins 8 caractères."))
    sel = secrets.token_bytes(16)
    cle = _deriver(mot_de_passe, sel)
    d = _lire_coffre()
    d[_cle_coffre(cerveau)] = {"sel": base64.b64encode(sel).decode(), "cle": base64.b64encode(cle).decode()}
    _ecrire_coffre(d)


def oublier_mot_de_passe(cerveau: Path) -> None:
    d = _lire_coffre()
    if d.pop(_cle_coffre(cerveau), None) is not None:
        _ecrire_coffre(d)


def modifier(cerveau: Path, champs: dict) -> dict:
    d = reglages(cerveau)
    if "dossier" in champs:
        dossier = str(champs["dossier"] or "").strip()
        if dossier:
            p = Path(dossier).expanduser()
            if not p.is_absolute():
                raise ValueError(t("Donne le chemin complet du dossier."))
            if not p.is_dir():
                raise ValueError(t("Dossier introuvable : {0}", p))
            c = Path(cerveau).resolve()
            if p.resolve() == c or c in p.resolve().parents:
                raise ValueError(t("La sauvegarde ne peut pas être dans le cerveau lui-même."))
            dossier = str(p.resolve())
        d["dossier"] = dossier
    if "frequence_h" in champs:
        f = int(champs["frequence_h"])
        if f not in FREQUENCES:
            raise ValueError(t("Fréquence inconnue."))
        d["frequence_h"] = f
    if "videos" in champs:
        d["videos"] = bool(champs["videos"])
    if champs.get("mot_de_passe"):
        definir_mot_de_passe(cerveau, str(champs["mot_de_passe"]))
    if "chiffrer" in champs:
        if champs["chiffrer"] and not a_un_mot_de_passe(cerveau):
            raise ValueError(t("Choisis d'abord un mot de passe pour chiffrer la sauvegarde."))
        d["chiffrer"] = bool(champs["chiffrer"])
    if "actif" in champs:
        if champs["actif"] and not d["dossier"]:
            raise ValueError(t("Choisis d'abord le dossier de la sauvegarde."))
        d["actif"] = bool(champs["actif"])
    _ecrire(cerveau, d)
    return d


def destination(cerveau: Path, d: dict | None = None) -> Path | None:
    d = d or reglages(cerveau)
    if not d.get("dossier"):
        return None
    nom = re.sub(r"[^\w .-]+", "_", Path(cerveau).name).strip() or "cerveau"
    return Path(d["dossier"]) / RACINE / (nom + (" (chiffre)" if d.get("chiffrer") else ""))


def a_faire(cerveau: Path, maintenant: float | None = None) -> bool:
    d = reglages(cerveau)
    if not d.get("actif") or not d.get("dossier"):
        return False
    if not d.get("derniere"):
        return True
    try:
        derniere = datetime.fromisoformat(d["derniere"]).timestamp()
    except ValueError:
        return True
    return (maintenant or time.time()) - derniere >= d["frequence_h"] * 3600 - 60


def suggestions() -> list[dict]:
    """Les dossiers de nuage déjà installés sur cet ordi (OneDrive, Google Drive, Dropbox, iCloud Drive)."""
    maison = Path.home()
    vus, out = set(), []

    def ajouter(nom: str, p: Path) -> None:
        try:
            if p.is_dir() and p.resolve() not in vus:
                vus.add(p.resolve())
                out.append({"nom": nom, "chemin": str(p)})
        except OSError:
            pass

    for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        if os.environ.get(var):
            ajouter("OneDrive", Path(os.environ[var]))
    for p in sorted(maison.glob("OneDrive*")):
        ajouter("OneDrive", p)
    for nom in ("Google Drive", "My Drive", "Mon Drive"):
        ajouter("Google Drive", maison / nom)
    if os.name == "nt":  # Google Drive pour ordinateur, sous Windows : un lecteur G:\Mon Drive
        for lettre in "GHIJ":
            for nom in ("My Drive", "Mon Drive"):
                ajouter("Google Drive", Path(f"{lettre}:/") / nom)
    cloud = maison / "Library" / "CloudStorage"
    if cloud.is_dir():
        for p in sorted(cloud.iterdir()):
            n = p.name.lower()
            nom = "Google Drive" if "google" in n else "OneDrive" if "onedrive" in n else "Dropbox" if "dropbox" in n else p.name
            ajouter(nom, p / "My Drive" if (p / "My Drive").is_dir() else p)
    ajouter("Dropbox", maison / "Dropbox")
    ajouter("iCloud Drive", maison / "iCloudDrive")
    ajouter("iCloud Drive", maison / "Library" / "Mobile Documents" / "com~apple~CloudDocs")
    return out


# ------------------------------------------------------------------ quoi sauvegarder
def _fichiers(cerveau: Path, videos: bool, dossiers: list | None = None):
    """(chemin relatif en / , chemin absolu) de tout ce qui compte dans le cerveau; `dossiers` reçoit les dossiers."""
    cerveau = Path(cerveau)
    for dossier, sous, noms in os.walk(cerveau):
        d = Path(dossier)
        rel_d = d.relative_to(cerveau)
        interne = rel_d.parts[:1] == (DOSSIER_INTERNE,)
        sous[:] = [s for s in sous if s not in SAUTER_NOMS and not (interne and len(rel_d.parts) == 1 and s in SAUTER_INTERNE)]
        if dossiers is not None:
            dossiers.extend((rel_d / x).as_posix() for x in sous)
        for n in noms:
            if n in SAUTER_NOMS or n.endswith((".tmp", ".part", "-journal", "-wal", "-shm")) or n.startswith("~$"):
                continue
            if interne and len(rel_d.parts) == 1 and n in SAUTER_INTERNE:
                continue
            if not videos and Path(n).suffix.lower() in VIDEOS:
                continue
            yield (rel_d / n).as_posix(), d / n


def _copie_sqlite(source: Path, cible: Path) -> None:
    src = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
    try:
        dst = sqlite3.connect(cible)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()


def _sur(rel: str) -> str:
    """Un chemin relatif sans « .. » ni racine : une sauvegarde trafiquée n'écrit jamais hors de sa destination."""
    p = PurePosixPath(rel)
    if p.is_absolute() or any(x in ("..", "") for x in p.parts) or ":" in p.parts[0]:
        raise ValueError(t("Chemin refusé dans la sauvegarde : {0}", rel))
    return p.as_posix()


# ------------------------------------------------------------------ chiffrement
def _aes(cle: bytes):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return AESGCM(cle)


def _chiffrer_fichier(cle: bytes, source: Path, cible: Path, ident: str) -> int:
    aes, n = _aes(cle), 0
    tmp = cible.with_name(cible.name + ".tmp")
    with source.open("rb") as e, tmp.open("wb") as s:
        s.write(ENTETE)
        while True:
            bloc = e.read(MORCEAU)
            if not bloc and n:
                break
            nonce = secrets.token_bytes(12)
            ct = aes.encrypt(nonce, bloc, f"{ident}:{n}".encode())
            s.write(struct.pack(">I", len(ct)) + nonce + ct)
            n += 1
            if not bloc:
                break
    tmp.replace(cible)
    return n


def _dechiffrer_fichier(cle: bytes, source: Path, cible: Path, ident: str, morceaux: int) -> None:
    aes, n = _aes(cle), 0
    tmp = cible.with_name(cible.name + ".tmp")
    with source.open("rb") as e, tmp.open("wb") as s:
        if e.read(4) != ENTETE:
            raise ValueError(t("Fichier de sauvegarde abîmé."))
        while True:
            tete = e.read(4)
            if not tete:
                break
            (taille,) = struct.unpack(">I", tete)
            nonce, ct = e.read(12), e.read(taille)
            s.write(aes.decrypt(nonce, ct, f"{ident}:{n}".encode()))
            n += 1
    if n != morceaux:  # morceaux retirés ou ajoutés : on refuse
        tmp.unlink(missing_ok=True)
        raise ValueError(t("Fichier de sauvegarde abîmé."))
    tmp.replace(cible)


def _cle_et_sel(cerveau: Path) -> tuple[bytes, bytes]:
    d = _lire_coffre().get(_cle_coffre(cerveau))
    if not d:
        raise ValueError(t("Choisis d'abord un mot de passe pour chiffrer la sauvegarde."))
    return base64.b64decode(d["cle"]), base64.b64decode(d["sel"])


# ------------------------------------------------------------------ sauvegarder
def _lire_manifeste(dest: Path, cle: bytes | None) -> dict:
    try:
        if cle is None:
            return json.loads((dest / "manifeste.json").read_text(encoding="utf-8"))
        brut = (dest / "manifeste.chiffre").read_bytes()
        return json.loads(_aes(cle).decrypt(brut[:12], brut[12:], b"manifeste"))
    except (OSError, ValueError):
        return {}
    except Exception:  # noqa: BLE001 - autre clé (mot de passe changé) : on repart d'une sauvegarde complète
        return {}


def _ecrire_manifeste(dest: Path, m: dict, cle: bytes | None) -> None:
    donnees = json.dumps(m, ensure_ascii=False).encode("utf-8")
    if cle is None:
        f, contenu = dest / "manifeste.json", donnees
    else:
        nonce = secrets.token_bytes(12)
        f, contenu = dest / "manifeste.chiffre", nonce + _aes(cle).encrypt(nonce, donnees, b"manifeste")
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_bytes(contenu)
    tmp.replace(f)


LISEZ_MOI = """ReelCortex — sauvegarde / backup

FR : Ce dossier est une sauvegarde d'un cerveau ReelCortex. Pour la récupérer : ReelCortex › Réglages › Essentiel ›
Sauvegarde dans ton nuage › « Restaurer une sauvegarde… », choisis ce dossier et un dossier vide. Si elle est chiffrée,
il faut son mot de passe. Ne modifie pas les fichiers ici à la main.

EN: This folder is a backup of a ReelCortex brain. To get it back: ReelCortex › Settings › Essentials ›
Backup to your cloud › "Restore a backup…", pick this folder and an empty folder. If it is encrypted, you need its
password. Do not edit the files here by hand.
"""


def sauvegarder(cerveau: Path, arret: threading.Event | None = None) -> dict:
    cerveau = Path(cerveau)
    d = reglages(cerveau)
    dest = destination(cerveau, d)
    if dest is None:
        raise ValueError(t("Choisis d'abord le dossier de la sauvegarde."))
    if not Path(d["dossier"]).is_dir():
        raise ValueError(t("Dossier introuvable : {0}", d["dossier"]))
    if not _verrou.acquire(blocking=False):
        raise RuntimeError(t("Une sauvegarde est déjà en cours."))
    debut = time.time()
    try:
        cle = sel = None
        if d.get("chiffrer"):
            cle, sel = _cle_et_sel(cerveau)
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "LISEZ-MOI.txt").write_text(LISEZ_MOI, encoding="utf-8")
        if cle is not None:
            nonce = secrets.token_bytes(12)
            (dest / "cle.json").write_text(json.dumps({
                "kdf": "scrypt", **SCRYPT, "sel": base64.b64encode(sel).decode(),
                "verif": base64.b64encode(nonce + _aes(cle).encrypt(nonce, JETON, b"verif")).decode()}), encoding="utf-8")
        ancien = _lire_manifeste(dest, cle)
        anciens = ancien.get("fichiers", {})
        nouveaux, bilan = {}, {"copies": 0, "inchanges": 0, "retires": 0, "octets": 0, "chiffre": cle is not None}
        tmpdir = Path(tempfile.mkdtemp(prefix="s2b-sauvegarde-"))
        dossiers: list[str] = []  # même vides (boîte de dépôt, sujet sans fiche) : ils reviennent à la restauration
        try:
            for rel, chemin in _fichiers(cerveau, d.get("videos", False), dossiers):
                if arret is not None and arret.is_set():
                    raise RuntimeError(t("Sauvegarde interrompue."))
                try:
                    st = chemin.stat()
                except OSError:
                    continue
                e = anciens.get(rel)
                vivante = rel.startswith(f"{DOSSIER_INTERNE}/") and chemin.name in BASES_VIVANTES
                if e and not vivante and e.get("taille") == st.st_size and e.get("mtime") == int(st.st_mtime):
                    nouveaux[rel] = e
                    bilan["inchanges"] += 1
                    continue
                source = chemin
                if vivante:  # copie cohérente même pendant l'apprentissage
                    source = tmpdir / chemin.name
                    _copie_sqlite(chemin, source)
                entree = {"taille": st.st_size, "mtime": int(st.st_mtime)}
                if cle is None:
                    cible = dest / "fiches" / rel
                    cible.parent.mkdir(parents=True, exist_ok=True)
                    tmp = cible.with_name(cible.name + ".tmp")
                    shutil.copyfile(source, tmp)
                    tmp.replace(cible)
                else:
                    ident = (e or {}).get("id") or secrets.token_hex(16)
                    (dest / "donnees").mkdir(exist_ok=True)
                    entree["id"] = ident
                    entree["morceaux"] = _chiffrer_fichier(cle, source, dest / "donnees" / ident, ident)
                nouveaux[rel] = entree
                bilan["copies"] += 1
                bilan["octets"] += st.st_size
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
        retires = dict(ancien.get("retires", {}))
        jour = datetime.now().strftime("%Y-%m-%d_%H%M")
        for rel, e in anciens.items():
            if rel in nouveaux:
                continue
            bilan["retires"] += 1
            if cle is None:  # jamais effacé : rangé dans anciens/
                vieux = dest / "fiches" / rel
                if vieux.exists():
                    cible = dest / "anciens" / jour / rel
                    cible.parent.mkdir(parents=True, exist_ok=True)
                    vieux.replace(cible)
            else:
                retires[rel] = {**e, "retire": jour}
        _ecrire_manifeste(dest, {"version": 1, "cerveau": cerveau.name, "date": datetime.now().isoformat(timespec="seconds"),
                                 "fichiers": nouveaux, "dossiers": sorted(dossiers), "retires": retires}, cle)
        bilan["fichiers"] = len(nouveaux)
        bilan["duree_s"] = round(time.time() - debut, 1)
        d = reglages(cerveau)
        d.update(derniere=datetime.now().isoformat(timespec="seconds"), bilan=bilan, erreur="")
        _ecrire(cerveau, d)
        return bilan
    except Exception as err:
        d = reglages(cerveau)
        d["erreur"] = str(err)[:300]
        _ecrire(cerveau, d)
        raise
    finally:
        _verrou.release()


# ------------------------------------------------------------------ restaurer
def _est_sauvegarde(p: Path) -> bool:
    return (p / "manifeste.json").exists() or (p / "manifeste.chiffre").exists()


def lister(source: Path) -> list[dict]:
    """Les sauvegardes trouvées dans un dossier : lui-même, ou celles qu'il contient (ou sous ReelCortex-sauvegarde)."""
    source = Path(source).expanduser()
    if _est_sauvegarde(source):
        trouves = [source]
    else:
        trouves = []
        for base in (source, source / RACINE):
            if base.is_dir():
                trouves += [p for p in sorted(base.iterdir()) if p.is_dir() and _est_sauvegarde(p)]
    out = []
    for p in trouves:
        f = p / ("manifeste.chiffre" if (p / "manifeste.chiffre").exists() else "manifeste.json")
        out.append({"chemin": str(p), "nom": p.name, "chiffree": f.name == "manifeste.chiffre",
                    "date": datetime.fromtimestamp(f.stat().st_mtime).isoformat(timespec="seconds")})
    return out


def trouver(source: Path) -> Path:
    """Le dossier d'une sauvegarde : celui donné, ou l'unique sauvegarde qu'il contient."""
    trouves = lister(source)
    if len(trouves) == 1:
        return Path(trouves[0]["chemin"])
    if trouves:
        raise ValueError(t("Plusieurs sauvegardes dans ce dossier : choisis l'une d'elles."))
    raise ValueError(t("Aucune sauvegarde ReelCortex dans ce dossier."))


def copie_claire_restante(cerveau: Path, d: dict | None = None) -> str:
    """Chiffrée maintenant, mais une ancienne copie en clair reste à côté : on le dit, on ne l'efface pas."""
    d = d or reglages(cerveau)
    if not d.get("chiffrer"):
        return ""
    claire = destination(cerveau, {**d, "chiffrer": False})
    return str(claire) if claire and _est_sauvegarde(claire) else ""


def est_chiffree(source: Path) -> bool:
    return (trouver(source) / "manifeste.chiffre").exists()


def restaurer(source: Path, cible: Path, mot_de_passe: str = "") -> dict:
    src = trouver(source)
    cible = Path(cible).expanduser()
    if not cible.is_absolute():
        raise ValueError(t("Donne le chemin complet du dossier."))
    if cible.exists() and any(cible.iterdir()):
        raise ValueError(t("Choisis un dossier vide : la restauration n'écrit jamais par-dessus des fichiers."))
    cle = None
    if (src / "manifeste.chiffre").exists():
        if not mot_de_passe:
            raise ValueError(t("Cette sauvegarde est chiffrée : il faut son mot de passe."))
        info = json.loads((src / "cle.json").read_text(encoding="utf-8"))
        cle = _deriver(mot_de_passe, base64.b64decode(info["sel"]))
        verif = base64.b64decode(info["verif"])
        try:
            if _aes(cle).decrypt(verif[:12], verif[12:], b"verif") != JETON:
                raise ValueError
        except Exception:  # noqa: BLE001
            raise ValueError(t("Mot de passe incorrect.")) from None
    m = _lire_manifeste(src, cle)
    if not m.get("fichiers"):
        raise ValueError(t("Fichier de sauvegarde abîmé."))
    cible.mkdir(parents=True, exist_ok=True)
    for rel in m.get("dossiers", []):
        (cible / _sur(rel)).mkdir(parents=True, exist_ok=True)
    n = 0
    for rel, e in m["fichiers"].items():
        rel = _sur(rel)
        f = cible / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        if cle is None:
            shutil.copyfile(src / "fiches" / rel, f)
        else:
            _dechiffrer_fichier(cle, src / "donnees" / _sur(e["id"]), f, e["id"], int(e["morceaux"]))
        n += 1
    if (cible / DOSSIER_INTERNE).is_dir():  # l'index de recherche n'est pas sauvegardé : on le refait tout de suite
        try:
            from .recherche import Index
            Index(cible / DOSSIER_INTERNE / "index.sqlite").reconstruire(cible)
        except Exception:  # noqa: BLE001 - il se refera à la prochaine fiche; la restauration est faite
            pass
    return {"fichiers": n, "cible": str(cible), "chiffre": cle is not None}
