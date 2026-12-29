/* Mode veille (écran de veille) et cerveau qui suit la musique.
   Veille : tout disparaît sauf le cerveau, il tourne et ses catégories dansent; Échap ou double-clic pour revenir.
   Musique : le navigateur n'entend pas l'ordinateur tout seul; on partage l'écran avec « l'audio du système » (ou le
   micro). Le son est analysé sur place (jamais enregistré ni envoyé) : basses = battement, chaque catégorie suit sa
   bande de notes. Rien ici ne modifie les fiches. */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const S = () => window.S2B;
  const toast = (t) => {  // en veille, les bulles de l'appli sont cachées : on affiche le message dans la veille
    if (document.body.classList.contains('veille')) {
      let m = document.querySelector('.veille-message');
      if (!m) { m = elt('div', 'veille-message'); document.body.appendChild(m); }
      m.textContent = t; m.classList.add('vu'); clearTimeout(m.minuterie); m.minuterie = setTimeout(() => m.classList.remove('vu'), 7000);
      return;
    }
    try { S().toast(t); } catch { /* */ }
  };
  const param = new URLSearchParams(location.search);
  const NB = 12;  // bandes de notes (graves → aigus)

  // ------------------------------------------------------------ musique
  let son = null;
  // niveau brut (0–1) de chaque bande : depuis le serveur (son de l'ordi) ou depuis l'analyseur du navigateur
  function lireBandes() {
    if (son.source === 'ordi') return son.brut;
    const a = son.analyseur, d = son.donnees;
    a.getByteFrequencyData(d);
    const hzParCase = son.ctx.sampleRate / 2 / d.length, out = [];
    for (let b = 0; b < NB; b++) {  // bandes espacées en échelle de notes (log), de 35 Hz à 11 kHz
      const f0 = 35 * Math.pow(11000 / 35, b / NB), f1 = 35 * Math.pow(11000 / 35, (b + 1) / NB);
      const i0 = Math.max(1, Math.floor(f0 / hzParCase)), i1 = Math.max(i0 + 1, Math.ceil(f1 / hzParCase));
      let somme = 0; for (let i = i0; i < i1 && i < d.length; i++) somme += d[i];
      out.push(somme / (i1 - i0) / 255);
    }
    return out;
  }
  function analyser() {
    if (!son || !son.actif) return;
    const brut = lireBandes();
    let total = 0;
    for (let b = 0; b < NB; b++) {
      const v = brut[b] || 0; total += v;
      son.max[b] = Math.max(v, son.max[b] * 0.997, 0.08);  // gain automatique : la musique douce bouge aussi
      const cible = Math.min(1, v / son.max[b]);
      son.bandes[b] += (cible - son.bandes[b]) * (cible > son.bandes[b] ? 0.55 : 0.12);  // monte vite, redescend doucement
    }
    son.niveau = total / NB; son.entendu = son.entendu || son.niveau > 0.12;
    son.basse = (son.bandes[0] + son.bandes[1]) / 2;
    son.medium = (son.bandes[4] + son.bandes[5] + son.bandes[6]) / 3;
    son.aigu = (son.bandes[9] + son.bandes[10] + son.bandes[11]) / 3;
    // battement : une montée brusque des basses brutes (le « flux »), nettement plus forte que les montées habituelles
    const eb = ((brut[0] || 0) + (brut[1] || 0) + (brut[2] || 0)) / 3;
    const montee = Math.max(0, eb - (son.ePrec == null ? eb : son.ePrec)); son.ePrec = eb;
    son.moyenne = son.moyenne * 0.96 + montee * 0.04;
    if (son.source !== 'ordi' && montee > son.moyenne * 2.2 + 0.015 && eb > 0.2 && performance.now() - son.dernierCoup > 200) { son.coup = 1; son.dernierCoup = performance.now(); }
    else if (performance.now() - son.dernierCoup > 30) son.coup *= 0.88;  // (son de l'ordi : les battements viennent du serveur)
    majNiveau();
    requestAnimationFrame(analyser);
  }
  function nouveauSon(source, extra) {
    son = { actif: true, bandes: new Array(NB).fill(0), max: new Array(NB).fill(0.1), basse: 0, medium: 0, aigu: 0, coup: 0,
      moyenne: 0, dernierCoup: 0, niveau: 0, entendu: false, source, ...extra };
    S().reglerAudio(son); majBoutons(); requestAnimationFrame(analyser);
    // au bout de 8 s sans aucun son : on le dit (sinon on croit que ça ne marche pas)
    const s0 = son; setTimeout(() => { if (son === s0 && !son.entendu) toast(source === 'ordi'
      ? _t('Aucun son détecté : lance de la musique (Spotify, YouTube…) et vérifie que le son sort bien des haut-parleurs par défaut.')
      : _t('Aucun son détecté : vérifie que le son est bien partagé (Écran entier + « Partager l’audio du système »).')); }, 8000);
  }
  // le son de l'ordi capté par le serveur, sur place : pas de partage d'écran, ça suit Spotify comme le reste
  async function sonDeLOrdi() {
    let etatSon;
    try { etatSon = await (await fetch('/api/son/etat')).json(); } catch { etatSon = { disponible: false, raison: 'serveur injoignable' }; }
    if (!etatSon.disponible) return etatSon.raison || 'indisponible';
    const es = new EventSource('/api/son');
    const brut = new Array(NB).fill(0);
    let coups = null;
    es.onmessage = (e) => {
      try {
        const m = JSON.parse(e.data), v = m.b || m;
        for (let b = 0; b < NB; b++) brut[b] = v[b] || 0;
        if (m.c != null) { if (coups != null && m.c !== coups && son) { son.coup = 1; son.dernierCoup = performance.now(); } coups = m.c; }  // battement vu par le serveur
      } catch { /* */ }
    };
    es.addEventListener('erreur', (e) => { toast(_t("Son de l’ordinateur : {0}", (() => { try { return JSON.parse(e.data); } catch { return 'erreur'; } })())); arreterMusique(true); });
    nouveauSon('ordi', { es, brut });
    toast(_t('Le cerveau suit le son de l’ordinateur'));
    return null;
  }
  async function demarrerMusique(source) {
    arreterMusique(true);
    if (source === 'ordi' || source === 'auto') {
      const pourquoi = await sonDeLOrdi();
      if (!pourquoi) return;
      if (source === 'ordi') { toast(_t("Son de l’ordinateur indisponible : {0}", pourquoi)); majBoutons(); return; }
      source = 'ecran';  // pas de capture sur place : partage d'écran avec l'audio
    }
    // l'AudioContext se crée tout de suite, pendant le clic (sinon Chrome peut le laisser muet)
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    let flux;
    try {
      flux = source === 'micro'
        ? await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } })
        : await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true, systemAudio: 'include' });
    } catch { ctx.close(); toast(_t('Partage annulé : le cerveau ne suit pas la musique.')); majBoutons(); return; }
    const pistes = flux.getAudioTracks();
    if (!pistes.length) {
      flux.getTracks().forEach((t) => t.stop()); ctx.close();
      toast(_t('Aucun son partagé : choisis « Écran entier » et coche « Partager l’audio du système ».')); majBoutons(); return;
    }
    if (ctx.state === 'suspended') { try { await ctx.resume(); } catch { /* */ } }
    const analyseur = ctx.createAnalyser(); analyseur.fftSize = 2048; analyseur.smoothingTimeConstant = 0.55;
    ctx.createMediaStreamSource(new MediaStream(pistes)).connect(analyseur);  // pas branché aux haut-parleurs : aucun écho
    nouveauSon(source, { ctx, flux, analyseur, donnees: new Uint8Array(analyseur.frequencyBinCount) });
    pistes[0].addEventListener('ended', () => arreterMusique());
    toast(source === 'micro' ? _t('Le cerveau suit le micro') : _t('Le cerveau suit la musique'));
  }
  function arreterMusique(silence) {
    if (!son) return;
    son.actif = false;
    try { if (son.es) son.es.close(); if (son.flux) son.flux.getTracks().forEach((t) => t.stop()); if (son.ctx) son.ctx.close(); } catch { /* */ }
    son = null; S().reglerAudio(null); majNiveau();
    if (!silence) toast(_t('Musique : arrêtée'));
    majBoutons();
  }
  // petit indicateur dans la barre de la veille : on voit tout de suite si le son arrive
  function majNiveau() {
    const el = veille && veille.niveau; if (!el) return;
    el.hidden = !son;
    if (!son) return;
    [...el.children].forEach((barre, b) => { barre.style.height = `${Math.round(8 + (son.bandes[b] || 0) * 92)}%`; });
  }

  // ------------------------------------------------------------ géométrie : une grande toile qui couvre les écrans
  // Chrome ne met pas une seule fenêtre en plein écran sur plusieurs écrans. En mode « tous les écrans », chaque
  // écran a donc SA fenêtre en vrai plein écran (sans barre d'adresse ni barre des tâches); elles se partagent une
  // grande toile imaginaire, et la fenêtre « meneuse » dit aux autres où est le cerveau sur cette toile.
  let details = null;
  async function lireEcrans() {
    if (!('getScreenDetails' in window)) return null;
    if (details) return details;
    try { details = await window.getScreenDetails(); details.addEventListener('screenschange', () => { details = null; }); return details; } catch { return null; }
  }
  function boiteDe(ecrans) {
    const x0 = Math.min(...ecrans.map((e) => e.left)), y0 = Math.min(...ecrans.map((e) => e.top));
    const x1 = Math.max(...ecrans.map((e) => e.left + e.width)), y1 = Math.max(...ecrans.map((e) => e.top + e.height));
    return { x0, y0, W: x1 - x0, H: y1 - y0 };
  }
  async function geometrie(multi) {
    const d = await lireEcrans();
    const bord = (outerWidth - innerWidth) / 2, haut = outerHeight - innerHeight - bord;  // coin du contenu de la fenêtre
    if (multi && d && d.screens.length > 1) {
      const B = boiteDe(d.screens);
      // l'écran de cette fenêtre : celui qu'on lui a donné, ou celui où elle est en plein écran
      let e = param.has('ecran') ? d.screens[+param.get('ecran')] : null;
      if (!e && document.fullscreenElement) e = d.currentScreen;
      return { W: B.W, H: B.H, ox: e ? e.left - B.x0 : screenX + bord - B.x0, oy: e ? e.top - B.y0 : screenY + haut - B.y0,
        moi: e ? d.screens.indexOf(e) : d.screens.indexOf(d.currentScreen), ecrans: d.screens,
        zones: d.screens.map((e) => ({ x: e.left - B.x0, y: e.top - B.y0, w: e.width, h: e.height })) };
    }
    // une seule fenêtre : la toile, c'est elle (avec un morceau par écran si elle en couvre plusieurs)
    let zones = [{ x: 0, y: 0, w: innerWidth, h: innerHeight }];
    if (d) {
      const z = d.screens.map((e) => ({ x: e.left - screenX - bord, y: e.top - screenY - haut, w: e.width, h: e.height }))
        .map((r) => { const x = Math.max(0, r.x), y = Math.max(0, r.y); return { x, y, w: Math.min(innerWidth, r.x + r.w) - x, h: Math.min(innerHeight, r.y + r.h) - y }; })
        .filter((r) => r.w > 80 && r.h > 80);
      if (z.length > 1) zones = z;
    }
    return { W: innerWidth, H: innerHeight, ox: 0, oy: 0, zones };
  }

  // ------------------------------------------------------------ promenade (fenêtre meneuse)
  function promener(v) {
    // comme un vieil écran de veille : le cerveau file en diagonale, rebondit sur les bords de l'écran où il se
    // trouve, puis de temps en temps traverse vers un autre écran (autant d'écrans qu'il y en a, de toute forme)
    const P = v.prom, g = v.geo;
    const t = performance.now(), dt = Math.min(0.05, (t - (P.t || t)) / 1000); P.t = t;
    const au = son && son.actif ? son : null, zones = g.zones;
    // seulement les écrans où une fenêtre est ouverte (jamais un écran vide qui montre le bureau)
    const actifs = zones.map((_, i) => i).filter((i) => !v.multi || i === g.moi || (v.presents && t - (v.presents.get(i) || 0) < 4000));
    if (!actifs.length) actifs.push(0);
    const plusieurs = actifs.length > 1;
    if (P.i >= zones.length || !actifs.includes(P.i)) { if (P.voyage == null || !actifs.includes(P.voyage)) P.voyage = actifs[0]; }
    const tailleDe = (z) => Math.min(z.w, z.h) * 0.42;
    const lancer = () => {  // en diagonale (jamais presque droit)
      const a = (Math.floor(Math.random() * 4) + 0.5) * Math.PI / 2 + (Math.random() - 0.5) * 0.7; P.vx = Math.cos(a); P.vy = Math.sin(a); };
    if (P.vx == null) { lancer(); P.prochain = t + 9000 + Math.random() * 7000; }
    if (au && au.coup > 0.9 && t - (P.dernierCoup || 0) > 900) {  // un gros battement : il change de direction (parfois d'écran)
      P.dernierCoup = t; lancer();
      if (plusieurs && P.voyage == null && Math.random() < 0.15) P.prochain = t;
    }
    if (plusieurs && P.voyage == null && t > P.prochain) { const autres = actifs.filter((i) => i !== P.i); P.voyage = autres[Math.floor(Math.random() * autres.length)]; }
    const z = zones[P.voyage != null ? P.voyage : P.i];
    const Dc = tailleDe(z) * (1 + Math.sin(t / 4100) * 0.08);  // il respire un peu
    P.D = P.D == null ? Dc : P.D + (Dc - P.D) * (1 - Math.pow(0.4, dt));
    if (P.voyage != null) {  // la traversée : glisse jusqu'au centre du nouvel écran
      const cx = z.x + z.w / 2, cy = z.y + z.h / 2, k = 1 - Math.pow(0.35, dt * (au ? 1 + au.basse : 1));
      P.x += (cx - P.x) * k; P.y += (cy - P.y) * k;
      if (Math.hypot(cx - P.x, cy - P.y) < 30) { P.i = P.voyage; P.voyage = null; lancer(); P.prochain = t + 9000 + Math.random() * 7000; }
    } else {
      const vitesse = (60 + Math.min(z.w, z.h) * 0.08) * (au ? 1 + au.basse * 2.2 + au.coup * 0.8 : 1);
      P.x += P.vx * vitesse * dt; P.y += P.vy * vitesse * dt;
      const r = Math.min(P.D * 0.62, z.w * 0.45, z.h * 0.45);  // le cerveau reste entier dans l'écran
      const x0 = z.x + r, x1 = z.x + z.w - r, y0 = z.y + r, y1 = z.y + z.h - r;
      if (P.x < x0) { P.x = x0; P.vx = Math.abs(P.vx); } else if (P.x > x1) { P.x = x1; P.vx = -Math.abs(P.vx); }
      if (P.y < y0) { P.y = y0; P.vy = Math.abs(P.vy); } else if (P.y > y1) { P.y = y1; P.vy = -Math.abs(P.vy); }
    }
    const derive = au ? au.medium * 30 : 0, sec = t / 1000;  // avec la musique, il danse en voyageant
    const vue = { gx: P.x + Math.sin(sec * 2.1) * derive, gy: P.y + Math.cos(sec * 1.7) * derive, D: P.D * (1 + (au ? au.coup * 0.05 : 0)), W: g.W, H: g.H };
    S().vueVeille({ ...vue, ox: g.ox, oy: g.oy });
    if (v.canal) {
      const avecNoeuds = t - (v.dernierNoeuds || 0) > 3000; if (avecNoeuds) v.dernierNoeuds = t;
      v.canal.postMessage({ t: 'vue', vue, part: v.mode === 'atlas' ? null : S().partageVeille(avecNoeuds), mode: v.mode, atlas: v.mode === 'atlas' && A() ? A().partage() : null,
        audio: au ? { actif: true, bandes: au.bandes.slice(), basse: au.basse, medium: au.medium, aigu: au.aigu, coup: au.coup } : null });
    }
    v.boucle = requestAnimationFrame(() => promener(v));
  }
  // fenêtre « suiveuse » : applique ce que la meneuse envoie, avec son propre coin de la toile
  function suivre(v) {
    if (v.msg) {
      const m = v.msg; v.msg = null;
      if (m.mode && m.mode !== v.mode) { v.mode = m.mode; appliquerMode(v); }
      if (m.part) S().poserPartageVeille(m.part);
      if (m.atlas && v.mode === 'atlas' && A()) A().poser(m.atlas);
      S().reglerAudio(m.audio);
      v.vue = m.vue;
    }
    if (v.vue) S().vueVeille({ ...v.vue, ox: v.geo.ox, oy: v.geo.oy });
    v.boucle = requestAnimationFrame(() => suivre(v));
  }

  // ------------------------------------------------------------ ce que montre la veille : le cerveau ou l'atlas spatial
  const lireMode = () => { try { return localStorage.getItem('s2b-veille-mode') === 'atlas' ? 'atlas' : 'cerveau'; } catch { return 'cerveau'; } };
  const A = () => window.S2BAtlas;
  function vueAtlas(v) {  // sur plusieurs écrans, l'atlas couvre la grande toile; seul, la fenêtre
    return v.multi && v.geo && v.geo.W ? { W: v.geo.W, H: v.geo.H, ox: v.geo.ox, oy: v.geo.oy } : null;
  }
  async function appliquerMode(v) {
    if (!v || veille !== v) return;
    const atlas = A();
    if (v.mode === 'atlas' && atlas) {
      if (!atlas.ouvert() && !v.ouvertureAtlas) {
        v.ouvertureAtlas = Promise.resolve().then(() => atlas.ouvrir()).catch(() => {});
        v.atlasOuvert = true;  // un Atlas créé par la veille sera fermé à la sortie
      }
      if (v.ouvertureAtlas) {
        await v.ouvertureAtlas;
        v.ouvertureAtlas = null;
      }
      if (veille !== v || v.mode !== 'atlas') {
        if (v.atlasOuvert && (!veille || veille.mode !== 'atlas') && atlas.ouvert()) atlas.fermer();
        return;
      }
      if (atlas.ouvert()) {
        atlas.masquer(false);
        atlas.veille({ tour: v.role !== 'suiveur', suiveur: v.role === 'suiveur', vue: vueAtlas(v) });
        S().pauserRendu && S().pauserRendu(true, 'veille');
        majBoutonMode(v);
        return;
      }
    }
    v.mode = 'cerveau';
    if (atlas && atlas.ouvert()) {
      atlas.veille(null);
      if (v.atlasInitial) atlas.masquer(true);
      else if (v.atlasOuvert) { atlas.fermer(); v.atlasOuvert = false; }
    }
    S().pauserRendu && S().pauserRendu(false, 'veille');
    majBoutonMode(v);
  }
  function majBoutonMode(v) {
    if (v.boutonMode) v.boutonMode.textContent = v.mode === 'atlas' ? _t('Cerveau') : _t('Atlas');
  }
  function choisirMode(mode) {
    const v = veille; if (!v) return;
    v.mode = mode;
    try { localStorage.setItem('s2b-veille-mode', mode); } catch { /* */ }
    if (v.canal) v.canal.postMessage({ t: 'mode', mode });
    appliquerMode(v);
  }

  // ------------------------------------------------------------ veille
  let veille = null;
  function pleinEcran() {  // vrai plein écran sur l'écran où est la fenêtre
    if (document.fullscreenElement || !document.documentElement.requestFullscreen) return Promise.resolve(true);
    const ecran = details && (param.has('ecran') ? details.screens[+param.get('ecran')] : details.currentScreen);
    const opts = ecran ? { screen: ecran } : undefined;
    return document.documentElement.requestFullscreen(opts).then(() => true, () => false);
  }
  function majIndice() { if (veille && veille.indice) veille.indice.hidden = !!document.fullscreenElement; }
  function entrerVeille(depuisFenetre, role, depuisAtlas = false) {
    if (veille) return;
    role = role || (param.has('ecran') ? (param.has('mene') ? 'meneur' : 'suiveur') : 'seul');
    const atlasInitial = depuisAtlas && A()?.ouvert() ? A().partage() : null;
    veille = { vitesse: S().vitesse(), minuterie: null, role, multi: role !== 'seul',
      mode: atlasInitial ? 'atlas' : lireMode(), atlasInitial };
    if (atlasInitial) A().veille({ tour: false, suiveur: false, vue: null });
    document.body.classList.add('veille');
    S().reglerDanse(true);
    if (role !== 'suiveur' && S().vitesse() === 0) S().appliquerVitesse(2);  // ça tourne (la suiveuse copie la meneuse)
    try { S().basculerPanneau && document.querySelectorAll('.panneau.ouvert').forEach((p) => S().basculerPanneau(p.id, false)); } catch { /* */ }
    if (!depuisFenetre) pleinEcran();
    const barre = elt('div', 'veille-barre');
    const b = (texte, titre, action) => { const x = elt('button', '', texte); x.title = titre; x.addEventListener('click', (e) => { e.stopPropagation(); action(); }); barre.appendChild(x); return x; };
    if (role !== 'suiveur') {
      b(_t('Musique'), _t('Suivre le son de l’ordinateur (Spotify, YouTube…) — capté sur place, rien n’est enregistré'), () => (son && son.source !== 'micro' ? arreterMusique() : demarrerMusique('auto')));
      b(_t('Micro'), _t('Suivre ce que le micro entend'), () => (son && son.source === 'micro' ? arreterMusique() : demarrerMusique('micro')));
      const niveau = elt('span', 'veille-niveau'); niveau.title = _t('Ce que le cerveau entend');
      for (let i = 0; i < NB; i++) niveau.appendChild(elt('i'));
      barre.appendChild(niveau); veille.niveau = niveau;
      veille.boutonMode = b(_t('Atlas'), _t('Ce que montre la veille : le cerveau, ou l’atlas spatial (tes catégories en étoiles et planètes, en voyage automatique)'),
        () => choisirMode(veille.mode === 'atlas' ? 'cerveau' : 'atlas'));
      if (role === 'seul') b(_t('Tous les écrans'), _t('Une fenêtre en plein écran sur chacun de tes écrans; le cerveau voyage de l’un à l’autre'), tousLesEcrans);
    }
    b(_t('✕ Quitter (Échap)'), _t('Revenir à l’application'), () => quitterVeille(true));
    if (window.S2BAppareils?.distant) barre.firstChild.hidden = true;  // la musique s'écoute sur l'ordinateur
    document.body.appendChild(barre); veille.barre = barre;
    const indice = elt('div', 'veille-indice', _t('Clique pour le plein écran sur cet écran')); indice.hidden = true;
    document.body.appendChild(indice); veille.indice = indice;
    const reveil = () => { document.body.classList.add('veille-souris'); clearTimeout(veille.minuterie); veille.minuterie = setTimeout(() => document.body.classList.remove('veille-souris'), 2500); };
    veille.reveil = reveil; addEventListener('mousemove', reveil); reveil();
    // un clic : plein écran sur cet écran (jamais d'ouverture de fiche en veille); double-clic ou Échap : on sort
    veille.clic = (e) => {
      if (e.target.closest && e.target.closest('.veille-barre')) return;
      e.stopPropagation(); e.preventDefault();
      if (veille.role === 'meneur') ouvrirManquants();
      if (veille.mode === 'atlas' && document.fullscreenElement && veille.role !== 'suiveur' && !manquants().length) { quitterVeille(true, true); return; }
      pleinEcran().then(majIndice);
    };
    addEventListener('click', veille.clic, true);
    veille.dbl = (e) => { e.stopPropagation(); quitterVeille(true); }; addEventListener('dblclick', veille.dbl, true);
    veille.clavier = (e) => { if (e.key === 'Escape') { e.stopImmediatePropagation(); quitterVeille(true); } };
    addEventListener('keydown', veille.clavier, true);
    veille.aEtePleinEcran = !!document.fullscreenElement;
    veille.surPlein = () => {
      const v = veille; if (!v) return;
      if (document.fullscreenElement) v.aEtePleinEcran = true;
      // Chromium peut consommer Échap et ne livrer que fullscreenchange.
      else if (v.aEtePleinEcran && v.role === 'seul') { quitterVeille(true); return; }
      majIndice(); if (v.majGeo) v.majGeo();
    };
    document.addEventListener('fullscreenchange', veille.surPlein);
    majBoutons(); majNiveau(); majBoutonMode(veille);
    if (veille.multi) ouvrirCanal(veille);
    // la promenade commence quand le plein écran a pris sa taille
    const v = veille;
    setTimeout(async () => {
      if (veille !== v) return;
      v.geo = await geometrie(v.multi);
      if (veille !== v) return;
      v.majGeo = async () => {
        if (veille !== v) return;
        const geo = await geometrie(v.multi);
        if (veille !== v) return;
        v.geo = geo;
        if (v.mode === 'atlas' && A()?.ouvert()) A().veille({ tour: v.role !== 'suiveur', suiveur: v.role === 'suiveur', vue: vueAtlas(v) });
      };
      addEventListener('resize', v.majGeo);
      majIndice();
      appliquerMode(v);
      if (v.role === 'suiveur') {
        if (!document.fullscreenElement) pleinEcran().then(majIndice);  // marche seulement si Chrome le permet sans clic
        const dire = () => { if (veille === v && v.canal) v.canal.postMessage({ t: 'present', ecran: +param.get('ecran') }); };
        dire(); v.present = setInterval(dire, 1500);
        S().vueVeille({ gx: -1e5, gy: -1e5, D: 100, W: v.geo.W, H: v.geo.H, ox: v.geo.ox, oy: v.geo.oy });  // caché jusqu'au premier message
        suivre(v);
        return;
      }
      if (param.has('ecran') && !document.fullscreenElement) pleinEcran().then(majIndice);  // fenêtre d'écran qui mène
      const cx = v.geo.ox + innerWidth / 2, cy = v.geo.oy + innerHeight / 2;
      const i = Math.max(0, v.geo.zones.findIndex((z) => cx >= z.x && cx < z.x + z.w && cy >= z.y && cy < z.y + z.h));
      v.prom = { i, x: cx, y: cy, voyage: null };
      promener(v);
    }, 1200);
  }
  function ouvrirCanal(v) {
    if (v.canal) return;
    v.canal = new BroadcastChannel('s2b-veille');
    v.canal.onmessage = (e) => {
      const m = e.data || {};
      if (m.t === 'fin') quitterVeille(false);
      else if (m.t === 'mode' && veille && veille.role === 'suiveur') { veille.mode = m.mode; appliquerMode(veille); }
      else if (m.t === 'vue' && veille && veille.role === 'suiveur') veille.msg = m;
      else if (m.t === 'present' && veille && veille.role === 'meneur') { (veille.presents = veille.presents || new Map()).set(m.ecran, performance.now()); }
    };
  }
  function quitterVeille(prevenir, garderAtlas) {
    if (!veille) return;
    const atlas = A();
    if (atlas?.ouvert()) {
      atlas.veille(null);
      if (veille.atlasInitial) { atlas.masquer(false); atlas.poser(veille.atlasInitial); }
      else if (!garderAtlas && veille.atlasOuvert) atlas.fermer();
    }
    S().pauserRendu && S().pauserRendu(false, 'veille');
    if (prevenir && veille.canal) { try { veille.canal.postMessage({ t: 'fin' }); } catch { /* */ } }
    document.body.classList.remove('veille', 'veille-souris');
    S().reglerDanse(false);
    if (veille.role !== 'suiveur' && S().vitesse() !== veille.vitesse) S().appliquerVitesse(veille.vitesse);
    removeEventListener('mousemove', veille.reveil); removeEventListener('click', veille.clic, true);
    removeEventListener('dblclick', veille.dbl, true); removeEventListener('keydown', veille.clavier, true);
    document.removeEventListener('fullscreenchange', veille.surPlein);
    clearTimeout(veille.minuterie); veille.barre.remove(); veille.indice.remove();
    if (veille.boucle) cancelAnimationFrame(veille.boucle);
    clearInterval(veille.present); clearInterval(veille.surveille);
    if (veille.majGeo) removeEventListener('resize', veille.majGeo);
    if (veille.canal) veille.canal.close();
    if (veille.role === 'suiveur') S().reglerAudio(son);
    S().vueVeille(null);
    if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen().catch(() => {});
    const role = veille.role; veille = null; majBoutons();
    if (role === 'suiveur' || param.has('veille')) window.close();  // les fenêtres des autres écrans se referment
  }
  // les écrans qui n'ont pas encore leur fenêtre (pas de signe de vie depuis 4 s)
  function manquants() {
    const v = veille; if (!v || !v.geo || !v.geo.ecrans) return [];
    const t = performance.now();
    return v.geo.ecrans.map((e, i) => i).filter((i) => i !== v.geo.moi && !(v.presents && t - (v.presents.get(i) || 0) < 4000));
  }
  function ouvrirUn(i, mene) {
    const e = veille.geo.ecrans[i];
    return window.open(`${location.origin}/?veille=1&ecran=${i}${mene ? '&mene=1' : ''}`, `s2b-veille-${i}`,
      `popup=1,fullscreen=1,left=${e.left},top=${e.top},width=${e.width},height=${e.height}`);
  }
  function ouvrirManquants() {  // pendant un clic : Chrome laisse ouvrir au moins une fenêtre
    for (const i of manquants()) { const f = ouvrirUn(i); if (!f) break; (veille.ouverts = veille.ouverts || new Map()).set(i, performance.now()); }
  }
  async function tousLesEcrans() {
    // une fenêtre en plein écran par écran (autorisation « gestion des fenêtres »); celle-ci mène la danse
    if (!('getScreenDetails' in window)) { toast(_t('Ce navigateur ne sait pas gérer plusieurs écrans : la veille reste sur celui-ci.')); return; }
    const d = await lireEcrans();
    if (!d) { toast(_t('Autorisation « gestion des fenêtres » refusée : la veille reste sur cet écran.')); return; }
    if (d.screens.length < 2) { toast(_t('Un seul écran détecté.')); return; }
    // d'abord : une fenêtre plein écran sur CHAQUE écran, celle de cet écran-ci mène la danse; cette fenêtre-ci reste
    // derrière, normale (Chrome ne la met pas en plein écran sans clic, alors que ses fenêtres de veille, oui)
    if (veille && veille.role === 'seul') {
      if (!veille.geo || !veille.geo.ecrans) veille.geo = await geometrie(true);
      const ici = d.screens.indexOf(d.currentScreen);
      const ouvertes = d.screens.map((e, i) => ouvrirUn(i, i === ici) || null);
      if (ouvertes.every(Boolean)) {
        // la veille passe aux fenêtres des écrans; ici, on revient à l'appli
        const v = veille; v.mode && localStorage.setItem('s2b-veille-mode', v.mode);
        setTimeout(() => { if (veille === v) quitterVeille(false); }, 300);
        return;
      }
      ouvertes.forEach((f) => { try { if (f) f.close(); } catch { /* */ } });  // bloquées : on revient au plan B ci-dessous
    }
    if (!veille) entrerVeille(false, 'meneur');
    veille.role = 'meneur'; veille.multi = true;
    ouvrirCanal(veille);
    const bouton = [...veille.barre.children].find((x) => x.textContent === _t('Tous les écrans')); if (bouton) bouton.remove();
    veille.geo = await geometrie(true);
    if (veille.mode === 'atlas') appliquerMode(veille);
    if (veille.prom) { veille.prom.i = Math.max(0, veille.geo.moi); veille.prom.voyage = null; veille.prom.x = veille.geo.ox + innerWidth / 2; veille.prom.y = veille.geo.oy + innerHeight / 2; }
    ouvrirManquants();
    pleinEcran().then(majIndice);
    // toutes les 2 s : s'il manque encore des écrans, on le dit (un clic ici ouvre le suivant)
    const v = veille; clearInterval(v.surveille);
    v.surveille = setInterval(() => {
      if (veille !== v) return clearInterval(v.surveille);
      const reste = manquants().filter((i) => !(v.ouverts && performance.now() - (v.ouverts.get(i) || 0) < 3000));
      if (reste.length) toast(_t("{0} écran{1} sans fenêtre (Chrome bloque) : clique sur cet écran pour l’ouvrir, ou autorise les fenêtres surgissantes pour ce site.", reste.length, reste.length > 1 ? 's' : ''));
    }, 2500);
  }

  // ------------------------------------------------------------ boutons de la barre du haut
  function majBoutons() {
    const m = $('#btn-musique'); if (m) { m.classList.toggle('actif', !!son); m.title = son ? _t('Le cerveau suit la musique — clic pour arrêter') : _t('Faire suivre la musique au cerveau'); }
    const v = $('#btn-veille'); if (v) v.classList.toggle('actif', !!veille);
    if (veille && veille.barre) veille.barre.firstChild.textContent = son && son.source !== 'micro' ? _t('Arrêter la musique') : _t('Musique');
  }
  function brancher() {
    const v = $('#btn-veille'), m = $('#btn-musique');
    if (v) v.addEventListener('click', () => entrerVeille(false));
    if (m) m.addEventListener('click', () => (son ? arreterMusique() : demarrerMusique('auto')));
    if (new URLSearchParams(location.search).has('veille')) setTimeout(() => entrerVeille(true), 1500);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', brancher); else brancher();
  window.S2BVeille = { entrer: entrerVeille, entrerAtlas: () => entrerVeille(false, 'seul', true), quitter: () => quitterVeille(true), musique: demarrerMusique, arreter: arreterMusique, actif: () => !!veille, son: () => son, _etat: () => veille && { role: veille.role, mode: veille.mode, geo: veille.geo, vue: veille.vue || null, prom: veille.prom && { x: veille.prom.x, i: veille.prom.i, voyage: veille.prom.voyage } } };
})();
