"""Appareils reliés en local : identité de cet appareil, jumelage, jetons, journal des tentatives.

Tout vit dans les réglages personnels (`<config>/shorts2brain/appareils/`), jamais dans le cerveau ni le dépôt :
- `appareils.json` (droits 600) : réglage opt-in (`actif`, désactivé par défaut), identité (identifiant au hasard +
  nom affiché « shorts2brain-XXXX », jamais le nom de l'ordi ni de l'usager), appareils jumelés (EMPREINTE SHA-256
  de leur jeton seulement, nom, date, dernière visite) et appareils distants que CET appareil peut lire (leur jeton,
  nécessaire pour leur parler, et l'empreinte épinglée de leur autorité locale);
- `journal.log` : tentatives de jumelage et refus (adresse, résultat), jamais de code ni de jeton.

Jumelage : code à 6 chiffres affiché sur cet appareil, valable 5 minutes, 5 essais au plus puis verrouillé;
limite d'essais par adresse et au total. Le jeton rendu est long (256 bits) et révocable.
"""
from __future__ import annotations

import collections
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from datetime import datetime
from pathlib import Path

from .config import dossier_config_utilisateur

PORT_DEFAUT = 8766
PORT_BALISE = 8767
DUREE_CODE = 300          # secondes
ESSAIS_PAR_CODE = 5
_verrou = threading.RLock()


def dossier() -> Path:
    return dossier_config_utilisateur() / "appareils"


def _fichier() -> Path:
    return dossier() / "appareils.json"


def _defaut() -> dict:
    ident = secrets.token_hex(8)
    return {"id": ident, "nom": f"shorts2brain-{ident[:4].upper()}", "actif": False, "port": PORT_DEFAUT,
            "decouverte": False, "jumeles": [], "distants": []}


def lire() -> dict:
    with _verrou:
        f = _fichier()
        d = None
        if f.exists():
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                d = None
        if not isinstance(d, dict) or not re.fullmatch(r"[0-9a-f]{16}", str(d.get("id", ""))):
            d = _defaut()
            ecrire(d)
        base = _defaut()
        for k, v in base.items():
            d.setdefault(k, v)
        return d


