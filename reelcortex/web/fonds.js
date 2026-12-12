/* Fonds d'écran du cerveau (TASK-040) : le décor DERRIÈRE le graphe, dessiné en code (rien de téléchargé).
 * Fonds : uni (la couleur du thème), dégradé, étoiles, nébuleuse, paysages cosmiques, ou une image de l'usager.
 * « Auto » : chaque ambiance a son fond par défaut. Réglages par navigateur (localStorage) : fond, intensité,
 * animation, image. Les couleurs viennent du thème (--fond, --accent, noyau, régions). Chargé AVANT app.js.
 * Léger : couches pré-dessinées une fois, puis seulement tournées et fondues (≈ 30 images/s au plus); arrêt quand
 * l'onglet est caché, quand un monde couvre l'écran, et en effets légers (image fixe).
 */
(() => {
  'use strict';
  const LISTE = [
    ['auto', '✨', _t('Auto (selon l’ambiance)')],
    ['uni', '⬛', _t('Couleur unie')],
    ['degrade', '🌗', _t('Dégradé')],
    ['etoiles', '⭐', _t('Ciel étoilé')],
    ['nebuleuse', '🌌', _t('Nébuleuse')],
    ['aurore_polaire', '🌌', _t('Aurore polaire')],
    ['horizon_lunaire', '🌘', _t('Horizon lunaire')],
    ['pluie_etoiles', '☄️', _t('Pluie d’étoiles')],
    ['image', '🖼️', _t('Mon image')],
  ];
  const ids = new Set(LISTE.map(([id]) => id));
  const normaliser = (id) => ids.has(id) ? id : (id === 'mandala' ? 'etoiles' : 'auto');
  // fond par défaut de chaque ambiance (« auto »); sinon selon le groupe; thème clair : dégradé doux
  const PAR_AMBIANCE = {
    cosmos: 'etoiles', nebuleuse: 'etoiles', lavande: 'etoiles', vapor: 'nebuleuse', aurore: 'nebuleuse',
    systeme: 'nebuleuse', cartoon: 'nebuleuse', poche_galaxie: 'nebuleuse', glacier: 'nebuleuse', abysses: 'nebuleuse',
    console: 'etoiles', ambre: 'etoiles', arcade: 'etoiles', poche: 'etoiles', cyber: 'etoiles', synthwave: 'etoiles',
    lune: 'etoiles', origine: 'etoiles', toundra: 'etoiles', braise: 'degrade',
    terminal: 'uni', papier: 'uni', encre: 'uni', kaki: 'uni', pixel_ville: 'uni', ambre_ville: 'uni',
  };
  const PAR_GROUPE = { 'Espace et jeux': 'nebuleuse', Nature: 'degrade', 'Ville et architecture': 'degrade',
    'Pro et entreprise': 'degrade', Calme: 'etoiles', 'Art et papier': 'degrade', 'Rétro et pixel': 'uni' };

  const lireLS = (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch { return d; } };
  const ecrireLS = (k, v) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch { /* */ } };
  const fondSauve = lireLS('s2b-fond', 'auto'), fondInitial = normaliser(fondSauve);
  if (fondSauve !== fondInitial) ecrireLS('s2b-fond', fondInitial);
  const reglages = {
    fond: fondInitial,
    intensite: Math.min(1, Math.max(0.15, parseFloat(lireLS('s2b-fond-intensite', '0.85')) || 0.85)),
    anime: lireLS('s2b-fond-anime', '1') !== '0',
  };

  // ------------------------------------------------------------------ outils
  function graine(n) { let a = n >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function rgb(c) {
    const s = String(c || '').trim();
    let m = s.match(/^#([0-9a-f]{6})$/i);
    if (m) { const v = parseInt(m[1], 16); return [(v >> 16) & 255, (v >> 8) & 255, v & 255]; }
    m = s.match(/^#([0-9a-f]{3})$/i);
    if (m) return m[1].split('').map((x) => parseInt(x + x, 16));
    m = s.match(/rgba?\(([^)]+)\)/);
    if (m) return m[1].split(',').slice(0, 3).map((x) => parseFloat(x) || 0);
    return [155, 123, 255];
  }
  const rgba = (c, a) => { const [r, g, b] = rgb(c); return `rgba(${r | 0},${g | 0},${b | 0},${a})`; };
  const melange = (c1, c2, t) => { const a = rgb(c1), b = rgb(c2); return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(',')})`; };
  function couleurs() {
    const css = getComputedStyle(document.documentElement);
    const S = window.S2B;
    const app = S && S.apparence ? S.apparence() : {};
    const d = S && S.donnees ? S.donnees() : null;
    const regions = (d && d.regions ? d.regions.slice(0, 6).map((r) => S.couleurRegion(r.nom)) : []).filter(Boolean);
    const accent = (app.couleur_accent || css.getPropertyValue('--accent') || '#9b7bff').trim();
    return {
      fond: (css.getPropertyValue('--fond') || '#04060c').trim(),
      accent, noyau: (app.couleur_noyau || '#c9b8ff').trim(),
      regions: regions.length ? regions : [accent, '#5ec8ff', '#ff7ab6', '#7dffb0'],
      clair: document.documentElement.dataset.theme === 'clair',
    };
  }
  function toile(l, h) { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(l)); c.height = Math.max(1, Math.round(h || l)); return c; }
  function lueur(ctx, couleur, flou) { ctx.shadowColor = couleur; ctx.shadowBlur = flou; }

  // ------------------------------------------------------------------ pièces de décor (dessinées une fois)
  function nuages(ctx, S, col, alea, n, force) {  // nébuleuse : des centaines de voiles colorés additionnés
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const centres = Array.from({ length: 5 }, () => [S * (0.15 + alea() * 0.7), S * (0.15 + alea() * 0.7)]);
    for (let i = 0; i < n; i++) {
      const [cx, cy] = centres[i % centres.length];
      const ang = alea() * Math.PI * 2, d = Math.pow(alea(), 0.7) * S * 0.38;
      const x = cx + Math.cos(ang) * d, y = cy + Math.sin(ang) * d * 0.7;
      const r = S * (0.03 + alea() * 0.11);
      const c = i % 3 === 0 ? col.accent : col.regions[i % col.regions.length];
      const g = ctx.createRadialGradient(x, y, 0, x, y, r);
      g.addColorStop(0, rgba(c, (0.05 + alea() * 0.07) * force)); g.addColorStop(1, rgba(c, 0));
      ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2);
    }
    ctx.restore();
  }
  function etoilesFixes(ctx, L, H, alea, n, col) {
    ctx.save();
    for (let i = 0; i < n; i++) {
      const x = alea() * L, y = alea() * H, t = alea();
      const r = t > 0.985 ? 1.6 + alea() * 1.4 : 0.35 + alea() * 0.9;
      ctx.fillStyle = t > 0.9 ? rgba(col.noyau, 0.9) : `rgba(255,255,255,${0.35 + alea() * 0.6})`;
      ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      if (r > 1.8) { lueur(ctx, '#fff', 8); ctx.fillRect(x - r * 4, y - 0.4, r * 8, 0.8); ctx.fillRect(x - 0.4, y - r * 4, 0.8, r * 8); ctx.shadowBlur = 0; }
    }
    ctx.restore();
  }
  // ------------------------------------------------------------------ fonds cosmiques (couches précalculées)
  function paysage(type, L, H, col, alea) {
    const t = toile(L, H), c = t.getContext('2d');
    const palette = (a, b) => ({ a: melange(a, col.accent, 0.23), b: melange(b, col.noyau, 0.22) });
    const teintes = {
      aurore_polaire: palette('#46e7bd', '#6282ff'),
      horizon_lunaire: palette('#939de9', '#e1c1ac'),
      pluie_etoiles: palette('#729cf8', '#e7d9ff'),
    }[type];
    const ciel = c.createLinearGradient(0, 0, L * 0.25, H);
    ciel.addColorStop(0, col.clair ? col.fond : melange(col.fond, '#020319', 0.45));
    ciel.addColorStop(1, melange(col.fond, teintes.a, col.clair ? 0.07 : 0.14));
    c.fillStyle = ciel; c.fillRect(0, 0, L, H);
    etoilesFixes(c, L, H, alea, Math.round(L * H / (type === 'pluie_etoiles' ? 2800 : 4300)), col);

    if (type === 'aurore_polaire') {
      const voiles = toile(L, H), v = voiles.getContext('2d');
      v.globalCompositeOperation = col.clair ? 'source-over' : 'screen';
      // Trois rubans, placés en hauteur pour laisser respirer le centre du graphe.
      for (let j = 0; j < 3; j++) {
        const y0 = H * (0.18 + j * 0.12), ep = H * (0.19 - j * 0.038);
        for (let i = 0; i < 128; i++) {
          const x = (i + 0.5) / 128, px = x * L;
          const y = y0 + H * (Math.sin(x * 8 + j * 0.72) * 0.075 + Math.sin(x * 17 + j * 1.2) * 0.03 - x * 0.12);
          const coul = melange(teintes.a, teintes.b, (1 + Math.sin(x * 7.2 + j)) / 2);
          const a = (0.36 + alea() * 0.12) * Math.sin(Math.PI * x) * (1 - j * 0.18);
          const hauteur = ep * (0.84 + alea() * 0.26), g = v.createLinearGradient(0, y - hauteur, 0, y + hauteur * 0.3);
          g.addColorStop(0, rgba(coul, 0)); g.addColorStop(0.63, rgba(coul, a * 0.45));
          g.addColorStop(0.79, rgba(coul, a)); g.addColorStop(1, rgba(coul, 0));
          v.fillStyle = g; v.fillRect(px - L / 128, y - hauteur, L / 64, hauteur * 1.3);
        }
      }
      return { statique: t, voiles };
    }
    if (type === 'horizon_lunaire') {
      const y = H * 0.93;
      const r = Math.max(L * 0.78, H * 0.7), g = c.createRadialGradient(L * 0.67, y, 0, L * 0.67, y, r);
      g.addColorStop(0, rgba(teintes.b, 0.26)); g.addColorStop(0.37, rgba(teintes.a, 0.13)); g.addColorStop(1, rgba(teintes.a, 0));
      c.fillStyle = g; c.fillRect(0, 0, L, H);
      // Relief lunaire en contre-jour, pas une texture importée.
      for (let j = 0; j < 3; j++) {
        const haut = H * (0.78 + j * 0.065);
        const relief = (x) => haut + H * (Math.cos(x * 4.8 + j) * 0.026 + Math.sin(x * 27 + j * 2) * 0.009);
        c.beginPath(); c.moveTo(0, relief(0));
        for (let i = 1; i <= 140; i++) {
          const x = i / 140; c.lineTo(x * L, relief(x) + (alea() - 0.5) * H * 0.012);
        }
        const sol = c.createLinearGradient(0, haut - H * 0.06, 0, H);
        sol.addColorStop(0, melange(col.fond, teintes.a, 0.17 - j * 0.037));
        sol.addColorStop(1, col.fond);
        c.strokeStyle = rgba(teintes.b, 0.23 - j * 0.05); c.lineWidth = Math.max(1, H * 0.0018); c.stroke();
        c.lineTo(L, H); c.lineTo(0, H); c.closePath(); c.fillStyle = sol; c.fill();
        for (let i = 0; i < 50; i++) {
          const x = alea(), py = relief(x) + H * (0.018 + alea() * 0.06);
          c.fillStyle = rgba(teintes.a, alea() * 0.11); c.fillRect(x * L, py, 1 + alea() * 2, 1);
        }
      }
      return { statique: t };
    }
    for (let i = 0; i < 28; i++) {
      const x = alea() * L, y = H * (0.09 + alea() * 0.86);
      const longueur = Math.min(L, H) * (0.028 + alea() * 0.16);
      const dx = longueur * 0.86, dy = -longueur * 0.51;
      const traine = c.createLinearGradient(x + dx, y + dy, x, y);
      traine.addColorStop(0, rgba(teintes.a, 0)); traine.addColorStop(0.76, rgba(teintes.a, 0.26));
      traine.addColorStop(1, rgba(teintes.b, 0.52 + alea() * 0.22));
      c.beginPath(); c.moveTo(x + dx, y + dy); c.lineTo(x, y);
      c.strokeStyle = traine; c.lineWidth = Math.max(0.75, H * (0.0005 + alea() * 0.0013)); c.stroke();
      if (i % 4 === 0) {
        c.fillStyle = rgba(teintes.b, 0.69);
        c.beginPath(); c.arc(x, y, Math.max(1.2, H * 0.002), 0, Math.PI * 2); c.fill();
      }
    }
    return { statique: t };
  }

  function preparer(type, L, H, col) {
    const alea = graine(20261208);
    const S = Math.ceil(Math.hypot(L, H));  // carré qui couvre l'écran même en tournant
    if (type === 'degrade') {
      const t = toile(L, H), c = t.getContext('2d');
      const g = c.createRadialGradient(L * 0.5, H * 0.45, 0, L * 0.5, H * 0.45, Math.hypot(L, H) * 0.6);
      g.addColorStop(0, col.clair ? melange(col.fond, col.accent, 0.12) : melange(col.fond, col.accent, 0.28));
      g.addColorStop(0.55, melange(col.fond, col.regions[1] || col.accent, col.clair ? 0.05 : 0.1));
      g.addColorStop(1, col.fond);
      c.fillStyle = g; c.fillRect(0, 0, L, H);
      return { statique: t };
    }
    if (type === 'etoiles') {
      const t = toile(L, H), c = t.getContext('2d');
      c.fillStyle = col.fond; c.fillRect(0, 0, L, H);
      nuages(c, Math.max(L, H), col, alea, 30, 0.45);
      const scint = Array.from({ length: Math.round((L * H) / 9000) }, () => ({ x: alea() * L, y: alea() * H, r: 0.5 + alea() * 1.4, p: alea() * 6.3, v: 0.6 + alea() * 1.8 }));
      etoilesFixes(c, L, H, alea, Math.round((L * H) / 2500), col);
      return { statique: t, scint };
    }
    if (type === 'nebuleuse') {
      const t = toile(L, H), c = t.getContext('2d');
      c.fillStyle = col.fond; c.fillRect(0, 0, L, H);
      etoilesFixes(c, L, H, alea, Math.round((L * H) / 2200), col);
      const voile = toile(S), v = voile.getContext('2d');
      nuages(v, S, col, alea, 320, 1.4);
      return { statique: t, tourne: voile };
    }
    if (['aurore_polaire', 'horizon_lunaire', 'pluie_etoiles'].includes(type)) return paysage(type, L, H, col, alea);
    return null;
  }

  // ------------------------------------------------------------------ rendu
  let toileFond = null, ctx = null, couches = null, typeActif = 'uni', image = null, boucle = 0, depart = performance.now(), dernier = 0;
  function typeVoulu() {
    let t = reglages.fond;
    if (t === 'auto') {
      const S = window.S2B;
      const id = S && S.ambiance ? S.ambiance() : null;
      const amb = id && S.ambiances ? S.ambiances().find((a) => a.id === id) : null;
      t = (id && PAR_AMBIANCE[id]) || (amb && PAR_GROUPE[amb.groupe]) || 'etoiles';
      if (document.documentElement.dataset.theme === 'clair' && t !== 'uni') t = 'degrade';
    }
    if (t === 'image' && !lireLS('s2b-fond-image', '')) t = 'uni';
    return t;
  }
  const actif = () => typeVoulu() !== 'uni';
  const peutAnimer = () => ['etoiles', 'nebuleuse', 'aurore_polaire'].includes(typeActif);
  const legers = () => { const S = window.S2B; return !reglages.anime || (S && S.effets && S.effets() === 'leger') || matchMedia('(prefers-reduced-motion: reduce)').matches; };

  function dessiner(t) {
    if (!ctx) return;
    const L = toileFond.width, H = toileFond.height;
    ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
    if (typeActif === 'image' && image) {
      ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--fond') || '#000'; ctx.fillRect(0, 0, L, H);
      const k = Math.max(L / image.width, H / image.height), l = image.width * k, h = image.height * k;
      ctx.globalAlpha = reglages.intensite; ctx.drawImage(image, (L - l) / 2, (H - h) / 2, l, h); ctx.globalAlpha = 1;
      return;
    }
    if (!couches) return;
    ctx.drawImage(couches.statique, 0, 0, L, H);
    const sec = t / 1000;
    const tourner = (img, angle, alpha, echelle = 1) => {
      if (!img) return;
      ctx.save(); ctx.globalAlpha = alpha; ctx.translate(L / 2, H / 2); ctx.rotate(angle); ctx.scale(echelle, echelle);
      const S = Math.max(img.width, Math.hypot(L, H)); ctx.drawImage(img, -S / 2, -S / 2, S, S); ctx.restore();
    };
    if (typeActif === 'nebuleuse') tourner(couches.tourne, sec * 0.004, reglages.intensite, 1 + 0.03 * Math.sin(sec * 0.15));
    if (typeActif === 'aurore_polaire' && couches.voiles) {
      ctx.globalAlpha = reglages.intensite * (0.88 + 0.12 * Math.sin(sec * 0.24));
      ctx.drawImage(couches.voiles, 0, 0, L, H); ctx.globalAlpha = 1;
    }
    if (['horizon_lunaire', 'pluie_etoiles'].includes(typeActif) && reglages.intensite < 1) {
      ctx.globalAlpha = 1 - reglages.intensite; ctx.fillStyle = couleurs().fond;
      ctx.fillRect(0, 0, L, H); ctx.globalAlpha = 1;
    }
    if (typeActif === 'etoiles' && couches.scint) {
      ctx.save(); ctx.globalCompositeOperation = 'lighter';
      for (const e of couches.scint) {
        const a = (0.35 + 0.65 * (0.5 + 0.5 * Math.sin(e.p + sec * e.v))) * reglages.intensite;
        ctx.fillStyle = `rgba(255,255,255,${a})`; ctx.beginPath(); ctx.arc(e.x, e.y, e.r, 0, Math.PI * 2); ctx.fill();
      }
      ctx.restore();
    }
    if (typeActif === 'degrade' && reglages.intensite < 1) {  // intensité : on revient vers la couleur unie
      ctx.globalAlpha = 1 - reglages.intensite; ctx.fillStyle = couleurs().fond; ctx.fillRect(0, 0, L, H); ctx.globalAlpha = 1;
    }
  }
  function tick(t) {
    boucle = 0;
    if (!toileFond || toileFond.hidden) return;
    const cache = document.hidden || document.body.classList.contains('monde-ouvert');
    if (!cache && t - dernier > 33) { dernier = t; dessiner(t - depart); }
    if (peutAnimer() && !legers()) boucle = requestAnimationFrame(tick);
  }
  function relancer() {
    cancelAnimationFrame(boucle); boucle = 0;
    dessiner(performance.now() - depart);
    if (peutAnimer() && !legers()) boucle = requestAnimationFrame(tick);
  }

  let prepare = '';
  function majFond() {
    if (!toileFond) {
      toileFond = document.createElement('canvas'); toileFond.id = 'fond-decor'; toileFond.setAttribute('aria-hidden', 'true');
      document.body.prepend(toileFond); ctx = toileFond.getContext('2d');
    }
    typeActif = typeVoulu();
    toileFond.hidden = typeActif === 'uni';
    document.documentElement.classList.toggle('fond-decor', !toileFond.hidden);
    if (toileFond.hidden) { cancelAnimationFrame(boucle); boucle = 0; prepare = ''; return; }
    const dpr = Math.min(window.devicePixelRatio || 1, matchMedia('(max-width: 760px)').matches ? 1.25 : 1.5);
    const L = Math.round(innerWidth * dpr), H = Math.round(innerHeight * dpr);
    const col = couleurs();
    const cle = [typeActif, L, H, col.fond, col.accent, col.noyau, col.regions.join(), col.clair].join('|');
    if (cle !== prepare || toileFond.width !== L) {
      toileFond.width = L; toileFond.height = H;
      if (typeActif === 'image') {
        couches = null;
        const src = lireLS('s2b-fond-image', '');
        if (!image || image.dataset.src !== src.slice(0, 64)) {
          image = new Image(); image.dataset.src = src.slice(0, 64);
          image.onload = () => relancer(); image.src = src;
        }
      } else { couches = preparer(typeActif, L, H, col); }
      prepare = cle;
    }
    relancer();
    if (window.S2B && window.S2B.fondDecor) window.S2B.fondDecor();
  }

  function choisir(fond) { fond = normaliser(fond); reglages.fond = fond; ecrireLS('s2b-fond', fond); majFond(); if (window.S2B && window.S2B.fondDecor) window.S2B.fondDecor(); }
  function regler(cle, valeur) {
    if (cle === 'intensite') { reglages.intensite = valeur; ecrireLS('s2b-fond-intensite', String(valeur)); }
    if (cle === 'anime') { reglages.anime = !!valeur; ecrireLS('s2b-fond-anime', valeur ? '1' : '0'); }
    relancer();
  }
  function mettreImage(fichier) {
    return new Promise((ok, ko) => {
      if (!fichier || !/^image\//.test(fichier.type)) { ko(new Error(_t('Choisis une image (PNG, JPEG, WebP…).'))); return; }
      const lecteur = new FileReader();
      lecteur.onload = () => {
        const img = new Image();
        img.onload = () => {  // réduite à 2560 px au plus, en JPEG : tient dans le stockage du navigateur
          const k = Math.min(1, 2560 / Math.max(img.width, img.height)), t = toile(img.width * k, img.height * k);
          t.getContext('2d').drawImage(img, 0, 0, t.width, t.height);
          const donnees = t.toDataURL('image/jpeg', 0.86);
          try { localStorage.setItem('s2b-fond-image', donnees); } catch { ko(new Error(_t('Image trop lourde pour le navigateur.'))); return; }
          image = null; choisir('image'); ok();
        };
        img.onerror = () => ko(new Error(_t('Image illisible.')));
        img.src = lecteur.result;
      };
      lecteur.readAsDataURL(fichier);
    });
  }
  function apercu(fond, l, h) {  // petite vignette pour le choix dans Apparence
    fond = normaliser(fond);
    const t = toile(l, h), c = t.getContext('2d'), col = couleurs();
    if (fond === 'uni' || fond === 'auto' || fond === 'image') {
      c.fillStyle = col.fond; c.fillRect(0, 0, l, h);
      c.font = `${Math.round(h * 0.45)}px system-ui`; c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillText((LISTE.find((x) => x[0] === fond) || [, ''])[1], l / 2, h / 2);
      return t;
    }
    const k = preparer(fond, l * 3, h * 3, col);
    const ancien = [toileFond, ctx, couches, typeActif];
    const g = toile(l * 3, h * 3); toileFond = g; ctx = g.getContext('2d'); couches = k; typeActif = fond;
    dessiner(4000);
    [toileFond, ctx, couches, typeActif] = ancien;
    c.drawImage(g, 0, 0, l, h);
    return t;
  }

  let minuterie = 0;
  addEventListener('resize', () => { clearTimeout(minuterie); minuterie = setTimeout(majFond, 250); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) relancer(); });
  window.S2BFonds = { liste: () => LISTE, reglages: () => ({ ...reglages, image: !!lireLS('s2b-fond-image', '') }), actif, choisir, regler, mettreImage, apercu, maj: majFond, type: typeVoulu };
})();
