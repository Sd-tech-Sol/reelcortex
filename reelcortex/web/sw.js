/* Service worker du téléphone compagnon : garde SEULEMENT l'interface (fichiers statiques) pour qu'elle s'ouvre vite.
   Jamais les données (/api/…) : les fiches restent sur le PC et ne sont pas copiées dans le téléphone. */
const CACHE = 's2b-interface-v1';
self.addEventListener('install', (e) => { self.skipWaiting(); });
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((cles) => Promise.all(cles.filter((c) => c !== CACHE).map((c) => caches.delete(c))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const statique = u.pathname.startsWith('/web/') || u.pathname === '/langue.js' || u.pathname === '/';
  if (!statique) return;  // API, partage, jumelage : toujours le réseau
  // réseau d'abord (interface à jour), copie en cache pour un démarrage hors connexion au PC
  e.respondWith(fetch(e.request).then((r) => {
    if (r.ok && r.type === 'basic') { const c = r.clone(); caches.open(CACHE).then((k) => k.put(e.request, c)); }
    return r;
  }).catch(() => caches.match(e.request)));
});
