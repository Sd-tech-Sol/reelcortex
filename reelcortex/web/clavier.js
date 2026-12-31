/* Le clavier suit ce qu'on voit (TASK-135). Une seule règle pour toute l'appli :
 * - un panneau fermé ou caché n'est plus sur le chemin de la touche Tab (il fallait 59 pressions pour atteindre « Apprendre »);
 * - ouvrir un panneau y amène le curseur, le fermer le rend au bouton de départ;
 * - dans une fenêtre, Tab et Maj+Tab restent dedans.
 * À la souris et au doigt, rien ne change. */
(() => {
  'use strict';
  const FENETRES = '#assistant, #fenetre, #envoi-lien, #copie-telephone, .ecrin-galerie';
  const CIBLES = 'a[href], button, input, select, textarea, summary, [tabindex]:not([tabindex="-1"])';
  const visible = (e) => !!(e && e.isConnected && e.getClientRects().length && !e.closest('[inert], [hidden]') && getComputedStyle(e).visibility !== 'hidden');
  const saisie = (e) => !!(e && e.matches && e.matches('input, textarea, select, [contenteditable="true"]'));
  const cibles = (z) => [...z.querySelectorAll(CIBLES)].filter((e) => !e.disabled && visible(e));
  const dessus = () => [...document.querySelectorAll(FENETRES)].filter((f) => !f.hidden && f.getClientRects().length).pop() || null;

  const depart = new WeakMap();  // panneau ou fenêtre → ce qui avait le curseur avant
  function entrer(z) {
    const avant = document.activeElement;
    if (avant && avant !== document.body && !z.contains(avant)) depart.set(z, avant);
    // une personne qui tape dans la recherche garde son curseur; une fenêtre qui choisit son champ aussi
    setTimeout(() => {
      const a = document.activeElement;
      if (z.contains(a) || (saisie(a) && visible(a) && !z.matches(FENETRES)) || document.querySelector('dialog[open]') || !visible(z)) return;
      if (!z.hasAttribute('tabindex')) z.tabIndex = -1;
      z.focus({ preventScroll: true });
    }, 60);
  }
  function sortir(z) {
    const a = document.activeElement, d = depart.get(z); depart.delete(z);
    if (a && a !== document.body && !z.contains(a) && visible(a)) return;  // le curseur est déjà ailleurs, à sa place
    const ou = [d, dessus(), document.querySelector('.panneau.ouvert'), document.getElementById('btn-apprendre'), document.querySelector('.vue-principale[aria-pressed="true"]')].find(visible);
    if (ou) ou.focus({ preventScroll: true });
  }

  document.querySelectorAll('.panneau').forEach((p) => { p.inert = !p.classList.contains('ouvert'); });
  /** Appelé par basculerPanneau au moment même du changement : un champ du panneau peut recevoir le curseur aussitôt. */
  function panneau(p, ouvert) {
    if (p.inert === !ouvert) return;
    p.inert = !ouvert;
    if (ouvert) entrer(p); else setTimeout(() => { if (p.inert) sortir(p); }, 0);
  }
  const suivies = new WeakSet();
  function suivre(f) {
    if (suivies.has(f)) return; suivies.add(f);
    let etait = !f.hidden; if (etait) entrer(f);
    new MutationObserver(() => { const est = !f.hidden; if (est === etait) return; etait = est; if (est) entrer(f); else sortir(f); }).observe(f, { attributes: true, attributeFilter: ['hidden'] });
  }
  const chercher = () => document.querySelectorAll(FENETRES).forEach(suivre);
  chercher(); new MutationObserver(chercher).observe(document.body, { childList: true });  // certaines naissent au premier usage

  window.addEventListener('keydown', (e) => {
    if (e.key !== 'Tab' || document.querySelector('dialog[open]')) return;  // une vraie boîte de dialogue s'en occupe déjà
    const f = dessus(); if (!f) return;
    const l = cibles(f); if (!l.length) return;
    const i = l.indexOf(document.activeElement), fin = e.shiftKey ? i <= 0 : i === l.length - 1 || i < 0;
    if (!fin) return;
    e.preventDefault(); l[e.shiftKey ? l.length - 1 : 0].focus();
  }, true);
  window.S2BClavier = { panneau };
})();
