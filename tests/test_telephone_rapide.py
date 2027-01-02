"""TASK-148 : le téléphone lit toujours sa copie, tout de suite; l'ordinateur est consulté derrière.

Ce qu'OWNER a vécu le 2027-01-01, en mode avion : tout marchait, mais chaque clic attendait 5 secondes et plus, et la fenêtre
disait « 0 fiches ». En mode avion, Tailscale reste allumé : le téléphone se croit en ligne et l'ordinateur ne répond jamais.
Ici, l'ordinateur est figé (SIGSTOP) : il accepte l'appel et se tait, comme ce réseau-là. Données synthétiques."""
from __future__ import annotations

import os
import re
import signal
import time

import pytest

from tests.test_telephone_sans_reseau import _attendre, _gardes, _telephone, mere, navigateur, navigateur_requis  # noqa: F401

pytestmark = [navigateur_requis, pytest.mark.skipif(os.name == "nt", reason="figer un programme : Linux et Mac seulement")]
PRET = "!!(window.S2B && window.S2B.donnees && window.S2B.donnees() && window.S2BEcrins && window.S2BTelephone)"


def _duree(g, expression, maxi=20.0):
    debut = time.monotonic()
    while time.monotonic() - debut < maxi:
        if g.evaluate(expression):
            return time.monotonic() - debut
        g.wait_for_timeout(50)
    raise AssertionError(f"jamais vrai : {expression}")


@pytest.fixture
def copie(navigateur, mere):  # noqa: F811
    g = _telephone(navigateur, mere, accueil="cerveau")
    g.evaluate("S2BTelephone.choisir('leger')")
    _attendre(g, "S2BTelephone.complete()")
    assert _gardes(g)["fiches"] == 12
    yield g
    try:
        mere.p.send_signal(signal.SIGCONT)
    except ProcessLookupError:
        pass


def test_ordinateur_muet_rien_n_attend(copie, mere):  # noqa: F811
    g = copie
    mere.p.send_signal(signal.SIGSTOP)
    assert g.evaluate("navigator.onLine") is True  # le téléphone se croit en ligne
    debut = time.monotonic()
    g.goto(g.url.split("?")[0], wait_until="commit")
    assert time.monotonic() - debut < 3  # avant : 6 secondes, à chaque étape
    _duree(g, PRET, 5)
    g.evaluate("S2BEcrins.fiches()")
    assert _duree(g, "document.querySelectorAll('.ecrin-galerie button.ecrin-carte').length === 12") < 2
    g.evaluate("document.querySelector('.ecrin-domaine').click()")
    assert _duree(g, "(() => { const i = [...document.querySelectorAll('.ecrin-galerie .ecrin-vue img')]; return i.length > 0 && i[0].complete && i[0].naturalWidth > 0; })()") < 2
    g.evaluate("document.querySelector('.ecrin-galerie button.ecrin-carte').click()")
    assert _duree(g, "document.querySelector('#panneau-fiche').classList.contains('ouvert') && document.querySelector('#fiche-contenu').textContent.includes('Un point.')") < 2
    debut = time.monotonic()
    assert g.evaluate("fetch('/api/chercher?q=poulet').then((r) => r.json()).then((r) => r.resultats.length)") > 0
    assert time.monotonic() - debut < 2


def test_du_neuf_sur_l_ordinateur_arrive_tout_seul(copie, mere):  # noqa: F811
    """La copie répond d'abord; ce que l'ordinateur a de mieux la remplace, à l'écran aussi, sans rien toucher."""
    g = copie
    f = sorted(mere.cerveau.glob("01_*/fiche-*.md"))[0]
    chemin = f.relative_to(mere.cerveau).as_posix()
    g.evaluate("(c) => S2B.ouvrirFiche(c)", chemin)
    _attendre(g, "S2B.ficheOuverte() !== null")
    f.write_text(f.read_text(encoding="utf-8").replace("Un point.", "Un point tout neuf."), encoding="utf-8")
    (f.parent / "fiche-neuve.md").write_text(re.sub(r"(?m)^titre:.*$", "titre: Fiche arrivée pendant la nuit", f.read_text(encoding="utf-8")), encoding="utf-8")
    g.evaluate("(c) => S2B.ouvrirFiche(c)", chemin)
    _attendre(g, "document.querySelector('#fiche-contenu').textContent.includes('Un point tout neuf.')", 15)
    g.evaluate("S2B.rafraichir()")
    _attendre(g, "S2B.donnees().neurones.some((n) => n.titre === 'Fiche arrivée pendant la nuit')", 15)


