"""La porte des IA à distance (TASK-145) : ce qu'Internet peut atteindre, et rien d'autre.

Une petite application à part, sur 127.0.0.1, que Tailscale Funnel publie à https://<cet ordinateur>/. Elle n'a que la connexion
OAuth 2.1 (PKCE obligatoire, code affiché sur l'ordinateur) et `/mcp`, le même connecteur que Claude Desktop (`mcp_local`),
limité au partage choisi. Aucune route de l'interface, aucun fichier, aucune image. Fermée, elle n'écoute pas.

Funnel rend public TOUT le port 443 de l'ordinateur : si autre chose y est déjà (l'accès des invités, un autre service), on
n'ouvre pas. À la fermeture de ReelCortex, le relais est retiré; il revient à l'ouverture si l'usager l'avait ouvert."""
from __future__ import annotations

import asyncio
import base64
import html
import ipaddress
import json
import os
import socket
import threading
import time
from urllib.parse import parse_qs, urlencode, urlsplit

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from . import acces_distant, appareils, mcp_local, mes_ia
from .config import identite_cerveau
from .langue import active, t
from .requetes import RouteSure, SansPanne

MAX_CORPS, CORPS_S = 512 * 1024, 20.0  # et vingt secondes pour tout recevoir
PAR_MINUTE, ECRITURES_PAR_HEURE = 120, mcp_local.PAR_HEURE
ATTENTES = (1.0, 60.0, 15.0)  # la veille : premier tour, tour normal, quand Tailscale ne répond pas
FAITS = {"cerveau_ajouter_fiche": "fiche ajoutée", "cerveau_modifier_fiche": "fiche modifiée", "cerveau_creer_categorie": "catégorie créée",
         "cerveau_deplacer_fiche": "fiche déplacée", "cerveau_mettre_corbeille": "fiche à la corbeille"}
SANS_CACHE = {"Cache-Control": "no-store", "Pragma": "no-cache"}


def port_porte() -> int:
    v = os.environ.get("S2B_PORT_IA", "")
    if v.isdigit() and 1024 <= int(v) <= 65535:
        return int(v)
    p = int(appareils.lire()["port"])
    return p + 3 if p + 3 <= 65535 else p - 3


async def _corps(request: Request) -> bytes:
    brut = bytearray()
    try:
        async with asyncio.timeout(CORPS_S):
            async for morceau in request.stream():
                brut += morceau
                if len(brut) > MAX_CORPS:
                    raise HTTPException(413, "Trop gros")
    except TimeoutError:
        raise HTTPException(408, "Trop long")
    return bytes(brut)


def _origine_connue(origine: str) -> bool:
    try:
        return urlsplit(origine).hostname in mes_ia.SERVICES
    except ValueError:  # illisible : pas l'une des leurs
        return False


def _entetes_faux(request: Request, msg) -> str:
    """Depuis 2026-07-28, l'entête HTTP répète la version, la méthode et le nom de l'outil : un écart est refusé. « » si tout va."""
    dit = request.headers.get("mcp-protocol-version", "")
    meta = mcp_local.version_moderne(msg.get("params")) if isinstance(msg, dict) else None
    if not meta:
        return "La version est dans l'entête, pas dans le message" if dit in mcp_local.MODERNES and not (isinstance(msg, dict) and msg.get("method") == "initialize") else ""
    nom = request.headers.get("mcp-name", "")
    if nom.startswith("=?base64?") and nom.endswith("?="):
        try:
            nom = base64.b64decode(nom[9:-2], validate=True).decode("utf-8")
        except ValueError:
            return "Mcp-Name illisible"
    if dit != meta[0]:
        return "MCP-Protocol-Version ne correspond pas au message"
    if request.headers.get("mcp-method", "") != msg.get("method"):
        return "Mcp-Method ne correspond pas au message"
    if msg.get("method") == "tools/call" and nom != msg["params"].get("name"):
        return "Mcp-Name ne correspond pas au message"
    return ""


