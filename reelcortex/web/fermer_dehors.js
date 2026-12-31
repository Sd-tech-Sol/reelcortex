/* Toucher (ou cliquer) à côté d'une fenêtre la ferme, partout (TASK-118, OWNER : « c'est possible que quand on clique
 * ailleurs, qu'elle se ferme, qu'on ne soit pas obligé d'aller cliquer sur le bouton qui lui a fait ouvrir »).
 * Une seule règle pour toute l'appli, au lieu d'un écouteur par fenêtre :
 * - au doigt : toucher à côté ferme, et ne fait rien d'autre (dans le graphe, un neurone s'ouvrait sous le doigt);
 *   les boutons des barres, eux, font aussi leur action;
 * - à la souris : le clic garde son effet (cliquer une autre fiche l'ouvre à la place), et tourner ou glisser ne ferme rien;
 * - un texte commencé dans une fenêtre d'atelier n'est jamais perdu : elle reste ouverte et le dit.
 * Le premier lancement (#assistant) et les écrans entiers ne sont pas des fenêtres : ils gardent leur bouton. */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const visible = (s) => { const e = $(s); return e && !e.hidden ? e : null; };
  const E = () => window.S2BEcrins || {};
  const corps = document.body.classList;
  // ce qui n'est « à côté » de rien : messages, questions, bandeau d'essai
  const NEUTRE = '.toasts, .bandeau, .micro-bulle, #ouverture, #assistant, .veille-barre';
  // les barres : au doigt aussi, leurs boutons agissent du premier coup
  const BARRES = '.barre, .c3d-options, .atlas-navigation, .atlas-commandes, .atlas-x, .bouton-plein, .vues-menu, .fermer';
  // un texte tapé par la personne (pas celui que l'appli y a mis) et pas encore effacé
  const tapes = new WeakSet();
  window.addEventListener('input', (e) => { if (e.isTrusted && e.target.matches && e.target.matches('textarea, input') && !/^(search|checkbox|radio|range|color|file)$/.test(e.target.type)) tapes.add(e.target); }, true);
  const texteCommence = (z) => [...z.querySelectorAll('textarea, input')].some((c) => tapes.has(c) && c.offsetParent && c.value.trim());

  /** Les fenêtres ouvertes, celle du dessus d'abord : { dedans(cible, x, y), fermer() }. */
  function couches() {
    const l = [];
    const d = [...document.querySelectorAll('dialog[open]')].pop();
    if (d) {  // une question ou une lecture : à côté = sur le fond, hors du cadre
      l.push({ dedans: (c, x, y) => { const r = d.getBoundingClientRect(); return c !== d ? d.contains(c) : x >= r.left && x <= r.right && y >= r.top && y <= r.bottom; },
        fermer: () => { if (texteCommence(d)) return; d.dispatchEvent(new Event('cancel', { cancelable: true })); if (d.open && d.classList.contains('question')) d.close(); } });
      return l;  // rien d'autre n'est atteignable sous une question
    }
    for (const s of ['#envoi-lien', '#copie-telephone']) { const b = visible(s); if (b) l.push({ dedans: (c) => b !== c && b.contains(c), fermer: () => { b.hidden = true; } }); }
    const fen = visible('#fenetre');
    if (fen) l.push({ dedans: (c) => !!c.closest('#fenetre .assistant-boite, .c3d-options'), fermer: () => {
      if (texteCommence(fen)) { if (window.S2B) window.S2B.toast(_t('Ton texte n’est pas enregistré : ferme la fenêtre avec « × » si tu n’en veux plus.')); return; }
      $('#fenetre-fermer').click(); } });
    if (corps.contains('cerveau3d-ouvert') && !corps.contains('atlas-ouvert')) {
      if (E().ouverte && E().ouverte() && !fen) l.push({ dedans: (c) => !!c.closest('.c3d-ecrin, .c3d-options'), fermer: () => E().toutFermer() });
    } else {
      const p = [...document.querySelectorAll('.panneau.ouvert')];
      if (p.length) l.push({ panneau: true, dedans: (c) => !!c.closest('.panneau'), fermer: () => p.forEach((x) => { if (x.classList.contains('ouvert')) window.S2B.basculerPanneau(x.id, false); }) });
    }
    const nav = visible('.atlas-console');
    if (nav && corps.contains('atlas-ouvert')) l.push({ dedans: (c) => nav.contains(c) || !!c.closest('.atlas-commande-navigation, .panneau'), fermer: () => $('.atlas-commande-navigation').click() });
    if (corps.contains('recherche-ouverte') && tactile()) l.push({ dedans: (c) => !!c.closest('.recherche, #btn-chercher, .panneau'), fermer: () => {
      const c = $('#recherche'); if (c.value) { c.value = ''; c.dispatchEvent(new Event('input', { bubbles: true })); } c.blur(); corps.remove('recherche-ouverte'); } });
    return l;
  }
  const tactile = () => matchMedia('(pointer: coarse)').matches;

  let geste = null, ouvertures = 0;
  window.addEventListener('s2b-panneau', (e) => { if (e.detail && e.detail.ouvert) ouvertures += 1; });
  window.addEventListener('pointerdown', (e) => {
    geste = null;
    if (e.button > 0 || !e.isPrimary || !(e.target instanceof Element) || e.target.closest(NEUTRE)) return;
    const c = couches()[0]; if (!c || c.dedans(e.target, e.clientX, e.clientY)) return;
    geste = { c, x: e.clientX, y: e.clientY, t: performance.now(), ouvertures, avaler: e.pointerType === 'touch' && !e.target.closest(BARRES) && !e.target.closest('dialog'),
      attendre: !!e.target.closest('canvas, button, a, li, [role="button"]') };
    if (geste.avaler) e.stopImmediatePropagation();
  }, true);
  ['touchstart', 'touchend', 'pointerup', 'mousedown', 'mouseup'].forEach((t) => window.addEventListener(t, (e) => { if (geste && geste.avaler) e.stopImmediatePropagation(); }, true));
  window.addEventListener('click', (e) => {
    const g = geste; geste = null; if (!g) return;
    if (g.avaler) { e.stopImmediatePropagation(); e.preventDefault(); }
    if (Math.hypot(e.clientX - g.x, e.clientY - g.y) > 8 || performance.now() - g.t > 900) return;  // c'était un glissement
    // le clic a pu ouvrir autre chose à la place (une autre fiche, un autre panneau) : alors on ne ferme rien
    const finir = () => { if (g.ouvertures === ouvertures) g.c.fermer(); };
    if (g.avaler) finir(); else setTimeout(finir, g.attendre ? 220 : 0);
  }, true);
})();
