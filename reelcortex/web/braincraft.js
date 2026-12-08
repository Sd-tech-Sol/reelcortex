/* BrainCraft (TASK-039) : le cerveau converti en monde à blocs, généré tout seul à partir des catégories.
 * Une île de blocs; au centre, la place du cerveau; autour, un bâtiment par catégorie, dans le style de son sujet
 * (cabane en rondins et feu de camp pour le camping, cabane sur pilotis pour la pêche, maison de briques à
 * cheminée pour la cuisine, tour de pierre et néons pour la cybersécurité, labo de verre pour l'IA…). Plus une
 * catégorie a de fiches, plus son bâtiment est grand; chaque fenêtre allumée est une fiche.
 * Le personnage se promène (clic ou touche au sol, flèches ou ZQSD/WASD); clic sur un bâtiment : il y va et la
 * porte s'ouvre sur les fiches. Jour et nuit, eau qui bouge, feu, fumée. Textures pixel 16×16 dessinées en code :
 * aucun élément d'un jeu existant (ni texture, ni personnage, ni nom). three.js déjà chargé.
 */
(() => {
  'use strict';
  const L = window.CerveauLibs;
  if (!L || !L.THREE) return;
  const T = L.THREE;
  const S = () => window.S2B || {};
  const elt = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };

  // ------------------------------------------------------------------ hasard reproductible et bruit
  function graine(n) { let a = n >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function hachage(s) { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
  function bruit2(seed) {  // bruit de valeur lissé
    const v = (x, y) => { const h = Math.imul(x * 374761393 + y * 668265263 + seed, 1274126177) >>> 0; return (h ^ (h >>> 13)) / 4294967296; };
    const lisse = (t) => t * t * (3 - 2 * t);
    return (x, y) => { const xi = Math.floor(x), yi = Math.floor(y), xf = lisse(x - xi), yf = lisse(y - yi);
      const a = v(xi, yi), b = v(xi + 1, yi), c = v(xi, yi + 1), d = v(xi + 1, yi + 1);
      return a + (b - a) * xf + (c - a) * yf + (a - b - c + d) * xf * yf; };
  }

  // ------------------------------------------------------------------ textures pixel 16×16 (dessinées ici)
  const TEX = {};
  function pixels(nom, dessin) {
    if (TEX[nom]) return TEX[nom];
    const c = document.createElement('canvas'); c.width = c.height = 16;
    const g = c.getContext('2d'), r = graine(hachage(nom));
    dessin(g, r);
    const t = new T.CanvasTexture(c); t.magFilter = T.NearestFilter; t.minFilter = T.NearestFilter; t.generateMipmaps = false;
    if (T.SRGBColorSpace) t.colorSpace = T.SRGBColorSpace;
    TEX[nom] = t; return t;
  }
  const tache = (g, r, couleurs, n = 256) => { for (let i = 0; i < n; i++) { g.fillStyle = couleurs[Math.floor(r() * couleurs.length)]; g.fillRect(i % 16, Math.floor(i / 16), 1, 1); } };
  const DESSINS = {
    herbe_haut: (g, r) => tache(g, r, ['#5fa83a', '#6bb944', '#58a034', '#74c24c', '#4f9530']),
    terre: (g, r) => tache(g, r, ['#8a5a3b', '#7c5034', '#946542', '#6f4730', '#9b6b48']),
    herbe_cote: (g, r) => { DESSINS.terre(g, r); for (let x = 0; x < 16; x++) { const h = 3 + Math.floor(r() * 3); for (let y = 0; y < h; y++) { g.fillStyle = ['#5fa83a', '#6bb944', '#58a034'][Math.floor(r() * 3)]; g.fillRect(x, y, 1, 1); } } },
    pierre: (g, r) => tache(g, r, ['#8d8d8d', '#7e7e7e', '#999999', '#747474', '#868686']),
    pierre_taillee: (g, r) => { tache(g, r, ['#8d8d8d', '#959595', '#858585']); g.fillStyle = '#5e5e5e'; g.fillRect(0, 7, 16, 1); g.fillRect(0, 15, 16, 1); g.fillRect(7, 0, 1, 7); g.fillRect(15, 8, 1, 7); },
    sable: (g, r) => tache(g, r, ['#dccf96', '#e6d9a2', '#d3c48a', '#eadfae']),
    gravier: (g, r) => tache(g, r, ['#8a837c', '#a39c94', '#6f6a65', '#b2aaa1', '#7d766f']),
    eau: (g, r) => { tache(g, r, ['#2f6fd0', '#3477dc', '#2a66c2', '#3d82e6']); g.fillStyle = 'rgba(255,255,255,.35)'; for (let i = 0; i < 6; i++) g.fillRect(Math.floor(r() * 13), Math.floor(r() * 16), 3, 1); },
    rondin_cote: (g, r) => { for (let x = 0; x < 16; x++) for (let y = 0; y < 16; y++) { g.fillStyle = (x % 4 === 0) ? '#4b3320' : ['#6b4a2e', '#5e4128', '#734f31'][Math.floor(r() * 3)]; g.fillRect(x, y, 1, 1); } },
    rondin_haut: (g, r) => { tache(g, r, ['#a88456', '#b38f5f']); g.strokeStyle = '#7d5f3c'; for (let k = 2; k < 8; k += 2) { g.strokeRect(8 - k, 8 - k, k * 2, k * 2); } g.strokeStyle = '#4b3320'; g.strokeRect(0.5, 0.5, 15, 15); },
    planches: (g, r) => { tache(g, r, ['#b4875a', '#a97f53', '#bd9063']); g.fillStyle = '#7d5a39'; [3, 7, 11, 15].forEach((y) => g.fillRect(0, y, 16, 1)); g.fillRect(5, 0, 1, 3); g.fillRect(11, 4, 1, 3); g.fillRect(3, 8, 1, 3); g.fillRect(13, 12, 1, 3); },
    planches_sombres: (g, r) => { tache(g, r, ['#5a3f28', '#513823', '#63462d']); g.fillStyle = '#3a2817'; [3, 7, 11, 15].forEach((y) => g.fillRect(0, y, 16, 1)); },
    feuilles: (g, r) => { for (let i = 0; i < 256; i++) { const v = r(); g.fillStyle = v < 0.12 ? 'rgba(0,0,0,0)' : ['#2f7d2a', '#3a8f31', '#277025', '#45a03a'][Math.floor(r() * 4)]; g.fillRect(i % 16, Math.floor(i / 16), 1, 1); } },
    feuilles_rouges: (g, r) => { for (let i = 0; i < 256; i++) { g.fillStyle = r() < 0.1 ? 'rgba(0,0,0,0)' : ['#c4552b', '#d8702f', '#b44522', '#e08b3a'][Math.floor(r() * 4)]; g.fillRect(i % 16, Math.floor(i / 16), 1, 1); } },
    brique: (g, r) => { g.fillStyle = '#c7c1b5'; g.fillRect(0, 0, 16, 16); for (let y = 0; y < 16; y += 4) for (let x = (y / 4) % 2 ? -4 : 0; x < 16; x += 8) { g.fillStyle = ['#a4483a', '#9a4033', '#b05242'][Math.floor(r() * 3)]; g.fillRect(x + 1, y + 1, 7, 3); } },
    verre: (g) => { g.fillStyle = 'rgba(190,230,255,0.25)'; g.fillRect(0, 0, 16, 16); g.strokeStyle = 'rgba(235,250,255,0.9)'; g.strokeRect(0.5, 0.5, 15, 15); g.fillStyle = 'rgba(255,255,255,.6)'; g.fillRect(3, 3, 1, 4); g.fillRect(4, 3, 2, 1); },
    neon: (g, r) => { tache(g, r, ['#1b1f2a', '#151922']); g.fillStyle = '#36e27a'; g.fillRect(1, 7, 14, 2); g.fillRect(7, 1, 2, 14); },
    fenetre: (g) => { g.fillStyle = '#ffd77a'; g.fillRect(0, 0, 16, 16); g.fillStyle = '#ffeab0'; g.fillRect(2, 2, 5, 5); g.fillRect(9, 2, 5, 5); g.fillRect(2, 9, 5, 5); g.fillRect(9, 9, 5, 5); g.fillStyle = '#6b4a2e'; g.fillRect(0, 7, 16, 2); g.fillRect(7, 0, 2, 16); g.strokeStyle = '#6b4a2e'; g.strokeRect(0.5, 0.5, 15, 15); },
    lanterne: (g) => { g.fillStyle = '#2a2a2a'; g.fillRect(0, 0, 16, 16); g.fillStyle = '#ffcf5a'; g.fillRect(3, 3, 10, 10); g.fillStyle = '#fff1b8'; g.fillRect(6, 6, 4, 4); },
    tuile: (g, r) => { tache(g, r, ['#8e3b2e', '#9a4537', '#7f3327']); g.fillStyle = '#5e241b'; [3, 7, 11, 15].forEach((y) => g.fillRect(0, y, 16, 1)); },
    neige: (g, r) => tache(g, r, ['#f4f7fb', '#e9eef5', '#ffffff']),
    laine: (g, r) => tache(g, r, ['#efe9df', '#e4ddd1', '#f7f2ea']),
    coeur: (g, r) => { tache(g, r, ['#9b7bff', '#a98bff', '#8c6ef0']); g.fillStyle = '#e9e2ff'; g.fillRect(5, 5, 6, 6); },
    // destinations (TASK-045)
    lune: (g, r) => { tache(g, r, ['#9a9a9e', '#a7a7ab', '#8c8c90', '#b3b3b6', '#7f7f84']); g.fillStyle = '#6e6e73'; for (let i = 0; i < 3; i++) g.fillRect(Math.floor(r() * 13), Math.floor(r() * 13), 3, 2); },
    mars: (g, r) => tache(g, r, ['#b8542e', '#c4613a', '#a94a27', '#cf6c42', '#9c4223']),
    roche_mars: (g, r) => tache(g, r, ['#6e2f1d', '#7d3a24', '#5e2617', '#874129']),
    metal: (g, r) => { tache(g, r, ['#c9ced6', '#bfc5ce', '#d3d8df']); g.fillStyle = '#8f96a1'; g.fillRect(0, 0, 16, 1); g.fillRect(0, 0, 1, 16); g.fillStyle = '#9aa1ab'; [[3, 3], [12, 3], [3, 12], [12, 12]].forEach(([x, y]) => g.fillRect(x, y, 1, 1)); },
    corail: (g, r) => tache(g, r, ['#ff6f91', '#ff8fa8', '#e85a7c', '#ff9ab3']),
    corail_or: (g, r) => tache(g, r, ['#ffb35c', '#ffc27a', '#f09d45', '#ffcf8f']),
    algue: (g, r) => { for (let i = 0; i < 256; i++) { g.fillStyle = r() < 0.2 ? 'rgba(0,0,0,0)' : ['#2e8b57', '#3aa26a', '#257a4b'][Math.floor(r() * 3)]; g.fillRect(i % 16, Math.floor(i / 16), 1, 1); } },
    nuage: (g, r) => tache(g, r, ['#ffffff', '#f3f7ff', '#e9f1ff']),
    balise: (g) => { g.fillStyle = '#5ff0ff'; g.fillRect(0, 0, 16, 16); g.fillStyle = '#d9fdff'; g.fillRect(4, 4, 8, 8); },
    blanc: (g, r) => tache(g, r, ['#f2f2f2', '#e8e8e8', '#fafafa']),
    rouge: (g, r) => tache(g, r, ['#d93a3a', '#c93131', '#e24848']),
    jaune: (g, r) => tache(g, r, ['#f2c230', '#e8b521', '#f7cc45']),
    flamme: (g) => { g.fillStyle = '#ff9a2e'; g.fillRect(0, 0, 16, 16); g.fillStyle = '#ffe27a'; g.fillRect(4, 4, 8, 8); },
    // coffre au trésor (TASK-046)
    coffre: (g, r) => { tache(g, r, ['#8a5a2b', '#7c4f25', '#946231']); g.fillStyle = '#3d2814'; g.fillRect(0, 0, 16, 2); g.fillRect(0, 14, 16, 2); g.fillRect(0, 6, 16, 1); g.fillStyle = '#e8c547'; g.fillRect(6, 5, 4, 4); g.fillStyle = '#7a5a12'; g.fillRect(7, 7, 2, 1); },
    coffre_haut: (g, r) => { tache(g, r, ['#946231', '#8a5a2b']); g.fillStyle = '#3d2814'; g.strokeStyle = '#3d2814'; g.strokeRect(0.5, 0.5, 15, 15); g.fillStyle = '#e8c547'; g.fillRect(0, 7, 16, 2); },
  };
  const tx = (nom) => pixels(nom, DESSINS[nom]);
  // type de bloc → faces [+x, -x, +y (dessus), -y, +z, -z]
  const BLOCS = {
    herbe: ['herbe_cote', 'herbe_cote', 'herbe_haut', 'terre', 'herbe_cote', 'herbe_cote'],
    terre: 'terre', pierre: 'pierre', pierre_taillee: 'pierre_taillee', sable: 'sable', gravier: 'gravier',
    eau: 'eau', planches: 'planches', planches_sombres: 'planches_sombres', brique: 'brique', verre: 'verre',
    rondin: ['rondin_cote', 'rondin_cote', 'rondin_haut', 'rondin_haut', 'rondin_cote', 'rondin_cote'],
    feuilles: 'feuilles', feuilles_rouges: 'feuilles_rouges', neon: 'neon', fenetre: 'fenetre', lanterne: 'lanterne',
    tuile: 'tuile', neige: 'neige', laine: 'laine', coeur: 'coeur',
    lune: 'lune', mars: 'mars', roche_mars: 'roche_mars', metal: 'metal', corail: 'corail', corail_or: 'corail_or', algue: 'algue',
    nuage: 'nuage', balise: 'balise', blanc: 'blanc', rouge: 'rouge', jaune: 'jaune', flamme: 'flamme',
    coffre: ['coffre', 'coffre', 'coffre_haut', 'coffre_haut', 'coffre', 'coffre'],
  };
  const TRANSPARENTS = new Set(['eau', 'verre', 'feuilles', 'feuilles_rouges', 'algue']);
  const LUMINEUX = new Set(['fenetre', 'lanterne', 'neon', 'coeur', 'balise', 'flamme']);
  const matCache = {};
  function materiaux(type) {
    if (matCache[type]) return matCache[type];
    const faces = Array.isArray(BLOCS[type]) ? BLOCS[type] : Array(6).fill(BLOCS[type]);
    const m = faces.map((f) => {
      const o = { map: tx(f) };
      if (type === 'eau') Object.assign(o, { transparent: true, opacity: 0.78, depthWrite: false });
      if (type === 'verre') Object.assign(o, { transparent: true, depthWrite: false });
      if (type.startsWith('feuilles') || type === 'algue') Object.assign(o, { alphaTest: 0.5 });
      return LUMINEUX.has(type) ? new T.MeshBasicMaterial(o) : new T.MeshLambertMaterial(o);
    });
    matCache[type] = m; return m;
  }

  // ------------------------------------------------------------------ la carte (voxels)
  class Monde {
    constructor() { this.b = new Map(); }
    cle(x, y, z) { return `${x},${y},${z}`; }
    pose(x, y, z, type, groupe = 'sol') { if (type) this.b.set(this.cle(x, y, z), { x, y, z, type, groupe }); else this.b.delete(this.cle(x, y, z)); }
    a(x, y, z) { const v = this.b.get(this.cle(x, y, z)); return v ? v.type : null; }
    couvre(x, y, z, type) { const t = this.a(x, y, z); return t && !(TRANSPARENTS.has(t) && t !== type); }
  }

  // genre de bâtiment selon le nom de la catégorie
  function genreDe(nom) {
    const n = String(nom || '').toLowerCase();
    if (/p[eê]che|fishing/.test(n)) return 'peche';
    if (/camp|plein_air|outdoor|bushcraft|survie|rando|hiking/.test(n)) return 'camping';
    if (/cuisin|recett|cook|food|bouffe|patiss/.test(n)) return 'cuisine';
    if (/s[ée]curit|cyber|hack|pentest/.test(n)) return 'cyber';
    if (/(^|_)ia(_|$)|(^|_)ai(_|$)|intelligence|tech|informat|code|program|dev/.test(n)) return 'labo';
    if (/sport|gym|entrain|fitness|muscu|defense|combat|yoga/.test(n)) return 'arene';
    if (/jardin|garden|plante|potager|agric/.test(n)) return 'serre';
    if (/diy|bricol|astuce|tips|outil|menuis|atelier/.test(n)) return 'atelier';
    return 'maison';
  }
  const NOMS_GENRES = { peche: _t('Cabane de pêche'), camping: _t('Camp en forêt'), cuisine: _t('Maison des recettes'),
    cyber: _t('Tour de la cybersécurité'), labo: _t('Labo'), arene: _t('Arène'), serre: _t('Serre'), atelier: _t('Atelier'), maison: _t('Maison') };

  // ------------------------------------------------------------------ destinations au-delà de l'île (TASK-045)
  // Une fiche liée à un lieu (d'après son titre, son résumé, sa sous-catégorie) y est rangée; un lieu n'apparaît que s'il a
  // des fiches. Le premier lieu reconnu gagne (la Lune avant « l'espace »).
  const LIEUX = [
    { id: 'lune', nom: _t('La Lune'), icone: '🌕', vehicule: 'fusee', mots: /\blune\b|\bmoon\b|lunaire|lunar|apollo|artemis/ },
    { id: 'mars', nom: _t('Mars'), icone: '🔴', vehicule: 'fusee', mots: { test: (t) => /martien|martian|perseverance|plan[èe]te rouge|red planet/.test(t)  // « mars » seul est aussi un mois
      || (/\bmars\b/.test(t) && /rover|plan[èe]te|planet|nasa|spacex|fus[ée]e|rocket|mission|colon|olympus|curiosity|espace|space/.test(t)) } },
    { id: 'station', nom: _t('Station orbitale'), icone: '🛰️', vehicule: 'fusee', mots: /fus[ée]e|rocket|spacex|\bnasa\b|satellite|orbit|astronaut|\biss\b|espace|space|galax|plan[èe]te|planet|cosmo/ },
    { id: 'ocean', nom: _t('Fonds marins'), icone: '🌊', vehicule: 'sousmarin', mots: /oc[ée]an|plong[ée]e|scuba|requin|shark|corail|coral|sous-marin|submarine|baleine|whale|poisson|fish|mer\b|\bsea\b|marin/ },
    { id: 'montagne', nom: _t('Montagne'), icone: '🏔️', vehicule: 'portail', mots: /montagne|mountain|alpinis|escalade|climb|everest|\bski\b|sommet|glacier/ },
    { id: 'ciel', nom: _t('Îles du ciel'), icone: '🎈', vehicule: 'montgolfiere', mots: /avion|aviation|pilot|drone|parapente|paraglid|montgolfi|balloon|\bvol\b|flight|nuage|cloud|m[ée]t[ée]o|weather/ },
  ];
  function lieuxDe(neurones) {
    const res = new Map();
    for (const n of neurones || []) {
      const texte = `${n.titre || ''} ${n.resume || ''} ${n.sous_categorie || ''}`.toLowerCase(), cat = String(n.categorie || '').toLowerCase().replace(/_/g, ' ');
      const l = LIEUX.find((x) => x.mots.test(texte)) || LIEUX.find((x) => x.mots.test(cat));  // la fiche d'abord, sa catégorie ensuite
      if (l) { if (!res.has(l.id)) res.set(l.id, []); res.get(l.id).push(n); }
    }
    return res;
  }
  const lieu = (id) => LIEUX.find((x) => x.id === id);
  // véhicule en blocs (groupe à part : il décolle, plonge ou s'envole)
  function vehicule(M, x, y, z, genre, g) {
    const pose = (dx, dy, dz, t) => M.pose(x + dx, y + dy, z + dz, t, g);
    if (genre === 'fusee') {
      for (let dx = -3; dx <= 3; dx++) for (let dz = -3; dz <= 3; dz++) M.pose(x + dx, y - 1, z + dz, (dx + dz) % 2 ? 'metal' : 'pierre_taillee');
      for (let dy = 0; dy < 8; dy++) for (let dx = -1; dx <= 1; dx++) for (let dz = -1; dz <= 1; dz++) pose(dx, dy, dz, dy === 5 && dz === 1 && dx === 0 ? 'verre' : dy === 3 ? 'rouge' : 'blanc');
      pose(0, 8, 0, 'rouge'); pose(0, 9, 0, 'rouge'); [[1, 8, 0], [-1, 8, 0], [0, 8, 1], [0, 8, -1]].forEach(([a, b, c]) => pose(a, b, c, 'rouge'));
      [[2, 0, 0], [-2, 0, 0], [0, 0, 2], [0, 0, -2], [2, 1, 0], [-2, 1, 0], [0, 1, 2], [0, 1, -2]].forEach(([a, b, c]) => pose(a, b, c, 'rouge'));
      return { haut: y + 10 };
    }
    if (genre === 'sousmarin') {
      for (let dx = -4; dx <= 4; dx++) for (let dy = 0; dy <= 2; dy++) for (let dz = -1; dz <= 1; dz++) {
        if ((dx / 4.5) ** 2 + ((dy - 1) / 1.6) ** 2 + (dz / 1.6) ** 2 <= 1) pose(dx, dy, dz, dz === 1 && dy === 1 && Math.abs(dx) === 2 ? 'verre' : 'jaune');
      }
      pose(0, 3, 0, 'jaune'); pose(1, 3, 0, 'jaune'); pose(0, 4, 0, 'jaune'); pose(-5, 1, 0, 'pierre_taillee');
      return { haut: y + 5 };
    }
    if (genre === 'montgolfiere') {
      for (let dx = -1; dx <= 0; dx++) for (let dz = -1; dz <= 0; dz++) { pose(dx, 0, dz, 'planches'); pose(dx, 1, dz, 'planches'); }
      [[-1, -1], [0, -1], [-1, 0], [0, 0]].forEach(([a, c]) => { pose(a * 3 + 1, 2, c * 3 + 1, 'rondin'); pose(a * 3 + 1, 3, c * 3 + 1, 'rondin'); });
      for (let dx = -3; dx <= 3; dx++) for (let dy = 0; dy <= 6; dy++) for (let dz = -3; dz <= 3; dz++) {
        if (((dx + 0.5) / 3.6) ** 2 + ((dy - 3) / 3.6) ** 2 + ((dz + 0.5) / 3.6) ** 2 <= 1) pose(dx, 4 + dy, dz, (dy + Math.abs(dx)) % 3 ? 'rouge' : 'laine');
      }
      return { haut: y + 11 };
    }
    // portail de pierre (montagne) : une arche dont le cœur brille
    for (let dy = 0; dy <= 5; dy++) { pose(-2, dy, 0, 'pierre_taillee'); pose(2, dy, 0, 'pierre_taillee'); }
    for (let dx = -2; dx <= 2; dx++) pose(dx, 6, 0, 'pierre_taillee');
    for (let dx = -1; dx <= 1; dx++) for (let dy = 0; dy <= 5; dy++) pose(dx, dy, 0, 'balise');
    return { haut: y + 7 };
  }
  // un petit poste d'accueil (la « maison » du lieu, où on lit ses fiches)
  function poste(M, cx, h, cz, style, nom, fiches) {
    const g = `bat:${nom}`, x0 = cx - 3, z0 = cz - 3, x1 = cx + 3, z1 = cz + 3;
    const st = { lune: ['metal', 'verre', 'metal'], mars: ['metal', 'verre', 'roche_mars'], station: ['metal', 'verre', 'metal'], ocean: ['verre', 'verre', 'metal'],
      montagne: ['pierre_taillee', 'tuile', 'rondin'], ciel: ['planches', 'tuile', 'rondin'] }[style] || ['planches', 'tuile', 'rondin'];
    for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
      M.pose(x, h, z, 'pierre_taillee', g);
      const bord = x === x0 || x === x1 || z === z0 || z === z1, coin = (x === x0 || x === x1) && (z === z0 || z === z1);
      for (let y = h + 1; y <= h + 4; y++) if (bord) M.pose(x, y, z, coin ? st[2] : (y === h + 2 && !coin && (x + z) % 2 ? 'fenetre' : st[0]), g);
    }
    for (let k = 0; k <= 3; k++) for (let x = x0 - 1 + k; x <= x1 + 1 - k; x++) for (let z = z0 - 1 + k; z <= z1 + 1 - k; z++) M.pose(x, h + 5 + k, z, st[1], g);
    M.pose(cx, h + 1, z1, null); M.pose(cx, h + 2, z1, null);  // porte
    M.pose(cx + 2, h + 1, z1 + 2, 'rondin', g); M.pose(cx + 2, h + 2, z1 + 2, 'lanterne', g);
    return { p: { r: { nom, libelle: nom, fiches: fiches.length }, genre: 'maison' }, g, x0, z0, x1, z1, base: h, sommet: h + 8,
      porte: [cx, z1 + 2], lumiere: [[cx + 2, h + 2, z1 + 2]], nom, genre: 'maison', fiches };
  }
  // coffres au trésor (TASK-046) : près d'un bâtiment, sur la place ou dans une destination
  function dessus(M, x, z) { for (let y = 45; y >= 0; y--) { const t = M.a(x, y, z); if (t && t !== 'eau' && t !== 'nuage' && !String(t).startsWith('feuilles')) return y + 1; } return 1; }
  function poserCoffres(M, tresors, ou) {
    const coffres = [];
    (tresors || []).forEach((tr) => {
      const p = ou(tr); if (!p) return;
      const [x, z] = p, y = dessus(M, x, z);
      M.pose(x, y, z, 'coffre', `tre:${tr.id}`);
      coffres.push({ ...tr, x, y, z, g: `tre:${tr.id}` });
    });
    return coffres;
  }
  function genererLieu(id, fiches) {
    const L0 = lieu(id), W = 64, C = 32, M = new Monde(), seed = hachage(id) || 3, alea = graine(seed), bruit = bruit2(seed);
    const hauteur = new Map(), H = (x, z) => hauteur.get(`${x},${z}`) ?? -99;
    const sol = { lune: 'lune', mars: 'mars', station: 'metal', ocean: 'sable', montagne: 'pierre', ciel: 'herbe' }[id];
    for (let x = 0; x < W; x++) for (let z = 0; z < W; z++) {
      const d = Math.hypot(x - C, z - C);
      let h = -99;
      if (id === 'station') { if (d <= 20) h = 6; }
      else if (id === 'ciel') {
        const iles = [[C, C, 13], [C + 20, C - 12, 7], [C - 19, C + 10, 6], [C - 8, C - 22, 5]];
        const i = iles.find(([ix, iz, r]) => Math.hypot(x - ix, z - iz) <= r + bruit(x / 6, z / 6) * 1.5);
        if (i) h = 18 + (i[0] === C ? 0 : Math.round(bruit(x / 9, z / 9) * 3) + 2);
      } else if (d <= 30) {
        h = Math.round(5 + bruit(x / 10, z / 10) * (id === 'mars' ? 3 : id === 'montagne' ? 2 : 1.5));
        if (id === 'montagne') h += Math.round(Math.max(0, d - 12) ** 1.35 * 0.55);
        if (d > 27) h -= Math.round((d - 27) * 2);
      }
      hauteur.set(`${x},${z}`, h);
    }
    if (id === 'lune') for (let k = 0; k < 9; k++) {  // cratères
      const cx = 6 + Math.floor(alea() * (W - 12)), cz = 6 + Math.floor(alea() * (W - 12)), r = 2 + Math.floor(alea() * 4);
      if (Math.hypot(cx - C, cz - C) < 10) continue;
      for (let x = cx - r - 1; x <= cx + r + 1; x++) for (let z = cz - r - 1; z <= cz + r + 1; z++) {
        const d = Math.hypot(x - cx, z - cz); if (H(x, z) < 0) continue;
        if (d <= r) hauteur.set(`${x},${z}`, H(x, z) - Math.ceil((1 - d / r) * 2)); else if (d <= r + 1) hauteur.set(`${x},${z}`, H(x, z) + 1);
      }
    }
    for (let x = C - 9; x <= C + 9; x++) for (let z = C - 9; z <= C + 9; z++) if (H(x, z) > -50) hauteur.set(`${x},${z}`, id === 'ciel' ? 18 : id === 'station' ? 6 : 5);
    for (let x = 0; x < W; x++) for (let z = 0; z < W; z++) {
      const h = H(x, z); if (h < -50) continue;
      const fond = id === 'ciel' ? h - 3 - Math.floor(alea() * 3) : id === 'station' ? h : 0;
      for (let y = Math.max(0, fond); y <= h; y++) {
        let t = y === h ? sol : id === 'ciel' ? (y > h - 2 ? 'terre' : 'pierre') : id === 'mars' ? 'roche_mars' : id === 'lune' ? 'lune' : id === 'station' ? 'metal' : 'pierre';
        if (id === 'montagne' && y === h && h >= 14) t = 'neige';
        M.pose(x, y, z, t);
      }
    }
    if (id === 'station') {  // dôme de verre et poutres
      for (let a = 0; a < 96; a++) { const t = (a / 96) * Math.PI * 2, x = Math.round(C + Math.cos(t) * 20), z = Math.round(C + Math.sin(t) * 20); for (let y = 7; y <= 9; y++) M.pose(x, y, z, y === 9 ? 'metal' : 'verre'); }
    }
    if (id === 'mars') for (let k = 0; k < 22; k++) { const x = 4 + Math.floor(alea() * (W - 8)), z = 4 + Math.floor(alea() * (W - 8)); if (Math.hypot(x - C, z - C) < 12 || H(x, z) < 0) continue; M.pose(x, H(x, z) + 1, z, 'roche_mars'); if (alea() < 0.5) M.pose(x + 1, H(x, z) + 1, z, 'roche_mars'); }
    if (id === 'ocean') for (let k = 0; k < 70; k++) {
      const x = 3 + Math.floor(alea() * (W - 6)), z = 3 + Math.floor(alea() * (W - 6)); if (Math.hypot(x - C, z - C) < 11 || H(x, z) < 0) continue;
      const t = alea() < 0.4 ? 'algue' : alea() < 0.5 ? 'corail' : 'corail_or', haut = t === 'algue' ? 3 + Math.floor(alea() * 5) : 1 + Math.floor(alea() * 3);
      for (let y = 1; y <= haut; y++) M.pose(x, H(x, z) + y, z, t);
    }
    if (id === 'montagne') for (let k = 0; k < 40; k++) { const x = 3 + Math.floor(alea() * (W - 6)), z = 3 + Math.floor(alea() * (W - 6)); if (Math.hypot(x - C, z - C) < 11 || H(x, z) < 0 || H(x, z) > 12) continue; arbre(M, x, H(x, z) + 1, z, alea); }
    if (id === 'ciel') for (let k = 0; k < 14; k++) { const x = Math.floor(alea() * W), z = Math.floor(alea() * W), y = 24 + Math.floor(alea() * 8); for (let dx = 0; dx < 4 + alea() * 5; dx++) for (let dz = 0; dz < 2 + alea() * 3; dz++) M.pose(x + dx, y, z + dz, 'nuage'); }
    const hp = H(C, C);
    const bat = poste(M, C, hp, C - 2, id, L0.nom, fiches);
    // une balise par fiche, en cercle autour du poste
    const marqueurs = [];
    fiches.slice(0, 48).forEach((f, i) => {
      const a = (i / Math.min(48, fiches.length)) * Math.PI * 2 + 0.4, r = 12 + (i % 3) * 3;
      const x = Math.round(C + Math.cos(a) * r), z = Math.round(C + Math.sin(a) * r), h = H(x, z);
      if (h < -50) return;
      M.pose(x, h + 1, z, id === 'ocean' ? 'corail' : 'pierre_taillee', 'balises'); M.pose(x, h + 2, z, 'balise', 'balises');
      marqueurs.push({ x, y: h + 2, z, fiche: f });
    });
    const retour = { lieu: 'ile', x: C + 7, z: C + 8, genre: L0.vehicule, g: 'veh:ile' };
    retour.h = H(retour.x, retour.z) > -50 ? H(retour.x, retour.z) + 1 : hp + 1;
    retour.haut = vehicule(M, retour.x, retour.h, retour.z, retour.genre, retour.g).haut;
    const coffres = poserCoffres(M, fiches.tresors, (tr) => {
      if (tr.lieu.type !== 'destination' || tr.lieu.cle !== id) return null;
      const a = (hachage(tr.id) % 360) * Math.PI / 180; return [Math.round(C + Math.cos(a) * 7), Math.round(C + 4 + Math.sin(a) * 4)];
    });
    return { M, W, C, H, niveauEau: -1, parcelles: [], batiments: [bat], anims: [], hc: hp, lieu: id, marqueurs, portails: [retour], coffres,
      ciel: { lune: '#03040c', mars: '#d9a27a', station: '#02030a', ocean: '#1d6fae', montagne: '#9cc9f2', ciel: '#9fd8ff' }[id],
      brume: { lune: [200, 400], mars: [50, 140], station: [200, 400], ocean: [35, 120], montagne: [80, 200], ciel: [60, 180] }[id],
      etoiles: id === 'lune' || id === 'station', legere: id === 'lune' || id === 'mars' };
  }

  function generer(donnees) {
    const regions = (donnees.regions || []).filter((r) => r.fiches > 0).slice(0, 16);
    const W = 112, C = W / 2, M = new Monde();
    const seed = hachage(regions.map((r) => r.nom).join('|')) || 7;
    const alea = graine(seed), bruit = bruit2(seed), bruitB = bruit2(seed ^ 0x9e3779b9);
    const niveauEau = 3;
    const hauteur = new Map();
    // terrain : île arrondie
    for (let x = 0; x < W; x++) for (let z = 0; z < W; z++) {
      const d = Math.hypot(x - C, z - C) / (C * 0.92);
      const relief = bruit(x / 14, z / 14) * 4 + bruitB(x / 5, z / 5) * 1.2;
      let h = Math.round(6 + relief - Math.max(0, d - 0.72) * 22);
      hauteur.set(`${x},${z}`, h);
    }
    const H = (x, z) => hauteur.get(`${x},${z}`) ?? 0;
    const plat = (x0, z0, x1, z1, h) => { for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) hauteur.set(`${x},${z}`, h); };
    // place du cerveau au centre
    const hc = 7; plat(C - 7, C - 7, C + 7, C + 7, hc);
    // parcelles : un anneau (deux si beaucoup de catégories)
    const parcelles = regions.map((r, i) => {
      const n = regions.length, anneau = n > 9 && i % 2 ? 1 : 0;
      const a = (i / n) * Math.PI * 2 + 0.3, rayon = anneau ? 40 : 27;
      const x = Math.round(C + Math.cos(a) * rayon), z = Math.round(C + Math.sin(a) * rayon);
      const bat = (donnees.batiments || {})[r.nom];  // recette de l'IA (charte, TASK-047)
      return { r, genre: (bat && bat.genre) || genreDe(r.nom), x, z, a, bat };
    });
    parcelles.forEach((p) => { const hp = Math.max(niveauEau + 2, Math.min(9, Math.round(H(p.x, p.z)))); p.h = hp; plat(p.x - 6, p.z - 6, p.x + 6, p.z + 6, hp); });
    // sol
    for (let x = 0; x < W; x++) for (let z = 0; z < W; z++) {
      const h = H(x, z);
      const fond = Math.max(0, Math.min(h, niveauEau) - 3);
      for (let y = fond; y <= h; y++) {
        let type = y === h ? 'herbe' : y > h - 3 ? 'terre' : 'pierre';
        if (h <= niveauEau + 1 && y >= h - 1) type = 'sable';
        if (h >= 11 && y === h) type = 'neige';
        M.pose(x, y, z, type);
      }
      for (let y = h + 1; y <= niveauEau; y++) M.pose(x, y, z, 'eau');
    }
    // chemins de gravier du centre vers chaque parcelle
    parcelles.forEach((p) => {
      const pas = Math.ceil(Math.hypot(p.x - C, p.z - C));
      for (let i = 0; i <= pas; i++) {
        const x = Math.round(C + (p.x - C) * i / pas), z = Math.round(C + (p.z - C) * i / pas);
        for (const [dx, dz] of [[0, 0], [1, 0], [0, 1]]) {
          const h = H(x + dx, z + dz);
          if (h > niveauEau && M.a(x + dx, h, z + dz) === 'herbe') M.pose(x + dx, h, z + dz, 'gravier');
        }
      }
    });
    // place : dalles, et le « cœur » du cerveau (un petit monument lumineux)
    for (let x = C - 6; x <= C + 6; x++) for (let z = C - 6; z <= C + 6; z++) M.pose(x, hc, z, (x + z) % 2 ? 'pierre_taillee' : 'gravier');
    for (let y = hc + 1; y <= hc + 3; y++) for (let x = C - 1; x <= C + 1; x++) for (let z = C - 1; z <= C + 1; z++) M.pose(x, y, z, y === hc + 3 && (x !== C || z !== C) ? null : 'pierre_taillee', 'centre');
    // le cerveau lui-même : deux hémisphères de blocs lumineux, séparés par un sillon
    for (let x = C - 4; x <= C + 4; x++) for (let y = hc + 4; y <= hc + 9; y++) for (let z = C - 4; z <= C + 4; z++) {
      const e = ((x - C) / 4.2) ** 2 + ((y - hc - 6.2) / 2.6) ** 2 + ((z - C) / 3.6) ** 2;
      if (e <= 1 && !(x === C && y > hc + 5)) M.pose(x, y, z, 'coeur', 'centre');
    }
    [[-5, -5], [5, -5], [-5, 5], [5, 5]].forEach(([dx, dz]) => { M.pose(C + dx, hc + 1, C + dz, 'rondin', 'centre'); M.pose(C + dx, hc + 2, C + dz, 'lanterne', 'centre'); });

    const anims = [], batiments = [];
    parcelles.forEach((p) => batiments.push(construireBatiment(M, p, alea, anims, H, niveauEau)));
    // destinations : une rampe, un quai ou une arche entre les parcelles (TASK-045)
    const portails = [];
    const nP = Math.max(1, regions.length);
    [...(donnees.lieux || new Map()).keys()].forEach((id, k) => {
      const tour = Math.floor(k / nP), L0 = lieu(id), a = ((k % nP + 0.5) / nP) * Math.PI * 2 + 0.3;
      const rayon = L0.vehicule === 'sousmarin' && !tour ? 37 : tour ? 16 : 34;  // entre les parcelles; s'il en manque, plus près de la place
      const x = Math.round(C + Math.cos(a) * rayon), z = Math.round(C + Math.sin(a) * rayon);
      let h = Math.max(niveauEau + 1, Math.min(9, Math.round(H(x, z))));
      if (L0.vehicule === 'sousmarin') {  // un quai de planches au-dessus de l'eau
        h = niveauEau + 1;
        for (let dx = -3; dx <= 3; dx++) for (let dz = -3; dz <= 3; dz++) { if (Math.abs(dx) === 3 || Math.abs(dz) === 3) M.pose(x + dx, niveauEau, z + dz, 'planches'); else { M.pose(x + dx, niveauEau, z + dz, 'eau'); M.pose(x + dx, niveauEau - 1, z + dz, 'eau'); } }
      } else { plat(x - 4, z - 4, x + 4, z + 4, h); for (let dx = -4; dx <= 4; dx++) for (let dz = -4; dz <= 4; dz++) { for (let y = 0; y <= h; y++) M.pose(x + dx, y, z + dz, y === h ? 'pierre_taillee' : 'pierre'); for (let y = h + 1; y < h + 12; y++) M.pose(x + dx, y, z + dz, null); } }
      const yv = L0.vehicule === 'sousmarin' ? niveauEau - 1 : h + 1;
      const g = `veh:${id}`, v = vehicule(M, x, yv, z, L0.vehicule, g);
      portails.push({ lieu: id, x, z, h: yv, haut: v.haut, genre: L0.vehicule, g, n: donnees.lieux.get(id).length });
    });
    // arbres (pas sur les parcelles, ni le chemin, ni la place)
    const chemin = new Set();
    parcelles.forEach((p) => { const pas = Math.ceil(Math.hypot(p.x - C, p.z - C)); for (let i = 0; i <= pas; i++) { const x = Math.round(C + (p.x - C) * i / pas), z = Math.round(C + (p.z - C) * i / pas); for (let a = -3; a <= 3; a++) for (let b = -3; b <= 3; b++) chemin.add(`${x + a},${z + b}`); } });
    const libre = (x, z) => Math.hypot(x - C, z - C) > 17 && !chemin.has(`${x},${z}`) && parcelles.every((p) => Math.abs(x - p.x) > 8 || Math.abs(z - p.z) > 8)
      && portails.every((p) => Math.abs(x - p.x) > 6 || Math.abs(z - p.z) > 6) && M.a(x, H(x, z), z) === 'herbe';
    for (let i = 0; i < 260; i++) {
      const x = 3 + Math.floor(alea() * (W - 6)), z = 3 + Math.floor(alea() * (W - 6));
      if (!libre(x, z)) continue;
      const pres = parcelles.find((p) => Math.hypot(x - p.x, z - p.z) < 20);
      const densite = pres && (pres.genre === 'camping' || pres.genre === 'peche') ? 1 : 0.45;
      if (alea() > densite) continue;
      arbre(M, x, H(x, z) + 1, z, alea, pres && pres.genre === 'serre' && alea() < 0.4 ? 'feuilles_rouges' : 'feuilles');
    }
    const coffres = poserCoffres(M, donnees.tresors, (tr) => {
      if (tr.lieu.type === 'destination' && (donnees.lieux || new Map()).has(tr.lieu.cle)) return null;  // il est là-bas
      const b = tr.lieu.type === 'batiment' ? batiments.find((x) => x.p.r.nom === tr.lieu.cle) : null;
      const k = hachage(tr.id);
      if (b) {  // de part et d'autre de la porte; plusieurs trésors au même bâtiment ne se superposent pas
        const deja = (donnees.tresors || []).filter((x) => x.lieu.type === 'batiment' && x.lieu.cle === tr.lieu.cle).indexOf(tr);
        const s2 = [3, -3, 5, -5, 7, -7][deja % 6], face = Math.abs(b.porte[0] - (b.x0 + b.x1) / 2) < 1;
        return [b.porte[0] + (face ? s2 : 0), b.porte[1] + (face ? 0 : s2)];
      }
      const a = (k % 360) * Math.PI / 180; return [Math.round(C + Math.cos(a) * 9), Math.round(C + Math.sin(a) * 9)];  // sur la place
    });
    return { M, W, C, H, niveauEau, parcelles, batiments, anims, hc, portails, coffres };
  }

  function arbre(M, x, y, z, alea, feuille = 'feuilles') {
    const h = 4 + Math.floor(alea() * 3);
    for (let i = 0; i < h; i++) M.pose(x, y + i, z, 'rondin');
    for (let dy = h - 2; dy <= h + 1; dy++) {
      const r = dy > h ? 1 : 2;
      for (let dx = -r; dx <= r; dx++) for (let dz = -r; dz <= r; dz++) {
        if (Math.abs(dx) === r && Math.abs(dz) === r && alea() < 0.6) continue;
        if (!M.a(x + dx, y + dy, z + dz)) M.pose(x + dx, y + dy, z + dz, feuille);
      }
    }
  }

  // un bâtiment par catégorie : sa taille suit le nombre de fiches; une fenêtre allumée par fiche
  function construireBatiment(M, p, alea, anims, H, niveauEau) {
    const n = p.r.fiches, g = `bat:${p.r.nom}`;
    const etages = Math.min(4, 1 + Math.floor(n / 14));
    const larg = Math.min(9, 5 + Math.floor(n / 20) * 2);
    const { x: cx, z: cz, h } = p;
    const x0 = cx - Math.floor(larg / 2), z0 = cz - Math.floor(larg / 2), x1 = x0 + larg - 1, z1 = z0 + larg - 1;
    const hauteurMur = etages * 4;
    const style = {
      peche: { mur: 'planches', coin: 'rondin', toit: 'planches_sombres', sol: 'planches' },
      camping: { mur: 'rondin', coin: 'rondin', toit: 'planches_sombres', sol: 'planches' },
      cuisine: { mur: 'brique', coin: 'pierre_taillee', toit: 'tuile', sol: 'planches' },
      cyber: { mur: 'pierre_taillee', coin: 'neon', toit: 'pierre_taillee', sol: 'pierre_taillee' },
      labo: { mur: 'verre', coin: 'pierre_taillee', toit: 'pierre_taillee', sol: 'pierre_taillee' },
      arene: { mur: 'pierre', coin: 'pierre_taillee', toit: 'planches', sol: 'sable' },
      serre: { mur: 'verre', coin: 'rondin', toit: 'verre', sol: 'terre' },
      atelier: { mur: 'planches', coin: 'rondin', toit: 'tuile', sol: 'planches' },
      maison: { mur: 'planches', coin: 'rondin', toit: 'tuile', sol: 'planches' },
    }[p.genre];
    if (p.bat) ['mur', 'toit', 'coin', 'sol'].forEach((k) => { if (BLOCS[p.bat[k]]) style[k] = p.bat[k]; });  // matériaux choisis par l'IA, bornés
    // la porte regarde le centre de l'île
    const vers = Math.abs(Math.cos(p.a)) > Math.abs(Math.sin(p.a)) ? (Math.cos(p.a) > 0 ? '-x' : '+x') : (Math.sin(p.a) > 0 ? '-z' : '+z');
    const porte = { '-x': [x0, cz], '+x': [x1, cz], '-z': [cx, z0], '+z': [cx, z1] }[vers];
    let fenetres = 0;
    const base = p.genre === 'peche' ? h + 1 : h;
    if (p.genre === 'peche') {  // pilotis au-dessus d'un petit étang creusé devant
      for (let x = x0 - 1; x <= x1 + 1; x++) for (let z = z0 - 1; z <= z1 + 1; z++) { M.pose(x, h, z, 'eau'); M.pose(x, h - 1, z, 'sable'); }
      [[x0, z0], [x1, z0], [x0, z1], [x1, z1]].forEach(([x, z]) => { M.pose(x, h, z, 'rondin', g); });
    }
    for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) M.pose(x, base, z, style.sol, g);
    for (let y = base + 1; y <= base + hauteurMur; y++) {
      for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
        const bord = x === x0 || x === x1 || z === z0 || z === z1;
        if (!bord) continue;
        const coin = (x === x0 || x === x1) && (z === z0 || z === z1);
        const etage = (y - base - 1) % 4;
        let type = coin ? style.coin : style.mur;
        if (etage === 3 && !coin && style.mur !== 'verre') type = style.coin === 'neon' ? 'pierre' : (style.coin === 'rondin' ? 'rondin' : style.mur);
        // fenêtres : une par fiche, à hauteur d'yeux de chaque étage
        if (!coin && etage === 1 && fenetres < n && ((x + z) % 2 === 0)) { type = 'fenetre'; fenetres++; }
        if (x === porte[0] && z === porte[1] && y <= base + 2) type = null;
        M.pose(x, y, z, type, g);
      }
    }
    // toit en pente (ou plat pour la tour et le labo)
    const sommet = base + hauteurMur;
    if (p.genre === 'cyber' || p.genre === 'labo' || p.genre === 'arene') {
      for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) M.pose(x, sommet + 1, z, style.toit, g);
      if (p.genre === 'cyber') for (let y = 1; y <= 4; y++) M.pose(cx, sommet + 1 + y, cz, y === 4 ? 'neon' : 'pierre_taillee', g);
      if (p.genre === 'labo') { for (let y = 1; y <= 3; y++) M.pose(cx, sommet + 1 + y, cz, 'pierre', g); M.pose(cx, sommet + 5, cz, 'lanterne', g); }
    } else {
      const demi = Math.ceil(larg / 2);
      for (let k = 0; k <= demi; k++) for (let x = x0 - 1 + k; x <= x1 + 1 - k; x++) for (let z = z0 - 1; z <= z1 + 1; z++) {
        if (x === x0 - 1 + k || x === x1 + 1 - k || k === demi) M.pose(x, sommet + 1 + k, z, style.toit, g);
      }
      if (p.genre === 'cuisine') for (let y = 1; y <= demi + 3; y++) M.pose(x1 - 1, sommet + y, z1 - 1, 'brique', g);  // cheminée
    }
    // décor propre au sujet, devant la porte
    const [px, pz] = porte, dir = { '-x': [-1, 0], '+x': [1, 0], '-z': [0, -1], '+z': [0, 1] }[vers];
    const devant = (k, cote = 0) => [px + dir[0] * k + (dir[1] ? cote : 0), pz + dir[1] * k + (dir[0] ? cote : 0)];
    const posePres = (k, cote, y, type) => { const [x, z] = devant(k, cote); M.pose(x, y, z, type, g); };
    const feu = (k, cote) => { const [x, z] = devant(k, cote); [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(([a, b]) => M.pose(x + a, base + 1, z + b, 'pierre', g)); return [x, base + 1, z]; };
    const lumiere = [];
    if (p.genre === 'camping') {
      const f = feu(4, 0); lumiere.push(f); anims.push({ genre: 'feu', pos: f });
      [-2, 2].forEach((c) => posePres(4, c * 1.5 | 0, base + 1, 'rondin'));  // bancs
      // tente de laine
      const [tx0, tz0] = devant(3, 4);
      for (let k = 0; k < 3; k++) for (let j = -1 + k; j <= 1 - k; j++) M.pose(tx0 + (dir[1] ? j : 0), base + 1 + k, tz0 + (dir[0] ? j : 0), 'laine', g);
      // petit lac
      const [lx, lz] = devant(6, -6);
      for (let x = lx - 3; x <= lx + 3; x++) for (let z = lz - 2; z <= lz + 2; z++) if (Math.hypot(x - lx, (z - lz) * 1.4) < 3.3) { M.pose(x, base, z, 'eau'); M.pose(x, base - 1, z, 'sable'); }
    } else if (p.genre === 'peche') {
      for (let k = 1; k <= 5; k++) posePres(-k, 0, base, 'planches');  // ponton qui part de l'arrière
      lumiere.push([px, base + 3, pz]);
    } else if (p.genre === 'cuisine') {
      posePres(3, 3, base + 1, 'brique'); posePres(3, 3, base + 2, 'brique'); const f = feu(3, 3); anims.push({ genre: 'fumee', pos: [f[0], sommet + Math.ceil(larg / 2) + 4, f[2]], cheminee: [x1 - 1, sommet + Math.ceil(larg / 2) + 4, z1 - 1] });
      for (let c = -3; c <= -1; c++) for (let k = 2; k <= 4; k++) posePres(k, c, base, 'terre');  // potager
    } else if (p.genre === 'serre') {
      for (let c = -4; c <= 4; c += 2) for (let k = 2; k <= 5; k++) posePres(k, c, base, 'terre');
    } else if (p.genre === 'atelier' || p.genre === 'maison') {
      posePres(2, 2, base + 1, 'lanterne');
    } else if (p.genre === 'arene') {
      for (let k = 2; k <= 5; k++) for (let c = -2; c <= 2; c++) posePres(k, c, base, 'sable');
    }
    posePres(1, -2, base + 1, 'rondin'); posePres(1, -2, base + 2, 'lanterne');  // lanterne à l'entrée
    const [lx2, lz2] = devant(1, -2); lumiere.push([lx2, base + 2, lz2]);
    return { p, g, x0, z0, x1, z1, base, sommet, porte: devant(2), lumiere: lumiere.filter(Boolean), nom: p.r.libelle || p.r.nom, genre: p.genre };
  }

  // ------------------------------------------------------------------ du monde aux maillages (instances)
  function maillages(M, groupe, tous) {
    const parType = new Map();
    for (const v of M.b.values()) {
      if (v.groupe !== groupe && !(tous && !v.groupe.startsWith('bat:') && !v.groupe.startsWith('veh:') && !v.groupe.startsWith('tre:'))) continue;
      const { x, y, z, type } = v;
      const cache = M.couvre(x + 1, y, z, type) && M.couvre(x - 1, y, z, type) && M.couvre(x, y + 1, z, type) && M.couvre(x, y - 1, z, type) && M.couvre(x, y, z + 1, type) && M.couvre(x, y, z - 1, type);
      if (cache) continue;
      if (!parType.has(type)) parType.set(type, []);
      parType.get(type).push(v);
    }
    const grp = new T.Group(), geo = new T.BoxGeometry(1, 1, 1), m4 = new T.Matrix4();
    for (const [type, liste] of parType) {
      const im = new T.InstancedMesh(geo, materiaux(type), liste.length);
      liste.forEach((v, i) => { m4.makeTranslation(v.x + 0.5, v.y + 0.5, v.z + 0.5); im.setMatrixAt(i, m4); });
      if (type === 'eau') { im.position.y = -0.12; im.renderOrder = 2; }
      if (TRANSPARENTS.has(type)) im.renderOrder = 2;
      grp.add(im);
    }
    return grp;
  }

  // ------------------------------------------------------------------ le personnage (à nous : cubes, casquette, sac)
  function personnage() {
    const g = new T.Group(), m = (c) => new T.MeshLambertMaterial({ color: c });
    const boite = (w, h, d, c, x, y, z) => { const b = new T.Mesh(new T.BoxGeometry(w, h, d), m(c)); b.position.set(x, y, z); return b; };
    const jambe = (x) => { const j = new T.Group(); j.add(boite(0.24, 0.7, 0.26, '#30425f', 0, -0.35, 0)); j.add(boite(0.26, 0.14, 0.3, '#3b2a1e', 0, -0.72, 0.03)); j.position.set(x, 0.74, 0); return j; };
    const bras = (x) => { const b = new T.Group(); b.add(boite(0.2, 0.62, 0.22, '#d9734b', 0, -0.3, 0)); b.add(boite(0.18, 0.16, 0.2, '#e8b48f', 0, -0.66, 0)); b.position.set(x, 1.36, 0); return b; };
    const jg = jambe(-0.13), jd = jambe(0.13), bg = bras(-0.38), bd = bras(0.38);
    const corps = boite(0.56, 0.66, 0.32, '#d9734b', 0, 1.08, 0);
    const tete = new T.Group(); tete.position.y = 1.66;
    tete.add(boite(0.46, 0.46, 0.46, '#e8b48f', 0, 0, 0));
    tete.add(boite(0.5, 0.12, 0.5, '#2f7d6d', 0, 0.24, 0)); tete.add(boite(0.36, 0.05, 0.2, '#2f7d6d', 0, 0.2, 0.32));  // casquette
    [-0.1, 0.1].forEach((x) => tete.add(boite(0.07, 0.07, 0.02, '#1e1e1e', x, 0.02, 0.235)));
    const sac = boite(0.42, 0.5, 0.18, '#6b8f3a', 0, 1.1, -0.25);
    g.add(jg, jd, bg, bd, corps, tete, sac);
    g.userData = { jg, jd, bg, bd, tete };
    return g;
  }

  // ------------------------------------------------------------------ l'écran
  let ouvert = null;
  async function ouvrir(categorie, lieuId) {
    let d = S().donnees ? S().donnees() : null;
    if (!d || !d.regions) { try { d = await (await fetch('/api/graphe')).json(); } catch { S().toast && S().toast(_t('BrainCraft indisponible')); return; } }
    if (!(d.regions || []).some((r) => r.fiches > 0)) { S().toast && S().toast(_t('Apprends quelques vidéos d’abord : chaque catégorie deviendra un bâtiment.')); return; }
    try {  // bâtiments imaginés par l'IA (recettes appliquées par l'usager)
      const cat = await (await fetch('/api/mondes')).json();
      d = { ...d, batiments: Object.fromEntries((cat.categories || []).filter((c) => c.batiment).map((c) => [c.categorie, c.batiment])) };
    } catch { /* sans catalogue : les styles par défaut */ }
    let tresors = [];
    try { const rt = await fetch('/api/tresors/carte', { cache: 'no-store' }); if (rt.ok) tresors = (await rt.json()).tresors || []; } catch { /* sans trésors */ }
    fermer(true);
    const lieux = lieuxDe(d.neurones);
    const ici = lieuId && lieuId !== 'ile' && lieux.get(lieuId) ? lieu(lieuId) : null;
    const z = elt('div', 'bc-ecran');
    const canvas = elt('canvas', 'bc-canvas');
    const tete = elt('div', 'bc-tete');
    const titre = elt('div', 'bc-titre'); titre.append(elt('b', '', ici ? `${ici.icone} ${ici.nom}` : '🧱 BrainCraft'), elt('span', '', ici
      ? _t('{0} ici : chaque balise lumineuse est une fiche; le poste les montre toutes. Le véhicule te ramène sur l’île.', _tp(lieux.get(lieuId).length, 'fiche'))
      : document.documentElement.hasAttribute('data-distant')
      ? _t('Un cerveau en monde à blocs : chaque bâtiment est une catégorie, chaque fenêtre allumée une fiche. Entre pour les lire.')
      : _t('Ton cerveau en monde à blocs : chaque bâtiment est une catégorie, chaque fenêtre allumée une fiche.')));
    const bJour = elt('button', 'monde-bouton', '🌗'); bJour.title = _t('Jour ou nuit');
    const bPlein = elt('button', 'monde-bouton', '⛶'); bPlein.title = _t('Plein écran : seulement le monde');
    const bX = elt('button', 'monde-fermer', '✕'); bX.title = _t('Fermer (Échap)');
    const distant = document.documentElement.hasAttribute('data-distant');
    const bCarte = elt('button', 'monde-bouton', _t('🗺️ Carte au trésor ({0})', tresors.filter((x) => !x.trouve).length)); bCarte.hidden = !tresors.length;
    const bCacher = elt('button', 'monde-bouton', _t('🗝️ Cacher un trésor')); bCacher.hidden = distant;
    const bIle = elt('button', 'monde-bouton', _t('🏝️ Retour sur l’île')); bIle.hidden = !ici;
    bIle.addEventListener('click', () => ouvrir());
    tete.append(titre, bCarte, bCacher, bIle, bJour, bPlein, bX);
    const aide = elt('div', 'bc-aide', _t('Clique au sol pour marcher · clique un bâtiment pour y entrer · flèches ou ZQSD · glisse pour tourner · molette pour zoomer'));
    const panneau = elt('div', 'bc-panneau'); panneau.hidden = true;
    const etiquettes = elt('div', 'bc-etiquettes');
    z.append(canvas, etiquettes, tete, aide, panneau);
    document.body.appendChild(z); document.body.classList.add('monde-ouvert', 'braincraft-ouvert');

    const monde = ici ? genererLieu(lieuId, Object.assign(lieux.get(lieuId).slice(), { tresors })) : generer({ ...d, lieux, tresors });
    const renderer = new T.WebGLRenderer({ canvas, antialias: true });
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.75));
    if (T.SRGBColorSpace) renderer.outputColorSpace = T.SRGBColorSpace;
    const scene = new T.Scene();
    const camera = new T.PerspectiveCamera(55, 1, 0.1, 600);
    const ciel = new T.Color(monde.ciel || '#8ec9ff'); scene.background = ciel; scene.fog = new T.Fog(ciel, ...(monde.brume || [70, 170]));
    if (monde.lieu === 'lune' || monde.lieu === 'station') {  // la Terre dans le ciel noir
      const terre = new T.Mesh(new T.SphereGeometry(monde.lieu === 'station' ? 60 : 22, 32, 24), new T.MeshLambertMaterial({ color: '#3d7fe0', emissive: '#0b2a5a' }));
      terre.position.set(monde.C - 120, monde.lieu === 'station' ? -40 : 90, monde.C - 220); scene.add(terre);
      const nuages = new T.Mesh(new T.SphereGeometry(monde.lieu === 'station' ? 61 : 22.4, 24, 16), new T.MeshLambertMaterial({ color: '#ffffff', transparent: true, opacity: 0.35 }));
      nuages.position.copy(terre.position); scene.add(nuages);
    }
    const hemi = new T.HemisphereLight('#dff1ff', '#5b4a32', 0.9); scene.add(hemi);
    const soleil = new T.DirectionalLight('#fff3d6', 1.1); scene.add(soleil);
    // étoiles pour la nuit
    const ptsGeo = new T.BufferGeometry(), ptsN = 900, pos = new Float32Array(ptsN * 3), ra = graine(42);
    for (let i = 0; i < ptsN; i++) { const th = ra() * Math.PI * 2, ph = Math.acos(ra() * 0.9), R = 400; pos.set([Math.cos(th) * Math.sin(ph) * R, Math.cos(ph) * R, Math.sin(th) * Math.sin(ph) * R], i * 3); }
    ptsGeo.setAttribute('position', new T.BufferAttribute(pos, 3));
    const etoiles = new T.Points(ptsGeo, new T.PointsMaterial({ color: '#ffffff', size: 1.6, sizeAttenuation: false, transparent: true, opacity: monde.etoiles ? 1 : 0 }));
    scene.add(etoiles);
    // sol (tout sauf les bâtiments) puis chaque bâtiment à part, pour qu'il se construise sous tes yeux
    scene.add(maillages(monde.M, 'sol', true));
    const bats = monde.batiments.map((b, i) => {
      const grp = maillages(monde.M, b.g, false);
      grp.userData = { debut: 0.6 + i * 0.35, b };
      grp.position.y = -(b.sommet - b.base + 8); scene.add(grp);
      return grp;
    });
    // véhicules des destinations (TASK-045) : à part, pour décoller
    const portails = (monde.portails || []).map((pt) => { const grp = maillages(monde.M, pt.g, false); scene.add(grp); return { ...pt, grp }; });
    const coffres = (monde.coffres || []).map((c) => {
      const grp = maillages(monde.M, c.g, false); scene.add(grp);
      const halo = new T.PointLight(c.trouve ? '#7bd88f' : '#ffd24a', 0.9, 6, 1.4); halo.position.set(c.x + 0.5, c.y + 1.5, c.z + 0.5); scene.add(halo);
      return { ...c, grp, halo };
    });
    const eclats = [];
    // lumières chaudes (feux, lanternes) : visibles la nuit
    const lumieres = [];
    monde.batiments.forEach((b) => b.lumiere.slice(0, 1).forEach(([x, y, zz]) => {  // une lumière par bâtiment (8 au plus : fluide)
      if (lumieres.length >= 8) return;
      const l = new T.PointLight('#ffb14a', 0, 16, 1.6); l.position.set(x + 0.5, y + 0.8, zz + 0.5); scene.add(l); lumieres.push(l);
    }));
    // feu et fumée
    const particules = [];
    const matFeu = new T.MeshBasicMaterial({ color: '#ff9a2e' }), matFumee = new T.MeshLambertMaterial({ color: '#d9d9d9', transparent: true, opacity: 0.6 });
    monde.anims.forEach((a) => {
      if (a.genre === 'feu') for (let i = 0; i < 7; i++) { const m = new T.Mesh(new T.BoxGeometry(0.22, 0.22, 0.22), matFeu.clone()); m.userData = { base: a.pos, k: i / 7, feu: true }; scene.add(m); particules.push(m); }
      if (a.genre === 'fumee') for (let i = 0; i < 6; i++) { const m = new T.Mesh(new T.BoxGeometry(0.45, 0.45, 0.45), matFumee.clone()); m.userData = { base: a.cheminee, k: i / 6, fumee: true }; scene.add(m); particules.push(m); }
    });
    // étiquettes des bâtiments (HTML au-dessus des toits)
    const etiq = monde.batiments.map((b) => {
      const e = elt('button', 'bc-etiquette'); e.append(elt('b', '', b.nom), elt('span', '', _tp(b.p.r.fiches, 'fiche')));
      e.addEventListener('click', () => allerA(b)); etiquettes.appendChild(e);
      return { e, b, v: new T.Vector3((b.x0 + b.x1) / 2 + 0.5, b.sommet + Math.ceil((b.x1 - b.x0) / 2) + 3, (b.z0 + b.z1) / 2 + 0.5) };
    });
    coffres.forEach((c) => {
      const e = elt('button', 'bc-etiquette bc-coffre');
      e.append(elt('b', '', c.trouve ? `✅ ${c.titre}` : c.bloque ? `🔒 ${c.titre}` : `🎁 ${c.titre}`), elt('span', '', c.trouve ? _t('trouvé') : _t('trésor')));
      e.addEventListener('click', () => allerCoffre(c)); etiquettes.appendChild(e);
      etiq.push({ e, b: null, c, v: new T.Vector3(c.x + 0.5, c.y + 2.2, c.z + 0.5) });
    });
    portails.forEach((pt) => {
      const L0 = pt.lieu === 'ile' ? null : lieu(pt.lieu);
      const e = elt('button', 'bc-etiquette bc-portail');
      e.append(elt('b', '', L0 ? `${L0.icone} ${L0.nom}` : _t('🏝️ Retour sur l’île')), elt('span', '', L0 ? _tp(pt.n, 'fiche') : _t('monte à bord')));
      e.addEventListener('click', () => allerPortail(pt)); etiquettes.appendChild(e);
      etiq.push({ e, b: null, pt, v: new T.Vector3(pt.x + 0.5, pt.haut + 2, pt.z + 0.5) });
    });
    const perso = personnage(); scene.add(perso);
    const hauteurSol = (x, zz) => {  // le plus haut bloc solide sous (x, z)
      const xi = Math.floor(x), zi = Math.floor(zz);
      for (let y = 40; y >= 0; y--) { const t = monde.M.a(xi, y, zi); if (t && t !== 'eau' && t !== 'nuage' && t !== 'algue' && !t.startsWith('feuilles')) return y + 1; if (t === 'eau') return y + 0.7; }
      return 0;
    };
    perso.position.set(monde.C + 0.5, monde.hc + 1, monde.C + 8.5);
    const etat = { z, renderer, scene, camera, monde, perso, cible: null, versBat: null, angle: 0.8, haut: 0.95, dist: 46, temps: performance.now(), heure: 0.32, auto: true, touches: new Set(), boucle: 0, debut: performance.now() };
    ouvert = etat;
    const premier = categorie ? monde.batiments.find((b) => b.p.r.nom === categorie) : null;
    if (premier) setTimeout(() => allerA(premier), 2600);
    if (ici && S().toast) S().toast(_t('{0} Arrivée : {1} — {2}', ici.icone, ici.nom, _tp(lieux.get(lieuId).length, 'fiche')), '#5dd39e');

    function redim() { const w = z.clientWidth, h = z.clientHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
    redim(); etat.redim = redim; addEventListener('resize', redim);

    // --- aller quelque part, entrer dans un bâtiment
    function allerA(b) { etat.versBat = b; etat.versPortail = null; etat.cible = new T.Vector3(b.porte[0] + 0.5, 0, b.porte[1] + 0.5); panneau.hidden = true; }
    function allerPortail(pt) { etat.versBat = null; etat.versPortail = pt; etat.cible = new T.Vector3(pt.x + 0.5, 0, pt.z + 5.5); panneau.hidden = true; }
    // monter à bord : la fusée décolle, le sous-marin plonge, la montgolfière s'envole, l'arche s'illumine
    function voyager(pt) {
      if (etat.voyage) return;
      etat.voyage = { pt, t0: (performance.now() - etat.debut) / 1000 }; perso.visible = false; aide.textContent = _t('En route…');
      if (pt.genre === 'fusee') for (let i = 0; i < 14; i++) { const m = new T.Mesh(new T.BoxGeometry(0.5, 0.5, 0.5), materiaux('flamme')); m.userData = { k: i / 14 }; scene.add(m); (etat.flammes = etat.flammes || []).push(m); }
    }
    function allerCoffre(c) { etat.versBat = null; etat.versPortail = null; etat.versCoffre = c; etat.cible = new T.Vector3(c.x + 0.5, 0, c.z + 1.6); panneau.hidden = true; }
    const lieuTexte = (l) => (l.type === 'place' ? _t('sur la place du cerveau') : l.type === 'destination' ? (lieu(l.cle) ? `${lieu(l.cle).icone} ${lieu(l.cle).nom}` : l.cle)
      : _t('près de : {0}', ((monde.batiments || []).find((b) => b.p.r.nom === l.cle) || { nom: l.cle }).nom));
    async function ouvrirCoffre(c) {
      let r;
      try {
        const rep = await fetch(`/api/tresors/${encodeURIComponent(c.id)}/ouvrir`, { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' }, body: '{}' });
        r = await rep.json().catch(() => ({}));
        if (!rep.ok) { S().toast && S().toast(r.detail || _t('Ce coffre ne s’ouvre pas encore.'), '#ef5b5b'); return; }
      } catch { return; }
      // le coffre s'ouvre : il saute, l'or jaillit
      c.trouve = true; c.halo.color.set('#7bd88f'); c.saut = (performance.now() - etat.debut) / 1000;
      for (let i = 0; i < 36; i++) { const m = new T.Mesh(new T.BoxGeometry(0.16, 0.16, 0.16), materiaux(i % 3 ? 'flamme' : 'balise')); const a = Math.random() * Math.PI * 2, v = 2 + Math.random() * 3;
        m.position.set(c.x + 0.5, c.y + 1, c.z + 0.5); m.userData = { vx: Math.cos(a) * v * 0.4, vy: 3 + Math.random() * 4, vz: Math.sin(a) * v * 0.4, vie: 1.6 }; scene.add(m); eclats.push(m); }
      montrerTresor(c, r);
    }
    function montrerTresor(c, r) {
      panneau.replaceChildren();
      const fermerP = elt('button', 'monde-fermer', '✕'); fermerP.addEventListener('click', () => { panneau.hidden = true; });
      panneau.append(fermerP, elt('div', 'bc-genre', r.premier ? _t('🎉 Trésor trouvé !') : _t('Trésor déjà trouvé')), elt('h3', '', r.titre));
      const ct = r.contenu || {};
      if (ct.texte) panneau.appendChild(elt('p', 'bc-tresor-texte', ct.texte));
      if (ct.media) {
        const url = `/api/tresors/${encodeURIComponent(c.id)}/media`;
        const m = ct.genre === 'video' ? elt('video') : ct.genre === 'audio' ? elt('audio') : elt('img');
        m.src = url; m.className = 'bc-tresor-media'; if (m.tagName !== 'IMG') { m.controls = true; m.playsInline = true; } else m.alt = r.titre;
        panneau.appendChild(m);
      }
      if (ct.fiche) { const bf = elt('button', 'monde-bouton', _t('📄 Lire la fiche')); bf.addEventListener('click', () => S().ouvrirFiche && S().ouvrirFiche(ct.fiche)); panneau.appendChild(bf); }
      panneau.hidden = false;
      bCarte.textContent = _t('🗺️ Carte au trésor ({0})', tresors.filter((x) => !x.trouve && x.id !== c.id).length);
      const tr = tresors.find((x) => x.id === c.id); if (tr) tr.trouve = true;
      const et = etiq.find((x) => x.c && x.c.id === c.id); if (et) et.e.replaceChildren(elt('b', '', `✅ ${c.titre}`), elt('span', '', _t('trouvé')));
      tresors.forEach((x) => { if (x.bloque && x.ordre && !tresors.some((y) => y.ordre && y.ordre < x.ordre && !y.trouve)) x.bloque = false; });
    }
    function montrerCarte() {
      panneau.replaceChildren();
      const fermerP = elt('button', 'monde-fermer', '✕'); fermerP.addEventListener('click', () => { panneau.hidden = true; });
      panneau.append(fermerP, elt('div', 'bc-genre', _t('🗺️ Carte au trésor')), elt('h3', '', distant ? _t('Tes trésors à trouver') : _t('Les trésors (vue de l’hôte)')));
      const ol = elt('ol', 'bc-carte');
      tresors.forEach((x) => {
        const li = elt('li', x.trouve ? 'trouve' : x.bloque ? 'bloque' : '');
        li.append(elt('b', '', `${x.trouve ? '✅' : x.bloque ? '🔒' : '🔎'} ${x.titre}`));
        if (x.bloque) li.append(elt('span', '', _t('Trouve d’abord le trésor précédent.')));
        else { if (x.indice) li.append(elt('span', 'bc-indice', `« ${x.indice} »`)); li.append(elt('span', 'bc-ou', lieuTexte(x.lieu))); }
        const c = coffres.find((y) => y.id === x.id);
        if (c && !x.bloque) { const go = elt('button', 'monde-bouton', x.trouve ? _t('Revoir') : _t('Y aller')); go.addEventListener('click', () => (x.trouve ? ouvrirCoffre(c) : allerCoffre(c))); li.append(go); }
        else if (!c && x.lieu.type === 'destination' && !x.bloque) li.append(elt('span', 'bc-ou', _t('(voyage jusque-là)')));
        ol.appendChild(li);
      });
      panneau.appendChild(ol); panneau.hidden = false;
    }
    bCarte.addEventListener('click', montrerCarte);
    async function formulaireCacher() {
      panneau.replaceChildren();
      const fermerP = elt('button', 'monde-fermer', '✕'); fermerP.addEventListener('click', () => { panneau.hidden = true; });
      panneau.append(fermerP, elt('div', 'bc-genre', _t('🗝️ Chasse au trésor')), elt('h3', '', _t('Cacher un trésor')));
      let info = { tresors: [], acces: [] };
      try { info = await (await fetch('/api/tresors', { cache: 'no-store' })).json(); } catch { /* */ }
      const f = elt('div', 'bc-form');
      const champ = (label, el) => { const l = elt('label', 'bc-champ', label); l.appendChild(el); f.appendChild(l); return el; };
      const titreT = champ(_t('Nom du trésor'), Object.assign(elt('input'), { maxLength: 80, placeholder: _t('ex. Notre premier voyage') }));
      const indice = champ(_t('Indice (sur sa carte)'), Object.assign(elt('input'), { maxLength: 400, placeholder: _t('ex. Là où le feu ne s’éteint jamais') }));
      const texte = champ(_t('Mot caché dans le coffre'), Object.assign(elt('textarea'), { maxLength: 4000, rows: 3 }));
      const fichier = champ(_t('Photo, vidéo ou son (reste sur ton ordi)'), Object.assign(elt('input'), { type: 'file', accept: 'image/*,video/*,audio/*' }));
      const ou = champ(_t('Où le cacher ?'), elt('select'));
      ou.append(new Option(_t('Sur la place du cerveau'), 'place:'));
      (monde.batiments || []).forEach((b) => { if (!ici) ou.append(new Option(_t('Près de : {0}', b.nom), `batiment:${b.p.r.nom}`)); });
      [...lieux.keys()].forEach((id) => ou.append(new Option(`${lieu(id).icone} ${lieu(id).nom}`, `destination:${id}`)));
      if (ici) ou.value = `destination:${lieuId}`;
      const ficheS = champ(_t('Une fiche à faire lire (facultatif)'), elt('select'));
      ficheS.append(new Option('—', '')); (d.neurones || []).slice(0, 400).forEach((n) => ficheS.append(new Option(n.titre, n.id)));
      const pour = elt('div', 'bc-pour'); f.appendChild(elt('p', 'bc-champ', _t('Pour qui ?')));
      const tous = elt('label', 'bc-case'); const xTous = Object.assign(elt('input'), { type: 'checkbox', checked: true }); tous.append(xTous, document.createTextNode(' ' + _t('Tout le monde qui visite')));
      pour.appendChild(tous);
      const cases = (info.acces || []).filter((x) => x.genre !== 'appareil').map((x) => { const l = elt('label', 'bc-case'); const c = Object.assign(elt('input'), { type: 'checkbox', value: x.id }); c.addEventListener('change', () => { if (c.checked) xTous.checked = false; }); l.append(c, document.createTextNode(' ' + x.nom)); pour.appendChild(l); return c; });
      if (!cases.length) pour.appendChild(elt('span', 'bc-ou', _t('Invite quelqu’un (📱 Appareils › Qui peut voir mon cerveau) pour lui cacher un trésor à lui seul.')));
      f.appendChild(pour);
      const ordre = champ(_t('Ordre (facultatif : 1, 2, 3… pour une chasse en étapes)'), Object.assign(elt('input'), { type: 'number', min: 1, max: 99 }));
      const ok = elt('button', 'monde-bouton bc-vert', _t('Cacher le trésor'));
      ok.addEventListener('click', async () => {
        const [type, cle] = ou.value.split(/:(.*)/s);
        const choisis = cases.filter((c) => c.checked).map((c) => c.value);
        const corps = { titre: titreT.value, indice: indice.value, texte: texte.value, fiche: ficheS.value, lieu: { type, cle },
          pour: xTous.checked || !choisis.length ? 'tous' : choisis, ordre: ordre.value ? Number(ordre.value) : 0 };
        ok.disabled = true;
        try {
          const r = await fetch('/api/tresors', { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(corps) });
          const t1 = await r.json(); if (!r.ok) throw new Error(t1.detail || r.status);
          const fi = fichier.files && fichier.files[0];
          if (fi) { const r2 = await fetch(`/api/tresors/${t1.id}/media?nom=${encodeURIComponent(fi.name)}`, { method: 'POST', headers: { 'X-S2B': '1' }, body: fi }); if (!r2.ok) throw new Error((await r2.json().catch(() => ({}))).detail || r2.status); }
          S().toast && S().toast(_t('🗝️ Trésor caché : {0}', t1.titre), '#5dd39e');
          ouvrir(null, lieuId);
        } catch (e) { S().toast && S().toast(String(e.message || e), '#ef5b5b'); ok.disabled = false; }
      });
      f.appendChild(ok);
      panneau.appendChild(f);
      // ceux déjà cachés : qui les a trouvés
      if ((info.tresors || []).length) {
        panneau.appendChild(elt('h4', '', _t('Déjà cachés')));
        const ul = elt('ul', 'bc-carte');
        info.tresors.forEach((x) => {
          const li = elt('li'); li.append(elt('b', '', `${x.ordre ? `${x.ordre}. ` : ''}${x.titre}`), elt('span', 'bc-ou', lieuTexte(x.lieu)),
            elt('span', '', x.trouves.length ? _t('Trouvé par : {0}', x.trouves.map((y) => y.nom).join(', ')) : _t('Pas encore trouvé')));
          const rt = elt('button', 'monde-bouton', _t('Retirer'));
          rt.addEventListener('click', async () => { if (!confirm(_t('Retirer « {0} » ? Sa photo ou vidéo est mise de côté, pas effacée.', x.titre))) return; await fetch(`/api/tresors/${x.id}/retirer`, { method: 'POST', headers: { 'X-S2B': '1' } }); ouvrir(null, lieuId); });
          li.append(rt); ul.appendChild(li);
        });
        panneau.appendChild(ul);
      }
      panneau.hidden = false;
    }
    bCacher.addEventListener('click', formulaireCacher);
    etat.voyagerVers = (id) => { const pt = portails.find((q) => q.lieu === id); if (pt) voyager(pt); };
    etat.resume = () => ({ lieu: monde.lieu || 'ile', portails: portails.map((q) => ({ lieu: q.lieu, x: q.x, z: q.z, n: q.n })), voyage: !!etat.voyage });
    function entrer(b) {
      const fiches = (b.fiches || (d.neurones || []).filter((n) => n.categorie === b.p.r.nom)).slice().sort((a, c) => String(c.date || '').localeCompare(String(a.date || '')));
      panneau.replaceChildren();
      const fermerP = elt('button', 'monde-fermer', '✕'); fermerP.addEventListener('click', () => { panneau.hidden = true; });
      panneau.append(fermerP, elt('div', 'bc-genre', NOMS_GENRES[b.genre] || ''), elt('h3', '', b.nom), elt('p', 'bc-sous', _t('{0} — chaque fenêtre allumée est l’une d’elles.', _tp(fiches.length, 'fiche'))));
      const ul = elt('ul', 'bc-fiches');
      fiches.slice(0, 200).forEach((f) => {
        const li = elt('li'); const bt = elt('button', '', f.titre); bt.title = f.resume || '';
        bt.addEventListener('click', () => { if (S().ouvrirFiche) S().ouvrirFiche(f.id); });
        li.append(bt); if (f.date) li.append(elt('span', 'bc-date', f.date));
        ul.appendChild(li);
      });
      panneau.appendChild(ul);
      const bMonde = elt('button', 'monde-bouton', _t('🌍 Monde détaillé de cette catégorie'));
      bMonde.addEventListener('click', () => { fermer(); window.dispatchEvent(new CustomEvent('s2b-monde', { detail: { categorie: b.p.r.nom } })); });
      panneau.appendChild(bMonde);
      panneau.hidden = false;
    }

    // --- souris, toucher, clavier
    const ray = new T.Raycaster(), souris = new T.Vector2();
    let glisse = null;
    canvas.addEventListener('pointerdown', (e) => { glisse = { x: e.clientX, y: e.clientY, a: etat.angle, h: etat.haut, bouge: false }; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', (e) => {
      if (!glisse) return;
      const dx = e.clientX - glisse.x, dy = e.clientY - glisse.y;
      if (Math.abs(dx) + Math.abs(dy) > 6) glisse.bouge = true;
      if (glisse.bouge) { etat.angle = glisse.a - dx * 0.006; etat.haut = Math.min(1.35, Math.max(0.18, glisse.h + dy * 0.004)); }
    });
    canvas.addEventListener('pointerup', (e) => {
      const g = glisse; glisse = null; if (!g || g.bouge) return;
      const r = canvas.getBoundingClientRect();
      souris.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(souris, camera);
      const touche = ray.intersectObjects(scene.children, true).find((h) => h.object.isInstancedMesh || h.object.isMesh);
      if (!touche) return;
      const p = touche.point;
      const cf = coffres.find((q) => Math.abs(p.x - q.x - 0.5) < 1.4 && Math.abs(p.z - q.z - 0.5) < 1.4 && p.y > q.y - 1);
      if (cf) { allerCoffre(cf); return; }
      const m = (monde.marqueurs || []).find((q) => Math.abs(p.x - q.x - 0.5) < 1.3 && Math.abs(p.z - q.z - 0.5) < 1.3 && p.y > q.y - 1.5);
      if (m) { if (S().ouvrirFiche) S().ouvrirFiche(m.fiche.id); return; }
      const pt = portails.find((q) => Math.abs(p.x - q.x - 0.5) < 4.5 && Math.abs(p.z - q.z - 0.5) < 4.5 && p.y > q.h - 1.5);
      if (pt) { allerPortail(pt); return; }
      const b = monde.batiments.find((x) => p.x >= x.x0 - 0.5 && p.x <= x.x1 + 1.5 && p.z >= x.z0 - 0.5 && p.z <= x.z1 + 1.5 && p.y > x.base + 0.5);
      if (b) allerA(b); else { etat.versBat = null; etat.cible = new T.Vector3(p.x, 0, p.z); panneau.hidden = true; }
    });
    canvas.addEventListener('wheel', (e) => { etat.dist = Math.min(80, Math.max(8, etat.dist * (e.deltaY > 0 ? 1.1 : 0.9))); e.preventDefault(); }, { passive: false });
    etat.clavier = (e) => {
      if (e.key === 'Escape') { if (!panneau.hidden) panneau.hidden = true; else fermer(); e.stopPropagation(); return; }
      if (e.target && /INPUT|TEXTAREA/.test(e.target.tagName)) return;
      const k = e.key.toLowerCase();
      if (['arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'w', 'a', 's', 'd', 'z', 'q'].includes(k)) { (e.type === 'keydown' ? etat.touches.add(k) : etat.touches.delete(k)); e.preventDefault(); }
    };
    addEventListener('keydown', etat.clavier, true); addEventListener('keyup', etat.clavier, true);
    bX.addEventListener('click', () => fermer());
    bPlein.addEventListener('click', () => { if (window.S2BPleinEcran) window.S2BPleinEcran(true); });
    bJour.addEventListener('click', () => { etat.auto = false; etat.heure = etat.heure > 0.25 && etat.heure < 0.75 ? 0.9 : 0.35; });

    // --- la boucle
    const vecteur = new T.Vector3(), haut = new T.Vector3(0, 1, 0);
    function boucle(t) {
      etat.boucle = requestAnimationFrame(boucle);
      if (document.hidden) return;
      const dt = Math.min(0.05, (t - etat.temps) / 1000); etat.temps = t;
      const s = (t - etat.debut) / 1000;
      // construction : chaque bâtiment monte du sol, l'un après l'autre
      bats.forEach((g) => { const k = Math.min(1, Math.max(0, (s - g.userData.debut) / 1.4)); const e = 1 - Math.pow(1 - k, 3); g.position.y = -(g.userData.b.sommet - g.userData.b.base + 8) * (1 - e); });
      // jour et nuit (un cycle en 6 minutes)
      if (etat.auto) etat.heure = (etat.heure + dt / 360) % 1;
      const a = etat.heure * Math.PI * 2, jour = Math.max(0, Math.sin(a));
      soleil.position.set(Math.cos(a) * 80 + monde.C, Math.sin(a) * 90, 30 + monde.C); soleil.target.position.set(monde.C, 0, monde.C);
      soleil.intensity = 0.15 + jour * 1.05; hemi.intensity = 0.25 + jour * 0.75;
      const c = new T.Color('#0b1030').lerp(new T.Color('#8ec9ff'), Math.min(1, jour * 1.6));
      if (jour < 0.25 && jour > 0) c.lerp(new T.Color('#ff9a5a'), (0.25 - jour) * 1.6);
      if (!monde.ciel) { scene.background.copy(c); scene.fog.color.copy(c); etoiles.material.opacity = Math.max(0, 0.9 - jour * 3); }
      else { soleil.intensity = 1.0; hemi.intensity = monde.lieu === 'ocean' ? 0.55 : 0.85; }
      etoiles.position.set(monde.C, 0, monde.C);
      lumieres.forEach((l, i) => { l.intensity = (1 - Math.min(1, jour * 2.5)) * (1.6 + Math.sin(s * 9 + i) * 0.25); });
      // eau qui ondule
      const eau = tx('eau'); eau.offset.set(Math.sin(s * 0.4) * 0.06, s * 0.03);
      // feu et fumée
      particules.forEach((m) => {
        const u = m.userData, k = (u.k + s * (u.feu ? 1.2 : 0.25)) % 1;
        if (u.feu) { m.position.set(u.base[0] + 0.5 + Math.sin(k * 20 + u.k * 9) * 0.12, u.base[1] + 0.1 + k * 1.1, u.base[2] + 0.5 + Math.cos(k * 17) * 0.12); m.scale.setScalar(1.2 - k); m.material.color.setHSL(0.08 - k * 0.07, 1, 0.55); }
        else { m.position.set(u.base[0] + 0.5 + k * 1.2, u.base[1] + k * 5, u.base[2] + 0.5 + Math.sin(k * 6) * 0.4); m.scale.setScalar(0.6 + k * 1.4); m.material.opacity = 0.55 * (1 - k); }
      });
      // déplacement : flèches/ZQSD (relatif à la caméra) ou vers la cible
      let dx = 0, dz = 0; const T2 = etat.touches;
      if (T2.has('arrowup') || T2.has('w') || T2.has('z')) dz -= 1;
      if (T2.has('arrowdown') || T2.has('s')) dz += 1;
      if (T2.has('arrowleft') || T2.has('a') || T2.has('q')) dx -= 1;
      if (T2.has('arrowright') || T2.has('d')) dx += 1;
      let marche = false;
      if (etat.voyage) { dx = 0; dz = 0; etat.cible = null; }
      if (dx || dz) {
        etat.cible = null; etat.versBat = null; etat.versPortail = null; etat.versCoffre = null;
        const ca = Math.cos(etat.angle), sa = Math.sin(etat.angle);
        vecteur.set(dx * ca + dz * sa, 0, -dx * sa + dz * ca).normalize();
        marche = true;
      } else if (etat.cible) {
        vecteur.set(etat.cible.x - perso.position.x, 0, etat.cible.z - perso.position.z);
        if (vecteur.length() < 0.35) { const b = etat.versBat, pt = etat.versPortail, cf = etat.versCoffre; etat.cible = null; etat.versBat = null; etat.versPortail = null; etat.versCoffre = null; if (b) entrer(b); if (pt) voyager(pt); if (cf) ouvrirCoffre(cf); }
        else { vecteur.normalize(); marche = true; }
      }
      if (marche) {
        const v = 5.2 * dt, nx = perso.position.x + vecteur.x * v, nz = perso.position.z + vecteur.z * v;
        const hy = hauteurSol(nx, nz);
        if (hy <= 0.01 && monde.lieu) etat.bloque = (etat.bloque || 0) + dt;  // pas de chute dans le vide
        else if (hy - perso.position.y < 2.3) { perso.position.x = nx; perso.position.z = nz; etat.bloque = 0; }  // il saute les marches
        else etat.bloque = (etat.bloque || 0) + dt;
        if (etat.bloque > 1.2 && etat.versBat) { const b = etat.versBat; etat.cible = null; etat.versBat = null; etat.bloque = 0; entrer(b); }
        if (etat.bloque > 1.2 && etat.versCoffre) { const cf = etat.versCoffre; etat.cible = null; etat.versCoffre = null; etat.bloque = 0; ouvrirCoffre(cf); }
        if (etat.bloque > 1.2 && etat.versPortail) { const pt = etat.versPortail; etat.cible = null; etat.versPortail = null; etat.bloque = 0; voyager(pt); }
        perso.rotation.y = Math.atan2(vecteur.x, vecteur.z);
      }
      perso.position.y += (hauteurSol(perso.position.x, perso.position.z) + (monde.legere && marche ? Math.abs(Math.sin(s * 4.5)) * 1.1 : 0) - perso.position.y) * Math.min(1, dt * (monde.legere ? 6 : 12));  // faible gravité : il bondit
      coffres.forEach((c, i) => {
        c.halo.intensity = (c.trouve ? 0.5 : 0.9) + Math.sin(s * 3 + i) * 0.35;
        if (c.saut != null) { const k = s - c.saut; c.grp.position.y = k < 0.8 ? Math.sin(k / 0.8 * Math.PI) * 1.2 : 0; }
      });
      for (let i = eclats.length - 1; i >= 0; i--) {
        const m = eclats[i], u = m.userData; u.vie -= dt; u.vy -= 9 * dt;
        m.position.x += u.vx * dt; m.position.y += u.vy * dt; m.position.z += u.vz * dt; m.rotation.x += dt * 6;
        if (u.vie <= 0) { scene.remove(m); eclats.splice(i, 1); }
      }
      if (etat.voyage) {
        const { pt } = etat.voyage, k = s - etat.voyage.t0, g = pt.grp;
        if (pt.genre === 'fusee') { g.position.y = k * k * 7; (etat.flammes || []).forEach((m) => { const q = (m.userData.k + k * 2.5) % 1; m.position.set(pt.x + 0.5 + Math.sin(q * 30) * 0.6, pt.h + g.position.y - q * 4, pt.z + 0.5 + Math.cos(q * 23) * 0.6); m.scale.setScalar(1.4 - q); }); }
        else if (pt.genre === 'sousmarin') { g.position.y = -k * 2.2; g.position.x = k * k * 1.5; }
        else if (pt.genre === 'montgolfiere') { g.position.y = k * k * 3.2; g.position.x = Math.sin(k) * 2; }
        else g.scale.setScalar(1 + Math.sin(k * 6) * 0.04 * k);
        perso.position.set(pt.x + 0.5, pt.h + 1 + g.position.y, pt.z + 0.5);
        if (k > 2.7 && !etat.voyage.fini) {
          etat.voyage.fini = true;
          const voile = elt('div', 'bc-voile'); z.appendChild(voile);
          setTimeout(() => { ouvrir(null, pt.lieu === 'ile' ? null : pt.lieu); }, 650);
        }
      }
      const u = perso.userData, w = marche ? Math.sin(s * 11) * 0.7 : 0;
      u.jg.rotation.x = w; u.jd.rotation.x = -w; u.bg.rotation.x = -w; u.bd.rotation.x = w;
      u.tete.rotation.y = marche ? 0 : Math.sin(s * 0.7) * 0.4;
      // caméra qui suit
      const vise = new T.Vector3(perso.position.x, perso.position.y + 1.5, perso.position.z);
      camera.position.set(vise.x + Math.sin(etat.angle) * etat.dist * Math.cos(etat.haut), vise.y + etat.dist * Math.sin(etat.haut), vise.z + Math.cos(etat.angle) * etat.dist * Math.cos(etat.haut));
      camera.lookAt(vise); camera.up.copy(haut);
      renderer.render(scene, camera);
      // étiquettes
      const W = z.clientWidth, H = z.clientHeight;
      etiq.forEach(({ e, v, b }) => {
        const p = v.clone().project(camera), loin = camera.position.distanceTo(v);
        const vis = !etat.voyage && p.z < 1 && Math.abs(p.x) < 1.1 && Math.abs(p.y) < 1.1 && loin < 160 && (b ? s > bats[monde.batiments.indexOf(b)].userData.debut + 1 : s > 1.5);
        e.style.display = vis ? '' : 'none';
        if (vis) { e.style.transform = `translate(-50%, -100%) translate(${(p.x + 1) / 2 * W}px, ${(1 - p.y) / 2 * H}px)`; e.style.opacity = String(Math.max(0.45, 1 - loin / 160)); }
      });
    }
    etat.boucle = requestAnimationFrame(boucle);
  }

  function fermer(silence) {
    const e = ouvert; if (!e) return;
    ouvert = null;
    cancelAnimationFrame(e.boucle);
    removeEventListener('keydown', e.clavier, true); removeEventListener('keyup', e.clavier, true); removeEventListener('resize', e.redim);
    try { e.renderer.dispose(); } catch { /* */ }
    e.z.remove();
    document.body.classList.remove('braincraft-ouvert');
    if (!silence) document.body.classList.remove('monde-ouvert');
  }

  addEventListener('s2b-braincraft', (e) => ouvrir(e.detail && e.detail.categorie));
  // visiteur invité (TASK-043) : ?braincraft=1 → on arrive sur l'île dès que le cerveau est chargé, avec un mot d'accueil
  if (new URLSearchParams(location.search).get('braincraft') === '1') {
    addEventListener('s2b-graphe', () => {
      setTimeout(() => {
        ouvrir();
        if (document.documentElement.hasAttribute('data-distant')) {
          fetch('/api/info', { cache: 'no-store' }).then((r) => r.json()).then((i) => {
            if (window.S2B && window.S2B.toast) window.S2B.toast(_t('🧱 Bienvenue dans le BrainCraft de {0} ! Clique sur un bâtiment pour y entrer et lire ses fiches.', i.appareil || ''), '#5dd39e');
          }).catch(() => { /* */ });
        }
        try { history.replaceState(null, '', '/'); } catch { /* */ }
      }, 400);
    }, { once: true });
  }
  const voyagerVers = (id) => { if (ouvert && ouvert.voyagerVers) ouvert.voyagerVers(id); };
  const resume = () => (ouvert && ouvert.resume ? ouvert.resume() : null);
  window.S2BBrainCraft = { ouvrir, fermer, genreDe, voyager: voyagerVers, resume, lieuxDe };
})();
