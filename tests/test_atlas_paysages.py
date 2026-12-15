"""Le paysage remplace le parcours à blocs, pas les fiches."""
from pathlib import Path
import shutil
import subprocess

import pytest

WEB = Path(__file__).resolve().parents[1] / "reelcortex" / "web"


def test_camping_et_peche_sont_distincts_dans_les_deux_rendus():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r"""
import assert from 'node:assert/strict';
globalThis.window=globalThis;
await import(process.argv[1]+'/atlas_generation.js');
const {postesDiorama}=await import(process.argv[1]+'/atlas_decors.js');
const {modePaysage,entreePaysage,SOL_PAYSAGE,ordreSousCategories}=await import(process.argv[1]+'/atlas_paysages.js');
const {deplacer}=await import(process.argv[1]+'/atlas_visite.js');
const a=S2BAtlasGeneration.planMonde('test','20_PECHE','Nœuds','Pêche');
const b=S2BAtlasGeneration.planMonde('test','02_CAMPING_OUTDOORS','Knots','Camping');
const c=S2BAtlasGeneration.planMonde('test','02_CAMPING_OUTDOORS','Nœuds de pêche','Camping');
assert.equal(a.type,'peche');assert.equal(b.type,'refuge');assert.equal(c.type,'peche');
assert.equal(S2BAtlasGeneration.planMonde('test','20_PECHE_ET_CAMPING','Nœuds de camping').type,'refuge');
const notes=[{id:'noeud1',titre:'Nœud Palomar'},{id:'leurre1',titre:'Appât pour le doré'}];
const P=postesDiorama('20_PECHE',notes,a);
assert.deepEqual(P.find(x=>x.id==='noeuds-peche').fiches,[notes[0]]);
assert.deepEqual(P.find(x=>x.id==='leurres').fiches,[notes[1]]);
const C=postesDiorama('02_CAMPING_OUTDOORS',[{titre:'Nœud de hauban'}],b);
assert.ok(C.some(x=>x.id==='abri'&&x.fiches.length));
assert.ok(C.every(x=>x.id!=='noeuds-peche'));
assert.equal(modePaysage('absent'),'paysage');
assert.equal(modePaysage('blocs'),'paysage');  // style Blocs retiré (TASK-088)
const v=entreePaysage();
for(let i=0;i<200;i++)deplacer(v,1,1,.05,SOL_PAYSAGE);
assert.equal(v.x,SOL_PAYSAGE.xmax);assert.equal(v.z,SOL_PAYSAGE.zmin);
assert.equal(ordreSousCategories([['B',[1]],['A',[1,2]]])[0][0],'A');
"""
    subprocess.run([node, "--input-type=module", "-e", js, WEB.as_uri()], check=True, timeout=25)


def test_navigation_atlas_land_et_style_ne_reclasse_aucune_fiche():
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    surface = (WEB / "atlas_diorama.js").read_text(encoding="utf-8")
    assert "Planète principale" in atlas
    assert "allerPlanete(etat.region, v.nom, v.liste, v.objet)" in atlas
    assert "changerSousCategorie" in atlas
    handler = surface.split("rendu.addEventListener('change'", 1)[1].split("fermer.addEventListener", 1)[0]
    assert "libererScene(scene); scene=prochain" in handler
    assert "ouvrirFiche" not in handler and "liste.replaceChildren" not in handler
    assert "construirePaysage(T,plan,postes,style)" in surface
