"""TASK-135 : ce que la personne voit et fait, dans un vrai navigateur (Chrome ou Chromium, sans fenêtre).

Ces essais se sautent seuls si Playwright ou le navigateur manque : ils complètent les contrôles de texte, qui ne
voyaient pas une action cassée (revue de l'application, D10). Données synthétiques seulement."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from tests.test_appareils import Appareil, _jeton_navigateur

sync_api = pytest.importorskip("playwright.sync_api")
CHROME = os.environ.get("S2B_CHROME") or next((c for c in map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome")) if c), None)
pytestmark = pytest.mark.skipif(not CHROME, reason="Chrome absent")


@pytest.fixture(scope="module")
def pc(tmp_path_factory):
    a = Appareil(tmp_path_factory.mktemp("nav") / "A", "PC", n=12)
    yield a
    a.fermer()


@pytest.fixture(scope="module")
def navigateur():
    with sync_api.sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-certificate-errors", "--no-sandbox"])
        yield b
        b.close()


def _page(navigateur, pc, accueil="graphe", largeur=1280, hauteur=800, avant=None, **contexte):
    c = navigateur.new_context(viewport={"width": largeur, "height": hauteur}, locale="fr-CA", **contexte)
    c.add_init_script(f"try {{ localStorage.setItem('s2b-ecran-accueil', '{accueil}'); localStorage.setItem('s2b-ouverture', 'non'); localStorage.setItem('s2b-appareils-demarrage', 'non'); }} catch {{}}")
    g = c.new_page()
    g.erreurs = []
    g.on("pageerror", lambda e: g.erreurs.append(str(e)))
    if avant:
        avant(g)
    g.goto(f"http://127.0.0.1:{pc.port}/?ouverture=0")
    return g


@pytest.fixture(autouse=True)
def _fermer_les_pages(navigateur):
    yield
    for c in list(navigateur.contexts):
        c.close()


def _attendre(g, expression, secondes=30):
    """`wait_for_function` est refusé par la règle de sécurité de la page (pas d'« eval ») : on demande, on attend, on redemande."""
    for _ in range(secondes * 5):
        if g.evaluate(expression):
            return
        g.wait_for_timeout(200)
    raise AssertionError(f"jamais vrai : {expression}")


def _pret(g):
    _attendre(g, "!!(window.S2B && window.S2B.donnees && window.S2B.donnees())")


@pytest.mark.parametrize("accueil", ["cerveau", "tableau"])
def test_une_lecture_ratee_ne_dit_jamais_zero_fiche(navigateur, pc, accueil):
    etat = {"panne": True}

    def avant(g):
        g.route("**/api/graphe", lambda r: r.fulfill(status=503, body="{}") if etat["panne"] else r.continue_())
    g = _page(navigateur, pc, accueil, avant=avant)
    bouton = g.locator(".c3d-pied-retour" if accueil == "cerveau" else ".tableau button:has-text('Réessayer'), #tableau button:has-text('Réessayer')").first
    bouton.wait_for(timeout=40000)
    texte = g.inner_text("body")
    assert "Ton cerveau ne répond pas" in texte and "0 fiches" not in texte
    etat["panne"] = False  # le serveur revient : la page aussi, sans recharger
    _attendre(g, "document.body.innerText.includes('12')", 40)
    _pret(g)
    _attendre(g, "!document.body.innerText.includes('ne répond pas')", 10)  # le message bref s'efface
    assert not g.erreurs


def test_recherche_le_dernier_mot_gagne(navigateur, pc):
    attente = {}

    def servir(r):
        q = r.request.url.split("q=")[1].split("&")[0]
        if q == "basilic":
            attente["r"] = r  # retenue : elle arrivera après la suivante
            return
        if q == "panne":
            r.fulfill(status=503, body="{}")
            return
        r.fulfill(json={"resultats": [{"chemin": f"X/{q}.md", "categorie": "X", "extrait": q}], "lobes": []})
    g = _page(navigateur, pc, avant=lambda g: g.route("**/api/chercher?*", servir))
    _pret(g)
    champ = g.locator("#recherche")
    champ.fill("basilic")
    g.wait_for_timeout(500)
    champ.fill("carotte")
    g.locator("#resultats-recherche li").first.wait_for()
    attente["r"].fulfill(json={"resultats": [{"chemin": "X/basilic.md", "categorie": "X", "extrait": "basilic"}], "lobes": []})
    g.wait_for_timeout(300)
    assert "carotte" in g.inner_text("#resultats-recherche") and "basilic" not in g.inner_text("#resultats-recherche")
    champ.fill("panne")
    champ.press("Enter")
    g.wait_for_timeout(500)
    assert not g.locator("#panneau-fiche.ouvert").count() and "réessaie" in g.inner_text("#compteur-recherche")


def test_entree_tout_de_suite_apres_le_mot_montre_les_resultats(navigateur, pc):
    """Écrire puis toucher Entrée (ou la loupe du clavier) sans attendre : la recherche en route annulait celle d'Entrée (TASK-142)."""
    g = _page(navigateur, pc)
    _pret(g)
    champ = g.locator("#recherche")
    for mot in ("point", "fiche"):
        g.evaluate("""(m) => { const c = document.querySelector('#recherche'); c.focus(); c.value = m; c.dispatchEvent(new InputEvent('input', { bubbles: true }));
          c.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); c.dispatchEvent(new InputEvent('input', { bubbles: true })); }""", mot)
        _attendre(g, "document.querySelector('#panneau-resultats').classList.contains('ouvert')", 8)
        g.evaluate("S2B.basculerPanneau('panneau-resultats', false)")
    champ.fill("zzzqqq")
    champ.press("Enter")
    _attendre(g, "document.body.textContent.includes('Aucun résultat pour « zzzqqq ».')", 8)


def test_evolution_niveau_et_jalons(navigateur, pc):
    g = _page(navigateur, pc)
    _pret(g)
    assert "maximal" not in g.evaluate("document.body.textContent")
    g.evaluate("S2B.basculerPanneau('panneau-evolution', true)")
    g.locator("#evolution-bilan .evol-niveau b").wait_for()
    texte = g.inner_text("#evolution-bilan")
    assert "Niveau 2" in texte and "Prochain niveau à 50 : Jeune cerveau" in texte and "maximal" not in texte
    assert g.locator(".evol-jalons li").count() == 7 and g.locator(".evol-jalons .proche").count() <= 1
    assert g.locator("#ligne-du-temps li").count() > 3
    for b in g.locator(".evol-jauge").all():  # une barre se lit aussi à voix haute
        assert b.get_attribute("aria-label") and int(b.get_attribute("aria-valuenow")) <= int(b.get_attribute("aria-valuemax"))


def test_clavier_panneaux_et_fenetres(navigateur, pc):
    g = _page(navigateur, pc)
    _pret(g)
    n, chemin = 0, []
    while g.evaluate("document.activeElement.id") != "btn-apprendre":
        g.keyboard.press("Tab")
        n += 1
        chemin.append(g.evaluate("(e => e.tagName + '#' + e.id + '.' + e.className)(document.activeElement)"))
        assert n < 25, chemin
        assert g.evaluate("!document.activeElement.closest('.panneau:not(.ouvert)')")
    g.keyboard.press("Enter")
    g.wait_for_timeout(700)
    assert g.evaluate("!!document.activeElement.closest('#panneau-apprendre')")
    g.keyboard.press("Escape")
    g.wait_for_timeout(300)
    assert g.evaluate("document.activeElement.id") == "btn-apprendre"
    # une fenêtre : Tab reste dedans, et le curseur revient d'où il était
    g.evaluate("window.dispatchEvent(new Event('s2b-journal'))")
    g.wait_for_selector("#fenetre:not([hidden])")
    g.wait_for_timeout(300)
    for touche in ["Tab"] * 12 + ["Shift+Tab"] * 12:
        g.keyboard.press(touche)
        assert g.evaluate("!!document.activeElement.closest('#fenetre')"), touche
    g.keyboard.press("Escape")
    g.wait_for_timeout(300)
    assert g.evaluate("document.activeElement.id") == "btn-apprendre" and not g.erreurs


def test_reglage_refuse_revient_et_le_dit(navigateur, pc):
    def avant(g):
        g.route("**/api/reglages", lambda r: r.fulfill(status=503, json={"detail": "disque plein"}) if r.request.method == "POST" else r.continue_())
    g = _page(navigateur, pc, avant=avant)
    _pret(g)
    g.evaluate("window.S2B.basculerPanneau('panneau-reglages', true)")
    case = g.locator("#panneau-reglages label:has-text('créer une nouvelle catégorie') input")
    case.wait_for()
    avant_ = case.is_checked()
    case.click()
    g.wait_for_selector(".erreur-reglage")
    assert case.is_checked() == avant_ and "disque plein" in g.inner_text(".erreur-reglage")


def test_image_au_nom_bizarre_la_fiche_s_ouvre(navigateur, pc):
    fiche = {"entete": {"titre": "Budget", "categorie": "X"}, "markdown": "# Budget\n\n![b](budget%.jpg)\n\nLe texte."}
    g = _page(navigateur, pc, avant=lambda g: g.route("**/api/fiche?*", lambda r: r.fulfill(json=fiche)))
    _pret(g)
    g.evaluate("window.S2B.ouvrirFiche('X/budget.md')")
    g.wait_for_selector("#panneau-fiche.ouvert")
    assert "Le texte." in g.inner_text("#fiche-contenu") and not g.erreurs


def test_tri_une_seule_verite(navigateur, pc):
    resume = {"garder": 1, "revoir": 1, "ecarter": 1, "decides": 0, "en_cours": 3, "revoir_seuls": 1, "a_lire": 0, "a_classer": 0}
    elements = [{"source": f"s{i}", "titre": f"Vidéo {v}", "verdict": v, "garde": v != "ecarter", "image": False} for i, v in enumerate(("garder", "revoir", "ecarter"))]
    etat = {"panne": False}

    def avant(g):
        g.route("**/api/tri", lambda r: r.fulfill(json={"actif": False, "statut": {"phase": "fini"}, "resume": resume, "criteres": {}}))
        g.route("**/api/tri/elements*", lambda r: r.fulfill(status=503, json={"detail": "occupé"}) if etat["panne"] else r.fulfill(json={"elements": elements}))
    g = _page(navigateur, pc, largeur=360, avant=avant)
    _pret(g)
    g.evaluate("window.S2B.basculerPanneau('panneau-apprendre', true)")
    g.locator("#tri-carte button").last.click()
    g.wait_for_selector(".pied-tri")
    assert "Tu gardes 2 vidéo(s) et tu en écartes 1" in g.inner_text(".pied-tri")
    # au doigt sur un petit écran : rien ne recouvre les boutons
    for nom in ("Tout garder dans cet onglet", "Tout écarter dans cet onglet"):
        b = g.locator(f"#fenetre button:has-text('{nom}')")
        b.scroll_into_view_if_needed()
        assert b.evaluate("(e) => { const r = e.getBoundingClientRect(); return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === e; }"), nom
    etat["panne"] = True
    g.locator(".onglet-tri").nth(1).click()
    g.locator("#fenetre button:has-text('Réessayer')").wait_for()
    assert not g.locator(".pied-tri").count()  # rien à appliquer sur une liste qu'on n'a pas lue


def test_les_panneaux_ne_s_accumulent_pas_en_memoire(navigateur, pc):
    g = _page(navigateur, pc)
    _pret(g)
    cdp = g.context.new_cdp_session(g)

    def compter(fois):
        for _ in range(fois):
            for p in ("panneau-apparence", "panneau-reglages"):
                g.evaluate(f"window.S2B.basculerPanneau('{p}', true)")
                g.wait_for_timeout(250)
        g.evaluate("window.S2B.basculerPanneau('panneau-reglages', false)")
        g.wait_for_timeout(500)
        cdp.send("HeapProfiler.collectGarbage")
        return {m["name"]: m["value"] for m in cdp.send("Performance.getMetrics")["metrics"]}
    cdp.send("Performance.enable")
    a = compter(4)
    b = compter(12)
    assert b["JSEventListeners"] - a["JSEventListeners"] < 700, (a["JSEventListeners"], b["JSEventListeners"])
    assert b["Nodes"] - a["Nodes"] < 4000, (a["Nodes"], b["Nodes"])


def _contraste(g, selecteur):
    """Rapport de contraste mesuré : la couleur du texte contre le fond réellement dessiné derrière."""
    return g.evaluate("""(s) => {
      const e = document.querySelector(s), lire = (c) => { const x = document.createElement('canvas').getContext('2d'); x.fillStyle = '#000'; x.fillStyle = c; x.fillRect(0, 0, 1, 1); return x.getImageData(0, 0, 1, 1).data; };
      const brut = (c) => { const x = document.createElement('canvas').getContext('2d', { willReadFrequently: true }); x.clearRect(0, 0, 1, 1); x.fillStyle = c; x.fillRect(0, 0, 1, 1); return x.getImageData(0, 0, 1, 1).data; };
      const pile = []; for (let n = e; n; n = n.parentElement) pile.unshift(brut(getComputedStyle(n).backgroundColor));
      let f = [255, 255, 255]; for (const p of pile) { const a = p[3] / 255; f = f.map((v, i) => p[i] * a + v * (1 - a)); }
      const lum = (c) => { const l = [...c].slice(0, 3).map((v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * l[0] + .7152 * l[1] + .0722 * l[2]; };
      const a = lum(lire(getComputedStyle(e).color)), b = lum(f); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); }""", selecteur)


@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_telephone_lisible_dans_les_deux_themes(navigateur, pc, theme):
    c = navigateur.new_context(viewport={"width": 360, "height": 800}, is_mobile=True, has_touch=True, ignore_https_errors=True, locale="fr-CA")
    c.add_cookies([{"name": "s2b_jeton", "value": _jeton_navigateur(pc), "url": f"https://127.0.0.1:{pc.port_lan}/", "secure": True, "httpOnly": True, "sameSite": "Strict"}])
    c.add_init_script(f"localStorage.setItem('s2b-ecran-accueil', 'tableau'); localStorage.setItem('s2b-theme', '{theme}');")
    g = c.new_page()
    g.goto(f"https://127.0.0.1:{pc.port_lan}/?ouverture=0")
    g.wait_for_selector(".tb-carte h3", timeout=30000)
    g.evaluate(f"document.documentElement.dataset.theme = '{theme}'")
    g.wait_for_timeout(300)
    for s in (".tb-carte h3", ".tb-carte p"):
        assert _contraste(g, s) >= 4.5, (theme, s, _contraste(g, s))
    assert g.locator(".micro-bouton").count() == 0  # TASK-137 : le clavier du téléphone a déjà le sien


FAUX_MICRO = """
  window.__micro = { ouverts: 0, fermes: 0, demandes: [] };
  navigator.mediaDevices.getUserMedia = async (c) => {
    window.__micro.demandes.push(JSON.parse(JSON.stringify(c)));
    if (window.__refus) throw new DOMException('non', window.__refus);
    const x = new AudioContext(), o = x.createOscillator(), g = x.createGain(), d = x.createMediaStreamDestination();
    g.gain.value = 0.3; o.connect(g); g.connect(d); o.start(); setTimeout(() => { g.gain.value = 0; }, 900);
    window.__micro.ouverts += 1;
    d.stream.getTracks().forEach((t) => { const s = t.stop.bind(t); t.stop = () => { window.__micro.fermes += 1; s(); }; });
    return d.stream;
  };
"""


@pytest.mark.parametrize("accueil, bouton", [("graphe", "#btn-micro"), ("tableau", ".micro-champ")])
def test_micro_parler_ecrit_dans_la_recherche(navigateur, pc, accueil, bouton):
    """TASK-137 : un clic, on parle, la phrase finit seule; les mots vont dans la recherche et le micro est refermé."""
    recus = []

    def avant(g):
        g.add_init_script(FAUX_MICRO)
        g.route("**/api/dictee", lambda r: r.fulfill(json={"pret": True}) if r.request.method == "GET" else (
            recus.append(len(r.request.post_data_buffer or b"")), r.fulfill(json={"texte": "Cherche du pain.", "recherche": "pain"})))
        g.route("**/api/dictee/preparer", lambda r: r.fulfill(json={"pret": True}))

    g = _page(navigateur, pc, accueil, avant=avant)
    g.locator(bouton).click()
    champ = "#recherche" if accueil == "graphe" else ".tb-recherche input"
    _attendre(g, f"document.querySelector('{champ}').value === 'pain'")
    assert g.evaluate(f"document.activeElement === document.querySelector('{champ}')"), "prêt à être corrigé"
    m = g.evaluate("window.__micro")
    assert m["ouverts"] == m["fermes"] == 1 and recus and recus[0] > 0
    assert "video" not in m["demandes"][0], "jamais la caméra"
    assert g.locator(".micro-bulle").is_hidden() and not g.erreurs


def test_micro_annuler_et_refus(navigateur, pc):
    envois = []

    def avant(g):
        g.add_init_script(FAUX_MICRO)
        g.route("**/api/dictee", lambda r: r.fulfill(json={"pret": True}) if r.request.method == "GET" else (envois.append(1), r.fulfill(json={})))
        g.route("**/api/dictee/preparer", lambda r: r.fulfill(json={"pret": True}))

    g = _page(navigateur, pc, avant=avant)
    g.locator("#btn-micro").click()
    _attendre(g, "document.querySelector('.micro-bulle').dataset.etat === 'ecoute'")
    g.keyboard.press("Escape")
    _attendre(g, "document.querySelector('.micro-bulle').hidden && window.__micro.fermes === 1")
    g.evaluate("window.__refus = 'NotAllowedError'")
    g.locator("#btn-micro").click()
    _attendre(g, "document.querySelector('#toasts').innerText.includes('bloqué')")
    assert not envois and g.locator(".micro-bulle").is_hidden() and not g.erreurs


def test_micro_dans_une_fenetre_etroite(navigateur, pc):
    """Le bouton est dans le menu ☰, qui se referme au clic : la bulle reste à l'écran, ses deux boutons entiers."""
    def avant(g):
        g.add_init_script(FAUX_MICRO.replace("}, 900)", "}, 60000)"))
        g.route("**/api/dictee", lambda r: r.fulfill(json={"pret": True}))
        g.route("**/api/dictee/preparer", lambda r: r.fulfill(json={"pret": True}))

    g = _page(navigateur, pc, largeur=480, avant=avant)
    g.locator(".barre button[aria-expanded]", has_text="☰").click()
    g.locator("#btn-micro").click()
    _attendre(g, "document.querySelector('.micro-bulle').dataset.etat === 'ecoute'")
    g.wait_for_timeout(200)
    for r in g.evaluate("[...document.querySelectorAll('.micro-bulle, .micro-bulle button')].map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, e.scrollWidth - e.clientWidth]; })"):
        assert r[0] >= 0 and r[1] <= 480 and r[2] > 40 and r[3] <= 1, r
    g.locator(".micro-bulle button", has_text="Annuler").click()
    _attendre(g, "document.querySelector('.micro-bulle').hidden")


@pytest.mark.parametrize("fin", ["seule", "J’ai fini", "Annuler", "Escape"])
def test_micro_dans_la_fenetre_fiches_du_cerveau(navigateur, pc, fin):
    """TASK-138 : la fenêtre Fiches de l'accueil a son micro, et toucher la bulle ne ferme pas la fenêtre."""
    def avant(g):
        g.add_init_script(FAUX_MICRO if fin == "seule" else FAUX_MICRO.replace("}, 900)", "}, 60000)"))
        g.route("**/api/dictee", lambda r: r.fulfill(json={"pret": True} if r.request.method == "GET" else {"texte": "Du pain.", "recherche": "pain"}))
        g.route("**/api/dictee/preparer", lambda r: r.fulfill(json={"pret": True}))

    g = _page(navigateur, pc, "cerveau", avant=avant)
    _attendre(g, "document.body.classList.contains('cerveau3d-ouvert') && !!window.S2BEcrins")
    g.evaluate("window.S2BEcrins.fiches()")
    g.locator(".ecrin-outils .micro-champ").click()
    _attendre(g, "document.querySelector('.micro-bulle').dataset.etat === 'ecoute'")
    g.wait_for_timeout(500)
    if fin == "Escape":
        g.keyboard.press("Escape")
    elif fin != "seule":
        g.locator(".micro-bulle button", has_text=fin).click()
    champ = "document.querySelector('.ecrin-recherche')"
    _attendre(g, "document.querySelector('.micro-bulle').hidden")
    g.wait_for_timeout(500)
    assert g.locator(".ecrin-galerie").is_visible(), "la fenêtre reste ouverte"
    assert g.evaluate(champ + ".value") == ("pain" if fin in ("seule", "J’ai fini") else "") and not g.erreurs


def _cerveau(navigateur, pc, **o):
    g = _page(navigateur, pc, "cerveau", **o)
    _attendre(g, "!!window.S2BCerveau3D && !!S2BCerveau3D._etat().attEveil && S2BCerveau3D._etat().fiches.length > 0", 60)
    return g


def test_chaque_bouton_a_sa_reaction(navigateur, pc):
    """TASK-139, OWNER : « il faut qu'il s'active un peu, mais pas pareil à chaque fois, unique à chaque tâche »."""
    g = _cerveau(navigateur, pc)
    r = g.evaluate("""(() => {
      const C = S2BCerveau3D, E = C._etat(), l = {};
      const boutons = [...document.querySelectorAll('.c3d-option')].map((b) => b.dataset.cle);
      for (const cle of C.reactions()) {
        E.reaction = null; const oui = C.reagir(cle), t0 = E.temps;
        const g = [0.2, 0.5, 0.9, 1.3].map((x) => { const v = E.reaction.r.geste(x); return ['x', 'y', 'z', 's'].map((k) => +(v[k] || 0).toFixed(3)); });
        const fin = E.reaction.r.geste(E.reaction.r.duree + 0.5);
        l[cle] = { oui, vague: [...E.attEveil.array].map((a) => (a < 0 ? -1 : +(a - t0).toFixed(2))).join(), touches: [...E.attEveil.array].filter((a) => a >= 0).length,
          couleur: E.matN.uniforms.uEveilC.value.getHexString(), geste: JSON.stringify(g), fin: Math.max(...['x', 'y', 'z', 's'].map((k) => Math.abs(fin[k] || 0))) };
      }
      E.reaction = null; return { boutons, l };
    })()""")
    assert set(r["boutons"]) == set(r["l"]), "un bouton sans réaction"
    for quoi in ("vague", "couleur", "geste"):
        assert len({x[quoi] for x in r["l"].values()}) == len(r["l"]), f"deux boutons font la même chose : {quoi}"
    for cle, x in r["l"].items():
        assert x["oui"] and x["touches"] > 0 and x["fin"] < 0.012, (cle, x["touches"], x["fin"])  # le cerveau revient toujours à sa place


def test_la_reaction_finit_et_rend_le_cerveau_intact(navigateur, pc):
    g = _cerveau(navigateur, pc)
    _attendre(g, "!S2BCerveau3D._etat().naissance && !S2BCerveau3D._etat().intro", 60)
    lire = "(() => { const E = S2BCerveau3D._etat(); return [E.liens.material.opacity, E.dendrites.material.opacity, E.actifs[0].uniforms.uVoile.value, E.matN.uniforms.uEveilE.value, E.cerveau.rotation.x, E.cerveau.rotation.z].map((x) => +x.toFixed(4)); })()"
    avant = g.evaluate(lire)
    g.evaluate("S2BCerveau3D.reagir('mutations')")
    _attendre(g, "S2BCerveau3D._etat().matN.uniforms.uEveilE.value > 0.5")
    _attendre(g, "S2BCerveau3D._etat().reaction === null && !S2BCerveau3D._etat().poseVive", 90)
    g.wait_for_timeout(400)
    assert g.evaluate(lire) == avant and not g.erreurs


def test_le_cerveau_glisse_et_ne_saute_jamais(navigateur, pc):
    """TASK-152, OWNER : « c'est saccadé… on veut ça fluide ». Avant : 13 degrés en une image d'un bouton à l'autre, 3,35 % au départ d'Évolution."""
    g = _cerveau(navigateur, pc)
    lire = """(suite) => { const l = S2BCerveau3D._essai.trajet(suite, 6), u = [57.2958, 57.2958, 57.2958, 100]; let pas = 0, ampleur = 0;
      l.forEach((p, i) => p.forEach((v, k) => { ampleur = Math.max(ampleur, Math.abs(v * u[k])); if (i) pas = Math.max(pas, Math.abs(v - l[i - 1][k]) * u[k]); }));
      return { pas, ampleur, fin: Math.max(...l.at(-1).map(Math.abs)) }; }"""
    for cle in g.evaluate("S2BCerveau3D.reactions()"):
        r = g.evaluate(lire, [[0, cle]])
        assert r["pas"] < 0.7 and r["ampleur"] > 1 and r["fin"] < 1e-4, (cle, r)  # doux, mais on le voit encore
    r = g.evaluate(lire, [[0, "mutations"], [0.9, "reglages"], [1.15, "evolution"], [1.5, "fiches"], [2.4, "boite"]])
    assert r["pas"] < 1.1 and r["fin"] < 1e-4, r
    # le même mouvement, peu importe la vitesse de l'écran
    a, b = (g.evaluate("(n) => S2BCerveau3D._essai.trajet([[0, 'fiches']], 2, n).filter((_, i) => i % (n / 30) === 0).map((p) => p[1])", n) for n in (30, 240))
    assert max(abs(x - y) for x, y in zip(a, b)) < 0.03


def test_changer_de_bouton_en_plein_mouvement(navigateur, pc):
    g = _cerveau(navigateur, pc)
    _attendre(g, "!S2BCerveau3D._etat().naissance && !S2BCerveau3D._etat().intro", 60)
    g.evaluate("S2BCerveau3D.reagir('mutations')")
    _attendre(g, "S2BCerveau3D._etat().matN.uniforms.uEveilE.value > 0.5")
    assert g.evaluate("S2BCerveau3D.reagir('reglages') && S2BCerveau3D._etat().reaction.suite") == "reglages"  # la lueur s'efface d'abord
    _attendre(g, "(S2BCerveau3D._etat().reaction || {}).cle === 'reglages'")
    assert g.evaluate("Math.abs(S2BCerveau3D._etat().pose.y)") > 0.01  # le mouvement d'avant continue, il n'est pas coupé
    _attendre(g, "!S2BCerveau3D._etat().reaction && !S2BCerveau3D._etat().poseVive", 90)
    assert g.evaluate("S2BCerveau3D._etat().matN.uniforms.uEveilE.value") == 0 and not g.erreurs


def test_la_fenetre_s_ouvre_apres_la_reaction(navigateur, pc):
    g = _cerveau(navigateur, pc)
    g.evaluate("document.querySelector('.c3d-option[data-cle=reglages]').click()")
    assert g.evaluate("S2BCerveau3D._etat().reaction.cle") == "reglages"
    assert not g.evaluate("document.body.classList.contains('ecrin-ouvert')")
    _attendre(g, "document.querySelector('#panneau-reglages').classList.contains('ouvert')", 5)
    # une autre option, fenêtre ouverte : tout de suite, le cerveau est caché de toute façon
    g.evaluate("document.querySelector('.c3d-option[data-cle=evolution]').click()")
    assert g.evaluate("document.querySelector('#panneau-evolution').classList.contains('ouvert')")
    assert not g.erreurs


def test_fiches_s_ouvre_par_petits_paquets(navigateur, tmp_path):
    """TASK-152 : 120 cartes d'un coup figeaient le cerveau pendant que la vitre s'ouvre."""
    a = Appareil(tmp_path / "gros", "PC", n=150)
    try:
        g = _cerveau(navigateur, a)
        cartes = "document.querySelectorAll('.ecrin-galerie .ecrin-grille:not(.ecrin-moins) .ecrin-carte').length"
        assert g.evaluate(f"(() => {{ S2BEcrins.fiches('fiches'); return {cartes}; }})()") == 24
        _attendre(g, f"{cartes} === 120", 40)
        assert "30" in g.inner_text(".ecrin-suite") and not g.erreurs
    finally:
        a.fermer()


def test_deux_clics_rapides_n_ouvrent_que_le_dernier(navigateur, pc):
    g = _cerveau(navigateur, pc)
    g.evaluate("document.querySelector('.c3d-option[data-cle=reglages]').click(); document.querySelector('.c3d-option[data-cle=evolution]').click()")
    _attendre(g, "document.querySelector('#panneau-evolution').classList.contains('ouvert')", 5)
    g.wait_for_timeout(700)
    assert not g.evaluate("document.querySelector('#panneau-reglages').classList.contains('ouvert')")


def test_curseur_reactions_a_zero_et_moins_de_mouvement(navigateur, pc):
    g = _cerveau(navigateur, pc)
    g.evaluate("S2BCerveau3D.poserEq({ reactions: 0 }, false)")
    g.evaluate("document.querySelector('.c3d-option[data-cle=reglages]').click()")
    assert g.evaluate("document.querySelector('#panneau-reglages').classList.contains('ouvert')"), "sans réaction, aucune attente"
    assert not g.evaluate("S2BCerveau3D._etat().reaction")
    h = _cerveau(navigateur, pc, reduced_motion="reduce")
    h.evaluate("document.querySelector('.c3d-option[data-cle=evolution]').click()")
    assert h.evaluate("document.querySelector('#panneau-evolution').classList.contains('ouvert')")
    h.wait_for_timeout(600)
    assert h.evaluate("(() => { const r = S2BCerveau3D._etat().cerveau.rotation; return [r.x, r.z]; })()") == [0, 0]


def test_pendant_une_recherche_la_souris_ne_touche_que_les_fiches_trouvees(navigateur, pc):
    """TASK-140, OWNER : « j'ai cherché poulet… un des points, c'était pas du poulet »."""
    g = _cerveau(navigateur, pc)
    _attendre(g, "!S2BCerveau3D._etat().naissance && !S2BCerveau3D._etat().intro", 60)
    g.evaluate("S2BCerveau3D.poserEq({ mouvement: 0 }, false)")
    trouvee = g.evaluate("S2BCerveau3D._etat().fiches[0].id")
    g.route("**/api/chercher?*", lambda r: r.fulfill(json={"resultats": [{"chemin": trouvee, "categorie": trouvee.split("/")[0], "resume": "", "extrait": ""}], "lobes": []}))
    g.evaluate("(() => { const c = document.querySelector('#recherche'); c.value = 'poulet'; c.dispatchEvent(new Event('input')); })()")
    _attendre(g, "(S2BCerveau3D._etat().rechercheIds || new Set()).size === 1")
    g.wait_for_timeout(1500)
    touchees = g.evaluate("""(async () => {
      const E = S2BCerveau3D._etat(), can = E.rendu.domElement, r = can.getBoundingClientRect(), vus = new Set();
      for (const f of E.fiches) {
        const p = E.camera.position.clone().set(E.pos[f.i * 3], E.pos[f.i * 3 + 1], E.pos[f.i * 3 + 2]); E.cerveau.localToWorld(p); p.project(E.camera);
        can.dispatchEvent(new PointerEvent('pointermove', { clientX: r.left + (p.x + 1) / 2 * r.width, clientY: r.top + (1 - p.y) / 2 * r.height, pointerType: 'mouse' }));
        if (E.survolFiche >= 0) vus.add(E.fiches.find((x) => x.i === E.survolFiche).id);
      }
      return [...vus];
    })()""")
    assert touchees == [trouvee]


def test_la_loupe_est_prete_a_ecrire_tout_de_suite(navigateur, pc):
    """TASK-141 : le champ prenait 30 ms à être prêt; la première lettre se perdait, parfois tout le texte."""
    g = _cerveau(navigateur, pc)
    for _ in range(3):
        g.locator("#btn-chercher").click()
        g.keyboard.type("Général Tao")
        g.wait_for_timeout(700)
        assert g.input_value("#recherche") == "Général Tao" and g.locator("#recherche").is_visible()
        g.keyboard.press("Escape")
        g.keyboard.press("Escape")
        _attendre(g, "!document.body.classList.contains('recherche-ouverte')", 5)
