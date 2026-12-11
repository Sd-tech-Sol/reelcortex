"""Pilote isolé de Boulangerie : périmètre et assets réellement servis."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "reelcortex" / "web"


def test_pilote_limite_a_la_boulangerie_et_non_aux_lobes():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    predicat = re.search(r"  const estBoulangerie = .+?;", atlas, re.S).group()
    js = predicat + """
const assert = require('node:assert/strict');
const cat = {nom: '01_COOKING_RECIPES'};
assert.ok(estBoulangerie(cat, 'Bread', [{}]));
assert.ok(estBoulangerie(cat, ' Boulangerie ', [{}]));
assert.ok(estBoulangerie(cat, 'Baking', [{}]));
assert.ok(!estBoulangerie(cat, 'Soups', [{}]));
assert.ok(!estBoulangerie(cat, 'Bread', []));
assert.ok(!estBoulangerie({...cat, lobe: true}, 'Bread', [{}]));
assert.ok(!estBoulangerie({nom:'02_CAMPING_OUTDOORS'}, 'Bread', [{}]));
"""
    subprocess.run([node, "-e", js], check=True, timeout=15)


def test_diorama_assets_locaux_et_labels_anglais():
    from fastapi.testclient import TestClient
    from reelcortex.serveur import creer_app

    client = TestClient(creer_app(None), base_url="http://127.0.0.1:8765")
    for nom in ("atlas_diorama.js", "atlas_diorama_logiciel.js"):
        res = client.get("/web/" + nom)
        assert res.status_code == 200
        assert "javascript" in res.headers["content-type"]
        assert res.content == (WEB / nom).read_bytes()
    en = json.loads((ROOT / "reelcortex/langues/en.json").read_text(encoding="utf-8"))
    assert en["Découvrir l’atelier 3D (pilote)"] == "Explore the 3D workshop (pilot)"
    assert en["Entrer dans l’atelier"] == "Enter the workshop"
