"""Tableau de bord (TASK-085) : l'accueil de ReelCortex, sans 3D, construit sur les données existantes."""
from pathlib import Path
import json
import re
import shutil
import subprocess

import pytest

RACINE = Path(__file__).resolve().parents[1]
WEB = RACINE / "reelcortex" / "web"


def test_le_tableau_est_charge_apres_l_appli_et_avant_les_mises_a_jour():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert '<link rel="stylesheet" href="/web/tableau.css">' in html
    assert html.index('"/web/app.js"') < html.index('"/web/tableau.js"') < html.index('"/web/maj.js"')
    assert html.index('"/web/atlas.js"') < html.index('"/web/tableau.js"')


def test_aucune_nouvelle_route_serveur():
    """Le tableau lit le catalogue que l'appli diffuse déjà et cherche avec la recherche existante."""
    js = (WEB / "tableau.js").read_text(encoding="utf-8")
    assert set(re.findall(r"fetch\(`(/api/[a-z_]+)", js)) == {"/api/chercher"}
    assert "s2b-atlas-catalogue" in js and "/api/image?chemin=" in js
    app = (WEB / "app.js").read_text(encoding="utf-8")
    assert "new CustomEvent('s2b-atlas-catalogue', { detail: d })" in app


def test_le_graphe_ne_se_dessine_pas_sous_le_tableau():
    js = (WEB / "tableau.js").read_text(encoding="utf-8")
    assert "pauserRendu(v, 'tableau')" in js
    app = (WEB / "app.js").read_text(encoding="utf-8")
    # une pause posée avant la création du graphe (tableau ouvert au lancement) est appliquée dès sa création
    assert "if (etat.pauses.size) { try { etat.graphe.pauseAnimation(); }" in app


def test_trois_vues_et_l_accueil_toujours_le_cerveau():
    js = (WEB / "tableau.js").read_text(encoding="utf-8")
    for texte in ("_t('Fiches')", "_t('Graphe')", "_t('Atlas')", "_t('Cartes')", "_t('Lexique A–Z')"):
        assert texte in js
    assert "const CLE = 's2b-ecran-accueil'" in js and "lire(CLE, 'cerveau')" in js  # TASK-088 : le cerveau 3D par défaut
    assert "ecrire(CLE," not in js  # TASK-117 (OWNER) : passer par Fiches ou Graphe ne change plus l'accueil
    c3d = (WEB / "cerveau3d.js").read_text(encoding="utf-8")
    assert "localStorage.setItem('s2b-ecran-accueil', v)" in c3d  # seul ce réglage le change


def _ouverture(stocke: dict, recherche: str = "") -> bool:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r'''
const fs = require('node:fs'), vm = require('node:vm');
const [code, stocke, recherche] = [fs.readFileSync(process.argv[1], 'utf8'), JSON.parse(process.argv[2]), process.argv[3]];
const ls = new Map(Object.entries(stocke));
let jouee = false;
const env = { localStorage: { getItem: (k) => ls.get(k) ?? null, setItem: (k, v) => ls.set(k, v) },
  sessionStorage: { getItem: () => null, setItem() {}, removeItem() {} },
  location: { search: recherche, pathname: '/', hash: '' }, history: { replaceState() {} }, URLSearchParams,
  matchMedia: () => ({ matches: false }), performance: { now: () => 0 },
  document: { getElementById: () => null, createElement: () => { jouee = true; throw new Error('jouée'); } } };
env.window = env;
vm.createContext(env);
try { vm.runInContext(code, env); } catch (e) { if (!jouee) throw e; }
process.stdout.write(JSON.stringify({ active: env.S2BOuverture.active(), jouee }));
'''
    r = subprocess.run([node, "-e", js, str(WEB / "ouverture.js"), json.dumps(stocke), recherche],
                       capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_la_presentation_ne_joue_plus_d_office_quand_le_tableau_est_l_accueil():
    assert _ouverture({}) == {"active": False, "jouee": False}
    assert _ouverture({"s2b-ecran-accueil": "graphe"}) == {"active": True, "jouee": True}
    assert _ouverture({"s2b-ouverture": "oui"}) == {"active": True, "jouee": True}  # cochée dans Apparence
    assert _ouverture({"s2b-ecran-accueil": "graphe", "s2b-ouverture": "non"})["jouee"] is False
    assert _ouverture({}, "?ouverture=1")["jouee"] is True  # pour la filmer


def test_l_ancienne_derniere_vue_n_est_plus_lue():
    assert _ouverture({"s2b-accueil": "graphe"}) == {"active": False, "jouee": False}
    for f in WEB.glob("*.js"):
        assert "'s2b-accueil'" not in f.read_text(encoding="utf-8"), f.name


def test_textes_du_tableau_traduits():
    en = json.loads((RACINE / "reelcortex" / "langues" / "en.json").read_text(encoding="utf-8"))
    for fr, attendu in (("Ce que tu as appris", "What you have learned"), ("Lexique A–Z", "A–Z index"),
                        ("Récemment appris", "Recently learned"), ("recettes", "recipes"), ("Fiches", "Notes")):
        assert en[fr] == attendu
