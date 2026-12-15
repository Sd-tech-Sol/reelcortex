/* L'Atlas se pose dans un paysage. Les deux rendus utilisent la même carte. */
export const SOL_PAYSAGE=Object.freeze({xmin:-8.9,xmax:8.9,zmin:-8.45,zmax:7.15,y:1.68});
export const entreePaysage=()=>({x:.5,z:6.7,lacet:0,site:-.055});
export function modePaysage() { return 'paysage'; }  // TASK-088 : plus de style « Blocs » (la partie Minecraft est retirée)
export function ordreSousCategories(liste) {
  return [...liste].sort((a,b)=>(b[1]?.length||0)-(a[1]?.length||0)||String(a[0]).localeCompare(String(b[0]),'fr'));
}
const styles={
  peche:[0x486458,0x708977,0x504b49,0x7ea5ab,0x203d44],
  refuge:[0x3d553e,0x6b7951,0x5d6253,0x9bafaf,0x314a4f],
  cuisine:[0x4d6b43,0x849a57,0x76644a,0xb1aaa0,0x4c5c59],
  serre:[0x3e7059,0x73965a,0x566454,0x8cbfac,0x335860],
  atelier:[0x60664f,0x857e5b,0x71614e,0xa5a398,0x47535a],
  laboratoire:[0x3d485d,0x68788c,0x4b465b,0x91a7bc,0x313951],
  studio:[0x574760,0x87798d,0x625268,0xb299b6,0x473653],
  arena:[0x596e4b,0x8c936a,0x696a54,0xa5b5af,0x4d615e],
  galerie:[0x57506a,0x857383,0x645769,0xb6a8b8,0x4e455f],
  observatoire:[0x525f6a,0x818e9a,0x5f6878,0x9eb5bb,0x384f69],
};
const neutre=[0x4f5067,0x84778b,0x645c64,0xa5a2b3,0x47465f];
const clamp=(x)=>Math.max(0,Math.min(1,x));
export function construirePaysage(T,plan,postes,mode='paysage') {
  const blocs=modePaysage(mode)==='blocs';
  const theme=plan.type, peche=theme==='peche', camp=theme==='refuge', cultures=theme==='serre'||theme==='cuisine';
  const [sol,clair,roche,ciel,ombre]=styles[theme]||neutre;
  const C=(v)=>new T.Color(v);
  const s=new T.Scene();
  s.background=C(ciel);
  s.fog=new T.FogExp2(ciel,.015);
  const cielGeo=new T.SphereGeometry(108,32,16), points=cielGeo.attributes.position, gradients=[];
  const horizon=C(ciel).lerp(C(0xffe9cd),.28), zenith=C(ombre).lerp(C(ciel),.22);
  for(let i=0;i<points.count;i++){
    const v=horizon.clone().lerp(zenith,clamp((points.getY(i)+2)/56)**.66);
    gradients.push(v.r,v.g,v.b);
  }
  cielGeo.setAttribute('color',new T.Float32BufferAttribute(gradients,3));
  const firmament=new T.Mesh(cielGeo,new T.MeshBasicMaterial({vertexColors:true,side:T.BackSide,fog:false,depthWrite:false}));
  firmament.renderOrder=-10;s.add(firmament);
  s.add(new T.HemisphereLight(0xd7e8ff,0x6a6259,2.14));
  const soleil=new T.DirectionalLight(0xffdcaa,2.32);
  soleil.position.set(-12,19,5);s.add(soleil);
  let rng=plan.seed>>>0;
  const nb=()=>((rng=(Math.imul(1664525,rng)+1013904223)>>>0)/4294967296);
  const mater=(color,roughness=.95)=>new T.MeshStandardMaterial({color,roughness,flatShading:blocs});
  const mats={
    chemin:mater(C(roche).lerp(C(0xbdb18b),.48)), roche:mater(roche),
    bois:mater(C(plan.bois).lerp(C(0x472d1f),.47)),
    souche:mater(0x76543b), feuille:mater(C(sol).lerp(C(0x364f45),.55)),
    pin:mater(C(ombre).lerp(C(0x2b5945),.46)),
    toile:mater(0xd6c3a2), toile2:mater(0xb07858), cuivre:mater(0xbe8c6c,.69),
    sombre:mater(ombre), metal:mater(0x7d9195,.49),
    balise:new T.MeshBasicMaterial({color:C(plan.accent).lerp(C(0xffc67a),.64)}),
    feu:new T.MeshBasicMaterial({color:0xff9f4d}),
    neige:mater(C(ciel).lerp(C(0xf4e5d3),.54)), terre:mater(C(roche).lerp(C(sol),.54))
  };
  const geos={cube:new T.BoxGeometry(1,1,1), tronc:new T.CylinderGeometry(.43,.5,1,8),
    cone:new T.ConeGeometry(.5,1,8), rond:new T.IcosahedronGeometry(.5,0),
    roche:new T.DodecahedronGeometry(.5,0)};
  const pose=(form,mat,x,y,z,w,h,d,rot=0)=>{
    const m=new T.Mesh(geos[form]||geos.cube,mat);
    m.position.set(x,y,z);m.scale.set(w,h,d);m.rotation.y=rot;s.add(m);return m;
  };
  const bloc=(mat,x,y,z,w,h,d,rot)=>pose('cube',mat,x,y,z,w,h,d,rot);
  const forme=(nature,mat,x,y,z,w,h,d,rot)=>pose(blocs?'cube':nature,mat,x,y,z,w,h,d,rot);
  function barre(mat,a,b,w) {
    const u=new T.Vector3(...a),v=new T.Vector3(...b).sub(u),c=u.addScaledVector(v,.5);
    const m=forme('tronc',mat,c.x,c.y,c.z,w,v.length(),w);
    m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize());return m;
  }
  // Une même topographie alimente les deux rendus et ne déplace jamais les repères.
  function H(x,z){
    const bord=clamp(Math.max((Math.abs(x)-10)/15,(-z-10)/15,(z-9)/17));
    const rive=peche ? clamp((-z-9.8)/2.2) : 0;
    const lac=peche ? rive*(2.6+Math.cos(x*.11)*.82) : 0;
    const dunes=1.74*Math.sin(x*.14+plan.rive)+1.04*Math.cos(z*.19-x*.16)+1.48*Math.sin(x*.062+z*.10);
    return bord*dunes*.68-lac;
  }
  const couleurSol=C(sol), couleurClaire=C(clair), couleurRoche=C(roche), color=C(sol);
  const pos=[], col=[];
  function point(x,y,z,n) {
    pos.push(x,y,z);
    const bruit=clamp(.38+.24*Math.sin(x*.39+plan.rive)+.19*Math.cos(z*.28+x*.4));
    color.copy(couleurSol).lerp(couleurClaire,bruit).lerp(couleurRoche,n*.54);
    col.push(color.r,color.g,color.b);
  }
  function quad(a,b,c,d,n=0) { for(const v of [a,b,c,a,c,d])point(...v,n); }
  const pas=blocs?2:1.36, limite=48;
  for(let x=-limite;x<limite;x+=pas)for(let z=-58;z<27;z+=pas) {
    const X=x+pas,Z=z+pas;
    if (!blocs) quad([x,H(x,z),z],[x,H(x,Z),Z],[X,H(X,Z),Z],[X,H(X,z),z]);
    else {
      const h=Math.round(H(x,z)*2)*.5;
      quad([x,h,z],[x,h,Z],[X,h,Z],[X,h,z]);
      const voisin=Math.round(H(X,z)*2)*.5, devant=Math.round(H(x,Z)*2)*.5;
      if(h!==voisin)quad([X,h,z],[X,h,Z],[X,voisin,Z],[X,voisin,z],.75);
      if(h!==devant)quad([x,h,Z],[x,devant,Z],[X,devant,Z],[X,h,Z],.75);
    }
  }
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));
  g.setAttribute('color',new T.Float32BufferAttribute(col,3));g.computeVertexNormals();
  s.add(new T.Mesh(g,new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.95})));
  // Silhouette lointaine et soleil, hors de la zone explorée.
  const lointain=mater(C(ciel).lerp(C(ombre),.52)), lointain2=mater(C(ciel).lerp(C(ombre),.28));
  for(let i=0;i<13;i++){
    const x=(i-6)*9.3, z=-52-nb()*12, h=5.9+nb()*14.5;
    forme('cone',i%2?lointain:lointain2,x,h*.1-3,z,14+nb()*15,h,15+nb()*18,nb()*2);
  }
  const disque=new T.Mesh(new T.SphereGeometry(3.1,24,16),new T.MeshBasicMaterial({color:0xffe3ba,fog:false}));
  disque.position.set(-29+plan.variations[2]*15,16,-67);s.add(disque);
  // Sentier, à même le terrain, sans porte ni bâtiment obligatoire.
  for(let i=0;i<11;i++){
    const x=Math.sin(i*.34)*.46*plan.inverse,z=6.9-i*1.33;
    forme('roche',mats.chemin,x,.01,z,1.78+nb()*.48,.067,.86+nb()*.30,nb()*.65);
  }
  function arbre(x,z,k=1) {
    const y=H(x,z);
    forme('tronc',mats.souche,x,y+k*.75,z,k*.17,k*1.52,k*.17);
    for(let i=0;i<3;i++)forme('cone',i===1?mats.feuille:mats.pin,x,y+k*(1.38+i*.49),z,k*(1.64-i*.34),k*(1.29-i*.18),k*(1.6-i*.29),i*.28);
  }
  for(let i=0;i<47;i++){
    const x=(8.9+nb()*26)*(i%2?1:-1), z=8-nb()*48;
    if(peche&&z<-11&&Math.abs(x)<21)continue;
    arbre(x,z,.65+nb()*1.35);
  }
  for(let i=0;i<76;i++){
    const x=(2.6+nb()*23)*(i%2?1:-1), z=10-nb()*37;
    if(peche&&z<-10.0)continue;
    const k=.12+nb()*.38;
    forme(i%4?'rond':'roche',i%4?mats.feuille:mats.roche,x,H(x,z)+k*.52,z,k*1.48,k,k,nb()*3);
  }
  if(!blocs){
    const herbes=[], couleur=[];
    // Brins bas regroupés hors du sentier, en une seule géométrie.
    for(let i=0;i<210;i++){
      const x=(1.9+nb()*13)*(i%2?1:-1), z=8-nb()*19;
      if(peche&&z< -9.3)continue;
      for(let j=0;j<5;j++){
        const u=x+nb()*.43-.21,v=z+nb()*.43-.21, h=.09+nb()*.29, y=H(u,v);
        const w=.013+nb()*.015;
        herbes.push(u-w,y,v,u+w,y,v,u+(nb()-.5)*.21,y+h,v+.055);
        const mat=couleurSol.clone().lerp(couleurClaire,.21+nb()*.47);
        for(let k=0;k<3;k++) couleur.push(mat.r,mat.g,mat.b);
      }
    }
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(herbes,3));
    g.setAttribute('color',new T.Float32BufferAttribute(couleur,3));g.computeVertexNormals();
    s.add(new T.Mesh(g,new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.94})));
  }
  if(peche) {
    const eau=new T.MeshStandardMaterial({color:C(plan.horizon).lerp(C(0x347f91),.64),roughness:.33,metalness:.12});
    const surface=new T.Mesh(new T.PlaneGeometry(100,61),eau);
    surface.rotation.x=-Math.PI/2;surface.position.set(0,-.56,-41);s.add(surface);
    const reflet=new T.MeshBasicMaterial({color:0xcbecdf,transparent:true,opacity:.27});
    for(let i=0;i<34;i++){
      const x=(nb()-.5)*62,z=-13-nb()*41;
      bloc(reflet,x,-.548,z,.39+nb()*2.85,.006,.055+nb()*.10,nb()*.22);
    }
    for(let q=0;q<16;q++){
      const z=-7.6-q*.39,x=-2.4;
      bloc(mats.bois,x,.075,z,2.34,.15,.34);
      if(q%4===0)for(const a of [-1,1])forme('tronc',mats.souche,x+a*1.02,.02,z,.19,1.6,.19);
    }
    forme('rond',mats.bois,4.9,-.19,-14.2,1.98,.49,3.48,.28);
    bloc(mats.toile,4.9,.085,-14.2,1.34,.13,.44,.28);
    barre(mats.cuivre,[-1.3,.2,-8.4],[-.28,2.46,-10.32],.044);
    barre(mats.metal,[-.28,2.46,-10.32],[-.26,-.64,-12.4],.008);
    for(let i=0;i<11;i++){
      const x=(i-5)*1.41;
      for(let j=0;j<3;j++)barre(mats.feuille,[x,-.04,-9.72],[x+(j-1)*.13,.40+nb()*.45,-9.86],.035);
    }
  } else if(camp) {
    for(const x of [-5.44,5.12]){
      const z=x<0?-3.35:-5.52;
      for(const sign of [-1,1]){
        const m=bloc(sign<0?mats.toile:mats.toile2,x+sign*.59,1.23,z,1.52,.12,2.63);
        m.rotation.z=sign*-.71;
      }
      for(const sign of [-1,1]){
        barre(mats.bois,[x,1.71,z+.93],[x+sign*1.47,.08,z+1.62],.047);
        barre(mats.bois,[x,1.71,z-.93],[x+sign*1.47,.08,z-1.62],.047);
      }
    }
    for(let i=0;i<11;i++){
      const a=i*Math.PI*2/11;
      forme('roche',mats.roche,4.35+Math.cos(a)*.75,.14,.45+Math.sin(a)*.75,.39,.28,.41,i*.46);
    }
    for(let i=0;i<4;i++)forme('cone',mats.feu,4.36+i*.17-.25,.30+i*.06,.47,.24,.35+nb()*.34,.24,i);
  } else if(cultures) {
    for(const x of [-5.55,5.45])for(const z of [-5.68,-2.9,1.05]){
      bloc(mats.bois,x,.13,z,2.45,.22,1.51);bloc(mats.terre,x,.245,z,2.32,.075,1.38);
      for(let i=0;i<8;i++){
        const u=x+(i%4-1.5)*.52,v=z+(i<4?-.31:.31);
        forme('rond',mats.feuille,u,.44,v,.37,.43,.37,nb()*4);
        if((theme==='cuisine')&&(i%2))forme('rond',mats.toile2,u,.57,v-.1,.14,.18,.14);
      }
    }
  } else {
    // Un repère ouvert et quelques volumes propres à la famille, pas des murs.
    for(let i=0;i<10;i++){
      const a=Math.PI*.82+i*.132,x=Math.cos(a)*7.3,z=-7.2+Math.sin(a)*2.5;
      const h=.55+nb()*2.25;
      forme(theme==='laboratoire'?'cube':'roche',i%2?mats.sombre:mats.roche,x,h*.5,z,.55+nb()*.46,h,.56+nb()*.34,a);
      if(i%3===0)forme('rond',mats.balise,x,h+.07,z,.15,.15,.15);
    }
    if(theme==='studio'||theme==='arena'||theme==='galerie'){
      forme('tronc',mats.bois,0,.09,-5.72,4.7,.18,2.6);
      for(let i=0;i<3;i++)bloc(mats.chemin,0,i*.08,-4.21-i*.29,4-i*.45,.13,.31);
    }
  }
  for (const poste of postes) {
    const [x,,z]=poste.position, y=H(x,z);
    forme('roche',mats.chemin,x,y+.076,z,1.18,.16,1.2);
    forme('tronc',mats.sombre,x,y+.48,z,.114,.72,.11);
    forme('rond',poste.fiches.length?mats.balise:mats.metal,x,y+.90,z,.27,.32,.27);
  }
  return s;
}
