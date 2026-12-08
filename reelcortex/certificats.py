"""Certificats du mode « Appareils reliés » (réseau local) : chiffrement sans service extérieur.

Chaque appareil fabrique, sur place et une seule fois, sa propre petite autorité (« AC locale ») :
- elle est LIMITÉE par contrainte de nom aux adresses privées (10/8, 172.16/12, 192.168/16, 127/8, 100.64/10
  de Tailscale, fc00::/7, fe80::/10) et à aucun nom de domaine réel : même installée comme « de confiance » sur un
  téléphone, elle ne peut pas servir à se faire passer pour un vrai site web;
- elle signe le certificat du serveur réseau (adresses IP locales en SAN, 397 jours, renouvelé tout seul).

L'empreinte publiée (QR, balise de découverte) est le SHA-256 du certificat de l'AC : un autre reelcortex
l'épingle (il ne fait confiance qu'à CETTE autorité), un navigateur la montre pour comparaison.
Clés privées : dossier des réglages personnels (jamais dans le cerveau ni le dépôt), droits 600.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import ipaddress
import os
import secrets
import threading
from pathlib import Path

_verrou = threading.RLock()  # deux fils ne fabriquent jamais l'autorité en même temps

RESEAUX_PERMIS = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "100.64.0.0/10",
                  "169.254.0.0/16", "fc00::/7", "fe80::/10", "::1/128"]
DUREE_SERVEUR = 397  # jours (limite des navigateurs pour un certificat de serveur)


def _ecrire_prive(f: Path, octets: bytes) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(f.suffix + f".{secrets.token_hex(4)}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(octets)
    os.replace(tmp, f)


def empreinte_der(der: bytes) -> str:
    return hashlib.sha256(der).hexdigest()


def empreinte_pem(pem: bytes | str) -> str:
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import Encoding

    if isinstance(pem, str):
        pem = pem.encode("ascii")
    return empreinte_der(x509.load_pem_x509_certificate(pem).public_bytes(Encoding.DER))


def lisible(empreinte: str, groupes: int = 8) -> str:
    """« 3fa1 9c02 … » : le début de l'empreinte, à comparer à l'œil entre deux écrans."""
    e = (empreinte or "").upper()
    return " ".join(e[i:i + 4] for i in range(0, min(len(e), groupes * 4), 4))


class Certificats:
    """AC locale + certificat du serveur, dans `dossier` (réglages personnels)."""

    def __init__(self, dossier: Path, ident: str):
        self.dossier = Path(dossier)
        self.ident = ident
        self.ca_cle = self.dossier / "ac.key"
        self.ca_pem = self.dossier / "ac.pem"
        self.cle = self.dossier / "serveur.key"
        self.pem = self.dossier / "serveur.pem"
        self.chaine = self.dossier / "serveur_chaine.pem"

    # ------------------------------------------------------------ autorité locale
    def assurer_ac(self) -> None:
        with _verrou:
            self._assurer_ac()

    def _assurer_ac(self) -> None:
        if self.ca_cle.exists() and self.ca_pem.exists():
            return
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.x509.oid import NameOID

        cle = ec.generate_private_key(ec.SECP256R1())
        nom = x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME, "reelcortex"),
                         x509.NameAttribute(NameOID.COMMON_NAME, f"reelcortex AC locale {self.ident[:6]}")])
        maintenant = dt.datetime.now(dt.timezone.utc)
        permis = [x509.IPAddress(ipaddress.ip_network(r)) for r in RESEAUX_PERMIS]
        permis.append(x509.DNSName("s2b.invalid"))  # aucun vrai nom de domaine
        cert = (x509.CertificateBuilder().subject_name(nom).issuer_name(nom).public_key(cle.public_key())
                .serial_number(x509.random_serial_number())
                .not_valid_before(maintenant - dt.timedelta(days=1))
                .not_valid_after(maintenant + dt.timedelta(days=3650))
                .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
                .add_extension(x509.KeyUsage(digital_signature=False, content_commitment=False, key_encipherment=False,
                                             data_encipherment=False, key_agreement=False, key_cert_sign=True,
                                             crl_sign=True, encipher_only=False, decipher_only=False), critical=True)
                .add_extension(x509.NameConstraints(permitted_subtrees=permis, excluded_subtrees=None), critical=True)
                .add_extension(x509.SubjectKeyIdentifier.from_public_key(cle.public_key()), critical=False)
                .sign(cle, hashes.SHA256()))
        _ecrire_prive(self.ca_cle, cle.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                      serialization.NoEncryption()))
        _ecrire_prive(self.ca_pem, cert.public_bytes(serialization.Encoding.PEM))
        for f in (self.cle, self.pem, self.chaine):  # nouvelle autorité : le certificat du serveur est refait
            f.unlink(missing_ok=True)

    def ac_pem(self) -> bytes:
        self.assurer_ac()
        return self.ca_pem.read_bytes()

    def ac_der(self) -> bytes:
        from cryptography import x509
        from cryptography.hazmat.primitives.serialization import Encoding

        return x509.load_pem_x509_certificate(self.ac_pem()).public_bytes(Encoding.DER)

    def empreinte(self) -> str:
        return empreinte_der(self.ac_der())

    # ------------------------------------------------------------ certificat du serveur
    def _a_refaire(self, adresses: list[str]) -> bool:
        if not (self.cle.exists() and self.pem.exists() and self.chaine.exists()):
            return True
        from cryptography import x509

        try:
            cert = x509.load_pem_x509_certificate(self.pem.read_bytes())
            san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            connues = {str(a) for a in san.get_values_for_type(x509.IPAddress)}
        except Exception:
            return True
        reste = cert.not_valid_after_utc - dt.datetime.now(dt.timezone.utc)
        return reste < dt.timedelta(days=30) or not set(adresses) <= connues

    def assurer_serveur(self, adresses: list[str]) -> tuple[Path, Path]:
        """(chaîne PEM, clé) pour uvicorn. Refait si une nouvelle adresse IP locale apparaît ou si la date approche."""
        with _verrou:
            return self._assurer_serveur(adresses)

    def _assurer_serveur(self, adresses: list[str]) -> tuple[Path, Path]:
        self.assurer_ac()
        adresses = sorted({a for a in adresses if _ip_permise(a)} | {"127.0.0.1"})
        if not self._a_refaire(adresses):
            return self.chaine, self.cle
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

        ca_cle = serialization.load_pem_private_key(self.ca_cle.read_bytes(), password=None)
        ca = x509.load_pem_x509_certificate(self.ca_pem.read_bytes())
        cle = ec.generate_private_key(ec.SECP256R1())
        maintenant = dt.datetime.now(dt.timezone.utc)
        cert = (x509.CertificateBuilder()
                .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "reelcortex")]))
                .issuer_name(ca.subject).public_key(cle.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(maintenant - dt.timedelta(days=1))
                .not_valid_after(maintenant + dt.timedelta(days=DUREE_SERVEUR))
                .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(a)) for a in adresses]),
                               critical=False)
                .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
                .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_cle.public_key()), critical=False)
                .sign(ca_cle, hashes.SHA256()))
        _ecrire_prive(self.cle, cle.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                  serialization.NoEncryption()))
        feuille = cert.public_bytes(serialization.Encoding.PEM)
        _ecrire_prive(self.pem, feuille)
        _ecrire_prive(self.chaine, feuille + self.ca_pem.read_bytes())
        return self.chaine, self.cle


def _ip_permise(a: str) -> bool:
    try:
        ip = ipaddress.ip_address(a)
    except ValueError:
        return False
    return any(ip in ipaddress.ip_network(r) for r in RESEAUX_PERMIS)


def adresses_locales() -> list[str]:
    """Adresses IPv4 privées de cet ordi (réseau local, Tailscale). Aucun paquet n'est envoyé."""
    import os
    import socket

    force = os.environ.get("S2B_LAN_HOTE", "").strip()
    if force and force not in ("0.0.0.0", "::"):  # écoute limitée à une adresse : c'est celle qu'on annonce
        return [force]
    trouvees: set[str] = set()
    route: set[str] = set()  # l'adresse de l'interface qui sort vers Internet : en général le Wi-Fi ou le câble
    for cible in ("192.0.2.1", "10.255.255.255"):  # adresses de documentation : sert seulement à choisir l'interface
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect((cible, 9))
                trouvees.add(s.getsockname()[0])
                if cible == "192.0.2.1":
                    route.add(s.getsockname()[0])
        except OSError:
            pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            trouvees.add(info[4][0])
    except OSError:
        pass
    privees = [a for a in trouvees if _ip_permise(a) and not a.startswith("127.")]
    return sorted(privees, key=lambda a: _rang_adresse(a, route))