def _visiteur(relaye: str) -> str:
    """Funnel ajoute l'adresse du visiteur en dernier; ce qui précède vient de lui et ne prouve rien. En IPv6, une maison a des
    milliards d'adresses : c'est son réseau (/64) qui compte."""
    brut = relaye.split(",")[-1].strip()[:60]
    try:
        ip = ipaddress.ip_address(brut)
    except ValueError:
        return "?"
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return str(ip) if ip.version == 4 else str(ipaddress.ip_network((int(ip), 64), strict=False).network_address)


def _champs(texte: str) -> dict[str, str]:
    """Un champ donné deux fois est refusé (norme OAuth)."""
    d = parse_qs(texte, keep_blank_values=True, max_num_fields=30)
    if any(len(v) != 1 for v in d.values()):
        raise ValueError("champ répété")
    return {k: v[0] for k, v in d.items()}


def _page(titre: str, corps: str, statut: int = 200, retour: str = "") -> HTMLResponse:
    cible = f" https://{urlsplit(retour).hostname}" if retour else ""
    return HTMLResponse(
        f'<!DOCTYPE html><html lang="{active()}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<meta name="color-scheme" content="dark"><meta name="robots" content="noindex"><title>{html.escape(titre)}</title><style>'
        "body{font:17px/1.55 system-ui,sans-serif;background:#05060f;color:#e8e8f4;margin:0 auto;padding:32px 24px;max-width:460px}"
        "h1{font-size:1.45em;line-height:1.25}label{display:block;margin:22px 0 6px;font-weight:600}"
        "input,button{font:inherit;width:100%;box-sizing:border-box;min-height:52px;border-radius:10px;padding:10px 14px}"
        "input{background:#11132a;color:inherit;border:1px solid #6a70a8;letter-spacing:.18em;text-align:center;text-transform:uppercase;font-size:1.3em}"
        "button{background:#9b7bff;color:#0b0b18;border:0;font-weight:700;margin-top:14px;cursor:pointer}"
        ".ko{color:#ff8f8f;font-weight:600}.petit{font-size:.88em;color:#b4b6d2}:focus-visible{outline:3px solid #fff;outline-offset:2px}"
        f"</style></head><body><main>{corps}</main></body></html>", status_code=statut, headers={
            **SANS_CACHE, "Content-Security-Policy": f"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'{cible}; "
                                                     "frame-ancestors 'none'; base-uri 'none'"})


