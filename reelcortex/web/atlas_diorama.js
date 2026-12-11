/* Prototype isolé : l’atelier de Boulangerie. Réutilise la version Three embarquée dans ReelCortex. */
import { creerRenduLogiciel } from './atlas_diorama_logiciel.js';

export function ouvrirAtelier({ T, t: _t, planete, ouvrirFiche, retour, conteneur = document.body }) {
  const elt = (tag, classe, texte) => {
    const e = document.createElement(tag);
    if (classe) e.className = classe;
    if (texte != null) e.textContent = texte;
    return e;
  };
  const p = elt('dialog', 'atlas-diorama'); p.setAttribute('aria-labelledby', 'titre-atlas-diorama');
  const toile = elt('canvas', 'atlas-diorama-toile'); toile.setAttribute('aria-hidden', 'true');
  const info = elt('div', 'atlas-diorama-info'); info.setAttribute('aria-live', 'polite');
  const haut = elt('div', 'atlas-diorama-haut');
  const contexte = elt('span', 'atlas-diorama-contexte', [planete.region.libelle || planete.region.nom, planete.nom].join(' / '));
  const fermer = elt('button', 'atlas-diorama-fermer', _t('Retour en orbite')); fermer.type = 'button';
  haut.append(contexte, fermer);
  const titre = elt('h2', '', _t('L’atelier de la planète')); titre.id = 'titre-atlas-diorama';
  const texte = elt('p', '', _t('Suis la balise ambrée pour entrer dans l’atelier.'));
  const avancer = elt('button', 'atlas-diorama-action', _t('Entrer dans l’atelier')); avancer.type = 'button';
  info.append(titre, texte, avancer);
  const balise = elt('button', 'atlas-diorama-balise'); balise.type = 'button';
  balise.setAttribute('aria-label', _t('Entrer dans l’atelier')); balise.hidden = true;
  balise.append(elt('span', 'atlas-diorama-point'));
  const liste = elt('section', 'atlas-diorama-fiches'); liste.hidden = true;
  liste.setAttribute('aria-label', _t('Fiches de cette planète'));
  const sousTitre = elt('h3', '', _t('Fiches de cette planète')); sousTitre.tabIndex = -1;
  liste.append(sousTitre);
  for (const fiche of planete.liste) {
    const b = elt('button', 'atlas-diorama-fiche', fiche.titre); b.type = 'button';
    b.addEventListener('click', () => { detruire(false); ouvrirFiche(fiche); });
    liste.append(b);
  }
  p.append(toile, haut, info, balise, liste);
  let ferme = false, interieur = false, mouvement = null, raf = 0;
  let largeur = 1, hauteur = 1, observateur, r, scene, entry, exhibit, pose;
  const V = (...args) => new T.Vector3(...args);
  let seed = 95931;
  const paint = new T.Color();
  const random = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);
  const reduit = matchMedia('(prefers-reduced-motion: reduce)');
  const cam = new T.PerspectiveCamera(45, 1, .06, 160);
  function cible(dedans) {
    const mobile = largeur < 690;
    return dedans
      ? { p: mobile ? V(.04,2.05,1.90) : V(.06,2.18,1.55), a: V(.03,1.59,-3.6), f: mobile ? 62 : 58 }
      : { p: mobile ? V(13.4,11.8,21.9) : V(13.9,11.8,20.7), a: V(0,1.32,.4), f: mobile ? 47 : 42 };
  }
  function detruire(remettreFocus = true) {
    if (ferme) return;
    ferme = true; cancelAnimationFrame(raf); observateur?.disconnect();
    if (p.open) p.close();
    p.remove();
    if (scene) {
      const geometries = new Set(), mats = new Set(), textures = new Set();
      scene.traverse((o) => {
        if (o.geometry) geometries.add(o.geometry);
        if (o.material) for (const m of [o.material].flat()) mats.add(m);
      });
      for (const m of mats) { if (m.map) textures.add(m.map); m.dispose(); }
      for (const g of geometries) g.dispose();
      for (const x of textures) x.dispose();
    }
    r?.dispose?.();
    r?.forceContextLoss?.();
    retour(remettreFocus);
  }
  function dessiner(t) {
    raf = 0; if (ferme) return;
    let finTrajet = true;
    const but = cible(interieur);
    if (mouvement) {
      const f = Math.min(1, Math.max(0, (t - mouvement.debut) / mouvement.duree));
      const k = f * f * (3 - 2 * f), depart = mouvement.depart;
      pose = { p: depart.p.clone().lerp(but.p,k), a: depart.a.clone().lerp(but.a,k), f: T.MathUtils.lerp(depart.f,but.f,k) };
      if (f < 1) { finTrajet = false; planifier(); } else mouvement = null;
    } else pose = but;
    cam.fov = pose.f;
    cam.position.copy(pose.p); cam.lookAt(pose.a);
    cam.setViewOffset(largeur, hauteur, largeur < 690 ? 0 : -largeur * .125, largeur < 690 ? hauteur * .14 : 0, largeur, hauteur);
    cam.updateMatrixWorld();
    if (r.renderSoftware) r.renderSoftware(scene, cam); else r.render(scene, cam);
    const q = (interieur ? exhibit : entry).clone().project(cam);
    const x = (q.x * .5 + .5) * largeur, y = (.5 - q.y * .5) * hauteur;
    balise.hidden = !finTrajet || !liste.hidden || x < 25 || y < 25 || x > largeur - 25 || y > hauteur - 25;
    balise.style.left = x + 'px'; balise.style.top = y + 'px';
  }
  function planifier() { if (!ferme && !raf) raf = requestAnimationFrame(dessiner); }
  function taille() {
    if (ferme) return;
    largeur = Math.max(1,p.clientWidth); hauteur = Math.max(1,p.clientHeight);
    r.setSize(largeur,hauteur,false); planifier();
  }
  function visite() {
    if (interieur) {
      liste.hidden = !liste.hidden;
      avancer.textContent = liste.hidden ? _t('Voir les fiches') : _t('Masquer les fiches');
      avancer.setAttribute('aria-expanded', String(!liste.hidden));
      if (!liste.hidden) sousTitre.focus();
      planifier();
      return;
    }
    mouvement = reduit.matches ? null : { depart: pose || cible(false), debut: performance.now(), duree: 2050 };
    interieur = true;
    titre.textContent = _t('Le comptoir des recettes');
    texte.textContent = _t('Retrouve ici les fiches de cette planète.');
    avancer.textContent = _t('Voir les fiches');
    avancer.setAttribute('aria-expanded', 'false');
    balise.setAttribute('aria-label', _t('Voir les fiches'));
    planifier();
  }
