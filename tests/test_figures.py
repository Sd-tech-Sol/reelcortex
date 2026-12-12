"""Figures du cerveau (TASK-041) : chaque figure place toutes les fiches (coordonnées finies, dans la figure), les
scènes sont bien formées et branchées. Exécuté avec Node (sauté s'il manque)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "reelcortex" / "web"
SCRIPT = r"""
const fs = require('fs');
global.window = { addEventListener() {}, dispatchEvent() {} };
global._t = (s) => s;
global.localStorage = { getItem: () => null, setItem() {} };
global.CustomEvent = class { constructor(t, o) { this.type = t; this.detail = o && o.detail; } };
eval(fs.readFileSync(process.argv[2], 'utf8'));
const F = window.S2BFigures;
const h = (t) => { let x = 2166136261; for (const c of String(t)) { x ^= c.charCodeAt(0); x = Math.imul(x, 16777619); } return (x >>> 0) / 4294967295; };
const sortie = { scenes: F.scenes.map((s) => ({ id: s.id, dispo: s.dispo, decor: s.decor, forme: s.forme })), dispos: {}, decors: Object.keys(F.decors) };
for (const [nom, f] of Object.entries(F.dispos)) {
  for (const K of [1, 4, 13, 23]) {
    const groupes = new Map(), noms = [];
    for (let k = 0; k < K; k++) { const g = `cat${k}`; noms.push(g); groupes.set(g, { tete: { id: `t${k}` }, membres: Array.from({ length: 3 + (k * 7) % 40 }, (_, j) => ({ id: `${g}/f${j}.md` })) }); }
    const places = {}; const noyau = { id: 'noyau' };
    f({ dispo: nom, groupes, noms, noyau, h, place: (n, x, y, z) => { places[n.id] = [x, y, z]; } });
    const attendus = [...groupes.values()].flatMap((g) => [g.tete.id, ...g.membres.map((m) => m.id)]);
    const manquants = attendus.filter((id) => !places[id]);
    const mauvais = Object.values(places).filter((p) => p.some((v) => !Number.isFinite(v)));
    const loin = Math.max(...Object.values(places).map((p) => Math.hypot(...p))) / F.etat.R;
    const uniques = new Set(Object.values(places).map((p) => p.map((v) => v.toFixed(1)).join(','))).size / Object.keys(places).length;
    sortie.dispos[`${nom}:${K}`] = { manquants: manquants.length, mauvais: mauvais.length, loin, uniques, lignes: F.etat.lignes.length };
  }
}
console.log(JSON.stringify(sortie));
"""


@pytest.fixture(scope="module")
def resultat(tmp_path_factory):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    f = tmp_path_factory.mktemp("fig") / "essai.js"
    f.write_text(SCRIPT, encoding="utf-8")
    p = subprocess.run([node, str(f), str(WEB / "figures.js")], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def test_scenes_bien_formees_sans_mandala(resultat):
    scenes = resultat["scenes"]
    assert len(scenes) == 47
    assert len({s["id"] for s in scenes}) == len(scenes)
    for s in scenes:
        assert s["dispo"] in {k.split(":")[0] for k in resultat["dispos"]}, s
        assert s["decor"] in resultat["decors"], s
        assert s["forme"] in {"defaut", "etoile", "cristal", "cellule", "anneau", "cube"}, s
    assert "mandala" not in {k.split(":")[0] for k in resultat["dispos"]}
    assert {"oeil", "arbre_cosmique", "fibonacci", "nebuleuse"} <= {s["dispo"] for s in scenes}


def test_chaque_figure_place_toutes_les_fiches(resultat):
    for cle, r in resultat["dispos"].items():
        assert r["manquants"] == 0 and r["mauvais"] == 0, cle
        assert r["loin"] < 3.5, cle          # reste dans la figure
        assert r["lignes"] > 0 or cle.startswith("nebuleuse"), cle  # la figure se dessine (la nébuleuse : ses nuages)
        if not cle.endswith(":1"):
            assert r["uniques"] > 0.6, cle   # pas toutes les fiches au même endroit


def test_branchement_dans_l_interface():
    page = (WEB / "index.html").read_text(encoding="utf-8")
    assert page.index("/web/figures.js") < page.index("/web/scenes.js") < page.index("/web/app.js")
    app = (WEB / "app.js").read_text(encoding="utf-8")
    for attendu in ("S2BFigures", "FG.dispos[dispo]", "FG.decors[dec]", "userData.anime", "s2b-clic-noeud", "s2b-figure", "face:"):
        assert attendu in app
    assert "S2BFigures.scenes" in (WEB / "scenes.js").read_text(encoding="utf-8")
    assert "reglagesFigures" in (WEB / "atelier.js").read_text(encoding="utf-8")
