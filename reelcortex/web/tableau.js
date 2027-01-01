/* Tableau de bord (TASK-085) : l'accueil de ReelCortex. Ce que le cerveau a appris, classé et cherchable, sans 3D :
 * domaines (catégories) › sous-catégories › fiches en cartes, ou en lexique de A à Z. Une fiche s'ouvre dans le
 * panneau habituel. Le graphe et l'Atlas restent à un clic (« Graphe », « Atlas ») ; aucun des deux ne
 * change l'écran d'accueil (TASK-117 : c'est le cerveau, ou le choix fait dans les réglages). Les données sont celles du graphe (/api/graphe) et la recherche celle de l'appli (/api/chercher) :
 * rien de nouveau côté serveur. Le graphe ne se dessine pas sous le tableau (S2B.pauserRendu). */
(() => {
  'use strict';
  const _t = window._t || ((s, ...a) => s.replace(/\{(\d+)\}/g, (m, i) => (a[i] != null ? a[i] : m)));
  const _tp = window._tp || ((k, mot) => `${k} ${mot}${k > 1 ? 's' : ''}`);
  const S = () => window.S2B || {};
  // l'écran d'accueil CHOISI dans les réglages du cerveau. (L'ancienne clé « s2b-accueil » gardait aussi la dernière vue
  // ouverte : toucher « Fiches » changeait l'accueil sans le dire. Elle n'est plus lue.)
  const CLE = 's2b-ecran-accueil', CLE_MODE = 's2b-tableau-mode';
  const lire = (k, d) => { try { return localStorage.getItem(k) || d; } catch { return d; } };
  const ecrire = (k, v) => { try { localStorage.setItem(k, v); } catch { /* */ } };
  const params = new URLSearchParams(location.search);
  const VUES = ['cerveau', 'tableau', 'graphe'];
  const accueil = () => (VUES.includes(params.get('vue')) ? params.get('vue') : (VUES.includes(lire(CLE, 'cerveau')) ? lire(CLE, 'cerveau') : 'cerveau'));
  window.S2BAccueil = accueil;  // lu par la page d'ouverture

  const NS = 'http://www.w3.org/2000/svg';
  const ICONES = {
    recette: 'M4 11h16v2a6 6 0 0 1-6 6h-4a6 6 0 0 1-6-6zM9 7c0-1.2 1-1.6 1-3M14 7c0-1.2 1-1.6 1-3',
    technique: 'M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01',
    astuce: 'M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.6.5 1 1.2 1 2V16h5.2v-.2c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z',
    outil: 'M14.7 6.3a4 4 0 0 0-5.3 5.3L3.5 17.5l3 3 5.9-5.9a4 4 0 0 0 5.3-5.3l-2.5 2.5-2.4-.6-.6-2.4z',
    information: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 11v5M12 7.5h.01',
    element_ia: 'M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 15l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z',
    document: 'M6 3h9l4 4v14H6zM14 3v5h5',
    autre: 'M6 3h9l4 4v14H6zM14 3v5h5M9 12h6M9 16h4',
    chercher: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM20 20l-4-4',
  };
  // le type d'une fiche, au singulier et au pluriel (_tp accorde « recette » / « recettes »)
  const nomType = (t) => ({ recette: _t('Recette'), technique: _t('Technique'), astuce: _t('Astuce'), outil: _t('Outil'),
    information: _t('Information'), element_ia: _t('Outil IA') }[t] || _t('Fiche'));
  const motType = { recette: 'recette', technique: 'technique', astuce: 'astuce', outil: 'outil', information: 'information' };
  const compteType = (k, t) => (motType[t] ? _tp(k, motType[t]) : t === 'element_ia' ? _t('{0} outils IA', k) : _tp(k, 'fiche'));

  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const bouton = (cls, texte) => { const b = elt('button', cls, texte); b.type = 'button'; return b; };
  const icone = (cle) => {
    const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
    const p = document.createElementNS(NS, 'path'); p.setAttribute('d', ICONES[cle] || ICONES.autre); s.append(p); return s;
  };
  const plat = (s) => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  const parTitre = (a, b) => String(a.titre).localeCompare(String(b.titre), window.S2B_LOCALE || 'fr', { sensitivity: 'base', numeric: true });
  const parDate = (a, b) => String(b.date || '').localeCompare(String(a.date || '')) || parTitre(a, b);
  const jour = (iso) => {
    if (!iso) return '';
    const d = new Date(iso.length === 10 ? `${iso}T12:00:00` : iso);
    return isNaN(d) ? '' : d.toLocaleDateString(window.S2B_LOCALE || 'fr-CA', { day: 'numeric', month: 'short', year: 'numeric' });
  };
  const recente = (iso) => { const d = Date.parse(iso || ''); return !isNaN(d) && Date.now() - d < 7 * 864e5; };
  const anti = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

  const etat = {
    ouvert: false, donnees: null, portee: 'tout', sous: null, type: null, requete: '', resultats: null,
    mode: lire(CLE_MODE, 'cartes') === 'lexique' ? 'lexique' : 'cartes',
  };

  // ------------------------------------------------------------ squelette
  const racine = elt('section', 'tableau'); racine.id = 'tableau'; racine.hidden = true;
  racine.setAttribute('aria-label', _t('Tableau de bord : toutes les fiches'));
  const cote = elt('nav', 'tb-cote'); cote.setAttribute('aria-label', _t('Domaines'));
  const principal = elt('div', 'tb-principal');
  const tete = elt('header', 'tb-tete');
  const titre = elt('h1', 'tb-titre'); const sousTitre = elt('p', 'tb-sous-titre');
  const outils = elt('div', 'tb-outils');
  const zoneRecherche = elt('label', 'tb-recherche');
  zoneRecherche.append(icone('chercher'));
  const champ = elt('input'); champ.type = 'search'; champ.autocomplete = 'off';
  champ.placeholder = _t('Chercher dans tes fiches… (ex. nœud, pâte, mot de passe)'); champ.setAttribute('aria-label', _t('Chercher dans tes fiches'));
  zoneRecherche.append(champ);
  const modes = elt('div', 'tb-modes'); modes.setAttribute('role', 'group'); modes.setAttribute('aria-label', _t('Affichage'));
  const bCartes = bouton('tb-mode', _t('Cartes')), bLexique = bouton('tb-mode', _t('Lexique A–Z'));
  modes.append(bCartes, bLexique);
  outils.append(zoneRecherche, modes);
  const filtres = elt('div', 'tb-filtres');
  tete.append(titre, sousTitre, outils, filtres);
  const contenu = elt('div', 'tb-contenu');
  principal.append(tete, contenu);
  racine.append(cote, principal);

  // les trois vues principales, dans la barre du haut
  const vues = elt('div', 'vues-principales'); vues.setAttribute('role', 'group'); vues.setAttribute('aria-label', _t('Vue'));
  const vCerveau = bouton('vue-principale', _t('Cerveau')), vFiches = bouton('vue-principale', _t('Fiches')), vGraphe = bouton('vue-principale', _t('Graphe')), vAtlas = bouton('vue-principale', _t('Atlas'));
  vCerveau.title = _t('Ton cerveau en 3D : clique une région pour y entrer');
  vFiches.title = _t('Tableau de bord : tes fiches classées, cherchables, en cartes ou en lexique');
  vGraphe.title = _t('Le cerveau en neurones (2D ou 3D)');
  vAtlas.title = _t('Atlas spatial : tes domaines en étoiles et planètes');
  // TASK-088 (OWNER : « ce qui doit être mis de l'avant, c'est le cerveau ») : Graphe et Atlas restent là, mais rangés
  // derrière « ⋯ » (loi de Hick : deux choix en vue au lieu de quatre); l'onglet de la vue en cours, lui, reste visible
  const vAutres = bouton('vue-principale vue-autres', '⋯'); vAutres.title = _t('Autres vues : Graphe, Atlas');
  vAutres.setAttribute('aria-haspopup', 'menu'); vAutres.setAttribute('aria-expanded', 'false');
  const menuVues = elt('div', 'vues-menu'); menuVues.setAttribute('role', 'menu'); menuVues.hidden = true;
  const entreeMenu = (txt, aide, fn) => { const b = bouton('vues-menu-item', txt); b.setAttribute('role', 'menuitem'); b.append(elt('small', '', aide)); b.addEventListener('click', () => { fermerMenuVues(); fn(); }); return b; };
  function fermerMenuVues() { menuVues.hidden = true; vAutres.setAttribute('aria-expanded', 'false'); }
  vAutres.addEventListener('click', (e) => { e.stopPropagation(); const v = menuVues.hidden; menuVues.hidden = !v; vAutres.setAttribute('aria-expanded', String(v)); });
  document.addEventListener('click', (e) => { if (!menuVues.hidden && !menuVues.contains(e.target)) fermerMenuVues(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !menuVues.hidden) { e.stopPropagation(); fermerMenuVues(); } }, true);
  vues.append(vCerveau, vFiches, vGraphe, vAtlas, vAutres, menuVues);

  function installer() {
    document.body.append(racine);
    // dans le cadre du nom (la grille de la barre n'a que deux colonnes utiles : nom et boutons)
    const identite = document.querySelector('.barre .identite');
    if (identite) identite.append(vues);
  }

  // ------------------------------------------------------------ données
  function regions() {
    const d = etat.donnees || {};
    return (d.regions || []).map((r) => ({ ...r, libelle: r.libelle || r.nom, couleur: r.couleur || 'var(--accent)' }));
  }
  const neurones = () => ((etat.donnees || {}).neurones || []);
  const region = (nom) => regions().find((r) => r.nom === nom);
  const couleur = (nom) => (region(nom) || {}).couleur || 'var(--accent)';
  function sousGroupes(liste) {
    const g = new Map();
    for (const n of liste) { const k = n.sous_categorie || ''; if (!g.has(k)) g.set(k, []); g.get(k).push(n); }
    return [...g.entries()].sort((a, b) => (!a[0]) - (!b[0]) || b[1].length - a[1].length || a[0].localeCompare(b[0]));
  }
  function comptes(liste) {
    const c = new Map();
    for (const n of liste) c.set(n.type || '', (c.get(n.type || '') || 0) + 1);
    return [...c.entries()].filter(([t]) => t).sort((a, b) => b[1] - a[1]);
  }

  // ------------------------------------------------------------ morceaux
  function vignette(n) {
    const v = elt('div', 'tb-vignette');
    v.classList.add('sans-image'); v.append(icone(n.type));  // le dessin du type, tout de suite; l'image le remplace quand elle est là
    if (n.image) {
      const im = elt('img'); im.loading = 'lazy'; im.alt = '';
      im.addEventListener('load', () => { v.classList.remove('sans-image'); v.querySelector('svg')?.remove(); });
      im.addEventListener('error', () => im.remove());
      im.src = `/api/image?chemin=${encodeURIComponent(n.image)}`; v.append(im);
    }
    return v;
  }
  function carte(n) {
    const b = bouton('tb-carte'); b.style.setProperty('--c', couleur(n.categorie));
    const corps = elt('div', 'tb-carte-corps');
    const ligne = elt('div', 'tb-carte-ligne');
    ligne.append(elt('span', 'tb-type', nomType(n.type)));
    if (recente(n.date)) ligne.append(elt('span', 'tb-nouveau', _t('Nouveau')));
    corps.append(ligne, elt('h3', '', n.titre));
    if (n.resume) corps.append(elt('p', '', n.resume));
    const pied = elt('div', 'tb-carte-pied');
    pied.append(elt('span', 'tb-point'), elt('span', '', [((region(n.categorie) || {}).libelle || ''), n.sous_categorie].filter(Boolean).join(' › ')));
    if (n.date) pied.append(elt('span', 'tb-date', jour(n.date)));
    corps.append(pied);
    b.append(vignette(n), corps);
    b.addEventListener('click', () => ouvrirFiche(n));
    return b;
  }
  function carteDocument(x) {
    const b = bouton('tb-carte'); b.style.setProperty('--c', x.couleur || 'var(--accent)');
    const corps = elt('div', 'tb-carte-corps');
    const ligne = elt('div', 'tb-carte-ligne'); ligne.append(elt('span', 'tb-type', _t('Cerveau relié · {0}', x.lobe_nom || '')));
    corps.append(ligne, elt('h3', '', x.titre || x.chemin));
    if (x.extrait) corps.append(elt('p', '', x.extrait));
    const v = elt('div', 'tb-vignette sans-image'); v.append(icone('document'));
    b.append(v, corps);
    b.addEventListener('click', () => { if (S().ouvrirDocument) S().ouvrirDocument(x.lobe, x.chemin); });
    return b;
  }
  function grille(liste) { const g = elt('div', 'tb-grille'); for (const n of liste) g.append(carte(n)); return g; }
  function lexique(liste, avecDomaine) {
    const bloc = elt('div', 'tb-lexique');
    const lettres = new Map();
    for (const n of [...liste].sort(parTitre)) {
      const l = plat(n.titre).charAt(0).toUpperCase();
      const k = /[A-Z]/.test(l) ? l : '#';
      if (!lettres.has(k)) lettres.set(k, []); lettres.get(k).push(n);
    }
    const index = elt('div', 'tb-lettres'); index.setAttribute('aria-label', _t('Aller à la lettre'));
    for (const [k, items] of lettres) {
      const sec = elt('section', 'tb-lettre'); sec.id = `tb-lettre-${k}`;
      sec.append(elt('h3', '', k));
      const ul = elt('ul');
      for (const n of items) {
        const li = elt('li'); const b = bouton('tb-entree'); b.style.setProperty('--c', couleur(n.categorie));
        b.append(elt('span', 'tb-point'), elt('span', 'tb-entree-titre', n.titre), elt('span', 'tb-type', nomType(n.type)));
        const ou = [avecDomaine ? (region(n.categorie) || {}).libelle : '', n.sous_categorie].filter(Boolean).join(' › ');
        if (ou) b.append(elt('span', 'tb-entree-ou', ou));
        b.addEventListener('click', () => ouvrirFiche(n));
        li.append(b); ul.append(li);
      }
      sec.append(ul); bloc.append(sec);
      const a = bouton('tb-lettre-lien', k); a.addEventListener('click', () => sec.scrollIntoView({ block: 'start', behavior: 'smooth' }));
      index.append(a);
    }
    const tout = elt('div'); if (lettres.size > 6) tout.append(index); tout.append(bloc); return tout;
  }
  const montrer = (liste, avecDomaine = true) => (etat.mode === 'lexique' ? lexique(liste, avecDomaine) : grille(liste));
  function section(titreTexte, nb, enfants, { couleurPoint, action, description } = {}) {
    const s = elt('section', 'tb-section');
    const h = elt('div', 'tb-section-tete');
    const h2 = elt('h2'); if (couleurPoint) { const p = elt('span', 'tb-point'); p.style.setProperty('--c', couleurPoint); h2.append(p); }
    h2.append(document.createTextNode(titreTexte));
    if (nb != null) h2.append(elt('span', 'tb-nb', String(nb)));
    h.append(h2);
    if (action) h.append(action);
    s.append(h);
    if (description) s.append(elt('p', 'tb-description', description));
    s.append(...enfants);
    return s;
  }

  // ------------------------------------------------------------ côté : domaines et sous-catégories
  function remplirCote() {
    cote.replaceChildren();
    const ns = neurones();
    const entree = (texte, nb, actif, clic, c, cls = '') => {
      const b = bouton(`tb-domaine ${cls}`.trim()); if (actif) b.setAttribute('aria-current', 'true');
      if (c) { const p = elt('span', 'tb-point'); b.style.setProperty('--c', c); b.append(p); }
      b.append(elt('span', 'tb-domaine-nom', texte));
      if (nb != null) b.append(elt('span', 'tb-nb', String(nb)));
      b.addEventListener('click', clic); return b;
    };
    cote.append(elt('div', 'tb-cote-titre', _t('Domaines')));
    cote.append(entree(_t('Tout'), ns.length, etat.portee === 'tout' && !etat.requete, () => choisir('tout')));
    for (const r of regions()) {
      const liste = ns.filter((n) => n.categorie === r.nom);
      const actif = etat.portee === r.nom && !etat.requete;
      cote.append(entree(r.libelle, liste.length, actif && !etat.sous, () => choisir(r.nom), r.couleur));
      if (actif) {
        for (const [k, l] of sousGroupes(liste)) {
          if (!k) continue;
          cote.append(entree(k, l.length, etat.sous === k, () => choisir(r.nom, k), null, 'tb-sous'));
        }
      }
    }
    const lobes = ((etat.donnees || {}).lobes || []).filter((l) => l.present !== false);
    if (lobes.length) {
      cote.append(elt('div', 'tb-cote-titre', _t('Cerveaux reliés')));
      for (const l of lobes) {
        const b = entree(l.nom, l.docs, false, () => { if (S().choisirVue) S().choisirVue(l.id); montrerGraphe(); }, l.couleur, 'tb-lobe');
        b.title = _t('Voir ce cerveau relié dans le graphe'); cote.append(b);
      }
    }
  }

  // ------------------------------------------------------------ contenu
  function filtresTypes(liste) {
    filtres.replaceChildren();
    const c = comptes(liste);
    if (c.length < 2 && !etat.type) return;
    for (const [t, k] of c) {
      const b = bouton('tb-filtre'); b.setAttribute('aria-pressed', String(etat.type === t));
      b.append(icone(t), elt('span', '', compteType(k, t)));
      b.addEventListener('click', () => { etat.type = etat.type === t ? null : t; rendre(); });
      filtres.append(b);
    }
  }
  function vide() {
    titre.textContent = _t('Ton cerveau est encore vide');
    sousTitre.textContent = _t('Ajoute une vidéo : colle un lien ou glisse un fichier n’importe où sur la page.');
    filtres.replaceChildren(); outils.hidden = true;
    const b = bouton('bouton principal tb-apprendre', _t('+ Apprendre une vidéo'));
    b.addEventListener('click', () => document.getElementById('btn-apprendre')?.click());
    contenu.replaceChildren(b);
  }
  function rendre() {
    if (!etat.ouvert) return;
    bCartes.setAttribute('aria-pressed', String(etat.mode === 'cartes'));
    bLexique.setAttribute('aria-pressed', String(etat.mode === 'lexique'));
    if (!etat.donnees) {
      const l = S().lecture ? S().lecture() : {};
      titre.textContent = l.echec ? _t('Ton cerveau ne répond pas') : _t('Chargement de tes fiches…');
      sousTitre.textContent = l.echec ? _t('Tes fiches n’ont pas pu être lues. Elles sont toujours sur ton ordinateur.') : '';
      if (l.echec) { const b = bouton('bouton principal', _t('Réessayer')); b.addEventListener('click', () => S().reessayer()); contenu.replaceChildren(b); } else contenu.replaceChildren();
      return;
    }
    const ns = neurones();
    remplirCote();
    if (!ns.length && !((etat.donnees.lobes || []).length)) { vide(); return; }
    outils.hidden = false;
    contenu.replaceChildren();
    const parType = (l) => (etat.type ? l.filter((n) => (n.type || '') === etat.type) : l);

    if (etat.requete) {  // résultats de recherche, tous domaines confondus
      const fichesDe = (ids) => (ids || []).map((id) => ns.find((n) => n.id === id)).filter(Boolean);
      const fiches = fichesDe(etat.resultats && etat.resultats.fiches), moins = fichesDe(etat.resultats && etat.resultats.moins);
      const tousDocs = etat.resultats ? etat.resultats.docs : [], docs = tousDocs.filter((x) => !x.moins), docsMoins = tousDocs.filter((x) => x.moins);
      titre.textContent = _t('Résultats pour « {0} »', etat.requete);
      const k = fiches.length + docs.length;
      sousTitre.textContent = !etat.resultats ? _t('Recherche…') : k ? _t('{0} trouvé{1} dans tes fiches et tes cerveaux reliés', k, k > 1 ? 's' : '') : moins.length || docsMoins.length ? _t('Aucun résultat exact. Suggestions :') : _t('Aucune fiche ne correspond. Essaie un autre mot ou un synonyme.');
      if (etat.resultats && etat.resultats.reduit) {  // secours local : on dit ce qui n'a pas été fouillé
        sousTitre.textContent = `${k ? _tp(k, 'fiche') : _t('Rien dans les titres et les résumés')} · ${_t('recherche réduite : le contenu des fiches et les cerveaux reliés n’ont pas pu être fouillés')}`;
        const b = bouton('bouton petit', _t('Réessayer')); b.addEventListener('click', () => { const q = etat.requete; etat.resultats = null; rendre(); chercher(q); }); contenu.append(b);
      }
      filtresTypes([...fiches, ...moins]);
      const l = parType(fiches);
      if (l.length) contenu.append(etat.mode === 'lexique' ? lexique(l, true) : grille(l));
      if (docs.length && !etat.type) { const g = elt('div', 'tb-grille'); docs.forEach((x) => g.append(carteDocument(x))); contenu.append(section(_t('Dans tes cerveaux reliés'), docs.length, [g])); }
      const lm = parType(moins);  // un peu moins proches (TASK-122) : après tout le reste, plus discrètes
      const dm = etat.type ? [] : docsMoins;
      if (lm.length || dm.length) {
        const blocs = lm.length ? [montrer(lm)] : [];
        if (dm.length) { const g = etat.mode !== 'lexique' && lm.length ? blocs[0] : elt('div', 'tb-grille'); dm.forEach((x) => g.append(carteDocument(x))); if (g !== blocs[0]) blocs.push(g); }
        const s = elt('div', 'tb-moins'); s.append(...(k ? [section(_t('Autres résultats'), lm.length + dm.length, blocs)] : blocs)); contenu.append(s);
      }
      return;
    }

    if (etat.portee === 'tout') {
      const rs = regions();
      titre.textContent = _t('Toutes les fiches');
      const derniere = [...ns].sort(parDate)[0];
      sousTitre.textContent = [_t('{0} dans {1}', _tp(ns.length, 'fiche'), _tp(rs.length, 'domaine')),
        derniere && derniere.date ? _t('dernière ajoutée le {0}', jour(derniere.date)) : ''].filter(Boolean).join(' · ');
      filtresTypes(ns);
      if (etat.type || etat.mode === 'lexique') { contenu.append(montrer(parType(ns))); return; }
      const recentes = [...ns].sort(parDate).slice(0, 4);
      contenu.append(section(_t('Ajouts récents'), null, [grille(recentes)]));
      for (const r of rs) {
        const liste = ns.filter((n) => n.categorie === r.nom).sort(parDate);
        const voir = bouton('tb-voir', _t('Tout voir ({0}) ›', liste.length)); voir.addEventListener('click', () => choisir(r.nom));
        const savoir = comptes(liste).map(([t, k]) => compteType(k, t)).join(' · ');
        contenu.append(section(r.libelle, null, [grille(liste.slice(0, 4))], { couleurPoint: r.couleur, action: voir, description: [savoir, r.description].filter(Boolean).join(' — ') }));
      }
      return;
    }

    const r = region(etat.portee);
    if (!r) { choisir('tout'); return; }
    const toutes = ns.filter((n) => n.categorie === r.nom);
    const liste = etat.sous ? toutes.filter((n) => (n.sous_categorie || '') === etat.sous) : toutes;
    titre.textContent = etat.sous ? `${r.libelle} › ${etat.sous}` : r.libelle;
    sousTitre.textContent = [comptes(liste).map(([t, k]) => compteType(k, t)).join(' · ') || _tp(liste.length, 'fiche'), etat.sous ? '' : r.description].filter(Boolean).join(' — ');
    filtresTypes(liste);
    const l = parType(liste);
    if (etat.mode === 'lexique' || etat.sous) { contenu.append(montrer(l, false)); return; }
    for (const [k, items] of sousGroupes(l)) {
      contenu.append(section(k || _t('Fiches sans sous-catégorie'), items.length, [grille(items.sort(parDate))]));
    }
  }
  function choisir(portee, sous = null) {
    etat.portee = portee; etat.sous = sous; etat.type = null;
    if (etat.requete) { etat.requete = ''; etat.resultats = null; champ.value = ''; }
    rendre(); principal.scrollTop = 0;
  }
  function ouvrirFiche(n) {
    if (S().ouvrirFiche) S().ouvrirFiche(n.id);
  }

  window.addEventListener('s2b-lecture', () => { if (!etat.donnees) rendre(); });
  // ------------------------------------------------------------ recherche
  let jeton = 0;
  const chercher = anti(async (q) => {
    const moi = ++jeton;
    try {
      const r = await fetch(`/api/chercher?q=${encodeURIComponent(q)}&n=100`, { cache: 'no-store' });
      if (!r.ok) throw new Error(String(r.status));
      const d = await r.json();
      if (moi !== jeton) return;
      etat.resultats = { fiches: (d.resultats || []).filter((x) => !x.moins).map((x) => x.chemin), moins: (d.resultats || []).filter((x) => x.moins).map((x) => x.chemin), docs: d.lobes || [] };
    } catch {  // serveur occupé : on cherche au moins dans les titres et les résumés
      if (moi !== jeton) return;
      const m = plat(q).split(/\s+/).filter(Boolean);
      etat.resultats = { fiches: neurones().filter((n) => m.every((x) => plat(`${n.titre} ${n.resume} ${n.sous_categorie}`).includes(x))).map((n) => n.id), docs: [], reduit: true };
    }
    rendre();
  }, 220);
  champ.addEventListener('input', () => {
    const q = champ.value.trim();
    etat.requete = q; etat.type = null;
    if (!q) { etat.resultats = null; rendre(); return; }
    etat.resultats = null; rendre(); chercher(q);
  });
  champ.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && champ.value) { e.preventDefault(); e.stopPropagation(); champ.value = ''; champ.dispatchEvent(new Event('input')); }
  });
  bCartes.addEventListener('click', () => { etat.mode = 'cartes'; ecrire(CLE_MODE, 'cartes'); rendre(); });
  bLexique.addEventListener('click', () => { etat.mode = 'lexique'; ecrire(CLE_MODE, 'lexique'); rendre(); });

  // ------------------------------------------------------------ ouvrir, fermer, vues
  function majVues() {
    const atlas = document.body.classList.contains('atlas-ouvert');
    const c3d = !!(window.S2BCerveau3D && window.S2BCerveau3D.ouvert && window.S2BCerveau3D.ouvert());
    vCerveau.setAttribute('aria-pressed', String(c3d && !atlas));
    vCerveau.hidden = !(window.S2BCerveau3D && window.S2BCerveau3D.disponible);
    vFiches.setAttribute('aria-pressed', String(etat.ouvert && !atlas && !c3d));
    vGraphe.setAttribute('aria-pressed', String(!etat.ouvert && !atlas && !c3d));
    vAtlas.setAttribute('aria-pressed', String(atlas));
    vGraphe.hidden = !(!etat.ouvert && !atlas && !c3d);  // seulement quand on y est
    vAtlas.hidden = !window.S2BAtlas || !atlas;
  }
  function pause(v) { if (S().pauserRendu) S().pauserRendu(v, 'tableau'); }
  function ouvrir() {
    if (!etat.ouvert) {
      etat.ouvert = true; racine.hidden = false; document.body.classList.add('tableau-ouvert');
      if (!document.body.classList.contains('veille')) pause(true);
      if (!etat.donnees && S().donnees) etat.donnees = S().donnees() || null;
    }
    rendre(); majVues();
  }
  function fermer() {
    if (!etat.ouvert) return;
    etat.ouvert = false; racine.hidden = true; document.body.classList.remove('tableau-ouvert'); pause(false); majVues();
  }
  const fermerAtlas = () => { if (window.S2BAtlas && window.S2BAtlas.ouvert && window.S2BAtlas.ouvert()) window.S2BAtlas.fermer(); };
  const c3d = () => (window.S2BCerveau3D && window.S2BCerveau3D.disponible ? window.S2BCerveau3D : null);
  function montrerTableau() { if (c3d()) c3d().fermer(); ouvrir(); fermerAtlas(); }
  function montrerGraphe() { if (c3d()) c3d().fermer(); fermer(); fermerAtlas(); }
  function montrerCerveau() {
    if (!c3d()) { montrerTableau(); return; }
    fermer(); fermerAtlas(); c3d().ouvrir().then(majVues); majVues();
  }
  vCerveau.addEventListener('click', montrerCerveau);
  vFiches.addEventListener('click', montrerTableau);
  vGraphe.addEventListener('click', montrerGraphe);
  vAtlas.addEventListener('click', () => { if (window.S2BAtlas) window.S2BAtlas.ouvrir(); });
  menuVues.append(
    entreeMenu(_t('Graphe'), _t('le cerveau en neurones, 2D ou 3D'), montrerGraphe),
    entreeMenu(_t('Atlas'), _t('tes domaines en étoiles et planètes'), () => { if (window.S2BAtlas) window.S2BAtlas.ouvrir(); }));

  // le catalogue complet arrive à chaque rafraîchissement du cerveau (nouvelle fiche, renommage…)
  window.addEventListener('s2b-atlas-catalogue', (e) => { etat.donnees = e.detail; if (etat.ouvert) rendre(); });
  // l'Atlas s'ouvre et se ferme par-dessus : le bouton actif suit
  new MutationObserver(() => {
    majVues();
    // la veille dessine le graphe en plein écran : il doit reprendre sous le tableau, puis se remettre en pause
    if (etat.ouvert) pause(!document.body.classList.contains('veille'));
  }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  // « / » cherche dans le tableau quand il est affiché (au lieu de la recherche du graphe)
  addEventListener('keydown', (e) => {
    if (!etat.ouvert || e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return;
    if (document.activeElement && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) return;
    if (document.querySelector('.panneau.ouvert') || document.body.classList.contains('atlas-ouvert')) return;
    e.preventDefault(); e.stopImmediatePropagation(); champ.focus();
  }, true);
  // « revenir tout en haut » (logo, Échap, sortie de l'Atlas) : le tableau quand il est l'accueil, sinon la présentation
  const ouv = window.S2BOuverture;
  if (ouv && ouv.loin) {
    const loin = ouv.loin;
    ouv.loin = () => (accueil() === 'cerveau' ? montrerCerveau() : accueil() === 'tableau' ? montrerTableau() : loin());
  }

  window.S2BIconeType = (type) => icone({ info: 'information', tutoriel: 'document' }[type] || type);  // le même dessin partout
  window.S2BTableau = { ouvrir: montrerTableau, fermer: montrerGraphe, cerveau: montrerCerveau, ouvert: () => etat.ouvert, choisir, _etat: () => etat };
  installer();
  const depart = !params.get('vue') && ouv && VUES.includes(ouv.reprise) ? ouv.reprise : accueil();
  if (params.get('braincraft') === '1') majVues();
  else if (depart === 'tableau') ouvrir();
  else if (depart === 'cerveau') {  // le cerveau 3D (cerveau3d.js) se charge juste après ce fichier
    ouvrir();
    const go = () => (c3d() ? montrerCerveau() : majVues());
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go, { once: true }); else setTimeout(go, 0);
  }
  else majVues();
})();
