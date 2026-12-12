/* Dioramas de l’Atlas : même pavillon vu du ciel, du sol et de l’intérieur. */
import { creerRenduLogiciel } from './atlas_diorama_logiciel.js';
import { postesCuisine } from './atlas_ingredients.js';
import { construirePaysage, SOL_PAYSAGE, entreePaysage, modePaysage } from './atlas_paysages.js';
import { profilDiorama, postesDiorama } from './atlas_decors.js';
import { orienter, deplacer, regarder, collerVue } from './atlas_visite.js';

// Clés littérales : le contrôle de parité FR/EN peut les vérifier même pour les postes chargés par thème.
function libelleDiorama(_t, cle) {
  switch (cle) {
    case "L’atelier de la planète": return _t("L’atelier de la planète");
    case "Suis la balise ambrée pour entrer dans l’atelier.": return _t("Suis la balise ambrée pour entrer dans l’atelier.");
    case "Fiches de cette planète": return _t("Fiches de cette planète");
    case "Atelier": return _t("Atelier");
    case "Tourner à gauche": return _t("Tourner à gauche");
    case "Tourner à droite": return _t("Tourner à droite");
    case "Avancer": return _t("Avancer");
    case "Reculer": return _t("Reculer");
    case "Volaille": return _t("Volaille");
    case "Bœuf": return _t("Bœuf");
    case "Porc et agneau": return _t("Porc et agneau");
    case "Poissons et fruits de mer": return _t("Poissons et fruits de mer");
    case "Fruits, légumes et légumineuses": return _t("Fruits, légumes et légumineuses");
    case "Pains, céréales et farines": return _t("Pains, céréales et farines");
    case "Œufs et produits laitiers": return _t("Œufs et produits laitiers");
    case "Herbes, épices et garde-manger": return _t("Herbes, épices et garde-manger");
    case "Cuisine": return _t("Cuisine");
    case "L’atelier des recettes": return _t("L’atelier des recettes");
    case "Suis la balise ambrée pour entrer dans la cuisine.": return _t("Suis la balise ambrée pour entrer dans la cuisine.");
    case "Plein air": return _t("Plein air");
    case "Le refuge forestier": return _t("Le refuge forestier");
    case "Suis la balise pour entrer dans le refuge.": return _t("Suis la balise pour entrer dans le refuge.");
    case "Cybersécurité": return _t("Cybersécurité");
    case "Le centre de supervision": return _t("Le centre de supervision");
    case "Suis la balise pour entrer dans le centre.": return _t("Suis la balise pour entrer dans le centre.");
    case "Technologie et IA": return _t("Technologie et IA");
    case "Le laboratoire des idées": return _t("Le laboratoire des idées");
    case "Suis la balise pour entrer dans le laboratoire.": return _t("Suis la balise pour entrer dans le laboratoire.");
    case "Maison et bricolage": return _t("Maison et bricolage");
    case "L’atelier de fabrication": return _t("L’atelier de fabrication");
    case "Suis la balise pour entrer dans l’atelier.": return _t("Suis la balise pour entrer dans l’atelier.");
    case "Archives": return _t("Archives");
    case "Le pavillon des connaissances": return _t("Le pavillon des connaissances");
    case "Suis la balise pour explorer le pavillon.": return _t("Suis la balise pour explorer le pavillon.");
    case "Abris et couchage": return _t("Abris et couchage");
    case "Feu et cuisine de camp": return _t("Feu et cuisine de camp");
    case "Sentiers et terrain": return _t("Sentiers et terrain");
    case "Équipement et préparation": return _t("Équipement et préparation");
    case "Mots de passe et accès": return _t("Mots de passe et accès");
    case "Réseaux et protection": return _t("Réseaux et protection");
    case "Détection et vigilance": return _t("Détection et vigilance");
    case "Atelier de sécurité": return _t("Atelier de sécurité");
    case "Modèles et calcul local": return _t("Modèles et calcul local");
    case "Prompts et création": return _t("Prompts et création");
    case "Automatisation et agents": return _t("Automatisation et agents");
    case "Expériences et outils": return _t("Expériences et outils");
    case "Plomberie et entretien": return _t("Plomberie et entretien");
    case "Bois et assemblage": return _t("Bois et assemblage");
    case "Finitions et réparations": return _t("Finitions et réparations");
    case "Outils et matériel": return _t("Outils et matériel");
    case "Guides et apprentissage": return _t("Guides et apprentissage");
    case "Exercices et essais": return _t("Exercices et essais");
    case "Références": return _t("Références");
    case "Autres fiches": return _t("Autres fiches");
    case "Son et enregistrement": return _t("Son et enregistrement");
    case "Image et lumière": return _t("Image et lumière");
    case "Rythme et montage": return _t("Rythme et montage");
    case "Projets de création": return _t("Projets de création");
    case "Graines et plants": return _t("Graines et plants");
    case "Eau et entretien": return _t("Eau et entretien");
    case "Sol et récolte": return _t("Sol et récolte");
    case "Projets de jardin": return _t("Projets de jardin");
    case "Entraînement": return _t("Entraînement");
    case "Technique sportive": return _t("Technique sportive");
    case "Jeu et stratégie": return _t("Jeu et stratégie");
    case "Équipement et récupération": return _t("Équipement et récupération");
    case "Traits et esquisses": return _t("Traits et esquisses");
    case "Couleurs et matières": return _t("Couleurs et matières");
    case "Composition et projets": return _t("Composition et projets");
    case "Galerie personnelle": return _t("Galerie personnelle");
    case "Cartes et itinéraires": return _t("Cartes et itinéraires");
    case "Paysages et phénomènes": return _t("Paysages et phénomènes");
    case "Repères et observations": return _t("Repères et observations");
    case "Découvertes": return _t("Découvertes");
    case "Nœuds de pêche": return _t("Nœuds de pêche");
    case "Appâts et leurres": return _t("Appâts et leurres");
    case "Poissons et espèces": return _t("Poissons et espèces");
    case "Techniques et équipement de pêche": return _t("Techniques et équipement de pêche");
    default: return cle;
  }
}

