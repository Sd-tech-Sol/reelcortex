/* Service worker du téléphone compagnon.
   - Interface (fichiers statiques, page de partage) : réseau d'abord, copie en cache pour s'ouvrir sans le PC.
   - Données (TASK-091) : seulement si la mère permet la copie à ce téléphone (marque posée par telephone_copie.js
     après un manifeste accepté) : chaque réponse GET /api/… vue est gardée; sans réseau, la dernière copie répond.
     La recherche hors ligne se fait dans le graphe gardé. Jamais : jumelage, /api/appareils, /api/lan, événements.
     Copie retirée par l'hôte ou appareil oublié : telephone_copie.js efface tout le cache de données. */
const CACHE = 's2b-interface-v2';
const DONNEES = 's2b-copie-v1';
const MARQUE = '/__s2b/copie-permise';
const DELAI = 6000;  // au-delà, le PC est considéré injoignable et la copie répond

self.addEventListener('install', () => { self.skipWaiting(); });
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((cles) => Promise.all(cles.filter((c) => c !== CACHE && c !== DONNEES).map((c) => caches.delete(c))))
    .then(() => self.clients.claim()));
});

function reseau(req, delai) {
  const ctl = new AbortController();
  const minuterie = setTimeout(() => ctl.abort(), delai);
  return fetch(req, { signal: ctl.signal }).finally(() => clearTimeout(minuterie));
}

const sansAccents = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

async function chercherHorsLigne(u) {
  const g = await caches.match('/api/graphe', { cacheName: DONNEES });
  if (!g) return null;
  const d = await g.json();
  const mots = sansAccents(u.searchParams.get('q')).split(/\s+/).filter((m) => m.length > 1);
  const n = Math.min(100, Number(u.searchParams.get('n')) || 30), cat = u.searchParams.get('categorie') || '';
  const res = [];
  for (const x of d.neurones || []) {
    if (cat && x.categorie !== cat) continue;
    const texte = sansAccents(`${x.titre} ${x.sous_categorie} ${x.resume}`);
    const score = mots.reduce((s, m) => s + (texte.includes(m) ? (sansAccents(x.titre).includes(m) ? 3 : 1) : 0), 0);
    if (score && mots.every((m) => texte.includes(m))) res.push([score, x]);
  }
  res.sort((a, b) => b[0] - a[0]);
  const resultats = res.slice(0, n).map(([, x]) => ({ chemin: x.id, categorie: x.categorie, resume: x.resume, extrait: x.titre }));
  return new Response(JSON.stringify({ resultats, lobes: [], hors_ligne: true }),
    { headers: { 'Content-Type': 'application/json', 'X-S2B-Copie': '1' } });
}

async function donnees(req, u) {
  const permise = await caches.match(MARQUE, { cacheName: DONNEES });
  if (!permise) return fetch(req);
  try {
    const r = await reseau(req, DELAI);
    if (r.ok) { const c = r.clone(); caches.open(DONNEES).then((k) => k.put(req, c)); }
    if (r.status === 409) return (await caches.match(req, { cacheName: DONNEES })) || r;  // l'ordinateur montre un autre cerveau : la copie d'ici répond
    return r;
  } catch (err) {
    if (u.pathname === '/api/chercher') { const s = await chercherHorsLigne(u); if (s) return s; }
    const garde = await caches.match(req, { cacheName: DONNEES });
    if (garde) return garde;
    throw err;
  }
}

self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (u.pathname.startsWith('/api/')) {
    if (/^\/api\/(evenements|lan\/|appareils)/.test(u.pathname)) return;  // toujours le réseau
    e.respondWith(donnees(e.request, u));
    return;
  }
  const statique = u.pathname.startsWith('/web/') || u.pathname === '/langue.js' || u.pathname === '/' || u.pathname === '/partager';
  if (!statique) return;  // jumelage, certificat : toujours le réseau
  // réseau d'abord (interface à jour), copie en cache pour un démarrage hors connexion au PC
  e.respondWith(reseau(e.request, DELAI).then((r) => {
    if (r.ok && r.type === 'basic') { const c = r.clone(); caches.open(CACHE).then((k) => k.put(e.request, c)); }
    if (r.status === 409) return caches.match(MARQUE, { cacheName: DONNEES }).then((ok) => (ok ? caches.match(e.request) : null)).then((c) => c || r);
    return r;
  }).catch(() => caches.match(e.request, { ignoreSearch: u.pathname === '/partager' })));
});
