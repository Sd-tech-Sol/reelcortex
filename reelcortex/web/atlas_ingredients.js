/* Stations de cuisine : répertoire de fiches et miniatures 3D locales. */
const stations = [
  { id:'volaille', titre:'Volaille', anchor:[-2.12,1.83,.76], meuble:[-2.72,.76,Math.PI/2], mots:/\b(poulets?|chicken|poultry|volaille|dindes?|turkey|canards?|duck)\b/ },
  { id:'boeuf', titre:'Bœuf', anchor:[-2.12,1.83,-.84], meuble:[-2.72,-.84,Math.PI/2], mots:/\b(boeuf|beef|steaks?|bavette|brisket|veal|veau|bison)\b/ },
  { id:'autres-viandes', titre:'Porc et agneau', anchor:[-2.12,1.83,-2.40], meuble:[-2.72,-2.40,Math.PI/2], mots:/\b(porc|pork|bacon|jambons?|ham|agneau|lamb|mouton|mutton|saucisses?|sausages?)\b/ },
  { id:'poisson', titre:'Poissons et fruits de mer', anchor:[2.12,1.83,.76], meuble:[2.72,.76,-Math.PI/2], mots:/\b(poissons?|saumons?|salmon|fish|truites?|trout|tuna|thons?|cod|morues?|fruits de mer|seafood|crevettes?|shrimp|petoncles?|scallops?)\b/ },
  { id:'potager', titre:'Fruits, légumes et légumineuses', anchor:[2.12,1.83,-.84], meuble:[2.72,-.84,-Math.PI/2], mots:/\b(legumes?|vegetables?|fruits?|salades?|salads?|pommes? de terre|potatoes?|tomat[eo]s?|carottes?|carrots?|courges?|mushrooms?|champignons?|lentilles?|lentils?|legumes|pois|beans?|haricots?|oignons?|onions?|tofu|vegetari[ae]n\w*|vegan\w*)\b/ },
  { id:'cereales', titre:'Pains, céréales et farines', anchor:[2.12,1.83,-2.40], meuble:[2.72,-2.40,-Math.PI/2], mots:/\b(pains?|bread|baking|boulangerie|farines?|flour|pates?|pasta|noodles?|riz|rice|oats?|avoine|quinoa|grains?|cereales?|pancakes?|gaufres?|waffles?|cookies?)\b/ },
  { id:'lait-oeufs', titre:'Œufs et produits laitiers', anchor:[-1.98,1.83,-3.17], meuble:[-1.98,-3.82,0], mots:/\b(oeufs?|eggs?|lait|milk|creme|cream|fromages?|cheese|yogou?rts?|beurre|butter|dairy)\b/ },
  { id:'garde-manger', titre:'Herbes, épices et garde-manger', anchor:[1.98,1.83,-3.17], meuble:[1.98,-3.82,0], mots:/\b(herbes?|herbs?|epices?|spices?|sauces?|conserves?|preserving|pickl\w*|huiles?|oil|sels?|salt|pepper|poivre|sucres?|sugars?|assaisonnement\w*|vinaig\w*|marinad\w*)\b/ },
];

