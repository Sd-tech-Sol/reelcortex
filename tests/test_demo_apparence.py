from pathlib import Path
import shutil
import subprocess

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_demande_fond_mandala_et_auto_reste_sans_mandala_dans_la_demo():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r'''
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const [shim, fonds, scenes] = process.argv.slice(1).map(p => fs.readFileSync(p,'utf8'));
function charger(demo, fond, scene, ouverture=null, migree=null) {
    const ls = new Map([['s2b-fond',fond],['s2b-scene',scene],['s2b-noms','1'],['s2b-ouverture',ouverture],['s2b-demo-ouverture-v2',migree]]);
    const env = {
        _t:s=>s, performance:{now:()=>1}, addEventListener(){}, cancelAnimationFrame(){},
        document:{addEventListener(){}, documentElement:{dataset:{theme:'sombre'}}},
        localStorage:{getItem:k=>ls.get(k)??null,setItem:(k,v)=>ls.set(k,v)},
        fetch:()=>{}, navigator:{}, URL, URLSearchParams, HTMLImageElement:class {},
        MutationObserver:class { observe(){} }
    };
    env.window=env;
    env.location={href:'https://example.com/demo/',origin:'https://example.com'};
    env.S2B={ambiance:()=> 'cosmos',ambiances:()=> [{id:'cosmos'}]};
    env.S2BFigures={scenes:[{id:'mandala_cosmique',dispo:'mandala'},{id:'rosace',dispo:'mandala'},{id:'infini_cristal',dispo:'infini'}]};
    Object.defineProperty(env.HTMLImageElement.prototype,'src',{get(){},set(){},configurable:true});
    if(demo)env.S2B_DEMO={reponses:{},images:{},index:[]};
    vm.createContext(env);
    if(demo)vm.runInContext(shim,env);
    vm.runInContext(fonds,env);
    vm.runInContext(scenes,env);
    return {ls,f:env.S2BFonds, s:env.S2BScenes};
}
const saved=charger(true,'mandala','rosace','non');
assert.equal(saved.ls.get('s2b-ouverture'),'oui');
assert.equal(saved.ls.get('s2b-demo-ouverture-v2'),'1');
assert.equal(charger(true,'etoiles','infini_cristal','non','1').ls.get('s2b-ouverture'),'non');
assert.equal(charger(true,'etoiles','infini_cristal').ls.get('s2b-ouverture'),'oui');
assert.equal(saved.ls.get('s2b-fond'),'etoiles');
assert.equal(saved.ls.get('s2b-scene'),'infini_cristal');
assert.equal(saved.ls.get('s2b-noms'),'1');
assert.equal(saved.f.type(),'etoiles');
assert.ok(!saved.f.liste().some(([id])=>id==='mandala'));
assert.ok(!saved.s.liste.some(s=>s.dispo==='mandala'));
assert.ok(saved.s.liste.some(s=>s.id==='infini_cristal'));
assert.equal(charger(true,'auto','mandala_cosmique').f.type(),'etoiles');
assert.equal(charger(true,'degrade','infini_cristal').f.type(),'degrade');
const local=charger(false,'mandala','rosace','non');
assert.equal(local.ls.get('s2b-ouverture'),'non');
assert.equal(local.f.type(),'mandala');
assert.ok(local.f.liste().some(([id])=>id==='mandala'));
assert.ok(local.s.liste.some(s=>s.id==='rosace'));
'''
    paths = ["outils/demo_en_ligne/demo_statique.js", "reelcortex/web/fonds.js", "reelcortex/web/scenes.js"]
    r = subprocess.run([node, "-e", js, *(str(RACINE / p) for p in paths)], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
