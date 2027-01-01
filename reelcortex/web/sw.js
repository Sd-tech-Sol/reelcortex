/* Service worker du téléphone compagnon.
   - Le téléphone lit TOUJOURS sa copie (TASK-148, OWNER : « sinon tu dépends toujours de l'ordinateur mère ») : elle répond tout de
     suite, et le PC est consulté derrière. S'il a du neuf, la copie est remplacée et la page ouverte se met à jour. Avant, chaque
     demande attendait le PC jusqu'à 6 secondes, même en mode avion (Tailscale reste allumé : le téléphone se croit en ligne).
   - Interface (fichiers statiques, page de partage) : même règle; une nouvelle version est prise au complet avant de remplacer l'ancienne.
   - Données (TASK-091) : seulement si la mère permet la copie à ce téléphone et que la personne a dit oui (marque posée par
     telephone_copie.js) : chaque réponse GET /api/… vue est gardée; sans réseau, la dernière copie répond.
     La recherche hors ligne lit le texte complet des fiches gardées (TASK-142), sinon les titres et les résumés du graphe.
     Jamais : jumelage, /api/appareils, /api/lan, événements.
     Copie retirée par l'hôte ou appareil oublié : telephone_copie.js efface tout le cache de données. */
const CACHE = 's2b-interface-v2';
const DONNEES = 's2b-copie-v1';
const MARQUE = '/__s2b/copie-permise';
const TEXTES = '/__s2b/textes';
const DELAI = 6000;  // sans copie pour répondre et le PC muet : on n'attend pas plus
const TARD = 10000;  // une réponse en retard est encore rangée; au-delà, la demande s'arrête (le navigateur n'en mène que six à la fois)
const ATTENTE = 1200;  // la recherche, et un téléphone sans copie : le PC a ce temps, puis ce qui est gardé ici répond
const SONDE = 800;  // le PC est-il là ? Une petite demande, pas plus longue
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

