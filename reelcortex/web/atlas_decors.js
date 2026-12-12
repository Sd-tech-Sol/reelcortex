/* Dioramas Atlas : palettes et stations partageant le même pavillon et la même caméra.
   Aucun modèle externe. Les stations sont des regroupements calculés sans modifier les fiches. */
const palettes = {
  '01_COOKING_RECIPES': {
    nom: 'Cuisine', lieu: 'L’atelier des recettes', description: 'Suis la balise ambrée pour entrer dans la cuisine.',
    sol: 0x3f6157, murs: 0x263d3e, toit: 0x34545a, accent: 0xffca79, bois: 0x966b4d, ciel: 0x101f27, horizon: 0x375a59
  },
  '02_CAMPING_OUTDOORS': {
    nom: 'Plein air', lieu: 'Le refuge forestier', description: 'Suis la balise pour entrer dans le refuge.',
    sol: 0x426347, murs: 0x344638, toit: 0x3a574a, accent: 0xffbc75, bois: 0xae7950, ciel: 0x101e20, horizon: 0x42574a
  },
  '03_CYBERSECURITY': {
    nom: 'Cybersécurité', lieu: 'Le centre de supervision', description: 'Suis la balise pour entrer dans le centre.',
    sol: 0x3e5863, murs: 0x263641, toit: 0x334c60, accent: 0x8bdfda, bois: 0x617582, ciel: 0x131d2a, horizon: 0x42616e
  },
  '04_AI_TECHNOLOGY': {
    nom: 'Technologie et IA', lieu: 'Le laboratoire des idées', description: 'Suis la balise pour entrer dans le laboratoire.',
    sol: 0x555b76, murs: 0x303447, toit: 0x494861, accent: 0xdfb8fa, bois: 0x856987, ciel: 0x18192c, horizon: 0x514661
  },
  '05_DIY_HOME': {
    nom: 'Maison et bricolage', lieu: 'L’atelier de fabrication', description: 'Suis la balise pour entrer dans l’atelier.',
    sol: 0x616451, murs: 0x4b4638, toit: 0x4f514b, accent: 0xffcd87, bois: 0xa3704d, ciel: 0x201b1c, horizon: 0x625349
  },
  generique: {
    nom: 'Archives', lieu: 'Le pavillon des connaissances', description: 'Suis la balise pour explorer le pavillon.',
    sol: 0x426064, murs: 0x324a4e, toit: 0x3c5b61, accent: 0xa9e4df, bois: 0x94765e, ciel: 0x112229, horizon: 0x43666b
  }
};

