"""Stabilité et personnalisation des mondes, sur données synthétiques."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess

import pytest

from reelcortex.atlas_identite import graine

WEB = Path(__file__).resolve().parents[1] / "reelcortex" / "web"


def test_identites_stables_et_distinctes(tmp_path):
    a, b = (tmp_path / nom / ".s2b" for nom in ("a", "b"))
    a.mkdir(parents=True)
    b.mkdir(parents=True)
    with ThreadPoolExecutor(8) as pool:
        valeurs = list(pool.map(graine, [a] * 20))
    x = valeurs[0]
    assert isinstance(x, str) and len(x) == 32 and set(valeurs) == {x}
    assert graine(b) not in (None, x)
    assert [p.name for p in a.iterdir()] == ["atlas-graine-v1"]
    copie = tmp_path / "demenage"
    shutil.copytree(a, copie)
    assert graine(copie) == x


def test_nouvelle_categorie_non_classee_apparait_dans_le_graphe(tmp_path):
    from fastapi.testclient import TestClient
    from reelcortex import demo
    from reelcortex.serveur import creer_app

    racine = tmp_path / "essai-synthetique"
    cfg = demo.creer(racine, images=False)
    client = TestClient(creer_app(cfg), base_url="http://127.0.0.1:8765")
    avant = client.get("/api/graphe").json()
    musique = racine / "97_MUSIQUE_STUDIO"
    musique.mkdir()
    (musique / "micro.md").write_text('---\ntitre: "Choisir un microphone"\n---\n# Fiche fictive\n', encoding="utf-8")
    apres = client.get("/api/graphe").json()
    assert avant["atlas_graine"] == apres["atlas_graine"] == graine(cfg.interne)
    assert str(racine) not in apres["atlas_graine"]
    assert any(r["nom"] == "97_MUSIQUE_STUDIO" and r["fiches"] == 1 for r in apres["regions"])
    assert any(n["categorie"] == "97_MUSIQUE_STUDIO" and n["sous_categorie"] == "" for n in apres["neurones"])


def test_plans_places_et_stations_sont_personnalises():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r"""
import assert from 'node:assert/strict';
globalThis.window=globalThis;
await import(process.argv[1]+'/atlas_generation.js');
const {planMonde,hauteurToit}=S2BAtlasGeneration;
const {postesDiorama,profilDiorama}=await import(process.argv[1]+'/atlas_decors.js');
const {postesCuisine}=await import(process.argv[1]+'/atlas_ingredients.js');
const cuis='01_COOKING_RECIPES';
const a=planMonde('cerveau-a',cuis,'Repas'), b=planMonde('cerveau-b',cuis,'Repas');
assert.deepEqual(a,planMonde('cerveau-a',cuis,'Repas'));
assert.notEqual(a.seed,b.seed);
assert.notEqual(a.murs,b.murs);
assert.notEqual(a.id,planMonde('cerveau-a',cuis,'Desserts').id);
for(const [cat,type] of [
 ['90_MUSIQUE_STUDIO','studio'],['91_JARDIN','serre'],['92_SPORT_BASKET','arena'],
 ['93_PHOTOGRAPHIE','studio'],['94_DESSIN_ART','galerie'],['95_VOYAGES','observatoire'],
 ['96_COLLECTIONS_INCLASSABLES','archives'],['01_RECETTES_CUISINE','cuisine']
]){
 const p=planMonde('a',cat,'Fiches',cat);
 assert.equal(p.type,type);
 assert.equal(new Set(p.ordre).size,4);
 for(let x=-1;x<=1;x+=.1)assert.ok(Number.isFinite(hauteurToit(p,x)) && hauteurToit(p,x)>=0);
 assert.notEqual(p.id,planMonde('b',cat,'Fiches',cat).id);
 assert.notEqual(p.sol,planMonde('b',cat,'Fiches',cat).sol);
}
const cat='97_MUSIQUE_STUDIO';
const musique=planMonde('a',cat,'#sans-sous-categorie','Musique studio');
const note={id:'essai',titre:'Choisir un microphone'};
const postes=postesDiorama(cat,[note],musique);
assert.deepEqual(postes.find(p=>p.id==='son').fiches,[note]);
assert.equal(profilDiorama(cat,musique,'Musique studio').lieu,'Musique studio');
const poulet=postesCuisine([{titre:'Poulet grillé'}],a);
assert.equal(poulet.find(p=>p.id==='volaille').fiches.length,1);
assert.equal(new Set(poulet.map(p=>p.position.join(','))).size,8);
assert.equal(new Set(poulet.map(p=>p.meuble.join(','))).size,8);
assert.notDeepEqual(poulet.map(p=>p.position),postesCuisine([],b).map(p=>p.position));
"""
    subprocess.run([node, "--input-type=module", "-e", js, WEB.as_uri()], check=True, timeout=25)
