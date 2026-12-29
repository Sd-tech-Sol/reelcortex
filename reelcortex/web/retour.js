/* Le bouton (ou le geste) Retour du téléphone (TASK-116). Avant, il quittait ReelCortex même quand une fiche était
 * ouverte. Maintenant il referme ce qui est devant, une couche à la fois : question, fiche, catégorie, vitre, région,
 * puis la vue (Fiches, Graphe, Atlas) vers le cerveau. Quand il n'y a plus rien à refermer, il quitte comme d'habitude.
 * Principe : dès qu'une couche est ouverte, une entrée d'historique est posée; Retour la consomme et on referme.
 * Seulement au doigt : à la souris, le Retour du navigateur reste celui du navigateur. */
(() => {
  'use strict';
  if (!matchMedia('(pointer: coarse)').matches) return;
  const visible = (s) => { const e = document.querySelector(s); return e && !e.hidden ? e : null; };
  const E = () => window.S2BEcrins || {}, C = () => window.S2BCerveau3D || {}, corps = document.body.classList;
  const dialogue = () => document.querySelector('dialog[open]');
  const panneau = () => document.querySelector('.panneau.ouvert');
  const boite = () => visible('#envoi-lien') || visible('#copie-telephone');
  const fenetre = () => visible('#fenetre');
  const ailleurs = () => (corps.contains('atlas-ouvert') || !(C().ouvert && C().ouvert())) && C().disponible;

  const recherche = () => corps.contains('recherche-ouverte');
  const veille = () => !!(window.S2BVeille && window.S2BVeille.actif());
  const ouvert = () => !!(dialogue() || boite() || recherche() || veille() || document.querySelector('.barre.menu-ouvert') || (E().ouverte && E().ouverte()) || panneau() || fenetre()
    || (C().zoome && C().zoome()) || ailleurs());
  function refermer() {
    if (veille()) { window.S2BVeille.quitter(); return; }
    const d = dialogue(); if (d) { d.close(); return; }
    const b = boite(); if (b) { b.hidden = true; return; }
    if (document.querySelector('.barre.menu-ouvert')) { document.querySelector('.barre').classList.remove('menu-ouvert'); return; }
    if (E().reculer && E().reculer()) return;
    if (recherche()) {
      const c = document.getElementById('recherche'); if (c.value) { c.value = ''; c.dispatchEvent(new Event('input', { bubbles: true })); }
      c.blur(); corps.remove('recherche-ouverte'); return;
    }
    const p = panneau(); if (p) { window.S2B.basculerPanneau(p.id, false); return; }
    if (fenetre()) { document.getElementById('fenetre-fermer')?.click(); return; }
    if (corps.contains('atlas-ouvert')) { if (window.S2BAtlas) window.S2BAtlas.fermer(); return; }
    if (C().sortirDuZoom && C().sortirDuZoom()) return;
    if (ailleurs() && window.S2BTableau && window.S2BTableau.cerveau) window.S2BTableau.cerveau();
  }
  let pose = false;
  function suivre() {
    if (ouvert() && !pose) { pose = true; history.pushState({ s2b: 'couche' }, ''); }
  }
  addEventListener('popstate', () => {
    pose = false;
    if (!ouvert()) { history.back(); return; }  // tout était déjà refermé à la main : Retour quitte, du premier coup
    refermer(); setTimeout(suivre, 60);
  });
  // une couche ne s'ouvre qu'à la suite d'un geste : on regarde juste après chacun
  ['click', 'pointerup', 'keyup'].forEach((t) => addEventListener(t, () => setTimeout(suivre, 60), { passive: true }));
  window.addEventListener('s2b-panneau', () => setTimeout(suivre, 60));
  window.S2BRetour = { ouvert, refermer };
})();
