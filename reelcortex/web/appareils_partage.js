/* Cible de partage (Android : Partager → reelcortex) : le lien partagé part dans la file d'apprentissage du PC. */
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
    .catch((err) => {
      // TASK-091 : mère injoignable (pas de réponse) → le lien attend sur le téléphone, envoyé au retour de la mère
      if (err && err.name === 'TypeError') {
        try {
          const l = JSON.parse(localStorage.getItem('s2b-liens-attente') || '[]');
          if (l.length >= 200) throw new Error('plein');  // jamais en effacer un pour en garder un autre
          l.push({ texte: brut, date: new Date().toISOString() });
          localStorage.setItem('s2b-liens-attente', JSON.stringify(l));
          msg.className = 'ok'; msg.textContent = T.attente; return;
        } catch { /* stockage refusé : on dit l'erreur */ }
      }
      msg.className = 'ko'; msg.textContent = T.ko.replace('{0}', err.message);
    });
})();
