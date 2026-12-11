/* Démo en ligne de ReelCortex (page du projet) : le cerveau de démonstration, sans serveur.
 *
 * Chargé AVANT l'application. Il répond à la place du serveur local avec l'instantané `donnees.js` (window.S2B_DEMO),
 * fait la recherche dans la page, et refuse poliment toute modification : rien n'est envoyé nulle part, rien n'est
 * gardé. Les images de fiche (`/api/image?chemin=…`) pointent vers les fichiers copiés à côté.
 */
(() => {
  const D = window.S2B_DEMO || { reponses: {}, images: {}, index: [] };
  const APERCU = { jeu_couleurs: 'glacier', forme_neurone: 'cristal', taille_neurones: 0.65, taille_halo: 0.7,
    lueur_force: 0.84, opacite_liens: 0.2, fond_sombre: '#06101a', couleur_accent: '#8fd9ff' };
  const FR = (window.S2B_LANGUE && window.S2B_LANGUE.code) === 'fr';
  // Préférences initiales de la démo uniquement; l’application installée n’est pas modifiée.
  try {
    const fond = localStorage.getItem('s2b-fond');
    if (fond === null || fond === 'mandala') localStorage.setItem('s2b-fond', 'etoiles');
    if (localStorage.getItem('s2b-2d') === null) localStorage.setItem('s2b-2d', '1');
    const scene = localStorage.getItem('s2b-scene');
    if (scene === null || /^mandala(?:_|$)/.test(scene) || scene === 'rosace') localStorage.setItem('s2b-scene', 'infini_cristal');
    // L’ancienne démo imposait « non » à la première visite. Rétablir une fois la présentation
    // comme dans l’application, puis respecter les choix explicites faits après cette migration.
    if (localStorage.getItem('s2b-demo-ouverture-v2') !== '1') {
      const ouverture = localStorage.getItem('s2b-ouverture');
      if (ouverture === null || ouverture === 'non') localStorage.setItem('s2b-ouverture', 'oui');
      localStorage.setItem('s2b-demo-ouverture-v2', '1');
    }
  } catch { /* mode privé */ }
  const MSG = FR ? 'Démo en lecture seule : installe ReelCortex pour le faire avec ton propre cerveau.'
    : 'Read-only demo: install ReelCortex to do this with your own brain.';

  const cle = (u) => {
    const p = [...u.searchParams.entries()].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0));
    return u.pathname + (p.length ? `?${new URLSearchParams(p).toString()}` : '');
  };
  const json = (corps, statut = 200) => Promise.resolve(new Response(JSON.stringify(corps), {
    status: statut, headers: { 'Content-Type': 'application/json' } }));

  // recherche dans la page : mêmes réponses que l'index du serveur (sans accents, tous les mots, extrait autour)
  const plier = (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  function chercher(q, n) {
    const mots = plier(q).split(/[^a-z0-9]+/).filter((m) => m.length > 1);
    if (!mots.length) return { resultats: [], lobes: [] };
    const res = [];
    for (const f of D.index) {
      const titre = plier(f.titre), texte = plier(`${f.titre} ${f.resume} ${f.texte}`);
      if (!mots.every((m) => texte.includes(m.replace(/s$/, '')))) continue;
      const score = mots.reduce((s, m) => s + (titre.includes(m) ? 5 : 0) + texte.split(m).length - 1, 0);
      const i = Math.max(0, texte.indexOf(mots[0]) - 40);
      res.push({ score, r: { chemin: f.chemin, categorie: f.categorie, resume: f.resume, extrait: `${i ? '…' : ''}${texte.slice(i, i + 160)} …` } });
    }
    return { resultats: res.sort((a, b) => b.score - a.score).slice(0, n || 30).map((x) => x.r), lobes: [] };
  }

  const fetchVrai = window.fetch.bind(window);
  window.fetch = (entree, init) => {
    const url = new URL(typeof entree === 'string' ? entree : entree.url, location.href);
    if (url.origin !== location.origin || !url.pathname.startsWith('/api/')) return fetchVrai(entree, init);
    const methode = ((init && init.method) || (typeof entree === 'string' ? 'GET' : entree.method) || 'GET').toUpperCase();
    if (methode !== 'GET') { annoncer(); return json({ detail: MSG }, 403); }
    if (url.pathname === '/api/chercher') return json(chercher(url.searchParams.get('q'), +url.searchParams.get('n')));
    if (url.pathname === '/api/langue') return json(window.S2B_LANGUE);
    if (url.pathname === '/api/apparence') return json({ ...D.reponses['/api/apparence'], ...APERCU });
    const k = cle(url);
    if (k in D.reponses) return json(D.reponses[k]);
    if (url.pathname in D.reponses) return json(D.reponses[url.pathname]);
    return json({ detail: MSG }, 404);
  };

  // pas de flux d'événements ni d'application installable : rien ne bouge dans une démo
  window.EventSource = class { constructor() { this.readyState = 2; } addEventListener() {} removeEventListener() {} close() {} };
  if (navigator.serviceWorker) navigator.serviceWorker.register = () => Promise.reject(new Error('demo'));

  // images : `/api/image?chemin=X` → le fichier copié, quelle que soit la façon dont la balise est créée
  const versImage = (src) => {
    if (!src || src.indexOf('/api/image') < 0) return null;
    try { const c = new URL(src, location.href).searchParams.get('chemin'); return c && D.images[c] ? D.images[c] : null; }
    catch { return null; }
  };
  const desc = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src');
  Object.defineProperty(HTMLImageElement.prototype, 'src', {
    configurable: true, enumerable: desc.enumerable, get() { return desc.get.call(this); },
    set(v) { desc.set.call(this, versImage(String(v)) || v); },
  });
  const corriger = (n) => {
    if (n.nodeType !== 1) return;
    const imgs = n.tagName === 'IMG' ? [n] : n.querySelectorAll ? n.querySelectorAll('img[src*="/api/image"]') : [];
    imgs.forEach((im) => { const v = versImage(im.getAttribute('src')); if (v) im.setAttribute('src', v); });
  };
  new MutationObserver((ms) => ms.forEach((m) => {
    if (m.type === 'attributes') corriger(m.target); else m.addedNodes.forEach(corriger);
  })).observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['src'] });

  // un mot discret en haut : c'est une démo, et comment avoir la sienne
  let deja = false;
  function annoncer() {
    const b = document.getElementById('demo-bandeau'); if (!b || deja) return;
    deja = true; b.classList.add('demo-secoue'); setTimeout(() => { b.classList.remove('demo-secoue'); deja = false; }, 900);
  }
  addEventListener('DOMContentLoaded', () => {
    const b = document.createElement('a');
    b.id = 'demo-bandeau';
    b.href = FR ? 'https://github.com/Sd-tech-Sol/reelcortex/blob/main/README.fr.md#installation'
      : 'https://github.com/Sd-tech-Sol/reelcortex#install';
    b.target = '_blank'; b.rel = 'noopener';
    b.textContent = FR ? 'Démo en direct · lecture seule · Installer ReelCortex ›' : 'Live demo · read-only · Install ReelCortex ›';
    const s = document.createElement('style');
    s.textContent = '#demo-bandeau{position:fixed;bottom:14px;right:14px;z-index:2147483000;'
      + 'padding:6px 14px;border-radius:999px;background:rgba(14,10,34,.82);border:1px solid rgba(155,123,255,.55);'
      + 'color:#e9e3ff;font:600 13px/1.2 Inter,system-ui,sans-serif;text-decoration:none;backdrop-filter:blur(6px)}'
      + '#demo-bandeau:hover{border-color:#6ee0c0;color:#fff}'
      + 'body.veille #demo-bandeau{display:none}'
      + '@media (max-width:700px){#demo-bandeau{top:0;bottom:auto;left:0;right:0;border-radius:0;border-width:0 0 1px;'
      + 'padding:3px 8px;font-size:11px;text-align:center}}'
      + '.demo-secoue{animation:demoSecoue .5s}@keyframes demoSecoue{25%{transform:translateX(-4px)}75%{transform:translateX(4px)}}';
    document.head.appendChild(s); document.body.appendChild(b);
  });
})();
