/* Évolution d'une catégorie (prototype) : le camp de bushcraft se construit avec ce que tu apprends.
   Chaque étape débloquée par tes fiches (nœud, bâche, feu, bois, eau, abri, cuisine, orientation, nuit) ajoute
   un élément animé au camp, et le campeur fait ce qu'il vient d'apprendre. « Rejouer » reconstruit le camp
   dans l'ordre des dates de tes fiches. Scène 3D en formes simples (three.js déjà chargé). */
(() => {
  'use strict';
  const L = window.CerveauLibs;
  if (!L || !L.THREE) return;
  const T = L.THREE;
  const $ = (s) => document.querySelector(s);
  const elt = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  const sombre = () => document.documentElement.dataset.theme !== 'clair';
  const DATE = (d) => { const j = /^\d{4}-\d{2}-\d{2}/.exec(String(d || '')); const x = j ? new Date(`${j[0]}T12:00:00`) : null; return x && !Number.isNaN(x.getTime()) ? x.toLocaleDateString(S2B_LOCALE, { day: 'numeric', month: 'long' }) : ''; };

  let ouvert = null;  // { renderer, scene, camera, objets, ... } quand la scène est ouverte

  // ------------------------------------------------------------ petites pièces de décor
  const mat = (c, o = {}) => new T.MeshLambertMaterial({ color: c, flatShading: true, ...o });
  function cylindre(r1, r2, h, c, seg = 7) { return new T.Mesh(new T.CylinderGeometry(r1, r2, h, seg), mat(c)); }
  function sapin(h = 5) {
    const g = new T.Group();
    const tronc = cylindre(0.18, 0.25, h * 0.35, '#5b3b24'); tronc.position.y = h * 0.17; g.add(tronc);
    const vert = sombre() ? '#1f4d34' : '#2f6b3f';
    [[1.6, 0.42], [1.25, 0.62], [0.85, 0.8]].forEach(([r, y], i) => {
      const c = new T.Mesh(new T.ConeGeometry(r * h / 5, h * 0.42, 7), mat(i % 2 ? vert : '#2a5c3a'));
      c.position.y = h * y; g.add(c);
    });
    return g;
  }
  function buche(l = 1.6, r = 0.16) { const b = cylindre(r, r, l, '#7a5233', 6); b.rotation.z = Math.PI / 2; return b; }
  function pierre(s = 0.3) { const p = new T.Mesh(new T.DodecahedronGeometry(s, 0), mat('#7d8088')); p.scale.y = 0.7; return p; }
  function lueur(couleur, taille) {
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'); const d = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    d.addColorStop(0, 'rgba(255,255,255,1)'); d.addColorStop(0.3, 'rgba(255,255,255,.5)'); d.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = d; g.fillRect(0, 0, 64, 64);
    const s = new T.Sprite(new T.SpriteMaterial({ map: new T.CanvasTexture(c), color: couleur, transparent: true, depthWrite: false, blending: T.AdditiveBlending }));
    s.scale.setScalar(taille); return s;
  }

  // ------------------------------------------------------------ le campeur
  function campeur() {
    const g = new T.Group();
    const peau = mat('#e2b48c'), veste = mat('#b23a2e'), pantalon = mat('#34384f'), botte = mat('#3a2a1e');
    const jambe = (x) => { const j = new T.Group(); const m = new T.Mesh(new T.BoxGeometry(0.22, 0.8, 0.24), pantalon); m.position.y = -0.4; j.add(m);
      const b = new T.Mesh(new T.BoxGeometry(0.26, 0.16, 0.34), botte); b.position.set(0, -0.82, 0.05); j.add(b); j.position.set(x, 0.9, 0); return j; };
    const jg = jambe(-0.14), jd = jambe(0.14);
    const corps = new T.Mesh(new T.BoxGeometry(0.62, 0.78, 0.36), veste); corps.position.y = 1.3;
    const carreaux = new T.Mesh(new T.BoxGeometry(0.64, 0.08, 0.38), mat('#2a1f1f')); carreaux.position.y = 1.15;
    const tete = new T.Mesh(new T.SphereGeometry(0.24, 10, 8), peau); tete.position.y = 1.92;
    const tuque = new T.Mesh(new T.ConeGeometry(0.25, 0.32, 8), mat('#2c6e8f')); tuque.position.y = 2.18;
    const pompon = new T.Mesh(new T.SphereGeometry(0.07, 6, 5), mat('#f2f2f2')); pompon.position.y = 2.36;
    const bras = (x) => { const b = new T.Group(); const m = new T.Mesh(new T.BoxGeometry(0.17, 0.66, 0.2), veste); m.position.y = -0.33; b.add(m);
      const main = new T.Mesh(new T.SphereGeometry(0.09, 6, 5), peau); main.position.y = -0.7; b.add(main); b.position.set(x, 1.66, 0); return b; };
    const bg = bras(-0.42), bd = bras(0.42);
    const sac = new T.Mesh(new T.BoxGeometry(0.5, 0.6, 0.26), mat('#5f6b3a')); sac.position.set(0, 1.35, -0.3);
    g.add(jg, jd, corps, carreaux, tete, tuque, pompon, bg, bd, sac);
    g.userData = { jg, jd, bg, bd, tete, corps };
    return g;
  }
  const GESTE_COIN = { sous_terre: 'bois', neige: 'bois', tipi: 'bache', hamac: 'bache', peche: 'orientation', piege: 'feu', fumoir: 'cuisine' };
  function marcher(c, s) {  // jambes et bras qui balancent, petit rebond
    const u = c.userData, k = Math.sin(s * 9);
    u.jg.rotation.x = k * 0.6; u.jd.rotation.x = -k * 0.6;
    u.bg.rotation.set(-k * 0.5, 0, 0.05); u.bd.rotation.set(k * 0.5, 0, -0.05);
    u.tete.rotation.set(0, 0, 0); c.position.y = Math.abs(Math.cos(s * 9)) * 0.06;
  }
  function animerCampeur(c, action, s) {
    const u = c.userData;
    if (action && action.startsWith('v:')) action = GESTE_COIN[action.slice(2)] || null;
    u.tete.rotation.x = 0;
    u.corps.scale.y = 1 + Math.sin(s * 2) * 0.015;
    u.tete.rotation.y = Math.sin(s * 0.5) * 0.4;
    u.bg.rotation.set(0, 0, 0); u.bd.rotation.set(0, 0, 0); c.position.y = 0;
    if (action === 'feu' || action === 'eau' || action === 'cuisine') {  // accroupi, souffle sur le feu
      c.position.y = -0.35; u.jg.rotation.x = -0.9; u.jd.rotation.x = -0.9;
      u.bg.rotation.x = -1.1 + Math.sin(s * 3) * 0.1; u.bd.rotation.x = -1.1 + Math.cos(s * 3) * 0.1;
    } else if (action === 'bois') {  // fend du bois
      u.jg.rotation.x = 0; u.jd.rotation.x = 0;
      const k = (Math.sin(s * 3) + 1) / 2;
      u.bg.rotation.x = -2.6 + k * 2.2; u.bd.rotation.x = -2.6 + k * 2.2;
    } else if (action === 'noeud' || action === 'bache') {  // tire sur la corde
      u.jg.rotation.x = 0; u.jd.rotation.x = 0;
      u.bg.rotation.x = -2.2 + Math.sin(s * 4) * 0.25; u.bd.rotation.x = -2.0 + Math.cos(s * 4) * 0.25;
    } else if (action === 'orientation') {  // lit la carte
      u.bg.rotation.x = -1.2; u.bd.rotation.x = -1.2; u.tete.rotation.x = 0.35;
    } else {  // regarde autour, respire
      u.jg.rotation.x = 0; u.jd.rotation.x = 0;
      u.bg.rotation.z = 0.1 + Math.sin(s) * 0.05; u.bd.rotation.z = -0.1 - Math.sin(s) * 0.05;
    }
  }

  // ------------------------------------------------------------ les éléments débloqués
  const POSTES = {  // où se tient le campeur pour chaque action
    noeud: [-4.2, 0, -3.9, -0.3], bache: [3.1, 0, -5.4, -Math.PI / 2], feu: [0, 0, 0.6, Math.PI], bois: [-3.2, 0, 2.2, 0.6],
    eau: [1.0, 0, 1.0, -2.6], abri: [5.5, 0, -0.4, Math.PI], cuisine: [-0.9, 0, 0.9, 2.4], orientation: [-5.6, 0, -2.0, -2.4], nuit: [-4.6, 0, -0.6, -1.2],
  };
  function piquetHauban(grp, x, y, z, xp, zp) {
    const piquet = new T.Mesh(new T.ConeGeometry(0.05, 0.4, 5), mat('#c9c2b0')); piquet.rotation.x = Math.PI; piquet.position.set(xp, 0.12, zp); grp.add(piquet);
    const fin = new T.Vector3(xp, 0.1, zp), debut = new T.Vector3(x, y, z);
    const hauban = cylindre(0.012, 0.012, debut.distanceTo(fin), '#e8e0c8', 3);
    hauban.position.copy(debut).add(fin).multiplyScalar(0.5); hauban.lookAt(fin); hauban.rotateX(Math.PI / 2); grp.add(hauban);
  }
  function poserBache(b) {  // bâche standard en A sur la faîtière, pans jusqu'au sol, piquets et haubans aux coins
    const toile = mat(sombre() ? '#4f86c0' : '#3a72a8', { side: T.DoubleSide, emissive: sombre() ? '#14283f' : '#0a1626' });  // bleue : se voit sur l'herbe comme sur la terre
    const LARG = 3.6, H = 1.9, BAS = 0.2, ECART = 1.55;  // largeur le long de la corde, hauteur, bas des pans, demi-ouverture
    const long = Math.hypot(ECART, H - BAS), angle = Math.atan2(ECART, H - BAS);
    [1, -1].forEach((signe) => {
      const geo = new T.PlaneGeometry(LARG, long, 10, 4);
      const m = new T.Mesh(geo, toile); m.position.set(0, (H + BAS) / 2, -5 + signe * ECART / 2); m.rotation.x = -signe * angle;
      m.userData.flotte = geo; b.add(m);
    });
    const ourlet = cylindre(0.02, 0.02, LARG, '#24527d', 4); ourlet.rotation.z = Math.PI / 2; ourlet.position.set(0, H + 0.02, -5); b.add(ourlet);
    [-1, 1].forEach((sx) => [-1, 1].forEach((sz) => {
      const x = sx * LARG / 2, z = -5 + sz * ECART;
      piquetHauban(b, x, BAS, z, x + sx * 0.5, z + sz * 0.6);
    }));
  }
  function poserFeu(f) {  // cercle de pierres et bûches croisées
    const st = f.userData.structure;
    for (let i = 0; i < 9; i++) { const p = pierre(0.28); const a = (i / 9) * Math.PI * 2; p.position.set(Math.cos(a) * 0.9, 0.1, 2 + Math.sin(a) * 0.9); st.add(p); }
    const b1 = buche(1.4, 0.12); b1.position.set(0, 0.15, 2); b1.rotation.y = 0.6; const b2 = buche(1.4, 0.12); b2.position.set(0, 0.2, 2); b2.rotation.y = -0.6; st.add(b1, b2);
  }
  const FOCUS = { noeud: [-4.5, 1.2, -4.5], bache: [0, 1.0, -5.6], feu: [0, 0.6, 2], bois: [-4.2, 0.6, 2.6], eau: [0, 1.0, 2],
    abri: [5.5, 1.0, -2.0], cuisine: [-1.2, 0.5, 2.4], orientation: [-6.0, 0.7, -3.0], nuit: [-5.6, 2.0, -1.2] };
  function construireEtapes(scene) {
    const E = {};
    const g = (id) => { const x = new T.Group(); x.userData.etape = id; x.visible = false; scene.add(x); E[id] = x; return x; };
    // nœud : corde (faîtière) tendue entre deux sapins, nouée aux troncs
    const n = g('noeud');
    const corde = cylindre(0.03, 0.03, 10, '#d8c49a', 5); corde.rotation.z = Math.PI / 2; corde.position.set(0, 1.9, -5); n.add(corde);
    [-5, 5].forEach((x) => { const k = new T.Mesh(new T.TorusGeometry(0.2, 0.05, 5, 10), mat('#d8c49a')); k.rotation.y = Math.PI / 2; k.position.set(x, 1.9, -5); n.add(k); });
    // bâche : la forme dépend de la façon choisie (poserBache)
    const b = g('bache');
    poserBache(b);
    // feu : cercle de pierres, bûches croisées, flammes, étincelles, lumière
    const f = g('feu');
    const structure = new T.Group(); f.add(structure);
    const flammes = [];
    [['#ff6a1a', 0.55, 1.2], ['#ffb02e', 0.38, 0.95], ['#fff2a8', 0.2, 0.6]].forEach(([c, r, h]) => {
      const fl = new T.Mesh(new T.ConeGeometry(r, h, 7), new T.MeshBasicMaterial({ color: c, transparent: true, opacity: 0.85, blending: T.AdditiveBlending, depthWrite: false }));
      fl.position.set(0, 0.25 + h / 2, 2); fl.userData.h = h; f.add(fl); flammes.push(fl);
    });
    const halo = lueur('#ff8a3a', 3.4); halo.position.set(0, 0.9, 2); f.add(halo);
    const lum = new T.PointLight('#ff9a4a', 2.2, 14, 1.6); lum.position.set(0, 1.4, 2); f.add(lum);
    const nb = 40, pos = new Float32Array(nb * 3), vit = [];
    for (let i = 0; i < nb; i++) { pos[i * 3] = 0; pos[i * 3 + 1] = Math.random() * 3; pos[i * 3 + 2] = 2; vit.push([(Math.random() - 0.5) * 0.4, 0.6 + Math.random(), (Math.random() - 0.5) * 0.4]); }
    const geoE = new T.BufferGeometry(); geoE.setAttribute('position', new T.BufferAttribute(pos, 3));
    const etincelles = new T.Points(geoE, new T.PointsMaterial({ color: '#ffcf6a', size: 0.08, transparent: true, blending: T.AdditiveBlending, depthWrite: false }));
    f.add(etincelles);
    f.userData.anim = { flammes, halo, lum, etincelles, vit };
    f.userData.structure = structure;
    poserFeu(f);
    // bois : pile de bûches et hache plantée dans une souche
    const w = g('bois');
    for (let r = 0; r < 3; r++) for (let i = 0; i < 3 - r; i++) { const x = buche(1.3, 0.15); x.rotation.y = Math.PI / 2; x.position.set(-4.4 + i * 0.32 + r * 0.16, 0.15 + r * 0.27, 3.4); w.add(x); }
    const souche = cylindre(0.45, 0.5, 0.6, '#6b4a2c', 9); souche.position.set(-4.4, 0.3, 1.8); w.add(souche);
    const manche = cylindre(0.05, 0.05, 1.0, '#a07a4a', 5); manche.position.set(-4.3, 0.95, 1.8); manche.rotation.z = -0.5; w.add(manche);
    const fer = new T.Mesh(new T.BoxGeometry(0.34, 0.2, 0.06), mat('#9aa3ad')); fer.position.set(-4.53, 0.62, 1.8); fer.rotation.z = -0.5; w.add(fer);
    // eau : trépied et marmite qui fume au-dessus du feu
    const e = g('eau');
    [0, 2.1, 4.2].forEach((a) => { const p = cylindre(0.04, 0.04, 2.4, '#7a5233', 4); p.position.set(Math.cos(a) * 0.55, 1.1, 2 + Math.sin(a) * 0.55); p.rotation.set(Math.sin(a) * 0.25, 0, -Math.cos(a) * 0.25); e.add(p); });
    const marmite = cylindre(0.32, 0.26, 0.4, '#2c2f36', 10); marmite.position.set(0, 1.35, 2); e.add(marmite);
    const vapeur = []; for (let i = 0; i < 5; i++) { const v = lueur('#dfe8f2', 0.6); v.position.set(0, 1.7 + i * 0.3, 2); v.material.opacity = 0.25; e.add(v); vapeur.push(v); }
    e.userData.anim = { vapeur };
    // abri : appentis de branches et feuillage, à droite derrière le feu, ouvert vers lui
    const a = g('abri');
    const poteau = (x) => { const p = cylindre(0.07, 0.08, 2.4, '#6b4a2c', 5); p.position.set(x, 1.2, -1.6); a.add(p); };
    poteau(4.0); poteau(7.0);
    const barre = cylindre(0.06, 0.06, 3.4, '#6b4a2c', 5); barre.rotation.z = Math.PI / 2; barre.position.set(5.5, 2.35, -1.6); a.add(barre);
    for (let i = 0; i < 9; i++) { const st = cylindre(0.04, 0.05, 3.0, '#7a5233', 4); st.position.set(4.1 + i * 0.36, 1.2, -2.6); st.rotation.x = 0.95; a.add(st); }
    const feuilles = new T.Mesh(new T.PlaneGeometry(3.4, 3.0, 4, 4), mat('#3f6b2a', { side: T.DoubleSide }));
    feuilles.position.set(5.5, 1.25, -2.66); feuilles.rotation.x = 0.95 - Math.PI / 2 + Math.PI / 2; feuilles.rotation.x = -Math.PI / 2 + 0.62; a.add(feuilles);
    const lit = new T.Mesh(new T.BoxGeometry(2.6, 0.12, 1.2), mat('#6f8f3a')); lit.position.set(5.5, 0.08, -2.3); a.add(lit);
    // cuisine : poêle et bannique sur une pierre près du feu
    const c = g('cuisine');
    const pp = pierre(0.4); pp.position.set(-1.2, 0.18, 2.4); c.add(pp);
    const poele = cylindre(0.32, 0.28, 0.07, '#26282e', 12); poele.position.set(-1.2, 0.42, 2.4); c.add(poele);
    const queue = cylindre(0.03, 0.03, 0.6, '#26282e', 4); queue.rotation.z = Math.PI / 2; queue.position.set(-1.7, 0.43, 2.4); c.add(queue);
    const pain = cylindre(0.22, 0.24, 0.07, '#d9a65b', 10); pain.position.set(-1.2, 0.49, 2.4); c.add(pain);
    // orientation : souche, carte et boussole
    const o = g('orientation');
    const s2 = cylindre(0.4, 0.46, 0.7, '#6b4a2c', 9); s2.position.set(-6.2, 0.35, -3.0); o.add(s2);
    const carte = new T.Mesh(new T.PlaneGeometry(0.7, 0.5), mat('#e8dcb5', { side: T.DoubleSide })); carte.rotation.x = -Math.PI / 2; carte.position.set(-6.25, 0.71, -3.0); o.add(carte);
    const bous = cylindre(0.13, 0.13, 0.05, '#c9a227', 12); bous.position.set(-5.95, 0.74, -2.9); o.add(bous);
    const aig = new T.Mesh(new T.BoxGeometry(0.2, 0.02, 0.03), new T.MeshBasicMaterial({ color: '#e0332f' })); aig.position.set(-5.95, 0.78, -2.9); o.add(aig);
    o.userData.anim = { aig };
    // nuit : lanterne suspendue à une branche, lueur chaude
    const ni = g('nuit');
    const branche = cylindre(0.05, 0.05, 1.6, '#5b3b24', 5); branche.rotation.z = Math.PI / 2; branche.position.set(-6.2, 2.9, -1.2); ni.add(branche);
    const fil = cylindre(0.01, 0.01, 0.5, '#333', 3); fil.position.set(-5.6, 2.62, -1.2); ni.add(fil);
    const lant = new T.Mesh(new T.CylinderGeometry(0.14, 0.17, 0.32, 8), new T.MeshBasicMaterial({ color: '#ffd27a' })); lant.position.set(-5.6, 2.25, -1.2); ni.add(lant);
    const hl = lueur('#ffcf7a', 2.2); hl.position.copy(lant.position); ni.add(hl);
    const ll = new T.PointLight('#ffcf7a', 1.2, 9, 1.8); ll.position.copy(lant.position); ni.add(ll);
    ni.userData.anim = { hl, ll, lant };
    return E;
  }

  // ------------------------------------------------------------ les coins du monde (autres façons de faire)
  function zoneCentre(k) {  // en éventail derrière le camp, de plus en plus loin
    const a = -Math.PI / 2 + (k % 2 ? 1 : -1) * (0.55 + Math.floor(k / 2) * 0.7), r = 19 + (k % 3) * 2.5;
    return new T.Vector3(Math.cos(a) * r, 0, Math.sin(a) * r);
  }
  function construireZone(scene, v, k, arbres, nuit) {
    const c = zoneCentre(k), z = new T.Group(); z.position.copy(c); z.userData.etape = `v:${v.id}`; z.visible = false;
    // clairière et sentier depuis le camp
    const clair = new T.Mesh(new T.CircleGeometry(4.2, 20), mat(nuit ? '#2c2a1f' : '#9c8a5c')); clair.rotation.x = -Math.PI / 2; clair.position.y = 0.012; z.add(clair);
    const long = c.length() - 7.5 - 4;
    const sentier = new T.Mesh(new T.PlaneGeometry(1.1, long), mat(nuit ? '#2a271c' : '#a8956a')); sentier.rotation.x = -Math.PI / 2;
    const dir = c.clone().normalize();
    sentier.position.set(-dir.x * (4 + long / 2), 0.011, -dir.z * (4 + long / 2)); sentier.rotation.z = Math.atan2(dir.x, dir.z); z.add(sentier);
    const bati = new T.Group(); bati.userData.pousse = true; z.add(bati);
    const terre = '#6b4f33', neige = '#eef3f8';
    if (v.id === 'sous_terre') {  // butte de terre, toit de rondins, entrée sombre
      const butte = new T.Mesh(new T.SphereGeometry(2.2, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2), mat(terre)); butte.scale.y = 0.55; bati.add(butte);
      for (let i = 0; i < 5; i++) { const r = buche(3.2, 0.12); r.position.set(0, 1.15, -0.9 + i * 0.45); r.rotation.y = Math.PI / 2; r.rotation.z = Math.PI / 2; bati.add(r); }
      const entree = new T.Mesh(new T.BoxGeometry(0.9, 0.8, 0.6), new T.MeshBasicMaterial({ color: '#0b0906' })); entree.position.set(0, 0.4, 2.0); bati.add(entree);
      const pelle = cylindre(0.03, 0.03, 1.2, '#a07a4a', 4); pelle.position.set(1.4, 0.6, 1.8); pelle.rotation.z = 0.4; bati.add(pelle);
    } else if (v.id === 'tipi') {
      for (let i = 0; i < 8; i++) { const p = cylindre(0.04, 0.05, 3.6, '#7a5233', 4); const a = (i / 8) * Math.PI * 2; p.position.set(Math.cos(a) * 0.65, 1.7, Math.sin(a) * 0.65); p.rotation.set(Math.sin(a) * 0.36, 0, -Math.cos(a) * 0.36); bati.add(p); }
      const toile = new T.Mesh(new T.ConeGeometry(1.25, 2.9, 10, 1, true), mat('#d8c7a0', { side: T.DoubleSide })); toile.position.y = 1.45; bati.add(toile);
      const porte = new T.Mesh(new T.PlaneGeometry(0.6, 0.9), new T.MeshBasicMaterial({ color: '#1a140c', side: T.DoubleSide })); porte.position.set(0, 0.45, 1.05); porte.rotation.x = -0.4; bati.add(porte);
    } else if (v.id === 'neige') {  // abri de neige (quinzee)
      const sol2 = new T.Mesh(new T.CircleGeometry(4.0, 20), mat(neige)); sol2.rotation.x = -Math.PI / 2; sol2.position.y = 0.02; bati.add(sol2);
      const dome = new T.Mesh(new T.SphereGeometry(1.8, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), mat(neige)); bati.add(dome);
      const entree = new T.Mesh(new T.BoxGeometry(0.8, 0.7, 0.7), new T.MeshBasicMaterial({ color: '#28323d' })); entree.position.set(0, 0.35, 1.6); bati.add(entree);
    } else if (v.id === 'hamac') {
      [-2, 2].forEach((x) => { const t = sapin(4.5); t.position.set(x, 0, 0); bati.add(t); });
      const toile = new T.Mesh(new T.CylinderGeometry(0.45, 0.45, 3.2, 10, 1, true, Math.PI, Math.PI), mat('#c4572e', { side: T.DoubleSide }));
      toile.rotation.z = Math.PI / 2; toile.position.y = 1.2; bati.add(toile);
      const abri = new T.Mesh(new T.PlaneGeometry(3.4, 1.6), mat('#3f7a5a', { side: T.DoubleSide })); abri.position.y = 2.1; abri.rotation.x = Math.PI / 2; bati.add(abri);
    } else if (v.id === 'peche') {  // étang, quai, canne
      const eau = new T.Mesh(new T.CircleGeometry(3.0, 20), new T.MeshLambertMaterial({ color: nuit ? '#1d3b5c' : '#4a90c2', transparent: true, opacity: 0.9 })); eau.rotation.x = -Math.PI / 2; eau.position.set(0.6, 0.03, -0.6); bati.add(eau);
      const quai = new T.Mesh(new T.BoxGeometry(0.9, 0.12, 2.2), mat('#8a6a44')); quai.position.set(-1.2, 0.2, 0.6); bati.add(quai);
      const canne = cylindre(0.02, 0.03, 2.6, '#c8a46a', 4); canne.position.set(-1.0, 1.1, -0.6); canne.rotation.x = 0.9; bati.add(canne);
      const fil = cylindre(0.004, 0.004, 1.6, '#e0e0e0', 3); fil.position.set(-1.0, 1.4, -2.0); bati.add(fil);
      const bouchon = new T.Mesh(new T.SphereGeometry(0.07, 6, 5), new T.MeshBasicMaterial({ color: '#e0332f' })); bouchon.position.set(-1.0, 0.07, -2.0); bati.add(bouchon); bati.userData.bouchon = bouchon;
    } else if (v.id === 'piege') {  // collet : jeune arbre plié, boucle de fil
      const tige = cylindre(0.03, 0.05, 2.2, '#7a5233', 4); tige.position.set(0.6, 0.9, 0); tige.rotation.z = -0.7; bati.add(tige);
      const boucle = new T.Mesh(new T.TorusGeometry(0.18, 0.012, 4, 12), mat('#bfc4c9')); boucle.position.set(-0.3, 0.25, 0); boucle.rotation.y = Math.PI / 2; bati.add(boucle);
      const piquet = cylindre(0.03, 0.03, 0.5, '#7a5233', 4); piquet.position.set(-0.6, 0.25, 0); bati.add(piquet);
    } else if (v.id === 'fumoir') {  // séchoir à viande au-dessus d'un petit feu fumant
      [[-1, -0.5], [1, -0.5], [-1, 0.5], [1, 0.5]].forEach(([x, zz]) => { const p = cylindre(0.05, 0.05, 1.8, '#7a5233', 4); p.position.set(x, 0.9, zz); bati.add(p); });
      for (let i = 0; i < 4; i++) { const b2 = cylindre(0.03, 0.03, 2.1, '#7a5233', 4); b2.rotation.z = Math.PI / 2; b2.position.set(0, 1.5, -0.45 + i * 0.3); bati.add(b2);
        for (let j = 0; j < 5; j++) { const lam = new T.Mesh(new T.BoxGeometry(0.08, 0.4, 0.02), mat('#8c3a2a')); lam.position.set(-0.8 + j * 0.4, 1.28, -0.45 + i * 0.3); bati.add(lam); } }
      const braise = lueur('#ff7a2a', 1.4); braise.position.y = 0.3; bati.add(braise);
      const fumee = []; for (let i = 0; i < 6; i++) { const f = lueur('#b9b9b9', 0.8); f.material.blending = T.NormalBlending; f.material.opacity = 0.25; bati.add(f); fumee.push(f); } bati.userData.fumee = fumee;
    }
    // la forêt s'ouvre : les sapins trop proches du coin et du sentier s'écartent quand le coin apparaît
    z.userData.arbres = arbres.filter((t) => {
      const p = t.position, d = p.distanceTo(c);
      const proj = p.x * dir.x + p.z * dir.z, lat = Math.abs(p.x * dir.z - p.z * dir.x);
      return d < 5.2 || (proj > 6.5 && proj < c.length() && lat < 1.8);
    });
    z.userData.centre = c;
    z.userData.bati = bati;
    scene.add(z);
    return z;
  }

  // ------------------------------------------------------------ la scène
  function construireScene(canvas) {
    const renderer = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(1.5, window.devicePixelRatio || 1));
    const scene = new T.Scene();
    const nuit = sombre();
    scene.background = new T.Color(nuit ? '#070b16' : '#bfe0f5');
    scene.fog = new T.Fog(nuit ? '#070b16' : '#cfe6f5', 30, 85);
    scene.add(new T.HemisphereLight(nuit ? '#7d8fc4' : '#ffffff', nuit ? '#24331f' : '#6b8f4e', nuit ? 0.9 : 1.0));
    const soleil = new T.DirectionalLight(nuit ? '#a9bcff' : '#fff3d6', nuit ? 0.6 : 0.9); soleil.position.set(8, 14, 6); scene.add(soleil);
    const sol = new T.Mesh(new T.CircleGeometry(60, 48), mat(nuit ? '#1e3320' : '#5f9a4a')); sol.rotation.x = -Math.PI / 2; scene.add(sol);
    const terre = new T.Mesh(new T.CircleGeometry(7.5, 30), mat(nuit ? '#2c2a1f' : '#9c8a5c')); terre.rotation.x = -Math.PI / 2; terre.position.y = 0.01; scene.add(terre);
    // forêt autour (deux sapins fixes tiennent la corde)
    [[-5, -5, 5.5], [5, -5, 5.2]].forEach(([x, z, h]) => { const s = sapin(h); s.position.set(x, 0, z); scene.add(s); });
    const arbres = [];
    for (let i = 0; i < 70; i++) {  // forêt en plusieurs rangs : elle s'ouvre quand un nouveau coin apparaît
      const rang = i % 3, a = (i / 70) * Math.PI * 2 * 3 + rang * 0.7 + Math.sin(i * 7.3) * 0.15, r = 17 + rang * 6 + ((i * 37) % 5);
      const s = sapin(4 + ((i * 13) % 5)); s.position.set(Math.cos(a) * r, 0, Math.sin(a) * r); scene.add(s); arbres.push(s);
    }
    for (let i = 0; i < 14; i++) { const p = pierre(0.2 + (i % 3) * 0.12); const a = i * 2.4; p.position.set(Math.cos(a) * (8 + i % 4), 0.08, Math.sin(a) * (8 + i % 4)); scene.add(p); }
    if (nuit) {  // étoiles
      const n = 700, p = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) { const u = Math.random(), t = Math.random() * Math.PI * 2, r = 80; const y = 0.15 + u * 0.85; const q = Math.sqrt(1 - y * y); p[i * 3] = Math.cos(t) * q * r; p[i * 3 + 1] = y * r; p[i * 3 + 2] = Math.sin(t) * q * r; }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3));
      scene.add(new T.Points(g, new T.PointsMaterial({ color: '#ffffff', size: 0.35, transparent: true, opacity: 0.8, fog: false })));
    }
    const camera = new T.PerspectiveCamera(48, 1, 0.1, 220);
    return { renderer, scene, camera, arbres, nuit };
  }

  // ------------------------------------------------------------ fenêtre
  let retourCamp = null;  // TASK-050 : ouvert depuis le monde du camping, on y revient en fermant
  async function ouvrir(categorie, retour) {
    let d;
    try {
      const r = await fetch(`/api/evolution_categorie?categorie=${encodeURIComponent(categorie)}`);
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status);
      d = await r.json();
    } catch (e) { if (window.S2B && window.S2B.toast) window.S2B.toast(_t("Évolution indisponible : {0}", e.message)); if (retour) retour(); return; }
    fermer();
    retourCamp = retour || null;
    const variantes = Array.isArray(d.variantes) ? d.variantes : [];  // ancien serveur : pas de coins
    const coin = (v) => ({ id: `v:${v.id}`, nom: v.nom, nb: v.nb, fiches: v.fiches, date: v.date, debloque: true, coin: true, facons: [],
      action: _t("Il part dans la forêt et se fait un nouveau coin : {0}.", v.nom.toLowerCase()) });
    const z = elt('div', 'evo-ecran');
    z.innerHTML = '';
    const canvas = elt('canvas', 'evo-canvas');
    const tete = elt('div', 'evo-tete');
    tete.append(elt('b', '', _t('🏕️ Ton camp de bushcraft')), elt('span', 'evo-niveau', _t("{0} · {1}/{2} étapes · {3} fiche(s)", d.niveau, d.faites, d.total, d.fiches)));
    const fermerB = elt('button', 'evo-fermer', '✕'); fermerB.title = _t('Fermer (Échap)'); fermerB.addEventListener('click', fermer);
    tete.appendChild(fermerB);
    const cote = elt('div', 'evo-cote');
    cote.appendChild(elt('p', 'evo-aide', _t('Chaque chose que tu apprends en camping se met en pratique ici. Clique une étape pour voir les fiches qui l’ont débloquée.')));
    const liste = elt('ol', 'evo-etapes');
    const detail = elt('div', 'evo-detail');
    d.etapes.forEach((e) => {
      const li = elt('li', e.debloque ? 'fait' : 'a-venir');
      li.append(elt('span', 'evo-coche', e.debloque ? '✓' : '🔒'), elt('b', '', e.nom),
        elt('span', 'evo-action', e.debloque ? _t("{0} ({1} · {2} fiche{3}{4})", e.action, DATE(e.date), e.nb, e.nb > 1 ? 's' : '', (e.facons || []).length > 1 ? _t(" · {0} façons", e.facons.length) : '') : _t('Apprends-le pour voir ton campeur le faire.')));
      li.addEventListener('click', () => choisir(e));
      liste.appendChild(li);
    });
    if (variantes.length) {
      cote.appendChild(liste);
      cote.appendChild(elt('h4', 'evo-sous-titre', _t('🌲 Coins de la forêt')));
      const lc = elt('ol', 'evo-etapes coins');
      variantes.map(coin).forEach((c) => {
        const li = elt('li', 'fait');
        li.append(elt('span', 'evo-coche', '✓'), elt('b', '', c.nom), elt('span', 'evo-action', _t("Nouveau coin le {0} · {1} fiche{2}", DATE(c.date), c.nb, c.nb > 1 ? 's' : '')));
        li.addEventListener('click', () => choisir(c));
        lc.appendChild(li);
      });
      cote.append(lc, detail);
    } else cote.append(liste, detail);
    const bas = elt('div', 'evo-bas');
    const rejouer = elt('button', 'bouton principal', _t('▶ Rejouer depuis le début'));
    const date = elt('span', 'evo-date', '');
    const barre = elt('div', 'evo-barre'); const rempli = elt('div'); barre.appendChild(rempli);
    bas.append(rejouer, barre, date);
    const bulle = elt('div', 'evo-bulle'); bulle.hidden = true;
    z.append(canvas, tete, cote, bas, bulle);
    document.body.appendChild(z);

    const { renderer, scene, camera, arbres, nuit } = construireScene(canvas);
    const E = construireEtapes(scene);
    variantes.forEach((v, k) => { E[`v:${v.id}`] = construireZone(scene, v, k, arbres, nuit); });
    const montrer = (cle, quand) => {
      const g2 = E[cle]; if (!g2) return;
      g2.visible = true; etat.apparu[cle] = quand;
      (g2.userData.arbres || []).forEach((t) => { t.visible = false; });
    };
    const homme = campeur(); scene.add(homme);
    homme.position.set(1.6, 0, 3.4);
    const etat = { renderer, scene, camera, E, homme, d, z, az: 1.15, el: 0.5, dist: 14, cible: new T.Vector3(0.5, 0.8, 0.5),
      apparu: {}, action: null, rejeu: null, glisse: null, fin: false };
    ouvert = etat;
    const CENTRE = new T.Vector3(0.5, 0.8, 0.5);
    const distMax = variantes.length ? 30 : 17;
    // chronologie : étapes du camp et nouveaux coins, dans l'ordre des dates des fiches
    const chrono = [...d.etapes.filter((e) => e.debloque), ...variantes.map(coin)]
      .sort((a, b) => String(a.date).localeCompare(String(b.date)));
    const debloques = chrono;
    chrono.forEach((e) => montrer(e.id, performance.now() - 5000));
    etat.action = chrono.length ? chrono[chrono.length - 1].id : null;  // il va faire la dernière chose apprise
    const parCle = (cle) => d.etapes.find((x) => x.id === cle) || (cle.startsWith('v:') && variantes.map(coin).find((x) => x.id === cle)) || null;

    function choisir(e) {
      detail.replaceChildren();
      if (!e.debloque) { detail.appendChild(elt('p', 'evo-aide', _t("« {0} » : pas encore appris. {1}", e.nom, e.action))); return; }
      etat.action = e.id; etat.focus = e.id; etat.zoom = 0;
      detail.appendChild(elt('h4', '', _t("{0} — {1} fiche{2}", e.nom, e.nb, e.nb > 1 ? 's' : '')));
      const lien = (f) => {
        const li = elt('li', '', f.titre); li.title = _t('Ouvrir la fiche');
        li.addEventListener('click', () => { fermer(); window.S2B && window.S2B.ouvrirFiche(f.chemin); });
        return li;
      };
      const facons = e.facons || [];
      if (!facons.length) {
        const ul = elt('ul', ''); e.fiches.forEach((f) => ul.appendChild(lien(f))); detail.appendChild(ul);
        detail.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); return;
      }
      // les façons apprises, chacune avec ses fiches; le reste en dessous
      detail.appendChild(elt('p', 'evo-aide', _t("{0} façon{1} apprise{2} — clique une fiche pour l’ouvrir :", facons.length, facons.length > 1 ? 's' : '', facons.length > 1 ? 's' : '')));
      const vues = new Set();
      facons.forEach((fc) => {
        const bloc = elt('div', 'evo-facon-bloc');
        bloc.appendChild(elt('b', '', `${fc.nom} (${fc.nb})`));
        const ul = elt('ul', '');
        e.fiches.filter((f) => fc.fiches.includes(f.chemin)).forEach((f) => { vues.add(f.chemin); ul.appendChild(lien(f)); });
        bloc.appendChild(ul); detail.appendChild(bloc);
      });
      const autres = e.fiches.filter((f) => !vues.has(f.chemin));
      if (autres.length) {
        const bloc = elt('div', 'evo-facon-bloc');
        bloc.appendChild(elt('b', '', _t("Autres fiches ({0})", autres.length)));
        const ul = elt('ul', ''); autres.forEach((f) => ul.appendChild(lien(f))); bloc.appendChild(ul); detail.appendChild(bloc);
      }
      detail.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }
    // rejouer : le camp se reconstruit dans l'ordre des dates
    rejouer.addEventListener('click', () => {
      if (!debloques.length) return;
      Object.values(E).forEach((g) => { g.visible = false; });
      arbres.forEach((t) => { t.visible = true; });
      etat.apparu = {};
      etat.rejeu = { t0: performance.now(), duree: Math.max(6000, debloques.length * 2600), suivant: 0 };
      etat.action = null;
    });
    function majRejeu(t) {
      const r = etat.rejeu; if (!r) return;
      const k = Math.min(1, (t - r.t0) / r.duree);
      rempli.style.width = `${k * 100}%`;
      while (r.suivant < debloques.length && k >= (r.suivant + 0.5) / debloques.length) {
        const e = debloques[r.suivant++];
        montrer(e.id, t); etat.action = e.id;
        date.textContent = `${DATE(e.date)} : ${e.nom.toLowerCase()} — ${e.action}`;
      }
      if (k >= 1) { etat.rejeu = null; setTimeout(() => { if (ouvert === etat) date.textContent = ''; }, 3000); }
    }
    // caméra : glisser pour tourner, molette pour zoomer
    canvas.addEventListener('pointerdown', (ev) => { etat.glisse = { x: ev.clientX, y: ev.clientY, az: etat.az, el: etat.el }; etat.aGlisse = false; canvas.setPointerCapture(ev.pointerId); });
    canvas.addEventListener('pointermove', (ev) => {
      if (etat.glisse && Math.hypot(ev.clientX - etat.glisse.x, ev.clientY - etat.glisse.y) > 4) etat.aGlisse = true;
      if (etat.glisse) { etat.az = etat.glisse.az - (ev.clientX - etat.glisse.x) * 0.006; etat.el = Math.min(1.25, Math.max(0.12, etat.glisse.el + (ev.clientY - etat.glisse.y) * 0.004)); etat.immobile = performance.now(); return; }
      survol(ev);
    });
    canvas.addEventListener('pointerup', () => { etat.glisse = null; });
    canvas.addEventListener('wheel', (ev) => { ev.preventDefault(); etat.zoom = performance.now(); etat.dist = Math.min(distMax, Math.max(5, etat.dist * (1 + Math.sign(ev.deltaY) * 0.1))); }, { passive: false });
    const ray = new T.Raycaster(), souris = new T.Vector2();
    function etapeSous(ev) {
      const r = canvas.getBoundingClientRect();
      souris.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(souris, camera);
      for (const h of ray.intersectObjects(Object.values(E).filter((g) => g.visible), true)) {
        let o = h.object; while (o && !o.userData.etape) o = o.parent;
        if (o) return parCle(o.userData.etape);
      }
      return null;
    }
    function survol(ev) {
      const e = etapeSous(ev);
      if (!e) { bulle.hidden = true; canvas.style.cursor = ''; return; }
      const nf = (e.facons || []).length;
      bulle.textContent = _t("{0} · {1} fiche{2}{3} — clic pour les voir", e.nom, e.nb, e.nb > 1 ? 's' : '', nf > 1 ? _t(" · {0} façons", nf) : '');
      bulle.style.left = `${ev.clientX + 14}px`; bulle.style.top = `${ev.clientY + 12}px`; bulle.hidden = false; canvas.style.cursor = 'pointer';
    }
    canvas.addEventListener('click', (ev) => {
      if (etat.aGlisse) return;
      const e = etapeSous(ev); if (!e) { etat.focus = null; return; }
      choisir(e);
    });

    function taille() {
      const w = z.clientWidth, h = z.clientHeight;
      renderer.setSize(w, h, false); camera.aspect = w / h;
      // le camp au centre de la partie visible (le panneau des étapes cache la droite)
      const pan = w > 760 ? cote.offsetWidth + 14 : 0;
      if (pan) camera.setViewOffset(w + pan, h, pan, 0, w, h); else camera.clearViewOffset();
      camera.updateProjectionMatrix();
    }
    taille();
    etat.surTaille = taille; window.addEventListener('resize', taille);
    const t0 = performance.now();
    function boucle(t) {
      if (ouvert !== etat) return;
      const s = (t - t0) / 1000;
      const dt = Math.min(0.1, Math.max(0.001, (t - (etat.tPrec || t)) / 1000)); etat.tPrec = t;
      const doux = (k) => 1 - Math.pow(1 - k, dt * 60);  // même vitesse peu importe l'ordinateur
      majRejeu(t);
      if (!etat.glisse && performance.now() - (etat.immobile || 0) > 4000) etat.az += 0.0012;
      // la caméra suit le campeur quand il part dans un coin de la forêt
      const loin = etat.action && etat.action.startsWith('v:') && E[etat.action];
      const proche = !loin && etat.focus && FOCUS[etat.focus];  // étape choisie : on s'en approche
      const vise = loin ? E[etat.action].userData.centre.clone().multiplyScalar(0.62).setY(0.8) : proche ? new T.Vector3(...FOCUS[etat.focus]) : CENTRE;
      etat.cible.lerp(vise, doux(0.04));
      if (performance.now() - (etat.zoom || 0) > 6000) {
        const voulu = loin ? Math.max(etat.dist, 21) : proche ? 10.5 : etat.dist;
        if (proche) etat.el += (Math.max(etat.el, 0.62) - etat.el) * doux(0.04);
        etat.dist += (voulu - etat.dist) * doux(0.04);
      }
      camera.position.set(etat.cible.x + Math.cos(etat.az) * Math.cos(etat.el) * etat.dist, etat.cible.y + Math.sin(etat.el) * etat.dist,
        etat.cible.z + Math.sin(etat.az) * Math.cos(etat.el) * etat.dist);
      camera.lookAt(etat.cible);
      // apparition : chaque élément « pousse » quand il est débloqué
      for (const [id, g] of Object.entries(E)) {
        if (!g.visible) continue;
        const a = Math.min(1, (t - (etat.apparu[id] || 0)) / 900);
        const k = a < 1 ? 1 - Math.pow(1 - a, 3) * Math.cos(a * 9) : 1;
        g.scale.setScalar(Math.max(0.001, k));
      }
      // animations
      const F = E.feu.userData.anim;
      if (E.feu.visible) {
        F.flammes.forEach((fl, i) => { const k = 1 + Math.sin(s * (9 + i * 3)) * 0.12 + Math.sin(s * 23 + i) * 0.06; fl.scale.set(1, k, 1); fl.rotation.y = s * (1 + i); });
        F.lum.intensity = 2 + Math.sin(s * 13) * 0.35 + Math.sin(s * 31) * 0.2;
        F.halo.material.opacity = 0.7 + Math.sin(s * 11) * 0.15;
        const p = F.etincelles.geometry.attributes.position;
        for (let i = 0; i < p.count; i++) {
          let y = p.getY(i) + F.vit[i][1] * 0.016; let x = p.getX(i) + F.vit[i][0] * 0.016; let zz = p.getZ(i) + F.vit[i][2] * 0.016;
          if (y > 3.2) { y = 0.4; x = 0; zz = 2; }
          p.setXYZ(i, x, y, zz);
        }
        p.needsUpdate = true;
      }
      if (E.bache.visible) E.bache.children.forEach((m, j) => {
        const geo = m.userData.flotte; if (!geo) return;
        const pos = geo.attributes.position;
        const demi = geo.parameters.height / 2;
        for (let i = 0; i < pos.count; i++) { const x = pos.getX(i), y = pos.getY(i); pos.setZ(i, Math.sin(x * 1.6 + s * 2.2 + j) * 0.035 * ((demi - y) / (2 * demi))); }
        pos.needsUpdate = true;
      });
      if (E.eau.visible) E.eau.userData.anim.vapeur.forEach((v, i) => { const k = ((s * 0.5 + i / 5) % 1); v.position.y = 1.6 + k * 1.6; v.material.opacity = 0.3 * (1 - k); v.scale.setScalar(0.4 + k); });
      if (E.orientation.visible) E.orientation.userData.anim.aig.rotation.y = Math.sin(s * 0.8) * 0.3;
      variantes.forEach((v) => {
        const zg = E[`v:${v.id}`]; if (!zg.visible) return;
        const B = zg.userData.bati.userData;
        if (B.bouchon) B.bouchon.position.y = 0.07 + Math.sin(s * 2.4) * 0.03;
        if (B.fumee) B.fumee.forEach((f2, i) => { const k = (s * 0.35 + i / B.fumee.length) % 1; f2.position.set(Math.sin(s + i) * 0.2, 0.5 + k * 2.6, 0); f2.material.opacity = 0.28 * (1 - k); f2.scale.setScalar(0.5 + k * 1.4); });
      });
      if (E.nuit.visible) { const A = E.nuit.userData.anim; A.ll.intensity = 1.1 + Math.sin(s * 5) * 0.1; A.lant.rotation.z = Math.sin(s * 1.2) * 0.06; }
      // le campeur va à son poste et fait ce qu'il vient d'apprendre
      let poste = POSTES[etat.action] || [1.6, 0, 3.4, Math.PI * 0.9];
      if (loin) {  // devant son nouveau coin, tourné vers lui
        const c = E[etat.action].userData.centre, dir = c.clone().normalize();
        const px = c.x - dir.x * 3.2, pz = c.z - dir.z * 3.2;
        poste = [px, 0, pz, Math.atan2(c.x - px, c.z - pz)];
      }
      const dx = poste[0] - homme.position.x, dz = poste[2] - homme.position.z, reste = Math.hypot(dx, dz);
      const tourner = (cap, k) => { let a = cap - homme.rotation.y; a = Math.atan2(Math.sin(a), Math.cos(a)); homme.rotation.y += a * k; };
      if (reste > 0.2) {  // il marche jusqu'à son poste
        const pas = Math.min(reste, 4.2 * dt);
        homme.position.x += (dx / reste) * pas; homme.position.z += (dz / reste) * pas;
        tourner(Math.atan2(dx, dz), doux(0.15));
        marcher(homme, s);
      } else {
        tourner(poste[3], doux(0.08));
        animerCampeur(homme, etat.action, s);
      }
      renderer.render(scene, camera);
      requestAnimationFrame(boucle);
    }
    requestAnimationFrame(boucle);
  }

  function fermer() {
    if (!ouvert) return;
    const e = ouvert; ouvert = null;
    window.removeEventListener('resize', e.surTaille);
    e.renderer.dispose(); try { e.renderer.forceContextLoss(); } catch { /* */ }
    e.scene.traverse((o) => { if (o.geometry) o.geometry.dispose(); });
    e.z.remove();
    const r = retourCamp; retourCamp = null; if (r) r();
  }
  addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && ouvert) { ev.stopPropagation(); fermer(); } }, true);
  window.addEventListener('s2b-evolution', (ev) => ouvrir(ev.detail.categorie, ev.detail.retour));
  window.S2BEvolution = { ouvrir, fermer, ouvert: () => !!ouvert };
})();