function basicLights(scene, intensity){
  scene.add(new T.HemisphereLight(0xc3e1e5,0x65827a,intensity));
  const key=new T.DirectionalLight(0xd0f2ed,2.3); key.position.set(-5,10,6); scene.add(key);
  const rim=new T.DirectionalLight(0xe5ac7f,.62); rim.position.set(4,4,-8); scene.add(rim);
}
function texture(make,width=256,height=256){
  const c=document.createElement("canvas");c.width=width;c.height=height;
  const ctx=c.getContext("2d");make(ctx,width,height);
  const tx=new T.CanvasTexture(c);tx.colorSpace=T.SRGBColorSpace;tx.anisotropy=Math.min(r.capabilities.getMaxAnisotropy(),8);return tx;
}
let glowMap;
const glow=(scene,pos,scale,color,opacity=.8)=>{
  glowMap ??= texture((c,w)=>{const g=c.createRadialGradient(w/2,w/2,0,w/2,w/2,w/2);
    for(const [p,v] of [[0,1],[.12,.85],[.27,.26],[.55,.09],[1,0]])g.addColorStop(p,"rgba(255,225,166,"+v+")");
    c.fillStyle=g;c.fillRect(0,0,w,w);},128,128);
  const sprite=new T.Sprite(new T.SpriteMaterial({map:glowMap,color,transparent:true,opacity,depthWrite:false,blending:T.AdditiveBlending,toneMapped:false}));
  sprite.scale.set(scale,scale,1);sprite.position.copy(pos);scene.add(sprite);return sprite;
};
const m=(c,roughness=.88,metalness=0)=>new T.MeshStandardMaterial({color:c,roughness,metalness});
const E=(c)=>new T.MeshBasicMaterial({color:c});
const geometry={};
function box(s,x,y,z,w,h,d,mat){
  const mesh=new T.Mesh(geometry.cube??=new T.BoxGeometry(),mat);
  mesh.position.set(x,y,z);mesh.scale.set(w,h,d);s.add(mesh);return mesh;
}
function cyl(s,x,y,z,t,b,h,mat,segments=28){
  const mesh=new T.Mesh(new T.CylinderGeometry(t,b,h,segments),mat);
  mesh.position.set(x,y,z);s.add(mesh);return mesh;
}
function ball(s,x,y,z,sx,sy,sz,mat){
  const mesh=new T.Mesh(geometry.ball??=new T.IcosahedronGeometry(1,2),mat);
  mesh.position.set(x,y,z);mesh.scale.set(sx,sy,sz);s.add(mesh);return mesh;
}
function tube(s,p,diam,mat){
  const mesh=new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(p),Math.max(12,p.length*8),diam,7,false),mat);
  s.add(mesh);return mesh;
}
function pane(s,x,y,z,w,h,d,frame,glass){
  box(s,x,y,z,w,h,d,frame);box(s,x,y,z+d/2+.012,w-.095,h-.095,.024,glass);
}
function arch(s, x, z, half, bottom, rise, mat, radius){
  const p=[V(x-half,bottom,z),V(x-half,rise,z)];
  for(let j=1;j<=20;j++){const a=Math.PI-j/20*Math.PI;p.push(V(x+Math.cos(a)*half,rise+Math.sin(a)*half*.72,z));}
  p.push(V(x+half,bottom,z));return tube(s,p,radius,mat);
}
function rock(s,x,y,z,k,mat){
  const b=ball(s,x,y,z,k,.69*k,.80*k,mat);b.rotation.set(random(),random()*4,random());return b;
}
function diorama(){
  const s=new T.Scene();basicLights(s,1.15);
  const teal=m(0x263d3e,.68,.17), dark=m(0x152b32,.77,.16), clay=m(0x617067,.97), rockA=m(0x3d5052), rockB=m(0x627167);
  const roof=m(0x34545a,.62,.20), steel=m(0x476663,.45,.44), bronze=m(0xa6754b,.37,.52);
  const floor=m(0x8a7763), wood=m(0x946646,.78), cream=m(0xc9b79b), amber=E(0xffbb64), luminous=E(0xffe1a4);
  const warmGlass=new T.MeshStandardMaterial({color:0x5e5d4d,roughness:.45,metalness:.19,emissive:0xeb8b37,emissiveIntensity:.25});
  const gravel=[m(0x56685e),m(0x61736b),m(0x52655d),m(0x56676a), m(0x687773)];
  const lawn=[m(0x3b5b52),m(0x3e5f54),m(0x44645a),m(0x39594f),m(0x45665b)];
  const e1=new T.PointLight(0xffae59,21,18,2);e1.position.set(-.3,3.1,1.7);s.add(e1);
  const e2=new T.PointLight(0xffc780,18,12,2);e2.position.set(.4,3.3,-2.9);s.add(e2);
  const e3=new T.PointLight(0x7dd3c7,21,17,2);e3.position.set(3.1,4.4,2.9);s.add(e3);
  // Floating eroded terrain with a terraced outline and hand-placed strata.
  const count=52, angles=[], edges=[];
  for(let i=0;i<count;i++){
    const a=i/count*Math.PI*2,f=1+.06*Math.sin(a*5+.8)+.032*Math.cos(a*11)+.016*(random()-.5);
    angles.push(a); edges.push(V(Math.cos(a)*9.0*f,-.18,Math.sin(a)*7.4*f));
  }
  function ringShape(points,heights,extents,colors){
    for(let j=0;j<heights.length-1;j++){
      for(let i=0;i<count;i++){
        const nn=(i+1)%count;
        const p=(k,l)=>V(points[k].x*extents[l],heights[l]+((l===0)?0:Math.sin(angles[k]*7+l)*.21),points[k].z*extents[l]);
        const a=p(i,j),b=p(nn,j),c=p(i,j+1),d=p(nn,j+1);
        const g=new T.BufferGeometry();g.setAttribute("position",new T.Float32BufferAttribute([...a,...d,...b,...a,...c,...d],3));g.computeVertexNormals();
        const t=colors[j%colors.length].clone();t.color.multiplyScalar(.79+random()*.30);t.side=T.DoubleSide;s.add(new T.Mesh(g,t));
      }
    }
  }
  ringShape(edges,[-.18,-.55,-1.20,-1.43,-2.26,-2.96,-3.24],[1,1.008,.94,.98,.81,.54,.22],[clay,rockA,rockB,dark,teal,rockA]);
  const surface=new T.BufferGeometry(), vert=[], col=[];
  for(let j=0;j<4;j++)for(let i=0;i<count;i++){
    const p=(k,l)=>V(edges[k].x*l/4,-.18+Math.sin(k*1.81+l)*((l===4)?0:.037),edges[k].z*l/4);
    const t=[p(i,j),p(i,j+1),p((i+1)%count,j+1),p(i,j),p((i+1)%count,j+1),p((i+1)%count,j)];
    for(let k=0;k<6;k+=3){
      paint.copy(lawn[Math.floor(random()*lawn.length)].color);
      for(let q=k;q<k+3;q++){vert.push(...t[q]);col.push(paint.r,paint.g,paint.b);}
    }
  }
  surface.setAttribute("position",new T.Float32BufferAttribute(vert,3));surface.setAttribute("color",new T.Float32BufferAttribute(col,3));surface.computeVertexNormals();
  s.add(new T.Mesh(surface,new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.97})));
  const terrace=cyl(s,0,-.05,-1.20,5.62,5.82,.29,rockB,12);terrace.scale.z=.78;terrace.rotation.y=Math.PI/12;
  const pad=cyl(s,0,.09,-1.25,5.35,5.55,.15,gravel[0],12);pad.scale.z=.78;pad.rotation.y=Math.PI/12;
  // Path and small inset floor lights.
  for(let i=0;i<10;i++){
    const x=.93*Math.sin(i*.19), z=6.28-i*.44, y=.03+Math.max(0,i-5)*.048;
    const p=box(s,x,y,z,1.54-i*.032,.13,.36,i%3===0?rockB:gravel[4]);p.rotation.y=-.10- Math.cos(i*.3)*.17;
    if(i%2===0){const px=x+(i%4===0?-1.05:1.05);cyl(s,px,y+.17,z,.073,.14,.16,bronze,8);ball(s,px,y+.28,z,.07,.025,.07,amber);glow(s,V(px,y+.31,z),.34,0xffb25f,.42);}
  }
  // Low plants and rocks break the geometry of the architecture.
  const leaves=[m(0x4c6f59),m(0x567765),m(0x255b4c),m(0x5c8a75)];
  const bark=m(0x59483a), pine=m(0x4b7468), pineLight=m(0x5c8274);
  for(let i=0;i<112;i++){
    const a=random()*Math.PI*2, dist=.66+random()*.23,x=dist*8.9*Math.cos(a),z=dist*7.2*Math.sin(a);
    if(Math.abs(x)<1.9&&z>0)continue;
    const k=.12+random()*.31;
    if(i%3===0){rock(s,x,-.05,z,k,random()>.5?rockA:rockB);}else{
      for(let j=0;j<3;j++)ball(s,x+(random()-.5)*.34,.02+k*.4,z+(random()-.5)*.4,k*.7,k*(.64+random()*.7),k*.61,leaves[(i+j)%leaves.length]);
    }
  }
  for(const [x,z,k] of [[-6.9,1.2,1.65],[-5.7,-2.4,2.2],[-4.74,-4.65,1.57],[4.76,-4.32,1.7],[6.62,-1.62,2.23],[6.15,2.2,1.43],[-4.18,3.9,1.21],[5.28,3.7,1.25]]){
    cyl(s,x,k*.39,z,.058*k,.094*k,k*.82,bark,7);
    for(let j=0;j<3;j++)cyl(s,x,k*(.69+j*.27),.0+z,.012+k*.022,k*(.42-j*.095),k*.68,j%2?pineLight:pine,9);
  }
  for(const [x,z,k] of [[-5.7,-3.56,1.33],[-6.62,-2.68,1.11],[5.4,-2.4,1.48],[6.7,-2.13,.78],[3.1,-5.45,1.2],[-2.64,-5.63,1.32],[-6.65,3.63,.56],[5.62,4.31,.61]])rock(s,x,k*.30,z,k,rockA);
  // Pavilion: a rounded copper portal, ribbed slate and glowing glass on both sides.
  const zFront=2.04,zRear=-4.55, left=-3.65,right=3.65;
  box(s,0,.22,-1.32,7.38,.29,7.12,dark);
  for(let i=0;i<24;i++)box(s,0,.374,1.9-i*.28,7.13,.035,.265,i%5===0?cream:floor);
  for(const x of [left,right]){
    box(s,x,1.80,-1.16,.24,2.91,6.73,teal);
    for(let i=0;i<5;i++){
      const z=1.05-i*1.12;
      for(const side of [-1,1]){
        box(s,x+.132*side,2.12,z,.054,1.65,.97,steel);
        box(s,x+.168*side,2.12,z,.030,1.52,.84,warmGlass);
        box(s,x+.190*side,2.20,z,.027,.030,.86,bronze);
      }
    }
    box(s,x,3.27,-1.18,.37,.16,6.94,bronze);
    box(s,x,.51,-1.18,.37,.15,6.91,steel);
  }
  box(s,.0,1.71,zRear,7.50,2.80,.27,teal);
  for(let i=0;i<7;i++)pane(s,(i-3)*.92,2.44,zRear+.15,.83,.82,.10,bronze,warmGlass);
  box(s,0,1.14,zRear+.18,6.9,.08,.23,bronze);
  function roofY(x){return 3.29+1.51*Math.sqrt(Math.max(0,1-(x/3.82)**2));}
  for(let i=0;i<43;i++){
    const f=i/43,ff=(i+1)/43,x=-3.82+f*7.64,X=-3.82+ff*7.64, y=roofY(x),Y=roofY(X);
    const face=new T.BufferGeometry();face.setAttribute("position",new T.Float32BufferAttribute([x,y,2.49,X,Y,2.49,X,Y,-4.9,x,y,2.49,X,Y,-4.9,x,y,-4.9],3));face.computeVertexNormals();
    const mat=roof.clone();mat.side=T.DoubleSide;mat.color.multiplyScalar(.75+random()*.35);s.add(new T.Mesh(face,mat));
    if(i%2===0)tube(s,[V(x,y,2.50),V(x,y,-4.9)],.023,i%6===0?bronze:steel);
  }
  for(const z of [2.50,2.24,-.5,-2.58,-4.55]){
    const edge=[];for(let i=0;i<=40;i++){const x=(i/40-.5)*7.64;edge.push(V(x,roofY(x),z));}tube(s,edge,.065,z>2?bronze:steel);
  }
  for(const x of [-2.49,2.49]){
    box(s,x,1.83,zFront,2.25,2.96,.27,dark);
    pane(s,x,1.99,zFront+.15,1.72,2.23,.12,bronze,warmGlass);
    box(s,x,2.0,zFront+.235,.032,2.18,.038,bronze);
    box(s,x,1.48,zFront+.239,1.68,.063,.045,steel);
    box(s,x,2.63,zFront+.239,1.68,.063,.045,steel);
    for(const d of [-.92,.92])box(s,x+d,1.75,zFront+.18,.066,2.78,.139,steel);
    glow(s,V(x,2.08,zFront+.34),2.45,0xffbd73,.21);
  }

  // Fanlights close the pavilion's curved ends; brass ribs catch the same beacon colour.
  for(const z of [2.04,-4.57]){
    for(let i=0;i<22;i++){
      const x=-3.64+i*7.28/22,X=x+7.28/22;
      const a=V(x,3.31,z), b=V(X,3.31,z), c=V(X,roofY(X)-.026,z), d=V(x,roofY(x)-.026,z);
      const face=new T.BufferGeometry();face.setAttribute("position",new T.Float32BufferAttribute([...a,...b,...c,...a,...c,...d],3));face.computeVertexNormals();
      const mat=steel.clone();mat.side=T.DoubleSide;mat.color.set(i%3===0?0x466568:0x385052);
      s.add(new T.Mesh(face,mat));
      if(i%3===0)box(s,x,(d.y+3.31)/2,z-.012,.035,d.y-3.31,.052,bronze);
    }
  }
  box(s,0,3.31,zFront,2.83,.47,.36,teal);
  arch(s,0,zFront+.22,1.26,.43,2.05,bronze,.092);
  arch(s,0,zFront+.28,1.14,.49,2.02,luminous,.019);
  const sign=texture((c,w,h)=>{
    c.fillStyle="#243939";c.fillRect(0,0,w,h);
    c.strokeStyle="#b78b57";c.lineWidth=4;c.strokeRect(8,8,w-16,h-16);
    c.font="52px Georgia";c.textAlign="center";c.textBaseline="middle";c.fillStyle="#ffe4ae";c.fillText(_t("Atelier").toUpperCase(),w/2,h/2);
  },512,96);
  box(s,0,3.32,zFront+.212,1.55,.29,.06,new T.MeshBasicMaterial({map:sign}));
  for(let i=0;i<6;i++){
    const z=2.3+i*.18,y=.331-i*.041;
    box(s,0,y,z,2.55+i*.07,.105,.255,i%2?gravel[4]:rockB);
  }
  entry=V(0,1.22,2.59);
  for(const x of [-3.17,3.17]){
    box(s,x,.52,1.76,.74,.32,.74,steel);
    for(let j=0;j<13;j++)ball(s,x+(random()-.5)*.46,.75+random()*.5,1.76+(random()-.5)*.57,.13,.26,.15,leaves[j%leaves.length]);
  }
  // Le même bâtiment côté intérieur : comptoir et étagères.
  for(const x of [-2.6,0,2.6]){
    box(s,x,4.10,-1.52,.027,.97,.027,steel);cyl(s,x,3.58,-1.52,.175,.36,.19,bronze,28);cyl(s,x,3.47,-1.52,.25,.25,.034,luminous,28);
    glow(s,V(x,3.41,-1.5),1.52,0xffa852,.40);
  }
  box(s,0,1.0,-3.9,6.63,1.15,.62,wood);
  box(s,0,1.61,-3.9,6.68,.14,.76,cream);
  box(s,0,1.10,-3.525,6.48,.07,.07,bronze);
  for(let i=0;i<9;i++){
    const x=(i-4)*.71;
    box(s,x,.79,-3.58,.60,.60,.07,teal);
    box(s,x,.97,-3.52,.23,.032,.05,bronze);
  }
  for(let i=0;i<16;i++){
    const x=(i-7.5)*.345, h=.10+random()*.22;
    cyl(s,x,1.67+h/2,-3.89,.071,.082,h,i%3===0?bronze:(i%3===1?cream:dark),14);
    cyl(s,x,1.69+h,-3.89,.071,.071,.037,steel,14);
  }
  box(s,0,1.02,-1.53,3.78,1.28,1.34,wood);
  for(let i=0;i<33;i++)box(s,(i-16)*.107,1.02,-.823,.042,1.18,.036,bronze);
  box(s,0,1.72,-1.52,3.97,.16,1.47,cream);
  box(s,0,1.587,-.775,3.82,.048,.043,amber);glow(s,V(.0,1.61,-.74),1.12,0xffbd68,.30);
  const book=box(s,0,2.16,-1.47,1.22,.73,.09,steel);book.rotation.x=-.23;
  const cover=texture((c,w,h)=>{
    c.fillStyle="#192d2d";c.fillRect(0,0,w,h);c.strokeStyle="#d4a46a";c.lineWidth=5;c.strokeRect(12,12,w-24,h-24);
    c.fillStyle="#e5ae73";c.beginPath();c.ellipse(w/2,h*.40,70,43,-.22,0,2*Math.PI);c.fill();
    c.strokeStyle="#fff0c3";c.lineWidth=8;for(let i=0;i<3;i++){c.beginPath();c.moveTo(w*.44+i*21,h*.33);c.quadraticCurveTo(w*.46+i*21,h*.39,w*.43+i*21,h*.45);c.stroke();}
    c.textAlign="center";c.fillStyle="#ffefd4";c.font="40px Georgia";c.fillText(_t("Fiches").slice(0,20),w/2,h*.80);
  },512,300);
  const f=box(s,0,2.16,-1.40,1.14,.66,.014,new T.MeshBasicMaterial({map:cover,side:T.DoubleSide}));f.rotation.x=-.23;
  exhibit=V(0,2.10,-1.16);
  for(const x of [-1.34,1.31]){
    const p=cyl(s,x,1.824,-1.44,.21,.14,.06,bronze,16);
    ball(s,x,1.89,-1.44,.17,.089,.14,x<0?m(0xaf673a):m(0xb18b59));
  }
  for(const x of [-2.9,2.9]){
    cyl(s,x,.92,-.5,.29,.32,.78,teal,18);
    for(let i=0;i<5;i++){const dx=(random()-.5)*.65, dz=(random()-.5)*.65, ht=.45+random()*.39;
      tube(s,[V(x,1.15,-.5),V(x+dx*.5,1.35,-.5+dz*.6),V(x+dx,1.3+ht,-.5+dz)],.019,bark);
      ball(s,x+dx,1.3+ht,-.5+dz,.24,.12,.14,leaves[i%leaves.length]);
    }
  }
  return s;
}

  avancer.addEventListener('click', visite); balise.addEventListener('click', visite);
  fermer.addEventListener('click', () => detruire());
  p.addEventListener('cancel', (event) => { event.preventDefault(); detruire(); });
  try {
    const params = { antialias: true, alpha: true };
    const gl = toile.getContext('webgl2', params);
    r = gl ? new T.WebGLRenderer({ canvas: toile, context: gl, ...params }) : creerRenduLogiciel(T, toile);
    if (gl) {
      r.outputColorSpace = T.SRGBColorSpace; r.toneMapping = T.ACESFilmicToneMapping;
      r.toneMappingExposure = 1.22; r.setPixelRatio(Math.min(devicePixelRatio,1.6));
      toile.addEventListener('webglcontextlost', () => detruire(), { once:true });
    }
    scene = diorama();
    conteneur.append(p); p.showModal();
    if (!reduit.matches) mouvement = { depart: { p: V(20,17,31), a: V(0,1.32,.35), f: 46 }, debut: performance.now(), duree: 1050 };
    observateur = new ResizeObserver(taille); observateur.observe(p); taille();
    avancer.focus();
  } catch (erreur) {
    detruire();
    throw erreur;
  }
  return { fermer: () => detruire() };

}
