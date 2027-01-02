"""Appareils reliés en local : identité de cet appareil, jumelage, jetons, journal des tentatives.

Tout vit dans les réglages personnels (`<config>/reelcortex/appareils/`), jamais dans le cerveau ni le dépôt :
- `appareils.json` (droits 600) : réglage opt-in (`actif`, désactivé par défaut), identité (identifiant au hasard +
  nom affiché « reelcortex-XXXX », jamais le nom de l'ordi ni de l'usager), appareils jumelés (EMPREINTE SHA-256
  de leur jeton seulement, nom, date, dernière visite) et appareils distants que CET appareil peut lire (leur jeton,
  nécessaire pour leur parler, et l'empreinte épinglée de leur autorité locale);
- `journal.log` : tentatives de jumelage et refus (adresse, résultat), jamais de code ni de jeton.

Jumelage : code à 6 chiffres affiché sur cet appareil, valable 5 minutes, 5 essais au plus puis verrouillé;
limite d'essais par adresse et au total. Le jeton rendu est long (256 bits) et révocable.

Invitations (TASK-048) : un lien personnel (secret de 256 bits, empreinte seulement gardée) valable une fois et
pour une durée choisie, au nom d'une personne et avec ses droits (catégories visibles, envoi de liens, copie,
accès par Internet). Droits gardés avec chaque accès et appliqués par le serveur du réseau local.
Accès par Internet (opt-in) : un nom d'hôte précis (ex. Tailscale Funnel « machine.tailnet.ts.net ») dont les
requêtes arrivent par le tunnel local; par là, seules les invitations jumellent (jamais le code à 6 chiffres).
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

from . import ecriture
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
    return {"id": ident, "nom": f"reelcortex-{ident[:4].upper()}", "actif": False, "port": PORT_DEFAUT,
            "decouverte": False, "jumeles": [], "distants": [], "invitations": [], "version_droits": 2,
            "distance": {"actif": False, "hote": ""}, "mere": None}


def lire() -> dict:
    with _verrou:
        f = _fichier()
        brut = ecriture.lire_ou_rien(f)  # illisible à l'instant : une erreur, jamais des réglages neufs par-dessus les vrais
        try:
            d = json.loads(brut) if brut is not None else None
        except ValueError:
            d = None
        if brut and not isinstance(d, dict):
            ecriture.mettre_de_cote(f)
        if not isinstance(d, dict) or not re.fullmatch(r"[0-9a-f]{16}", str(d.get("id", ""))):
            d = _defaut()
            ecrire(d)
        migrer = d.get("version_droits", 1) < 2  # (avant de compléter par les valeurs par défaut)
        base = _defaut()
        for k, v in base.items():
            d.setdefault(k, v)
        if migrer:  # 0.7.0 enregistrait « internet » ouvert pour tout accès : on le referme
            for e in d.get("jumeles", []):  # (sauf invitations), le réseau local reste tel quel (revue 048-2)
                if e.get("genre") != "invite" and isinstance(e.get("droits"), dict):
                    e["droits"]["internet"] = False
            d["version_droits"] = 2
            ecrire(d)
        return d


def ecrire(d: dict) -> None:
    with _verrou:
        f = _fichier()
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(f".{secrets.token_hex(4)}.tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1)
        ecriture._patiemment(lambda: os.replace(tmp, f))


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
        if "distance" in champs:
            v = champs["distance"]
            if not isinstance(v, dict):
                raise ValueError("réglage d'accès par Internet invalide")
            dist = dict(d.get("distance") or {"actif": False, "hote": ""})
            if "hote" in v:
                dist["hote"] = hote_distance_valide(v["hote"])
            if "alerte" in v:  # alerte de sécurité gardée jusqu'à ce que l'hôte l'efface (revue 048-8)
                dist["alerte"] = str(v["alerte"] or "")[:400]
            if "funnel" in v:  # port que CE produit a publié par Tailscale Funnel (0 = aucun)
                if not isinstance(v["funnel"], int) or isinstance(v["funnel"], bool) or not 0 <= v["funnel"] <= 65535:
                    raise ValueError("port invalide")
                dist["funnel"] = v["funnel"]
            if "actif" in v:
                if not isinstance(v["actif"], bool):
                    raise ValueError("oui/non attendu")
                if v["actif"] and not dist.get("hote"):
                    raise ValueError("Indique d'abord l'adresse publique (ex. mon-pc.mon-reseau.ts.net).")
                dist["actif"] = v["actif"]
            d["distance"] = dist
        if "adresse_sure" in champs:  # TASK-147 : le nom Tailscale de cet ordi, avec un vrai certificat
            v = champs["adresse_sure"]
            if not isinstance(v, dict) or not isinstance(v.get("actif"), bool):
                raise ValueError("réglage d'adresse invalide")
            d["adresse_sure"] = {"actif": v["actif"], "hote": hote_distance_valide(v.get("hote"))}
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


_RE_HOTE = re.compile(r"(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")


def hote_distance_valide(hote) -> str:
    """Nom d'hôte public de CET ordi (tunnel local : Tailscale Funnel ou autre). Vide = aucun."""
    h = str(hote or "").strip().lower()
    for prefixe in ("https://", "http://"):
        if h.startswith(prefixe):
            h = h[len(prefixe):]
    h = h.split("/", 1)[0].rstrip(".")
    if not h:
        return ""
    if not _RE_HOTE.fullmatch(h) or h.endswith(".invalid") or h == "localhost":
        raise ValueError("Adresse publique invalide (ex. mon-pc.mon-reseau.ts.net).")
    return h


