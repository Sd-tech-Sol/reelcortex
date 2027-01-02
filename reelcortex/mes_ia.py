"""Mes IA à distance (TASK-145) : Claude sur le Web ou au téléphone, ChatGPT… cherchent dans le cerveau par Internet.

Ce module garde qui peut entrer; `porte_ia.py` tient la porte. Règles :
- Fermé au départ. L'usager ouvre, puis branche un service à la fois avec un code affiché sur son ordinateur : huit
  caractères, une seule fois, dix minutes, cinq essais par visiteur. Sans ce code, connaître l'adresse ne donne rien.
- Seulement des services connus (`SERVICES`) : le retour de la connexion va chez eux, jamais ailleurs.
- Les jetons ne sont gardés que par leur empreinte, hors du cerveau. L'accès dure une heure et se renouvelle; un vieux
  renouvellement qui resurgit retire l'accès. Soixante jours sans servir : il s'éteint.
- Un accès vaut pour UN cerveau, et ne voit que le partage choisi (`partage_ia`). Les cerveaux reliés restent dehors, sauf
  si l'usager les ajoute.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
from datetime import datetime
from urllib.parse import urlsplit

from . import appareils, coffre, ecriture, partage_ia
from .config import Config, identite_cerveau

FICHIER = "mes_ia.json"
SERVICES = {"claude.ai": ("Claude", r"/api/mcp/auth_callback"), "claude.com": ("Claude", r"/api/mcp/auth_callback"),
            "chatgpt.com": ("ChatGPT", r"/connector_platform_oauth_redirect|/connector/oauth/[\w-]{1,200}")}
ACCES_S, INACTIF_S, REPRISE_S, REESSAI_S = 3600, 60 * 86400, 120, 5.0
CODE_S, CODE_ESSAIS, CODE_TOTAL = 600, 5, 1000  # par visiteur, puis en tout (sur 1 000 milliards de codes possibles)
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sans I, O, 0 ni 1 : rien à confondre
_verrou = threading.RLock()


class Refuse(Exception):
    """Erreur OAuth : `code` est le mot prévu par la norme (invalid_grant…)."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(detail or code)
        self.code = code


