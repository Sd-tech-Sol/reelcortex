"""Sauvegarde du cerveau dans un dossier synchronisé avec un nuage (TASK-103).

OWNER (2026-12-25) : « que tous les fichiers du cerveau… il y ait une copie sur son PC et sur Internet ». ReelCortex ne
parle à aucun service de nuage : il copie le cerveau dans un dossier que la personne choisit (celui de OneDrive,
Google Drive, Dropbox, iCloud Drive, une clé USB…) et c'est ce service qui l'envoie dans son nuage. Rien ne passe par
un serveur à nous.

- Copie incrémentale : seulement ce dont le contenu a changé (empreinte SHA-256), ou ce qui manque à destination.
- Rien n'est remplacé avant que tout soit copié et relu : une panne, un disque plein ou un arrêt laisse la sauvegarde
  précédente restaurable (TASK-133). Une fiche illisible garde sa dernière copie et la sauvegarde se dit incomplète.
- Chaque cerveau a sa propre identité : deux cerveaux du même nom n'écrivent jamais dans le même dossier.
- Les liens et jonctions vers d'autres dossiers ne sont pas suivis.
- Les bases internes vivantes (`.s2b/etat.sqlite`, `tri.sqlite`) sont copiées par l'API de sauvegarde de SQLite, donc
  toujours cohérentes; l'index de recherche se reconstruit et n'est pas copié; le labo et les fichiers temporaires non
  plus; les fichiers vidéo seulement si on le demande (ils sont lourds).
- Chiffrement facultatif (AES-256-GCM, clé tirée du mot de passe par scrypt) : le contenu ET les noms des fichiers
  sont illisibles dans le nuage. Sans le mot de passe, la sauvegarde chiffrée ne peut pas être restaurée.
- Une fiche effacée ou modifiée garde ses anciennes versions : dans `anciens/` (ou chiffrées, notées dans le manifeste).
  Les fichiers internes (`.s2b/`) gardent leurs trois dernières. La restauration ne ramène que les versions courantes.
- La restauration écrit dans un dossier vide, jamais par-dessus un cerveau, et vérifie chaque empreinte.
"""
from __future__ import annotations

import base64
import hashlib
import itertools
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
from .ecriture import _poser_sans_ecraser, est_un_lien, noms, remplacer
from .langue import t
from .recherche import sous_un_refus

FICHIER = "sauvegarde.json"            # réglages, dans .s2b du cerveau
RACINE = "ReelCortex-sauvegarde"        # dossier créé dans la destination
FREQUENCES = (1, 6, 24, 168)            # heures
DEFAUT = {"actif": False, "dossier": "", "frequence_h": 24, "videos": False, "chiffrer": False,
          "derniere": "", "bilan": {}, "erreur": "", "identite": "", "identite_chemin": "", "sous_dossiers": {}}
VIDEOS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv", ".m4v", ".flv", ".mpg", ".mpeg", ".3gp"}
PAS_ICI = 0x1000 | 0x400000  # Windows : FILE_ATTRIBUTE_OFFLINE, FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS
BASES_VIVANTES = {"etat.sqlite", "tri.sqlite"}
SAUTER_INTERNE = {FICHIER, "labo", "index.sqlite", "sens.sqlite", "lobes", "lobes_reseau", "apercus", "cache", "tmp"}
SAUTER_NOMS = {".git", "__pycache__", "node_modules", ".DS_Store", "Thumbs.db", "desktop.ini"}
MORCEAU = 1 << 20                       # 1 Mio par morceau chiffré
ENTETE = b"RCS1"
ENTETE_MANIFESTE = b"RCS2"              # le manifeste porte sa clé (sel, vérification) : les deux changent d'un seul coup
PASSES = 5        # un rangement pendant la sauvegarde : on refait l'inventaire jusqu'à ce qu'il ne bouge plus
RELECTURE = 300_000_000  # octets déjà copiés qu'on relit à chaque fois, les plus anciens d'abord
VERSIONS_INTERNES = 3
BOITE = "00_BOITE_DEPOT"
JETON = b"reelcortex-sauvegarde"
SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1}

_verrou = threading.Lock()
_verrou_reglages = threading.RLock()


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
    remplacer(f, json.dumps(d, ensure_ascii=False, indent=1))


def _noter(cerveau: Path, **champs) -> dict:
    with _verrou_reglages:
        d = reglages(cerveau)
        d.update(champs)
        _ecrire(cerveau, d)
        return d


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
    from .coffre import ecrire_prive

    ecrire_prive(_coffre(), json.dumps(d).encode("utf-8"))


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
    with _verrou_reglages:
        return _modifier(cerveau, champs)


