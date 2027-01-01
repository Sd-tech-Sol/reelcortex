/* Copie hors ligne du téléphone compagnon (TASK-091, refaite par TASK-142). Seulement en mode distant (page servie par la mère).
 * - Rien n'est copié sans un oui : le téléphone demande d'abord la taille à la mère, la montre, et attend le choix
 *   (« une image par fiche » ou « toutes les images »).
 * - Le graphe, chaque fiche, son texte (pour la recherche) et les images choisies vont dans le cache « s2b-copie-v1 »; sw.js
 *   répond avec cette copie quand la mère est injoignable. Mise à jour : seulement les fichiers changés (date et taille).
 * - Copie refusée par la mère (403) ou téléphone oublié (401) : la copie est effacée.
 * - Un Android ou un iPhone qui ne reconnaît pas le certificat de l'ordinateur refuse sw.js : la copie se ferait, mais ne
 *   s'ouvrirait jamais sans réseau (OWNER, 2026-12-31). On le vérifie d'abord (TASK-146), et on montre l'étape qui manque :
 *   un bouton vers l'adresse reconnue de l'ordinateur s'il en a préparé une (TASK-147), sinon comment la préparer.
 * - Liens envoyés hors ligne : gardés ici (localStorage, 200 au plus) et envoyés au retour de la mère.
 * - Pastille en haut : elle dit l'état vrai (« Pas de copie », « Copie 43 % », « Copie », « Hors ligne »); un clic ouvre le panneau.
 */
