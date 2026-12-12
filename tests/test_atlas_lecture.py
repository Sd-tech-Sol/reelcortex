"""La fiche Atlas est modale; le monde et le panneau source survivent à sa fermeture."""
from pathlib import Path
import shutil
import subprocess

import pytest

WEB = Path(__file__).resolve().parents[1] / "reelcortex" / "web"


def test_lecture_atlas_fermeture_et_reponse_tardive():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r"""
const assert=require('node:assert/strict'), vm=require('node:vm'), fs=require('node:fs');
class El extends EventTarget {
  constructor(kind='node') { super(); this.kind=kind; this.children=[]; this.flags=new Set();
    this.classList={contains:x=>this.flags.has(x)}; this.open=false; }
  get isConnected(){ return this.kind==='root'||!!this.parent?.isConnected; }
  append(x){ x.remove(); x.parent=this; this.children.push(x); }
  remove(){ if(this.parent){this.parent.children.splice(this.parent.children.indexOf(this),1);this.parent=null;} }
  before(x){ this.parent.children.splice(this.parent.children.indexOf(this),0,x);x.parent=this.parent; }
  replaceWith(x){const p=this.parent,i=p.children.indexOf(this);x.remove();p.children[i]=x;x.parent=p;this.parent=null;}
  setAttribute(){}
  showModal(){this.open=true;}
  close(){this.open=false;}
  querySelector(){return null;}
  focus(){this.focused=true;}
}
const root=new El('root'), world=new El('world'), p=new El('panel'), row=new El('row');
root.append(p);root.append(world);world.append(row);
const window=new EventTarget();
window.S2B={basculerPanneau(id,o){ if(o)p.flags.add('ouvert');else p.flags.delete('ouvert');
 let evt=new Event('s2b-panneau');evt.detail={id,ouvert:o};window.dispatchEvent(evt); }};
const document={body:root, getElementById:()=>p, createElement:k=>new El(k), createComment:()=>new El('comment')};
vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),{window,document,console});
(async()=>{
 const a=window.S2BAtlasLecture;
 assert.equal(await a.ouvrir({conteneur:world,declencheur:row,charger:async(valide)=>{
   assert.ok(valide());window.S2B.basculerPanneau('panneau-fiche',true);return true;
 }}), true);
 assert.equal(p.parent.parent,world);
 assert.equal(p.parent.open,true);
 window.S2B.basculerPanneau('panneau-fiche',false);
 assert.equal(p.parent,root);
 assert.equal(root.children[0],p);
 assert.ok(row.focused && world.isConnected && !a.actif());
 let terminer;
 const tardive=a.ouvrir({conteneur:world,declencheur:row,charger:async(valide)=>{
   await new Promise(r=>terminer=r);
   assert.equal(valide(),false);
   return false;
 }});
 a.fermer(world,false); terminer();
 assert.equal(await tardive,false);
 assert.equal(p.parent,root);
 assert.equal(p.classList.contains('ouvert'),false);
})().catch(e=>{console.error(e);process.exitCode=1});
"""
    subprocess.run([node, "-e", js, str(WEB / "atlas_lecture.js")], check=True, timeout=20)
