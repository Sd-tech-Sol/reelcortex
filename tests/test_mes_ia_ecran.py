"""TASK-145, à l'écran : ouvrir, brancher avec le code, voir l'IA branchée, retirer, revenir à une version d'avant."""
from __future__ import annotations

import os
import socket
import threading
import time

import pytest
import uvicorn
from fastapi.testclient import TestClient

from reelcortex import mes_ia, partage_ia, porte_ia
from reelcortex.serveur import creer_app

from .test_mes_ia import HOTE, SUJET, Relais, _inscrire, _demande, _outil, _premiere, cfg  # noqa: F401
from .test_telephone_sans_reseau import _attendre, navigateur, navigateur_requis  # noqa: F401

pytestmark = navigateur_requis
CAPTURES = os.environ.get("S2B_CAPTURES")


def _libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def relais_ecran(monkeypatch):
    return Relais(monkeypatch)


@pytest.fixture
def ecran(navigateur, cfg, relais_ecran, monkeypatch):  # noqa: F811
    monkeypatch.setenv("S2B_PORT_IA", str(_libre()))
    app, port = creer_app(cfg), _libre()
    s = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error", lifespan="off"))
    fil = threading.Thread(target=s.run, daemon=True)
    fil.start()
    while not s.started:
        time.sleep(0.05)
    g = navigateur.new_context(viewport={"width": 1280, "height": 900}, locale="fr-CA").new_page()
    g.erreurs = []
    g.add_init_script("localStorage.setItem('s2b-appareils-demarrage', 'non')")  # sinon Réglages s'ouvre tout seul après 2,5 s
    g.on("pageerror", lambda e: g.erreurs.append(str(e)))
    g.goto(f"http://127.0.0.1:{port}/?ouverture=0")
    _attendre(g, "!!(window.S2B && S2B.donnees && S2B.donnees())")
    g.porte = app.state.porte_ia
    yield g
    assert not g.erreurs
    g.context.close()
    g.porte.fin()
    s.should_exit = True
    fil.join(10)


# ce qui dépasse du panneau, à droite; rien s'il n'y a pas à glisser de côté
DEBORDE = """(() => { const b = document.querySelector('#essai'), bord = b.getBoundingClientRect().left + b.clientWidth;
  return b.scrollWidth <= b.clientWidth ? '' : `${b.scrollWidth} > ${b.clientWidth} : ` + [...b.querySelectorAll('*')].filter((x) => x.getBoundingClientRect().right > bord).map((x) => x.tagName + '.' + x.className).join(' '); })()"""


def _carte(g):
    g.evaluate("""() => { const b = document.createElement('div'); b.id = 'essai'; b.className = 'panneau ouvert'; b.style.cssText = 'position:fixed;inset:0;overflow:auto;z-index:9999;background:var(--fond,#0b0d1c)';
      b.append(window.S2BPartageIA.section()); document.body.append(b); }""")
    _attendre(g, "!!document.querySelector('#essai .mia button')")


def _image(g, nom):
    if CAPTURES:
        g.wait_for_timeout(300)
        g.screenshot(path=f"{CAPTURES}/{nom}.png")


def test_ouvrir_brancher_retirer_fermer(ecran):
    g = ecran
    _carte(g)
    _image(g, "ia-fermee")
    g.get_by_role("button", name="Ouvrir l’accès à distance").click()
    assert "serveurs de Claude" in g.inner_text("dialog.question")
    g.locator("dialog.question button", has_text="Ouvrir").click()
    _attendre(g, "document.querySelector('.mia').textContent.includes('Accès ouvert')")
    assert "Aucune IA branchée" in g.inner_text(".mia")
    g.get_by_role("button", name="Brancher une IA").click()
    _attendre(g, "!!document.querySelector('.mia-code')")
    code = g.inner_text(".mia-code")
    assert f"https://{HOTE}/mcp" in g.inner_text(".mia-etapes") and len(code) == 9
    g.locator(".mia").scroll_into_view_if_needed()
    _image(g, "ia-code")
    for largeur in (390, 360):
        g.set_viewport_size({"width": largeur, "height": 800})
        assert g.evaluate(DEBORDE) == "", largeur
        _image(g, f"ia-code-{largeur}")
    g.set_viewport_size({"width": 1280, "height": 900})
    net = TestClient(porte_ia.creer_app_porte(g.porte), base_url=f"https://{HOTE}", follow_redirects=False)
    assert net.post("/oauth/entrer", data={**_demande(_inscrire(net)), "code": code}).status_code == 303
    mes_ia.ouvrir("Claude", "x", g.porte.cerveau())
    _attendre(g, "document.querySelector('.mia').textContent.includes('branché le')", 10)
    assert g.locator(".mia-code").count() == 0
    _image(g, "ia-branchee")
    g.get_by_role("button", name="Retirer l’accès de Claude").click()
    g.locator("dialog.question button", has_text="Retirer").click()
    _attendre(g, "document.querySelector('.mia').textContent.includes('Aucune IA branchée')")
    assert not mes_ia.services()
    g.get_by_role("button", name="Fermer l’accès à distance").click()
    _attendre(g, "document.querySelector('.mia').textContent.includes('même loin de la maison')")
    assert not mes_ia.lire()["actif"]


