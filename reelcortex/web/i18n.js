/* Langue de l'interface. Les textes sont écrits en français dans le code (c'est leur clé);
   /langue.js (servi par le serveur, chargé juste avant) fournit la langue active et les traductions.
   _t('Texte {0}', x) : texte traduit; _tp(3, 'fiche') : « 3 fiches » / « 3 notes ». */
(() => {
  'use strict';
  const L = window.S2B_LANGUE || { code: 'fr', choix: 'auto', dico: {} };
  const dico = L.dico || {};
  const a = Object.prototype.hasOwnProperty;
  const remplir = (s, args) => (args.length ? s.replace(/\{(\d+)\}/g, (m, i) => (args[+i] != null ? String(args[+i]) : '')) : s);
  window._t = (fr, ...args) => remplir(L.code !== 'fr' && a.call(dico, fr) ? dico[fr] : fr, args);
  window._tm = (k, mot) => window._t(k > 1 ? `${mot}s` : mot);  // le mot seul, accordé
  window._tp = (k, mot) => `${k} ${window._tm(k, mot)}`;
  window.S2B_LOCALE = L.code === 'fr' ? 'fr-CA' : 'en';
  window.S2B_LANG = L.code;
  document.documentElement.lang = L.code;
  if (L.code === 'fr') return;
  // Textes fixes de index.html : chaque nœud de texte et attribut visible dont le texte (sans espaces autour) est une clé.
  const ATTRS = ['title', 'placeholder', 'aria-label', 'data-aide', 'alt'];
  const traduire = (racine) => {
    const w = document.createTreeWalker(racine, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const brut = n.nodeValue; const t = brut.trim();
      if (t && a.call(dico, t)) n.nodeValue = brut.replace(t, dico[t]);
    }
    racine.querySelectorAll('*').forEach((e) => ATTRS.forEach((at) => {
      const v = e.getAttribute(at); if (v && a.call(dico, v.trim())) e.setAttribute(at, dico[v.trim()]);
    }));
  };
  traduire(document.body || document.documentElement);
  if (dico[document.title]) document.title = dico[document.title];
})();
