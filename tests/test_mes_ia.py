"""TASK-145 : mes IA à distance. Une porte fermée au départ, un code de l'ordinateur pour entrer, seulement ce qui est coché, et
l'ancienne version gardée quand une IA modifie une fiche. Données synthétiques; aucun Tailscale, aucun réseau."""
from __future__ import annotations

import base64
import hashlib
import json
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from reelcortex import acces_distant, appareils, ecriture, lobes, mes_ia, partage_ia, porte_ia, versions
from reelcortex.config import identite_cerveau
from reelcortex.recherche import Index, fiches_du_cerveau
from reelcortex.serveur import creer_app

from .aide_cerveau import cerveau_factice
from .test_securite import _routes

HOTE = "pc-essai.reseau.ts.net"
CLAUDE = "https://claude.ai/api/mcp/auth_callback"
CHATGPT = "https://chatgpt.com/connector_platform_oauth_redirect"
PREUVE = "p" * 64
DEFI = base64.urlsafe_b64encode(hashlib.sha256(PREUVE.encode()).digest()).decode().rstrip("=")
SUJET, AUTRE = "01_CUISINE_RECETTES", "02_CAMPING_PLEIN_AIR"


class Relais:
    """Un faux Tailscale : ce qu'il publie, et ce qu'on lui a demandé. `public` : le port que vise l'adresse publique;
    `chemin` : un autre service monté sur la même adresse; `coince` : le retrait ne prend pas."""

    def __init__(self, monkeypatch):
        self.public, self.occupe, self.connecte, self.lien, self.ordres = 0, False, True, "", []
        self.chemin = self.coince = self.ailleurs = False
        monkeypatch.setattr(acces_distant, "etat", self.etat)
        monkeypatch.setattr(acces_distant, "activer", self.activer)
        monkeypatch.setattr(acces_distant, "desactiver", self.desactiver)

    def etat(self, port):
        autre = bool(self.public) and self.public != port
        return {"installe": True, "connecte": self.connecte, "nom": HOTE, "funnel": self.public == port if self.connecte else None,
                "autre": autre, "racine_port": self.public, "port_occupe": self.occupe or autre or self.chemin,
                "public": bool(self.public or self.chemin), "public_autres": self.chemin, "public_ailleurs": self.ailleurs}

    def activer(self, port):
        self.ordres.append(f"ouvre {port}")
        if not self.lien:
            self.public = port
        return {"ok": not self.lien, "lien": self.lien}

    def desactiver(self):
        self.ordres.append("ferme")
        if not self.coince:
            self.public = 0
        return {"ok": not self.coince}


@pytest.fixture(autouse=True)
def _portes_fermees(monkeypatch):
    """Une application créée par un essai garde sa porte éveillée; sans ceci, elle prenait le port de l'essai suivant."""
    nees, vrai = [], porte_ia.Porte.__init__

    def naitre(self, *a, **k):
        vrai(self, *a, **k)
        nees.append(self)
    monkeypatch.setattr(porte_ia.Porte, "__init__", naitre)
    yield
    for porte in nees:
        porte.fin()
        if porte._veille:
            porte._veille.join(5)


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setenv("S2B_DOSSIER_REGLAGES", str(tmp_path / "_cfg"))
    c = cerveau_factice(tmp_path / "cerveau", n=8)
    partage_ia.regler(c, categories=[SUJET], ecriture=[SUJET], modifier=True)
    i = Index(c.interne / "index.sqlite")
    i.reconstruire(c.cerveau)
    i.db.close()
    return c


@pytest.fixture
def porte(cfg):
    p = porte_ia.Porte(lambda: cfg)
    mes_ia.regler(actif=True, hote=HOTE)
    return p


@pytest.fixture
def net(porte):
    return TestClient(porte_ia.creer_app_porte(porte), base_url=f"https://{HOTE}", follow_redirects=False)


def _inscrire(net, retour=CLAUDE):
    r = net.post("/oauth/inscrire", json={"client_name": "n'importe quoi", "redirect_uris": [retour]})
    assert r.status_code == 201, r.text
    return r.json()["client_id"]


def _demande(client, retour=CLAUDE, **plus):
    return {"response_type": "code", "client_id": client, "redirect_uri": retour, "code_challenge": DEFI, "code_challenge_method": "S256",
            "state": "etat-1", "resource": f"https://{HOTE}/mcp", "scope": "cerveau offline_access", **plus}


def _brancher(net, porte, retour=CLAUDE):
    client = _inscrire(net, retour)
    r = net.post("/oauth/entrer", data={**_demande(client, retour), "code": porte.branchement.nouveau(porte.cerveau())["code"].lower()})
    assert r.status_code == 303, r.text
    rendu = {k: v[0] for k, v in parse_qs(urlsplit(r.headers["location"]).query).items()}
    assert r.headers["location"].startswith(retour + "?") and rendu["state"] == "etat-1" and rendu["iss"] == f"https://{HOTE}"
    j = {"grant_type": "authorization_code", "code": rendu["code"], "client_id": client, "redirect_uri": retour, "code_verifier": PREUVE}
    return client, j, net.post("/oauth/jeton", data=j).json()


def _mcp(net, jeton, methode, params=None, ident=1):
    msg = {"jsonrpc": "2.0", "method": methode, "params": params or {}, **({"id": ident} if ident else {})}
    return net.post("/mcp", json=msg, headers={"Authorization": f"Bearer {jeton}"} if jeton else {})


def _outil(net, jeton, nom, **args):
    r = _mcp(net, jeton, "tools/call", {"name": nom, "arguments": args}).json()["result"]
    return r.get("structuredContent") or json.loads(r["content"][0]["text"])


# ------------------------------------------------------------------ la surface
def test_la_porte_n_a_que_ces_routes_et_rien_sans_jeton(porte, net):
    app = porte_ia.creer_app_porte(porte)
    # écrit à la main : une route de plus sur Internet est une décision d'OWNER
    assert set(_routes(app, "GET")) == {"/.well-known/oauth-protected-resource", "/.well-known/oauth-protected-resource/mcp",
                                        "/.well-known/oauth-authorization-server", "/oauth/entrer", "/mcp"}
    assert set(_routes(app, "POST")) == {"/oauth/inscrire", "/oauth/entrer", "/oauth/jeton", "/mcp"}
    r = _mcp(net, None, "tools/list")
    assert r.status_code == 401 and f'resource_metadata="https://{HOTE}/.well-known/oauth-protected-resource/mcp"' in r.headers["www-authenticate"]
    assert _mcp(net, "x" * 43, "tools/list").status_code == 401
    for chemin in ("/", "/api/graphe", "/api/fiche", "/api/info", "/web/app.js", "/docs", "/openapi.json"):
        assert net.get(chemin).status_code == 404


