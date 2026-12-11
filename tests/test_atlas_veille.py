from pathlib import Path
import shutil
import subprocess

import pytest


WEB = Path(__file__).resolve().parents[1] / "reelcortex" / "web"


def test_veille_depuis_atlas_bascule_et_restaure_la_vue():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r'''
const fs = require('node:fs');
const assert = require('node:assert/strict');
const listeners = new Map(), eventsDoc = new Map(), timers = [];
function element() {
    const classes = new Set();
    return {
        children: [], get firstChild(){ return this.children[0]; },
        classList: {add(...a){for(const x of a)classes.add(x)},remove(...a){for(const x of a)classes.delete(x)},contains:x=>classes.has(x)},
        appendChild(c){this.children.push(c);c.parent=this},
        addEventListener(n, fn){this[n]=fn},
        remove(){if(this.parent)this.parent.children=this.parent.children.filter(c=>c!==this)},
    };
}
const doc = {body:element(), documentElement:element(), readyState:'complete', fullscreenElement:null,
    createElement:element, querySelector:()=>null, querySelectorAll:()=>[],
    addEventListener(n,fn){eventsDoc.set(n,fn)}, removeEventListener(n){eventsDoc.delete(n)}};
doc.documentElement.requestFullscreen = async()=>{doc.fullscreenElement=doc.documentElement};
doc.exitFullscreen = async()=>{doc.fullscreenElement=null};
Object.assign(globalThis,{window:globalThis, document:doc, location:{search:''}, _t:s=>s,
    innerWidth:1260, innerHeight:800, outerWidth:1260, outerHeight:800,
    requestAnimationFrame:()=>1, cancelAnimationFrame(){},
    addEventListener(n,fn){listeners.set(n,fn)}, removeEventListener(n,fn){if(listeners.get(n)===fn)listeners.delete(n)},
    localStorage:{m:new Map([['s2b-veille-mode','cerveau']]),getItem(k){return this.m.get(k)||null},setItem(k,v){this.m.set(k,v)}}
});
globalThis.setTimeout=(fn,ms)=>{if(ms===1200)timers.push(fn);return 1};
globalThis.clearTimeout=()=>{};
const snapshot={niveau:'planete',cat:'cuisine',planete:'recettes',dist:52};
let atlas={present:true,masque:false,v:null,restaure:null,fermetures:0};
let pause;
globalThis.S2B={vitesse:()=>2,reglerDanse(){},appliquerVitesse(){},basculerPanneau(){},
    pauserRendu:(value,raison)=>pause=[value,raison],vueVeille(){},reglerAudio(){}};
globalThis.S2BAtlas={ouvert:()=>atlas.present,partage:()=>snapshot,masquer:v=>atlas.masque=v,
    veille:v=>atlas.v=v,poser:p=>atlas.restaure=p,ouvrir:async()=>{atlas.present=true},
    fermer:()=>{atlas.present=false;atlas.fermetures++}};
eval(fs.readFileSync(process.argv[1],'utf8'));
(async()=>{
    S2BVeille.entrerAtlas();
    assert.equal(S2BVeille._etat().mode,'atlas');
    assert.ok(doc.fullscreenElement);
    await timers.shift()();
    assert.equal(atlas.v.tour,true);
    assert.deepEqual(pause,[true,'veille']);
    const basculer=doc.body.children.find(c=>c.className==='veille-barre').children[3];
    basculer.click({stopPropagation(){}});
    assert.equal(S2BVeille._etat().mode,'cerveau');
    assert.equal(atlas.masque,true);
    assert.deepEqual(pause,[false,'veille']);
    basculer.click({stopPropagation(){}});
    assert.equal(S2BVeille._etat().mode,'atlas');
    assert.equal(atlas.masque,false);
    eventsDoc.get('fullscreenchange')(); // Entrée en plein écran.
    doc.fullscreenElement=null;
    eventsDoc.get('fullscreenchange')(); // Échap est pris par Chromium : aucun événement clavier.
    assert.equal(S2BVeille.actif(),false);
    assert.equal(atlas.present,true);
    assert.equal(atlas.masque,false);
    assert.equal(atlas.v,null);
    assert.deepEqual(atlas.restaure,snapshot);
    assert.equal(atlas.fermetures,0);
    assert.equal(doc.fullscreenElement,null);
    // Ouvrir l'Atlas depuis le graphe via une préférence de veille ne doit pas le laisser ouvert à la sortie.
    atlas.present=false;
    S2BVeille.entrer(false);
    await timers.shift()();
    await Promise.resolve();await Promise.resolve();await Promise.resolve();
    assert.equal(atlas.present,true);
    listeners.get('keydown')({key:'Escape',stopImmediatePropagation(){}});
    assert.equal(atlas.present,false);
    assert.equal(atlas.fermetures,1);
})().catch(e=>{console.error(e); process.exitCode=1});
'''
    result = subprocess.run([node, "-e", js, str(WEB / "veille.js")], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr

def test_visite_veille_3d_ne_ressuscite_pas_un_chargement_annule():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r'''
const fs = require('node:fs'), assert = require('node:assert/strict');
const code = fs.readFileSync(process.argv[1], 'utf8');
const annonce = code.slice(code.indexOf('    function arreterVisite3D()'), code.indexOf('    function voyager(t)'));
const etat = { planete: { liste: [{ id: 'note-fictive' }] }, masque: false };
const z = { hidden: false }, fermees = [], demandes = [];
const window = { S2BBrainCraft: { fermerVisite(signal) { fermees.push(signal); } } };
function taille() {}
const descendre3D = (lieu, visite) => new Promise((resolve) => demandes.push({ visite, resolve }));
const { ouvrir, fermer } = Function('etat', 'z', 'taille', 'window', 'descendre3D',
    annonce + '\nreturn { ouvrir: visiterEnVeille, fermer: arreterVisite3D };')(etat, z, taille, window, descendre3D);
(async () => {
    const avant = performance.now();
    const tr = { fin: avant + 48000 };
    ouvrir(tr); ouvrir(tr);
    assert.equal(demandes.length, 1);
    assert.equal(demandes[0].visite.signal.aborted, false);
    fermer();
    assert.equal(fermees[0], demandes[0].visite.signal);
    assert.equal(fermees[0].aborted, true);
    assert.equal(etat.enBas, false);

    const nouvelle = { fin: avant + 48000 };
    ouvrir(nouvelle);
    const courante = etat.visite3D;
    demandes[0].visite.arrivee();  // Une réponse tardive de l'ancien monde ne relance rien.
    demandes[0].resolve(false);
    await Promise.resolve();
    assert.equal(tr.fin, avant + 48000);
    assert.equal(etat.visite3D, courante);
    demandes[1].visite.arrivee();
    assert.ok(nouvelle.fin < tr.fin && nouvelle.fin > avant + 10000);
    demandes[1].resolve(true);
    await Promise.resolve();
    fermer(); fermer();
    assert.equal(etat.visite3D, null);
    assert.equal(fermees.length, 2);

    const indisponible = { fin: avant + 48000 };
    ouvrir(indisponible);
    demandes[2].resolve(false);
    await Promise.resolve();
    assert.equal(etat.visite3D, null);
    assert.ok(indisponible.fin < avant + 45000);
    // Un suiveur ne réessaie pas à toutes les images si la 3D n'est pas disponible.
    ouvrir();
    assert.equal(demandes.length, 3);
})().catch(e => { console.error(e); process.exitCode = 1; });
'''
    result = subprocess.run([node, "-e", js, str(WEB / "atlas.js")], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