def creer_app_porte(porte: "Porte") -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    # Aucune limite « en tout » : un inconnu pourrait l'atteindre exprès et fermer la porte à OWNER. Un faux jeton (256 bits)
    # reçoit toujours 401, jamais 429 : c'est sur un 401 que Claude et ChatGPT renouvellent leur accès.
    inscriptions = appareils.Limiteur(60, 600)        # par visiteur; rien n'est gardé
    appels = appareils.Limiteur(PAR_MINUTE, 60)       # par service
    ecritures = appareils.Limiteur(ECRITURES_PAR_HEURE, 3600)

    def base() -> str:
        return f"https://{mes_ia.hote_ouvert()}"

    def visiteur(request: Request) -> str:
        return _visiteur(request.headers.get("x-forwarded-for", ""))

    def defi(detail: str = "") -> JSONResponse:
        suite = f', error="invalid_token", error_description="{detail}"' if detail else ""
        return JSONResponse({"error": "invalid_token" if detail else "unauthorized"}, 401, headers={
            **SANS_CACHE, "WWW-Authenticate": f'Bearer resource_metadata="{base()}/.well-known/oauth-protected-resource/mcp", scope="cerveau"{suite}'})

    def erreur(code: str, statut: int = 400) -> JSONResponse:
        return JSONResponse({"error": code}, statut, headers=SANS_CACHE)

    @app.middleware("http")
    async def garde(request: Request, suite):
        ouverte, hote = mes_ia.hote_ouvert(), request.headers.get("host", "").lower()
        if not ouverte or hote not in (ouverte, f"{ouverte}:443"):
            return Response(status_code=404)  # fermée, ou une page Web qui viserait 127.0.0.1
        rep = await suite(request)
        rep.headers["X-Content-Type-Options"] = "nosniff"
        rep.headers["Referrer-Policy"] = "no-referrer"
        rep.headers["X-Frame-Options"] = "DENY"
        return rep

    # -------------------------------------------------------------- ce que les services lisent pour savoir comment se brancher
    @app.get("/.well-known/oauth-protected-resource")
    @app.get("/.well-known/oauth-protected-resource/mcp")
    def ressource():
        return {"resource": f"{base()}/mcp", "authorization_servers": [base()], "bearer_methods_supported": ["header"],
                "scopes_supported": ["cerveau"], "resource_name": "ReelCortex"}

    @app.get("/.well-known/oauth-authorization-server")
    def serveur_oauth():
        b = base()
        return {"issuer": b, "authorization_endpoint": f"{b}/oauth/entrer", "token_endpoint": f"{b}/oauth/jeton",
                "registration_endpoint": f"{b}/oauth/inscrire", "response_types_supported": ["code"],
                "grant_types_supported": ["authorization_code", "refresh_token"], "code_challenge_methods_supported": ["S256"],
                "token_endpoint_auth_methods_supported": ["none"], "scopes_supported": ["cerveau", "offline_access"],
                "authorization_response_iss_parameter_supported": True}

    @app.post("/oauth/inscrire")
    async def inscrire(request: Request):
        qui = visiteur(request)
        if not inscriptions.permis(qui):
            return erreur("temporarily_unavailable", 429)
        inscriptions.noter(qui)
        try:
            d = json.loads(await _corps(request))
            client = mes_ia.inscrire(d.get("redirect_uris") if isinstance(d, dict) else None)
        except mes_ia.Refuse as e:
            return erreur(e.code)
        except (ValueError, RecursionError):
            return erreur("invalid_client_metadata")
        retours = mes_ia.retours_de(client)
        return JSONResponse({"client_id": client, "client_id_issued_at": int(time.time()), "redirect_uris": retours,
                             "client_name": mes_ia.service_de(retours[0]), "token_endpoint_auth_method": "none",
                             "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"]}, 201, headers=SANS_CACHE)

    # -------------------------------------------------------------- la page où l'usager écrit le code de son ordinateur
    def demande(champs: dict) -> tuple[str, str]:
        """(service, adresse de retour) d'une demande en règle; sinon une page, jamais un renvoi vers une adresse douteuse."""
        retour = champs.get("redirect_uri", "")
        if retour not in mes_ia.retours_de(champs.get("client_id")):
            raise ValueError("client")
        if champs.get("response_type") != "code" or champs.get("code_challenge_method") != "S256" \
                or not 43 <= len(champs.get("code_challenge", "")) <= 128 or len(champs.get("state", "")) > 2000 \
                or champs.get("resource", f"{base()}/mcp").rstrip("/") not in (f"{base()}/mcp", base()):
            raise ValueError("demande")
        return mes_ia.service_de(retour), retour

    def refusee() -> HTMLResponse:
        return _page(t("Demande refusée"), f"<h1>{html.escape(t('Demande refusée'))}</h1><p>" + html.escape(t(
            "Cette page s'ouvre seulement à partir de Claude ou de ChatGPT, quand tu y ajoutes ton cerveau.")) + "</p>", 400)

    GARDES = ("response_type", "client_id", "redirect_uri", "code_challenge", "code_challenge_method", "state", "resource", "scope")

    def page_code(champs: dict, service: str, retour: str, faux: bool = False) -> HTMLResponse:
        caches = "".join(f'<input type="hidden" name="{k}" value="{html.escape(champs[k], quote=True)}">' for k in GARDES if k in champs)
        return _page(t("Brancher {0}", service), (
            f"<h1>{html.escape(t('Brancher {0} à ton cerveau', service))}</h1>"
            f"<p>{html.escape(t('{0} pourra chercher dans les sujets que tu as cochés dans ReelCortex, et y écrire seulement là où tu le permets.', service))}</p>"
            + (f'<p class="ko" role="alert">{html.escape(t("Ce code n’est pas le bon, ou il est expiré. Demande-en un neuf sur ton ordinateur."))}</p>' if faux else "")
            + f'<form method="post" action="/oauth/entrer">{caches}<label for="code">{html.escape(t("Code affiché sur ton ordinateur"))}</label>'
              '<input id="code" name="code" autocomplete="one-time-code" autocapitalize="characters" spellcheck="false" maxlength="12" required autofocus>'
              f'<button type="submit">{html.escape(t("Brancher"))}</button></form>'
              f'<p class="petit">{html.escape(t("Où le trouver : ReelCortex, Réglages, IA, « Brancher une IA ». Tu retourneras ensuite à {0}.", urlsplit(retour).hostname))}</p>'
              f'<p class="petit">{html.escape(t("Tu n’as rien demandé ? Ferme cette page."))}</p>'), 400 if faux else 200, retour)

    @app.get("/oauth/entrer")
    def entrer(request: Request):
        try:
            champs = _champs(request.url.query)
            service, retour = demande(champs)
        except ValueError:
            return refusee()
        return page_code(champs, service, retour)

    @app.post("/oauth/entrer")
    async def entrer_code(request: Request):
        try:
            champs = _champs((await _corps(request)).decode("utf-8"))
            service, retour = demande(champs)
        except ValueError:
            return refusee()
        qui = visiteur(request)
        if porte.branchement.epuise(qui):
            return _page(t("Trop d’essais"), f"<h1>{html.escape(t('Trop d’essais'))}</h1><p>{html.escape(t('Demande un nouveau code sur ton ordinateur, puis recommence.'))}</p>", 429)
        cerveau = porte.cerveau()
        if not porte.branchement.accepter(champs.get("code", ""), service, cerveau, qui):
            return page_code(champs, service, retour, faux=True)
        code = porte.branchement.autoriser(client=champs["client_id"], retour=retour, defi=champs["code_challenge"], service=service, cerveau=cerveau)
        rendu = {"code": code, **({"state": champs["state"]} if "state" in champs else {}), "iss": base()}
        return RedirectResponse(f"{retour}?{urlencode(rendu)}", 303, headers=SANS_CACHE)

    @app.post("/oauth/jeton")
    async def jeton(request: Request):
        try:
            c = _champs((await _corps(request)).decode("utf-8"))
            if c.get("grant_type") == "authorization_code":
                d = porte.branchement.echanger(c.get("code"), c.get("client_id"), c.get("redirect_uri"), c.get("code_verifier"))
            elif c.get("grant_type") == "refresh_token":
                d = mes_ia.renouveler(c.get("refresh_token"), c.get("client_id"))
            else:
                return erreur("unsupported_grant_type")
        except ValueError:
            return erreur("invalid_request")
        except mes_ia.Refuse as e:
            return erreur(e.code)
        return JSONResponse(d, headers=SANS_CACHE)

    # -------------------------------------------------------------- le connecteur
    @app.get("/mcp")
    @app.delete("/mcp")
    def pas_de_flux():
        return Response(status_code=405, headers={"Allow": "POST"})

    @app.post("/mcp")
    async def mcp(request: Request):
        origine = request.headers.get("origin")
        if origine and not _origine_connue(origine):
            return Response(status_code=403)
        auth = request.headers.get("authorization", "")
        jeton_ = auth[7:].strip() if auth[:7].lower() == "bearer " else ""
        s = mes_ia.verifier(jeton_) if jeton_ else None
        if not s:
            return defi("expired or unknown token" if jeton_ else "")
        if not appels.permis(s["id"]):
            return Response(status_code=429, headers={"Retry-After": "30"})
        appels.noter(s["id"])
        try:
            msg = json.loads(await _corps(request))
            json.dumps(msg, ensure_ascii=False, allow_nan=False).encode("utf-8")  # ni nombre infini ni demi-caractère : rien d'impossible à écrire
        except (ValueError, RecursionError):
            return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON illisible"}}, 400)
        if ecart := _entetes_faux(request, msg):
            return JSONResponse(mcp_local._erreur(msg.get("id") if isinstance(msg, dict) else None, -32020, ecart), 400)
        rep = await asyncio.to_thread(porte.repondre, s, msg, ecritures)
        if rep is None:
            return Response(status_code=202)
        moderne = isinstance(msg, dict) and mcp_local.version_moderne(msg.get("params"))
        return JSONResponse(rep, {-32601: 404, -32022: 400}.get((rep.get("error") or {}).get("code"), 200) if moderne else 200)

    app.add_middleware(SansPanne, ou="accès des IA")  # la dernière ajoutée est celle du dehors
    return app


