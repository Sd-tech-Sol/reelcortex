/* Scènes du cerveau : la FORME du cerveau (disposition des fiches, forme des neurones, décor, liens, caméra).
   Indépendantes des ambiances (couleurs, lumière) : on change l'une sans toucher l'autre. Chargé AVANT app.js.
   dispo : physique | spirale | grille | anneaux | sphere | helice | colonnes | arbre | disque (+ figures de figures.js)
   forme : defaut | immeuble | neon | etoile | cellule | cube | cristal | pyramide | anneau | tour | pixel
   decor : '' | galaxie | ville | vivant | sol_neon | eau | etoiles | brume
   liens : tous | synapses | aucun · courbe : courbure des liens (null = celle des réglages) · vue : biais | haut | dessus · lum : lueur */
(() => {
  'use strict';
  const S = (id, nom, groupe, icone, dispo, forme, decor, liens, autres, texte) => ({ id, nom, groupe, icone, dispo, forme, decor, liens, ...autres, texte });
  const liste = [
    // Classiques
    S('classique', _t('Classique'), _t('Classiques'), '🧠', 'physique', 'defaut', '', 'tous', {}, _t('Le réseau de neurones lumineux d’origine.')),
    S('cristaux', _t('Cristaux'), _t('Classiques'), '💎', 'physique', 'cristal', '', 'tous', {}, _t('Chaque fiche est un cristal taillé.')),
    S('cubes', _t('Cubes'), _t('Classiques'), '🧊', 'physique', 'cube', '', 'tous', {}, _t('Des cubes reliés : net et géométrique.')),
    S('pyramides', _t('Pyramides'), _t('Classiques'), '🔺', 'physique', 'pyramide', '', 'tous', {}, _t('Des pointes qui montent : énergique.')),
    S('anneaux_flottants', _t('Anneaux flottants'), _t('Classiques'), '⭕', 'physique', 'anneau', '', 'tous', {}, _t('Des anneaux qui tournent sur eux-mêmes.')),
    S('toile', _t('Toile'), _t('Classiques'), '🕸️', 'physique', 'defaut', '', 'tous', { courbe: 0 }, _t('Liens bien droits, comme une toile tendue.')),
    S('nuage', _t('Nuage de points'), _t('Classiques'), '☁️', 'physique', 'etoile', 'etoiles', 'aucun', { lum: 0.8 }, _t('Sans liens : juste les points, très épuré.')),
    S('piliers', _t('Forêt de piliers'), _t('Classiques'), '🏛️', 'physique', 'tour', 'brume', 'tous', {}, _t('Des colonnes qui flottent dans la brume.')),
    // Villes
    S('ville', _t('Ville'), _t('Villes'), '🏙️', 'grille', 'immeuble', 'ville', 'synapses', { vue: 'biais', lum: 0.5, courbe: 0.5 }, _t('Chaque catégorie est un quartier, chaque fiche un immeuble.')),
    S('ville_neon', _t('Ville néon'), _t('Villes'), '🌃', 'grille', 'neon', 'sol_neon', 'synapses', { vue: 'biais', lum: 0.45, courbe: 0.5 }, _t('Tout est noir; les bâtiments sont dessinés par leurs arêtes fluo. Rues lumineuses et brume.')),
    S('ville_neon_haut', _t('Néon vu du ciel'), _t('Villes'), '🛸', 'grille', 'neon', 'sol_neon', 'aucun', { vue: 'dessus', lum: 0.45 }, _t('La ville néon vue d’en haut, comme une carte qui brille.')),
    S('ville_pixel', _t('Ville pixel'), _t('Villes'), '👾', 'grille', 'pixel', 'ville', 'synapses', { vue: 'biais', lum: 0.5, courbe: 0.5 }, _t('Blocs plats aux couleurs franches.')),
    S('ville_brume', _t('Ville dans la brume'), _t('Villes'), '🌫️', 'grille', 'immeuble', 'brume', 'synapses', { vue: 'biais', lum: 0.5, courbe: 0.5 }, _t('Les tours disparaissent au loin.')),
    S('ville_eau', _t('Cité sur l’eau'), _t('Villes'), '🌊', 'grille', 'immeuble', 'eau', 'synapses', { vue: 'biais', lum: 0.5, courbe: 0.5 }, _t('Les quartiers posés sur une eau sombre.')),
    S('tours_cristal', _t('Tours de cristal'), _t('Villes'), '🔷', 'grille', 'cristal', 'sol_neon', 'synapses', { vue: 'biais', lum: 0.6, courbe: 0.5 }, _t('Une ville de cristaux sur une grille lumineuse.')),
    S('cite_pyramides', _t('Cité des pyramides'), _t('Villes'), '🏜️', 'grille', 'pyramide', 'ville', 'synapses', { vue: 'biais', lum: 0.55, courbe: 0.5 }, _t('Des quartiers de pyramides.')),
    S('horizon', _t('Ligne d’horizon'), _t('Villes'), '🌆', 'colonnes', 'neon', 'sol_neon', 'aucun', { vue: 'biais', lum: 0.45 }, _t('Les catégories en rangées de gratte-ciel néon.')),
    // Espace
    S('galaxie', _t('Galaxie'), _t('Espace'), '🌌', 'spirale', 'etoile', 'galaxie', 'synapses', { vue: 'haut', lum: 0.75 }, _t('Chaque catégorie est un bras de spirale, chaque fiche une étoile.')),
    S('systeme', _t('Système solaire'), _t('Espace'), '🪐', 'anneaux', 'defaut', 'etoiles', 'aucun', { vue: 'biais', lum: 0.8 }, _t('Chaque catégorie sur son orbite autour du centre.')),
    S('planete', _t('Planète'), _t('Espace'), '🌍', 'sphere', 'defaut', 'etoiles', 'synapses', { lum: 0.8, courbe: 0.3 }, _t('Toutes les fiches à la surface d’une planète.')),
    S('planete_cristal', _t('Planète de cristal'), _t('Espace'), '🔮', 'sphere', 'cristal', 'etoiles', 'synapses', { lum: 0.8, courbe: 0.3 }, _t('Une planète hérissée de cristaux.')),
    S('nebuleuse', _t('Nébuleuse'), _t('Espace'), '✨', 'physique', 'etoile', 'galaxie', 'tous', { lum: 0.7 }, _t('Le réseau devient un nuage d’étoiles.')),
    S('accretion', _t('Disque d’accrétion'), _t('Espace'), '🌀', 'disque', 'etoile', 'galaxie', 'aucun', { vue: 'biais', lum: 0.7 }, _t('Les fiches tournent en disque autour du centre.')),
    S('amas', _t('Amas d’étoiles'), _t('Espace'), '⭐', 'spirale', 'etoile', 'etoiles', 'aucun', { vue: 'haut', lum: 0.75 }, _t('La galaxie sans liens : pure lumière.')),
    S('anneaux_planete', _t('Anneaux planétaires'), _t('Espace'), '💫', 'disque', 'defaut', 'etoiles', 'aucun', { vue: 'biais', lum: 0.8 }, _t('Un anneau plat, comme autour d’une géante.')),
    S('galaxie_cristal', _t('Galaxie de cristal'), _t('Espace'), '🌠', 'spirale', 'cristal', 'galaxie', 'synapses', { vue: 'haut', lum: 0.75 }, _t('Une spirale de cristaux dans la poussière d’étoiles.')),
    S('constellations', _t('Constellations'), _t('Espace'), '♒', 'physique', 'etoile', 'etoiles', 'synapses', { courbe: 0, lum: 0.75 }, _t('Des étoiles reliées par des traits droits.')),
    // Nature et vivant
    S('vivant', _t('Cerveau vivant'), _t('Nature et vivant'), '🧫', 'physique', 'cellule', 'vivant', 'tous', { lum: 0.9 }, _t('Des cellules qui respirent; chaque nouvelle fiche naît en se gonflant.')),
    S('adn', _t('ADN'), _t('Nature et vivant'), '🧬', 'helice', 'defaut', '', 'aucun', { lum: 0.85 }, _t('Les fiches enroulées en double hélice.')),
    S('adn_cristal', _t('ADN de cristal'), _t('Nature et vivant'), '💠', 'helice', 'cristal', 'etoiles', 'aucun', { lum: 0.85 }, _t('Une hélice de cristaux.')),
    S('arbre', _t('Arbre'), _t('Nature et vivant'), '🌳', 'arbre', 'defaut', 'brume', 'tous', { courbe: 0.1 }, _t('Le centre est le tronc, chaque catégorie une branche.')),
    S('arbre_vie', _t('Arbre de vie'), _t('Nature et vivant'), '🌿', 'arbre', 'cellule', 'vivant', 'tous', { courbe: 0.1 }, _t('Un arbre de cellules vivantes.')),
    S('corail', _t('Corail'), _t('Nature et vivant'), '🪸', 'physique', 'anneau', 'eau', 'tous', {}, _t('Des anneaux comme un récif sous l’eau.')),
    S('plancton', _t('Plancton'), _t('Nature et vivant'), '🦠', 'physique', 'cellule', 'eau', 'aucun', {}, _t('Des cellules qui flottent sans liens.')),
    S('tournesol', _t('Tournesol'), _t('Nature et vivant'), '🌻', 'disque', 'defaut', '', 'aucun', { vue: 'dessus' }, _t('Les fiches en spirale de graines, vu de dessus.')),
    S('recif', _t('Récif'), _t('Nature et vivant'), '🐠', 'anneaux', 'cellule', 'eau', 'aucun', { vue: 'biais' }, _t('Des cercles de vie autour du centre.')),
    // Formes et données
    S('sphere_donnees', _t('Sphère de données'), _t('Formes et données'), '🟦', 'sphere', 'cube', '', 'synapses', { courbe: 0.3 }, _t('Un globe de petits cubes.')),
    S('histogramme', _t('Histogramme'), _t('Formes et données'), '📊', 'colonnes', 'cube', 'ville', 'aucun', { vue: 'biais' }, _t('Une colonne par catégorie : on voit qui est la plus grosse.')),
    S('colonnes_neon', _t('Colonnes néon'), _t('Formes et données'), '📶', 'colonnes', 'neon', 'sol_neon', 'aucun', { vue: 'biais', lum: 0.45 }, _t('L’histogramme en version néon.')),
    S('anneaux_donnees', _t('Anneaux de données'), _t('Formes et données'), '🎯', 'anneaux', 'cube', '', 'aucun', { vue: 'biais' }, _t('Cibles concentriques de cubes.')),
    S('globe_pixels', _t('Globe pixel'), _t('Formes et données'), '🟩', 'sphere', 'pixel', 'etoiles', 'aucun', {}, _t('Une planète faite de pixels.')),
    S('spirale_cubes', _t('Spirale de cubes'), _t('Formes et données'), '🌀', 'spirale', 'cube', '', 'synapses', { vue: 'haut' }, _t('La galaxie en blocs.')),
    S('helice_pixels', _t('Hélice pixel'), _t('Formes et données'), '🔢', 'helice', 'pixel', '', 'aucun', {}, _t('Une double hélice en pixels.')),
    S('disque_cristal', _t('Disque de cristal'), _t('Formes et données'), '❄️', 'disque', 'cristal', '', 'aucun', { vue: 'dessus' }, _t('Un flocon géant vu de dessus.')),
    // Rétro et jeu
    S('pixel', _t('Pixels'), _t('Rétro et jeu'), '🕹️', 'physique', 'pixel', '', 'tous', { courbe: 0 }, _t('Le réseau en gros pixels, liens droits.')),
    S('arcade', _t('Grille d’arcade'), _t('Rétro et jeu'), '🎮', 'grille', 'pixel', 'sol_neon', 'aucun', { vue: 'biais', lum: 0.5 }, _t('Blocs de couleurs sur grille lumineuse.')),
    S('grille_lumineuse', _t('Grille lumineuse'), _t('Rétro et jeu'), '🏁', 'grille', 'neon', 'sol_neon', 'aucun', { vue: 'dessus', lum: 0.45 }, _t('Des cubes de lumière sur une grille infinie.')),
    S('planete_voxel', _t('Planète voxel'), _t('Rétro et jeu'), '🧱', 'sphere', 'pixel', 'etoiles', 'synapses', { courbe: 0.3 }, _t('Une petite planète en blocs.')),
    S('labyrinthe', _t('Labyrinthe'), _t('Rétro et jeu'), '🧩', 'colonnes', 'pixel', 'ville', 'aucun', { vue: 'dessus' }, _t('Des rangées de blocs vues de haut.')),
    S('tours_lumiere', _t('Tours de lumière'), _t('Rétro et jeu'), '🗼', 'colonnes', 'tour', 'brume', 'aucun', { vue: 'biais' }, _t('Des tours rondes alignées dans la brume.')),
  ];
  if (window.S2BFigures) liste.push(...window.S2BFigures.scenes);  // figures sacrées et cosmiques (TASK-041)
  const ids = new Set(liste.map((s) => s.id));
  function restaurer() {
    try {
      const id = localStorage.getItem('s2b-scene');
      if (ids.has(id)) return id;
      if (id === 'rosace' || /^mandala(?:_|$)/.test(id || '')) {
        const suite = ids.has('infini_cristal') ? 'infini_cristal' : 'classique';
        try { localStorage.setItem('s2b-scene', suite); } catch { /* préférence non enregistrable */ }
        return suite;
      }
    } catch { /* stockage indisponible */ }
    return 'classique';
  }
  window.S2BScenes = { liste, restaurer };
})();
