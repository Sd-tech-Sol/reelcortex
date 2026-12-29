/* Questions posées dans la page elle-même (TASK-115), jamais par une boîte du navigateur : confirm(), prompt() et
 * alert() peuvent être bloquées (« empêcher cette page d'ouvrir d'autres boîtes de dialogue »), et alors l'action ne se
 * faisait pas, sans rien dire. Ici, la question se voit toujours, le bouton porte le nom de l'action, et Échap annule. */
(() => {
  'use strict';
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  let n = 0;
  // Échap ferme la question seulement, jamais le panneau derrière : ce fichier est chargé avant les autres, donc cet
  // écouteur passe le premier
  const ouvertes = [];
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && ouvertes.length) { e.preventDefault(); e.stopImmediatePropagation(); ouvertes[ouvertes.length - 1].close(); }
  }, true);
  /** Rend une promesse : null si annulé, sinon true (question) ou le texte saisi. */
  function demander(texte, { oui, danger = false, saisie = null, seul = false } = {}) {
    return new Promise((fini) => {
      const avant = document.activeElement;
      const d = elt('dialog', 'question'); const id = `question-${++n}`;
      const p = elt('p', 'question-texte', texte); p.id = id; d.setAttribute('aria-labelledby', id);
      const form = elt('form'); form.method = 'dialog'; form.append(p);
      let champ = null;
      if (saisie !== null) { champ = elt('input', 'champ-texte'); champ.type = 'text'; champ.value = saisie; champ.setAttribute('aria-labelledby', id); form.append(champ); }
      const ok = elt('button', `bouton ${danger ? 'rouge' : 'principal'}`, oui || _t('Continuer')); ok.type = 'submit'; ok.value = 'oui';
      const non = elt('button', 'bouton', _t('Annuler')); non.type = 'button';
      const l = elt('div', 'question-boutons'); l.append(...(seul ? [ok] : [non, ok])); form.append(l); d.append(form);
      let reponse = null;
      form.addEventListener('submit', (e) => { e.preventDefault(); reponse = champ ? champ.value : true; d.close(); });
      non.addEventListener('click', () => d.close());
      ouvertes.push(d);
      d.addEventListener('close', () => { ouvertes.splice(ouvertes.indexOf(d), 1); d.remove(); if (avant && avant.isConnected) avant.focus({ preventScroll: true }); fini(reponse); });
      document.body.append(d); d.showModal();
      (champ || (danger && !seul ? non : ok)).focus();
    });
  }
  window.S2BQuestion = {
    confirmer: async (texte, options) => (await demander(texte, options)) !== null,
    saisir: (texte, valeur, options) => demander(texte, { ...options, saisie: valeur || '' }),
    avertir: (texte) => demander(texte, { oui: _t('Compris'), seul: true }),
  };
})();
