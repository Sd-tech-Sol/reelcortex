"""Mode « Appareils reliés » : un DEUXIÈME serveur, sur le réseau local, avec une surface restreinte.

Désactivé par défaut (Réglages › Appareils). Le serveur habituel (127.0.0.1) ne change pas : ce module lui
ajoute seulement des routes de gestion /api/appareils/* (locales, protégées comme les autres actions) et, si
l'usager l'active, démarre un second écouteur HTTPS (port 8766, certificat de l'autorité locale, voir
`certificats.py`) dans un fil à part.

Sur le réseau local, TOUTE requête exige le jeton d'un appareil jumelé (en-tête `Authorization: Bearer`, ou
témoin HttpOnly Secure SameSite=Strict posé au jumelage dans un navigateur), sauf : la page et l'action de
jumelage, l'identité publique (id, nom, empreinte), le certificat public de l'autorité, le manifeste PWA, le
service worker et les icônes. Surface permise (liste blanche) : l'interface (fichiers statiques), le graphe, une
fiche, une image, la recherche (sans les lobes de l'hôte), l'apparence et les mondes en lecture, les événements
d'évolution, l'ajout d'un LIEN à la file d'apprentissage, le manifeste et les fichiers de fiches (synchronisation
et lobe réseau). Rien qui change un réglage, lance un agent ou une commande, ou ouvre un fichier sur l'hôte.
Hôtes HTTP : seulement une adresse IP (pas de nom de domaine : protège contre le « DNS rebinding »), sauf le nom
public choisi par l'usager pour l'accès par Internet (TASK-048, opt-in), et seulement quand la requête arrive par le
tunnel local (connexion depuis 127.0.0.1 : Tailscale Funnel ou autre). Par Internet : jamais le code à 6 chiffres,
seulement les invitations personnelles, et seulement les accès dont le droit « internet » est ouvert.
Chaque accès a ses droits (catégories, envoi de liens, copie), appliqués ici à chaque lecture.
"""
from __future__ import annotations

import asyncio
import hashlib
import html
import io
import ipaddress
import json
import secrets
import socket
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, quote

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, appareils, evolution, graphe
from .adresse_sure import AdresseSure, situation
from .certificats import Certificats, _ip_permise, adresses_locales, genre_adresse, lisible
from .config import Config, identite_cerveau
from .langue import active, t
from .requetes import RouteSure, SansPanne

WEB = Path(__file__).parent / "web"
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; "
       "frame-ancestors 'none'; form-action 'self'; manifest-src 'self'; worker-src 'self'")
TEMOIN = "s2b_jeton"
PUBLICS = {"/jumeler", "/jumeler.js", "/api/jumeler", "/api/appareil", "/certificat.crt", "/certificat.pem",
           "/manifest.webmanifest", "/sw.js", "/icone-192.png", "/icone-512.png", "/icone.svg"}
# Lectures relayées telles quelles vers le serveur local (lecture seule, sans chemin de l'hôte)
RELAIS_GET = {"/langue.js", "/api/apparence", "/api/mondes", "/api/monde", "/api/evolution", "/api/evolution_categorie"}
EXT_IMAGES = {".webp", ".png", ".jpg", ".jpeg", ".gif"}
MAX_CORPS = 64 * 1024
# en-têtes posés par un relais (tailscaled, cloudflared, nginx…) : la requête vient d'ailleurs que du réseau local
BOUCLE = ("127.0.0.1", "::1")
ENTETES_TUNNEL = ("x-forwarded-for", "x-forwarded-host", "forwarded", "tailscale-funnel-request", "cf-connecting-ip")


def _sha_de(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()


def _noter_refus(illisibles: list | None, rel, err: OSError) -> None:
    """Un fichier ou un dossier qui existe mais ne s'ouvre pas en ce moment (effacé à l'instant : ce n'est pas un refus)."""
    if illisibles is not None and not isinstance(err, (FileNotFoundError, NotADirectoryError)):
        illisibles.append(rel if isinstance(rel, str) else rel.as_posix())


# ------------------------------------------------------------------ appel interne d'une application ASGI
async def appeler(app, methode: str, chemin: str, query: str = "", corps: bytes = b"",
                  entetes: dict | None = None) -> tuple[int, dict, bytes]:
    """Appelle le serveur local DANS le processus (aucune connexion réseau) et rend (statut, en-têtes, corps)."""
    fini = asyncio.Event()
    envoye = False

    async def recevoir():
        nonlocal envoye
        if not envoye:
            envoye = True
            return {"type": "http.request", "body": corps, "more_body": False}
        await fini.wait()
        return {"type": "http.disconnect"}

    sortie = {"statut": 500, "entetes": {}, "corps": bytearray()}

    async def envoyer(msg):
        if msg["type"] == "http.response.start":
            sortie["statut"] = msg["status"]
            sortie["entetes"] = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in msg.get("headers", [])}
        elif msg["type"] == "http.response.body":
            sortie["corps"] += msg.get("body", b"")
            if not msg.get("more_body"):
                fini.set()

    tetes = [(b"host", b"127.0.0.1")] + [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in (entetes or {}).items()]
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": methode, "scheme": "http",
             "path": chemin, "raw_path": chemin.encode("utf-8"), "query_string": query.encode("latin-1"),
             "root_path": "", "headers": tetes, "client": ("127.0.0.1", 0), "server": ("127.0.0.1", 80)}
    await app(scope, recevoir, envoyer)
    fini.set()
    return sortie["statut"], sortie["entetes"], bytes(sortie["corps"])


def _nom_hote(hote: str) -> str:
    h = hote.strip().lower()
    if h.startswith("["):
        return h[1:].split("]", 1)[0]
    if h.count(":") == 1:
        return h.split(":", 1)[0]
    return h


def _hote_permis(hote: str) -> bool:
    h = _nom_hote(hote)
    if h == "localhost":
        return True
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return False


def _page(titre: str, corps: str, script: str | None = None, statut: int = 200) -> HTMLResponse:
    s = f'<script src="{script}"></script>' if script else ""
    return HTMLResponse(
        f'<!DOCTYPE html><html lang="{active()}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="dark light">'
        f'<title>{html.escape(titre)}</title><style>'
        'body{font:16px/1.5 system-ui,sans-serif;background:#05060f;color:#e8e8f4;margin:0;padding:24px;max-width:560px;margin:auto}'
        'h1{font-size:1.4em}code,.empreinte{font-family:ui-monospace,monospace;word-break:break-all}'
        'input,button,a.bouton{font:inherit;font-size:1.1em;padding:12px 16px;border-radius:10px;min-height:48px;box-sizing:border-box}'
        'input{width:100%;background:#11132a;color:inherit;border:1px solid #444a7a;letter-spacing:.2em;text-align:center}'
        'button,a.bouton{background:#9b7bff;color:#0b0b18;border:0;font-weight:600;width:100%;margin-top:12px;display:block;text-align:center;text-decoration:none}'
        '.petit{font-size:.9em;opacity:.8}.ok{color:#5dd39e}.ko{color:#ef5b5b}details{margin-top:18px}'
        f'</style></head><body>{corps}{s}</body></html>', status_code=statut,
        headers={"Cache-Control": "no-store"})


_ICONES: dict[str, bytes] = {}


def _icone_png(taille: int) -> bytes:
    """Logo ReelCortex rendu à la taille demandée (fichiers web/logo-<taille>.png)."""
    if taille not in _ICONES:
        _ICONES[taille] = (WEB / f"logo-{taille}.png").read_bytes()
    return _ICONES[taille]


ICONE_SVG = (WEB / "logo.svg").read_bytes()  # le logo ReelCortex (un cortex vu de face, translucide, TASK-088)


