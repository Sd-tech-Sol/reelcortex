/* Fonds d'écran du cerveau (TASK-040) : le décor DERRIÈRE le graphe, dessiné en code (rien de téléchargé).
 * Fonds : uni (la couleur du thème), dégradé, étoiles, nébuleuse, mandala cosmique, ou une image de l'usager.
 * « Auto » : chaque ambiance a son fond par défaut. Réglages par navigateur (localStorage) : fond, intensité,
 * animation, image. Les couleurs viennent du thème (--fond, --accent, noyau, régions). Chargé AVANT app.js.
 * Léger : couches pré-dessinées une fois, puis seulement tournées et fondues (≈ 30 images/s au plus); arrêt quand
 * l'onglet est caché, quand un monde couvre l'écran, et en effets légers (image fixe).
 */
(() => {
  'use strict';
  const demo = !!window.S2B_DEMO;
  const LISTE = [
    ['auto', '✨', _t('Auto (selon l’ambiance)')],
    ['uni', '⬛', _t('Couleur unie')],
    ['degrade', '🌗', _t('Dégradé')],
    ['etoiles', '⭐', _t('Ciel étoilé')],
    ['nebuleuse', '🌌', _t('Nébuleuse')],
    ['mandala', '🪷', _t('Mandala cosmique')],
    ['image', '🖼️', _t('Mon image')],
  ].filter(([id]) => !demo || id !== 'mandala');
  // fond par défaut de chaque ambiance (« auto »); sinon selon le groupe; thème clair : dégradé doux
  const PAR_AMBIANCE = {
    cosmos: 'mandala', nebuleuse: 'mandala', lavande: 'mandala', vapor: 'nebuleuse', aurore: 'nebuleuse',
    systeme: 'nebuleuse', cartoon: 'nebuleuse', poche_galaxie: 'nebuleuse', glacier: 'nebuleuse', abysses: 'nebuleuse',
    console: 'etoiles', ambre: 'etoiles', arcade: 'etoiles', poche: 'etoiles', cyber: 'etoiles', synthwave: 'etoiles',
    lune: 'etoiles', origine: 'etoiles', toundra: 'etoiles', braise: 'degrade',
    terminal: 'uni', papier: 'uni', encre: 'uni', kaki: 'uni', pixel_ville: 'uni', ambre_ville: 'uni',
  };
  const PAR_GROUPE = { 'Espace et jeux': 'nebuleuse', Nature: 'degrade', 'Ville et architecture': 'degrade',
    'Pro et entreprise': 'degrade', Calme: 'etoiles', 'Art et papier': 'degrade', 'Rétro et pixel': 'uni' };

  const lireLS = (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch { return d; } };
  const ecrireLS = (k, v) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch { /* */ } };
  const reglages = {
    fond: lireLS('s2b-fond', 'auto'),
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
      or: '#ffd38a', clair: document.documentElement.dataset.theme === 'clair',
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
  function eclat(ctx, x, y, r, couleur) {  // étoile à 4 branches
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, 'rgba(255,255,255,0.95)'); g.addColorStop(0.25, rgba(couleur, 0.55)); g.addColorStop(1, rgba(couleur, 0));
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,0.8)';
    ctx.beginPath(); ctx.ellipse(x, y, r * 2.4, r * 0.07, 0, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.ellipse(x, y, r * 0.07, r * 2.4, 0, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }
  function galaxieSpirale(ctx, x, y, r, couleur, alea, inclinaison) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(alea() * Math.PI * 2); ctx.scale(1, inclinaison);
    ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, r);
    g.addColorStop(0, 'rgba(255,240,220,0.9)'); g.addColorStop(0.2, rgba(couleur, 0.35)); g.addColorStop(1, rgba(couleur, 0));
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fill();
    for (let bras = 0; bras < 2; bras++) {
      for (let i = 0; i < 160; i++) {
        const t = i / 160, a = bras * Math.PI + t * Math.PI * 2.6, d = r * (0.1 + t * 0.9);
        const px = Math.cos(a) * d + (alea() - 0.5) * r * 0.12, py = Math.sin(a) * d + (alea() - 0.5) * r * 0.12;
        ctx.fillStyle = rgba(i % 5 ? couleur : '#ffffff', 0.25 + (1 - t) * 0.5);
        ctx.fillRect(px, py, 1.3, 1.3);
      }
    }
    ctx.restore();
  }
  function petale(ctx, r0, r1, largeur) {  // lentille entre deux rayons, pointe vers l'extérieur
    const m = (r0 + r1) / 2;
    ctx.beginPath(); ctx.moveTo(0, -r0);
    ctx.quadraticCurveTo(largeur, -m, 0, -r1);
    ctx.quadraticCurveTo(-largeur, -m, 0, -r0);
    ctx.closePath();
  }

  // ------------------------------------------------------------------ les fonds
  function coucheMandala(S, col, alea) {
    const R = S * 0.42;
    const statique = toile(S), tourne = toile(S), contre = toile(S);
    // 1) ciel : nébuleuse + étoiles + constellations
    let c = statique.getContext('2d');
    nuages(c, S, col, alea, 260, 1.35);
    const v = c.createRadialGradient(S / 2, S / 2, S * 0.2, S / 2, S / 2, S * 0.72);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, rgba(col.fond, 0.85));
    c.fillStyle = v; c.fillRect(0, 0, S, S);
    etoilesFixes(c, S, S, alea, Math.round(S * 0.9), col);
    c.save(); c.strokeStyle = rgba(col.or, 0.35); c.lineWidth = 1; c.fillStyle = rgba(col.or, 0.9);
    for (let k = 0; k < 14; k++) {
      const a = alea() * Math.PI * 2, d = R * (0.98 + alea() * 0.12);
      let x = S / 2 + Math.cos(a) * d, y = S / 2 + Math.sin(a) * d;
      c.beginPath(); c.moveTo(x, y);
      for (let j = 0; j < 3 + Math.floor(alea() * 3); j++) {
        x += (alea() - 0.5) * S * 0.06; y += (alea() - 0.5) * S * 0.06; c.lineTo(x, y);
        c.fillRect(x - 1.5, y - 1.5, 3, 3);
      }
      c.stroke();
    }
    c.restore();
    // 2) la fleur : anneaux de pétales, fleur de vie, cercles d'or (tourne lentement)
    c = tourne.getContext('2d'); c.translate(S / 2, S / 2);
    // couleurs vives : l'accent du thème, poussé vers le magenta et le bleu cosmiques
    const mag = melange(col.accent, '#d43dff', 0.55), bleu = melange(col.regions[1] || col.accent, '#3c9bff', 0.6);
    const anneaux = [[8, 0.06, 0.36, 0.13, melange(col.noyau, '#ffffff', 0.2)], [12, 0.22, 0.6, 0.15, mag], [16, 0.46, 0.86, 0.12, bleu], [8, 0.62, 1.0, 0.2, mag]];
    anneaux.forEach(([n, a0, a1, larg, coul], k) => {
      for (let i = 0; i < n; i++) {
        c.save(); c.rotate((i / n) * Math.PI * 2 + (k % 2 ? Math.PI / n : 0));
        petale(c, R * a0, R * a1, R * larg);
        const g = c.createLinearGradient(0, -R * a0, 0, -R * a1);
        g.addColorStop(0, rgba(coul, 0.02)); g.addColorStop(0.55, rgba(coul, 0.16)); g.addColorStop(1, rgba(coul, 0.03));
        c.globalCompositeOperation = 'source-over'; c.fillStyle = g; c.fill();
        c.globalCompositeOperation = 'lighter';
        lueur(c, coul, 14); c.strokeStyle = rgba(coul, 0.75); c.lineWidth = 1.6; c.stroke();
        lueur(c, col.or, 6); c.strokeStyle = rgba(col.or, k === 3 ? 0.7 : 0.35); c.lineWidth = 0.8; c.stroke();
        c.shadowBlur = 0; c.restore();
      }
    });
    c.globalCompositeOperation = 'lighter';
    c.strokeStyle = rgba(col.or, 0.45); c.lineWidth = 1; lueur(c, col.or, 6);
    for (let i = 0; i < 6; i++) {  // fleur de vie
      const a = (i / 6) * Math.PI * 2;
      c.beginPath(); c.arc(Math.cos(a) * R * 0.12, Math.sin(a) * R * 0.12, R * 0.12, 0, Math.PI * 2); c.stroke();
      c.beginPath(); c.arc(Math.cos(a) * R * 0.24, Math.sin(a) * R * 0.24, R * 0.12, 0, Math.PI * 2); c.stroke();
    }
    [0.36, 0.62, 0.95, 1.0].forEach((f) => { c.beginPath(); c.arc(0, 0, R * f, 0, Math.PI * 2); c.stroke(); });
    c.shadowBlur = 0;
    for (let i = 0; i < 12; i++) {  // éclats sur le grand cercle
      const a = (i / 12) * Math.PI * 2;
      eclat(c, Math.cos(a) * R, Math.sin(a) * R, R * (i % 3 ? 0.025 : 0.045), col.or);
    }
    for (let i = 0; i < 24; i++) {  // rayons fins
      const a = (i / 24) * Math.PI * 2;
      c.strokeStyle = rgba(col.or, 0.18); c.beginPath(); c.moveTo(Math.cos(a) * R * 0.36, Math.sin(a) * R * 0.36); c.lineTo(Math.cos(a) * R, Math.sin(a) * R); c.stroke();
    }
    // 3) contre-rotation : galaxies et croissants de lune en couronne
    c = contre.getContext('2d'); c.translate(S / 2, S / 2);
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2 + Math.PI / 8;
      galaxieSpirale(c, Math.cos(a) * R * 0.8, Math.sin(a) * R * 0.8, R * 0.11, col.regions[i % col.regions.length], alea, 0.55 + alea() * 0.4);
    }
    for (let i = 0; i < 36; i++) {
      const a = (i / 36) * Math.PI * 2, x = Math.cos(a) * R * 0.68, y = Math.sin(a) * R * 0.68, r = R * 0.016;
      c.save(); lueur(c, col.or, 6); c.fillStyle = rgba(col.or, 0.85); c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill();
      c.globalCompositeOperation = 'destination-out'; c.shadowBlur = 0;
      const p = 0.35 + 0.6 * Math.abs(Math.sin(i * 0.7));  // phases de lune
      c.beginPath(); c.arc(x + r * p * Math.cos(a), y + r * p * Math.sin(a), r, 0, Math.PI * 2); c.fill(); c.restore();
    }
    return { statique, tourne, contre, R };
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
    if (type === 'mandala') {
      const t = toile(L, H), c = t.getContext('2d');
      c.fillStyle = col.fond; c.fillRect(0, 0, L, H);
      const m = coucheMandala(Math.min(S, 2600), col, alea);
      return { statique: t, ciel: m.statique, tourne: m.tourne, contre: m.contre, R: m.R };
    }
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
    if (demo && t === 'mandala') t = 'etoiles';  // y compris le fond choisi par Auto
    if (t === 'image' && !lireLS('s2b-fond-image', '')) t = 'uni';
    return t;
  }
  const actif = () => typeVoulu() !== 'uni';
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
    if (typeActif === 'mandala') {
      const dim = Math.min(L, H) * 1.0 / (couches.R * 2.3);  // le mandala tient dans l'écran
      const S = Math.max(L, H);  // le ciel couvre l'écran sans être déformé
      ctx.save(); ctx.globalAlpha = reglages.intensite * 0.9; ctx.drawImage(couches.ciel, (L - S) / 2, (H - S) / 2, S, S); ctx.restore();
      const poser = (img, angle) => {
        ctx.save(); ctx.globalAlpha = reglages.intensite; ctx.globalCompositeOperation = 'lighter';
        ctx.translate(L / 2, H / 2); ctx.rotate(angle); ctx.scale(dim, dim);
        ctx.drawImage(img, -img.width / 2, -img.height / 2); ctx.restore();
      };
      poser(couches.tourne, sec * 0.012);
      poser(couches.contre, -sec * 0.02);
      const p = 0.75 + 0.25 * Math.sin(sec * 0.9), r = couches.R * dim * 0.22;  // cœur qui respire
      const g = ctx.createRadialGradient(L / 2, H / 2, 0, L / 2, H / 2, r * (1 + p * 0.4));
      const col = couleurs();
      g.addColorStop(0, `rgba(255,250,235,${0.85 * reglages.intensite})`); g.addColorStop(0.3, rgba(col.or, 0.45 * reglages.intensite * p)); g.addColorStop(1, rgba(col.accent, 0));
      ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = g; ctx.fillRect(0, 0, L, H); ctx.globalCompositeOperation = 'source-over';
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
    if (!legers()) boucle = requestAnimationFrame(tick);
  }
  function relancer() {
    cancelAnimationFrame(boucle); boucle = 0;
    dessiner(performance.now() - depart);
    if (!legers()) boucle = requestAnimationFrame(tick);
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

  function choisir(fond) { if (demo && fond === 'mandala') fond = 'etoiles'; reglages.fond = fond; ecrireLS('s2b-fond', fond); majFond(); if (window.S2B && window.S2B.fondDecor) window.S2B.fondDecor(); }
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
