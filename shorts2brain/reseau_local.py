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
Hôtes HTTP : seulement une adresse IP (pas de nom de domaine : protège contre le « DNS rebinding »).
"""
from __future__ import annotations

import asyncio
import hashlib
import html
import io
import ipaddress
import json
import socket
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, quote

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, appareils, evolution, graphe
from .certificats import Certificats, _ip_permise, adresses_locales, lisible
from .config import Config
from .langue import active, t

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


def _hote_permis(hote: str) -> bool:
    h = hote.strip()
    if h.startswith("["):
        h = h[1:].split("]", 1)[0]
    elif h.count(":") == 1:
        h = h.split(":", 1)[0]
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
    if taille not in _ICONES:
        from PIL import Image, ImageDraw

        img = Image.new("RGB", (taille, taille), (5, 6, 15))
        d = ImageDraw.Draw(img)
        c, r1, r2 = taille / 2, taille * 0.19, taille * 0.36
        d.ellipse([c - r2, c - r2, c + r2, c + r2], outline=(155, 123, 255), width=max(2, taille // 28))
        d.ellipse([c - r1, c - r1, c + r1, c + r1], fill=(155, 123, 255))
        b = io.BytesIO()
        img.save(b, "PNG")
        _ICONES[taille] = b.getvalue()
    return _ICONES[taille]


ICONE_SVG = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' fill='#05060f'/>"
             "<circle cx='32' cy='32' r='12' fill='#9B7BFF'/><circle cx='32' cy='32' r='23' fill='none' stroke='#9B7BFF' "
             "stroke-width='3'/></svg>")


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
                    s.bind((self.hote, port))
            except OSError as e:
                self.erreur = t("Port {0} déjà pris ou interdit : {1}", port, e.strerror or e)
                appareils.journaliser("ecoute_erreur", "", self.erreur)
                return
            chaine, cle = self.certificats().assurer_serveur(adresses_locales())
            conf = uvicorn.Config(creer_app_lan(self), host=self.hote, port=port, ssl_certfile=str(chaine),
                                  ssl_keyfile=str(cle), log_level="warning", proxy_headers=False,
                                  server_header=False, lifespan="off", timeout_graceful_shutdown=2)
            self.serveur = uvicorn.Server(conf)
            self.fil = threading.Thread(target=self._tourner, name="s2b-reseau-local", daemon=True)
            self.fil.start()
            for _ in range(100):
                if self.serveur.started or not self.fil.is_alive():
                    break
                time.sleep(0.05)
            appareils.journaliser("ecoute", "", f"réseau local ouvert sur le port {port}")
        self._suivre_decouverte()

    def _tourner(self) -> None:
        try:
            self.serveur.run()
        except BaseException as e:  # noqa: BLE001 - y compris SystemExit d'uvicorn
            self.erreur = t("Le réseau local n'a pas pu démarrer : {0}", e)

    def arreter(self) -> None:
        with self._v:
            if self.serveur:
                self.serveur.should_exit = True
            if self.fil:
                self.fil.join(5)
            self.serveur, self.fil = None, None
            self.jumelage.annuler()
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

    # -------------------------------------------------------------- manifeste des fiches (synchronisation, lobe réseau)
    def _empreinte(self, f: Path) -> str:
        st = f.stat()
        cle = str(f)
        connu = self._sha.get(cle)
        if connu and connu[0] == st.st_mtime and connu[1] == st.st_size:
            return connu[2]
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        self._sha[cle] = (st.st_mtime, st.st_size, h)
        return h

    def fichiers_partages(self, cfg: Config) -> dict[str, Path]:
        """Fiches du cerveau et leurs images (img/<fiche>/), rien d'autre (jamais .s2b, ni boîte de dépôt)."""
        from .recherche import fiches_du_cerveau

        sortie: dict[str, Path] = {}
        racine = cfg.cerveau.resolve()
        for f in fiches_du_cerveau(cfg.cerveau):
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
                for i in sorted(imgs.iterdir()):
                    if i.suffix.lower() in EXT_IMAGES and i.is_file() and not i.is_symlink():
                        sortie[i.resolve().relative_to(racine).as_posix()] = i.resolve()
        return sortie

    def manifeste(self, cfg: Config) -> list[dict]:
        sortie = []
        for rel, f in sorted(self.fichiers_partages(cfg).items()):
            try:
                st = f.stat()
                sortie.append({"chemin": rel, "sha256": self._empreinte(f), "mtime": st.st_mtime, "taille": st.st_size})
            except OSError:
                continue
        return sortie


