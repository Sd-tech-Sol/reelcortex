/* Mondes : chaque catégorie a sa pièce (cuisine, gym, salle de serveurs, labo, forêt, atelier, jardin, bureau,
   bibliothèque, studio, ou un monde imaginé par l'IA). Chaque poste correspond à ce que tes fiches enseignent :
   clic sur un poste (dans la liste ou dans la pièce) → le personnage y marche et fait le geste; ses fiches
   s'ouvrent d'un clic. « Visite » : il fait le tour de ce que tu as appris. « 🎨 Personnaliser » : type de monde,
   couleurs, personnage; « ✨ IA » : l'IA propose un monde sur mesure, tu l'appliques si tu veux.
   Formes simples en three.js (déjà chargé); aucune image téléchargée. */
(() => {
  'use strict';
  const L = window.CerveauLibs;
  if (!L || !L.THREE) return;
  const T = L.THREE;
  const elt = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  const S = () => window.S2B || {};
  const toast = (t) => { try { S().toast(t); } catch { /* */ } };
  const DATE = (d) => {  // « 27 novembre »; une date illisible n'affiche rien plutôt que « Invalid Date »
    const j = /^\d{4}-\d{2}-\d{2}/.exec(String(d || '')); if (!j) return '';
    const x = new Date(`${j[0]}T12:00:00`); return Number.isNaN(x.getTime()) ? '' : x.toLocaleDateString(S2B_LOCALE, { day: 'numeric', month: 'long' });
  };
  const pluriel = (n, m) => _tp(n, m);
  const lire = async (url) => { const r = await fetch(url); if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status); return r.json(); };
  const envoyer = async (url, corps) => {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-S2B': '1' }, body: JSON.stringify(corps) });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status);
    return r.json();
  };
  let ouvert = null;

  // ------------------------------------------------------------ petites pièces
  const mat = (c, o = {}) => new T.MeshLambertMaterial({ color: c, flatShading: true, ...o });
  const brille = (c, i = 1) => new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(i) });
  function boite(w, h, d, c, x = 0, y = 0, z = 0, m) { const b = new T.Mesh(new T.BoxGeometry(w, h, d), m || mat(c)); b.position.set(x, y, z); return b; }
  function cyl(r1, r2, h, c, x = 0, y = 0, z = 0, seg = 12, m) { const b = new T.Mesh(new T.CylinderGeometry(r1, r2, h, seg), m || mat(c)); b.position.set(x, y, z); return b; }
  function boule(r, c, x = 0, y = 0, z = 0, m) { const b = new T.Mesh(new T.SphereGeometry(r, 12, 9), m || mat(c)); b.position.set(x, y, z); return b; }
  let texLueur = null;
  function lueur(couleur, taille) {
    if (!texLueur) {
      const c = document.createElement('canvas'); c.width = c.height = 64;
      const g = c.getContext('2d'), d = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      d.addColorStop(0, 'rgba(255,255,255,1)'); d.addColorStop(0.3, 'rgba(255,255,255,.45)'); d.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = d; g.fillRect(0, 0, 64, 64); texLueur = new T.CanvasTexture(c);
    }
    const s = new T.Sprite(new T.SpriteMaterial({ map: texLueur, color: couleur, transparent: true, depthWrite: false, blending: T.AdditiveBlending }));
    s.scale.setScalar(taille); return s;
  }
  // écran animé : lignes de code, graphique ou pluie de caractères, dessinés dans un petit canvas
  function ecran(w, h, genre, accent) {
    const c = document.createElement('canvas'); c.width = 128; c.height = Math.round(128 * h / w);
    const g = c.getContext('2d'), tex = new T.CanvasTexture(c);
    const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: tex }));
    let t0 = 0;
    const lignes = Array.from({ length: 40 }, () => [Math.random() * 0.7 + 0.15, Math.random()]);
    m.userData.anim = (t) => {
      if (t - t0 < 0.12) return; t0 = t;
      g.fillStyle = genre === 'pluie' ? '#020805' : '#0b1020'; g.fillRect(0, 0, c.width, c.height);
      if (genre === 'graphe') {
        g.strokeStyle = accent; g.lineWidth = 2; g.beginPath();
        for (let x = 0; x <= c.width; x += 6) { const y = c.height * (0.5 + 0.32 * Math.sin(x / 14 + t * 2) * Math.cos(x / 37 + t)); if (x) g.lineTo(x, y); else g.moveTo(x, y); }
        g.stroke(); g.fillStyle = accent; for (let i = 0; i < 6; i++) g.fillRect(8 + i * 19, c.height - 6 - ((i * 17 + t * 30) % (c.height * 0.5)), 12, 6 + ((i * 17 + t * 30) % (c.height * 0.5)));
      } else if (genre === 'pluie') {
        g.fillStyle = '#36e27a'; g.font = '10px monospace';
        for (let i = 0; i < 14; i++) for (let j = 0; j < 8; j++) if (Math.random() < 0.35) g.fillText(String.fromCharCode(48 + ((i * 7 + j * 3 + (t * 9 | 0)) % 42)), i * 9, ((j * 13 + t * 40 + i * 11) % c.height));
      } else {
        const dec = (t * 10) | 0;
        lignes.forEach((l, i) => { const y = 6 + ((i * 7 - dec * 2) % (c.height + 20) + c.height + 20) % (c.height + 20) - 10; g.fillStyle = i % 5 ? 'rgba(170,190,255,.75)' : accent; g.fillRect(6 + (i % 3) * 6, y, l[0] * (c.width - 20), 3); });
      }
      tex.needsUpdate = true;
    };
    return m;
  }
  function sapin(h = 4) {
    const g = new T.Group();
    g.add(cyl(0.16, 0.22, h * 0.35, '#5b3b24', 0, h * 0.17, 0, 7));
    [[1.4, 0.42], [1.1, 0.62], [0.75, 0.8]].forEach(([r, y], i) => { const c = new T.Mesh(new T.ConeGeometry(r * h / 5, h * 0.42, 7), mat(i % 2 ? '#2f6b3f' : '#2a5c3a')); c.position.y = h * y; g.add(c); });
    return g;
  }

  // ------------------------------------------------------------ objets des postes (chacun fait ~2 de large, face +z)
  const OBJ = {
    plan_travail(a) {
      const g = new T.Group(); g.add(boite(2.4, 0.9, 1, '#e8e2d6', 0, 0.45, 0), boite(2.5, 0.08, 1.05, '#7b5b3e', 0, 0.94, 0));
      g.add(boite(0.9, 0.05, 0.55, '#c49a6c', -0.2, 1.0, 0.1));
      const couteau = boite(0.5, 0.02, 0.06, '#cfd6de', 0.5, 1.0, 0.15); couteau.rotation.y = 0.4; g.add(couteau);
      ['#e85d3a', '#f2c94c', '#6fcf97'].forEach((c, i) => g.add(boule(0.1, c, -0.5 + i * 0.22, 1.08, 0.12)));
      return g;
    },
    cuisiniere(a) {
      const g = new T.Group(); g.add(boite(1.6, 0.9, 1, '#3b3f48', 0, 0.45, 0), boite(1.62, 0.06, 1.02, '#22252c', 0, 0.93, 0));
      const flammes = [];
      [[-0.4, -0.2], [0.4, -0.2], [-0.4, 0.25], [0.4, 0.25]].forEach(([x, z]) => { const f = lueur('#ff7a2a', 0.45); f.position.set(x, 1.0, z); g.add(f); flammes.push(f); });
      g.add(cyl(0.28, 0.24, 0.32, '#9aa3ad', -0.4, 1.12, -0.2, 14), cyl(0.3, 0.3, 0.05, '#2d2f35', 0.4, 0.99, 0.25, 14));
      const vapeur = [0, 1, 2].map((i) => { const v = lueur('#ffffff', 0.4); v.material.opacity = 0.25; v.position.set(-0.4, 1.4 + i * 0.25, -0.2); g.add(v); return v; });
      g.userData.anim = (t) => { flammes.forEach((f, i) => f.scale.setScalar(0.38 + Math.sin(t * 12 + i) * 0.06)); vapeur.forEach((v, i) => { const k = (t * 0.6 + i / 3) % 1; v.position.y = 1.3 + k * 0.9; v.material.opacity = 0.3 * (1 - k); }); };
      return g;
    },
    four(a) {
      const g = new T.Group(); g.add(boite(1.4, 1.6, 1, '#d7d9de', 0, 0.8, 0));
      const vitre = boite(1.0, 0.6, 0.02, '#ff9a3c', 0, 0.7, 0.51, brille('#ff8a2a', 0.8)); g.add(vitre, boite(1.0, 0.06, 0.08, '#8b9099', 0, 1.1, 0.55));
      const l = lueur('#ffb35a', 1.2); l.position.set(0, 0.7, 0.6); g.add(l);
      g.userData.anim = (t) => { l.material.opacity = 0.5 + Math.sin(t * 2) * 0.15; };
      return g;
    },
    evier(a) {
      const g = new T.Group(); g.add(boite(1.8, 0.9, 1, '#e8e2d6', 0, 0.45, 0), boite(1.85, 0.06, 1.02, '#9aa3ad', 0, 0.93, 0), boite(0.8, 0.04, 0.6, '#5d6670', 0, 0.97, 0.05));
      const robinet = cyl(0.04, 0.04, 0.5, '#cfd6de', 0, 1.2, -0.35, 8); g.add(robinet, boite(0.06, 0.06, 0.35, '#cfd6de', 0, 1.44, -0.2));
      return g;
    },
    frigo(a) {
      const g = new T.Group(); g.add(boite(1.1, 2.3, 0.9, '#eef1f4', 0, 1.15, 0), boite(1.12, 0.03, 0.92, '#c4c9cf', 0, 1.55, 0));
      g.add(boite(0.05, 0.5, 0.06, '#9aa3ad', 0.42, 1.9, 0.47), boite(0.05, 0.6, 0.06, '#9aa3ad', 0.42, 1.05, 0.47));
      return g;
    },
    table_dressage(a) {
      const g = OBJ.table(a);
      [[-0.45, 0], [0.45, 0]].forEach(([x, z]) => { g.add(cyl(0.3, 0.3, 0.03, '#ffffff', x, 0.92, z, 18)); g.add(boule(0.09, a, x, 0.98, z)); g.add(boule(0.06, '#6fcf97', x + 0.1, 0.97, z + 0.06)); });
      return g;
    },
    etagere_epices(a) {
      const g = new T.Group(); g.add(boite(1.8, 2, 0.4, '#8a6648', 0, 1, -0.2));
      const cs = ['#e85d3a', '#f2c94c', '#6fcf97', '#bb6bd9', '#f2994a', '#56ccf2'];
      [0.6, 1.1, 1.6].forEach((y, r) => { g.add(boite(1.7, 0.05, 0.42, '#6e4f36', 0, y - 0.05, -0.15)); for (let i = 0; i < 6; i++) g.add(cyl(0.08, 0.08, 0.22, cs[(i + r) % 6], -0.65 + i * 0.26, y + 0.08, -0.1, 8)); });
      return g;
    },
    banc_muscu(a) {
      const g = new T.Group(); g.add(boite(0.5, 0.12, 1.6, '#2b2e36', 0, 0.55, 0.2), boite(0.1, 0.5, 0.1, '#555b66', 0, 0.28, 0.8), boite(0.1, 0.5, 0.1, '#555b66', 0, 0.28, -0.4));
      g.add(boite(0.08, 1.2, 0.08, '#555b66', -0.6, 0.6, -0.55), boite(0.08, 1.2, 0.08, '#555b66', 0.6, 0.6, -0.55));
      const barre = new T.Group(); barre.add(cyl(0.03, 0.03, 2.1, '#cfd6de', 0, 0, 0, 8)); barre.children[0].rotation.z = Math.PI / 2;
      [-0.85, 0.85].forEach((x) => { const d = cyl(0.3, 0.3, 0.08, '#1e1f24', x, 0, 0, 16); d.rotation.z = Math.PI / 2; barre.add(d); });
      barre.position.set(0, 1.2, -0.55); g.add(barre); g.userData.barre = barre;
      return g;
    },
    tapis_course(a) {
      const g = new T.Group(); g.add(boite(0.9, 0.2, 2, '#2b2e36', 0, 0.1, 0.2));
      const bande = boite(0.7, 0.02, 1.8, '#121317', 0, 0.21, 0.2); g.add(bande);
      g.add(boite(0.06, 1.2, 0.06, '#555b66', -0.4, 0.8, -0.7), boite(0.06, 1.2, 0.06, '#555b66', 0.4, 0.8, -0.7), boite(0.9, 0.3, 0.2, '#3b3f48', 0, 1.4, -0.7));
      const e = ecran(0.5, 0.2, 'graphe', a); e.position.set(0, 1.42, -0.59); e.rotation.x = -0.3; g.add(e);
      g.userData.anim = (t) => e.userData.anim(t);
      return g;
    },
    tapis_yoga(a) { const g = new T.Group(); g.add(boite(0.8, 0.03, 1.9, a, 0, 0.02, 0.3)); g.add(cyl(0.12, 0.12, 0.8, a, 0, 0.12, -0.75, 10)).children.at(-1).rotation.z = Math.PI / 2; return g; },
    barre_traction(a) {
      const g = new T.Group(); g.add(boite(0.1, 2.6, 0.1, '#555b66', -0.8, 1.3, 0), boite(0.1, 2.6, 0.1, '#555b66', 0.8, 1.3, 0));
      const b = cyl(0.035, 0.035, 1.7, '#cfd6de', 0, 2.5, 0, 8); b.rotation.z = Math.PI / 2; g.add(b);
      return g;
    },
    kettlebells(a) {
      const g = new T.Group(); g.add(boite(1.6, 0.5, 0.6, '#3b3f48', 0, 0.25, -0.1));
      [-0.5, 0, 0.5].forEach((x, i) => { g.add(boule(0.16 + i * 0.03, '#1e1f24', x, 0.66 + i * 0.03, -0.1)); const h = new T.Mesh(new T.TorusGeometry(0.09, 0.025, 6, 12), mat('#1e1f24')); h.position.set(x, 0.85 + i * 0.05, -0.1); g.add(h); });
      return g;
    },
    coin_nutrition(a) {
      const g = OBJ.table(a); g.add(cyl(0.09, 0.07, 0.3, a, -0.3, 1.05, 0, 10), cyl(0.3, 0.2, 0.15, '#ffffff', 0.35, 0.97, 0, 14));
      ['#f2c94c', '#e85d3a', '#6fcf97'].forEach((c, i) => g.add(boule(0.08, c, 0.28 + i * 0.08, 1.07, 0)));
      return g;
    },
    sac_frappe(a) {
      const g = new T.Group(); g.add(boite(0.1, 2.8, 0.1, '#555b66', 0, 1.4, -0.5), boite(0.1, 0.1, 0.7, '#555b66', 0, 2.75, -0.2));
      const sac = new T.Group(); sac.add(cyl(0.3, 0.3, 1.1, '#b23a2e', 0, -0.75, 0, 14)); sac.position.set(0, 2.7, 0.1); g.add(sac);
      g.userData.anim = (t) => { sac.rotation.x = Math.sin(t * 2.2) * 0.06; };
      g.userData.sac = sac;
      return g;
    },
    baie_serveurs(a) {
      const g = new T.Group(); g.add(boite(1.4, 2.6, 1, '#11141b', 0, 1.3, 0), boite(1.42, 0.04, 1.02, '#2a3142', 0, 2.62, 0));
      const leds = [];
      for (let r = 0; r < 9; r++) { g.add(boite(1.2, 0.2, 0.02, '#1a1f2a', 0, 0.35 + r * 0.25, 0.51)); for (let i = 0; i < 6; i++) { const l = boite(0.04, 0.04, 0.02, a, -0.5 + i * 0.07, 0.35 + r * 0.25, 0.53, brille(i % 3 ? a : '#ffb84d')); g.add(l); leds.push(l); } }
      g.userData.anim = (t) => { leds.forEach((l, i) => { l.visible = Math.sin(t * (3 + (i % 7)) + i * 1.7) > -0.3; }); };
      return g;
    },
    bureau_ecrans(a) {
      const g = OBJ.table(a); const ecrans = [];
      [-0.42, 0.42].forEach((x, i) => { g.add(boite(0.75, 0.48, 0.04, '#1b1e26', x, 1.35, -0.25)); const e = ecran(0.68, 0.42, i ? 'graphe' : 'code', a); e.position.set(x, 1.35, -0.22); g.add(e); ecrans.push(e); g.add(boite(0.05, 0.4, 0.05, '#1b1e26', x, 1.0, -0.28)); });
      g.add(boite(0.8, 0.03, 0.25, '#2a2d36', 0, 0.92, 0.15));
      g.add(OBJ._chaise(a));
      g.userData.anim = (t) => ecrans.forEach((e) => e.userData.anim(t));
      return g;
    },
    poste_hacker(a) {
      const g = OBJ.table('#1b1e26'); const ecrans = [];
      [[-0.75, 0.35], [0, 0], [0.75, -0.35]].forEach(([x, ry], i) => { const e = ecran(0.66, 0.42, i === 1 ? 'pluie' : 'code', '#36e27a'); e.position.set(x, 1.38, -0.2 + Math.abs(ry) * 0.3); e.rotation.y = ry; g.add(e); ecrans.push(e); });
      const l = lueur('#36e27a', 2.2); l.position.set(0, 1.4, 0.2); l.material.opacity = 0.35; g.add(l);
      g.add(boite(0.8, 0.03, 0.25, '#14161c', 0, 0.92, 0.15), OBJ._chaise('#14161c'));
      g.userData.anim = (t) => ecrans.forEach((e) => e.userData.anim(t));
      return g;
    },
    mur_ecrans(a) {
      const g = new T.Group(); const ecrans = [];
      for (let r = 0; r < 2; r++) for (let i = 0; i < 3; i++) { g.add(boite(0.95, 0.6, 0.05, '#11141b', -1 + i, 1.5 + r * 0.68, -0.6)); const e = ecran(0.88, 0.54, (r + i) % 2 ? 'graphe' : 'code', a); e.position.set(-1 + i, 1.5 + r * 0.68, -0.57); g.add(e); ecrans.push(e); }
      g.add(OBJ.table(a));
      g.userData.anim = (t) => ecrans.forEach((e) => e.userData.anim(t));
      return g;
    },
    armoire_reseau(a) {
      const g = new T.Group(); g.add(boite(1.2, 2, 0.6, '#1a1f2a', 0, 1, 0)); const leds = [];
      const cs = ['#2f80ed', '#f2c94c', '#eb5757', '#6fcf97', a];
      for (let r = 0; r < 5; r++) { g.add(boite(1, 0.14, 0.02, '#262c3a', 0, 0.5 + r * 0.3, 0.31)); for (let i = 0; i < 8; i++) { const c = cyl(0.012, 0.012, 0.5, cs[(i + r) % 5], -0.4 + i * 0.11, 0.25 + r * 0.3, 0.34, 4); g.add(c); const l = boite(0.03, 0.03, 0.02, a, -0.4 + i * 0.11, 0.53 + r * 0.3, 0.33, brille(a)); g.add(l); leds.push(l); } }
      g.userData.anim = (t) => leds.forEach((l, i) => { l.visible = ((t * 4 + i * 0.37) % 1) > 0.25; });
      return g;
    },
    robot(a) {
      const g = new T.Group(); const r = new T.Group();
      r.add(boite(0.6, 0.7, 0.4, '#cfd6de', 0, 0.9, 0), boite(0.45, 0.35, 0.35, '#e8ecf2', 0, 1.45, 0), boite(0.3, 0.08, 0.02, a, 0, 1.47, 0.18, brille(a)));
      r.add(cyl(0.02, 0.02, 0.25, '#9aa3ad', 0, 1.75, 0, 6)); const an = boule(0.05, a, 0, 1.88, 0, brille(a)); r.add(an);
      r.add(cyl(0.18, 0.22, 0.5, '#9aa3ad', 0, 0.3, 0, 12));
      g.add(r); g.userData.anim = (t) => { r.position.y = Math.sin(t * 2) * 0.05; r.rotation.y = Math.sin(t * 0.7) * 0.4; an.visible = (t % 1) > 0.3; };
      return g;
    },
    table(a) { const g = new T.Group(); g.add(boite(2, 0.08, 1, '#8a6648', 0, 0.86, 0)); [[-0.9, -0.42], [0.9, -0.42], [-0.9, 0.42], [0.9, 0.42]].forEach(([x, z]) => g.add(boite(0.08, 0.84, 0.08, '#6e4f36', x, 0.42, z))); return g; },
    _chaise(a) { const g = new T.Group(); g.add(boite(0.5, 0.08, 0.5, '#2a2d36', 0, 0.5, 0.75), boite(0.5, 0.6, 0.06, '#2a2d36', 0, 0.82, 1.0), cyl(0.04, 0.04, 0.45, '#555b66', 0, 0.25, 0.75, 6)); return g; },
    etagere(a) {
      const g = new T.Group(); g.add(boite(1.8, 2.2, 0.45, '#7a5a40', 0, 1.1, -0.2));
      const cs = ['#b23a2e', '#2f80ed', '#f2c94c', '#6fcf97', '#bb6bd9', '#e8e2d6', a];
      [0.3, 0.85, 1.4, 1.95].forEach((y, r) => { g.add(boite(1.7, 0.04, 0.45, '#5e4430', 0, y - 0.06, -0.15)); let x = -0.78; for (let i = 0; x < 0.75; i++) { const w = 0.07 + ((i * 7 + r) % 4) * 0.02, h = 0.32 + ((i * 5 + r) % 3) * 0.06; g.add(boite(w, h, 0.3, cs[(i + r * 2) % cs.length], x + w / 2, y + h / 2 - 0.04, -0.1)); x += w + 0.01; } });
      return g;
    },
    ecran(a) { const g = OBJ.table(a); g.add(boite(1.1, 0.7, 0.05, '#1b1e26', 0, 1.45, -0.2)); const e = ecran(1.0, 0.62, 'code', a); e.position.set(0, 1.45, -0.17); g.add(e); g.userData.anim = (t) => e.userData.anim(t); return g; },
    machine(a) {
      const g = new T.Group(); g.add(boite(1.3, 1.4, 1, '#9aa3ad', 0, 0.7, 0), boite(0.5, 0.35, 0.02, '#1b1e26', -0.2, 1.05, 0.51));
      const v = boule(0.06, a, 0.4, 1.05, 0.52, brille(a)); g.add(v, cyl(0.12, 0.12, 0.05, '#555b66', 0.35, 0.65, 0.52, 12)); g.children.at(-1).rotation.x = Math.PI / 2;
      const e = ecran(0.46, 0.3, 'graphe', a); e.position.set(-0.2, 1.05, 0.53); g.add(e);
      g.userData.anim = (t) => { v.visible = (t % 1) > 0.4; e.userData.anim(t); };
      return g;
    },
    plante(a) {
      const g = new T.Group(); g.add(cyl(0.32, 0.24, 0.5, '#b5651d', 0, 0.25, 0, 12));
      const f = new T.Group(); for (let i = 0; i < 9; i++) { const b = boule(0.18 + (i % 3) * 0.05, i % 2 ? '#3f8f4f' : '#56a85f', Math.cos(i * 2.4) * 0.25, 0.7 + (i % 4) * 0.18, Math.sin(i * 2.4) * 0.25); f.add(b); } g.add(f);
      g.add(boule(0.07, a, 0.15, 1.25, 0.1), boule(0.07, a, -0.2, 1.1, -0.05));
      g.userData.anim = (t) => { f.rotation.z = Math.sin(t * 1.3) * 0.04; };
      return g;
    },
    etabli(a) {
      const g = new T.Group(); g.add(boite(2.2, 0.12, 1, '#a07850', 0, 0.9, 0)); [[-1, -0.42], [1, -0.42], [-1, 0.42], [1, 0.42]].forEach(([x, z]) => g.add(boite(0.1, 0.9, 0.1, '#6e4f36', x, 0.45, z)));
      g.add(boite(2.2, 1.2, 0.05, '#c9a77c', 0, 1.6, -0.5)); [-0.7, -0.3, 0.1, 0.5].forEach((x, i) => g.add(boite(0.06, 0.4, 0.04, ['#555b66', '#b23a2e', '#2f80ed', '#f2c94c'][i], x, 1.6, -0.46)));
      g.add(boite(0.5, 0.08, 0.3, '#e8c38f', 0.3, 1.0, 0.1), cyl(0.04, 0.04, 0.3, '#3b3f48', -0.5, 1.0, 0.15, 6));
      return g;
    },
    tableau(a) {
      const g = new T.Group(); g.add(boite(2, 1.3, 0.05, '#ffffff', 0, 1.6, -0.2), boite(2.08, 1.38, 0.03, '#9aa3ad', 0, 1.6, -0.23), boite(0.06, 1.1, 0.06, '#9aa3ad', -0.9, 0.55, -0.2), boite(0.06, 1.1, 0.06, '#9aa3ad', 0.9, 0.55, -0.2));
      for (let i = 0; i < 5; i++) g.add(boite(0.4 + (i % 3) * 0.3, 0.04, 0.01, i % 2 ? a : '#2d3446', -0.5 + (i % 2) * 0.4, 2.0 - i * 0.18, -0.17));
      return g;
    },
    fauteuil(a) {
      const g = new T.Group(); g.add(boite(1.1, 0.45, 0.9, a, 0, 0.32, 0), boite(1.1, 0.8, 0.2, a, 0, 0.8, -0.38), boite(0.2, 0.35, 0.9, a, -0.5, 0.65, 0), boite(0.2, 0.35, 0.9, a, 0.5, 0.65, 0));
      g.add(cyl(0.25, 0.25, 0.04, '#8a6648', 1.0, 0.6, 0, 14), cyl(0.04, 0.04, 0.6, '#6e4f36', 1.0, 0.3, 0, 6), cyl(0.06, 0.05, 0.1, '#ffffff', 1.0, 0.67, 0, 10));
      return g;
    },
    feu_camp(a) {
      const g = new T.Group(); for (let i = 0; i < 9; i++) { const a2 = i / 9 * Math.PI * 2; const p = new T.Mesh(new T.DodecahedronGeometry(0.16, 0), mat('#7d8088')); p.position.set(Math.cos(a2) * 0.6, 0.08, Math.sin(a2) * 0.6); g.add(p); }
      [0, 1, 2].forEach((i) => { const b = cyl(0.07, 0.07, 0.8, '#7a5233', 0, 0.2, 0, 6); b.rotation.set(0.5, i * 2.1, 0); g.add(b); });
      const f = lueur('#ff8a2a', 1.4); f.position.y = 0.45; g.add(f); const f2 = lueur('#ffd36a', 0.7); f2.position.y = 0.4; g.add(f2);
      g.userData.anim = (t) => { f.scale.setScalar(1.2 + Math.sin(t * 9) * 0.15); f2.scale.setScalar(0.6 + Math.sin(t * 13) * 0.1); };
      return g;
    },
    tente(a) { const g = new T.Group(); const t = new T.Mesh(new T.ConeGeometry(1.2, 1.7, 4), mat(a)); t.position.y = 0.85; t.rotation.y = Math.PI / 4; g.add(t); g.add(boite(0.5, 0.9, 0.02, '#2b2b2b', 0, 0.45, 0.62)); return g; },
    // --- dehors (TASK-039) : rien d'intérieur dans la forêt — un ruisseau, pas un lavabo
    ruisseau(a) {
      const g = new T.Group();
      const eau = new T.Mesh(new T.BoxGeometry(2.6, 0.06, 1.1), new T.MeshLambertMaterial({ color: '#3d86c6', transparent: true, opacity: 0.85 }));
      eau.position.set(0, 0.04, 0.15); g.add(eau);
      [[-1.35, 0.1, 0.7], [1.3, 0.05, -0.35], [-0.6, -0.45, 0.6], [0.7, 0.75, 0.5], [1.4, 0.7, 0.45], [-1.4, -0.4, 0.45]].forEach(([x, z, r]) => { const c = boule(r * 0.45, '#8d8d8d', x, 0.08, z); c.scale.y = 0.45; g.add(c); });
      const reflets = [0, 1, 2, 3].map((i) => { const r = boite(0.28, 0.01, 0.05, '#e8f4ff', -0.9 + i * 0.6, 0.08, 0.1); g.add(r); return r; });
      g.add(cyl(0.09, 0.09, 0.34, '#3f6b4a', 0.9, 0.25, 0.85, 10), cyl(0.05, 0.05, 0.06, '#222', 0.9, 0.45, 0.85, 8));  // gourde
      g.add(cyl(0.12, 0.08, 0.22, '#d9d2c4', 1.25, 0.18, 0.8, 10));  // filtre
      g.userData.anim = (t) => reflets.forEach((r, i) => { r.position.x = -1.2 + ((t * 0.35 + i * 0.25) % 1) * 2.4; });
      return g;
    },
    souche_carte(a) {
      const g = new T.Group(); g.add(cyl(0.45, 0.55, 0.7, '#6b4a2e', 0, 0.35, 0, 12), cyl(0.44, 0.44, 0.02, '#b48a5c', 0, 0.71, 0, 12));
      const carte = boite(0.6, 0.01, 0.42, '#efe6c8', 0, 0.73, 0); carte.rotation.y = 0.3; g.add(carte);
      [[-0.1, 0.05, '#4c8a3d'], [0.12, -0.08, '#3d86c6']].forEach(([x, z, c]) => g.add(boite(0.18, 0.012, 0.1, c, x, 0.74, z)));
      g.add(cyl(0.08, 0.08, 0.03, '#c9a227', 0.28, 0.75, 0.15, 14), cyl(0.06, 0.06, 0.031, '#f5f5f5', 0.28, 0.76, 0.15, 14));  // boussole
      return g;
    },
    billot(a) {
      const g = new T.Group(); g.add(cyl(0.38, 0.42, 0.55, '#6b4a2e', 0, 0.28, 0, 12), cyl(0.37, 0.37, 0.02, '#c19a6b', 0, 0.56, 0, 12));
      const manche = boite(0.06, 0.55, 0.06, '#8a6648', 0.05, 0.8, 0); manche.rotation.z = 0.5; g.add(manche, boite(0.2, 0.12, 0.04, '#aab2bb', -0.08, 1.02, 0));  // hache
      for (let i = 0; i < 6; i++) { const b = cyl(0.11, 0.11, 0.6, i % 2 ? '#7a5534' : '#6b4a2e', 0.75 + (i % 3) * 0.24, 0.11 + Math.floor(i / 3) * 0.2, -0.1, 8); b.rotation.x = Math.PI / 2; g.add(b); }  // bûches cordées
      return g;
    },
    marmite_feu(a) {
      const g = OBJ.feu_camp(a);
      [-0.6, 0.6].forEach((x) => { const p = boite(0.05, 1.2, 0.05, '#5b3b24', x, 0.6, 0); g.add(p); });
      const traverse = cyl(0.025, 0.025, 1.3, '#5b3b24', 0, 1.18, 0, 6); traverse.rotation.z = Math.PI / 2; g.add(traverse);
      g.add(cyl(0.26, 0.2, 0.3, '#2d2f35', 0, 0.68, 0, 14), boite(0.01, 0.35, 0.01, '#555', 0, 0.98, 0));  // chaudron
      const vapeur = [0, 1, 2].map((i) => { const v = lueur('#ffffff', 0.35); v.material.opacity = 0.25; v.position.set(0, 0.9 + i * 0.2, 0); g.add(v); return v; });
      const anim = g.userData.anim;
      g.userData.anim = (t) => { if (anim) anim(t); vapeur.forEach((v, i) => { const k = (t * 0.5 + i / 3) % 1; v.position.y = 0.85 + k * 0.8; v.material.opacity = 0.3 * (1 - k); }); };
      return g;
    },
    corde_noeuds(a) {
      const g = new T.Group();
      [-1.1, 1.1].forEach((x) => g.add(cyl(0.14, 0.17, 2.2, '#5b3b24', x, 1.1, -0.2, 8)));
      const corde = cyl(0.025, 0.025, 2.2, a, 0, 1.45, -0.2, 6); corde.rotation.z = Math.PI / 2; g.add(corde);
      [-0.55, 0, 0.55].forEach((x) => { const n = new T.Mesh(new T.TorusKnotGeometry(0.06, 0.02, 24, 5), mat(a)); n.position.set(x, 1.45, -0.2); g.add(n); });
      const bache = boite(1.8, 0.02, 1.2, '#4f6b3a', 0, 1.3, 0.35); bache.rotation.x = 0.35; g.add(bache);
      return g;
    },
    canne_peche(a) {
      const g = OBJ.ruisseau(a);
      g.add(boite(0.7, 0.35, 0.5, '#8d8d8d', -1.6, 0.17, -0.3));  // rocher pour s'asseoir
      const canne = cyl(0.015, 0.025, 2.2, '#6b4a2e', -1.1, 1.0, 0.2, 6); canne.rotation.x = -0.9; g.add(canne);
      const bouchon = boule(0.05, '#e8423a', -1.1, 0.12, 1.2); g.add(bouchon);
      const anim = g.userData.anim;
      g.userData.anim = (t) => { if (anim) anim(t); bouchon.position.y = 0.1 + Math.sin(t * 2.2) * 0.025; };
      return g;
    },
    carre_potager(a) {
      const g = new T.Group(); g.add(boite(2.2, 0.35, 1.2, '#8a6648', 0, 0.17, 0), boite(2.05, 0.05, 1.05, '#4a3423', 0, 0.36, 0));
      for (let i = 0; i < 4; i++) for (let j = 0; j < 2; j++) {
        const x = -0.75 + i * 0.5, z = -0.25 + j * 0.5;
        g.add(boule(0.16, i % 2 ? '#4c8a3d' : '#5fa83a', x, 0.5, z));
        if (i % 2 === 0) g.add(boule(0.07, '#e2412f', x + 0.08, 0.62, z + 0.05));
      }
      g.add(cyl(0.14, 0.12, 0.3, '#3d86c6', 1.3, 0.15, 0.5, 10));  // arrosoir
      return g;
    },
    bac_compost(a) {
      const g = new T.Group();
      [[-0.6, 0], [0.6, 0]].forEach(([x]) => { for (let i = 0; i < 4; i++) { g.add(boite(1.0, 0.16, 0.06, '#8a6648', x, 0.12 + i * 0.2, 0.5), boite(1.0, 0.16, 0.06, '#8a6648', x, 0.12 + i * 0.2, -0.5), boite(0.06, 0.16, 1.0, '#7a5a40', x - 0.5, 0.12 + i * 0.2, 0), boite(0.06, 0.16, 1.0, '#7a5a40', x + 0.5, 0.12 + i * 0.2, 0)); } });
      g.add(boite(0.94, 0.55, 0.94, '#4a3423', -0.6, 0.3, 0), boite(0.94, 0.35, 0.94, '#5b4029', 0.6, 0.2, 0));
      const fourche = boite(0.04, 1.2, 0.04, '#8a6648', 0.6, 0.9, 0.2); fourche.rotation.z = 0.3; g.add(fourche);
      return g;
    },
    arbre_fruitier(a) {
      const g = new T.Group(); g.add(cyl(0.14, 0.2, 1.6, '#6b4a2e', 0, 0.8, 0, 8));
      const feuillage = boule(1.0, '#4c8a3d', 0, 2.1, 0); feuillage.scale.set(1.15, 0.85, 1.15); g.add(feuillage);
      for (let i = 0; i < 10; i++) { const a2 = i * 2.4; g.add(boule(0.09, i % 3 ? '#e2412f' : '#f2c94c', Math.cos(a2) * 0.95, 1.8 + (i % 4) * 0.18, Math.sin(a2) * 0.95)); }
      g.add(boite(0.5, 0.3, 0.35, '#8a6648', 0.9, 0.15, 0.6));  // panier
      return g;
    },
    trousse(a) {
      const g = new T.Group(); g.add(cyl(0.45, 0.55, 0.6, '#6b4a2e', 0, 0.3, 0, 12));
      g.add(boite(0.55, 0.3, 0.35, '#d93b3b', 0, 0.76, 0), boite(0.06, 0.2, 0.01, '#ffffff', 0, 0.78, 0.18), boite(0.2, 0.06, 0.01, '#ffffff', 0, 0.78, 0.18));
      return g;
    },
    arbre(a) { const g = sapin(4.2); g.add(cyl(0.3, 0.3, 0.35, '#8a6648', 0.9, 0.17, 0.4, 10), boite(0.08, 0.5, 0.08, '#555b66', 0.95, 0.5, 0.6)); return g; },
    chevalet(a) {
      const g = new T.Group(); [-0.35, 0.35].forEach((x) => { const p = boite(0.06, 1.9, 0.06, '#8a6648', x, 0.95, 0); p.rotation.z = x > 0 ? 0.1 : -0.1; g.add(p); });
      g.add(boite(1.0, 0.8, 0.04, '#fffaf0', 0, 1.35, 0.08)); ['#2f80ed', a, '#f2c94c', '#6fcf97'].forEach((c, i) => g.add(boule(0.1 + i * 0.03, c, -0.25 + i * 0.17, 1.35 + (i % 2 ? 0.15 : -0.1), 0.11)));
      return g;
    },
    micro(a) {
      const g = new T.Group(); g.add(cyl(0.25, 0.25, 0.04, '#1e1f24', 0, 0.02, 0, 14), cyl(0.025, 0.025, 1.5, '#555b66', 0, 0.77, 0, 6), boule(0.1, '#2d2f35', 0, 1.6, 0.08));
      const l = lueur(a, 1.4); l.position.set(0, 2.2, -0.8); g.add(l, boite(1.6, 0.9, 0.05, '#1d1b26', 0, 2.1, -0.9));
      g.userData.anim = (t) => { l.material.opacity = 0.5 + Math.sin(t * 3) * 0.3; };
      return g;
    },
    coffre(a) { const g = new T.Group(); g.add(boite(1.2, 0.7, 0.7, '#7a5a40', 0, 0.35, 0), boite(1.24, 0.12, 0.74, a, 0, 0.72, 0), boite(0.16, 0.18, 0.04, '#f2c94c', 0, 0.55, 0.37)); return g; },
  };

  // ------------------------------------------------------------ le personnage (tenue et couleurs au choix)
  function personnage(tenue, c) {
    const g = new T.Group();
    const peau = mat(c.peau || '#e2b48c'), haut = mat(c.haut), bas = mat(c.bas), chap = mat(c.chapeau);
    const jambe = (x) => { const j = new T.Group(); const m = new T.Mesh(new T.BoxGeometry(0.22, 0.8, 0.24), tenue === 'sportif' ? peau : bas); m.position.y = -0.4; j.add(m);
      if (tenue === 'sportif') { const s = new T.Mesh(new T.BoxGeometry(0.24, 0.32, 0.26), bas); s.position.y = -0.14; j.add(s); }
      const b = new T.Mesh(new T.BoxGeometry(0.26, 0.16, 0.34), mat(tenue === 'sportif' ? '#f5f5f5' : '#2a2320')); b.position.set(0, -0.82, 0.05); j.add(b); j.position.set(x, 0.9, 0); return j; };
    const jg = jambe(-0.14), jd = jambe(0.14);
    const longue = tenue === 'scientifique' || tenue === 'chef';
    const corps = new T.Mesh(new T.BoxGeometry(0.62, longue ? 0.95 : 0.78, 0.36), haut); corps.position.y = longue ? 1.22 : 1.3;
    const tete = new T.Mesh(new T.SphereGeometry(0.24, 12, 9), peau); tete.position.y = 1.92;
    const bras = (x) => { const b = new T.Group(); const m = new T.Mesh(new T.BoxGeometry(0.17, 0.66, 0.2), tenue === 'sportif' ? peau : haut); m.position.y = -0.33; b.add(m);
      const main = new T.Mesh(new T.SphereGeometry(0.09, 6, 5), peau); main.position.y = -0.7; b.add(main); b.position.set(x, 1.66, 0); return b; };
    const bg = bras(-0.42), bd = bras(0.42);
    g.add(jg, jd, corps, tete, bg, bd);
    const yeux = [-0.08, 0.08].map((x) => { const y = new T.Mesh(new T.SphereGeometry(0.03, 6, 5), mat('#1b1b1b')); y.position.set(x, 1.95, 0.22); g.add(y); return y; });
    const acc = (m, x, y, z) => { m.position.set(x, y, z); g.add(m); return m; };
    if (tenue === 'chef') {
      acc(new T.Mesh(new T.CylinderGeometry(0.2, 0.2, 0.3, 12), chap), 0, 2.22, 0); acc(new T.Mesh(new T.SphereGeometry(0.26, 12, 8), chap), 0, 2.42, 0);
      acc(new T.Mesh(new T.BoxGeometry(0.5, 0.7, 0.02), mat('#ffffff')), 0, 1.12, 0.19);
    } else if (tenue === 'sportif') {
      acc(new T.Mesh(new T.TorusGeometry(0.235, 0.04, 6, 16), chap), 0, 2.02, 0).rotation.x = Math.PI / 2;
    } else if (tenue === 'hacker') {
      const capuche = acc(new T.Mesh(new T.SphereGeometry(0.29, 12, 9, 0, Math.PI * 2, 0, Math.PI * 0.62), chap), 0, 1.95, -0.03);
      capuche.rotation.x = -0.25; acc(new T.Mesh(new T.BoxGeometry(0.66, 0.2, 0.4), chap), 0, 1.65, 0);
      yeux.forEach((y) => { y.material = brille('#36e27a'); });
    } else if (tenue === 'scientifique') {
      [-0.09, 0.09].forEach((x) => acc(new T.Mesh(new T.TorusGeometry(0.055, 0.012, 5, 12), mat('#222')), x, 1.96, 0.23));
      acc(new T.Mesh(new T.BoxGeometry(0.02, 0.5, 0.02), mat(c.chapeau)), 0, 1.25, 0.19);
    } else if (tenue === 'jardinier') {
      acc(new T.Mesh(new T.CylinderGeometry(0.45, 0.45, 0.04, 16), chap), 0, 2.1, 0); acc(new T.Mesh(new T.CylinderGeometry(0.22, 0.24, 0.18, 12), chap), 0, 2.2, 0);
      acc(new T.Mesh(new T.BoxGeometry(0.5, 0.45, 0.02), bas), 0, 1.2, 0.19);
    } else if (tenue === 'campeur') {
      acc(new T.Mesh(new T.ConeGeometry(0.25, 0.32, 8), chap), 0, 2.18, 0); acc(new T.Mesh(new T.SphereGeometry(0.07, 6, 5), mat('#f2f2f2')), 0, 2.36, 0);
      acc(new T.Mesh(new T.BoxGeometry(0.5, 0.6, 0.26), mat('#5f6b3a')), 0, 1.35, -0.3);
    } else if (tenue === 'employe') {
      acc(new T.Mesh(new T.BoxGeometry(0.08, 0.5, 0.02), chap), 0, 1.38, 0.19);
      acc(new T.Mesh(new T.SphereGeometry(0.25, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.45), mat('#3b2a20')), 0, 1.95, -0.02);
    } else if (tenue === 'artisan') {
      acc(new T.Mesh(new T.SphereGeometry(0.27, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), chap), 0, 2.0, 0); acc(new T.Mesh(new T.CylinderGeometry(0.33, 0.33, 0.03, 16), chap), 0, 2.0, 0.03);
      acc(new T.Mesh(new T.BoxGeometry(0.66, 0.1, 0.4), mat('#6e4f36')), 0, 0.95, 0);
    } else if (tenue === 'artiste') {
      const b = acc(new T.Mesh(new T.SphereGeometry(0.25, 12, 8), chap), 0.04, 2.12, 0); b.scale.set(1.1, 0.35, 1.1);
    }
    g.userData = { jg, jd, bg, bd, tete, corps };
    return g;
  }
  function repos(c) { const u = c.userData; ['jg', 'jd', 'bg', 'bd', 'tete'].forEach((k) => u[k].rotation.set(0, 0, 0)); u.corps.rotation.set(0, 0, 0); c.position.y = 0; }
  function marcher(c, s) {
    const u = c.userData, k = Math.sin(s * 9);
    repos(c); u.jg.rotation.x = k * 0.6; u.jd.rotation.x = -k * 0.6; u.bg.rotation.x = -k * 0.5; u.bd.rotation.x = k * 0.5; c.position.y = Math.abs(Math.cos(s * 9)) * 0.06;
  }
  // les gestes : quelques rotations des bras, des jambes et du corps, en boucle
  const GESTES = {
    couper(u, s) { u.bd.rotation.x = -1.2 + Math.abs(Math.sin(s * 10)) * 0.5; u.bg.rotation.set(-0.9, 0, 0.3); u.tete.rotation.x = 0.35; },
    remuer(u, s) { u.bd.rotation.set(-1.1 + Math.sin(s * 5) * 0.15, 0, -0.2 + Math.cos(s * 5) * 0.25); u.bg.rotation.x = -0.4; u.tete.rotation.x = 0.3; },
    enfourner(u, s, c) { const k = (Math.sin(s * 2) + 1) / 2; u.bg.rotation.x = u.bd.rotation.x = -1.4; c.position.y = -0.25 * k; u.jg.rotation.x = u.jd.rotation.x = -0.5 * k; u.corps.rotation.x = 0.3 * k; },
    laver(u, s) { u.bg.rotation.set(-1.0 + Math.sin(s * 6) * 0.15, 0, Math.cos(s * 6) * 0.2); u.bd.rotation.set(-1.0 + Math.cos(s * 6) * 0.15, 0, Math.sin(s * 6) * 0.2); u.tete.rotation.x = 0.4; },
    ouvrir(u, s) { const k = (Math.sin(s * 1.6) + 1) / 2; u.bd.rotation.set(-1.3 + k * 0.5, 0.4 * k, 0); u.corps.rotation.y = 0.3 * k; },
    dresser(u, s) { u.bg.rotation.x = -1.0 + Math.sin(s * 3) * 0.12; u.bd.rotation.x = -1.0 + Math.cos(s * 3) * 0.12; u.tete.rotation.x = 0.4; },
    soulever(u, s, c) { const k = (Math.sin(s * 3) + 1) / 2; u.bg.rotation.x = u.bd.rotation.x = -Math.PI + k * 1.1; c.position.y = -0.2 * (1 - k); u.jg.rotation.x = u.jd.rotation.x = -0.4 * (1 - k); },
    courir(u, s, c) { const k = Math.sin(s * 14); u.jg.rotation.x = k * 0.9; u.jd.rotation.x = -k * 0.9; u.bg.rotation.x = -k * 0.8 - 0.3; u.bd.rotation.x = k * 0.8 - 0.3; c.position.y = Math.abs(Math.cos(s * 14)) * 0.12; u.corps.rotation.x = 0.12; },
    etirer(u, s) { const k = Math.sin(s * 1.2); u.bg.rotation.set(-Math.PI + 0.1, 0, 0.3 + k * 0.3); u.bd.rotation.set(-Math.PI + 0.1, 0, -0.3 + k * 0.3); u.corps.rotation.z = k * 0.25; },
    tirer(u, s, c) { const k = (Math.sin(s * 3) + 1) / 2; u.bg.rotation.x = u.bd.rotation.x = -Math.PI + 0.1; c.position.y = 0.55 + k * 0.55; u.jg.rotation.x = u.jd.rotation.x = 0.3; },
    balancer(u, s, c) { const k = Math.sin(s * 3.5); u.bg.rotation.x = u.bd.rotation.x = -0.4 - k * 0.9; c.position.y = -0.18 * (1 - Math.abs(k)); u.corps.rotation.x = 0.3 * (1 - Math.abs(k)); },
    boire(u, s) { const k = (Math.sin(s * 1.5) + 1) / 2; u.bd.rotation.set(-1.6 - k * 0.8, 0, -0.3); u.tete.rotation.x = -0.35 * k; },
    frapper(u, s) { const k = Math.sin(s * 9), a = Math.max(0, k), b = Math.max(0, -k); u.bg.rotation.x = -1.2 - a * 0.4; u.bd.rotation.x = -1.2 - b * 0.4; u.corps.rotation.y = k * 0.25; },
    taper(u, s) { u.bg.rotation.x = -1.1 + Math.sin(s * 22) * 0.06; u.bd.rotation.x = -1.1 + Math.cos(s * 19) * 0.06; u.tete.rotation.x = 0.15 + Math.sin(s * 0.7) * 0.05; u.tete.rotation.y = Math.sin(s * 0.5) * 0.2; },
    inspecter(u, s) { u.bd.rotation.set(-1.4, 0, -0.1); u.tete.rotation.y = Math.sin(s * 1.2) * 0.5; u.corps.rotation.x = 0.15; u.bg.rotation.set(0, 0, 0.2); },
    brancher(u, s, c) { c.position.y = -0.35; u.jg.rotation.x = u.jd.rotation.x = -0.7; u.bd.rotation.x = -1.3 + Math.sin(s * 4) * 0.2; u.bg.rotation.x = -1.0; u.tete.rotation.x = 0.4; },
    lire(u, s) { u.bg.rotation.set(-1.0, 0, 0.35); u.bd.rotation.set(-1.0, 0, -0.35); u.tete.rotation.x = 0.45 + Math.sin(s * 0.8) * 0.05; },
    ecrire(u, s) { u.bd.rotation.set(-1.5 + Math.sin(s * 6) * 0.08, 0, -0.1 + Math.cos(s * 3) * 0.15); u.tete.rotation.x = 0.1; },
    arroser(u, s) { u.bd.rotation.set(-1.1, 0, -0.2); u.bg.rotation.set(-0.9, 0, 0.2); u.corps.rotation.x = 0.15 + Math.sin(s * 2) * 0.05; u.tete.rotation.x = 0.4; },
    marteler(u, s) { u.bd.rotation.x = -2.6 + Math.abs(Math.sin(s * 5)) * 1.6; u.bg.rotation.x = -0.8; u.tete.rotation.x = 0.35; },
    presenter(u, s) { u.bd.rotation.set(-1.4, 0, -0.6 + Math.sin(s * 1.5) * 0.3); u.bg.rotation.set(-0.3, 0, 0.3); u.tete.rotation.y = Math.sin(s * 0.8) * 0.3; },
    peindre(u, s) { u.bd.rotation.set(-1.5 + Math.sin(s * 4) * 0.2, 0, Math.cos(s * 3) * 0.3); u.tete.rotation.x = 0.05; },
    puiser(u, s, c) { const k = (Math.sin(s * 1.8) + 1) / 2; c.position.y = -0.45; u.jg.rotation.x = u.jd.rotation.x = -1.1; u.corps.rotation.x = 0.35 + 0.15 * k; u.bd.rotation.set(-0.6 - 0.5 * k, 0, -0.1); u.bg.rotation.set(-0.4, 0, 0.2); u.tete.rotation.x = 0.45; },
    pecher(u, s) { const k = Math.sin(s * 0.9); u.bd.rotation.set(-1.1 + k * 0.08, 0, -0.15); u.bg.rotation.set(-1.0 + k * 0.08, 0, 0.15); u.tete.rotation.x = 0.2; u.tete.rotation.y = Math.sin(s * 0.4) * 0.25; },
    nouer(u, s) { u.bg.rotation.set(-1.3 + Math.sin(s * 7) * 0.12, 0, 0.35 + Math.cos(s * 7) * 0.1); u.bd.rotation.set(-1.3 + Math.cos(s * 7) * 0.12, 0, -0.35 + Math.sin(s * 7) * 0.1); u.tete.rotation.x = 0.35; },
    chanter(u, s, c) { u.bd.rotation.set(-1.9, 0, -0.3); u.bg.rotation.set(-0.5 - Math.max(0, Math.sin(s * 3)) * 0.8, 0, 0.4); c.position.y = Math.abs(Math.sin(s * 4)) * 0.05; u.tete.rotation.x = -0.15; },
    compter(u, s) { u.bg.rotation.x = -1.0; u.bd.rotation.set(-1.0 + Math.abs(Math.sin(s * 6)) * 0.25, 0, -0.1); u.tete.rotation.x = 0.4; },
  };

  // ------------------------------------------------------------ décor des murs, selon le monde
  function decorer(scene, type, d, anims) {
    const acc = d.accent, mur = new T.Color(d.murs);
    const clair = mur.clone().lerp(new T.Color('#ffffff'), 0.35), fonce = mur.clone().multiplyScalar(0.8);
    if (type === 'cuisine') {
      for (let x = -9; x < 9.4; x += 0.6) for (let y = 0.9; y < 2.6; y += 0.3) scene.add(boite(0.56, 0.26, 0.02, ((x * 10 + y * 10) | 0) % 2 ? clair : '#ffffff', x + 0.3, y, -6.33));
      scene.add(boite(4, 0.05, 0.05, '#555b66', -5, 3.0, -6.0));
      [-6.4, -5.6, -4.8, -4, -3.3].forEach((x, i) => { scene.add(cyl(0.01, 0.01, 0.3, '#555b66', x, 2.83, -6.0, 4)); const c = cyl(0.18 + (i % 2) * 0.06, 0.18, 0.1, i % 2 ? '#b87333' : '#3b3f48', x, 2.62, -6.0, 14); scene.add(c); });
      [-3, 3].forEach((x) => { scene.add(cyl(0.01, 0.01, 1.4, '#222', x, 4.5, 0, 4), cyl(0.35, 0.15, 0.3, acc, x, 3.7, 0, 14)); const l = lueur('#ffe2b0', 2.4); l.position.set(x, 3.4, 0); l.material.opacity = 0.5; scene.add(l); });
    } else if (type === 'gym') {
      [-6, -2, 2, 6].forEach((x) => { scene.add(boite(3.6, 2.4, 0.04, '#b9d4e8', x, 1.7, -6.32, new T.MeshLambertMaterial({ color: '#cfe3f2', emissive: '#30485c' }))); scene.add(boite(3.7, 0.06, 0.06, '#9aa3ad', x, 2.92, -6.3)); });
      for (let x = -8; x <= 8; x += 2) for (let z = -5; z <= 5; z += 2) scene.add(boite(1.94, 0.02, 1.94, (x + z) % 4 ? '#2a2d34' : '#30333b', x, 0.011, z));
      const c = document.createElement('canvas'); c.width = 512; c.height = 64; const g = c.getContext('2d'); g.fillStyle = acc; g.fillRect(0, 0, 512, 64); g.fillStyle = '#111'; g.font = 'bold 40px Inter, sans-serif'; g.textAlign = 'center'; g.fillText(_t('UN JOUR À LA FOIS'), 256, 46);
      const ban = new T.Mesh(new T.PlaneGeometry(8, 1), new T.MeshBasicMaterial({ map: new T.CanvasTexture(c) })); ban.position.set(0, 3.6, -6.32); scene.add(ban);
    } else if (type === 'serveurs') {
      for (let x = -9; x <= 9; x += 1.2) scene.add(boite(0.03, 0.03, 13, '#2c3446', x, 0.012, 0));
      for (let z = -6; z <= 6; z += 1.2) scene.add(boite(19, 0.03, 0.03, '#2c3446', 0, 0.012, z));
      [-3, 0, 3].forEach((z) => { scene.add(boite(17, 0.08, 0.5, '#3b4458', 0, 4.4, z)); for (let i = 0; i < 5; i++) scene.add(boite(17, 0.03, 0.04, ['#2f80ed', '#f2c94c', acc, '#eb5757', '#6fcf97'][i], 0, 4.47, z - 0.18 + i * 0.09)); });
      const bandes = [];
      [-9.3, 9.3].forEach((x) => { const b = boite(0.04, 0.06, 12, acc, x, 0.4, 0, brille(acc)); scene.add(b); bandes.push(b); });
      const grand = ecran(5, 1.6, 'graphe', acc); grand.position.set(0, 3.3, -6.32); scene.add(boite(5.2, 1.8, 0.05, '#0b0e15', 0, 3.3, -6.35), grand); anims.push((t) => grand.userData.anim(t));
      anims.push((t) => bandes.forEach((b, i) => { b.material.color.set(acc).multiplyScalar(0.6 + 0.4 * Math.sin(t * 2 + i)); }));
    } else if (!['foret', 'jardin', 'peche'].includes(type)) {
      // cadres, plantes et une fenêtre
      [-6, 6].forEach((x, i) => { scene.add(boite(1.6, 1.1, 0.04, fonce, x, 2.6, -6.33)); scene.add(boite(1.4, 0.9, 0.02, i ? acc : clair, x, 2.6, -6.3)); });
      scene.add(boite(3.4, 1.8, 0.03, '#bfe0f5', 0, 2.8, -6.33, new T.MeshBasicMaterial({ color: '#cfe8ff' })), boite(3.5, 0.08, 0.06, fonce, 0, 1.9, -6.3), boite(0.06, 1.8, 0.06, fonce, 0, 2.8, -6.3));
      [[-8.6, 5.4], [8.6, 5.4]].forEach(([x, z]) => { const pl = OBJ.plante(acc); pl.position.set(x, 0, z); scene.add(pl); anims.push(pl.userData.anim); });
    }
  }

  // ------------------------------------------------------------ la pièce
  const EMPLACEMENTS = [[-6, -4.4, 0], [-2, -4.6, 0], [2, -4.6, 0], [6, -4.4, 0], [-7.8, -0.6, Math.PI / 2], [7.8, -0.6, -Math.PI / 2],
    [-7.8, 3.0, Math.PI / 2], [7.8, 3.0, -Math.PI / 2], [-3.4, 4.6, Math.PI], [3.4, 4.6, Math.PI]];
  function construire(canvas, m) {
    const renderer = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(1.5, window.devicePixelRatio || 1));
    const scene = new T.Scene(), d = m.decor, ext = m.ext;
    scene.background = new T.Color(ext ? d.murs : new T.Color(d.murs).multiplyScalar(0.25));
    scene.fog = new T.Fog(scene.background, 26, 60);
    scene.add(new T.HemisphereLight('#ffffff', new T.Color(d.sol).multiplyScalar(0.6), 1.05));
    const soleil = new T.DirectionalLight('#fff6e6', 0.75); soleil.position.set(6, 14, 8); scene.add(soleil);
    const anims = [];
    if (ext) {
      const sol = new T.Mesh(new T.CircleGeometry(40, 48), mat(d.sol)); sol.rotation.x = -Math.PI / 2; scene.add(sol);
      for (let i = 0; i < 40; i++) { const a = i / 40 * Math.PI * 2 * 2 + (i % 3) * 0.5, r = 14 + (i % 4) * 3; const s = sapin(3 + (i % 4)); s.position.set(Math.cos(a) * r, 0, Math.sin(a) * r - 4); scene.add(s); }
      for (let i = 0; i < 30; i++) scene.add(boule(0.08, ['#f2c94c', '#ffffff', d.accent][i % 3], Math.cos(i * 2.3) * (4 + i % 6), 0.05, Math.sin(i * 1.7) * (3 + i % 5)));
    } else {
      scene.add(boite(19, 0.3, 13, d.sol, 0, -0.15, 0));
      for (let i = -9; i <= 9; i += 1.5) scene.add(boite(0.02, 0.02, 13, new T.Color(d.sol).multiplyScalar(0.85), i, 0.005, 0));
      scene.add(boite(19, 5.2, 0.3, d.murs, 0, 2.6, -6.5), boite(0.3, 5.2, 13, d.murs, -9.5, 2.6, 0), boite(0.3, 5.2, 13, d.murs, 9.5, 2.6, 0));
      scene.add(boite(19, 0.25, 0.32, d.accent, 0, 0.12, -6.45), boite(0.32, 0.25, 13, d.accent, -9.45, 0.12, 0), boite(0.32, 0.25, 13, d.accent, 9.45, 0.12, 0));
      scene.add(boite(19, 0.12, 0.32, d.accent, 0, 3.6, -6.45));
      const enseigne = lueur(d.accent, 4); enseigne.position.set(0, 4.3, -6.2); enseigne.material.opacity = 0.35; scene.add(enseigne);
      [-5, 0, 5].forEach((x) => { const l = lueur('#fff2d6', 2.2); l.position.set(x, 5, -1); l.material.opacity = 0.35; scene.add(l); });
    }
    decorer(scene, m.decorType || m.type, d, anims);
    // les postes
    const postes = [];
    m.postes.forEach((p, i) => {
      const [x, z, ry] = EMPLACEMENTS[i % EMPLACEMENTS.length];
      const fab = OBJ[p.objet] || OBJ.table;
      const g = fab(d.accent);
      g.position.set(x, 0, z); g.rotation.y = ry; g.userData.poste = p;
      if (!p.debloque) g.traverse((o) => { if (o.material && o.material.color && !o.isSprite) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.28; } });
      scene.add(g);
      if (g.userData.anim) anims.push(g.userData.anim);
      const dir = new T.Vector3(Math.sin(ry), 0, Math.cos(ry));
      const repere = lueur(p.debloque ? d.accent : '#888888', 0.9); repere.position.set(x + dir.x * 1.5, 0.05, z + dir.z * 1.5); repere.material.opacity = p.debloque ? 0.5 : 0.15; scene.add(repere);
      postes.push({ p, g, repere, debout: new T.Vector3(x + dir.x * 1.35, 0, z + dir.z * 1.35), regard: ry + Math.PI });
    });
    const perso = personnage(m.tenue, m.perso); perso.position.set(0, 0, 1.5); scene.add(perso);
    const camera = new T.PerspectiveCamera(46, 1, 0.1, 200);
    return { renderer, scene, camera, postes, perso, anims };
  }

  // ------------------------------------------------------------ fenêtre
  // o (TASK-050, mondes emboîtés) : { retour, fiches } — on y entre par la porte d'un bâtiment de BrainCraft; « retour »
  // y ramène à la fermeture; « fiches » (identifiants) garde seulement celles de la planète d'où l'on vient.
  async function ouvrir(categorie, apercu, o) {
    const visite = o?.visite;
    if (visite?.signal.aborted) return false;
    let m;
    try { m = apercu || await lire(`/api/monde?categorie=${encodeURIComponent(categorie)}`); }
    catch (e) { if (!visite?.signal.aborted) { toast(_t("Monde indisponible : {0}", e.message)); if (o && o.retour) o.retour(); } return false; }
    if (visite?.signal.aborted) return false;
    if (o && o.fiches) {
      const gardees = new Set(o.fiches);
      m = { ...m, postes: m.postes.map((p) => {
        const fiches = p.fiches.filter((f) => gardees.has(f.chemin));
        const facons = (p.facons || []).map((fa) => { const l = (fa.fiches || []).filter((c) => gardees.has(c)); return { ...fa, fiches: l, nb: l.length }; }).filter((fa) => fa.nb);  // les chiffres de la planète
        return { ...p, fiches, facons, nb: fiches.length, debloque: fiches.length > 0 };
      }),
        autres: (m.autres || []).filter((f) => gardees.has(f.chemin)) };
      m.faites = m.postes.filter((p) => p.debloque).length; m.fiches = gardees.size;
    }
    const z = elt('div', 'monde-ecran');
    const canvas = elt('canvas', 'monde-canvas');
    const tete = elt('div', 'monde-tete');
    const titre = elt('div', 'monde-titre');
    titre.append(elt('span', 'monde-icone', m.icone || '🌍'), elt('b', '', m.nom), elt('span', 'monde-niveau', _t('{0} · {1} · {2}/{3} postes · {4}', m.nom_perso, m.niveau, m.faites, m.postes.length, pluriel(m.fiches, 'fiche'))));
    const bRejouer = elt('button', 'monde-bouton', _t('⏮ Rejouer')); bRejouer.title = _t('Revoir ton monde se construire, dans l’ordre des dates de tes fiches, depuis le premier jour');
    const bVisite = elt('button', 'monde-bouton', _t('▶ Visite')); bVisite.title = _t('Le personnage fait le tour de ce que tu as appris');
    const bPerso = elt('button', 'monde-bouton', _t('🎨 Personnaliser')); bPerso.title = _t('Type de monde, couleurs, personnage, et monde imaginé par l’IA');
    const bX = elt('button', 'monde-fermer', o && o.retour ? _t('🚪 Sortir') : '✕'); bX.title = o && o.retour ? _t('Ressortir dehors (Échap)') : _t('Fermer (Échap)');
    const bListe = elt('button', 'monde-bouton monde-etroit', _t('📋 Postes')); bListe.title = _t('Afficher ou cacher la liste des postes');
    bListe.addEventListener('click', () => bListe.classList.toggle('actif', z.classList.toggle('liste-ouverte')));
    const bPlein = elt('button', 'monde-bouton', '⛶'); bPlein.title = _t('Plein écran : seulement le monde'); bPlein.setAttribute('aria-label', bPlein.title);
    bPlein.addEventListener('click', () => { if (window.S2BPleinEcran) window.S2BPleinEcran(true); });
    tete.append(titre, bRejouer, bVisite, bPerso, bListe, bPlein, bX);
    if (m.proposition) {  // TASK-047 : l'IA a préparé un monde pour cette catégorie; l'usager décide
      const bNeuf = elt('button', 'monde-bouton vert', _t('✨ Nouveau monde proposé'));
      bNeuf.title = _t('L’IA a imaginé un monde pour cette catégorie, selon la charte. Regarde-le et applique-le si tu veux.');
      bNeuf.addEventListener('click', () => { if (ouvert && ouvert.personnaliser) ouvert.personnaliser(); });
      tete.insertBefore(bNeuf, bRejouer);
    }
    // TASK-051 : l'ancien écran « camp de bushcraft » est fondu ici : ses « coins de la forêt » (abri sous terre,
    // tipi, hamac, pièges, fumoir…) s'ajoutent à la liste des postes du camping
    m.coins = [];
    if (/camping|plein_air|bushcraft|survie|outdoor/i.test(categorie)) {
      try {
        const r = await fetch(`/api/evolution_categorie?categorie=${encodeURIComponent(categorie)}`);
        const ev = r.ok ? await r.json() : null;
        const garde = o && o.fiches ? new Set(o.fiches) : null;
        m.coins = ((ev && ev.variantes) || []).map((v) => ({ ...v, fiches: (v.fiches || []).filter((f) => !garde || garde.has(f.chemin)) }))
          .filter((v) => v.fiches.length).map((v) => ({ ...v, nb: v.fiches.length, coin: true, action: _t('Un nouveau coin dans la forêt : {0}.', v.nom.toLowerCase()) }));
      } catch { /* sans coins */ }
    }
    if (visite?.signal.aborted) return false;
    const cote = elt('div', 'monde-cote');
    const bandeau = elt('div', 'monde-bandeau'); bandeau.hidden = true;
    z.append(canvas, tete, cote, bandeau);
    const sc = construire(canvas, m);
    fermer(true);
    document.body.appendChild(z); document.body.classList.add('monde-ouvert');
    const etat = { z, sc, m, categorie, o, choisi: null, visite: !!visite, prochain: performance.now() + 1500, angle: 0.12, haut: 0.5, dist: 13.5, cible: null, temps: performance.now() };
    ouvert = etat;

    // --- liste des postes et fiches
    const liste = elt('ol', 'monde-postes'), detail = elt('div', 'monde-detail');
    function dessinerListe() {
      liste.replaceChildren();
      m.postes.forEach((p) => {
        const li = elt('li', p.debloque ? 'fait' : 'a-venir');
        li.append(elt('span', 'monde-coche', p.debloque ? '✓' : '🔒'), elt('b', '', p.nom), elt('span', 'monde-nb', p.debloque ? pluriel(p.nb, 'fiche') : _t('à apprendre')));
        li.addEventListener('click', () => choisir(p));
        if (etat.choisi === p) li.classList.add('choisi');
        liste.appendChild(li);
      });
      if ((m.coins || []).length) {
        liste.appendChild(elt('li', 'monde-groupe-liste', _t('🌲 Coins de la forêt')));
        m.coins.forEach((c) => {
          const li = elt('li', 'fait coin');
          li.append(elt('span', 'monde-coche', '✓'), elt('b', '', c.nom), elt('span', 'monde-nb', pluriel(c.nb, 'fiche')));
          li.addEventListener('click', () => choisir(c));
          if (etat.choisi === c) li.classList.add('choisi');
          liste.appendChild(li);
        });
      }
    }
    function montrerFiches(titreTxt, texte, fiches, facons) {
      detail.replaceChildren(elt('h4', '', titreTxt));
      if (texte) detail.appendChild(elt('p', 'monde-action', texte));
      if (facons && facons.length) {  // les différentes façons apprises pour ce poste : clic = seulement ses fiches
        detail.appendChild(elt('div', 'monde-groupe', _t('{0} apprises', pluriel(facons.length, 'façon'))));
        const puces = elt('div', 'monde-facons');
        let active = null;
        const liste2 = elt('div');
        const remplir = (filtre) => {
          liste2.replaceChildren();
          fiches.filter((f) => !filtre || filtre.fiches.includes(f.chemin)).forEach((f) => liste2.appendChild(boutonFiche(f)));
        };
        facons.forEach((fa) => {
          const b = elt('button', 'monde-facon'); b.append(elt('span', '', fa.nom), elt('b', '', String(fa.nb)));
          b.title = _t("Appris le {0} · clic pour ne voir que ces fiches", DATE(fa.date) || '…');
          b.addEventListener('click', () => { active = active === fa ? null : fa; puces.querySelectorAll('.monde-facon').forEach((x) => x.classList.toggle('actif', x === b && !!active)); remplir(active); });
          puces.appendChild(b);
        });
        detail.append(puces, liste2); remplir(null);
        return;
      }
      if (!fiches.length) detail.appendChild(elt('p', 'monde-vide', _t('Aucune fiche encore : apprends une vidéo sur ce sujet pour débloquer ce poste.')));
      fiches.forEach((f) => detail.appendChild(boutonFiche(f)));
    }
    function boutonFiche(f) {
      const b = elt('button', 'monde-fiche'); b.append(elt('span', '', f.titre), elt('small', '', DATE(f.date))); b.dataset.chemin = f.chemin;
      b.addEventListener('click', () => { if (S().ouvrirFiche) S().ouvrirFiche(f.chemin); });
      return b;
    }
    function vueNormale() {
      cote.replaceChildren(liste, detail);
      dessinerListe();
      if (etat.choisi) montrerFiches(etat.choisi.nom, etat.choisi.action, etat.choisi.fiches, etat.choisi.facons);
      else if (m.nb_autres) montrerFiches(_t('Autres fiches'), _t("{0} sans poste pour l’instant (un monde de l’IA peut leur en trouver un).", pluriel(m.nb_autres, 'fiche')), m.autres);
      else detail.replaceChildren(elt('p', 'monde-vide', _t('Clique un poste (ici ou dans la pièce) : le personnage y va et le fait.')));
    }
    function choisir(p) {
      if (etat.rejeu) finRejeu();  // l'usager choisit : le « Rejouer » s'arrête (sinon il reprend la main au poste suivant)
      etat.choisi = p; etat.visite = false; bVisite.classList.remove('actif');
      const po = sc.postes.find((x) => x.p === p); etat.cible = po || null;
      dessinerListe(); montrerFiches(p.nom, p.action, p.fiches, p.facons);
      if (!p.debloque && !p.coin) toast(_t("{0} : pas encore appris", p.nom));
      requestAnimationFrame(() => detail.scrollIntoView({ block: 'nearest', behavior: 'smooth' }));  // ses fiches, à l'écran
    }
    function rejouer() {
      const appris = etat.sc.postes.filter((x) => x.p.debloque && x.p.date).sort((a, b) => a.p.date.localeCompare(b.p.date));
      if (!appris.length) { toast(_t('Rien encore à rejouer : apprends une vidéo de cette catégorie.')); return; }
      etat.visite = false; bVisite.classList.remove('actif'); bRejouer.classList.add('actif'); bRejouer.textContent = _t('⏹ Arrêter');  // un bouton qui dit ce qu'il fera
      etat.sc.postes.forEach((x) => { x.g.visible = false; x.repere.visible = false; });
      etat.cible = null; etat.sc.perso.position.set(0, 0, 1.5);
      etat.rejeu = { liste: appris, i: 0, prochain: performance.now() + 900 };
      bandeau.hidden = false; bandeau.replaceChildren(elt('b', '', _t("Le {0}", DATE(m.debut) || 'premier jour')), elt('span', '', _t("{0} arrive dans un lieu vide.", m.nom_perso)));
    }
    function finRejeu() {
      etat.rejeu = null; bRejouer.classList.remove('actif'); bRejouer.textContent = _t('⏮ Rejouer');
      etat.sc.postes.forEach((x) => { x.g.visible = true; x.repere.visible = true; x.g.scale.setScalar(1); x.pop = null; });
      bandeau.replaceChildren(elt('b', '', _t('Aujourd’hui')), elt('span', '', _t("{0} poste{1} appris sur {2} · {3}", m.faites, m.faites > 1 ? 's' : '', m.postes.length, m.niveau)));
      setTimeout(() => { if (!etat.rejeu) bandeau.hidden = true; }, 5000);
    }
    bRejouer.addEventListener('click', () => (etat.rejeu ? finRejeu() : rejouer()));
    etat.rejouer = rejouer;
    bVisite.addEventListener('click', () => {
      etat.visite = !etat.visite; bVisite.classList.toggle('actif', etat.visite);
      etat.prochain = 0;
    });
    bX.addEventListener('click', () => fermer());
    bPerso.addEventListener('click', () => personnaliserVue());

    // --- personnalisation (aperçu en direct, enregistrée seulement sur « Enregistrer »)
    async function personnaliserVue() {
      let cat;
      try { cat = await lire('/api/mondes'); } catch (e) { toast(e.message); return; }
      const brouillon = { type: m.auto ? 'auto' : m.type, decor: { ...m.decor }, perso: { peau: '#e2b48c', ...m.perso }, tenue: m.tenue, nom_perso: m.nom_perso };
      const f = elt('div', 'monde-perso');
      f.appendChild(elt('h4', '', _t('🎨 Personnaliser ce monde')));
      const ligne = (lib, champ, aide) => { const l = elt('label', 'monde-champ'); l.append(elt('span', '', lib), champ); if (aide) l.dataset.aide = aide; f.appendChild(l); return champ; };
      const selType = document.createElement('select');
      selType.appendChild(new Option(_t('Automatique (selon le nom de la catégorie)'), 'auto'));
      cat.types.forEach((t) => selType.appendChild(new Option(`${t.icone} ${t.nom}`, t.id)));
      if (m.ia_dispo) selType.appendChild(new Option(_t('✨ Monde imaginé par l’IA'), 'ia'));
      selType.value = brouillon.type;
      ligne(_t('Monde'), selType, _t('Le lieu et ses postes. Les couleurs et le personnage se gardent par-dessus.'));
      const couleur = (obj, cle, lib) => { const c = document.createElement('input'); c.type = 'color'; c.value = obj[cle] || '#888888'; c.addEventListener('input', () => { obj[cle] = c.value; apercu(); }); ligne(lib, c); return c; };
      f.appendChild(elt('div', 'monde-groupe', _t('Décor')));
      couleur(brouillon.decor, 'sol', _t('Sol')); couleur(brouillon.decor, 'murs', m.ext ? _t('Ciel') : _t('Murs')); couleur(brouillon.decor, 'accent', _t('Accent'));
      f.appendChild(elt('div', 'monde-groupe', _t('Personnage')));
      const nom = document.createElement('input'); nom.type = 'text'; nom.maxLength = 30; nom.value = brouillon.nom_perso; nom.className = 'champ-texte';
      nom.addEventListener('input', () => { brouillon.nom_perso = nom.value; });
      ligne(_t('Nom'), nom);
      const selT = document.createElement('select');
      const NOMS_T = { chef: '👨‍🍳 Chef', sportif: _t('🏃 Sportif'), hacker: '🧑‍💻 Hacker', scientifique: _t('🧑‍🔬 Scientifique'), jardinier: _t('🧑‍🌾 Jardinier'), campeur: _t('🏕️ Campeur'), employe: _t('💼 Employé'), artisan: '👷 Artisan', artiste: _t('🎨 Artiste') };
      cat.tenues.forEach((t) => selT.appendChild(new Option(NOMS_T[t] || t, t)));
      selT.value = brouillon.tenue; selT.addEventListener('change', () => { brouillon.tenue = selT.value; apercu(); });
      ligne(_t('Tenue'), selT);
      couleur(brouillon.perso, 'haut', _t('Haut')); couleur(brouillon.perso, 'bas', _t('Bas')); couleur(brouillon.perso, 'chapeau', _t('Chapeau / accessoire')); couleur(brouillon.perso, 'peau', _t('Peau'));
      selType.addEventListener('change', async () => {
        brouillon.type = selType.value;
        // nouveau type : on repart de ses couleurs et de sa tenue, pour voir le vrai monde
        try {
          await envoyer('/api/mondes/personnaliser', { categorie, choix: { type: selType.value, decor: {}, perso: {}, tenue: '', nom_perso: '' } });
          const neuf = await lire(`/api/monde?categorie=${encodeURIComponent(categorie)}`);
          ouvrir(categorie, neuf, o).then(() => ouvert && ouvert.personnaliser && ouvert.personnaliser());
        } catch (e) { toast(e.message); }
      });
      const actions = elt('div', 'monde-actions');
      const bOk = elt('button', 'monde-bouton vert', _t('Enregistrer'));
      bOk.addEventListener('click', async () => {
        try {
          await envoyer('/api/mondes/personnaliser', { categorie, choix: { decor: brouillon.decor, perso: brouillon.perso, tenue: brouillon.tenue, nom_perso: brouillon.nom_perso } });
          toast(_t('Monde enregistré')); ouvrir(categorie, null, o);
        } catch (e) { toast(e.message); }
      });
      const bAuto = elt('button', 'monde-bouton', _t('Tout remettre par défaut'));
      bAuto.addEventListener('click', async () => { try { await envoyer('/api/mondes/oublier', { categorie }); toast(_t('Monde remis par défaut')); ouvrir(categorie, null, o); } catch (e) { toast(e.message); } });
      const bRetour = elt('button', 'monde-bouton', _t('← Retour')); bRetour.addEventListener('click', () => ouvrir(categorie, null, o));
      actions.append(bOk, bAuto, bRetour);
      f.appendChild(actions);
      // l'IA
      f.appendChild(elt('div', 'monde-groupe', _t('✨ Monde imaginé par l’IA')));
      const zoneIA = elt('div', 'monde-ia');
      const montrerProp = (prop) => {
        zoneIA.replaceChildren(elt('p', 'monde-action', _t('{0} {1} — {2} postes : {3}.', prop.icone, prop.nom, prop.postes.length, prop.postes.map((p) => p.nom).join(', '))));
        if (prop.corrections && prop.corrections.length) {  // ce que la charte a corrigé dans la réponse de l'IA
          const det = elt('details', 'monde-corrections');
          det.append(elt('summary', '', _t('La charte a corrigé {0} point(s)', prop.corrections.length)));
          prop.corrections.forEach((c) => det.appendChild(elt('div', 'monde-vide', c)));
          zoneIA.appendChild(det);
        }
        const bA = elt('button', 'monde-bouton vert', _t('Appliquer ce monde'));
        bA.addEventListener('click', async () => { try { await envoyer('/api/mondes/appliquer', { categorie }); toast(_t('Monde de l’IA appliqué')); ouvrir(categorie, null, o); } catch (e) { toast(e.message); } });
        const bR = elt('button', 'monde-bouton', _t('Redemander')); bR.addEventListener('click', demander);
        zoneIA.append(souhait, bA, bR);
      };
      // ton souhait (facultatif) : l'IA en tient compte, toujours dans les règles de la charte (TASK-050)
      const souhait = Object.assign(elt('textarea', 'monde-souhait'), { rows: 2, maxLength: 300, placeholder: _t('Ton souhait (facultatif) : ex. « un chalet en montagne avec un poêle à bois »') });
      async function demander() {
        const voeu = souhait.value.trim();
        zoneIA.replaceChildren(elt('p', 'monde-action', _t('L’IA lit tes fiches et imagine le monde… (jusqu’à deux minutes)')));
        try { montrerProp(await envoyer('/api/mondes/proposer', { categorie, souhait: voeu })); }
        catch (e) { zoneIA.replaceChildren(elt('p', 'monde-vide', _t("Impossible : {0}", e.message))); const b = elt('button', 'monde-bouton', _t('Réessayer')); b.addEventListener('click', demander); zoneIA.appendChild(b); }
      }
      if (m.proposition) montrerProp(m.proposition);
      else { zoneIA.appendChild(elt('p', 'monde-vide', _t('L’IA lit les titres de tes fiches et propose un lieu, ses postes, les gestes et les couleurs. Rien ne change tant que tu n’appliques pas.'))); const b = elt('button', 'monde-bouton', _t('✨ Proposer un monde')); b.addEventListener('click', demander); zoneIA.append(souhait, b); }
      f.appendChild(zoneIA);
      cote.replaceChildren(f);
      function apercu() {  // reconstruit la pièce avec le brouillon, sans enregistrer
        const neuf = { ...m, decor: { ...brouillon.decor }, perso: { ...brouillon.perso }, tenue: brouillon.tenue };
        const vieux = etat.sc; etat.sc = construire(canvas, neuf); etat.sc.perso.position.copy(vieux.perso.position); vieux.renderer.dispose(); redim();
      }
    }
    etat.personnaliser = personnaliserVue;

    // --- souris : glisser pour tourner, roulette pour zoomer, clic sur un poste
    const ray = new T.Raycaster(), souris = new T.Vector2();
    let appui = null;
    canvas.addEventListener('pointerdown', (e) => { appui = { x: e.clientX, y: e.clientY, a: etat.angle, h: etat.haut, bouge: false }; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', (e) => {
      if (appui) {
        const dx = e.clientX - appui.x, dy = e.clientY - appui.y;
        if (Math.abs(dx) + Math.abs(dy) > 4) appui.bouge = true;
        etat.angle = appui.a - dx * 0.006; etat.haut = Math.max(0.2, Math.min(1.25, appui.h + dy * 0.004));
        return;
      }
      const r = canvas.getBoundingClientRect(); souris.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(souris, etat.sc.camera);
      const touche = ray.intersectObjects(etat.sc.postes.map((x) => x.g), true)[0];
      canvas.style.cursor = touche ? 'pointer' : 'grab';
    });
    canvas.addEventListener('pointerup', (e) => {
      const fut = appui; appui = null;
      if (fut && fut.bouge) return;
      const r = canvas.getBoundingClientRect(); souris.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(souris, etat.sc.camera);
      const touche = ray.intersectObjects(etat.sc.postes.map((x) => x.g), true)[0];
      if (!touche) return;
      let o = touche.object; while (o && !o.userData.poste) o = o.parent;
      if (o) choisir(o.userData.poste);
    });
    canvas.addEventListener('wheel', (e) => { e.preventDefault(); etat.dist = Math.max(7, Math.min(30, etat.dist * (e.deltaY > 0 ? 1.1 : 0.9))); }, { passive: false });
    etat.clavier = (e) => {
      if (e.key !== 'Escape' || document.querySelector('#panneau-fiche.ouvert')) return;
      if (document.body.classList.contains('plein-ecran') && window.S2BPleinEcran) { window.S2BPleinEcran(false); e.stopImmediatePropagation(); e.preventDefault(); return; }  // Échap : d'abord quitter le plein écran
      e.stopImmediatePropagation();
      if (cote.querySelector('.monde-perso')) { vueNormale(); return; }  // Personnaliser ouvert : on le ferme, on reste dans le monde
      fermer();
    };
    addEventListener('keydown', etat.clavier, true);

    function redim() {
      const w = z.clientWidth, h = z.clientHeight, cam = etat.sc.camera;
      etat.sc.renderer.setSize(w, h, false); cam.aspect = w / h;
      const v = visite?.vue?.();
      const decal = w > 900 && !visite ? Math.min(200, cote.offsetWidth / 2 + 8) : 0;
      if (v) { cam.aspect = v.W / v.H; cam.setViewOffset(v.W, v.H, v.ox, v.oy, w, h); }
      else if (decal) cam.setViewOffset(w, h, decal, 0, w, h);
      else cam.clearViewOffset();
      cam.updateProjectionMatrix();
    }
    etat.redim = redim; addEventListener('resize', redim); redim();
    vueNormale();
    if (o && o.choisir) {  // TASK-053 : venu par la recherche de BrainCraft : le personnage va au poste de cette fiche
      const tient = (p) => (p.fiches || []).some((f) => f.chemin === o.choisir);
      const p = m.postes.find(tient) || (m.coins || []).find(tient);
      if (p) choisir(p); else montrerFiches(_t('Autres fiches'), '', m.autres || []);
      requestAnimationFrame(() => {
        const b = detail.querySelector(`.monde-fiche[data-chemin="${CSS.escape(o.choisir)}"]`);
        if (b) { b.classList.add('cherchee'); b.scrollIntoView({ block: 'center', behavior: 'smooth' }); }
      });
    }
    if (!visite && !apercu && m.postes.some((p) => p.debloque)) {  // la 1re fois, le monde se rejoue tout seul (un clic sur un poste l'arrête); ensuite, rien ne bouge tout seul
      let deja = false; const cle = `s2b-monde-vu:${categorie}:${m.type}`;
      try { deja = localStorage.getItem(cle) === '1'; localStorage.setItem(cle, '1'); } catch { /* */ }
      setTimeout(() => {
        if (ouvert !== etat || etat.choisi) return;
        if (!deja) rejouer();
      }, 1200);
    }

    // --- animation : le personnage marche vers le poste choisi, puis fait le geste
    const tmp = new T.Vector3();
    function boucle(t) {
      if (ouvert !== etat) return;
      etat.boucle = requestAnimationFrame(boucle);
      const s = t / 1000, dt = Math.min(0.05, (t - etat.temps) / 1000); etat.temps = t;
      const { sc: c } = etat, perso = c.perso;
      if (etat.rejeu && t > etat.rejeu.prochain && !document.querySelector('#panneau-fiche.ouvert')) {  // rejouer : chaque poste apparaît à sa date, le personnage le fait
        const r = etat.rejeu;
        if (r.i >= r.liste.length) finRejeu();
        else {
          const x = r.liste[r.i++];
          x.g.visible = true; x.repere.visible = true; x.pop = t;
          etat.cible = x; etat.choisi = x.p; dessinerListe(); montrerFiches(x.p.nom, x.p.action, x.p.fiches, x.p.facons);
          const niv = r.i === r.liste.length ? ` · ${m.niveau}` : '';
          bandeau.replaceChildren(elt('b', '', _t("Le {0}", DATE(x.p.date) || '…')), elt('span', '', `${x.p.nom} — ${x.p.action}${niv}`));
          r.prochain = t + 4200;
        }
      }
      c.postes.forEach((x) => {  // un poste qui apparaît : il pousse du sol avec un petit rebond
        if (x.pop == null) return;
        const k = Math.min(1, (t - x.pop) / 650), e = 1 + 2.2 * Math.pow(k - 1, 3) + 1.2 * Math.pow(k - 1, 2);
        x.g.scale.setScalar(k < 1 ? Math.max(0.01, e) : 1); if (k >= 1) x.pop = null;
      });
      if (etat.visite && t > etat.prochain && !document.querySelector('#panneau-fiche.ouvert')) {  // la visite : de poste appris en poste appris (en pause pendant la lecture d'une fiche)
        const appris = c.postes.filter((x) => x.p.debloque);
        if (appris.length) { const i = (appris.indexOf(etat.cible) + 1) % appris.length; etat.cible = appris[i]; etat.choisi = appris[i].p; dessinerListe(); montrerFiches(etat.choisi.nom, etat.choisi.action, etat.choisi.fiches, etat.choisi.facons); }
        etat.prochain = t + 6500;
      }
      if (etat.cible) {
        tmp.copy(etat.cible.debout).sub(perso.position); tmp.y = 0;
        const d = tmp.length();
        if (d > 0.08) {
          const v = Math.min(d, dt * 3.2); perso.position.addScaledVector(tmp.normalize(), v);
          perso.rotation.y = Math.atan2(tmp.x, tmp.z); marcher(perso, s);
        } else {
          perso.rotation.y = etat.cible.regard + Math.PI;
          repos(perso);
          const geste = etat.cible.p.debloque ? GESTES[etat.cible.p.geste] : GESTES.inspecter;
          if (geste) geste(perso.userData, s, perso);
          const sac = etat.cible.g.userData.sac; if (sac && etat.cible.p.geste === 'frapper') sac.rotation.x = Math.sin(s * 9) * 0.18;
          const barre = etat.cible.g.userData.barre; if (barre && etat.cible.p.geste === 'soulever') barre.position.y = 1.2 + (Math.sin(s * 3) + 1) * 0.25;
        }
      } else { repos(perso); perso.userData.tete.rotation.y = Math.sin(s * 0.6) * 0.5; perso.position.y = Math.sin(s * 2) * 0.015; }
      c.postes.forEach((x) => { x.repere.material.opacity = (x === etat.cible ? 0.85 : x.p.debloque ? 0.45 : 0.15) + (x === etat.cible ? Math.sin(s * 4) * 0.15 : 0); });
      c.anims.forEach((a) => a(s));
      if (visite) etat.angle += dt * 0.075;
      // caméra : tourne autour de la pièce, suit doucement le personnage
      const vise = new T.Vector3(perso.position.x * 0.35, 1.2, perso.position.z * 0.35);
      c.camera.position.set(vise.x + Math.sin(etat.angle) * etat.dist * Math.cos(etat.haut * 0.6), vise.y + etat.dist * Math.sin(etat.haut), vise.z + Math.cos(etat.angle) * etat.dist * Math.cos(etat.haut * 0.6));
      c.camera.lookAt(vise);
      c.renderer.render(c.scene, c.camera);
    }
    etat.boucle = requestAnimationFrame(boucle);
    return true;
  }
  function fermer(silence) {
    const e = ouvert; if (!e) return;
    ouvert = null;
    cancelAnimationFrame(e.boucle);
    removeEventListener('keydown', e.clavier, true); removeEventListener('resize', e.redim);
    try { e.sc.renderer.dispose(); e.sc.renderer.forceContextLoss(); } catch { /* */ }
    e.z.remove();
    if (!silence) document.body.classList.remove('monde-ouvert');
    if (!silence && e.o && e.o.retour) e.o.retour();  // on ressort par la porte : retour dans BrainCraft
  }

  addEventListener('s2b-monde', (e) => ouvrir(e.detail && e.detail.categorie, null, e.detail && e.detail.retour ? { retour: e.detail.retour } : null));
  window.S2BMonde = { ouvrir, fermer,
    fermerVisite: (signal) => { if (ouvert?.o?.visite?.signal === signal) fermer(true); },
    ouvert: () => !!ouvert,
    // l'atlas pose les mêmes objets sur les planètes (four, banc, baie de serveurs…)
    objet: (nom, accent) => (OBJ[nom] && !nom.startsWith('_') ? OBJ[nom] : OBJ.table)(accent || '#e8b23a'), _etat: () => ouvert && { categorie: ouvert.categorie, type: ouvert.m.type, postes: ouvert.m.postes.length, choisi: ouvert.choisi && ouvert.choisi.id, perso: ouvert.sc.perso.position.toArray().map((x) => +x.toFixed(2)) } };
})();