def _empreinte(x: str) -> str:
    return hashlib.sha256(x.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ ce qui est gardé
# La porte lit ceci à chaque demande : la mémoire fait foi, le fichier ne sert qu'à s'en souvenir au prochain démarrage.
# Un fichier occupé ne peut donc ni retarder « Fermer » ou « Retirer », ni faire croire que tout est vide.
_memoire: dict = {"fichier": None, "etat": None, "ecrit": True, "attend": False}


def lire() -> dict:
    """OSError si le fichier existe mais reste illisible au premier chargement : ce n'est pas « rien »."""
    with _verrou:
        f = appareils.dossier() / FICHIER
        if _memoire["fichier"] != f:
            brut = ecriture.lire_ou_rien(f)
            try:
                d = json.loads(brut) if brut else {}
            except ValueError:
                d = None
            if not isinstance(d, dict):
                ecriture.mettre_de_cote(f)
                d = {}
            _memoire.update(fichier=f, etat=_propre(d), ecrit=True)
        return copy.deepcopy(_memoire["etat"])


def _propre(d: dict) -> dict:
    return {"actif": d.get("actif") is True, "hote": str(d.get("hote") or ""), "relais": int(d.get("relais") or 0),
            "lobes": [x for x in d.get("lobes") or [] if isinstance(x, str)] if isinstance(d.get("lobes"), list) else [], "sceau": str(d.get("sceau") or ""),
            "services": [s for s in d.get("services") or [] if isinstance(s, dict) and s.get("id")]}


def hote_ouvert() -> str:
    """L'adresse publique si l'accès est ouvert, sinon rien. Lu à chaque demande : sans copie."""
    with _verrou:
        try:
            e = _memoire["etat"] if _memoire["fichier"] == appareils.dossier() / FICHIER else lire()
        except OSError:
            return ""
        return e["hote"] if e["actif"] else ""


def regler(**champs) -> dict:
    with _verrou:
        d = {**lire(), **champs}
        d["sceau"] = d["sceau"] or secrets.token_hex(32)
        _memoire.update(etat=copy.deepcopy(d), ecrit=False)  # vaut tout de suite, même si le disque fait attendre
        enregistrer()
        return d


def enregistrer() -> bool:
    """Écrit l'état en mémoire, s'il ne l'est pas déjà. Faux si le disque refuse : réessayé d'ici quelques secondes."""
    with _verrou:
        if _memoire["ecrit"]:
            return True
        try:
            coffre.ecrire_prive(_memoire["fichier"], json.dumps(_memoire["etat"], ensure_ascii=False, indent=1).encode("utf-8"))
            _memoire["ecrit"] = True
        except OSError:
            if not _memoire["attend"]:
                _memoire["attend"] = True
                fil = threading.Timer(REESSAI_S, _reessayer)
                fil.daemon = True
                fil.start()
        return _memoire["ecrit"]


def _reessayer() -> None:
    with _verrou:
        _memoire["attend"] = False
        enregistrer()


def services() -> list[dict]:
    """Pour l'écran : jamais une empreinte."""
    return [{k: s.get(k) for k in ("id", "nom", "cree", "vu", "modifiee", "cerveau")} for s in _vivants(lire())]


def _vivants(d: dict) -> list[dict]:
    return [s for s in d["services"] if s.get("fin", 0) > time.time()]


def retirer(ident: str) -> bool:
    with _verrou:
        d = lire()
        restent = [s for s in d["services"] if s["id"] != ident]
        if len(restent) == len(d["services"]):
            return False
        nom = next(s["nom"] for s in d["services"] if s["id"] == ident)
        regler(services=restent)
        appareils.journaliser("ia_retiree", "", f"{nom} : accès retiré")
        return True


def partage(cfg: Config) -> dict:
    p = partage_ia.lire(cfg)
    return p if identite_cerveau(cfg.cerveau) in lire()["lobes"] else {**p, "lobes": {}}


def montrer_lobes(cerveau: str, oui: bool) -> None:
    """Les cerveaux reliés cochés se voient aussi à distance. Un choix par cerveau."""
    with _verrou:
        regler(lobes=[x for x in lire()["lobes"] if x != cerveau] + ([cerveau] if oui and cerveau else []))


# ------------------------------------------------------------------ à qui le navigateur peut être renvoyé
def service_de(redirection) -> str | None:
    """Le nom du service à cette adresse de retour, ou None si ce n'est pas exactement l'une des leurs."""
    if not isinstance(redirection, str) or len(redirection) > 500 or not redirection.isascii() or "\\" in redirection:
        return None
    try:
        u = urlsplit(redirection)
        port = u.port
    except ValueError:
        return None
    connu = SERVICES.get(u.hostname or "")
    if not connu or u.scheme != "https" or u.netloc != u.hostname or port or u.query or u.fragment or "#" in redirection:
        return None
    return connu[0] if re.fullmatch(connu[1], u.path) else None


def inscrire(redirections) -> str:
    """Un service se présente : son numéro porte lui-même ses adresses de retour, scellées. Rien n'est gardé ici, donc
    inscrire mille fois ne remplit rien."""
    if not isinstance(redirections, list) or not 0 < len(redirections) <= 5 or not all(service_de(r) for r in redirections):
        raise Refuse("invalid_redirect_uri", "adresse de retour inconnue")
    corps = base64.urlsafe_b64encode(json.dumps(sorted(set(redirections))).encode()).decode().rstrip("=")
    return f"{corps}.{_sceller(corps)}"


def _sceller(corps: str) -> str:
    sceau = lire()["sceau"] or regler()["sceau"]
    return hmac.new(bytes.fromhex(sceau), corps.encode(), hashlib.sha256).hexdigest()[:40]


def retours_de(client) -> list[str]:
    """Les adresses de retour de ce numéro; vide s'il n'est pas de nous."""
    corps, _, sceau = str(client or "")[:4000].partition(".")
    if not sceau or not sceau.isascii() or not corps.isascii() or not hmac.compare_digest(sceau, _sceller(corps)):
        return []
    try:
        return [r for r in json.loads(base64.urlsafe_b64decode(corps + "=" * (-len(corps) % 4))) if service_de(r)]
    except (ValueError, TypeError):
        return []


# ------------------------------------------------------------------ le code affiché sur l'ordinateur
class Branchement:
    """Le code en cours et les autorisations à échanger. En mémoire seulement : redémarrer annule tout."""

    def __init__(self):
        self._v = threading.RLock()
        self._code, self._fin, self._cerveau = "", 0.0, ""
        self._erreurs: dict[str, int] = {}    # visiteur → mauvais codes, pour le code en cours
        self._attente: dict[str, dict] = {}   # empreinte du code OAuth → ce qu'il permet, deux minutes
        self._servis: dict[str, str] = {}     # empreinte d'un code déjà échangé → accès ouvert
        self.dernier = ""                     # « Claude » : l'écran dit que c'est fait

    def nouveau(self, cerveau: str) -> dict:
        """Un code vaut pour le cerveau ouvert au moment où il est demandé, et pour aucun autre."""
        with self._v:
            self._cerveau = cerveau
            self._code = "".join(secrets.choice(ALPHABET) for _ in range(8))
            self._fin, self._erreurs, self.dernier = time.monotonic() + CODE_S, {}, ""
            return self.etat(cerveau)

    def etat(self, cerveau: str) -> dict:
        with self._v:
            self._suivre(cerveau)
            reste = self._fin - time.monotonic()
            if not self._code or reste <= 0:
                return {"code": "", "reste_s": 0, "branche": self.dernier, "mauvais": 0}
            return {"code": f"{self._code[:4]}-{self._code[4:]}", "reste_s": int(reste), "branche": "", "mauvais": sum(self._erreurs.values())}

    def _suivre(self, cerveau: str) -> None:
        if self._code and cerveau != self._cerveau:
            self._code = ""

    def annuler(self) -> None:
        with self._v:
            self._code, self._attente = "", {}

    def epuise(self, visiteur: str) -> bool:
        with self._v:
            return bool(self._code) and self._erreurs.get(visiteur, 0) >= CODE_ESSAIS

    def accepter(self, code: str, service: str, cerveau: str, visiteur: str = "") -> bool:
        """Le bon code, une seule fois. Cinq erreurs ferment la page à CE visiteur : un inconnu n'annule pas le code affiché
        à l'usager. Mille erreurs en tout l'annulent quand même."""
        propre = re.sub(r"[^A-Z0-9]", "", str(code or "")[:40].upper())
        with self._v:
            self._suivre(cerveau)
            if not cerveau or not self._code or time.monotonic() > self._fin or self.epuise(visiteur):
                return False
            if hmac.compare_digest(propre, self._code):
                self._code, self.dernier = "", service
                return True
            self._erreurs[visiteur] = self._erreurs.get(visiteur, 0) + 1
            if sum(self._erreurs.values()) >= CODE_TOTAL:
                self._code = ""
                appareils.journaliser("ia_refusee", "", f"{service} : {CODE_TOTAL} mauvais codes, le code est annulé")
            return False

    def autoriser(self, **permis) -> str:
        code = secrets.token_urlsafe(32)
        with self._v:
            m = time.monotonic()
            self._attente = {k: v for k, v in self._attente.items() if v["fin"] > m} | {_empreinte(code): {**permis, "fin": m + 120}}
        return code

    def echanger(self, code, client, retour, verificateur) -> dict:
        """Code OAuth + preuve PKCE → jetons. Un code présenté deux fois retire l'accès qu'il avait ouvert."""
        cle = _empreinte(str(code or "")[:200])
        with self._v:
            if cle in self._servis:
                retirer(self._servis.pop(cle))
                raise Refuse("invalid_grant")
            a = self._attente.pop(cle, None)
            defi = base64.urlsafe_b64encode(hashlib.sha256(str(verificateur or "").encode()).digest()).decode().rstrip("=")
            if not a or a["fin"] < time.monotonic() or a["client"] != client or a["retour"] != retour \
                    or not 43 <= len(str(verificateur or "")) <= 128 or not hmac.compare_digest(defi, a["defi"]):
                raise Refuse("invalid_grant")
            jetons, ident = ouvrir(a["service"], client, a["cerveau"])
            self._servis = dict(list(self._servis.items())[-49:]) | {cle: ident}
            return jetons


# ------------------------------------------------------------------ les jetons
_rendus: dict[str, tuple[float, dict]] = {}  # empreinte d'un renouvellement servi à l'instant → la paire rendue


def _paire(s: dict) -> dict:
    """Une nouvelle paire pour cet accès; l'entrée ne garde que leurs empreintes. Les douze dernières restent connues, pour
    reconnaître un jeton copié."""
    acces, suite, m = secrets.token_urlsafe(32), secrets.token_urlsafe(32), time.time()
    s["paires"] = [*s.get("paires", []), {"acces": _empreinte(acces), "acces_fin": m + ACCES_S, "suite": _empreinte(suite), "servie": 0}][-12:]
    s["fin"] = m + INACTIF_S
    return {"access_token": acces, "token_type": "Bearer", "expires_in": ACCES_S, "refresh_token": suite, "scope": "cerveau"}


def ouvrir(nom: str, client: str, cerveau: str) -> tuple[dict, str]:
    with _verrou:
        s = {"id": secrets.token_hex(6), "nom": nom, "client": _empreinte(client), "cerveau": cerveau,
             "cree": datetime.now().isoformat(timespec="seconds"), "vu": None, "modifiee": None}
        jetons = _paire(s)
        regler(services=[*_vivants(lire()), s][-20:])
        appareils.journaliser("ia_branchee", "", f"{nom} : branché au cerveau")
        return jetons, s["id"]


def _trouver(d: dict, champ: str, jeton) -> tuple[dict, dict] | tuple[None, None]:
    if not isinstance(jeton, str) or not 20 <= len(jeton) <= 200:
        return None, None
    h = _empreinte(jeton)
    return next(((s, x) for s in _vivants(d) for x in s.get("paires", []) if hmac.compare_digest(x[champ], h)), (None, None))


def renouveler(suite, client) -> dict:
    """Le renouvellement change à chaque fois. Redemandé dans les deux minutes (réponse perdue, deux demandes ensemble), il rend
    la même paire : une seule lignée, donc un jeton copié finit toujours par se voir. Après, le revoir veut dire qu'il a été
    copié : l'accès est retiré."""
    with _verrou:
        d = lire()
        s, x = _trouver(d, "suite", suite)
        if not s or not hmac.compare_digest(s["client"], _empreinte(str(client or ""))):
            raise Refuse("invalid_grant")
        if x["servie"] and time.time() - x["servie"] > REPRISE_S:
            appareils.journaliser("ia_refusee", "", f"{s['nom']} : un ancien jeton a resservi, l'accès est retiré")
            retirer(s["id"])
            raise Refuse("invalid_grant")
        m, cle = time.monotonic(), x["suite"]
        for k in [k for k, (fin, _) in _rendus.items() if fin < m]:
            del _rendus[k]
        if x["servie"] and cle in _rendus:
            return dict(_rendus[cle][1])
        x["servie"] = x["servie"] or time.time()
        jetons = _paire(s)
        _rendus[cle] = (m + REPRISE_S, jetons)  # en mémoire seulement, deux minutes
        regler(services=d["services"])
        return dict(jetons)


def verifier(acces) -> dict | None:
    with _verrou:
        d = lire()
        s, x = _trouver(d, "acces", acces)
        if not s or x["acces_fin"] < time.time():
            return None
        if time.time() - s.get("vu_t", 0) > 60:  # date de la dernière visite, sans écrire sans arrêt
            s.update(vu=datetime.now().isoformat(timespec="seconds"), vu_t=time.time())
            regler(services=d["services"])
        return s


def noter_modification(ident: str) -> None:
    with _verrou:
        d = lire()
        for s in d["services"]:
            if s["id"] == ident:
                s["modifiee"] = datetime.now().isoformat(timespec="seconds")
                regler(services=d["services"])
