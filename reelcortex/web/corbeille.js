/* « Mettre à la corbeille » (TASK-153), tout au bas d'une fiche : elle part dans la corbeille de l'ordinateur avec ses images.
 * Seulement sur l'ordinateur principal, jamais pour un cerveau relié, et toujours après une question.
 */
(() => {
  'use strict';
  if (document.documentElement.hasAttribute('data-distant')) return;
  const ICONE = 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5', SVG = 'http://www.w3.org/2000/svg';

  function bouton(chemin, titre) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'bouton petit';
    const s = document.createElementNS(SVG, 'svg'), p = document.createElementNS(SVG, 'path');
    s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', ICONE); s.append(p);
    b.append(s, _t('Mettre à la corbeille'));
    b.addEventListener('click', async () => {
      if (!await window.S2BQuestion.confirmer(_t('Mettre « {0} » à la corbeille ? La fiche et ses images iront dans la corbeille de ton ordinateur : tu pourras les y reprendre.', titre),
        { oui: _t('Mettre à la corbeille'), danger: true })) return;
      b.disabled = true;
      try {
        const r = await fetch('/api/fiche/corbeille', { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ chemin }) });
        const d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(d.detail || String(r.status));
        await window.S2B.fichePartie(chemin);
        window.S2B.toast(d.ou === 'corbeille' ? _t('« {0} » est dans la corbeille de ton ordinateur.', d.titre)
          : _t('Ce disque n’a pas de corbeille. « {0} » est rangée dans {1}, dans le dossier de ton cerveau.', d.titre, '00_BOITE_DEPOT/05_FICHES_ECARTEES'), '#5dd39e', d.ou !== 'corbeille');
      } catch (err) { window.S2B.toast(err.message, '#ef5b5b', true); b.disabled = false; }
    });
    return b;
  }

  /** `chemin` null : rien à montrer (fiche en cours d'ouverture). */
  function afficher(chemin, fiche) {
    document.querySelector('#fiche-corbeille')?.remove();
    const e = (fiche && fiche.entete) || {}; if (!chemin || e.type === 'element_ia') return;
    const d = document.createElement('div'); d.id = 'fiche-corbeille'; d.className = 'fiche-corbeille';
    d.append(bouton(chemin, e.titre || chemin)); document.querySelector('#panneau-fiche').append(d);
  }
  window.S2BCorbeille = { afficher };
})();
