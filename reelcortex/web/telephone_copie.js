/* Copie hors ligne du téléphone compagnon (TASK-091). Seulement en mode distant (page servie par la mère).
 * - Si la mère permet la copie (droit « copie » : le manifeste répond), le téléphone garde le graphe, chaque fiche
 *   et son image d'aperçu dans le cache « s2b-copie-v1 »; sw.js répond avec cette copie quand la mère est
 *   injoignable (recherche faite dans le graphe gardé). Mise à jour : seulement les fichiers changés (sha256).
 * - Copie refusée par la mère (403) ou téléphone oublié (401) : la copie est effacée.
 * - Liens envoyés hors ligne : gardés ici (localStorage, 200 au plus) et envoyés au retour de la mère.
 * - Pastille en haut : « Copie · n fiches » ou « Hors ligne · copie du … » (+ liens en attente); un clic ouvre un
 *   petit panneau : synchroniser maintenant, effacer la copie de ce téléphone.
 */
(() => {
  'use strict';
  const distant = document.documentElement.hasAttribute('data-distant');
  const DONNEES = 's2b-copie-v1';
  const MARQUE = '/__s2b/copie-permise';
  const CLE_SHA = 's2b-copie-sha', CLE_DATE = 's2b-copie-date', CLE_ATTENTE = 's2b-liens-attente', CLE_NON = 's2b-copie-non';
  const MAX_ATTENTE = 200, PAR_LOT = 3, PERIODE = 10 * 60 * 1000, DELAI = 8000;
  const $ = (s) => document.querySelector(s);
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const toast = (t, c) => (window.S2B ? window.S2B.toast(t, c) : null);
  const VERT = '#5dd39e', ROUGE = '#ef5b5b';
  const lireJSON = (cle, defaut) => { try { return JSON.parse(localStorage.getItem(cle)) ?? defaut; } catch { return defaut; } };
  const ecrire = (cle, v) => { try { localStorage.setItem(cle, JSON.stringify(v)); } catch { /* stockage plein ou refusé */ } };

  const etat = { enCours: false, enLigne: null, nombre: 0, erreur: '' };

  function avecDelai(url, options, delai = DELAI) {
    const ctl = new AbortController();
    const m = setTimeout(() => ctl.abort(), delai);
    return fetch(url, { cache: 'no-store', credentials: 'same-origin', ...options, signal: ctl.signal }).finally(() => clearTimeout(m));
  }
  // erreur réseau (mère injoignable) ≠ refus du serveur
  const injoignable = (err) => err && (err.name === 'AbortError' || err.name === 'TypeError');

  // ---------------------------------------------------------------- liens en attente
  const attente = () => lireJSON(CLE_ATTENTE, []);
  function mettreEnAttente(texte) {
    const l = attente(); l.push({ texte, date: new Date().toISOString() });
    ecrire(CLE_ATTENTE, l.slice(-MAX_ATTENTE)); majPastille();
  }
  async function posterLien(texte) {
    const r = await avecDelai('/api/apprendre', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-S2B': '1' }, body: JSON.stringify({ texte }) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) { const e = new Error(d.detail || String(r.status)); e.refus = true; throw e; }
    return d;
  }
  /** Envoie un lien à la mère; injoignable : le garde. → {ajoutes} ou {attente: true}. */
  async function envoyerLien(texte) {
    try { const d = await posterLien(texte); etat.enLigne = true; return d; }
    catch (err) { if (err.refus || !injoignable(err)) throw err; etat.enLigne = false; mettreEnAttente(texte); return { attente: true }; }
  }
  async function viderAttente() {
    const l = attente(); if (!l.length) return 0;
    let envoyes = 0; const reste = [];
    for (const x of l) {
      if (reste.length) { reste.push(x); continue; }
      try { await posterLien(x.texte); envoyes += 1; }
      catch (err) { if (injoignable(err)) reste.push(x); /* refusé : abandonné, la mère a dit non */ }
    }
    ecrire(CLE_ATTENTE, reste); majPastille();
    if (envoyes) toast(_t('{0} lien(s) en attente envoyé(s) à l’appareil principal', envoyes), VERT);
    return envoyes;
  }

  // ---------------------------------------------------------------- copie
  async function effacerCopie() {
    try { await caches.delete(DONNEES); } catch { /* */ }
    try { localStorage.removeItem(CLE_SHA); localStorage.removeItem(CLE_DATE); } catch { /* */ }
    etat.nombre = 0; majPastille();
  }
  async function garder(cache, url) {
    const r = await avecDelai(url, {}, 20000);
    if (!r.ok) throw new Error(String(r.status));
    await cache.put(url, r);
  }
  // la copie laisse passer la personne : rien ne part tant qu'elle touche l'écran, ni quand la page est cachée
  let dernierGeste = 0;
  ['pointerdown', 'pointermove', 'touchmove', 'scroll', 'input'].forEach((t) => addEventListener(t, () => { dernierGeste = Date.now(); }, { passive: true, capture: true }));
  const pause = (ms) => new Promise((r) => { setTimeout(r, ms); });
  async function placeLibre() {
    while (Date.now() - dernierGeste < 1500) await pause(400);
    await new Promise((r) => { if (window.requestIdleCallback) requestIdleCallback(r, { timeout: 1200 }); else setTimeout(r, 30); });
  }
  async function parLots(taches, avance) {
    let i = 0, ko = 0, faites = 0;
    async function ouvrier() {
      while (i < taches.length) {
        const t = taches[i++]; await placeLibre();
        try { await t(); faites += 1; if (faites % 25 === 0) avance(); } catch { ko += 1; }
      }
    }
    await Promise.all(Array.from({ length: PAR_LOT }, ouvrier));
    return ko;
  }

  async function synchroniser(manuel) {
    if (!distant || !('caches' in window) || etat.enCours) return;
    etat.enCours = true; majPastille();
    try {
      let man;
      try {
        const r = await avecDelai('/api/lan/manifeste');
        if (r.status === 401 || r.status === 403) {  // oublié par la mère, ou copie retirée : rien ne reste ici
          await effacerCopie(); etat.enLigne = true; etat.erreur = r.status === 403 ? _t('L’appareil principal ne permet pas de copie sur ce téléphone.') : '';
          return;
        }
        if (!r.ok) throw new Error(String(r.status));
        man = await r.json();
      } catch (err) {
        etat.enLigne = false; etat.erreur = injoignable(err) ? '' : err.message;
        if (manuel) toast(_t('Appareil principal injoignable : la copie de ce téléphone reste lisible.'), ROUGE);
        return;
      }
      etat.enLigne = true; etat.erreur = '';
      await viderAttente();
      if (lireJSON(CLE_NON, false)) return;  // l'usager a choisi de ne rien garder ici
      const cache = await caches.open(DONNEES);
      await cache.put(MARQUE, new Response('1'));
      await garder(cache, '/api/graphe');
      await Promise.all(['/api/info', '/api/apparence', '/api/mondes'].map((u) => garder(cache, u).catch(() => {})));
      // page de partage d'Android : prête aussi hors ligne, même si aucun partage n'a encore été fait
      const iface = await caches.open('s2b-interface-v2');
      await Promise.all(['/partager', '/web/appareils_partage.js', '/web/style.css'].map((u) => garder(iface, u).catch(() => {})));
      const g = await (await cache.match('/api/graphe')).json();
      const apercus = new Set((g.neurones || []).map((n) => n.image).filter(Boolean));
      const avant = lireJSON(CLE_SHA, {}); const apres = {}; const taches = [];
      for (const f of man.fichiers || []) {
        const md = f.chemin.endsWith('.md');
        if (!md && !apercus.has(f.chemin)) continue;  // images : seulement l'aperçu (les autres se gardent quand on les voit)
        if (avant[f.chemin] === f.sha256) { apres[f.chemin] = f.sha256; continue; }
        const url = md ? `/api/fiche?chemin=${encodeURIComponent(f.chemin)}` : `/api/image?chemin=${encodeURIComponent(f.chemin)}`;
        taches.push(async () => { await garder(cache, url); apres[f.chemin] = f.sha256; });
      }
      for (const c of Object.keys(avant)) {  // retirées sur la mère : retirées ici
        if (c in apres) continue;
        await cache.delete(c.endsWith('.md') ? `/api/fiche?chemin=${encodeURIComponent(c)}` : `/api/image?chemin=${encodeURIComponent(c)}`);
      }
      // la progression est notée au fur et à mesure : fermer l'appli au milieu ne fait plus tout recommencer
      await parLots(taches, () => ecrire(CLE_SHA, apres));
      ecrire(CLE_SHA, apres); ecrire(CLE_DATE, new Date().toISOString());
      etat.nombre = Object.keys(apres).filter((c) => c.endsWith('.md')).length;
      if (manuel || taches.length) toast(_t('Copie à jour : {0} fiche(s) sur ce téléphone', etat.nombre), VERT);
    } finally { etat.enCours = false; majPastille(); }
  }

  // ---------------------------------------------------------------- pastille et panneau
  function dateCourte(iso) {
    try { return new Date(iso).toLocaleString(document.documentElement.lang || 'fr', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }); } catch { return iso; }
  }
  function texteEtat() {
    const n = attente().length;
    const fin = n ? ` · ${_t('{0} lien(s) en attente', n)}` : '';
    if (etat.enCours) return _t('Copie en cours…');
    const date = lireJSON(CLE_DATE, null);
    if (etat.enLigne === false) return (date ? _t('Hors ligne · copie du {0}', dateCourte(date)) : _t('Hors ligne')) + fin;
    if (lireJSON(CLE_NON, false)) return _t('Pas de copie ici') + fin;
    return (etat.nombre ? _t('Copie · {0} fiches', etat.nombre) : _t('Copie')) + fin;
  }
  function texteCourt() {  // la barre du téléphone est étroite : l'essentiel, le détail est dans le panneau
    const n = attente().length;
    if (etat.enCours) return _t('Copie…');
    if (etat.enLigne === false) return n ? _t('Hors ligne · {0}', n) : _t('Hors ligne');
    return n ? _t('{0} en attente', n) : _t('Copie');
  }
  function majPastille() {
    const p = $('#pastille-telephone'); if (!p) return;
    p.classList.toggle('hors-ligne', etat.enLigne === false);
    p.classList.toggle('travaille', etat.enCours);
    p.querySelector('span').textContent = matchMedia('(max-width: 700px)').matches ? texteCourt() : texteEtat();
    p.title = etat.erreur || texteEtat();
  }
  function panneau() {
    let f = $('#copie-telephone');
    if (!f) {
      f = elt('div', 'envoi-lien'); f.id = 'copie-telephone';
      const boite = elt('div'); boite.setAttribute('role', 'dialog'); boite.setAttribute('aria-modal', 'true');
      const info = elt('p', 'petit-texte');
      const sync = elt('button', 'bouton petit vert', _t('Synchroniser maintenant')); sync.type = 'button';
      const garde = elt('label', 'case'); const cb = document.createElement('input'); cb.type = 'checkbox';
      garde.append(cb, elt('span', '', _t('Garder une copie sur ce téléphone (lisible sans réseau)')));
      const fermer = elt('button', 'bouton petit', _t('Fermer')); fermer.type = 'button';
      sync.addEventListener('click', async () => { await synchroniser(true); dessiner(); });
      cb.addEventListener('change', async () => {
        ecrire(CLE_NON, !cb.checked);
        if (!cb.checked) { await effacerCopie(); toast(_t('Copie effacée de ce téléphone'), VERT); } else await synchroniser(true);
        dessiner();
      });
      fermer.addEventListener('click', () => { f.hidden = true; });
      f.addEventListener('click', (e) => { if (e.target === f) f.hidden = true; });
      const l = elt('div', 'ligne-boutons'); l.append(sync, fermer);
      boite.append(elt('h2', 'sous-titre', _t('Ce téléphone')), info, garde, l);
      f.appendChild(boite); document.body.appendChild(f);
      f.dessiner = () => {
        cb.checked = !lireJSON(CLE_NON, false);
        const date = lireJSON(CLE_DATE, null);
        info.textContent = `${texteEtat().replace(/…$/, '')}. ` + (date ? _t('Dernière copie : {0}.', dateCourte(date)) : _t('Pas encore de copie.'))
          + ' ' + _t('La copie se met à jour automatiquement quand l’appareil principal est joignable (Wi-Fi ou Tailscale).');
      };
    }
    const dessiner = () => f.dessiner();
    dessiner(); f.hidden = false;
  }
  function poserPastille() {
    const barre = $('.barre'), actions = $('.barre .actions'); if (!barre || !actions || $('#pastille-telephone')) return;
    const p = elt('button', 'pastille-enfant pastille-telephone'); p.id = 'pastille-telephone'; p.type = 'button';
    p.append(elt('i'), elt('span', '', ''));
    p.setAttribute('aria-label', _t('Copie de ce téléphone'));
    p.addEventListener('click', panneau);
    barre.insertBefore(p, actions);  // hors du menu ☰ : toujours visible sur le téléphone
    majPastille();
  }

  async function demarrer() {
    poserPastille();
    try { const sha = lireJSON(CLE_SHA, {}); etat.nombre = Object.keys(sha).filter((c) => c.endsWith('.md')).length; } catch { /* */ }
    majPastille();
    setTimeout(() => synchroniser(false), 15000);  // d'abord le cerveau, fluide; la copie ensuite
    setInterval(() => { if (document.visibilityState === 'visible') synchroniser(false); }, PERIODE);
    addEventListener('online', () => synchroniser(false));
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') synchroniser(false); });
  }

  window.S2BTelephone = { envoyerLien, viderAttente, synchroniser, effacerCopie, panneau, etat: () => ({ ...etat, attente: attente().length }) };
  if (!distant) return;
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', demarrer);
  else demarrer();
})();