const stations = {
  peche: [
    ['noeuds-peche','Nœuds de pêche', /\b(?:noeud|noeuds|knot|knots|palomar|clinche?|bas de ligne|leader)\b/],
    ['leurres','Appâts et leurres', /\b(?:leurre|leurres|lure|lures|bait|appat|appats|mouche|jig|cuiller)\b/],
    ['poissons','Poissons et espèces', /\b(?:poisson|poissons|fish|espece|perchaude|truite|bass|dore|brochet|perche)\b/],
    ['equipement-peche','Techniques et équipement de pêche',null]
  ],
  '02_CAMPING_OUTDOORS': [
    ['abri', 'Abris et couchage', /\b(?:tente|tent|tarp|hauban|abri|shelter|hamac|hammock|repas de camp|campement|sleeping|sac de couchage|ridgeline|noeud|knot)\b/],
    ['feu', 'Feu et cuisine de camp', /\b(?:feu|fire|tinder|ember|stove|rechaud|bois sec|cuisson|cook|cooking|meal|meals|recette)\b/],
    ['sentier', 'Sentiers et terrain', /\b(?:randonnee|hiking|trail|sentier|camping|foret|forest|map|carte|orient|direction|eau|water|securite|safety|first aid|premiers soins)\b/],
    ['equipement', 'Équipement et préparation', null]
  ],
  '03_CYBERSECURITY': [
    ['coffre', 'Mots de passe et accès', /\b(?:password|passwords|passphrase|mot[s]? de passe|mfa|2fa|account|compte|identite|identity|passkey|authentification)\b/],
    ['reseau', 'Réseaux et protection', /\b(?:network|reseau|wifi|wi fi|router|routeur|dns|vpn|firewall|pare feu|encryption|chiffrement|securite)\b/],
    ['surveillance', 'Détection et vigilance', /\b(?:phishing|hameconnage|arnaque|fraud|scam|social engineering|fake|detect|audit|log|logs|incident|alert)\b/],
    ['protection', 'Atelier de sécurité', null]
  ],
  '04_AI_TECHNOLOGY': [
    ['calcul', 'Modèles et calcul local', /\b(?:model|models|modele|modeles|ollama|llm|rag|vectors|local|open source|compute|embeddings)\b/],
    ['idees', 'Prompts et création', /\b(?:prompt|prompts|image|images|creation|creative|writing|ecriture|generation|instruction)\b/],
    ['automatisation', 'Automatisation et agents', /\b(?:automation|automatisation|agent|agents|workflow|mcp|integration|script|outil|tool)\b/],
    ['experiences', 'Expériences et outils', null]
  ],
  '05_DIY_HOME': [
    ['eau', 'Plomberie et entretien', /\b(?:plomberie|plumbing|tuyau|pipe|valve|robinet|faucet|sink|drain|fuite|leak|cartridge|cartouche|seal|gasket)\b/],
    ['bois', 'Bois et assemblage', /\b(?:bois|wood|woodworking|scie|saw|planche|cutting|sanding|sable|drill|percer|screw|cheville|fixation|shelf|etagere)\b/],
    ['finition', 'Finitions et réparations', /\b(?:paint|peinture|finish|finitions|caulk|calfeutrage|patch|drywall|platre|mur|wall|repair|reparation)\b/],
    ['outils', 'Outils et matériel', null]
  ],
  studio: [
    ['son', 'Son et enregistrement', /\b(?:mic|micro|microphone|son|sound|audio|voix|voice|enregistrer|recording)\b/],
    ['image', 'Image et lumière', /\b(?:camera|objectif|photo|lens|lumiere|light|video|cinema)\b/],
    ['rythme', 'Rythme et montage', /\b(?:rythme|rhythm|guitare|guitar|piano|instrument|mix|montage|editing|effets)\b/],
    ['studio', 'Projets de création', null]
  ],
  serre: [
    ['pousses', 'Graines et plants', /\b(?:semis|graine|seed|plant|tomate|bulbe|bouture|racine)\b/],
    ['arrosage', 'Eau et entretien', /\b(?:eau|water|arrosage|humidite|drainage|entretien)\b/],
    ['sol', 'Sol et récolte', /\b(?:terre|soil|potager|recolte|compost|legume|fertilisant)\b/],
    ['jardin', 'Projets de jardin', null]
  ],
  arena: [
    ['entrainement', 'Entraînement', /\b(?:drill|entrainement|workout|gym|exercice|training)\b/],
    ['technique', 'Technique sportive', /\b(?:saut|shoot|tir|stance|dribble|posture|technique|mouvement)\b/],
    ['match', 'Jeu et stratégie', /\b(?:match|game|equipe|team|strategie|defense|tactic)\b/],
    ['recup', 'Équipement et récupération', null]
  ],
  galerie: [
    ['trait', 'Traits et esquisses', /\b(?:dessin|drawing|crayon|sketch|perspective|trace)\b/],
    ['couleur', 'Couleurs et matières', /\b(?:peinture|paint|color|couleur|aquarelle|texture|argile)\b/],
    ['composition', 'Composition et projets', /\b(?:composition|cadrage|design|layout|portfolio)\b/],
    ['galerie', 'Galerie personnelle', null]
  ],
  observatoire: [
    ['cartes', 'Cartes et itinéraires', /\b(?:carte|map|route|itineraire|trajet|ville|city)\b/],
    ['phenomenes', 'Paysages et phénomènes', /\b(?:meteo|weather|paysage|climat|sky|geograph|architecture)\b/],
    ['observations', 'Repères et observations', /\b(?:observation|note|lieu|site|monument|checkpoint)\b/],
    ['terrain', 'Découvertes', null]
  ],
  generique: [
    ['apprendre', 'Guides et apprentissage', /\b(?:guide|cours|course|apprendre|learning|tutorial|tutoriel|lesson|documentation|manuel|introduction)\b/],
    ['pratiquer', 'Exercices et essais', /\b(?:test|practice|essai|essais|experiment|exercice|procedure|methode|atelier|projet|project)\b/],
    ['reference', 'Références', /\b(?:reference|references|glossaire|glossary|archive|fiche|annexe|resource|ressource)\b/],
    ['collection', 'Autres fiches', null]
  ]
};

