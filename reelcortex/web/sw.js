/* Service worker du téléphone compagnon.
   - Interface (fichiers statiques, page de partage) : réseau d'abord, copie en cache pour s'ouvrir sans le PC.
   - Données (TASK-091) : seulement si la mère permet la copie à ce téléphone et que la personne a dit oui (marque posée par
     telephone_copie.js) : chaque réponse GET /api/… vue est gardée; sans réseau, la dernière copie répond.
     La recherche hors ligne lit le texte complet des fiches gardées (TASK-142), sinon les titres et les résumés du graphe.
     Jamais : jumelage, /api/appareils, /api/lan, événements.
     Copie retirée par l'hôte ou appareil oublié : telephone_copie.js efface tout le cache de données. */
const CACHE = 's2b-interface-v2';
const DONNEES = 's2b-copie-v1';
const MARQUE = '/__s2b/copie-permise';
const TEXTES = '/__s2b/textes';
const DELAI = 6000;  // au-delà, le PC est considéré injoignable et la copie répond
const DELAI_SEUL = 60000;  // rien en copie pour répondre à sa place : un ordinateur lent a le temps de finir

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

// même règle que `aplatir` dans telephone_copie.js : minuscules, sans accents, un espace entre les mots
const aplatir = (s) => ` ${String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/œ/g, 'oe').replace(/[^a-z0-9]+/g, ' ').trim()} `;

let memoire = { date: null, textes: null };  // le texte des fiches, relu seulement quand la copie change
async function textesGardes() {
  const r = await caches.match(TEXTES, { cacheName: DONNEES });
  if (!r) return {};
  const date = r.headers.get('X-S2B-Date');
  if (!memoire.textes || memoire.date !== date) memoire = { date, textes: await r.json().catch(() => ({})) };
  return memoire.textes;
}

async function chercherHorsLigne(u) {
  const g = await caches.match('/api/graphe', { cacheName: DONNEES });
  if (!g) return null;
  const d = await g.json(), textes = await textesGardes();
  // « poulets » trouve « poulet » : le mot cherché perd son s ou son x final, et suffit comme début de mot
  const mots = aplatir(u.searchParams.get('q')).trim().split(' ').filter((m) => m.length > 1).map((m) => ` ${m.length > 3 ? m.replace(/[sx]$/, '') : m}`);
  const n = Math.min(100, Number(u.searchParams.get('n')) || 30), cat = u.searchParams.get('categorie') || '';
  const res = [];
  if (mots.length) for (const x of d.neurones || []) {
    if (cat && x.categorie !== cat) continue;
    const titre = aplatir(x.titre), resume = aplatir(`${x.sous_categorie} ${x.resume}`), corps = textes[x.id] || '';
    let score = 0;
    for (const m of mots) { const s = titre.includes(m) ? 6 : resume.includes(m) ? 3 : corps.includes(m) ? 1 : 0; if (!s) { score = 0; break; } score += s; }
    if (score) res.push([score, x]);
  }
  res.sort((a, b) => b[0] - a[0]);
  const resultats = res.slice(0, n).map(([, x]) => ({ chemin: x.id, categorie: x.categorie, resume: x.resume, extrait: x.titre }));
  return new Response(JSON.stringify({ resultats, lobes: [], hors_ligne: true }),
    { headers: { 'Content-Type': 'application/json', 'X-S2B-Copie': '1' } });
}

async function donnees(req, u) {
  const permise = await caches.match(MARQUE, { cacheName: DONNEES });
  if (!permise) return fetch(req);
  const cherche = u.pathname === '/api/chercher';
  const garde = cherche ? null : await caches.match(req, { cacheName: DONNEES });
  try {
    const r = await reseau(req, garde || cherche ? DELAI : DELAI_SEUL);
    if (r.ok && !cherche) { const c = r.clone(); caches.open(DONNEES).then((k) => k.put(req, c)).catch(() => { /* plus de place : on lit quand même */ }); }
    if (r.status === 409 && garde) return garde;  // l'ordinateur montre un autre cerveau : la copie d'ici répond
    return r;
  } catch (err) {
    if (cherche) { const s = await chercherHorsLigne(u); if (s) return s; }
    if (garde) return garde;
    throw err;
  }
}

self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (e.request.headers.get('X-S2B-Direct')) return;  // telephone_copie.js range lui-même ce qu'il copie
  if (u.pathname.startsWith('/api/')) {
    if (/^\/api\/(evenements|lan\/|appareils)/.test(u.pathname)) return;  // toujours le réseau
    e.respondWith(donnees(e.request, u));
    return;
  }
  const statique = u.pathname.startsWith('/web/') || u.pathname === '/langue.js' || u.pathname === '/' || u.pathname === '/partager';
  if (!statique) return;  // jumelage, certificat, icône : toujours le réseau
  // réseau d'abord (interface à jour), copie en cache pour un démarrage hors connexion au PC
  e.respondWith(reseau(e.request, DELAI).then((r) => {
    if (r.ok && r.type === 'basic') { const c = r.clone(); caches.open(CACHE).then((k) => k.put(e.request, c)).catch(() => { /* plus de place */ }); }
    if (r.status === 409) return caches.match(MARQUE, { cacheName: DONNEES }).then((ok) => (ok ? caches.match(e.request) : null)).then((c) => c || r);
    return r;
  }).catch(async (err) => {
    const c = await caches.match(e.request, { ignoreSearch: u.pathname === '/partager' });
    if (c) return c;
    throw err;
  }));
});