class Porte:
    """Ouvre, ferme et surveille la porte. `cfg()` : le cerveau ouvert maintenant, ou None."""

    def __init__(self, cfg):
        self.cfg, self.branchement = cfg, mes_ia.Branchement()
        self._v = threading.RLock()
        self._serveur = self._fil = None
        self._port = 0  # le port où la porte écoute vraiment
        self._fin = threading.Event()
        self._veille: threading.Thread | None = None

    def cerveau(self) -> str:
        c = self.cfg()
        return identite_cerveau(c.cerveau) if c is not None else ""

    def repondre(self, service: dict, msg, ecritures) -> dict | None:
        c = self.cfg()
        params = msg.get("params") if isinstance(msg, dict) else None
        if isinstance(params, dict) and not isinstance(params.get("name", ""), str):
            return {"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32602, "message": "Nom d'outil illisible"}}
        if isinstance(params, dict) and msg.get("method") == "tools/call" and "id" in msg:
            dire = lambda x: {"jsonrpc": "2.0", "id": msg["id"], "result": mcp_local._texte({"refus": x}, erreur=True)}  # noqa: E731
            if c is None or identite_cerveau(c.cerveau) != service["cerveau"]:
                return dire("L'ordinateur est passé à un autre cerveau. L'accès au premier est en pause.")
            if params.get("name") in mcp_local.ECRIVENT:
                if not ecritures.permis(service["id"]):
                    return dire(f"Plus de {ECRITURES_PAR_HEURE} fiches écrites en une heure : attends un peu, ou demande à l'usager.")
                ecritures.noter(service["id"])
        rep = mcp_local.Serveur(c.cerveau if c else None, partage=mes_ia.partage, client=service["nom"], qui=service["id"]).traiter(msg)
        r = (rep or {}).get("result") or {"isError": True}
        if isinstance(params, dict) and params.get("name") in mcp_local.ECRIVENT and not r.get("isError") and r.get("resultType") != "input_required":
            mes_ia.noter_modification(service["id"])
            appareils.journaliser("ia_ecrit", "", f"{service['nom']} : {FAITS[params['name']]}")
        return rep

    # -------------------------------------------------------------- l'écouteur
    @property
    def ecoute(self) -> bool:
        return bool(self._serveur and self._fil and self._fil.is_alive() and self._serveur.started)

    def _ecouter(self, port: int) -> bool:
        import uvicorn

        if self.ecoute and self._port == port:
            return True
        self._taire()
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                if os.name != "nt":
                    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("127.0.0.1", port))
        except OSError:
            return False
        self._serveur = uvicorn.Server(uvicorn.Config(creer_app_porte(self), host="127.0.0.1", port=port, log_level="warning", access_log=False,
                                                      proxy_headers=False, server_header=False, lifespan="off", timeout_graceful_shutdown=2))
        self._fil = threading.Thread(target=self._serveur.run, name="s2b-porte-ia", daemon=True)
        self._fil.start()
        for _ in range(100):
            if self._serveur.started or not self._fil.is_alive():
                break
            time.sleep(0.05)
        self._port = port if self.ecoute else 0
        return self.ecoute

    def _taire(self) -> None:
        if self._serveur:
            self._serveur.should_exit = True
            self._fil.join(5)
            if self._fil.is_alive():
                self._serveur.force_exit = True
                self._fil.join(5)
        self._serveur = self._fil = None
        self._port = 0

    def _port_voulu(self) -> int:
        """Là où la porte écoute pour vrai; le port des réglages ne compte que pour une porte qui n'écoute pas."""
        return self._port if self.ecoute else port_porte()

    # -------------------------------------------------------------- ouvrir, fermer
    def etat(self, tailscale: bool = True) -> dict:
        """`a_retirer` : fermée, mais Tailscale n'a pas confirmé le retrait de l'adresse. `autre_public` : autre chose que
        ReelCortex est visible par Internet à l'adresse de cet ordinateur."""
        d, ici = mes_ia.lire(), self.cerveau()
        e = acces_distant.etat(self._port_voulu()) if tailscale else {}
        return {"voulue": d["actif"], "ouverte": d["actif"] and self.ecoute and e.get("funnel") is True,
                "adresse": f"https://{d['hote']}/mcp" if d["actif"] and d["hote"] else "",
                "installe": e.get("installe", False), "connecte": e.get("connecte", False), "occupe": bool(e.get("port_occupe")),
                "a_retirer": bool(d["relais"]) and not d["actif"], "autre_public": self._autre_public(e, d["relais"]),
                "lobes": ici in d["lobes"], "services": [{**s, "ici": s["cerveau"] == ici} for s in mes_ia.services()],
                "code": self.branchement.etat(ici)}

    @staticmethod
    def _autre_public(e: dict, relais: int) -> bool:
        invites = appareils.distance()["funnel"]
        return bool(e.get("public_autres") or e.get("public_ailleurs") or (e.get("public") and e.get("autre") and e.get("racine_port") not in {p for p in (relais, invites) if p}))

    def ouvrir(self) -> dict:
        """{ok, message, lien}. `lien` : la page de Tailscale à approuver la première fois."""
        with self._v:
            port = self._port_voulu()
            if mes_ia.lire()["relais"] not in (0, port):  # l'adresse d'une fois d'avant, sur un autre port
                self._retirer_relais()
            e = acces_distant.etat(port)
            if not e["installe"] or not e["connecte"] or not e["nom"]:
                return {"ok": False, "message": t("Tailscale n'est pas prêt sur cet ordinateur : installe-le ou ouvre-le, puis réessaie.")}
            if e["funnel"] is None:
                return {"ok": False, "message": t("État de Funnel inconnu : réessaie (Tailscale est-il ouvert ?).")}
            if e["port_occupe"]:
                return {"ok": False, "message": t("Une autre chose passe déjà par l'adresse Internet de cet ordinateur (peut-être l'accès de tes invités). Ferme-la d'abord : une seule à la fois.")}
            if not self._ecouter(port):
                return {"ok": False, "message": t("Port {0} déjà pris : ferme l'autre programme, puis réessaie.", port)}
            mes_ia.regler(actif=True, hote=e["nom"], relais=port)  # la trace avant la commande : retirée même si la suite échoue
            r = {"ok": True} if e["funnel"] else acces_distant.activer(port)
            apres = acces_distant.etat(port)
            if not r["ok"] or apres["funnel"] is not True or apres["port_occupe"]:
                self.fermer()
                return {"ok": False, "lien": r.get("lien", ""), "message": t("Tailscale demande ton accord une première fois : ouvre la page, accepte, puis reviens cliquer « Ouvrir ».")
                        if r.get("lien") else t("Tailscale n'a pas ouvert l'adresse. Réessaie dans une minute.")}
            appareils.journaliser("ia_porte", "", "porte des IA ouverte")
            self._surveiller()
            return {"ok": True, "message": t("C'est ouvert. Personne n'entre sans un code de ton ordinateur.")}

    def fermer(self) -> bool:
        """Vrai si le relais est parti pour vrai; sinon la veille réessaie. Les services restent connus : rouvrir suffit.
        `regler` vaut dès sa première ligne, en mémoire : plus rien ne répond, même si le disque refuse d'écrire."""
        with self._v:
            mes_ia.regler(actif=False)
            self.branchement.annuler()
            self._taire()
            fait = self._retirer_relais()
            appareils.journaliser("ia_porte", "", "porte des IA fermée" + ("" if fait else " — relais à retirer"))
            if not fait:
                self._surveiller()
            return fait

    def _retirer_relais(self) -> bool:
        """Seulement le nôtre, et la trace reste tant que son absence n'est pas confirmée."""
        port = mes_ia.lire()["relais"]
        if not port:
            return True
        if port != appareils.distance()["funnel"]:  # sinon il sert maintenant aux invités : à eux de le retirer
            if acces_distant.etat(port)["funnel"] is True:
                acces_distant.desactiver()
            if acces_distant.etat(port)["funnel"] is not False:
                return False
        mes_ia.regler(relais=0)
        return True

    def _surveiller(self) -> None:
        if self._veille and self._veille.is_alive():
            return
        self._fin = threading.Event()
        self._veille = threading.Thread(target=self._veiller, args=(self._fin,), name="s2b-porte-veille", daemon=True)
        self._veille.start()

    def _veiller(self, fin: threading.Event) -> None:
        """Tailscale redémarre, l'ordinateur sort de veille : la porte que l'usager a ouverte se remet en place. Fermée, elle
        reste surveillée tant que Tailscale n'a pas confirmé le retrait de l'adresse."""
        attente, normale, courte = ATTENTES
        while not fin.wait(attente):
            attente = normale
            try:
                with self._v:
                    d = mes_ia.lire()
                    if fin.is_set():
                        return
                    if not d["actif"]:
                        if self._retirer_relais():
                            self._veille = None
                            return
                        attente = courte
                        continue
                    port = self._port_voulu()
                    if d["relais"] not in (0, port) and not self._retirer_relais():
                        attente = courte
                        continue
                    e = acces_distant.etat(port)
                    if e["funnel"] is None or not e["connecte"]:
                        attente = courte
                    elif e["port_occupe"]:
                        appareils.journaliser("ia_porte", "", "autre chose est apparu sur l'adresse Internet : porte des IA fermée")
                        self.fermer()
                    elif self._ecouter(port):
                        if e["nom"] != d["hote"]:
                            mes_ia.regler(hote=e["nom"])
                        if not e["funnel"]:
                            mes_ia.regler(relais=port)
                            acces_distant.activer(port)
                    else:  # le port est encore pris (ReelCortex vient de redémarrer) : bientôt, pas dans une minute
                        attente = courte
            except Exception:  # noqa: BLE001 - réessayé au prochain tour
                pass

    def demarrer(self) -> None:
        """À l'ouverture de ReelCortex : la porte revient si l'usager l'avait ouverte; sinon un relais oublié est retiré."""
        try:
            d = mes_ia.lire()
        except OSError:  # réglages illisibles pour l'instant : la veille réessaie; d'ici là, rien n'écoute
            d = {"actif": True}
        if d["actif"] or d["relais"]:
            self._surveiller()

    def fin(self) -> None:
        """Fin du programme : plus rien derrière l'adresse, donc plus d'adresse. Le choix de l'usager est gardé."""
        try:
            self._fin.set()
            with self._v:
                self._taire()
                self._retirer_relais()
                mes_ia.enregistrer()
        except Exception:  # noqa: BLE001 - à la fermeture, ne jamais bloquer
            pass


