/* Ambiances : un clic change tout le look du cerveau (scène, thème, palette, fond, forme, lueur, décor).
   Rien ne change dans les fiches : seulement la façon de les montrer. Chargé AVANT app.js (palettes fusionnées). */
(() => {
  'use strict';
  // Palettes propres aux ambiances (s'ajoutent aux palettes de base). regions : couleurs des catégories dans l'ordre.
  const P = (nom, regions, fond, noyau, accent, fondClair) => ({ nom, regions, fond, noyau, accent, fondClair });
  const palettes = {
    console_verte: P(_t('Console verte'), ['#7CFF4F', '#3DFF9A', '#B8FF6A', '#2EE6A8', '#D8FF8A', '#58FFC8', '#9CFF3D', '#6DFFB0'], '#020a04', '#c8ff9a', '#4cff7a'),
    hud_ambre: P(_t('Écran ambre'), ['#FFB000', '#FF8A00', '#FFD166', '#FF6B00', '#FFC94D', '#E89A2C', '#FFE08A', '#FF9F43'], '#0a0602', '#ffd27a', '#ffb000'),
    plan_bleu: P(_t('Plan d’architecte'), ['#E8F1FF', '#9AD0FF', '#C8E3FF', '#6FB7FF', '#FFFFFF', '#B5D8FF', '#82C4FF', '#DCEBFF'], '#0c2a52', '#ffffff', '#8ecae6'),
    papier_encre: P(_t('Papier et encre'), ['#1D3557', '#C1121F', '#2A6F97', '#386641', '#6D597A', '#B5651D', '#0F4C5C', '#7F5539'], '#14110c', '#1d3557', '#c1121f', '#f4efe1'),
    terminal: P(_t('Terminal'), ['#33FF66', '#00E5FF', '#A6FF00', '#00FFB3', '#66FFCC', '#00C8FF', '#CCFF66', '#33FFCC'], '#000000', '#33ff66', '#33ff66'),
    synthwave: P(_t('Synthwave'), ['#FF2BD6', '#00F0FF', '#B14DFF', '#FF7A3D', '#FFE14D', '#5B6CFF', '#FF4D8A', '#3DFFD9'], '#12041f', '#ff9de6', '#ff2bd6'),
    corpo: P(_t('Entreprise'), ['#2563EB', '#0EA5E9', '#14B8A6', '#64748B', '#6366F1', '#0891B2', '#94A3B8', '#3B82F6'], '#0b1220', '#e2e8f0', '#3b82f6', '#f5f7fa'),
    finance: P(_t('Salle des marchés'), ['#22C55E', '#EF4444', '#EAB308', '#38BDF8', '#A3E635', '#F97316', '#10B981', '#F43F5E'], '#06101a', '#e5f4ea', '#22c55e'),
    medical: P(_t('Clinique'), ['#0EA5A4', '#38BDF8', '#22C55E', '#6366F1', '#14B8A6', '#0284C7', '#84CC16', '#8B5CF6'], '#071318', '#e0fbfc', '#0ea5a4', '#f4fbfb'),
    or_noir: P(_t('Or et noir'), ['#D4AF37', '#F5D67A', '#B8860B', '#FFE7A3', '#C9A227', '#EED48A', '#A67C00', '#FFF1C1'], '#050505', '#ffe7a3', '#d4af37'),
    marbre: P(_t('Marbre'), ['#8D99AE', '#B08968', '#6C757D', '#C9A227', '#495057', '#A68A64', '#ADB5BD', '#7F5539'], '#101010', '#495057', '#b08968', '#f2f0ec'),
    nebuleuse: P(_t('Nébuleuse'), ['#B388FF', '#FF6EC7', '#5CE1E6', '#7C4DFF', '#FFB3E6', '#40C4FF', '#EA80FC', '#8C9EFF'], '#07031a', '#f3e5ff', '#b388ff'),
    solaire: P(_t('Système solaire'), ['#FFB703', '#FB8500', '#8ECAE6', '#E76F51', '#219EBC', '#F4A261', '#CDB4DB', '#90BE6D'], '#02040a', '#fff3b0', '#ffb703'),
    gameboy: P(_t('Poche rétro'), ['#9BBC0F', '#8BAC0F', '#C4E538', '#6E8B0F', '#B8D84A', '#A0C020', '#D4F06A', '#7FA80F'], '#0f380f', '#c4e538', '#9bbc0f'),
    arcade: P(_t('Arcade'), ['#FF1744', '#2979FF', '#FFEA00', '#00E676', '#FF9100', '#D500F9', '#00E5FF', '#FF4081'], '#000000', '#ffffff', '#ffea00'),
    cartoon: P(_t('Dessin animé'), ['#FF595E', '#FFCA3A', '#8AC926', '#1982C4', '#6A4C93', '#FF924C', '#52A675', '#4267AC'], '#0e1a3a', '#ffffff', '#ffca3a'),
    vapor: P(_t('Vaporwave'), ['#FF71CE', '#01CDFE', '#05FFA1', '#B967FF', '#FFFB96', '#FF9DE2', '#7AF7FF', '#C7A6FF'], '#1a0f2e', '#ffd6f5', '#ff71ce'),
    jungle: P(_t('Jungle'), ['#2D6A4F', '#52B788', '#95D5B2', '#B7E4C7', '#40916C', '#74C69D', '#D8F3DC', '#1B4332'], '#030a06', '#d8f3dc', '#52b788'),
    desert: P(_t('Désert'), ['#E9C46A', '#F4A261', '#E76F51', '#D4A373', '#CB997E', '#FFB4A2', '#B5838D', '#DDBEA9'], '#120b05', '#ffe8c2', '#f4a261'),
    toundra: P(_t('Toundra'), ['#A8DADC', '#F1FAEE', '#457B9D', '#CDE7F0', '#8FB8C9', '#E3F2FD', '#6C8EAD', '#B9D6E0'], '#06090d', '#f1faee', '#a8dadc'),
    abysses: P(_t('Abysses'), ['#00F5D4', '#00BBF9', '#9B5DE5', '#3A0CA3', '#4CC9F0', '#7209B7', '#00FFC6', '#4361EE'], '#000814', '#caf0f8', '#00f5d4'),
    volcan: P(_t('Volcan'), ['#FF4800', '#FF7B00', '#FFB700', '#D00000', '#FF9500', '#9D0208', '#FFD000', '#E85D04'], '#080202', '#ffd0a0', '#ff4800'),
    cerisier: P(_t('Cerisier'), ['#E5989B', '#B5838D', '#FFB4A2', '#6D6875', '#F4ACB7', '#9D8189', '#FFCAD4', '#D8A7B1'], '#120a0d', '#6d6875', '#e5989b', '#fbf1f2'),
    automne: P(_t('Automne'), ['#BC4749', '#F2A541', '#6A994E', '#A7754D', '#E07A5F', '#81B29A', '#F4D35E', '#8D5A3B'], '#0b0705', '#f2e8cf', '#e07a5f'),
    aquarelle: P(_t('Aquarelle'), ['#6C9BCF', '#E78F8E', '#8CC7A1', '#F2C57C', '#A491D3', '#5FB3B3', '#F29E6D', '#9DB4C0'], '#101418', '#3d5a80', '#6c9bcf', '#f7f4ee'),
    militaire: P(_t('Kaki'), ['#6B705C', '#A5A58D', '#B7B7A4', '#CB997E', '#7F7F5F', '#DDBEA9', '#5E6146', '#99A07A'], '#0a0b08', '#ddd8c4', '#a5a58d'),
    bonbon: P(_t('Bonbon'), ['#FF66C4', '#5CE1E6', '#FFDE59', '#8C52FF', '#7ED957', '#FF914D', '#38B6FF', '#CB6CE6'], '#140a1c', '#ffffff', '#ff66c4'),
    encre_chine: P(_t('Encre de Chine'), ['#111111', '#B22222', '#444444', '#8B0000', '#2F2F2F', '#C04040', '#666666', '#7A1F1F'], '#0b0b0b', '#111111', '#b22222', '#f3ecdc'),
    pastel_nuit: P(_t('Pastel de nuit'), ['#A0C4FF', '#FFC6FF', '#CAFFBF', '#FFD6A5', '#BDB2FF', '#9BF6FF', '#FDFFB6', '#FFADAD'], '#0d0f1a', '#ffffff', '#a0c4ff'),
  };
  // Ambiances. scene : classique | vivant | galaxie | ville. theme : sombre | clair. decor : '' | etoiles | grille | brume | lucioles.
  // app : réglages d'apparence (bornés côté serveur). forme : sphere | cristal | anneau | diamant.
  const A = (id, nom, groupe, scene, theme, pal, forme, decor, app, texte) => ({ id, nom, groupe, scene, theme, pal, forme, decor, app, texte });
  const doux = { lueur_force: 0.7, lueur_rayon: 0.45, taille_halo: 0.9, opacite_liens: 0.3 };
  const vif = { lueur_force: 1.3, lueur_rayon: 0.6, taille_halo: 1.1, opacite_liens: 0.35 };
  const net = { lueur_force: 0.35, lueur_rayon: 0.3, taille_halo: 0.6, opacite_liens: 0.45 };
  const plat = { lueur_force: 0, lueur_rayon: 0.2, taille_halo: 0.5, opacite_liens: 0.55 };
  const liste = [
    // Espace et jeux
    A('cosmos', _t('Cosmos'), _t('Espace et jeux'), 'galaxie', 'sombre', 'nebuleuse', 'sphere', 'etoiles', vif, _t('Bras de galaxie violets et roses dans un ciel plein d’étoiles.')),
    A('systeme', _t('Système solaire'), _t('Espace et jeux'), 'galaxie', 'sombre', 'solaire', 'sphere', 'etoiles', doux, _t('Des astres chauds et froids, comme des planètes autour d’un soleil.')),
    A('console', _t('Console de navigation'), _t('Espace et jeux'), 'classique', 'sombre', 'console_verte', 'diamant', 'grille', net, _t('Écran de bord vert, grille et coordonnées : on pilote son savoir.')),
    A('ambre', _t('Écran ambre'), _t('Espace et jeux'), 'classique', 'sombre', 'hud_ambre', 'cristal', 'grille', net, _t('Vieux moniteur ambré, lignes fines, ambiance cockpit.')),
    A('nebuleuse', _t('Nébuleuse'), _t('Espace et jeux'), 'vivant', 'sombre', 'nebuleuse', 'sphere', 'etoiles', doux, _t('Des cellules qui flottent dans une nébuleuse.')),
    A('abysses', _t('Abysses'), _t('Espace et jeux'), 'vivant', 'sombre', 'abysses', 'anneau', 'lucioles', doux, _t('Créatures lumineuses du fond des mers.')),
    A('arcade', _t('Arcade'), _t('Espace et jeux'), 'ville', 'sombre', 'arcade', 'sphere', 'grille', vif, _t('Couleurs primaires de salle d’arcade, ville de blocs.')),
    A('poche', _t('Poche rétro'), _t('Espace et jeux'), 'ville', 'sombre', 'gameboy', 'sphere', 'grille', plat, _t('Quatre verts d’écran de poche des années 90.')),
    A('cartoon', _t('Dessin animé'), _t('Espace et jeux'), 'galaxie', 'sombre', 'cartoon', 'sphere', 'etoiles', doux, _t('Petites planètes colorées façon dessin animé.')),
    A('synthwave', _t('Synthwave'), _t('Espace et jeux'), 'ville', 'sombre', 'synthwave', 'sphere', 'grille', vif, _t('Ville néon rose et cyan sur grille infinie.')),
    A('cyber', _t('Cyberpunk'), _t('Espace et jeux'), 'ville', 'sombre', 'cyber', 'diamant', 'brume', vif, _t('Quartiers néon dans la brume.')),
    A('vapor', _t('Vaporwave'), _t('Espace et jeux'), 'galaxie', 'sombre', 'vapor', 'cristal', 'etoiles', doux, _t('Rose, turquoise et violet pastel.')),
    // Ville et architecture
    A('metropole', _t('Métropole de nuit'), _t('Ville et architecture'), 'ville', 'sombre', 'neon', 'sphere', 'brume', doux, _t('La ville d’origine, plus calme, dans la brume.')),
    A('plan', _t('Plan d’architecte'), _t('Ville et architecture'), 'ville', 'sombre', 'plan_bleu', 'sphere', 'grille', plat, _t('Bleu de plan, traits blancs : ton savoir en maquette.')),
    A('maquette', _t('Maquette blanche'), _t('Ville et architecture'), 'ville', 'clair', 'mono', 'sphere', 'grille', plat, _t('Maquette d’architecte en carton blanc.')),
    A('couchant_ville', _t('Ville au couchant'), _t('Ville et architecture'), 'ville', 'sombre', 'couchant', 'sphere', 'brume', doux, _t('Immeubles orangés au coucher du soleil.')),
    A('marbre', _t('Marbre et laiton'), _t('Ville et architecture'), 'ville', 'clair', 'marbre', 'sphere', '', plat, _t('Pierre claire, touches dorées, très chic.')),
    A('glacier_ville', _t('Ville de glace'), _t('Ville et architecture'), 'ville', 'sombre', 'glacier', 'cristal', 'brume', doux, _t('Tours de glace bleutées.')),
    A('desert_ville', _t('Cité du désert'), _t('Ville et architecture'), 'ville', 'sombre', 'desert', 'sphere', 'brume', doux, _t('Cité ocre et sable chaud.')),
    // Pro et entreprise
    A('entreprise', _t('Entreprise'), _t('Pro et entreprise'), 'classique', 'sombre', 'corpo', 'sphere', '', net, _t('Sobre, bleu et gris : prêt pour une présentation.')),
    A('entreprise_clair', _t('Entreprise (clair)'), _t('Pro et entreprise'), 'classique', 'clair', 'corpo', 'sphere', '', plat, _t('Même chose sur fond clair, lisible au projecteur.')),
    A('marches', _t('Salle des marchés'), _t('Pro et entreprise'), 'ville', 'sombre', 'finance', 'sphere', 'grille', net, _t('Vert, rouge et or : tableau de bord financier.')),
    A('clinique', _t('Clinique'), _t('Pro et entreprise'), 'classique', 'clair', 'medical', 'sphere', '', plat, _t('Propre et apaisant, teintes santé.')),
    A('luxe', _t('Or et noir'), _t('Pro et entreprise'), 'classique', 'sombre', 'or_noir', 'diamant', '', doux, _t('Doré sur noir, élégant.')),
    A('donnees', _t('Données'), _t('Pro et entreprise'), 'classique', 'sombre', 'ocean', 'diamant', 'grille', net, _t('Bleus froids et grille : visualisation de données.')),
    A('terminal', _t('Terminal'), _t('Pro et entreprise'), 'classique', 'sombre', 'terminal', 'diamant', 'grille', net, _t('Vert sur noir, pour les gens de code.')),
    A('papier', _t('Papier et encre'), _t('Pro et entreprise'), 'classique', 'clair', 'papier_encre', 'sphere', '', plat, _t('Comme un schéma dessiné à l’encre sur papier crème.')),
    // Nature
    A('foret', _t('Forêt'), _t('Nature'), 'vivant', 'sombre', 'foret', 'sphere', 'lucioles', doux, _t('Sous-bois avec des lucioles.')),
    A('jungle', _t('Jungle'), _t('Nature'), 'vivant', 'sombre', 'jungle', 'sphere', 'brume', doux, _t('Verts profonds et brume humide.')),
    A('aurore', _t('Aurore boréale'), _t('Nature'), 'galaxie', 'sombre', 'aurore', 'sphere', 'etoiles', doux, _t('Rubans verts et bleus dans un ciel nordique.')),
    A('ocean', _t('Océan'), _t('Nature'), 'vivant', 'sombre', 'ocean', 'anneau', 'lucioles', doux, _t('Plancton bleu qui respire.')),
    A('toundra', _t('Toundra'), _t('Nature'), 'classique', 'sombre', 'toundra', 'cristal', 'brume', doux, _t('Froid, calme, givré.')),
    A('volcan', _t('Volcan'), _t('Nature'), 'vivant', 'sombre', 'volcan', 'sphere', 'lucioles', vif, _t('Magma et braises qui montent.')),
    A('automne', _t('Automne'), _t('Nature'), 'classique', 'sombre', 'automne', 'sphere', 'lucioles', doux, _t('Rouille, or et vert mousse.')),
    A('cerisier', _t('Cerisier'), _t('Nature'), 'classique', 'clair', 'cerisier', 'sphere', '', plat, _t('Roses doux sur fond clair, comme au printemps.')),
    // Rétro et pixel
    A('pixel_ville', _t('Ville pixel'), _t('Rétro et pixel'), 'ville', 'sombre', 'arcade', 'sphere', '', plat, _t('Blocs plats, couleurs franches, zéro lueur.')),
    A('poche_galaxie', _t('Galaxie de poche'), _t('Rétro et pixel'), 'galaxie', 'sombre', 'gameboy', 'sphere', 'etoiles', plat, _t('Étoiles en quatre verts.')),
    A('ambre_ville', _t('Ville ambre'), _t('Rétro et pixel'), 'ville', 'sombre', 'hud_ambre', 'sphere', 'grille', net, _t('Maquette de ville sur vieil écran.')),
    A('kaki', _t('Carte d’état-major'), _t('Rétro et pixel'), 'classique', 'sombre', 'militaire', 'diamant', 'grille', net, _t('Kaki, sable et grille : carte de terrain.')),
    A('bonbon', _t('Bonbons'), _t('Rétro et pixel'), 'vivant', 'sombre', 'bonbon', 'sphere', '', vif, _t('Couleurs acidulées qui rebondissent.')),
    // Art et papier
    A('aquarelle', _t('Aquarelle'), _t('Art et papier'), 'classique', 'clair', 'aquarelle', 'sphere', '', plat, _t('Lavis doux sur papier.')),
    A('encre', _t('Encre de Chine'), _t('Art et papier'), 'classique', 'clair', 'encre_chine', 'sphere', '', plat, _t('Noir et rouge sur papier de riz.')),
    A('pastel', _t('Pastel'), _t('Art et papier'), 'vivant', 'sombre', 'pastel_nuit', 'sphere', 'etoiles', doux, _t('Bulles pastel dans la nuit.')),
    A('terre', _t('Terre et épices'), _t('Art et papier'), 'classique', 'sombre', 'terre', 'sphere', '', doux, _t('Ocres, terracotta et sauge.')),
    A('lavande', _t('Lavande et or'), _t('Art et papier'), 'galaxie', 'sombre', 'lavande', 'cristal', 'etoiles', doux, _t('Violet et or, très doux.')),
    // Calme
    A('origine', _t('Néon d’origine'), _t('Calme'), 'classique', 'sombre', 'neon', 'sphere', '', doux, _t('Le cerveau du début, version calme.')),
    A('lune', _t('Clair de lune'), _t('Calme'), 'classique', 'sombre', 'mono', 'sphere', 'etoiles', doux, _t('Gris argent, presque sans couleur.')),
    A('braise', _t('Braises'), _t('Calme'), 'vivant', 'sombre', 'braise', 'sphere', 'lucioles', doux, _t('Comme regarder un feu de camp.')),
    A('glacier', _t('Glacier'), _t('Calme'), 'galaxie', 'sombre', 'glacier', 'cristal', 'etoiles', doux, _t('Bleus glacés et silencieux.')),
    A('jour', _t('Grand jour'), _t('Calme'), 'classique', 'clair', 'neon', 'sphere', '', plat, _t('Les couleurs d’origine sur fond clair.')),
  ];
  window.S2BAmbiances = { palettes, liste, doux, vif, net, plat };
})();