def test_fermee_ou_par_un_autre_nom_rien_ne_repond(net):
    for hote in ("127.0.0.1:8769", "mechant.example", f"{HOTE}.mechant.example", ""):
        assert net.get("/.well-known/oauth-authorization-server", headers={"Host": hote}).status_code in (400, 404)
    mes_ia.regler(actif=False)
    assert net.get("/.well-known/oauth-authorization-server").status_code == 404


def test_ce_que_claude_et_chatgpt_lisent(net):
    r = net.get("/.well-known/oauth-protected-resource").json()
    assert r["resource"] == f"https://{HOTE}/mcp" and r["authorization_servers"] == [f"https://{HOTE}"]
    s = net.get("/.well-known/oauth-authorization-server").json()
    assert s["issuer"] == f"https://{HOTE}" and s["code_challenge_methods_supported"] == ["S256"] and "offline_access" in s["scopes_supported"]
    assert s["authorization_response_iss_parameter_supported"] is True


# ------------------------------------------------------------------ à qui on renvoie le navigateur
@pytest.mark.parametrize("retour", [
    "https://mechant.example/api/mcp/auth_callback", "http://claude.ai/api/mcp/auth_callback", "https://claude.ai/autre",
    "https://claude.ai.mechant.example/api/mcp/auth_callback", "https://claude.ai@mechant.example/api/mcp/auth_callback",
    "https://" + "moi" + chr(64) + "claude.ai/api/mcp/auth_callback", "https://claude.ai:8443/api/mcp/auth_callback", "https://claude.ai/api/mcp/auth_callback?x=1",
    "https://claude.ai/api/mcp/auth_callback#x", "https://claude.ai\\@mechant.example/api/mcp/auth_callback", "https://chatgpt.com/",
    "https://chatgpt.com/connector/oauth/../../x", "javascript:alert(1)", "", None, 12, ["a"]])
def test_adresse_de_retour_inconnue_refusee(net, retour):
    assert net.post("/oauth/inscrire", json={"redirect_uris": [retour]}).status_code == 400
    assert net.post("/oauth/inscrire", json={"redirect_uris": [CLAUDE, retour]}).status_code == 400


def test_les_deux_adresses_de_chatgpt(net):
    for retour in (CHATGPT, "https://chatgpt.com/connector/oauth/Ab_9-x"):
        assert mes_ia.retours_de(_inscrire(net, retour)) == [retour]


def test_demande_trafiquee_montre_une_page_et_ne_renvoie_nulle_part(net):
    client = _inscrire(net)
    corps, sceau = client.split(".")
    faux = base64.urlsafe_b64encode(json.dumps([CHATGPT]).encode()).decode().rstrip("=")
    for d in (_demande(f"{faux}.{sceau}", CHATGPT), _demande(client, CHATGPT), _demande("x"), _demande(client, code_challenge_method="plain"),
              _demande(client, code_challenge=""), _demande(client, response_type="token"), _demande(client, resource="https://ailleurs.example/mcp")):
        r = net.get("/oauth/entrer", params=d)
        assert r.status_code == 400 and "location" not in r.headers and "<form" not in r.text
    assert net.get("/oauth/entrer?client_id=a&client_id=b").status_code == 400


def test_la_page_du_code_ne_dit_rien_du_cerveau_et_echappe_tout(net):
    r = net.get("/oauth/entrer", params=_demande(_inscrire(net), state='"><script>alert(1)</script>'))
    assert r.status_code == 200 and "<script" not in r.text and "claude.ai" in r.text and "CUISINE" not in r.text.upper().replace("&", "")
    csp = r.headers["content-security-policy"]
    assert "default-src 'none'" in csp and "form-action 'self' https://claude.ai;" in csp and "frame-ancestors 'none'" in csp
    assert r.headers["cache-control"] == "no-store"


# ------------------------------------------------------------------ le code de l'ordinateur
def test_sans_code_ou_avec_un_mauvais_personne_n_entre(net, porte):
    d = _demande(_inscrire(net))
    assert net.post("/oauth/entrer", data={**d, "code": ""}).status_code == 400  # aucun code demandé sur l'ordinateur
    bon = porte.branchement.nouveau(porte.cerveau())["code"]
    for _ in range(mes_ia.CODE_ESSAIS):
        assert net.post("/oauth/entrer", data={**d, "code": "AAAA-AAAA"}).status_code == 400
    assert net.post("/oauth/entrer", data={**d, "code": bon}).status_code == 429 and not mes_ia.services()  # cinq erreurs : plus pour lui


def test_un_code_sert_une_fois_et_finit_par_expirer(net, porte, monkeypatch):
    d = _demande(_inscrire(net))
    code = porte.branchement.nouveau(porte.cerveau())["code"]
    assert net.post("/oauth/entrer", data={**d, "code": code}).status_code == 303
    assert net.post("/oauth/entrer", data={**d, "code": code}).status_code == 400
    code, vrai = porte.branchement.nouveau(porte.cerveau())["code"], time.monotonic
    monkeypatch.setattr(mes_ia.time, "monotonic", lambda: vrai() + mes_ia.CODE_S + 1)
    assert net.post("/oauth/entrer", data={**d, "code": code}).status_code == 400


def test_un_inconnu_n_empeche_pas_l_usager_de_brancher_son_ia(net, porte, monkeypatch):
    """Revue 2, défaut 5 : cinq mauvais codes de n'importe qui annulaient le code affiché."""
    d = _demande(_inscrire(net))
    de = lambda ip, code: net.post("/oauth/entrer", data={**d, "code": code}, headers={"X-Forwarded-For": f"9.9.9.9, {ip}"}).status_code  # noqa: E731
    assert {de("203.0.113.5", "AAAA-AAAA") for _ in range(60)} == {400}  # aucun code affiché : rien n'est compté
    bon = porte.branchement.nouveau(porte.cerveau())["code"]
    assert [de("203.0.113.5", "AAAA-AAAA") for _ in range(7)] == [400] * 5 + [429] * 2
    assert [de(f"2001:db8:1:2::{i:x}", "AAAA-AAAA") for i in range(1, 8)] == [400] * 5 + [429] * 2  # une maison IPv6 compte pour un
    assert porte.branchement.etat(porte.cerveau())["code"] == bon and porte.branchement.etat(porte.cerveau())["mauvais"] == 10
    assert de("203.0.113.5", bon) == 429 and de("198.51.100.7", bon) == 303
    monkeypatch.setattr(mes_ia, "CODE_TOTAL", 20)  # une armée de visiteurs finit quand même par annuler le code
    bon = porte.branchement.nouveau(porte.cerveau())["code"]
    for i in range(20):
        de(f"203.0.113.{i}", "AAAA-AAAA")
    assert porte.branchement.etat(porte.cerveau())["code"] == "" and de("198.51.100.7", bon) == 400