const normaliser = (v) => String(v || '').toLowerCase().replace(/œ/g,'oe').replace(/æ/g,'ae').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[-_’'\/]/g,' ');
export function postesCuisine(fiches = [], plan) {
  const slots = stations.map((_, i) => i);
  if (plan) {
    let h = plan.seed >>> 0;
    for (let i=slots.length-1;i>0;i--) {
      h=(Math.imul(h,1664525)+1013904223)>>>0;
      const j=Math.floor(h/4294967296*(i+1)); [slots[i],slots[j]]=[slots[j],slots[i]];
    }
  }
  const resultat = stations.map((s, i) => {
    const site = stations[slots[i]];
    return { id:s.id, titre:s.titre, fiches:[], position:site.anchor.slice(), meuble:site.meuble.slice() };
  });
  for (const f of fiches) {
    if (!f) continue;
    const principal = normaliser(f.titre);
    const milieu = normaliser([f.sous_categorie, f.tags, f.mots_cles].flat(2).filter(Boolean).join(' '));
    const secondaire = normaliser(f.resume);
    // Les termes de la fiche passent avant ses accompagnements; une note peut
    // rester accessible dans plusieurs postes quand plusieurs ingrédients sont explicites.
    let idx = stations.map((s,i) => s.mots.test(principal) || s.mots.test(milieu) ? i : -1).filter(i=>i!==-1);
    if (!idx.length) idx = stations.map((s,i) => s.mots.test(secondaire) ? i : -1).filter(i=>i!==-1);
    if (!idx.length) idx = [stations.length-1];
    for (const i of idx) resultat[i].fiches.push(f);
  }
  return resultat;
}

export function decorerCuisine(T, scene, postes = postesCuisine()) {
  const palette = {
    nuit:0x162d30, jade:0x356866, vert:0x467054, feuille:0x668c51, metal:0x9a7654, laiton:0xd8a96b,
    miel:0xd99f50, ivoire:0xe7d4a9, plume:0xffe9c8, malte:0xb77f54, cuir:0x714230, sombre:0x2f2624,
    corail:0xd87566, rouge:0xaa4535, tomate:0xc8513c, saumon:0xe19474, mer:0x469d9d,
    bleu:0x517f7f, ardoise:0x274447, papier:0xbc9c72, sable:0xc5a274,
  };
  const materials = Object.fromEntries(Object.entries(palette).map(([k,color]) => [k,new T.MeshStandardMaterial({
    color, roughness:k==='laiton' ? .44 : .72, metalness:k==='laiton' ? .55 : .03,
  })]));
  materials.ambre = new T.MeshStandardMaterial({color:0xf7ba64,emissive:0xc47738,emissiveIntensity:.62,roughness:.53});
  function mesh(parent, g, mat, x,y,z, sx=1,sy=1,sz=1) {
    const m=new T.Mesh(g,materials[mat]); m.position.set(x,y,z); m.scale.set(sx,sy,sz); parent.add(m); return m;
  }
  // Géométries partagées : silhouettes lisibles, coût modeste en WebGL et en rendu logiciel.
  const sphere=new T.SphereGeometry(1,10,7), cub=new T.BoxGeometry(1,1,1), base=new T.CylinderGeometry(.5,.46,1,12);
  const plateau=new T.CylinderGeometry(.5,.48,1,18), cone=new T.ConeGeometry(1,1,8);
  const olive=(s,mat,x,y,z,a,b,c)=>mesh(s,sphere,mat,x,y,z,a,b,c);
  const boite=(s,mat,x,y,z,a,b,c)=>mesh(s,cub,mat,x,y,z,a,b,c);
  const cyl=(s,mat,x,y,z,a,b,c=a)=>mesh(s,base,mat,x,y,z,a,b,c);
  const socle=(s,mat,x,y,z,a,b,c=a)=>mesh(s,plateau,mat,x,y,z,a,b,c);
  const pointe=(s,mat,x,y,z,a,b,c=a)=>mesh(s,cone,mat,x,y,z,a,b,c);
  function segment(s,mat,a,b,r1,r2=r1) {
    const aa = new T.Vector3(...a), bb = new T.Vector3(...b), d = bb.clone().sub(aa);
    const m = mesh(s,base,mat,...aa.clone().addScaledVector(d,.5).toArray(),r1*2,d.length(),r2*2);
    m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),d.normalize());
    return m;
  }
  const poulet = (s) => {
    olive(s,'plume',-.04,.25,.06,.225,.21,.16);
    olive(s,'ivoire',-.07,.24,.185,.124,.09,.035).rotation.z=-.23;
    olive(s,'ivoire',-.06,.24,-.068,.112,.087,.031).rotation.z=-.23;
    olive(s,'plume',.1,.36,.07,.098,.175,.085);
    olive(s,'plume',.168,.51,.075,.101,.09,.079);
    const b = pointe(s,'miel',.262,.512,.075,.037,.103,.026); b.rotation.z=-Math.PI/2;
    olive(s,'rouge',.209,.436,.077,.027,.047,.024);
    for (let i=0;i<3;i++) olive(s,'rouge',.116+i*.04,.6+i*.008,.077,.033,.037-i*.002,.019);
    for (const side of [-1,1]) olive(s,'sombre',.207,.532,.075+side*.068,.015,.015,.01);
    for(let i=0;i<3;i++) olive(s,i===1?'plume':'ivoire',-.25+i*.011,.386+i*.035,.06+(i-1)*.052,.052,.18,.036).rotation.z=.64+i*.11;
    for(const side of [-1,1]) {
      segment(s,'miel',[-.065,.14,.052+side*.085],[-.066,.028,.052+side*.085],.014);
      for(const d of [-1,1]) segment(s,'miel',[-.066,.025,.052+side*.085],[.016,.018,.052+side*.085+d*.034],.009);
    }
  };
  const boeuf = (s) => {
    olive(s,'cuir',-.025,.30,.01,.283,.174,.129);
    olive(s,'malte',.13,.37,.01,.16,.145,.127);
    olive(s,'cuir',.223,.372,.015,.103,.131,.13).rotation.z=.29;
    olive(s,'malte',.302,.323,.028,.084,.075,.091).rotation.z=.15;
    olive(s,'ivoire',.35,.304,.03,.04,.052,.078);
    for(const side of [-1,1]) {
      const z=.015+side*.105;
      olive(s,'cuir',.268,.421,z,.045,.026,.047).rotation.x=side*.24;
      const horn=pointe(s,'ivoire',.249,.47,z+side*.025,.028,.107,.025); horn.rotation.x=side*.69;
      olive(s,'sombre',.298,.392,.027+side*.076,.014,.014,.012);
      olive(s,'sombre',.38,.312,.03+side*.039,.009,.012,.011);
      for(const x of [-.177,.145]) {
        segment(s,'cuir',[x,.24,.011+side*.093],[x-.012,.048,.011+side*.095],.033);
        olive(s,'sombre',x-.012,.031,.011+side*.096,.034,.021,.034);
      }
    }
    segment(s,'cuir',[-.26,.367,.019],[-.314,.172,.11],.013);
    olive(s,'sombre',-.317,.148,.113,.019,.054,.022).rotation.z=-.23;
  };
  const porc = (s) => {
    olive(s,'saumon',-.09,.205,.02,.23,.13,.116);
    olive(s,'corail',.095,.237,.026,.103,.096,.087);
    olive(s,'saumon',.197,.223,.027,.054,.054,.059);
    for(const side of [-1,1]) {
      pointe(s,'saumon',.090,.324,.025+side*.057,.035,.102).rotation.x=side*.32;
      olive(s,'sombre',.149,.252,.025+side*.071,.011,.012,.009);
      olive(s,'rouge',.238,.223,.027+side*.025,.008,.010,.008);
      for(const x of [-.21,.065]) {
        segment(s,'corail',[x,.15,.028+side*.074],[x,.038,.028+side*.075],.023);
        olive(s,'cuir',x,.026,.028+side*.075,.026,.017,.025);
      }
    }
    const courbe = new T.CatmullRomCurve3([[-.289,.267,0],[-.335,.303,.05],[-.304,.334,.071],[-.282,.301,.048]].map(a=>new T.Vector3(...a)));
    mesh(s,new T.TubeGeometry(courbe,11,.009,4,false),'corail',0,0,0);
  };
  const autresViandes = (s) => {
    const porcelet=new T.Group(); porcelet.position.set(-.19,0,.035); porcelet.scale.setScalar(.65); s.add(porcelet); porc(porcelet);
    const a=new T.Group(); a.position.set(.205,0,-.032); a.scale.setScalar(.71); s.add(a);
    olive(a,'plume',-.07,.237,.015,.219,.146,.121);
    for(let j=0;j<9;j++){
      const f=j/9*Math.PI*2;
      olive(a,j%3?'plume':'ivoire',-.061+Math.cos(f)*.124,.276+Math.sin(f)*.060,.035+Math.cos(f*2)*.066,.091,.089,.073);
    }
    olive(a,'sombre',.140,.270,.028,.072,.103,.065);
    olive(a,'sombre',.183,.239,.028,.062,.056,.058);
    for(const side of [-1,1]){
      olive(a,'sombre',.123,.315,.028+side*.077,.043,.030,.058).rotation.x=side*.20;
      olive(a,'ivoire',.174,.283,.028+side*.052,.012,.012,.008);
      for(const x of [-.185,.055]) segment(a,'sombre',[x,.145,.020+side*.080],[x,.022,.020+side*.081],.020);
    }
  };
  const poisson = (s) => {
    const base = olive(s,'mer',.012,.224,.026,.27,.112,.059); base.rotation.z=.13;
    olive(s,'bleu',-.013,.262,.028,.195,.055,.055).rotation.z=.13;
    for(const side of [-1,1]) {
      olive(s,'ivoire',.192,.25,.028+side*.043,.021,.023,.010);
      olive(s,'sombre',.202,.252,.028+side*.05,.013,.015,.012);
      for(let i=0;i<4;i++) olive(s,'jade',-.12+i*.055,.218+i*.007,.032+side*.058,.012,.035,.008).rotation.z=-.57;
    }
    pointe(s,'mer',-.296,.207,.02,.053,.177,.014).rotation.z=-.73;
    pointe(s,'bleu',-.342,.135,.014,.049,.132,.011).rotation.z=.60;
    pointe(s,'mer',-.08,.34,.027,.094,.11,.012).rotation.z=.38;
    segment(s,'metal',[.028,.037,.007],[.028,.18,.019],.014);
    socle(s,'ardoise',.025,.022,0,.27,.03,.255);
  };
  const potager = (s) => {
    for(const x of [-.32,.32]) boite(s,'metal',x,.071,.02,.035,.126,.272);
    for(const z of [-.119,.156]) boite(s,'metal',0,.037,z,.682,.051,.025);
    boite(s,'metal',0,.022,.015,.665,.036,.25);
    for(let i=0;i<5;i++){
      const x=-.244+i*.118, z=i%2 ? .068 : -.048;
      olive(s,i%3===0?'miel':'tomate',x,.100,z,.085,.069,.066);
      olive(s,'feuille',x,.169,z,.035,.019,.025).rotation.y=i;
    }
    for(let j=0;j<5;j++) olive(s,j%2?'vert':'feuille',-.12+j*.061,.168+(j%2)*.029,-.11,.070,.118,.027).rotation.z=(j-2)*.22;
    for(let i=0;i<3;i++){
      pointe(s,'miel',.19+i*.036,.139,.069+i*.021,.036,.234,.024).rotation.z=-1+i*.1;
      olive(s,'feuille',.287+i*.03,.194,.071+i*.022,.028,.064,.012).rotation.z=-.6;
    }
  };
  const cereales = (s) => {
    socle(s,'metal',-.102,.016,.03,.484,.031,.24);
    olive(s,'miel',-.107,.092,.03,.218,.091,.107).rotation.z=.10;
    for(let j=0;j<4;j++) olive(s,'plume',-.218+j*.077,.162+Math.sin(j)*.017,.032,.016,.011,.063).rotation.y=-.45;
    const sac=olive(s,'sable',.203,.145,-.057,.106,.135,.087); sac.rotation.z=-.12;
    cyl(s,'papier',.204,.275,-.056,.083,.029);
    for(let i=0;i<5;i++){
      const x=.28+i*.022, y=.24+i*.026, z=.032+i*.017;
      segment(s,'metal',[.23,.018,.075],[x,y,z],.008);
      for(const d of [-1,1]) olive(s,'miel',x+d*.014,y-.015,z,.017,.036,.013).rotation.z=d*-.35;
    }
  };
  const laitiers = (s) => {
    socle(s,'jade',-.091,.022,.087,.383,.036,.227);
    for(let i=0;i<5;i++) olive(s,i%2?'plume':'sable',-.21+(i%3)*.11,.078,.042+Math.floor(i/3)*.097,.043,.066,.041).rotation.z=(i-2)*.12;
    cyl(s,'plume',.209,.124,.028,.145,.235);
    olive(s,'plume',.209,.232,.028,.073,.067,.073);
    cyl(s,'plume',.209,.296,.028,.073,.089);
    cyl(s,'jade',.209,.349,.028,.089,.028);
    cyl(s,'bleu',.209,.146,.028,.152,.066);
    const cheese = new T.CylinderGeometry(.132,.132,.092,12,1,false,.52,Math.PI*1.7);
    mesh(s,cheese,'miel',-.205,.054,-.094);
  };
  const epices = (s) => {
    for(let i=0;i<3;i++){
      const x=-.24+i*.155, z=i*.035, h=.255+(i%2)*.07;
      cyl(s,['tomate','miel','vert'][i],x,h/2,z,.111,h);
      cyl(s,'ivoire',x,.096,z,.115,.069);
      cyl(s,'laiton',x,h+.018,z,.115,.037);
    }
    cyl(s,'jade',.249,.060,-.05,.19,.118);
    for(let i=0;i<8;i++){
      const a=i*2.40, x=.249+Math.cos(a)*.065, z=-.05+Math.sin(a)*.061;
      segment(s,'vert',[.249,.098,-.05],[x,.235+(i%3)*.05,z],.007);
      olive(s,i%3?'feuille':'vert',x,.235+(i%3)*.05,z,.042,.074,.015).rotation.z=(i-3)*.26;
    }
  };
  const styles = {
    volaille:['malte',poulet], boeuf:['cuir',boeuf], 'autres-viandes':['corail',autresViandes],
    poisson:['mer',poisson], potager:['vert',potager], cereales:['sable',cereales],
    'lait-oeufs':['bleu',laitiers], 'garde-manger':['miel',epices],
  };
  // Assemble les maillages statiques d’un même matériau en une seule
  // passe par meuble. Les transformations des figurines restent dans le volume.
  function assembler(g) {
    const paquets=new Map(), inverse=new T.Matrix4(), relative=new T.Matrix4(), normale=new T.Matrix3(), v=new T.Vector3(), n=new T.Vector3();
    g.updateMatrixWorld(true); inverse.copy(g.matrixWorld).invert();
    g.traverse((m)=>{
      if(!m.isMesh)return;
      let b=paquets.get(m.material);
      if(!b){b={xyz:[],normales:[],idx:[]};paquets.set(m.material,b);}
      const p=m.geometry.attributes.position, ns=m.geometry.attributes.normal, idx=m.geometry.index;
      const off=b.xyz.length/3;
      relative.multiplyMatrices(inverse,m.matrixWorld);
      normale.getNormalMatrix(relative);
      for(let i=0;i<p.count;i++){
        v.fromBufferAttribute(p,i).applyMatrix4(relative);
        n.fromBufferAttribute(ns,i).applyNormalMatrix(normale);
        b.xyz.push(v.x,v.y,v.z); b.normales.push(n.x,n.y,n.z);
      }
      if(idx)for(let i=0;i<idx.count;i++)b.idx.push(off+idx.getX(i));
      else for(let i=0;i<p.count;i++)b.idx.push(off+i);
    });
    g.clear();
    for(const [mat,b] of paquets){
      const geo=new T.BufferGeometry();
      geo.setAttribute('position',new T.Float32BufferAttribute(b.xyz,3));
      geo.setAttribute('normal',new T.Float32BufferAttribute(b.normales,3));
      geo.setIndex(b.idx);
      g.add(new T.Mesh(geo,mat));
    }
  }

  const ilot=new T.Group(); ilot.name='Atlas · Miniatures et ingrédients';
  for (const s of stations.filter(({id})=>postes.some((p)=>p.id===id))) {
    const g=new T.Group(),[x,z,rotation]=postes.find((p)=>p.id===s.id)?.meuble || s.meuble;
    g.name='atlas-station-'+s.id; g.position.set(x,0,z); g.rotation.y=rotation; ilot.add(g);
    const [accent,symbole]=styles[s.id];
    // Meuble bas et socle ovale, liseré ambré vers l’allée.
    for(const u of [-.44,.44]) for(const v of [-.215,.215]) cyl(g,'metal',u,.583,v,.048,.42);
    boite(g,'nuit',0,.82,0,1.065,.315,.573);
    boite(g,'jade',0,.840,.295,.974,.221,.031);
    for(let i=0;i<9;i++) boite(g,'metal',-.43+i*.107,.84,.315,.009,.178,.010);
    boite(g,'metal',0,.993,0,1.105,.064,.611);
    boite(g,'ardoise',0,1.039,0,1.09,.034,.602);
    boite(g,'ambre',0,1.013,.312,.999,.017,.019);
    socle(g,accent,0,1.090,-.042,.750,.063,.344);
    socle(g,'laiton',0,1.115,-.042,.727,.019,.328);
    const objet=new T.Group(); objet.position.set(0,1.125,-.041); objet.rotation.y=-.13; g.add(objet);
    symbole(objet); assembler(g);
  }
  scene.add(ilot);
  return ilot;
}
