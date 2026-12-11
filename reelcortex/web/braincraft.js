/* BrainCraft (TASK-039, TASK-049) : le sol 3D des planètes de l'Atlas, en monde à blocs.
 * Dans l'Atlas, une étoile (catégorie) › une planète (sous-catégorie) › « Descendre au sol » : une île de blocs pour
 * ces fiches seulement. Au centre, une place; autour, un bâtiment par groupe de fiches (par sous-catégorie ou par
 * genre), dans le style du sujet (rondins et feu de camp pour le camping, pilotis pour la pêche, briques et cheminée
 * pour la cuisine, pierre et néons pour la cybersécurité, verre pour l'IA…). On entre par la porte : dedans, vue à
 * la première personne, les murs sont des étagères et chaque livre est une fiche (E ou clic pour la lire).
 * Marche (clic au sol, flèches ou ZQSD/WASD), saut (Espace), jour et nuit, eau, feu, fumée. Seules les faces
 * visibles des blocs sont dessinées; 3 lumières au plus; la résolution s'adapte si ça rame.
 * Textures pixel 16×16 dessinées en code : aucun élément d'un jeu existant (ni texture, ni personnage, ni nom).
 */
(() => {
  'use strict';
  const L = window.CerveauLibs;
  if (!L || !L.THREE) return;
  const T = L.THREE;
  const S = () => window.S2B || {};
  const elt = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };

  // Un trajet de marche en cases cardinales. L'altitude fait partie de l'état :
  // un même (x,z) peut être un sol ou un pont. Aucun raccourci diagonal sur les coins.
  function tracerRoute(depart, pas, arrive, limite = 8192) {
    const x0 = Math.floor(depart.x) + 0.5, z0 = Math.floor(depart.z) + 0.5;
    const premier = { x: x0, z: z0, y: depart.y, parent: null };
    const cle = (x, y, z) => [x, y, z].join(',');
    const vus = new Set([cle(x0, depart.y, z0)]);
    const file = [premier];
    for (let i = 0; i < file.length && i < limite; i++) {
      const n = file[i];
      if (arrive(n.x, n.z, n.y)) {
        const suite = [];
        for (let p = n; p; p = p.parent) suite.push({ x: p.x, z: p.z, y: p.y });
        return suite.reverse();
      }
      for (const [dx, dz] of [[1, 0], [0, 1], [-1, 0], [0, -1]]) {
        const x = n.x + dx, z = n.z + dz, y = pas(x, z, n);
        if (y === null) continue;
        const k = cle(x, y, z);
        if (!vus.has(k)) { vus.add(k); file.push({ x, z, y, parent: n }); }
      }
    }
    return null;
  }

  // Planificateur et mouvement relisent le même sol de blocs; le trajet ne saute pas des marches.
  function pasRoute(monde, solSous, place, x, z, n) {
    if (x < 1.5 || z < 1.5 || x > monde.W - 1.5 || z > monde.W - 1.5) return null;
    const y = solSous(x, z, n.y);
    if (y <= 0.01 || Math.abs(y - n.y) > 1.05 || !place(x, z, Math.max(y, n.y))) return null;
    return y;
  }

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
    const t = new T.CanvasTexture(c); t.magFilter = T.NearestFilter; t.minFilter = T.NearestMipmapLinearFilter; t.generateMipmaps = true;
    if (T.SRGBColorSpace) t.colorSpace = T.SRGBColorSpace;
    TEX[nom] = t; return t;
  }
  let texLueur = null;
  function lueur() {  // dégradé rond : la lueur des coffres (sans vraie lumière)
    if (texLueur) return texLueur;
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'), d = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    d.addColorStop(0, 'rgba(255,255,255,1)'); d.addColorStop(0.35, 'rgba(255,255,255,.35)'); d.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = d; g.fillRect(0, 0, 64, 64);
    texLueur = new T.CanvasTexture(c); return texLueur;
  }
  const tache = (g, r, couleurs, n = 256) => { for (let i = 0; i < n; i++) { g.fillStyle = couleurs[Math.floor(r() * couleurs.length)]; g.fillRect(i % 16, Math.floor(i / 16), 1, 1); } };
  const DESSINS = {
    feuilles_savoir: (g, r) => {
      for (let i = 0; i < 256; i++) { const v = r(); g.fillStyle = v < 0.12 ? 'rgba(0,0,0,0)' : v < 0.2 ? '#bdf5d8' : ['#2f8f6a', '#287d5c', '#36a077', '#1f6b4f'][Math.floor(r() * 4)]; g.fillRect(i % 16, Math.floor(i / 16), 1, 1); }
    },
    fruit: (g) => { const d = g.createRadialGradient(6, 6, 1, 8, 8, 9); d.addColorStop(0, '#ffffff'); d.addColorStop(0.45, '#e8e8e8'); d.addColorStop(1, '#9a9a9a'); g.fillStyle = d; g.fillRect(0, 0, 16, 16); },
    livres: (g, r) => {  // étagère : cadre de bois, deux rangées de dos de livres
      g.fillStyle = '#6b4a2e'; g.fillRect(0, 0, 16, 16);
      for (const y0 of [1, 9]) for (let x = 1; x < 15;) {
        const w = 1 + Math.floor(r() * 2), h = 5 + Math.floor(r() * 2);
        g.fillStyle = ['#a33b32', '#2f5d9c', '#3f8a4a', '#c9a43a', '#7a3f8f', '#d9d2c0', '#1f6f73'][Math.floor(r() * 7)];
        g.fillRect(x, y0 + 6 - h, w, h); g.fillStyle = 'rgba(255,255,255,.25)'; g.fillRect(x, y0 + 7 - h, w, 1); x += w;
      }
      g.fillStyle = '#4b3320'; g.fillRect(0, 7, 16, 1); g.fillRect(0, 15, 16, 1);
    },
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
    nuage: 'nuage', balise: 'balise', feuilles_savoir: 'feuilles_savoir', blanc: 'blanc', rouge: 'rouge', jaune: 'jaune', flamme: 'flamme',
    coffre: ['coffre', 'coffre', 'coffre_haut', 'coffre_haut', 'coffre', 'coffre'],
  };
  const TRANSPARENTS = new Set(['eau', 'verre', 'feuilles', 'feuilles_rouges', 'feuilles_savoir', 'algue']);
  const LUMINEUX = new Set(['fenetre', 'lanterne', 'neon', 'coeur', 'balise', 'flamme']);
  const matCache = {};
  function materiaux(type) {
    if (matCache[type]) return matCache[type];
    if (type.startsWith('fruit|')) {  // fruit de l'arbre : la couleur de sa catégorie, lumineux
      const m = new T.MeshBasicMaterial({ map: tx('fruit'), color: type.slice(6) });
      matCache[type] = Array(6).fill(m); return matCache[type];
    }
    let faces;
    if (type.startsWith('livres|')) {  // « livres|face|mur » : les livres sur la face intérieure, le mur ailleurs
      const [, f, mur] = type.split('|'), dehors = BLOCS[mur] && !TRANSPARENTS.has(mur) ? BLOCS[mur] : 'planches';
      faces = Array.isArray(dehors) ? dehors.slice() : Array(6).fill(dehors); faces[Number(f)] = 'livres';
    } else faces = Array.isArray(BLOCS[type]) ? BLOCS[type] : Array(6).fill(BLOCS[type]);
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
    { id: 'ocean', nom: _t('Fonds marins'), icone: '🌊', vehicule: 'sousmarin', mots: /oc[ée]an|plong[ée]e|scuba|requin|shark|corail|coral|sous-marin|submarine|baleine|whale|poisson|fish|\bmer\b|\bsea\b|\bmarine?s?\b|\bmarins?\b/ },  // mots entiers : « hammer » ou « marinade » ne mènent pas sous l'eau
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
    const W = regions.length <= 3 ? 72 : regions.length <= 8 ? 92 : 112, C = W / 2, M = new Monde();  // l'île grandit avec ses bâtiments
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
      const a = (i / n) * Math.PI * 2 + 0.3, rayon = anneau ? 40 : Math.min(27, C - 16);
      const x = Math.round(C + Math.cos(a) * rayon), z = Math.round(C + Math.sin(a) * rayon);
      const bat = (donnees.batiments || {})[r.nom];  // recette de l'IA (charte, TASK-047)
      return { r, genre: (bat && bat.genre) || r.genre || genreDe(r.nom), x, z, a, bat };
    });
    parcelles.forEach((p) => { const hp = Math.max(niveauEau + 2, Math.min(9, Math.round(H(p.x, p.z)))); p.h = hp; plat(p.x - 8, p.z - 8, p.x + 8, p.z + 8, hp); });  // assez large pour le décor devant la porte (rien ne flotte)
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
    // place : dalles, et l'arbre de la connaissance (un fruit par catégorie du cerveau, TASK-050)
    for (let x = C - 6; x <= C + 6; x++) for (let z = C - 6; z <= C + 6; z++) M.pose(x, hc, z, (x + z) % 2 ? 'pierre_taillee' : 'gravier');
    const fruits = arbreSavoir(M, C, hc, donnees.arbre || [], donnees.ici);
    [[-5, -5], [5, -5], [-5, 5], [5, 5]].forEach(([dx, dz]) => { M.pose(C + dx, hc + 1, C + dz, 'rondin', 'centre'); M.pose(C + dx, hc + 2, C + dz, 'lanterne', 'centre'); });

    const anims = [], batiments = [];
    parcelles.forEach((p) => batiments.push(p.r.lieu && p.r.lieu.dehors ? construireDehors(M, p, alea, anims) : construireBatiment(M, p, alea, anims, H, niveauEau)));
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
    return { M, W, C, H, niveauEau, parcelles, batiments, anims, hc, portails, coffres, fruits };
  }

  // L'arbre de la connaissance : l'arbre lilas du centre (socle de pierre, ramure de blocs mauve et blanc, comme
  // avant), et sur sa ramure un fruit par catégorie du cerveau (sa couleur). Un fruit ouvre un portail vers son monde.
  function arbreSavoir(M, C, hc, categories, ici) {
    for (let y = hc + 1; y <= hc + 3; y++) for (let x = C - 1; x <= C + 1; x++) for (let z = C - 1; z <= C + 1; z++) M.pose(x, y, z, y === hc + 3 && (x !== C || z !== C) ? null : 'pierre_taillee', 'arbre');
    const cy = hc + 6.2;
    for (let x = C - 4; x <= C + 4; x++) for (let y = hc + 4; y <= hc + 9; y++) for (let z = C - 4; z <= C + 4; z++) {
      const e = ((x - C) / 4.2) ** 2 + ((y - cy) / 2.6) ** 2 + ((z - C) / 3.6) ** 2;
      if (e <= 1) M.pose(x, y, z, 'coeur', 'arbre');
    }
    const liste = categories.filter((r) => r.fiches > 0).slice(0, 24), pris = new Set();
    return liste.map((r, i) => {  // posés contre la ramure, répartis par la spirale dorée (dessus et côtés)
      const y0 = 1 - ((i + 0.5) / liste.length) * 1.5, rr = Math.sqrt(Math.max(0, 1 - y0 * y0)), a = i * 2.39996;
      let x = Math.round(C + Math.cos(a) * rr * 4.9), y = Math.round(cy + y0 * 3.1), z = Math.round(C + Math.sin(a) * rr * 4.4);
      while (M.a(x, y, z) === 'coeur' || pris.has(`${x},${y},${z}`)) y++;  // juste au-dessus de la ramure, jamais dedans
      pris.add(`${x},${y},${z}`);
      const couleur = /^#[0-9a-f]{6}$/i.test(r.couleur || '') ? r.couleur.toLowerCase() : '#9b7bff';
      M.pose(x, y, z, `fruit|${couleur}`, 'arbre');
      return { x, y, z, categorie: r.nom, nom: r.libelle || r.nom, couleur, fiches: r.fiches, ici: r.nom === ici };
    });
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

  // Un site dehors (camping, pêche, jardin) : clôture basse, arche d'entrée tournée vers l'arbre, et dedans ce qui fait
  // le sujet (tente et feu de camp; étang, quai et chaloupe; rangs de potager et compost). Passer l'arche = entrer.
  function construireDehors(M, p, alea, anims) {
    const g = `bat:${p.r.nom}`, { x: cx, z: cz, h: base } = p, R0 = 6;
    const x0 = cx - R0, x1 = cx + R0, z0 = cz - R0, z1 = cz + R0;
    const vers = Math.abs(Math.cos(p.a)) > Math.abs(Math.sin(p.a)) ? (Math.cos(p.a) > 0 ? '-x' : '+x') : (Math.sin(p.a) > 0 ? '-z' : '+z');
    const porte = { '-x': [x0, cz], '+x': [x1, cz], '-z': [cx, z0], '+z': [cx, z1] }[vers];
    const dir = { '-x': [-1, 0], '+x': [1, 0], '-z': [0, -1], '+z': [0, 1] }[vers];
    const loc = (k, c) => [cx - dir[0] * k + (dir[1] ? c : 0), cz - dir[1] * k + (dir[0] ? c : 0)];  // k : vers le fond, c : de côté
    const sol = p.genre === 'potager' ? 'herbe' : 'herbe';
    for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
      M.pose(x, base, z, sol); for (let y = base + 1; y <= base + 6; y++) M.pose(x, y, z, null);  // le sol reste du sol (il ne monte pas)
      const bord = x === x0 || x === x1 || z === z0 || z === z1, coin = (x === x0 || x === x1) && (z === z0 || z === z1);
      const pres = Math.abs(x - porte[0]) + Math.abs(z - porte[1]) <= 1;
      if (bord && !pres) M.pose(x, base + 1, z, coin || (x + z) % 3 === 0 ? 'rondin' : 'planches', g);  // clôture
    }
    // l'arche d'entrée, deux lanternes
    const cote = (c) => [porte[0] + (dir[1] ? c : 0), porte[1] + (dir[0] ? c : 0)];
    [-2, 2].forEach((c) => { const [x, z] = cote(c); for (let y = base + 1; y <= base + 4; y++) M.pose(x, y, z, 'rondin', g); M.pose(x, base + 5, z, 'lanterne', g); });
    for (let c = -2; c <= 2; c++) { const [x, z] = cote(c); M.pose(x, base + 4, z, 'planches_sombres', g); }
    const lumiere = [[cote(-2)[0], base + 5, cote(-2)[1]], [cote(2)[0], base + 5, cote(2)[1]]];
    const pose = (k, c, y, type) => { const [x, z] = loc(k, c); M.pose(x, base + y, z, type, y <= 0 ? 'sol' : g); };
    if (p.genre === 'camp') {
      for (let k = 0; k < 3; k++) for (let j = -2 + k; j <= 2 - k; j++) pose(3, j, 1 + k, 'laine');  // tente
      pose(4, 0, 1, 'laine'); pose(4, 0, 2, 'laine');
      [[0, 1], [0, -1], [1, 0], [-1, 0]].forEach(([a, b]) => pose(-1 + a, b, 1, 'pierre'));  // feu de camp
      const [fx, fz] = loc(-1, 0); anims.push({ genre: 'feu', pos: [fx, base + 1, fz] }); lumiere.unshift([fx, base + 1, fz]);
      [-3, 3].forEach((c) => { pose(-1, c, 1, 'rondin'); pose(0, c, 1, 'rondin'); });  // bancs
      for (let c = -4; c <= -3; c++) for (let y = 1; y <= 2; y++) pose(4, c, y, 'rondin');  // corde de bois
      arbre(M, ...loc(4, 4).slice(0, 1), base + 1, loc(4, 4)[1], alea);
    } else if (p.genre === 'quai') {
      for (let k = 1; k <= 5; k++) for (let c = -5; c <= 5; c++) { pose(k, c, 0, 'eau'); pose(k, c, -1, 'eau'); pose(k, c, -2, 'sable'); }  // l'étang
      for (let k = 1; k <= 4; k++) pose(k, 0, 0, 'planches');  // le quai
      pose(4, 1, 1, 'rondin'); pose(4, -1, 1, 'rondin');
      [[2, 3], [3, 3], [2, 4], [3, 4]].forEach(([k, c]) => pose(k, c, 0, 'planches_sombres'));  // la chaloupe
      pose(2, 3, 1, 'planches_sombres'); pose(3, 4, 1, 'planches_sombres');
      [[0, 1], [0, -1], [1, 0], [-1, 0]].forEach(([a, b]) => pose(-3 + a, -3 + b, 1, 'pierre'));
      const [fx, fz] = loc(-3, -3); anims.push({ genre: 'feu', pos: [fx, base + 1, fz] }); lumiere.unshift([fx, base + 1, fz]);
    } else {  // potager
      for (let k = -2; k <= 4; k += 2) for (let c = -4; c <= 4; c++) { pose(k, c, 0, 'terre'); if (c % 2) pose(k, c, 1, alea() < 0.5 ? 'feuilles' : 'feuilles_rouges'); }
      for (let y = 1; y <= 2; y++) for (let c = 3; c <= 4; c++) pose(-4, c, y, 'planches');  // compost
    }
    return { p, g, x0, z0, x1, z1, cx, cz, base, sommet: base + 5, porte: [porte[0] + dir[0] * 2, porte[1] + dir[1] * 2], lumiere,
      nom: p.r.libelle || p.r.nom, genre: p.genre, livres: [], fiches: null, lieu: p.r.lieu, dehors: true };
  }

  // un bâtiment par catégorie : sa taille suit le nombre de fiches; une fenêtre allumée par fiche
  function construireBatiment(M, p, alea, anims, H, niveauEau) {
    const n = p.r.fiches, g = `bat:${p.r.nom}`, aLivres = Array.isArray(p.r.liste);
    const etages = Math.min(4, 1 + Math.floor(n / 14));
    // avec des livres : assez de place dans les murs (2 rangées, porte exclue) pour toutes ses fiches
    const larg = p.r.lieu ? 11 : aLivres ? [7, 9, 11].find((l) => 2 * (4 * (l - 2) - 1) >= n) || 11 : Math.min(9, 5 + Math.floor(n / 20) * 2);  // une vraie pièce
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
    const livres = [];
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
        // fenêtres : une par fiche, à hauteur d'yeux de chaque étage (au-dessus des étagères s'il y a des livres)
        if (!coin && etage === (aLivres ? 2 : 1) && fenetres < n && ((x + z) % 2 === 0)) { type = 'fenetre'; fenetres++; }
        if (x === porte[0] && z === porte[1] && y <= base + 2) type = null;
        M.pose(x, y, z, type, g);
      }
    }
    if (aLivres) {  // un livre par fiche, tourné vers l'intérieur : d'abord le mur du fond, à hauteur d'yeux
      const places = [], fond = { '-x': (x) => x === x1, '+x': (x) => x === x0, '-z': (x, z) => z === z1, '+z': (x, z) => z === z0 }[vers];
      const murPorte = { '-x': (x) => x === x0, '+x': (x) => x === x1, '-z': (x, z) => z === z0, '+z': (x, z) => z === z1 }[vers];
      for (const y of [base + 2, base + 1]) for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
        const bord = x === x0 || x === x1 || z === z0 || z === z1, coin = (x === x0 || x === x1) && (z === z0 || z === z1);
        if (!bord || coin || (x === porte[0] && z === porte[1])) continue;
        // le mur du fond d'abord (en partant du milieu), puis les côtés, puis le mur de la porte
        const rang = fond(x, z) ? 0 : murPorte(x, z) ? 2 : 1;
        places.push({ x, y, z, rang, ecart: Math.abs(x - cx) + Math.abs(z - cz) });
      }
      places.sort((a, b) => (a.rang - b.rang) || (b.y - a.y) || (a.ecart - b.ecart));
      places.slice(0, n).forEach(({ x, y, z }, i) => {
        const face = x === x0 ? 0 : x === x1 ? 1 : z === z0 ? 4 : 5;
        M.pose(x, y, z, `livres|${face}|${style.mur}`, g);
        livres.push({ x, y, z, face, fiche: p.r.liste[i] });
      });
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
    if (aLivres) lumiere.unshift([cx, base + 3, cz]);  // une lampe dedans, pour lire le soir
    return { p, g, x0, z0, x1, z1, cx, cz, base, sommet, porte: devant(2), lumiere: lumiere.filter(Boolean), nom: p.r.libelle || p.r.nom, genre: p.genre,
      livres, fiches: aLivres ? p.r.liste : null, lieu: p.r.lieu || null };
  }

  // ------------------------------------------------------------------ du monde aux maillages (faces visibles seulement)
  // Une face n'est dessinée que si rien ne la couvre : entre deux blocs collés, rien. Une face est cachée par un bloc
  // du même maillage, ou du sol (immobile). Le sol, lui, ne se cache pas derrière un bâtiment (qui monte du sol).
  // Faces dans l'ordre des textures : [+x, -x, +y, -y, +z, -z]; coins dans le sens trigonométrique vus de dehors.
  const FACES = [
    { d: [1, 0, 0], o: [1, 0, 1], u: [0, 0, -1], v: [0, 1, 0] }, { d: [-1, 0, 0], o: [0, 0, 0], u: [0, 0, 1], v: [0, 1, 0] },
    { d: [0, 1, 0], o: [0, 1, 1], u: [1, 0, 0], v: [0, 0, -1] }, { d: [0, -1, 0], o: [0, 0, 0], u: [1, 0, 0], v: [0, 0, 1] },
    { d: [0, 0, 1], o: [0, 0, 1], u: [1, 0, 0], v: [0, 1, 0] }, { d: [0, 0, -1], o: [1, 0, 0], u: [-1, 0, 0], v: [0, 1, 0] },
  ];
  const dansSol = (v) => !v.groupe.startsWith('bat:') && !v.groupe.startsWith('veh:') && !v.groupe.startsWith('tre:') && !v.groupe.startsWith('int:');
  function maillages(M, groupe, tous) {
    const dedans = (v) => (tous ? dansSol(v) : v.groupe === groupe);
    const parType = new Map();  // type → 6 listes de faces
    for (const v of M.b.values()) {
      if (!dedans(v)) continue;
      const { x, y, z, type } = v;
      let faces = null;
      for (let f = 0; f < 6; f++) {
        const [dx, dy, dz] = FACES[f].d, w = M.b.get(M.cle(x + dx, y + dy, z + dz));
        if (w && M.couvre(x + dx, y + dy, z + dz, type) && (dedans(w) || dansSol(w))) continue;
        if (!faces) { faces = parType.get(type); if (!faces) { faces = [[], [], [], [], [], []]; parType.set(type, faces); } }
        faces[f].push(x, y, z);
      }
    }
    const grp = new T.Group();
    for (const [type, faces] of parType) {
      const n = faces.reduce((s, l) => s + l.length / 3, 0);
      const pos = new Float32Array(n * 12), nor = new Float32Array(n * 12), uv = new Float32Array(n * 8);
      const idx = n * 4 > 65535 ? new Uint32Array(n * 6) : new Uint16Array(n * 6);
      const geo = new T.BufferGeometry();
      let q = 0;
      faces.forEach((liste, f) => {
        const F = FACES[f], debut = q;
        for (let i = 0; i < liste.length; i += 3, q++) {
          const x = liste[i] + F.o[0], y = liste[i + 1] + F.o[1], z = liste[i + 2] + F.o[2];
          const coins = [[x, y, z], [x + F.u[0], y + F.u[1], z + F.u[2]], [x + F.u[0] + F.v[0], y + F.u[1] + F.v[1], z + F.u[2] + F.v[2]], [x + F.v[0], y + F.v[1], z + F.v[2]]];
          coins.forEach((c, k) => { pos.set(c, (q * 4 + k) * 3); nor.set(F.d, (q * 4 + k) * 3); });
          uv.set([0, 0, 1, 0, 1, 1, 0, 1], q * 8);
          idx.set([q * 4, q * 4 + 1, q * 4 + 2, q * 4, q * 4 + 2, q * 4 + 3], q * 6);
        }
        if (q > debut) geo.addGroup(debut * 6, (q - debut) * 6, f);
      });
      geo.setAttribute('position', new T.BufferAttribute(pos, 3)); geo.setAttribute('normal', new T.BufferAttribute(nor, 3));
      geo.setAttribute('uv', new T.BufferAttribute(uv, 2)); geo.setIndex(new T.BufferAttribute(idx, 1));
      geo.computeBoundingSphere();
      const m = new T.Mesh(geo, materiaux(type));
      m.userData.bloc = type;
      if (type === 'eau') { m.position.y = -0.12; m.renderOrder = 2; }
      if (TRANSPARENTS.has(type)) m.renderOrder = 2;
      grp.add(m);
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
  // ------------------------------------------------------------------ le sol d'une planète : un bâtiment par groupe de fiches
  // Les fiches se rangent par sous-catégorie (s'il y en a plusieurs), sinon par genre (recettes, techniques…);
  // 16 bâtiments au plus, 50 livres chacun au plus.
  const NOMS_TYPES = { recette: _t('Recettes'), technique: _t('Techniques'), outil: _t('Outils'), tutoriel: _t('Tutoriels'),
    info: _t('Infos'), information: _t('Infos'), element_ia: _t('IA'), astuce: _t('Astuces') };
  // le lieu BrainCraft de chaque type de monde (mondes.py) : dedans, une bâtisse; dehors, un site clôturé
  const GENRE_DU_TYPE = { cuisine: 'cuisine', gym: 'arene', serveurs: 'cyber', labo: 'labo', atelier: 'atelier', bureau: 'maison',
    bibliotheque: 'maison', studio: 'maison', jardin: 'potager', foret: 'camp', peche: 'quai' };
  function groupesDe(fiches) {
    const sous = new Set(fiches.map((f) => f.sous_categorie).filter(Boolean));
    const cle = sous.size > 1 ? (f) => f.sous_categorie || _t('Autres') : (f) => NOMS_TYPES[f.type] || _t('Fiches');
    const par = new Map();
    fiches.forEach((f) => { const k = cle(f); if (!par.has(k)) par.set(k, []); par.get(k).push(f); });
    const taille = Math.max(12, Math.min(50, Math.ceil(fiches.length / 16)));
    let groupes = [];
    [...par.entries()].sort((a, b) => b[1].length - a[1].length).forEach(([nom, liste]) => {
      const n = Math.ceil(liste.length / taille);
      for (let i = 0; i < n; i++) groupes.push({ nom: n > 1 ? `${nom} (${i + 1})` : nom, liste: liste.slice(i * taille, (i + 1) * taille) });
    });
    if (groupes.length > 16) groupes = groupes.slice(0, 15).concat([{ nom: _t('Autres'), liste: groupes.slice(15).flatMap((g) => g.liste).slice(0, 50) }]);
    return groupes.map((g, i) => ({ nom: `grp:${i}`, libelle: g.nom, fiches: g.liste.length, liste: g.liste }));
  }

  let dernierSol = null;
  let arrivee = null;  // couleur du portail emprunté (effet d'arrivée)  // le sol d'où l'on est parti : on y revient d'une destination, puis vers l'Atlas
  // o : { titre, categorie, fiches, couleur, ouvrirFiche, retour } — appelé par l'Atlas (descente au sol)
  function ouvrirSol(o) { dernierSol = o; return ouvrir(null, null); }
  function fermerVisite(signal) {
    if (dernierSol?.visite?.signal === signal) dernierSol = null;
    if (ouvert?.visite?.signal === signal) {
      window.S2BMonde?.fermerVisite?.(signal);
      fermer();
    }
  }
  function quitter() {  // ✕ ou Échap : on remonte là d'où l'on vient (l'Atlas en orbite)
    const o = dernierSol; dernierSol = null; fermer();
    if (o && o.retour) o.retour();
  }

  async function ouvrir(categorie, lieuId) {
    let d = S().donnees ? S().donnees() : null;
    if (!d || !d.regions) { try { d = await (await fetch('/api/graphe')).json(); } catch { S().toast && S().toast(_t('BrainCraft indisponible')); return; } }
    if (categorie) {  // depuis le monde détaillé d'une catégorie : le sol de toute la catégorie
      const r = (d.regions || []).find((x) => x.nom === categorie);
      dernierSol = { titre: (r && (r.libelle || r.nom)) || categorie, categorie, couleur: r && r.couleur, fiches: (d.neurones || []).filter((n) => n.categorie === categorie) };
    }
    const sol = dernierSol;
    const visite = sol?.visite;
    if (visite?.signal.aborted) return false;
    if (!sol) { if (window.S2BAtlas) window.S2BAtlas.ouvrir(); return; }  // plus d'île du cerveau entier : on passe par l'Atlas
    if (!(sol.fiches || []).length) { S().toast && S().toast(_t('Pas encore de fiches ici.')); return; }
    const ouvrirFiche = (f) => (sol.ouvrirFiche ? sol.ouvrirFiche(f) : S().ouvrirFiche && S().ouvrirFiche(f.id));
    let recette = null;
    try {  // bâtiment imaginé par l'IA pour cette catégorie (recette appliquée par l'usager)
      const cat = await (await fetch('/api/mondes')).json();
      const c = (cat.categories || []).find((x) => x.categorie === sol.categorie && x.batiment); recette = c ? c.batiment : null;
    } catch { /* sans catalogue : les styles par défaut */ }
    let tresors = [];
    try { const rt = await fetch('/api/tresors/carte', { cache: 'no-store' }); if (rt.ok) tresors = (await rt.json()).tresors || []; } catch { /* sans trésors */ }
    // ici : coffres de la place, de cette catégorie, et des destinations de ces fiches
    tresors = tresors.filter((x) => x.lieu.type === 'place' || x.lieu.type === 'destination' || (x.lieu.type === 'batiment' && x.lieu.cle === sol.categorie));
    const lieux = lieuxDe(sol.fiches);
    const ici = lieuId && lieuId !== 'ile' && lieux.get(lieuId) ? lieu(lieuId) : null;
    const z = elt('div', 'bc-ecran');
    const canvas = elt('canvas', 'bc-canvas');
    const tete = elt('div', 'bc-tete');
    const titre = elt('div', 'bc-titre'); titre.append(elt('b', '', ici ? `${ici.icone} ${ici.nom}` : `🪐 ${(sol.chemin || [sol.titre]).join(' › ')}`), elt('span', '', ici
      ? _t('{0} ici : chaque balise lumineuse est une fiche; le poste les montre toutes. Le véhicule te ramène.', _tp(lieux.get(lieuId).length, 'fiche'))
      : _t('{0} rangées dans les étagères des bâtiments : entre par la porte et approche-toi d’un livre.', _tp(sol.fiches.length, 'fiche'))));
    const bJour = elt('button', 'monde-bouton', '🌗'); bJour.title = _t('Jour ou nuit');
    const bPlein = elt('button', 'monde-bouton', '⛶'); bPlein.title = _t('Plein écran : seulement le monde');
    const bX = elt('button', 'monde-fermer', '✕'); bX.title = sol.retour ? _t('Remonter en orbite (Échap)') : _t('Fermer (Échap)');
    const distant = document.documentElement.hasAttribute('data-distant');
    const bCarte = elt('button', 'monde-bouton', _t('🗺️ Carte au trésor ({0})', tresors.filter((x) => !x.trouve).length)); bCarte.hidden = !tresors.length;
    const bCacher = elt('button', 'monde-bouton', _t('🗝️ Cacher un trésor')); bCacher.hidden = distant || !sol.categorie;
    const bIle = elt('button', 'monde-bouton', _t('⬅ Retour : {0}', sol.titre)); bIle.hidden = !ici;
    bIle.addEventListener('click', () => ouvrir());
    // TASK-053 : chercher dans ce monde; le personnage va là où est la fiche (le lieu, puis le bon poste; ou le bon livre)
    const cherche = elt('div', 'bc-cherche');
    const champ = Object.assign(elt('input'), { type: 'search', placeholder: _t('🔎 Chercher ici…'), autocomplete: 'off', spellcheck: false });
    champ.setAttribute('aria-label', _t('Chercher dans ce monde'));
    const resultats = elt('ul', 'bc-resultats'); resultats.hidden = true;
    cherche.append(champ, resultats);
    tete.append(titre, cherche, bCarte, bCacher, bIle, bJour, bPlein, bX);
    const AIDE = _t('Clique un bâtiment pour y entrer · flèches ou ZQSD · Espace : sauter · glisse pour tourner · molette : zoom');
    const AIDE_DEDANS = _t('Approche-toi d’un livre : E (ou clic) pour le lire · glisse pour regarder · Échap pour sortir');
    const aide = elt('div', 'bc-aide', AIDE);
    const invite = elt('div', 'bc-invite'); invite.hidden = true;
    const panneau = elt('div', 'bc-panneau'); panneau.hidden = true;
    const etiquettes = elt('div', 'bc-etiquettes');
    z.append(canvas, etiquettes, tete, aide, invite, panneau);
    // TASK-050 : une catégorie = un lieu à son image (cuisine, gym, campement…); on y entre et on arrive dans son monde.
    // Sans catégorie (documents d'un lobe) : les maisons à livres de TASK-049.
    let md = null;
    if (sol.categorie && !lieuId) { try { const r = await fetch(`/api/monde?categorie=${encodeURIComponent(sol.categorie)}`); if (r.ok) md = await r.json(); } catch { /* sans monde */ } }
    if (visite?.signal.aborted) return false;
    let regions;
    if (md) {
      const sous = titre.querySelector('span');
      if (sous) sous.textContent = _t('{0} : entre dans « {1} » pour rejoindre son monde. L’arbre au centre ouvre des portails vers tes autres catégories.', _tp(sol.fiches.length, 'fiche'), md.nom);
      const type = md.decorType || md.type, dehors = !!md.ext;
      const genreLieu = dehors ? (type === 'peche' ? 'quai' : type === 'jardin' ? 'potager' : 'camp') : GENRE_DU_TYPE[type] || 'maison';
      regions = [{ nom: 'lieu', libelle: `${md.icone || ''} ${md.nom}`.trim(), fiches: sol.fiches.length, genre: genreLieu, lieu: { dehors, type } }];
    } else {
      regions = groupesDe(sol.fiches);
      const genre = genreDe(sol.categorie || sol.titre);
      regions.forEach((r) => { r.genre = genre; });
    }
    const monde = ici ? genererLieu(lieuId, Object.assign(lieux.get(lieuId).slice(), { tresors }))
      : generer({ regions, lieux, tresors, batiments: recette ? Object.fromEntries(regions.map((r) => [r.nom, recette])) : {}, arbre: d.regions || [], ici: sol.categorie });
    const renderer = new T.WebGLRenderer({ canvas, antialias: (devicePixelRatio || 1) < 1.5, powerPreference: 'high-performance' });
    const ratioMax = Math.min(devicePixelRatio || 1, 1.5);
    renderer.setPixelRatio(ratioMax);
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
      const halo = new T.Sprite(new T.SpriteMaterial({ map: lueur(), color: c.trouve ? '#7bd88f' : '#ffd24a', transparent: true, depthWrite: false, blending: T.AdditiveBlending }));
      halo.scale.setScalar(4); halo.position.set(c.x + 0.5, c.y + 1.2, c.z + 0.5); scene.add(halo);
      return { ...c, grp, halo };
    });
    const eclats = [];
    // lumières chaudes (feux, lanternes) : visibles la nuit
    // Chaque vraie lumière se calcule sur chaque pixel : 3 au plus, déplacées vers les lanternes les plus proches
    const spots = []; monde.batiments.forEach((b) => b.lumiere.forEach(([x, y, zz]) => spots.push([x + 0.5, y + 0.8, zz + 0.5])));
    const lumieres = spots.length ? [0, 1, 2].map(() => { const l = new T.PointLight('#ffb14a', 0, 16, 1.6); scene.add(l); return l; }) : [];
    let lumieresA = -1;
    const placerLumieres = (x, zz) => {
      const proches = spots.map((q) => [Math.hypot(q[0] - x, q[2] - zz), q]).sort((a, b) => a[0] - b[0]);
      lumieres.forEach((l, i) => { const q = proches[i]; l.visible = !!q; if (q) l.position.set(q[1][0], q[1][1], q[1][2]); });
    };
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
      return { e, b, v: b.dehors ? new T.Vector3(b.porte[0] + 0.5, b.base + 7, b.porte[1] + 0.5) : new T.Vector3((b.x0 + b.x1) / 2 + 0.5, b.sommet + Math.ceil((b.x1 - b.x0) / 2) + 3, (b.z0 + b.z1) / 2 + 0.5) };  // dehors : au-dessus de l'arche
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
      e.append(elt('b', '', L0 ? `${L0.icone} ${L0.nom}` : _t('⬅ Retour : {0}', sol.titre)), elt('span', '', L0 ? _tp(pt.n, 'fiche') : _t('monte à bord')));
      e.addEventListener('click', () => allerPortail(pt)); etiquettes.appendChild(e);
      etiq.push({ e, b: null, pt, v: new T.Vector3(pt.x + 0.5, pt.haut + 2, pt.z + 0.5) });
    });
    (monde.fruits || []).forEach((f) => {
      const e = elt('button', 'bc-etiquette bc-fruit'); e.style.setProperty('--fruit', f.couleur);
      e.append(elt('b', '', f.ici ? `📍 ${f.nom}` : f.nom), elt('span', '', f.ici ? _t('tu es ici') : _tp(f.fiches, 'fiche')));
      e.addEventListener('click', () => portail(f)); etiquettes.appendChild(e);
      etiq.push({ e, b: null, fruit: f, v: new T.Vector3(f.x + 0.5, f.y + 1.3, f.z + 0.5) });
    });
    const perso = personnage(); scene.add(perso);
    const solide = (t) => !!t && t !== 'eau' && t !== 'nuage' && t !== 'algue' && !t.startsWith('feuilles');
    // le sol sous les pieds : le plus haut bloc solide jusqu'à une marche au-dessus des pieds (l'eau porte un peu)
    const solSous = (x, zz, pied) => {
      const xi = Math.floor(x), zi = Math.floor(zz);
      for (let y = Math.floor(pied + 1.05); y >= 0; y--) { const t = monde.M.a(xi, y, zi); if (solide(t)) return y + 1; if (t === 'eau') return y + 0.7; }
      return 0;
    };
    const place = (x, zz, pied) => {  // deux blocs libres pour le corps (on passe la porte, pas les murs)
      const xi = Math.floor(x), zi = Math.floor(zz), y0 = Math.floor(pied + 0.02);
      return !solide(monde.M.a(xi, y0, zi)) && !solide(monde.M.a(xi, y0 + 1, zi));
    };
    perso.position.set(monde.C + 0.5, monde.hc + 1, monde.C + 8.5);
    perso.position.y = solSous(perso.position.x, perso.position.z, 40);
    fermer(true);
    document.body.appendChild(z); document.body.classList.add('monde-ouvert', 'braincraft-ouvert');
    if (S().pauserRendu) S().pauserRendu(true, 'braincraft');
    if (arrivee) {
      const v = elt('div', 'bc-tunnel bc-tunnel-sortie'); v.style.setProperty('--fruit', arrivee); z.appendChild(v);
      setTimeout(() => v.remove(), 1600); arrivee = null;
    }
    const etat = { z, renderer, scene, camera, monde, perso, visite, cible: null, versBat: null, angle: 0.8, haut: 0.95, dist: 46, temps: performance.now(), heure: 0.32, auto: true, touches: new Set(), boucle: 0, debut: performance.now(),
      vy: 0, auSol: true, dedans: null, tangage: -0.08, viseY: perso.position.y + 1.5, livre: null };
    const lieu0 = monde.batiments.find((b) => b.lieu);
    if (lieu0) etat.angle = Math.atan2(perso.position.x - (lieu0.cx + monde.C) / 2, perso.position.z - (lieu0.cz + monde.C) / 2);  // l'arbre et l'entrée du lieu sont à l'écran dès l'arrivée
    ouvert = etat;
    // le livre visé : un cadre lumineux autour
    const cadre = new T.LineSegments(new T.EdgesGeometry(new T.BoxGeometry(1.04, 1.04, 1.04)), new T.LineBasicMaterial({ color: '#ffe27a' }));
    cadre.visible = false; scene.add(cadre);
    const tousLivres = monde.batiments.flatMap((b) => (b.livres || []).map((l) => ({ ...l, b })));
    const livreEn = (x, y, zz) => tousLivres.find((l) => l.x === x && l.y === y && l.z === zz);
    if (ici && S().toast) S().toast(_t('{0} Arrivée : {1} — {2}', ici.icone, ici.nom, _tp(lieux.get(lieuId).length, 'fiche')), '#5dd39e');

    function redim() {
      const w = z.clientWidth, h = z.clientHeight, v = visite?.vue?.();
      if (!w || !h) return;
      renderer.setSize(w, h, false);
      if (v) { camera.aspect = v.W / v.H; camera.setViewOffset(v.W, v.H, v.ox, v.oy, w, h); }
      else { camera.aspect = w / h; camera.clearViewOffset(); }
      camera.updateProjectionMatrix();
    }
    redim(); etat.redim = redim; addEventListener('resize', redim);

    // --- aller quelque part, entrer dans un bâtiment
    function allerA(b, fiche = null) {
      etat.versBat = b; etat.versPortail = null; etat.versCoffre = null; panneau.hidden = true;
      etat.ficheCherchee = fiche; etat.routeBat = null; etat.bloque = 0; etat.detour = null;
      etat.cible = etat.dedans === b ? new T.Vector3(b.cx + 0.5, 0, b.cz + 0.5) : new T.Vector3(b.porte[0] + 0.5, 0, b.porte[1] + 0.5);
    }
    const dansQuel = (x, zz, pied) => monde.batiments.find((b) => b.livres && b.livres.length && x >= b.x0 + 1 && x < b.x1 && zz >= b.z0 + 1 && zz < b.z1 && pied >= b.base + 0.5 && pied < b.base + 3);
    // TASK-050 : passer la porte (ou l'arche) du lieu = entrer dans le monde de la catégorie; on en ressort ici
    const lieuIci = (x, zz, pied) => monde.batiments.find((b) => b.lieu && x >= b.x0 + 1.5 && x < b.x1 - 0.5 && zz >= b.z0 + 1.5 && zz < b.z1 - 0.5 && Math.abs(pied - b.base - 1) < 1.6);

    function routeInaccessible() {
      etat.cible = null; etat.versBat = null; etat.ficheCherchee = null;
      etat.routeBat = null; etat.bloque = 0;
      if (visite) visite.inaccessible();
      else if (S().toast) S().toast(_t('Le passage est bloqué. Approche-toi de l’entrée et réessaie.'));
    }
    function pointRoute(b) {
      if (!etat.routeBat) {
        if (!etat.auSol) return null;  // attendre la fin d'un saut avant de calculer à hauteur des pieds
        // Viser une case franchement dedans, pas le bord exact du seuil (tolérance du pas).
        const points = tracerRoute(perso.position, (x, z, n) => pasRoute(monde, solSous, place, x, z, n),
          (x, z, y) => lieuIci(x - 0.08, z - 0.08, y) === b && lieuIci(x + 0.08, z + 0.08, y) === b);
        if (!points) { routeInaccessible(); return null; }
        etat.routeBat = { points, i: 0 };
      }
      const r = etat.routeBat;
      while (r.i < r.points.length) {
        const p = r.points[r.i];
        if (Math.hypot(p.x - perso.position.x, p.z - perso.position.z) > 0.015) return p;
        r.i++;
      }
      if (!lieuIci(perso.position.x, perso.position.z, perso.position.y)) routeInaccessible();
      return null;
    }

    function entrerMonde(b) {
      if (etat.dansMonde || !window.S2BMonde) return;
      etat.dansMonde = true; etat.cible = null; etat.versBat = null; etat.touches.clear();
      const total = (d.neurones || []).filter((n) => n.categorie === sol.categorie).length;
      const partiel = sol.fiches.length < total;  // une planète : seulement ses fiches
      const voile = elt('div', 'bc-tunnel'); voile.style.setProperty('--fruit', '#ffffff'); z.appendChild(voile);
      setTimeout(() => {
        if (ouvert !== etat || visite?.signal.aborted) return;
        const cible = etat.ficheCherchee; etat.ficheCherchee = null;
        Promise.resolve(window.S2BMonde.ouvrir(sol.categorie, null, { fiches: partiel ? sol.fiches.map((f) => f.id) : null, choisir: cible, visite, retour: () => {
          if (ouvert !== etat) return;
          z.hidden = false; etat.dansMonde = false; etat.temps = performance.now();
          perso.position.set(b.porte[0] + 0.5, 0, b.porte[1] + 0.5); perso.position.y = solSous(perso.position.x, perso.position.z, b.base + 3); etat.vy = 0;
          etat.angle = Math.atan2(b.porte[0] - b.cx, b.porte[1] - b.cz);
          document.body.classList.add('monde-ouvert');
        } })).then((ok) => {
          voile.remove(); if (ouvert !== etat || visite?.signal.aborted) return;
          if (ok && etat.dansMonde) { z.hidden = true; visite?.arrivee(); }
          else { etat.dansMonde = false; visite?.inaccessible(); }
        }).catch(() => { voile.remove(); etat.dansMonde = false; visite?.inaccessible(); });
      }, 450);
    }
    function sortir() {  // Échap dedans : on ressort par la porte
      const b = etat.dedans; if (!b) return;
      perso.position.set(b.porte[0] + 0.5, perso.position.y, b.porte[1] + 0.5); perso.position.y = solSous(perso.position.x, perso.position.z, b.base + 2);
      etat.angle = Math.atan2(b.porte[0] - b.cx, b.porte[1] - b.cz);  // la caméra dehors, du côté de la porte
    }
    invite.addEventListener('click', () => { if (etat.livre) ouvrirFiche(etat.livre.fiche); });
    // --- chercher dans ce monde
    const plat = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    const dansCeMonde = ici ? (lieux.get(lieuId) || []) : sol.fiches;
    function chercher(q) {
      const mots = plat(q).split(/\s+/).filter(Boolean);
      resultats.replaceChildren();
      if (!mots.length) { resultats.hidden = true; return; }
      const trouvees = dansCeMonde.map((f) => { const t = plat(`${f.titre} ${f.resume || ''} ${f.sous_categorie || ''}`), ti = plat(f.titre);
        return { f, n: mots.every((m) => t.includes(m)) ? mots.reduce((s, m) => s + (ti.includes(m) ? 2 : 1), 0) : 0 }; })
        .filter((x) => x.n).sort((a, b) => b.n - a.n).slice(0, 8);
      if (!trouvees.length) resultats.appendChild(elt('li', 'bc-rien', _t('Rien dans ce monde pour « {0} »', q.trim())));
      trouvees.forEach(({ f }) => {
        const li = elt('li'); const bt = elt('button', '', f.titre); if (f.sous_categorie) bt.appendChild(elt('small', '', f.sous_categorie));
        bt.addEventListener('click', () => { allerVersFiche(f); resultats.hidden = true; champ.blur(); });
        li.appendChild(bt); resultats.appendChild(li);
      });
      resultats.hidden = false;
    }
    champ.addEventListener('input', () => chercher(champ.value));
    champ.addEventListener('focus', () => { if (champ.value) chercher(champ.value); });
    champ.addEventListener('keydown', (e) => {
      e.stopPropagation();  // les touches tapées ne font pas marcher le personnage
      if (e.key === 'Escape') { e.preventDefault(); if (champ.value) { champ.value = ''; chercher(''); } else champ.blur(); }
      if (e.key === 'Enter') { const b0 = resultats.querySelector('button'); if (b0) b0.click(); }
    });
    champ.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== champ) resultats.hidden = true; }, 200));
    function allerVersFiche(f) {  // le personnage y va
      panneau.hidden = true;
      if (ici) {  // une destination : la balise de cette fiche
        const m0 = (monde.marqueurs || []).find((q) => q.fiche && q.fiche.id === f.id);
        if (m0) { etat.cible = new T.Vector3(m0.x + 0.5, 0, m0.z + 1.5); etat.versBat = null; S().toast && S().toast(_t('En route vers « {0} »', f.titre)); }
        else ouvrirFiche(f);
        return;
      }
      const lieu = monde.batiments.find((b) => b.lieu);
      if (lieu) { allerA(lieu, f.id); S().toast && S().toast(_t('En route vers « {0} » : {1}', f.titre, lieu.nom)); return; }
      const l = tousLivres.find((x) => x.fiche && x.fiche.id === f.id);  // maisons à livres : le bon livre
      if (l) { etat.livreCherche = l; allerA(l.b); S().toast && S().toast(_t('En route vers « {0} »', f.titre)); return; }
      ouvrirFiche(f);
    }
    function allerPortail(pt) { etat.versBat = null; etat.versPortail = pt; etat.cible = new T.Vector3(pt.x + 0.5, 0, pt.z + 5.5); panneau.hidden = true; }
    // monter à bord : la fusée décolle, le sous-marin plonge, la montgolfière s'envole, l'arche s'illumine
    function voyager(pt) {
      if (etat.voyage) return;
      etat.voyage = { pt, t0: (performance.now() - etat.debut) / 1000 }; perso.visible = false; aide.textContent = _t('En route…');
      if (pt.genre === 'fusee') for (let i = 0; i < 14; i++) { const m = new T.Mesh(new T.BoxGeometry(0.5, 0.5, 0.5), materiaux('flamme')); m.userData = { k: i / 14 }; scene.add(m); (etat.flammes = etat.flammes || []).push(m); }
    }
    // --- l'arbre de la connaissance : un portail vers le monde de chaque catégorie
    function portail(f) {
      if (etat.voyage || etat.portail) return;
      if (f.ici) { if (S().toast) S().toast(_t('Tu es déjà dans le monde : {0}', f.nom)); return; }
      const fiches = (d.neurones || []).filter((n) => n.categorie === f.categorie);
      if (!fiches.length) return;
      panneau.hidden = true;
      etat.portail = { f, t0: (performance.now() - etat.debut) / 1000, morceaux: [] };
      const voile = elt('div', 'bc-tunnel'); voile.style.setProperty('--fruit', f.couleur); z.appendChild(voile);
      const mat = new T.MeshBasicMaterial({ color: f.couleur });
      for (let i = 0; i < 46; i++) {  // des blocs se détachent autour de toi et filent vers le fruit
        const m = new T.Mesh(new T.BoxGeometry(0.3, 0.3, 0.3), mat);
        const a = Math.random() * Math.PI * 2, r0 = 1.5 + Math.random() * 4;
        m.userData = { a, r0, h: Math.random() * 2, v: 0.6 + Math.random() * 0.8 }; scene.add(m); etat.portail.morceaux.push(m);
      }
      const suite = { titre: f.nom, categorie: f.categorie, couleur: f.couleur, fiches, ouvrirFiche: sol.ouvrirFiche, retour: sol.retour };
      setTimeout(() => { if (ouvert !== etat) return; dernierSol = suite; arrivee = f.couleur; ouvrir(null, null); }, 1250);
    }
    function montrerArbre() {  // la liste des portails (clic sur le tronc ou la ramure)
      panneau.replaceChildren();
      const fermerP = elt('button', 'monde-fermer', '✕'); fermerP.addEventListener('click', () => { panneau.hidden = true; });
      panneau.append(fermerP, elt('div', 'bc-genre', _t('🌳 Arbre de la connaissance')), elt('h3', '', _t('Où veux-tu aller ?')),
        elt('p', 'bc-sous', _t('Chaque fruit est une catégorie de ton cerveau : il ouvre un portail vers son monde.')));
      const ul = elt('ul', 'bc-fiches');
      (monde.fruits || []).forEach((f) => {
        const li = elt('li'); const bt = elt('button', 'bc-portail-choix', f.ici ? `📍 ${f.nom}` : `🌀 ${f.nom}`); bt.style.setProperty('--fruit', f.couleur);
        bt.disabled = f.ici; bt.addEventListener('click', () => portail(f));
        li.append(bt, elt('span', 'bc-date', _tp(f.fiches, 'fiche'))); ul.appendChild(li);
      });
      panneau.appendChild(ul); panneau.hidden = false;
    }
    function allerCoffre(c) { etat.versBat = null; etat.versPortail = null; etat.versCoffre = c; etat.cible = new T.Vector3(c.x + 0.5, 0, c.z + 1.6); panneau.hidden = true; }
    const lieuTexte = (l) => (l.type === 'place' ? _t('sur la place de chaque monde') : l.type === 'destination' ? (lieu(l.cle) ? `${lieu(l.cle).icone} ${lieu(l.cle).nom}` : l.cle)
      : _t('dans le monde : {0}', l.cle === sol.categorie ? sol.titre : l.cle));
    async function ouvrirCoffre(c) {
      let r;
      try {
        const rep = await fetch(`/api/tresors/${encodeURIComponent(c.id)}/ouvrir`, { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' }, body: '{}' });
        r = await rep.json().catch(() => ({}));
        if (!rep.ok) { S().toast && S().toast(r.detail || _t('Ce coffre ne s’ouvre pas encore.'), '#ef5b5b'); return; }
      } catch { return; }
      // le coffre s'ouvre : il saute, l'or jaillit
      c.trouve = true; c.halo.material.color.set('#7bd88f'); c.saut = (performance.now() - etat.debut) / 1000;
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
      ou.append(new Option(_t('Sur la place de chaque monde'), 'place:'));
      if (!ici && sol.categorie) ou.append(new Option(_t('Dans ce monde : {0}', sol.titre), `batiment:${sol.categorie}`));
      [...lieux.keys()].forEach((id) => ou.append(new Option(`${lieu(id).icone} ${lieu(id).nom}`, `destination:${id}`)));
      if (ici) ou.value = `destination:${lieuId}`;
      const ficheS = champ(_t('Une fiche à faire lire (facultatif)'), elt('select'));
      ficheS.append(new Option('—', '')); (sol.fiches || []).slice(0, 400).forEach((n) => ficheS.append(new Option(n.titre, n.id)));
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
      const fiches = (b.fiches || []).slice().sort((a, c) => String(c.date || '').localeCompare(String(a.date || '')));
      panneau.replaceChildren();
      const fermerP = elt('button', 'monde-fermer', '✕'); fermerP.addEventListener('click', () => { panneau.hidden = true; });
      panneau.append(fermerP, elt('div', 'bc-genre', NOMS_GENRES[b.genre] || ''), elt('h3', '', b.nom), elt('p', 'bc-sous', _t('{0} — chaque livre des étagères est l’une d’elles.', _tp(fiches.length, 'fiche'))));
      const ul = elt('ul', 'bc-fiches');
      fiches.slice(0, 200).forEach((f) => {
        const li = elt('li'); const bt = elt('button', '', f.titre); bt.title = f.resume || '';
        bt.addEventListener('click', () => ouvrirFiche(f));
        li.append(bt); if (f.date) li.append(elt('span', 'bc-date', f.date));
        ul.appendChild(li);
      });
      panneau.appendChild(ul);
      if (sol.categorie) {
        const bMonde = elt('button', 'monde-bouton', _t('🌍 Monde détaillé de cette catégorie'));
        bMonde.addEventListener('click', () => { quitter(); window.dispatchEvent(new CustomEvent('s2b-monde', { detail: { categorie: sol.categorie } })); });
        panneau.appendChild(bMonde);
      }
      panneau.hidden = false;
    }

    // --- souris, toucher, clavier
    const ray = new T.Raycaster(), souris = new T.Vector2();
    let glisse = null;
    canvas.addEventListener('pointerdown', (e) => { glisse = { x: e.clientX, y: e.clientY, a: etat.angle, h: etat.haut, tg: etat.tangage, bouge: false }; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', (e) => {
      if (!glisse) return;
      const dx = e.clientX - glisse.x, dy = e.clientY - glisse.y;
      if (Math.abs(dx) + Math.abs(dy) > 6) glisse.bouge = true;
      if (glisse.bouge && etat.dedans) { etat.angle = glisse.a + dx * 0.005; etat.tangage = Math.min(1.1, Math.max(-1.1, glisse.tg + dy * 0.004)); }
      else if (glisse.bouge) { etat.angle = glisse.a - dx * 0.006; etat.haut = Math.min(1.35, Math.max(0.18, glisse.h + dy * 0.004)); }
    });
    canvas.addEventListener('pointerup', (e) => {
      const g = glisse; glisse = null; if (!g || g.bouge) return;
      const r = canvas.getBoundingClientRect();
      souris.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(souris, camera);
      const touche = ray.intersectObjects(scene.children, true).find((h) => h.object.isInstancedMesh || h.object.isMesh);
      if (!touche) return;
      const p = touche.point;
      if (touche.face) {  // un fruit, l'arbre, un livre ? (le bloc touché : un peu en arrière de la face)
        const n0 = touche.face.normal, bx = Math.floor(p.x - n0.x * 0.5), by = Math.floor(p.y - touche.object.parent.position.y - n0.y * 0.5), bz = Math.floor(p.z - n0.z * 0.5);
        const fr = (monde.fruits || []).find((f) => f.x === bx && f.y === by && f.z === bz);
        if (fr) { portail(fr); return; }
        const bloc = monde.M.b.get(monde.M.cle(bx, by, bz));
        if (bloc && bloc.groupe === 'arbre' && !etat.dedans) { montrerArbre(); return; }
        const n = touche.face.normal, l = livreEn(Math.floor(p.x - n.x * 0.5), Math.floor(p.y - touche.object.parent.position.y - n.y * 0.5), Math.floor(p.z - n.z * 0.5));
        if (l) { if (etat.dedans === l.b) ouvrirFiche(l.fiche); else allerA(l.b); return; }
      }
      if (etat.dedans) return;
      const cf = coffres.find((q) => Math.abs(p.x - q.x - 0.5) < 1.4 && Math.abs(p.z - q.z - 0.5) < 1.4 && p.y > q.y - 1);
      if (cf) { allerCoffre(cf); return; }
      const m = (monde.marqueurs || []).find((q) => Math.abs(p.x - q.x - 0.5) < 1.3 && Math.abs(p.z - q.z - 0.5) < 1.3 && p.y > q.y - 1.5);
      if (m) { ouvrirFiche(m.fiche); return; }
      const pt = portails.find((q) => Math.abs(p.x - q.x - 0.5) < 4.5 && Math.abs(p.z - q.z - 0.5) < 4.5 && p.y > q.h - 1.5);
      if (pt) { allerPortail(pt); return; }
      const b = monde.batiments.find((x) => p.x >= x.x0 - 0.5 && p.x <= x.x1 + 1.5 && p.z >= x.z0 - 0.5 && p.z <= x.z1 + 1.5 && p.y > x.base + 0.5);
      if (b) allerA(b); else { etat.versBat = null; etat.cible = new T.Vector3(p.x, 0, p.z); panneau.hidden = true; }
    });
    canvas.addEventListener('wheel', (e) => { etat.dist = Math.min(80, Math.max(6, etat.dist * (e.deltaY > 0 ? 1.1 : 0.9))); e.preventDefault(); }, { passive: false });
    etat.clavier = (e) => {
      if (etat.dansMonde || visite) return;  // en veille, seule la commande de sortie reste active
      if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;  // on écrit (recherche, trésor) : la touche est au champ
      if (e.key === 'Escape') {
        if (e.type !== 'keydown') return;
        if (document.querySelector('#panneau-fiche.ouvert')) return;  // Échap ferme d'abord la fiche
        if (document.body.classList.contains('plein-ecran') && window.S2BPleinEcran) { window.S2BPleinEcran(false); e.stopImmediatePropagation(); e.preventDefault(); return; }  // Échap : d'abord quitter le plein écran
        // un cran à la fois : le panneau, l'intérieur, la destination (retour sur l'île), puis l'orbite
        if (!panneau.hidden) panneau.hidden = true; else if (etat.dedans) sortir(); else if (ici) ouvrir(); else quitter();
        e.stopPropagation(); return;
      }
      if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
      const k = e.key.toLowerCase();
      if (k === ' ' || k === 'spacebar') {  // sauter
        if (e.type === 'keydown' && etat.auSol && !etat.voyage) { etat.vy = monde.legere ? 5.5 : 9.5; etat.auSol = false; }
        e.preventDefault(); return;
      }
      if (k === 'e' && e.type === 'keydown' && etat.livre) { ouvrirFiche(etat.livre.fiche); e.preventDefault(); return; }
      if (['arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'w', 'a', 's', 'd', 'z', 'q'].includes(k)) { (e.type === 'keydown' ? etat.touches.add(k) : etat.touches.delete(k)); e.preventDefault(); }
    };
    addEventListener('keydown', etat.clavier, true); addEventListener('keyup', etat.clavier, true);
    bX.addEventListener('click', () => quitter());
    bPlein.addEventListener('click', () => { if (window.S2BPleinEcran) window.S2BPleinEcran(true); });
    bJour.addEventListener('click', () => { etat.auto = false; etat.heure = etat.heure > 0.25 && etat.heure < 0.75 ? 0.9 : 0.35; });

    // --- fluidité : images par seconde mesurées; la résolution baisse si ça rame, remonte si c'est fluide
    const fps = elt('div', 'bc-fps'); fps.title = _t('Images par seconde'); z.appendChild(fps);
    const mesure = { n: 0, temps: 0, depuis: 0 };
    function mesurer(brut) {
      if (brut <= 0 || brut > 1) return;
      mesure.n++; mesure.temps += brut;
      if (mesure.temps < 1) return;
      const ips = mesure.n / mesure.temps; mesure.n = 0; mesure.temps = 0; mesure.depuis++;
      etat.ips = Math.round(ips); fps.textContent = _t('{0} img/s', etat.ips);
      if (mesure.depuis < 2) return;  // la construction du début n'est pas représentative
      const r = renderer.getPixelRatio();
      if (ips < 42 && r > 0.6) { renderer.setPixelRatio(Math.max(0.6, r * 0.85)); redim(); }
      else if (ips > 57 && r < ratioMax) { renderer.setPixelRatio(Math.min(ratioMax, r * 1.1)); redim(); }
    }

    // --- la boucle
    const vecteur = new T.Vector3(), haut = new T.Vector3(0, 1, 0);
    const cielC = new T.Color(), NUIT = new T.Color('#0b1030'), JOUR = new T.Color('#8ec9ff'), AUBE = new T.Color('#ff9a5a');
    function boucle(t) {
      etat.boucle = requestAnimationFrame(boucle);
      if (document.hidden || etat.dansMonde) { etat.temps = t; return; }  // dans le monde de la catégorie : BrainCraft attend
      const brut = (t - etat.temps) / 1000, dt = Math.min(0.05, brut); etat.temps = t;
      const s = (t - etat.debut) / 1000;
      mesurer(brut);
      // construction : chaque bâtiment monte du sol, l'un après l'autre
      bats.forEach((g) => { const k = Math.min(1, Math.max(0, (s - g.userData.debut) / 1.4)); const e = 1 - Math.pow(1 - k, 3); g.position.y = -(g.userData.b.sommet - g.userData.b.base + 8) * (1 - e); });
      // jour et nuit (un cycle en 6 minutes)
      if (etat.auto) etat.heure = (etat.heure + dt / 360) % 1;
      const a = etat.heure * Math.PI * 2, jour = Math.max(0, Math.sin(a));
      soleil.position.set(Math.cos(a) * 80 + monde.C, Math.sin(a) * 90, 30 + monde.C); soleil.target.position.set(monde.C, 0, monde.C);
      soleil.intensity = 0.15 + jour * 1.05; hemi.intensity = 0.25 + jour * 0.75;
      const c = cielC.copy(NUIT).lerp(JOUR, Math.min(1, jour * 1.6));
      if (jour < 0.25 && jour > 0) c.lerp(AUBE, (0.25 - jour) * 1.6);
      if (!monde.ciel) { scene.background.copy(c); scene.fog.color.copy(c); etoiles.material.opacity = Math.max(0, 0.9 - jour * 3); }
      else { soleil.intensity = 1.0; hemi.intensity = monde.lieu === 'ocean' ? 0.55 : 0.85; }
      etoiles.position.set(monde.C, 0, monde.C);
      if (s - lumieresA > 0.5) { lumieresA = s; placerLumieres(perso.position.x, perso.position.z); }
      lumieres.forEach((l, i) => { l.intensity = (etat.dedans ? 1 : 1 - Math.min(1, jour * 2.5)) * (1.6 + Math.sin(s * 9 + i) * 0.25); });
      if (etat.dedans) hemi.intensity = Math.max(hemi.intensity, 0.9);  // une pièce éclairée
      // eau qui ondule
      const eau = tx('eau'); eau.offset.set(Math.sin(s * 0.4) * 0.06, s * 0.03);
      // feu et fumée
      particules.forEach((m) => {
        const u = m.userData, k = (u.k + s * (u.feu ? 1.2 : 0.25)) % 1;
        if (u.feu) { m.position.set(u.base[0] + 0.5 + Math.sin(k * 20 + u.k * 9) * 0.12, u.base[1] + 0.1 + k * 1.1, u.base[2] + 0.5 + Math.cos(k * 17) * 0.12); m.scale.setScalar(1.2 - k); m.material.color.setHSL(0.08 - k * 0.07, 1, 0.55); }
        else { m.position.set(u.base[0] + 0.5 + k * 1.2, u.base[1] + k * 5, u.base[2] + 0.5 + Math.sin(k * 6) * 0.4); m.scale.setScalar(0.6 + k * 1.4); m.material.opacity = 0.55 * (1 - k); }
      });
      if (visite && s > 1.8) {
        // Partir à pied sur la même route avec collisions qu'un clic sur la maison.
        if (!etat.visiteLancee) { etat.visiteLancee = true; if (lieu0) allerA(lieu0); else visite.inaccessible(); }
        if (lieu0) {
          const k = 1 - Math.exp(-dt * 0.95);
          etat.dist += (12 - etat.dist) * k;
          etat.haut += (0.55 - etat.haut) * k;
        }
      }
      // déplacement : flèches/ZQSD (relatif à la caméra) ou vers la cible
      let dx = 0, dz = 0; const T2 = etat.touches;
      if (T2.has('arrowup') || T2.has('w') || T2.has('z')) dz -= 1;
      if (T2.has('arrowdown') || T2.has('s')) dz += 1;
      if (T2.has('arrowleft') || T2.has('a') || T2.has('q')) dx -= 1;
      if (T2.has('arrowright') || T2.has('d')) dx += 1;
      let marche = false, point = null;
      if (etat.voyage || etat.portail) { dx = 0; dz = 0; etat.cible = null; }
      if (dx || dz) {
        etat.cible = null; etat.versBat = null; etat.versPortail = null; etat.versCoffre = null;
        etat.ficheCherchee = null; etat.routeBat = null; etat.bloque = 0; etat.detour = null;
        const ca = Math.cos(etat.angle), sa = Math.sin(etat.angle);
        vecteur.set(dx * ca + dz * sa, 0, -dx * sa + dz * ca).normalize();
        marche = true;
      } else if (etat.cible && etat.versBat?.lieu) {
        point = pointRoute(etat.versBat);
        if (point) {
          vecteur.set(point.x - perso.position.x, 0, point.z - perso.position.z).normalize();
          marche = true;
        }
      } else if (etat.cible) {
        vecteur.set(etat.cible.x - perso.position.x, 0, etat.cible.z - perso.position.z);
        if (etat.detour && s < etat.detour.fin && vecteur.length() >= 0.35) vecteur.set(-vecteur.z * etat.detour.sens, 0, vecteur.x * etat.detour.sens);
        else if (etat.detour && s >= etat.detour.fin) { etat.detour = null; etat.bloque = 0.3; }
        if (vecteur.length() < 0.35) {
          const b = etat.versBat, pt = etat.versPortail, cf = etat.versCoffre; etat.cible = null; etat.versBat = null; etat.versPortail = null; etat.versCoffre = null;
          if (b && ((b.livres && b.livres.length) || b.lieu) && etat.dedans !== b) { etat.versBat = b; etat.cible = new T.Vector3(b.cx + 0.5, 0, b.cz + 0.5); }  // la porte, puis dedans
          else if (b && !(b.livres && b.livres.length) && !b.lieu) entrer(b);
          if (pt) voyager(pt); if (cf) ouvrirCoffre(cf);
        }
        else { vecteur.normalize(); marche = true; }
      }
      // pas, marches, murs; gravité et saut
      const pied = perso.position.y;
      if (marche) {
        const pas = (etat.dedans ? 3.4 : 5.2) * dt;
        const v = point ? Math.min(pas, Math.hypot(point.x - perso.position.x, point.z - perso.position.z)) : pas;
        const nx = perso.position.x + vecteur.x * v, nz = perso.position.z + vecteur.z * v;
        const ny = solSous(nx, nz, pied), haut1 = ny - pied;
        let bloque = false;
        if (ny <= 0.01 || nx < 1.5 || nz < 1.5 || nx > monde.W - 1.5 || nz > monde.W - 1.5) bloque = true;  // murs invisibles au bord : pas de chute dans le vide
        else if (haut1 <= 1.05 && place(nx, nz, Math.max(pied, ny))) {
          perso.position.x = nx; perso.position.z = nz;
          if (haut1 > 0 && etat.auSol) perso.position.y = ny;  // une marche : on la monte
        } else bloque = true;
        if (bloque) {
          etat.bloque = (etat.bloque || 0) + dt;
          if (!point && etat.cible && etat.bloque > 0.5 && !etat.detour) etat.detour = { fin: s + 0.6, sens: (etat.sensDetour = -(etat.sensDetour || -1)) };  // on contourne
          if (!point && etat.auSol && haut1 <= 2.1 && place(nx, nz, ny)) { etat.vy = monde.legere ? 5.5 : 9.5; etat.auSol = false; }  // saute l'obstacle
        } else etat.bloque = 0;
        // Ne jamais ouvrir le monde depuis une collision : seule l'entrée physique ci-dessous le déclenche.
        if (point && etat.bloque > 0.65 && etat.auSol) routeInaccessible();
        if (etat.bloque > 2.5 && etat.versBat && !etat.versBat.lieu) { const b = etat.versBat; etat.cible = null; etat.versBat = null; etat.bloque = 0; entrer(b); }
        if (etat.bloque > 1.2 && etat.versCoffre) { const cf = etat.versCoffre; etat.cible = null; etat.versCoffre = null; etat.bloque = 0; ouvrirCoffre(cf); }
        if (etat.bloque > 1.2 && etat.versPortail) { const pt = etat.versPortail; etat.cible = null; etat.versPortail = null; etat.bloque = 0; voyager(pt); }
        if (!etat.dedans) perso.rotation.y = Math.atan2(vecteur.x, vecteur.z);
      }
      if (!etat.voyage) {
        const sous = solSous(perso.position.x, perso.position.z, perso.position.y);
        etat.vy -= (monde.legere ? 6 : 24) * dt;
        let y = perso.position.y + etat.vy * dt;
        if (etat.vy > 0 && solide(monde.M.a(Math.floor(perso.position.x), Math.floor(y + 1.9), Math.floor(perso.position.z)))) { etat.vy = 0; y = perso.position.y; }  // la tête touche
        if (y <= sous) { y = sous; etat.vy = 0; etat.auSol = true; } else if (y > sous + 0.05) etat.auSol = false;
        perso.position.y = y;
      }
      const lieu = lieuIci(perso.position.x, perso.position.z, perso.position.y);
      if (lieu && !etat.dansMonde && !etat.portail) entrerMonde(lieu);
      // dedans ? vue à la première personne, livres à lire
      const dedans = dansQuel(perso.position.x, perso.position.z, perso.position.y) || null;
      if (dedans !== etat.dedans) {
        etat.dedans = dedans; perso.visible = !dedans; aide.textContent = dedans ? AIDE_DEDANS : AIDE;
        camera.fov = dedans ? 72 : 55; camera.updateProjectionMatrix();
        if (dedans) { etat.tangage = -0.08; etat.angle = Math.atan2(dedans.porte[0] - dedans.cx, dedans.porte[1] - dedans.cz); if (etat.versBat === dedans) { /* on finit d'entrer */ } }
        if (dedans && etat.livreCherche && etat.livreCherche.b === dedans) {  // le livre cherché : on le regarde
          const l = etat.livreCherche; etat.livreCherche = null;
          etat.angle = Math.atan2(perso.position.x - (l.x + 0.5), perso.position.z - (l.z + 0.5));
          etat.tangage = Math.atan2(l.y + 0.5 - (perso.position.y + 1.6), Math.hypot(l.x + 0.5 - perso.position.x, l.z + 0.5 - perso.position.z));
        }
        else { invite.hidden = true; cadre.visible = false; etat.livre = null; }
      }
      coffres.forEach((c, i) => {
        c.halo.material.opacity = (c.trouve ? 0.35 : 0.7) + Math.sin(s * 3 + i) * 0.25;
        if (c.saut != null) { const k = s - c.saut; c.grp.position.y = k < 0.8 ? Math.sin(k / 0.8 * Math.PI) * 1.2 : 0; }
      });
      if (etat.portail) {  // aspiré : la vue s'élargit, les blocs tournoient vers le fruit
        const P = etat.portail, k = s - P.t0;
        camera.fov = 55 + Math.min(1, k / 1.2) ** 2 * 85; camera.updateProjectionMatrix();
        P.morceaux.forEach((m, i) => {
          const u = m.userData, q = Math.min(1, k * u.v), r = u.r0 * (1 - q);
          m.position.set(perso.position.x + Math.cos(u.a + k * 6) * r + (P.f.x + 0.5 - perso.position.x) * q * q, perso.position.y + u.h + q * q * (P.f.y - perso.position.y),
            perso.position.z + Math.sin(u.a + k * 6) * r + (P.f.z + 0.5 - perso.position.z) * q * q);
          m.rotation.set(k * 5 + i, k * 4, 0);
        });
      }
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
      // caméra : derrière le personnage dehors, à ses yeux dedans
      etat.viseY += (perso.position.y + 1.5 - etat.viseY) * Math.min(1, dt * 10);
      if (etat.dedans) {
        const ca = Math.cos(etat.tangage);
        camera.position.set(perso.position.x, perso.position.y + 1.6, perso.position.z);
        vecteur.set(perso.position.x - Math.sin(etat.angle) * ca, perso.position.y + 1.6 + Math.sin(etat.tangage), perso.position.z - Math.cos(etat.angle) * ca);
        camera.up.copy(haut); camera.lookAt(vecteur);
        // le livre en face, à portée de main
        const oeil = camera.position, regard = vecteur.clone().sub(oeil);
        let mieux = null, dm = 0.82;  // le livre le mieux dans l'axe du regard, à moins de 4,5 blocs
        regard.normalize();
        for (const l of etat.dedans.livres) {
          const cx = l.x + 0.5 - oeil.x, cy = l.y + 0.5 - oeil.y, cz = l.z + 0.5 - oeil.z, dd = Math.hypot(cx, cy, cz);
          if (dd > 4.5) continue;
          const axe = (cx * regard.x + cy * regard.y + cz * regard.z) / dd;
          if (axe > dm) { mieux = l; dm = axe; }
        }
        if (mieux !== etat.livre) {
          etat.livre = mieux; cadre.visible = !!mieux; invite.hidden = !mieux;
          if (mieux) { cadre.position.set(mieux.x + 0.5, mieux.y + 0.5, mieux.z + 0.5); invite.replaceChildren(elt('b', '', 'E'), elt('span', '', mieux.fiche.titre || _t('Sans titre'))); }
        }
      } else {
        const vise = vecteur.set(perso.position.x, etat.viseY, perso.position.z);
        camera.position.set(vise.x + Math.sin(etat.angle) * etat.dist * Math.cos(etat.haut), vise.y + etat.dist * Math.sin(etat.haut), vise.z + Math.cos(etat.angle) * etat.dist * Math.cos(etat.haut));
        camera.up.copy(haut); camera.lookAt(vise);
      }
      renderer.render(scene, camera);
      // étiquettes
      const W = z.clientWidth, H = z.clientHeight;
      const presArbre = Math.hypot(perso.position.x - monde.C, perso.position.z - monde.C) < 15;
      // étiquettes sans chevauchement : les plus proches d'abord (le lieu et les véhicules avant les fruits); une étiquette
      // qui en couvrirait une autre, ou qui passerait sous le bandeau du haut, attend son tour
      const hautBandeau = tete.getBoundingClientRect().bottom - z.getBoundingClientRect().top + 4, places = [];
      etiq.map((x) => { const p = x.v.clone().project(camera); return { x, p, loin: camera.position.distanceTo(x.v) + (x.fruit ? 40 : 0) }; })
        .sort((a, b) => a.loin - b.loin)
        .forEach(({ x: { e, b, fruit }, p, loin }) => {
          const reel = loin - (fruit ? 40 : 0);
          let vis = !etat.voyage && !etat.portail && !etat.dedans && (!fruit || presArbre) && p.z < 1 && Math.abs(p.x) < 1.1 && Math.abs(p.y) < 1.1 && reel < 160 && (b ? s > bats[monde.batiments.indexOf(b)].userData.debut + 1 : s > 1.5);
          if (vis) {
            const px = (p.x + 1) / 2 * W, py = (1 - p.y) / 2 * H;
            if (!e._l || s - (e._t || 0) > 2) { e._l = e.offsetWidth || e._l || 90; e._h = e.offsetHeight || e._h || 34; e._t = s; }
            const r = [px - e._l / 2 - 3, py - e._h - 3, px + e._l / 2 + 3, py + 3];
            if (r[1] < hautBandeau || places.some((q) => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1])) vis = e.matches(':hover');
            if (vis) { places.push(r); e.style.transform = `translate(-50%, -100%) translate(${px}px, ${py}px)`; e.style.opacity = String(Math.max(0.45, 1 - reel / 160)); }
          }
          e.style.display = vis ? '' : 'none';
        });
    }
    etat.boucle = requestAnimationFrame(boucle);
    return true;
  }

  function fermer(silence) {
    const e = ouvert; if (!e) return;
    ouvert = null;
    cancelAnimationFrame(e.boucle);
    removeEventListener('keydown', e.clavier, true); removeEventListener('keyup', e.clavier, true); removeEventListener('resize', e.redim);
    try { e.renderer.dispose(); e.renderer.forceContextLoss(); } catch { /* */ }  // rend le contexte WebGL (voyages répétés)
    e.z.remove();
    document.body.classList.remove('braincraft-ouvert');
    if (S().pauserRendu) S().pauserRendu(false, 'braincraft');
    if (!silence) document.body.classList.remove('monde-ouvert');
  }

  addEventListener('s2b-braincraft', (e) => ouvrir(e.detail && e.detail.categorie));
  // visiteur invité (TASK-043) : ?braincraft=1 → on arrive dans l'Atlas dès que le cerveau est chargé, avec un mot
  // d'accueil (BrainCraft est le sol des planètes : étoile › planète › descendre au sol)
  if (new URLSearchParams(location.search).get('braincraft') === '1') {
    addEventListener('s2b-graphe', () => {
      setTimeout(() => {
        // l'ouverture encore à l'écran plongera elle-même dans l'Atlas à la fin de son animation (revue 043)
        if (window.S2BAtlas && !(window.S2BOuverture && window.S2BOuverture.ouverte())) window.S2BAtlas.ouvrir();
        if (document.documentElement.hasAttribute('data-distant')) {
          fetch('/api/info', { cache: 'no-store' }).then((r) => r.json()).then((i) => {
            if (window.S2B && window.S2B.toast) window.S2B.toast(_t('🪐 Bienvenue dans l’Atlas de {0} ! Choisis une étoile, puis une planète, et descends au sol pour entrer dans ses bâtiments.', i.appareil || ''), '#5dd39e');
          }).catch(() => { /* */ });
        }
        try {
          // Garder le sous-dossier de la démo et le choix de langue / monde.
          const url = new URL(location.href);
          url.searchParams.delete('braincraft');
          history.replaceState(null, '', url.pathname + url.search + url.hash);
        } catch { /* */ }
      }, 400);
    }, { once: true });
  }
  const voyagerVers = (id) => { if (ouvert && ouvert.voyagerVers) ouvert.voyagerVers(id); };
  const resume = () => (ouvert && ouvert.resume ? ouvert.resume() : null);
  // _info : ce que la carte graphique dessine (essais de fluidité)
  const info = () => (ouvert ? { ...ouvert.renderer.info.render, lumieres: ouvert.scene.children.filter((o) => o.isPointLight).length, ratio: ouvert.renderer.getPixelRatio() } : null);
  const etatJeu = () => (ouvert ? { dedans: ouvert.dedans ? ouvert.dedans.nom : null, livre: ouvert.livre ? ouvert.livre.fiche.titre : null, x: ouvert.perso.position.x, z: ouvert.perso.position.z, y: ouvert.perso.position.y, auSol: ouvert.auSol, ips: ouvert.ips, cible: ouvert.cible ? [ouvert.cible.x, ouvert.cible.z] : null, route: ouvert.versBat?.lieu && ouvert.routeBat ? ouvert.routeBat.points.length - ouvert.routeBat.i : null, bats: ouvert.monde.batiments.map((b) => ({ nom: b.nom, x0: b.x0, x1: b.x1, z0: b.z0, z1: b.z1, base: b.base, porte: b.porte, cx: b.cx, cz: b.cz, livres: (b.livres || []).length })) } : null);
  window.S2BBrainCraft = { ouvrir, ouvrirSol, fermer, fermerVisite, quitter, genreDe, voyager: voyagerVers, resume, lieuxDe, groupesDe, _info: info, _jeu: etatJeu, _tracerRoute: tracerRoute, _pasRoute: pasRoute, _bloc: (x, y, z) => (ouvert ? ouvert.monde.M.a(x, y, z) : null) };
})();