def _modifier(cerveau: Path, champs: dict) -> dict:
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


def _avec_identite(cerveau: Path, d: dict) -> dict:
    """Une identité par cerveau. Un cerveau déplacé garde la sienne; une copie (l'original est encore là) en prend une neuve."""
    ici, avant = _cle_coffre(cerveau), d.get("identite_chemin")
    if d.get("identite") and avant == ici:
        return d
    copie = bool(d.get("identite") and avant and reglages(Path(avant)).get("identite") == d["identite"])
    if copie or not d.get("identite"):
        d = {**d, "identite": secrets.token_hex(8), "sous_dossiers": {}}
        if copie:
            d["derniere"] = ""
    _noter(cerveau, **{k: d[k] for k in ("identite", "sous_dossiers", "derniere")}, identite_chemin=ici)
    return {**d, "identite_chemin": ici}


def _a_moi(dest: Path, cerveau: Path, d: dict) -> bool:
    """Ce dossier de sauvegarde est-il libre, ou celui de ce cerveau-ci ?"""
    try:
        return json.loads((dest / "identite.json").read_text(encoding="utf-8")).get("identite") == d["identite"]
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError):
        return False
    if not _est_sauvegarde(dest):
        return not dest.exists() or not any(dest.iterdir())
    if not d.get("derniere"):
        return False
    if d.get("chiffrer"):  # d'avant la 0.11.25 : elle est à nous si notre clé l'ouvre
        try:
            return bool(_lire_manifeste(dest, _cle_et_sel(cerveau)[0]))
        except ValueError:
            return False
    return _lire_manifeste(dest, None).get("cerveau") == Path(cerveau).name


def destination(cerveau: Path, d: dict | None = None) -> Path | None:
    d = d or reglages(cerveau)
    if not d.get("dossier"):
        return None
    d = _avec_identite(cerveau, d)
    nom = re.sub(r"[^\w .-]+", "_", Path(cerveau).name).strip() or "cerveau"
    suffixe = " (chiffre)" if d.get("chiffrer") else ""
    base, connu = Path(d["dossier"]) / RACINE, (d.get("sous_dossiers") or {}).get("chiffre" if suffixe else "clair")
    for x in ([connu] if connu else []) + [nom + suffixe, f"{nom} {d['identite'][:6]}{suffixe}"]:
        if _a_moi(base / x, cerveau, d):
            return base / x
    return base / f"{nom} {d['identite']}{suffixe}"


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
def _fichiers(cerveau: Path, videos: bool, dossiers: list | None = None, illisibles: list | None = None,
              liens: list | None = None):
    """(chemin relatif en / , chemin absolu) de tout ce qui compte dans le cerveau; `dossiers` reçoit les dossiers,
    `illisibles` ceux que le système refuse d'ouvrir, `liens` ceux qui mènent ailleurs (jamais suivis)."""
    cerveau = Path(cerveau)

    def refus(err: OSError) -> None:
        if illisibles is not None and err.filename:
            illisibles.append(Path(err.filename).relative_to(cerveau).as_posix())

    def ailleurs(p: Path) -> bool:
        if not est_un_lien(p):
            return False
        if liens is not None:
            liens.append(p.relative_to(cerveau).as_posix())
        return True

    for dossier, sous, fichiers in os.walk(cerveau, onerror=refus):
        d = Path(dossier)
        rel_d = d.relative_to(cerveau)
        interne = rel_d.parts[:1] == (DOSSIER_INTERNE,)
        sous[:] = [s for s in sous if s not in SAUTER_NOMS and not (interne and len(rel_d.parts) == 1 and s in SAUTER_INTERNE)
                   and not ailleurs(d / s)]
        if dossiers is not None:
            dossiers.extend((rel_d / x).as_posix() for x in sous)
        for n in fichiers:
            # « ~$ » : le témoin d'un document Word ouvert; une fiche, elle, peut porter ce nom (TASK-151)
            if n in SAUTER_NOMS or n.endswith((".tmp", ".part", "-journal", "-wal", "-shm")) or (n.startswith("~$") and not n.lower().endswith(".md")):
                continue
            if interne and len(rel_d.parts) == 1 and n in SAUTER_INTERNE:
                continue
            if not videos and Path(n).suffix.lower() in VIDEOS:
                continue
            if ailleurs(d / n):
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


def _empreinte(f: Path) -> str:
    h = hashlib.sha256()
    with f.open("rb") as e:
        while bloc := e.read(MORCEAU):
            h.update(bloc)
    return h.hexdigest()


