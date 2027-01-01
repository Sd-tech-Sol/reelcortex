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
    _attendre(g, "fetch('/api/mondes').then(() => S2B.donnees().neurones.some((n) => n.titre === 'Revenue avec le réseau'))", 30)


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