def test_la_page_du_code_dans_un_vrai_navigateur(ecran, navigateur):  # noqa: F811
    g = ecran
    assert g.porte.ouvrir()["ok"]
    net = TestClient(porte_ia.creer_app_porte(g.porte), base_url=f"https://{HOTE}", follow_redirects=False)
    from urllib.parse import urlencode
    c = navigateur.new_context(viewport={"width": 390, "height": 760}, locale="fr-CA")
    p = c.new_page()
    retours = []
    c.route("**/*", lambda r: _relayer(r, net, retours))  # rien ne part sur Internet
    p.goto(f"https://{HOTE}/oauth/entrer?{urlencode(_demande(_inscrire(net)))}")
    assert "Brancher Claude" in p.inner_text("h1") and p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    _image(p, "page-code")
    p.fill("#code", "AAAAAAAA")
    p.click("button")
    assert "pas le bon" in p.inner_text("[role=alert]")
    p.fill("#code", g.porte.branchement.nouveau(g.porte.cerveau())["code"])
    p.click("button")
    _attendre(p, "document.body.textContent === 'parti'")
    assert retours[0].startswith("https://claude.ai/api/mcp/auth_callback?code=") and "state=etat-1" in retours[0]
    c.close()


def _relayer(route, net, retours):
    q = route.request
    if not q.url.startswith(f"https://{HOTE}/"):
        return route.abort()
    r = net.request(q.method, q.url, content=q.post_data_buffer or b"", headers={"content-type": q.headers.get("content-type", "")})
    if r.status_code == 303:
        retours.append(r.headers["location"])
        return route.fulfill(status=200, body="parti")
    route.fulfill(status=r.status_code, headers=dict(r.headers), body=r.content)


def test_revenir_a_une_version_depuis_la_fiche(ecran, cfg):  # noqa: F811
    g, f = ecran, _premiere(cfg)
    rel, avant = f.relative_to(cfg.cerveau).as_posix(), f.read_bytes()
    lu = partage_ia.lire_element(cfg, f"fiche:{rel}")
    g.evaluate("(c) => S2B.ouvrirFiche(c)", rel)
    _attendre(g, "document.querySelector('#fiche-contenu').textContent.includes('Un point.')")
    assert g.locator("#fiche-versions").count() == 0
    partage_ia.modifier_fiche(cfg, {"id": lu["id"], "version": lu["version"], "remplacements": [{"ancien": "Un point.", "nouveau": "Un point corrigé."}]}, "Claude")
    g.evaluate("(c) => S2B.ouvrirFiche(c)", rel)
    _attendre(g, "document.querySelector('#fiche-contenu').textContent.includes('Un point corrigé.')")
    g.locator("#fiche-versions summary").click()
    assert "Modifiée par Claude" in g.inner_text("#fiche-versions")
    g.get_by_role("button", name="Voir la différence").click()
    _attendre(g, "!!document.querySelector('.fiche-version-diff .plus')")
    assert "Un point corrigé." in g.inner_text(".fiche-version-diff") and "modifie_par" not in g.inner_text(".fiche-version-diff")
    g.locator("#fiche-versions").scroll_into_view_if_needed()
    _image(g, "versions")
    g.get_by_role("button", name="Remettre cette version").click()
    g.locator("dialog.question button", has_text="Remettre").click()
    _attendre(g, "document.querySelector('#fiche-contenu').textContent.includes('Un point.')")
    assert f.read_bytes() == avant
    _attendre(g, "document.querySelector('#fiche-versions summary').textContent.includes('(2)')")