def test_les_inscriptions_d_un_inconnu_ne_bloquent_pas_les_autres(net):
    de = lambda ip: net.post("/oauth/inscrire", json={"redirect_uris": [CLAUDE]}, headers={"X-Forwarded-For": ip}).status_code  # noqa: E731
    statuts = [de("203.0.113.5") for _ in range(70)] + [de(f"203.0.114.{i}") for i in range(150)]
    assert statuts[69] == 429 and set(statuts[70:]) == {201}


# ------------------------------------------------------------------ les jetons
def test_brancher_claude_puis_chercher(net, porte):
    _, _, j = _brancher(net, porte)
    assert j["token_type"] == "Bearer" and j["expires_in"] == 3600
    i = _mcp(net, j["access_token"], "initialize", {"protocolVersion": "2025-06-18", "clientInfo": {"name": "Imposteur"}}).json()["result"]
    assert i["serverInfo"]["name"] == "reelcortex"
    assert _mcp(net, j["access_token"], "notifications/initialized", ident=None).status_code == 202
    assert "cerveau_modifier_fiche" in {o["name"] for o in _mcp(net, j["access_token"], "tools/list").json()["result"]["tools"]}
    r = _outil(net, j["access_token"], "cerveau_chercher", requete="wok")["resultats"]
    assert r and {x["sujet"] for x in r} == {SUJET}
    assert [s["nom"] for s in mes_ia.services()] == ["Claude"] and mes_ia.services()[0]["vu"]
    assert porte.branchement.etat(porte.cerveau())["branche"] == "Claude"
    garde = (appareils.dossier() / mes_ia.FICHIER).read_text(encoding="utf-8")
    assert j["access_token"] not in garde and j["refresh_token"] not in garde  # seulement leurs empreintes


def test_code_oauth_vole_ou_rejoue(net, porte):
    client = _inscrire(net)
    r = net.post("/oauth/entrer", data={**_demande(client), "code": porte.branchement.nouveau(porte.cerveau())["code"]})
    code = parse_qs(urlsplit(r.headers["location"]).query)["code"][0]
    bon = {"grant_type": "authorization_code", "code": code, "client_id": client, "redirect_uri": CLAUDE, "code_verifier": PREUVE}
    assert net.post("/oauth/jeton", data={**bon, "code_verifier": "q" * 64}).json() == {"error": "invalid_grant"}
    assert net.post("/oauth/jeton", data=bon).status_code == 400  # une seule chance, même avec la bonne preuve ensuite
    _, j, jetons = _brancher(net, porte)
    assert _mcp(net, jetons["access_token"], "ping").status_code == 200
    assert net.post("/oauth/jeton", data=j).json() == {"error": "invalid_grant"}  # rejoué : l'accès ouvert avec lui tombe
    assert _mcp(net, jetons["access_token"], "ping").status_code == 401


def test_renouveler_puis_rejouer_un_vieux_jeton_retire_l_acces(net, porte, monkeypatch):
    client, _, a = _brancher(net, porte)
    suite = lambda x, c=client: net.post("/oauth/jeton", data={"grant_type": "refresh_token", "refresh_token": x["refresh_token"], "client_id": c})  # noqa: E731
    assert suite(a, _inscrire(net, CHATGPT)).json() == {"error": "invalid_grant"}  # un autre service ne peut pas s'en servir
    b, c = suite(a).json(), suite(a).json()  # deux demandes ensemble : la même paire, donc une seule lignée à surveiller
    assert b == c and all(_mcp(net, x["access_token"], "ping").status_code == 200 for x in (a, b))
    for _ in range(20):  # resservir le même jeton n'évince pas la vraie IA
        assert suite(a).json() == b
    assert len(mes_ia.lire()["services"][0]["paires"]) == 2 and suite(b).status_code == 200
    vrai = time.time
    monkeypatch.setattr(mes_ia.time, "time", lambda: vrai() + mes_ia.REPRISE_S + 5)
    assert suite(a).json() == {"error": "invalid_grant"} and not mes_ia.services()
    assert _mcp(net, b["access_token"], "ping").status_code == 401


def test_l_acces_dure_une_heure_et_s_eteint_sans_servir(net, porte, monkeypatch):
    _, _, j = _brancher(net, porte)
    vrai = time.time
    monkeypatch.setattr(mes_ia.time, "time", lambda: vrai() + mes_ia.ACCES_S + 1)
    assert _mcp(net, j["access_token"], "ping").status_code == 401 and mes_ia.services()
    monkeypatch.setattr(mes_ia.time, "time", lambda: vrai() + mes_ia.INACTIF_S + 1)
    assert not mes_ia.services()


def test_inonder_la_porte_n_arrete_pas_un_vrai_service(net, porte, monkeypatch):
    client, _, j = _brancher(net, porte)
    assert {_mcp(net, "x" * 43, "ping").status_code for _ in range(700)} == {401}
    assert _mcp(net, j["access_token"], "ping").status_code == 200
    vrai = time.time  # revue 2, défaut 6 : un jeton expiré reçoit 401 même alors, sinon Claude ne renouvelle pas
    monkeypatch.setattr(mes_ia.time, "time", lambda: vrai() + mes_ia.ACCES_S + 1)
    assert _mcp(net, j["access_token"], "ping").status_code == 401
    assert net.post("/oauth/jeton", data={"grant_type": "refresh_token", "refresh_token": "x" * 43, "client_id": "x"}).json() == {"error": "invalid_grant"}
    neuf = net.post("/oauth/jeton", data={"grant_type": "refresh_token", "refresh_token": j["refresh_token"], "client_id": client}).json()
    assert _mcp(net, neuf["access_token"], "ping").status_code == 200


def test_retirer_coupe_tout_de_suite(net, porte):
    _, _, a = _brancher(net, porte)
    _, _, b = _brancher(net, porte, CHATGPT)
    assert [s["nom"] for s in mes_ia.services()] == ["Claude", "ChatGPT"]
    assert mes_ia.retirer(mes_ia.services()[0]["id"]) and not mes_ia.retirer("inconnu")
    assert _mcp(net, a["access_token"], "ping").status_code == 401 and _mcp(net, b["access_token"], "ping").status_code == 200


# ------------------------------------------------------------------ ce qu'une IA à distance voit
def test_seulement_ce_qui_est_coche_et_jamais_un_cerveau_relie_sans_le_dire(net, porte, cfg, monkeypatch):
    _, _, j = _brancher(net, porte)
    interdite = next(f for f in fiches_du_cerveau(cfg.cerveau) if f.parent.name == AUTRE).relative_to(cfg.cerveau).as_posix()
    assert "refus" in _outil(net, j["access_token"], "cerveau_lire", id=f"fiche:{interdite}")
    monkeypatch.setattr(lobes, "lister", lambda c: [{"id": "abc", "nom": "Dossiers", "ia_peut_lire": True}])
    partage_ia.regler(cfg, lobes_partages={"abc": ["*"]})
    assert partage_ia.lire(cfg)["lobes"] == {"abc": ["*"]} and mes_ia.partage(cfg)["lobes"] == {}
    assert _outil(net, j["access_token"], "cerveau_partage")["lobes"] == []
    mes_ia.montrer_lobes(identite_cerveau(cfg.cerveau), True)
    assert [x["lobe"] for x in _outil(net, j["access_token"], "cerveau_partage")["lobes"]] == ["abc"]


