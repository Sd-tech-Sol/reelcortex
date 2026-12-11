/* Dioramas de l’Atlas : même pavillon vu du ciel, du sol et de l’intérieur. */
import { creerRenduLogiciel } from './atlas_diorama_logiciel.js';
import { postesCuisine, decorerCuisine } from './atlas_ingredients.js';
import { profilDiorama, postesDiorama, decorerDiorama } from './atlas_decors.js';
import { entreeVisiteur, orienter, deplacer, regarder, collerVue } from './atlas_visite.js';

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
    default: return cle;
  }
}

export function ouvrirAtelier({ T, t: _t, planete, ouvrirFiche, retour = () => {},
  conteneur = document.body, visiteAuto = null, parcours = false, reprise = null }) {
  const elt = (tag, classe, texte) => {
    const e = document.createElement(tag);
    if (classe) e.className = classe;
    if (texte != null) e.textContent = texte;
    return e;
  };
  const V = (...args) => new T.Vector3(...args);
  const cat = planete.region?.nom || '';
  const cuisine = cat === '01_COOKING_RECIPES';
  const profil = profilDiorama(cat);
  const postes = (cuisine ? postesCuisine(planete.liste) : postesDiorama(cat, planete.liste)) || [];
  const p = elt(visiteAuto ? 'section' : 'dialog', 'atlas-diorama' + (visiteAuto ? ' atlas-diorama-tour' : ''));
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
    toile.setAttribute('aria-label', _t('Vue de la pièce. Glisse pour regarder, utilise les flèches pour te déplacer.'));
  }
  p.append(toile);
  const haut = elt('div', 'atlas-diorama-haut');
  const contexte = elt('span', 'atlas-diorama-contexte', [planete.region?.libelle || planete.region?.nom, planete.nom].filter(Boolean).join(' / '));
  const fermer = elt('button', 'atlas-diorama-fermer', _t('Retour en orbite')); fermer.type = 'button';
  haut.append(contexte, fermer);
  const info = elt('div', 'atlas-diorama-info'); info.setAttribute('aria-live', 'polite');
  const titre = elt('h2', '', libelleDiorama(_t,profil.lieu || 'L’atelier de la planète')); titre.id = 'titre-atlas-diorama';
  const texte = elt('p', '', libelleDiorama(_t,profil.description || 'Suis la balise ambrée pour entrer dans l’atelier.'));
  const avancer = elt('button', 'atlas-diorama-action', _t('Entrer dans la pièce')); avancer.type = 'button';
  info.append(titre, texte, avancer);
  const balise = elt('button', 'atlas-diorama-balise'); balise.type = 'button';
  balise.setAttribute('aria-label', _t('Entrer dans la pièce')); balise.hidden = true;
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
  fleches.setAttribute('aria-label', _t('Déplacement dans la pièce'));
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
      if (e.detail !== 0 || !interieur) return;
      if (action === 'gauche' || action === 'droite') orienter(vue, action === 'gauche' ? -.29 : .29, 0);
      else for (let i = 0; i < 3; i++) deplacer(vue, action === 'avance' ? 1 : -1, 0, .05);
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
  const detailGuide = elt('span', '', _t('La lumière ambrée marque l’entrée.'));
  const progression = elt('div', 'atlas-diorama-guide-progression'); progression.setAttribute('aria-hidden','true');
  const barre = elt('span'); progression.append(barre);
  const main = elt('button', 'atlas-diorama-reprendre', _t('Prendre la main')); main.type = 'button';
  guidage.append(phaseGuide,detailGuide,progression); briefing.append(guidage,main);
  if (!visiteAuto) p.append(haut, info, balise, ...bornes.map(({b}) => b), liste, commande, briefing);

  let ferme = false, interieur = false, mouvement = null, guide = null, raf = 0;
  let largeur = 1, hauteur = 1, observateur, r, scene, entry, pose, instantPrecedent = 0, glisse = null, dernierDeclencheur;
  const vue = entreeVisiteur(), commandes = new Set();
  let seed = 95931;
  const paint = new T.Color();
  const random = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);
  const reduit = matchMedia('(prefers-reduced-motion: reduce)');
  const cam = new T.PerspectiveCamera(45, 1, .06, 160);
  const fMobile = () => largeur < 690 ? 66 : 63;
  const lisser = (x) => { const f = Math.max(0, Math.min(1, x)); return f * f * (3 - 2 * f); };
  const interp = (a,b,f) => ({ p:a.p.clone().lerp(b.p,f), a:a.a.clone().lerp(b.a,f), f:T.MathUtils.lerp(a.f,b.f,f) });
  const dehors = () => ({
    p: largeur < 690 ? V(13.4,11.8,21.9) : V(13.9,11.8,20.7),
    a: V(0,1.32,.4), f: largeur < 690 ? 47 : 42,
  });
  const entree = { p: V(0,2.25,4.4), a: V(0,1.95,-2.8), f: 56 };
  const loin = { p: V(21,17.2,30), a: V(0,1.32,.35), f: 46 };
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
      const titres = [_t('01 · Atterrissage'), _t('02 · Le seuil'), _t('03 · Dans la pièce'), _t('04 · Au poste')];
      const textes = [_t('La lumière ambrée marque l’entrée.'), _t('Le sentier mène à la porte.'),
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
      return interp(entree,collerVue(T,vue,fMobile()),lisser((d-.69)/.31));
    }
    interieur = true; p.dataset.interieur = 'true';
    const largeurPiste = cibleGuide[0], cote = Math.sign(largeurPiste);
    if (phase === 2) {
      const d = lisser((ms-5450)/2450);
      vue.z = 1.48 - d*1.54; vue.x = -cote*d*.25;
      vue.lacet = cote*Math.sin(d*Math.PI*.82)*.35; vue.site = -.045;
    } else {
      const d = lisser((ms-7900)/(dureeGuide-7900));
      const visee = { ...vue, x: -cote*.25+cote*.52*d, z: -.06 + (Math.max(-2.9,Math.min(1.36,cibleGuide[2]+.88))+.06)*d };
      regarder(visee,cibleGuide);
      const angle = cote*Math.sin(Math.PI*.82)*.35;
      vue.x = visee.x; vue.z = visee.z;
      vue.lacet = angle + (visee.lacet-angle)*d; vue.site = -.045 + (visee.site+.045)*d;
    }
    if (q>=1) terminerGuide(true);
    return collerVue(T,vue,fMobile());
  }
  function terminerGuide(fiches = false) {
    guide = null; briefing.hidden = true; delete p.dataset.guidePhase;
    if (interieur) {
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
    // Retirer d’abord les écouteurs et la surface de rendu. Pas de réouverture tardive après Échap.
    if (p.open) p.close();
    p.remove();
    if (scene) {
      const geometries = new Set(), mats = new Set(), textures = new Set();
      scene.traverse((o) => {
        if (o.geometry) geometries.add(o.geometry);
        if (o.material) for (const m of [o.material].flat()) mats.add(m);
      });
      for (const m of mats) { if (m.map) textures.add(m.map); m.dispose(); }
      for (const g of geometries) g.dispose();
      for (const x of textures) x.dispose();
    }
    r?.dispose?.(); r?.forceContextLoss?.();
    retour(remettreFocus);
  }
  const etatTouche = (nom) => Array.from(commandes).some((s) => s.endsWith(':' + nom));
  const ecart = (a,b) => Number(etatTouche(a)) - Number(etatTouche(b));
  function projection(b,pos,actif,zones) {
    const vecteur = pos.clone().sub(cam.position);
    const fwd = cam.getWorldDirection(V());
    if (!actif || fwd.dot(vecteur) <= .09) { b.hidden = true; return; }
    const q = pos.clone().project(cam), x = (q.x * .5 + .5) * largeur, y = (.5 - q.y * .5) * hauteur;
    const int = interieur;
    const chevauche = zones.some(([a,c]) => Math.abs(x-a) < (largeur < 700 ? 59 : 108) && Math.abs(y-c) < 42);
    b.hidden = chevauche || x < 27 || x > largeur - 27 || y < (int ? 69 : 37) || y > hauteur - (int ? 106 : 28);
    if (!b.hidden) zones.push([x,y]);
    b.style.left = x + 'px'; b.style.top = y + 'px';
  }
  function dessiner(t) {
    raf = 0;
    if (ferme || visiteAuto?.signal?.aborted) return;
    const dt = instantPrecedent ? Math.max(0, Math.min(.05, (t - instantPrecedent) / 1000)) : 1/60;
    instantPrecedent = t;
    const but = interieur ? collerVue(T, vue, fMobile()) : dehors();
    if (guide) {
      pose = trajectoireGuide(t);
      if (guide) planifier();
    } else if (visiteAuto) {
      const d = Math.max(0, Date.now() - visiteAuto.debut);
      if (reduit.matches) pose = collerVue(T,vue,fMobile());
      else if (d < 5200) {
        const v = dehors();
        v.p.x += Math.cos(d/3800)*3; v.p.z += Math.sin(d/4000)*1.7;
        pose = reduit.matches ? v : interp(loin, v, lisser(d/3100));
      } else if (d < 7600) {
        const f = (d - 5200)/2400;
        pose = reduit.matches ? collerVue(T,vue,fMobile()) : f < .62 ? interp(dehors(),entree,lisser(f/.62)) : interp(entree,collerVue(T,vue,fMobile()),lisser((f-.62)/.38));
      } else {
        const q = Math.min(1, (d - 7600)/8300);
        const cible = { x: .40*Math.sin(q*Math.PI), z: 1.48 - q*2.8, lacet: Math.sin(q * 6.5)*1.16, site: -.047 };
        pose = collerVue(T, reduit.matches ? vue : cible, fMobile());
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
      if (interieur && !liste.hidden) pauseTouches();
      if (interieur && commandes.size) {
        orienter(vue, ecart('droite','gauche') * dt * 1.43, 0);
        deplacer(vue, ecart('avance','recule'), ecart('lateralDroite','lateralGauche'), dt);
        pose = collerVue(T,vue,fMobile());
        planifier();
      } else pose = but;
    }
    cam.fov = pose.f;
    cam.position.copy(pose.p); cam.lookAt(pose.a);
    const c = visiteAuto?.vue?.();
    if (c && c.W >= largeur && c.H >= hauteur) cam.setViewOffset(c.W, c.H, c.ox, c.oy, largeur, hauteur);
    else cam.setViewOffset(largeur, hauteur, interieur || visiteAuto ? 0 : largeur < 690 ? 0 : -largeur * .125,
      interieur || visiteAuto ? 0 : largeur < 690 ? hauteur * .14 : 0, largeur, hauteur);
    cam.updateMatrixWorld();
    if (r.renderSoftware) r.renderSoftware(scene, cam); else r.render(scene, cam);
    if (!visiteAuto) {
      const places = [];
      projection(balise, entry, !guide && !interieur && !mouvement, places);
      for (const {b,poste} of bornes) projection(b, V(...poste.position), !guide && interieur && !mouvement && liste.hidden, places);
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
    if (interieur) return;
    mouvement = reduit.matches ? null : { depart: pose || dehors(), debut: performance.now(), duree: 2240, entre: true };
    interieur = true; p.dataset.interieur = 'true';
    titre.classList.add('atlas-diorama-sr');
    texte.hidden = true; avancer.hidden = true;
    if (!mouvement) entreeTerminee();
    planifier();
  }
  function montrer(poste) {
    if (!interieur) return;
    pauseTouches(); dernierDeclencheur = document.activeElement;
    if (poste) regarder(vue, poste.position);
    sousTitre.textContent = libelleDiorama(_t,poste?.titre || 'Fiches de cette planète');
    menu.value = poste?.id || '';
    resultats.replaceChildren();
    const fiches = poste ? poste.fiches : planete.liste;
    for (const fiche of fiches) {
      const b = elt('button', 'atlas-diorama-fiche', fiche.titre); b.type = 'button';
      b.addEventListener('click', () => { const position = {...vue}; detruire(false); ouvrirFiche(fiche, position); });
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
    else deplacer(vue, action === 'avance' ? 1 : action === 'recule' ? -1 : 0,
      action === 'lateralDroite' ? 1 : action === 'lateralGauche' ? -1 : 0, .035);
  }
  const touches = {
    w:'avance', z:'avance', ArrowUp:'avance', s:'recule', ArrowDown:'recule',
    a:'lateralGauche', q:'lateralGauche', d:'lateralDroite',
    ArrowLeft:'gauche', ArrowRight:'droite',
  };
  if (!visiteAuto) {
    avancer.addEventListener('click', entrer); balise.addEventListener('click', entrer);
    fermer.addEventListener('click', () => detruire());
    fermerListe.addEventListener('click', masquerListe);
    menu.addEventListener('change', () => montrer(postes.find((o) => o.id === menu.value)));
    tout.addEventListener('click', () => montrer());
    addEventListener('blur', pauseTouches);
    p.addEventListener('cancel', (event) => {
      event.preventDefault(); if (!liste.hidden) masquerListe(); else detruire();
    });
    p.addEventListener('keydown', (e) => {
      if (!interieur || guide || mouvement || !liste.hidden || e.ctrlKey || e.metaKey || e.altKey || /SELECT|INPUT|TEXTAREA/.test(e.target.tagName)) return;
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
      if (!interieur || guide || mouvement || !liste.hidden || e.button !== 0) return;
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



function basicLights(scene, intensity){
  scene.add(new T.HemisphereLight(0xd4dcfa,0x68627c,intensity));
  const key=new T.DirectionalLight(0xe1e8ff,2.3); key.position.set(-5,10,6); scene.add(key);
  const rim=new T.DirectionalLight(0xa8a3ed,.62); rim.position.set(4,4,-8); scene.add(rim);
}
function texture(make,width=256,height=256){
  const c=document.createElement("canvas");c.width=width;c.height=height;
  const ctx=c.getContext("2d");make(ctx,width,height);
  const tx=new T.CanvasTexture(c);tx.colorSpace=T.SRGBColorSpace;tx.anisotropy=Math.min(r.capabilities.getMaxAnisotropy(),8);return tx;
}
let glowMap;
const glow=(scene,pos,scale,color,opacity=.8)=>{
  glowMap ??= texture((c,w)=>{const g=c.createRadialGradient(w/2,w/2,0,w/2,w/2,w/2);
    for(const [p,v] of [[0,1],[.12,.85],[.27,.26],[.55,.09],[1,0]])g.addColorStop(p,"rgba(255,225,166,"+v+")");
    c.fillStyle=g;c.fillRect(0,0,w,w);},128,128);
  const sprite=new T.Sprite(new T.SpriteMaterial({map:glowMap,color,transparent:true,opacity,depthWrite:false,blending:T.AdditiveBlending,toneMapped:false}));
  sprite.scale.set(scale,scale,1);sprite.position.copy(pos);scene.add(sprite);return sprite;
};
const m=(c,roughness=.88,metalness=0)=>new T.MeshStandardMaterial({color:c,roughness,metalness});
const E=(c)=>new T.MeshBasicMaterial({color:c});
const geometry={};
function box(s,x,y,z,w,h,d,mat){
  const mesh=new T.Mesh(geometry.cube??=new T.BoxGeometry(),mat);
  mesh.position.set(x,y,z);mesh.scale.set(w,h,d);s.add(mesh);return mesh;
}
function cyl(s,x,y,z,t,b,h,mat,segments=28){
  const mesh=new T.Mesh(new T.CylinderGeometry(t,b,h,segments),mat);
  mesh.position.set(x,y,z);s.add(mesh);return mesh;
}
function ball(s,x,y,z,sx,sy,sz,mat){
  const mesh=new T.Mesh(geometry.ball??=new T.IcosahedronGeometry(1,2),mat);
  mesh.position.set(x,y,z);mesh.scale.set(sx,sy,sz);s.add(mesh);return mesh;
}
function tube(s,p,diam,mat){
  const mesh=new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(p),Math.max(12,p.length*8),diam,7,false),mat);
  s.add(mesh);return mesh;
}
function pane(s,x,y,z,w,h,d,frame,glass){
  box(s,x,y,z,w,h,d,frame);box(s,x,y,z+d/2+.012,w-.095,h-.095,.024,glass);
}
function arch(s, x, z, half, bottom, rise, mat, radius){
  const p=[V(x-half,bottom,z),V(x-half,rise,z)];
  for(let j=1;j<=20;j++){const a=Math.PI-j/20*Math.PI;p.push(V(x+Math.cos(a)*half,rise+Math.sin(a)*half*.72,z));}
  p.push(V(x+half,bottom,z));return tube(s,p,radius,mat);
}
function rock(s,x,y,z,k,mat){
  const b=ball(s,x,y,z,k,.69*k,.80*k,mat);b.rotation.set(random(),random()*4,random());return b;
}
function diorama(){
  const s=new T.Scene();basicLights(s,1.15);
  const poussiere=[];
  for(let i=0;i<145;i++){
    const a=random()*Math.PI*2, d=12+random()*44;
    poussiere.push(Math.cos(a)*d, (random()-.18)*26, Math.sin(a)*d);
  }
  const haloCiel=new T.BufferGeometry();
  haloCiel.setAttribute('position',new T.Float32BufferAttribute(poussiere,3));
  s.add(new T.Points(haloCiel,new T.PointsMaterial({color:0xdde2ff,size:.033,opacity:.54,transparent:true,depthWrite:false})));
  const solTeinte = new T.Color(profil.sol ?? 0x40645b);
  const teintes = (clair) => solTeinte.clone().offsetHSL(0,0,clair);
  const structure = new T.Color(profil.murs ?? 0x263d3e);
  if (cuisine) structure.lerp(new T.Color(0x232441), .55);
  const teal=m(structure,.68,.17), dark=m(teintes(-.14),.77,.16), clay=m(teintes(.05),.97), rockA=m(teintes(-.07)), rockB=m(teintes(.085));
  const roof=m(profil.toit ?? 0x34545a,.62,.20), steel=m(teintes(.04),.45,.44);
  const bronze=m(new T.Color(profil.accent ?? 0xa6754b).lerp(new T.Color(0xa6754b), .59),.37,.52);
  const floor=m(profil.bois ?? 0x8a7763), cream=m(0xc9b79b), amber=E(0xffbb64), luminous=E(0xffe1a4);
  const warmGlass=new T.MeshStandardMaterial({color:0x5e5d4d,roughness:.45,metalness:.19,emissive:0xc48358,emissiveIntensity:.17});
  const gravel=[.022,.06,-.025,.04,.08].map((n)=>m(teintes(n)));
  const lawn=[-.024,.013,.025,-.035,.045].map((n)=>m(teintes(n)));
  const e1=new T.PointLight(0xffae59,21,18,2);e1.position.set(-.3,3.1,1.7);s.add(e1);
  const e2=new T.PointLight(0xffc780,18,12,2);e2.position.set(.4,3.3,-2.9);s.add(e2);
  const e3=new T.PointLight(0xa8b7f3,16,17,2);e3.position.set(3.1,4.4,2.9);s.add(e3);
  // Floating eroded terrain with a terraced outline and hand-placed strata.
  const count=52, angles=[], edges=[];
  for(let i=0;i<count;i++){
    const a=i/count*Math.PI*2,f=1+.06*Math.sin(a*5+.8)+.032*Math.cos(a*11)+.016*(random()-.5);
    angles.push(a); edges.push(V(Math.cos(a)*9.0*f,-.18,Math.sin(a)*7.4*f));
  }
  function ringShape(points,heights,extents,colors){
    const verts=[], teintes=[];
    for(let j=0;j<heights.length-1;j++){
      for(let i=0;i<count;i++){
        const nn=(i+1)%count;
        const p=(k,l)=>V(points[k].x*extents[l],heights[l]+((l===0)?0:Math.sin(angles[k]*7+l)*.21),points[k].z*extents[l]);
        const a=p(i,j),b=p(nn,j),c=p(i,j+1),d=p(nn,j+1);
        const ton=paint.copy(colors[j%colors.length].color).multiplyScalar(.90+random()*.20);
        for(const v of [a,b,d,a,d,c]){ verts.push(...v); teintes.push(ton.r,ton.g,ton.b); }
      }
    }
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(verts,3));
    g.setAttribute('color',new T.Float32BufferAttribute(teintes,3));g.computeVertexNormals();
    s.add(new T.Mesh(g,new T.MeshStandardMaterial({vertexColors:true,roughness:.95,side:T.DoubleSide})));
  }
  ringShape(edges,[-.18,-.55,-1.20,-1.43,-2.26,-2.96,-3.24],[1,1.008,.94,.98,.81,.54,.22],[clay,rockA,rockB,dark,teal,rockA]);
  const surface=new T.BufferGeometry(), vert=[], col=[];
  for(let j=0;j<4;j++)for(let i=0;i<count;i++){
    const p=(k,l)=>V(edges[k].x*l/4,-.18+Math.sin(k*1.81+l)*((l===4)?0:.037),edges[k].z*l/4);
    const t=[p(i,j),p(i,j+1),p((i+1)%count,j+1),p(i,j),p((i+1)%count,j+1),p((i+1)%count,j)];
    for(let k=0;k<6;k+=3){
      paint.copy(lawn[Math.floor(random()*lawn.length)].color);
      for(let q=k;q<k+3;q++){vert.push(...t[q]);col.push(paint.r,paint.g,paint.b);}
    }
  }
  surface.setAttribute("position",new T.Float32BufferAttribute(vert,3));surface.setAttribute("color",new T.Float32BufferAttribute(col,3));surface.computeVertexNormals();
  s.add(new T.Mesh(surface,new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.97})));
  const terrace=cyl(s,0,-.05,-1.20,5.62,5.82,.29,rockB,12);terrace.scale.z=.78;terrace.rotation.y=Math.PI/12;
  const pad=cyl(s,0,.09,-1.25,5.35,5.55,.15,gravel[0],12);pad.scale.z=.78;pad.rotation.y=Math.PI/12;
  // Path and small inset floor lights.
  for(let i=0;i<10;i++){
    const x=.93*Math.sin(i*.19), z=6.28-i*.44, y=.03+Math.max(0,i-5)*.048;
    const p=box(s,x,y,z,1.54-i*.032,.13,.36,i%3===0?rockB:gravel[4]);p.rotation.y=-.10- Math.cos(i*.3)*.17;
    if(i%2===0){const px=x+(i%4===0?-1.05:1.05);cyl(s,px,y+.17,z,.073,.14,.16,bronze,8);ball(s,px,y+.28,z,.07,.025,.07,amber);glow(s,V(px,y+.31,z),.34,0xffb25f,.42);}
  }
  // Low plants and rocks break the geometry of the architecture.
  // Le champ autour du pavillon annonce le thème, tout en gardant le même sentier ambré.
  if (cuisine) {
    const terre=m(0x544336), feuille=m(0x678256), bord=m(0x8b6a50), fleur=m(0xc6a368);
    for(const x of [-5.34,5.36]) for(const z of [1.67,3.15]){
      box(s,x,-.04,z,1.68,.25,1.05,bord);
      box(s,x,.102,z,1.52,.038,.91,terre);
      for(let i=0;i<5;i++) for(let j=0;j<2;j++){
        const X=x+(i-2)*.267,Z=z+(j-.5)*.43;
        ball(s,X,.235,Z,.105,.125,.13,feuille);
        if ((i+j)%3===0) ball(s,X,.37,Z,.053,.047,.054,fleur);
      }
    }
  } else if (cat==='02_CAMPING_OUTDOORS') {
    const eau=m(0x426c78,.24,.31), rive=m(0x647b70);
    const mare=cyl(s,-5.60,-.11,2.21,1.22,1.22,.12,rive,22);mare.scale.z=.68;
    const eauSurface=cyl(s,-5.60,-.043,2.21,1.09,1.09,.05,eau,22);eauSurface.scale.z=.59;
    for(let i=0;i<6;i++) rock(s,-5.60+1.22*Math.cos(i*1.35),-.04,2.21+.72*Math.sin(i*1.35),.23,rockB);
  } else if(cat==='03_CYBERSECURITY' || cat==='04_AI_TECHNOLOGY'){
    const cobalt=m(cat==='03_CYBERSECURITY'?0x52728c:0x555a85,.35,.45);
    for(const x of [-5.36,5.36]){
      box(s,x,.05,-1.9,1.28,.27,1.1,rockB);
      cyl(s,x,.66,-1.9,.10,.15,1.1,steel,12);
      const plaque=box(s,x,1.35,-1.9,1.32,.065,.91,cobalt);plaque.rotation.x=.49;
      for(let i=-2;i<=2;i++){
        const ligne=box(s,x+i*.22,1.385,-1.9,.016,.013,.91,bronze);ligne.rotation.x=.49;
      }
      ball(s,x,1.68,-1.9,.055,.055,.055,amber);
    }
  } else if(cat==='05_DIY_HOME'){
    for(const x of [-5.38,5.31]) for(let i=0;i<4;i++){
      box(s,x+(i%2)*.12,.05+i*.115,1.51,1.75,.093,.70,m(0x9e7956,.86));
    }
  }
  const leaves=[0x4c6f59,0x567765,0x255b4c,0x5c8a75].map((rgb)=>m(new T.Color(rgb).lerp(solTeinte, cuisine ? .25 : .55)));
  const bark=m(0x59483a), pine=m(0x4b7468), pineLight=m(0x5c8274);
  for(let i=0;i<112;i++){
    const a=random()*Math.PI*2, dist=.66+random()*.23,x=dist*8.9*Math.cos(a),z=dist*7.2*Math.sin(a);
    if(Math.abs(x)<1.9&&z>0)continue;
    const k=.12+random()*.31;
    if(i%3===0){rock(s,x,-.05,z,k,random()>.5?rockA:rockB);}else{
      for(let j=0;j<3;j++)ball(s,x+(random()-.5)*.34,.02+k*.4,z+(random()-.5)*.4,k*.7,k*(.64+random()*.7),k*.61,leaves[(i+j)%leaves.length]);
    }
  }
  for(const [x,z,k] of [[-6.9,1.2,1.65],[-5.7,-2.4,2.2],[-4.74,-4.65,1.57],[4.76,-4.32,1.7],[6.62,-1.62,2.23],[6.15,2.2,1.43],[-4.18,3.9,1.21],[5.28,3.7,1.25]]){
    cyl(s,x,k*.39,z,.058*k,.094*k,k*.82,bark,7);
    for(let j=0;j<3;j++)cyl(s,x,k*(.69+j*.27),.0+z,.012+k*.022,k*(.42-j*.095),k*.68,j%2?pineLight:pine,9);
  }
  for(const [x,z,k] of [[-5.7,-3.56,1.33],[-6.62,-2.68,1.11],[5.4,-2.4,1.48],[6.7,-2.13,.78],[3.1,-5.45,1.2],[-2.64,-5.63,1.32],[-6.65,3.63,.56],[5.62,4.31,.61]])rock(s,x,k*.30,z,k,rockA);
  // Pavilion: a rounded copper portal, ribbed slate and glowing glass on both sides.
  const zFront=2.04,zRear=-4.55, left=-3.65,right=3.65;
  box(s,0,.22,-1.32,7.38,.29,7.12,dark);
  for(let i=0;i<24;i++)box(s,0,.374,1.9-i*.28,7.13,.035,.265,i%5===0?cream:floor);
  for(const x of [left,right]){
    box(s,x,1.80,-1.16,.24,2.91,6.73,teal);
    for(let i=0;i<5;i++){
      const z=1.05-i*1.12;
      for(const side of [-1,1]){
        box(s,x+.132*side,2.12,z,.054,1.65,.97,steel);
        box(s,x+.168*side,2.12,z,.030,1.52,.84,warmGlass);
        box(s,x+.190*side,2.20,z,.027,.030,.86,bronze);
      }
    }
    box(s,x,3.27,-1.18,.37,.16,6.94,bronze);
    box(s,x,.51,-1.18,.37,.15,6.91,steel);
  }
  box(s,.0,1.71,zRear,7.50,2.80,.27,teal);
  for(let i=0;i<7;i++)pane(s,(i-3)*.92,2.44,zRear+.15,.83,.82,.10,bronze,warmGlass);
  box(s,0,1.14,zRear+.18,6.9,.08,.23,bronze);
  function roofY(x){return 3.29+1.51*Math.sqrt(Math.max(0,1-(x/3.82)**2));}
  for(let i=0;i<43;i++){
    const f=i/43,ff=(i+1)/43,x=-3.82+f*7.64,X=-3.82+ff*7.64, y=roofY(x),Y=roofY(X);
    const face=new T.BufferGeometry();face.setAttribute("position",new T.Float32BufferAttribute([x,y,2.49,X,Y,2.49,X,Y,-4.9,x,y,2.49,X,Y,-4.9,x,y,-4.9],3));face.computeVertexNormals();
    const mat=roof.clone();mat.side=T.DoubleSide;mat.color.multiplyScalar(.75+random()*.35);s.add(new T.Mesh(face,mat));
    if(i%2===0)tube(s,[V(x,y,2.50),V(x,y,-4.9)],.023,i%6===0?bronze:steel);
  }
  for(const z of [2.50,2.24,-.5,-2.58,-4.55]){
    const edge=[];for(let i=0;i<=40;i++){const x=(i/40-.5)*7.64;edge.push(V(x,roofY(x),z));}tube(s,edge,.065,z>2?bronze:steel);
  }
  for(const x of [-2.49,2.49]){
    box(s,x,1.83,zFront,2.25,2.96,.27,dark);
    pane(s,x,1.99,zFront+.15,1.72,2.23,.12,bronze,warmGlass);
    box(s,x,2.0,zFront+.235,.032,2.18,.038,bronze);
    box(s,x,1.48,zFront+.239,1.68,.063,.045,steel);
    box(s,x,2.63,zFront+.239,1.68,.063,.045,steel);
    for(const d of [-.92,.92])box(s,x+d,1.75,zFront+.18,.066,2.78,.139,steel);
    glow(s,V(x,2.08,zFront+.34),2.45,0xffbd73,.21);
  }

  // Fanlights close the pavilion's curved ends; brass ribs catch the same beacon colour.
  for(const z of [2.04,-4.57]){
    for(let i=0;i<22;i++){
      const x=-3.64+i*7.28/22,X=x+7.28/22;
      const a=V(x,3.31,z), b=V(X,3.31,z), c=V(X,roofY(X)-.026,z), d=V(x,roofY(x)-.026,z);
      const face=new T.BufferGeometry();face.setAttribute("position",new T.Float32BufferAttribute([...a,...b,...c,...a,...c,...d],3));face.computeVertexNormals();
      const mat=steel.clone();mat.side=T.DoubleSide;mat.color.set(i%3===0?0x466568:0x385052);
      s.add(new T.Mesh(face,mat));
      if(i%3===0)box(s,x,(d.y+3.31)/2,z-.012,.035,d.y-3.31,.052,bronze);
    }
  }
  box(s,0,3.31,zFront,2.83,.47,.36,teal);
  arch(s,0,zFront+.22,1.26,.43,2.05,bronze,.092);
  arch(s,0,zFront+.28,1.14,.49,2.02,luminous,.019);
  const sign=texture((c,w,h)=>{
    c.fillStyle="#243939";c.fillRect(0,0,w,h);
    c.strokeStyle="#b78b57";c.lineWidth=4;c.strokeRect(8,8,w-16,h-16);
    c.font="52px Georgia";c.textAlign="center";c.textBaseline="middle";c.fillStyle="#ffe4ae";c.fillText(libelleDiorama(_t,profil.nom || "Atelier").toUpperCase(),w/2,h/2,w-35);
  },512,96);
  box(s,0,3.32,zFront+.212,1.55,.29,.06,new T.MeshBasicMaterial({map:sign}));
  for(let i=0;i<6;i++){
    const z=2.3+i*.18,y=.331-i*.041;
    box(s,0,y,z,2.55+i*.07,.105,.255,i%2?gravel[4]:rockB);
  }
  entry=V(0,1.22,2.59);
  for(const x of [-3.17,3.17]){
    box(s,x,.52,1.76,.74,.32,.74,steel);
    for(let j=0;j<13;j++)ball(s,x+(random()-.5)*.46,.75+random()*.5,1.76+(random()-.5)*.57,.13,.26,.15,leaves[j%leaves.length]);
  }
  // Le même bâtiment côté intérieur : comptoir et étagères.
  for(const x of [-2.6,0,2.6]){
    box(s,x,4.10,-1.52,.027,.97,.027,steel);cyl(s,x,3.58,-1.52,.175,.36,.19,bronze,28);cyl(s,x,3.47,-1.52,.25,.25,.034,luminous,28);
    glow(s,V(x,3.41,-1.5),1.52,0xffa852,.40);
  }
  // Les postes sont disposés le long des murs. On ne pose aucun obstacle dans l’allée.
  const guide=m(0x8b795c,.53,.16);
  for(const x of [-1.87,1.87]) box(s,x,.402,-1.14,.025,.012,5.7,guide);
  for(const x of [-2.72,2.72]) box(s,x,3.12,-1.10,.038,.028,4.75,amber);
  if (cuisine) decorerCuisine(T,s,postes);
  else decorerDiorama(T,s,cat,postes);
  return s;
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
    scene = diorama();
    conteneur.append(p); if (!visiteAuto) p.showModal();
    if (reprise && !visiteAuto && !parcours) {
      Object.assign(vue, reprise); interieur = true; p.dataset.interieur = 'true';
      titre.classList.add('atlas-diorama-sr');
      entreeTerminee();
    } else if (parcours && !reduit.matches && !visiteAuto) {
      guide = {debut: performance.now(), phase: -1};
      briefing.hidden = false; info.hidden = true; main.focus({preventScroll:true});
    } else if (!visiteAuto) {
      if (!reduit.matches) mouvement = { depart: loin, debut: performance.now(), duree: 1150 };
      avancer.focus({preventScroll:true});
    }
    observateur = new ResizeObserver(taille); observateur.observe(p); taille();
  } catch (erreur) {
    detruire();
    throw erreur;
  }
  return { fermer: () => detruire() };
}
