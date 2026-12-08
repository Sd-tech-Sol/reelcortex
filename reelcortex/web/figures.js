/* Figures du cerveau (TASK-041) : des formes sophistiquées où les régions et les fiches sont placées DANS la figure
 * (œil, arbre de vie cosmique, spirale de Fibonacci, mandala, fleur de vie, Metatron, nébuleuse, cœur, infini, tore,
 * nautile, atome, lotus, soleil, yin-yang, flocon, ruche, vortex, cerveau, merkaba), avec leur décor vivant (l'œil
 * cligne et réagit au clic, l'arbre pulse et lâche des spores, les orbites tournent…).
 * - `dispos[nom](ctx)` place les nœuds (comme les dispositions de base d'app.js) et note les lignes de la figure;
 * - `decors[nom](T, opts)` construit le décor 3D animé (userData.anime(s)) à partir de ces lignes;
 * - `scenes` : une cinquantaine de scènes ajoutées à la galerie (Apparence › Scène), avec aperçu animé (`apercu`).
 * Réglages par navigateur (`s2b-figure`) : couleur (sinon l'accent de l'ambiance), vitesse, densité, animation.
 * Chargé AVANT scenes.js et app.js. Aucune donnée envoyée nulle part. */
(() => {
  'use strict';
  const PHI = (1 + Math.sqrt(5)) / 2, OR = 2.39996323, TAU = Math.PI * 2;
  const F = { R: 120, lignes: [], centres: [], orbites: [], plan: 'face' };

  // ------------------------------------------------------------------ réglages (couleur, vitesse, densité)
  const DEFAUT = { couleur: '', vitesse: 1, densite: 1, anime: true };
  function reglages() {
    try { return { ...DEFAUT, ...JSON.parse(localStorage.getItem('s2b-figure') || '{}') }; } catch { return { ...DEFAUT }; }
  }
  function regler(cle, valeur) {
    const r = reglages();
    if (cle === 'couleur') r.couleur = /^#[0-9a-f]{6}$/i.test(valeur) ? valeur : '';
    if (cle === 'vitesse') r.vitesse = Math.min(3, Math.max(0, Number(valeur) || 0));
    if (cle === 'densite') r.densite = Math.min(2, Math.max(0.3, Number(valeur) || 1));
    if (cle === 'anime') r.anime = !!valeur;
    try { localStorage.setItem('s2b-figure', JSON.stringify(r)); } catch { /* */ }
    window.dispatchEvent(new CustomEvent('s2b-figure', { detail: r }));
    return r;
  }

  // ------------------------------------------------------------------ outils de placement
  function preparer(ctx) {
    const { groupes, noms } = ctx;
    const cats = noms.map((g) => ({ g, tete: groupes.get(g).tete, membres: groupes.get(g).membres.sort((a, b) => String(a.id).localeCompare(String(b.id))) }));
    const N = cats.reduce((s, c) => s + c.membres.length + (c.tete ? 1 : 0), 0);
    F.R = 70 + Math.sqrt(Math.max(1, N)) * 9;
    F.lignes = []; F.centres = []; F.orbites = [];
    F.plan = (dispos[ctx.dispo] && dispos[ctx.dispo].plan) || 'face';
    return { cats, N, R: F.R, K: Math.max(1, cats.length), h: melange(ctx.h), place: ctx.place };
  }
  // le hachage d'app.js donne des valeurs voisines pour « id+x » et « id+y » : on les brasse (murmur3 fmix32)
  const melange = (h) => (t) => {
    let x = Math.floor(h(t) * 4294967295) >>> 0;
    x ^= x >>> 16; x = Math.imul(x, 0x85ebca6b); x ^= x >>> 13; x = Math.imul(x, 0xc2b2ae35); x ^= x >>> 16;
    return (x >>> 0) / 4294967296;
  };
  const tous = (cats) => cats.flatMap((c) => (c.tete ? [c.tete, ...c.membres] : c.membres));
  const cercle = (cx, cy, r, n = 64, z = 0) => Array.from({ length: n + 1 }, (_, i) => [cx + Math.cos((i / n) * TAU) * r, cy + Math.sin((i / n) * TAU) * r, z]);
  const gauss = (h, id) => { const u = Math.max(1e-6, h(`${id}g1`)), v = h(`${id}g2`); return Math.sqrt(-2 * Math.log(u)) * Math.cos(TAU * v); };

  const dispos = {
    // L'œil : la pupille au centre (le noyau), chaque catégorie un rayon de l'iris, les fiches dans l'iris
    oeil(ctx) {
      const { cats, R, K, h, place } = preparer(ctx);
      cats.forEach((c, k) => {
        const a = (k / K) * TAU + Math.PI / 2;
        if (c.tete) place(c.tete, Math.cos(a) * R * 0.36, Math.sin(a) * R * 0.36, R * 0.12);
        const M = Math.max(1, c.membres.length);
        c.membres.forEach((n, j) => {
          const r = R * (0.42 + 0.5 * ((j + 0.5) / M) ** 0.8), da = (h(n.id) - 0.5) * (TAU / K) * 0.75;
          place(n, Math.cos(a + da) * r, Math.sin(a + da) * r, R * 0.14 * (1 - (r / R) ** 2) + (h(`${n.id}z`) - 0.5) * 3);
        });
      });
      F.lignes.push(cercle(0, 0, R * 0.3, 72), cercle(0, 0, R * 0.95, 96));
      for (let i = 0; i < 48; i++) { const a = (i / 48) * TAU; F.lignes.push([[Math.cos(a) * R * 0.32, Math.sin(a) * R * 0.32, 1], [Math.cos(a + 0.12) * R * 0.92, Math.sin(a + 0.12) * R * 0.92, 1]]); }
    },
    // L'arbre de vie cosmique : le noyau est la racine, un tronc, une branche par catégorie, les fiches en feuillage
    arbre_cosmique(ctx) {
      const { cats, R, K, h, place } = preparer(ctx);
      const base = [0, -R * 0.95, 0], haut = [0, -R * 0.15, 0];
      if (ctx.noyau) place(ctx.noyau, ...base);
      F.lignes.push([base, haut]);
      for (let r = 0; r < 5; r++) { const a = -Math.PI / 2 + (r - 2) * 0.45; F.lignes.push([base, [Math.cos(a) * R * 0.5, -R * 0.95 + Math.sin(a) * R * 0.18, (r - 2) * 6]]); }
      cats.forEach((c, k) => {
        const t = K === 1 ? 0.5 : k / (K - 1), th = (t - 0.5) * 2.3, phi = k * OR;
        const d = [Math.sin(th), Math.cos(th) * 0.95 + 0.25, Math.sin(phi) * 0.35];
        const tete = [haut[0] + d[0] * R * 0.5, haut[1] + d[1] * R * 0.5, d[2] * R * 0.5];
        const bout = [haut[0] + d[0] * R * 0.85, haut[1] + d[1] * R * 0.85, d[2] * R * 0.85];
        F.lignes.push([haut, tete, bout]);
        F.centres.push(bout);
        if (c.tete) place(c.tete, ...tete);
        const M = Math.max(1, c.membres.length);
        c.membres.forEach((n, j) => {
          const s = Math.sqrt((j + 0.5) / M) * R * 0.24, a = j * OR, b = Math.acos(1 - 2 * h(`${n.id}b`));
          const p = [bout[0] + Math.sin(b) * Math.cos(a) * s, bout[1] + Math.cos(b) * s * 0.8 + R * 0.04, bout[2] + Math.sin(b) * Math.sin(a) * s];
          place(n, ...p);
          if (j % 4 === 0) F.lignes.push([tete, p]);  // rameaux
        });
      });
    },
    // Spirale de Fibonacci : toutes les fiches le long de la spirale d'or, catégorie après catégorie
    fibonacci(ctx) {
      const { cats, N, R, h, place } = preparer(ctx);
      const liste = tous(cats);
      const th = (r) => (Math.PI / 2) * Math.log(r / R) / Math.log(PHI);
      liste.forEach((n, i) => {
        const r = R * (0.05 + 0.95 * ((i + 1) / Math.max(1, N))), a = th(r) + 5;
        const e = (h(n.id) - 0.5) * r * 0.12;
        place(n, Math.cos(a) * (r + e), Math.sin(a) * (r + e), (h(`${n.id}z`) - 0.5) * 6);
      });
      const sp = [];
      for (let r = R * 0.03; r <= R * 1.05; r *= 1.03) { const a = th(r) + 5; sp.push([Math.cos(a) * r, Math.sin(a) * r, 0]); }
      F.lignes.push(sp);
    },
    // Tournesol d'or (phyllotaxie face à toi) : les catégories en anneaux de graines
    phyllotaxie(ctx) {
      const { cats, N, R, place } = preparer(ctx);
      tous(cats).forEach((n, i) => { const r = R * Math.sqrt((i + 0.5) / Math.max(1, N)), a = i * OR; place(n, Math.cos(a) * r, Math.sin(a) * r, 0); });
      F.lignes.push(cercle(0, 0, R * 1.04, 96));
    },
    // Mandala : un anneau par catégorie, les fiches en pétales symétriques
    mandala(ctx) {
      const { cats, R, K, place } = preparer(ctx);
      const S = 12;
      cats.forEach((c, k) => {
        const rk = R * (0.22 + 0.74 * (k + 1) / K);
        if (c.tete) { const a0 = (k / K) * TAU + Math.PI / S / 2; place(c.tete, Math.cos(a0) * rk, Math.sin(a0) * rk, 4); }
        c.membres.forEach((n, j) => {
          const p = j % S, q = Math.floor(j / S), a = (p / S) * TAU + (q % 2 ? Math.PI / S : 0) + (k % 2 ? Math.PI / S / 2 : 0);
          const r = rk + (q - 1) * R * 0.035;
          place(n, Math.cos(a) * r, Math.sin(a) * r, (k % 2 ? 1 : -1) * 3);
        });
        F.lignes.push(cercle(0, 0, rk, 96));
        for (let p = 0; p < S; p++) {  // pétales
          const a = (p / S) * TAU + (k % 2 ? Math.PI / S : 0), r0 = rk - R * 0.07, r1 = rk + R * 0.07;
          F.lignes.push([[Math.cos(a - 0.12) * r0, Math.sin(a - 0.12) * r0, 0], [Math.cos(a) * r1, Math.sin(a) * r1, 0], [Math.cos(a + 0.12) * r0, Math.sin(a + 0.12) * r0, 0]]);
        }
      });
    },
    // Fleur de vie : 19 cercles; chaque catégorie au centre d'un cercle, ses fiches sur sa circonférence
    fleur_de_vie(ctx) {
      const { cats, R, h, place } = preparer(ctx);
      const d = R * 0.3, C = [[0, 0]];
      for (let i = 0; i < 6; i++) C.push([Math.cos(i * Math.PI / 3) * d, Math.sin(i * Math.PI / 3) * d]);
      for (let i = 0; i < 6; i++) { C.push([Math.cos(i * Math.PI / 3) * d * 2, Math.sin(i * Math.PI / 3) * d * 2]); C.push([Math.cos(i * Math.PI / 3 + Math.PI / 6) * d * Math.sqrt(3), Math.sin(i * Math.PI / 3 + Math.PI / 6) * d * Math.sqrt(3)]); }
      C.forEach(([x, y]) => F.lignes.push(cercle(x, y, d, 64)));
      F.lignes.push(cercle(0, 0, d * 3, 128));
      cats.forEach((c, k) => {
        const [x, y] = C[(k + 1) % C.length], tour = Math.floor((k + 1) / C.length);
        if (c.tete) place(c.tete, x, y, 4 + tour * 6);
        const M = Math.max(1, c.membres.length);
        c.membres.forEach((n, j) => { const a = (j / M) * TAU + h(c.g) * TAU, r = d * (1 - 0.18 * Math.floor(j / 24)); place(n, x + Math.cos(a) * r, y + Math.sin(a) * r, tour * 6); });
      });
    },
    // Cube de Metatron : 13 cercles reliés par toutes leurs lignes
    metatron(ctx) {
      const { cats, R, h, place } = preparer(ctx);
      const d = R * 0.36, C = [[0, 0]];
      for (let i = 0; i < 6; i++) C.push([Math.cos(i * Math.PI / 3 + Math.PI / 6) * d, Math.sin(i * Math.PI / 3 + Math.PI / 6) * d]);
      for (let i = 0; i < 6; i++) C.push([Math.cos(i * Math.PI / 3 + Math.PI / 6) * d * 2, Math.sin(i * Math.PI / 3 + Math.PI / 6) * d * 2]);
      C.forEach(([x, y]) => F.lignes.push(cercle(x, y, d * 0.5, 48)));
      for (let i = 0; i < C.length; i++) for (let j = i + 1; j < C.length; j++) F.lignes.push([[...C[i], 0], [...C[j], 0]]);
      cats.forEach((c, k) => {
        const [x, y] = C[(k + 1) % C.length];
        if (c.tete) place(c.tete, x, y, 4);
        const M = Math.max(1, c.membres.length);
        c.membres.forEach((n, j) => { const a = (j / M) * TAU + h(c.g) * TAU, r = d * 0.5 * (1 + 0.15 * Math.floor(j / 20)); place(n, x + Math.cos(a) * r, y + Math.sin(a) * r, 0); });
      });
    },
    // Nébuleuse : un nuage de gaz par catégorie, étiré comme les piliers de la création
    nebuleuse(ctx) {
      const { cats, N, R, K, h, place } = preparer(ctx);
      cats.forEach((c, k) => {
        const y = 1 - ((k + 0.5) / K) * 2, rr = Math.sqrt(1 - y * y), a = k * OR;
        const cx = Math.cos(a) * rr * R * 0.6, cy = y * R * 0.5, cz = Math.sin(a) * rr * R * 0.6;
        const dir = [h(`${c.g}d1`) - 0.5, 1, h(`${c.g}d2`) - 0.5];
        F.centres.push([cx, cy, cz, Math.sqrt((c.membres.length + 1) / Math.max(1, N))]);
        if (c.tete) place(c.tete, cx, cy, cz);
        c.membres.forEach((n) => {
          const s = R * 0.13, l = gauss(h, n.id) * 1.8;
          place(n, cx + gauss(h, `${n.id}x`) * s + dir[0] * l * s, cy + dir[1] * l * s, cz + gauss(h, `${n.id}z`) * s + dir[2] * l * s);
        });
      });
    },
    // Cœur : les fiches remplissent un cœur, une catégorie par secteur
    coeur(ctx) {
      const { cats, R, K, h, place } = preparer(ctx);
      const pt = (t, s = 1) => [16 * Math.sin(t) ** 3 * s * R / 17, (13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t)) * s * R / 17 + R * 0.1];
      F.lignes.push(Array.from({ length: 121 }, (_, i) => [...pt((i / 120) * TAU), 0]));
      cats.forEach((c, k) => {
        const t0 = (k / K) * TAU, t1 = ((k + 1) / K) * TAU;
        if (c.tete) place(c.tete, ...pt((t0 + t1) / 2, 1.04), 4);
        c.membres.forEach((n) => { const t = t0 + h(n.id) * (t1 - t0), s = 0.25 + 0.72 * Math.sqrt(h(`${n.id}s`)); place(n, ...pt(t, s), (h(`${n.id}z`) - 0.5) * 8); });
      });
    },
    // Infini : un ruban ∞ qui porte toutes les fiches
    infini(ctx) {
      const { cats, N, R, h, place } = preparer(ctx);
      const pt = (t) => { const d = 1 + Math.sin(t) ** 2; return [R * 1.1 * Math.cos(t) / d, R * 1.1 * Math.sin(t) * Math.cos(t) / d, R * 0.12 * Math.sin(2 * t)]; };
      tous(cats).forEach((n, i) => { const t = ((i + 0.5) / Math.max(1, N)) * TAU, p = pt(t), e = R * 0.07; place(n, p[0] + (h(n.id) - 0.5) * e, p[1] + (h(`${n.id}y`) - 0.5) * e, p[2] + (h(`${n.id}z`) - 0.5) * e); });
      F.lignes.push(Array.from({ length: 161 }, (_, i) => pt((i / 160) * TAU)));
    },
    // Tore : un anneau épais; chaque catégorie en est une tranche
    tore(ctx) {
      const { cats, R, K, place } = preparer(ctx);
      const A = R * 0.65, B = R * 0.26;
      const pt = (u, v) => [(A + B * Math.cos(v)) * Math.cos(u), (A + B * Math.cos(v)) * Math.sin(u), B * Math.sin(v)];
      cats.forEach((c, k) => {
        const u0 = (k / K) * TAU, du = TAU / K;
        if (c.tete) place(c.tete, ...pt(u0 + du / 2, 0).map((x, i) => (i < 2 ? x * 0.62 : x)));
        const M = Math.max(1, c.membres.length);
        c.membres.forEach((n, j) => place(n, ...pt(u0 + ((j + 0.5) / M) * du, j * OR)));
      });
      for (let i = 0; i < 24; i++) F.lignes.push(Array.from({ length: 33 }, (_, j) => pt((i / 24) * TAU, (j / 32) * TAU)));
      for (let j = 0; j < 8; j++) F.lignes.push(Array.from({ length: 97 }, (_, i) => pt((i / 96) * TAU, (j / 8) * TAU)));
    },
    // Nautile : une loge de coquillage par catégorie, de la plus petite à la plus grande
    nautile(ctx) {
      const { cats, R, K, h, place } = preparer(ctx);
      const r = (a) => R * 0.06 * PHI ** (a / (Math.PI / 2) * 0.5);
      const amax = Math.log(1 / 0.06) / Math.log(PHI) / 0.5 * (Math.PI / 2);
      const sp = []; for (let a = 0; a <= amax; a += 0.05) sp.push([Math.cos(a) * r(a), Math.sin(a) * r(a), 0]);
      F.lignes.push(sp);
      cats.forEach((c, k) => {
        const a = amax * (0.35 + 0.65 * (k + 0.5) / K), rc = r(a) * 0.8, taille = r(a) * 0.3;
        F.lignes.push([[Math.cos(a) * r(a), Math.sin(a) * r(a), 0], [Math.cos(a) * r(a - TAU), Math.sin(a) * r(a - TAU), 0]]);
        const cx = Math.cos(a - 0.35) * rc, cy = Math.sin(a - 0.35) * rc;
        if (c.tete) place(c.tete, cx, cy, 4);
        c.membres.forEach((n) => { const b = h(n.id) * TAU, s = Math.sqrt(h(`${n.id}s`)) * taille; place(n, cx + Math.cos(b) * s, cy + Math.sin(b) * s, (h(`${n.id}z`) - 0.5) * 6); });
      });
    },
    // Atome : le noyau au centre, chaque catégorie sur son orbite inclinée
    atome(ctx) {
      const { cats, R, K, place } = preparer(ctx);
      cats.forEach((c, k) => {
        const a = R * (0.5 + 0.45 * (k + 1) / K), b = a * 0.36, rz = (k / K) * Math.PI, rx = 1.1;
        const pt = (t) => { const x = Math.cos(t) * a, y = Math.sin(t) * b; const y2 = y * Math.cos(rx), z2 = y * Math.sin(rx); return [x * Math.cos(rz) - y2 * Math.sin(rz), x * Math.sin(rz) + y2 * Math.cos(rz), z2]; };
        F.orbites.push(pt);
        F.lignes.push(Array.from({ length: 97 }, (_, i) => pt((i / 96) * TAU)));
        if (c.tete) place(c.tete, ...pt(0));
        const M = Math.max(1, c.membres.length);
        c.membres.forEach((n, j) => place(n, ...pt(((j + 1) / (M + 1)) * TAU)));
      });
    },
    // Lotus : une fleur ouverte; chaque catégorie est un pétale
    lotus(ctx) {
      const { cats, R, K, h, place } = preparer(ctx);
      const P = Math.max(6, K);
      for (let p = 0; p < P; p++) {
        const a = (p / P) * TAU, cote = Array.from({ length: 21 }, (_, i) => { const s = i / 20, w = Math.sin(s * Math.PI) * R * 0.2; return [s, w]; });
        const pt = (s, w) => [Math.cos(a) * s * R * 0.9 - Math.sin(a) * w, R * 0.55 * s * s - R * 0.25, Math.sin(a) * s * R * 0.9 * 0.5 + Math.cos(a) * w * 0.5];
        F.lignes.push([...cote.map(([s, w]) => pt(s, w)), ...cote.reverse().map(([s, w]) => pt(s, -w))]);
        const c = cats[p]; if (!c) continue;
        if (c.tete) place(c.tete, ...pt(0.3, 0));
        c.membres.forEach((n) => { const s = 0.35 + 0.6 * h(n.id), w = (h(`${n.id}w`) - 0.5) * 2 * Math.sin(s * Math.PI) * R * 0.18; place(n, ...pt(s, w)); });
      }
      cats.slice(P).forEach((c) => { if (c.tete) place(c.tete, 0, -R * 0.2, 0); c.membres.forEach((n) => place(n, (h(n.id) - 0.5) * R * 0.2, -R * 0.25 + h(`${n.id}y`) * R * 0.15, (h(`${n.id}z`) - 0.5) * R * 0.2)); });
    },
    // Soleil : un disque de feu au centre et un faisceau de rayons par catégorie
    soleil(ctx) {
      const { cats, R, K, h, place } = preparer(ctx);
      cats.forEach((c, k) => {
        const a = (k / K) * TAU;
        if (c.tete) place(c.tete, Math.cos(a) * R * 0.3, Math.sin(a) * R * 0.3, 2);
        const M = Math.max(1, c.membres.length), faisceaux = Math.max(1, Math.ceil(M / 9));
        c.membres.forEach((n, j) => {
          const f = j % faisceaux, q = Math.floor(j / faisceaux), aa = a + (f - (faisceaux - 1) / 2) * (TAU / K) / (faisceaux + 1);
          const r = R * (0.36 + 0.62 * (q + 0.5) / Math.ceil(M / faisceaux)); place(n, Math.cos(aa) * r, Math.sin(aa) * r, (h(n.id) - 0.5) * 3);
        });
      });
      F.lignes.push(cercle(0, 0, R * 0.26, 64));
    },
    // Yin-yang : les catégories en deux moitiés qui s'enlacent
    yin_yang(ctx) {
      const { cats, R, h, place } = preparer(ctx);
      const dedans = (x, y, cote) => { const d = Math.hypot(x, y); if (d > R) return false;
        const haut = Math.hypot(x, y - R / 2), bas = Math.hypot(x, y + R / 2);
        const yang = (x > 0 && bas > R / 2) || (x <= 0 && haut < R / 2); return cote ? yang : !yang && haut > R * 0.12 && bas > R * 0.12; };
      cats.forEach((c, k) => {
        const cote = k % 2 === 0;
        const tir = (id) => { for (let e = 0; e < 40; e++) { const x = (h(`${id}${e}x`) * 2 - 1) * R, y = (h(`${id}${e}y`) * 2 - 1) * R; if (dedans(x, y, cote)) return [x, y]; } return [0, cote ? R / 2 : -R / 2]; };
        if (c.tete) place(c.tete, ...tir(`${c.g}t`), 4);
        c.membres.forEach((n) => place(n, ...tir(n.id), (h(`${n.id}z`) - 0.5) * 4));
      });
      const S = [];
      for (let t = Math.PI / 2; t <= 1.5 * Math.PI + 1e-9; t += Math.PI / 32) S.push([Math.cos(t) * R / 2, R / 2 + Math.sin(t) * R / 2, 0]);
      for (let t = Math.PI / 2; t >= -Math.PI / 2 - 1e-9; t -= Math.PI / 32) S.push([Math.cos(t) * R / 2, -R / 2 + Math.sin(t) * R / 2, 0]);
      F.lignes.push(cercle(0, 0, R, 128), S, cercle(0, R / 2, R * 0.1, 32), cercle(0, -R / 2, R * 0.1, 32));
    },
    // Flocon : une branche par catégorie, les fiches en aiguilles de givre
    flocon(ctx) {
      const { cats, R, K, place } = preparer(ctx);
      cats.forEach((c, k) => {
        const a = (k / K) * TAU + Math.PI / 2, ux = Math.cos(a), uy = Math.sin(a);
        F.lignes.push([[0, 0, 0], [ux * R, uy * R, 0]]);
        if (c.tete) place(c.tete, ux * R * 0.22, uy * R * 0.22, 3);
        const M = Math.max(1, c.membres.length), pas = Math.ceil(M / 3);
        c.membres.forEach((n, j) => {
          const q = Math.floor(j / 3), s = j % 3, d = R * (0.3 + 0.65 * (q + 1) / (pas + 1));
          if (s === 0) { place(n, ux * d, uy * d, 0); return; }
          const b = a + (s === 1 ? 1 : -1) * Math.PI / 3, l = R * 0.22 * (1 - d / R) + R * 0.05;
          place(n, ux * d + Math.cos(b) * l, uy * d + Math.sin(b) * l, 0);
          F.lignes.push([[ux * d, uy * d, 0], [ux * d + Math.cos(b) * l, uy * d + Math.sin(b) * l, 0]]);
        });
      });
    },
    // Ruche : une alvéole par catégorie, les fiches en cellules hexagonales autour
    ruche(ctx) {
      const { cats, R, K, place } = preparer(ctx);
      const pas = R * 0.085, hexa = (q, r) => [pas * Math.sqrt(3) * (q + r / 2), pas * 1.5 * r];
      const anneau = (rayon) => { if (!rayon) return [[0, 0]]; const res = []; let q = -rayon, r = rayon; const D = [[1, 0], [1, -1], [0, -1], [-1, 0], [-1, 1], [0, 1]];
        for (const [dq, dr] of D) for (let i = 0; i < rayon; i++) { res.push([q, r]); q += dq; r += dr; } return res; };
      const spirale = (n) => { const res = []; for (let k = 0; res.length < n; k++) res.push(...anneau(k)); return res.slice(0, n); };
      const taille = Math.max(...cats.map((c) => c.membres.length + 1), 1), rayonC = Math.ceil(Math.sqrt(taille / 3)) + 1;
      const centres = spirale(K).map(([q, r]) => hexa(q, r).map((x) => x * (2 * rayonC + 1)));
      cats.forEach((c, k) => {
        const [cx, cy] = centres[k];
        const cases = spirale(c.membres.length + 1);
        if (c.tete) place(c.tete, cx, cy, 4);
        c.membres.forEach((n, j) => { const [x, y] = hexa(...cases[j + 1]); place(n, cx + x, cy + y, 0); });
        cases.forEach(([q, r]) => { const [x, y] = hexa(q, r); F.lignes.push(Array.from({ length: 7 }, (_, i) => [cx + x + Math.cos(i * Math.PI / 3 + Math.PI / 6) * pas, cy + y + Math.sin(i * Math.PI / 3 + Math.PI / 6) * pas, -1])); });
      });
      F.R = Math.max(F.R, ...centres.map(([x, y]) => Math.hypot(x, y) + rayonC * pas * 2));
    },
    // Vortex : un tourbillon en entonnoir qui aspire les fiches vers le centre
    vortex(ctx) {
      const { cats, N, R, K, h, place } = preparer(ctx);
      let i = 0;
      cats.forEach((c, k) => {
        [c.tete, ...c.membres].filter(Boolean).forEach((n) => {
          const t = (i + 0.5) / Math.max(1, N), r = R * (0.12 + 0.88 * t), a = t * 5 * TAU + (k / K) * 0.6 + (h(n.id) - 0.5) * 0.25;
          place(n, Math.cos(a) * r, -R * 0.7 * (1 - t) ** 1.6 + R * 0.25, Math.sin(a) * r); i++;
        });
      });
      for (let b = 0; b < 4; b++) F.lignes.push(Array.from({ length: 200 }, (_, j) => { const t = j / 199, r = R * (0.1 + 0.95 * t), a = t * 5 * TAU + b * Math.PI / 2; return [Math.cos(a) * r, -R * 0.7 * (1 - t) ** 1.6 + R * 0.25, Math.sin(a) * r]; }));
    },
    // Cerveau : deux hémisphères; chaque catégorie est un lobe
    cerveau(ctx) {
      const { cats, R, place } = preparer(ctx);
      const moities = [[], []];
      cats.forEach((c, k) => moities[k % 2].push(c));
      moities.forEach((liste, m) => {
        const pts = tous(liste), M = Math.max(1, pts.length), cx = (m ? 1 : -1) * R * 0.32;
        pts.forEach((n, i) => {
          const y = 1 - ((i + 0.5) / M) * 2, rr = Math.sqrt(1 - y * y), a = i * OR, x = Math.cos(a) * rr;
          const xx = m ? Math.abs(x) : -Math.abs(x);
          place(n, cx + xx * R * 0.3, y * R * 0.55, Math.sin(a) * rr * R * 0.72);
        });
        F.lignes.push(Array.from({ length: 97 }, (_, i) => { const t = (i / 96) * TAU; return [cx + Math.cos(t) * R * 0.31, Math.sin(t) * R * 0.57, 0]; }));
      });
      for (let i = 0; i < 6; i++) F.lignes.push(Array.from({ length: 41 }, (_, j) => { const t = j / 40; return [(i % 2 ? 1 : -1) * R * (0.06 + 0.5 * t), R * (0.45 - i * 0.16) + Math.sin(t * 9 + i) * R * 0.05, R * 0.3]; }));
    },
    // Merkaba : deux tétraèdres étoilés; les fiches courent le long des arêtes
    merkaba(ctx) {
      const { cats, N, R, place } = preparer(ctx);
      const s = R * 0.62, A = [[1, 1, 1], [-1, -1, 1], [-1, 1, -1], [1, -1, -1]].map((v) => v.map((x) => x * s));
      const B = A.map((v) => v.map((x) => -x));
      const aretes = [];
      for (const T of [A, B]) for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) aretes.push([T[i], T[j]]);
      aretes.forEach((e) => F.lignes.push(e));
      const sommets = [...A, ...B];
      cats.forEach((c, k) => { if (c.tete) place(c.tete, ...sommets[k % 8]); });
      const liste = cats.flatMap((c) => c.membres), E = aretes.length;
      liste.forEach((n, i) => { const t = ((i + 0.5) / Math.max(1, liste.length)) * E, e = aretes[Math.floor(t) % E], f = t % 1; place(n, ...e[0].map((x, d) => x + (e[1][d] - x) * f)); });
      void N;
    },
  };
  Object.keys(dispos).forEach((k) => { if (!['vortex'].includes(k)) dispos[k].plan = 'face'; });
  dispos.vortex.plan = 'sol';

  // ------------------------------------------------------------------ décors 3D animés (construits à partir des lignes)
  let texture = null;
  function lueur(T) {
    if (texture) return texture;
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'), d = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    d.addColorStop(0, 'rgba(255,255,255,1)'); d.addColorStop(0.3, 'rgba(255,255,255,.5)'); d.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = d; g.fillRect(0, 0, 64, 64);
    texture = new T.CanvasTexture(c); return texture;
  }
  function traits(T, couleur, opacite) {
    const pos = [];
    for (const l of F.lignes) for (let i = 0; i + 1 < l.length; i++) pos.push(...l[i], ...l[i + 1]);
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
    return new T.LineSegments(g, new T.LineBasicMaterial({ color: couleur, transparent: true, opacity: opacite, depthWrite: false, blending: T.AdditiveBlending }));
  }
  function poussiere(T, n, rayon, couleurs, taille, aplati = 1) {
    const g = new T.BufferGeometry(), p = new Float32Array(n * 3), c = new Float32Array(n * 3), col = new T.Color();
    for (let i = 0; i < n; i++) {
      const u = Math.random() * 2 - 1, t = Math.random() * TAU, r = rayon * Math.cbrt(Math.random()), q = Math.sqrt(1 - u * u);
      p[i * 3] = Math.cos(t) * q * r; p[i * 3 + 1] = u * r; p[i * 3 + 2] = Math.sin(t) * q * r * aplati;
      col.set(couleurs[i % couleurs.length]); c[i * 3] = col.r; c[i * 3 + 1] = col.g; c[i * 3 + 2] = col.b;
    }
    g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('color', new T.BufferAttribute(c, 3));
    return new T.Points(g, new T.PointsMaterial({ size: taille, map: lueur(T), vertexColors: true, transparent: true, opacity: 0.8, depthWrite: false, blending: T.AdditiveBlending }));
  }
  const vit = () => { const r = reglages(); return r.anime ? r.vitesse : 0; };
  const dens = () => reglages().densite;
  let clic = 0;
  window.addEventListener('s2b-clic-noeud', () => { clic = performance.now(); });

  const decors = {
    // lignes de la figure qui respirent doucement, plus une poussière d'étoiles
    fig_lignes(T, o) {
      const l = traits(T, o.couleur, o.sombre ? 0.42 : 0.6);
      l.userData.anime = (s) => { l.material.opacity = (o.sombre ? 0.32 : 0.5) + 0.14 * Math.sin(s * 1.4 * vit()); };
      const p = poussiere(T, Math.round(500 * dens()), F.R * 2.2, o.couleurs, 3);
      p.userData.anime = (s) => { p.rotation.y = s * 0.01 * vit(); };
      return [l, p];
    },
    // l'œil : iris, pupille qui se dilate au clic, paupières qui clignent
    fig_oeil(T, o) {
      const R = F.R, objets = decors.fig_lignes(T, o);
      const iris = new T.Mesh(new T.RingGeometry(R * 0.3, R * 0.96, 96, 1), new T.MeshBasicMaterial({ color: o.couleur, transparent: true, opacity: 0.1, side: T.DoubleSide, depthWrite: false }));
      const pupille = new T.Mesh(new T.CircleGeometry(R * 0.28, 64), new T.MeshBasicMaterial({ color: o.sombre ? 0x020208 : 0x111122, transparent: true, opacity: 0.92, depthWrite: false }));
      pupille.position.z = -2;
      const reflet = new T.Sprite(new T.SpriteMaterial({ map: lueur(T), color: 0xffffff, transparent: true, opacity: 0.7, depthWrite: false, blending: T.AdditiveBlending }));
      reflet.scale.set(R * 0.12, R * 0.12, 1); reflet.position.set(-R * 0.1, R * 0.1, R * 0.2);
      const P = R * 1.02, W = R * 1.75;  // ouverture de l'amande (hauteur P, demi-largeur W)
      const forme = new T.Shape(); forme.moveTo(-W * 1.3, 0); forme.lineTo(-W, 0); forme.quadraticCurveTo(0, P * 2, W, 0); forme.lineTo(W * 1.3, 0); forme.lineTo(W * 1.3, P * 2.6); forme.lineTo(-W * 1.3, P * 2.6); forme.lineTo(-W * 1.3, 0);
      const mat = new T.MeshBasicMaterial({ color: o.fond, side: T.DoubleSide, depthWrite: true });
      const haut = new T.Mesh(new T.ShapeGeometry(forme, 32), mat), bas = new T.Mesh(new T.ShapeGeometry(forme, 32), mat);
      bas.rotation.z = Math.PI;
      const cils = new T.Line(new T.BufferGeometry().setFromPoints(Array.from({ length: 41 }, (_, i) => { const t = i / 40, x = (t - 0.5) * 2 * W; return new T.Vector3(x, P * (1 - (x / W) ** 2), 0); })),
        new T.LineBasicMaterial({ color: o.couleur, transparent: true, opacity: 0.8 }));
      const cilsBas = cils.clone(); cilsBas.rotation.z = Math.PI;
      const paupieres = new T.Group(); paupieres.add(haut, bas, cils, cilsBas); paupieres.position.z = R * 0.32;
      let prochain = 3;
      paupieres.userData.anime = (s) => {
        const ici = performance.now(), depuisClic = (ici - clic) / 1000;
        let ferme = 0;
        if (s > prochain) { const d = s - prochain; ferme = d < 0.12 ? d / 0.12 : d < 0.28 ? 1 - (d - 0.12) / 0.16 : 0; if (d > 0.3) prochain = s + 4 + Math.random() * 4; }
        if (depuisClic < 1.2) ferme = Math.max(ferme, depuisClic < 0.25 ? depuisClic / 0.25 : depuisClic < 0.55 ? 1 : 1 - (depuisClic - 0.55) / 0.65);
        const ouvert = 1 - ferme * 0.97;  // les paupières glissent vers le centre
        haut.position.y = (1 - ouvert) * -P; cils.position.y = haut.position.y;
        bas.position.y = -haut.position.y; cilsBas.position.y = bas.position.y;
        const dil = depuisClic < 2.5 ? 1 + 0.35 * Math.sin(Math.min(1, depuisClic / 2.5) * Math.PI) : 1 + 0.04 * Math.sin(s * 0.8);
        pupille.scale.setScalar(dil);
        iris.rotation.z = s * 0.05 * vit(); iris.material.opacity = 0.08 + 0.04 * Math.sin(s * 1.1);
      };
      paupieres.userData.vit = true;
      return [...objets, iris, pupille, reflet, paupieres];
    },
    // l'arbre de vie : tronc et branches lumineux (bioluminescence), spores qui montent et pulsent
    fig_arbre(T, o) {
      const objets = [];
      const coul = [o.couleur, '#6af7e6', '#b98bff', '#7fd8ff'];
      const l = traits(T, '#6af7e6', 0.75); l.userData.anime = (s) => { l.material.opacity = 0.5 + 0.3 * Math.sin(s * 1.6 * vit()); };
      const l2 = traits(T, o.couleur, 0.4); l2.scale.setScalar(1.01);
      objets.push(l, l2);
      const n = Math.round(700 * dens()), spores = poussiere(T, n, F.R * 1.1, coul, 4.5);
      const pos = spores.geometry.attributes.position, base = Float32Array.from(pos.array);
      spores.userData.anime = (s) => {
        const v = vit();
        for (let i = 0; i < n; i++) { const y = base[i * 3 + 1] + ((s * 8 * v + i * 7.3) % (F.R * 2.2)) - F.R * 0.9; pos.array[i * 3 + 1] = y; pos.array[i * 3] = base[i * 3] + Math.sin(s * 0.5 + i) * 3; }
        pos.needsUpdate = true; spores.material.opacity = 0.55 + 0.25 * Math.sin(s * 2 * v);
      };
      objets.push(spores);
      F.centres.forEach(([x, y, z], i) => {
        const halo = new T.Sprite(new T.SpriteMaterial({ map: lueur(T), color: coul[i % coul.length], transparent: true, opacity: 0.35, depthWrite: false, blending: T.AdditiveBlending }));
        halo.position.set(x, y, z); halo.scale.set(F.R * 0.6, F.R * 0.6, 1);
        halo.userData.anime = (s) => { const k = 1 + 0.12 * Math.sin(s * 1.3 * vit() + i); halo.scale.set(F.R * 0.6 * k, F.R * 0.6 * k, 1); };
        objets.push(halo);
      });
      return objets;
    },
    // la nébuleuse : grands nuages de gaz colorés qui tournent et respirent
    fig_nebuleuse(T, o) {
      const objets = [poussiere(T, Math.round(1200 * dens()), F.R * 1.8, ['#ffffff', '#cfe0ff', '#ffe9c4'], 2.6)];
      const teintes = [o.couleur, '#ff6fa8', '#5fd3ff', '#ffb35c', '#8b7bff', '#5dfcb0'];
      F.centres.forEach(([x, y, z, poids], i) => {
        for (let k = 0; k < 3; k++) {
          const sp = new T.Sprite(new T.SpriteMaterial({ map: lueur(T), color: teintes[(i + k) % teintes.length], transparent: true, opacity: 0.22, depthWrite: false, blending: T.AdditiveBlending }));
          const t = F.R * (0.35 + poids * 0.6) * (1 - k * 0.2);
          sp.position.set(x + (k - 1) * 8, y + k * 10, z); sp.scale.set(t, t * 1.4, 1);
          sp.userData.anime = (s) => { sp.material.rotation = s * 0.05 * vit() * (k % 2 ? 1 : -1); sp.material.opacity = 0.16 + 0.08 * Math.sin(s * 0.7 * vit() + i + k); };
          objets.push(sp);
        }
      });
      return objets;
    },
    // l'atome : orbites et électrons qui filent
    fig_atome(T, o) {
      const objets = decors.fig_lignes(T, o);
      F.orbites.forEach((pt, i) => {
        const e = new T.Sprite(new T.SpriteMaterial({ map: lueur(T), color: o.couleurs[i % o.couleurs.length], transparent: true, opacity: 0.95, depthWrite: false, blending: T.AdditiveBlending }));
        e.scale.set(14, 14, 1);
        e.userData.anime = (s) => { const p = pt(s * (0.5 + 0.1 * i) * vit() + i); e.position.set(p[0], p[1], p[2]); };
        objets.push(e);
      });
      const coeur = new T.Sprite(new T.SpriteMaterial({ map: lueur(T), color: o.couleur, transparent: true, opacity: 0.7, depthWrite: false, blending: T.AdditiveBlending }));
      coeur.scale.set(F.R * 0.35, F.R * 0.35, 1); coeur.userData.anime = (s) => { const k = 1 + 0.15 * Math.sin(s * 3 * vit()); coeur.scale.set(F.R * 0.35 * k, F.R * 0.35 * k, 1); };
      return [...objets, coeur];
    },
    // le soleil : couronne qui tourne et palpite
    fig_soleil(T, o) {
      const objets = decors.fig_lignes(T, o);
      const disque = new T.Sprite(new T.SpriteMaterial({ map: lueur(T), color: '#ffcf6b', transparent: true, opacity: 0.9, depthWrite: false, blending: T.AdditiveBlending }));
      disque.scale.set(F.R * 0.8, F.R * 0.8, 1);
      const pos = [];
      for (let i = 0; i < 72; i++) { const a = (i / 72) * TAU, l = i % 2 ? 0.5 : 0.75; pos.push(Math.cos(a) * F.R * 0.3, Math.sin(a) * F.R * 0.3, -2, Math.cos(a) * F.R * l, Math.sin(a) * F.R * l, -2); }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
      const rayons = new T.LineSegments(g, new T.LineBasicMaterial({ color: '#ffb35c', transparent: true, opacity: 0.35, depthWrite: false, blending: T.AdditiveBlending }));
      rayons.userData.anime = (s) => { rayons.rotation.z = s * 0.06 * vit(); const k = 1 + 0.06 * Math.sin(s * 2 * vit()); rayons.scale.set(k, k, 1); disque.material.opacity = 0.75 + 0.15 * Math.sin(s * 2.4 * vit()); };
      return [...objets, disque, rayons];
    },
  };

  // ------------------------------------------------------------------ les scènes (≈ 50)
  const fig = (id, nom, groupe, icone, dispo, forme, decor, liens, autres, texte) => ({ id, nom, groupe, icone, dispo, forme, decor, liens, vue: 'face', figure: true, ...autres, texte });
  const G1 = _t('Figures sacrées'), G2 = _t('Cosmos vivant'), G3 = _t('Nature sacrée'), G4 = _t('Géométries');
  const scenes = [
    fig('oeil_cosmique', _t('Œil cosmique'), G2, '👁️', 'oeil', 'etoile', 'fig_oeil', 'aucun', { lum: 0.8 }, _t('Tes fiches dans l’iris; l’œil cligne et réagit quand tu cliques.')),
    fig('oeil_cristal', _t('Œil de cristal'), G2, '🔮', 'oeil', 'cristal', 'fig_oeil', 'aucun', { lum: 0.8 }, _t('Un iris taillé dans le cristal, qui te regarde.')),
    fig('oeil_vivant', _t('Œil vivant'), G2, '🧿', 'oeil', 'cellule', 'fig_oeil', 'synapses', { lum: 0.85, courbe: 0.3 }, _t('Un iris de cellules reliées, pupille qui se dilate au clic.')),
    fig('oeil_horus', _t('Œil doré'), G1, '🔆', 'oeil', 'defaut', 'fig_oeil', 'aucun', { lum: 0.75 }, _t('L’œil des anciens : rayons fins et pupille profonde.')),
    fig('arbre_cosmique', _t('Arbre de vie cosmique'), G3, '🌳', 'arbre_cosmique', 'cellule', 'fig_arbre', 'aucun', { lum: 0.9 }, _t('Tronc lumineux, une branche par catégorie, spores qui montent : façon forêt bioluminescente.')),
    fig('arbre_etoiles', _t('Arbre d’étoiles'), G3, '✨', 'arbre_cosmique', 'etoile', 'fig_arbre', 'aucun', { lum: 0.85 }, _t('Un arbre dont les feuilles sont des étoiles.')),
    fig('arbre_cristal', _t('Arbre de cristal'), G3, '💎', 'arbre_cosmique', 'cristal', 'fig_arbre', 'aucun', { lum: 0.85 }, _t('Des grappes de cristaux au bout des branches.')),
    fig('arbre_ames', _t('Arbre des âmes'), G3, '🌿', 'arbre_cosmique', 'defaut', 'fig_arbre', 'synapses', { lum: 0.9, courbe: 0.2 }, _t('Les fiches s’allument comme des lucioles dans l’arbre.')),
    fig('fibonacci', _t('Spirale de Fibonacci'), G1, '🐚', 'fibonacci', 'defaut', 'fig_lignes', 'aucun', { lum: 0.75 }, _t('Toutes tes fiches sur la spirale d’or, catégorie après catégorie.')),
    fig('fibonacci_cristal', _t('Spirale d’or en cristal'), G1, '🌀', 'fibonacci', 'cristal', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('La spirale d’or faite de cristaux.')),
    fig('fibonacci_etoiles', _t('Spirale d’étoiles'), G2, '💫', 'fibonacci', 'etoile', 'fig_nebuleuse', 'aucun', { lum: 0.8 }, _t('La spirale d’or dans une poussière de nébuleuse.')),
    fig('tournesol_or', _t('Tournesol d’or'), G3, '🌻', 'phyllotaxie', 'defaut', 'fig_lignes', 'aucun', { lum: 0.75 }, _t('Les graines du tournesol, face à toi : l’angle d’or.')),
    fig('graines_cristal', _t('Graines de cristal'), G3, '❄️', 'phyllotaxie', 'cristal', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('Un cœur de tournesol en cristaux.')),
    fig('mandala_cosmique', _t('Mandala cosmique'), G1, '🕉️', 'mandala', 'etoile', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('Un anneau par catégorie, des pétales symétriques qui tournent.')),
    fig('mandala_cristal', _t('Mandala de cristal'), G1, '💠', 'mandala', 'cristal', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('Rosace de cristaux, comme un vitrail.')),
    fig('mandala_vivant', _t('Mandala vivant'), G1, '🪷', 'mandala', 'cellule', 'fig_lignes', 'aucun', { lum: 0.85 }, _t('Des cellules qui respirent en cercles parfaits.')),
    fig('rosace', _t('Rosace'), G1, '🏵️', 'mandala', 'anneau', 'fig_lignes', 'aucun', { lum: 0.75 }, _t('Des anneaux disposés en rosace de cathédrale.')),
    fig('fleur_de_vie', _t('Fleur de vie'), G1, '🌸', 'fleur_de_vie', 'defaut', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('Chaque catégorie au centre d’un cercle de la fleur de vie.')),
    fig('fleur_de_vie_or', _t('Fleur de vie dorée'), G1, '🌼', 'fleur_de_vie', 'etoile', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('La fleur de vie tracée en lumière.')),
    fig('graine_de_vie', _t('Graine de vie'), G1, '🌱', 'fleur_de_vie', 'cellule', 'fig_lignes', 'aucun', { lum: 0.85 }, _t('Les cercles de la création, faits de cellules.')),
    fig('metatron', _t('Cube de Metatron'), G1, '✡️', 'metatron', 'defaut', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('Treize cercles reliés par toutes leurs lignes.')),
    fig('metatron_cristal', _t('Metatron de cristal'), G1, '🔷', 'metatron', 'cristal', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('La figure de Metatron en cristaux.')),
    fig('nebuleuse_piliers', _t('Piliers de la création'), G2, '🌫️', 'nebuleuse', 'etoile', 'fig_nebuleuse', 'aucun', { lum: 0.85, vue: 'biais' }, _t('Chaque catégorie est un nuage de gaz étiré, plein d’étoiles.')),
    fig('nebuleuse_coeur', _t('Nébuleuse du cœur'), G2, '❤️‍🔥', 'nebuleuse', 'cellule', 'fig_nebuleuse', 'aucun', { lum: 0.9, vue: 'biais' }, _t('Des nuages roses et bleus qui respirent.')),
    fig('nebuleuse_cristal', _t('Nébuleuse de cristal'), G2, '🌌', 'nebuleuse', 'cristal', 'fig_nebuleuse', 'aucun', { lum: 0.85, vue: 'biais' }, _t('Des cristaux qui flottent dans le gaz cosmique.')),
    fig('coeur', _t('Cœur'), G4, '💗', 'coeur', 'defaut', 'fig_lignes', 'aucun', { lum: 0.85 }, _t('Toutes tes fiches dans un cœur qui bat.')),
    fig('coeur_etoiles', _t('Cœur d’étoiles'), G4, '💖', 'coeur', 'etoile', 'fig_nebuleuse', 'aucun', { lum: 0.85 }, _t('Un cœur fait d’étoiles.')),
    fig('infini', _t('Infini'), G4, '♾️', 'infini', 'defaut', 'fig_lignes', 'aucun', { lum: 0.8, vue: 'biais' }, _t('Un ruban ∞ qui porte toutes tes fiches.')),
    fig('infini_cristal', _t('Infini de cristal'), G4, '➰', 'infini', 'cristal', 'fig_lignes', 'aucun', { lum: 0.8, vue: 'biais' }, _t('Le ruban infini en cristaux.')),
    fig('tore', _t('Tore'), G4, '🍩', 'tore', 'defaut', 'fig_lignes', 'aucun', { lum: 0.8, vue: 'biais' }, _t('Un anneau épais; chaque catégorie en est une tranche.')),
    fig('tore_energie', _t('Tore d’énergie'), G2, '🌀', 'tore', 'etoile', 'fig_lignes', 'aucun', { lum: 0.85, vue: 'biais' }, _t('Le champ en forme de tore, en lumière qui tourne.')),
    fig('nautile', _t('Nautile'), G3, '🐚', 'nautile', 'anneau', 'fig_lignes', 'aucun', { lum: 0.75 }, _t('Une loge de coquillage par catégorie, de la plus petite à la plus grande.')),
    fig('nautile_nacre', _t('Nautile de nacre'), G3, '🦪', 'nautile', 'cellule', 'fig_lignes', 'aucun', { lum: 0.85 }, _t('Le coquillage d’or, en cellules nacrées.')),
    fig('atome', _t('Atome'), G4, '⚛️', 'atome', 'defaut', 'fig_atome', 'aucun', { lum: 0.85 }, _t('Le noyau au centre, chaque catégorie sur son orbite; des électrons filent.')),
    fig('atome_cristal', _t('Atome de cristal'), G4, '🔬', 'atome', 'cristal', 'fig_atome', 'aucun', { lum: 0.85 }, _t('Des orbites de cristaux autour d’un cœur lumineux.')),
    fig('lotus', _t('Lotus'), G3, '🪷', 'lotus', 'cellule', 'fig_lignes', 'aucun', { lum: 0.85, vue: 'biais' }, _t('Une fleur ouverte : chaque catégorie est un pétale.')),
    fig('lotus_lumiere', _t('Lotus de lumière'), G3, '💮', 'lotus', 'etoile', 'fig_nebuleuse', 'aucun', { lum: 0.85, vue: 'biais' }, _t('Le lotus qui flotte dans un nuage de lumière.')),
    fig('soleil', _t('Soleil'), G2, '☀️', 'soleil', 'defaut', 'fig_soleil', 'aucun', { lum: 0.9 }, _t('Un disque de feu et un faisceau de rayons par catégorie.')),
    fig('soleil_noir', _t('Couronne solaire'), G2, '🌞', 'soleil', 'etoile', 'fig_soleil', 'aucun', { lum: 0.9 }, _t('La couronne du soleil pendant l’éclipse.')),
    fig('yin_yang', _t('Yin-yang'), G1, '☯️', 'yin_yang', 'defaut', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('Tes catégories en deux moitiés qui s’enlacent.')),
    fig('yin_yang_etoiles', _t('Yin-yang d’étoiles'), G1, '🌓', 'yin_yang', 'etoile', 'fig_nebuleuse', 'aucun', { lum: 0.8 }, _t('L’équilibre, écrit en étoiles.')),
    fig('flocon', _t('Flocon'), G3, '❄️', 'flocon', 'cristal', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('Une branche de givre par catégorie, les fiches en aiguilles.')),
    fig('flocon_lumiere', _t('Flocon de lumière'), G3, '🌨️', 'flocon', 'etoile', 'fig_lignes', 'aucun', { lum: 0.8 }, _t('Le flocon dessiné en lumière froide.')),
    fig('ruche', _t('Ruche'), G4, '🐝', 'ruche', 'cube', 'fig_lignes', 'aucun', { lum: 0.7 }, _t('Une alvéole par catégorie; les fiches en cellules hexagonales.')),
    fig('ruche_or', _t('Ruche d’or'), G4, '🍯', 'ruche', 'defaut', 'fig_lignes', 'aucun', { lum: 0.75 }, _t('Les rayons de miel, en lumière dorée.')),
    fig('vortex', _t('Vortex'), G2, '🌪️', 'vortex', 'etoile', 'fig_lignes', 'aucun', { lum: 0.85, vue: 'biais' }, _t('Un tourbillon qui aspire tes fiches vers le centre.')),
    fig('trou_de_ver', _t('Trou de ver'), G2, '🕳️', 'vortex', 'cristal', 'fig_nebuleuse', 'aucun', { lum: 0.85, vue: 'biais' }, _t('Un entonnoir d’espace-temps, en cristaux.')),
    fig('cerveau', _t('Cerveau'), G4, '🧠', 'cerveau', 'cellule', 'fig_lignes', 'synapses', { lum: 0.85, courbe: 0.3, vue: 'biais' }, _t('Deux hémisphères; chaque catégorie est un lobe.')),
    fig('cerveau_etoiles', _t('Cerveau d’étoiles'), G2, '🧠', 'cerveau', 'etoile', 'fig_nebuleuse', 'aucun', { lum: 0.85, vue: 'biais' }, _t('Un cerveau fait de galaxies.')),
    fig('merkaba', _t('Merkaba'), G1, '✴️', 'merkaba', 'defaut', 'fig_lignes', 'aucun', { lum: 0.8, vue: 'biais' }, _t('Deux tétraèdres étoilés; les fiches courent le long des arêtes.')),
    fig('merkaba_cristal', _t('Merkaba de cristal'), G1, '🔯', 'merkaba', 'cristal', 'fig_lignes', 'aucun', { lum: 0.8, vue: 'biais' }, _t('L’étoile à huit pointes en cristaux.')),
  ];

  // ------------------------------------------------------------------ aperçu animé (galerie) : la vraie disposition, en petit
  const COUL = ['#9b7bff', '#5dd3c8', '#ffb35c', '#ff6f91', '#7bd88f', '#6aa8ff'];
  function apercu(sc, l = 150, h = 84) {
    const c = document.createElement('canvas'); c.width = l * 2; c.height = h * 2; c.style.width = `${l}px`; c.style.height = `${h}px`;
    const g = c.getContext('2d'); g.scale(2, 2);
    const hasard = (t) => { let x = 2166136261; for (const ch of String(t)) { x ^= ch.charCodeAt(0); x = Math.imul(x, 16777619); } return (x >>> 0) / 4294967295; };
    const groupes = new Map(), noms = [];
    for (let k = 0; k < 5; k++) { const nom = `c${k}`; noms.push(nom); groupes.set(nom, { tete: { id: `t${k}`, k }, membres: Array.from({ length: 10 + k * 3 }, (_, j) => ({ id: `n${k}-${j}`, k })) }); }
    const pts = [];
    const sauve = { R: F.R, lignes: F.lignes, centres: F.centres, orbites: F.orbites, plan: F.plan };
    dispos[sc.dispo]({ dispo: sc.dispo, groupes, noms, noyau: null, h: hasard, place: (n, x, y, z) => pts.push([x, y, z, n.k, !!String(n.id).startsWith('t')]) });
    const lignes = F.lignes, R = F.R, plan = dispos[sc.dispo].plan;
    Object.assign(F, sauve);
    let anime = null, visible = false;
    const dessiner = (s) => {
      g.clearRect(0, 0, l, h);
      const e = (Math.min(l, h) * 0.44) / (R * 1.1), cx = l / 2, cy = h / 2, rot = s * 0.25;
      const proj = (x, y, z) => { if (plan === 'sol') { const xr = x * Math.cos(rot) - z * Math.sin(rot), zr = x * Math.sin(rot) + z * Math.cos(rot); return [cx + xr * e, cy - y * e * 0.8 + zr * e * 0.3]; }
        const b = Math.sin(s * 0.4) * 0.3, xr = x * Math.cos(b) + z * Math.sin(b); return [cx + xr * e, cy - y * e]; };
      g.globalAlpha = 0.35; g.strokeStyle = '#b9a6ff'; g.lineWidth = 0.6;
      for (const li of lignes) { g.beginPath(); li.forEach((p, i) => { const [x, y] = proj(...p); if (i) g.lineTo(x, y); else g.moveTo(x, y); }); g.stroke(); }
      pts.forEach(([x, y, z, k, tete], i) => { const [px, py] = proj(x, y, z); g.globalAlpha = 0.85; g.fillStyle = COUL[k % COUL.length];
        const r = (tete ? 2.6 : 1.3) * (1 + 0.25 * Math.sin(s * 2 + i)); g.beginPath(); g.arc(px, py, r, 0, TAU); g.fill(); });
      g.globalAlpha = 1;
    };
    const boucle = (t) => { if (!visible || !c.isConnected) { anime = null; return; } dessiner(t / 1000); anime = requestAnimationFrame(boucle); };
    dessiner(0);
    if ('IntersectionObserver' in window) new IntersectionObserver((es) => { visible = es.some((x) => x.isIntersecting); if (visible && !anime) anime = requestAnimationFrame(boucle); }).observe(c);
    return c;
  }

  window.S2BFigures = { dispos, decors, scenes, apercu, reglages, regler, etat: F };
})();