export function ouvrirAtelier({ T, t: _t, planete, ouvrirFiche, retour = () => {},
  conteneur = document.body, visiteAuto = null, parcours = false, sousCategories = [], changerSousCategorie }) {
  const elt = (tag, classe, texte) => {
    const e = document.createElement(tag);
    if (classe) e.className = classe;
    if (texte != null) e.textContent = texte;
    return e;
  };
  const V = (...args) => new T.Vector3(...args);
  const cat = planete.region?.nom || '';
  const gen = window.S2BAtlasGeneration;
  const plan = planete.plan || gen.planMonde(null,cat,planete.nom,planete.region?.libelle);
  const cuisine = plan.type === 'cuisine';
  const profil = profilDiorama(cat, plan, planete.region?.libelle);
  const postes = (cuisine ? postesCuisine(planete.liste,plan) : postesDiorama(cat, planete.liste,plan)).map((poste) => ({
    ...poste, position:[poste.position[0]*2.55, 1.32, poste.position[2]*2.31]
  }));
  const cleStyle='reelcortex-atlas-style-surface';
  let style='paysage';
  try { style=modePaysage(localStorage.getItem(cleStyle)); } catch { /* style naturel */ }
  const deplacerSol=(v,a,l,dt)=>deplacer(v,a,l,dt,SOL_PAYSAGE);
  const regarderSol=(v,c)=>regarder(v,c,SOL_PAYSAGE);
  const cameraSol=(T,v,f)=>collerVue(T,v,f,SOL_PAYSAGE);
  const p = elt(visiteAuto ? 'section' : 'dialog', 'atlas-diorama' + (visiteAuto ? ' atlas-diorama-tour' : ''));
  p.dataset.typeMonde = plan.type;
  p.dataset.styleAtlas = style;
  p.dataset.generation = plan.id;
  if (visiteAuto) p.setAttribute('aria-hidden', 'true');
  else p.setAttribute('aria-labelledby', 'titre-atlas-diorama');
  const couleur = (v, defaut) => typeof v === 'number' ? '#' + v.toString(16).padStart(6, '0') : (v || defaut);
  // L’horizon reprend les tons de l’Atlas courant; le monde garde ses propres matières.
  const cielAtlas = window.S2BAtlasStyles?.actuel()?.palette;
  p.style.setProperty('--diorama-ciel', cielAtlas?.fond || '#04060c');
  p.style.setProperty('--diorama-nebuleuse', cielAtlas?.c?.[0] || '#9b7bff');
  p.style.setProperty('--diorama-couronne', cielAtlas?.c?.[1] || '#4a60bc');
  p.style.setProperty('--diorama-horizon', couleur(profil.horizon, '#152931'));
  const toile = elt('canvas', 'atlas-diorama-toile');
  if (visiteAuto) toile.setAttribute('aria-hidden', 'true');
  else {
    toile.tabIndex = 0;
    toile.setAttribute('aria-label', _t('Vue du paysage. Glisse pour regarder et utilise les flèches pour te déplacer.'));
  }
  p.append(toile);
  const haut = elt('div', 'atlas-diorama-haut');
  const contexte = elt('span', 'atlas-diorama-contexte', [planete.region?.libelle || planete.region?.nom, planete.nom].filter(Boolean).join(' / '));
  const fermer = elt('button', 'atlas-diorama-fermer', _t('Retour en orbite')); fermer.type = 'button';
  const outils=elt('div','atlas-paysage-outils');
  const rendu=elt('select','atlas-paysage-select'); rendu.setAttribute('aria-label',_t('Style du monde'));
  rendu.add(new Option(_t('Paysage'),'paysage')); rendu.add(new Option(_t('Blocs (style Minecraft)'),'blocs')); rendu.value=style;
  if (sousCategories.length>1 && changerSousCategorie) {
    const sections=elt('select','atlas-paysage-select'); sections.setAttribute('aria-label',_t('Sous-catégorie'));
    for(const nom of sousCategories) sections.add(new Option(nom,nom));
    sections.value=planete.nom;
    sections.addEventListener('change',() => changerSousCategorie(sections.value));
    outils.append(sections);
  }
  outils.append(rendu,fermer);
  haut.append(contexte,outils);
  const info = elt('div', 'atlas-diorama-info'); info.setAttribute('aria-live', 'polite');
  const titre = elt('h2', '', planete.nom || planete.region?.libelle || _t('Paysage')); titre.id = 'titre-atlas-diorama';
  const texte = elt('p', '', _t('Explore le terrain. Les repères ouvrent tes fiches.'));
  const avancer = elt('button', 'atlas-diorama-action', _t('Atterrir')); avancer.type = 'button';
  info.append(titre, texte, avancer);
  const balise = elt('button', 'atlas-diorama-balise'); balise.type = 'button';
  balise.setAttribute('aria-label', _t('Atterrir')); balise.hidden = true;
  balise.append(elt('span', 'atlas-diorama-point'));
  const liste = elt('section', 'atlas-diorama-fiches'); liste.hidden = true;
  const entete = elt('div', 'atlas-diorama-liste-entete');
  const sousTitre = elt('h3', '', _t('Fiches de cette planète')); sousTitre.tabIndex = -1;
  sousTitre.id = 'atlas-diorama-fiches-titre';
  liste.setAttribute('aria-labelledby', sousTitre.id);
  const fermerListe = elt('button', 'atlas-diorama-liste-fermer', '×'); fermerListe.type = 'button';
  fermerListe.setAttribute('aria-label', _t('Masquer les fiches'));
  entete.append(sousTitre, fermerListe);
  const resultats = elt('div', 'atlas-diorama-liste-resultats');
  liste.append(entete, resultats);
  const commande = elt('div', 'atlas-diorama-commandes'); commande.hidden = true;
  const raccourcis = elt('div', 'atlas-diorama-raccourcis');
  const menu = elt('select', 'atlas-diorama-postes');
  menu.setAttribute('aria-label', _t('Choisir un poste'));
  const op = new Option(_t('Choisir un poste'), ''); op.disabled = true; menu.add(op);
  const tout = elt('button', 'atlas-diorama-tout', _t('Toutes les fiches')); tout.type = 'button';
  raccourcis.append(menu, tout);
  const aide = elt('p', 'atlas-diorama-aide', _t('Glisse pour regarder autour · Flèches ou ZQSD / WASD pour te déplacer'));
  const fleches = elt('div', 'atlas-diorama-fleches');
  fleches.setAttribute('aria-label', _t('Se déplacer dans le monde'));
  fleches.setAttribute('role', 'group');
  for (const [g, label, action] of [
    ['↶','Tourner à gauche','gauche'], ['↑','Avancer','avance'], ['↓','Reculer','recule'], ['↷','Tourner à droite','droite'],
  ]) {
    const b = elt('button', '', g); b.type = 'button'; b.setAttribute('aria-label', libelleDiorama(_t,label));
    b.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      impulser(action); commandes.add('p:' + action); b.setPointerCapture?.(e.pointerId); planifier();
    });
    for (const ev of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      b.addEventListener(ev, () => commandes.delete('p:' + action));
    }
    b.addEventListener('click', (e) => {
      if (e.detail !== 0 || !auSol) return;
      if (action === 'gauche' || action === 'droite') orienter(vue, action === 'gauche' ? -.29 : .29, 0);
      else for (let i = 0; i < 3; i++) deplacerSol(vue, action === 'avance' ? 1 : -1, 0, .05);
      planifier();
    });
    fleches.append(b);
  }
  commande.append(aide, raccourcis, fleches);
  const bornes = postes.map((poste) => {
    const b = elt('button', 'atlas-diorama-balise atlas-diorama-repere'); b.type = 'button'; b.hidden = true;
    b.setAttribute('aria-label', libelleDiorama(_t,poste.titre));
    b.append(elt('span', 'atlas-diorama-point'), elt('span', 'atlas-diorama-repere-nom', libelleDiorama(_t,poste.titre)));
    b.addEventListener('click', () => montrer(poste));
    menu.add(new Option(libelleDiorama(_t,poste.titre), poste.id));
    return { b, poste };
  });
  menu.value = '';
  const briefing = elt('div', 'atlas-diorama-briefing'); briefing.hidden = true;
  const guidage = elt('div', 'atlas-diorama-guidage'); guidage.setAttribute('role','status');
  const phaseGuide = elt('b', '', _t('01 · Atterrissage'));
  const detailGuide = elt('span', '', _t('La lumière ambrée indique où atterrir.'));
  const progression = elt('div', 'atlas-diorama-guide-progression'); progression.setAttribute('aria-hidden','true');
  const barre = elt('span'); progression.append(barre);
  const main = elt('button', 'atlas-diorama-reprendre', _t('Prendre la main')); main.type = 'button';
  guidage.append(phaseGuide,detailGuide,progression); briefing.append(guidage,main);
  if (!visiteAuto) p.append(haut, info, balise, ...bornes.map(({b}) => b), liste, commande, briefing);

  let ferme = false, auSol = false, mouvement = null, guide = null, raf = 0;
  let largeur = 1, hauteur = 1, observateur, r, scene, pose, instantPrecedent = 0, glisse = null, dernierDeclencheur;
  const vue = entreePaysage(), commandes = new Set();
  if (plan.type==='peche') { vue.z=4.35; vue.site=-.043; }

  const reduit = matchMedia('(prefers-reduced-motion: reduce)');
  const cam = new T.PerspectiveCamera(45, 1, .06, 160);
  const fMobile = () => largeur < 690 ? 66 : 63;
  const lisser = (x) => { const f = Math.max(0, Math.min(1, x)); return f * f * (3 - 2 * f); };
  const interp = (a,b,f) => ({ p:a.p.clone().lerp(b.p,f), a:a.a.clone().lerp(b.a,f), f:T.MathUtils.lerp(a.f,b.f,f) });
  const dehors = () => ({
    p: largeur < 690 ? V(13.4,11.8,21.9) : V(13.9,11.8,20.7),
    a: V(0,1.12,-4.8), f: largeur < 690 ? 47 : 42,
  });
  const pointSol=V(0,1.2,3.6);
  const entree = { p: V(.5,2.3,7.8), a: V(0,1.2,-8.8), f: 59 };
  const loin = { p: V(21,17.2,30), a: V(0,1.08,-6.2), f: 46 };
  const dureeGuide = 10700;
  const vedette = (cuisine && postes.find((poste) => poste.id === 'boeuf' && poste.fiches.length))
    || postes.find((poste) => poste.fiches.length) || null;
  const cibleGuide = vedette?.position || [0,1.84,-3.35];
  function trajectoireGuide(t) {
    const ms = Math.max(0, t - guide.debut), q = Math.min(1, ms / dureeGuide);
    barre.style.transform = 'scaleX(' + q + ')';
    const phase = ms < 2900 ? 0 : ms < 5450 ? 1 : ms < 7900 ? 2 : 3;
    if (guide.phase !== phase) {
      guide.phase = phase;
      const titres = [_t('01 · Approche'), _t('02 · Atterrissage'), _t('03 · Sur la planète'), _t('04 · Au repère')];
      const textes = [_t('La lumière ambrée indique où atterrir.'), _t('On descend de l’orbite vers le paysage.'),
        _t('Chaque objet indique les fiches de son poste.'), _t('Ouvre une fiche ou continue la visite librement.')];
      phaseGuide.textContent = titres[phase]; detailGuide.textContent = textes[phase];
      p.dataset.guidePhase = String(phase);
    }
    if (phase === 0) {
      const a = dehors();
      a.p.x *= 1.08; a.p.y *= .93;
      return interp(loin,a,lisser(ms/2900));
    }
    if (phase === 1) {
      const a = dehors(); a.p.x *= 1.08; a.p.y *= .93;
      const d = (ms-2900)/2550;
      if (d < .69) return interp(a,entree,lisser(d/.69));
      return interp(entree,cameraSol(T,vue,fMobile()),lisser((d-.69)/.31));
    }
    auSol = true; p.dataset.auSol = 'true';
    const largeurPiste = cibleGuide[0], cote = Math.sign(largeurPiste);
    if (phase === 2) {
      const d = lisser((ms-5450)/2450);
      vue.z = 6.7 - d*5.54; vue.x = -cote*d*.25;
      vue.lacet = cote*Math.sin(d*Math.PI*.82)*.35; vue.site = -.045;
    } else {
      const d = lisser((ms-7900)/(dureeGuide-7900));
      const visee = { ...vue, x: -cote*.25+cote*.52*d, z: -.06 + (Math.max(-2.9,Math.min(1.36,cibleGuide[2]+.88))+.06)*d };
      regarderSol(visee,cibleGuide);
      const angle = cote*Math.sin(Math.PI*.82)*.35;
      vue.x = visee.x; vue.z = visee.z;
      vue.lacet = angle + (visee.lacet-angle)*d; vue.site = -.045 + (visee.site+.045)*d;
    }
    if (q>=1) terminerGuide(true);
    return cameraSol(T,vue,fMobile());
  }
  function terminerGuide(fiches = false) {
    guide = null; briefing.hidden = true; delete p.dataset.guidePhase;
    if (auSol) {
      entreeTerminee();
      if (fiches && vedette) montrer(vedette);
    } else {
      info.hidden = false; avancer.hidden = false;
      avancer.focus({preventScroll:true});
    }
    planifier();
  }
  main.addEventListener('click', () => terminerGuide());
  const fermerAbo = () => detruire();
  const pauseTouches = () => { commandes.clear(); glisse = null; };
  function detruire(remettreFocus = true) {
    if (ferme) return;
    ferme = true; cancelAnimationFrame(raf); observateur?.disconnect();
    removeEventListener('blur', pauseTouches);
    visiteAuto?.signal?.removeEventListener('abort', fermerAbo);
    // Rendre la fiche à l’app avant de retirer le monde, même en cas de chargement en cours.
    window.S2BAtlasLecture?.fermer(p,false);
    if (p.open) p.close();
    p.remove();
    libererScene(scene);
    r?.dispose?.(); r?.forceContextLoss?.();
    retour(remettreFocus);
  }
  function libererScene(ancienne) {
    if (ancienne) {
      const geometries = new Set(), mats = new Set(), textures = new Set();
      ancienne.traverse((o) => {
        if (o.geometry) geometries.add(o.geometry);
        if (o.material) for (const m of [o.material].flat()) mats.add(m);
      });
      for (const m of mats) { if (m.map) textures.add(m.map); m.dispose(); }
      for (const g of geometries) g.dispose();
      for (const x of textures) x.dispose();
    }
  }
  const etatTouche = (nom) => Array.from(commandes).some((s) => s.endsWith(':' + nom));
  const ecart = (a,b) => Number(etatTouche(a)) - Number(etatTouche(b));
  function projection(b,pos,actif,zones) {
    const vecteur = pos.clone().sub(cam.position);
    const fwd = cam.getWorldDirection(V());
    if (!actif || fwd.dot(vecteur) <= .09) { b.hidden = true; return; }
    const q = pos.clone().project(cam), x = (q.x * .5 + .5) * largeur, y = (.5 - q.y * .5) * hauteur;
    const int = auSol;
    const chevauche = zones.some(([a,c]) => Math.abs(x-a) < (largeur < 700 ? 59 : 108) && Math.abs(y-c) < 42);
    const marge = int ? (largeur<700 ? 52 : 76) : 27;
    b.hidden = chevauche || x < marge || x > largeur - marge || y < (int ? 69 : 37) || y > hauteur - (int ? 106 : 28);
    if (!b.hidden) zones.push([x,y]);
    b.style.left = x + 'px'; b.style.top = y + 'px';
  }
  function dessiner(t) {
    raf = 0;
    if (ferme || visiteAuto?.signal?.aborted) return;
    const dt = instantPrecedent ? Math.max(0, Math.min(.05, (t - instantPrecedent) / 1000)) : 1/60;
    instantPrecedent = t;
    const but = auSol ? cameraSol(T, vue, fMobile()) : dehors();
    if (guide) {
      pose = trajectoireGuide(t);
      if (guide) planifier();
    } else if (visiteAuto) {
      const d = Math.max(0, Date.now() - visiteAuto.debut);
      if (reduit.matches) pose = cameraSol(T,vue,fMobile());
      else if (d < 5200) {
        const v = dehors();
        v.p.x += Math.cos(d/3800)*3; v.p.z += Math.sin(d/4000)*1.7;
        pose = reduit.matches ? v : interp(loin, v, lisser(d/3100));
      } else if (d < 7600) {
        const f = (d - 5200)/2400;
        pose = reduit.matches ? cameraSol(T,vue,fMobile()) : f < .62 ? interp(dehors(),entree,lisser(f/.62)) : interp(entree,cameraSol(T,vue,fMobile()),lisser((f-.62)/.38));
      } else {
        const q = Math.min(1, (d - 7600)/8300);
        const cible = { x: .40*Math.sin(q*Math.PI), z: 6.7 - q*6.8, lacet: Math.sin(q * 6.5)*1.16, site: -.047 };
        pose = cameraSol(T, reduit.matches ? vue : cible, fMobile());
      }
      if (!reduit.matches && d < 16000) planifier();
    } else if (mouvement) {
      const f = Math.max(0, Math.min(1, (t - mouvement.debut) / mouvement.duree));
      pose = mouvement.entre && f < .71 ? interp(mouvement.depart, entree, lisser(f/.71))
        : interp(mouvement.entre ? entree : mouvement.depart, but, lisser(mouvement.entre ? (f-.71)/.29 : f));
      if (f < 1) planifier();
      else {
        const etaitEntree = mouvement.entre;
        mouvement = null;
        if (etaitEntree) entreeTerminee();
      }
    } else {
      if (auSol && !liste.hidden) pauseTouches();
      if (auSol && commandes.size) {
        orienter(vue, ecart('droite','gauche') * dt * 1.43, 0);
        deplacerSol(vue, ecart('avance','recule'), ecart('lateralDroite','lateralGauche'), dt);
        pose = cameraSol(T,vue,fMobile());
        planifier();
      } else pose = but;
    }
    cam.fov = pose.f;
    cam.position.copy(pose.p); cam.lookAt(pose.a);
    const c = visiteAuto?.vue?.();
    if (c && c.W >= largeur && c.H >= hauteur) cam.setViewOffset(c.W, c.H, c.ox, c.oy, largeur, hauteur);
    else cam.setViewOffset(largeur, hauteur, auSol || visiteAuto ? 0 : largeur < 690 ? 0 : -largeur * .125,
      auSol || visiteAuto ? 0 : largeur < 690 ? hauteur * .14 : 0, largeur, hauteur);
    cam.updateMatrixWorld();
    if (r.renderSoftware) r.renderSoftware(scene, cam); else r.render(scene, cam);
    if (!visiteAuto) {
      const places = [];
      projection(balise, pointSol, !guide && !auSol && !mouvement, places);
      for (const {b,poste} of bornes) projection(b, V(...poste.position), !guide && auSol && !mouvement && liste.hidden, places);
    }
  }
  function planifier() { if (!ferme && !raf) raf = requestAnimationFrame(dessiner); }
  function taille() {
    if (ferme) return;
    largeur = Math.max(1,p.clientWidth); hauteur = Math.max(1,p.clientHeight);
    r.setSize(largeur,hauteur,false); planifier();
  }
  function entreeTerminee() {
    commande.hidden = false; info.hidden = true;
    toile.focus({preventScroll:true});
  }
  function entrer() {
    if (auSol) return;
    mouvement = reduit.matches ? null : { depart: pose || dehors(), debut: performance.now(), duree: 1350, entre: true };
    auSol = true; p.dataset.auSol = 'true';
    titre.classList.add('atlas-diorama-sr');
    texte.hidden = true; avancer.hidden = true;
    if (!mouvement) entreeTerminee();
    planifier();
  }
  function montrer(poste) {
    if (!auSol) return;
    pauseTouches(); dernierDeclencheur = document.activeElement;
    if (poste) regarderSol(vue, poste.position);
    sousTitre.textContent = libelleDiorama(_t,poste?.titre || 'Fiches de cette planète');
    menu.value = poste?.id || '';
    resultats.replaceChildren();
    const fiches = poste ? poste.fiches : planete.liste;
    for (const fiche of fiches) {
      const b = elt('button', 'atlas-diorama-fiche', fiche.titre); b.type = 'button';
      b.addEventListener('click', () => {
        pauseTouches();
        ouvrirFiche(fiche, { conteneur:p, declencheur:b });
      });
      resultats.append(b);
    }
    if (!fiches.length) resultats.append(elt('p', 'atlas-diorama-vide', _t('Ce poste n’a pas encore de fiche sur cette planète.')));
    liste.hidden = false;
    sousTitre.focus({preventScroll:true});
    planifier();
  }
  function masquerListe() {
    liste.hidden = true; menu.value = '';
    if (dernierDeclencheur?.isConnected && !dernierDeclencheur.hidden) dernierDeclencheur.focus({preventScroll:true});
    else toile.focus({preventScroll:true});
    planifier();
  }
  function impulser(action) {
    if (action === 'gauche' || action === 'droite') orienter(vue,action === 'gauche' ? -.062 : .062,0);
    else deplacerSol(vue, action === 'avance' ? 1 : action === 'recule' ? -1 : 0,
      action === 'lateralDroite' ? 1 : action === 'lateralGauche' ? -1 : 0, .035);
  }
  const touches = {
    w:'avance', z:'avance', ArrowUp:'avance', s:'recule', ArrowDown:'recule',
    a:'lateralGauche', q:'lateralGauche', d:'lateralDroite',
    ArrowLeft:'gauche', ArrowRight:'droite',
  };
  if (!visiteAuto) {
    avancer.addEventListener('click', entrer); balise.addEventListener('click', entrer);
    rendu.addEventListener('change', () => {
      const nouveau=modePaysage(rendu.value);
      if (nouveau===style) return;
      const prochain=construirePaysage(T,plan,postes,nouveau);
      libererScene(scene); scene=prochain; style=nouveau; p.dataset.styleAtlas=style;
      try { localStorage.setItem(cleStyle,style); } catch { /* préférence pour cette visite */ }
      planifier();
    });
    fermer.addEventListener('click', () => detruire());
    fermerListe.addEventListener('click', masquerListe);
    menu.addEventListener('change', () => montrer(postes.find((o) => o.id === menu.value)));
    tout.addEventListener('click', () => montrer());
    addEventListener('blur', pauseTouches);
    p.addEventListener('cancel', (event) => {
      event.preventDefault(); if (!liste.hidden) masquerListe(); else detruire();
    });
    p.addEventListener('keydown', (e) => {
      if (!auSol || guide || mouvement || !liste.hidden || e.ctrlKey || e.metaKey || e.altKey || /SELECT|INPUT|TEXTAREA/.test(e.target.tagName)) return;
      const k = e.key.length === 1 ? e.key.toLowerCase() : e.key, a = touches[k];
      if (!a) return; e.preventDefault(); e.stopPropagation();
      if (!e.repeat) impulser(a);
      commandes.add('k:' + k + ':' + a); planifier();
    });
    p.addEventListener('keyup', (e) => {
      const k = e.key.length === 1 ? e.key.toLowerCase() : e.key, a = touches[k];
      if (a) commandes.delete('k:' + k + ':' + a);
    });
    toile.addEventListener('pointerdown', (e) => {
      if (!auSol || guide || mouvement || !liste.hidden || e.button !== 0) return;
      toile.focus({preventScroll:true}); glisse = {id:e.pointerId, x:e.clientX, y:e.clientY};
      toile.setPointerCapture?.(e.pointerId);
    });
    toile.addEventListener('pointermove', (e) => {
      if (glisse?.id !== e.pointerId) return;
      orienter(vue, (e.clientX - glisse.x)*.0044, -(e.clientY - glisse.y)*.0041);
      glisse.x = e.clientX; glisse.y = e.clientY;
      planifier();
    });
    for (const ev of ['pointerup','pointercancel','lostpointercapture']) toile.addEventListener(ev, (e) => {
      if (glisse?.id === e.pointerId) glisse = null;
    });
  }


  if (visiteAuto?.signal?.aborted) return { fermer: () => {} };
  visiteAuto?.signal?.addEventListener('abort', fermerAbo, {once:true});
  try {
    const params = { antialias: true, alpha: true };
    const gl = toile.getContext('webgl2', params);
    r = gl ? new T.WebGLRenderer({ canvas: toile, context: gl, ...params }) : creerRenduLogiciel(T, toile);
    if (gl) {
      r.outputColorSpace = T.SRGBColorSpace; r.toneMapping = T.ACESFilmicToneMapping;
      r.toneMappingExposure = 1.22; r.setPixelRatio(Math.min(devicePixelRatio,1.65));
      toile.addEventListener('webglcontextlost', () => detruire(), { once:true });
    }
    scene = construirePaysage(T,plan,postes,style);
    conteneur.append(p); if (!visiteAuto) p.showModal();
    if (parcours && !reduit.matches && !visiteAuto) {
      guide = {debut: performance.now(), phase: -1};
      briefing.hidden = false; info.hidden = true; main.focus({preventScroll:true});
    } else if (!visiteAuto) {
      pose=dehors();
      entrer();
    }
    observateur = new ResizeObserver(taille); observateur.observe(p); taille();
  } catch (erreur) {
    detruire();
    throw erreur;
  }
  return { fermer: () => detruire() };
}
