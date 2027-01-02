/* Fenêtres du cerveau (TASK-088, OWNER : « quand on clique sur une option, une fenêtre superposée centrée… personnalise
 * chaque fenêtre de chaque option »). Quand l'accueil Cerveau est ouvert, chaque option ouvre une vitre centrée devant
 * le cerveau (qui se floute derrière), avec son emblème lumineux, sa couleur, une phrase et ses chiffres du moment.
 * - Apprendre, Évolution, Mutations, Réglages, Apparence, une fiche : ce sont les panneaux d'avant, présentés au centre
 *   (rien n'est recréé : leurs boutons, champs et chargements restent ceux d'app.js et atelier.js);
 * - Boîte à outils, Journal, Mes projets, Nouveau : la fenêtre d'atelier (#fenetre), habillée de la même façon;
 * - Fiches : une galerie propre au cerveau (recherche, domaines, aperçus); le tableau complet reste à un clic;
 * - hors de l'accueil Cerveau (tableau, graphe, atlas), les panneaux gardent leur place sur le côté.
 * Rien n'est envoyé nulle part. */
(() => {
  'use strict';
  const _t = window._t || ((s, ...a) => s.replace(/\{(\d+)\}/g, (m, i) => (a[i] != null ? a[i] : m)));
  const S = () => window.S2B || {};
  const C3D = () => window.S2BCerveau3D || {};
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const NS = 'http://www.w3.org/2000/svg';
  const dansCerveau = () => document.body.classList.contains('cerveau3d-ouvert');
  const nombre = (sel) => { const e = document.querySelector(sel); const n = parseInt(e && !e.hidden ? e.textContent : '0', 10); return Number.isFinite(n) ? n : 0; };

  // ------------------------------------------------------------ les emblèmes : un petit organisme lumineux par option
  // (tracés au trait, pathLength=1 pour qu'ils se dessinent à l'ouverture)
  const EMBLEMES = {
    // l'hippocampe (ce qui vient d'arriver) : une spirale de cheval de mer, des grains qui y tombent
    apprendre: '<path d="M38 54c-11 0-18-8-18-17s7-15 15-15 12 5 12 11-4 9-9 9-7-3-7-7 3-5 5-5"/><path d="M20 10v6M30 6v8M40 9v5"/><circle cx="20" cy="20" r="1.4" class="g"/><circle cx="30" cy="17" r="1.4" class="g"/><circle cx="40" cy="17" r="1.4" class="g"/>',
    // une constellation de fiches reliées
    fiches: '<path d="M12 44l12-14 14 6 12-18M24 30l-4-16M38 36l2 16"/><circle cx="12" cy="44" r="3"/><circle cx="24" cy="30" r="3.4"/><circle cx="38" cy="36" r="3"/><circle cx="50" cy="18" r="3.4"/><circle cx="20" cy="14" r="2.4"/><circle cx="40" cy="52" r="2.4"/>',
    // une cellule d'abeille : des outils rangés
    boite: '<path d="M32 8l20 12v24L32 56 12 44V20z"/><path d="M32 22l9 5v10l-9 5-9-5V27z"/><path d="M32 8v14M52 20l-11 7M52 44l-11-7M32 56V42M12 44l11-7M12 20l11 7"/>',
    // une pousse qui se ramifie : il grandit
    evolution: '<path d="M32 58V30M32 44c-8 0-14-5-16-12M32 36c7 0 12-5 14-11M32 30c0-8 3-14 8-18M32 30c-3-7-8-11-14-12"/><circle cx="16" cy="32" r="2" class="g"/><circle cx="46" cy="25" r="2" class="g"/><circle cx="40" cy="12" r="2" class="g"/><circle cx="18" cy="18" r="2" class="g"/>',
    // une double hélice : il change
    mutations: '<path d="M22 6c0 12 20 14 20 26s-20 14-20 26M42 6c0 12-20 14-20 26s20 14 20 26"/><path d="M25 14h14M23 24h18M23 40h18M25 50h14"/>',
    // une méduse dont les tentacules sont des curseurs
    reglages: '<path d="M14 30c0-11 8-18 18-18s18 7 18 18z"/><path d="M20 30v22M32 30v26M44 30v20"/><circle cx="20" cy="44" r="3"/><circle cx="32" cy="38" r="3"/><circle cx="44" cy="46" r="3"/>',
    // un prisme : les couleurs
    apparence: '<path d="M32 10l20 36H12z"/><path d="M6 30l20 2M38 30l20-6M38 34l20 4M38 38l20 12"/>',
    // trois planètes autour d'un cœur : le reste
    plus: '<circle cx="32" cy="32" r="5"/><ellipse cx="32" cy="32" rx="24" ry="10" transform="rotate(-24 32 32)"/><circle cx="12" cy="40" r="3" class="g"/><circle cx="52" cy="24" r="3" class="g"/><circle cx="40" cy="44" r="2.4" class="g"/>',
    // une feuille ouverte : lire une fiche
    fiche: '<path d="M32 14c-8-6-18-6-24-4v38c6-2 16-2 24 4 8-6 18-6 24-4V10c-6-2-16-2-24 4z"/><path d="M32 14v38M14 22h10M14 30h10M40 22h10M40 30h10"/>',
    journal: '<rect x="14" y="8" width="36" height="48" rx="4"/><path d="M22 20h20M22 30h20M22 40h12"/>',
    projets: '<path d="M22 18L8 32l14 14M42 18l14 14-14 14M36 12l-8 40"/>',
    nouveau: '<circle cx="24" cy="32" r="12"/><circle cx="40" cy="32" r="12"/><circle cx="24" cy="32" r="2" class="g"/><circle cx="40" cy="32" r="2" class="g"/>',
    lobes: '<circle cx="24" cy="26" r="12"/><circle cx="40" cy="38" r="12"/>',
    aide: '<circle cx="32" cy="32" r="22"/><path d="M25 26c0-5 3-8 7-8s7 3 7 7c0 6-7 6-7 12M32 44v2"/>',
  };

  // chaque option : sa lueur, son titre, une phrase, et ce qu'elle dit d'elle en ce moment
  const OPTIONS = {
    apprendre: { teinte: '#f2c94c', titre: _t('Apprendre'), phrase: _t('Ajoute des liens, des vidéos ou des documents.'),
      chiffres: async () => {
        const tr = (C3D()._etat && C3D()._etat().travail) || null, n = nombre('#badge-file');
        const lignes = [];
        const enf = window.S2BEnfant ? await window.S2BEnfant.etat().catch(() => null) : null;
        if (enf && enf.actif) {  // TASK-090 : sur un enfant, c'est la mère qui apprend
          lignes.push(enf.en_ligne ? _t('Les liens partent à {0}, qui fait les fiches', enf.nom) : _t('{0} injoignable : les liens attendent ici', enf.nom));
          if (enf.en_attente) lignes.push(_t('{0} en attente', enf.en_attente));
          return lignes;
        }
        if (tr) lignes.push(tr.etape ? _t('En train d’apprendre : étape {0} sur 5', tr.etape) : _t('En train de préparer'));
        lignes.push(n ? _t('{0} en attente', n) : _t('Rien en attente'));
        return lignes;
      } },
    fiches: { teinte: '#6fe3ff', titre: _t('Fiches'), phrase: _t('Toutes tes fiches, par domaine.'),
      chiffres: () => { const d = S().donnees && S().donnees(); if (!d) return []; return [_t('{0} fiches', (d.neurones || []).length), _t('{0} domaines', (d.regions || []).length)]; } },
    boite: { teinte: '#b69cff', titre: _t('Boîte à outils'), phrase: _t('Les prompts, skills et outils tirés de tes vidéos ou ajoutés par toi.'),
      chiffres: async () => {
        try { const d = await fetch('/api/boite').then((r) => r.json()); const e = d.elements || [];
          return [_t('{0} outils', e.length), _t('{0} adoptés', e.filter((x) => x.etat === 'adopte').length)]; } catch { return []; }
      } },
    evolution: { teinte: '#6ee7a8', titre: _t('Évolution'), phrase: _t('Niveaux, jalons et histoire.'),
      chiffres: () => [] },  // le niveau est la première chose du panneau : pas deux fois
    mutations: { teinte: '#ff8fd0', titre: _t('Auto-amélioration'), phrase: _t('Améliorations proposées. Rien ne change sans ton accord.'), garderResume: true,
      chiffres: () => { const n = nombre('#badge-mutations'); return [n ? _t('{0} propositions', n) : _t('Aucune nouvelle proposition')]; } },
    reglages: { teinte: '#9fb4ff', titre: _t('Réglages'), phrase: _t('Tout s’enregistre dès que tu changes quelque chose.'), chiffres: () => [] },
    apparence: { teinte: '#ffb38a', titre: _t('Apparence'), phrase: _t('Couleurs, fonds et lumière : seulement la façon de montrer tes fiches.'), chiffres: () => [] },
    plus: { teinte: '#cfe6ff', titre: _t('Plus'), phrase: _t('Autres outils.'), chiffres: () => [] },
    fiche: { teinte: '#6fe3ff', titre: null, phrase: null, chiffres: () => [] },
    lobes: { teinte: '#8fe3ff', titre: null, phrase: null, chiffres: () => [] },
    aide: { teinte: '#cfe6ff', titre: null, phrase: null, chiffres: () => [] },
    journal: { teinte: '#9fb4ff', titre: _t('Journal'), phrase: _t('Activité et erreurs.'), chiffres: () => [] },
    projets: { teinte: '#7fd6ff', titre: _t('Mes projets'), phrase: _t('Tes projets de code et leur cerveau.'), chiffres: () => [] },
    nouveau: { teinte: '#6ee7a8', titre: _t('Nouveau cerveau'), phrase: _t('Un cerveau ou un projet de plus, depuis tes modèles.'), chiffres: () => [] },
    fenetre: { teinte: '#8fe3ff', titre: null, phrase: null, chiffres: () => [] },
  };
  const PANNEAUX = { 'panneau-apprendre': 'apprendre', 'panneau-evolution': 'evolution', 'panneau-mutations': 'mutations',
    'panneau-reglages': 'reglages', 'panneau-apparence': 'apparence', 'panneau-fiche': 'fiche', 'panneau-lobe': 'lobes', 'panneau-aide': 'aide' };

  function embleme(cle) {
    const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 64 64'); s.setAttribute('aria-hidden', 'true');
    s.classList.add('ecrin-embleme'); s.innerHTML = EMBLEMES[cle] || EMBLEMES.plus;
    s.querySelectorAll('path, circle, rect, ellipse').forEach((x, i) => { x.setAttribute('pathLength', '1'); x.style.setProperty('--i', i); });
    return s;
  }
  // l'en-tête d'une vitre : l'emblème, le titre, la phrase, les chiffres
  function entete(cle, titre) {
    const o = OPTIONS[cle] || OPTIONS.fenetre;
    const t = elt('header', 'ecrin-tete'); t.dataset.cle = cle;
    const texte = elt('div', 'ecrin-texte');
    const h = elt('h2', 'ecrin-titre', titre || o.titre || ''); texte.append(h);
    if (o.phrase) texte.append(elt('p', 'ecrin-phrase', o.phrase));
    const ch = elt('p', 'ecrin-chiffres'); texte.append(ch);
    t.append(embleme(cle), texte);
    majChiffres(t, cle);
    return t;
  }
  async function majChiffres(tete, cle) {
    const o = OPTIONS[cle]; const ch = tete && tete.querySelector('.ecrin-chiffres'); if (!o || !ch) return;
    let v = []; try { v = await o.chiffres(); } catch { v = []; }
    ch.replaceChildren(...(v || []).map((x) => elt('span', '', x)));
    ch.hidden = !(v && v.length);
  }
  const teinter = (el, cle) => { el.style.setProperty('--ecrin', (OPTIONS[cle] || OPTIONS.fenetre).teinte); el.dataset.ecrin = cle; };

  // ------------------------------------------------------------ le voile : il assombrit à peine le cerveau, qui reste
  // visible derrière la vitre. Il est posé dans le cerveau, sous les options : on passe d'une option à l'autre sans
  // fermer (la vitre d'avant rentre dans le cerveau, la nouvelle en sort).
  const voile = elt('div', 'ecrin-voile'); voile.hidden = true;
  const racine = document.getElementById('cerveau3d');
  if (racine) racine.insertBefore(voile, racine.querySelector('.c3d-options')); else document.body.appendChild(voile);
  let origine = null, fenetreCle = null;  // d'où sort la vitre (un point du cerveau)
  const atelierOuvert = () => { const f = document.getElementById('fenetre'); return !!(f && !f.hidden); };
  const fermerAtelier = () => { if (atelierOuvert()) document.getElementById('fenetre-fermer')?.click(); };
  // appelé par le clic d'une option, avant son action. Vrai : la vitre de cette option était ouverte, elle se referme.
  function depuis(cle, bouton) {
    origine = null;
    if (cle === galerieCle && !galerie.hidden && !galerie.classList.contains('ecrin-sort')) { fermerGalerie(); majVoile(); return true; }
    if (atelierOuvert() && fenetreCle === cle) { fermerAtelier(); return true; }
    if (atelierOuvert()) fermerAtelier();
    if (cle !== 'plus') { const p = document.querySelector('.c3d-plus'); if (p && !p.hidden && !p.contains(bouton)) p.hidden = true; }
    const ici = C3D().eveil ? C3D().eveil(cle) : null;  // la région de l'option s'allume en circuit
    if (ici) {
      // le cerveau recule un peu quand une vitre s'ouvre : le point de départ suit ce recul
      const k = document.body.classList.contains('ecrin-ouvert') ? 1 : RECUL;
      origine = { x: innerWidth / 2 + (ici.x - innerWidth / 2) * k, y: innerHeight / 2 + (ici.y - innerHeight / 2) * k };
    } else if (bouton) { const r = bouton.getBoundingClientRect(); origine = { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }
    return false;
  }
  const RECUL = 0.9;
  function lancer(el) {
    // le centre de la vitre posée (sa mise en page, sans l'animation en cours)
    let cx = el.offsetWidth / 2, cy = el.offsetHeight / 2;
    for (let n = el; n; n = n.offsetParent) { cx += n.offsetLeft; cy += n.offsetTop; }
    const o = origine || { x: innerWidth / 2, y: innerHeight / 2 };
    el.style.setProperty('--bx', `${Math.round(o.x - cx)}px`); el.style.setProperty('--by', `${Math.round(o.y - cy)}px`);
    el.classList.remove('ecrin-entre', 'ecrin-sort'); void el.offsetWidth; el.classList.add('ecrin-entre');
    origine = null;
  }
  const ouverts = () => [...document.querySelectorAll('.panneau.ouvert.c3d-ecrin')];
  function majVoile() {
    const actif = dansCerveau() && (ouverts().length || (!galerie.hidden && !galerie.classList.contains('ecrin-sort')) || plusOuvert());
    const f = document.getElementById('fenetre'), atelierOuvert = dansCerveau() && f && !f.hidden;  // elle a son propre fond
    voile.hidden = !actif; document.body.classList.toggle('ecrin-ouvert', !!(actif || atelierOuvert));
    if (C3D().reculer) C3D().reculer(!!(actif || atelierOuvert));
  }
  const plusOuvert = () => { const p = document.querySelector('.c3d-plus'); return !!(p && !p.hidden); };
  function toutFermer() {
    ouverts().forEach((p) => S().basculerPanneau && S().basculerPanneau(p.id, false));
    fermerGalerie(); fermerAtelier();
    const p = document.querySelector('.c3d-plus'); if (p && !p.hidden) { p.hidden = true; }
    majVoile();
  }
  voile.addEventListener('mousedown', toutFermer);
  addEventListener('keydown', (e) => {
    if (e.key !== 'Escape' || !dansCerveau() || (window.S2BMicro && window.S2BMicro.actif())) return;  // on parle : Échap arrête le micro, pas la fenêtre
    if (!galerie.hidden) {
      if (filtre.domaine && galerieCle === 'fiches') entrer(null); else { fermerGalerie(); majVoile(); }  // de la catégorie à toutes, puis au cerveau
      e.stopPropagation(); return;
    }
    const p = ouverts(); if (p.length) { p.forEach((x) => S().basculerPanneau(x.id, false)); e.stopPropagation(); }
  }, true);

  // ------------------------------------------------------------ les panneaux d'avant, présentés au centre
  window.addEventListener('s2b-panneau', (ev) => {
    const { id, ouvert } = ev.detail || {}; const cle = PANNEAUX[id]; if (!cle) return;
    const p = document.getElementById(id); if (!p) return;
    if (ouvert && dansCerveau()) {
      // une seule vitre à la fois
      ouverts().forEach((x) => { if (x !== p) S().basculerPanneau(x.id, false); });
      fermerGalerie();
      p.classList.add('c3d-ecrin'); teinter(p, cle); p.classList.toggle('ecrin-garde-resume', !!(OPTIONS[cle] || {}).garderResume);
      let t = p.querySelector(':scope > .ecrin-tete');
      const titre = undefined;
      const o = OPTIONS[cle] || {};
      if (o.titre && !t) { t = entete(cle, titre); const f = p.querySelector(':scope > .fermer'); f ? f.after(t) : p.prepend(t); }
      else if (t) majChiffres(t, cle);
      // une fiche ouverte depuis la galerie : un retour vers la galerie
      let retour = p.querySelector(':scope > .ecrin-retour');
      if (cle === 'fiche') {
        if (!retour) { retour = elt('button', 'ecrin-retour', _t('Retour')); retour.type = 'button'; retour.addEventListener('click', () => { S().basculerPanneau(id, false); ouvrirGalerie(); }); const f = p.querySelector(':scope > .fermer'); f ? f.after(retour) : p.prepend(retour); }
        retour.hidden = !depuisGalerie; if (depuisGalerie) retour.textContent = nomRetour(); depuisGalerie = false;
      }
      lancer(p); p.scrollTop = 0;
    } else if (!ouvert) p.classList.remove('ecrin-entre');
    requestAnimationFrame(majVoile);
  });
  // quitter l'accueil Cerveau (tableau, graphe, atlas) : les panneaux reprennent leur place sur le côté
  new MutationObserver(() => { if (!dansCerveau()) { document.querySelectorAll('.c3d-ecrin').forEach((p) => p.classList.remove('c3d-ecrin', 'ecrin-entre')); fermerGalerie(); } majVoile(); })
    .observe(document.body, { attributes: true, attributeFilter: ['class'] });
  // rafraîchir les chiffres d'Apprendre pendant qu'il apprend
  window.addEventListener('s2b-travail', () => { const t = document.querySelector('#panneau-apprendre.ouvert > .ecrin-tete'); if (t) majChiffres(t, 'apprendre'); });

  // ------------------------------------------------------------ la fenêtre d'atelier (#fenetre) habillée de la même façon
  let prochaine = null;  // l'option qui vient d'ouvrir la fenêtre d'atelier (boîte, journal, projets, nouveau)
  const fen = document.getElementById('fenetre');
  if (fen) {
    const boite = fen.querySelector('.assistant-boite');
    new MutationObserver(() => {
      majVoile();
      if (fen.hidden) { fenetreCle = null; boite.classList.remove('c3d-ecrin', 'ecrin-entre'); fen.classList.remove('ecrin-fond'); boite.querySelector(':scope > .ecrin-tete')?.remove(); return; }
      if (!dansCerveau() || boite.querySelector(':scope > .ecrin-tete')) return;
      const cle = prochaine || 'fenetre'; prochaine = null; fenetreCle = cle;
      fermerGalerie();
      ouverts().forEach((x) => S().basculerPanneau(x.id, false));
      boite.classList.add('c3d-ecrin'); fen.classList.add('ecrin-fond'); teinter(boite, cle);
      const titre = OPTIONS[cle] && OPTIONS[cle].titre ? null : (document.getElementById('fenetre-titre') || {}).textContent;
      const t = entete(cle, titre); const f = boite.querySelector(':scope > .fermer'); f ? f.after(t) : boite.prepend(t);
      lancer(boite);
    }).observe(fen, { attributes: true, attributeFilter: ['hidden'] });
    // la fenêtre change d'étape sans se refermer (« Tri terminé » → « Décider une à une ») : le titre visible suit
    const source = document.getElementById('fenetre-titre');
    if (source) new MutationObserver(() => { const h = boite.querySelector(':scope > .ecrin-tete .ecrin-titre'); if (h && source.textContent && !(OPTIONS[fenetreCle] && OPTIONS[fenetreCle].titre)) h.textContent = source.textContent; })
      .observe(source, { childList: true, characterData: true, subtree: true });
  }

  // ------------------------------------------------------------ Fiches : la galerie du cerveau
  const galerie = elt('section', 'ecrin-galerie c3d-ecrin'); galerie.hidden = true; teinter(galerie, 'fiches');
  galerie.tabIndex = -1; galerie.setAttribute('role', 'dialog'); galerie.setAttribute('aria-modal', 'true'); galerie.setAttribute('aria-label', _t('Fiches'));
  document.body.appendChild(galerie);
  // filtre.domaine : la catégorie où on est entré (null : toutes). Une vitre ouverte depuis une option repart de tout;
  // le retour d'une fiche, lui, retrouve la même catégorie, la même recherche et la même hauteur.
  let filtre = { texte: '', domaine: null, haut: 0 }, depuisGalerie = false, galerieCle = 'fiches';
  const tactile = matchMedia('(pointer: coarse)').matches;
  const normal = (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  const dateCourte = (s) => {
    const d = new Date(s); if (!s || Number.isNaN(+d)) return '';
    const jours = Math.floor((Date.now() - d) / 864e5);
    if (jours < 1) return _t('aujourd’hui'); if (jours < 2) return _t('hier'); if (jours < 30) return _t('il y a {0} jours', jours);
    return d.toLocaleDateString(document.documentElement.lang || 'fr', { day: 'numeric', month: 'short', year: 'numeric' });
  };
  // de : l'option d'où on vient ('fiches', 'boite'); domaine : la catégorie où entrer tout de suite; rien : on revient
  function ouvrirGalerie(de, domaine) {
    if (!dansCerveau()) { window.S2BTableau && window.S2BTableau.ouvrir(); return; }
    ouverts().forEach((x) => S().basculerPanneau(x.id, false));
    if (de) { filtre = { texte: '', domaine: domaine || null, haut: 0 }; galerieCle = de; }
    dessinerGalerie();
    clearTimeout(minuterieSort); galerie.classList.remove('ecrin-sort');
    galerie.classList.add('c3d-ecrin');  // retirée en quittant le cerveau (Graphe, Fiches du haut) : sans elle, la vitre revenait sans cadre
    galerie.hidden = false; lancer(galerie); majVoile();
    // au doigt, le clavier ne s'ouvre jamais tout seul : on voit d'abord les fiches (OWNER, 29 déc.)
    requestAnimationFrame(() => { const c = galerie.querySelector('.ecrin-recherche'); (tactile || !c ? galerie : c).focus({ preventScroll: true }); });
  }
  // entrer dans une catégorie, ou revenir à toutes : même vitre, contenu redessiné
  function entrer(nom) {
    filtre = { texte: '', domaine: nom, haut: 0 };
    dessinerGalerie(); galerie.focus({ preventScroll: true });
  }
  let enAttente = false;  // la galerie est ouverte, mais les fiches n'ont pas fini d'arriver : on le dit (jamais « 0 fiches » ni « vide »)
  for (const quand of ['s2b-graphe', 's2b-lecture']) window.addEventListener(quand, () => { if (enAttente && !galerie.hidden) { const dedans = galerie.contains(document.activeElement); dessinerGalerie(); if (dedans) galerie.focus({ preventScroll: true }); } });
  function dessinerGalerie() {
    enAttente = !(S().donnees && S().donnees());
    const d = (S().donnees && S().donnees()) || {}, regions = d.regions || [], fiches = d.neurones || [];
    const couleur = new Map(regions.map((r) => [r.nom, r.couleur])), libelle = new Map(regions.map((r) => [r.nom, r.libelle || r.nom]));
    const dom = filtre.domaine, nomDom = dom ? (galerieCle === 'boite' ? _t('Boîte à outils') : libelle.get(dom) || dom) : '';
    galerie.replaceChildren(); galerie.classList.toggle('dans-domaine', !!dom);
    const fermer = elt('button', 'fermer', '×'); fermer.type = 'button'; fermer.setAttribute('aria-label', _t('Fermer'));
    fermer.addEventListener('click', () => { fermerGalerie(); majVoile(); });
    galerie.append(fermer);
    if (!dom) galerie.append(entete('fiches'));
    else {  // dans une catégorie : un retour bien visible, son nom, son nombre de fiches
      const t = elt('header', 'ecrin-dedans'); t.style.setProperty('--d', couleur.get(dom) || '#6fe3ff');
      const r = elt('button', 'ecrin-remonter', _t('Toutes les catégories')); r.type = 'button'; r.addEventListener('click', () => { galerieCle = 'fiches'; entrer(null); });
      const h = elt('h2', 'ecrin-titre'); h.append(elt('i'), document.createTextNode(nomDom));
      t.append(r, h); galerie.append(t);
    }
    // la recherche : partout, ou seulement dans la catégorie où on est
    const outils = elt('div', 'ecrin-outils');
    const champ = elt('input', 'ecrin-recherche'); champ.type = 'search'; champ.enterKeyHint = 'search'; champ.autocomplete = 'off'; champ.value = filtre.texte;
    champ.placeholder = dom ? _t('Chercher dans {0}…', nomDom) : _t('Chercher dans toutes tes fiches…');
    champ.setAttribute('aria-label', dom ? _t('Chercher dans {0}', nomDom) : _t('Chercher dans toutes tes fiches'));
    outils.append(champ);
    if (window.S2BMicro) window.S2BMicro.dansChamp(outils, champ);
    const corps = elt('div', 'ecrin-corps');  // tout ce qui défile
    const domaines = elt('div', 'ecrin-domaines'); domaines.setAttribute('role', 'group'); domaines.setAttribute('aria-label', _t('Catégories'));
    if (!dom) {
      regions.filter((r) => !r.lobe).slice().sort((a, b) => (b.fiches || 0) - (a.fiches || 0)).forEach((r) => {
        const b = elt('button', 'ecrin-domaine'); b.type = 'button'; b.style.setProperty('--d', r.couleur || '#cfe6ff');
        b.append(elt('i'), elt('span', '', r.libelle || r.nom), elt('small', '', String(r.fiches || 0)));
        b.addEventListener('click', () => entrer(r.nom)); domaines.append(b);
      });
      corps.append(domaines);
    }
    const sousTitre = elt('h3', 'ecrin-sous-titre'), ailleurs = elt('button', 'ecrin-ailleurs'); ailleurs.type = 'button'; ailleurs.hidden = true;
    ailleurs.addEventListener('click', () => { const t = filtre.texte; galerieCle = 'fiches'; filtre = { texte: t, domaine: null, haut: 0 }; dessinerGalerie(); galerie.focus({ preventScroll: true }); });
    const grille = elt('div', 'ecrin-grille'), vide = elt('p', 'ecrin-vide'); vide.hidden = true;
    const suite = elt('button', 'bouton petit ecrin-suite'); suite.type = 'button'; suite.hidden = true;
    const titreMoins = elt('h3', 'ecrin-sous-titre ecrin-titre-moins'), grilleMoins = elt('div', 'ecrin-grille ecrin-moins');  // un peu moins proches (TASK-122)
    titreMoins.hidden = grilleMoins.hidden = true;
    corps.append(sousTitre, vide, ailleurs, grille, suite, titreMoins, grilleMoins);
    const pied = elt('div', 'ecrin-pied'), compte = elt('span', 'ecrin-compte'); compte.setAttribute('role', 'status');
    const tout = elt('button', 'bouton petit', _t('Ouvrir le tableau complet')); tout.type = 'button';
    tout.addEventListener('click', () => { fermerGalerie(); majVoile(); window.S2BTableau && window.S2BTableau.ouvrir(); });
    pied.append(compte, tout);
    galerie.append(outils, corps, pied);

    const parId = new Map(fiches.map((f) => [f.id, f])), LOT = tactile ? 40 : 120;
    const tri = (l) => l.sort((a, b) => String(b.date || '').localeCompare(String(a.date || '')));
    const ici = (f) => !dom || f.categorie === dom;
    const contient = (f, mots) => { const t = normal(`${f.titre} ${f.resume} ${f.sous_categorie}`); return mots.every((m) => t.includes(m)); };
    let liste = [], montrees = 0;
    function montrerMoins(l) {
      titreMoins.hidden = grilleMoins.hidden = !l.length;
      titreMoins.textContent = liste.length ? _t('Autres résultats') : _t('Aucun résultat exact. Suggestions :');
      if (l.length) { vide.hidden = true; sousTitre.hidden = sousTitre.hidden || !liste.length; }
      grilleMoins.replaceChildren(...l.map((f) => carte(f, couleur.get(f.categorie), dom ? f.sous_categorie || nomDom : libelle.get(f.categorie))));
    }
    function ajouter(n) {
      const lot = liste.slice(montrees, montrees + n); montrees += lot.length;
      grille.append(...lot.map((f) => carte(f, couleur.get(f.categorie), dom ? f.sous_categorie || nomDom : libelle.get(f.categorie))));
      suite.hidden = montrees >= liste.length; suite.textContent = _t('Voir plus ({0} restantes)', liste.length - montrees);
    }
    let lot = 0;
    function montrer(l, n) {
      liste = l; montrees = 0; grille.replaceChildren();
      // les premières cartes tout de suite, les autres par petits paquets entre deux images : dessinées d'un coup, elles
      // figeaient le cerveau une centaine de millisecondes pendant que la vitre s'ouvre (TASK-152)
      const voulu = Math.min(n || LOT, l.length), moi = ++lot, calme = window.requestIdleCallback || ((f) => setTimeout(f, 60));
      ajouter(n ? voulu : Math.min(voulu, 24));
      const suivre = () => { if (moi !== lot || !grille.isConnected || montrees >= voulu) return; ajouter(Math.min(12, voulu - montrees)); calme(suivre, { timeout: 400 }); };
      if (montrees < voulu) { suite.hidden = true; setTimeout(suivre, 700); }
      const q = filtre.texte.trim(), mots = normal(q).split(/\s+/).filter(Boolean);
      domaines.hidden = !!q; sousTitre.hidden = !!dom && !q;
      sousTitre.textContent = q ? _t('Résultats') : _t('Les plus récentes');
      if (enAttente) {  // des cartes vides à leur place, plutôt qu'un faux zéro
        sousTitre.hidden = false; sousTitre.textContent = S().lecture && S().lecture().echec ? _t('Ton cerveau ne répond pas') : _t('Chargement de tes fiches…'); vide.hidden = true; suite.hidden = true; compte.textContent = '';
        grille.replaceChildren(...Array.from({ length: 6 }, () => { const c = elt('div', 'ecrin-carte ecrin-fantome'); c.setAttribute('aria-hidden', 'true'); c.append(elt('div', 'ecrin-vue'), elt('div', 'ecrin-carte-texte')); return c; }));
        return;
      }
      vide.hidden = !!l.length;
      vide.textContent = !fiches.length ? _t('Ton cerveau est encore vide. Ajoute une vidéo : la première fiche apparaîtra ici.')
        : !q ? (galerieCle === 'boite' ? _t('Ta boîte à outils est encore vide.') : _t('Aucune fiche ici pour l’instant.'))
          : dom ? _t('Rien dans {0} pour « {1} ».', nomDom, q) : _t('Aucune fiche ne correspond. Essaie un autre mot.');
      const dehors = dom && q ? fiches.filter((f) => !ici(f) && contient(f, mots)).length : 0;
      ailleurs.hidden = !dehors; ailleurs.textContent = _t('Chercher dans tout le cerveau ({0} ailleurs)', dehors);
      compte.textContent = _t('{0} fiches', l.length);
    }
    suite.addEventListener('click', () => ajouter(LOT));
    // d'abord ce qu'on a sous la main (titre, résumé), tout de suite; puis le texte complet des fiches (serveur)
    let tour = 0, minuterie = 0;
    function remplir(n) {
      const q = filtre.texte.trim(), mots = normal(q).split(/\s+/).filter(Boolean), moi = ++tour;
      const proches = tri(fiches.filter((f) => ici(f) && contient(f, mots)));
      montrer(proches, n); montrerMoins([]);
      if (q.length < 2) return;
      minuterie = setTimeout(async () => {
        try {
          const r = await fetch(`/api/chercher?q=${encodeURIComponent(q)}&n=100${dom ? `&categorie=${encodeURIComponent(dom)}` : ''}`, { cache: 'no-store' });
          if (!r.ok || moi !== tour) return;
          const vus = new Set(proches.map((f) => f.id)), recus = (await r.json()).resultats || [];
          const fichesDe = (l) => l.map((x) => parId.get(x.chemin)).filter((f) => f && ici(f) && !vus.has(f.id));
          const plus = fichesDe(recus.filter((x) => !x.moins)), moins = fichesDe(recus.filter((x) => x.moins));
          if (moi !== tour) return;
          if (plus.length) montrer([...proches, ...plus], Math.max(LOT, montrees));
          montrerMoins(moins);
        } catch { /* hors ligne : ce qu'on a déjà suffit */ }
      }, 260);
    }
    champ.addEventListener('input', () => { clearTimeout(minuterie); minuterie = setTimeout(() => { filtre.texte = champ.value; corps.scrollTop = 0; remplir(); }, 120); });
    champ.addEventListener('keydown', (e) => { if (e.key === 'Enter') champ.blur(); });  // le clavier du téléphone se range
    let hautMin = 0; corps.addEventListener('scroll', () => { clearTimeout(hautMin); hautMin = setTimeout(() => { filtre.haut = corps.scrollTop; filtre.vues = montrees; }, 120); }, { passive: true });
    const haut = filtre.haut; remplir(filtre.vues); if (haut) requestAnimationFrame(() => { corps.scrollTop = haut; });
  }
  function nomRetour() {
    if (filtre.texte.trim()) return _t('Résultats');
    if (!filtre.domaine) return _t('Toutes les fiches');
    if (galerieCle === 'boite') return _t('Boîte à outils');
    const r = (((S().donnees && S().donnees()) || {}).regions || []).find((x) => x.nom === filtre.domaine); return (r && r.libelle) || filtre.domaine;
  }
  function carte(f, c, lib) {
    const b = elt('button', 'ecrin-carte'); b.type = 'button'; b.style.setProperty('--d', c || '#6fe3ff');
    const vue = elt('div', 'ecrin-vue');
    const dessin = elt('span', 'ecrin-dessin'); if (window.S2BIconeType) dessin.append(window.S2BIconeType(f.type)); vue.append(dessin);  // visible tout de suite; l'image se pose dessus
    if (f.image) {
      const im = elt('img'); im.loading = 'lazy'; im.decoding = 'async'; im.alt = ''; im.addEventListener('load', () => dessin.remove()); im.addEventListener('error', () => im.remove());
      im.src = `/api/image?chemin=${encodeURIComponent(f.image)}`; vue.append(im);
    }
    const txt = elt('div', 'ecrin-carte-texte');
    txt.append(elt('b', '', f.titre || ''));
    const meta = elt('small'); meta.append(elt('i'), elt('span', 'ecrin-ou', lib || f.categorie || ''));
    const quand = dateCourte(f.date); if (quand) meta.append(elt('em', '', quand));
    txt.append(meta);
    b.append(vue, txt);
    b.addEventListener('click', () => {
      const r = b.getBoundingClientRect(); origine = { x: r.left + r.width / 2, y: r.top + r.height / 2 };  // la fiche sort de sa carte
      fermerGalerie(); depuisGalerie = true; S().ouvrirFiche && S().ouvrirFiche(f.id);
    });
    return b;
  }
  // la galerie se replie vers le cerveau avant de disparaître
  let minuterieSort = 0;
  function fermerGalerie() {
    if (galerie.hidden || galerie.classList.contains('ecrin-sort')) return;
    galerie.classList.remove('ecrin-entre'); galerie.classList.add('ecrin-sort');
    clearTimeout(minuterieSort);
    minuterieSort = setTimeout(() => { if (galerie.classList.contains('ecrin-sort')) { galerie.hidden = true; galerie.classList.remove('ecrin-sort'); majVoile(); } }, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : tactile ? 160 : 360);
  }

  // ------------------------------------------------------------ « Plus » : une vitre aussi
  function plus(boite) {
    if (!boite) return;
    if (!boite.querySelector(':scope > .ecrin-tete')) boite.prepend(entete('plus'));
    boite.classList.add('c3d-ecrin'); teinter(boite, 'plus');
    ouverts().forEach((x) => S().basculerPanneau(x.id, false)); fermerGalerie();
    lancer(boite); requestAnimationFrame(majVoile);
  }

  window.S2BEcrins = {
    depuis, fiches: (de = 'fiches', domaine = null) => ouvrirGalerie(de, domaine), plus, majVoile,
    atelier: (cle) => { prochaine = cle; },  // la prochaine fenêtre d'atelier vient de cette option
    // le bouton Retour du téléphone (retour.js) : referme ce qui est devant, une couche à la fois; faux s'il n'y a rien
    toutFermer,  // toucher à côté (fermer_dehors.js)
    ouverte: () => document.body.classList.contains('ecrin-ouvert'),
    reculer: () => {
      const p = ouverts()[0];
      if (p) { const r = p.querySelector(':scope > .ecrin-retour'); if (r && !r.hidden && p.id === 'panneau-fiche') r.click(); else S().basculerPanneau(p.id, false); return true; }
      if (atelierOuvert()) { fermerAtelier(); return true; }
      if (!galerie.hidden && !galerie.classList.contains('ecrin-sort')) { if (filtre.domaine && galerieCle === 'fiches') entrer(null); else { fermerGalerie(); majVoile(); } return true; }
      if (plusOuvert()) { document.querySelector('.c3d-plus').hidden = true; majVoile(); return true; }
      return false;
    },
    _galerie: () => galerie,
  };
})();