def test_le_retour_de_l_ordinateur_met_la_page_a_jour(copie, mere):  # noqa: F811
    g = copie
    mere.p.send_signal(signal.SIGSTOP)
    g.goto(g.url.split("?")[0], wait_until="commit")
    _duree(g, PRET, 5)
    g.wait_for_timeout(1500)  # le silence est constaté
    f = sorted(mere.cerveau.glob("01_*/fiche-*.md"))[0]
    (f.parent / "fiche-neuve.md").write_text(re.sub(r"(?m)^titre:.*$", "titre: Revenue avec le réseau", f.read_text(encoding="utf-8")), encoding="utf-8")
    mere.p.send_signal(signal.SIGCONT)
    _attendre(g, "fetch('/api/evolution').then(() => S2B.donnees().neurones.some((n) => n.titre === 'Revenue avec le réseau'))", 30)


def test_une_nouvelle_version_est_prise_au_complet_avant_de_servir(copie):
    """Sinon, ouvrir en ligne puis passer en mode avion donnait une page neuve sans ses fichiers."""
    g = copie
    g.evaluate("""async () => { const k = await caches.open('s2b-interface-v2'), p = await (await k.match('/')).text();
      for (const q of await k.keys()) if (q.url.includes('?v=')) await k.delete(q);
      await k.put('/', new Response(p.replace('</head>', '<!-- ancienne --></head>'), { headers: { 'Content-Type': 'text/html' } })); }""")
    g.goto(g.url.split("?")[0], wait_until="domcontentloaded")
    assert "<!-- ancienne -->" in g.content()  # l'ancienne page s'ouvre tout de suite…
    _attendre(g, """(async () => { const k = await caches.open('s2b-interface-v2'), p = await (await k.match('/')).text();
      if (p.includes('<!-- ancienne -->')) return false;
      const f = p.match(/\\/web\\/[\\w.\\/-]+\\?v=[\\w.-]+/g); if (!f || f.length < 20) throw new Error('page sans fichiers');
      for (const x of f) if (!await k.match(x)) throw new Error('il manque ' + x);
      return true; })()""", 20)  # …la neuve la remplace derrière, complète


def test_pendant_le_chargement_jamais_zero_ni_vide(navigateur, mere):  # noqa: F811
    g = _telephone(navigateur, mere, accueil="cerveau", avant="""const vrai = window.fetch; window.fetch = (u, o) => (String(u).includes('/api/graphe') && !window.__laisser
      ? new Promise((r) => { const t = setInterval(() => { if (window.__laisser) { clearInterval(t); r(vrai(u, o)); } }, 50); }) : vrai(u, o)); if (!sessionStorage.premier) { sessionStorage.premier = 1; window.__laisser = true; } else if (!sessionStorage.second) { sessionStorage.second = 1; window.__laisser = true; }""")
    g.evaluate("sessionStorage.setItem('second', '1')")
    g.reload(wait_until="domcontentloaded")
    _attendre(g, "!!window.S2BEcrins")
    g.evaluate("S2BEcrins.fiches()")
    g.wait_for_timeout(400)
    texte = g.inner_text(".ecrin-galerie")
    assert "Chargement de tes fiches…" in texte and "0 fiche" not in texte and "vide" not in texte
    assert g.locator(".ecrin-fantome").count() == 6
    g.evaluate("window.__laisser = true")
    _attendre(g, "document.querySelectorAll('.ecrin-galerie button.ecrin-carte').length === 12")
    assert g.locator(".ecrin-fantome").count() == 0 and "12 fiches" in g.inner_text(".ecrin-galerie")