# ------------------------------------------------------------------ l'application du réseau local
def creer_app_lan(reseau: Reseau) -> FastAPI:
    from .serveur import application_fastapi
    lan = application_fastapi(docs_url=None, redoc_url=None, openapi_url=None)

    def jeton_de(request: Request) -> tuple[str | None, str]:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            return auth[7:].strip(), "bearer"
        return request.cookies.get(TEMOIN), "temoin"

    def origine_ok(request: Request) -> bool:
        origine = request.headers.get("origin")
        return origine is None or origine == f"https://{request.headers.get('host', '')}"

    @lan.middleware("http")
    async def garde(request: Request, call_next):
        if not _hote_permis(request.headers.get("host", "")):
            return JSONResponse({"detail": "Hôte refusé"}, status_code=400)
        ip = request.client.host if request.client else "?"
        if not _ip_permise(ip):  # jamais Internet, même si l'ordi a une adresse publique
            return JSONResponse({"detail": "Adresse refusée"}, status_code=403)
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
            if request.method not in ("GET", "HEAD") and source == "temoin":
                if request.headers.get("x-s2b") != "1" or not origine_ok(request):
                    return _entetes(JSONResponse({"detail": "Action refusée (origine)"}, status_code=403))
        elif request.method not in ("GET", "HEAD"):
            if request.headers.get("x-s2b") != "1" or not origine_ok(request):
                return _entetes(JSONResponse({"detail": "Action refusée (origine)"}, status_code=403))
        return _entetes(await call_next(request))

    def _entetes(rep):
        rep.headers["Content-Security-Policy"] = CSP
        rep.headers["X-Content-Type-Options"] = "nosniff"
        rep.headers["Referrer-Policy"] = "no-referrer"
        rep.headers["X-Frame-Options"] = "DENY"
        return rep

    def C() -> Config:
        c = reseau.cfg()
        if c is None:
            raise HTTPException(409, "Aucun cerveau sur cet appareil pour l'instant.")
        return c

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
                        headers={"Content-Disposition": 'attachment; filename="shorts2brain.crt"'})

    @lan.get("/jumeler")
    def page_jumeler():
        moi = appareils.lire()
        emp = reseau.certificats().empreinte()
        corps = (
            f"<h1>{html.escape(t('Jumeler avec {0}', moi['nom']))}</h1>"
            f"<p>{html.escape(t('Tape le code à 6 chiffres affiché sur l’ordi (Réglages › Appareils). Avec le QR, il est déjà rempli.'))}</p>"
            '<form id="f"><input id="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" pattern="[0-9]{6}" '
            f'aria-label="{html.escape(t("Code de jumelage"))}" required>'
            f'<input id="nom" maxlength="40" aria-label="{html.escape(t("Nom de cet appareil"))}" '
            f'placeholder="{html.escape(t("Nom de cet appareil (ex. Mon téléphone)"))}" style="letter-spacing:0;margin-top:10px">'
            f'<button type="submit">{html.escape(t("Jumeler"))}</button></form>'
            '<p id="msg" role="status"></p>'
            f"<details><summary>{html.escape(t('Vérifier ou installer le certificat (pour l’appli et le partage)'))}</summary>"
            f"<p class='petit'>{html.escape(t('Empreinte attendue (doit être pareille à celle de l’ordi) :'))}</p>"
            f"<p class='empreinte'>{html.escape(lisible(emp, 16))}</p>"
            f"<p class='petit'>{html.escape(t('Pour installer le cerveau comme une appli et y partager des vidéos, installe ce certificat comme autorité de confiance. Il ne vaut que pour les adresses de ton réseau local.'))}</p>"
            f'<a class="bouton" href="/certificat.crt">{html.escape(t("Télécharger le certificat"))}</a></details>'
            f'<div id="textes" hidden data-ok="{html.escape(t("Jumelé ! Ouverture du cerveau…"))}" '
            f'data-ko="{html.escape(t("Refusé : {0}"))}"></div>')
        return _page(t("Jumeler — shorts2brain"), corps, "/jumeler.js")

    @lan.get("/jumeler.js")
    def js_jumeler():
        return Response((WEB / "appareils_jumeler.js").read_bytes(), media_type="text/javascript; charset=utf-8")

    @lan.post("/api/jumeler")
    async def api_jumeler(request: Request):
        ip = request.client.host if request.client else "?"
        brut = await request.body()
        if len(brut) > 4096:
            raise HTTPException(413, "Trop gros")
        try:
            corps = json.loads(brut or b"{}")
        except json.JSONDecodeError:
            raise HTTPException(400, "JSON attendu")
        if not isinstance(corps, dict):
            raise HTTPException(400, "JSON attendu")
        ok, raison = reseau.jumelage.essayer(corps.get("code"), ip)
        if not ok:
            messages = {"trop_d_essais": t("Trop d'essais : attends 5 minutes."),
                        "aucun_code": t("Aucun code en cours : affiche un nouveau code sur l'ordi."),
                        "verrouille": t("Code verrouillé après 5 essais : affiche un nouveau code sur l'ordi."),
                        "mauvais_code": t("Mauvais code.")}
            raise HTTPException(429 if raison == "trop_d_essais" else 403, messages.get(raison, raison))
        appareil = bool(corps.get("appareil"))
        try:
            nom = appareils.nom_valide(corps.get("nom") or (t("Autre shorts2brain") if appareil else t("Téléphone")))
        except ValueError:
            nom = t("Téléphone")
        jeton, entree = appareils.creer_jeton(nom, "appareil" if appareil else "navigateur")
        appareils.journaliser("jumele", ip, f"{entree['nom']} ({entree['genre']})")
        sortie = {"appareil": appareils.public(), "empreinte": reseau.certificats().empreinte(), "id_acces": entree["id"]}
        if appareil:
            sortie["jeton"] = jeton  # un autre shorts2brain le garde dans SES réglages personnels
        rep = JSONResponse(sortie)
        rep.set_cookie(TEMOIN, jeton, max_age=400 * 86400, httponly=True, secure=True, samesite="strict", path="/")
        return rep

    @lan.get("/manifest.webmanifest")
    def manifeste_pwa():
        moi = appareils.lire()
        m = {"name": f"shorts2brain — {moi['nom']}", "short_name": t("Cerveau"), "start_url": "/", "scope": "/",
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
    async def accueil():
        statut, _, corps = await appeler(reseau.app_principale, "GET", "/")
        if statut != 200:
            raise HTTPException(statut, "Interface indisponible")
        page = corps.decode("utf-8")
        page = page.replace("<html ", '<html data-distant="1" ', 1)
        page = page.replace("</head>", '<link rel="manifest" href="/manifest.webmanifest">'
                                       '<meta name="theme-color" content="#05060f"></head>', 1)
        return HTMLResponse(page, headers={"Cache-Control": "no-cache"})

    async def relais(request: Request):
        statut, entetes, corps = await appeler(reseau.app_principale, "GET", request.url.path,
                                               request.url.query or "")
        return Response(corps, status_code=statut, media_type=entetes.get("content-type"),
                        headers={"Cache-Control": entetes.get("cache-control", "no-store")})

    for chemin in sorted(RELAIS_GET):
        lan.add_api_route(chemin, relais, methods=["GET"])

    @lan.get("/api/info")
    def info():
        c = reseau.cfg()
        moi = appareils.lire()
        return {"version": __version__, "pret": c is not None, "cerveau": c.cerveau.name if c else None, "chemin": None,
                "windows": False, "distant": True, "appareil": moi["nom"]}

    @lan.get("/api/graphe")
    def api_graphe():
        g = graphe.construire(Config.charger(C().cerveau))
        g["lobes"] = []  # les autres cerveaux de l'hôte ne sont pas partagés
        return g

    @lan.get("/api/fiche")
    def api_fiche(chemin: str = Query(..., max_length=500)):
        from .fiches import lire_entete

        f = graphe.fiche_valide(C().cerveau, chemin)
        if not f:
            raise HTTPException(404, "Fiche introuvable")
        entete, corps = lire_entete(f)
        return {"chemin": chemin, "entete": entete, "markdown": corps}

    @lan.get("/api/image")
    def api_image(chemin: str = Query(..., max_length=500)):
        from fastapi.responses import FileResponse

        from .serveur import _dans_le_cerveau

        f = _dans_le_cerveau(C().cerveau, chemin)
        if not f or f.suffix.lower() not in EXT_IMAGES or not f.is_file():
            raise HTTPException(404, "Image introuvable")
        return FileResponse(f, headers={"Cache-Control": "max-age=86400"})

    @lan.get("/api/chercher")
    def api_chercher(q: str = Query(..., max_length=200), n: int = Query(30, ge=1, le=100)):
        from .recherche import Index

        return {"resultats": Index(C().interne / "index.sqlite").chercher(q, n=n), "lobes": []}

    @lan.get("/api/file")
    def api_file():
        """Seulement les nombres (pastille du téléphone) : jamais la liste des liens ni des fichiers de l'hôte."""
        from .etat import Etat

        c = C()
        actif = bool(getattr(reseau.app_principale.state, "ouvrier", None) and reseau.app_principale.state.ouvrier.actif())
        return {"compte": Etat(c.interne / "etat.sqlite").compte(), "ouvrier": {"actif": actif}, "elements": [], "par_moteur": {}}

    @lan.get("/api/mutations")
    def api_mutations():
        return {"mutations": [], "en_attente": 0}  # les mutations se décident sur l'ordi, pas à distance

    @lan.get("/api/evenements")
    async def api_evenements(request: Request, depuis: int = Query(-1)):
        async def flux():
            cerveau = reseau.cfg()
            dernier = depuis if (depuis >= 0 or cerveau is None) else len(evolution.lire(cerveau))
            attente = 0
            while not await request.is_disconnected():
                c = reseau.cfg()
                if c is not None:
                    for e in evolution.lire(c, depuis=dernier):
                        dernier = max(dernier, int(e.get("n", 0)))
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
        texte = texte.strip()[:20_000]
        if "https://" not in texte and "http://" not in texte:
            raise HTTPException(400, t("Aucun lien de vidéo trouvé. Colle un lien qui commence par https://"))
        corps = json.dumps({"texte": texte, "lancer": True, "trier": "auto"}).encode("utf-8")
        statut, entetes, rep = await appeler(reseau.app_principale, "POST", "/api/apprendre", corps=corps,
                                             entetes={"X-S2B": "1", "Content-Type": "application/json"})
        ip = request.client.host if request.client else "?"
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
                 f'data-ko="{html.escape(t("Refusé : {0}"))}"></div>')
        return _page(t("Envoyer au cerveau — shorts2brain"), corps, "/web/appareils_partage.js")

    # -------------------------------------------------------------- jumelé : copie des fiches (lobe réseau, synchronisation)
    @lan.get("/api/lan/manifeste")
    def api_manifeste():
        c = C()
        return {"appareil": appareils.public(), "fichiers": reseau.manifeste(c)}

    @lan.get("/api/lan/fichier")
    def api_fichier(chemin: str = Query(..., max_length=500)):
        f = reseau.fichiers_partages(C()).get(chemin)
        if not f or not f.is_file():
            raise HTTPException(404, "Fichier introuvable")
        return Response(f.read_bytes(), media_type="application/octet-stream", headers={"Cache-Control": "no-store"})

    lan.mount("/web", StaticFiles(directory=WEB), name="web")
    return lan


