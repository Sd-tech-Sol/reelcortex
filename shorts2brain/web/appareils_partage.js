/* Cible de partage (Android : Partager → shorts2brain) : le lien partagé part dans la file d'apprentissage du PC. */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const T = $('#textes').dataset;
  const q = new URLSearchParams(location.search);
  const brut = [q.get('url'), q.get('texte'), q.get('titre')].filter(Boolean).join(' ');
  const m = brut.match(/https?:\/\/\S+/);
  const msg = $('#msg');
  if (!m) { msg.className = 'ko'; msg.textContent = T.aucun; return; }
  $('#lien').textContent = m[0];
  msg.textContent = T.envoi;
  fetch('/api/apprendre', { method: 'POST', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-S2B': '1' }, body: JSON.stringify({ texte: brut }) })
    .then(async (r) => {
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.detail || String(r.status));
      msg.className = 'ok'; msg.textContent = d.ajoutes ? T.ok : T.deja;
    })
    .catch((err) => { msg.className = 'ko'; msg.textContent = T.ko.replace('{0}', err.message); });
})();