def _case(g, sujet, colonne):
    return g.locator("#essai .pia-ligne", has_text=sujet).locator("input").nth(colonne)


def test_decocher_pendant_un_enregistrement_compte_toujours(ecran, cfg):  # noqa: F811
    """Revue de Codex : une réponse lente ramenait l'ancien choix, et la case décochée mentait."""
    g, envois = ecran, []

    def lent(route):
        if route.request.method == "POST":
            envois.append(route.request.post_data_json)
            rep = route.fetch()
            time.sleep(0.3)
            return route.fulfill(response=rep)
        return route.continue_()
    g.route("**/api/partage_ia", lent)
    _carte(g)
    assert partage_ia.lire(cfg)["categories"] == [SUJET]
    _case(g, "Camping", 0).check()
    g.wait_for_timeout(120)
    _case(g, "Cuisine", 0).uncheck()
    g.locator(".pia-modifier input").uncheck()
    _attendre(g, "document.querySelector('.pia-etat').textContent.includes('1 sujet')")
    p = partage_ia.lire(cfg)
    assert p["categories"] == ["02_CAMPING_PLEIN_AIR"] and not p["ecriture"] and not p["modifier"], envois
    assert not _case(g, "Cuisine", 0).is_checked()


def test_un_enregistrement_refuse_remontre_le_vrai_choix(ecran, cfg):  # noqa: F811
    g = ecran
    g.route("**/api/partage_ia", lambda r: r.fulfill(status=500, json={"detail": "disque plein"}) if r.request.method == "POST" else r.continue_())
    _carte(g)
    _case(g, "Cuisine", 0).click()
    _attendre(g, "document.querySelector('#essai .pia-table input').checked")
    assert partage_ia.lire(cfg)["categories"] == [SUJET]


def test_deux_fenetres_la_vieille_ne_recoche_rien(ecran, cfg):  # noqa: F811
    g = ecran
    _carte(g)
    partage_ia.regler(cfg, categories=[])  # décoché dans une autre fenêtre
    _case(g, "Camping", 0).click()
    _attendre(g, "![...document.querySelectorAll('#essai .pia-table input')].some((x) => x.checked)")
    assert partage_ia.lire(cfg)["categories"] == []


def test_l_ecran_ne_dit_pas_ferme_quand_ce_ne_l_est_pas(ecran, relais_ecran):
    g, relais = ecran, relais_ecran
    assert g.porte.ouvrir()["ok"]
    _carte(g)
    relais.coince = relais.chemin = True
    g.get_by_role("button", name="Fermer l’accès à distance").click()
    _attendre(g, "document.querySelectorAll('.mia [role=alert]').length === 2")
    texte = g.inner_text(".mia")
    assert "n’a pas confirmé que l’adresse est retirée" in texte and "autre chose que ReelCortex est visible" in texte and "Accès ouvert" not in texte
    _image(g, "ia-pas-fermee")
    relais.coince = relais.chemin = False
    g.get_by_role("button", name="Réessayer maintenant").click()
    _attendre(g, "!document.querySelector('.mia [role=alert]')")
    assert relais.public == 0


def test_un_inconnu_qui_essaie_des_codes_se_voit(ecran):
    g = ecran
    assert g.porte.ouvrir()["ok"]
    _carte(g)
    g.get_by_role("button", name="Brancher une IA").click()
    _attendre(g, "!!document.querySelector('.mia-code')")
    code = g.inner_text(".mia-code")
    assert g.inner_text(".mia-essais") == ""
    for i in range(7):
        g.porte.branchement.accepter("AAAA-AAAA", "Claude", g.porte.cerveau(), "203.0.113.9")
    _attendre(g, "document.querySelector('.mia-essais').textContent.startsWith('5 mauvais codes')", 8000)
    assert g.inner_text(".mia-code") == code and "jamais sur un lien reçu" in g.inner_text(".mia-etapes")
    for largeur in (1280, 390, 360):
        g.set_viewport_size({"width": largeur, "height": 860})
        g.locator(".mia-essais").scroll_into_view_if_needed()
        assert g.evaluate(DEBORDE) == "", largeur
        _image(g, f"ia-essais-{largeur}")