def _page_non_jumele(reseau: Reseau) -> HTMLResponse:
    moi = appareils.lire()
    corps = (f"<h1>{html.escape(moi['nom'])}</h1>"
             f"<p>{html.escape(t('Cet appareil n’est pas encore jumelé. Sur l’ordi : Réglages › Appareils › Jumeler un appareil, puis scanne le QR ou tape le code.'))}</p>"
             f'<a class="bouton" href="/jumeler">{html.escape(t("J’ai un code"))}</a>')
    return _page("shorts2brain", corps, statut=401)


# ------------------------------------------------------------------ lobe réseau et copie
def rafraichir_lobe(cfg: Config, lobe: dict) -> dict:
    """Ramène les fiches d'un appareil jumelé dans le cache de son lobe (appelé aussi par l'indexeur des lobes)."""
    from . import client_appareil as cli, synchro

    d = appareils.distant(str(lobe.get("appareil", "")))
    if not d:
        raise cli.ErreurAppareil("Appareil oublié : le lobe garde sa dernière copie.")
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
        p = Path.home() / "Documents" / "shorts2brain-copies" / propre
    p = p.resolve()
    if p == Path(p.anchor) or p == Path.home().resolve():
        raise ValueError(t("Choisis un dossier précis, pas tout le disque ni tout ton dossier personnel."))
    if cfg is not None:
        cerveau = cfg.cerveau.resolve()
        if p == cerveau or cerveau in p.parents:
            raise ValueError(t("Pas dans ton cerveau lui-même : choisis un dossier à part pour la copie."))
    if p.exists() and not p.is_dir():
        raise ValueError(t("Ce chemin est un fichier, pas un dossier."))
    return p


