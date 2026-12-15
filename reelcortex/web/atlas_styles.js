/* Styles de l'Atlas (TASK-057) : 60 représentations du ciel au choix (5 familles × 12 palettes de nébuleuses).
 * Chaque style est une recette de paramètres (pas de code) : intensité de la nébuleuse, bandes de poussière, bande
 * galactique, densité d'étoiles, liens, neurones, allure des astres et du centre. Le ciel est peint une fois par style
 * (bruit fractal 3D sur la sphère : sans couture ni pôles étirés), en petites tranches pour ne pas figer l'écran.
 * Choix gardé dans localStorage (« s2b-atlas-style »); réglable dans l'Atlas (🎨) et dans Apparence.
 */
(() => {
  'use strict';
  const _t = (...arg) => (window._t || ((s, ...a) => s.replace(/\{(\d+)\}/g, (m, i) => (a[i] != null ? a[i] : m))))(...arg);
  const PALETTES = [
    { id: 'orion', nom: 'Orion', c: ['#ff5fa2', '#3d6bff', '#ffc0dd'], fond: '#04030b' },
    { id: 'carene', nom: 'Carène', c: ['#ff8a3d', '#3aa0ff', '#ffd9a8'], fond: '#05040a' },
    { id: 'aigle', nom: 'Aigle', c: ['#4fc985', '#d9a441', '#a8ecff'], fond: '#020605' },
    { id: 'crabe', nom: 'Crabe', c: ['#4f9dff', '#ff4f5e', '#e8f0ff'], fond: '#03040c' },
    { id: 'helice', nom: 'Hélice', c: ['#2fd8f5', '#ff3d6e', '#ffe28a'], fond: '#02050a' },
    { id: 'tarentule', nom: 'Tarentule', c: ['#c94fff', '#ff9a3d', '#ffd6f5'], fond: '#06020a' },
    { id: 'voie', nom: 'Voie lactée', c: ['#f0dfc0', '#7a5a3e', '#c9d6ff'], fond: '#040405' },
    { id: 'aurore', nom: 'Aurore', c: ['#3dffb0', '#8a5bff', '#c8fff0'], fond: '#02060a' },
    { id: 'abysse', nom: 'Abysse', c: ['#2050ff', '#00b8c9', '#a4bfff'], fond: '#01020a' },
    { id: 'braise', nom: 'Braise', c: ['#ff4a1f', '#ffae3d', '#ffe0c2'], fond: '#080202' },
    // TASK-088 : les teintes du cerveau 3D (méduse, corail), pour que l'Atlas continue le même monde sous-marin
    { id: 'meduse', nom: 'Méduse', c: ['#08405f', '#4a1c54', '#1f5a72'], fond: '#01050c' },
    { id: 'corail', nom: 'Corail', c: ['#6e2e22', '#154a5c', '#6a4438'], fond: '#040206' },
  ];
  // liens : aucun | faibles (routes entre catégories, très discrètes) | routes | toutes (routes, fils vers le centre, synapses)
  // neurones : aucun | poussiere (points fins autour de chaque étoile) | nuee (points + synapses, comme l'ouverture)
  // astre : reel (cœur + couronne, rayons fins) | orbe (boule lumineuse) | cristal (petit cœur, longs rayons)
  // centre : soleil | galaxie (spirale de points) | etoile
  const FAMILLES = [
    { id: 'reel', nom: 'Réaliste', nebuleuse: 0.6, poussiere: 0.75, bande: 0.35, etoiles: 1.1, liens: 'faibles', neurones: 'poussiere', astre: 'reel', centre: 'soleil' },
    { id: 'nebuleuse', nom: 'Nébuleuse', nebuleuse: 1, poussiere: 0.9, bande: 0.1, etoiles: 0.8, liens: 'aucun', neurones: 'poussiere', astre: 'reel', centre: 'soleil' },
    { id: 'galaxie', nom: 'Galaxie', nebuleuse: 0.35, poussiere: 0.55, bande: 1, etoiles: 1.4, liens: 'aucun', neurones: 'poussiere', astre: 'reel', centre: 'galaxie' },
    { id: 'constellation', nom: 'Constellation', nebuleuse: 0.18, poussiere: 0.25, bande: 0.25, etoiles: 1.2, liens: 'routes', neurones: 'aucun', astre: 'cristal', centre: 'etoile' },
    { id: 'cerveau', nom: 'Cerveau', nebuleuse: 0.45, poussiere: 0.3, bande: 0, etoiles: 0.7, liens: 'toutes', neurones: 'nuee', astre: 'orbe', centre: 'etoile' },
  ];
  const STYLES = FAMILLES.flatMap((f, i) => PALETTES.map((p, j) => ({ ...f, id: `${f.id}-${p.id}`, famille: f.id, nomFamille: f.nom, palette: p,
    nom: `${f.nom} · ${p.nom}`, graine: 1 + i * 97 + j * 13, inclinaison: ((i * 3 + j * 7) % 10) / 10 * 1.2 - 0.6 })));
  const DEFAUT = 'reel-orion';
  const CLE = 's2b-atlas-style';
  // Sans choix fait à la main, l'Atlas suit la couleur du cerveau 3D (méduse, abysse ou corail) : même eau, même lueur.
  const SUIVI = { meduse: 'cerveau-meduse', abysse: 'cerveau-abysse', corail: 'cerveau-corail' };
  const parDefaut = () => {
    try {
      const c3d = JSON.parse(localStorage.getItem('s2b-cerveau3d') || '{}');
      const accueil = localStorage.getItem('s2b-accueil');
      if (accueil === 'cerveau' || accueil === null) return SUIVI[c3d.couleur || 'meduse'] || DEFAUT;
    } catch { /* */ }
    return DEFAUT;
  };
  const actuel = () => { let id = null; try { id = localStorage.getItem(CLE); } catch { /* */ } id = id || parDefaut(); return STYLES.find((s) => s.id === id) || STYLES[0]; };
  const choisir = (id) => { try { localStorage.setItem(CLE, id); } catch { /* */ } window.dispatchEvent(new CustomEvent('s2b-atlas-style', { detail: { id } })); };

  // ------------------------------------------------------------ bruit fractal 3D (valeur, interpolation douce)
  function bruit(graine) {
    const P = new Uint8Array(512); let s = graine >>> 0;
    const a = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const perm = [...Array(256).keys()]; for (let i = 255; i > 0; i--) { const j = Math.floor(a() * (i + 1)); [perm[i], perm[j]] = [perm[j], perm[i]]; }
    for (let i = 0; i < 512; i++) P[i] = perm[i & 255];
    const V = new Float32Array(256); for (let i = 0; i < 256; i++) V[i] = a();
    const L = (t) => t * t * (3 - 2 * t);
    const n3 = (x, y, z) => {
      const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), u = L(x - X), v = L(y - Y), w = L(z - Z);
      const xi = X & 255, yi = Y & 255, zi = Z & 255;
      const h = (i, j, k) => V[P[P[P[(xi + i) & 255] + ((yi + j) & 255)] + ((zi + k) & 255)]];
      const x00 = h(0, 0, 0) + (h(1, 0, 0) - h(0, 0, 0)) * u, x10 = h(0, 1, 0) + (h(1, 1, 0) - h(0, 1, 0)) * u;
      const x01 = h(0, 0, 1) + (h(1, 0, 1) - h(0, 0, 1)) * u, x11 = h(0, 1, 1) + (h(1, 1, 1) - h(0, 1, 1)) * u;
      const y0 = x00 + (x10 - x00) * v, y1 = x01 + (x11 - x01) * v;
      return y0 + (y1 - y0) * w;
    };
    return (x, y, z, oct) => { let s0 = 0, amp = 0.5, f = 1, n = 0; for (let o = 0; o < oct; o++) { s0 += n3(x * f, y * f, z * f) * amp; n += amp; amp *= 0.5; f *= 2.03; } return s0 / n; };
  }
  const hex = (c) => [parseInt(c.slice(1, 3), 16) / 255, parseInt(c.slice(3, 5), 16) / 255, parseInt(c.slice(5, 7), 16) / 255];
  const lisse = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

  // Le ciel d'un style : une toile équirectangulaire 1024 × 512, peinte par tranches de lignes (l'écran ne fige pas).
  const caches = new Map();
  function peindreCiel(st, fini) {
    if (caches.has(st.id)) { fini(caches.get(st.id)); return () => {}; }
    const W = 1024, H = 512, c = document.createElement('canvas'); c.width = W; c.height = H;
    const g = c.getContext('2d'), img = g.createImageData(W, H), d = img.data;
    const fbm = bruit(st.graine * 7919), fbm2 = bruit(st.graine * 104729 + 3);
    const [f0, f1, f2] = [hex(st.palette.fond), hex(st.palette.c[0]), hex(st.palette.c[1])], f3 = hex(st.palette.c[2]);
    const ti = st.inclinaison, nx = Math.sin(ti), ny = Math.cos(ti);  // normale du plan galactique
    let y = 0, arret = false;
    const tranche = () => {
      if (arret) return;
      const fin = Math.min(H, y + 24);
      for (; y < fin; y++) {
        const lat = ((y + 0.5) / H - 0.5) * Math.PI, cl = Math.cos(lat), sl = Math.sin(lat);
        for (let x = 0; x < W; x++) {
          const lon = ((x + 0.5) / W) * Math.PI * 2, X = cl * Math.cos(lon), Y = sl, Z = cl * Math.sin(lon);
          const n1 = fbm(X * 2.1 + 9, Y * 2.1, Z * 2.1, 5), n2 = fbm2(X * 3.3, Y * 3.3 + 4, Z * 3.3, 4);
          const bande = Math.exp(-((X * nx + Y * ny) ** 2) / (2 * 0.16 * 0.16)) * st.bande;
          const neb = lisse(0.42, 0.82, n1) * st.nebuleuse + bande * 0.55 * lisse(0.3, 0.7, n1);
          const crete = 1 - Math.abs(fbm2(X * 5.2 + 2, Y * 5.2, Z * 5.2, 4) * 2 - 1);  // filaments sombres
          const ombre = 1 - st.poussiere * lisse(0.72, 0.92, crete) * Math.min(1, neb * 1.8 + bande * 0.8);
          const vif = neb * neb;
          let r = f0[0] + (f1[0] * n2 + f2[0] * (1 - n2)) * neb * 0.85 + f3[0] * vif * 0.55 + 0.9 * bande * 0.22;
          let gg = f0[1] + (f1[1] * n2 + f2[1] * (1 - n2)) * neb * 0.85 + f3[1] * vif * 0.55 + 0.85 * bande * 0.2;
          let b = f0[2] + (f1[2] * n2 + f2[2] * (1 - n2)) * neb * 0.85 + f3[2] * vif * 0.55 + 0.8 * bande * 0.2;
          r *= ombre; gg *= ombre; b *= ombre;
          const i = (y * W + x) * 4;
          d[i] = Math.min(255, r * 255); d[i + 1] = Math.min(255, gg * 255); d[i + 2] = Math.min(255, b * 255); d[i + 3] = 255;
        }
      }
      if (y < H) { setTimeout(tranche, 0); return; }
      g.putImageData(img, 0, 0);
      caches.set(st.id, c); fini(c);
    };
    tranche();
    return () => { arret = true; };
  }

  // Les étoiles du fond : beaucoup de petites, quelques brillantes; couleurs de température; plus denses dans la bande.
  function etoilesDuFond(st) {
    let s = st.graine * 2654435761 >>> 0;
    const a = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const TEMP = ['#9bb0ff', '#aabfff', '#cad7ff', '#f8f7ff', '#fff4ea', '#ffd2a1', '#ffcc6f'];
    const ti = st.inclinaison, nx = Math.sin(ti), ny = Math.cos(ti);
    const couche = (n, r0) => {
      const p = new Float32Array(n * 3), c = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) {
        let u = a() * 2 - 1, t = a() * Math.PI * 2;
        let X = Math.sqrt(1 - u * u) * Math.cos(t), Y = u, Z = Math.sqrt(1 - u * u) * Math.sin(t);
        if (a() < st.bande * 0.6) {  // dans la bande : on rapproche du plan
          const dd = X * nx + Y * ny, k = 0.12 * (a() * 2 - 1);
          X -= nx * (dd - k); Y -= ny * (dd - k); const m = Math.hypot(X, Y, Z); X /= m; Y /= m; Z /= m;
        }
        const r = r0 * (1 + a() * 0.6);
        p.set([X * r, Y * r, Z * r], i * 3);
        const col = hex(TEMP[Math.floor(Math.pow(a(), 1.4) * TEMP.length)]), lum = 0.55 + a() * 0.45;
        c.set([col[0] * lum, col[1] * lum, col[2] * lum], i * 3);
      }
      return { p, c };
    };
    return { petites: couche(Math.round(4200 * st.etoiles), 1100), brillantes: couche(Math.round(260 * st.etoiles), 1000) };
  }

  // Le ciel calculé par la carte graphique (une fois, dans une boîte à 6 faces) : nébuleuse fractale déformée (filaments),
  // poussière sombre, bande galactique, fines étoiles. Net à toute taille d'écran, prêt en quelques millisecondes.
  const hexV = (c) => hex(c).map((v) => v.toFixed(4)).join(', ');
  function shaderCiel(st) {
    const p = st.palette;
    return {
      vertexShader: 'varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `
        varying vec3 vDir;
        const vec3 FOND = vec3(${hexV(p.fond)}), C0 = vec3(${hexV(p.c[0])}), C1 = vec3(${hexV(p.c[1])}), C2 = vec3(${hexV(p.c[2])});
        const float NEB = ${(+st.nebuleuse).toFixed(3)}, POU = ${(+st.poussiere).toFixed(3)}, BANDE = ${(+st.bande).toFixed(3)}, INC = ${(+st.inclinaison).toFixed(3)}, G = ${(st.graine * 0.731).toFixed(3)};
        float h13(vec3 p3) { p3 = fract(p3 * 0.1031 + G * 0.013); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }
        float bruit(vec3 x) {
          vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(mix(h13(i), h13(i + vec3(1, 0, 0)), f.x), mix(h13(i + vec3(0, 1, 0)), h13(i + vec3(1, 1, 0)), f.x), f.y),
                     mix(mix(h13(i + vec3(0, 0, 1)), h13(i + vec3(1, 0, 1)), f.x), mix(h13(i + vec3(0, 1, 1)), h13(i + vec3(1, 1, 1)), f.x), f.y), f.z);
        }
        float fbm(vec3 p, int oct) { float s = 0.0, a = 0.5, n = 0.0; for (int o = 0; o < 8; o++) { if (o >= oct) break; s += bruit(p) * a; n += a; a *= 0.5; p = p * 2.03 + 1.7; } return s / n; }
        void main() {
          vec3 d = normalize(vDir);
          vec3 q = d * 2.2 + vec3(9.0 + G, G * 0.5, 0.0);
          vec3 w = vec3(fbm(q * 1.4, 4), fbm(q * 1.4 + 5.2, 4), fbm(q * 1.4 + 9.1, 4));  // déformation : des filaments
          float n1 = fbm(q + w * 1.8, 7);
          float n2 = fbm(d * 3.4 + w + vec3(0.0, 4.0, 0.0), 5);
          vec2 nrm = vec2(sin(INC), cos(INC));
          float b = exp(-pow(d.x * nrm.x + d.y * nrm.y, 2.0) / (2.0 * 0.15 * 0.15)) * BANDE;
          float nb = pow(smoothstep(0.46, 0.86, n1), 1.6) * NEB + b * 0.5 * smoothstep(0.36, 0.76, n1);
          float cr = 1.0 - abs(fbm(d * 6.0 + w * 0.9 + 2.0, 6) * 2.0 - 1.0);
          float ombre = 1.0 - POU * smoothstep(0.70, 0.93, cr) * min(1.0, nb * 1.8 + b * 0.8);
          float vif = nb * nb * nb;
          float fil = pow(1.0 - abs(n2 * 2.0 - 1.0), 6.0);  // crêtes lumineuses fines dans le gaz
          vec3 teinte = mix(C1, C0, smoothstep(0.3, 0.7, n2)) * 1.25;
          vec3 col = FOND + teinte * nb * 0.55 + C2 * (vif * 0.7 + fil * nb * 0.45) + vec3(0.95, 0.88, 0.8) * b * 0.12 * (0.5 + n1);
          col *= ombre;
          vec3 cel = floor(d * 1100.0);
          float e = h13(cel);
          col += vec3(0.85, 0.9, 1.0) * step(0.9982, e) * (0.35 + 0.65 * h13(cel + 7.3)) * (1.0 + b * 2.0);  // poussière d'étoiles fines
          gl_FragColor = vec4(col, 1.0);
        }`,
    };
  }

  // noms traduits (des textes écrits en toutes lettres, pour le relevé des traductions)
  function nomDe(id) {
    const N = {
      orion: _t('Orion'),
      carene: _t('Carène'),
      aigle: _t('Aigle'),
      crabe: _t('Crabe'),
      helice: _t('Hélice'),
      tarentule: _t('Tarentule'),
      voie: _t('Voie lactée'),
      aurore: _t('Aurore'),
      abysse: _t('Abysse'),
      braise: _t('Braise'),
      reel: _t('Réaliste'),
      nebuleuse: _t('Nébuleuse'),
      galaxie: _t('Galaxie'),
      constellation: _t('Constellation'),
      cerveau: _t('Cerveau'),
    };
    return N[id] || id;
  }

  window.S2BAtlasStyles = { STYLES, FAMILLES, PALETTES, DEFAUT, actuel, choisir, peindreCiel, etoilesDuFond, shaderCiel,
    nomDe, nom: (st) => `${nomDe(st.famille)} · ${nomDe(st.palette.id)}` };
})();