class Reseau:
    """Le second écouteur (réseau local) et ce qu'il partage avec le serveur local."""

    def __init__(self, app_principale, cfg: callable):
        self.app_principale = app_principale
        self.cfg = cfg
        self.jumelage = appareils.Jumelage()
        self.refus = appareils.Limiteur(30, 300)       # jetons refusés par adresse
        self.serveur = None
        self.fil: threading.Thread | None = None
        self.erreur = ""
        self.hote = "0.0.0.0"
        self._v = threading.RLock()
        self._sha: dict[str, tuple[float, int, str]] = {}
        self.decouverte = None  # decouverte.Balise, si activée
        self.tunnel_serveur = None  # point d'entrée Internet (127.0.0.1 seulement), si l'accès par Internet est ouvert
        self.v_relais = threading.RLock()  # activation, changement de cible et fermeture du relais : l'un après l'autre
        self.tunnel_port = 0  # port RÉELLEMENT réservé par l'écouteur Internet en service (0 = aucun)
        self.tunnel_fil: threading.Thread | None = None
        self.adresse = AdresseSure(appareils.dossier())  # nom reconnu par les téléphones (TASK-147), si voulu
        self._fin_entretien = threading.Event()
        self._passages: dict[str, tuple[float, str]] = {}  # secret (empreinte) → (limite, jeton) : en mémoire seulement

    def certificats(self) -> Certificats:
        return Certificats(appareils.dossier(), appareils.lire()["id"])

    # -------------------------------------------------------------- écouteur
    @property
    def en_ligne(self) -> bool:
        return bool(self.serveur and self.fil and self.fil.is_alive() and getattr(self.serveur, "started", False))

    def demarrer(self, hote: str | None = None) -> None:
        import os

        import uvicorn

        with self._v:
            if self.fil and self.fil.is_alive():
                return
            self.erreur = ""
            self.hote = hote or os.environ.get("S2B_LAN_HOTE", "0.0.0.0")
            reglage = appareils.lire()
            port = int(reglage["port"])
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    if os.name != "nt":  # comme uvicorn : un redémarrage n'attend pas la fin des anciennes connexions
                        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # (TIME_WAIT); jamais sous Windows
                    s.bind((self.hote, port))
            except OSError as e:
                self.erreur = t("Port {0} déjà pris ou interdit : {1}", port, e.strerror or e)
                appareils.journaliser("ecoute_erreur", "", self.erreur)
                return
            chaine, cle = self.certificats().assurer_serveur(adresses_locales())
            conf = uvicorn.Config(creer_app_lan(self), host=self.hote, port=port, ssl_certfile=str(chaine),
                                  ssl_keyfile=str(cle), log_level="warning", proxy_headers=False,
                                  server_header=False, lifespan="off", timeout_graceful_shutdown=2)
            conf.load()
            conf.ssl.sni_callback = self.adresse.aiguiller  # le même écouteur, un autre certificat pour ce nom-là
            self.serveur = uvicorn.Server(conf)
            self.fil = threading.Thread(target=self._tourner, name="s2b-reseau-local", daemon=True)
            self.fil.start()
            for _ in range(100):
                if self.serveur.started or not self.fil.is_alive():
                    break
                time.sleep(0.05)
            appareils.journaliser("ecoute", "", f"réseau local ouvert sur le port {port}")
            self._fin_entretien = threading.Event()
            threading.Thread(target=self._entretenir, args=(self._fin_entretien,), name="s2b-adresse", daemon=True).start()
        self._suivre_decouverte()
        self.suivre_tunnel()

    def _tourner(self) -> None:
        try:
            self.serveur.run()
        except BaseException as e:  # noqa: BLE001 - y compris SystemExit d'uvicorn
            self.erreur = t("Le réseau local n'a pas pu démarrer : {0}", e)

    def _entretenir(self, fin: threading.Event) -> None:
        """Deux fois par jour : le certificat de l'adresse reconnue est refait bien avant sa date."""
        attente = 60.0
        while not fin.wait(attente):
            attente = 12 * 3600.0
            try:
                fait = self.adresse.entretenir()
            except Exception:  # noqa: BLE001 - réessayé au prochain tour
                fait = False
            if fait is not None:
                appareils.journaliser("adresse", "", "certificat renouvelé" if fait else "certificat : renouvellement à refaire")

    # -------------------------------------------------------------- passage d'un téléphone vers l'adresse reconnue
    def creer_passage(self, jeton: str) -> str:
        """Secret à usage unique, 5 minutes : le téléphone garde le même accès à l'autre adresse, sans code à taper."""
        secret = secrets.token_urlsafe(24)
        maintenant = time.monotonic()
        with self._v:
            vivants = [(k, v) for k, v in self._passages.items() if v[0] > maintenant][-19:]
            self._passages = dict(vivants) | {hashlib.sha256(secret.encode()).hexdigest(): (maintenant + 300, jeton)}
        return secret

    def prendre_passage(self, secret) -> str | None:
        with self._v:
            limite, jeton = self._passages.pop(hashlib.sha256(str(secret or "")[:200].encode()).hexdigest(), (0.0, ""))
        return jeton if limite > time.monotonic() else None

    def arreter(self) -> None:
        self._fin_entretien.set()
        with self._v:
            self._passages = {}
            if self.serveur:
                self.serveur.should_exit = True
            if self.fil:
                self.fil.join(5)
            self.serveur, self.fil = None, None
            self.jumelage.annuler()
        self.suivre_tunnel()
        if self.decouverte:
            self.decouverte.arreter()
            self.decouverte = None
        appareils.journaliser("ecoute_fermee", "", "réseau local fermé")

    def _suivre_decouverte(self) -> None:
        """Balise de découverte : seulement si le réseau local est ouvert ET la découverte choisie."""
        voulu = self.en_ligne and appareils.lire().get("decouverte")
        if voulu and not self.decouverte:
            try:
                from .decouverte import Balise
            except ImportError:  # pragma: no cover
                return
            self.decouverte = Balise(lambda: appareils.public() | {"empreinte": self.certificats().empreinte()})
            self.decouverte.demarrer()
        elif not voulu and self.decouverte:
            self.decouverte.arreter()
            self.decouverte = None

    def appliquer(self) -> None:
        if appareils.lire().get("actif"):
            self.demarrer()
        else:
            self.arreter()
        self._suivre_decouverte()
        self.suivre_tunnel()

    # -------------------------------------------------------------- point d'entrée du tunnel (Internet)
    @property
    def tunnel_en_ligne(self) -> bool:
        return bool(self.tunnel_serveur and self.tunnel_fil and self.tunnel_fil.is_alive() and getattr(self.tunnel_serveur, "started", False))

    def suivre_tunnel(self) -> None:
        """Ouvert seulement si le réseau local est ouvert ET l'accès par Internet choisi; écoute 127.0.0.1 en HTTP
        (le tunnel chiffre jusqu'au visiteur), sur un port à part : tout ce qui y arrive suit la politique Internet.
        Toute action sur le relais Funnel passe par `v_relais` (une à la fois) et par `reconcilier`."""
        import uvicorn

        with self.v_relais, self._v:
            voulu = self.en_ligne and appareils.distance()["actif"]  # décidé SOUS le verrou (revue 048-5)
            if voulu and not self.tunnel_en_ligne:
                port = appareils.port_tunnel()
                try:
                    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as so:
                        so.bind(("127.0.0.1", port))
                except (OSError, OverflowError) as e:
                    self.erreur = t("Port {0} du tunnel déjà pris : {1}", port, getattr(e, "strerror", None) or e)
                    self.tunnel_port = 0
                    self.reconcilier()  # jamais un relais vers un port qui n'est pas le nôtre
                    return
                conf = uvicorn.Config(creer_app_lan(self, tunnel=True), host="127.0.0.1", port=port, log_level="warning",
                                      proxy_headers=False, server_header=False, lifespan="off", timeout_graceful_shutdown=2)
                self.tunnel_serveur = uvicorn.Server(conf)
                self.tunnel_fil = threading.Thread(target=self.tunnel_serveur.run, name="s2b-tunnel", daemon=True)
                self.tunnel_fil.start()
                for _ in range(100):
                    if self.tunnel_serveur.started or not self.tunnel_fil.is_alive():
                        break
                    time.sleep(0.05)
                self.tunnel_port = port if self.tunnel_en_ligne else 0
                appareils.journaliser("tunnel", "", f"point d'entrée Internet ouvert (127.0.0.1:{port})")
            elif not voulu and self.tunnel_serveur:
                self.tunnel_serveur.should_exit = True
                if self.tunnel_fil:
                    self.tunnel_fil.join(5)
                self.tunnel_serveur, self.tunnel_fil, self.tunnel_port = None, None, 0
                appareils.journaliser("tunnel", "", "point d'entrée Internet fermé")
            self.reconcilier()

    def _porte_ouverte(self, port: int) -> bool:
        """Notre écouteur Internet est en service SUR ce port (pas seulement « un » écouteur)."""
        return appareils.distance()["actif"] and self.tunnel_en_ligne and getattr(self, "tunnel_port", 0) == port

    def reconcilier(self, forcer_retrait: bool = False) -> dict:
        """Met le relais Funnel d'accord avec la porte (revue 048-4). États possibles du relais : présent vers NOTRE
        port, absent (confirmé), autre cible (jamais touchée), inconnu (on ne touche à rien, la trace reste).
        - porte ouverte + relais présent : on le note (même posé à la main);
        - porte fermée (ou autre port) + relais présent vers un port qui fut le nôtre : retiré, trace gardée tant
          que l'absence n'est pas CONFIRMÉE par `funnel status`;
        - relais absent confirmé : trace effacée."""
        from . import acces_distant

        with self.v_relais:
            dist = appareils.distance()
            ports = {p for p in (dist["funnel"], appareils.port_tunnel()) if p}
            if not ports or not acces_distant.executable() and not dist["funnel"]:
                return {"etat": "rien"}
            resultat = {"etat": "inconnu"}
            for port in sorted(ports):
                e = acces_distant.etat(port)
                if e["funnel"] is None:  # état inconnu : on garde la trace et on ne touche à rien
                    if port == dist["funnel"]:
                        appareils.journaliser("tunnel", "", "relais Funnel : état inconnu, retrait à refaire")
                    continue
                if e["funnel"] is False:
                    if port == dist["funnel"]:
                        appareils.regler(distance={"funnel": 0})  # absence confirmée
                    resultat = {"etat": "absent"} if resultat["etat"] != "present" else resultat
                    continue
                # présent vers ce port; jamais gardé si le port sert AUSSI autre chose (tout le port est public)
                if self._porte_ouverte(port) and not forcer_retrait and not e["port_occupe"]:
                    if dist["funnel"] != port:
                        appareils.regler(distance={"funnel": port})
                    resultat = {"etat": "present"}
                    continue
                appareils.regler(distance={"funnel": port})  # trace AVANT la commande : jamais perdue
                r = acces_distant.desactiver()
                ap = acces_distant.etat(port)
                apres = ap["funnel"]
                if r.get("ok") and apres is False:
                    appareils.regler(distance={"funnel": 0})
                    appareils.journaliser("tunnel", "", "relais Funnel retiré" + (" — d'AUTRES services restent publics sur le port 443"
                                                                                   if ap["public_autres"] else ""))
                    resultat = {"etat": "absent"} if resultat["etat"] != "present" else resultat
                else:
                    appareils.journaliser("tunnel", "", "relais Funnel : retrait à refaire")
                    resultat = {"etat": "retrait_a_refaire"}
            return resultat

    def alerter(self, texte: str) -> None:
        appareils.regler(distance={"alerte": texte[:400]})
        appareils.journaliser("tunnel", "", texte[:200])

    def activer_funnel(self) -> dict:
        """Publie le point d'entrée de ReelCortex par Funnel : seulement vers l'écouteur EN SERVICE (son port réel), si
        la racine publique n'est pas déjà prise par autre chose; cible vérifiée ensuite."""
        from . import acces_distant

        with self.v_relais, self._v:  # la porte ne peut pas se fermer pendant l'activation
            port = getattr(self, "tunnel_port", 0)
            if not port or port != appareils.port_tunnel() or not self._porte_ouverte(port):
                return {"ok": False, "refus": "porte"}
            avant = acces_distant.etat(port)
            if avant["funnel"] is None:  # cible inconnue : on ne modifie rien
                return {"ok": False, "refus": "inconnu", "sortie": t("État de Funnel inconnu : réessaie (Tailscale est-il ouvert ?).")}
            if avant["port_occupe"]:  # Funnel rendrait public tout le port 443 : jamais avec d'autres services dessus
                return {"ok": False, "refus": "autre", "sortie": t("Tailscale sert déjà autre chose sur le port 443 de ce PC : Funnel le rendrait public. Retire-le d'abord (ou garde ReelCortex sans Internet).")}
            appareils.regler(distance={"funnel": port})  # trace AVANT la commande : retirée même si la suite échoue
            r = acces_distant.activer(port)
            apres = acces_distant.etat(port)
            verifie = apres["funnel"]
            if r.get("ok") and verifie is True and apres["port_occupe"]:
                # un autre service est apparu sur le port entre la vérification et l'écriture (revue 048-7) :
                # on retire aussitôt notre racine et on prévient (ce qu'il reste de public n'est pas à nous)
                rec = self.reconcilier(forcer_retrait=True)
                fin = acces_distant.etat(port)
                retire = fin["funnel"] is False  # retrait VÉRIFIÉ seulement (revue 048-8)
                reste = bool(fin["public_autres"])
                if reste or not retire:
                    self.alerter(t("Course sur le port 443 de Tailscale : ") + (
                        t("le relais de ReelCortex est retiré, mais un autre service y reste PUBLIC jusqu’à ce que tu le rendes privé dans Tailscale.") if retire and reste
                        else t("le retrait du relais de ReelCortex n’est pas confirmé : il peut encore être public.")))
                appareils.journaliser("tunnel", "", "activation annulée : autre service apparu sur le port 443"
                                      + ("" if retire else " — retrait NON confirmé") + (" — un autre service reste PUBLIC" if reste else ""))
                msg = (t("Un autre service est apparu sur le port 443 pendant l’ouverture : ReelCortex a retiré son relais (vérifié).") if retire
                       else t("Un autre service est apparu sur le port 443 pendant l’ouverture, et le retrait du relais de ReelCortex n’est PAS confirmé : clique « Mettre le relais en ordre » ou ferme-le dans Tailscale."))
                if reste:
                    msg += " " + t("Un autre service reste public sur ce port : rends-le privé dans Tailscale.")
                return {**r, "ok": False, "refus": "autre", "retire": retire, "public_autres": reste, "relais": rec, "sortie": msg}
            if not (r.get("ok") and verifie is True):
                r = {**r, "ok": False, "sortie": (r.get("sortie") or "") + "\nFunnel ne vise pas (ou pas encore) le point d'entrée attendu."}
                self.reconcilier()
            return r

    def desactiver_funnel(self) -> dict:
        """Retrait demandé par l'hôte : seulement si le relais vise notre port (confirmé), puis vérifié."""
        from . import acces_distant

        with self.v_relais:
            port = appareils.distance()["funnel"] or appareils.port_tunnel()
            e = acces_distant.etat(port)
            if e["funnel"] is None:
                return {"ok": False, "verifie": False, "sortie": t("État de Funnel inconnu : réessaie (Tailscale est-il ouvert ?).")}
            if e["funnel"] is False:
                appareils.regler(distance={"funnel": 0})
                return {"ok": True, "verifie": True}
            appareils.regler(distance={"funnel": port})
            r = acces_distant.desactiver()
            apres = acces_distant.etat(port)
            if r.get("ok") and apres["funnel"] is False:
                appareils.regler(distance={"funnel": 0})
                reste = bool(apres["public_autres"])
                appareils.journaliser("tunnel", "", "relais Funnel retiré" + (" — d'AUTRES services restent publics sur le port 443" if reste else ""))
                return {**r, "ok": True, "verifie": True, "public_autres": reste}
            return {**r, "ok": False, "verifie": False}

    def fermer_tout(self) -> None:
        """Fin du programme : porte Internet fermée et relais retiré (Funnel --bg survit sinon aux redémarrages)."""
        try:
            with self.v_relais:
                if self.tunnel_serveur:
                    self.tunnel_serveur.should_exit = True
                self.tunnel_serveur, self.tunnel_fil, self.tunnel_port = None, None, 0
                self.reconcilier()
        except Exception:  # noqa: BLE001 - à la fermeture, ne jamais bloquer
            pass

    # -------------------------------------------------------------- manifeste des fiches (synchronisation, lobe réseau)
    def _empreinte(self, f: Path) -> str:
        st = f.stat()
        cle = str(f)
        connu = self._sha.get(cle)
        # une fiche est petite : relue à chaque fois, un changement de même taille et de même date se voit aussi (TASK-151)
        if connu and connu[0] == st.st_mtime and connu[1] == st.st_size and f.suffix.lower() != ".md":
            return connu[2]
        h = _sha_de(f)
        self._sha[cle] = (st.st_mtime, st.st_size, h)
        return h

    def fichiers_partages(self, cfg: Config, illisibles: list | None = None) -> dict[str, Path]:
        """Fiches du cerveau et leurs images (img/<fiche>/), rien d'autre (jamais .s2b, ni boîte de dépôt)."""
        from .recherche import fiches_du_cerveau

        sortie: dict[str, Path] = {}
        racine = cfg.cerveau.resolve()
        for f in fiches_du_cerveau(cfg.cerveau, illisibles):
            f = f.resolve()
            try:
                rel = f.relative_to(racine)
            except ValueError:
                continue
            if any(p.startswith(".") for p in rel.parts) or f.is_symlink():
                continue
            sortie[rel.as_posix()] = f
            imgs = f.parent / "img" / f.stem
            if imgs.is_dir():
                try:
                    contenu = sorted(imgs.iterdir())
                except OSError as err:
                    _noter_refus(illisibles, imgs.relative_to(racine), err)
                    continue
                for i in contenu:
                    if i.suffix.lower() not in EXT_IMAGES or not i.is_file() or i.is_symlink():
                        continue
                    try:  # le chemin RÉSOLU doit rester dans le cerveau, hors de tout dossier caché (.s2b…)
                        ri = i.resolve().relative_to(racine)
                    except ValueError:
                        continue
                    if not any(q.startswith(".") for q in ri.parts):
                        sortie[ri.as_posix()] = i.resolve()
        return sortie

    def manifeste(self, cfg: Config, permise=lambda rel: True, illisibles: list | None = None) -> list[dict]:
        sortie = []
        for rel, f in sorted(self.fichiers_partages(cfg, illisibles).items()):
            if not permise(rel):
                continue
            try:
                st = f.stat()
                sortie.append({"chemin": rel, "sha256": self._empreinte(f), "mtime": st.st_mtime, "taille": st.st_size})
            except OSError as err:
                _noter_refus(illisibles, rel, err)
        return sortie

    def manifeste_leger(self, cfg: Config, permise=lambda rel: True, illisibles: list | None = None) -> list[dict]:
        """Pour la copie d'un téléphone (TASK-142) : la taille et la date de chaque fichier, et l'empreinte des fiches, qui sont
        petites. Jamais le contenu des images : 4000 empreintes prenaient plus de temps que le téléphone n'en accordait, et la
        copie ne se faisait pas."""
        import os

        from .recherche import fiches_du_cerveau

        sortie, racine = [], cfg.cerveau
        vraie = os.path.realpath(racine)
        for f in fiches_du_cerveau(racine, illisibles):
            rel = f.relative_to(racine).as_posix()
            if any(p.startswith(".") for p in rel.split("/")) or not permise(rel):
                continue
            try:
                st, sha = f.stat(), _sha_de(f)[:16]
            except OSError as err:
                _noter_refus(illisibles, rel, err)
                continue
            sortie.append({"chemin": rel, "version": f"{st.st_mtime_ns:x}-{st.st_size:x}", "empreinte": sha, "taille": st.st_size})
            dossier = f.parent / "img" / f.stem
            try:
                with os.scandir(dossier) as entrees:
                    images = sorted((e for e in entrees if os.path.splitext(e.name)[1].lower() in EXT_IMAGES and e.is_file(follow_symlinks=False)),
                                    key=lambda e: e.name)
                if not images or os.path.commonpath([vraie, os.path.realpath(dossier)]) != vraie:
                    continue  # un dossier d'images qui mène hors du cerveau n'est pas annoncé (il ne serait pas servi non plus)
            except ValueError:
                continue
            except OSError as err:
                _noter_refus(illisibles, dossier.relative_to(racine).as_posix(), err)
                continue
            base, premiere = dossier.relative_to(racine).as_posix(), True
            for e in images:
                try:
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                apercu = premiere and e.name.lower().endswith(graphe.EXT_APERCU)
                premiere = premiere and not apercu
                sortie.append({"chemin": f"{base}/{e.name}", "version": f"{st.st_mtime_ns:x}-{st.st_size:x}", "taille": st.st_size,
                               **({"apercu": True} if apercu else {})})
        return sortie


