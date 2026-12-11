"""Ingredient classification and safe room bounds with the shipped Three.js."""
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(shutil.which("node") is None, reason="Node not available")
def test_atlas_ingredients_models_and_classification():
    cwd = Path(__file__).resolve().parents[1]
    js = r"""
import { strict as A } from 'node:assert';
import { readFileSync as read } from 'node:fs';
import { runInThisContext as run } from 'node:vm';
import { postesCuisine as postes, decorerCuisine as decorer } from './reelcortex/web/atlas_ingredients.js';
globalThis.window={};
run(read('reelcortex/web/vendor/cerveau-libs.js','utf8'));
const {THREE:T}=window.CerveauLibs;
const notes = [{id:'a',titre:'Sheet-pan chicken and vegetables'},{id:'b',titre:'Ragoût de bœuf'},{id:'c',titre:'Saumon glacé et riz'},{id:'d',titre:'Étourdi'},{id:'e',titre:'Pétoncles'},{id:'f',titre:'Flan',tags:['egg','milk']},{id:'g',titre:'Brochettes',resume:'De l’agneau et des courges'}];
const data=postes(notes);
const ids = Object.fromEntries(data.map(({id,fiches})=>[id,fiches.map(x=>x.id)]));
A.deepEqual(ids.volaille,['a']); A.deepEqual(ids.boeuf,['b']); A.deepEqual(ids.potager,['a','g']); A.deepEqual(ids.poisson,['c','e']); A.deepEqual(ids['garde-manger'],['d']); A.deepEqual(ids['lait-oeufs'],['f']); A.deepEqual(ids['autres-viandes'],['g']);
A.deepEqual(new Set(Object.values(ids).flat()),new Set(notes.map(x=>x.id)));
const scene=new T.Scene(), models=decorer(T,scene,data);
A.equal(models.children.length,8);
let meshes=0,triangles=0;
for(const grp of models.children){ let meshesI=0; const b=new T.Box3().setFromObject(grp); A.ok(b.min.y>.32); A.ok((b.min.x>1.4)||(b.max.x<-1.4),grp.name); A.ok(b.min.z>-4.28 && b.max.z<1.4); grp.traverse(m=>{if(m.isMesh){meshes++; meshesI++; triangles+=(m.geometry.index?.count||m.geometry.attributes.position.count)/3;}}); A.ok(meshesI>=5); }
A.ok(triangles<32000 && meshes<100);
console.log(JSON.stringify({stationFiches:ids,meshes,triangles,three:T.REVISION}));
"""
    subprocess.run(
        ["node", "--input-type=module"], cwd=cwd, input=js.encode("utf-8"),
        check=True, capture_output=True, timeout=20,
    )