def _copier(source: Path, cible: Path) -> tuple[str, int]:
    """Copie, puis relit la copie : (empreinte, taille) de ce qui est vraiment sur le disque de destination."""
    h, n = hashlib.sha256(), 0
    with source.open("rb") as e, cible.open("wb") as s:
        while bloc := e.read(MORCEAU):
            h.update(bloc)
            s.write(bloc)
            n += len(bloc)
        s.flush()
        os.fsync(s.fileno())
    if _empreinte(cible) != h.hexdigest():
        raise OSError(t("La copie ne correspond pas à l'original : {0}", source.name))
    return h.hexdigest(), n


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


def _chiffrer_fichier(cle: bytes, source: Path, cible: Path, ident: str) -> tuple[int, str, int]:
    """(nombre de morceaux, empreinte du contenu en clair, taille en clair)."""
    aes, n, h, taille = _aes(cle), 0, hashlib.sha256(), 0
    tmp = cible.with_name(cible.name + ".tmp")
    try:
        with source.open("rb") as e, tmp.open("wb") as s:
            s.write(ENTETE)
            while True:
                bloc = e.read(MORCEAU)
                if not bloc and n:
                    break
                h.update(bloc)
                taille += len(bloc)
                nonce = secrets.token_bytes(12)
                ct = aes.encrypt(nonce, bloc, f"{ident}:{n}".encode())
                s.write(struct.pack(">I", len(ct)) + nonce + ct)
                n += 1
                if not bloc:
                    break
            s.flush()
            os.fsync(s.fileno())
        tmp.replace(cible)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return n, h.hexdigest(), taille


def _dechiffrer_fichier(cle: bytes, source: Path, cible: Path | None, ident: str, morceaux: int) -> str:
    """Écrit le contenu en clair dans `cible` (rien si `cible` est None : simple vérification) et rend son empreinte."""
    aes, n, h = _aes(cle), 0, hashlib.sha256()
    tmp = cible.with_name(cible.name + ".tmp") if cible is not None else None
    s = tmp.open("wb") if tmp is not None else None
    try:
        with source.open("rb") as e:
            if e.read(4) != ENTETE:
                raise ValueError(t("Fichier de sauvegarde abîmé."))
            while tete := e.read(4):
                if len(tete) != 4:
                    raise ValueError(t("Fichier de sauvegarde abîmé."))
                (taille,) = struct.unpack(">I", tete)
                nonce, ct = e.read(12), e.read(taille)
                try:
                    clair = aes.decrypt(nonce, ct, f"{ident}:{n}".encode())
                except Exception:  # noqa: BLE001 - coupé ou modifié
                    raise ValueError(t("Fichier de sauvegarde abîmé.")) from None
                h.update(clair)
                if s is not None:
                    s.write(clair)
                n += 1
        if n != morceaux:  # morceaux retirés ou ajoutés : on refuse
            raise ValueError(t("Fichier de sauvegarde abîmé."))
        if s is not None:
            s.close()
            tmp.replace(cible)
    finally:
        if s is not None:
            s.close()
            tmp.unlink(missing_ok=True)
    return h.hexdigest()


def _cle_et_sel(cerveau: Path) -> tuple[bytes, bytes]:
    d = _lire_coffre().get(_cle_coffre(cerveau))
    if not d:
        raise ValueError(t("Choisis d'abord un mot de passe pour chiffrer la sauvegarde."))
    return base64.b64decode(d["cle"]), base64.b64decode(d["sel"])


# ------------------------------------------------------------------ sauvegarder
def _entete_cle(cle: bytes, sel: bytes) -> dict:
    nonce = secrets.token_bytes(12)
    return {"kdf": "scrypt", **SCRYPT, "sel": base64.b64encode(sel).decode(),
            "verif": base64.b64encode(nonce + _aes(cle).encrypt(nonce, JETON, b"verif")).decode()}


def _couper_manifeste(brut: bytes) -> tuple[dict | None, bytes]:
    """(information sur la clé, manifeste chiffré). Avant la 0.11.25, cette information était à part, dans `cle.json`."""
    if not brut.startswith(ENTETE_MANIFESTE):
        return None, brut
    (n,) = struct.unpack(">I", brut[4:8])
    return json.loads(brut[8:8 + n]), brut[8 + n:]


