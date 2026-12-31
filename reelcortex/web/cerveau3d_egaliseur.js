/* L'égaliseur du cerveau (TASK-129). OWNER : « un réglage qu'on puisse ajuster la luminosité de tout et aussi l'activité;
 * des pré-setups que toi tu testes; et qu'on puisse le personnaliser nous autres mêmes, comme un égaliseur ».
 * Un panneau étroit sur le côté : le cerveau reste visible et bouge en direct. Les valeurs vivent dans cerveau3d.js
 * (0 à 200, 100 = d'origine, sauf les rayons, éteints); ici, il n'y a que l'interface, les ambiances toutes prêtes et celles qu'on enregistre. */
(() => {
  'use strict';
  const C = window.S2BCerveau3D; if (!C || !C.poserEq) return;
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const CLE = 's2b-cerveau3d-ambiances', MAX_MIENNES = 12;
  const ORIGINE = C.eqOrigine(), CLES = Object.keys(ORIGINE);

  const GROUPES = [
    [_t('Lumière'), [
      ['tout', _t('Tout ensemble'), _t('Monte ou baisse toute la lumière d’un coup')],
      ['points', _t('Points des fiches'), _t('La force de chaque point : baisse-la si ça éblouit')],
      ['taille', _t('Taille des points'), _t('Petits points fins, ou gros points bien visibles')],
      ['cerveau', _t('Cerveau'), _t('La forme transparente du cerveau')],
      ['liens', _t('Liens'), _t('Les fils entre les fiches')],
      ['lueur', _t('Lueur'), _t('Le halo doux autour de ce qui brille')],
      ['eau', _t('Fond'), _t('La couleur de l’eau, derrière le cerveau')],
      ['rayons', _t('Rayons'), _t('Des rayons de lumière qui descendent dans l’eau; éteints à zéro')]]],
    [_t('Activité'), [
      ['courants', _t('Courants'), _t('Les circuits qui s’allument, au repos et avec la musique')],
      ['mouvement', _t('Mouvement'), _t('Le balancement du cerveau; à zéro, il reste immobile')],
      ['reactions', _t('Réactions'), _t('Ce que fait le cerveau quand tu touches un bouton; à zéro, rien')]]],
  ];
  // Essayées une à une sur un cerveau de 1200 fiches : aucune ne brûle l'image, et chacune se distingue des autres
  const PRETES = [
    ['equilibre', _t('Équilibré'), _t('Le réglage d’origine'), {}],
    ['douce', _t('Douce'), _t('Pour le soir ou une pièce sombre'), { tout: 75, points: 75, lueur: 65, eau: 70, courants: 60, mouvement: 70 }],
    ['fiches', _t('Fiches en vedette'), _t('Tes fiches ressortent, le reste s’efface'), { points: 130, taille: 115, cerveau: 45, liens: 45, lueur: 70, eau: 45, courants: 60 }],
    ['dentelle', _t('Dentelle'), _t('Très fin : on voit le détail du cerveau'), { points: 80, taille: 55, cerveau: 125, liens: 120, lueur: 40, eau: 60 }],
    ['vivante', _t('Vivante'), _t('Plus de courants, plus de mouvement'), { points: 90, cerveau: 80, lueur: 80, eau: 100, courants: 200, mouvement: 150 }],
    ['calme', _t('Calme'), _t('Presque immobile, pour travailler à côté'), { tout: 85, lueur: 60, eau: 40, courants: 0, mouvement: 0 }],
  ].map(([id, nom, aide, v]) => ({ id, nom, aide, v: { ...ORIGINE, ...v } }));

  const lire = () => { try { const l = JSON.parse(localStorage.getItem(CLE) || '[]'); return Array.isArray(l) ? l.filter((x) => x && x.nom && x.v).slice(0, MAX_MIENNES) : []; } catch { return []; } };
  const ecrire = (l) => { try { localStorage.setItem(CLE, JSON.stringify(l)); return true; } catch { return false; } };
  const pareil = (a, b) => CLES.every((k) => Math.round(a[k]) === Math.round(b[k] ?? ORIGINE[k]));
  const toutes = () => [...PRETES, ...lire().map((x) => ({ ...x, mienne: true }))];
  const actuelle = () => { const v = C.eq(); return toutes().find((x) => pareil(v, x.v)) || null; };
  const nom = () => (actuelle() || { nom: _t('Personnalisée') }).nom;

  // ------------------------------------------------------------ le panneau
  const boite = elt('aside', 'c3d-eq'); boite.hidden = true; boite.setAttribute('role', 'dialog'); boite.setAttribute('aria-label', _t('Lumière et activité du cerveau'));
  const tete = elt('div', 'c3d-eq-tete'), titre = elt('h3', '', _t('Lumière et activité')), etat = elt('p', 'c3d-eq-etat'), x = elt('button', 'c3d-eq-x', '×');
  x.type = 'button'; x.setAttribute('aria-label', _t('Fermer')); x.addEventListener('click', () => fermer());
  tete.append(titre, x, etat);
  const choix = elt('div', 'c3d-eq-ambiances'), reglettes = elt('div', 'c3d-eq-reglettes'), pied = elt('div', 'c3d-eq-pied');
  const garder = elt('button', 'bouton petit principal', _t('Enregistrer…')), remettre = elt('button', 'bouton petit', _t('Remettre d’origine'));
  garder.type = remettre.type = 'button'; garder.title = _t('Garder ces réglages comme une ambiance à toi'); remettre.title = _t('Le réglage d’origine');
  pied.append(garder, remettre); boite.append(tete, choix, reglettes, pied); C.racine().append(boite);

  // le dessin d'une ambiance : ses curseurs en petites barres, comme un égaliseur
  const NS = 'http://www.w3.org/2000/svg';
  function barres(v) {
    const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 48 18'); s.setAttribute('aria-hidden', 'true');
    CLES.filter((k) => ORIGINE[k]).forEach((k, i) => { const h = 1.5 + (v[k] ?? ORIGINE[k]) / 200 * 16, b = document.createElementNS(NS, 'rect'); Object.entries({ x: i * 5, y: 18 - h, width: 3, height: h, rx: 1 }).forEach(([a, z]) => b.setAttribute(a, z)); s.append(b); });
    return s;
  }
  const champs = new Map(); let essai = 0;
  GROUPES.forEach(([nomG, l]) => {
    const f = elt('fieldset'); f.append(elt('legend', '', nomG));
    l.forEach(([cle, lib, aide]) => {
      const lab = elt('label', 'c3d-eq-ligne'); lab.title = aide;
      const i = elt('input'); Object.assign(i, { type: 'range', min: '0', max: '200', step: '5' });
      const val = elt('output');
      lab.append(elt('span', '', lib), i, val); f.append(lab); champs.set(cle, { i, val, lab });
      i.addEventListener('input', () => { annulerGlisse(); poser({ [cle]: +i.value }, false); if (cle === 'courants') montrerCourant(); });
      if (cle === 'reactions') i.addEventListener('change', () => { const l = C.reactions(); C.reagir(l[essai++ % l.length]); });  // on voit tout de suite ce que ça donne
      i.addEventListener('change', () => { C.poserEq({}, true); dessinerChoix(); });
      i.addEventListener('dblclick', () => { poser({ [cle]: ORIGINE[cle] }, true); dessinerChoix(); });
    });
    reglettes.append(f);
  });
  function montrer() {
    const v = C.eq();
    champs.forEach(({ i, val }, k) => { const n = Math.round(v[k]); if (+i.value !== n) i.value = String(n); i.style.setProperty('--part', `${n / 2}%`); i.style.setProperty('--repere', `${ORIGINE[k] / 2}%`); val.textContent = String(n); });
    const sansLueur = !C.avecLueur(), l = champs.get('lueur'); l.i.disabled = sansLueur; l.lab.classList.toggle('eteinte', sansLueur);
    l.lab.title = sansLueur ? _t('La lueur est éteinte dans Apparence › Cerveau 3D') : GROUPES[0][1][5][2];
    etat.textContent = _t('Ambiance : {0}', nom());
  }
  function poser(v, ecrit) { C.poserEq(v, ecrit); montrer(); }
  let dernier = 0;
  function montrerCourant() { const t = performance.now(); if (C.eq().courants > 0 && t - dernier > 500) { dernier = t; C.courant(); } }

  // changer d'ambiance : les curseurs glissent, la lumière aussi (sauf si la personne préfère sans mouvement)
  let glisse = 0;
  const annulerGlisse = () => { cancelAnimationFrame(glisse); glisse = 0; };
  function choisir(a) {
    annulerGlisse();
    const de = C.eq(), t0 = performance.now(), duree = matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 650;
    C.poserEq(a.v, true);  // gardé tout de suite, même si la page se ferme pendant le glissement
    dessinerChoix(); if (a.v.courants > 100) montrerCourant();
    if (!duree) { montrer(); return; }
    const pas = () => {
      const k = Math.min(1, (performance.now() - t0) / duree), e = 1 - Math.pow(1 - k, 3), v = {};
      CLES.forEach((c) => { v[c] = k < 1 ? de[c] + ((a.v[c] ?? ORIGINE[c]) - de[c]) * e : (a.v[c] ?? ORIGINE[c]); });
      C.poserEq(v, false); montrer(); glisse = k < 1 ? requestAnimationFrame(pas) : 0;
      if (k === 1) dessinerChoix();
    };
    pas();
  }
  function dessinerChoix() {
    const cour = glisse ? null : actuelle();
    choix.replaceChildren(...toutes().map((a) => {
      const l = elt('span', 'c3d-eq-choix'), b = elt('button'); b.type = 'button'; b.title = a.aide || ''; b.setAttribute('aria-pressed', String(!!cour && cour.id === a.id));
      b.append(barres(a.v), elt('span', '', a.nom)); b.addEventListener('click', () => { choisir(a); marquer(a.id); }); b.dataset.id = a.id; l.append(b);
      if (a.mienne) {
        const s = elt('button', 'c3d-eq-oter', '×'); s.type = 'button'; s.title = _t('Supprimer « {0} »', a.nom); s.setAttribute('aria-label', s.title);
        s.addEventListener('click', async () => { if (await window.S2BQuestion.confirmer(_t('Supprimer l’ambiance « {0} » ?', a.nom), { oui: _t('Supprimer'), danger: true })) { ecrire(lire().filter((z) => z.id !== a.id)); dessinerChoix(); montrer(); } });
        l.append(s);
      }
      return l;
    }));
    remettre.disabled = !!cour && cour.id === 'equilibre';
    garder.disabled = !!cour;  // déjà une ambiance connue : rien de neuf à enregistrer
  }
  const marquer = (id) => choix.querySelectorAll('button[data-id]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.id === id)));
  remettre.addEventListener('click', () => { choisir(PRETES[0]); marquer('equilibre'); });
  garder.addEventListener('click', async () => {
    const l = lire();
    if (l.length >= MAX_MIENNES) { window.S2B.toast(_t('Tu as déjà {0} ambiances : supprimes-en une d’abord.', MAX_MIENNES)); return; }
    const v = C.eq(), n = await window.S2BQuestion.saisir(_t('Quel nom donner à cette ambiance ?'), _t('Mon ambiance'), { oui: _t('Enregistrer') });
    const propre = String(n || '').trim().slice(0, 32); if (!propre) return;
    const reste = l.filter((z) => z.nom.toLowerCase() !== propre.toLowerCase());  // même nom : elle remplace l'ancienne
    if (!ecrire([...reste, { id: `m${Date.now().toString(36)}`, nom: propre, v }])) { window.S2B.toast(_t('Impossible d’enregistrer : le navigateur refuse.'), '#ef5b5b'); return; }
    dessinerChoix(); montrer(); window.S2B.toast(_t('Ambiance « {0} » enregistrée', propre), '#5dd39e');
  });

  // ------------------------------------------------------------ ouvrir, fermer
  // le cerveau au milieu de la place qui reste : à gauche du panneau, ou au-dessus sur un téléphone
  const placer = () => { if (boite.hidden) return; if (C.petit()) C.decaler(0, boite.offsetHeight / 2 / innerHeight - 0.06); else C.decaler(Math.max(0, (boite.offsetWidth + 20 - 160) / 2 / innerWidth), 0); };
  addEventListener('resize', placer);
  const bouton = () => document.querySelector('.c3d-z-eq');
  function ouvrir() {
    document.querySelectorAll('.panneau.ouvert').forEach((p) => window.S2B.basculerPanneau(p.id, false));
    if (!C.ouvert() && window.S2BTableau) window.S2BTableau.cerveau();
    boite.hidden = false; C.racine().classList.add('c3d-eq-ouvert'); bouton()?.setAttribute('aria-expanded', 'true');
    dessinerChoix(); montrer(); x.focus({ preventScroll: true }); placer();
  }
  function fermer() {
    if (boite.hidden) return;
    boite.hidden = true; C.decaler(0, 0); C.racine().classList.remove('c3d-eq-ouvert'); bouton()?.setAttribute('aria-expanded', 'false'); bouton()?.focus({ preventScroll: true });
  }
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !boite.hidden && !document.querySelector('.panneau.ouvert, dialog[open]')) { e.preventDefault(); e.stopImmediatePropagation(); fermer(); } }, true);
  window.addEventListener('s2b-panneau', (e) => { if (e.detail && e.detail.ouvert) fermer(); });
  window.S2BEgaliseur = { ouvrir, fermer, basculer: () => (boite.hidden ? ouvrir() : fermer()), nom, pretes: () => PRETES.map((a) => ({ ...a })), choisir: (id) => { const a = toutes().find((z) => z.id === id); if (a) choisir(a); } };
})();
