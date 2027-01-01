"""Client HTTPS vers un autre reelcortex du réseau local, avec ÉPINGLAGE de son autorité locale.

On ne fait confiance qu'au certificat d'AC dont l'empreinte SHA-256 a été vue sur l'autre écran (QR, lien de
jumelage) ou annoncée par sa balise et confirmée par l'usager. Le nom d'hôte n'est pas vérifié (l'adresse IP d'un
appareil change), mais la chaîne doit venir de CETTE autorité, qui n'existe que sur cet appareil.
Seules des adresses privées sont acceptées : ce client ne peut pas servir à joindre Internet.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import ssl
from urllib.parse import urlencode

from .certificats import _ip_permise, empreinte_pem

MAX_REPONSE = 64 * 1024 ** 2


class ErreurAppareil(Exception):
    """`statut` : la réponse de l'autre appareil (0 : aucune réponse)."""
    statut = 0

    @property
    def passagere(self) -> bool:
        """À reprendre plus tard : pas de réponse, panne de l'autre côté, trop de demandes, accès en pause ou à refaire."""
        return self.statut in (0, 401, 408, 409, 429) or self.statut >= 500


def verifier_adresse(adresse: str, port) -> tuple[str, int]:
    adresse = str(adresse or "").strip().strip("[]")
    if not _ip_permise(adresse):
        raise ErreurAppareil("Adresse refusée : seulement une adresse IP du réseau local (ex. 192.168.1.20).")
    if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
        raise ErreurAppareil("Port invalide.")
    return adresse, port


class Client:
    def __init__(self, adresse: str, port: int, ac_pem: str | None = None, jeton: str | None = None, delai: float = 10):
        self.adresse, self.port = verifier_adresse(adresse, port)
        self.ac_pem, self.jeton, self.delai = ac_pem, jeton, delai
        self.patience: float | None = None  # attente de la réponse, une fois l'autre appareil joint (None : comme `delai`)

    def _contexte(self) -> ssl.SSLContext:
        if self.ac_pem:
            ctx = ssl.create_default_context(cafile=None, cadata=self.ac_pem)
            ctx.check_hostname = False  # l'adresse change; l'autorité épinglée, elle, ne change pas
            ctx.verify_mode = ssl.CERT_REQUIRED
            return ctx
        # Sans autorité connue : SEULEMENT pour lire le certificat public et comparer son empreinte (aucun jeton envoyé)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx

    def requete(self, methode: str, chemin: str, params: dict | None = None, corps: dict | None = None,
                max_octets: int = MAX_REPONSE) -> tuple[int, bytes]:
        if self.jeton and not self.ac_pem:
            raise ErreurAppareil("Refus d'envoyer un jeton sans autorité épinglée.")
        if params:
            chemin += "?" + urlencode(params)
        entetes = {"Accept": "application/json", "X-S2B": "1"}
        donnees = None
        if corps is not None:
            donnees = json.dumps(corps).encode("utf-8")
            entetes["Content-Type"] = "application/json"
        if self.jeton:
            entetes["Authorization"] = f"Bearer {self.jeton}"
        conn = http.client.HTTPSConnection(self.adresse, self.port, timeout=self.delai, context=self._contexte())
        try:
            conn.connect()
            if self.patience:
                conn.sock.settimeout(self.patience)
            conn.request(methode, chemin, body=donnees, headers=entetes)
            r = conn.getresponse()
            brut = r.read(max_octets + 1)
            if len(brut) > max_octets:
                raise ErreurAppareil("Réponse trop grosse.")
            return r.status, brut
        except ssl.SSLCertVerificationError as e:
            raise ErreurAppareil("Certificat inattendu : ce n'est pas l'appareil jumelé (ou il a été réinstallé).") from e
        except (OSError, http.client.HTTPException) as e:
            raise ErreurAppareil(f"Appareil injoignable ({self.adresse}:{self.port}) : {e}") from e
        finally:
            conn.close()

    def json(self, methode: str, chemin: str, params: dict | None = None, corps: dict | None = None):
        statut, brut = self.requete(methode, chemin, params, corps, max_octets=32 * 1024 ** 2)
        try:
            d = json.loads(brut.decode("utf-8") or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            raise ErreurAppareil(f"Réponse illisible ({statut}).") from e
        if statut >= 400:
            detail = d.get("detail") if isinstance(d, dict) else None
            erreur = ErreurAppareil(str(detail or f"erreur {statut}")[:300])
            erreur.statut = statut
            raise erreur
        return d


def sonder(adresse: str, port: int) -> dict:
    """Identité publique et autorité d'un appareil, SANS lui faire confiance : à comparer avec l'autre écran."""
    c = Client(adresse, port)
    ident = c.json("GET", "/api/appareil")
    statut, pem = c.requete("GET", "/certificat.pem", max_octets=20_000)
    if statut != 200:
        raise ErreurAppareil("Certificat introuvable sur cet appareil.")
    try:
        empreinte = empreinte_pem(pem)
    except Exception as e:
        raise ErreurAppareil("Certificat illisible.") from e
    if not isinstance(ident, dict) or ident.get("s2b") != 1:
        raise ErreurAppareil("Ce n'est pas un reelcortex.")
    return {"id": str(ident.get("id", ""))[:16], "nom": str(ident.get("nom", ""))[:40], "empreinte": empreinte,
            "ac_pem": pem.decode("ascii", errors="replace")}


def jumeler(adresse: str, port: int, empreinte_attendue: str, code: str, mon_nom: str) -> dict:
    """Jumelle CET appareil avec l'autre : vérifie l'empreinte épinglée, envoie le code, reçoit un jeton."""
    info = sonder(adresse, port)
    attendue = (empreinte_attendue or "").lower().replace(":", "").replace(" ", "")
    if len(attendue) != 64 or info["empreinte"] != attendue:
        raise ErreurAppareil("L'empreinte du certificat ne correspond pas : jumelage annulé (appareil différent ?).")
    c = Client(adresse, port, ac_pem=info["ac_pem"])  # désormais épinglé : la suite passe par cette autorité seulement
    r = c.json("POST", "/api/jumeler", corps={"code": str(code).strip(), "nom": mon_nom, "appareil": True})
    jeton = r.get("jeton") if isinstance(r, dict) else None
    if not isinstance(jeton, str) or len(jeton) < 30:
        raise ErreurAppareil("Jumelage refusé.")
    return {"id": info["id"], "nom": info["nom"] or "reelcortex", "adresse": c.adresse, "port": c.port,
            "empreinte": info["empreinte"], "ac_pem": info["ac_pem"], "jeton": jeton}


def pour(distant: dict, delai: float = 15) -> Client:
    return Client(distant["adresse"], int(distant["port"]), ac_pem=distant["ac_pem"], jeton=distant["jeton"], delai=delai)


def sha256(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()