def _lire_manifeste(dest: Path, cle: bytes | None, nom: str = "manifeste.chiffre") -> dict:
    try:
        if cle is None:
            journal = _journal(dest)
            return journal["manifeste"] if journal else json.loads((dest / "manifeste.json").read_text(encoding="utf-8"))
        brut = _couper_manifeste((dest / nom).read_bytes())[1]
        return json.loads(_aes(cle).decrypt(brut[:12], brut[12:], b"manifeste"))
    except (OSError, ValueError):
        return {}
    except Exception:  # noqa: BLE001 - autre clé (mot de passe changé) : on repart d'une sauvegarde complète
        return {}


def _ecrire_manifeste(dest: Path, m: dict, cle: bytes | None, sel: bytes = b"") -> None:
    donnees = json.dumps(m, ensure_ascii=False).encode("utf-8")
    if cle is None:
        remplacer(dest / "manifeste.json", donnees)
        return
    f = dest / "manifeste.chiffre"
    if f.exists():  # la sauvegarde d'avant reste ouvrable, avec son mot de passe d'avant
        remplacer(dest / "manifeste.precedent.chiffre", f.read_bytes())
    tete = json.dumps(_entete_cle(cle, sel)).encode("utf-8")
    nonce = secrets.token_bytes(12)
    remplacer(f, ENTETE_MANIFESTE + struct.pack(">I", len(tete)) + tete + nonce + _aes(cle).encrypt(nonce, donnees, b"manifeste"))


