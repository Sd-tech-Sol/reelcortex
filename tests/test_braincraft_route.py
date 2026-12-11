"""Régression du trajet automatique de BrainCraft : le moteur suit des cases marchables."""

import shutil
import subprocess
from pathlib import Path

import pytest


WEB = Path(__file__).resolve().parents[1] / "reelcortex" / "web"


def test_trajet_contourne_angle_et_mur_sans_sauter_sur_un_bloc(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node absent")
    essai = tmp_path / "trajet.cjs"
    essai.write_text(r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
global.window = { CerveauLibs: { THREE: {} } };
global.addEventListener = () => {};
global._t = (s) => s; global._tp = (n, t) => n + ' ' + t;
global.location = { search: '' };
global.document = { documentElement: { hasAttribute: () => false } };
eval(fs.readFileSync(process.argv[2], 'utf8'));

const { _tracerRoute: route, _pasRoute: pasRoute } = window.S2BBrainCraft;
const W = 12;
const sol = new Map();
const vide = new Set();
const murs = new Map();
const key = (x,z) => [Math.floor(x),Math.floor(z)].join(',');
const hauteur = (x,z) => sol.get(key(x,z)) ?? 6;
const solSous = (x,z,y) => vide.has(key(x,z)) ? 0 : Math.min(hauteur(x,z), Math.floor(y+1.05)+1);
const place = (x,z,y) => {
  if (vide.has(key(x,z))) return false;
  const mur = murs.get(key(x,z));
  return !mur || y >= mur;
};
const marche = (x,z,n) => pasRoute({ W }, solSous, place, x, z, n);
const depart = { x: 2.27, z: 2.86, y: 6 };
const fin = (x,z,y) => x === 8.5 && z === 6.5 && y === 7;

// Mur face au départ diagonal; seul son passage à z = 7 est ouvert.
for (let j=1; j<=10; j++) if (j!==7) murs.set(key(5,j), 9);
murs.set(key(3,2), 9);
murs.set(key(2,3), 9);
vide.add(key(4,6));
sol.set(key(7,7), 7); sol.set(key(8,7), 7); sol.set(key(8,6), 7);
assert.equal(marche(3.5,2.5,{y:6}),null);
assert.equal(marche(2.5,3.5,{y:6}),null);
assert.equal(marche(4.5,6.5,{y:6}),null);
sol.set(key(7,5), 9); assert.equal(marche(7.5,5.5,{y:6}),null);
const p = route(depart, marche, fin);
assert.ok(p && p.length > 10);
assert.deepEqual(p[0], { x:2.5, z:2.5, y:6 });
assert.deepEqual(p.at(-1), { x:8.5, z:6.5, y:7 });
assert.ok(p.some(q => q.x===5.5 && q.z===7.5));
for (let i=1; i<p.length; i++) {
    const q=p[i], prev=p[i-1];
    assert.equal(Math.abs(q.x-prev.x)+Math.abs(q.z-prev.z),1);
    assert.equal(marche(q.x,q.z,prev),q.y);
    assert.ok(!murs.has(key(q.x,q.z)) && !vide.has(key(q.x,q.z)));
}
murs.set(key(5,7), 9);
assert.equal(route(depart, marche, fin), null);
assert.equal(route(depart, marche, fin, 1), null);
""", encoding="utf-8")
    result = subprocess.run(
        [node, str(essai), str(WEB / "braincraft.js")], capture_output=True, text=True, timeout=25
    )
    assert result.returncode == 0, result.stderr


def test_le_trajet_automatique_ne_contourne_pas_la_porte_en_ouvrant_le_monde():
    js = (WEB / "braincraft.js").read_text(encoding="utf-8")
    # Le seul déclencheur doit rester la position physique dans la bâtisse.
    appels = [s.strip() for s in js.splitlines() if "entrerMonde(" in s and "function entrerMonde(" not in s]
    assert appels == ["if (lieu && !etat.dansMonde && !etat.portail) entrerMonde(lieu);"]
    assert "etat.ficheCherchee = null; etat.routeBat = null" in js  # annulation au clavier
    assert "if (!point && etat.auSol" in js  # saut manuel/ancien hors de ce trajet, pas de raccourci