def genre_adresse(a: str) -> str:
    """« tailscale » (100.64.0.0/10, joignable de partout par tes appareils Tailscale) ou « local »."""
    try:
        return "tailscale" if ipaddress.ip_address(a) in ipaddress.ip_network("100.64.0.0/10") else "local"
    except ValueError:
        return "local"


def _rang_adresse(a: str, route: set[str]) -> tuple:
    """Ordre de proposition (le QR principal prend la première) : l'adresse du Wi-Fi ou du câble d'abord, puis les
    réseaux de maison (192.168, 10), puis 172.16/12 (souvent les cartes virtuelles de Docker, WSL, Hyper-V),
    Tailscale en dernier. Avant : ordre alphabétique, donc Tailscale (100.x) passait devant le Wi-Fi."""
    tail = genre_adresse(a) == "tailscale"
    ip = ipaddress.ip_address(a)
    if not tail and a in route:
        rang = 0
    elif ip in ipaddress.ip_network("192.168.0.0/16"):
        rang = 1
    elif ip in ipaddress.ip_network("10.0.0.0/8"):
        rang = 2
    elif ip in ipaddress.ip_network("172.16.0.0/12"):
        rang = 3
    elif tail:
        rang = 5
    else:
        rang = 4
    return (rang, tuple(int(x) for x in a.split(".")) if ip.version == 4 else (0,))