# --- copie en clair : tout est d'abord copié dans `en-cours/`, puis mis en place. Le journal permet de finir après une panne.
def _journal(dest: Path) -> dict | None:
    try:
        return json.loads((dest / "journal.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _archiver(dest: Path, tour: str, rel: str) -> None:
    vieux, range_ = dest / "fiches" / rel, dest / "anciens" / tour / rel
    if not vieux.exists() or range_.exists():
        return
    try:
        range_.parent.mkdir(parents=True, exist_ok=True)
        vieux.replace(range_)
    except OSError:  # chemin trop long pour ce disque : rangé à plat, jamais perdu
        plat = dest / "anciens" / tour / f"{hashlib.sha256(rel.encode()).hexdigest()[:8]}-{Path(rel).name[-60:]}"
        plat.parent.mkdir(parents=True, exist_ok=True)
        vieux.replace(plat)


def _mettre_en_place(dest: Path, j: dict) -> None:
    """Étapes répétables : interrompues n'importe où, elles se finissent à la prochaine sauvegarde."""
    attente = dest / "en-cours" / j["tour"]
    for rel in j["retirer"]:
        _archiver(dest, j["tour"], _sur(rel))
    for n, rel in j["installer"]:
        if (attente / n).exists():
            _archiver(dest, j["tour"], _sur(rel))
    for n, rel in j["installer"]:
        if (attente / n).exists():
            cible = dest / "fiches" / _sur(rel)
            cible.parent.mkdir(parents=True, exist_ok=True)
            (attente / n).replace(cible)
    _ecrire_manifeste(dest, j["manifeste"], None)
    (dest / "journal.json").unlink(missing_ok=True)
    shutil.rmtree(dest / "en-cours", ignore_errors=True)


def _alleger_internes(dest: Path) -> None:
    """Les fichiers internes changent à chaque fois : leurs trois dernières versions suffisent. Les fiches gardent tout."""
    vus: dict[str, int] = {}
    for tour in sorted((p for p in (dest / "anciens").glob("*") if p.is_dir()), reverse=True):
        for f in (tour / DOSSIER_INTERNE).rglob("*"):
            if f.is_file():
                rel = f.relative_to(tour).as_posix()
                vus[rel] = vus.get(rel, 0) + 1
                if vus[rel] > VERSIONS_INTERNES:
                    f.unlink(missing_ok=True)


LISEZ_MOI = """ReelCortex — sauvegarde / backup

FR : Ce dossier est une sauvegarde d'un cerveau ReelCortex. Pour la récupérer : ReelCortex › Réglages › Essentiel ›
Sauvegarde dans le nuage › « Restaurer une sauvegarde… », choisis ce dossier et un dossier vide. Si elle est chiffrée,
il faut son mot de passe. Ne modifie pas les fichiers ici à la main.

EN: This folder is a backup of a ReelCortex brain. To get it back: ReelCortex › Settings › Essentials ›
Cloud backup › "Restore a backup…", pick this folder and an empty folder. If it is encrypted, you need its
password. Do not edit the files here by hand.
"""


def _sous_un_lien(cerveau: Path, rel: str) -> bool:
    p = cerveau
    return any(est_un_lien(p := p / x) for x in PurePosixPath(rel).parts)


def _versions(ancien: dict) -> dict:
    v = {rel: list(x) for rel, x in (ancien.get("versions") or {}).items()}
    for rel, x in (ancien.get("retires") or {}).items():  # d'avant la 0.11.25 : une seule version retirée par chemin
        v.setdefault(rel, []).append(x)
    return v


def sauvegarder(cerveau: Path, arret: threading.Event | None = None) -> dict:
    cerveau = Path(cerveau)
    d = reglages(cerveau)
    if not d.get("dossier"):
        raise ValueError(t("Choisis d'abord le dossier de la sauvegarde."))
    if not Path(d["dossier"]).is_dir():
        raise ValueError(t("Dossier introuvable : {0}", d["dossier"]))
    if not cerveau.is_dir():
        raise ValueError(t("Dossier introuvable : {0}", cerveau))
    if not _verrou.acquire(blocking=False):
        raise RuntimeError(t("Une sauvegarde est déjà en cours."))
    try:
        if arret is not None and arret.is_set():  # avant d'écrire quoi que ce soit
            raise RuntimeError(t("Sauvegarde interrompue."))
        bilan = _sauvegarder(cerveau, d, arret)
        n = bilan["illisibles"]
        _noter(cerveau, derniere=datetime.now().isoformat(timespec="seconds"), bilan=bilan, erreur=t(
            "Sauvegarde incomplète : {0} élément(s) impossible(s) à lire. Leur dernière copie est gardée.", n) if n else "")
        return bilan
    except Exception as err:
        _noter(cerveau, erreur=str(err)[:300])
        raise
    finally:
        _verrou.release()


def _sauvegarder(cerveau: Path, d: dict, arret: threading.Event | None) -> dict:
    debut = time.time()
    cle = sel = None
    if d.get("chiffrer"):
        cle, sel = _cle_et_sel(cerveau)
    d = _avec_identite(cerveau, d)
    dest = destination(cerveau, d)
    dest.mkdir(parents=True, exist_ok=True)
    if not (dest / "identite.json").exists():
        remplacer(dest / "identite.json", json.dumps({"identite": d["identite"]}))
    _noter(cerveau, sous_dossiers={**(d.get("sous_dossiers") or {}), "clair" if cle is None else "chiffre": dest.name})
    (dest / "LISEZ-MOI.txt").write_text(LISEZ_MOI, encoding="utf-8")
    if cle is None:
        journal = _journal(dest)
        if journal:  # la dernière fois s'est arrêtée pendant la mise en place : on la finit d'abord
            _mettre_en_place(dest, journal)
        shutil.rmtree(dest / "en-cours", ignore_errors=True)
    ancien = _lire_manifeste(dest, cle)
    anciens = ancien.get("fichiers", {})
    tour = datetime.now().strftime("%Y-%m-%d_%H%M%S-") + secrets.token_hex(2)
    attente = dest / "en-cours" / tour if cle is None else dest / "donnees"
    attente.mkdir(parents=True, exist_ok=True)
    nouveaux, installer, neufs = {}, [], []
    recopies, reparees, numero = set(), set(), itertools.count()
    bilan = {"octets": 0, "chiffre": cle is not None}
    dossiers: list[str] = []  # même vides (boîte de dépôt, sujet sans fiche) : ils reviennent à la restauration
    fermes: list[str] = []    # dossiers que le système refuse d'ouvrir
    illisibles: list[str] = []
    liens: list[str] = []
    tmpdir = Path(tempfile.mkdtemp(prefix="s2b-sauvegarde-"))

    a_relire, budget = set(), RELECTURE
    for rel, e in sorted(anciens.items(), key=lambda x: x[1].get("verifie", 0)):
        if budget > 0:
            a_relire.add(rel)
            budget -= e.get("poids", 0) + 1

    def objet(rel: str, e: dict) -> Path:
        return dest / "fiches" / rel if cle is None else dest / "donnees" / _sur(e["id"])

    def present(rel: str, e: dict) -> bool:
        try:
            return objet(rel, e).stat().st_size == e["poids"]
        except (OSError, KeyError):
            return False

    def intacte(rel: str, e: dict) -> bool:
        """Relue au complet : un octet changé dans le nuage garde la même taille (TASK-151)."""
        f = objet(rel, e)
        try:
            if getattr(f.stat(), "st_file_attributes", 0) & PAS_ICI:  # seulement dans le nuage : on ne le fait pas redescendre
                return True
            return e["sha"] == (_empreinte(f) if cle is None else _dechiffrer_fichier(cle, f, None, e["id"], int(e["morceaux"])))
        except (OSError, ValueError, KeyError):
            return False

    def abandonner(rel: str) -> None:
        """Copiée tantôt, mais elle a changé de place depuis : elle est copiée là où elle est maintenant."""
        e = nouveaux.pop(rel)
        recopies.discard(rel)
        installer[:] = [x for x in installer if x[1] != rel]
        if e.get("id") in neufs:
            neufs.remove(e["id"])
            (dest / "donnees" / e["id"]).unlink(missing_ok=True)

    def copier(rel: str, chemin: Path) -> None:
        e = anciens.get(rel)
        try:
            st = chemin.stat()
            source = chemin
            if rel.startswith(f"{DOSSIER_INTERNE}/") and chemin.name in BASES_VIVANTES:
                source = tmpdir / chemin.name  # copie cohérente même pendant l'apprentissage
                source.unlink(missing_ok=True)
                _copie_sqlite(chemin, source)
            lourd = chemin.suffix.lower() in VIDEOS and e and e.get("sha") and e.get("mtime_ns") == st.st_mtime_ns \
                and e.get("taille") == st.st_size
            sha = e["sha"] if lourd else _empreinte(source)  # une vidéo ne change pas sans changer de date
        except FileNotFoundError:
            return  # effacée pendant la sauvegarde
        except (OSError, sqlite3.Error):
            illisibles.append(rel)
            if e:
                nouveaux[rel] = e
            return
        if e and cle is None and "sha" not in e:  # copie d'avant la 0.11.25 : on la relit une fois
            try:
                f = dest / "fiches" / rel
                e = {**e, "sha": _empreinte(f), "poids": f.stat().st_size}
            except OSError:
                pass
        infos = {"taille": st.st_size, "mtime": int(st.st_mtime), "mtime_ns": st.st_mtime_ns}
        if e and e.get("sha") == sha and present(rel, e):
            if rel not in a_relire:
                nouveaux[rel] = {**e, **infos}
                return
            if intacte(rel, e):
                nouveaux[rel] = {**e, **infos, "verifie": int(debut)}
                return
            reparees.add(rel)
        try:
            source.open("rb").close()
        except OSError:
            illisibles.append(rel)
            if e:
                nouveaux[rel] = e
            return
        if cle is None:
            n = str(next(numero))
            sha, poids = _copier(source, attente / n)
            installer.append([n, rel])
            nouveaux[rel] = {**infos, "sha": sha, "poids": poids, "verifie": int(debut)}
        else:  # toujours un nouvel objet : la version d'avant reste lisible jusqu'à la fin, et après
            ident = secrets.token_hex(16)
            neufs.append(ident)
            morceaux, sha, _ = _chiffrer_fichier(cle, source, attente / ident, ident)
            if _dechiffrer_fichier(cle, attente / ident, None, ident, morceaux) != sha:
                raise OSError(t("La copie ne correspond pas à l'original : {0}", chemin.name))
            nouveaux[rel] = {**infos, "sha": sha, "id": ident, "morceaux": morceaux,
                             "poids": (attente / ident).stat().st_size, "verifie": int(debut)}
        recopies.add(rel)

    try:
        vues: set[str] = set()
        for _ in range(PASSES):
            for x in (dossiers, fermes, liens):
                x.clear()
            ici = dict(_fichiers(cerveau, d.get("videos", False), dossiers, fermes, liens))
            parties = [rel for rel in nouveaux if rel not in ici and not sous_un_refus(rel, fermes)]
            a_voir = [rel for rel in ici if rel not in vues]
            if not parties and not a_voir:
                break
            for rel in parties:
                abandonner(rel)
                vues.discard(rel)
            for rel in a_voir:
                if arret is not None and arret.is_set():
                    raise RuntimeError(t("Sauvegarde interrompue."))
                vues.add(rel)
                copier(rel, ici[rel])
        if not cerveau.is_dir() or (anciens and not nouveaux and not fermes):
            raise OSError(t("Le cerveau ne répond plus : la sauvegarde précédente est gardée telle quelle."))
        retirer = []
        nouveaux_plies = {r.casefold() for r in nouveaux}
        for rel, e in anciens.items():
            if rel in nouveaux:
                continue
            if sous_un_refus(rel, fermes):
                illisibles.append(rel)  # son dossier refuse de s'ouvrir : rien ne prouve qu'elle est effacée
                nouveaux[rel] = e
            elif os.path.lexists(cerveau / rel) and rel.casefold() not in nouveaux_plies and not _sous_un_lien(cerveau, rel):
                nouveaux[rel] = e  # encore là, mais plus copiée (vidéos désactivées) : sa copie reste
            else:
                retirer.append(rel)
        bilan.update(retires=len(retirer), copies=len(recopies), reparees=len(reparees & recopies), inchanges=len(nouveaux) - len(recopies),
                     octets=sum(nouveaux[r]["taille"] for r in recopies))
        m = {"version": 2, "cerveau": cerveau.name, "date": datetime.now().isoformat(timespec="seconds"),
             "fichiers": nouveaux, "dossiers": sorted(dossiers)}
        if cle is None:
            j = {"tour": tour, "installer": installer, "retirer": retirer, "manifeste": m}
            remplacer(dest / "journal.json", json.dumps(j, ensure_ascii=False))
        else:
            versions = _versions(ancien)
            for rel, e in anciens.items():
                if rel not in nouveaux or nouveaux[rel].get("id") != e.get("id"):
                    versions.setdefault(rel, []).append({**e, "jusqua": tour, "retire": rel not in nouveaux})
            perimes = []
            for rel in [r for r in versions if r.startswith(f"{DOSSIER_INTERNE}/")]:
                perimes += versions[rel][:-VERSIONS_INTERNES]
                versions[rel] = versions[rel][-VERSIONS_INTERNES:]
            _ecrire_manifeste(dest, {**m, "versions": versions}, cle, sel)
    except BaseException:  # rien n'a été remplacé : on retire seulement nos copies inachevées
        if cle is None:
            if not (dest / "journal.json").exists():
                shutil.rmtree(dest / "en-cours", ignore_errors=True)
        else:
            for ident in neufs:
                (dest / "donnees" / ident).unlink(missing_ok=True)
        raise
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    if cle is None:
        _mettre_en_place(dest, j)
        _alleger_internes(dest)
    else:
        gardes = {e.get("id") for e in (*nouveaux.values(), *anciens.values())}  # courante et précédente : jamais touchées
        for e in perimes:
            if e.get("id") and e["id"] not in gardes:
                (dest / "donnees" / _sur(e["id"])).unlink(missing_ok=True)
    bilan.update(fichiers=len(nouveaux), illisibles=len(set(illisibles)) + len(fermes), liens=len(liens),
                 duree_s=round(time.time() - debut, 1))
    return bilan


# ------------------------------------------------------------------ restaurer
def _est_sauvegarde(p: Path) -> bool:
    return any((p / n).exists() for n in ("manifeste.json", "manifeste.chiffre", "journal.json"))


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
        f = next(p / n for n in ("manifeste.chiffre", "journal.json", "manifeste.json") if (p / n).exists())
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


def restaurer(source: Path, cible: Path, mot_de_passe: str = "", precedente: bool = False) -> dict:
    """`precedente` : la personne accepte la sauvegarde d'avant, si c'est la seule que ce mot de passe ouvre. Sans cela, rien
    n'est écrit et `confirmer` rend sa date (TASK-151)."""
    src = trouver(source)
    cible = Path(cible).expanduser()
    if not cible.is_absolute():
        raise ValueError(t("Donne le chemin complet du dossier."))
    if cible.exists() and any(cible.iterdir()):
        raise ValueError(t("Choisis un dossier vide : la restauration n'écrit jamais par-dessus des fichiers."))
    cle, generation = None, ""
    if (src / "manifeste.chiffre").exists():
        if not mot_de_passe:
            raise ValueError(t("Cette sauvegarde est chiffrée : il faut son mot de passe."))
        cle, m = _ouvrir(src, "manifeste.chiffre", mot_de_passe)
        if cle is None or not m.get("fichiers"):  # mot de passe d'avant, ou manifeste abîmé : la sauvegarde précédente
            cle2, m2 = _ouvrir(src, "manifeste.precedent.chiffre", mot_de_passe)
            if m2.get("fichiers"):
                cle, m, generation = cle2, m2, "precedente"
        if cle is None:
            raise ValueError(t("Mot de passe incorrect."))
        if generation and not precedente:
            return {"confirmer": str(m.get("date") or "?")}
    else:
        m = _lire_manifeste(src, None)
    if not m.get("fichiers"):
        raise ValueError(t("Fichier de sauvegarde abîmé."))
    journal = _journal(src) if cle is None else None  # panne pendant la mise en place : le nouveau est encore dans en-cours/
    attente = {rel: src / "en-cours" / journal["tour"] / n for n, rel in journal["installer"]} if journal else {}
    chemins = {rel: _sur(rel) for rel in m["fichiers"]}  # tous vérifiés avant d'écrire quoi que ce soit
    cible.mkdir(parents=True, exist_ok=True)
    for rel in m.get("dossiers", []):
        (cible / _sur(rel)).mkdir(parents=True, exist_ok=True)
    n, abimes = 0, []
    for rel, e in m["fichiers"].items():
        f = cible / chemins[rel]
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f".{secrets.token_hex(6)}.tmp")
        try:
            try:
                if cle is None:
                    source = attente[rel] if rel in attente and attente[rel].exists() else src / "fiches" / chemins[rel]
                    shutil.copyfile(source, tmp)
                    sha, taille = _empreinte(tmp), tmp.stat().st_size
                else:
                    sha = _dechiffrer_fichier(cle, src / "donnees" / _sur(e["id"]), tmp, e["id"], int(e["morceaux"]))
                    taille = tmp.stat().st_size
                if "sha" in e:
                    bon = sha == e["sha"]
                else:  # d'avant la 0.11.25 : la taille, sauf pour les bases vivantes (copiées autrement)
                    bon = taille == e.get("taille") or f.name in BASES_VIVANTES
                if not bon:
                    raise ValueError(rel)
            except (OSError, ValueError, KeyError):
                abimes.append(rel)
                continue
            if e.get("mtime"):
                try:
                    os.utime(tmp, (e["mtime"], e["mtime"]))
                except OSError:
                    pass
            # un fichier du même nom est arrivé pendant la restauration : les deux restent (TASK-151)
            next(x for x in noms(f.stem, f.suffix) if _poser_sans_ecraser(tmp, f.with_name(x)))
        finally:
            tmp.unlink(missing_ok=True)
        n += 1
    if abimes:  # jamais « réussi » quand il manque quelque chose; ce qui est bon est quand même récupéré
        raise ValueError(t("Restauration incomplète : {0} fichier(s) récupéré(s), {1} abîmé(s) ou manquant(s), dont : {2}. "
                           "Regarde aussi le dossier « anciens » de la sauvegarde.", n, len(abimes), ", ".join(abimes[:3])))
    _rattacher_file(cible)
    indexe = True
    if (cible / DOSSIER_INTERNE).is_dir():  # l'index de recherche n'est pas sauvegardé : on le refait tout de suite
        try:
            from .recherche import Index
            Index(cible / DOSSIER_INTERNE / "index.sqlite").reconstruire(cible)
        except Exception:  # noqa: BLE001 - il se refera à la prochaine ouverture; les fiches, elles, sont là
            indexe = False
    return {"fichiers": n, "cible": str(cible), "chiffre": cle is not None, "indexe": indexe, "generation": generation}


def _rattacher_file(cerveau: Path) -> None:
    """Un document qui attendait son tour : la file le cherche dans la boîte de dépôt d'ici, plus dans l'ancien dossier. Sinon
    il serait appris deux fois, une par dossier (TASK-151)."""
    from .pipeline import PREPARATIONS, dossier_de_preparation
    interne = cerveau / DOSSIER_INTERNE
    if not (interne / "etat.sqlite").is_file():
        return
    db = sqlite3.connect(interne / "etat.sqlite")
    try:
        for (source,) in db.execute("SELECT source FROM elements WHERE source NOT LIKE 'http%'").fetchall():
            morceaux = re.split(r"[\\/]", source)
            if BOITE not in morceaux:
                continue
            ici = str((cerveau / Path(*morceaux[len(morceaux) - 1 - morceaux[::-1].index(BOITE):])).resolve())
            if ici != source:
                db.execute("UPDATE OR IGNORE elements SET source=? WHERE source=?", (ici, source))
                avant, apres = (interne / PREPARATIONS / dossier_de_preparation(x) for x in (source, ici))
                if avant.is_dir() and not apres.exists():  # dit si sa fiche est déjà écrite; le reste mène à l'ancien dossier
                    avant.replace(apres)
                    (apres / "preparation.json").unlink(missing_ok=True)
        db.commit()
    except (sqlite3.Error, OSError):  # la file se refera à la prochaine lecture de la boîte
        db.rollback()
    finally:
        db.close()


def _ouvrir(src: Path, nom: str, mot_de_passe: str) -> tuple[bytes | None, dict]:
    """(clé, manifeste) si ce mot de passe ouvre ce manifeste, sinon (None, {})."""
    try:
        info = _couper_manifeste((src / nom).read_bytes())[0] or json.loads((src / "cle.json").read_text(encoding="utf-8"))
        cle, verif = _deriver(mot_de_passe, base64.b64decode(info["sel"])), base64.b64decode(info["verif"])
        if _aes(cle).decrypt(verif[:12], verif[12:], b"verif") != JETON:
            return None, {}
    except Exception:  # noqa: BLE001 - absent, illisible ou autre mot de passe
        return None, {}
    return cle, _lire_manifeste(src, cle, nom)