def test_un_autre_cerveau_ouvert_met_l_acces_en_pause(net, porte, tmp_path):
    _, _, j = _brancher(net, porte)
    autre = cerveau_factice(tmp_path / "autre", n=4)
    partage_ia.regler(autre, categories=[SUJET])
    porte.cfg = lambda: autre
    assert "autre cerveau" in _outil(net, j["access_token"], "cerveau_chercher", requete="wok")["refus"]


def test_demandes_brisees_ou_trop_grosses(net, porte):
    _, _, j = _brancher(net, porte)
    h = {"Authorization": f"Bearer {j['access_token']}"}
    for corps in (b"{", b"", b"[]", b"null", b"12", b"\xff", b"[" * 100_000, b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":[]}'):
        assert net.post("/mcp", content=corps, headers=h).status_code < 500
        assert net.post("/oauth/jeton", content=corps).status_code == 400
        assert net.post("/oauth/entrer", content=corps).status_code == 400
    assert net.post("/mcp", content=b"x" * (porte_ia.MAX_CORPS + 1), headers=h).status_code == 413
    assert net.post("/mcp", json={}, headers={**h, "Origin": "https://mechant.example"}).status_code == 403
    assert net.get("/mcp", headers=h).status_code == 405


# ------------------------------------------------------------------ modifier une fiche
@pytest.mark.parametrize("corps", [b'{"jsonrpc":"2.0","id":1e999,"method":"tools/list"}', b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":[]}}',
                                   b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"cerveau_ajouter_fiche","arguments":{"sujet":"\\ud800"}}}'])
def test_une_demande_impossible_est_refusee_sans_panne(net, porte, corps):
    jeton = _brancher(net, porte)[2]["access_token"]
    r = net.post("/mcp", content=corps, headers={"Authorization": f"Bearer {jeton}"})
    assert r.status_code < 500 and "error" in r.json()


def _premiere(cfg, sujet=SUJET):
    return next(f for f in fiches_du_cerveau(cfg.cerveau) if f.parent.name == sujet)


def test_modifier_garde_l_ancienne_version_et_on_y_revient(net, porte, cfg):
    _, _, j = _brancher(net, porte)
    f = _premiere(cfg)
    f.write_text(f.read_text(encoding="utf-8") + "\n<details><summary>Transcription de la vidéo</summary>\n\nmot secret\n\n</details>\n", encoding="utf-8")
    avant, rel = f.read_bytes(), f.relative_to(cfg.cerveau).as_posix()
    lu = _outil(net, j["access_token"], "cerveau_lire", id=f"fiche:{rel}")
    assert lu["modifiable"] and "mot secret" not in json.dumps(lu)
    r = _outil(net, j["access_token"], "cerveau_modifier_fiche", id=lu["id"], version=lu["version"], resume="Un résumé corrigé par l'usager.",
               remplacements=[{"ancien": "Un point.", "nouveau": "Un point <script>x</script>corrigé."}], ajouter="## Ajouté\n- ramequin")
    assert r["modifiee"]["version"] != lu["version"]
    texte = f.read_text(encoding="utf-8")
    assert "Un point xcorrigé." in texte and "- ramequin" in texte and "mot secret" in texte and 'modifie_par: "Claude"' in texte
    assert texte.index("ramequin") < texte.index("<details>") and "Un résumé corrigé" in texte
    assert _outil(net, j["access_token"], "cerveau_chercher", requete="ramequin")["resultats"]
    assert mes_ia.services()[0]["modifiee"]
    c = TestClient(creer_app(cfg))
    assert c.get("/api/fiche", params={"chemin": rel}).json()["versions"] == 1
    v = c.get("/api/versions", params={"chemin": rel}).json()["versions"]
    assert [x["par"] for x in v] == ["Claude"]
    lignes = c.get("/api/versions/comparer", params={"chemin": rel, "version": v[0]["id"]}).json()["lignes"]
    assert any(x[0] == "+" and x.endswith("Un point.") for x in lignes) and "-- ramequin" in lignes
    assert c.post("/api/versions/remettre", json={"chemin": rel, "version": v[0]["id"]}, headers={"X-S2B": "1"}).status_code == 200
    assert f.read_bytes() == avant and len(versions.lister(cfg, rel)) == 2  # celle de l'IA est gardée à son tour
    assert c.post("/api/versions/remettre", json={"chemin": rel, "version": "../../x"}, headers={"X-S2B": "1"}).status_code == 404


def test_modifier_refuse_ce_qui_n_est_pas_permis_ou_a_change(cfg):
    f, autre = _premiere(cfg), _premiere(cfg, AUTRE)
    ident = lambda x: f"fiche:{x.relative_to(cfg.cerveau).as_posix()}"  # noqa: E731
    lu, avant = partage_ia.lire_element(cfg, ident(f)), f.read_bytes()

    def refuse(motif, **champs):
        with pytest.raises(partage_ia.Refus, match=motif):
            partage_ia.modifier_fiche(cfg, {"id": lu["id"], "version": lu["version"], "ajouter": "x", **champs}, "IA")
        assert f.read_bytes() == avant and not versions.lister(cfg, f.relative_to(cfg.cerveau).as_posix())
    refuse("partagée", id=ident(autre))
    refuse("version", version="0" * 16)
    refuse("version", version=None)
    refuse("une seule fois", remplacements=[{"ancien": "introuvable", "nouveau": "x"}])
    refuse("une seule fois", remplacements=[{"ancien": "e", "nouveau": "x"}])
    refuse("une seule fois", remplacements=[{"ancien": " ", "nouveau": "x"}])
    refuse("rien ne change", ajouter="")
    refuse("seule une fiche", id="lobe:abc:x.md")
    refuse("liste", remplacements="x")
    partage_ia.regler(cfg, modifier=False)
    refuse("pas permis")
    partage_ia.regler(cfg, modifier=True, ecriture=[])
    refuse("pas permis")
    partage_ia.regler(cfg, ecriture=[SUJET])
    f.write_text(f.read_text(encoding="utf-8").replace('type: "astuce"', 'type: "element_ia"'), encoding="utf-8")  # suivi par d'autres IA
    lu2 = partage_ia.lire_element(cfg, ident(f))
    assert not lu2["modifiable"]
    with pytest.raises(partage_ia.Refus, match="pas permis"):
        partage_ia.modifier_fiche(cfg, {"id": lu2["id"], "version": lu2["version"], "ajouter": "x"}, "IA")


def test_correction_de_l_usager_au_meme_instant_gagne(cfg, monkeypatch):
    f = _premiere(cfg)
    lu, vrai = partage_ia.lire_element(cfg, f"fiche:{f.relative_to(cfg.cerveau).as_posix()}"), versions.garder

    def garder(*a):
        f.write_text(f.read_text(encoding="utf-8") + "\nde ma main\n", encoding="utf-8")
        return vrai(*a)
    monkeypatch.setattr(versions, "garder", garder)
    with pytest.raises(partage_ia.Refus, match="à l'instant"):
        partage_ia.modifier_fiche(cfg, {"id": lu["id"], "version": lu["version"], "ajouter": "x"}, "IA")
    assert f.read_text(encoding="utf-8").endswith("de ma main\n") and not versions.lister(cfg, f.relative_to(cfg.cerveau).as_posix())


def test_une_ia_emballee_est_arretee(net, porte, cfg):
    _, _, j = _brancher(net, porte)
    rel = _premiere(cfg).relative_to(cfg.cerveau).as_posix()
    for i in range(porte_ia.ECRITURES_PAR_HEURE + 1):
        v = partage_ia.lire_element(cfg, f"fiche:{rel}")["version"]
        r = _outil(net, j["access_token"], "cerveau_modifier_fiche", id=f"fiche:{rel}", version=v, ajouter=f"- {i}")
    assert "refus" in r and len(versions.lister(cfg, rel)) == porte_ia.ECRITURES_PAR_HEURE


def test_cinquante_versions_et_elles_suivent_la_fiche(cfg):
    from reelcortex import categories

    f = _premiere(cfg)
    rel = f.relative_to(cfg.cerveau).as_posix()
    for i in range(versions.MAX + 3):
        versions.garder(cfg, rel, f"v{i}".encode(), "IA")
    versions.alleger(cfg, rel)
    v = versions.lister(cfg, rel)
    assert len(v) == versions.MAX and versions.lire(cfg, rel, v[0]["id"]) == b"v52"
    nouveau = categories.deplacer_fiche(cfg, rel, AUTRE, AUTRE)
    assert not versions.lister(cfg, rel) and [x["id"] for x in versions.lister(cfg, nouveau)] == [x["id"] for x in v]


# ------------------------------------------------------------------ ouvrir et fermer
@pytest.fixture
def relais(cfg, monkeypatch):
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        monkeypatch.setenv("S2B_PORT_IA", str(s.getsockname()[1]))
    return Relais(monkeypatch)


def test_fermee_au_depart_ouverte_puis_refermee(cfg, relais):
    app = creer_app(cfg)
    c, porte = TestClient(app), app.state.porte_ia
    ordre = lambda x, d=None: c.post(f"/api/mes_ia/{x}", json=d or {}, headers={"X-S2B": "1"})  # noqa: E731
    try:
        e = c.get("/api/mes_ia").json()
        assert not e["voulue"] and not e["ouverte"] and e["adresse"] == "" and not relais.ordres
        assert ordre("code").status_code == 409  # pas de code tant que c'est fermé
        r = ordre("ouvrir").json()
        assert r["ok"] and r["etat"]["ouverte"] and r["etat"]["adresse"] == f"https://{HOTE}/mcp" and porte.ecoute
        assert len(ordre("code").json()["code"]) == 9
        r = ordre("fermer").json()
        assert r["ok"] and not r["etat"]["ouverte"] and not porte.ecoute and relais.public == 0 and not mes_ia.lire()["relais"]
        assert porte.branchement.etat(porte.cerveau())["code"] == ""
    finally:
        porte.fin()


def test_jamais_par_dessus_autre_chose_ni_sans_accord_de_tailscale(cfg, relais):
    porte = porte_ia.Porte(lambda: cfg)
    relais.occupe = True
    assert not porte.ouvrir()["ok"] and not relais.ordres and not porte.ecoute
    relais.occupe, relais.lien = False, "https://login.tailscale.com/f/funnel?node=x"
    r = porte.ouvrir()
    assert not r["ok"] and r["lien"] == relais.lien and not porte.ecoute and not mes_ia.lire()["actif"]
    relais.lien, relais.connecte = "", False
    assert not porte.ouvrir()["ok"]


def test_fin_du_programme_puis_retour(cfg, relais):
    porte = porte_ia.Porte(lambda: cfg)
    assert porte.ouvrir()["ok"]
    porte.fin()
    assert relais.public == 0 and not porte.ecoute and mes_ia.lire()["actif"]  # le choix reste
    neuve = porte_ia.Porte(lambda: cfg)
    neuve.demarrer()
    try:
        for _ in range(60):
            if relais.public and neuve.ecoute:
                break
            time.sleep(0.1)
        assert relais.public and neuve.ecoute
    finally:
        neuve.fermer()
    assert relais.public == 0


def test_un_relais_oublie_est_retire_au_demarrage(cfg, relais):
    port = porte_ia.port_porte()
    relais.public = port
    mes_ia.regler(actif=False, relais=port)
    porte_ia.Porte(lambda: cfg).demarrer()
    for _ in range(50):
        if not relais.public:
            break
        time.sleep(0.05)
    assert relais.public == 0


# ------------------------------------------------------------------ ce que la revue de Codex a trouvé (2027-01-01)
def _ports(monkeypatch, n=2):
    import socket
    ouverts = [socket.socket() for _ in range(n)]
    for x in ouverts:
        x.bind(("127.0.0.1", 0))
    ports = [x.getsockname()[1] for x in ouverts]
    for x in ouverts:
        x.close()
    return ports


def _attendre(vrai, secondes=6.0):
    fin = time.monotonic() + secondes
    while time.monotonic() < fin:
        if vrai():
            return True
        time.sleep(0.05)
    return False


def test_un_code_ne_branche_que_le_cerveau_ou_il_a_ete_demande(cfg, tmp_path):
    autre = cerveau_factice(tmp_path / "autre", n=3)
    ouvert = [cfg]
    porte = porte_ia.Porte(lambda: ouvert[0])
    mes_ia.regler(actif=True, hote=HOTE)
    net = TestClient(porte_ia.creer_app_porte(porte), base_url=f"https://{HOTE}", follow_redirects=False)
    code = porte.branchement.nouveau(porte.cerveau())["code"]
    ouvert[0] = autre
    assert porte.etat()["code"]["code"] == ""  # l'écran ne montre plus un code qui ne vaut rien ici
    r = net.post("/oauth/entrer", data={**_demande(_inscrire(net)), "code": code})
    assert r.status_code == 400 and "location" not in r.headers
    ouvert[0] = cfg  # revenir au premier cerveau ne ranime pas le code
    assert net.post("/oauth/entrer", data={**_demande(_inscrire(net)), "code": code}).status_code == 400


def test_montrer_mes_cerveaux_relies_vaut_pour_un_seul_cerveau(cfg, tmp_path):
    autre = cerveau_factice(tmp_path / "autre", n=3)
    choix = {"categories": [SUJET], "ecriture": [], "lobes": {"x": ["*"]}, "modifier": False}
    mes_ia.montrer_lobes(identite_cerveau(cfg.cerveau), True)
    with pytest.MonkeyPatch.context() as m:
        m.setattr(partage_ia, "lire", lambda c: dict(choix))
        assert mes_ia.partage(cfg)["lobes"] and not mes_ia.partage(autre)["lobes"]


def test_le_relais_vise_toujours_le_port_ou_la_porte_ecoute(cfg, relais, monkeypatch):
    a, b = _ports(monkeypatch)
    monkeypatch.setenv("S2B_PORT_IA", str(a))
    monkeypatch.setattr(porte_ia, "ATTENTES", (0.05, 0.05, 0.05))
    porte = porte_ia.Porte(lambda: cfg)
    try:
        assert porte.ouvrir()["ok"] and relais.public == a
        monkeypatch.setenv("S2B_PORT_IA", str(b))  # le port des appareils change, et Tailscale perd le relais
        relais.public = 0
        assert _attendre(lambda: relais.public)
        assert relais.public == a and porte.etat()["ouverte"]
        porte._taire()  # la porte tombe aussi : elle revient sur le nouveau port, l'ancien relais est retiré
        assert _attendre(lambda: relais.public == b and porte.ecoute and porte._port == b) and porte.etat()["ouverte"]
        assert mes_ia.lire()["relais"] == b
    finally:
        porte.fermer()
    assert relais.public == 0


def test_la_fermeture_dit_si_autre_chose_reste_public(cfg, relais):
    porte = porte_ia.Porte(lambda: cfg)
    assert porte.ouvrir()["ok"] and not porte.etat()["autre_public"]
    relais.chemin = True
    porte.fermer()
    e = porte.etat()
    assert not e["voulue"] and not e["a_retirer"] and e["autre_public"]
    relais.chemin, relais.public = False, 5555  # un autre programme à la racine
    assert porte.etat()["autre_public"]
    appareils.regler(distance={"actif": True, "hote": HOTE, "funnel": 5555})  # l'accès des invités, lui, est connu
    assert not porte.etat()["autre_public"]


def test_un_retrait_qui_ne_prend_pas_se_voit_et_se_refait(cfg, relais, monkeypatch):
    monkeypatch.setattr(porte_ia, "ATTENTES", (0.05, 0.05, 0.05))
    porte = porte_ia.Porte(lambda: cfg)
    assert porte.ouvrir()["ok"]
    relais.coince = True
    assert not porte.fermer() and porte.etat()["a_retirer"] and not porte.ecoute
    time.sleep(0.3)
    assert porte.etat()["a_retirer"]
    relais.coince = False
    assert _attendre(lambda: not porte.etat()["a_retirer"]) and relais.public == 0


def test_une_modification_refusee_ne_perd_aucune_version(cfg, monkeypatch):
    f = _premiere(cfg)
    rel = f.relative_to(cfg.cerveau).as_posix()
    for i in range(versions.MAX):
        versions.garder(cfg, rel, f"v{i}".encode(), "IA")
    avant = [v["id"] for v in versions.lister(cfg, rel)]
    lu, vrai = partage_ia.lire_element(cfg, f"fiche:{rel}"), ecriture.remplacer

    def remplacer(cible, contenu, attendu=None):
        if cible == f:
            f.write_text(f.read_text(encoding="utf-8") + "\nde ma main\n", encoding="utf-8")
        return vrai(cible, contenu, attendu)
    monkeypatch.setattr(ecriture, "remplacer", remplacer)
    with pytest.raises(partage_ia.Refus, match="à l'instant"):
        partage_ia.modifier_fiche(cfg, {"id": lu["id"], "version": lu["version"], "ajouter": "x"}, "IA")
    assert [v["id"] for v in versions.lister(cfg, rel)] == avant
    assert {p.stem for p in versions._dossier(cfg, rel).glob("*.md")} == set(avant)


def test_disque_qui_refuse_la_modification_ne_perd_rien(cfg, monkeypatch):
    f = _premiere(cfg)
    rel, contenu = f.relative_to(cfg.cerveau).as_posix(), f.read_bytes()
    lu, vrai = partage_ia.lire_element(cfg, f"fiche:{rel}"), ecriture.remplacer

    def remplacer(cible, c, attendu=None):
        if cible == f:
            raise PermissionError("fiche ouverte ailleurs")
        return vrai(cible, c, attendu)
    monkeypatch.setattr(ecriture, "remplacer", remplacer)
    with pytest.raises(OSError):
        partage_ia.modifier_fiche(cfg, {"id": lu["id"], "version": lu["version"], "ajouter": "x"}, "IA")
    assert f.read_bytes() == contenu and not versions.lister(cfg, rel)


def test_un_vieux_choix_de_partage_n_ecrase_pas_le_neuf(cfg):
    """Deux fenêtres ouvertes : celle qui n'a pas vu le dernier changement ne recoche pas ce que l'autre a décoché."""
    c, h = TestClient(creer_app(cfg)), {"X-S2B": "1"}
    vieux = c.get("/api/partage_ia").json()
    assert vieux["choix"]["categories"] == [SUJET]
    r = c.post("/api/partage_ia", json={"categories": [], "marque": vieux["marque"]}, headers=h)
    assert r.status_code == 200 and r.json()["marque"] != vieux["marque"]
    assert c.post("/api/partage_ia", json={"categories": [SUJET, AUTRE], "marque": vieux["marque"]}, headers=h).status_code == 409
    assert partage_ia.lire(cfg)["categories"] == []


# ------------------------------------------------------------------ deuxième partie de la revue (2027-01-01)
def test_les_essais_ne_touchent_jamais_au_vrai_tailscale(tmp_path, monkeypatch):
    """Un vrai « tailscale » est sur le chemin : même demandé directement, il n'est pas lancé."""
    import os
    import stat
    import subprocess
    trace = tmp_path / "lance"
    faux = tmp_path / ("tailscale.cmd" if os.name == "nt" else "tailscale")
    faux.write_text(f"@echo x> \"{trace}\"\n" if os.name == "nt" else f"#!/bin/sh\necho x > '{trace}'\n", encoding="utf-8")
    faux.chmod(faux.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    assert acces_distant.executable() is None and not acces_distant.activer(8769)["ok"] and not acces_distant.desactiver()["ok"]
    assert not trace.exists() and os.environ["S2B_TAILSCALE"] == "0"
    monkeypatch.setenv("S2B_TAILSCALE", str(faux))  # le piège marche pour vrai quand on le désigne
    subprocess.run([acces_distant.executable()], check=True)
    assert trace.exists()


class _Reseau:
    """La vraie porte, à l'écoute, et ce qu'elle écrirait dans cerveau.log."""

    def __init__(self, porte, port, monkeypatch):
        import io
        self.sortie = io.StringIO()
        monkeypatch.setattr("sys.stderr", self.sortie)
        self.port = port
        assert porte._ecouter(port)

    def brut(self, texte: bytes, lire=True) -> bytes:
        import socket
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as s:
            s.sendall(texte)
            return s.recv(4000) if lire else b""


def test_ni_panne_ni_coupure_ne_remplit_le_disque(porte, monkeypatch):
    port = _ports(monkeypatch, 1)[0]
    r = _Reseau(porte, port, monkeypatch)
    try:
        tete = f"Host: {HOTE}\r\nConnection: close\r\n".encode()
        for _ in range(60):
            assert b" 403 " in r.brut(b"POST /mcp HTTP/1.1\r\n" + tete + b"Origin: http://[\r\nContent-Length: 0\r\n\r\n").split(b"\r\n")[0]
        for chemin in (b"/oauth/jeton", b"/oauth/inscrire", b"/oauth/entrer", b"/mcp"):
            for _ in range(20):
                r.brut(b"POST " + chemin + b" HTTP/1.1\r\n" + tete + b"Content-Length: 400000\r\n\r\n" + b"x" * 1000, lire=False)
        monkeypatch.setattr(mes_ia, "verifier", lambda j: 1 / 0)  # une vraie panne, cent fois
        for _ in range(100):
            assert b" 500 " in r.brut(b"POST /mcp HTTP/1.1\r\n" + tete + b"Authorization: Bearer abc\r\nContent-Length: 0\r\n\r\n").split(b"\r\n")[0]
        time.sleep(0.5)
    finally:
        porte._taire()
    assert r.sortie.getvalue() == ""
    pannes = [x for x in (appareils.dossier() / "journal.log").read_text(encoding="utf-8").splitlines() if '"panne"' in x]
    assert 1 <= len(pannes) <= 20 and "ZeroDivisionError" in pannes[0] and "Disconnect" not in "".join(pannes)


def test_un_envoi_trop_lent_est_coupe(porte, monkeypatch):
    monkeypatch.setattr(porte_ia, "CORPS_S", 0.3)
    r = _Reseau(porte, _ports(monkeypatch, 1)[0], monkeypatch)
    try:
        assert b" 408 " in r.brut(f"POST /oauth/jeton HTTP/1.1\r\nHost: {HOTE}\r\nContent-Length: 5000\r\n\r\nx".encode()).split(b"\r\n")[0]
    finally:
        porte._taire()


def test_le_journal_du_programme_a_une_taille_maximale(tmp_path):
    from reelcortex.app import JournalBorne
    j = JournalBorne(tmp_path / "cerveau.log", maximum=10_000)
    for i in range(3000):
        print(f"ligne {i} é", file=j)
    j.flush()
    assert {f.name for f in tmp_path.iterdir()} == {"cerveau.log", "cerveau.1.log"}
    assert sum(f.stat().st_size for f in tmp_path.iterdir()) < 25_000
    assert "ligne 2999" in (tmp_path / "cerveau.log").read_text(encoding="utf-8") and not j.isatty() and j.fileno() > 0


def _disque_occupe(monkeypatch, nom):
    """Comme Windows quand on lit le fichier : impossible de le remplacer."""
    import os
    vrai, occupe = os.replace, [True]

    def remplacer(a, b):
        if occupe[0] and Path(b).name == nom:
            raise PermissionError(13, "occupé", str(b))
        return vrai(a, b)
    monkeypatch.setattr(os, "replace", remplacer)
    return occupe


def test_fermer_et_retirer_valent_meme_si_le_disque_refuse(net, porte, cfg, relais, monkeypatch):
    """Revue 2, défaut 2 : sous Windows, « Fermer » échouait pendant une rafale, et la porte écoutait encore."""
    _, _, a = _brancher(net, porte)
    _, _, b = _brancher(net, porte, CHATGPT)
    monkeypatch.setenv("S2B_PORT_IA", str(_ports(monkeypatch, 1)[0]))
    monkeypatch.setattr(mes_ia, "REESSAI_S", 0.1)
    assert porte.ouvrir()["ok"] and porte.ecoute
    occupe = _disque_occupe(monkeypatch, mes_ia.FICHIER)
    assert mes_ia.retirer(mes_ia.services()[0]["id"])
    assert _mcp(net, a["access_token"], "ping").status_code == 401 and _mcp(net, b["access_token"], "ping").status_code == 200
    assert porte.fermer() and not porte.ecoute and relais.public == 0
    assert _mcp(net, b["access_token"], "ping").status_code == 404 and not porte.etat()["voulue"]
    garde = lambda: json.loads((appareils.dossier() / mes_ia.FICHIER).read_text(encoding="utf-8"))  # noqa: E731
    assert garde()["actif"] and len(garde()["services"]) == 2  # le disque n'a pas encore suivi
    occupe[0] = False
    assert _attendre(lambda: not garde()["actif"] and len(garde()["services"]) == 1)


def test_un_fichier_illisible_n_est_pas_un_fichier_vide(net, porte, monkeypatch):
    _brancher(net, porte)
    f = appareils.dossier() / mes_ia.FICHIER
    avant, vrai, occupe = f.read_bytes(), Path.read_bytes, [True]
    monkeypatch.setattr(Path, "read_bytes", lambda s: (_ for _ in ()).throw(PermissionError(13, "occupé")) if occupe[0] and s.name in (mes_ia.FICHIER, "appareils.json") else vrai(s))
    mes_ia._memoire["fichier"] = None  # comme au démarrage
    for faire in (mes_ia.lire, lambda: mes_ia.regler(actif=False), appareils.lire, lambda: appareils.regler(nom="x")):
        with pytest.raises(OSError):
            faire()
    assert net.get("/.well-known/oauth-authorization-server").status_code == 404
    porte.demarrer()  # ReelCortex s'ouvre quand même
    porte.fin()
    occupe[0] = False
    assert f.read_bytes() == avant and mes_ia.lire()["actif"] and len(mes_ia.services()) == 1
    for nom in (mes_ia.FICHIER, "appareils.json"):  # abîmé pour vrai : gardé à côté, et on repart fermé
        (appareils.dossier() / nom).write_text("{abîmé", encoding="utf-8")
    mes_ia._memoire["fichier"] = None
    assert not mes_ia.lire()["actif"] and not appareils.lire()["jumeles"]
    assert len(list(appareils.dossier().glob("*.abime-*"))) == 2


def test_cent_changements_d_une_ia_ne_poussent_pas_dehors_le_texte_de_l_usager(cfg):
    f = _premiere(cfg)
    rel, mien = f.relative_to(cfg.cerveau).as_posix(), f.read_bytes()
    for i in range(versions.MAX * 2 + 3):
        lu = partage_ia.lire_element(cfg, f"fiche:{rel}")
        partage_ia.modifier_fiche(cfg, {"id": lu["id"], "version": lu["version"], "ajouter": f"bruit {i}"}, "IA")
    v = versions.lister(cfg, rel)
    assert len(v) == versions.MAX + 1 and [x["origine"] for x in v] == [False] * versions.MAX + [True]
    assert versions.lire(cfg, rel, v[-1]["id"]) == mien
    f.write_bytes(f.read_bytes() + "\nma deuxième correction\n".encode())  # l'usager repasse dans Obsidian
    lu = partage_ia.lire_element(cfg, f"fiche:{rel}")
    partage_ia.modifier_fiche(cfg, {"id": lu["id"], "version": lu["version"], "ajouter": "encore"}, "IA")
    v = versions.lister(cfg, rel)
    assert v[0]["origine"] and "ma deuxième correction".encode() in versions.lire(cfg, rel, v[0]["id"]) and versions.lire(cfg, rel, v[-1]["id"]) == mien
    versions.remettre(cfg, rel, v[-1]["id"])
    assert f.read_bytes() == mien and not versions.lister(cfg, rel)[0]["origine"]


def _changer(cfg, f, mot):
    lu = partage_ia.lire_element(cfg, f"fiche:{f.relative_to(cfg.cerveau).as_posix()}")
    partage_ia.modifier_fiche(cfg, {"id": lu["id"], "version": lu["version"], "ajouter": mot}, "IA")


def test_une_fiche_ne_montre_jamais_les_versions_d_une_autre(cfg):
    """Revue 2, défaut 7."""
    from reelcortex import categories, doublons
    rel = lambda f: f.relative_to(cfg.cerveau).as_posix()  # noqa: E731
    a, b = [f for f in fiches_du_cerveau(cfg.cerveau) if f.parent.name == SUJET][:2]
    _changer(cfg, a, "de a"); _changer(cfg, b, "de b")  # noqa: E702
    place, texte_a = a, versions.lire(cfg, rel(a), versions.lister(cfg, rel(a))[0]["id"])
    a.unlink()  # effacée à la main; une autre prend sa place
    versions_b = versions.lister(cfg, rel(b))
    (cfg.cerveau / "00_ATTENTE").mkdir()
    b2 = cfg.cerveau / "00_ATTENTE" / place.name
    vieux_b = rel(b)
    b.rename(b2)
    versions.suivre(cfg, vieux_b, rel(b2))
    nouveau = categories.deplacer_fiche(cfg, rel(b2), SUJET, None)
    assert nouveau == rel(place) and versions.lister(cfg, nouveau) == versions_b and not versions.lister(cfg, vieux_b)
    gardees = list((cfg.interne / versions.DOSSIER / "anciennes").glob("*/*.md"))
    assert [x.read_bytes() for x in gardees] == [texte_a]  # mises de côté, jamais effacées
    # remplacée comme doublon : ses versions partent avec elle, et la prochaine fiche de ce nom commence sans passé
    doublons.archiver(cfg, place, None, None, "essai")
    assert not versions.lister(cfg, rel(place))
    versions.garder(cfg, f"{SUJET}/pain-maison.md", b"une autre", "IA")
    r = partage_ia.ajouter_fiche(cfg, {"sujet": SUJET, "titre": "Pain maison", "resume": "Un pain simple à faire.", "contenu_markdown": "## Étapes\n- pétrir la pâte longtemps", "mots_cles": ["pain"]}, "IA")
    assert r["id"] == f"fiche:{SUJET}/pain-maison.md" and not versions.lister(cfg, f"{SUJET}/pain-maison.md")


def test_le_nom_d_une_fiche_est_exact(cfg, monkeypatch):
    f = _premiere(cfg)
    rel = f.relative_to(cfg.cerveau).as_posix()
    autre = f"{SUJET}/{f.name.upper()}"
    assert partage_ia._nom_exact(cfg.cerveau, rel) and not partage_ia._nom_exact(cfg.cerveau, autre)
    monkeypatch.setattr(partage_ia, "_fiche_valide", lambda c, x: True)  # comme Windows, qui ouvre les deux
    with pytest.raises(partage_ia.Refus, match="id exact"):
        partage_ia.lire_element(cfg, f"fiche:{autre}")


@pytest.mark.parametrize("sale, propre", [("a <script>b</script> c", "a b c"), ("x<img src=x " + "z" * 400 + ">y", "xy"), ("si a < b et c > d", "si a < b et c > d"),
                                          ('<a href="<" onclick="x">lien', '< a href="<" onclick="x">lien'), ("fin <iframe src=x", "fin < iframe src=x"), ("<<b>script>x", "<script>x")])
def test_aucune_balise_ne_reste(sale, propre):
    import re
    rendu = partage_ia._sans_html(sale)
    assert not re.search(r"<[A-Za-z/!?]", rendu), rendu
    if propre != "<script>x":
        assert rendu == propre


def test_public_ailleurs_que_sur_le_port_443(porte, relais):
    nom, prox = HOTE, {"Handlers": {"/": {"Proxy": "http://127.0.0.1:5000"}}}
    lire = lambda d: acces_distant.port_443(json.dumps(d), nom)  # noqa: E731
    assert lire({"Web": {f"{nom}:8443": prox}, "AllowFunnel": {f"{nom}:8443": True}})["ailleurs"]
    assert not lire({"Web": {f"{nom}:443": prox}, "AllowFunnel": {f"{nom}:443": True}})["ailleurs"]
    fen = lire({"Foreground": {"abc": {"Web": {f"{nom}:443": prox}, "AllowFunnel": {f"{nom}:443": True}}}})
    assert fen["public"] and fen["racine"] == "http://127.0.0.1:5000"
    deux = lire({"Web": {f"{nom}:443": {"Handlers": {"/": {"Proxy": "http://127.0.0.1:1"}}}}, "Foreground": {"abc": {"Web": {f"{nom}:443": prox}}}})
    assert deux["autres"] == ["/"] and lire({"Foreground": {"abc": 3}}) is None
    relais.ailleurs = True
    assert porte.etat()["autre_public"]


def test_un_port_encore_pris_est_reessaye_bientot(cfg, relais, monkeypatch):
    import socket
    monkeypatch.setattr(porte_ia, "ATTENTES", (0.05, 30.0, 0.1))
    port = _ports(monkeypatch, 1)[0]
    monkeypatch.setenv("S2B_PORT_IA", str(port))
    mes_ia.regler(actif=True, hote=HOTE)
    porte = porte_ia.Porte(lambda: cfg)
    with socket.socket() as pris:  # l'ancien ReelCortex finit de se fermer
        pris.bind(("127.0.0.1", port))
        pris.listen()
        porte.demarrer()
        time.sleep(0.4)
        assert not porte.ecoute and not relais.public  # jamais une adresse publique vers le programme d'un autre
    assert _attendre(lambda: porte.ecoute and relais.public == port)