class Allege:
    """Le téléphone reçoit moins d'octets (TASK-116) : l'interface et le graphe voyagent compressés, et un fichier
    d'interface versionné (`?v=`) ne se redemande plus jamais : il change de version quand il change de contenu.
    Le reste (images, événements en continu, jumelage) passe tel quel."""

    def __init__(self, app):
        from starlette.middleware.gzip import GZipMiddleware

        self.app = app
        self.compresse = GZipMiddleware(app, minimum_size=1500, compresslevel=5)

    async def __call__(self, scope, receive, send):
        chemin = scope.get("path", "") if scope["type"] == "http" else ""
        if not (chemin in ("/", "/langue.js", "/api/graphe", "/api/lan/manifeste") or chemin.startswith("/web/")):
            return await self.app(scope, receive, send)
        garder = chemin.startswith("/web/") and scope.get("query_string", b"").startswith(b"v=")

        async def envoyer(msg):
            if garder and msg["type"] == "http.response.start" and msg["status"] == 200:
                msg = {**msg, "headers": [(k, v) for k, v in msg["headers"] if k.lower() != b"cache-control"]
                       + [(b"cache-control", b"private, max-age=31536000, immutable")]}
            await send(msg)

        await self.compresse(scope, receive, envoyer)


# ------------------------------------------------------------------ l'application du réseau local
def creer_app_lan(reseau: Reseau, tunnel: bool = False) -> FastAPI:
    """`tunnel` : point d'entrée réservé au tunnel local (Tailscale Funnel…) : tout y est traité comme Internet."""
    from .serveur import application_fastapi
    lan = application_fastapi(docs_url=None, redoc_url=None, openapi_url=None)

    def jeton_de(request: Request) -> tuple[str | None, str]:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            return auth[7:].strip(), "bearer"
        return request.cookies.get(TEMOIN), "temoin"

    def origine_ok(request: Request) -> bool:
        origine = request.headers.get("origin")
        permises = {f"https://{request.headers.get('host', '')}"}
        if getattr(request.state, "internet", False):
            permises.add(f"https://{appareils.distance()['hote']}")
        return origine is None or origine in permises

    @lan.middleware("http")
    async def garde(request: Request, call_next):
        hote = request.headers.get("host", "")
        pair = request.client.host if request.client else "?"
        dist = appareils.distance()
        par_nom = bool(dist["hote"]) and _nom_hote(hote) == dist["hote"]
        relayee = any(request.headers.get(k) for k in ENTETES_TUNNEL)
        # Point d'entrée du tunnel (écoute 127.0.0.1 seulement, port à part) : TOUT y est traité comme Internet.
        # L'écouteur du réseau local, lui, refuse le nom public et toute requête relayée (DEC-033, revue 048).
        internet = tunnel
        # Le nom Tailscale avec un vrai certificat (TASK-147) est une adresse de plus de CET écouteur, pour les appareils du
        # réseau Tailscale. Jamais pour ce qui arriverait de l'ordi lui-même : ce serait une redirection, donc Internet.
        nom_sur = "" if tunnel else reseau.adresse.hote()
        sure = bool(nom_sur) and _nom_hote(hote) == nom_sur and not (pair in BOUCLE and reseau.hote not in BOUCLE)
        if not tunnel and (relayee or (par_nom and not sure)):
            return JSONResponse({"detail": t("Par Internet, passe par l’adresse publique (tunnel), pas par le réseau local.")}, status_code=403)
        if not internet and not sure and not _hote_permis(hote):
            return JSONResponse({"detail": "Hôte refusé"}, status_code=400)
        if internet:
            if not dist["actif"]:
                return JSONResponse({"detail": t("Accès par Internet fermé (Réglages › Appareils).")}, status_code=403)
            if pair not in ("127.0.0.1", "::1") or not par_nom:  # seulement le nom public choisi, par le tunnel local
                return JSONResponse({"detail": "Hôte refusé"}, status_code=403)
            ip = _ip_relayee(request.headers.get("x-forwarded-for", ""))
        else:
            ip = pair
            if not _ip_permise(ip):  # jamais Internet en direct, même si l'ordi a une adresse publique
                return JSONResponse({"detail": "Adresse refusée"}, status_code=403)
        request.state.internet = internet
        request.state.ip = ip
        request.state.sure = sure
        chemin = request.url.path
        if chemin not in PUBLICS:
            if not reseau.refus.permis(ip):
                return JSONResponse({"detail": "Trop de refus : réessaie dans quelques minutes."}, status_code=429)
            jeton, source = jeton_de(request)
            app_ = appareils.verifier_jeton(jeton)
            if not app_:
                reseau.refus.noter(ip)
                appareils.journaliser("acces_refuse", ip, chemin[:80])
                if chemin in ("/", "/partager") and request.method == "GET":
                    rep = _page_non_jumele(reseau)
                else:
                    rep = JSONResponse({"detail": "Appareil non jumelé"}, status_code=401)
                return _entetes(rep)
            request.state.appareil = app_
            request.state.droits = appareils.droits_de(app_)
            if autre_cerveau(app_):  # 409 et non 401/403 : le téléphone garde sa copie du cerveau qui lui est permis
                texte = t("L’ordinateur est passé à un autre cerveau. Ton accès au premier est en pause.")
                if chemin in ("/", "/partager") and request.method == "GET":
                    return _entetes(_page(t("Accès en pause"), f"<p>{html.escape(texte)}</p>", statut=409))
                return _entetes(JSONResponse({"detail": texte, "code": "autre_cerveau"}, status_code=409))
            if internet and not request.state.droits["internet"]:
                appareils.journaliser("acces_refuse", ip, f"{app_['nom']} : accès par Internet fermé")
                return _entetes(JSONResponse({"detail": t("Accès par Internet fermé pour cet appareil.")}, status_code=403))
            if request.method not in ("GET", "HEAD") and source == "temoin":
                if request.headers.get("x-s2b") != "1" or not origine_ok(request):
                    return _entetes(JSONResponse({"detail": "Action refusée (origine)"}, status_code=403))
        elif request.method not in ("GET", "HEAD"):
            if request.headers.get("x-s2b") != "1" or not origine_ok(request):
                return _entetes(JSONResponse({"detail": "Action refusée (origine)"}, status_code=403))
        return _entetes(await call_next(request))

    def _entetes(rep):
        rep.headers.setdefault("Content-Security-Policy", CSP)
        rep.headers["X-Content-Type-Options"] = "nosniff"
        rep.headers["Referrer-Policy"] = "no-referrer"
        rep.headers["X-Frame-Options"] = "DENY"
        return rep

    def lien_sur() -> str:
        nom = "" if tunnel else reseau.adresse.hote()
        return f"https://{nom}:{appareils.lire()['port']}" if nom else ""

    def C() -> Config:
        c = reseau.cfg()
        if c is None:
            raise HTTPException(409, "Aucun cerveau sur cet appareil pour l'instant.")
        return c

    def ici() -> str:
        c = reseau.cfg()
        return identite_cerveau(c.cerveau) if c is not None else ""

    def autre_cerveau(app_: dict) -> bool:
        """L'accès a été donné pour un autre cerveau que celui ouvert maintenant sur l'ordinateur (TASK-134)."""
        c = reseau.cfg()
        if c is None:
            return False
        ici = identite_cerveau(c.cerveau)
        if not app_.get("cerveau"):
            appareils.lier_au_cerveau(ici)
            return False
        return app_["cerveau"] != ici

    def droits(request: Request) -> dict:
        return getattr(request.state, "droits", None) or appareils.droits_de(None)

    def permise(request: Request, chemin_rel: str) -> bool:
        return appareils.categorie_permise(droits(request), chemin_rel.replace("\\", "/").split("/", 1)[0])

    # -------------------------------------------------------------- public : identité, certificat, jumelage, PWA
    @lan.get("/api/appareil")
    def ident():
        return appareils.public() | {"s2b": 1, "version": __version__, "empreinte": reseau.certificats().empreinte()}

    @lan.get("/certificat.pem")
    def cert_pem():
        return Response(reseau.certificats().ac_pem(), media_type="application/x-pem-file")

    @lan.get("/certificat.crt")
    def cert_crt():
        return Response(reseau.certificats().ac_der(), media_type="application/x-x509-ca-cert",
                        headers={"Content-Disposition": 'attachment; filename="reelcortex.crt"'})

    @lan.get("/jumeler")
    def page_jumeler(request: Request, invitation: str = Query("", max_length=200)):
        moi = appareils.lire()
        if invitation:  # lien personnel : un nom, un bouton, rien à installer
            corps = (
                f"<h1>{html.escape(t('{0} t’invite à visiter son cerveau', moi['nom']))}</h1>"
                f"<p>{html.escape(t('Rien à installer : choisis ton nom et entre. Ce lien ne sert qu’une fois.'))}</p>"
                '<form id="f"><input id="code" type="hidden">'
                f'<input id="nom" maxlength="40" aria-label="{html.escape(t("Ton nom"))}" '
                f'placeholder="{html.escape(t("Ton nom (ex. Julie)"))}" style="letter-spacing:0">'
                f'<button type="submit">{html.escape(t("Entrer"))}</button></form>'
                '<p id="msg" role="status"></p>'
                f'<div id="textes" hidden data-ok="{html.escape(t("Bienvenue ! Ouverture du cerveau…"))}" '
                f'data-ko="{html.escape(t("Refusé : {0}"))}"></div>')
            return _page(t("Invitation — ReelCortex"), corps, "/jumeler.js")
        emp = reseau.certificats().empreinte()
        corps = (
            f"<h1>{html.escape(t('Jumeler avec {0}', moi['nom']))}</h1>"
            f"<p>{html.escape(t('Tape le code à 6 chiffres affiché sur l’ordinateur (Réglages › Appareils). Avec le QR, il est déjà rempli.'))}</p>"
            '<form id="f"><input id="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" pattern="[0-9]{6}" '
            f'aria-label="{html.escape(t("Code de jumelage"))}" required>'
            f'<input id="nom" maxlength="40" aria-label="{html.escape(t("Nom de cet appareil"))}" '
            f'placeholder="{html.escape(t("Nom de cet appareil (ex. Mon téléphone)"))}" style="letter-spacing:0;margin-top:10px">'
            f'<button type="submit">{html.escape(t("Jumeler"))}</button></form>'
            '<p id="msg" role="status"></p>'
            f"<details><summary>{html.escape(t('Vérifier ou installer le certificat (pour l’application et le partage)'))}</summary>"
            f"<p class='petit'>{html.escape(t('Empreinte attendue (doit être identique à celle de l’ordinateur) :'))}</p>"
            f"<p class='empreinte'>{html.escape(lisible(emp, 16))}</p>"
            f"<p class='petit'>{html.escape(t('Pour installer le cerveau comme une application et y partager des vidéos, installe ce certificat comme autorité de confiance. Il ne vaut que pour les adresses de ton réseau local.'))}</p>"
            f'<a class="bouton" href="/certificat.crt">{html.escape(t("Télécharger le certificat"))}</a></details>'
            f'<div id="textes" hidden data-ok="{html.escape(t("Jumelé ! Ouverture du cerveau…"))}" '
            f'data-ko="{html.escape(t("Refusé : {0}"))}"></div>')
        return _page(t("Jumeler — ReelCortex"), corps, "/jumeler.js")

    @lan.get("/jumeler.js")
    def js_jumeler():
        return Response((WEB / "appareils_jumeler.js").read_bytes(), media_type="text/javascript; charset=utf-8")

    @lan.post("/api/jumeler")
    async def api_jumeler(request: Request):
        ip = request.client.host if request.client else "?"
        brut = b""
        async for morceau in request.stream():  # plafond appliqué pendant la lecture
            brut += morceau
            if len(brut) > 4096:
                raise HTTPException(413, "Trop gros")
        try:
            corps = json.loads(brut or b"{}")
        except json.JSONDecodeError:
            raise HTTPException(400, "JSON attendu")
        if not isinstance(corps, dict):
            raise HTTPException(400, "JSON attendu")
        ip = getattr(request.state, "ip", ip)
        if corps.get("invitation"):
            return _accepter_invitation(request, corps, ip)
        if corps.get("passage"):
            return _accepter_passage(request, corps, ip)
        if getattr(request.state, "internet", False):  # par Internet : jamais le code à 6 chiffres
            appareils.journaliser("jumelage_refuse", ip, "code à 6 chiffres refusé par Internet")
            raise HTTPException(403, t("Par Internet, seule une invitation personnelle permet d'entrer."))
        ok, raison = reseau.jumelage.essayer(corps.get("code"), ip)
        if not ok:
            messages = {"trop_d_essais": t("Trop d'essais : attends 5 minutes."),
                        "aucun_code": t("Aucun code en cours : affiche un nouveau code sur l'ordinateur."),
                        "verrouille": t("Code verrouillé après 5 essais : affiche un nouveau code sur l'ordinateur."),
                        "mauvais_code": t("Mauvais code.")}
            raise HTTPException(429 if raison == "trop_d_essais" else 403, messages.get(raison, raison))
        appareil = bool(corps.get("appareil"))
        try:
            nom = appareils.nom_valide(corps.get("nom") or (t("Autre ReelCortex") if appareil else t("Téléphone")))
        except ValueError:
            nom = t("Téléphone")
        jeton, entree = appareils.creer_jeton(nom, "appareil" if appareil else "navigateur", cerveau=ici())
        appareils.journaliser("jumele", ip, f"{entree['nom']} ({entree['genre']})")
        sortie = {"appareil": appareils.public(), "empreinte": reseau.certificats().empreinte(), "id_acces": entree["id"]}
        if appareil:
            sortie["jeton"] = jeton  # un autre reelcortex le garde dans SES réglages personnels
        rep = JSONResponse(sortie)
        rep.set_cookie(TEMOIN, jeton, max_age=400 * 86400, httponly=True, secure=True, samesite="strict", path="/")
        return rep

    def _accepter_passage(request: Request, corps: dict, ip: str) -> JSONResponse:
        """Un téléphone DÉJÀ jumelé arrive à l'adresse reconnue : même accès, mêmes droits, aucun nouvel appareil."""
        if not reseau.jumelage.par_adresse.permis(ip):
            raise HTTPException(429, t("Trop d'essais : attends 5 minutes."))
        reseau.jumelage.par_adresse.noter(ip)
        jeton = reseau.prendre_passage(corps.get("passage")) if request.state.sure else None
        app_ = appareils.verifier_jeton(jeton)
        if not app_:
            appareils.journaliser("passage_refuse", ip, "lien inconnu, déjà utilisé ou expiré")
            raise HTTPException(403, t("Ce lien a déjà servi ou a expiré. Retourne à l’ancienne adresse et touche de nouveau le bouton."))
        appareils.journaliser("passage", ip, f"{app_['nom']} : nouvelle adresse")
        rep = JSONResponse({"appareil": appareils.public(), "id_acces": app_["id"]})
        rep.set_cookie(TEMOIN, jeton, max_age=400 * 86400, httponly=True, secure=True, samesite="strict", path="/")
        return rep

    @lan.post("/api/passage")
    def api_passage(request: Request):
        """Le lien, à usage unique, qui mène CE téléphone à l'adresse que les téléphones reconnaissent (TASK-147)."""
        jeton, source = jeton_de(request)
        if source != "temoin" or request.state.sure or not lien_sur():
            raise HTTPException(409, t("Aucune nouvelle adresse à ouvrir."))
        return {"adresse": lien_sur(), "lien": f"{lien_sur()}/jumeler#passage={reseau.creer_passage(jeton)}"}

    def _accepter_invitation(request: Request, corps: dict, ip: str) -> JSONResponse:
        if not reseau.jumelage.par_adresse.permis(ip):
            appareils.journaliser("jumelage_limite", ip, "trop d'essais d'invitation")
            raise HTTPException(429, t("Trop d'essais : attends 5 minutes."))
        reseau.jumelage.par_adresse.noter(ip)
        if getattr(request.state, "internet", False) and not appareils.invitation_internet(corps.get("invitation")):
            appareils.journaliser("invitation_refusee", ip, "invitation sans accès par Internet, essayée par Internet")
            raise HTTPException(403, t("Cette invitation ne vaut que sur le réseau de l’hôte."))
        if ici():
            appareils.lier_au_cerveau(ici())
        inv = appareils.utiliser_invitation(corps.get("invitation"), ici())
        if not inv:
            appareils.journaliser("invitation_refusee", ip, "invitation inconnue, déjà utilisée ou expirée")
            raise HTTPException(403, t("Invitation inconnue, déjà utilisée ou expirée : demande un nouveau lien."))
        try:
            nom = appareils.nom_valide(corps.get("nom") or inv["nom"])
        except ValueError:
            nom = inv["nom"]
        if nom != inv["nom"]:
            nom = appareils.nom_valide(f"{inv['nom']} ({nom})"[:40])
        jeton, entree = appareils.creer_jeton(nom, "invite", inv["droits"], cerveau=inv.get("cerveau", ""))
        appareils.journaliser("invitation_acceptee", ip, f"{entree['nom']}")
        rep = JSONResponse({"appareil": appareils.public(), "id_acces": entree["id"],
                            "accueil": inv.get("accueil", "cerveau")})
        rep.set_cookie(TEMOIN, jeton, max_age=400 * 86400, httponly=True, secure=True, samesite="strict", path="/")
        return rep

    @lan.get("/manifest.webmanifest")
    def manifeste_pwa():
        moi = appareils.lire()
        m = {"name": f"reelcortex — {moi['nom']}", "short_name": t("Cerveau"), "start_url": "/", "scope": "/",
             "display": "standalone", "background_color": "#05060f", "theme_color": "#05060f",
             "icons": [{"src": "/icone-192.png", "sizes": "192x192", "type": "image/png"},
                       {"src": "/icone-512.png", "sizes": "512x512", "type": "image/png"},
                       {"src": "/icone.svg", "sizes": "any", "type": "image/svg+xml"}],
             "share_target": {"action": "/partager", "method": "GET",
                              "params": {"title": "titre", "text": "texte", "url": "url"}}}
        return Response(json.dumps(m, ensure_ascii=False), media_type="application/manifest+json")

    @lan.get("/sw.js")
    def service_worker():
        return Response((WEB / "sw.js").read_bytes(), media_type="text/javascript; charset=utf-8",
                        headers={"Cache-Control": "no-cache"})

    @lan.get("/icone-192.png")
    def icone192():
        return Response(_icone_png(192), media_type="image/png")

    @lan.get("/icone-512.png")
    def icone512():
        return Response(_icone_png(512), media_type="image/png")

    @lan.get("/icone.svg")
    def icone_svg():
        return Response(ICONE_SVG, media_type="image/svg+xml")

    # -------------------------------------------------------------- jumelé : l'interface et la lecture
    @lan.get("/")
    async def accueil(request: Request):
        statut, _, corps = await appeler(reseau.app_principale, "GET", "/")
        if statut != 200:
            raise HTTPException(statut, "Interface indisponible")
        page = corps.decode("utf-8")
        page = page.replace("<html ", '<html data-distant="1" ', 1)
        page = page.replace("</head>", '<link rel="manifest" href="/manifest.webmanifest">'
                                       '<meta name="theme-color" content="#05060f"></head>', 1)
        ailleurs = "" if request.state.sure else lien_sur()  # cette page peut vérifier que l'adresse reconnue répond
        return HTMLResponse(page, headers={"Cache-Control": "no-cache",
                                           "Content-Security-Policy": CSP.replace("connect-src 'self'", f"connect-src 'self' {ailleurs}".rstrip())})

    async def relais(request: Request):
        chemin = request.url.path
        d = droits(request)
        restreint = d["categories"] != "toutes"
        if restreint and chemin in ("/api/monde", "/api/evolution_categorie"):
            if not appareils.categorie_permise(d, request.query_params.get("categorie", "")):
                raise HTTPException(404, t("Catégorie inconnue"))
        statut, entetes, corps = await appeler(reseau.app_principale, "GET", chemin, request.url.query or "")
        if restreint and statut == 200 and chemin in ("/api/mondes", "/api/evolution"):
            try:
                donnees = json.loads(corps)
                if chemin == "/api/mondes":
                    donnees["categories"] = [c for c in donnees.get("categories", [])
                                             if appareils.categorie_permise(d, c.get("categorie", ""))]
                else:
                    # niveau et jalons comptent tout le cerveau : un invité limité n'en saurait que ce qui lui est caché
                    donnees = {"evenements": [e for e in donnees.get("evenements", []) if _evenement_permis(d, e)]}
                corps = json.dumps(donnees, ensure_ascii=False).encode("utf-8")
            except (json.JSONDecodeError, AttributeError, TypeError):
                raise HTTPException(502, "Réponse illisible")
        return Response(corps, status_code=statut, media_type=entetes.get("content-type"),
                        headers={"Cache-Control": entetes.get("cache-control", "no-store")})

    for chemin in sorted(RELAIS_GET):
        lan.add_api_route(chemin, relais, methods=["GET"])

    @lan.get("/api/info")
    def info(request: Request):
        c = reseau.cfg()
        moi = appareils.lire()
        d = droits(request)
        entier = d["envoyer"] or d["copie"]  # un invité qui ne fait que regarder n'a pas besoin des adresses de l'hôte
        return {"version": __version__, "pret": c is not None,
                "cerveau": (c.cerveau.name if d["categories"] == "toutes" else t("Cerveau partagé")) if c else None, "chemin": None,
                "windows": False, "distant": True, "appareil": moi["nom"],
                "droits": {"envoyer": d["envoyer"], "copie": d["copie"], "toutes": d["categories"] == "toutes"},
                # TASK-090 : un appareil jumelé (déjà authentifié) apprend les adresses de la mère, Wi-Fi ET Tailscale,
                # pour la rejoindre aussi hors de la maison
                **({"adresses": adresses_locales(), "port": moi["port"]} if entier else {}),
                # TASK-147 : l'adresse que ce téléphone reconnaîtrait, s'il n'y est pas déjà
                **({"adresse_sure": lien_sur()} if d["copie"] and not request.state.sure and lien_sur() else {})}

    @lan.get("/api/graphe")
    def api_graphe(request: Request):
        cfg = Config.charger(C().cerveau)
        g = graphe.construire(cfg)
        g["lobes"] = []  # les autres cerveaux de l'hôte ne sont pas partagés
        d = droits(request)
        if d["categories"] != "toutes":  # seulement ce que l'hôte a choisi de montrer à cette personne
            g["neurones"] = [n for n in g["neurones"] if appareils.categorie_permise(d, n["categorie"])]
            g["regions"] = [r for r in g["regions"] if appareils.categorie_permise(d, r["nom"])]
            ids = {n["id"] for n in g["neurones"]}
            g["synapses"] = [x for x in g["synapses"] if x["source"] in ids and x["target"] in ids]
            degre: dict[str, int] = {}
            for x in g["synapses"]:
                degre[x["source"]] = degre.get(x["source"], 0) + 1
                degre[x["target"]] = degre.get(x["target"], 0) + 1
            for n in g["neurones"]:
                n["degre"] = degre.get(n["id"], 0)
            g["stade"] = graphe.stade(len(g["neurones"]), graphe.seuils_stades(cfg))
        g["droits_v"] = appareils.empreinte_droits(d)
        return g

    @lan.get("/api/fiche")
    def api_fiche(request: Request, chemin: str = Query(..., max_length=500)):
        from .fiches import lire_entete

        f = graphe.fiche_valide(C().cerveau, chemin)
        if not f or not permise(request, f.relative_to(C().cerveau.resolve()).as_posix()):
            raise HTTPException(404, "Fiche introuvable")
        entete, corps = lire_entete(f)
        return {"chemin": chemin, "entete": entete, "markdown": corps}

    @lan.get("/api/image")
    def api_image(request: Request, chemin: str = Query(..., max_length=500)):
        from fastapi.responses import FileResponse

        from .serveur import _dans_le_cerveau

        f = _dans_le_cerveau(C().cerveau, chemin)
        if f and not permise(request, f.relative_to(C().cerveau.resolve()).as_posix()):
            f = None
        if not f or f.suffix.lower() not in EXT_IMAGES or not f.is_file():
            raise HTTPException(404, "Image introuvable")
        return FileResponse(f, headers={"Cache-Control": "max-age=86400"})

    @lan.get("/api/chercher")
    def api_chercher(request: Request, q: str = Query(..., max_length=200), n: int = Query(30, ge=1, le=100),
                     categorie: str = Query("", max_length=200)):
        from . import sens
        from .recherche import est_fiche

        c = C()
        # chemins EXACTS des fiches réelles (sans alias ni lien) : une vieille entrée d'index ne passe jamais (revue 048-3)
        return {"resultats": sens.chercher(c, q, n=n, categorie=categorie or None, permis=lambda x: permise(request, x)
                                           and est_fiche(c.cerveau, x)), "lobes": []}

    @lan.get("/api/file")
    def api_file(request: Request):
        """Seulement les nombres (pastille du téléphone) : jamais la liste des liens ni des fichiers de l'hôte."""
        from .etat import Etat

        c = C()
        if droits(request)["categories"] != "toutes":  # invité limité : rien sur l'activité de tout le cerveau
            return {"compte": {}, "ouvrier": {"actif": False}, "elements": [], "par_moteur": {}}
        actif = bool(getattr(reseau.app_principale.state, "ouvrier", None) and reseau.app_principale.state.ouvrier.actif())
        return {"compte": Etat(c.interne / "etat.sqlite").compte(), "ouvrier": {"actif": actif}, "elements": [], "par_moteur": {}}

    @lan.get("/api/mutations")
    def api_mutations():
        return {"mutations": [], "en_attente": 0}  # les mutations se décident sur l'ordi, pas à distance

    @lan.get("/api/evenements")
    async def api_evenements(request: Request, depuis: int = Query(-1), droits_v: str = Query("", max_length=32)):
        async def flux():
            cerveau = reseau.cfg()
            dernier = depuis if (depuis >= 0 or cerveau is None) else len(evolution.lire(cerveau))
            attente = 0
            d = droits(request)
            jeton, _ = jeton_de(request)
            internet = getattr(request.state, "internet", False)
            verifie = 0
            if droits_v and droits_v != appareils.empreinte_droits(d):  # le graphe affiché date d'avant un changement de droits
                yield "event: droits\ndata: {}\n\n"
            while not await request.is_disconnected():
                verifie += 1
                if verifie >= 3:  # toutes les 3 s : accès retiré, droits changés ou Internet fermé → on coupe ou on suit
                    verifie = 0
                    app_ = appareils.verifier_jeton(jeton)
                    if not app_ or autre_cerveau(app_) or (internet and (not appareils.distance()["actif"] or not appareils.droits_de(app_)["internet"])):
                        break
                    nouveaux = appareils.droits_de(app_)
                    if nouveaux != d:  # revue 048-9 : la page de l'invité se met à jour tout de suite, sans attendre un rechargement
                        d = nouveaux
                        yield "event: droits\ndata: {}\n\n"
                c = reseau.cfg()
                if c is not None:
                    for e in evolution.lire(c, depuis=dernier):
                        dernier = max(dernier, int(e.get("n", 0)))
                        if not _evenement_permis(d, e):
                            continue
                        yield f"id: {dernier}\nevent: evolution\ndata: {json.dumps(e, ensure_ascii=False)}\n\n"
                attente += 1
                if attente >= 15:
                    attente = 0
                    yield ": ping\n\n"
                await asyncio.sleep(1)

        return StreamingResponse(flux(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @lan.post("/api/apprendre")
    async def api_apprendre(request: Request):
        """Seule écriture permise : ajouter des LIENS à la file d'apprentissage (téléphone, Raccourci iOS, partage)."""
        if not droits(request)["envoyer"]:
            raise HTTPException(403, t("L’hôte ne t’a pas permis d’envoyer des vidéos à ce cerveau."))
        brut = b""
        async for morceau in request.stream():
            brut += morceau
            if len(brut) > MAX_CORPS:
                raise HTTPException(413, "Trop gros")
        genre = request.headers.get("content-type", "").split(";")[0].strip().lower()
        texte = ""
        try:
            if genre == "application/json":
                d = json.loads(brut or b"{}")
                if isinstance(d, dict):
                    texte = " ".join(str(d.get(k) or "") for k in ("url", "texte", "text", "lien"))
                elif isinstance(d, str):
                    texte = d
            elif genre == "application/x-www-form-urlencoded":
                d = parse_qs(brut.decode("utf-8", errors="replace"))
                texte = " ".join(v for k in ("url", "texte", "text", "lien") for v in d.get(k, []))
            else:
                texte = brut.decode("utf-8", errors="replace")
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise HTTPException(400, "Corps illisible")
        texte = texte.strip()  # au complet : le corps entier est déjà limité (TASK-151)
        if "https://" not in texte and "http://" not in texte:
            raise HTTPException(400, t("Aucun lien de vidéo trouvé. Colle un lien qui commence par https://"))
        corps = json.dumps({"texte": texte, "lancer": True, "trier": "auto"}).encode("utf-8")
        statut, entetes, rep = await appeler(reseau.app_principale, "POST", "/api/apprendre", corps=corps,
                                             entetes={"X-S2B": "1", "Content-Type": "application/json"})
        ip = getattr(request.state, "ip", "?")
        appareils.journaliser("lien_recu", ip, f"{request.state.appareil['nom']} : statut {statut}")
        return Response(rep, status_code=statut, media_type=entetes.get("content-type", "application/json"))

    @lan.get("/partager")
    def page_partager():
        corps = (f"<h1>{html.escape(t('Envoyer au cerveau'))}</h1>"
                 '<p id="lien" class="empreinte"></p><p id="msg" role="status"></p>'
                 f'<a class="bouton" href="/">{html.escape(t("Voir le cerveau"))}</a>'
                 f'<div id="textes" hidden data-envoi="{html.escape(t("Envoi au cerveau…"))}" '
                 f'data-ok="{html.escape(t("Ajoutée à la file d’apprentissage ✓"))}" '
                 f'data-deja="{html.escape(t("Déjà dans le cerveau ou dans la file."))}" '
                 f'data-aucun="{html.escape(t("Aucun lien dans ce partage."))}" '
                 f'data-attente="{html.escape(t("Appareil principal injoignable : le lien est gardé sur ce téléphone et partira à son retour."))}" '
                 f'data-ko="{html.escape(t("Refusé : {0}"))}"></div>')
        return _page(t("Envoyer au cerveau — ReelCortex"), corps, "/web/appareils_partage.js")

    # -------------------------------------------------------------- jumelé : copie des fiches (lobe réseau, synchronisation)
    def exiger_copie(request: Request) -> None:
        if not droits(request)["copie"]:
            raise HTTPException(403, t("L’hôte ne t’a pas permis de copier ce cerveau."), headers={"X-S2B-Copie": "non"})

    @lan.get("/api/lan/manifeste", dependencies=[Depends(exiger_copie)])
    def api_manifeste(request: Request, leger: bool = False):
        c = C()
        faire = reseau.manifeste_leger if leger else reseau.manifeste
        illisibles: list[str] = []
        fichiers = faire(c, lambda rel: permise(request, rel), illisibles)
        # un dossier qui ne s'ouvre pas, ou un disque débranché, n'est pas un cerveau vidé : la copie garde ce qu'elle a (TASK-151)
        if not fichiers and next(graphe.fiches_du_cerveau(c.cerveau), None) is None:
            illisibles = ["."]
        return {"appareil": appareils.public(), "fichiers": fichiers,
                "illisibles": [x for x in illisibles if x == "." or permise(request, x)]}

    @lan.get("/api/lan/fichier", dependencies=[Depends(exiger_copie)])
    def api_fichier(request: Request, chemin: str = Query(..., max_length=500)):
        from .recherche import est_fiche

        c = C()
        f = (c.cerveau / chemin).resolve() if est_fiche(c.cerveau, chemin) else reseau.fichiers_partages(c).get(chemin)
        if not f or not f.is_file() or not permise(request, chemin):  # catégorie cachée : 404, comme une fiche absente
            raise HTTPException(404, "Fichier introuvable")
        return Response(f.read_bytes(), media_type="application/octet-stream", headers={"Cache-Control": "no-store"})

    lan.mount("/web", StaticFiles(directory=WEB), name="web")
    lan.add_middleware(Allege)
    lan.add_middleware(SansPanne, ou="accès par Internet" if tunnel else "réseau local")  # la dernière ajoutée est celle du dehors
    return lan


def _ip_relayee(xff: str) -> str:
    """Adresse du visiteur ajoutée par le tunnel local (dernière de X-Forwarded-For) : clé des limites et du journal."""
    import ipaddress as _ip

    dernier = xff.split(",")[-1].strip() if xff else ""
    try:
        return str(_ip.ip_address(dernier))
    except ValueError:
        return "internet"


def _evenement_permis(droits: dict, e: dict) -> bool:
    if droits.get("categories", "toutes") == "toutes":
        return True
    cat = e.get("categorie") if isinstance(e, dict) else None
    return isinstance(cat, str) and appareils.categorie_permise(droits, cat)


def _page_non_jumele(reseau: Reseau) -> HTMLResponse:
    moi = appareils.lire()
    corps = (f"<h1>{html.escape(moi['nom'])}</h1>"
             f"<p>{html.escape(t('Cet appareil n’est pas encore jumelé. Sur l’ordinateur : Réglages › Appareils › Jumeler un appareil, puis scanne le QR ou tape le code.'))}</p>"
             f'<a class="bouton" href="/jumeler">{html.escape(t("J’ai un code"))}</a><p id="reprise" hidden></p>')
    # Un lien touché dans une autre application : le navigateur retient le témoin à l'arrivée (SameSite=Strict), et un téléphone
    # déjà jumelé se faisait dire qu'il ne l'était pas. La page, elle, a le droit de le présenter : elle revérifie une fois.
    return _page("reelcortex", corps, "/jumeler.js", statut=401)


# ------------------------------------------------------------------ lobe réseau et copie
def rafraichir_lobe(cfg: Config, lobe: dict) -> dict:
    """Ramène les fiches d'un appareil jumelé dans le cache de son lobe (appelé aussi par l'indexeur des lobes)."""
    from . import client_appareil as cli, synchro

    d = appareils.distant(str(lobe.get("appareil", "")))
    if not d:
        raise cli.ErreurAppareil("Appareil oublié : le cerveau relié garde sa dernière copie.")
    cache = Path(lobe["chemin"]).resolve()
    if (cfg.interne / "lobes_reseau").resolve() not in cache.parents:
        raise ValueError("cache de lobe inattendu")
    return synchro.tirer(cli.pour(d, 30), cache, d["nom"], "miroir")


def dossier_copie(brut: str, nom: str, cfg: Config | None) -> Path:
    import re as _re

    if brut.strip():
        p = Path(brut.strip()).expanduser()
        if not p.is_absolute():
            raise ValueError(t("Donne le chemin complet du dossier."))
    else:
        propre = _re.sub(r"[^\w\- ]+", "_", nom, flags=_re.UNICODE).strip() or "appareil"
        p = Path.home() / "Documents" / "reelcortex-copies" / propre
    p = p.resolve()
    if p == Path(p.anchor) or p == Path.home().resolve():
        raise ValueError(t("Choisis un dossier précis, pas tout le disque ni tout ton dossier personnel."))
    if cfg is not None:
        from . import lobes

        cerveau = cfg.cerveau.resolve()
        if p == cerveau or cerveau in p.parents:
            raise ValueError(t("Pas dans ton cerveau lui-même : choisis un dossier à part pour la copie."))
        for l in lobes.lister(cfg):  # un cerveau relié en lecture seule ne reçoit jamais rien, même par ce chemin
            if l.get("genre") != "reseau" and not l.get("depot_autorise"):
                d = Path(l["chemin"]).resolve()
                if p == d or d in p.parents or p in d.parents:
                    raise ValueError(t("« {0} » est relié en lecture seule : choisis un autre dossier pour la copie.", l["nom"]))
    if p.exists() and not p.is_dir():
        raise ValueError(t("Ce chemin est un fichier, pas un dossier."))
    return p


# ------------------------------------------------------------------ routes de gestion (serveur local seulement)
def _liens_genres(reseau: Reseau, code: str) -> list[dict]:
    """Un lien par adresse, avec son genre (« local » : même Wi-Fi; « tailscale » : partout), dans l'ordre de
    proposition (`adresses_locales`)."""
    port = appareils.lire()["port"]
    emp = reseau.certificats().empreinte()
    adresses = adresses_locales() or ["127.0.0.1"]
    return [{"adresse": a, "genre": genre_adresse(a), "lien": f"https://{a}:{port}/jumeler?code={quote(code)}&empreinte={emp}"}
            for a in adresses]


def _qr(texte: str) -> str:
    import segno

    return segno.make(texte, error="m").svg_data_uri(scale=5, border=2, dark="#000000", light="#ffffff")


def a_la_fin(app: FastAPI, fermer: callable) -> None:
    """Fin du programme : relais Funnel retiré, que la fin soit normale (console, fenêtre) ou un arrêt du serveur, signal compris."""
    import atexit
    import contextlib

    atexit.register(fermer)
    try:  # avant la sortie (cycle de vie ASGI, toutes versions)
        ancien = app.router.lifespan_context

        @contextlib.asynccontextmanager
        async def cycle(app_):
            async with ancien(app_) as etat_:
                try:
                    yield etat_
                finally:
                    await asyncio.to_thread(fermer)

        app.router.lifespan_context = cycle
    except AttributeError:  # pragma: no cover - très vieux Starlette : atexit seulement
        pass


def brancher(app: FastAPI, cfg: callable, csrf) -> Reseau:
    """Ajoute au serveur LOCAL les routes de gestion des appareils et démarre le réseau local s'il est activé."""
    from . import client_appareil as cli

    from . import lobes as lobes_mod

    reseau = Reseau(app, cfg)
    app.state.reseau = reseau
    a_la_fin(app, reseau.fermer_tout)
    lobes_mod.RAFRAICHIR_RESEAU = rafraichir_lobe
    r = APIRouter(prefix="/api/appareils", route_class=RouteSure)
    action = [Depends(csrf)]

    def _adresse_sure() -> dict:
        """Sans rien demander à Tailscale : ce qui est réglé et gardé ici."""
        nom, r, fin = reseau.adresse.hote(), appareils.adresse_sure(), reseau.adresse.fin()
        return {"voulue": r["actif"], "prete": bool(nom), "hote": r["hote"], "fin": fin.date().isoformat() if fin else None,
                "lien": f"https://{nom}:{appareils.lire()['port']}" if nom else ""}

    def etat() -> dict:
        d = appareils.lire()
        emp = ""
        try:
            emp = reseau.certificats().empreinte() if d["actif"] or reseau.certificats().ca_pem.exists() else ""
        except Exception as e:  # noqa: BLE001
            reseau.erreur = str(e)
        voisins = reseau.decouverte.voisins() if reseau.decouverte else []
        connus = {x["id"] for x in d["distants"]}
        for v in voisins:  # un appareil jumelé a changé d'adresse IP : on le suit (son autorité reste épinglée)
            if v["id"] in connus:
                appareils.maj_adresse_distant(v["id"], v["adresse"], v["port"])
        d = appareils.lire() if voisins else d
        c = cfg()
        cats = []
        if c is not None:
            try:
                cats = sorted({f.relative_to(c.cerveau).parts[0] for f in graphe.fiches_du_cerveau(c.cerveau)})
            except OSError:
                cats = []
        jumeles = appareils.jumeles()
        if c is not None:
            present = identite_cerveau(c.cerveau)
            appareils.lier_au_cerveau(present)
            jumeles = [{**{k: v for k, v in j.items() if k != "cerveau"}, "en_pause": j.get("cerveau") not in ("", None, present)}
                       for j in jumeles]
        return {"moi": appareils.public(d), "empreinte": emp, "empreinte_lisible": lisible(emp),
                "actif": d["actif"], "en_ligne": reseau.en_ligne, "erreur": reseau.erreur, "decouverte": d["decouverte"],
                "adresses": adresses_locales(), "port": d["port"], "jumeles": jumeles,
                "invitations": appareils.invitations(), "distance": appareils.distance(), "categories": cats,
                "tunnel_en_ligne": reseau.tunnel_en_ligne, "adresse_sure": _adresse_sure(),
                "durees": list(appareils.DUREES_INVITATION),
                "distants": appareils.distants(), "voisins": [v | {"jumele": v["id"] in connus} for v in voisins],
                "journal": list(appareils.RECENTS)[:30], "code": reseau.jumelage.etat()}

    @r.get("")
    def api_etat():
        return etat()

    @r.post("/reglage", dependencies=action)
    async def api_reglage(request: Request):
        corps = await request.json()
        champs = {k: v for k, v in corps.items() if k in ("actif", "nom", "decouverte", "port")}
        try:
            avant = appareils.lire()
            apres = appareils.regler(**champs)
        except ValueError as e:
            raise HTTPException(400, str(e))
        if apres["port"] != avant["port"] and reseau.en_ligne:
            reseau.arreter()
        await asyncio.to_thread(reseau.appliquer)
        return etat()

    @r.post("/code", dependencies=action)
    def api_code():
        if not reseau.en_ligne:
            raise HTTPException(409, t("Active d’abord « Relier mes appareils »."))
        c = reseau.jumelage.nouveau()
        genres = _liens_genres(reseau, c["code"])
        liens = [x["lien"] for x in genres]
        # un QR pour le Wi-Fi (le premier) et, s'il y en a un, un pour Tailscale (joignable hors de la maison)
        qrs, vus = [], set()
        for x in genres:
            if x["genre"] not in vus:
                vus.add(x["genre"])
                nom = reseau.adresse.hote() if x["genre"] == "tailscale" else ""  # un nouveau téléphone arrive tout de suite à la bonne adresse
                qrs.append({"genre": x["genre"], "adresse": nom or x["adresse"],
                            "qr": _qr(f"https://{nom}:{appareils.lire()['port']}/jumeler?code={quote(c['code'])}" if nom else x["lien"])})
        return c | {"liens": liens, "liens_genres": genres, "qr": qrs[0]["qr"], "qrs": qrs,
                    "empreinte_lisible": lisible(reseau.certificats().empreinte())}

    @r.post("/code/annuler", dependencies=action)
    def api_code_annuler():
        reseau.jumelage.annuler()
        return {"annule": True}

    @r.post("/revoquer", dependencies=action)
    async def api_revoquer(request: Request):
        corps = await request.json()
        if not appareils.revoquer(str(corps.get("id", ""))[:20]):
            raise HTTPException(404, "Appareil inconnu")
        return etat()

    @r.post("/droits", dependencies=action)
    async def api_droits(request: Request):
        corps = await request.json()
        try:
            appareils.regler_droits(str(corps.get("id", ""))[:20], corps.get("droits"))
        except KeyError:
            raise HTTPException(404, "Appareil inconnu")
        except ValueError as e:
            raise HTTPException(400, str(e))
        return etat()

    @r.post("/rattacher", dependencies=action)
    async def api_rattacher(request: Request):
        """Autoriser un appareil en pause sur le cerveau ouvert maintenant : toujours un choix de l'hôte."""
        corps = await request.json()
        c = cfg()
        if c is None:
            raise HTTPException(409, t("Aucun cerveau ouvert."))
        try:
            appareils.rattacher(str(corps.get("id", ""))[:20], identite_cerveau(c.cerveau))
        except KeyError:
            raise HTTPException(404, "Appareil inconnu")
        return etat()

    def _liens_invitation(secret: str, internet_permis: bool = True) -> list[dict]:
        """Internet d'abord (si ouvert), puis Tailscale et le Wi-Fi."""
        port = appareils.lire()["port"]
        sortie = []
        dist = appareils.distance()
        if dist["actif"] and internet_permis:
            sortie.append({"genre": "internet", "adresse": dist["hote"],
                           "lien": f"https://{dist['hote']}/jumeler?invitation={quote(secret)}"})
        for a in adresses_locales() or ["127.0.0.1"]:
            sortie.append({"genre": genre_adresse(a), "adresse": a,
                           "lien": f"https://{a}:{port}/jumeler?invitation={quote(secret)}"})
        return sortie

    @r.post("/inviter", dependencies=action)
    async def api_inviter(request: Request):
        """Lien personnel (QR) pour UNE personne, avec ses droits. Le secret n'est montré qu'une fois."""
        if not reseau.en_ligne:
            raise HTTPException(409, t("Active d’abord « Relier mes appareils »."))
        corps = await request.json()
        try:
            heures = int(corps.get("heures", 72))
            secret, entree = appareils.creer_invitation(str(corps.get("nom") or ""), corps.get("droits") or {}, heures,
                                                        str(corps.get("accueil") or "cerveau"),
                                                        identite_cerveau(cfg().cerveau) if cfg() is not None else "")
        except (ValueError, TypeError) as e:
            raise HTTPException(400, str(e))
        liens = _liens_invitation(secret, entree["droits"]["internet"])
        qrs, vus = [], set()
        for x in liens:
            if x["genre"] not in vus:
                vus.add(x["genre"])
                qrs.append({"genre": x["genre"], "adresse": x["adresse"], "qr": _qr(x["lien"])})
        return {"invitation": {k: v for k, v in entree.items() if k != "empreinte"}, "liens": liens, "qrs": qrs}

    @r.post("/invitations/{ident}/annuler", dependencies=action)
    def api_annuler_invitation(ident: str):
        if not appareils.annuler_invitation(ident[:20]):
            raise HTTPException(404, "Invitation inconnue")
        return etat()

    @r.get("/adresse")
    async def api_adresse():
        """Lecture SEULEMENT : ce que Tailscale permet maintenant, et l'adresse déjà prête s'il y en a une."""
        return await asyncio.to_thread(situation) | _adresse_sure()

    @r.post("/adresse", dependencies=action)
    async def api_adresse_regler(request: Request):
        """`actif` vrai : obtenir le certificat du nom Tailscale de cet ordi (le nom devient public; l'interface l'a dit).
        Faux : revenir au certificat de la maison et effacer la clé."""
        corps = await request.json()
        if not isinstance(corps, dict) or not isinstance(corps.get("actif"), bool):
            raise HTTPException(400, "oui/non attendu")
        if not corps["actif"]:
            appareils.regler(adresse_sure={"actif": False, "hote": ""})
            await asyncio.to_thread(reseau.adresse.oublier)
            appareils.journaliser("adresse", "", "adresse reconnue retirée")
            return etat()
        s = await asyncio.to_thread(situation)
        if not s["connecte"] or not s["https"]:
            raise HTTPException(409, t("Tailscale n’est pas prêt sur cet ordinateur."))
        if corps.get("nom") != s["nom"]:  # le nom montré à la personne est celui qui sera publié, pas un autre
            raise HTTPException(409, t("Le nom de cet ordinateur a changé dans Tailscale. Recommence."))
        fait = await asyncio.to_thread(reseau.adresse.demander, s["nom"])
        if not fait["ok"]:
            appareils.journaliser("adresse", "", f"certificat non obtenu ({fait['raison']})")
            raise HTTPException(502, t("Tailscale n’a pas répondu à temps. Réessaie dans une minute.") if fait["raison"] == "delai"
                                else t("Tailscale n’a pas donné le certificat. Réessaie dans quelques minutes."))
        appareils.regler(adresse_sure={"actif": True, "hote": s["nom"]})
        appareils.journaliser("adresse", "", "adresse reconnue prête")
        return etat()

    @r.get("/internet")
    async def api_internet():
        """Lecture SEULEMENT (aucune écriture) : état de Tailscale et du relais (revue 048-4)."""
        from . import acces_distant

        port = appareils.port_tunnel()
        e = await asyncio.to_thread(acces_distant.etat, port)
        ancien = await asyncio.to_thread(acces_distant.etat, appareils.lire()["port"])  # 0.7.0 : Funnel vers le réseau local
        partage = e.get("funnel") is True and bool(e.get("port_occupe"))
        return e | {"tunnel_en_ligne": reseau.tunnel_en_ligne, "port_tunnel": port, "funnel_ancien": ancien.get("funnel") is True,
                    "relais_manuel": e.get("funnel") is True and not appareils.distance()["funnel"],
                    "relais_partage": partage, "alerte": appareils.distance()["alerte"]}

    @r.post("/internet", dependencies=action)
    async def api_internet_regler(request: Request):
        """Ouvre ou ferme l'accès par Internet; `funnel` : activer / desactiver le relais; `reconcilier` : mettre le
        relais d'accord avec la porte (relais posé à la main, retrait à refaire). Tout passe par `Reseau.v_relais`."""
        corps = await request.json()
        sortie: dict = {}
        champs = {k: corps[k] for k in ("hote", "actif") if k in corps}
        if champs:
            def regler_et_suivre():  # réglage ET transition sous le même verrou que le relais
                with reseau.v_relais:
                    appareils.regler(distance=champs)
                    reseau.suivre_tunnel()
            try:
                await asyncio.to_thread(regler_et_suivre)
            except ValueError as e:
                raise HTTPException(400, str(e))
            appareils.journaliser("internet", "", "accès par Internet " + ("ouvert" if appareils.distance()["actif"] else "fermé"))
        if corps.get("funnel") == "activer":
            r = await asyncio.to_thread(reseau.activer_funnel)
            if r.get("refus") == "porte":
                raise HTTPException(409, t("Ouvre d’abord la porte aux invités (étape 2) : le relais ne vise que le point d’entrée de ReelCortex."))
            if r.get("refus") in ("autre", "inconnu"):
                raise HTTPException(409, r["sortie"])
            sortie["funnel"] = r
        elif corps.get("funnel") == "desactiver":
            sortie["funnel"] = await asyncio.to_thread(reseau.desactiver_funnel)
        if corps.get("reconcilier"):
            sortie["relais"] = await asyncio.to_thread(reseau.reconcilier)
        if corps.get("alerte_vue"):  # l'hôte a lu l'alerte : effacée seulement si plus rien d'autre n'est public
            from . import acces_distant
            e = await asyncio.to_thread(acces_distant.etat, appareils.port_tunnel())
            if e["public_autres"] is False and e["funnel"] is not None and not (e["funnel"] and not appareils.distance()["actif"]):
                appareils.regler(distance={"alerte": ""})
                sortie["alerte"] = "effacee"
            else:
                sortie["alerte"] = "gardee"
        return sortie | {"etat": etat()}

    @r.post("/raccourci", dependencies=action)
    async def api_raccourci(request: Request):
        """Jeton pour un Raccourci iPhone : affiché UNE fois, avec l'adresse et les en-têtes à coller."""
        if not reseau.en_ligne:
            raise HTTPException(409, t("Active d’abord « Relier mes appareils »."))
        corps = await request.json()
        try:
            jeton, entree = appareils.creer_jeton(str(corps.get("nom") or "Raccourci iPhone"), "raccourci")
        except ValueError as e:
            raise HTTPException(400, str(e))
        port = appareils.lire()["port"]
        adresses = adresses_locales() or ["127.0.0.1"]
        return {"id": entree["id"], "nom": entree["nom"], "jeton": jeton,
                "urls": [f"https://{a}:{port}/api/apprendre" for a in adresses],
                "certificat": [f"https://{a}:{port}/certificat.crt" for a in adresses],
                "entetes": {"Authorization": f"Bearer {jeton}", "Content-Type": "application/json"},
                "corps": {"url": "<Entrée du raccourci>"}}

    def _cible(corps: dict) -> tuple[str, int, str, str]:
        lien = str(corps.get("lien") or "").strip()
        if lien:
            from urllib.parse import urlsplit

            u = urlsplit(lien)
            q = parse_qs(u.query)
            if u.scheme != "https" or not u.hostname or not u.port:
                raise HTTPException(400, t("Lien de jumelage invalide."))
            return u.hostname, u.port, (q.get("empreinte") or [""])[0], (q.get("code") or [""])[0]
        port = corps.get("port", appareils.PORT_DEFAUT)
        return str(corps.get("adresse", "")), port if isinstance(port, int) else -1, \
            str(corps.get("empreinte", "")), str(corps.get("code", ""))

    @r.post("/sonder", dependencies=action)
    async def api_sonder(request: Request):
        adresse, port, emp, _ = _cible(await request.json())
        try:
            info = await asyncio.to_thread(cli.sonder, adresse, port)
        except cli.ErreurAppareil as e:
            raise HTTPException(502, str(e))
        info.pop("ac_pem", None)
        return info | {"empreinte_lisible": lisible(info["empreinte"]), "attendue": emp or None,
                       "pareille": (emp.lower() == info["empreinte"]) if emp else None}

    @r.post("/jumeler", dependencies=action)
    async def api_jumeler_distant(request: Request):
        adresse, port, emp, code = _cible(await request.json())
        info_moi = appareils.lire()
        try:
            d = await asyncio.to_thread(cli.jumeler, adresse, port, emp, code, info_moi["nom"])
        except cli.ErreurAppareil as e:
            raise HTTPException(502, str(e))
        if d["id"] == info_moi["id"]:
            raise HTTPException(400, t("C’est cet appareil-ci."))
        appareils.ajouter_distant(d)
        appareils.journaliser("jumele_distant", adresse, d["nom"])
        return etat()

    @r.post("/distants/{ident}/oublier", dependencies=action)
    def api_oublier(ident: str):
        if not appareils.oublier_distant(ident):
            raise HTTPException(404, "Appareil inconnu")
        return etat()

    # -------------------------------------------------------------- lobe réseau et copie synchronisée
    def _distant(ident: str) -> dict:
        d = appareils.distant(ident)
        if not d:
            raise HTTPException(404, "Appareil inconnu")
        return d

    @r.post("/distants/{ident}/lobe", dependencies=action)
    async def api_lobe_reseau(ident: str):
        from . import lobes as lobes_mod

        d = _distant(ident)
        c = cfg()
        if c is None:
            raise HTTPException(409, "Aucun cerveau choisi pour l'instant.")
        lobe = lobes_mod.ajouter_reseau(c, d["id"], d["nom"])
        try:
            rapport = await asyncio.to_thread(rafraichir_lobe, c, lobe)
        except (cli.ErreurAppareil, ValueError) as e:
            raise HTTPException(502, str(e))
        indexeur = getattr(app.state, "indexeur", None)
        if indexeur:
            indexeur.demander(lobe["id"])
        return {"lobe": lobe, "synchro": rapport}

    @r.post("/distants/{ident}/synchroniser", dependencies=action)
    async def api_synchroniser(ident: str, request: Request):
        from . import synchro

        d = _distant(ident)
        corps = await request.json()
        try:
            dossier = dossier_copie(str(corps.get("dossier") or d.get("copie") or ""), d["nom"], cfg())
        except ValueError as e:
            raise HTTPException(400, str(e))
        try:
            rapport = await asyncio.to_thread(synchro.tirer, cli.pour(d, 30), dossier, d["nom"], "copie")
        except (cli.ErreurAppareil, ValueError) as e:
            raise HTTPException(502, str(e))
        appareils.regler_distant(d["id"], copie=str(dossier))
        appareils.journaliser("synchro", d["adresse"], f"{d['nom']} : {rapport['nouveaux']} nouveau(x), "
                              f"{len(rapport['conflits'])} conflit(s)")
        return rapport

    @r.post("/distants/{ident}/mettre_de_cote", dependencies=action)
    async def api_mettre_de_cote(ident: str, request: Request):
        from . import synchro

        d = _distant(ident)
        if not d.get("copie"):
            raise HTTPException(409, "Aucune copie pour cet appareil.")
        corps = await request.json()
        return synchro.mettre_de_cote(Path(d["copie"]), corps.get("chemins"))

    @r.get("/certificat")
    def api_certificat():
        return Response(reseau.certificats().ac_pem(), media_type="application/x-pem-file",
                        headers={"Content-Disposition": 'attachment; filename="reelcortex.pem"'})

    app.include_router(r)
    if appareils.lire().get("actif"):
        threading.Thread(target=reseau.appliquer, name="s2b-reseau-depart", daemon=True).start()
    return reseau
