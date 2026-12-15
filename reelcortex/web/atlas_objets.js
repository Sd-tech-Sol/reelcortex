/* Objets des planètes de l'Atlas (four, banc, baie de serveurs, sapin…) : formes simples en three.js, une par poste
   d'une catégorie. Repris des anciennes pièces des mondes (web/monde.js), retirées en TASK-088 avec BrainCraft :
   l'Atlas garde seulement ses petits objets. Aucune image téléchargée. */
(() => {
  'use strict';
  const L = window.CerveauLibs;
  if (!L || !L.THREE) return;
  const T = L.THREE;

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

  // l'Atlas pose ces objets sur les planètes; un nom inconnu (ou interne « _… ») donne une table
  window.S2BAtlasObjets = { objet: (nom, accent) => (OBJ[nom] && !nom.startsWith('_') ? OBJ[nom] : OBJ.table)(accent || '#e8b23a') };
})();
