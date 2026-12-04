/* Page de jumelage (réseau local) : envoie le code à 6 chiffres; le serveur pose un témoin HttpOnly. */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const T = $('#textes').dataset;
  const q = new URLSearchParams(location.search);
  const code = (q.get('code') || '').replace(/\D/g, '').slice(0, 6);
  if (code) $('#code').value = code;
  try { $('#nom').value = localStorage.getItem('s2b-nom-appareil') || ''; } catch { /* */ }
  $('#f').addEventListener('submit', async (e) => {
    e.preventDefault();
    const msg = $('#msg');
    msg.className = ''; msg.textContent = '…';
    const nom = $('#nom').value.trim();
    try { if (nom) localStorage.setItem('s2b-nom-appareil', nom); } catch { /* */ }
    try {
      const r = await fetch('/api/jumeler', { method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-S2B': '1' }, body: JSON.stringify({ code: $('#code').value.trim(), nom }) });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.detail || String(r.status));
      msg.className = 'ok'; msg.textContent = T.ok;
      setTimeout(() => { location.replace('/'); }, 700);
    } catch (err) { msg.className = 'ko'; msg.textContent = T.ko.replace('{0}', err.message); }
  });
})();