def test_une_fiche_lente_montre_son_titre_tout_de_suite(navigateur, mere):  # noqa: F811
    g = _telephone(navigateur, mere)
    g.evaluate("""() => { const vrai = window.fetch; window.fetch = (u, o) => (String(u).includes('/api/fiche') ? new Promise((r) => { setTimeout(() => r(vrai(u, o)), 2500); }) : vrai(u, o));
      window.__n = S2B.donnees().neurones[0]; S2B.ouvrirFiche(window.__n.id); }""")
    _attendre(g, "document.querySelector('#panneau-fiche').classList.contains('ouvert')", 2)
    assert g.inner_text("#fiche-titre") == g.evaluate("window.__n.titre") and "Ouverture de la fiche" in g.inner_text("#fiche-contenu")
    _attendre(g, "document.querySelector('#fiche-contenu').textContent.includes('Un point.')", 10)
    assert g.evaluate("S2B.ficheOuverte() === window.__n.id")


# ------------------------------------------------------------------------------- l'accès du téléphone (TASK-150)
def test_un_lien_venu_d_une_autre_application_reconnait_le_telephone(navigateur, mere):  # noqa: F811
    """OWNER, 2027-01-01, 01 h 56 : « pas encore jumelé », alors qu'il l'était. Un lien touché ailleurs arrive sans le témoin."""
    import http.server
    import threading

    base = f"https://127.0.0.1:{mere.port_lan}/"

    class Ailleurs(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(f'<a href="{base}">ouvre</a>'.encode())

        def log_message(self, *a):
            pass

    s = http.server.HTTPServer(("127.0.0.1", 0), Ailleurs)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        g = _telephone(navigateur, mere)
        neuf = navigateur.new_context(ignore_https_errors=True, locale="fr-CA", service_workers="block")
        neuf.add_cookies(g.context.cookies())
        for page in (neuf.new_page(), g):  # sans sw.js, puis avec
            page.goto(f"http://localhost:{s.server_port}/")
            page.click("a")
            page.wait_for_url(base)
            page.wait_for_timeout(2000)  # la page revérifie, puis s'ouvre
            _attendre(page, "!!(window.S2B && window.S2B.donnees && window.S2B.donnees())", 15)
        # un appareil vraiment inconnu voit toujours la même page, sans tourner en rond
        inconnu = navigateur.new_context(ignore_https_errors=True, locale="fr-CA").new_page()
        vues = []
        inconnu.on("framenavigated", lambda f: vues.append(f.url))
        inconnu.goto(base)
        inconnu.wait_for_timeout(1500)
        assert "pas encore jumelé" in inconnu.inner_text("body") and len(vues) == 1
    finally:
        s.shutdown()


def test_modifier_l_acces_ne_retire_jamais_la_copie_en_silence(navigateur, mere):  # noqa: F811
    from tests.test_appareils import _jeton_navigateur

    _jeton_navigateur(mere)
    copie = lambda: mere.etat()["jumeles"][0]["droits"]["copie"]  # noqa: E731
    assert copie() is True
    g = navigateur.new_context(locale="fr-CA", viewport={"width": 1280, "height": 900}).new_page()
    g.goto(f"http://127.0.0.1:{mere.port}/?ouverture=0", wait_until="domcontentloaded")
    _attendre(g, "!!(window.S2B && window.S2B.donnees && window.S2B.donnees())")
    g.evaluate("document.querySelector('#btn-appareils').click()")
    g.locator(".acces-carte button", has_text="Modifier l’accès").click()
    g.locator(".acces-carte label", has_text="Peut entrer par Internet").locator("input").check()
    g.locator(".acces-carte button", has_text="Enregistrer").click()
    for _ in range(50):
        if mere.etat()["jumeles"][0]["droits"]["internet"]:
            break
        g.wait_for_timeout(100)
    assert mere.etat()["jumeles"][0]["droits"]["internet"] is True and copie() is True
    # la retirer reste possible : c'est montré, et confirmé
    g.locator(".acces-carte button", has_text="Modifier l’accès").click()
    g.locator(".acces-carte label", has_text="Peut garder une copie").locator("input").uncheck()
    g.locator(".acces-carte button", has_text="Enregistrer").click()
    g.locator("dialog.question button", has_text="Annuler").click()
    assert copie() is True
    g.locator(".acces-carte button", has_text="Enregistrer").click()
    g.locator("dialog.question button", has_text="Retirer la copie").click()
    for _ in range(50):
        if not copie():
            break
        g.wait_for_timeout(100)
    assert copie() is False