const positions = [
  { x: -2.58, z: .69, ancre: [-1.85, 2.04, .69] },
  { x: 2.58, z: .69, ancre: [1.85, 2.04, .69] },
  { x: -2.58, z: -2.48, ancre: [-1.85, 2.04, -2.48] },
  { x: 2.58, z: -2.48, ancre: [1.85, 2.04, -2.48] }
];
const cle = (categorie) => typeof categorie === 'object' ? categorie?.nom : categorie;
const normaliser = (entree) => String(entree ?? '').toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu,'').replace(/œ/g,'oe').replace(/[^a-z0-9]+/g,' ');
const mots = (fiche) => {
  const textes = [fiche.titre, fiche.sous_categorie, fiche.sousCategorie, fiche.resume, fiche.description, fiche.mots_cles, fiche.mots, fiche.tags, fiche.keywords, fiche.synonymes];
  return textes.map((v) => Array.isArray(v) ? v.join(' ') : typeof v === 'string' ? v : '').map(normaliser);
};
export function profilDiorama(categorie, plan, libelle) {
  const id=cle(categorie);
  if (Object.hasOwn(palettes,id) && id !== 'generique') return palettes[id];
  if (!plan) return palettes.generique;
  const nom=String(libelle || (id || '').replace(/^\d+_/, '').replace(/_/g, ' ')).trim().slice(0,80);
  return { ...palettes.generique, nom, lieu:nom || palettes.generique.lieu,
    sol:plan.sol,murs:plan.murs,toit:plan.couverture,accent:plan.accent,bois:plan.bois,horizon:plan.horizon };
}
export function postesDiorama(categorie, fiches, plan) {
  const id=cle(categorie);
  const familles = {refuge:'02_CAMPING_OUTDOORS',laboratoire:/cyber/.test(normaliser(id)) ? '03_CYBERSECURITY' : '04_AI_TECHNOLOGY',atelier:'05_DIY_HOME'};
  const sousTheme = familles[plan?.type] || plan?.type;
  const defs = plan?.type === 'peche' ? stations.peche : plan?.type === 'refuge' ? stations['02_CAMPING_OUTDOORS'] : Object.hasOwn(stations,id) ? stations[id] :
    Object.hasOwn(stations,sousTheme) ? stations[sousTheme] : stations.generique;
  const ordonnes = defs.map(([id, titre], i) => {
    const slot=plan?.ordre?.[i] ?? i;
    return { id, titre, slot, position:positions[slot].ancre.slice(), fiches:[] };
  });
  for (const fiche of Array.isArray(fiches) ? fiches : []) {
    let i = -1;
    // Le titre et la sous-catégorie priment sur les mots secondaires parfois communs à plusieurs postes.
    for (const texte of mots(fiche)) {
      i = defs.findIndex(([, , expression]) => expression?.test(texte));
      if (i >= 0) break;
    }
    ordonnes[i < 0 ? defs.length - 1 : i].fiches.push(fiche);
  }
  return ordonnes;
}
export function decorerDiorama(T, scene, categorie, postes, plan, profil = profilDiorama(categorie, plan)) {
  const bois = new T.MeshStandardMaterial({ color: profil.bois, roughness: .76 });
  const anthracite = new T.MeshStandardMaterial({ color: 0x23323a, roughness: .77 });
  const metal = new T.MeshStandardMaterial({ color: 0x778789, roughness: .44, metalness: .43 });
  const cuivre = new T.MeshStandardMaterial({ color: 0xa2704e, roughness: .49, metalness: .3 });
  const toile = new T.MeshStandardMaterial({ color: 0x658c79, roughness: .94, side: T.DoubleSide });
  const cuir = new T.MeshStandardMaterial({ color: 0x885a48, roughness: .88 });
  const papier = new T.MeshStandardMaterial({ color: 0xd8c3a0, roughness: .9 });
  const eau = new T.MeshStandardMaterial({ color: 0x5a9bbb, roughness: .45 });
  const express = new T.MeshStandardMaterial({ color: 0xb26854, roughness: .79 });
  const mousse = new T.MeshStandardMaterial({ color: 0x58765c, roughness: .87 });
  const clair = new T.MeshStandardMaterial({ color: 0xe4e1d1, roughness: .75 });
  const flux = new T.MeshBasicMaterial({ color: profil.accent });
  const attenue = new T.MeshBasicMaterial({ color: new T.Color(profil.accent).multiplyScalar(.35) });
  const Ge = {
    caisse: new T.BoxGeometry(1,1,1), boule: new T.IcosahedronGeometry(1,1),
    tube: new T.CylinderGeometry(1, 1, 1, 14), anneau: new T.TorusGeometry(1,.12,6,15)
  };
  const placer = (parent, geo, mat, x, y, z, sx=1, sy=1, sz=1) => {
    const m = new T.Mesh(geo, mat); m.position.set(x,y,z); m.scale.set(sx,sy,sz); parent.add(m); return m;
  };
  const box = (p,m,x,y,z,w,h,d) => placer(p,Ge.caisse,m,x,y,z,w,h,d);
  const ell = (p,m,x,y,z,rx,ry,rz) => placer(p,Ge.boule,m,x,y,z,rx,ry,rz);
  const cyl = (p,m,x,y,z,r,h,r2=r) => placer(p,Ge.tube,m,x,y,z,r,h,r2);
  const ring = (p,m,x,y,z,r) => placer(p,Ge.anneau,m,x,y,z,r,r,r);
  const barre = (p,m,a,b,r) => {
    const u = new T.Vector3(...a), v = new T.Vector3(...b).sub(u), c = u.clone().addScaledVector(v,.5);
    const mesh = cyl(p,m,c.x,c.y,c.z,r,v.length()); mesh.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize()); return mesh;
  };
  const polygone = (p,m,coords) => {
    const g = new T.BufferGeometry(); g.setAttribute('position',new T.Float32BufferAttribute(coords.flat(),3)); g.computeVertexNormals();
    return placer(p,g,m,0,0,0);
  };
  const monitor = (p,x,z,s=1) => {
    box(p,metal,x,1.32,z,.18*s,.045,.20*s);
    box(p,anthracite,x,1.45,z,.058,.26,.063);
    box(p,anthracite,x,1.63,z,.62*s,.37*s,.077);
    box(p,attenue,x,1.63,z+.041,.54*s,.286*s,.011);
    for (let i=0;i<5;i++) {
      const largeur = [.13,.24,.17,.26,.10][i]*s;
      box(p,i===2?flux:clair,x-.22*s+largeur/2,1.72-.043*i*s,z+.050,largeur,.010*s,.006);
    }
    box(p,metal,x,1.314,z+.22,.43*s,.023,.18*s);
  };
  const coffre = (p) => {
    box(p,anthracite,0,1.62,0,.83,.70,.51);
    box(p,metal,0,1.62,.266,.69,.56,.055);
    box(p,anthracite,0,1.62,.299,.58,.46,.026);
    ring(p,cuivre,0,1.61,.331,.128);
    cyl(p,flux,0,1.61,.351,.045,.036).rotation.x=Math.PI/2;
    for(let i=0;i<3;i++){const a=i*Math.PI*2/3;barre(p,metal,[0,1.61,.36],[Math.cos(a)*.14,1.61+Math.sin(a)*.14,.36],.014);}
    for(const y of [1.47,1.76]) box(p,cuivre,.340,y,.303,.06,.105,.080);
  };
  const serveurs = (p) => {
    for (const x of [-.34,.15]) {
      box(p,anthracite,x,1.78,-.035,.41,1.02,.55);
      box(p,metal,x,1.79,.250,.36,.96,.039);
      for(let i=0;i<8;i++){
        box(p,anthracite,x,1.42+i*.105,.273,.315,.078,.012);
        box(p,i===4?attenue:flux,x+.106,1.43+i*.105,.285,.033,.016,.009);
        for(let j=0;j<3;j++) box(p,metal,x-.104+j*.037,1.43+i*.105,.286,.026,.008,.010);
      }
    }
  };
  const routeur = (p) => {
    box(p,anthracite,0,1.43,.03,.72,.21,.39);
    box(p,metal,0,1.51,.03,.69,.035,.37);
    for(let i=0;i<7;i++)box(p,flux,(i-3)*.082,1.44,.232,.027,.016,.008);
    for(const x of [-.28,.28])barre(p,metal,[x,1.50,-.13],[x*1.36,1.90,-.18],.026);
    for(const x of [-.3,.3]) cyl(p,cuivre,x,1.31,.10,.064,.035);
  };
  const bouclier = (p) => {
    const contour = [[-.28,1.94],[.28,1.94],[.24,1.68],[0,1.47],[-.24,1.68]];
    const ts = [];
    for(let i=0;i<contour.length;i++)ts.push([0,1.75,.11],[...contour[i],.10],[...contour[(i+1)%contour.length],.10]);
    polygone(p,toile,ts);
    contour.forEach(([x,y],i)=>{const [v,w]=contour[(i+1)%contour.length];barre(p,metal,[x,y,.108],[v,w,.108],.014);});
    barre(p,flux,[-.11,1.75,.13],[-.03,1.66,.13],.015);
    barre(p,flux,[-.03,1.66,.13],[.13,1.84,.13],.015);
    cyl(p,metal,0,1.375,.065,.17,.124);
  };
  const tente = (p) => {
    const A=[-.58,1.32,-.34], B=[.58,1.32,-.34], C=[0,1.99,-.33];
    const D=[-.54,1.32,.36], E=[.54,1.32,.36], F=[0,1.99,.36];
    polygone(p,toile,[A,D,F,A,F,C,B,C,F,B,F,E,A,B,C]);
    polygone(p,cuivre,[D,F,[-.13,1.32,.434],E,[.13,1.32,.434],F]);
    for(const [a,b] of [[D,F],[E,F],[C,F],[A,C],[B,C],[D,E]])barre(p,clair,a,b,.012);
    for(const x of [-.60,.60]){barre(p,metal,[x,1.318,.46],[x,1.375,.46],.014);barre(p,papier,[x,1.35,.46],[x*.77,1.55,.37],.007);}
    for(let i=0;i<8;i++)ell(p,mousse,((i%4)-1.5)*.27,1.304,-.38+Math.floor(i/4)*.72,.09,.045,.063);
  };
  const rechaud = (p) => {
    const buche = (x, z, tour) => cyl(p,bois,x,1.356,z,.073,.34).rotation.set(Math.PI/2,tour,0);
    for(let i=0;i<10;i++) {
      const a=i*Math.PI/5;const k=.074+(i%3)*.014;
      ell(p,metal,Math.sin(a)*.255,1.371,.04+Math.cos(a)*.255,k,.073,k*.9);
    }
    buche(.03,.045,0);buche(-.02,.04,1.45);
    ell(p,cuivre,0,1.47,.04,.142,.194,.122);
    ell(p,flux,.02,1.53,.03,.10,.21,.09);
    const flamm = new T.Mesh(new T.ConeGeometry(.084,.28,10),flux);
    flamm.position.set(.021,1.68,.03);flamm.rotation.z=-.23;p.add(flamm);
    cyl(p,anthracite,.46,1.375,-.09,.13,.105);cyl(p,metal,.46,1.48,-.09,.215,.19);cyl(p,anthracite,.46,1.59,-.09,.225,.032);
    ring(p,cuivre,.46,1.63,-.09,.047);
    for(const x of [-.046,.046]) box(p,anthracite,.46+x,1.63,-.09,.016,.07,.018);
  };
  const terrain = (p) => {
    const carte=box(p,papier,-.15,1.328,.15,.80,.025,.57); carte.rotation.y=.13;
    for(let i=0;i<5;i++){
      let pa=[-.47,1.349,.07+.05*i];
      for(let j=0;j<6;j++){const b=[-.38+.10*j,1.349,.07+.05*i+.035*Math.sin(j+i*.29)];barre(p,i===1?mousse:cuivre,pa,b,.005);pa=b;}
    }
    cyl(p,cuivre,.45,1.36,.20,.128,.108); cyl(p,anthracite,.45,1.426,.20,.124,.029);
    box(p,flux,.45,1.449,.21,.028,.009,.14).rotation.y=.4;
    for(const x of [.40,.57]) barreeRandonnee(p,x);
  };
  const barreeRandonnee = (p,x) => {
    barre(p,metal,[x,1.318,-.28],[x-.15,1.83,-.39],.020);
    barre(p,cuir,[x-.12,1.73,-.36],[x-.16,1.91,-.39],.033);
  };
  const sac = (p) => {
    ell(p,toile,-.16,1.64,0,.28,.35,.17);
    ell(p,cuir,-.16,1.55,.155,.21,.15,.075);
    box(p,cuir,-.16,1.69,.176,.33,.081,.04);
    for (const x of [-.30,-.02]) {
      barre(p,anthracite,[x,1.49,.165],[x,1.81,.158],.022);
      box(p,cuivre,x,1.60,.188,.052,.065,.028);
    }
    const rouleau=cyl(p,papier,.37,1.45,-.03,.13,.67);rouleau.rotation.z=Math.PI/2;
    for(const x of [.18,.52])cyl(p,mousse,x,1.45,-.03,.14,.06).rotation.z=Math.PI/2;
  };
  const ia = (p) => {
    const nodes=[[-.28,1.5,0],[.21,1.56,.04],[-.24,1.91,0],[.26,1.91,-.04],[.01,2.04,.02],[0,1.76,.18],[.21,1.77,-.20]];
    const edges=[[0,2],[0,5],[1,3],[1,5],[2,4],[2,5],[3,4],[3,6],[4,5],[4,6],[5,6],[1,6]];
    cyl(p,anthracite,0,1.39,.03,.26,.15);cyl(p,metal,0,1.47,.03,.21,.030);
    nodes.forEach(([x,y,z],i)=>ell(p,i===5?flux:attenue,x,y,z,i===5?.059:.037,i===5?.059:.037,i===5?.059:.037));
    edges.forEach(([a,b],i)=>barre(p,i%3===0?metal:cuivre,nodes[a],nodes[b],.011));
  };
  const annotation = (p) => {
    monitor(p,-.14,-.055,1.15);
    const b = box(p,papier,.39,1.335,.16,.28,.022,.26); b.rotation.y=-.25;
    for(let i=0;i<4;i++)box(p,cuivre,.39,1.349,.100+i*.035,.15-(i%2)*.050,.004,.006).rotation.y=-.25;
    barre(p,metal,[.29,1.354,.30],[.51,1.354,.278],.013);
  };
  const automate = (p) => {
    const a=[0,1.43,-.09], b=[-.23,1.82,-.10], c=[.16,1.99,.01], d=[.31,1.74,.17];
    cyl(p,anthracite,0,1.398,-.07,.222,.17);
    for(const [u,v] of [[a,b],[b,c],[c,d]])barre(p,metal,u,v,.052);
    for(const [x,y,z] of [a,b,c]){ell(p,cuivre,x,y,z,.098,.098,.083);ell(p,flux,x,y,z+.083,.027,.027,.027);}
    for(const x of [-.033,.033])barre(p,anthracite,[d[0]+x,d[1],d[2]],[d[0]+x*1.5,1.65,.20],.017);
    for(let i=0;i<3;i++)box(p,i===0?flux:anthracite,.37,1.34,.16-i*.104,.16,.07,.075);
  };
  const robinet = (p) => {
    const tirants=[[-.24,1.33,-.1],[-.24,1.73,-.1],[-.24,1.86,.02],[-.24,1.86,.21],[-.24,1.75,.28]];
    cyl(p,cuivre,-.24,1.35,-.10,.127,.062);
    for(let j=1;j<tirants.length;j++){barre(p,metal,tirants[j-1],tirants[j],.044);ell(p,metal,...tirants[j],.044,.044,.044);}
    cyl(p,flux,-.24,1.70,.28,.022,.078);
    box(p,anthracite,-.25,1.329,.19,.65,.046,.45);box(p,eau,-.25,1.357,.21,.54,.012,.33);
    for(let i=0;i<3;i++){const x=.15+.17*i;ring(p,cuivre,x,1.41,.045,.071);cyl(p,metal,x,1.36,.14,.059,.088);}
  };
  const scie = (p) => {
    for(let i=0;i<3;i++) { const v=box(p,bois,-.11,1.33+.042*i,-.13+i*.055,.89-.085*i,.040,.33);v.rotation.y=-.17+i*.10; }
    const A=[-.48,1.53,.22], B=[.30,1.56,.20], C=[.36,1.48,.22], D=[-.45,1.43,.22];
    polygone(p,metal,[A,C,B,A,D,C]);
    for(let i=0;i<9;i++){ const x=-.40+.083*i;polygone(p,metal,[[x,1.445,.223],[x+.041,1.425,.224],[x+.07,1.455,.223]]);}
    const anse=ring(p,cuir,.45,1.52,.21,.118);anse.scale.y*=.65;
    box(p,anthracite,.325,1.521,.21,.17,.065,.054);
  };
  const peinture = (p) => {
    cyl(p,metal,-.16,1.56,-.04,.21,.426);
    cyl(p,express,-.16,1.52,-.04,.213,.20);
    cyl(p,clair,-.16,1.782,-.04,.215,.034);
    ring(p,cuivre,-.16,1.67,.03,.232).rotation.y=.12;
    const rouleau=cyl(p,papier,.37,1.47,.03,.096,.32);rouleau.rotation.z=Math.PI/2;
    barre(p,metal,[.55,1.47,.03],[.56,1.48,.25],.018);
    barre(p,metal,[.56,1.48,.25],[.38,1.38,.36],.018);
    barre(p,express,[.38,1.38,.36],[.28,1.33,.41],.039);
  };
  const outils = (p) => {
    box(p,anthracite,.07,1.46,.01,.87,.269,.46);
    box(p,express,.07,1.57,.016,.90,.073,.47);
    for(const x of [-.21,.35])box(p,metal,x,1.51,.252,.064,.09,.023);
    for(const [a,b] of [[[-.15,1.61,0],[-.15,1.70,0]],[[.25,1.61,0],[.25,1.70,0]],[[-.15,1.70,0],[.25,1.70,0]]])barre(p,metal,a,b,.022);
    const w=box(p,metal,-.23,1.327,.35,.46,.045,.07);w.rotation.y=-.21;
    ring(p,metal,-.45,1.34,.39,.064).rotation.x=Math.PI/2;
  };
  const livres = (p) => {
    box(p,bois,0,1.33,-.04,.97,.058,.31);
    const mat=[toile,express,eau,cuir,anthracite];
    for(let i=0;i<7;i++){
      const x=-.37+i*.115,h=.36+(i%3)*.08;
      box(p,mat[i%mat.length],x,1.368+h/2,-.054,.093,h,.289);
      box(p,papier,x,1.369+h/2,.091,.074,h-.034,.013);
      box(p,cuivre,x,1.462,-.194,.050,.018,.012);
    }
    ring(p,cuivre,.51,1.51,.13,.117).rotation.y=-.03;
    barre(p,bois,[.44,1.44,.15],[.34,1.344,.23],.028);
  };
  const experiments = (p) => {
    for(let i=0;i<5;i++){
      const x=(i-2)*.14,h=.18+.075*(i%3);
      cyl(p,metal,x,1.315,.035,.057,.016);
      cyl(p,i%2===0?eau:attenue,x,1.32+h/2,.035,.043,h);
      cyl(p,clair,x,1.33+h,.035,.049,.024);
    }
    const card=box(p,papier,0,1.331,.31,.49,.020,.15);
    card.rotation.y=.08;
    for (let i=0;i<3;i++) box(p,cuivre,-.08+i*.075,1.346,.31,.049,.004,.027);
  };
  const micros = (p) => {
    cyl(p,anthracite,0,1.35,.23,.26,.04);
    cyl(p,metal,0,1.57,.024,.028,.43);
    const capsule=ell(p,cuivre,0,1.83,0,.102,.17,.09);capsule.rotation.z=-.28;
    for(let i=0;i<5;i++)box(p,anthracite,.018,1.77+i*.035,.086,.12,.011,.023);
    box(p,flux,0,1.38,.17,.19,.018,.034);
  };
  const camera = (p) => {
    box(p,anthracite,0,1.51,.04,.48,.32,.33);
    const objectif=cyl(p,metal,0,1.54,.13,.15,.23);objectif.rotation.x=Math.PI/2;objectif.position.z=.26;
    const verre=cyl(p,flux,0,1.54,.086,.086,.021);verre.rotation.x=Math.PI/2;verre.position.z=.385;
    box(p,cuivre,.11,1.70,.04,.13,.11,.16);
  };
  const rythme = (p) => {
    box(p,anthracite,0,1.38,.055,1.03,.105,.55);
    for(let i=0;i<8;i++) box(p,i%3===0?flux:clair,-.44+i*.126,1.447,.14,.095,.026,.19);
    for(let i=0;i<5;i++)box(p,cuivre,-.37+i*.16,1.451,-.13,.083,.039,.041);
  };
  const semis = (p) => {
    for(let i=0;i<5;i++){
      const x=(i-2)*.196, h=.21+.10*Math.sin((i+1)*1.6);
      cyl(p,i%2?cuir:papier,x,1.398,.078,.058,.16);
      cyl(p,mousse,x,1.47+h*.46,.012,.014,h);
      for(const sens of [-1,1]){
        const feuille=ell(p,toile,x+sens*.046,1.48+h*.72,0,.059,.030,.027);
        feuille.rotation.z=sens*.67;
      }
    }
  };
  const trophee = (p) => {
    cyl(p,bois,0,1.36,.13,.18,.09);cyl(p,cuivre,0,1.57,.051,.067,.33);
    cyl(p,cuivre,0,1.79,.19,.09,.19);cyl(p,flux,0,1.88,.147,.154,.026);
    for(const x of [-.17,.17])ring(p,metal,x,1.8,.085,.067);
    ell(p,express,.36,1.43,.12,.14,.14,.14);
  };
  const cadre = (p) => {
    box(p,cuivre,0,1.68,0,.52,.59,.048);
    box(p,papier,0,1.68,.027,.451,.52,.015);
    for(let i=0;i<5;i++){
      const b=box(p,[flux,eau,mousse,express,anthracite][i],-.14+i*.073,1.57+i*.056,.038,.08,.19,.011);
      b.rotation.z=.36+i*.35;
    }
  };
  const astro = (p) => {
    const tube=cyl(p,metal,0,1.69,.103,.144,.63);tube.rotation.z=.78;
    const bout=cyl(p,flux,-.218,1.91,.11,.11,.035);bout.rotation.z=.78;
    for(const d of [-1,1])barre(p,cuivre,[0,1.61,0],[d*.20,1.30,.18],.026);
    box(p,papier,.35,1.331,.21,.38,.034,.206);
  };
  const modeles = {
    abri:tente,feu:rechaud,sentier:terrain,equipement:sac,
    coffre,reseau:routeur,surveillance:serveurs,protection:bouclier,
    calcul:serveurs,idees:ia,automatisation:automate,experiences:annotation,
    eau:robinet,bois:scie,finition:peinture,outils,
    apprendre:livres,pratiquer:experiments,reference:annotation,collection:livres,
    son:micros,image:camera,rythme,studio:cadre,
    pousses:semis,arrosage:robinet,sol:terrain,jardin:semis,
    entrainement:trophee,technique:terrain,match:trophee,recup:sac,
    trait:cadre,couleur:peinture,composition:annotation,galerie:cadre,
    cartes:terrain,phenomenes:astro,observations:annotation,terrain:astro
  };
  (postes ?? postesDiorama(categorie,[],plan)).forEach((station,i)=>{
    const g=new T.Group();g.name='atlas-poste-'+station.id;
    const emplacement=positions[station.slot ?? i] ?? positions.at(-1);g.position.set(emplacement.x,0,emplacement.z);
    g.rotation.y = emplacement.x < 0 ? Math.PI/2 : -Math.PI/2;
    scene.add(g);
    // Plinthes fines et lumière intégrée : l’objet reste premier, le mobilier relie les univers.
    box(g,anthracite,0,.464,0,1.31,.135,.77);
    box(g,bois,0,.883,-.017,1.19,.75,.61);
    box(g,bois,0,1.253,0,1.33,.092,.78);
    box(g,cuivre,0,1.199,.385,1.265,.026,.021);
    box(g,station.fiches.length?flux:attenue,0,1.171,.397,.63,.011,.011);
    for(const x of [-.31,.31]) {
      box(g,cuivre,x,.905,.292,.14,.033,.026);
      box(g,anthracite,x,.588,.288,.545,.030,.018);
    }
    for(let j=0;j<(plan?.rainure ?? 0);j++) box(g,cuivre,0,.73+j*.065,.299,.88,.014,.021);
    (modeles[station.id] ?? livres)(g);
  });
}