def installer(app: FastAPI, cfg, csrf) -> Porte:
    """Les routes de l'écran (seulement sur cet ordinateur) et la porte elle-même."""
    from .reseau_local import a_la_fin

    porte = app.state.porte_ia = Porte(cfg)
    a_la_fin(app, porte.fin)
    r = APIRouter(prefix="/api/mes_ia", route_class=RouteSure)
    action = [Depends(csrf)]

    @r.get("")
    def voir(vite: bool = False):
        return porte.etat(tailscale=not vite)

    @r.post("/ouvrir", dependencies=action)
    def ouvrir():
        d = porte.ouvrir()
        return {**d, "etat": porte.etat()}

    @r.post("/fermer", dependencies=action)
    def fermer():
        return {"ok": porte.fermer(), "etat": porte.etat()}

    @r.post("/code", dependencies=action)
    def code():
        if not porte.ecoute:
            raise HTTPException(409, t("Ouvre d'abord l'accès à distance."))
        if not porte.cerveau():
            raise HTTPException(409, t("Ouvre d'abord un cerveau."))
        return porte.branchement.nouveau(porte.cerveau())

    @r.post("/annuler_code", dependencies=action)
    def annuler_code():
        porte.branchement.annuler()
        return porte.branchement.etat(porte.cerveau())

    @r.post("/retirer", dependencies=action)
    async def retirer(request: Request):
        if not mes_ia.retirer(str((await request.json()).get("id", ""))[:20]):
            raise HTTPException(404, t("Cet accès n'existe plus."))
        return porte.etat()

    @r.post("/lobes", dependencies=action)
    async def lobes(request: Request):
        mes_ia.montrer_lobes(porte.cerveau(), (await request.json()).get("oui") is True)
        return porte.etat(tailscale=False)

    app.include_router(r)
    porte.demarrer()
    return porte