def port_tunnel() -> int:
    """Port du point d'entrée Internet (127.0.0.1) : celui du réseau local + 2 (S2B_PORT_TUNNEL pour les essais)."""
    v = os.environ.get("S2B_PORT_TUNNEL", "")
    if v.isdigit() and 1024 <= int(v) <= 65535:
        return int(v)
    p = int(lire()["port"])
    return p + 2 if p + 2 <= 65535 else p - 2  # toujours un port valide, jamais celui du réseau local


def distance() -> dict:
    d = lire().get("distance") or {}
    return {"actif": bool(d.get("actif")) and bool(d.get("hote")), "hote": str(d.get("hote") or ""),
            "funnel": int(d.get("funnel") or 0), "alerte": str(d.get("alerte") or "")}


def adresse_sure() -> dict:
    d = lire().get("adresse_sure") or {}
    return {"actif": bool(d.get("actif")) and bool(d.get("hote")), "hote": str(d.get("hote") or "")}


# ------------------------------------------------------------------ droits de chaque accès (TASK-048)
# Les accès d'avant gardent ce qu'ils avaient sur le réseau local; une invitation commence fermée. Par Internet :
# seulement une invitation qui l'autorise, ou un accès que l'hôte a ouvert lui-même (revue 048, DEC-033).
DROITS_DEFAUT = {"categories": "toutes", "envoyer": True, "copie": True, "internet": False}
DROITS_INVITE = {"categories": "toutes", "envoyer": False, "copie": False, "internet": True}
MAX_CATEGORIES = 300


def droits_valides(brut, base: dict | None = None) -> dict:
    if not isinstance(brut, dict):
        raise ValueError("droits invalides")
    d = dict(base or DROITS_DEFAUT)
    if "categories" in brut:
        c = brut["categories"]
        if c == "toutes":
            d["categories"] = "toutes"
        elif isinstance(c, list) and len(c) <= MAX_CATEGORIES:
            propres = []
            for x in c:
                x = str(x)
                if not x or len(x) > 120 or "/" in x or "\\" in x or x.startswith(".") or "\x00" in x:
                    raise ValueError("catégorie invalide")
                if x not in propres:
                    propres.append(x)
            d["categories"] = propres
        else:
            raise ValueError("catégories : « toutes » ou une liste attendue")
    for k in ("envoyer", "copie", "internet"):
        if k in brut:
            if not isinstance(brut[k], bool):
                raise ValueError("oui/non attendu")
            d[k] = brut[k]
    return d


def droits_de(entree: dict | None) -> dict:
    if not entree:
        return dict(DROITS_DEFAUT)
    try:
        return droits_valides(entree.get("droits") or {}, DROITS_DEFAUT)
    except ValueError:  # fichier abîmé : le moins possible
        return {"categories": [], "envoyer": False, "copie": False, "internet": False}


