"""Une adresse que les téléphones reconnaissent d'eux-mêmes (TASK-147), pour lire les fiches en mode avion.

Un navigateur n'ouvre des fiches sans réseau que si le certificat de l'ordinateur est reconnu. Le nôtre (`certificats.py`)
demande une installation à la main sur le téléphone : OWNER n'y est pas arrivé (2026-12-31). Tailscale, lui, peut obtenir
un vrai certificat pour le nom de l'ordinateur (`<ordinateur>.<réseau>.ts.net`), renouvelé ici tout seul.

- Rien de neuf n'est ouvert : c'est le même écouteur, le même port et les mêmes jetons. Seul le certificat présenté change,
  selon le nom demandé (SNI). Le nom ne mène à l'ordinateur que depuis le réseau Tailscale de la personne.
- Jamais sans un oui : le nom (et lui seul) est inscrit au registre public des certificats.
- La clé est faite par Tailscale sur cet ordinateur et gardée avec les autres clés des appareils (droits 600).
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import ssl
import tempfile
import threading
from pathlib import Path

from . import acces_distant, appareils
from .certificats import _ecrire_prive

MARGE = dt.timedelta(days=30)  # un certificat vaut 90 jours : on le refait quand il en reste moins de 30
DELAI_CERTIFICAT = 150.0       # la première fois, Tailscale et l'autorité publique prennent parfois plus d'une minute


def situation() -> dict:
    """Ce que Tailscale permet sur cet ordinateur : {installe, connecte, nom, https}. Lecture seule."""
    s = {"installe": bool(acces_distant.executable()), "connecte": False, "nom": "", "https": False}
    if not s["installe"]:
        return s
    code, texte = acces_distant._lancer(["status", "--json"])
    try:
        d = json.loads(texte) if code == 0 else {}
    except json.JSONDecodeError:
        d = {}
    if not isinstance(d, dict):
        return s
    soi = d.get("Self") if isinstance(d.get("Self"), dict) else {}
    s["connecte"] = d.get("BackendState") == "Running"
    s["nom"] = str(soi.get("DNSName") or "").rstrip(".").lower()
    permis = d.get("CertDomains")  # vide tant que « HTTPS Certificates » n'est pas activé dans le compte Tailscale
    s["https"] = bool(s["nom"]) and isinstance(permis, list) and s["nom"] in [str(x).rstrip(".").lower() for x in permis]
    return s


class AdresseSure:
    """Le nom reconnu et son certificat, dans `dossier` (réglages personnels)."""

    def __init__(self, dossier: Path):
        self.pem = Path(dossier) / "adresse.pem"  # clé et chaîne ensemble : remplacées d'un seul coup
        self._v = threading.RLock()
        self._demande = threading.Lock()  # à part : Tailscale peut prendre deux minutes, l'adresse répond pendant ce temps
        self._vu: tuple | None = None  # (date du fichier, contexte TLS, noms, fin)

    # ------------------------------------------------------------ lecture
    def _charger(self) -> tuple | None:
        """(contexte, noms, fin) du certificat gardé; relu seulement quand le fichier change."""
        try:
            marque = self.pem.stat().st_mtime_ns
        except OSError:
            return None
        with self._v:
            if not self._vu or self._vu[0] != marque:
                try:
                    self._vu = (marque, *_lire(self.pem))
                except (OSError, ValueError, ssl.SSLError):
                    self._vu = (marque, None, set(), None)
            return self._vu[1:] if self._vu[1] else None

    def hote(self) -> str:
        """Le nom à donner aux téléphones, seulement s'il est voulu et que son certificat est bon. Sinon « »."""
        r = appareils.adresse_sure()
        c = self._charger() if r["actif"] and r["hote"] else None
        return r["hote"] if c and r["hote"] in c[1] and c[2] > dt.datetime.now(dt.timezone.utc) else ""

    def fin(self) -> dt.datetime | None:
        c = self._charger()
        return c[2] if c else None

    def aiguiller(self, prise, nom, _contexte):
        """Rappel SNI : ce nom-là reçoit le certificat public; toute autre adresse garde celui de la maison."""
        try:
            if nom and nom.lower() == self.hote():
                prise.context = self._charger()[0]
        except Exception:  # noqa: BLE001 - jamais une connexion perdue pour ça : le certificat de la maison répond
            pass

    # ------------------------------------------------------------ obtention
    def demander(self, nom: str) -> dict:
        """Demande le certificat à Tailscale et le range. Rend {ok, raison}. N'écrit rien si quelque chose cloche."""
        nom = appareils.hote_distance_valide(nom)
        if not nom.endswith(".ts.net"):
            return {"ok": False, "raison": "nom"}
        with self._demande:
            self.pem.parent.mkdir(parents=True, exist_ok=True)
            tmp = Path(tempfile.mkdtemp(prefix="adresse-", dir=self.pem.parent))
            try:
                code, _ = acces_distant._lancer(["cert", "--cert-file", str(tmp / "c.pem"), "--key-file", str(tmp / "c.key"), nom],
                                                DELAI_CERTIFICAT)
                if code != 0:
                    return {"ok": False, "raison": "delai" if code == 124 else "echec"}
                (tmp / "tout.pem").touch(mode=0o600)
                (tmp / "tout.pem").write_bytes((tmp / "c.key").read_bytes().rstrip() + b"\n" + (tmp / "c.pem").read_bytes())
                _, noms, fin = _lire(tmp / "tout.pem")
                if nom not in noms or fin <= dt.datetime.now(dt.timezone.utc):
                    return {"ok": False, "raison": "echec"}
                _ecrire_prive(self.pem, (tmp / "tout.pem").read_bytes())
                return {"ok": True, "raison": ""}
            except (OSError, ValueError, ssl.SSLError):
                return {"ok": False, "raison": "echec"}
            finally:
                shutil.rmtree(tmp, ignore_errors=True)

    def entretenir(self) -> bool | None:
        """Refait le certificat quand la date approche. None : rien à faire; sinon, si ça a marché."""
        r = appareils.adresse_sure()
        if not (r["actif"] and r["hote"]):
            return None
        fin = self.fin()
        if fin and fin - dt.datetime.now(dt.timezone.utc) > MARGE:
            return None
        return self.demander(r["hote"])["ok"]

    def oublier(self) -> None:
        with self._v:
            self.pem.unlink(missing_ok=True)
            self._vu = None


def _lire(f: Path) -> tuple[ssl.SSLContext, set[str], dt.datetime]:
    """Lève si la clé et le certificat ne vont pas ensemble."""
    from cryptography import x509

    brut = f.read_bytes()
    debut = brut.find(b"-----BEGIN CERTIFICATE-----")
    if debut < 0:
        raise ValueError("certificat absent")
    cert = x509.load_pem_x509_certificate(brut[debut:])
    try:
        noms = {n.lower() for n in cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)}
    except x509.ExtensionNotFound:
        noms = set()
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(str(f))
    return ctx, noms, cert.not_valid_after_utc
