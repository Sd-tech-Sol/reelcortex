/* Version et mises à jour (serveur : /api/version, /api/maj; module reelcortex/maj.py).
   Réglages : « Version X — à jour » ou « Nouvelle version Y → Mettre à jour ». Une seule annonce (toast) par
   nouvelle version. La vérification se fait après le chargement, jamais pendant : rien ne ralentit l'ouverture. */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const elt = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  const toast = (...a) => { try { window.S2B.toast(...a); } catch { /* interface pas encore prête */ } };
  let dernier = null;
  let suivi = null;

  async function lire(url) {
    const r = await fetch(url, { cache: 'no-store' });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || `erreur ${r.status}`);
    return r.json();
  }
  async function envoyer(url, corps) {
    const opts = { method: 'POST', headers: { 'X-S2B': '1' } };
    if (corps !== undefined) { opts.headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(corps); }
    const r = await fetch(url, opts);
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || `erreur ${r.status}`);
    return r.json();
  }

  function ligneEtat(d) {
    if (d.nouvelle) return _t('Nouvelle version {0} disponible (tu as la {1}).', d.derniere, d.version);
    if (d.derniere) return _t('Version {0} — à jour', d.version);
    if (!d.verifier) return _t('Version {0} (vérification des nouvelles versions désactivée)', d.version);
    return d.erreur ? _t('Version {0} — dernière version inconnue ({1})', d.version, d.erreur) : _t('Version {0}', d.version);
  }

  function rendre(d) {
    dernier = d;
    const aide = $('#maj-aide');
    if (aide) aide.textContent = ligneEtat(d);
    const z = $('#maj-reglages');
    if (!z) return;
    z.textContent = '';
    const s = elt('section', 'reglage');
    s.appendChild(elt('h2', 'sous-titre', _t('Version et mises à jour')));
    s.appendChild(elt('p', d.nouvelle ? 'resultat-test ok' : 'petit-texte', ligneEtat(d)));
    if (d.verifie_le) {
      const quand = new Date(d.verifie_le);
      if (!isNaN(quand)) s.appendChild(elt('p', 'petit-texte', _t('Dernière vérification : {0}', quand.toLocaleString())));
    }
    if (d.nouvelle && d.url) {
      const a = elt('a', 'petit-texte', _t('Voir les nouveautés'));
      a.href = d.url; a.target = '_blank'; a.rel = 'noopener noreferrer';
      s.appendChild(a);
    }
    const boutons = elt('div', 'ligne-boutons');
    const verif = elt('button', 'bouton petit', _t('Vérifier maintenant'));
    verif.addEventListener('click', async () => {
      verif.disabled = true;
      try {
        const v = await lire('/api/version?forcer=true');
        rendre(v);
        // une réponse visible à chaque clic, même quand rien n'a changé (TASK-107)
        if (v.nouvelle) toast(_t('Nouvelle version {0} disponible (tu as la {1}).', v.derniere, v.version), null, true);
        else if (v.derniere) toast(_t('Vérifié : tu as la dernière version ({0}).', v.version));
        else toast(_t('Vérification impossible pour l’instant : {0}', v.erreur || '?'), null, true);
      } catch (e) { toast(_t('Impossible : {0}', e.message)); verif.disabled = false; }
    });
    boutons.appendChild(verif);
    if (d.nouvelle) {
      if (d.auto) {
        const b = elt('button', 'bouton petit', _t('Mettre à jour'));
        b.disabled = d.maj && d.maj.etat === 'en_cours';
        b.addEventListener('click', () => mettreAJour(b));
        boutons.appendChild(b);
      }
    }
    s.appendChild(boutons);
    if (d.nouvelle && !d.auto && d.instructions) s.appendChild(elt('p', 'petit-texte', d.instructions));  // copie git, dossier source…
    const etatMaj = elt('p', 'petit-texte'); etatMaj.id = 'maj-statut';
    s.appendChild(etatMaj);
    afficherStatut(d.maj);
    if (d.reglable) {
      const c = document.createElement('input'); c.type = 'checkbox'; c.checked = d.verifier !== false;
      c.addEventListener('change', async () => {
        try { await envoyer('/api/reglages', { 'general.verifier_mises_a_jour': c.checked }); rendre(await lire('/api/version')); }
        catch (e) { toast(_t('Impossible : {0}', e.message)); c.checked = !c.checked; }
      });
      const l = elt('label', 'case'); l.append(c, document.createTextNode(_t(' Regarder s’il existe une nouvelle version (une fois par jour; rien d’autre n’est envoyé)')));
      s.appendChild(l);
    }
    s.appendChild(elt('p', 'petit-texte', _t('Une mise à jour remplace seulement le programme : ton cerveau et tes réglages ne sont jamais touchés.')));
    z.appendChild(s);
  }

  function afficherStatut(m) {
    const p = $('#maj-statut');
    if (!p || !m || m.etat === 'aucune') return;
    p.textContent = m.message || '';
    p.className = m.etat === 'echec' ? 'resultat-test ko' : m.etat === 'ok' ? 'resultat-test ok' : 'petit-texte';
  }

  async function mettreAJour(bouton) {
    bouton.disabled = true;
    let r;
    try { r = await envoyer('/api/maj'); } catch (e) { toast(_t('Impossible : {0}', e.message)); bouton.disabled = false; return; }
    if (!r.lance) {
      toast(r.message || r.instructions || _t('Rien à faire.'), null, true);
      bouton.disabled = false;
      return;
    }
    toast(r.message, null, true);
    afficherStatut({ etat: 'en_cours', message: r.message });
    if (r.relance) { attendreRetour(); return; }
    clearInterval(suivi);
    suivi = setInterval(async () => {
      let m;
      try { m = await lire('/api/maj'); } catch { return; }
      afficherStatut(m);
      if (m.etat !== 'en_cours') { clearInterval(suivi); toast(m.message, null, true); }
    }, 2000);
  }

  // Windows : le serveur se ferme, se met à jour dans une fenêtre à part, puis se rouvre. On recharge quand il revient.
  function attendreRetour() {
    const depart = Date.now();
    let parti = false;
    const t = setInterval(async () => {
      try {
        const d = await lire('/api/info');
        if (parti && d) { clearInterval(t); if (window.S2BOuverture) window.S2BOuverture.sauterProchaine(); location.reload(); }
      } catch { parti = true; }
      if (Date.now() - depart > 10 * 60 * 1000) clearInterval(t);
    }, 3000);
  }

  async function verifier() {
    let d;
    try { d = await lire('/api/version'); } catch { return; }
    rendre(d);
    if (!d.nouvelle) return;
    let deja = null;
    try { deja = localStorage.getItem('s2b-maj-annoncee'); } catch { /* */ }
    if (deja === d.derniere) return;
    toast(_t('Nouvelle version {0} disponible : Réglages › Version et mises à jour', d.derniere), null, true);
    try { localStorage.setItem('s2b-maj-annoncee', d.derniere); } catch { /* */ }
  }

  if (document.documentElement.hasAttribute('data-distant')) return;  // le téléphone suit la version de l'ordinateur
  addEventListener('load', () => setTimeout(verifier, 4000));
  document.addEventListener('click', (e) => {
    if (e.target.closest && e.target.closest('#btn-reglages, #btn-aide') && dernier) lire('/api/version').then(rendre).catch(() => {});
  });
})();
