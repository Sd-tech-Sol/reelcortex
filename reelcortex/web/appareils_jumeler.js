/* Page de jumelage : envoie le code à 6 chiffres, ou l'invitation personnelle (lien à usage unique, TASK-048);
   le serveur pose un témoin HttpOnly. */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const T = $('#textes').dataset;
  const q = new URLSearchParams(location.search);
  const code = (q.get('code') || '').replace(/\D/g, '').slice(0, 6);
  const invitation = (q.get('invitation') || '').slice(0, 200);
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
