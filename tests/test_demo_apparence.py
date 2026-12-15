from pathlib import Path
import shutil
import subprocess

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_mandala_retire_de_l_application_et_de_la_demo():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r'''
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const [shim, fonds, figures, scenes] = process.argv.slice(1).map(p => fs.readFileSync(p,'utf8'));
function charger(demo, fond, scene, ouverture=null, migree=null, ambiance='cosmos', lectureSeule=false) {
    const ls = new Map([['s2b-fond',fond],['s2b-scene',scene],['s2b-noms','1'],['s2b-ouverture',ouverture],['s2b-demo-ouverture-v2',migree]]);
    let traces = [];
    const gradient = { addColorStop(){} };
    const ctx = new Proxy({}, {get: (_,k) => (...args) => {
        traces.push([k, ...args]);
        if (k.endsWith('Gradient')) return gradient;
    }});
    const env = {
        _t:s=>s, performance:{now:()=>1}, addEventListener(){}, cancelAnimationFrame(){},
        document:{addEventListener(){}, createElement:()=>({getContext:()=>ctx,setAttribute(){}}),
          body:{prepend(){}}, documentElement:{classList:{toggle(){}},dataset:{theme:'sombre'}}},
        innerWidth:1280, innerHeight:720, requestAnimationFrame(){return 1;}, matchMedia:()=>({matches:false}),
        getComputedStyle:()=>({getPropertyValue:()=>''}),
        localStorage:{getItem:k=>ls.get(k)??null,setItem:(k,v)=>{if(lectureSeule)throw Error('read-only');ls.set(k,v);},removeItem:k=>{ls.set(k,null);}},
        fetch:()=>{}, navigator:{}, URL, URLSearchParams, HTMLImageElement:class {},
        MutationObserver:class { observe(){} }
    };
    env.window=env;
    env.location={href:'https://example.com/demo/',origin:'https://example.com'};
    env.S2B={ambiance:()=> ambiance,ambiances:()=> [{id:ambiance}]};
    Object.defineProperty(env.HTMLImageElement.prototype,'src',{get(){},set(){},configurable:true});
    if(demo)env.S2B_DEMO={reponses:{},images:{},index:[]};
    vm.createContext(env);
    if(demo)vm.runInContext(shim,env);
    vm.runInContext(fonds,env);
    vm.runInContext(figures,env);
    vm.runInContext(scenes,env);
    const actif=env.S2BScenes.restaurer();
    return {ls,f:env.S2BFonds, s:env.S2BScenes, actif, traces};
}
const saved=charger(true,'mandala','rosace','non');
// TASK-085 : la démo arrive sur le tableau de bord; la présentation n'est plus imposée
assert.equal(saved.ls.get('s2b-ouverture'),'non');
assert.equal(saved.ls.get('s2b-demo-accueil-v3'),'1');
assert.equal(charger(true,'etoiles','infini_cristal','non','1').ls.get('s2b-ouverture'),'non');
assert.equal(charger(true,'etoiles','infini_cristal').ls.get('s2b-ouverture') ?? null,null);
assert.equal(charger(true,'etoiles','infini_cristal','oui','1').ls.get('s2b-ouverture') ?? null,null);
assert.equal(charger(true,'etoiles','infini_cristal','oui',null).ls.get('s2b-ouverture'),'oui');
assert.equal(saved.ls.get('s2b-fond'),'etoiles');
assert.equal(saved.ls.get('s2b-scene'),'infini_cristal');
assert.equal(saved.ls.get('s2b-noms'),'1');
assert.equal(saved.f.type(),'etoiles');
assert.equal(saved.actif,'infini_cristal');
for (const demo of [true, false]) {
    for (const scene of ['mandala_cosmique','mandala_cristal','mandala_vivant','rosace']) {
        const env=charger(demo,'mandala',scene,'non');
        assert.equal(env.f.type(),'etoiles');
        assert.equal(env.f.reglages().fond,'etoiles');
        assert.equal(env.ls.get('s2b-fond'),'etoiles');
        assert.equal(env.actif,'infini_cristal');
        assert.equal(env.ls.get('s2b-scene'),'infini_cristal');
        assert.ok(!env.f.liste().some(([id])=>id==='mandala'));
        assert.ok(!env.s.liste.some(s=>/mandala|rosace/.test(s.id)||s.dispo==='mandala'));
        assert.ok(env.s.liste.some(s=>s.id==='infini_cristal'));
        assert.ok(env.s.liste.some(s=>s.id==='fibonacci_etoiles'));
        assert.equal(env.ls.get('s2b-noms'),'1');
    }
    for (const ambiance of ['cosmos','nebuleuse','lavande']) {
        assert.equal(charger(demo,'auto','classique','non','1',ambiance).f.type(),'etoiles');
    }
    const conserve=charger(demo,'degrade','galaxie','non','1');
    assert.equal(conserve.f.type(),'degrade');
    assert.equal(conserve.actif,'galaxie');
    assert.equal(conserve.ls.get('s2b-ouverture'),'non');
    const ancien=charger(demo,'mandala','rosace','non','1','cosmos',true);
    assert.equal(ancien.f.type(),'etoiles');
    assert.equal(ancien.actif,'infini_cristal');
    for (const [id,motif] of [['aurore_polaire','createLinearGradient'],['horizon_lunaire','createRadialGradient'],['pluie_etoiles','stroke']]) {
        const selection=charger(demo,id,'galaxie');
        assert.ok(selection.f.liste().some(([k])=>k===id));
        assert.equal(selection.f.type(),id);
        selection.f.apercu(id,160,90);
        assert.ok(selection.traces.some(([action])=>action===motif),id);
        selection.f.choisir(id);
        assert.equal(selection.ls.get('s2b-fond'),id);
    }
}
assert.equal(charger(false,null,null).actif,'classique');
assert.equal(charger(true,null,null).actif,'infini_cristal');
assert.equal(charger(false,'image','classique').f.reglages().fond,'image');
assert.equal(charger(false,'degrade','constructor').actif,'classique');
'''
    paths = ["outils/demo_en_ligne/demo_statique.js", "reelcortex/web/fonds.js", "reelcortex/web/figures.js", "reelcortex/web/scenes.js"]
    r = subprocess.run([node, "-e", js, *(str(RACINE / p) for p in paths)], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
