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
  // Préférences initiales de la démo. Les migrations de fond et de scène sont communes avec l’application.
  try {
    const fond = localStorage.getItem('s2b-fond');
    if (fond === null) localStorage.setItem('s2b-fond', 'etoiles');
    if (localStorage.getItem('s2b-2d') === null) localStorage.setItem('s2b-2d', '1');
    const scene = localStorage.getItem('s2b-scene');
    if (scene === null) localStorage.setItem('s2b-scene', 'infini_cristal');
    // TASK-085 : la démo arrive sur le tableau de bord, comme l’application; la présentation n’est plus imposée.
    // La migration précédente avait écrit « oui » d’office : on la retire une seule fois, les choix faits ensuite restent.
    if (localStorage.getItem('s2b-demo-accueil-v3') !== '1') {
      if (localStorage.getItem('s2b-demo-ouverture-v2') === '1' && localStorage.getItem('s2b-ouverture') === 'oui') localStorage.removeItem('s2b-ouverture');
      localStorage.setItem('s2b-demo-accueil-v3', '1');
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
    b.textContent = FR ? 'Démo · données fictives · lecture seule · Installer ReelCortex ›' : 'Demo · sample data · read-only · Install ReelCortex ›';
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

    // TASK-097 (OWNER, 25 déc. : « un filigrane qui crie démo… et le disclaimer que ce qui est montré, ce ne sont pas
    // de vraies vidéos ») : un filigrane « DEMO » en biais sur tout l'écran (il ne bloque aucun clic), et, à la
    // première visite de la session, une fenêtre qui le dit en clair.
    const mot = FR ? 'DÉMO' : 'DEMO';
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="360" height="240"><text x="180" y="130" text-anchor="middle" '
      + 'transform="rotate(-24 180 120)" font-family="Inter,system-ui,sans-serif" font-size="58" font-weight="800" letter-spacing="10" '
      + 'fill="none" stroke="#b9a6ff" stroke-width="1.4">' + mot + '</text></svg>';
    const f = document.createElement('div'); f.id = 'demo-filigrane'; f.setAttribute('aria-hidden', 'true');
    const s2 = document.createElement('style');
    s2.textContent = '#demo-filigrane{position:fixed;inset:0;z-index:2147482990;pointer-events:none;opacity:.16;'
      + 'background-image:url("data:image/svg+xml,' + encodeURIComponent(svg) + '");background-size:360px 240px;mix-blend-mode:screen}'
      + '#demo-avis{position:fixed;inset:0;z-index:2147483001;display:grid;place-items:center;background:rgba(3,5,14,.72);backdrop-filter:blur(4px)}'
      + '#demo-avis .carte{max-width:min(560px,92vw);padding:26px 28px;border-radius:18px;background:rgba(14,12,34,.94);'
      + 'border:1px solid rgba(155,123,255,.5);box-shadow:0 0 40px rgba(155,123,255,.25);color:#e6e9f5;font:15px/1.55 Inter,system-ui,sans-serif}'
      + '#demo-avis h2{margin:0 0 10px;font:700 22px/1.2 Inter,system-ui,sans-serif;color:#fff}'
      + '#demo-avis .etiquette{display:inline-block;margin-bottom:12px;padding:3px 10px;border-radius:999px;border:1px solid rgba(110,224,192,.6);'
      + 'color:#9ff3dc;font:700 12px/1.4 Inter,system-ui,sans-serif;letter-spacing:.08em}'
      + '#demo-avis p{margin:0 0 12px}#demo-avis .actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:18px}'
      + '#demo-avis button,#demo-avis a{min-height:40px;padding:0 16px;border-radius:12px;font:600 14px/40px Inter,system-ui,sans-serif;cursor:pointer;text-decoration:none}'
      + '#demo-avis button{border:0;background:#9b7bff;color:#0d0820}#demo-avis a{border:1px solid rgba(255,255,255,.25);color:#e6e9f5}'
      + 'body.veille #demo-filigrane{opacity:.1}';
    document.head.appendChild(s2); document.body.appendChild(f);
    let vu = false; try { vu = sessionStorage.getItem('s2b-demo-avis') === '1'; } catch { /* */ }
    if (!vu) {
      const a = document.createElement('div'); a.id = 'demo-avis'; a.setAttribute('role', 'dialog'); a.setAttribute('aria-modal', 'true');
      a.setAttribute('aria-labelledby', 'demo-avis-titre');
      const carte = document.createElement('div'); carte.className = 'carte';
      const e = document.createElement('span'); e.className = 'etiquette'; e.textContent = FR ? 'DÉMO' : 'DEMO';
      const h = document.createElement('h2'); h.id = 'demo-avis-titre';
      h.textContent = FR ? 'Ceci est une démonstration' : 'This is a demonstration';
      const p1 = document.createElement('p');
      p1.textContent = FR
        ? 'Les fiches, vidéos, liens et créateurs de cette démo sont inventés, pour des raisons de droits d’auteur et de vie privée. Aucune vraie vidéo n’y est apprise.'
        : 'The notes, videos, links and creators in this demo are made up, for copyright and privacy reasons. No real video is learned here.';
      const p2 = document.createElement('p');
      p2.textContent = FR
        ? 'Tout ce que tu vois fonctionne de la même façon dans la vraie application, avec tes propres vidéos. Ici, c’est en lecture seule : pour t’en servir, installe ReelCortex.'
        : 'Everything you see works the same way in the real app, with your own videos. Here it is read-only: to use it, install ReelCortex.';
      const act = document.createElement('div'); act.className = 'actions';
      const ok = document.createElement('button'); ok.type = 'button'; ok.textContent = FR ? 'Explorer la démo' : 'Explore the demo';
      const inst = document.createElement('a'); inst.href = b.href; inst.target = '_blank'; inst.rel = 'noopener';
      inst.textContent = FR ? 'Installer ReelCortex' : 'Install ReelCortex';
      const fermer = () => { a.remove(); try { sessionStorage.setItem('s2b-demo-avis', '1'); } catch { /* */ } };
      ok.addEventListener('click', fermer);
      a.addEventListener('keydown', (ev) => { if (ev.key === 'Escape') { ev.stopPropagation(); fermer(); } }, true);
      act.append(ok, inst); carte.append(e, h, p1, p2, act); a.append(carte); document.body.appendChild(a); ok.focus();
    }
  });
})();
