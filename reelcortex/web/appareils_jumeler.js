/* Page de jumelage : envoie le code à 6 chiffres, ou l'invitation personnelle (lien à usage unique, TASK-048);
   le serveur pose un témoin HttpOnly. Un téléphone déjà jumelé qui arrive de l'ancienne adresse (#passage=…, TASK-147)
   entre sans rien taper, avec les préférences qu'il avait là-bas. Le secret est après le # : il ne part jamais dans l'adresse demandée. */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  if ($('#reprise')) {  // « pas encore jumelé » : vrai, ou seulement un lien venu d'une autre application ? On le demande une fois
    let deja = true; try { deja = Date.now() - Number(sessionStorage.getItem('s2b-reprise') || 0) < 15000; sessionStorage.setItem('s2b-reprise', String(Date.now())); } catch { /* sans mémoire, on ne risque pas de tourner en rond */ }
    if (!deja) fetch('/api/info', { credentials: 'same-origin', cache: 'no-store' }).then((r) => { if (r.ok) location.replace(location.pathname + location.search); }).catch(() => { /* la page dit déjà quoi faire */ });
    return;
  }
  const T = $('#textes').dataset;
  const q = new URLSearchParams(location.search);
  const code = (q.get('code') || '').replace(/\D/g, '').slice(0, 6);
  const invitation = (q.get('invitation') || '').slice(0, 200);
  const suite = new URLSearchParams(location.hash.slice(1)), passage = (suite.get('passage') || '').slice(0, 200);
  if (passage) {
    try { history.replaceState(null, '', '/jumeler'); } catch { /* */ }
    const msg = $('#msg'); document.querySelectorAll('h1 ~ p:not(#msg), #f, details').forEach((n) => { n.hidden = true; }); $('#f').style.display = 'none';
    msg.textContent = '…';
    fetch('/api/jumeler', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-S2B': '1' }, body: JSON.stringify({ passage }) })
      .then(async (r) => {
        const d = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(d.detail || String(r.status));
        try {  // seulement après un oui du serveur, et seulement nos préférences
          for (const [c, v] of Object.entries(JSON.parse(suite.get('prefs') || '{}'))) if (/^s2b-(?!copie|liens)[\w-]{1,60}$/.test(c) && typeof v === 'string' && localStorage.getItem(c) === null) localStorage.setItem(c, v);
        } catch { /* sans elles, l'application garde ses réglages de départ */ }
        msg.className = 'ok'; msg.textContent = T.ok; location.replace('/?copie=1');
      }).catch((err) => { msg.className = 'ko'; msg.textContent = T.ko.replace('{0}', err.message); });
    return;
  }
  if (code) $('#code').value = code;
  if (invitation) { try { history.replaceState(null, '', '/jumeler?invitation=1'); } catch { /* */ } }  // hors de l'historique visible
  try { $('#nom').value = localStorage.getItem('s2b-nom-appareil') || ''; } catch { /* */ }
  $('#f').addEventListener('submit', async (e) => {
    e.preventDefault();
    const msg = $('#msg');
    msg.className = ''; msg.textContent = '…';
    const nom = $('#nom').value.trim();
    try { if (nom) localStorage.setItem('s2b-nom-appareil', nom); } catch { /* */ }
    try {
      const r = await fetch('/api/jumeler', { method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-S2B': '1' }, body: JSON.stringify(invitation ? { invitation, nom } : { code: $('#code').value.trim(), nom }) });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.detail || String(r.status));
      msg.className = 'ok'; msg.textContent = T.ok;
      setTimeout(() => { location.replace(d.accueil === 'braincraft' ? '/?braincraft=1' : '/'); }, 700);
    } catch (err) { msg.className = 'ko'; msg.textContent = T.ko.replace('{0}', err.message); }
  });
})();
