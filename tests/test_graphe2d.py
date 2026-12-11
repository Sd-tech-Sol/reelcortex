from pathlib import Path
import shutil
import subprocess

import pytest

WEB = Path(__file__).resolve().parents[1] / "reelcortex" / "web"


def test_silhouettes_et_opacite_sur_canvas():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r'''
const assert = require('node:assert/strict');
const {dessinerForme, couleurLien} = require(process.argv[1]);
function ops(forme) {
    const calls = [];
    const ctx = new Proxy({}, {get: (_, key) => (...args) => calls.push([key, ...args])});
    dessinerForme(ctx, 2, 4, 10, forme);
    return calls;
}
assert.equal(ops('sphere').filter(([k]) => k === 'arc').length, 1);
assert.equal(ops('cristal').filter(([k]) => k === 'lineTo').length, 5);
assert.equal(ops('diamant').filter(([k]) => k === 'lineTo').length, 3);
assert.equal(ops('anneau').filter(([k]) => k === 'arc').length, 2);
assert.deepEqual(ops('anneau').at(-1), ['fill', 'evenodd']);
assert.deepEqual(ops('inconnue'), ops('sphere'));
assert.equal(couleurLien('#12abff', .05), '#12abff0d');
assert.equal(couleurLien('#12abff', .5), '#12abff80');
assert.equal(couleurLien('#12abff', 1), '#12abffff');
'''
    result = subprocess.run([node, "-e", js, str(WEB / "graphe2d.js")], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr


def test_le_rendu_2d_charge_le_module_et_applique_les_reglages():
    page = (WEB / "index.html").read_text(encoding="utf-8")
    app = (WEB / "app.js").read_text(encoding="utf-8")
    assert page.index("/web/graphe2d.js") < page.index("/web/app.js")
    assert "S2BGraphe2D.dessinerForme" in app
    assert app.count("linkColor(couleurLien2D)") == 2