(() => {
  'use strict';
  const distant = document.documentElement.hasAttribute('data-distant');
  const DONNEES = 's2b-copie-v1', INTERFACE = 's2b-interface-v2';
  const MARQUE = '/__s2b/copie-permise', TEXTES = '/__s2b/textes';
  const CLE_SHA = 's2b-copie-sha', CLE_DATE = 's2b-copie-date', CLE_ATTENTE = 's2b-liens-attente', CLE_NON = 's2b-copie-non';
  const CLE_CHOIX = 's2b-copie-choix', CLE_RESTE = 's2b-copie-reste', CLE_POSEE = 's2b-copie-demandee', CLE_FACE = 's2b-copie-interface', CLE_TAILLE = 's2b-copie-taille', CLE_SORTE = 's2b-copie-sorte', CLE_VERIF = 's2b-copie-verif';
  const MAX_ATTENTE = 200, PAR_LOT = 3, PAR_LOT_VOULU = 6, PERIODE = 10 * 60 * 1000, DELAI = 8000;
  const DELAI_LISTE = 180000;  // la liste de milliers de fichiers peut être longue à faire sur un vieil ordinateur : on attend
  const FIXES = ['/api/graphe', '/api/info', '/api/apparence', '/api/mondes', '/api/evolution'];
  // l'Atlas charge ces fichiers seulement quand on descend au sol : pris d'avance, ils marchent aussi sans réseau
  const ATLAS = ['atlas_diorama.js', 'atlas_diorama_logiciel.js', 'atlas_ingredients.js', 'atlas_paysages.js', 'atlas_decors.js', 'atlas_visite.js',
    'atlas-sport-athlete.webp', 'atlas-sport-gear.webp', 'atlas-sport-track.webp'].map((f) => `/web/${f}`);
  const FACE = 7e6;  // l'application elle-même, gardée avec les fiches
  const PETIT = 5e6;  // au-delà, une mise à jour automatique attend de ne plus être sur le réseau cellulaire
  const $ = (s) => document.querySelector(s);
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const toast = (t, c) => (window.S2B ? window.S2B.toast(t, c) : null);
  const VERT = '#5dd39e', ROUGE = '#ef5b5b';
  const lireJSON = (cle, defaut) => { try { return JSON.parse(localStorage.getItem(cle)) ?? defaut; } catch { return defaut; } };
  const ecrire = (cle, v) => { try { localStorage.setItem(cle, JSON.stringify(v)); return true; } catch { return false; /* stockage plein ou refusé */ } };

  // phase : null | 'liste' (on demande la taille) | 'copie'
  // confiance : true (le téléphone accepte sw.js), false (certificat non reconnu), null (pas encore su)
  // adresse : celle que ce téléphone reconnaîtrait, annoncée par l'ordinateur ('' : aucune)
  const etat = { confiance: null, adresse: '', enCours: false, phase: null, enLigne: null, nombre: 0, erreur: '', permise: null, faites: 0, total: 0, plan: null, stop: false };
  /** 'leger', 'tout', 'non' ou null (jamais demandé). Une copie faite avant TASK-142 garde ce qu'elle avait. */
  function choix() {
    const c = lireJSON(CLE_CHOIX, null); if (c) return c;
    if (lireJSON(CLE_NON, false)) return 'non';
    return lireJSON(CLE_DATE, null) ? 'leger' : null;
  }
  const complete = () => !!lireJSON(CLE_DATE, null) && !lireJSON(CLE_RESTE, 0);

  function avecDelai(url, options, delai = DELAI) {
    const ctl = new AbortController();
    const m = setTimeout(() => ctl.abort(), delai);
    return fetch(url, { cache: 'no-store', credentials: 'same-origin', ...options, signal: ctl.signal }).finally(() => clearTimeout(m));
  }
  // erreur réseau (mère injoignable) ≠ refus du serveur
  const injoignable = (err) => err && (err.name === 'AbortError' || err.name === 'TypeError');
  const pleine = (err) => err && (err.name === 'QuotaExceededError' || /quota/i.test(String(err.message)));
  const cellulaire = () => { const c = navigator.connection; return !!c && (c.type === 'cellular' || c.saveData === true); };
  // même règle que dans sw.js : minuscules, sans accents, un espace entre les mots
  const aplatir = (s) => ` ${String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/œ/g, 'oe').replace(/[^a-z0-9]+/g, ' ').trim()} `;
  const texteDe = (d) => { const e = (d && d.entete) || {}; return aplatir([e.titre, e.resume, e.mots_cles, e.aliases, e.tags, e.questions, d && d.markdown].flat().join(' ')); };
  function taille(o) {
    const n = (v, u) => `${v.toLocaleString(document.documentElement.lang || 'fr', { maximumFractionDigits: v < 10 ? 1 : 0 })} ${u}`;
    return o >= 1e9 ? n(o / 1e9, _t('Go')) : o >= 1e6 ? n(o / 1e6, _t('Mo')) : n(Math.max(1, o / 1e3), _t('ko'));
  }

  // ---------------------------------------------------------------- le téléphone fait-il confiance à l'ordinateur ?
  async function verifierConfiance() {
    const sw = navigator.serviceWorker;
    if (!sw) { etat.confiance = false; return false; }  // navigateur sans ce qu'il faut (page privée de Firefox…)
    const actif = async () => { const r = await sw.getRegistration('/').catch(() => null); return !!(r && r.active); };
    try {
      await sw.register('/sw.js', { scope: '/' });
      for (let i = 0; i < 40 && !await actif(); i++) await pause(250);
      if (await actif()) etat.confiance = true;
    } catch (err) {
      if (await actif()) etat.confiance = true;  // déjà installé; l'ordinateur est seulement loin
      else if (err && err.name === 'SecurityError') etat.confiance = false;
    }
    if (etat.confiance === false) await chercherAdresse();
    majPastille(); return etat.confiance;
  }
  async function chercherAdresse() {
    try { const r = await avecDelai('/api/info'); if (r.ok) etat.adresse = (await r.json()).adresse_sure || ''; } catch { /* l'ordinateur est loin : on garde ce qu'on sait */ }
  }
  let bloquee = false;  // cette page date d'avant la nouvelle adresse : elle n'a pas le droit de la vérifier, on l'ouvre sans vérifier
  addEventListener('securitypolicyviolation', () => { bloquee = true; });
  /** Mène ce téléphone à l'adresse reconnue, avec le même accès et les mêmes préférences. → '' ou ce qui empêche. */
  async function passer(quandMeme) {
    if (!quandMeme) {
      try { await avecDelai(`${etat.adresse}/icone.svg`, { mode: 'no-cors', credentials: 'omit' }); }
      catch { await pause(50); if (!bloquee) return _t('La nouvelle adresse ne répond pas. Ouvre l’application Tailscale sur ce téléphone, allume-la, puis réessaie.'); }
    }
    try {
      await viderAttente();
      const r = await avecDelai('/api/passage', { method: 'POST', headers: { 'X-S2B': '1' } }), d = await r.json().catch(() => ({}));
      if (!r.ok) return d.detail || String(r.status);
      const prefs = {};
      for (let i = 0; i < localStorage.length; i++) { const c = localStorage.key(i), v = localStorage.getItem(c); if (c.startsWith('s2b-') && !c.startsWith('s2b-copie') && c !== CLE_ATTENTE && v.length < 2000) prefs[c] = v; }
      await effacerCopie();  // celle-ci ne se rouvrirait jamais sans réseau; la personne l'a lu avant de toucher le bouton
      location.href = `${d.lien}&prefs=${encodeURIComponent(JSON.stringify(prefs))}`;
      return '';
    } catch { return _t('Ton ordinateur ne répond pas. Réessaie dans un moment.'); }
  }

  // ---------------------------------------------------------------- liens en attente
  const attente = () => lireJSON(CLE_ATTENTE, []);
  function mettreEnAttente(texte) {
    const l = attente();
    if (l.length >= MAX_ATTENTE) throw new Error(_t('Déjà {0} liens en attente sur ce téléphone : rien n’a été ajouté. Rapproche-toi de l’appareil principal pour les envoyer.', l.length));
    l.push({ texte, date: new Date().toISOString() });
    if (!ecrire(CLE_ATTENTE, l)) throw new Error(_t('Ce téléphone n’a pas pu garder le lien (mémoire pleine ou refusée).'));
    majPastille();
  }
  async function posterLien(texte) {
    const r = await avecDelai('/api/apprendre', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-S2B': '1' }, body: JSON.stringify({ texte }) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) { const e = new Error(d.detail || String(r.status)); e.refus = r.status < 500 && ![401, 408, 409, 429].includes(r.status); e.plusTard = !e.refus; throw e; }
    return d;
  }
  /** Envoie un lien à la mère; injoignable : le garde. → {ajoutes} ou {attente: true}. */
  async function envoyerLien(texte) {
    try { const d = await posterLien(texte); etat.enLigne = true; return d; }
    catch (err) {  // panne passagère ou accès en pause : gardé; refus net : dit tout de suite
      if (err.refus || !(err.plusTard || injoignable(err))) throw err;
      if (!err.plusTard) etat.enLigne = false;
      mettreEnAttente(texte); return { attente: true };
    }
  }
  async function viderAttente() {
    const l = attente(); if (!l.length) return 0;
    let envoyes = 0, stop = false; const partis = new Set();
    for (const x of l) {
      if (x.refus || stop) continue;
      try { await posterLien(x.texte); envoyes += 1; partis.add(x.date + x.texte); }
      catch (err) { if (err.refus) x.refus = err.message; else stop = true; }  // un refus ne bloque pas les autres et reste visible
    }
    const refus = new Map(l.filter((x) => x.refus).map((x) => [x.date + x.texte, x.refus]));
    // relu maintenant : un lien ajouté pendant l'envoi n'est pas perdu
    ecrire(CLE_ATTENTE, attente().filter((x) => !partis.has(x.date + x.texte)).map((x) => (refus.has(x.date + x.texte) ? { ...x, refus: refus.get(x.date + x.texte) } : x)));
    majPastille();
    if (envoyes) toast(_t('{0} lien(s) en attente envoyé(s) à l’appareil principal', envoyes), VERT);
    return envoyes;
  }

  // ---------------------------------------------------------------- copie
  async function effacerCopie() {
    try { await caches.delete(DONNEES); } catch { /* */ }
    try { [CLE_SHA, CLE_DATE, CLE_RESTE, CLE_TAILLE, CLE_SORTE, CLE_VERIF].forEach((c) => localStorage.removeItem(c)); } catch { /* */ }
    etat.nombre = 0; majPastille();
  }
  async function garder(cache, url, lire) {
    const r = await avecDelai(url, { headers: { 'X-S2B-Direct': '1' } }, 60000);  // sans passer par sw.js : sinon, un ordinateur lent ferait garder l'ancienne version comme si c'était la neuve
    if (!r.ok) throw new Error(String(r.status));
    const c = lire ? r.clone() : null;
    await cache.put(url, r);
    return c ? c.json() : null;
  }
  // une mise à jour automatique laisse passer la personne : rien ne part tant qu'elle touche l'écran
  let dernierGeste = 0;
  ['pointerdown', 'pointermove', 'touchmove', 'scroll', 'input'].forEach((t) => addEventListener(t, () => { dernierGeste = Date.now(); }, { passive: true, capture: true }));
  const pause = (ms) => new Promise((r) => { setTimeout(r, ms); });
  async function placeLibre() {
    while (Date.now() - dernierGeste < 1500) await pause(400);
    await new Promise((r) => { if (window.requestIdleCallback) requestIdleCallback(r, { timeout: 1200 }); else setTimeout(r, 30); });
  }
  /** → { ko, plein } ; s'arrête si la personne le demande, si la place manque ou si la mère ne répond plus. */
  async function parLots(taches, voulu, avance) {
    let i = 0, ko = 0, desuite = 0, plein = false, coupe = false;
    async function ouvrier() {
      while (i < taches.length && !plein && !coupe && !etat.stop) {
        const t = taches[i++]; if (!voulu) await placeLibre();
        try { await t(); desuite = 0; etat.faites += 1; if (etat.faites % 25 === 0) avance(); }
        catch (err) { ko += 1; desuite += 1; if (pleine(err)) plein = true; else if (desuite >= 8) coupe = true; }
      }
    }
    await Promise.all(Array.from({ length: voulu ? PAR_LOT_VOULU : PAR_LOT }, ouvrier));
    return { ko: ko + (taches.length - Math.min(i, taches.length)), plein, coupe };
  }

  const adresse = (f) => (f.chemin.endsWith('.md') ? `/api/fiche?chemin=${encodeURIComponent(f.chemin)}` : `/api/image?chemin=${encodeURIComponent(f.chemin)}`);
  // ce que la copie pèse une fois rangée : une fiche est gardée avec son texte de recherche, et chaque fichier a un petit emballage
  const poids = (f) => (f.chemin.endsWith('.md') ? f.taille * 2.4 : f.taille) + 1200;
  function planifier(fichiers) {
    const md = fichiers.filter((f) => f.chemin.endsWith('.md')), img = fichiers.filter((f) => !f.chemin.endsWith('.md'));
    const un = img.filter((f) => f.apercu), somme = (l) => l.reduce((s, f) => s + poids(f), 0);
    return { fiches: md.length, leger: { liste: [...md, ...un], octets: FACE + somme(md) + somme(un), images: un.length },
      tout: { liste: [...md, ...un, ...img.filter((f) => !f.apercu)], octets: FACE + somme(md) + somme(img), images: img.length } };
  }

  /** Demande à la mère ce qu'il y a à copier. → le plan, ou null (injoignable, refus…). Ne copie rien. */
  async function interroger(manuel) {
    try {
      if (navigator.onLine === false) throw new TypeError('hors ligne');
      const signe = await avecDelai('/icone.svg');  // la mère est-elle là ? Réponse immédiate; la liste, elle, peut prendre du temps
      if (!signe.ok && signe.status !== 401) throw new TypeError(String(signe.status));
      etat.enLigne = true; majPastille();
      await viderAttente();  // les liens d'abord : ils partent même si ce téléphone ne garde pas de copie
      const r = await avecDelai('/api/lan/manifeste?leger=1', {}, DELAI_LISTE);
      const retiree = r.status === 403 && r.headers.get('X-S2B-Copie') === 'non';  // un autre 403 (accès par Internet fermé) ne retire rien
      if (r.status === 409 || (r.status === 403 && !retiree)) {  // l'ordinateur montre un autre cerveau : la copie d'ici reste, sans rien mélanger
        const d = await r.json().catch(() => ({}));
        etat.permise = null; etat.erreur = d.detail || String(r.status);
        if (manuel) toast(etat.erreur, ROUGE);
        return null;
      }
      if (r.status === 401 || retiree) {  // oublié par la mère, ou copie retirée : rien ne reste ici
        await effacerCopie(); etat.plan = null; etat.permise = r.status !== 403; etat.erreur = r.status === 403 ? _t('Ton ordinateur ne permet pas de copie sur ce téléphone. Pour la permettre, sur l’ordinateur : Réglages › Appareils › Modifier l’accès › « Peut garder une copie de mes fiches ».') : '';
        return null;
      }
      if (!r.ok) throw new Error(String(r.status));
      const d = await r.json(), illisibles = d.illisibles || [];
      if (illisibles.includes('.') && gardee()) {  // disque débranché, dossier refusé : ce n'est pas un cerveau vidé
        etat.erreur = _t('Ton ordinateur n’arrive pas à ouvrir ses fiches en ce moment. Ce téléphone garde toutes les siennes.');
        if (manuel) toast(etat.erreur, ROUGE);
        return null;
      }
      etat.plan = planifier(d.fichiers || []); etat.plan.illisibles = illisibles;
      etat.erreur = ''; etat.permise = true;
      return etat.plan;
    } catch (err) {
      etat.enLigne = false; etat.erreur = injoignable(err) ? '' : err.message;
      if (manuel) toast(complete() ? _t('Appareil principal injoignable : la copie de ce téléphone reste lisible.') : _t('Ton ordinateur ne répond pas. La copie se fera quand il sera joignable.'), ROUGE);
      return null;
    }
  }

  /** L'interface elle-même : sans elle, rien ne s'ouvre sans réseau. Refaite seulement quand la version change. */
  async function garderInterface(avance) {
    const iface = await caches.open(INTERFACE), ici = location.origin;
    const page = [...document.querySelectorAll('script[src^="/web/"], link[rel="stylesheet"][href]')].map((n) => n.src || n.href);
    const vues = [...page, ...[...document.querySelectorAll('link[rel~="icon"][href]')].map((n) => n.href), ...performance.getEntriesByType('resource').map((e) => e.name)].map((u) => { try { return new URL(u, ici); } catch { return null; } })
      .filter((u) => u && u.origin === ici && (u.pathname.startsWith('/web/') || u.pathname === '/langue.js')).map((u) => u.pathname + u.search);
    // la version se lit dans la page elle-même : ce qui se charge plus tard (le cerveau, l'Atlas) ne doit pas faire croire à une nouvelle version
    const signe = page.filter((u) => u.includes('?v=')).map((u) => u.slice(ici.length)).sort().join('|'), nouvelle = lireJSON(CLE_FACE, '') !== signe;
    let manque = 0; const aPrendre = [];
    for (const u of new Set(['/', '/partager', '/web/appareils_partage.js', '/web/style.css', ...ATLAS, ...vues])) {
      if ((!nouvelle || u.includes('?v=')) && await iface.match(u)) continue;  // une adresse versionnée ne change jamais de contenu
      aPrendre.push(u);
    }
    avance(aPrendre.length, 0);
    for (const u of aPrendre) { await garder(iface, u).catch((err) => { if (pleine(err)) throw err; manque += 1; }); avance(0, 1); }
    if (!manque) {
      ecrire(CLE_FACE, signe);
      if (nouvelle) for (const q of await iface.keys()) {  // les versions d'avant ne servent plus à rien
        const u = new URL(q.url); if (u.search.startsWith('?v=') && vues.some((v) => v.startsWith(`${u.pathname}?v=`) && v !== u.pathname + u.search)) await iface.delete(q);
      }
    }
  }

  let veilleur = null;
  async function resterAllume(oui) {  // l'écran qui s'éteint arrêterait la copie; seulement pendant une copie demandée
    try {
      if (oui && navigator.wakeLock && document.visibilityState === 'visible') veilleur = await navigator.wakeLock.request('screen');
      else if (!oui && veilleur) { await veilleur.release(); veilleur = null; }
    } catch { veilleur = null; }
  }

  async function copier(plan, sorte, voulu) {
    const cache = await caches.open(DONNEES), liste = plan[sorte].liste;
    const avant = lireJSON(CLE_SHA, {}), apres = {}, taches = [];
    const garde = await cache.match(TEXTES), textes = garde ? await garde.json().catch(() => ({})) : {};
    const presentes = new Set((await cache.keys()).map((q) => { const u = new URL(q.url); return u.pathname + u.search; }));
    // un dossier que l'ordinateur n'arrive pas à ouvrir : ce qu'on en a déjà reste (TASK-151)
    const illisibles = plan.illisibles || [], intouchable = (c) => illisibles.some((x) => `${c}/`.startsWith(`${x}/`));
    Object.keys(avant).forEach((c) => { if (intouchable(c) && presentes.has(adresse({ chemin: c }))) apres[c] = avant[c]; });
    // la taille, la date et, pour une fiche, le contenu; une copie d'avant la 0.11.36 n'a pas encore le contenu
    const version = (f) => (f.empreinte ? `${f.version} ${f.empreinte}` : f.version), pareille = (f) => [f.version, version(f)].includes(avant[f.chemin]);
    let octets = 0, perimes = false;
    for (const f of liste) {
      const url = adresse(f), md = f.chemin.endsWith('.md'), ici = presentes.has(url);  // vérifié pour vrai : le téléphone peut avoir fait le ménage
      if (ici && avant[f.chemin]) apres[f.chemin] = avant[f.chemin];  // l'ancienne version reste tant que la neuve n'est pas là
      if (ici && pareille(f)) { apres[f.chemin] = version(f); if (md && !textes[f.chemin]) { const r = await cache.match(url); textes[f.chemin] = texteDe(await r.json().catch(() => null)); } continue; }
      octets += poids(f);
      if (textes[f.chemin]) { delete textes[f.chemin]; perimes = true; }
      taches.push(async () => { const d = await garder(cache, url, md); if (md) textes[f.chemin] = texteDe(d); apres[f.chemin] = version(f); });
    }
    if (!voulu && octets > PETIT && cellulaire()) { etat.erreur = _t('{0} à mettre à jour : la copie attend le Wi-Fi.', taille(octets)); return; }
    // rien de neuf : on rafraîchit le cerveau sans refaire croire à une copie
    const neuf = taches.length > 0 || !complete() || lireJSON(CLE_SORTE, sorte) !== sorte;
    etat.total = taches.length; etat.faites = 0; etat.stop = false; if (neuf) etat.phase = 'copie'; majPastille();
    await cache.put(MARQUE, new Response('1'));
    const ranger = (date) => cache.put(TEXTES, new Response(JSON.stringify(textes), { headers: { 'Content-Type': 'application/json', 'X-S2B-Date': date } }));
    if (perimes) await ranger(`${Date.now()}`);  // l'ancien texte part avant l'ancienne fiche : arrêtée au milieu, la recherche n'en garde rien
    if (!illisibles.length || !await cache.match('/api/graphe')) await garder(cache, '/api/graphe');
    await Promise.all(FIXES.slice(1).map((u) => garder(cache, u).catch(() => {})));
    await garderInterface((de, fait) => { if (de) etat.phase = 'copie'; etat.total += de; etat.faites += fait; majPastille(); });  // compté aussi : la barre avance dès le début
    const dejaPris = etat.faites;
    const g = await (await cache.match('/api/graphe')).json();
    const mondes = new Set((g.regions || []).map((r) => `/api/monde?categorie=${encodeURIComponent(r.nom)}`));
    for (const u of mondes) if (!presentes.has(u) || neuf) taches.push(() => garder(cache, u));
    // ce qui n'est plus permis, plus voulu ou n'existe plus sur l'appareil principal disparaît d'ici, même une image vue une seule fois
    // (une image vue reste; sauf si la personne vient de passer de « toutes les images » à « une par fiche » : elle veut la place)
    const moins = sorte === 'leger' && lireJSON(CLE_SORTE, '') === 'tout';
    const permis = new Set((moins ? liste : plan.tout.liste).map(adresse));
    for (const url of presentes) {
      if (url.startsWith('/__s2b/') || permis.has(url) || mondes.has(url) || FIXES.includes(url)) continue;
      if (illisibles.length && intouchable(new URL(url, location.origin).searchParams.get('chemin') || '')) continue;
      await cache.delete(url);
    }
    const chemins = new Set(liste.map((f) => f.chemin));
    Object.keys(textes).forEach((c) => { if (!chemins.has(c) && !intouchable(c)) delete textes[c]; });

    etat.total = dejaPris + taches.length; ecrire(CLE_RESTE, taches.length); majPastille();
    const noter = () => { ecrire(CLE_SHA, apres); ecrire(CLE_RESTE, etat.total - etat.faites); majPastille(); };  // fermer l'appli au milieu ne fait pas tout recommencer
    const { ko, plein } = await parLots(taches, voulu, noter);
    noter();
    const date = new Date().toISOString();
    try { await ranger(date); } catch { /* plus de place : la recherche lira les titres et les résumés */ }
    ecrire(CLE_RESTE, ko); ecrire(CLE_SORTE, sorte); if (Object.keys(apres).length && (neuf || !lireJSON(CLE_DATE, null))) ecrire(CLE_DATE, date);
    if (!ko && !etat.stop && !illisibles.length) ecrire(CLE_VERIF, date);
    ecrire(CLE_TAILLE, Math.round(liste.reduce((s, f) => s + (apres[f.chemin] ? poids(f) : 0), FACE)));
    etat.nombre = Object.keys(apres).filter((c) => c.endsWith('.md')).length;
    if (plein) { etat.erreur = _t('Plus assez de place sur ce téléphone. La copie s’est arrêtée; les {0} fiches déjà gardées restent lisibles.', etat.nombre); toast(etat.erreur, ROUGE); }
    else if (etat.stop) etat.erreur = '';
    else if (ko) { etat.erreur = _t('Copie incomplète : {0} élément(s) à reprendre. Les versions déjà gardées restent lisibles.', ko); if (voulu) toast(etat.erreur, ROUGE); }
    else if (illisibles.length) etat.erreur = _t('Ton ordinateur n’arrive pas à ouvrir {0} dossier(s) en ce moment. Ce téléphone garde ce qu’il en a déjà.', illisibles.length);
    else if (neuf && (voulu || taches.length > 3) && !($('#copie-telephone') && !$('#copie-telephone').hidden)) toast(_t('Copie complète : {0} fiche(s) sur ce téléphone', etat.nombre), VERT);
  }

  /** Une ronde : demander la liste, puis copier si la personne a déjà dit oui. `voulu` : elle vient de le demander. */
  async function synchroniser(voulu) {
    if (!distant || !('caches' in window) || etat.enCours) return;
    etat.enCours = true; etat.phase = 'liste'; majPastille();
    try {
      const plan = await interroger(voulu); if (!plan) return;  // redemandé chaque fois : le droit de copier a pu être retiré depuis
      const c = choix();
      if (c !== 'leger' && c !== 'tout') { if (c === null) proposer(plan); return; }
      if (await verifierConfiance() === false) { if (gardee()) proposer(plan); return; }  // la copie ne s'ouvrirait pas : l'étape qui manque d'abord
      if (voulu) await resterAllume(true);
      await copier(plan, c, voulu);
    } catch (err) {
      etat.erreur = pleine(err) ? _t('Plus assez de place sur ce téléphone. La copie s’est arrêtée; les {0} fiches déjà gardées restent lisibles.', etat.nombre)
        : _t('La copie s’est arrêtée. Elle reprendra où elle était.');
    } finally { etat.enCours = false; etat.phase = null; await resterAllume(false); majPastille(); }
  }

  // ---------------------------------------------------------------- pastille, invitation et panneau
  function dateCourte(iso) {
    try { return new Date(iso).toLocaleString(document.documentElement.lang || 'fr', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }); } catch { return iso; }
  }
  const pourcent = () => (etat.total ? Math.min(99, Math.floor(100 * etat.faites / etat.total)) : 0);
  const gardee = () => !!lireJSON(CLE_DATE, null) || etat.nombre > 0;
  function texteEtat() {
    const n = attente().length;
    const fin = n ? ` · ${_t('{0} lien(s) en attente', n)}` : '';
    if (etat.phase === 'copie') return _t('Copie en cours : {0} %', pourcent());
    const date = lireJSON(CLE_DATE, null);
    if (etat.enLigne === false) return (gardee() ? _t('Hors ligne · copie du {0}', dateCourte(date)) : _t('Hors ligne, et aucune copie sur ce téléphone')) + fin;
    if (etat.permise === false) return _t('Copie non permise') + fin;
    if (etat.confiance === false && choix() && choix() !== 'non') return _t('Il manque une étape pour lire tes fiches sans réseau') + fin;
    if (!gardee()) return _t('Pas de copie sur ce téléphone') + fin;
    return (complete() ? _t('Copie · {0} fiches', etat.nombre) : _t('Copie incomplète · {0} fiches', etat.nombre)) + fin;
  }
  function texteCourt() {  // la barre du téléphone est étroite : l'essentiel, le détail est dans le panneau
    const n = attente().length;
    if (etat.phase === 'copie') return _t('Copie {0} %', pourcent());
    if (etat.enLigne === false) return n ? _t('Hors ligne · {0}', n) : _t('Hors ligne');
    if (n) return _t('{0} en attente', n);
    if (etat.confiance === false && choix() && choix() !== 'non') return _t('À terminer');
    return !gardee() ? _t('Pas de copie') : complete() ? _t('Copie') : _t('Incomplète');
  }
  function majPastille() {
    const p = $('#pastille-telephone');
    if (p) {
      p.classList.toggle('hors-ligne', etat.enLigne === false || (gardee() && !complete() && etat.phase !== 'copie') || (etat.confiance === false && gardee()));
      p.classList.toggle('sans-copie', etat.enLigne !== false && !gardee());
      p.classList.toggle('travaille', etat.phase === 'copie');
      const texte = matchMedia('(max-width: 700px)').matches ? texteCourt() : texteEtat(), s = p.querySelector('span');
      if (s.textContent !== texte) s.textContent = texte;
      p.title = etat.erreur || texteEtat();
      p.setAttribute('aria-label', `${_t('Copie de ce téléphone')} : ${texteEtat()}`);  // l'état se lit aussi à voix haute, même quand il ne reste que le point
    }
    const f = $('#copie-telephone'); if (f && !f.hidden) f.dessiner();
  }

  /** Une seule fois : la copie existe, voici ce qu'elle pèse. Une petite carte, jamais par-dessus le reste ni bloquante. */
  function proposer(plan) {
    if ((lireJSON(CLE_POSEE, false) && !(etat.confiance === false && gardee() && !etat.rappele)) || !plan.fiches || $('#invite-copie') || document.body.classList.contains('ecrin-ouvert')) return;
    const c = elt('div', 'invite-copie'); c.id = 'invite-copie'; c.setAttribute('role', 'region'); c.setAttribute('aria-label', _t('Copie sur ce téléphone'));
    const voir = elt('button', 'bouton petit vert', _t('Voir la taille')), non = elt('button', 'bouton petit', _t('Plus tard'));
    voir.type = non.type = 'button';
    const fermer = () => { ecrire(CLE_POSEE, true); c.remove(); };
    voir.addEventListener('click', () => { fermer(); panneau(); }); non.addEventListener('click', fermer);
    const l = elt('div', 'ligne-boutons'); l.append(voir, non);
    const reste = etat.confiance === false && gardee(); if (reste) { etat.rappele = true; voir.textContent = _t('Voir l’étape'); }  // une copie déjà faite, mais que ce téléphone ne peut pas rouvrir
    c.append(elt('p', '', reste ? _t('Il manque une étape pour lire tes fiches sans réseau.') : _t('Lire tes fiches même sans réseau ?')), l); document.body.appendChild(c);
  }

  /** Sans nouvelle adresse : où la préparer, et l'ancienne façon pour qui n'a pas Tailscale. */
  function aPreparer() {
    const o = elt('div'), d = elt('details', 'copie-autrement');
    d.append(elt('summary', '', _t('Je n’utilise pas Tailscale')), etapes());
    o.append(elt('p', '', _t('Sur ton ordinateur, ouvre Réglages › Appareils › « Lire en mode avion » et suis le bouton. Reviens ensuite ici.')), d);
    return o;
  }

  /** Installer le certificat de l'ordinateur à la main, une seule fois. */
  function etapes() {
    const iphone = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    const o = elt('ol', 'copie-etapes'), un = elt('li', '', _t('Télécharge le certificat de ton ordinateur.')), lien = elt('a', 'bouton petit', _t('Télécharger'));
    lien.href = '/certificat.crt'; lien.setAttribute('download', 'reelcortex.crt'); lien.setAttribute('aria-label', _t('Télécharger le certificat')); un.append(lien);
    const suite = iphone ? [
      _t('Réglages › Profil téléchargé : installe-le.'),
      _t('Réglages › Général › Informations › Réglages des certificats : active « reelcortex ».'),
    ] : [
      _t('Dans les paramètres du téléphone, cherche « certificat CA ». Sur un Samsung : Sécurité et confidentialité › Autres paramètres de sécurité › Installer depuis la mémoire du téléphone.'),
      _t('Le téléphone t’avertit : c’est normal. Touche « Installer quand même » et choisis reelcortex.crt.'),
    ];
    const note = elt('p', 'petit-texte', _t('Ce certificat vaut seulement pour des adresses privées comme celles de ta maison, jamais pour de vrais sites. Tu peux l’enlever quand tu veux.'));
    o.append(un, ...suite.map((x) => elt('li', '', x)), elt('li', '', _t('Ferme complètement le navigateur, puis rouvre ReelCortex ici.')));
    const tout = elt('div'); tout.append(o, note); return tout;
  }

  let installer = null;  // ce que Chrome offre pour mettre l'icône sur l'écran d'accueil
  addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); installer = e; majPastille(); });
  addEventListener('appinstalled', () => { installer = null; majPastille(); });

  let voulue = null;  // le choix coché dans le panneau, avant de lancer
  function panneau() {
    const inv = $('#invite-copie'); if (inv) { ecrire(CLE_POSEE, true); inv.remove(); }
    let f = $('#copie-telephone');
    if (!f) {
      f = elt('div', 'envoi-lien'); f.id = 'copie-telephone'; f.tabIndex = -1;
      const boite = elt('div'); boite.setAttribute('role', 'dialog'); boite.setAttribute('aria-modal', 'true'); boite.setAttribute('aria-labelledby', 'copie-titre');
      const titre = elt('h2', 'sous-titre'); titre.id = 'copie-titre';
      const info = elt('p', 'copie-etat'), marche = elt('div', 'copie-marche'), conseil = elt('p', 'petit-texte'), avis = elt('p', 'copie-avis'), rejets = elt('div');
      info.setAttribute('role', 'status');
      const barre = elt('div', 'copie-barre'), plein = elt('i'); barre.append(plein);
      barre.setAttribute('role', 'progressbar'); barre.setAttribute('aria-label', _t('Avancement de la copie')); barre.setAttribute('aria-valuemin', '0'); barre.setAttribute('aria-valuemax', '100');
      const groupe = elt('fieldset', 'copie-choix'); groupe.append(elt('legend', 'cache-visuel', _t('Que garder sur ce téléphone ?')));
      const options = {};
      for (const cle of ['leger', 'tout']) {
        const l = elt('label'), r = document.createElement('input'); r.type = 'radio'; r.name = 'copie-sorte'; r.value = cle;
        const t = elt('span'), nom = elt('b'), detail = elt('small'); t.append(nom, detail); l.append(r, t, elt('em')); groupe.append(l);
        options[cle] = { radio: r, nom, detail, poids: l.lastChild };
        r.addEventListener('change', () => { voulue = cle; f.dessiner(); });
      }
      const bouton = (texte, vert) => { const b = elt('button', `bouton petit${vert ? ' vert' : ''}`, texte); b.type = 'button'; return b; };
      const agir = bouton('', true), effacer = bouton(_t('Effacer la copie')), changer = bouton(_t('Changer ou effacer…')), fermer = bouton(_t('Fermer')), icone = bouton(_t('Mettre l’icône sur l’écran d’accueil'));
      icone.addEventListener('click', async () => { const i = installer; installer = null; if (i) { i.prompt(); await i.userChoice.catch(() => {}); } f.dessiner(); });
      let passe = '', changement = false, quandMeme = false, enRoute = false;  // passe : ce que dit le dernier « Vérifier »; changement : la personne veut revoir son choix
      agir.addEventListener('click', async () => {
        if (etat.phase === 'copie') { etat.stop = true; agir.disabled = true; return; }
        passe = '';
        if (f.mode === 'etape' && etat.adresse) {
          enRoute = true; f.dessiner();
          passe = await passer(quandMeme); enRoute = false; quandMeme = !!passe && !quandMeme;  // un téléphone qui se trompe n'enferme personne
          f.dessiner(); return;
        }
        if (f.mode === 'etape') {
          agir.disabled = true;
          if (await verifierConfiance() === false && !etat.adresse) passe = _t('Pas encore prêt. Si tu viens d’installer le certificat, ferme complètement le navigateur, puis rouvre ReelCortex.');
          f.dessiner(); if (etat.confiance && gardee()) await synchroniser(true);
          return;
        }
        if (!etat.plan) { await synchroniser(true); return; }
        ecrire(CLE_CHOIX, voulue || choix() || 'leger'); ecrire(CLE_NON, false); etat.erreur = ''; changement = false;
        try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {}); } catch { /* */ }  // que le téléphone ne l'efface pas de lui-même
        await synchroniser(true);
      });
      changer.addEventListener('click', () => { changement = true; f.dessiner(); });
      effacer.addEventListener('click', async () => {  // un doigt glisse vite, et sans réseau la copie ne se refait pas
        if (!await window.S2BQuestion.confirmer(_t('Effacer la copie de ce téléphone ? Sans réseau, tes fiches ne s’ouvriront plus ici. Ton ordinateur garde tout.'), { oui: _t('Effacer la copie'), danger: true })) return;
        ecrire(CLE_CHOIX, 'non'); etat.stop = true; while (etat.enCours) await pause(100); await effacerCopie(); changement = false; toast(_t('Copie effacée de ce téléphone'), VERT); f.dessiner();
      });
      const clore = () => { f.hidden = true; changement = false; voulue = null; passe = ''; };
      fermer.addEventListener('click', clore);
      f.addEventListener('click', (e) => { if (e.target === f) clore(); });
      f.addEventListener('keydown', (e) => { if (e.key === 'Escape') { e.stopPropagation(); clore(); } });
      const l = elt('div', 'ligne-boutons'); l.append(icone, agir, effacer, changer, fermer);
      boite.append(titre, info, marche, barre, groupe, conseil, avis, rejets, l);
      f.appendChild(boite); document.body.appendChild(f);
      f.dessiner = () => {
        const plan = etat.plan, c = voulue || (choix() === 'tout' ? 'tout' : 'leger'), liste = etat.phase === 'liste', loin = etat.enLigne === false;
        // une seule chose à la fois : ce qui se copie, l'étape qui manque, « c'est fait », ou le choix
        const mode = f.mode = etat.phase === 'copie' ? 'copie' : etat.permise !== false && etat.confiance === false ? 'etape' : gardee() && complete() && !changement ? 'fait' : 'choix';
        const verif = lireJSON(CLE_VERIF, null) || lireJSON(CLE_DATE, null);
        titre.textContent = mode === 'etape' ? _t('Une étape avant le mode avion') : mode === 'fait' ? _t('✓ Tes fiches sont sur ce téléphone') : _t('Tes fiches sans réseau');
        info.textContent = mode === 'copie' ? (!etat.faites ? _t('Préparation… Garde ReelCortex ouvert jusqu’à la fin.') : _t('{0} sur {1} éléments copiés. Garde ReelCortex ouvert jusqu’à la fin.', etat.faites, etat.total))
          : mode === 'etape' ? (etat.adresse ? _t('Ton ordinateur a maintenant une adresse que ton téléphone reconnaît. Touche le bouton, c’est tout : pas de code, rien à installer.')
            : _t('Ton téléphone ne reconnaît pas encore ton ordinateur. Tant que ce n’est pas fait, il refuse d’ouvrir tes fiches sans réseau.'))
            : mode === 'fait' ? (loin ? _t('{0} fiches, copiées le {1}. Elles se mettront à jour au retour du réseau.', etat.nombre, dateCourte(verif)) : liste ? _t('{0} fiches. Je regarde s’il y a du nouveau…', etat.nombre) : _t('{0} fiches, environ {1}. Tout est à jour, vérifié le {2}.', etat.nombre, taille(lireJSON(CLE_TAILLE, 0)), dateCourte(verif)))
              : etat.permise === false ? _t('Ton ordinateur ne permet pas de copie sur ce téléphone. Pour la permettre, sur l’ordinateur : Réglages › Appareils › Modifier l’accès › « Peut garder une copie de mes fiches ».')
                : !gardee() ? _t('Rien n’est encore copié ici. Avec une copie, tu peux lire tes fiches et chercher dedans en mode avion.')
                  : complete() ? _t('{0} fiches sur ce téléphone, environ {1}.', etat.nombre, taille(lireJSON(CLE_TAILLE, 0)))
                    : _t('{0} fiches sur ce téléphone. Il en manque : la copie n’est pas finie.', etat.nombre);
        const aMontrer = mode === 'etape' && !etat.adresse;
        if (!aMontrer) marche.replaceChildren(); else if (!marche.firstChild) marche.append(aPreparer());
        barre.hidden = mode !== 'copie'; plein.style.width = `${pourcent()}%`; barre.setAttribute('aria-valuenow', String(pourcent()));
        groupe.hidden = !plan || mode !== 'choix';
        if (plan) {
          const memes = plan.tout.images === plan.leger.images;
          options.leger.nom.textContent = memes ? _t('Fiches et images') : _t('Une image par fiche');
          options.tout.nom.textContent = _t('Toutes les images');
          options.tout.radio.parentElement.hidden = memes;
          for (const cle of ['leger', 'tout']) {
            options[cle].detail.textContent = _t('{0} fiches, {1} images', plan.fiches, plan[cle].images);
            options[cle].poids.textContent = taille(plan[cle].octets); options[cle].radio.checked = cle === c;
          }
        }
        conseil.textContent = mode === 'etape' ? (!etat.adresse ? '' : gardee() ? _t('Tailscale doit être allumé sur ce téléphone. La copie d’ici, que ton téléphone ne peut pas rouvrir, sera effacée : tu la referas à la nouvelle adresse.') : _t('Tailscale doit être allumé sur ce téléphone.'))
          : mode === 'fait' ? _t('Tu peux passer en mode avion. Ouvre toujours ReelCortex par la même adresse ou la même icône : la copie est liée à {0}.', location.host)
            : mode === 'choix' && plan ? _t('Le navigateur ne nous dit pas l’espace libre de ton téléphone. Pour le voir : réglages du téléphone, puis Stockage.') : '';
        conseil.hidden = !conseil.textContent;
        const besoin = plan ? plan[c].octets - lireJSON(CLE_TAILLE, 0) : 0;
        const manque = mode === 'choix' && plan && etat.permis != null && besoin > etat.permis;
        avis.textContent = passe || etat.erreur || (manque ? _t('Ce téléphone n’accorde pas assez de place à ReelCortex pour ce choix.')
          : mode === 'choix' && plan && cellulaire() && besoin > PETIT ? _t('Tu es sur le réseau cellulaire : la copie va utiliser tes données.') : '');
        avis.hidden = !avis.textContent;
        agir.textContent = mode === 'copie' ? _t('Arrêter') : mode === 'etape' ? (!etat.adresse ? _t('Vérifier') : enRoute ? _t('Un instant…') : quandMeme ? _t('Ouvrir quand même') : _t('Ouvrir la nouvelle adresse')) : mode === 'fait' ? (liste ? _t('Je vérifie…') : _t('Vérifier les nouveautés'))
          : liste ? (plan ? _t('Préparation…') : _t('Je demande la taille…')) : !plan ? _t('Voir la taille') : gardee() && !complete() && c === choix() ? _t('Reprendre la copie') : _t('Copier ({0})', taille(plan[c].octets));
        agir.hidden = mode === 'choix' && changement && complete() && c === choix();  // rien à changer : rien à lancer
        agir.disabled = enRoute || (liste && mode !== 'etape') || etat.permise === false || (mode === 'fait' && loin) || !!manque || (mode === 'copie' && etat.stop);
        agir.classList.toggle('vert', mode !== 'fait'); fermer.classList.toggle('vert', mode === 'fait' && !installer);
        icone.hidden = mode !== 'fait' || !installer; icone.classList.toggle('vert', !icone.hidden);
        changer.hidden = mode !== 'fait' || loin; effacer.hidden = mode !== 'choix' || !gardee();
        if (!f.hidden && document.activeElement === document.body) f.focus({ preventScroll: true });  // un bouton qui s'éteint ne perd pas le clavier
        const refuses = attente().filter((x) => x.refus);
        rejets.replaceChildren(...(refuses.length ? [elt('p', 'petit-texte', _t('{0} lien(s) refusé(s) par l’appareil principal : {1}', refuses.length, refuses[0].refus))] : []));
        if (refuses.length) {
          const b = bouton(_t('Retirer ces liens'));
          b.addEventListener('click', () => { ecrire(CLE_ATTENTE, attente().filter((x) => !x.refus)); majPastille(); f.dessiner(); });
          rejets.append(b);
        }
      };
    }
    f.hidden = false; f.dessiner(); f.focus({ preventScroll: true });
    // ce que le navigateur accorde à l'appli (pas l'espace libre du téléphone, que les navigateurs cachent exprès)
    if (navigator.storage && navigator.storage.estimate) navigator.storage.estimate().then((e) => { etat.permis = Math.max(0, (e.quota || 0) - (e.usage || 0)); f.dessiner(); }).catch(() => {});
    if (etat.confiance !== true) verifierConfiance();
    if (!etat.enCours && !etat.plan) { etat.enCours = true; etat.phase = 'liste'; majPastille(); interroger(false).finally(() => { etat.enCours = false; etat.phase = null; majPastille(); }); }
  }
  function poserPastille() {
    const barre = $('.barre'), actions = $('.barre .actions'); if (!barre || !actions || $('#pastille-telephone')) return;
    const p = elt('button', 'pastille-enfant pastille-telephone'); p.id = 'pastille-telephone'; p.type = 'button';
    p.append(elt('i'), elt('span', '', ''));
    p.addEventListener('click', panneau);
    barre.insertBefore(p, actions);  // hors du menu ☰ : toujours visible sur le téléphone
    majPastille();
  }

  // sw.js a répondu avec la copie, puis le PC avait mieux : l'écran se met à jour, sans rien demander
  if (distant && navigator.serviceWorker) navigator.serviceWorker.addEventListener('message', (e) => {
    const m = e.data || {}, S = window.S2B; if (!S) return;
    if (m.s2b === 'graphe') S.rafraichir();
    else if (m.s2b === 'fiche' && S.ficheOuverte && S.ficheOuverte() === m.chemin) S.ouvrirFiche(m.chemin);
  });

  async function demarrer() {
    etat.nombre = Object.keys(lireJSON(CLE_SHA, {})).filter((c) => c.endsWith('.md')).length;
    if (navigator.onLine === false) etat.enLigne = false;
    poserPastille();
    const q = new URLSearchParams(location.search);
    if (q.has('copie')) {  // on arrive de l'ancienne adresse : la suite logique, c'est la copie
      q.delete('copie'); const reste = String(q); history.replaceState(null, '', location.pathname + (reste ? `?${reste}` : ''));
      setTimeout(panneau, 1200);
    }
    verifierConfiance();  // installe aussi sw.js, pour tout le reste de l'application
    setTimeout(() => synchroniser(false), 15000);  // d'abord le cerveau, fluide; la copie ensuite
    setInterval(() => { if (document.visibilityState === 'visible') synchroniser(false); }, PERIODE);
    addEventListener('online', () => synchroniser(false));
    addEventListener('offline', () => { etat.enLigne = false; majPastille(); });
    document.addEventListener('visibilitychange', () => { if (document.visibilityState !== 'visible') return; if (etat.phase === 'copie' && veilleur) resterAllume(true); synchroniser(false); });
  }

  window.S2BTelephone = { envoyerLien, viderAttente, synchroniser, effacerCopie, panneau, taille,
    choisir: (c) => { ecrire(CLE_CHOIX, c); return synchroniser(true); },
    horsLigne: () => distant && (etat.enLigne === false || navigator.onLine === false), complete,
    etat: () => ({ ...etat, plan: etat.plan && { fiches: etat.plan.fiches, leger: etat.plan.leger.octets, tout: etat.plan.tout.octets }, choix: choix(), complete: complete(), attente: attente().length }) };
  if (!distant) return;
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', demarrer);
  else demarrer();
})();