// ---- le PC est-il là ? Une seule question à la fois, pour toutes les demandes. Après un silence, plus personne n'attend :
// la question se repose toute seule derrière, et la page reçoit le neuf si le PC revient.
const INTERVALLE = 10000;  // après un silence, on ne redemande pas plus souvent
let vu = 0, muet = 0, sonde = null;
const la = () => { const retour = muet > 0; vu = Date.now(); muet = 0; if (retour) rattraper(); };  // n'importe quelle réponse dit qu'il est revenu
const silence = () => { vu = 0; muet = Date.now(); };
const frais = () => vu > 0 && Date.now() - vu < 1500;  // le PC vient tout juste de répondre : inutile de redemander s'il est là
function sonder() {
  if (sonde) return sonde;
  const debut = Date.now();
  const appel = reseau(new Request('/icone.svg', { cache: 'no-store' }), TARD)
    .then(() => { la(); return true; }, () => { silence(); return false; });
  const limite = new Promise((r) => { setTimeout(() => { if (vu < debut) silence(); r(vu >= debut); }, SONDE); });
  appel.finally(() => { sonde = null; });  // un réseau cellulaire lent finit par répondre : on ne redemande pas pendant ce temps
  sonde = Promise.race([appel, limite]);
  return sonde;
}
/** On sait déjà qu'il ne répond pas (et on le redemande derrière, de temps en temps). */
function absent() {
  if (navigator.onLine === false) return true;
  if (muet && Date.now() - muet > INTERVALLE) sonder();
  return !!muet;
}
const jamais = new Promise(() => {});
/** Se termine seulement si le PC ne dit rien : sert de limite à une vraie demande, sans jamais la retarder. */
const siMuet = () => (frais() ? jamais : sonder().then((ok) => (ok ? jamais : null)));
/** Le PC répond de nouveau : si le cerveau a changé depuis la copie affichée, les pages ouvertes le savent. */
let rattrape = 0;
async function rattraper() {
  if (Date.now() - rattrape < 5000) return;
  rattrape = Date.now();
  try {
    const k = await caches.open(DONNEES), avant = await k.match('/api/graphe'); if (!avant) return;
    const r = await reseau('/api/graphe', DELAI_SEUL); if (!r.ok) return;
    await comparer('/api/graphe', avant, r);
  } catch { /* au prochain retour */ }
}
const dire = async (quoi) => { (await self.clients.matchAll({ type: 'window' })).forEach((x) => x.postMessage(quoi)); };
/** Range ce que le PC envoie. La page n'est dérangée que si c'est vraiment différent. */
async function comparer(req, avant, r) {
  const c = r.clone(), [a, b] = await Promise.all([avant.text(), r.text()]);
  if (a === b) return;
  const u = new URL(typeof req === 'string' ? req : req.url, location.origin), k = await caches.open(DONNEES), ici = await k.match(req);
  if (ici && await ici.text() !== a) return;  // la copie a été refaite pendant ce temps : cette réponse en retard est plus vieille qu'elle
  if (u.pathname === '/api/graphe' && !(JSON.parse(b).neurones || []).length) return;  // disque débranché : la copie garde ses fiches
  await k.put(req, c);
  if (u.pathname === '/api/graphe') await dire({ s2b: 'graphe' });
  else if (u.pathname === '/api/fiche') await dire({ s2b: 'fiche', chemin: u.searchParams.get('chemin') });
}
/** La copie a déjà répondu : on demande au PC, derrière, s'il a mieux. Rien si on sait qu'il ne répond pas. */
function enFond(e, avant) {
  if (absent()) return;
  e.waitUntil((async () => {
    if (!frais() && !await sonder()) return;
    const r = await reseau(e.request, DELAI_SEUL); la();
    if (r.ok) await comparer(e.request, avant, r);
  })().catch(() => {}));
}
/** La réponse du PC si elle vient vite, sinon la copie. `arrive` range ce que le PC envoie, même en retard. */
async function viteOuCopie(e, req, copie, arrive) {
  if (absent()) return copie;
  const appel = reseau(req, TARD).then((r) => { la(); return arrive(r); }).catch(() => { silence(); return null; });
  e.waitUntil(appel);  // même en retard, ce que le PC envoie est rangé
  const r = await Promise.race([appel, siMuet(), new Promise((f) => { setTimeout(f, ATTENTE, null); })]);
  if (!r && !muet) vu = 0;  // trop long : la prochaine demande repose la question au lieu d'attendre encore
  return r || copie;
}
/** Rien en copie : on demande au PC, longtemps s'il est là, moins s'il ne dit rien. */
function seulement(req) {
  const ctl = new AbortController(); let minuterie = 0, fini = false;
  const limite = (ms) => { clearTimeout(minuterie); if (!fini) minuterie = setTimeout(() => ctl.abort(), ms); };
  limite(absent() ? DELAI : DELAI_SEUL);
  siMuet().then(() => limite(DELAI));
  return fetch(req, { signal: ctl.signal }).then((r) => { la(); return r; }, (err) => { silence(); throw err; }).finally(() => { fini = true; clearTimeout(minuterie); });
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

async function donnees(e, u) {
  const req = e.request;
  const permise = await caches.match(MARQUE, { cacheName: DONNEES });
  if (!permise) return fetch(req);
  const ranger = (r) => { const c = r.clone(); caches.open(DONNEES).then(async (k) => { if (!await k.match(req)) await k.put(req, c); }).catch(() => { /* plus de place : on lit quand même */ }); return r; };
  if (u.pathname === '/api/chercher') {
    const r = absent() ? null : await Promise.race([reseau(req, DELAI).then((x) => { la(); return x; }).catch(() => { silence(); return null; }), siMuet()]);
    return r || await chercherHorsLigne(u) || fetch(req);
  }
  const garde = await caches.match(req, { cacheName: DONNEES });
  if (!garde) return seulement(req).then((r) => (r.ok ? ranger(r) : r));
  if (u.pathname !== '/api/image') enFond(e, garde.clone());  // une image qui change est reprise par la mise à jour de la copie (telephone_copie.js)
  return garde;
}

// une nouvelle version de ReelCortex : tous ses fichiers d'abord, la page ensuite. Sinon, sans réseau, elle s'ouvrirait à moitié
async function nouvellePage(k, req, r) {
  const c = r.clone(), texte = await r.text(), avant = await k.match(req);
  if (avant && await avant.text() === texte) return;
  for (const f of new Set(texte.match(/\/web\/[\w./-]+\?v=[\w.-]+/g) || [])) {
    if (await k.match(f)) continue;
    const x = await reseau(f, DELAI_SEUL); if (!x.ok) return;
    await k.put(f, x);
  }
  await k.put(req, c);
}
async function facade(e, u) {
  // redemandée en propre : une page ouverte par un lien d'une autre application arriverait sans le témoin (« pas encore jumelé »)
  const req = e.request.mode === 'navigate' ? new Request(u.pathname + u.search, { credentials: 'same-origin' }) : e.request, k = await caches.open(CACHE), page = u.pathname === '/';
  const garde = await k.match(req, { ignoreSearch: u.pathname === '/partager' }) || (page ? await k.match('/') : null);
  if (garde && u.pathname.startsWith('/web/') && u.search.startsWith('?v=')) return garde;  // une adresse versionnée ne change jamais de contenu
  const ranger = (r) => { if (r.ok && r.type === 'basic') { const c = r.clone(); k.put(req, c).catch(() => { /* plus de place */ }); } return r; };
  if (!garde) return seulement(req).then(ranger);
  if (!await caches.match(MARQUE, { cacheName: DONNEES })) return viteOuCopie(e, req, garde, ranger);  // pas de copie ici : le PC d'abord (accès retiré, nouvelle version…)
  if (!absent()) e.waitUntil((async () => {
    if (!frais() && !await sonder()) return;
    const r = await reseau(req, DELAI_SEUL); la();
    if (r.ok && r.type === 'basic') await (page ? nouvellePage(k, '/', r) : k.put(req, r));
  })().catch(() => {}));
  return garde;
}

self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (e.request.headers.get('X-S2B-Direct')) return;  // telephone_copie.js range lui-même ce qu'il copie
  if (u.pathname.startsWith('/api/')) {
    if (/^\/api\/(evenements|lan\/|appareils)/.test(u.pathname)) return;  // toujours le réseau
    e.respondWith(donnees(e, u));
    return;
  }
  const statique = u.pathname.startsWith('/web/') || u.pathname === '/langue.js' || u.pathname === '/' || u.pathname === '/partager';
  if (!statique) return;  // jumelage, certificat, icône : toujours le réseau
  e.respondWith(facade(e, u));
});