def empreinte_droits(droits: dict) -> str:
    """Revue 048-10 : une courte empreinte des droits, portée par le graphe de l'invité et comparée par son flux."""
    return hashlib.sha256(json.dumps(droits, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def categorie_permise(droits: dict, categorie: str) -> bool:
    c = droits.get("categories", "toutes")
    return c == "toutes" or categorie in c


def regler_droits(ident: str, droits) -> dict:
    with _verrou:
        d = lire()
        for e in d["jumeles"]:
            if e["id"] == ident:
                e["droits"] = droits_valides(droits, droits_de(e))
                ecrire(d)
                journaliser("droits", "", f"{e['nom']} : droits changés")
                return {k: v for k, v in e.items() if k != "empreinte"}
    raise KeyError(ident)


# ------------------------------------------------------------------ jetons des appareils jumelés
def _hacher(jeton: str) -> str:
    return hashlib.sha256(jeton.encode("utf-8")).hexdigest()


def creer_jeton(nom: str, genre: str = "navigateur", droits: dict | None = None, cerveau: str = "") -> tuple[str, dict]:
    """Nouvel appareil jumelé. Le jeton n'est rendu qu'une fois; seule son empreinte est gardée."""
    if genre not in ("navigateur", "appareil", "raccourci", "invite"):
        raise ValueError("genre inconnu")
    jeton = secrets.token_urlsafe(32)
    entree = {"id": secrets.token_hex(6), "nom": nom_valide(nom), "genre": genre, "empreinte": _hacher(jeton),
              "cree": datetime.now().isoformat(timespec="seconds"), "vu": None,
              "droits": droits_valides(droits or {}, DROITS_DEFAUT), "cerveau": cerveau}
    with _verrou:
        d = lire()
        d["jumeles"].append(entree)
        ecrire(d)
    return jeton, entree


def lier_au_cerveau(cerveau: str) -> None:
    """Accès créés avant la 0.11.25 : ils valaient pour le cerveau ouvert; ils y restent attachés (TASK-134)."""
    with _verrou:
        d = lire()
        sans = [e for e in (*d["jumeles"], *d.get("invitations", [])) if not e.get("cerveau")]
        if sans and cerveau:
            for e in sans:
                e["cerveau"] = cerveau
            ecrire(d)


def rattacher(ident: str, cerveau: str) -> None:
    """L'hôte permet à cet appareil de voir le cerveau ouvert maintenant (à la place de l'autre)."""
    with _verrou:
        d = lire()
        for e in d["jumeles"]:
            if e["id"] == ident:
                e["cerveau"] = cerveau
                ecrire(d)
                journaliser("droits", "", f"{e['nom']} : autorisé sur ce cerveau")
                return
    raise KeyError(ident)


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
    return [{k: v for k, v in e.items() if k != "empreinte"} | {"droits": droits_de(e)} for e in lire()["jumeles"]]


# ------------------------------------------------------------------ invitations personnelles (TASK-048)
DUREES_INVITATION = (1, 24, 72, 168, 720)  # heures


ACCUEILS = ("cerveau", "braincraft")


def creer_invitation(nom: str, droits: dict | None = None, heures: int = 72, accueil: str = "cerveau",
                     cerveau: str = "") -> tuple[str, dict]:
    """Lien personnel à usage unique. Le secret n'est rendu qu'une fois; seule son empreinte est gardée.
    `accueil` : où le visiteur arrive (le cerveau, ou directement l’Atlas — TASK-043; valeur « braincraft » gardée pour les liens déjà envoyés)."""
    if heures not in DUREES_INVITATION:
        raise ValueError("durée invalide")
    if accueil not in ACCUEILS:
        raise ValueError("accueil invalide")
    secret = secrets.token_urlsafe(32)
    maintenant = time.time()
    entree = {"id": secrets.token_hex(6), "nom": nom_valide(nom), "empreinte": _hacher(secret),
              "droits": droits_valides(droits or {}, DROITS_INVITE), "accueil": accueil, "cerveau": cerveau,
              "cree": datetime.now().isoformat(timespec="seconds"), "expire_ts": maintenant + heures * 3600,
              "expire": datetime.fromtimestamp(maintenant + heures * 3600).isoformat(timespec="minutes")}
    with _verrou:
        d = lire()
        d["invitations"] = [i for i in d.get("invitations", []) if i.get("expire_ts", 0) > maintenant][-49:]
        d["invitations"].append(entree)
        ecrire(d)
    journaliser("invitation", "", f"invitation créée pour {entree['nom']} ({heures} h)")
    return secret, entree


def invitations() -> list[dict]:
    m = time.time()
    return [{k: v for k, v in i.items() if k != "empreinte"} for i in lire().get("invitations", [])
            if i.get("expire_ts", 0) > m]


def annuler_invitation(ident: str) -> bool:
    with _verrou:
        d = lire()
        reste = [i for i in d.get("invitations", []) if i["id"] != ident]
        if len(reste) == len(d.get("invitations", [])):
            return False
        d["invitations"] = reste
        ecrire(d)
    journaliser("invitation_annulee", "", ident)
    return True


def invitation_internet(secret) -> bool:
    """L'invitation (valide) permet-elle d'entrer par Internet ? Ne la consomme pas."""
    if not isinstance(secret, str) or not 20 <= len(secret) <= 200:
        return False
    h, m = _hacher(secret), time.time()
    for i in lire().get("invitations", []):
        if hmac.compare_digest(i.get("empreinte", ""), h) and i.get("expire_ts", 0) > m:
            return bool(droits_valides(i.get("droits") or {}, DROITS_INVITE)["internet"])
    return False


def utiliser_invitation(secret, cerveau: str = "") -> dict | None:
    """L'invitation correspondante (retirée : elle ne sert qu'une fois), ou None. Faite pour un autre cerveau : elle
    n'ouvre pas celui-ci et reste valable pour le sien."""
    if not isinstance(secret, str) or not 20 <= len(secret) <= 200:
        return None
    h = _hacher(secret)
    with _verrou:
        d = lire()
        m = time.time()
        trouve = None
        for i in d.get("invitations", []):
            if hmac.compare_digest(i.get("empreinte", ""), h):
                trouve = i
        if not trouve or (cerveau and trouve.get("cerveau") != cerveau):
            return None
        d["invitations"] = [i for i in d["invitations"] if i["id"] != trouve["id"]]
        ecrire(d)
        return trouve if trouve.get("expire_ts", 0) > m else None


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