# ------------------------------------------------------------------ routes de gestion (serveur local seulement)
def _liens(reseau: Reseau, code: str) -> list[str]:
    port = appareils.lire()["port"]
    emp = reseau.certificats().empreinte()
    adresses = adresses_locales() or ["127.0.0.1"]
    return [f"https://{a}:{port}/jumeler?code={quote(code)}&empreinte={emp}" for a in adresses]


def _qr(texte: str) -> str:
    import segno

    return segno.make(texte, error="m").svg_data_uri(scale=5, border=2, dark="#000000", light="#ffffff")


def brancher(app: FastAPI, cfg: callable, csrf) -> Reseau:
    """Ajoute au serveur LOCAL les routes de gestion des appareils et démarre le réseau local s'il est activé."""
    from . import client_appareil as cli

    from . import lobes as lobes_mod

    reseau = Reseau(app, cfg)
    app.state.reseau = reseau
    lobes_mod.RAFRAICHIR_RESEAU = rafraichir_lobe
    r = APIRouter(prefix="/api/appareils")
    action = [Depends(csrf)]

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
        return {"moi": appareils.public(d), "empreinte": emp, "empreinte_lisible": lisible(emp),
                "actif": d["actif"], "en_ligne": reseau.en_ligne, "erreur": reseau.erreur, "decouverte": d["decouverte"],
                "adresses": adresses_locales(), "port": d["port"], "jumeles": appareils.jumeles(),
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
        liens = _liens(reseau, c["code"])
        return c | {"liens": liens, "qr": _qr(liens[0]), "empreinte_lisible": lisible(reseau.certificats().empreinte())}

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
                        headers={"Content-Disposition": 'attachment; filename="shorts2brain.pem"'})

    app.include_router(r)
    if appareils.lire().get("actif"):
        threading.Thread(target=reseau.appliquer, name="s2b-reseau-depart", daemon=True).start()
    return reseau
