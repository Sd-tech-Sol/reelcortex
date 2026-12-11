"""Destinations de BrainCraft (TASK-045) : les fiches liées à un lieu y sont rangées (Lune, Mars, station, fonds
marins, montagne, îles du ciel), « mars » le mois ne mène pas sur Mars; le voyage est branché. Avec Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "reelcortex" / "web"
SCRIPT = r"""
const fs = require('fs');
global.window = { CerveauLibs: { THREE: {} }, addEventListener() {}, dispatchEvent() {} };
global.addEventListener = () => {}; global._t = (s) => s; global._tp = (n, m) => `${n} ${m}`;
global.location = { search: '' }; global.document = { documentElement: { hasAttribute: () => false } };
eval(fs.readFileSync(process.argv[2], 'utf8'));
const r = window.S2BBrainCraft.lieuxDe(JSON.parse(process.argv[3]));
console.log(JSON.stringify(Object.fromEntries([...r].map(([k, v]) => [k, v.map((x) => x.titre)]))));
"""


def lieux(tmp_path, fiches):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    f = tmp_path / "essai.js"
    f.write_text(SCRIPT, encoding="utf-8")
    p = subprocess.run([node, str(f), str(WEB / "braincraft.js"), json.dumps(fiches)], capture_output=True, encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def test_fiches_rangees_dans_leur_lieu(tmp_path):
    r = lieux(tmp_path, [{"titre": "Apollo 11 sur la Lune"}, {"titre": "Le rover sur Mars"}, {"titre": "La fusée Falcon 9"},
                         {"titre": "Plongée avec les requins"}, {"titre": "Ascension de l’Everest"}, {"titre": "Vol en parapente"},
                         {"titre": "Recette de pâtes", "categorie": "01_CUISINE"}, {"titre": "Une fiche", "categorie": "06_ESPACE"},
                         {"titre": "Le marché", "resume": "ouvert en mars 2024"}])
    assert r == {"lune": ["Apollo 11 sur la Lune"], "mars": ["Le rover sur Mars"], "station": ["La fusée Falcon 9", "Une fiche"],
                 "ocean": ["Plongée avec les requins"], "montagne": ["Ascension de l’Everest"], "ciel": ["Vol en parapente"]}


def test_aucun_lieu_sans_fiche(tmp_path):
    assert lieux(tmp_path, [{"titre": "Recette de pâtes"}, {"titre": "Nœud de chaise"}]) == {}


def test_voyage_branche():
    js = (WEB / "braincraft.js").read_text(encoding="utf-8")
    for attendu in ("function genererLieu", "function vehicule", "function voyager", "voyager: voyagerVers", "bc-voile", "monde.legere",
                    "⬅ Retour : {0}"):  # le véhicule ramène au monde de la planète (TASK-049)
        assert attendu in js


def test_mots_entiers_pour_les_fonds_marins(tmp_path):
    """Essai usager : « hammer » (marteau) et « marinade » menaient aux fonds marins."""
    r = lieux(tmp_path, [{"titre": "Drill into tile, no hammer mode", "categorie": "05_DIY"},
                         {"titre": "Lemon marinade for chicken", "categorie": "01_CUISINE"},
                         {"titre": "Snorkeling in the sea", "categorie": "02_PLEIN_AIR"}])
    assert r == {"ocean": ["Snorkeling in the sea"]}
