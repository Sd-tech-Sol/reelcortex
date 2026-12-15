/* Atlas spatial : tes connaissances vues comme un ciel.
   Niveau 1 « carte stellaire » : chaque catégorie est une étoile (taille = nombre de fiches), les lobes des nébuleuses,
   les liens entre catégories des routes. Niveau 2 « système » : l'étoile d'une catégorie, ses sous-catégories en
   planètes sur leurs orbites, les fiches sans sous-catégorie en ceinture d'astéroïdes.
   La roulette passe d'un niveau à l'autre; clic pour entrer, Échap pour remonter. Rien n'est modifié : lecture seule.
   Inspiré des cartes de jeux d'exploration, sans rien en reprendre. three.js vient de window.CerveauLibs. */
(() => {
  'use strict';
  let ouvert = null;
  const paramsPilote = new URLSearchParams(location.search);
  const piloteAtelier = paramsPilote.get('pilote') === 'atelier';
  const parcoursDecouverte = piloteAtelier && paramsPilote.get('parcours') === 'express';
  let accueilPiloteJoue = false;
  const mondesPilote = new Map([
    ['cuisine','01_COOKING_RECIPES'], ['camping','02_CAMPING_OUTDOORS'], ['cyber','03_CYBERSECURITY'],
    ['ia','04_AI_TECHNOLOGY'], ['atelier','05_DIY_HOME'],
  ]);
  const moduleDiorama = new URL('atlas_diorama.js', document.currentScript.src).href;
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const graine = (t) => { let h = 2166136261; for (const c of String(t)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return (h >>> 0) / 4294967295; };
  const pluriel = (n, mot) => _tp(n, mot);
  const libelleCat = (r) => r.libelle || String(r.nom).replace(/^\d+_/, '').replace(/_/g, ' ').toLowerCase().replace(/^./, (c) => c.toUpperCase());

  // noms écrits : même réglage que le cerveau (case « Afficher les noms »)
  const nomsVisibles = () => { try { return localStorage.getItem('s2b-noms') !== '0'; } catch { return true; } };
  const nomsRendus = () => !ouvert?.veille && nomsVisibles();
  // ------------------------------------------------------------ petites fabriques
  let texLueur = null;
  function lueur(T) {  // dégradé rond, pour les halos d'étoiles et les nébuleuses
    if (texLueur) return texLueur;
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const g = c.getContext('2d'), d = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    d.addColorStop(0, 'rgba(255,255,255,1)'); d.addColorStop(0.18, 'rgba(255,255,255,.55)'); d.addColorStop(0.5, 'rgba(255,255,255,.12)'); d.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = d; g.fillRect(0, 0, 128, 128);
    texLueur = new T.CanvasTexture(c);
    return texLueur;
  }
  function halo(T, couleur, taille, opacite = 0.8) {
    const s = new T.Sprite(new T.SpriteMaterial({ map: lueur(T), color: couleur, transparent: true, opacity: opacite, depthWrite: false, blending: T.AdditiveBlending }));
    s.scale.setScalar(taille);
    return s;
  }
  let texEclat = null;
  function eclat(T, couleur, taille) {  // rayons en croix d'une étoile
    if (!texEclat) {
      const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
      [[64, 0, 64, 128], [0, 64, 128, 64]].forEach(([x1, y1, x2, y2]) => {
        const d = g.createLinearGradient(x1, y1, x2, y2); d.addColorStop(0, 'rgba(255,255,255,0)'); d.addColorStop(0.5, 'rgba(255,255,255,.9)'); d.addColorStop(1, 'rgba(255,255,255,0)');
        g.strokeStyle = d; g.lineWidth = 2.2; g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
      });
      texEclat = new T.CanvasTexture(c);
    }
    const s = new T.Sprite(new T.SpriteMaterial({ map: texEclat, color: couleur, transparent: true, opacity: 0.7, depthWrite: false, blending: T.AdditiveBlending }));
    s.scale.setScalar(taille); return s;
  }
  function etiquette(T, texte, sous, couleur) {  // nom à taille fixe à l'écran, petite ligne dessous
    const c = document.createElement('canvas'), g = c.getContext('2d');
    // Une carte du ciel : le nom est lisible en premier, les métriques restent en retrait.
    // Dessin en haute résolution, sans dépendance à une police externe.
    const p1 = '500 52px "Segoe UI", system-ui, sans-serif';
    const p2 = '400 35px "Segoe UI", system-ui, sans-serif';
    const tracer = (ligne, y, police, encre) => {
      g.font = police; g.strokeStyle = 'rgba(7, 12, 24, .78)'; g.lineWidth = 6; g.lineJoin = 'round';
      g.strokeText(ligne, c.width / 2, y);
      g.fillStyle = encre; g.fillText(ligne, c.width / 2, y);
    };
    g.font = p1; let w = g.measureText(texte).width;
    g.font = p2; if (sous) w = Math.max(w, g.measureText(sous).width + 43);
    c.width = Math.ceil(w) + 40; c.height = sous ? 132 : 73;
    g.textAlign = 'center'; g.textBaseline = 'middle';
    tracer(texte, 36, p1, '#f4f7ff');
    if (sous) {
      tracer(sous, 104, p2, '#c4cee1');
      // Le trait reprend la teinte de l'astre sans rendre le texte moins lisible.
      const bord = (c.width - g.measureText(sous).width) / 2;
      g.strokeStyle = couleur || '#c4cee1'; g.lineWidth = 5;
      g.beginPath(); g.moveTo(bord - 31, 105); g.lineTo(bord - 13, 105); g.stroke();
    }
    const tex = new T.CanvasTexture(c);
    // TASK-088 : avec les ciels « Cerveau » (ceux qui suivent le cerveau 3D), les noms restent en retrait, comme dans le cerveau
    const doux = window.S2BAtlasStyles && window.S2BAtlasStyles.actuel().famille === 'cerveau';
    const s = new T.Sprite(new T.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, depthTest: false, sizeAttenuation: false, opacity: doux ? 0.68 : 1 }));
    s.userData.estNom = true; s.visible = nomsRendus();
    const h = sous ? 0.047 : 0.028; s.scale.set(h * c.width / c.height, h, 1); s.center.set(0.5, 1); s.renderOrder = 20;
    return s;
  }
  function anneau(T, rayon, couleur, opacite) {  // orbite
    const pts = []; for (let i = 0; i <= 128; i++) { const a = (i / 128) * Math.PI * 2; pts.push(new T.Vector3(Math.cos(a) * rayon, 0, Math.sin(a) * rayon)); }
    return new T.Line(new T.BufferGeometry().setFromPoints(pts), new T.LineBasicMaterial({ color: couleur, transparent: true, opacity: opacite, depthWrite: false }));
  }
  function planete(T, couleur, rayon, cle) {  // sphère basse résolution, bandes et relief selon une graine
    const geo = new T.IcosahedronGeometry(rayon, 3), pos = geo.attributes.position, col = [], v = new T.Vector3();
    const base = new T.Color(couleur), clair = base.clone().offsetHSL(0.02, 0, 0.12), sombre = base.clone().offsetHSL(-0.03, 0.05, -0.16);
    const k = graine(cle), bandes = 3 + Math.floor(k * 5);
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).normalize();
      const bruit = Math.sin(v.x * 7 + k * 20) * Math.cos(v.z * 6 + k * 9) * 0.5 + Math.sin(v.y * bandes * 3 + k * 40) * 0.5;
      const c = bruit > 0.25 ? clair : bruit < -0.3 ? sombre : base;
      col.push(c.r, c.g, c.b);
      pos.setXYZ(i, ...v.multiplyScalar(rayon * (1 + bruit * 0.04)).toArray());
    }
    geo.setAttribute('color', new T.Float32BufferAttribute(col, 3)); geo.computeVertexNormals();
    return new T.Mesh(geo, new T.MeshLambertMaterial({ vertexColors: true, flatShading: true }));
  }

  // ------------------------------------------------------------ monde d'une planète (niveau 3)
  const onde = (x, y, z, k) => Math.sin(x * 1.9 + k * 13.1) * Math.cos(y * 2.3 + k * 7.7) * Math.sin(z * 1.7 + k * 3.3)
    + 0.5 * Math.sin(x * 4.1 - z * 3.7 + k * 5.9) * Math.cos(y * 3.9 + k * 2.1);
  const relief = (v, k) => onde(v.x * 1.2, v.y * 1.2, v.z * 1.2, k) * 0.6 + onde(v.x * 2.7, v.y * 2.7, v.z * 2.7, k + 1) * 0.3 + onde(v.x * 6.1, v.y * 6.1, v.z * 6.1, k + 2) * 0.12;
  function mondePlanete(T, couleur, R, cle) {  // continents, mers, montagnes enneigées : plus de fiches, plus grosse
    const k = graine(cle) * 10, geo = new T.IcosahedronGeometry(R, 9), pos = geo.attributes.position, col = [], v = new T.Vector3();
    const terre = new T.Color(couleur), sable = terre.clone().lerp(new T.Color('#e8d9a8'), 0.55), roche = terre.clone().lerp(new T.Color('#5b5560'), 0.6);
    const neige = new T.Color('#f4f7ff'), mer = terre.clone().offsetHSL(0.45, -0.25, -0.22).lerp(new T.Color('#173a6a'), 0.55), merClaire = mer.clone().offsetHSL(0, 0, 0.1);
    const hauteur = (w) => relief(w, k) + 0.08;
    const rayonDe = (h) => (h < 0 ? R : R * (1 + h * 0.09));
    const centre = new T.Vector3(), a = new T.Vector3();
    for (let i = 0; i < pos.count; i += 3) {  // une couleur par facette : des aplats nets, style maquette
      centre.set(0, 0, 0);
      for (let j = 0; j < 3; j++) centre.add(a.fromBufferAttribute(pos, i + j));
      const h = hauteur(centre.normalize());
      const c = h < 0 ? (h > -0.08 ? merClaire : mer) : h < 0.06 ? sable : h < 0.42 ? terre : h < 0.62 ? roche : neige;
      for (let j = 0; j < 3; j++) {
        v.fromBufferAttribute(pos, i + j).normalize();
        const r = rayonDe(hauteur(v)); pos.setXYZ(i + j, v.x * r, v.y * r, v.z * r);
        col.push(c.r, c.g, c.b);
      }
    }
    geo.setAttribute('color', new T.Float32BufferAttribute(col, 3)); geo.computeVertexNormals();
    const m = new T.Mesh(geo, new T.MeshLambertMaterial({ vertexColors: true, flatShading: true }));
    m.userData.surface = (dir) => { const h = relief(dir, k) + 0.08; return { terre: h >= 0, r: h < 0 ? R : R * (1 + h * 0.09) }; };
    return m;
  }
  // une construction par fiche, selon son genre
  const GENRE_BATI = { recette: 'maison', technique: 'tour', outil: 'atelier', tutoriel: 'phare', info: 'cristal', element_ia: 'dome', astuce: 'arbre' };
  function construction(T, genre, couleur) {
    const g = new T.Group(), mats = [];
    const mat = (c, em) => { const m = new T.MeshLambertMaterial({ color: c, flatShading: true, emissive: em || '#000000' }); mats.push(m); return m; };
    const c = new T.Color(couleur), clair = c.clone().offsetHSL(0, -0.1, 0.18), bois = '#8a6a44', pierre = '#c9c2b6';
    const add = (geo, m, x, y, z) => { const o = new T.Mesh(geo, m); o.position.set(x, y, z); g.add(o); return o; };
    if (genre === 'maison') {
      add(new T.BoxGeometry(1, 0.75, 0.9), mat(pierre), 0, 0.37, 0);
      const toit = add(new T.ConeGeometry(0.85, 0.6, 4), mat(c), 0, 1.05, 0); toit.rotation.y = Math.PI / 4;
      add(new T.BoxGeometry(0.16, 0.4, 0.16), mat('#6b5a4a'), 0.28, 1.15, 0.15);
      add(new T.BoxGeometry(0.22, 0.22, 0.02), mat('#ffd27a', '#c08a20'), -0.22, 0.42, 0.46);
    } else if (genre === 'tour') {
      add(new T.CylinderGeometry(0.32, 0.4, 1.7, 8), mat(pierre), 0, 0.85, 0);
      add(new T.ConeGeometry(0.45, 0.7, 8), mat(c), 0, 2.05, 0);
      add(new T.BoxGeometry(0.14, 0.2, 0.02), mat('#ffd27a', '#c08a20'), 0, 1.3, 0.38);
    } else if (genre === 'atelier') {
      add(new T.BoxGeometry(1.1, 0.6, 0.8), mat(bois), 0, 0.3, 0);
      add(new T.CylinderGeometry(0.03, 0.03, 1.4, 4), mat('#d0d0d0'), 0.35, 1.2, 0);
      add(new T.SphereGeometry(0.12, 8, 6), mat(clair, c), 0.35, 1.95, 0);
      add(new T.CylinderGeometry(0.12, 0.12, 0.5, 6), mat('#7a7a80'), -0.3, 0.85, 0);
    } else if (genre === 'phare') {
      [0, 1, 2].forEach((i) => add(new T.CylinderGeometry(0.3 - i * 0.05, 0.34 - i * 0.05, 0.6, 10), mat(i % 2 ? '#f1f1f1' : c), 0, 0.3 + i * 0.6, 0));
      add(new T.SphereGeometry(0.2, 10, 8), mat('#fff6c8', '#ffcf5a'), 0, 1.95, 0);
    } else if (genre === 'cristal') {
      const cr = add(new T.OctahedronGeometry(0.55, 0), mat(clair, c.clone().multiplyScalar(0.5)), 0, 0.8, 0); cr.scale.y = 1.6;
      add(new T.OctahedronGeometry(0.25, 0), mat(clair, c.clone().multiplyScalar(0.4)), 0.4, 0.35, 0.1);
    } else if (genre === 'dome') {
      add(new T.SphereGeometry(0.6, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), mat(clair, c.clone().multiplyScalar(0.25)), 0, 0, 0);
      const anneau = add(new T.TorusGeometry(0.66, 0.06, 6, 20), mat('#d8dde8'), 0, 0.05, 0); anneau.rotation.x = Math.PI / 2;
    } else {  // arbre
      add(new T.CylinderGeometry(0.08, 0.11, 0.55, 5), mat(bois), 0, 0.27, 0);
      add(new T.IcosahedronGeometry(0.45, 0), mat(c.clone().offsetHSL(0.05, 0, -0.05)), 0, 0.85, 0);
      add(new T.IcosahedronGeometry(0.3, 0), mat(clair), 0.15, 1.2, 0.05);
    }
    g.userData.mats = mats;
    return g;
  }

  // ------------------------------------------------------------ terrain en 2D (niveau 4), dessiné en gros pixels
  const BAS_L = 400, BAS_H = 225;  // résolution « rétro », agrandie sans lissage
  function nuancier(couleur) {
    const toHex = (c) => `#${c.getHexString()}`, T = window.CerveauLibs.THREE, c = new T.Color(couleur);
    return {
      ciel1: toHex(c.clone().offsetHSL(0.5, -0.35, -0.38).lerp(new T.Color('#0b1430'), 0.5)), ciel2: toHex(c.clone().offsetHSL(0.45, -0.25, -0.1).lerp(new T.Color('#7a6aa8'), 0.4)),
      loin: toHex(c.clone().offsetHSL(0.4, -0.3, -0.25)), milieu: toHex(c.clone().offsetHSL(0.1, -0.2, -0.28)),
      herbe: toHex(c.clone().offsetHSL(0, 0.05, -0.05)), herbe2: toHex(c.clone().offsetHSL(0, 0, 0.1)), terre: '#5a3f2c', terre2: '#46301f',
      accent: toHex(c), clair: toHex(c.clone().offsetHSL(0, -0.1, 0.22)),
    };
  }

  // ------------------------------------------------------------ sprites des mondes (surface 2D, en pixels)
  // chaque objet 3D des mondes a son petit dessin : r(x, y, largeur, hauteur, couleur) relatif au pied de l'objet
  const PIXEL_DE = {
    plan_travail: 'table', table: 'table', table_dressage: 'table', coin_nutrition: 'shaker', etabli: 'etabli', evier: 'table',
    cuisiniere: 'marmite', four: 'four', frigo: 'frigo', etagere_epices: 'etagere', etagere: 'etagere',
    banc_muscu: 'halteres', kettlebells: 'kettlebell', tapis_course: 'tapis', tapis_yoga: 'yoga', barre_traction: 'barre', sac_frappe: 'sac',
    baie_serveurs: 'baie', armoire_reseau: 'baie', bureau_ecrans: 'ecran', poste_hacker: 'ecran', mur_ecrans: 'ecran', ecran: 'ecran',
    robot: 'robot', machine: 'machine', plante: 'plante', tableau: 'tableau', chevalet: 'chevalet', fauteuil: 'fauteuil',
    feu_camp: 'feu', tente: 'tente', arbre: 'sapin', micro: 'micro', coffre: 'coffre',
  };
  const SPRITES = {
    table(r, A, C) { r(-10, -9, 20, 2, '#8a6648'); r(-9, -7, 2, 7, '#6e4f36'); r(7, -7, 2, 7, '#6e4f36'); r(-6, -12, 4, 3, A); r(1, -11, 3, 2, C); r(5, -12, 2, 3, '#e85d3a'); },
    shaker(r, A, C) { SPRITES.table(r, A, C); r(-2, -16, 3, 7, A); r(-2, -17, 3, 1, '#ffffff'); },
    etabli(r, A) { r(-11, -9, 22, 3, '#a07850'); r(-10, -6, 2, 6, '#6e4f36'); r(8, -6, 2, 6, '#6e4f36'); r(-11, -22, 22, 12, '#c9a77c'); r(-7, -20, 1, 6, '#555b66'); r(-3, -20, 1, 6, A); r(1, -20, 1, 6, '#2f80ed'); r(5, -19, 3, 2, '#777'); },
    marmite(r, A, C, s, o) { r(-9, -10, 18, 10, '#3b3f48'); r(-9, -11, 18, 1, '#22252c'); r(-5, -17, 10, 6, '#9aa3ad'); r(-6, -17, 12, 1, '#c0c6cd');
      r(-4, -12, 2, 1, '#ff7a2a'); r(2, -12, 2, 1, '#ff7a2a'); const k = Math.floor(s * 3 + o.alea * 5) % 3; r(-2 + k, -22 - k, 2, 2, 'rgba(255,255,255,.6)'); r(1 - k, -25 - k, 2, 2, 'rgba(255,255,255,.4)'); },
    four(r) { r(-8, -16, 16, 16, '#d7d9de'); r(-6, -12, 12, 7, '#ff8a2a'); r(-5, -11, 10, 5, '#ffb35a'); r(-6, -14, 12, 1, '#8b9099'); },
    frigo(r) { r(-6, -24, 12, 24, '#eef1f4'); r(-6, -15, 12, 1, '#c4c9cf'); r(3, -21, 1, 4, '#9aa3ad'); r(3, -12, 1, 5, '#9aa3ad'); },
    etagere(r, A) { r(-9, -24, 18, 24, '#7a5a40'); const cs = ['#b23a2e', '#2f80ed', '#f2c94c', '#6fcf97', A]; for (let i = 0; i < 3; i++) { r(-8, -22 + i * 7, 16, 1, '#5e4430'); for (let j = 0; j < 5; j++) r(-7 + j * 3, -21 + i * 7, 2, 5, cs[(i + j) % 5]); } },
    halteres(r, A) { r(-10, -6, 20, 2, '#2b2e36'); r(-8, -4, 2, 4, '#555b66'); r(6, -4, 2, 4, '#555b66'); r(-11, -14, 22, 1, '#cfd6de'); r(-12, -17, 3, 7, '#1e1f24'); r(9, -17, 3, 7, '#1e1f24'); r(-9, -16, 1, 2, A); },
    kettlebell(r, A) { [-7, 0, 7].forEach((x, i) => { r(x - 3, -6 - i, 6, 6 + i, '#1e1f24'); r(x - 2, -9 - i, 4, 1, '#1e1f24'); r(x - 2, -10 - i, 1, 2, '#1e1f24'); r(x + 1, -10 - i, 1, 2, '#1e1f24'); }); r(-10, 0, 20, 1, A); },
    tapis(r, A, C, s) { r(-10, -3, 20, 3, '#2b2e36'); r(-9, -4, 18, 1, '#121317'); r(6, -18, 2, 15, '#555b66'); r(4, -20, 6, 3, '#3b3f48'); r(5, -19, 4, 1, A);
      const k = Math.floor(s * 12) % 4; for (let i = 0; i < 4; i++) r(-9 + ((i * 5 + k) % 18), -4, 1, 1, '#3a3d46'); },
    yoga(r, A) { r(-11, -2, 22, 2, A); r(-12, -5, 3, 3, A); },
    barre(r) { r(-9, -30, 2, 30, '#555b66'); r(7, -30, 2, 30, '#555b66'); r(-9, -30, 18, 2, '#cfd6de'); },
    sac(r, A, C, s) { const k = Math.round(Math.sin(s * 2.2)); r(-1, -34, 8, 2, '#555b66'); r(5, -32, 1, 4, '#555b66'); r(3 + k, -28, 6, 18, '#b23a2e'); r(4 + k, -27, 1, 16, '#d0574b'); r(-6, -34, 2, 34, '#555b66'); },
    baie(r, A, C, s, o) { r(-7, -28, 14, 28, '#11141b'); for (let i = 0; i < 8; i++) { r(-6, -26 + i * 3, 12, 2, '#1a1f2a'); for (let j = 0; j < 4; j++) if (Math.sin(s * (3 + j) + i * 1.7 + o.alea * 9) > -0.2) r(-5 + j * 2, -26 + i * 3, 1, 1, j % 3 ? A : '#ffb84d'); } },
    ecran(r, A, C, s) { SPRITES.table(r, A, C); r(-8, -22, 16, 10, '#1b1e26'); r(-7, -21, 14, 8, '#0b1020'); const k = Math.floor(s * 4) % 4; for (let i = 0; i < 4; i++) r(-6, -20 + i * 2, 4 + ((i + k) * 5) % 9, 1, i === k ? A : '#9fb3ff'); r(-1, -12, 2, 3, '#1b1e26'); },
    robot(r, A, C, s) { const k = Math.round(Math.sin(s * 2)); r(-4, -18 + k, 8, 8, '#cfd6de'); r(-3, -24 + k, 6, 5, '#e8ecf2'); r(-2, -22 + k, 4, 1, A); r(0, -27 + k, 1, 3, '#9aa3ad'); if (s % 1 > 0.3) r(-1, -28 + k, 2, 1, A); r(-3, -10, 6, 10, '#9aa3ad'); },
    machine(r, A, C, s) { r(-8, -16, 16, 16, '#9aa3ad'); r(-6, -13, 7, 5, '#1b1e26'); r(-5, -12, 5, 3, A); if (s % 1 > 0.4) r(4, -12, 2, 2, A); r(3, -6, 3, 3, '#555b66'); },
    plante(r, A) { r(-4, -6, 8, 6, '#b5651d'); r(-6, -14, 4, 8, '#3f8f4f'); r(-1, -18, 4, 12, '#56a85f'); r(3, -13, 4, 7, '#3f8f4f'); r(0, -20, 2, 2, A); },
    tableau(r, A) { r(-11, -26, 22, 14, '#ffffff'); r(-12, -27, 24, 1, '#9aa3ad'); r(-9, -12, 1, 12, '#9aa3ad'); r(8, -12, 1, 12, '#9aa3ad'); r(-8, -23, 10, 1, '#2d3446'); r(-8, -20, 14, 1, A); r(-8, -17, 7, 1, '#2d3446'); },
    chevalet(r, A) { r(-6, -2, 2, 2, '#8a6648'); r(4, -2, 2, 2, '#8a6648'); r(-5, -24, 1, 22, '#8a6648'); r(4, -24, 1, 22, '#8a6648'); r(-7, -24, 14, 11, '#fffaf0'); r(-5, -21, 4, 3, A); r(0, -19, 5, 4, '#2f80ed'); r(-3, -16, 3, 2, '#f2c94c'); },
    fauteuil(r, A) { r(-8, -8, 16, 8, A); r(-8, -15, 4, 7, A); r(4, -15, 4, 7, A); r(-4, -14, 8, 6, A); r(9, -9, 4, 1, '#8a6648'); r(10, -12, 2, 3, '#ffffff'); },
    feu(r, A, C, s) { r(-6, -2, 12, 2, '#7d8088'); r(-5, -4, 10, 2, '#7a5233'); const k = Math.round(Math.sin(s * 9)); r(-3, -9 - k, 6, 5, '#ff8a2a'); r(-2, -12 - k, 4, 3, '#ffd36a'); r(-1, -14, 2, 2, '#fff3a0'); },
    tente(r, A) { for (let i = 0; i < 10; i++) r(-10 + i, -i * 2, 20 - i * 2, 2, A); r(-2, -8, 4, 8, '#2b2b2b'); },
    sapin(r) { r(-1, -6, 3, 6, '#5b3b24'); r(-7, -14, 15, 8, '#2f6b3f'); r(-5, -20, 11, 6, '#2a5c3a'); r(-3, -25, 7, 5, '#2f6b3f'); },
    micro(r, A, C, s) { r(-4, 0, 8, 1, '#1e1f24'); r(0, -20, 1, 20, '#555b66'); r(-1, -24, 3, 4, '#2d2f35'); if (Math.sin(s * 4) > 0) { r(3, -26, 1, 1, A); r(5, -28, 1, 1, A); } },
    coffre(r, A) { r(-8, -9, 16, 9, '#7a5a40'); r(-8, -11, 16, 2, A); r(-1, -7, 2, 3, '#f2c94c'); },
  };
  // le personnage du monde, en pixels : tenue et couleurs choisies (chef, sportif, hacker…)
  function dessinerPerso(g, px, py, pasA, pe) {
    const f = (x, y, w, h, c) => { g.fillStyle = c; g.fillRect(px + x, py + y, w, h); };
    f(-2 + pasA, -4, 2, 4, pe.bas); f(1 - pasA, -4, 2, 4, pe.bas);
    f(-3, -11, 7, 7, pe.haut); f(-2, -16, 5, 5, pe.tenue === 'hacker' ? '#1b1e26' : pe.peau);
    if (pe.tenue === 'hacker') { f(-3, -17, 7, 2, pe.chapeau); f(-3, -16, 1, 5, pe.chapeau); f(3, -16, 1, 5, pe.chapeau); f(-1, -14, 1, 1, '#36e27a'); f(1, -14, 1, 1, '#36e27a'); return; }
    if (pe.tenue === 'chef') { f(-3, -18, 7, 2, '#ffffff'); f(-2, -22, 5, 4, '#ffffff'); f(-3, -10, 7, 6, '#ffffff'); return; }
    if (pe.tenue === 'sportif') { f(-3, -15, 7, 1, pe.chapeau); f(-4, -10, 1, 4, pe.peau); f(4, -10, 1, 4, pe.peau); return; }
    if (pe.tenue === 'scientifique') { f(-3, -11, 7, 9, '#ffffff'); f(-2, -14, 2, 1, '#222'); f(1, -14, 2, 1, '#222'); f(-3, -17, 7, 1, '#3b2a20'); return; }
    if (pe.tenue === 'jardinier') { f(-5, -17, 11, 1, pe.chapeau); f(-2, -19, 5, 2, pe.chapeau); return; }
    if (pe.tenue === 'campeur') { f(-2, -19, 5, 3, pe.chapeau); f(-5, -10, 2, 5, '#5f6b3a'); return; }
    if (pe.tenue === 'employe') { f(0, -11, 1, 5, pe.chapeau); f(-3, -17, 7, 1, '#3b2a20'); return; }
    if (pe.tenue === 'artisan') { f(-3, -18, 7, 2, pe.chapeau); f(-2, -19, 5, 1, pe.chapeau); f(-3, -5, 7, 1, '#6e4f36'); return; }
    if (pe.tenue === 'artiste') { f(-3, -18, 7, 2, pe.chapeau); f(2, -19, 2, 1, pe.chapeau); return; }
    f(-3, -17, 7, 2, '#2b2f45');
  }

  // ------------------------------------------------------------ ouverture
  async function ouvrir() {
    fermer();
    const T = window.CerveauLibs && window.CerveauLibs.THREE;
    if (!T) return;
    let d;
    try { d = await fetch('/api/graphe', { headers: { 'X-S2B': '1' } }).then((r) => r.json()); } catch { return; }
    const couleurCat = (nom, defaut) => { try { return (window.S2B && window.S2B.couleurRegion(nom)) || defaut; } catch { return defaut; } };
    const extraireRegions = (g) => (g.regions || []).filter((r) => r.fiches > 0).map((r) => ({ ...r, couleur: couleurCat(r.nom, r.couleur) }));
    let regions = extraireRegions(d), neurones = d.neurones || [], lobes = d.lobes || [];
    const generation = window.S2BAtlasGeneration;
    const identiteAtlas = d.atlas_graine || generation.secours();
    const nomFichesLibres = _t('Fiches sans sous-catégorie');
    // chaque catégorie a son monde (cuisine, gym, salle de serveurs…) : l'atlas en prend l'icône, les objets et le personnage
    const mondes = { types: {}, cats: {}, details: {} };
    try {
      const c = await fetch('/api/mondes').then((r) => r.json());
      (c.types || []).forEach((t) => { mondes.types[t.id] = t; });
      (c.categories || []).forEach((x) => { mondes.cats[x.categorie] = x.type; });
    } catch { /* sans les mondes : l'atlas reste comme avant */ }
    async function chargerMonde(cat) {  // postes, objets, couleurs et personnage du monde de la catégorie (une fois)
      if (!cat || String(cat).startsWith('lobe:') || mondes.details[cat]) return mondes.details[cat] || null;
      try { mondes.details[cat] = await fetch(`/api/monde?categorie=${encodeURIComponent(cat)}`).then((r) => (r.ok ? r.json() : null)); } catch { mondes.details[cat] = null; }
      return mondes.details[cat];
    }

    // --- écran
    const z = elt('div', 'atlas-ecran');
    const canvas = elt('canvas', 'atlas-canvas');
    const ariane = elt('div', 'atlas-ariane');
    const navigation = elt('div', 'atlas-navigation');
    const commandes = elt('div', 'atlas-commandes');
    commandes.setAttribute('role', 'group');
    commandes.setAttribute('aria-label', _t('Commandes de l’Atlas'));
    const options = new Map();
    const bouton = (nom, action, id) => {
      const b = elt('button', 'atlas-commande', nom);
      b.type = 'button';
      if (id) {
        b.dataset.panneau = id;
        b.setAttribute('aria-controls', id);
        b.setAttribute('aria-expanded', 'false');
        options.set(id, b);
      }
      b.addEventListener('click', action);
      commandes.append(b);
      return b;
    };
    const ouvrirPanneau = (id) => {
      if (window.S2B) window.S2B.basculerPanneau(id);
    };
    bouton(_t('Apparence'), () => ouvrirPanneau('panneau-apparence'), 'panneau-apparence');
    bouton(_t('Réglages'), () => ouvrirPanneau('panneau-reglages'), 'panneau-reglages');
    const bVeille = bouton(_t('Mode veille'), () => window.S2BVeille?.entrerAtlas());
    bVeille.classList.add('atlas-commande-veille');
    const majOptions = () => {
      for (const [id, b] of options) {
        const actif = !!document.getElementById(id)?.classList.contains('ouvert');
        b.classList.toggle('actif', actif);
        b.setAttribute('aria-expanded', String(actif));
      }
    };
    navigation.append(ariane, commandes);
    const consoleP = elt('div', 'atlas-console');
    consoleP.id = 'atlas-panneau-navigation';
    consoleP.hidden = true;
    const bNavigation = bouton(_t('Navigation'), () => {
      etat.colonneOuverte = !etat.colonneOuverte;
      majNavigation();
    });
    bNavigation.classList.add('atlas-commande-navigation');
    bNavigation.setAttribute('aria-controls', consoleP.id);
    bNavigation.setAttribute('aria-expanded', 'false');
    const tactile = matchMedia('(pointer: coarse)').matches;
    const aide = elt('div', 'atlas-aide', tactile ? _t('Touche une étoile ou une planète pour y entrer · deux doigts pour zoomer · le chemin en haut pour remonter')
      : _t('Roulette : zoomer et changer de niveau · Clic : entrer · Échap : remonter'));
    const aideStandard = aide.textContent;
    aide.id = 'atlas-aide-navigation';
    const bulle = elt('div', 'atlas-bulle'); bulle.hidden = true;
    const x = elt('button', 'atlas-x', '×'); x.title = _t('Retour à la présentation'); x.addEventListener('click', () => versPresentation());
    z.append(canvas, navigation, consoleP, aide, bulle, x);
    // Ne pas recouvrir le graphe si le contexte WebGL de l'Atlas ne peut pas être créé.
    let renderer;
    try { renderer = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); }
    catch {
      window.S2B?.toast?.(_t('La 3D est indisponible. Tes fiches restent accessibles dans le graphe.'));
      return;
    }
    // En entrant dans l’Atlas, rendre sa console accessible même si les réglages étaient ouverts.
    for (const p of document.querySelectorAll('.panneau.ouvert')) window.S2B?.basculerPanneau?.(p.id, false);
    document.body.appendChild(z); document.body.classList.add('atlas-ouvert');
    if (window.S2B && window.S2B.pauserRendu) window.S2B.pauserRendu(true, 'atlas');
    renderer.setPixelRatio(Math.min(1.5, window.devicePixelRatio || 1));
    const scene = new T.Scene(); scene.background = new T.Color('#03040a');
    const camera = new T.PerspectiveCamera(50, 1, 0.1, 6000);
    scene.add(new T.AmbientLight(0xffffff, 0.35));
    // TASK-057 : le fond (ciel peint, étoiles, nuages lointains) suit le style choisi parmi 60 (🎨 dans l'Atlas, Apparence)
    const ST = window.S2BAtlasStyles;
    let style = ST ? ST.actuel() : null, fondStyle = null, arretCiel = null;
    function poserFond() {
      if (fondStyle) { scene.remove(fondStyle); fondStyle.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) { if (o.material.map && o.material.map !== texLueur) o.material.map.dispose(); o.material.dispose(); } }); }
      if (arretCiel) arretCiel();
      fondStyle = new T.Group(); scene.add(fondStyle);
      const st = style || { palette: { fond: '#03040a', c: ['#3b2a7a', '#123a5c', '#4a1f4f'] }, etoiles: 1, bande: 0, nebuleuse: 0.4, graine: 1, inclinaison: 0 };
      scene.background = new T.Color(st.palette.fond);
      if (ST) {
        let cuit = false;
        try {  // la carte graphique calcule le ciel une fois, dans une boîte à 6 faces (net, quelques millisecondes)
          if (etat.cielRT) { etat.cielRT.dispose(); etat.cielRT = null; }
          const rt = new T.WebGLCubeRenderTarget(1024, { generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter });
          const sc = new T.Scene(), mat = new T.ShaderMaterial({ ...ST.shaderCiel(st), side: T.BackSide, depthWrite: false });
          const boule = new T.Mesh(new T.SphereGeometry(5, 96, 48), mat); sc.add(boule);
          new T.CubeCamera(0.1, 20, rt).update(renderer, sc);
          boule.geometry.dispose(); mat.dispose();
          if (T.SRGBColorSpace) rt.texture.colorSpace = T.SRGBColorSpace;
          scene.background = rt.texture; etat.cielRT = rt; cuit = true;
        } catch (e) { console.warn('ciel calculé impossible, peint à la main', e); }
        if (!cuit) {
          const ciel = new T.Mesh(new T.SphereGeometry(3000, 48, 24), new T.MeshBasicMaterial({ side: T.BackSide, depthWrite: false, transparent: true, opacity: 0 }));
          ciel.renderOrder = -10; fondStyle.add(ciel);
          arretCiel = ST.peindreCiel(st, (toile) => {  // repli : peint par tranches; il apparaît en fondu
            const tex = new T.CanvasTexture(toile); tex.colorSpace = T.SRGBColorSpace || tex.colorSpace; tex.anisotropy = 4;
            ciel.material.map = tex; ciel.material.needsUpdate = true; ciel.userData.fondu = performance.now();
          });
          etat.ciel = ciel;
        }
        const { petites, brillantes } = ST.etoilesDuFond(st);
        [[petites, 1.6, 0.85], [brillantes, 3.6, 1]].forEach(([c, taille, op]) => {
          const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(c.p, 3)); g.setAttribute('color', new T.BufferAttribute(c.c, 3));
          fondStyle.add(new T.Points(g, new T.PointsMaterial({ size: taille, sizeAttenuation: false, map: lueur(T), vertexColors: true, transparent: true, opacity: op, depthWrite: false, blending: T.AdditiveBlending })));
        });
      }
      st.palette.c.slice(0, 3).forEach((c, i) => {  // grands nuages colorés très loin : de la profondeur
        const a = i * 2.1 + 0.5, nuage = halo(T, c, 1300, 0.12 + 0.18 * (st.nebuleuse || 0.4));
        nuage.position.set(Math.cos(a) * 1600, (i % 2 ? 300 : -200), Math.sin(a) * 1600); fondStyle.add(nuage);
      });
    }
    const monde = new T.Group(); scene.add(monde);
    const etat = { renderer, scene, camera, z, niveau: null, cat: null, choisis: [], survol: null, az: 0.6, el: 0.75, dist: 300, distCible: 300,
      cible: new T.Vector3(), cibleVoulue: new T.Vector3(), glisse: null, animes: [], fin: false, colonneOuverte: false };
    ouvert = etat;
    etat.majOptions = majOptions;
    window.addEventListener('s2b-panneau', majOptions);
    majOptions();
    poserFond();

    const vider = () => {
      if (etat.niveau === 'sol') { canvas.hidden = false; sol2d.hidden = true; }
      monde.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) { if (o.material.map && o.material.map !== texLueur) o.material.map.dispose(); o.material.dispose(); } });
      monde.clear(); etat.choisis = []; etat.animes = []; etat.survol = null; etat.surfaceClic = null; bulle.hidden = true;
    };
    const majAriane = () => {
      ariane.replaceChildren();
      const pictogramme = (bouton, dessin, texte) => {
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('aria-hidden', 'true');
        svg.setAttribute('focusable', 'false');
        const trace = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        trace.setAttribute('d', dessin); svg.appendChild(trace);
        bouton.replaceChildren(svg, document.createTextNode(texte));
      };
      const b0 = elt('button', 'atlas-ariane-lien');
      pictogramme(b0, 'M12 2v20M2 12h20M5 5l14 14M19 5 5 19', _t('Atlas'));
      b0.addEventListener('click', () => vueStellaire(etat.cat));
      const aa = elt('button', 'atlas-noms');
      aa.title = _t('Clic pour afficher ou cacher les noms écrits');
      aa.setAttribute('aria-label', _t('Noms'));
      aa.addEventListener('click', () => {
        const v = !nomsVisibles();
        if (window.S2B && window.S2B.choisirNoms) window.S2B.choisirNoms(v); else { try { localStorage.setItem('s2b-noms', v ? '1' : '0'); } catch { /* */ } }
        appliquerNoms(v);
      });
      const appliquerNoms = (v) => {
        scene.traverse((o) => { if (o.userData?.estNom) o.visible = v && !etat.veille; });
        aa.classList.toggle('actif', v); aa.setAttribute('aria-pressed', String(v));
      };
      pictogramme(aa, 'M4 5h16M12 5v14M8 19h8', _t('Noms'));
      appliquerNoms(nomsVisibles());
      etat.surNoms = (e) => appliquerNoms(e.detail.visibles);
      const bStyle = elt('button', 'atlas-style-bouton');
      pictogramme(bStyle, 'M4 15c3.5-7 11.5-7 16 0M4 19h16M12 3v5M9.5 5.5h5', _t('Ciel'));
      bStyle.title = _t('Style du ciel ({0} au choix)', ST ? ST.STYLES.length : 0);
      bStyle.addEventListener('click', () => montrerStyles());
      ariane.append(aa, bStyle, b0);
      if (etat.niveau !== 'stellaire' && etat.region) {
        if (etat.niveau === 'systeme') ariane.append(elt('span', 'sep', '›'), elt('b', '', libelleCat(etat.region)));
        else {
          const b1 = elt('button', '', libelleCat(etat.region)); b1.addEventListener('click', () => vueSysteme(etat.region));
          ariane.append(elt('span', 'sep', '›'), b1);
          if (etat.niveau === 'planete') ariane.append(elt('span', 'sep', '›'), elt('b', '', etat.planete.nom));
          else {
            const b2 = elt('button', '', etat.planete.nom); b2.addEventListener('click', () => vuePlanete(etat.region, etat.planete.nom, etat.planete.liste));
            ariane.append(elt('span', 'sep', '›'), b2, elt('span', 'sep', '›'), elt('b', '', _t('au sol')));
          }
        }
      }
    };
    // --- les 60 styles du ciel : une grille d'aperçus par famille; un clic l'applique tout de suite (et le garde)
    function montrerStyles() {
      if (!ST) return;
      let boite = z.querySelector('.atlas-styles');
      if (boite) { boite.remove(); return; }
      boite = elt('div', 'atlas-styles');
      const tete = elt('div', 'atlas-styles-tete');
      const fermerS = elt('button', 'atlas-x-styles', '×'); fermerS.title = _t('Fermer'); fermerS.addEventListener('click', () => boite.remove());
      const hasard = elt('button', 'atlas-action', _t('🎲 Au hasard'));
      hasard.addEventListener('click', () => { const l = ST.STYLES.filter((s) => s.id !== style.id); appliquer(l[Math.floor(Math.random() * l.length)].id); });
      tete.append(elt('b', '', _t('Style du ciel')), hasard, fermerS);
      boite.appendChild(tete);
      ST.FAMILLES.forEach((f) => {
        boite.appendChild(elt('div', 'atlas-styles-famille', ST.nomDe(f.id)));
        const grille = elt('div', 'atlas-styles-grille');
        ST.STYLES.filter((s) => s.famille === f.id).forEach((s) => {
          const b = elt('button', 'atlas-style' + (style && style.id === s.id ? ' choisi' : ''));
          const [c0, c1, c2] = s.palette.c;
          b.style.background = `radial-gradient(circle at 30% 35%, ${c0}${s.nebuleuse > 0.5 ? 'cc' : '66'}, transparent 55%), radial-gradient(circle at 70% 65%, ${c1}${s.nebuleuse > 0.5 ? 'aa' : '55'}, transparent 60%), radial-gradient(circle at 55% 45%, ${c2}55, transparent 35%), ${s.palette.fond}`;
          b.append(elt('span', '', ST.nomDe(s.palette.id)));
          b.title = ST.nom(s);
          b.addEventListener('click', () => appliquer(s.id));
          grille.appendChild(b);
        });
        boite.appendChild(grille);
      });
      navigation.appendChild(boite);
    }
    function appliquer(id) {
      ST.choisir(id);  // garde le choix et prévient (Apparence, autres onglets ouverts)
    }
    const surStyle = () => {
      if (ouvert !== etat) return;
      style = ST.actuel(); poserFond();
      if (etat.niveau === 'stellaire') vueStellaire();
      const boite = z.querySelector('.atlas-styles');
      if (boite) boite.querySelectorAll('.atlas-style').forEach((b) => b.classList.toggle('choisi', b.title === ST.nom(style)));
      if (window.S2B && window.S2B.toast) window.S2B.toast(_t('Style du ciel : {0}', ST.nom(style)));
    };
    addEventListener('s2b-atlas-style', surStyle); etat.surStyle = surStyle;
    function majNavigation() {
      const avant = !consoleP.hidden;
      const globe = !etat.veille && etat.niveau === 'planete' && !!etat.planete?.liste.length;
      const repliable = !etat.veille && etat.niveau !== 'planete';
      consoleP.hidden = !repliable || !etat.colonneOuverte;
      z.classList.toggle('atlas-colonne-ouverte', !consoleP.hidden);
      bNavigation.hidden = !repliable;
      bNavigation.setAttribute('aria-expanded', String(!consoleP.hidden));
      bNavigation.classList.toggle('actif', !consoleP.hidden);
      if (globe) {
        canvas.tabIndex = 0;
        canvas.setAttribute('role', 'button');
        canvas.setAttribute('aria-label', _t('Ouvrir la galerie'));
        canvas.setAttribute('aria-describedby', aide.id);
      } else {
        canvas.removeAttribute('tabindex');
        canvas.removeAttribute('role');
        canvas.removeAttribute('aria-label');
        canvas.removeAttribute('aria-describedby');
      }
      aide.textContent = globe ? _t('Clique sur la planète pour ouvrir la galerie.') : aideStandard;
      if (avant !== !consoleP.hidden) etat.taille?.();
    }
    const panneau = (titre, lignes, actions) => {  // console de bord à droite
      consoleP.replaceChildren();
      if (titre) consoleP.appendChild(elt('div', 'atlas-console-titre', titre));
      lignes.forEach((l) => consoleP.appendChild(typeof l === 'string' ? elt('div', 'atlas-ligne', l) : l));
      (actions || []).forEach((a) => consoleP.appendChild(a));
      majNavigation();
    };
    const ouvrirN = (n, choix = {}) => {
      if (!window.S2B) return false;
      const charger = (valide) => n.lobe ? window.S2B.ouvrirDocument(n.lobe, n.id, valide) : window.S2B.ouvrirFiche(n.id, valide);
      if (!window.S2BAtlasLecture) return charger();
      return window.S2BAtlasLecture.ouvrir({ ...choix, charger });
    };
    const lienFiche = (n) => {
      const b = elt('button', 'atlas-fiche', n.titre);
      b.addEventListener('click', () => ouvrirN(n, { declencheur:b }));
      return b;
    };

    // ------------------------------------------------ niveau 1 : carte stellaire
    function vueStellaire(depuis) {
      etat.voyagePlanete=null;
      vider(); etat.niveau = 'stellaire'; etat.cat = null; majAriane();
      // TASK-056/057 : la carte du ciel continue la présentation, dans le style choisi (🎨) : centre, astres, liens et
      // neurones selon la recette du style; le ciel peint et les étoiles du fond sont posés par poserFond()
      const st = style || { liens: 'faibles', neurones: 'poussiere', astre: 'reel', centre: 'soleil', palette: { c: ['#9b7bff', '#3d6bff', '#ffc0dd'] } };
      const accent = (getComputedStyle(document.documentElement).getPropertyValue('--accent') || '').trim() || '#9b7bff';
      {  // le centre : l'étoile du cerveau (un soleil, une galaxie ou une étoile vive)
        const centre = new T.Group();
        const nomC = etiquette(T, _t('Ton cerveau'), pluriel(neurones.length, 'fiche'), accent); nomC.position.y = -13;
        let h1, ec;
        if (st.centre === 'galaxie') {  // deux bras spiraux de points, un bulbe doré
          const n = 2600, p = new Float32Array(n * 3), c = new Float32Array(n * 3), cA = new T.Color(st.palette.c[0]), cB = new T.Color(st.palette.c[2]), col = new T.Color();
          for (let i = 0; i < n; i++) {
            const bras = i % 2, r = Math.pow(Math.random(), 0.7) * 26, a = r * 0.22 + bras * Math.PI + (Math.random() - 0.5) * 0.7;
            p.set([Math.cos(a) * r + (Math.random() - 0.5) * 2.5, (Math.random() - 0.5) * (3 - r * 0.08), Math.sin(a) * r + (Math.random() - 0.5) * 2.5], i * 3);
            col.copy(cB).lerp(cA, Math.min(1, r / 22)); c.set([col.r, col.g, col.b], i * 3);
          }
          const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('color', new T.BufferAttribute(c, 3));
          const spirale = new T.Points(g, new T.PointsMaterial({ size: 2.2, sizeAttenuation: false, map: lueur(T), vertexColors: true, transparent: true, opacity: 0.9, depthWrite: false, blending: T.AdditiveBlending }));
          h1 = halo(T, '#ffe7b0', 40, 0.75);
          centre.add(spirale, h1, halo(T, st.palette.c[0], 90, 0.25)); centre.userData = { h1, base: 40, phase: 0, tourne: spirale };
        } else {
          const soleil = st.centre === 'soleil', teinte = soleil ? '#ffe9c2' : accent;
          const c0 = new T.Mesh(new T.SphereGeometry(soleil ? 6.5 : 5.5, 28, 18), new T.MeshBasicMaterial({ color: '#ffffff' }));
          h1 = halo(T, teinte, soleil ? 90 : 120, soleil ? 0.65 : 0.55); ec = eclat(T, teinte, soleil ? 55 : 70); if (soleil) ec.material.opacity = 0.35;
          centre.add(halo(T, teinte, 420, soleil ? 0.12 : 0.18), h1, c0, halo(T, '#ffffff', 22, 0.9), ec);
          centre.userData = { h1, ec, base: soleil ? 90 : 120, phase: 0 };
        }
        centre.add(nomC); monde.add(centre); etat.animes.push(centre);
      }
      const tri = [...regions].sort((a, b) => b.fiches - a.fiches);
      const pos = {};
      tri.forEach((r, i) => {  // spirale dorée : les grosses catégories au centre
        const a = i * 2.39996 + 0.4, rr = 52 + Math.sqrt(i) * 60;  // assez loin du centre pour que les noms ne se chevauchent pas
        const p = new T.Vector3(Math.cos(a) * rr, (graine(r.nom) - 0.5) * 26, Math.sin(a) * rr); pos[r.nom] = p;
        const taille = 2.2 + Math.sqrt(r.fiches) * 0.55;
        const g = new T.Group(); g.position.copy(p);
        const coeur = new T.Mesh(new T.SphereGeometry(taille, 24, 16), new T.MeshBasicMaterial({ color: new T.Color(r.couleur).offsetHSL(0, 0, st.astre === 'reel' ? 0.3 : 0.12) }));
        // l'allure de l'astre : réaliste (cœur presque blanc, couronne de sa couleur, rayons fins), orbe, cristal
        const h1 = halo(T, r.couleur, taille * (st.astre === 'cristal' ? 6 : 9), st.astre === 'reel' ? 0.6 : 0.75);
        const h2 = halo(T, '#ffffff', taille * (st.astre === 'cristal' ? 2 : 2.8), st.astre === 'reel' ? 0.75 : 0.6);
        const ec = eclat(T, st.astre === 'reel' ? '#ffffff' : r.couleur, taille * (st.astre === 'cristal' ? 18 : st.astre === 'reel' ? 8 : 11));
        ec.material.opacity = st.astre === 'reel' ? 0.3 : st.astre === 'orbe' ? 0.55 : 0.8;
        const nb = neurones.filter((n) => n.categorie === r.nom).length;
        const sous = new Set(neurones.filter((n) => n.categorie === r.nom && n.sous_categorie).map((n) => n.sous_categorie)).size;
        const nom = etiquette(T, libelleCat(r), `${pluriel(nb, 'fiche')}${sous ? ` · ${pluriel(sous, 'planète')}` : ''}`, r.couleur);
        nom.position.y = -taille * 1.6;
        g.add(coeur, h1, h2, ec, nom);
        g.userData = { pick: { type: 'etoile', region: r, nb, sous }, h1, ec, base: taille * (st.astre === 'cristal' ? 6 : 9), phase: graine(r.nom) * 6 };
        coeur.userData.parent = g;
        monde.add(g); etat.choisis.push(coeur); etat.animes.push(g);
      });
      // routes : les catégories qui partagent des liens (selon le style : aucune, faibles, routes, toutes)
      const cat = Object.fromEntries(neurones.map((n) => [n.id, n.categorie]));
      const routes = {};
      (d.synapses || []).forEach((s) => {
        const a = cat[s.source], b = cat[s.target];
        if (!a || !b || a === b || !pos[a] || !pos[b]) return;
        const k = a < b ? `${a}|${b}` : `${b}|${a}`; routes[k] = (routes[k] || 0) + 1;
      });
      const maxR = Math.max(1, ...Object.values(routes));
      const couleurDe = Object.fromEntries(regions.map((r) => [r.nom, new T.Color(r.couleur)]));
      const fil = (a, b, ca, cb, op) => {  // une ligne fine, en dégradé d'une couleur à l'autre
        const g = new T.BufferGeometry().setFromPoints([a, b]);
        g.setAttribute('color', new T.BufferAttribute(new Float32Array([ca.r, ca.g, ca.b, cb.r, cb.g, cb.b]), 3));
        monde.add(new T.Line(g, new T.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: op, depthWrite: false, blending: T.AdditiveBlending })));
      };
      const forceLiens = { aucun: 0, faibles: 0.35, routes: 1, toutes: 1 }[st.liens] ?? 0.35;
      if (forceLiens) Object.entries(routes).forEach(([k, n]) => { const [a, b] = k.split('|'); fil(pos[a], pos[b], couleurDe[a], couleurDe[b], (0.12 + 0.35 * (n / maxR)) * forceLiens); });
      if (st.liens === 'toutes') { const cA = new T.Color(accent); Object.entries(pos).forEach(([nom, p]) => fil(new T.Vector3(0, 0, 0), p, cA, couleurDe[nom], 0.2)); }
      if (st.neurones !== 'aucun') {  // les neurones : une nuée autour de chaque catégorie (un point par fiche, 90 au plus)
        const nuee = st.neurones === 'nuee', pts = [], cols = [], liens = [], lcols = [];
        tri.forEach((r) => {
          const p = pos[r.nom], c = couleurDe[r.nom], n = Math.max(8, Math.min(90, neurones.filter((x) => x.categorie === r.nom).length)), R0 = 20 + Math.sqrt(n) * 4;
          const ici = [];
          let s0 = Math.floor(graine(r.nom) * 4294967295) >>> 0;  // tirage stable par catégorie (mulberry32 : sans motif visible)
          const alea = () => { s0 = (s0 + 0x6D2B79F5) >>> 0; let t = s0; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
          for (let k = 0; k < n; k++) {
            const u = alea(), v = alea(), w = alea();
            const a = u * Math.PI * 2, rr = R0 * (0.3 + 0.7 * Math.sqrt(v));
            const q = [p.x + Math.cos(a) * rr, p.y + (w - 0.5) * R0 * 0.7, p.z + Math.sin(a) * rr]; ici.push(q);
            pts.push(...q); cols.push(c.r, c.g, c.b);
          }
          if (nuee) ici.forEach((q, k) => [k + 2, k + 5].forEach((j) => {  // synapses courtes entre voisins (comme la page d'ouverture)
            const o = ici[j]; if (!o || Math.hypot(q[0] - o[0], q[1] - o[1], q[2] - o[2]) > R0 * 0.8) return;
            liens.push(...q, ...o); lcols.push(c.r, c.g, c.b, c.r, c.g, c.b);
          }));
        });
        const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(pts), 3)); g.setAttribute('color', new T.BufferAttribute(new Float32Array(cols), 3));
        monde.add(new T.Points(g, new T.PointsMaterial({ size: nuee ? 10 : 4, sizeAttenuation: false, map: lueur(T), vertexColors: true, transparent: true, opacity: nuee ? 0.95 : 0.7, depthWrite: false, blending: T.AdditiveBlending })));
        if (liens.length) {
          const gl = new T.BufferGeometry(); gl.setAttribute('position', new T.BufferAttribute(new Float32Array(liens), 3)); gl.setAttribute('color', new T.BufferAttribute(new Float32Array(lcols), 3));
          monde.add(new T.LineSegments(gl, new T.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.35, depthWrite: false, blending: T.AdditiveBlending })));
        }
      }
      // lobes : des nébuleuses au loin
      const loin = Math.max(120, ...Object.values(pos).map((v) => Math.hypot(v.x, v.z))) + 110;
      lobes.forEach((lb0, i) => {
        const lb = { ...lb0, couleur: (window.S2B && window.S2B.couleurLobe) ? window.S2B.couleurLobe(lb0) : lb0.couleur };
        const a = -0.9 + i * 0.8, p = new T.Vector3(Math.cos(a) * loin, 20, Math.sin(a) * loin);
        const g = new T.Group(); g.position.copy(p);
        for (let k = 0; k < 26; k++) {
          const s = halo(T, lb.couleur || '#c9a227', 30 + graine(`${lb.nom}${k}`) * 50, 0.16);
          s.position.set((graine(`x${k}${lb.nom}`) - 0.5) * 70, (graine(`y${k}`) - 0.5) * 30, (graine(`z${k}${i}`) - 0.5) * 70); g.add(s);
        }
        const nom = etiquette(T, lb.nom, _t("lobe · {0} · clic pour entrer", pluriel(lb.docs || 0, 'document')), lb.couleur || '#c9a227'); nom.position.y = -26; g.add(nom);
        const coeur = new T.Mesh(new T.SphereGeometry(5, 20, 14), new T.MeshBasicMaterial({ color: new T.Color(lb.couleur || '#c9a227').offsetHSL(0, 0, 0.15) }));
        const h1 = halo(T, lb.couleur || '#c9a227', 45, 0.6); g.add(coeur, h1, eclat(T, lb.couleur || '#c9a227', 55));
        const region = { nom: `lobe:${lb.id}`, libelle: lb.nom, couleur: lb.couleur || '#c9a227', fiches: lb.docs || 0, lobe: lb };
        (etat.lobesRegions = etat.lobesRegions || {})[region.nom] = region;  // pour le voyage de la veille
        g.userData = { pick: { type: 'lobe', region, nb: lb.docs || 0 }, h1, base: 45, phase: graine(lb.nom) * 6 };
        coeur.userData.parent = g; etat.choisis.push(coeur); etat.animes.push(g);
        monde.add(g);
      });
      const total = neurones.length;
      panneau(_t('Carte stellaire'), [`${pluriel(regions.length, 'étoile')} · ${pluriel(total, 'fiche')}`,
        lobes.length ? `${pluriel(lobes.length, 'nébuleuse')} (lobes)` : '', _t('Survole une étoile, clique pour entrer dans son système.')].filter(Boolean),
        regions.slice(0, 40).map((r) => { const b = elt('button', 'atlas-action', libelleCat(r)); b.addEventListener('click', () => { vueSysteme(r); etat.distMaxSysteme = etat.distCible * 1.7; }); return b; }));
      etat.cibleVoulue.set(0, 0, 0); etat.distCible = Math.min(620, loin * 1.35); etat.el = 0.42;
      if (depuis && pos[depuis]) { etat.cible.copy(pos[depuis]); etat.dist = 40; }  // on recule depuis le système quitté
      else if (!etat.dejaVuCiel) { etat.dist = 1500; etat.cible.set(0, 0, 0); }  // à l'arrivée : on plonge depuis l'étoile de la présentation
      etat.dejaVuCiel = true;
    }

    // ------------------------------------------------ niveau 2 : système d'une catégorie
    function vueSysteme(region) {
      etat.voyagePlanete=null;
      vider(); etat.niveau = 'systeme'; etat.cat = region.nom; etat.region = region; majAriane();
      let fiches = neurones.filter((n) => n.categorie === region.nom);
      const groupes = Object.create(null);
      fiches.forEach((n) => { if (n.sous_categorie) (groupes[n.sous_categorie] = groupes[n.sous_categorie] || []).push(n); });
      if (region.lobe) {  // un lobe : ses dossiers sont les planètes (les documents se chargent en arrivant sur une planète)
        (region.lobe.dossiers || []).forEach((dos) => { groupes[dos.nom] = Array.from({ length: dos.docs }, (_, i) => ({ id: `${dos.nom}#${i}`, titre: '', lobe: region.lobe.id, aCharger: true })); });
        fiches = Object.values(groupes).flat();
      }
      const planetes = Object.entries(groupes).sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], 'fr'));
      const libres = region.lobe ? [] : fiches.filter((n) => !n.sous_categorie);
      // Une catégorie sans rangement a aussi son monde; la veille suit ce même trajet.
      if (libres.length && !planetes.some(([nom]) => nom === nomFichesLibres)) planetes.push([nomFichesLibres, libres]);
      etat.destinations = {categorie:region.nom, planetes};
      // l'étoile
      const R = 4 + Math.sqrt(Math.min(fiches.length, 200)) * 0.5;
      const mot = region.lobe ? 'document' : 'fiche';
      const soleil = new T.Group();
      soleil.add(new T.Mesh(new T.SphereGeometry(R, 32, 20), new T.MeshBasicMaterial({ color: new T.Color(region.couleur).offsetHSL(0, 0, 0.18) })));
      soleil.add(halo(T, region.couleur, R * 7, 0.95), halo(T, region.couleur, R * 15, 0.4), halo(T, '#ffffff', R * 3.2, 0.6), eclat(T, region.couleur, R * 12));
      const lum = new T.PointLight(0xffffff, 2.2, 0, 0); soleil.add(lum);
      monde.add(soleil);
      const nomS = etiquette(T, libelleCat(region), pluriel(fiches.length, mot), region.couleur); nomS.position.y = -R * 1.3; soleil.add(nomS);
      chargerMonde(region.nom);  // pour les planètes et le sol : les objets du monde, déjà prêts quand on y arrive
      soleil.userData = { pick: { type: 'soleil', region, fiches } };
      etat.choisis.push(soleil.children[0]); soleil.children[0].userData.parent = soleil;
      // les planètes (sous-catégories)
      let rayon = R * 2.6 + 8;
      planetes.forEach(([nom, liste], i) => {
        const taille = 1.3 + Math.sqrt(Math.min(liste.length, region.lobe ? 60 : 1e9)) * 0.55;
        rayon += taille * 2.4 + 5;
        monde.add(anneau(T, rayon, region.couleur, 0.22));
        const teinte = new T.Color(region.couleur).offsetHSL((graine(nom) - 0.5) * 0.18, -0.05, (graine(`${nom}l`) - 0.5) * 0.2);
        const pl = planete(T, teinte, taille, nom);
        const piv = new T.Group(); piv.rotation.y = i * 2.39996 + graine(`${nom}a`) * 0.6;  // bien réparties autour de l'étoile
        const porte = new T.Group(); porte.position.x = rayon; porte.add(pl);
        if (liste.length >= 6) {  // un anneau pour les plus grosses
          const ring = new T.Mesh(new T.RingGeometry(taille * 1.4, taille * 2.1, 40), new T.MeshBasicMaterial({ color: teinte.clone().offsetHSL(0, 0, 0.15), side: T.DoubleSide, transparent: true, opacity: 0.45 }));
          ring.rotation.x = Math.PI / 2.3; porte.add(ring);
        }
        porte.add(halo(T, teinte, taille * 5, 0.25));
        const nomP = etiquette(T, nom, pluriel(liste.length, mot), '#' + teinte.getHexString()); nomP.position.y = -taille * 1.4; porte.add(nomP);
        piv.add(porte); monde.add(piv);
        porte.userData = { pick: { type: 'planete', nom, liste, teinte }, h1: porte.children.find((c) => c.isSprite && c.material.map === texLueur), base: taille * 5, survolable: true };
        pl.userData.parent = porte; etat.choisis.push(pl);
        etat.animes.push({ userData: { orbite: piv, vitesse: 0.05 / Math.sqrt(rayon / 20), planete: pl } });
        etat.animes.push(porte);
      });
      // la ceinture : fiches sans sous-catégorie, un astéroïde chacune
      if (libres.length) {
        rayon += 10;
        const rocher = new T.DodecahedronGeometry(0.85, 0);
        const inst = new T.InstancedMesh(rocher, new T.MeshLambertMaterial({ color: new T.Color(region.couleur).offsetHSL(0, -0.3, 0.05), emissive: new T.Color(region.couleur).multiplyScalar(0.15), flatShading: true }), libres.length);
        const m = new T.Matrix4(), q = new T.Quaternion(), sc = new T.Vector3();
        libres.forEach((n, i) => {
          const a = (i / libres.length) * Math.PI * 2 + graine(n.id) * 0.3, r = rayon + (graine(`${n.id}r`) - 0.5) * 7;
          q.setFromEuler(new T.Euler(graine(n.id) * 6, graine(`${n.id}y`) * 6, 0)); sc.setScalar(0.7 + graine(`${n.id}s`) * 0.9);
          m.compose(new T.Vector3(Math.cos(a) * r, (graine(`${n.id}h`) - 0.5) * 2.5, Math.sin(a) * r), q, sc); inst.setMatrixAt(i, m);
        });
        inst.userData = { pick: { type: 'ceinture', libres }, ceinture: true };
        const ceinture = new T.Group(); ceinture.add(inst); monde.add(ceinture);
        etat.choisis.push(inst); etat.animes.push({ userData: { orbite: ceinture, vitesse: 0.012 } });
        rayon += 6;
      }
      const lignes = [`${pluriel(planetes.length, 'planète')} · ${pluriel(fiches.length, mot)}`];
      if (libres.length) lignes.push(_t("{0} : fiches sans sous-catégorie", pluriel(libres.length, 'astéroïde')));
      if (!planetes.length && !region.lobe) lignes.push(_t('Pas encore de planètes : range cette catégorie en sous-catégories (bouton 🗂 dans le cerveau).'));
      lignes.push(region.lobe ? _t('Chaque planète est un dossier : clic pour y aller.') : (tactile ? _t('Touche une planète pour y aller; un astéroïde pour ouvrir sa fiche.') : _t('Survole une planète; clic sur un astéroïde pour ouvrir sa fiche.')));
      const accesPlanetes = planetes.slice(0, 60).map(([nom, liste]) => {
        const b = elt('button', 'atlas-action', nom);
        b.addEventListener('click', () => allerPlanete(region, nom, liste, null));
        return b;
      });
      if (planetes.length > 1) {
        const [nom, fichesPrincipales]=planetes[0];
        const b = elt('button','atlas-action atlas-action-pilote',_t('Planète principale') + ' : ' + nom);
        b.addEventListener('click',()=>allerPlanete(region, nom, fichesPrincipales, null));
        accesPlanetes.unshift(b);
      }
      panneau(libelleCat(region), lignes, accesPlanetes);
      etat.cibleVoulue.set(0, 0, 0); etat.distCible = Math.max(60, rayon * 1.8); etat.el = 0.6;
      etat.cible.set(0, 0, 0); etat.dist = R * 3;  // on arrive depuis l'étoile
    }

    // ------------------------------------------------ niveau 3 : la planète d'une sous-catégorie
    function vuePlanete(region, nom, liste) {
      const plan = generation.planMonde(identiteAtlas, region.nom, nom === nomFichesLibres ? '#sans-sous-categorie' : nom, libelleCat(region));
      vider(); etat.niveau = 'planete'; etat.region = region; etat.planete = { region, nom, liste, plan }; majAriane();
      const md0 = region && !region.lobe ? mondes.details[region.nom] : null;
      // planète aux couleurs de son monde : verte pour la forêt, chaude pour la cuisine, sombre et néon pour les serveurs…
      const base = md0 ? new T.Color(md0.decor.sol).lerp(new T.Color(md0.decor.accent), 0.25).lerp(new T.Color(region.couleur), 0.2) : new T.Color(region.couleur);
      const teinte = base.offsetHSL((graine(nom) - 0.5) * 0.12, md0 ? 0.05 : -0.05, (graine(`${nom}l`) - 0.5) * 0.2);
      const R = 9 + Math.sqrt(liste.length) * 2.2;  // le monde grossit avec ce que tu apprends
      const soleilLoin = new T.DirectionalLight(0xffffff, 1.6); soleilLoin.position.set(60, 40, 30); monde.add(soleilLoin);
      const sol = window.S2BAtlasRelief?.modele(T, teinte, R, nom, { categorie: region.nom, plan }) || mondePlanete(T, teinte, R, nom);
      monde.add(sol); etat.surfaceClic = sol;
      if (sol.userData.teinteAtmosphere) monde.add(window.S2BAtlasRelief.atmosphere(T, R, sol.userData.teinteAtmosphere));
      if (liste.length) {
        // Choisir une côte ou une plaine du côté caméra, puis ancrer la balise au globe.
        let dir = new T.Vector3(), premier = null;
        for (let i = 0; i < 25; i++) {
          const angle = etat.az + .17 + Math.sin(i*2.4) * Math.min(.72, i*.045);
          dir = new T.Vector3(Math.cos(angle), .25 + Math.sin(i*1.6)*Math.min(.48, i*.03), Math.sin(angle)).normalize();
          if (i === 0) premier = dir.clone();
          if (sol.userData.surface(dir).terre) break;
          if (i === 24) dir = premier;
        }
        const station = new T.Group();
        station.position.copy(dir.clone().multiplyScalar(sol.userData.surface(dir).r + R*.009));
        station.userData.pick = { type: 'diorama' };
        const phare = halo(T, '#ffd38b', R*.30,.90);
        const noyau = new T.Mesh(new T.SphereGeometry(R*.020,16,12), new T.MeshBasicMaterial({color:'#ffe2a6'}));
        const cible = new T.Mesh(new T.SphereGeometry(R*.05,12,8), new T.MeshBasicMaterial({visible:false}));
        cible.userData.parent = station; etat.choisis.push(cible);
        station.add(phare,noyau,cible); sol.add(station);
      }
      const atmo = halo(T, teinte.clone().offsetHSL(0, 0, 0.15), R * 3.1, sol.userData.teinteAtmosphere ? .13 : .32); monde.add(atmo);
      const nuages = new T.Group(); monde.add(nuages);
      for (let i = 0; i < (sol.userData.teinteAtmosphere ? 0 : 14); i++) {  // repli : petits nuages autour de l’ancien globe
        const d = new T.Vector3(graine(`n${i}${nom}`) - 0.5, graine(`m${i}`) - 0.5, graine(`o${i}${nom}`) - 0.5).normalize();
        const puff = new T.Group();
        for (let j = 0; j < 3; j++) { const b = new T.Mesh(new T.IcosahedronGeometry(R * (0.028 + graine(`p${i}${j}`) * 0.022), 0), new T.MeshLambertMaterial({ color: '#ffffff', transparent: true, opacity: 0.85, flatShading: true })); b.position.set(j * R * 0.035, 0, (j % 2) * R * 0.02); puff.add(b); }
        puff.position.copy(d.multiplyScalar(R * 1.3)); puff.lookAt(0, 0, 0); nuages.add(puff);
      }
      etat.animes.push({ userData: { orbite: nuages, vitesse: 0.035 } });
      // une construction par fiche, posée sur la terre ferme : l'objet de son poste dans le monde de la catégorie
      const md = region && !region.lobe ? mondes.details[region.nom] : null;
      const postesMd = md ? Object.fromEntries(md.postes.map((p) => [p.id, p])) : {};
      const objetParDefaut = md && md.postes.length ? md.postes[0].objet : null;
      const objetDuMonde = (f, i) => {
        if (!md || !window.S2BMonde || !window.S2BMonde.objet || i >= 90) return null;  // au-delà de 90 : constructions simples (léger)
        const p = postesMd[md.classement && md.classement[f.id]];
        return window.S2BMonde.objet(p ? p.objet : objetParDefaut, md.decor.accent);
      };
      const S = 0.6 + R * 0.1, up = new T.Vector3(0, 1, 0), n = liste.length;
      // Borner le nombre de repères 3D, sans masquer de fiches dans la pièce.
      const MAX_REPERES_ORBITE = 96;
      const enOrbite = liste.length <= MAX_REPERES_ORBITE ? liste :
        Array.from({ length: MAX_REPERES_ORBITE }, (_, i) => liste[Math.floor(i * n / MAX_REPERES_ORBITE)]);
      enOrbite.forEach((f, i) => {
        let dir, surf;
        const indice = Math.floor(i * n / enOrbite.length);
        let essaisLocaux = 0;
        do {  // spirale de Fibonacci décalée jusqu'à trouver de la terre
          const j = (indice + essaisLocaux * .37) % n, y = 1 - ((j + 0.5) / Math.max(1, n)) * 2, rr = Math.sqrt(Math.max(0, 1 - y * y)), a = j * 2.39996 + graine(nom) * 6;
          dir = new T.Vector3(Math.cos(a) * rr, y * 0.92, Math.sin(a) * rr).normalize(); surf = sol.userData.surface(dir); essaisLocaux++;
        } while (!surf.terre && essaisLocaux < 12);
        const orbiteRealiste = !!sol.userData.teinteAtmosphere;
        const obj = !orbiteRealiste && objetDuMonde(f, i);
        const b = orbiteRealiste ? new T.Group() : obj || construction(T, GENRE_BATI[f.type] || 'arbre', teinte.clone().offsetHSL((graine(f.id) - 0.5) * 0.1, 0, 0));
        if (orbiteRealiste) {
          b.add(halo(T, '#d9e5ce', .28, .68));
          b.add(new T.Mesh(new T.SphereGeometry(.08,8,6), new T.MeshBasicMaterial({ color: '#e2ead9' })));
          b.add(new T.Mesh(new T.SphereGeometry(.26,8,6), new T.MeshBasicMaterial({ visible: false })));
        }
        b.scale.setScalar(obj ? S * 0.8 : S); b.position.copy(dir.clone().multiplyScalar(surf.r + (orbiteRealiste ? R*.009 : -.05))); b.quaternion.setFromUnitVectors(up, dir);
        if (obj) b.rotateY(graine(`${f.id}r`) * Math.PI * 2);
        b.userData.pick = { type: 'batiment', fiche: f };
        b.traverse((o) => { if (o.isMesh) { o.userData.parent = b; etat.choisis.push(o); } });
        sol.add(b); etat.animes.push(b);
      });
      if (n >= 12) {  // une lune pour les mondes bien remplis
        const piv = new T.Group(); const lune = planete(T, '#b9b4c8', R * 0.18, `${nom}lune`); lune.position.x = R * 2.2; piv.add(lune); piv.rotation.z = 0.3; monde.add(piv);
        etat.animes.push({ userData: { orbite: piv, vitesse: 0.08 } });
      }
      etat.animes.push({ userData: { orbite: sol, vitesse: .016, orbite0: -(Date.now() % 1e9) / 1000 * .016 } });
      // La planète est la commande d’ouverture, sans panneau latéral.
      panneau(null, [], []);
      etat.cibleVoulue.set(0, 0, 0); etat.cible.set(0, 0, 0); etat.distCible = R * 3.4; etat.dist = R * 7; etat.el = 0.35; etat.rayonPlanete = R;
    }

    function ouvrirGalerie() {
      const p=etat.planete, gal=window.S2BAtlasGalerie, distanceRetour=etat.distCible;
      if (ouvert!==etat || etat.niveau !== 'planete' || !p?.liste.length || !gal || etat.galerie || etat.diorama || etat.veille || etat.enBas) return false;
      const choix=etat.destinations?.categorie===p.region.nom ? etat.destinations.planetes : [];
      const retour=(focus)=>{
        etat.galerie=null;
        if(ouvert!==etat) return;
        if(etat.planete===p) etat.distCible=distanceRetour;
        if(focus && etat.planete===p) canvas.focus({preventScroll:true});
      };
      bulle.hidden=true;
      etat.galerie=gal.ouvrir({
        conteneur:document.fullscreenElement || document.body, region:p.region.nom,
        libelle:libelleCat(p.region), couleur:p.region.couleur, nom:p.nom, groupes:choix,
        liste:p.liste, mot:p.region.lobe ? 'document' : 'fiche', t:_t, pluriel, ouvrirFiche:ouvrirN, retour
      });
      return true;
    }

    async function ouvrirDiorama({ b, auto, guide = false, restaurerGuide } = {}) {
      const p = etat.planete;
      if (etat.enBas || etat.galerie || etat.diorama || etat.chargeDiorama || !p?.liste.length || ouvert !== etat
          || !!etat.veille !== !!auto || auto?.signal.aborted) { restaurerGuide?.(); return false; }
      const ticket = {};
      etat.chargeDiorama = ticket;
      if (b) b.disabled = true;
      let instance;
      try {
        const mod = await import(moduleDiorama);
        if (ouvert !== etat || etat.planete !== p || etat.niveau !== 'planete' || etat.chargeDiorama !== ticket
            || !!etat.veille !== !!auto || auto?.signal.aborted) return false;
        bulle.hidden = true;
        instance = mod.ouvrirAtelier({
          T, t: _t, planete: p, visiteAuto: auto, parcours: guide,
          sousCategories: etat.destinations?.categorie === p.region.nom ? etat.destinations.planetes.map(([nom]) => nom) : [],
          changerSousCategorie: (nom) => {
            if (ouvert !== etat || etat.planete !== p) return;
            const selection=etat.destinations?.planetes.find(([label])=>label===nom);
            if (!selection || selection[0]===p.nom) return;
            instance.fermer();
            allerPlanete(p.region, selection[0], selection[1], null, true);
          },
          ouvrirFiche: ouvrirN,
          conteneur: document.fullscreenElement || document.body,
          retour: (focus) => {
            if (instance && etat.diorama === instance) etat.diorama = null;
            if (auto && ouvert === etat) {
              etat.enBas = false; z.hidden = !!etat.masque; taille();
            }
            restaurerGuide?.();
            if (focus && !auto && ouvert === etat && etat.niveau === 'planete') {
              etat.distCible = (etat.rayonPlanete || 10) * 3.4;
              if (b?.isConnected) b.focus({ preventScroll: true });
            }
          },
        });
        etat.diorama = instance;
        if (auto) { etat.enBas = true; z.hidden = true; }
        return true;
      } catch (err) {
        console.warn('Atlas Diorama:', err);
        if (!auto) window.S2B?.toast?.(_t('L’atelier 3D n’a pas pu s’ouvrir.'));
        return false;
      } finally {
        if (!instance) restaurerGuide?.();
        if (etat.chargeDiorama === ticket) etat.chargeDiorama = null;
        if (b) b.disabled = false;
      }
    }

    // ------------------------------------------------ niveau 4 : au sol, en 3D (BrainCraft de la planète, TASK-049)
    async function descendre3D(lieu, visite) {  // lieu : la planète (par défaut) ou toute une catégorie { region, nom, liste }
      const p = lieu || etat.planete; if (!p) return false;
      if (!window.S2BBrainCraft?.ouvrirSol) { if (!visite) vueSol(); return false; }
      etat.enBas = true; bulle.hidden = true;
      let ok = false;
      try {
        ok = await window.S2BBrainCraft.ouvrirSol({
          titre: p.nom, categorie: p.region && !p.region.lobe ? p.region.nom : null, couleur: p.region && p.region.couleur,
          chemin: lieu || !p.region ? null : [libelleCat(p.region), p.nom],  // où l'on est : catégorie › planète
          fiches: p.liste, ouvrirFiche: ouvrirN, visite,
          retour: () => { if (ouvert !== etat) return; etat.enBas = false; z.hidden = false; taille(); etat.transition = performance.now(); if (lieu) vueSysteme(p.region); else vuePlanete(p.region, p.nom, p.liste); },
        });
      } catch { /* sans WebGL, rester en orbite pendant la veille */ }
      if (ouvert !== etat || visite?.signal.aborted) return false;
      if (ok && etat.enBas) z.hidden = true;
      else { etat.enBas = false; if (!visite) vueSol(); }
      return !!ok;
    }

    // ------------------------------------------------ secours manuel sans BrainCraft
    const sol2d = elt('canvas', 'atlas-sol'); sol2d.hidden = true; z.insertBefore(sol2d, navigation);
    const ctx = sol2d.getContext('2d');
    const tampon = document.createElement('canvas'); tampon.width = BAS_L; tampon.height = BAS_H; const tc = tampon.getContext('2d');
    function vueSol() {
      const p = etat.planete; if (!p) return;
      etat.niveau = 'sol'; majAriane(); canvas.hidden = true; sol2d.hidden = false; bulle.hidden = true;
      const md = p.region && !p.region.lobe ? mondes.details[p.region.nom] : null;
      const postesMd = md ? Object.fromEntries(md.postes.map((q) => [q.id, q])) : {};
      const spriteDe = (f) => {  // l'objet de son poste, dessiné en pixels (sinon les constructions d'avant)
        if (!md) return GENRE_BATI[f.type] || 'arbre';
        const q = postesMd[md.classement && md.classement[f.id]];
        return PIXEL_DE[q ? q.objet : (md.postes[0] && md.postes[0].objet)] || 'table';
      };
      const pas = 46, objets = p.liste.map((f, i) => ({ fiche: f, x: 70 + i * pas, genre: spriteDe(f), alea: graine(f.id) }));
      let pal = nuancier(new T.Color(p.region.couleur).offsetHSL((graine(p.nom) - 0.5) * 0.18, 0, 0)), nuit = graine(p.nom) > 0.55;
      if (md) {  // les couleurs du monde : son sol, son ciel (ou ses murs), son accent
        const c = (x) => new T.Color(x), hex = (x) => `#${x.getHexString()}`, sol0 = c(md.decor.sol), mur = c(md.decor.murs), acc = c(md.decor.accent);
        nuit = mur.getHSL({}).l < 0.3;
        pal = { ...pal, herbe: hex(sol0.clone().offsetHSL(0, 0.05, 0.08)), herbe2: hex(sol0.clone().offsetHSL(0, 0, 0.16)), terre: hex(sol0.clone().multiplyScalar(0.55)),
          terre2: hex(sol0.clone().multiplyScalar(0.42)), ciel1: hex(mur.clone().multiplyScalar(nuit ? 0.6 : 0.72)), ciel2: hex(mur.clone().lerp(c('#ffffff'), nuit ? 0 : 0.15)),
          loin: hex(mur.clone().lerp(acc, 0.25).multiplyScalar(0.8)), milieu: hex(sol0.clone().lerp(acc, 0.2).multiplyScalar(0.75)), accent: hex(acc), clair: hex(acc.clone().offsetHSL(0, -0.1, 0.22)) };
      }
      etat.sol = { objets, largeur: 140 + p.liste.length * pas, cam: 0, perso: 30, but: null, survol: null, pal, nuit,
        perso2: md ? { tenue: md.tenue, haut: md.perso.haut, bas: md.perso.bas, chapeau: md.perso.chapeau, peau: md.perso.peau || '#f2d2b0', nom: md.nom_perso } : null };
      const remonter = elt('button', 'atlas-action', _t('⬆ Remonter en orbite')); remonter.addEventListener('click', () => vuePlanete(p.region, p.nom, p.liste));
      panneau(_t("{0} — au sol", p.nom), [_t("{0} le long du chemin", pluriel(p.liste.length, 'fiche')), _t('Glisse ou flèches ← → pour marcher; clic sur un objet pour ouvrir sa fiche; roulette arrière pour remonter.')],
        [remonter, ...p.liste.slice(0, 60).map(lienFiche)]);
      taille();
    }
    const solHauteur = (x) => Math.round(BAS_H - 46 + Math.sin(x * 0.013) * 6 + Math.sin(x * 0.041) * 3);
    function dessinerSol(t) {
      const S0 = etat.sol, P = S0.pal, g = tc, s = t / 1000;
      // le personnage marche vers son but; la caméra le suit
      if (!(etat.veille && etat.veille.suiveur)) {  // une fenêtre suiveuse prend la position de la meneuse telle quelle
        if (S0.but != null) { const d = S0.but - S0.perso, v = Math.max(1.4, Math.abs(d) / 25); S0.perso += Math.sign(d) * Math.min(Math.abs(d), v); if (Math.abs(d) < 1) S0.but = null; }
        if (etat.touche) S0.perso = Math.max(10, Math.min(S0.largeur - 10, S0.perso + etat.touche * 1.6));
        S0.cam += (Math.max(0, Math.min(S0.largeur - BAS_L, S0.perso - BAS_L * 0.4)) - S0.cam) * 0.08;
      }
      const cam = Math.round(S0.cam);
      // ciel
      const d = g.createLinearGradient(0, 0, 0, BAS_H); d.addColorStop(0, S0.nuit ? '#070a1a' : P.ciel1); d.addColorStop(1, S0.nuit ? P.ciel1 : P.ciel2);
      g.fillStyle = d; g.fillRect(0, 0, BAS_L, BAS_H);
      if (S0.nuit) { g.fillStyle = '#ffffff'; for (let i = 0; i < 70; i++) { const x = ((i * 97) % BAS_L), y = (i * 53) % 120; if ((s * 2 + i) % 7 > 0.4) g.fillRect(x, y, 1, 1); } }
      g.fillStyle = S0.nuit ? '#e8ecff' : '#fff3c4'; g.fillRect(90, 26, 14, 14); g.fillRect(88, 28, 18, 10); g.fillRect(92, 24, 10, 18);  // astre en pixels (à gauche, hors de la console)
      // montagnes lointaines et collines (parallaxe)
      const couche = (vit, base, amp, freq, coul) => { g.fillStyle = coul; for (let x = 0; x < BAS_L; x += 2) { const wx = x + cam * vit; const h = base + Math.sin(wx * freq) * amp + Math.sin(wx * freq * 2.7 + 1) * amp * 0.4; g.fillRect(x, Math.round(h), 2, BAS_H); } };
      couche(0.2, 118, 16, 0.018, P.loin); couche(0.45, 146, 10, 0.03, P.milieu);
      // arbres du fond
      g.fillStyle = P.milieu; for (let i = 0; i < 30; i++) { const x = Math.round(((i * 71) - cam * 0.6) % (BAS_L + 40) + (BAS_L + 40)) % (BAS_L + 40) - 20; const y = 150 + (i % 3) * 3; g.fillRect(x, y - 14, 2, 14); g.fillRect(x - 4, y - 22, 10, 10); g.fillRect(x - 2, y - 26, 6, 4); }
      // sol : herbe et terre en tuiles
      for (let x = 0; x < BAS_L; x += 4) {
        const wx = x + cam, y = solHauteur(wx);
        g.fillStyle = P.terre; g.fillRect(x, y + 4, 4, BAS_H - y);
        g.fillStyle = P.terre2; if (((wx >> 2) * 7) % 5 === 0) g.fillRect(x, y + 10 + ((wx >> 2) % 4) * 6, 2, 2);
        g.fillStyle = ((wx >> 2) % 3) ? P.herbe : P.herbe2; g.fillRect(x, y, 4, 4);
        if (((wx >> 2) * 13) % 9 === 0) g.fillRect(x + 1, y - 2, 1, 2);
      }
      // les objets (fiches)
      S0.objets.forEach((o) => {
        const x = Math.round(o.x - cam); if (x < -30 || x > BAS_L + 30) return;
        const y = solHauteur(o.x), ici = S0.survol === o, A = P.accent, C = P.clair;
        const r = (cx, cy, w, h, c) => { g.fillStyle = c; g.fillRect(x + cx, y + cy, w, h); };
        if (o.genre === 'maison') { r(-9, -12, 18, 12, '#cfc6b6'); for (let k = 0; k < 6; k++) r(-11 + k * 2, -14 - k * 2, 22 - k * 4, 2, A); r(-2, -7, 4, 7, '#5a3f2c'); r(4, -10, 3, 3, '#ffd27a'); }
        else if (o.genre === 'tour') { r(-5, -26, 10, 26, '#cfc6b6'); r(-6, -30, 12, 4, A); r(-3, -34, 6, 4, A); r(-1, -20, 2, 3, '#ffd27a'); }
        else if (o.genre === 'atelier') { r(-10, -10, 20, 10, '#8a6a44'); r(4, -26, 2, 16, '#cfcfcf'); r(3, -29, 4, 3, C); r(-7, -16, 5, 6, '#77777e'); }
        else if (o.genre === 'phare') { for (let k = 0; k < 4; k++) r(-4 + Math.floor(k / 2), -8 - k * 8, 8 - Math.floor(k / 2) * 2, 8, k % 2 ? '#f1f1f1' : A); r(-3, -38, 6, 5, '#fff3a0'); if (Math.sin(s * 3 + o.alea * 6) > 0) r(3, -37, 12, 2, 'rgba(255,240,160,.5)'); }
        else if (o.genre === 'cristal') { const h = 4 + Math.round(Math.sin(s * 2 + o.alea * 6)); r(-2, -18 - h, 4, 18, C); r(-4, -14 - h, 8, 10, C); r(-1, -16 - h, 1, 6, '#ffffff'); r(3, -6, 4, 6, A); }
        else if (o.genre === 'dome') { r(-10, -6, 20, 6, C); r(-8, -10, 16, 4, C); r(-5, -12, 10, 2, C); r(-3, -9, 2, 2, '#ffffff'); r(-11, -1, 22, 1, '#d8dde8'); }
        else if (SPRITES[o.genre]) SPRITES[o.genre](r, A, C, s, o);
        else { r(-1, -10, 3, 10, '#7a5233'); r(-7, -20, 15, 10, A); r(-5, -24, 11, 4, A); r(-3, -26, 7, 2, C); }
        if (ici) { g.fillStyle = '#ffffff'; const yy = y - 46 + Math.round(Math.sin(s * 5) * 2); g.fillRect(x - 1, yy, 3, 5); g.fillRect(x - 3, yy, 7, 2); }  // flèche au-dessus
      });
      // le personnage (petit explorateur)
      const px = Math.round(S0.perso - cam), py = solHauteur(S0.perso), pasA = (S0.but != null || etat.touche) ? Math.round(Math.sin(s * 14)) : 0;
      const pe = S0.perso2;
      if (pe) dessinerPerso(g, px, py, pasA, pe);
      else {
        g.fillStyle = '#2b2f45'; g.fillRect(px - 2 + pasA, py - 4, 2, 4); g.fillRect(px + 1 - pasA, py - 4, 2, 4);
        g.fillStyle = P.accent; g.fillRect(px - 3, py - 11, 7, 7); g.fillStyle = '#f2d2b0'; g.fillRect(px - 2, py - 16, 5, 5);
        g.fillStyle = '#2b2f45'; g.fillRect(px - 3, py - 17, 7, 2); g.fillStyle = '#c9a227'; g.fillRect(px - 5, py - 10, 2, 5);
      }
      // agrandi sans lissage : des vrais gros pixels
      ctx.imageSmoothingEnabled = false;
      const o = etat.veille && etat.veille.vue;
      if (o) {  // veille sur plusieurs écrans : la scène couvre la grande toile, collée en bas (le sol reste visible)
        const k = Math.max(o.W / BAS_L, o.H / BAS_H), visW = o.W / k, visH = o.H / k;
        const sx = (BAS_L - visW) / 2 + o.ox / k, sy = (BAS_H - visH) + o.oy / k;
        ctx.fillStyle = '#000'; ctx.fillRect(0, 0, sol2d.width, sol2d.height);
        ctx.drawImage(tampon, sx, sy, innerWidth / k, innerHeight / k, 0, 0, sol2d.width, sol2d.height);
      } else ctx.drawImage(tampon, 0, 0, sol2d.width, sol2d.height);
    }
    const objetSous = (ev) => {
      const r = sol2d.getBoundingClientRect(), wx = (ev.clientX - r.left) / r.width * BAS_L + etat.sol.cam, wy = (ev.clientY - r.top) / r.height * BAS_H;
      let mieux = null, dm = 14;
      etat.sol.objets.forEach((o) => { const dd = Math.abs(o.x - wx); if (dd < dm && wy > solHauteur(o.x) - 44 && wy < solHauteur(o.x) + 6) { dm = dd; mieux = o; } });
      return mieux;
    };
    sol2d.addEventListener('pointermove', (ev) => {
      if (etat.glisseSol) { etat.sol.perso = Math.max(10, Math.min(etat.sol.largeur - 10, etat.sol.perso - (ev.clientX - etat.glisseSol.x) * BAS_L / sol2d.getBoundingClientRect().width)); etat.glisseSol.bouge = etat.glisseSol.bouge || Math.abs(ev.clientX - etat.glisseSol.x) > 3; etat.glisseSol.x = ev.clientX; return; }
      const o = objetSous(ev); etat.sol.survol = o; sol2d.style.cursor = o ? 'pointer' : 'grab';
      if (!o) { bulle.hidden = true; return; }
      bulle.textContent = _t("{0} — clic pour ouvrir", o.fiche.titre); bulle.style.left = `${ev.clientX + 14}px`; bulle.style.top = `${ev.clientY + 14}px`; bulle.hidden = false;
    });
    sol2d.addEventListener('pointerdown', (ev) => { etat.glisseSol = { x: ev.clientX, bouge: false }; sol2d.setPointerCapture(ev.pointerId); });
    sol2d.addEventListener('pointerup', (ev) => {
      const bouge = etat.glisseSol && etat.glisseSol.bouge; etat.glisseSol = null; if (bouge) return;
      const o = objetSous(ev); if (!o) return;
      etat.sol.but = o.x - 8; ouvrirN(o.fiche);
    });
    sol2d.addEventListener('wheel', (ev) => { ev.preventDefault(); if (ev.deltaY > 0 && etat.planete) vuePlanete(etat.planete.region, etat.planete.nom, etat.planete.liste); else etat.sol.perso = Math.min(etat.sol.largeur - 10, etat.sol.perso + 30); }, { passive: false });
    etat.fleches = (ev) => {
      if (ouvert !== etat || etat.niveau !== 'sol') return;
      if (ev.type === 'keydown' && (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft')) { etat.touche = ev.key === 'ArrowRight' ? 1 : -1; etat.sol.but = null; ev.preventDefault(); }
      if (ev.type === 'keyup' && (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft')) etat.touche = 0;
    };
    window.addEventListener('keydown', etat.fleches); window.addEventListener('keyup', etat.fleches);

    // ------------------------------------------------ interactions
    const ray = new T.Raycaster(), souris = new T.Vector2();
    const viser = (ev, inclureSurface = false) => {
      const r = canvas.getBoundingClientRect();
      if (!r.width || !r.height) return null;
      souris.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(souris, camera);
      const h = ray.intersectObjects(etat.choisis, false)[0];
      if (!h) return inclureSurface && etat.niveau === 'planete' && etat.surfaceClic
        && ray.intersectObject(etat.surfaceClic,false).length ? {type:'diorama'} : null;
      // Ne jamais choisir un repère masqué derrière le globe. Calculer la collision
      // avec le relief seulement lorsqu'un repère a été visé.
      if (etat.niveau === 'planete' && etat.surfaceClic) {
        const devant = ray.intersectObject(etat.surfaceClic, false)[0];
        if (devant && devant.distance + .015 < h.distance) return inclureSurface ? {type:'diorama'} : null;
      }
      if (h.object.userData.ceinture) return { ...h.object.userData.pick, fiche: h.object.userData.pick.libres[h.instanceId] };
      const g = h.object.userData.parent;
      return g ? { ...g.userData.pick, objet: g } : null;
    };
    canvas.addEventListener('pointermove', (ev) => {
      if (etat.veille) return;
      if (etat.glisse) {
        etat.az += (ev.clientX - etat.glisse.x) * 0.005; etat.el = Math.max(0.12, Math.min(1.45, etat.el + (ev.clientY - etat.glisse.y) * 0.004));
        if (Math.abs(ev.clientX - etat.glisse.x) + Math.abs(ev.clientY - etat.glisse.y) > (ev.pointerType === 'touch' ? 14 : 3)) etat.glisse.bouge = true;  // un doigt bouge toujours un peu
        etat.glisse.x = ev.clientX; etat.glisse.y = ev.clientY; return;
      }
      const p = viser(ev, etat.niveau === 'planete');
      etat.survol = p && p.objet ? p.objet : null;
      canvas.style.cursor = p ? 'pointer' : '';
      if (!p) { bulle.hidden = true; return; }
      bulle.textContent = p.type === 'etoile' ? _t("{0} — {1} · clic pour entrer", libelleCat(p.region), pluriel(p.nb, 'fiche'))
        : p.type === 'planete' ? `${p.nom} — ${pluriel(p.liste.length, p.liste[0] && p.liste[0].aCharger ? 'document' : 'fiche')}`
        : p.type === 'lobe' ? _t("{0} — {1} · clic pour entrer", libelleCat(p.region), pluriel(p.nb, 'document'))
        : p.type === 'ceinture' ? _t("{0} — clic pour ouvrir", p.fiche.titre)
        : p.type === 'diorama' || p.type === 'batiment' ? _t('Ouvrir la galerie')
        : p.type === 'soleil' ? _t("{0} — clic : sa planète principale", libelleCat(p.region)) : `${libelleCat(p.region)}`;
      bulle.style.left = `${ev.clientX + 14}px`; bulle.style.top = `${ev.clientY + 14}px`; bulle.hidden = false;
    });
    canvas.addEventListener('pointerdown', (ev) => { if (etat.veille) return; etat.glisse = { x: ev.clientX, y: ev.clientY, bouge: false }; canvas.setPointerCapture(ev.pointerId); });
    canvas.addEventListener('pointercancel', () => { etat.glisse = null; });
    canvas.addEventListener('pointerup', (ev) => {
      if (etat.veille) return;
      const bouge = etat.glisse && etat.glisse.bouge; etat.glisse = null;
      if (bouge) return;
      const p = viser(ev,true); if (!p) return;
      if (p.type === 'etoile') entrerSysteme(p.region, p.objet);
      else if (p.type === 'ceinture') ouvrirN(p.fiche);
      else if (p.type === 'diorama' || p.type === 'batiment') ouvrirGalerie();
      else if (p.type === 'lobe') entrerSysteme(p.region, p.objet);
      else if (p.type === 'planete') allerPlanete(etat.region, p.nom, p.liste, p.objet);
      else if (p.type === 'soleil') {
        const premiere = etat.destinations?.planetes[0];
        if (premiere) allerPlanete(p.region, premiere[0], premiere[1], null);
      }
    });
    canvas.addEventListener('keydown', (ev) => {
      if (etat.niveau !== 'planete' || etat.veille || ev.repeat || !['Enter', ' '].includes(ev.key)) return;
      ev.preventDefault(); ev.stopPropagation(); ouvrirGalerie();
    });
    async function allerPlanete(region, nom, liste, objet) {
      const depuisColonne=consoleP.contains(document.activeElement);
      const voyage={}; etat.voyagePlanete=voyage;
      if (objet) { etat.cibleVoulue.copy(objet.getWorldPosition(new T.Vector3())); etat.distCible = 10; }
      etat.transition = performance.now();
      if (liste[0] && liste[0].aCharger) {  // dossier d'un lobe : on va chercher ses documents (au plus 150)
        try {
          const g = await fetch(`/api/lobes/${encodeURIComponent(region.lobe.id)}/graphe`, { headers: { 'X-S2B': '1' } }).then((r) => r.json());
          const dans = (g.neurones || []).filter((n) => (nom === '(racine)' ? !String(n.id).includes('/') : String(n.id).startsWith(`${nom}/`)));
          liste = dans.slice(0, 150).map((n) => ({ id: n.id, titre: n.titre || String(n.id).split('/').pop(), type: 'info', lobe: region.lobe.id }));
        } catch { liste = []; }
        if (!liste.length) { if(ouvert===etat && etat.voyagePlanete===voyage) window.S2B?.toast?.(_t('Documents introuvables pour l’instant.')); return; }
      }
      setTimeout(() => {
        if (ouvert !== etat || etat.voyagePlanete !== voyage) return;
        vuePlanete(region, nom, liste);
        if (depuisColonne && canvas.tabIndex === 0) canvas.focus({preventScroll:true});
      }, 420);
    }
    canvas.addEventListener('wheel', (ev) => {
      ev.preventDefault();
      // molette vers l'avant sur une étoile ou une planète visée : on y entre (sans avoir à la poursuivre au centre)
      if (ev.deltaY < 0 && !etat.transition0) {
        const v = viser(ev);
        if (v && (v.type === 'etoile' || v.type === 'lobe') && etat.niveau === 'stellaire') { etat.transition0 = true; setTimeout(() => { etat.transition0 = false; }, 900); entrerSysteme(v.region, v.objet); return; }
        if (v && v.type === 'planete' && etat.niveau === 'systeme') { etat.transition0 = true; setTimeout(() => { etat.transition0 = false; }, 900); allerPlanete(etat.region, v.nom, v.liste, v.objet); return; }
      }
      // tout au loin, reculer encore ramène à la page de présentation (l'étoile centrale), sans rien recharger
      if (etat.niveau === 'stellaire' && ev.deltaY > 0 && etat.distCible >= 899) { etat.recul = (etat.recul || 0) + 1; if (etat.recul >= 3) { versPresentation(); return; } }
      else etat.recul = 0;
      etat.distCible = Math.max(12, Math.min(900, etat.distCible * (ev.deltaY > 0 ? 1.12 : 0.89)));
      if (etat.niveau === 'stellaire' && ev.deltaY < 0 && etat.distCible < 70) {  // on plonge vers l'étoile la plus proche du centre
        const proche = etoileAuCentre(); if (proche) entrerSysteme(proche.userData.pick.region, proche);
      } else if (etat.niveau === 'systeme' && ev.deltaY > 0 && etat.distCible > (etat.distMaxSysteme || 600)) vueStellaire(etat.cat);
      else if (etat.niveau === 'planete') {
        const R = etat.rayonPlanete || 10;
        if (ev.deltaY < 0 && etat.distCible < R * 1.55 && !etat.descente) { etat.transition = performance.now(); etat.descente = true; setTimeout(() => { etat.descente = false; if (ouvert === etat && etat.niveau === 'planete' && !etat.veille) ouvrirDiorama(); }, 300); }
        else if (ev.deltaY > 0 && etat.distCible > R * 7) vueSysteme(etat.region);
        etat.distCible = Math.max(R * 1.45, etat.distCible);
      }
    }, { passive: false });
    function etoileAuCentre() {
      let mieux = null, dm = Infinity; const v = new T.Vector3();
      etat.animes.forEach((g) => { if (!g.userData || !g.userData.pick || g.userData.pick.type !== 'etoile') return; v.copy(g.position).project(camera); const dd = Math.hypot(v.x, v.y); if (dd < dm) { dm = dd; mieux = g; } });
      return dm < 0.6 ? mieux : null;
    }
    function entrerSysteme(region, objet) {
      if (objet) { etat.cibleVoulue.copy(objet.position); etat.distCible = 18; }
      etat.transition = performance.now();
      setTimeout(() => { if (ouvert === etat) { vueSysteme(region); etat.distMaxSysteme = etat.distCible * 1.7; } }, 420);
    }
    etat.clavier = (ev) => {
      if (ev.key !== 'Escape' || ouvert !== etat || etat.enBas || etat.diorama || etat.masque || window.S2BAtlasLecture?.actif() || window.S2BVeille?.actif()) return;
      if(etat.galerie){ev.preventDefault();ev.stopImmediatePropagation();etat.galerie.fermer();return;}
      // En veille, Échap doit arriver au gestionnaire plein écran même si l'Atlas a été ouvert avant lui.
      if (document.body.classList.contains('plein-ecran') && window.S2BPleinEcran) { window.S2BPleinEcran(false); ev.stopImmediatePropagation(); ev.preventDefault(); return; }
      if (document.querySelector('#panneau-fiche.ouvert, #panneau-apparence.ouvert, #panneau-reglages.ouvert')) return;
      const styles = z.querySelector('.atlas-styles');
      if (styles) { styles.remove(); ev.stopImmediatePropagation(); ev.preventDefault(); return; }
      ev.stopImmediatePropagation(); ev.preventDefault();
      if (etat.niveau === 'sol') vuePlanete(etat.planete.region, etat.planete.nom, etat.planete.liste);
      else if (etat.niveau === 'planete') { vueSysteme(etat.region); bNavigation.focus({preventScroll:true}); }
      else if (etat.niveau === 'systeme') vueStellaire(etat.cat); else versPresentation();
    };
    window.addEventListener('keydown', etat.clavier, true);
    etat.ecouteNoms = (e) => { if (etat.surNoms) etat.surNoms(e); };
    window.addEventListener('s2b-noms', etat.ecouteNoms);
    const taille = () => {
      const w = z.clientWidth, h = z.clientHeight;
      if (!w || !h) return;  // caché (au sol) : on garde la dernière taille, sinon la vue reste noire au retour
      renderer.setSize(w, h, false); camera.aspect = w / h;
      const o = etat.veille && etat.veille.vue;
      if (o) { camera.aspect = o.W / o.H; camera.setViewOffset(o.W, o.H, o.ox, o.oy, w, h); }  // veille : sa part de la grande toile
      else {
        const decal = w > 900 && !consoleP.hidden && !etat.veille ? 160 : 0;  // la scène se centre dans la partie libre, à gauche de la console
        camera.setViewOffset(w, h, decal, 0, w, h);
      }
      camera.updateProjectionMatrix();
      sol2d.width = w; sol2d.height = h;
    };
    etat.taille = taille; window.addEventListener('resize', taille); taille();

    // ------------------------------------------------ boucle
    const t0 = performance.now(); let tPrec = t0;
    // Revue 057 : les noms ne se chevauchent jamais. À chaque image, ils sont posés à l'écran par ordre de priorité
    // (ordre de création : le centre, puis les plus grosses catégories); un nom qui en touche un autre glisse
    // à droite, à gauche ou plus bas; sans place libre, il s'estompe. La place gagnée est gardée tant qu'elle reste libre.
    const PLACES = [[0.5, 1], [-0.04, 1], [1.04, 1], [0.5, 2.05], [-0.04, 2.05], [1.04, 2.05]];
    const vPos = new T.Vector3();
    function desencombrer() {
      if (!nomsRendus()) return;
      const r = renderer.domElement, W = r.clientWidth, H = r.clientHeight; if (!W || !H) return;
      const f = camera.projectionMatrix.elements[5] * H / 2, poses = [];
      let n = 0;
      monde.traverse((o) => {
        if (!o.userData || !o.userData.estNom || n > 120) return;
        n++;
        let vis = true; for (let q = o; q; q = q.parent) if (!q.visible) { vis = false; break; }
        if (!vis) return;
        const u = o.userData; if (!u.c0) u.c0 = [o.center.x, o.center.y];
        o.getWorldPosition(vPos).project(camera);
        if (vPos.z > 1 || Math.abs(vPos.x) > 1.3 || Math.abs(vPos.y) > 1.3) return;
        const ax = (vPos.x + 1) / 2 * W, ay = (1 - vPos.y) / 2 * H, w = o.scale.x * f, h = o.scale.y * f;
        const boite = ([cx, cy]) => ({ g: ax - cx * w, d: ax + (1 - cx) * w, h: ay - (1 - cy) * h, b: ay + cy * h });
        const libre = (b) => !poses.some((a) => b.g < a.d - 2 && b.d > a.g + 2 && b.h < a.b - 2 && b.b > a.h + 2);
        const essais = u.place != null ? [u.place, ...PLACES.keys()] : [...PLACES.keys()];
        let choix = -1;
        for (const i of essais) { if (u.c0[0] !== 0.5 && i) break; if (libre(boite(PLACES[i]))) { choix = i; break; } }
        const i = choix < 0 ? 0 : choix, [cx, cy] = u.c0[0] !== 0.5 ? u.c0 : PLACES[i];
        const premiere = u.place == null; o.center.set(cx, cy); u.place = i;
        const op = choix < 0 ? 0.28 : 1;  // première image : tout de suite (jamais deux noms superposés à l'arrivée)
        o.material.opacity = premiere ? op : o.material.opacity + (op - o.material.opacity) * 0.25;
        poses.push({ ...boite([cx, cy]), estompe: choix < 0 });
      });
      etat.nomsPoses = poses;  // pour les essais : où chaque nom a été posé
    }
    function boucle(t) {
      if (ouvert !== etat) return;
      if (document.hidden || etat.masque || window.S2BAtlasLecture?.actif() || (etat.diorama && !etat.veille)) { tPrec = t; requestAnimationFrame(boucle); return; }  // graphe en veille
      // Même lorsque BrainCraft dessine, la veille garde le contrôle du retour en orbite.
      if (etat.veille?.tour) voyager(t);
      if (etat.enBas || etat.galerie) { tPrec = t; requestAnimationFrame(boucle); return; }
      const s = (t - t0) / 1000, dt = Math.min(0.1, (t - tPrec) / 1000); tPrec = t;
      const k = 1 - Math.pow(0.92, dt * 60);
      if (!(etat.veille && etat.veille.suiveur)) {
        etat.dist += (etat.distCible - etat.dist) * k; etat.cible.lerp(etat.cibleVoulue, k);
        if (!etat.glisse) etat.az += dt * (etat.veille ? 0.05 : 0.025);
      }
      const au = etat.veille && window.S2B && window.S2B.audio ? window.S2B.audio() : null, son = au && au.actif ? au : null;
      camera.position.set(etat.cible.x + Math.cos(etat.az) * Math.cos(etat.el) * etat.dist, etat.cible.y + Math.sin(etat.el) * etat.dist,
        etat.cible.z + Math.sin(etat.az) * Math.cos(etat.el) * etat.dist);
      camera.lookAt(etat.cible);
      if (etat.ciel && etat.ciel.userData.fondu) { const k = Math.min(1, (performance.now() - etat.ciel.userData.fondu) / 900); etat.ciel.material.opacity = k; if (k >= 1) { etat.ciel.material.transparent = false; etat.ciel.userData.fondu = 0; } }
      etat.animes.forEach((g, i) => {
        const u = g.userData || {};
        if (u.tourne) u.tourne.rotation.y = s * 0.03;  // la galaxie du centre tourne lentement
        if (u.anim && u.pick && u.pick.type === 'batiment') u.anim(s);
        if (u.orbite) {  // réglée sur l'heure : toutes les fenêtres (veille sur plusieurs écrans) voient la même chose
          const h = (Date.now() % 1e9) / 1000;
          u.orbite.rotation.y = (u.orbite0 ?? (u.orbite0 = graine(`${i}:${u.vitesse}`) * 6)) + h * u.vitesse; if (u.planete) u.planete.rotation.y = h * 0.4;
        }
        if (u.mats) {  // construction survolée : elle s'allume et grandit un peu
          const vise = g === etat.survol ? 1 : 0; u.allume = (u.allume || 0) + (vise - (u.allume || 0)) * 0.2;
          if (u.base == null) u.base = g.scale.x;
          g.scale.setScalar(u.base * (1 + u.allume * 0.35));
          u.mats.forEach((m) => { if (!m.userData.em0) m.userData.em0 = m.emissive.clone(); m.emissive.copy(m.userData.em0).lerp(new T.Color('#ffffff'), u.allume * 0.35); });
        }
        if (u.h1) {  // survol : l'astre s'allume dans sa couleur
          const vise = g === etat.survol ? 1 : 0; u.allume = (u.allume || 0) + (vise - (u.allume || 0)) * 0.15;
          let respire = u.phase != null ? 1 + Math.sin(s * 1.3 + u.phase) * 0.06 : 1;
          if (son) { const b = son.bandes[Math.floor((u.phase || 0) * 2) % son.bandes.length] || 0; respire *= 1 + b * 0.45 + son.coup * 0.25; }  // la musique fait pulser les astres
          u.h1.scale.setScalar(u.base * respire * (1 + u.allume * 0.6));
          u.h1.material.opacity = (u.survolable ? 0.25 : 0.75) + u.allume * 0.5;
          if (u.ec) { u.ec.material.rotation = s * 0.05 + u.phase; u.ec.material.opacity = 0.45 + Math.sin(s * 2 + u.phase) * 0.15 + u.allume * 0.4; }
        }
      });
      const fondu = etat.transition ? Math.max(0, 1 - (t - etat.transition) / 900) : 0;
      z.style.setProperty('--fondu', fondu.toFixed(3));
      if (etat.niveau !== 'sol') desencombrer();
      if (etat.niveau === 'sol') dessinerSol(t); else renderer.render(scene, camera);
      requestAnimationFrame(boucle);
    }
    // ------------------------------------------------ veille : voyage automatique, plusieurs écrans
    function arreterVisite3D() {
      const v = etat.visite3D; if (!v) return;
      etat.visite3D = null; v.abort();
      window.S2BBrainCraft?.fermerVisite?.(v.signal);
      etat.enBas = false; z.hidden = !!etat.masque; taille();
    }
    etat.arreterVisite3D = arreterVisite3D;
    function visiterEnVeille(tr) {
      if (!etat.planete?.liste.length || etat.visite3D || etat.echecVisite === etat.planete) return;
      const v = new AbortController();
      v.mode = 'braincraft';
      etat.visite3D = v;
      const abreger = () => { if (!v.signal.aborted && tr) tr.fin = Math.min(tr.fin, performance.now() + 5500); };
      descendre3D(null, {
        signal: v.signal,
        vue: () => etat.veille?.vue,
        arrivee: () => { if (!v.signal.aborted && tr) tr.fin = performance.now() + 11000; },
        inaccessible: abreger,
      }).then((ok) => { if (!ok && !v.signal.aborted) { etat.echecVisite = etat.planete; arreterVisite3D(); if (tr) tr.fin = performance.now() + 2500; } });
    }
    function visiterDioramaEnVeille(tr, debut = Date.now()) {
      const p = etat.planete;
      if (!p?.liste.length || etat.visite3D || etat.echecVisite === p || etat.chargeDiorama) return;
      const v = new AbortController();
      v.debut = debut;
      v.mode = 'diorama';
      etat.visite3D = v;
      if (tr) tr.fin = performance.now() + 18000;
      ouvrirDiorama({ auto: { signal: v.signal, debut, vue: () => etat.veille?.vue } }).then((ok) => {
        if (ok || v.signal.aborted || ouvert !== etat) return;
        arreterVisite3D();
        if (etat.veille?.suiveur) { etat.echecVisite = p; return; }
        etat.echecVisite = p;
        if (tr) tr.fin = performance.now()+2200;
      });
    }
    function voyager(t) {
      // parcours complet, en boucle : chaque catégorie (et chaque lobe), chacune de ses planètes dans l'ordre,
      // la planète, la surface et l’intérieur du diorama, puis la planète suivante.
      const v = etat.veille, tr = v.tourEtat || (v.tourEtat = { phase: 'stellaire', fin: t + 6000, ri: 0, pi: 0 });
      if (etat.transition && t - etat.transition < 900) return;
      if (t < tr.fin) {  // entre deux étapes : la caméra respire (hauteur qui ondule)
        etat.el = Math.max(0.15, Math.min(1.2, (tr.el0 = tr.el0 ?? etat.el) + Math.sin(t / 5200) * 0.18));
        return;
      }
      tr.el0 = null;
      const ordre = [...regions, ...Object.values(etat.lobesRegions || {})].sort((a, b) => !!a.lobe - !!b.lobe || (b.fiches || 0) - (a.fiches || 0));  // les lobes à la fin
      const region = ordre[tr.ri % Math.max(1, ordre.length)];
      const suivanteCategorie = () => { tr.ri = (tr.ri + 1) % Math.max(1, ordre.length); tr.pi = 0; vueStellaire(etat.cat); tr.phase = 'stellaire'; tr.fin = t + 6000; };
      if (!region) { tr.fin = t + 3000; return; }
      if (tr.phase === 'stellaire') {
        const g = etat.animes.find((x) => x.userData && x.userData.pick && (x.userData.pick.type === 'etoile' || x.userData.pick.type === 'lobe') && x.userData.pick.region.nom === region.nom);
        if (g) { entrerSysteme(region, g); tr.phase = 'systeme'; tr.fin = t + (tr.pi ? 4000 : 9000); } else suivanteCategorie();
      } else if (tr.phase === 'systeme') {
        const planetes = etat.animes.filter((g) => g.userData && g.userData.pick && g.userData.pick.type === 'planete')
          .sort((a, b) => String(a.userData.pick.nom).localeCompare(String(b.userData.pick.nom), 'fr'));
        if (tr.pi < planetes.length) {
          const g = planetes[tr.pi], p = g.userData.pick;
          allerPlanete(region, p.nom, p.liste, g); tr.phase = 'planete'; tr.fin = t + 9000;
        } else suivanteCategorie();
      } else if (tr.phase === 'planete') {
        if (etat.niveau === 'planete' && etat.planete) {
          tr.phase = 'sol3d'; tr.fin = t + 48000; visiterDioramaEnVeille(tr);
        } else { tr.pi++; tr.phase = 'systeme'; tr.fin = t + 500; }
      } else {
        arreterVisite3D();
        tr.pi++; vueSysteme(region); tr.phase = 'systeme'; tr.fin = t + 4000;
      }
    }
    etat.partage = () => ({ niveau: etat.niveau, cat: etat.cat, visite3D: !!etat.visite3D, visiteMode: etat.visite3D?.mode, visiteDebut: etat.visite3D?.debut, planete: (etat.niveau === 'planete' || etat.niveau === 'sol') && etat.planete ? etat.planete.nom : null,
      cible: etat.cible.toArray(), az: etat.az, el: etat.el, dist: etat.dist,
      sol: etat.niveau === 'sol' && etat.sol ? { perso: etat.sol.perso, cam: etat.sol.cam, survol: etat.sol.survol ? etat.sol.objets.indexOf(etat.sol.survol) : -1 } : null });
    etat.poser = (p) => {  // fenêtre suiveuse : même niveau, même astre, même caméra que la meneuse
      if (!p) return;
      const suiveur = etat.veille?.suiveur;
      if (suiveur && !p.visite3D) etat.echecVisite = null;
      if (suiveur && p.niveau === 'sol') p = { ...p, niveau: 'planete', sol: null };
      if (suiveur && etat.visite3D && (!p.visite3D || (p.visiteMode && p.visiteMode !== etat.visite3D.mode) || p.cat !== etat.cat || p.planete !== etat.planete?.nom)) arreterVisite3D();
      const region = p.cat && (regions.find((r) => r.nom === p.cat) || (etat.lobesRegions || {})[p.cat]);
      const ici2 = (etat.niveau === 'planete' || etat.niveau === 'sol') && etat.planete ? etat.planete.nom : null;
      if (p.niveau !== etat.niveau || p.cat !== etat.cat || (p.planete || null) !== ici2) {
        const cle = `${p.niveau}|${p.cat}|${p.planete}`;
        if (p.niveau === 'stellaire' || !region) vueStellaire();
        else if (p.niveau === 'systeme') vueSysteme(region);
        else if (p.niveau === 'sol' && etat.niveau === 'planete' && ici2 === p.planete) vueSol();
        else if (etat.chargePour !== cle) {  // une fois seulement (les documents d'un lobe se chargent un moment)
          etat.chargePour = cle;
          if (etat.niveau !== 'systeme' || etat.cat !== p.cat) vueSysteme(region);
          const g = etat.animes.find((x) => x.userData && x.userData.pick && x.userData.pick.type === 'planete' && x.userData.pick.nom === p.planete);
          if (g) {
            const L = g.userData.pick.liste;
            if (L[0] && L[0].aCharger) allerPlanete(region, p.planete, L, null);
            else { vuePlanete(region, p.planete, L); if (p.niveau === 'sol') vueSol(); }
          }
        }
      } else etat.chargePour = null;
      if (suiveur && p.visite3D && etat.niveau === 'planete' && etat.cat === p.cat && etat.planete?.nom === p.planete) {
        visiterDioramaEnVeille(null, p.visiteDebut);
      }
      if (p.sol && etat.niveau === 'sol' && etat.sol) {  // même endroit sur le chemin que la meneuse
        etat.sol.perso = p.sol.perso; etat.sol.cam = p.sol.cam; etat.sol.but = null;
        etat.sol.survol = p.sol.survol >= 0 ? etat.sol.objets[p.sol.survol] || null : null;
      }
      etat.cible.fromArray(p.cible); etat.cibleVoulue.fromArray(p.cible);
      etat.az = p.az; etat.el = p.el; etat.dist = etat.distCible = p.dist;
    };
    etat.regleVeille = (v) => {
      if (v && !etat.veille) { window.S2BAtlasLecture?.fermer(); etat.galerie?.fermer({focus:false}); etat.diorama?.fermer(); }
      if (v && etat.veille?.tourEtat) v.tourEtat = etat.veille.tourEtat;
      etat.veille = v || null;
      if (!v) { arreterVisite3D(); etat.echecVisite = null; }
      etat.surNoms?.({ detail: { visibles: nomsVisibles() } });
      z.classList.toggle('atlas-veille', !!v);
      majNavigation();
      if (v) { bulle.hidden = true; etat.survol = null; z.querySelector('.atlas-styles')?.remove(); }
      taille();
    };
    etat.masquer = (v) => {
      v = !!v;
      if (!!etat.masque === v) return;
      etat.masque = v;
      z.hidden = v;
      document.body.classList.toggle('atlas-ouvert', !v);
      if (window.S2B && window.S2B.pauserRendu) window.S2B.pauserRendu(!v, 'atlas');
      if (!v) taille();
    };
    etat.ecran = (nom) => {
      const g = etat.animes.find((x) => x.userData && x.userData.pick && (x.userData.pick.region?.nom === nom || x.userData.pick.nom === nom));
      if (!g || !g.getWorldPosition) return null;
      const v = g.getWorldPosition(new T.Vector3()).project(camera), r = canvas.getBoundingClientRect();
      return { x: r.left + (v.x + 1) / 2 * r.width, y: r.top + (1 - v.y) / 2 * r.height };
    };
    function versPresentation() {  // la page de présentation par-dessus, puis l'Atlas se ferme dessous
      if (window.S2BOuverture && window.S2BOuverture.loin && !etat.veille) { window.S2BOuverture.loin(); setTimeout(() => { if (ouvert === etat) fermer(); }, 700); }
      else fermer();
    }
    // aller directement à une planète (essais, et plus tard la voix) : catégorie, sous-catégorie, descendre au sol ?
    etat.aller = (cat, nom, sol) => {
      const region = regions.find((r) => r.nom === cat); if (!region) return false;
      vueSysteme(region);
      if (!nom) return true;
      const liste = neurones.filter((n) => n.categorie === cat && n.sous_categorie === nom); if (!liste.length) return false;
      vuePlanete(region, nom, liste);
      if (sol) { if (etat.veille) return false; ouvrirGalerie(); }
      return true;
    };
    etat.majCatalogue = ({detail: g}) => {
      if (!g || ouvert !== etat || !Array.isArray(g.regions)) return;
      if (g.atlas_graine && g.atlas_graine !== identiteAtlas) { fermer(); return; }
      const nouvelles = extraireRegions(g);
      const signature = (r) => r.map((x) => x.nom + ':' + x.fiches).join('|');
      const change = signature(nouvelles) !== signature(regions);
      regions = nouvelles; neurones = g.neurones || []; lobes = g.lobes || [];
      if (change && etat.niveau === 'stellaire' && !etat.veille) vueStellaire();
    };
    window.addEventListener('s2b-atlas-catalogue', etat.majCatalogue);
    vueStellaire();
    // Le lanceur de la copie pilote peut amener directement à la planète des repas rapides, sans modifier le démarrage normal.
    if (piloteAtelier && !accueilPiloteJoue && !etat.veille) {
      accueilPiloteJoue = true;
      const cat = mondesPilote.get(paramsPilote.get('monde')) || '01_COOKING_RECIPES';
      const repere = neurones.find((n) => n.categorie === cat && (cat === '01_COOKING_RECIPES' ? n.sous_categorie === 'Quick meals' : n.sous_categorie));
      if (repere) etat.aller(repere.categorie, repere.sous_categorie);
      if (repere && parcoursDecouverte && !etat.veille) lancerParcoursDecouverte();
    }
    requestAnimationFrame(boucle);

    function lancerParcoursDecouverte() {
      const depart = etat.planete;
      const a11y = matchMedia('(prefers-reduced-motion: reduce)').matches;
      let annule = false, timer = 0, ancien = null;
      function courant() { return ouvert === etat && etat.planete === depart && etat.niveau === 'planete' && !etat.veille && !etat.diorama; }
      function restaurer() {
        z.classList.remove('atlas-approche-guide');
        if (ancien && ouvert === etat && etat.planete === depart) etat.distCible = ancien.dist;
      }
      function arreter() { annule = true; clearTimeout(timer); nettoyer(); restaurer(); }
      function nettoyer() {
        window.removeEventListener('pointerdown', arreter, true);
        window.removeEventListener('keydown', arreter, true);
      }
      window.addEventListener('pointerdown', arreter, true);
      window.addEventListener('keydown', arreter, true);
      function attendreEntree(tentatives = 0) {
        if (annule || !courant() || tentatives > 30) { nettoyer(); return; }
        if (document.getElementById('ouverture')) { timer = setTimeout(() => attendreEntree(tentatives + 1), 250); return; }
        if (document.querySelector('#panneau-fiche.ouvert, #panneau-reglages.ouvert')) { nettoyer(); return; }
        timer = setTimeout(() => {
          if (annule || !courant()) { nettoyer(); return; }
          if (!a11y) {
            ancien = {dist: etat.distCible};
            etat.distCible = etat.rayonPlanete * 1.66;
            z.classList.add('atlas-approche-guide');
          }
          timer = setTimeout(() => {
            nettoyer();
            if (annule || !courant()) { restaurer(); return; }
            ouvrirDiorama({ guide: true, restaurerGuide: restaurer });
          }, a11y ? 20 : 1150);
        }, a11y ? 250 : 1250);
      }
      attendreEntree();
    }
  }

  function fermer() {
    const e = ouvert; if (!e) return;
    e.arreterVisite3D?.();
    window.S2BAtlasLecture?.fermer(null,false);
    ouvert = null;
    e.galerie?.fermer({focus:false});
    e.diorama?.fermer();
    window.removeEventListener('keydown', e.clavier, true);
    window.removeEventListener('s2b-noms', e.ecouteNoms);
    window.removeEventListener('s2b-atlas-catalogue', e.majCatalogue);
    window.removeEventListener('s2b-panneau', e.majOptions);
    window.removeEventListener('resize', e.taille);
    if (e.fleches) { window.removeEventListener('keydown', e.fleches); window.removeEventListener('keyup', e.fleches); }
    e.scene.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); });
    if (e.surStyle) removeEventListener('s2b-atlas-style', e.surStyle);
    if (e.cielRT) e.cielRT.dispose();
    e.renderer.dispose(); try { e.renderer.forceContextLoss(); } catch { /* */ } e.z.remove(); document.body.classList.remove('atlas-ouvert');
    if (window.S2B && window.S2B.pauserRendu) window.S2B.pauserRendu(false, 'atlas');
    if (e.enBas && window.S2BBrainCraft) window.S2BBrainCraft.fermer();
  }

  window.S2BAtlas = { ouvrir, fermer, ouvert: () => !!ouvert, _etat: () => ouvert, ecran: (nom) => (ouvert ? ouvert.ecran(nom) : null), niveau: () => ouvert && ouvert.niveau,
    // veille : { tour, suiveur, vue: { W, H, ox, oy } } — null pour revenir à l'atlas normal
    veille: (v) => { if (ouvert) ouvert.regleVeille(v); },
    masquer: (v) => { if (ouvert) ouvert.masquer(v); },
    partage: () => (ouvert && ouvert.partage ? ouvert.partage() : null),
    poser: (p) => { if (ouvert && ouvert.poser) ouvert.poser(p); },
    aller: (cat, nom, sol) => (ouvert && ouvert.aller ? ouvert.aller(cat, nom, sol) : false) };
  window.addEventListener('s2b-atlas', () => ouvrir());

  // visiteur invité (TASK-043; repris de BrainCraft, retiré en TASK-088) : ?braincraft=1 → on arrive dans l'Atlas
  // dès que le cerveau est chargé, avec un mot d'accueil. (Le nom du paramètre reste pour les liens déjà envoyés.)
  if (new URLSearchParams(location.search).get('braincraft') === '1') {
    addEventListener('s2b-graphe', () => {
      setTimeout(() => {
        // l'ouverture encore à l'écran plongera elle-même dans l'Atlas à la fin de son animation (revue 043)
        if (window.S2BAtlas && !(window.S2BOuverture && window.S2BOuverture.ouverte())) window.S2BAtlas.ouvrir();
        if (document.documentElement.hasAttribute('data-distant')) {
          fetch('/api/info', { cache: 'no-store' }).then((r) => r.json()).then((i) => {
            if (window.S2B && window.S2B.toast) window.S2B.toast(_t('🪐 Bienvenue dans l’Atlas de {0} ! Choisis une étoile, puis une planète pour voir ses fiches.', i.appareil || ''), '#5dd39e');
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
})();
