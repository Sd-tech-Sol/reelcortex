/* Page d'ouverture (TASK-038) : au lancement, le logo planète-cerveau apparaît, les neurones naissent aux couleurs des
 * régions et se relient, le nom et le stade du cerveau s'écrivent; puis, vu de loin, le cerveau se resserre en son
 * étoile centrale et la page ATTEND : zoomer sur l'étoile (roulette, deux doigts, Entrée) ou « Entrer dans l'Atlas »
 * plonge dans l'Atlas; « Voir le graphe » (ou Échap) ouvre la vue des neurones (demandes de OWNER). ~4 s d'animation, passable d'un clic, une fois par onglet, désactivable (Apparence › Fond), courte et sans
 * mouvement si le système demande moins d'animations. Couleur : l'accent de l'ambiance choisie.
 * Chargé tôt (avant les grosses bibliothèques) pour couvrir l'écran dès la première image. */
(() => {
  'use strict';
  const CLE = 's2b-ouverture';
  // Quand le tableau de bord est l'accueil (TASK-085), la présentation ne joue au lancement que si on l'a cochée.
  const accueilTableau = () => { try { const p = new URLSearchParams(location.search).get('vue'); return (p || localStorage.getItem('s2b-ecran-accueil') || 'cerveau') !== 'graphe'; } catch { return true; } };  // tableau ou cerveau 3D (qui a sa propre ouverture)
  const active = () => { try { const v = localStorage.getItem(CLE); return v ? v !== 'non' : !accueilTableau(); } catch { return true; } };
  const regler = (oui) => { try { localStorage.setItem(CLE, oui ? 'oui' : 'non'); } catch { /* */ } };
  // loin() : revenir à la page de présentation (vue de loin, étoile centrale), sans rejouer l'animation ni recharger
  // Elle se rejoue à chaque ouverture de la page, F5 compris (demande de OWNER). Seuls les rechargements faits par
  // l'appli elle-même (2D/3D, langue, cerveau, apparence, mise à jour) la sautent : sauterProchaine() juste avant.
  const SAUTER = 's2b-ouverture-sauter';
  // ces rechargements-là reviennent aussi à la vue où on était (passer le graphe de 2D à 3D ne ramène pas au cerveau)
  const REPRISE = 's2b-vue-reprise';
  const vueCourante = () => { const c = document.body.classList; return c.contains('cerveau3d-ouvert') ? 'cerveau' : c.contains('tableau-ouvert') ? 'tableau' : 'graphe'; };
  const sauterProchaine = () => { try { sessionStorage.setItem(SAUTER, '1'); sessionStorage.setItem(REPRISE, vueCourante()); } catch { /* */ } };
  let reprise = null;
  try { reprise = sessionStorage.getItem(REPRISE); sessionStorage.removeItem(REPRISE); } catch { /* */ }
  window.S2BOuverture = { active, regler, jouer: (force) => jouer(force), loin: () => jouer(true, true), ouverte: () => !!document.getElementById('ouverture'), sauterProchaine, reprise };
  let dejaJoue = false;
  try { dejaJoue = sessionStorage.getItem(SAUTER) === '1'; sessionStorage.removeItem(SAUTER); sessionStorage.removeItem(CLE); } catch { /* */ }
  const params = new URLSearchParams(location.search);
  const forcee = params.get('ouverture') === '1';
  const directAtlas = params.get('braincraft') === '1';  // invité « arriver directement dans l'Atlas » (revue 043)
  if (forcee) {  // pour la revoir ou la filmer — une fois : un rechargement (2D/3D, langue) ne la rejoue pas
    dejaJoue = false;
    try { params.delete('ouverture'); history.replaceState(null, '', location.pathname + (params.toString() ? `?${params}` : '') + location.hash); } catch { /* */ }
  }
  if (!active() && !forcee) return;
  if (dejaJoue) return;
  jouer(false);

  function jouer(force, loin) {
    if (document.getElementById('ouverture')) return;
    if (window.S2B && window.S2B.pauserRendu) window.S2B.pauserRendu(true, 'ouverture');  // rien ne se dessine dessous
    const _t = window._t || ((s, ...a) => s.replace(/\{(\d+)\}/g, (m, i) => (a[i] != null ? a[i] : m)));
    const calme = matchMedia('(prefers-reduced-motion: reduce)').matches && !force;
    const DUREE = calme ? 1600 : 4300;
    const voile = document.createElement('div'); voile.id = 'ouverture'; voile.className = loin ? 'ouverture ouverture-loin' : 'ouverture';
    voile.setAttribute('role', 'presentation');
    const toile = document.createElement('canvas');
    const logo = document.createElement('img'); logo.className = 'ouverture-logo'; logo.src = '/web/logo.svg'; logo.alt = '';
    const titre = document.createElement('div'); titre.className = 'ouverture-titre';
    const nom = document.createElement('div'); nom.className = 'ouverture-nom';
    const stade = document.createElement('div'); stade.className = 'ouverture-stade';
    const passer = document.createElement('button'); passer.type = 'button'; passer.className = 'ouverture-passer'; passer.textContent = _t('Passer ›');
    const texte = document.createElement('div'); texte.className = 'ouverture-texte'; texte.append(titre, nom, stade);
    // TASK-050 : l'animation finie, on voit de loin l'étoile centrale du cerveau; zoomer (ou « Entrer dans l'Atlas »)
    // plonge dans l'Atlas; « Voir le graphe » ouvre la vue habituelle des neurones.
    const choix = document.createElement('div'); choix.className = 'ouverture-choix';
    const entrer = document.createElement('button'); entrer.type = 'button'; entrer.className = 'ouverture-entrer'; entrer.textContent = _t('Atlas');
    const graphe = document.createElement('button'); graphe.type = 'button'; graphe.className = 'ouverture-graphe'; graphe.textContent = _t('Graphe');
    const astuce = document.createElement('div'); astuce.className = 'ouverture-astuce'; astuce.textContent = _t('Clique ou zoome sur l’étoile pour plonger');
    choix.append(astuce, entrer, document.createTextNode('·'), graphe);
    voile.append(toile, logo, texte, passer, choix);
    (document.body || document.documentElement).appendChild(voile);
    const lettres = 'ReelCortex'.split('').map((c, i) => { const s = document.createElement('span'); s.textContent = c; s.style.animationDelay = `${(calme || loin ? 0 : 1300) + i * 70}ms`; return s; });
    titre.append(...lettres);

    const css = getComputedStyle(document.documentElement);
    const accent = (css.getPropertyValue('--accent') || '#9b7bff').trim() || '#9b7bff';
    let couleurs = [accent, '#5dd3c8', '#ffb35c', '#ff6f91', '#7bd88f', '#6aa8ff'];
    let total = 90;

    // le cerveau se présente dès que le graphe est là (nom, stade, couleurs des régions)
    const recevoir = (ev) => {
      const d = ev.detail || {};
      if (d.regions && d.regions.length) couleurs = d.regions.map((r) => r.couleur).filter(Boolean).slice(0, 12);
      if (d.neurones) total = d.neurones;
      if (d.stade) stade.textContent = _t('{0} neurones · {1}', d.neurones || d.stade.fiches || 0, d.stade.nom || '');
      if (d.cerveau) nom.textContent = d.cerveau;
      neurones.forEach((n, i) => { n.c = couleurs[i % couleurs.length]; });
    };
    window.addEventListener('s2b-graphe', recevoir, { once: true });
    if (loin && window.S2B && window.S2B.donnees) {  // le graphe est déjà là : on se présente tout de suite
      const d0 = window.S2B.donnees();
      if (d0) setTimeout(() => recevoir({ detail: { stade: d0.stade, neurones: (d0.neurones || []).length, regions: (d0.regions || []).map((r) => ({ nom: r.libelle || r.nom, couleur: r.couleur })) } }), 0);
    }
    fetch('/api/info', { cache: 'no-store' }).then((r) => r.json()).then((i) => {
      if (!nom.textContent) nom.textContent = i.distant ? _t('Le cerveau de {0}', i.appareil || '') : (i.cerveau || '');
    }).catch(() => { /* */ });

    const ctx = toile.getContext('2d');
    let L = 0, H = 0, dpr = 1;
    const taille = () => {
      dpr = Math.min(1.5, window.devicePixelRatio || 1); L = innerWidth; H = innerHeight;
      toile.width = L * dpr; toile.height = H * dpr; toile.style.width = `${L}px`; toile.style.height = `${H}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    taille(); addEventListener('resize', taille);
    // neurones : naissent du centre sur une spirale dorée, puis se posent en deux hémisphères
    let graine = 7; const hasard = () => ((graine = (graine * 16807) % 2147483647) / 2147483647);
    const N = calme ? 0 : Math.min(150, Math.max(50, total));
    const neurones = Array.from({ length: N }, (_, i) => {
      const a = i * 2.39996, r = Math.sqrt((i + 0.5) / N);
      const cote = i % 2 ? 1 : -1;  // deux hémisphères
      return { a, r, cote, ne: 0.35 + (i / N) * 1.4 + hasard() * 0.25, c: couleurs[i % couleurs.length],
        dx: (hasard() - 0.5) * 0.3, dy: (hasard() - 0.5) * 0.3, t: hasard() * 6 };
    });
    const etoiles = Array.from({ length: calme ? 60 : 220 }, () => ({ x: hasard(), y: hasard(), z: hasard(), p: hasard() * 6 }));
    const position = (n, s, e) => {
      const R = Math.min(L, H) * 0.30;
      const hx = n.cote * R * 0.52, ex = Math.cos(n.a) * n.r * R * 0.62, ey = Math.sin(n.a) * n.r * R * 0.78;
      const x = L / 2 + (hx + ex) * e + n.dx * R * (1 - e) * 2, y = H / 2 + ey * e + n.dy * R * (1 - e) * 2 - H * 0.04;
      return [x + Math.cos(s * 1.3 + n.t) * 2, y + Math.sin(s * 1.1 + n.t) * 2];
    };
    const lisse = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
    const debut = performance.now() - (loin ? DUREE + 2500 : 0);  // de loin : tout est déjà né
    let fini = false, pret = false, sFin = 0, sPret = 0, sPlonge = 0, plonge = false;
    const finir = () => {
      if (fini) return; fini = true; sFin = (performance.now() - debut) / 1000;
      voile.classList.add('ouverture-fin');
      if (window.S2B && window.S2B.pauserRendu) window.S2B.pauserRendu(false, 'ouverture');  // le graphe reprend sous le voile qui s'efface
      removeEventListener('resize', taille);
      window.removeEventListener('s2b-graphe', recevoir);
      setTimeout(() => voile.remove(), 900);
    };
    // plonger : l'étoile grandit jusqu'à remplir l'écran, l'Atlas s'ouvre dessous, le voile s'efface
    const plonger = () => {
      if (plonge || fini) return; if (!pret) attendre();
      plonge = true; sPlonge = (performance.now() - debut) / 1000; voile.classList.add('ouverture-plonge');
      const atlas = new Promise((ok) => setTimeout(() => ok(window.S2BAtlas ? window.S2BAtlas.ouvrir() : null), 550));
      Promise.all([atlas, new Promise((ok) => setTimeout(ok, 1100))]).then(finir, finir);  // jamais le graphe entre les deux
    };
    passer.addEventListener('click', (e) => { e.stopPropagation(); attendre(); });
    entrer.addEventListener('click', (e) => { e.stopPropagation(); plonger(); });
    graphe.addEventListener('click', (e) => { e.stopPropagation(); finir(); });
    // l'animation finie, la page reste là jusqu'au choix : Atlas ou graphe
    const attendre = () => { if (pret || fini) return; pret = true; sPret = (performance.now() - debut) / 1000 - (loin ? 1.6 : 0); voile.classList.add('ouverture-prete'); if (directAtlas) setTimeout(plonger, 700);  /* invité : on plonge tout seul */ entrer.focus({ preventScroll: true }); };
    voile.addEventListener('click', () => { if (pret) plonger(); else attendre(); });  // pendant l'animation : la passe; ensuite : on plonge
    voile.addEventListener('wheel', (e) => { e.preventDefault(); if (Date.now() < calmeRoue) return; if (e.deltaY < 0) plonger(); else if (!pret) attendre(); }, { passive: false });
    const calmeRoue = loin ? Date.now() + 700 : 0;  // on arrive en reculant : la même roulette ne replonge pas tout de suite
    let pince = null;  // téléphone : écarter deux doigts = zoomer
    voile.addEventListener('touchmove', (e) => {
      if (e.touches.length !== 2) return;
      const d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
      if (pince && d > pince * 1.25) plonger(); if (!pince) pince = d;
    }, { passive: true });
    voile.addEventListener('touchend', () => { pince = null; });
    addEventListener('keydown', function touche(e) {
      if (fini) { removeEventListener('keydown', touche); return; }
      if (e.key === 'Escape') { removeEventListener('keydown', touche); finir(); }  // le graphe
      else if (pret && (e.key === 'Enter' || e.key === '+' || e.key === ' ')) { if (e.target === graphe) return; e.preventDefault(); removeEventListener('keydown', touche); plonger(); }
      else attendre();
    });

    const image = (maintenant) => {
      if (fini && !voile.isConnected) return;
      const s = (maintenant - debut) / 1000;
      ctx.clearRect(0, 0, L, H);
      // étoiles
      const fe = lisse(s / 0.8);
      etoiles.forEach((p) => {
        ctx.globalAlpha = fe * (0.25 + 0.5 * p.z) * (0.7 + 0.3 * Math.sin(s * 2 + p.p));
        ctx.fillStyle = '#cfd6ff';
        const zz = 1 + (fini ? lisse((s - sFin) / 0.9) * 0.6 * p.z : 0);  // on « entre » dans les étoiles au clic
        ctx.fillRect(L / 2 + (p.x * L - L / 2) * zz, H / 2 + (p.y * H - H / 2) * zz, 1 + p.z, 1 + p.z);
      });
      // halo central
      const halo = ctx.createRadialGradient(L / 2, H / 2, 0, L / 2, H / 2, Math.min(L, H) * 0.45);
      halo.addColorStop(0, /^#[0-9a-f]{6}$/i.test(accent) ? accent + '44' : 'rgba(155,123,255,.27)'); halo.addColorStop(1, 'transparent');
      ctx.globalAlpha = lisse(s / 1.2); ctx.fillStyle = halo; ctx.fillRect(0, 0, L, H);
      // neurones et synapses
      const kp = pret ? lisse((s - sPret) / 1.6) : 0;  // de loin : le cerveau se resserre en son étoile centrale
      const pts = neurones.map((n) => {
        const v = lisse((s - n.ne) / 0.6);
        if (v <= 0) return null;
        const [x, y] = position(n, s, lisse((s - n.ne) / 1.1)), cyE = H / 2 - H * 0.04;
        return [x + (L / 2 - x) * kp * 0.9, y + (cyE - y) * kp * 0.9, v * (1 - kp * 0.55), n.c];
      });
      ctx.lineWidth = 0.7;
      for (let i = 0; i < pts.length; i++) {
        const p = pts[i]; if (!p) continue;
        for (const j of [i + 2, i + 5, i + 13]) {
          const q = pts[j]; if (!q) continue;
          const d = Math.hypot(p[0] - q[0], p[1] - q[1]);
          if (d > Math.min(L, H) * 0.16) continue;
          ctx.globalAlpha = Math.min(p[2], q[2]) * 0.35; ctx.strokeStyle = p[3];
          ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); ctx.stroke();
        }
      }
      pts.forEach((p, i) => {
        if (!p) return;
        const pulse = 1 + 0.35 * Math.sin(s * 4 + i);
        ctx.globalAlpha = p[2] * 0.25; ctx.fillStyle = p[3];
        ctx.beginPath(); ctx.arc(p[0], p[1], 7 * pulse, 0, Math.PI * 2); ctx.fill();
        ctx.globalAlpha = p[2]; ctx.beginPath(); ctx.arc(p[0], p[1], 2.2 * pulse, 0, Math.PI * 2); ctx.fill();
      });
      if (kp > 0) {  // l'étoile du cerveau, qui respire; en plongée, elle grandit jusqu'à tout couvrir
        const kz = plonge ? lisse((s - sPlonge) / 0.9) : 0, cyE = H / 2 - H * 0.04;
        // en plongée : l'étoile grandit et pâlit (pas d'écran blanc), l'Atlas apparaît derrière sa lueur
        const r = Math.min(L, H) * (0.035 + 0.006 * Math.sin(s * 2.4)) * kp + kz * Math.hypot(L, H) * 0.32;
        const g = ctx.createRadialGradient(L / 2, cyE, 0, L / 2, cyE, r * 3.2);
        g.addColorStop(0, kz > 0.3 ? (/^#[0-9a-f]{6}$/i.test(accent) ? accent : '#9b7bff') : '#ffffff'); g.addColorStop(0.22, /^#[0-9a-f]{6}$/i.test(accent) ? accent : '#9b7bff'); g.addColorStop(1, 'transparent');
        ctx.globalAlpha = Math.min(1, kp * 1.2) * (1 - kz * 0.65); ctx.fillStyle = g; ctx.fillRect(0, 0, L, H);
      }
      ctx.globalAlpha = 1;
      if (s * 1000 >= DUREE) attendre();
      if (!fini || voile.isConnected) requestAnimationFrame(image);
    };
    requestAnimationFrame(image);
  }
})();