def ecrire(d: dict) -> None:
    with _verrou:
        f = _fichier()
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(f".{secrets.token_hex(4)}.tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, f)


def nom_valide(nom) -> str:
    nom = " ".join(str(nom or "").split())[:40]
    if not nom or any(c in nom for c in "<>\"'`\\\x00"):
        raise ValueError("Nom invalide (1 à 40 caractères, sans < > \" ' \\).")
    return nom


def regler(**champs) -> dict:
    with _verrou:
        d = lire()
        if "actif" in champs:
            if not isinstance(champs["actif"], bool):
                raise ValueError("oui/non attendu")
            d["actif"] = champs["actif"]
        if "decouverte" in champs:
            if not isinstance(champs["decouverte"], bool):
                raise ValueError("oui/non attendu")
            d["decouverte"] = champs["decouverte"]
        if "nom" in champs:
            d["nom"] = nom_valide(champs["nom"])
        if "port" in champs:
            p = champs["port"]
            if not isinstance(p, int) or isinstance(p, bool) or not 1024 <= p <= 65535:
                raise ValueError("port entre 1024 et 65535 attendu")
            d["port"] = p
        ecrire(d)
        return d


def public(d: dict | None = None) -> dict:
    """Ce que cet appareil dit de lui sur le réseau : rien de personnel."""
    d = d or lire()
    return {"id": d["id"], "nom": d["nom"], "port": d["port"]}


# ------------------------------------------------------------------ jetons des appareils jumelés
def _hacher(jeton: str) -> str:
    return hashlib.sha256(jeton.encode("utf-8")).hexdigest()


def creer_jeton(nom: str, genre: str = "navigateur") -> tuple[str, dict]:
    """Nouvel appareil jumelé. Le jeton n'est rendu qu'une fois; seule son empreinte est gardée."""
    if genre not in ("navigateur", "appareil", "raccourci"):
        raise ValueError("genre inconnu")
    jeton = secrets.token_urlsafe(32)
    entree = {"id": secrets.token_hex(6), "nom": nom_valide(nom), "genre": genre, "empreinte": _hacher(jeton),
              "cree": datetime.now().isoformat(timespec="seconds"), "vu": None}
    with _verrou:
        d = lire()
        d["jumeles"].append(entree)
        ecrire(d)
    return jeton, entree


_derniere_visite: dict[str, float] = {}


def verifier_jeton(jeton: str | None) -> dict | None:
    if not jeton or not isinstance(jeton, str) or len(jeton) > 200:
        return None
    h = _hacher(jeton)
    trouve = None
    for e in lire()["jumeles"]:
        if hmac.compare_digest(e.get("empreinte", ""), h):
            trouve = e
    if trouve and time.monotonic() - _derniere_visite.get(trouve["id"], -1e9) > 60:  # date de visite, sans écrire sans arrêt
        _derniere_visite[trouve["id"]] = time.monotonic()
        with _verrou:
            d = lire()
            for e in d["jumeles"]:
                if e["id"] == trouve["id"]:
                    e["vu"] = datetime.now().isoformat(timespec="seconds")
            ecrire(d)
    return trouve


def jumeles() -> list[dict]:
    return [{k: v for k, v in e.items() if k != "empreinte"} for e in lire()["jumeles"]]


def revoquer(ident: str) -> bool:
    with _verrou:
        d = lire()
        reste = [e for e in d["jumeles"] if e["id"] != ident]
        if len(reste) == len(d["jumeles"]):
            return False
        d["jumeles"] = reste
        ecrire(d)
    journaliser("revoque", "", f"accès retiré : {ident}")
    return True


# ------------------------------------------------------------------ appareils distants (que CET appareil lit)
def ajouter_distant(info: dict) -> dict:
    """info : id, nom, adresse, port, empreinte (AC épinglée), ac_pem, jeton."""
    with _verrou:
        d = lire()
        d["distants"] = [x for x in d["distants"] if x["id"] != info["id"]]
        entree = {"id": info["id"], "nom": nom_valide(info["nom"]), "adresse": info["adresse"], "port": int(info["port"]),
                  "empreinte": info["empreinte"], "ac_pem": info["ac_pem"], "jeton": info["jeton"],
                  "cree": datetime.now().isoformat(timespec="seconds")}
        d["distants"].append(entree)
        ecrire(d)
        return entree


def distant(ident: str) -> dict | None:
    return next((x for x in lire()["distants"] if x["id"] == ident), None)


def distants() -> list[dict]:
    return [{k: v for k, v in x.items() if k not in ("jeton", "ac_pem")} for x in lire()["distants"]]


def oublier_distant(ident: str) -> bool:
    with _verrou:
        d = lire()
        reste = [x for x in d["distants"] if x["id"] != ident]
        if len(reste) == len(d["distants"]):
            return False
        d["distants"] = reste
        ecrire(d)
        return True


def regler_distant(ident: str, copie: str | None = None) -> None:
    with _verrou:
        d = lire()
        for x in d["distants"]:
            if x["id"] == ident and copie is not None:
                x["copie"] = copie
        ecrire(d)


def maj_adresse_distant(ident: str, adresse: str, port: int) -> None:
    with _verrou:
        d = lire()
        for x in d["distants"]:
            if x["id"] == ident and (x["adresse"], x["port"]) != (adresse, port):
                x["adresse"], x["port"] = adresse, int(port)
                ecrire(d)


# ------------------------------------------------------------------ limites d'essais et journal
class Limiteur:
    """Au plus `maximum` événements par `fenetre` secondes, par clé (adresse) et au total."""

    def __init__(self, maximum: int, fenetre: float, maximum_total: int | None = None):
        self.maximum, self.fenetre, self.total = maximum, fenetre, maximum_total
        self._par: dict[str, collections.deque] = {}
        self._tous: collections.deque = collections.deque()
        self._v = threading.Lock()

    def _purger(self, q: collections.deque, maintenant: float) -> None:
        while q and maintenant - q[0] > self.fenetre:
            q.popleft()

    def permis(self, cle: str) -> bool:
        with self._v:
            m = time.monotonic()
            q = self._par.setdefault(cle, collections.deque())
            self._purger(q, m)
            self._purger(self._tous, m)
            if len(q) >= self.maximum or (self.total is not None and len(self._tous) >= self.total):
                return False
            return True

    def noter(self, cle: str) -> None:
        with self._v:
            m = time.monotonic()
            self._par.setdefault(cle, collections.deque()).append(m)
            self._tous.append(m)
            if len(self._par) > 5000:  # ne grossit pas sans fin
                self._par = {k: v for k, v in self._par.items() if v and m - v[-1] < self.fenetre}


RECENTS: collections.deque = collections.deque(maxlen=60)


def journaliser(evenement: str, adresse: str, detail: str = "") -> None:
    ligne = {"quand": datetime.now().isoformat(timespec="seconds"), "evenement": evenement,
             "adresse": str(adresse)[:60], "detail": str(detail)[:200]}
    RECENTS.appendleft(ligne)
    try:
        f = dossier() / "journal.log"
        f.parent.mkdir(parents=True, exist_ok=True)
        if f.exists() and f.stat().st_size > 400_000:
            f.replace(f.with_suffix(".1.log"))
        with open(f, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    except OSError:
        pass


class Jumelage:
    """Code à 6 chiffres en cours (un seul à la fois), en mémoire seulement."""

    def __init__(self):
        self._v = threading.Lock()
        self.code: str | None = None
        self.expire = 0.0
        self.essais = 0
        self.verrouille = False
        self.par_adresse = Limiteur(10, 300, maximum_total=40)

    def nouveau(self) -> dict:
        with self._v:
            self.code = f"{secrets.randbelow(10 ** 6):06d}"
            self.expire = time.monotonic() + DUREE_CODE
            self.essais = 0
            self.verrouille = False
            return self.etat() | {"code": self.code}

    def annuler(self) -> None:
        with self._v:
            self.code = None

    def etat(self) -> dict:
        reste = max(0, int(self.expire - time.monotonic())) if self.code else 0
        return {"actif": bool(self.code) and reste > 0 and not self.verrouille, "reste": reste,
                "essais_restants": max(0, ESSAIS_PAR_CODE - self.essais), "verrouille": self.verrouille}

    def essayer(self, code, adresse: str) -> tuple[bool, str]:
        """(réussi, raison). Chaque essai compte, réussi ou non; un code réussi ne sert qu'une fois."""
        if not self.par_adresse.permis(adresse):
            journaliser("jumelage_limite", adresse, "trop d'essais : attendre 5 minutes")
            return False, "trop_d_essais"
        self.par_adresse.noter(adresse)
        with self._v:
            if not self.code or time.monotonic() > self.expire:
                journaliser("jumelage_refuse", adresse, "aucun code valide en cours")
                return False, "aucun_code"
            if self.verrouille:
                journaliser("jumelage_refuse", adresse, "code verrouillé")
                return False, "verrouille"
            self.essais += 1
            if isinstance(code, str) and re.fullmatch(r"\d{6}", code) and hmac.compare_digest(code, self.code):
                self.code = None
                journaliser("jumelage_reussi", adresse)
                return True, "ok"
            if self.essais >= ESSAIS_PAR_CODE:
                self.verrouille = True
                journaliser("jumelage_verrouille", adresse, f"{self.essais} essais ratés : code verrouillé")
                return False, "verrouille"
            journaliser("jumelage_refuse", adresse, f"mauvais code ({self.essais}/{ESSAIS_PAR_CODE})")
            return False, "mauvais_code"
