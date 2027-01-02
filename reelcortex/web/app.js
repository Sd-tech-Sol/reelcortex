/* Cerveau visuel de reelcortex.
 * Noyau (la cellule d'origine) -> régions (catégories) -> neurones (fiches) + synapses (fiches liées).
 * Tout le contenu des fiches vient de vidéos : il est traité comme NON FIABLE
 * (textContent partout, Markdown passé dans DOMPurify).
 */
(() => {
  'use strict';
  const L = window.CerveauLibs;
  const $ = (s) => document.querySelector(s);
  const el = $('#graphe');

  const etat = {
    donnees: null, noeuds: new Map(), objets: new Map(), recherche: null, graphe: null,
    theme: lireTheme(), pret: false, ajuste: false, bloom: null, souris: { x: 0, y: 0 },
    pauses: new Set(),
    mode3d: webglDispo() && !new URLSearchParams(location.search).has('2d') && pref('s2b-2d') !== '1',
  };
  // Apparence : réglages bornés côté serveur (.s2b/apparence.json), modifiables par les mutations.
  etat.apparence = {
    lueur_force: 1.1, lueur_rayon: 0.55, taille_halo: 1, taille_neurones: 1, pulsation: 1, particules: 2,
    vitesse_particules: 1, courbure_synapses: 0.28, opacite_liens: 0.32, fond_sombre: '#04060c',
    fond_clair: '#f3f0e8', couleur_noyau: '#c9b8ff', forme_neurone: 'sphere', palette: {}, jeu_couleurs: '',
  };
  // Palettes toutes faites : couleurs des régions dans l'ordre, plus fond, noyau et interface assortis.
  const PALETTES = {
    neon: { nom: _t('Néon (d’origine)'), regions: ['#F2994A', '#5DD39E', '#EF5B5B', '#9B7BFF', '#F2C94C', '#4FC3F7', '#FF7EB6', '#7BE0D6', '#C7A27C', '#A8E063', '#B39DDB', '#FFB74D'], fond: '#04060c', noyau: '#c9b8ff', accent: '#9b7bff' },
    aurore: { nom: _t('Aurore boréale'), regions: ['#3DFFC5', '#4DA8FF', '#B26BFF', '#5CFF7A', '#2EE6E6', '#8A7BFF', '#FF6BD6', '#7CFFB2', '#59C3FF', '#C59BFF', '#36F1A1', '#9AF5FF'], fond: '#020a10', noyau: '#bdfcff', accent: '#3dd9c5' },
    ocean: { nom: _t('Océan profond'), regions: ['#00B4D8', '#48CAE4', '#0077B6', '#90E0EF', '#06D6A0', '#118AB2', '#73D2DE', '#3A86FF', '#4CC9F0', '#5E60CE', '#80FFDB', '#64DFDF'], fond: '#01060e', noyau: '#caf0f8', accent: '#00b4d8' },
    foret: { nom: _t('Forêt'), regions: ['#7BC950', '#4F9D69', '#C5D86D', '#2E8B57', '#A7C957', '#6A994E', '#DDA15E', '#BC6C25', '#8AB17D', '#B5E48C', '#52B788', '#E9C46A'], fond: '#050a06', noyau: '#e9f5db', accent: '#6a994e' },
    couchant: { nom: _t('Coucher de soleil'), regions: ['#FF6B6B', '#FFA94D', '#FFD43B', '#F783AC', '#E8590C', '#FF8787', '#FCC419', '#DA77F2', '#FF922B', '#F06595', '#FFE066', '#E599F7'], fond: '#0d0508', noyau: '#ffe3d3', accent: '#ff8a5b' },
    pastel: { nom: _t('Pastel doux'), regions: ['#FFADAD', '#FFD6A5', '#FDFFB6', '#CAFFBF', '#9BF6FF', '#A0C4FF', '#BDB2FF', '#FFC6FF', '#E4C1F9', '#B8E0D2', '#F1C0E8', '#CFBAF0'], fond: '#0a0a12', noyau: '#ffffff', accent: '#bdb2ff' },
    cyber: { nom: _t('Cyberpunk'), regions: ['#FF2A6D', '#05D9E8', '#F9F871', '#D300C5', '#00FF9F', '#FF6C11', '#7B61FF', '#01FFC3', '#FF00A0', '#FFE700', '#00B8FF', '#BD00FF'], fond: '#05020c', noyau: '#f9f871', accent: '#ff2a6d' },
    braise: { nom: _t('Braise'), regions: ['#FF4500', '#FF8C00', '#FFD700', '#DC143C', '#FF6347', '#B22222', '#FFA07A', '#FF7F50', '#CD5C5C', '#F4A460', '#E9967A', '#FFB347'], fond: '#0a0402', noyau: '#ffd9a0', accent: '#ff6a2a' },
    glacier: { nom: _t('Glacier'), regions: ['#A5F3FC', '#93C5FD', '#C4B5FD', '#E0F2FE', '#67E8F9', '#BAE6FD', '#DDD6FE', '#7DD3FC', '#CFFAFE', '#A5B4FC', '#99F6E4', '#E9D5FF'], fond: '#03070d', noyau: '#f0f9ff', accent: '#7dd3fc' },
    terre: { nom: _t('Terre et épices'), regions: ['#D4A373', '#E76F51', '#2A9D8F', '#E9C46A', '#F4A261', '#8D6E63', '#C08552', '#A3B18A', '#BC4749', '#DDB892', '#6B705C', '#CB997E'], fond: '#0b0806', noyau: '#faedcd', accent: '#e9c46a' },
    lavande: { nom: _t('Lavande et or'), regions: ['#B794F4', '#F6E05E', '#9F7AEA', '#FBD38D', '#D6BCFA', '#ECC94B', '#805AD5', '#F6AD55', '#E9D8FD', '#D69E2E', '#B983FF', '#FAF089'], fond: '#07040d', noyau: '#faf5ff', accent: '#b794f4' },
    mono: { nom: _t('Monochrome lune'), regions: ['#E5E7EB', '#CBD5E1', '#94A3B8', '#F1F5F9', '#A1A1AA', '#D4D4D8', '#B0BEC5', '#E2E8F0', '#9CA3AF', '#CFD8DC', '#F8FAFC', '#BDBDBD'], fond: '#050506', noyau: '#ffffff', accent: '#a1a1aa' },
  };
  Object.assign(PALETTES, (window.S2BAmbiances && window.S2BAmbiances.palettes) || {});  // palettes des ambiances
  const AMBIANCES = (window.S2BAmbiances && window.S2BAmbiances.liste) || [];
  etat.decorExtra = (() => { try { return localStorage.getItem('s2b-decor') || ''; } catch { return ''; } })();
  const A = () => etat.apparence;
  const fond = (t) => (t === 'clair' ? A().fond_clair : A().fond_sombre);
  // TASK-040 : avec un fond décoré (fonds.js, derrière le graphe), le graphe devient transparent
  const decor = () => !!(window.S2BFonds && window.S2BFonds.actif());
  const fondGraphe = (t) => (decor() ? 'rgba(0,0,0,0)' : fond(t));
  const fondScene = (t) => (decor() ? null : new L.THREE.Color(fond(t)));
  // Vitesse du mouvement : rotation du cerveau et « respiration » des neurones.
  const VITESSES = [
    { nom: _t('Arrêt'), court: '0', rotation: 0, souffle: 0 },
    { nom: _t('Lent'), court: '1', rotation: 0.35, souffle: 0.6 },
    { nom: _t('Normal'), court: '2', rotation: 0.9, souffle: 1 },
    { nom: _t('Rapide'), court: '3', rotation: 2.0, souffle: 1.6 },
    { nom: _t('Très rapide'), court: '4', rotation: 3.6, souffle: 2.3 },
  ];
  etat.vitesse = (() => { try { const v = Number(localStorage.getItem('s2b-vitesse')); return Number.isInteger(v) && v >= 0 && v < VITESSES.length && localStorage.getItem('s2b-vitesse') !== null ? v : 2; } catch { return 2; } })();

  // ---------------------------------------------------------------- utilitaires
  function pref(cle) { try { return localStorage.getItem(cle); } catch { return null; } }
  // Effets : « leger » par défaut (particules seulement sur les grandes branches, lueur en demi-résolution);
  // « complet » remet les particules sur chaque lien. Réglage propre à cet ordi.
  etat.effets = pref('s2b-effets') === 'complet' ? 'complet' : 'leger';
  etat.noms = pref('s2b-noms') !== '0';  // noms écrits sur le cerveau : affichés par défaut, une case pour les cacher
  function lireTheme() { try { return localStorage.getItem('s2b-theme') || 'sombre'; } catch { return 'sombre'; } }
  function sauverTheme(t) { try { localStorage.setItem('s2b-theme', t); } catch { /* stockage indisponible */ } }
  function webglDispo() {
    try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); }
    catch { return false; }
  }
  async function api(url) {
    const r = await fetch(url, { cache: 'no-store' });
    if (!r.ok) throw new Error(`${url} : ${r.status}`);
    return r.json();
  }
  const anti = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const sortieDouce = (x) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
  function dateFr(iso) {
    if (!iso) return '';
    const d = new Date(iso.length === 10 ? iso + 'T12:00:00' : iso);
    if (isNaN(d)) return iso;
    return d.toLocaleString(S2B_LOCALE, { dateStyle: 'medium', ...(iso.length > 10 ? { timeStyle: 'short' } : {}) });
  }
  // pastille « nouveautés » : une couleur de l'ambiance en cours, celle qui tranche le plus avec le point qu'elle marque
  function couleurPastille(n) {
    const T = L.THREE, base = new T.Color(n.couleur || '#888'), hb = base.getHSL({}).h;
    const regions = (etat.donnees && etat.donnees.regions) || [];
    let meilleure = null, ecart = -1;
    for (const r of regions) {
      const c = new T.Color(couleurRegion(r.nom)), h = c.getHSL({});
      const d = Math.min(Math.abs(h.h - hb), 1 - Math.abs(h.h - hb)) + (h.s < 0.15 ? -0.2 : 0);
      if (d > ecart) { ecart = d; meilleure = c; }
    }
    if (!meilleure || ecart < 0.08) meilleure = base.clone().offsetHSL(0.5, 0, 0.1);  // palette d'une seule teinte : la teinte opposée
    return `#${meilleure.getHexString()}`;
  }
  function couleurRegion(cat) {
    if (A().palette && A().palette[cat]) return A().palette[cat];
    const regions = (etat.donnees && etat.donnees.regions) || [];
    const i = regions.findIndex((x) => x.nom === cat);
    const jeu = PALETTES[A().jeu_couleurs];
    if (jeu && i >= 0) return jeu.regions[i % jeu.regions.length];
    return i >= 0 ? regions[i].couleur : A().couleur_noyau;
  }

  // Un lobe suit la palette choisie comme les catégories (couleur suivante dans la palette), sinon sa couleur à lui.
  function couleurLobe(l) {
    const jeu = PALETTES[A().jeu_couleurs];
    if (!jeu || !l) return (l && l.couleur) || '#c9a227';
    const nbRegions = ((etat.donnees && etat.donnees.regions) || []).length;
    const i = Math.max(0, ((etat.donnees && etat.donnees.lobes) || []).findIndex((x) => x.id === l.id));
    return jeu.regions[(nbRegions + i) % jeu.regions.length];
  }

  // ---------------------------------------------------------------- données -> graphe
  // Plongée : la région (ou le dossier) cliquée devient un cerveau à elle seule; on en ressort en dézoomant.
  function filtrerPlongee(d) {
    const p = etat.dans;
    if (!p) return d;
    if (p.type === 'dossier' && d.dossiers) {
      const pre = `${p.dossier}/`;
      const dossiers = d.dossiers.filter((x) => (x.chemin || '').startsWith(pre))
        .map((x) => ({ ...x, parent: x.parent === p.id ? 'noyau' : x.parent, niveau: Math.max(1, x.niveau - p.niveau) }));
      const neurones = d.neurones.filter((n) => n.id.startsWith(pre) || (n.parent === p.id))
        .map((n) => ({ ...n, parent: n.parent === p.id ? 'noyau' : n.parent }));
      return { ...d, dossiers, neurones, noyauTitre: p.titre, noyauCouleur: p.couleur, plongee: true };
    }
    if (p.type === 'sousregion') {  // dans une sous-catégorie : seulement ses fiches
      const neurones = d.neurones.filter((n) => n.categorie === p.categorie && n.sous_categorie === p.sousCategorie)
        .map((n) => ({ ...n, sous_categorie: '' }));
      const ids = new Set(neurones.map((n) => n.id));
      return { ...d, regions: d.regions.filter((r) => r.nom === p.categorie), neurones, lobes: [],
        synapses: d.synapses.filter((x) => ids.has(x.source) && ids.has(x.target)),
        noyauTitre: p.titre, noyauCouleur: p.couleur, plongee: true };
    }
    if (p.type === 'region') {
      const neurones = d.neurones.filter((n) => n.categorie === p.categorie);
      const ids = new Set(neurones.map((n) => n.id));
      return { ...d, regions: d.regions.filter((r) => r.nom === p.categorie), neurones, lobes: [],
        synapses: d.synapses.filter((x) => ids.has(x.source) && ids.has(x.target)),
        noyauTitre: p.titre, noyauCouleur: p.couleur, plongee: true };
    }
    return d;
  }
  // teinte voisine pour distinguer les sous-régions d'une même région
  function nuance(hex, k) {
    const n = parseInt(String(hex).slice(1), 16);
    if (!Number.isFinite(n)) return hex;
    const f = [0, 0.18, -0.14, 0.3, -0.24, 0.1, -0.06, 0.24, -0.3][k % 9];
    const c = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => Math.round(f > 0 ? v + (255 - v) * f : v * (1 + f)));
    return `#${c.map((v) => v.toString(16).padStart(2, '0')).join('')}`;
  }
  function construireDonnees(d0) {
    let d = filtrerPlongee(d0);
    const ancien = etat.noeuds;
    const nouveaux = [];
    const garder = (id, props, parent) => {
      let n = ancien.get(id);
      if (!n) {
        n = { id };
        const p = parent && (ancien.get(parent) || parNom.get(parent));
        if (p && p.x != null) {
          const j = () => (Math.random() - 0.5) * 12;
          Object.assign(n, { x: p.x + j(), y: p.y + j(), z: (p.z || 0) + j() });
        }
        if (etat.pret) n.naissance = performance.now();
      }
      Object.assign(n, props);
      n.parentId = parent || null;
      nouveaux.push(n);
      parNom.set(id, n);
      return n;
    };
    const parNom = new Map();

    garder('noyau', { genre: 'noyau', titre: d.noyauTitre || _t('Noyau — la cellule d\'origine'), couleur: d.noyauCouleur || A().couleur_noyau, rayon: 6 });
    const liens = [];
    if (d.dossiers) {  // vue d'un lobe : un niveau à la fois (cliquer un dossier pour entrer dedans)
      // Avant : tout l'arbre d'un coup (des milliers de petits points illisibles). Maintenant : les dossiers du niveau
      // affiché (et le niveau suivant s'il est petit), avec seulement les documents rangés directement ici.
      const deuxNiveaux = d.dossiers.filter((x) => x.niveau <= 2).length <= 70;
      const gardes = new Set();
      d = { ...d, dossiers: d.dossiers.filter((x) => (x.niveau === 1 || (deuxNiveaux && x.niveau === 2)) && gardes.add(x.id)) };
      const directs = d.neurones.filter((n) => !n.parent || n.parent === 'noyau');
      d.neurones = directs.length <= (d.plongee ? 150 : 30) ? directs : directs.slice(0, d.plongee ? 150 : 0);
      etat.nomsDossiers = new Set(d.dossiers.filter((x) => x.niveau === 1).sort((a, b) => b.docs - a.docs).slice(0, 12).map((x) => x.id));
      d.dossiers = d.dossiers.map((x) => (x.parent && x.parent !== 'noyau' && !gardes.has(x.parent) ? { ...x, parent: null } : x));
      // Chaque dossier de premier niveau reçoit sa direction (répartie sur une sphère) : ses sous-dossiers et
      // documents naissent dans ce secteur, pour que les branches ne s'emmêlent pas.
      const hauts = d.regions.map((r) => r.nom);
      const dir = new Map(hauts.map((h, i) => {
        const y = 1 - (2 * (i + 0.5)) / Math.max(1, hauts.length), r = Math.sqrt(1 - y * y), t = i * 2.39996;
        return [h, etat.mode3d ? [Math.cos(t) * r, y, Math.sin(t) * r] : [Math.cos(t * 1.3), Math.sin(t * 1.3), 0]];
      }));
      const graine = (n, haut, niveau) => {
        if (d.plongee || ancien.has(n.id) || n.x != null) return;
        const v = dir.get(haut) || [0, 0, 0], j = () => (Math.random() - 0.5) * 18 * niveau, R = 38 * niveau;
        Object.assign(n, { x: v[0] * R + j(), y: v[1] * R + j(), z: etat.mode3d ? v[2] * R + j() : 0 });
      };
      for (const dos of d.dossiers) {
        const c = couleurRegion(dos.haut);
        const parent = dos.parent || 'noyau';
        garder(dos.id, { genre: 'dossier', titre: dos.nom, chemin: dos.chemin, lobe: d.vueLobe.id, dossier: dos.chemin,
          niveau: dos.niveau, couleur: c, docs: dos.docs, nouveaux: dos.nouveaux || 0,
          rayon: Math.max(1.6, (dos.niveau === 1 ? 3.2 : 2.2) + Math.min(4, Math.log10(dos.docs + 1) * 1.3) - dos.niveau * 0.25) }, parent);
        graine(nouveaux[nouveaux.length - 1], dos.haut, dos.niveau);
        liens.push({ source: parent, target: dos.id, genre: dos.niveau === 1 ? 'tronc' : 'axone', couleur: c });
      }
      for (const n of d.neurones) {
        const c = couleurRegion(n.categorie);
        const parent = n.parent || 'noyau';
        garder(n.id, { genre: 'neurone', titre: n.titre, categorie: n.categorie, chemin: n.id, type: n.type, resume: n.resume,
          image: '', couleur: c, rayon: 1.3, nouveaux: n.nouveaux || 0 }, parent);
        graine(nouveaux[nouveaux.length - 1], n.categorie, n.id.split('/').length);
        liens.push({ source: parent, target: n.id, genre: 'axone', couleur: c });
      }
      etat.noeuds = new Map(nouveaux.map((x) => [x.id, x]));
      return { nodes: nouveaux, links: liens };
    }
    // sous-régions : regroupent les neurones d'une région qui portent la même étiquette « sous_categorie »
    const sousDe = new Map();
    for (const n of d.neurones) {
      if (!n.sous_categorie) continue;
      const m = sousDe.get(n.categorie) || new Map();
      m.set(n.sous_categorie, (m.get(n.sous_categorie) || 0) + 1);
      sousDe.set(n.categorie, m);
    }
    for (const r of d.regions) {
      const parentRegion = d.plongee ? null : r.id;
      if (!d.plongee) {
        garder(r.id, { genre: 'region', titre: r.libelle, categorie: r.nom, couleur: couleurRegion(r.nom),
          rayon: 3 + Math.sqrt(r.fiches) * 0.9, fiches: r.fiches, sous: (sousDe.get(r.nom) || new Map()).size }, 'noyau');
        liens.push({ source: 'noyau', target: r.id, genre: 'tronc', couleur: couleurRegion(r.nom) });
      }
      [...(sousDe.get(r.nom) || new Map())].sort((a, b) => b[1] - a[1]).forEach(([nom, k], i) => {
        const id = `sous:${r.nom}:${nom}`, c = nuance(couleurRegion(r.nom), i + 1);
        garder(id, { genre: 'sousregion', titre: nom, categorie: r.nom, sousCategorie: nom, couleur: c, fiches: k,
          rayon: (d.plongee ? 2.8 : 2) + Math.sqrt(k) * (d.plongee ? 0.8 : 0.5) }, parentRegion || 'noyau');
        liens.push({ source: parentRegion || 'noyau', target: id, genre: d.plongee ? 'tronc' : 'axone', couleur: c });
      });
    }
    for (const n of d.neurones) {
      const sousId = n.sous_categorie ? `sous:${n.categorie}:${n.sous_categorie}` : null;
      const parent = sousId || (d.plongee ? 'noyau' : `region:${n.categorie}`);
      const c = sousId ? (parNom.get(sousId) || {}).couleur || couleurRegion(n.categorie) : couleurRegion(n.categorie);
      garder(n.id, { genre: 'neurone', titre: n.titre, categorie: n.categorie, sousCategorie: n.sous_categorie || '', type: n.type,
        resume: n.resume, image: n.image, couleur: c, rayon: 1.6 + Math.min(n.degre, 6) * 0.35, etat: n.etat, genreIa: n.genre_ia,
        alerte: n.alerte }, parent);
      liens.push({ source: parent, target: n.id, genre: 'axone', couleur: c });
    }
    for (const l of d.lobes || []) {  // autres cerveaux reliés : un lobe + ses principaux dossiers
      const idL = `lobe:${l.id}`;
      garder(idL, { genre: 'lobe', titre: l.nom, lobe: l.id, couleur: couleurLobe(l), docs: l.docs, present: l.present, nouveaux: l.nouveaux || 0,
        rayon: 3 + Math.sqrt(Math.min(l.docs, 80)) * 0.9 }, 'noyau');  // même échelle qu'une catégorie (pas plus gros que la plus grosse)
      liens.push({ source: 'noyau', target: idL, genre: 'tronc', couleur: couleurLobe(l) });
      (l.dossiers || []).forEach((dos, k) => {
        const idD = `${idL}:${dos.nom}`, c = nuance(couleurLobe(l), k + 1);
        garder(idD, { genre: 'dossier', titre: dos.nom, lobe: l.id, dossier: dos.nom, couleur: c, docs: dos.docs, nouveaux: dos.nouveaux || 0,
          rayon: 1.8 + Math.sqrt(Math.min(dos.docs, 40)) * 0.4 }, idL);  // taille moyenne, comme une sous-catégorie
        liens.push({ source: idL, target: idD, genre: 'axone', couleur: c });
        // de petits points pour ses documents (un par ~√n) : le lobe a l'air d'un réseau, comme une catégorie
        const nb = Math.min(36, Math.round(Math.sqrt(dos.docs)));
        for (let j = 0; j < nb; j++) {
          const idP = `${idD}:p${j}`;
          garder(idP, { genre: 'lobedoc', titre: dos.nom, lobe: l.id, dossier: dos.nom, couleur: c, docs: dos.docs, rayon: 1.25 }, idD);
          liens.push({ source: idD, target: idP, genre: 'feuille', couleur: c });
        }
      });
    }
    for (const s of d.synapses) {
      liens.push({ source: s.source, target: s.target, genre: 'synapse', couleur: couleurRegion((etat.noeuds.get(s.source) || {}).categorie) || A().couleur_noyau, poids: s.poids });
    }
    etat.noeuds = new Map(nouveaux.map((n) => [n.id, n]));
    for (const l of liens) if (l.genre === 'synapse') l.couleur = (etat.noeuds.get(l.source) || {}).couleur || A().couleur_noyau;
    return { nodes: nouveaux, links: liens };
  }

  // ---------------------------------------------------------------- rendu 3D
  let texture = null;
  const geometries = {};
  function geometrie(forme) {
    const T = L.THREE;
    if (!geometries[forme]) {
      geometries[forme] = forme === 'cristal' ? new T.OctahedronGeometry(1.15, 0)
        : forme === 'anneau' ? new T.TorusGeometry(0.85, 0.3, 14, 36)
          : forme === 'diamant' ? new T.IcosahedronGeometry(1.1, 0)
            : forme === 'cube' ? new T.BoxGeometry(1.5, 1.5, 1.5)
              : forme === 'pixel' ? new T.BoxGeometry(1.7, 1.7, 1.7)
                : forme === 'pyramide' ? new T.ConeGeometry(1.1, 1.9, 4)
                  : forme === 'tour' ? new T.CylinderGeometry(0.7, 0.8, 2.6, 12)
                    : new T.SphereGeometry(1, 24, 24);
    }
    return geometries[forme];
  }
  function textureLueur() {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const g = c.getContext('2d');
    const d = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    d.addColorStop(0, 'rgba(255,255,255,1)'); d.addColorStop(0.18, 'rgba(255,255,255,.75)');
    d.addColorStop(0.45, 'rgba(255,255,255,.18)'); d.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = d; g.fillRect(0, 0, 128, 128);
    return new L.THREE.CanvasTexture(c);
  }
  // nom écrit au-dessus des grosses bulles (catégories, lobes, dossiers d'un lobe) : on sait où on est sans survoler
  const texturesNom = new Map();
  function etiquetteNom(texte, sombre) {
    const T = L.THREE, cle = `${sombre}|${texte}`;
    let tex = texturesNom.get(cle);
    if (!tex) {
      const c = document.createElement('canvas'), g = c.getContext('2d'), police = '600 44px Inter, system-ui, sans-serif';
      g.font = police; const w = Math.min(900, Math.ceil(g.measureText(texte).width) + 40);
      c.width = w; c.height = 72; g.font = police; g.textBaseline = 'middle'; g.textAlign = 'center';
      g.shadowColor = sombre ? 'rgba(0,0,0,.9)' : 'rgba(255,255,255,.9)'; g.shadowBlur = 10;
      g.fillStyle = sombre ? 'rgba(200,204,222,.9)' : 'rgba(25,28,40,.95)'; g.fillText(texte, w / 2, 38);
      tex = new T.CanvasTexture(c); tex.userData = { ratio: w / 72 }; texturesNom.set(cle, tex);
    }
    const sp = new T.Sprite(new T.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, depthTest: false, sizeAttenuation: false }));
    sp.renderOrder = 10; sp.userData.ratio = tex.userData.ratio;
    return sp;
  }
  // noms, un niveau à la fois : dans « Tout », les catégories; dans une catégorie, ses sous-dossiers; les titres des
  // fiches seulement quand le niveau n'a plus de sous-dossiers (sinon trop de noms en même temps, illisible)
  const avecNom = (n) => (!etat.dans && (n.genre === 'region' || n.genre === 'lobe'))
    || (!!etat.dans && (n.genre === 'noyau' || n.genre === 'sousregion'))
    || (!!etat.dans && n.genre === 'neurone' && !etat.groupesIci)
    || (n.genre === 'dossier' && etat.donnees && etat.donnees.vueLobe && !!etat.nomsDossiers && etat.nomsDossiers.has(n.id));
  // musique : chaque catégorie suit sa propre bande de notes (graves → aigus); le centre suit les basses
  function bandeDe(n) {
    const regs = (etat.donnees && etat.donnees.regions) || [];
    if (n.genre === 'noyau') return -1;
    const i = regs.findIndex((r) => r.nom === n.categorie);
    if (i >= 0) return i;
    const lobes = (etat.donnees && etat.donnees.lobes) || [];
    const j = lobes.findIndex((l) => l.id === n.lobe);
    return j >= 0 ? regs.length + j : (graineTexte(n.id) * 12) | 0;
  }
  const GROUPES = new Set(['noyau', 'region', 'sousregion', 'dossier', 'lobe']);
  function objetNoeud(n) {
    const T = L.THREE;
    texture = texture || textureLueur();
    const sombre = etat.theme === 'sombre';
    const couleur = new T.Color(n.couleur);
    const groupe = new T.Group();
    const opaciteHalo = sombre ? (n.genre === 'neurone' ? 0.42 : 0.38) : (n.genre === 'neurone' ? 0.45 : 0.32);  // au repos : calme
    const halo = new T.Sprite(new T.SpriteMaterial({
      map: texture, color: couleur, transparent: true, opacity: opaciteHalo, depthWrite: false,
      blending: sombre ? T.AdditiveBlending : T.NormalBlending,
    }));
    const fs = R().forme;  // forme imposée par la scène, sinon celle choisie pour les fiches
    const forme = ['cube', 'pixel', 'pyramide', 'tour', 'cristal', 'anneau'].includes(fs) ? fs : n.genre === 'neurone' ? A().forme_neurone : 'sphere';
    const coeur = new T.Mesh(geometrie(forme), new T.MeshBasicMaterial({
      color: sombre ? couleur.clone().offsetHSL(0, 0.08, 0.04) : couleur.clone().multiplyScalar(0.72),  // sa couleur, pas du blanc
      transparent: true,
    }));
    groupe.add(halo, coeur);
    let membrane = null;
    if (fs === 'neon') {  // bâtiment noir dessiné par ses arêtes fluo
      coeur.geometry = boiteVille();
      coeur.material.color = sombre ? new T.Color('#05060b') : new T.Color('#e9e6df');
      const aretes = new T.LineSegments(aretesVille(), new T.LineBasicMaterial({ color: sombre ? couleur.clone().offsetHSL(0, 0.15, 0.12) : couleur.clone().multiplyScalar(0.8), transparent: true }));
      coeur.add(aretes);
      const toit = new T.Mesh(boiteVille(), new T.MeshBasicMaterial({ color: couleur.clone().offsetHSL(0, 0.1, 0.1), transparent: true, opacity: 0.85 }));
      groupe.add(toit); groupe.userData.toit = toit; groupe.userData.aretes = aretes;
    } else if (fs === 'immeuble') {
      coeur.geometry = boiteVille();
      coeur.material.color = sombre ? couleur.clone().multiplyScalar(0.55).lerp(new T.Color('#1a1f33'), 0.25) : couleur.clone().multiplyScalar(0.8);
      const toit = new T.Mesh(boiteVille(), new T.MeshBasicMaterial({ color: couleur.clone().lerp(new T.Color('#ffffff'), 0.2), transparent: true }));
      groupe.add(toit);
      groupe.userData.toit = toit;
    } else if (fs === 'cellule' && n.genre !== 'noyau') {
      membrane = new T.Mesh(geometrie('sphere'), new T.MeshBasicMaterial({ color: couleur, transparent: true, opacity: sombre ? 0.16 : 0.22,
        depthWrite: false, blending: sombre ? T.AdditiveBlending : T.NormalBlending }));
      groupe.add(membrane);
    }
    // un gros point (catégorie, sous-dossier, centre) n'est jamais caché par une petite fiche : il se dessine par-dessus
    if (GROUPES.has(n.genre) && fs !== 'neon' && fs !== 'immeuble') {
      coeur.material.depthTest = false; halo.material.depthTest = false;
      coeur.renderOrder = 6; halo.renderOrder = 5;
      if (membrane) { membrane.material.depthTest = false; membrane.renderOrder = 5; }
    }
    if (n.nouveaux > 0) {  // nouveauté non vue : pastille verte au-dessus du nœud
      const pastille = new T.Sprite(new T.SpriteMaterial({ map: texture, color: new T.Color(couleurPastille(n)), transparent: true,
        opacity: 0.95, depthWrite: false, blending: sombre ? T.AdditiveBlending : T.NormalBlending }));
      const s = Math.max(4, n.rayon * 2.6);
      pastille.scale.set(s, s, 1);
      pastille.position.set(0, n.rayon * 2.2, 0);
      groupe.add(pastille);
    }
    if (avecNom(n)) {
      const court = String(n.titre || '').replace(/_/g, ' ');
      const nom = etiquetteNom(court.length > 30 ? `${court.slice(0, 29)}…` : court, sombre);
      const h = n.genre === 'neurone' ? 0.019 : n.genre === 'dossier' ? 0.019 : 0.022;  // taille fixe à l'écran : lisible de loin comme de près
      nom.scale.set(h * nom.userData.ratio, h, 1); nom.position.set(0, n.rayon * 2.2, 0); nom.center.set(0.5, 0);
      nom.userData.estNom = true; nom.userData.h = h;
      nom.userData.poids = n.genre === 'noyau' ? 1e6 : n.genre === 'neurone' ? (n.degre || 0) : 1000 + (n.fiches || n.docs || 0);  // le centre, puis les groupes, puis les fiches
      groupe.add(nom); groupe.userData.nom = nom;
    }
    groupe.userData = {
      ...groupe.userData, membrane, bande: bandeDe(n), scene: fs === 'immeuble' || fs === 'neon' ? 'ville' : fs === 'etoile' ? 'galaxie' : fs, noeud: n,
      halo, coeur, genre: n.genre, base: n.rayon * (n.genre === 'neurone' ? A().taille_neurones : 1), opaciteHalo,
      facteurHalo: (n.genre === 'noyau' ? 6 : n.genre === 'region' ? 5 : n.genre === 'sousregion' ? 4.6 : 3.8) * A().taille_halo / (n.genre === 'neurone' ? A().taille_neurones : 1),
      tourne: forme !== 'sphere',
      phase: Math.random() * Math.PI * 2, vitesse: n.genre === 'noyau' ? 0.9 : 0.5 + Math.random() * 0.7,
      naissance: n.naissance || 0,
    };
    n.naissance = 0;
    etat.objets.set(n.id, groupe);
    return groupe;
  }
  // Plus la caméra est proche (une branche ouverte), plus la lueur s'adoucit : de près, les halos remplissent l'écran.
  // Luminosité générale (cet ordi) : 0,3 à 1,3; par défaut 0,75, plus doux pour les yeux qu'avant.
  etat.luminosite = (() => { const v = Number(pref('s2b-luminosite')); return v >= 0.3 && v <= 1.3 ? v : 0.75; })();
  function douceur() {
    const G = etat.graphe, lum = etat.luminosite * (etat.dans ? 0.6 : 1)  // dedans, tout est plus près : plus doux
      * (R().lum || 1);
    if (!G || !etat.distRef) return (etat.focus ? 0.8 : 1) * lum;
    const d = G.camera().position.distanceTo(etat.cibleCam || new L.THREE.Vector3());
    const f = Math.min(1, Math.max(0.35, d / etat.distRef));
    const loin = d > etat.distRef ? Math.pow(etat.distRef / d, 0.8) : 1;  // de loin, les halos se superposent : on les baisse (fini le voile blanc)
    return (0.45 + 0.55 * f) * loin * (etat.focus ? 0.8 : 1) * lum;
  }
  function basculer2D3D() {
    const vers2d = etat.mode3d;
    try { localStorage.setItem('s2b-2d', vers2d ? '1' : '0'); } catch { /* stockage indisponible */ }
    toast(vers2d ? _t('Passage en 2D…') : _t('Passage en 3D…'));
    if (window.S2BOuverture) window.S2BOuverture.sauterProchaine(); setTimeout(() => location.reload(), 250);  // le moteur de dessin change : on recharge la page (rien n'est perdu)
  }
  function choisirNoms(v) {
    etat.noms = !!v; etat.dernierTri = 0;
    try { localStorage.setItem('s2b-noms', v ? '1' : '0'); } catch { /* stockage indisponible */ }
    majBoutonNoms();
    window.dispatchEvent(new CustomEvent('s2b-noms', { detail: { visibles: etat.noms } }));  // l'atlas et les réglages suivent
  }
  // Le mode veille cache les noms sans modifier la préférence normale.
  const nomsDuGrapheRendus = () => etat.noms && !window.S2BVeille?.actif();
  function majBoutonNoms() {
    const b = $('#btn-noms'); if (!b) return;
    b.classList.toggle('actif', etat.noms); b.setAttribute('aria-pressed', String(etat.noms));
    b.title = etat.noms ? _t('Noms écrits : affichés (clic pour cacher)') : _t('Noms écrits : cachés (clic pour afficher)');
  }
  function choisirEffets(v) {
    etat.effets = v === 'complet' ? 'complet' : 'leger';
    try { localStorage.setItem('s2b-effets', etat.effets); } catch { /* stockage indisponible */ }
    if (etat.graphe && etat.mode3d && !grand.actif) etat.graphe.linkDirectionalParticles(particules);
    regleBloom();
    if (window.S2BFonds) window.S2BFonds.maj();
  }
  function appliquerLuminosite(v) {
    etat.luminosite = Math.min(1.3, Math.max(0.3, Number(v) || 0.75));
    try { localStorage.setItem('s2b-luminosite', String(etat.luminosite)); } catch { /* stockage indisponible */ }
  }
  // noms : jamais l'un par-dessus l'autre (le plus gros gagne), recalculé quelques fois par seconde
  function desencombrerNoms(t) {
    if (t - (etat.dernierTri || 0) < 300 || !etat.graphe) return;
    etat.dernierTri = t;
    if (!nomsDuGrapheRendus()) { for (const g of etat.objets.values()) if (g.userData.nom) g.userData.nom.visible = false; return; }
    const G = etat.graphe, cam = G.camera(), W = innerWidth, H = innerHeight, v = new L.THREE.Vector3();
    const k = 1 / Math.tan((cam.fov * Math.PI) / 360) / 2;  // taille réelle à l'écran d'un nom à taille fixe
    const noms = [];
    for (const g of etat.objets.values()) { const nm = g.userData.nom; if (nm) noms.push(nm); }
    noms.sort((a, b) => b.userData.poids - a.userData.poids);
    const pris = [];
    for (const nm of noms) {
      nm.getWorldPosition(v); v.project(cam);
      if (v.z > 1) { nm.visible = false; continue; }
      const x = (v.x + 1) / 2 * W, y = (1 - v.y) / 2 * H, hpx = nm.userData.h * H * k, wpx = hpx * nm.userData.ratio;
      if (!nm.userData.centre0) nm.userData.centre0 = nm.center.clone();
      const c0 = nm.userData.centre0;
      // un nom qui en cache un autre essaie d'abord de se placer au-dessus, en dessous, à droite ou à gauche de son point
      const places = [[c0.x, c0.y], [c0.x, c0.y - 1.35], [c0.x, c0.y + 1.35], [c0.x - 0.62, c0.y], [c0.x + 0.62, c0.y]];
      let retenue = null;
      for (const [cx, cy] of places) {
        const dx = (c0.x - cx) * wpx, dy = (cy - c0.y) * hpx;
        const r = { x0: x - wpx / 2 - 6 + dx, x1: x + wpx / 2 + 6 + dx, y0: y - hpx - 4 + dy, y1: y + 4 + dy };
        if (!pris.some((p) => r.x0 < p.x1 && r.x1 > p.x0 && r.y0 < p.y1 && r.y1 > p.y0)) { retenue = [cx, cy, r]; break; }
      }
      nm.visible = !!retenue;
      if (retenue) { nm.center.set(retenue[0], retenue[1]); pris.push(retenue[2]); }
    }
  }
  function animer(t) {
    requestAnimationFrame(animer);
    if (!etat.mode3d || etat.pauses.size) return;  // caché (présentation, atlas, monde…) : aucun travail par image
    desencombrerNoms(t);
    etat.douceur = douceur();
    if (etat.dans && etat.distRef && !etat.transition && performance.now() - (etat.dansDepuis || 0) > 2500) {
      const G = etat.graphe, ctrl = G.controls();
      const d = G.camera().position.distanceTo(ctrl && ctrl.target ? ctrl.target : new L.THREE.Vector3());
      if (d > etat.distRef * 2.1 && performance.now() - (etat.volDepuis || 0) > 2500) sortir();  // on dézoome franchement : on remonte d'un niveau
    }
    if (etat.bloom) etat.bloom.strength = A().lueur_force * etat.douceur * 0.55 * (etat.audio && etat.audio.actif ? 1 + etat.audio.coup * 0.9 + etat.audio.basse * 0.4 : 1);  // lueur discrète : seules les parties vives brillent
    etat.horloge = (etat.horloge || 0) + Math.min(50, t - (etat.dernierT || t)) / 1000 * VITESSES[etat.vitesse].souffle;
    etat.dernierT = t;
    const s = etat.horloge;
    animerDecor(s);
    if (grand.actif && grand.halos) { animerGrand(s); return; }
    for (const [id, g] of etat.objets) {
      const u = g.userData;
      let k = 1 + 0.11 * A().pulsation * Math.sin(s * u.vitesse * 2 + u.phase);
      if (u.tourne) { u.coeur.rotation.y = s * 0.6 + u.phase; u.coeur.rotation.x = s * 0.25; }
      let eclat = 0;
      if (u.naissance) {
        const a = (t - u.naissance) / 1600;
        if (a < 1) { k *= Math.max(0.01, sortieDouce(Math.min(1, a * 1.4))); eclat = (1 - a) * 2.2; }
        else u.naissance = 0;
      }
      const attenue = (etat.recherche && u.genre === 'neurone' && !etat.recherche.has(id)) || (etat.focus && !etat.focus.has(id));
      // allumé : sous la souris (vite), ou choisi (reste allumé) — dans sa propre couleur
      const viseAllume = id === etat.survolId ? 1 : id === etat.choisiId ? 0.75 : 0;
      u.allume = (u.allume || 0) + (viseAllume - (u.allume || 0)) * 0.18;
      eclat += u.allume * 1.1;
      const enAvant = (etat.recherche && u.genre === 'neurone' && etat.recherche.has(id));
      // musique (mode veille ou bouton 🎵) : battement sur les basses, chaque catégorie sur sa bande de notes
      const au = etat.audio && etat.audio.actif ? etat.audio : null;
      let musique = 0;
      if (au) {
        musique = u.bande >= 0 ? au.bandes[u.bande % au.bandes.length] : au.basse;
        k *= 1 + musique * 0.6 + au.coup * 0.2;
        eclat += musique * 0.9 + au.coup * 0.6;  // assez pour danser, pas assez pour tout blanchir
      }
      const dim = attenue ? 0.12 : 1;
      if (u.scene === 'ville') {  // immeuble : il pousse du sol à sa naissance, une fenêtre lumineuse sur le toit
        const h = hauteurVille(u.noeud) * Math.min(1, k + 0.02), w = largeurVille(u.noeud);
        u.coeur.scale.set(w, h, w); u.coeur.position.y = h / 2;
        if (u.toit) { u.toit.scale.set(w * 1.02, 0.6, w * 1.02); u.toit.position.y = h + 0.3; u.toit.material.opacity = attenue ? 0.2 : 1; }
        u.halo.position.y = h + 1;
        if (u.nom) u.nom.position.y = h + 3;  // le nom flotte au-dessus du toit
        u.halo.scale.setScalar(w * 2.4 * (1 + 0.15 * Math.sin(s * u.vitesse + u.phase)) * (1 + eclat) * (enAvant ? 1.8 : 1));
        u.halo.material.opacity = Math.min(1, u.opaciteHalo * 0.55 * dim * (1 + eclat) * (etat.douceur || 1));
        u.coeur.material.opacity = attenue ? 0.18 : 0.95;
        continue;
      }
      if (u.scene === 'galaxie') {  // étoile : petit cœur, halo qui scintille
        const sc = 1 + 0.35 * Math.sin(s * u.vitesse * 3.1 + u.phase) * Math.sin(s * 0.7 + u.phase * 2);
        u.halo.scale.setScalar(u.base * u.facteurHalo * (u.genre === 'neurone' ? 0.42 : 0.6) * sc * (1 + eclat) * (enAvant ? 1.6 : 1));
        u.coeur.scale.setScalar(u.base * 0.45 * Math.min(1, k + 0.2));
        u.halo.material.opacity = Math.min(1, u.opaciteHalo * dim * (1 + eclat) * (etat.douceur || 1));
        u.coeur.material.opacity = attenue ? 0.25 : 1;
        continue;
      }
      if (u.membrane) {  // cellule vivante : membrane qui ondule, noyau au centre; à la naissance, elle se gonfle
        const b = u.base * 1.9 * k, o = u.phase;
        // naissance : la nouvelle cellule sort de sa cellule mère, comme une division
        const mere = u.naissance && u.noeud.parentId && etat.noeuds.get(u.noeud.parentId);
        if (mere && mere.x != null && u.noeud.x != null) {
          const a = Math.min(1, (t - u.naissance) / 1600), e = 1 - sortieDouce(a);
          const dx = (mere.x - u.noeud.x) * e, dy = (mere.y - u.noeud.y) * e, dz = ((mere.z || 0) - (u.noeud.z || 0)) * e;
          for (const o3 of [u.membrane, u.coeur, u.halo]) o3.position.set(dx, dy, dz);
        } else if (u.membrane.position.lengthSq()) for (const o3 of [u.membrane, u.coeur, u.halo]) o3.position.set(0, 0, 0);
        u.membrane.scale.set(b * (1 + 0.07 * Math.sin(s * 1.7 + o)), b * (1 + 0.07 * Math.sin(s * 2.1 + o * 1.3)), b * (1 + 0.07 * Math.sin(s * 1.3 + o * 0.7)));
        u.membrane.material.opacity = (etat.theme === 'sombre' ? 0.16 : 0.22) * (attenue ? 0.25 : 1) * (1 + eclat * 0.8);
        u.halo.scale.setScalar(u.base * u.facteurHalo * 0.55 * k * (1 + eclat) * (enAvant ? 1.5 : 1));
        u.coeur.scale.setScalar(u.base * 0.62 * (0.92 + 0.08 * k) * Math.min(1, k + 0.2));
        u.halo.material.opacity = Math.min(1, u.opaciteHalo * dim * (1 + eclat) * (etat.douceur || 1));
        u.coeur.material.opacity = attenue ? 0.25 : 1;
        continue;
      }
      u.halo.scale.setScalar(u.base * u.facteurHalo * k * (1 + eclat) * (enAvant ? 1.5 : 1));
      u.coeur.scale.setScalar(u.base * (0.92 + 0.08 * k) * Math.min(1, k + 0.2));
      u.halo.material.opacity = Math.min(1, u.opaciteHalo * dim * (1 + eclat) * (etat.douceur || 1));
      u.coeur.material.opacity = attenue ? 0.25 : 1;
      if (etat.danse || au) {  // danse : chaque catégorie flotte sur son propre rythme (plus fort avec la musique)
        const ph = (u.bande + 2) * 1.7, amp = (etat.danse ? 2.6 : 0) + musique * 7;
        u.coeur.position.set(Math.sin(s * 0.55 + ph) * amp, Math.cos(s * 0.41 + ph * 1.3) * amp, Math.sin(s * 0.33 + ph * 0.7) * amp);
        u.halo.position.copy(u.coeur.position);
      } else if (u.coeur.position.lengthSq() > 0) { u.coeur.position.set(0, 0, 0); u.halo.position.set(0, 0, 0); }
    }
  }

  // ---------------------------------------------------------------- scènes (classique, cerveau vivant, galaxie, ville)
  // Mêmes données, autre façon de les montrer. Galaxie et ville placent les points elles-mêmes (positions fixes);
  // classique et vivant laissent la physique les organiser.
  // 50 scènes (web/scenes.js) : chacune combine une disposition, une forme de neurone, un décor, des liens et une vue.
  const LISTE_SCENES = (window.S2BScenes && window.S2BScenes.liste) || [{ id: 'classique', nom: _t('Classique'), icone: '🧠', groupe: _t('Classiques'), dispo: 'physique', forme: 'defaut', decor: '', liens: 'tous', texte: '' }];
  const SCENES = Object.fromEntries(LISTE_SCENES.map((x) => [x.id, x]));
  const R = () => SCENES[etat.scene] || SCENES.classique || LISTE_SCENES[0];
  etat.scene = window.S2BScenes?.restaurer?.() || 'classique';
  const lienVisible = (l) => (R().liens === 'aucun' ? false : R().liens === 'synapses' ? l.genre === 'synapse' : true);
  const graineTexte = (t) => { let h = 2166136261; for (const c of String(t)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return (h >>> 0) / 4294967295; };
  function hauteurVille(n) {
    if (n.genre === 'noyau') return 46;
    if (n.genre === 'region' || n.genre === 'lobe') return 18 + Math.sqrt(n.fiches || n.docs || 1) * 2.6;
    if (n.genre === 'sousregion' || n.genre === 'dossier') return 10 + Math.sqrt(n.fiches || n.docs || 1) * 1.6;
    return 3 + (n.rayon - 1.3) * 4 + graineTexte(n.id) * 7;
  }
  function largeurVille(n) { return n.genre === 'noyau' ? 9 : n.genre === 'neurone' ? 3.6 : 6; }
  let _boite = null;
  const boiteVille = () => _boite || (_boite = new L.THREE.BoxGeometry(1, 1, 1));
  let _aretes = null;
  const aretesVille = () => _aretes || (_aretes = new L.THREE.EdgesGeometry(boiteVille()));
  function groupeDe(n) {
    if (etat.dans) {
      if (etat.dans.type === 'dossier') { const rel = (n.chemin || n.dossier || n.id || '').slice(etat.dans.dossier.length + 1); return rel.split('/')[0] || '·'; }
      return n.sousCategorie || '·';
    }
    const vueLobe = etat.donnees && etat.donnees.vueLobe;
    if (n.lobe && !vueLobe) return `lobe:${n.lobe}`;
    if (n.categorie) return n.categorie;
    return String(n.chemin || n.dossier || n.id || '·').split('/')[0];
  }
  const estTete = (n) => ['region', 'sousregion', 'lobe'].includes(n.genre) || (n.genre === 'dossier' && (etat.dans ? !String(n.chemin || n.dossier).slice(etat.dans.dossier.length + 1).includes('/') : n.niveau === 1 || !n.niveau));
  function placerScene(data) {
    const nodes = data.nodes;
    const dispo = R().dispo;
    if (dispo === 'physique') {
      if (etat.epingle) { nodes.forEach((n) => { delete n.fx; delete n.fy; delete n.fz; }); etat.epingle = false; }
      return;
    }
    etat.epingle = true;
    const groupes = new Map();
    for (const n of nodes) {
      if (n.genre === 'noyau') continue;
      const g = groupeDe(n);
      if (!groupes.has(g)) groupes.set(g, { tete: null, membres: [] });
      if (estTete(n) && !groupes.get(g).tete) groupes.get(g).tete = n;
      else groupes.get(g).membres.push(n);
    }
    const noms = [...groupes.keys()].sort();
    const noyau = nodes.find((n) => n.genre === 'noyau');
    if (noyau) Object.assign(noyau, { fx: 0, fy: 0, fz: 0, x: 0, y: 0, z: 0 });
    const pose = etat.mode3d ? (n, x, y, z) => { n.fx = n.x = x; n.fy = n.y = y; n.fz = n.z = z; }
      : (n, x, y, z) => { n.fx = n.x = x; n.fy = n.y = z; };  // en 2D, on regarde la scène d'en haut
    const FG = window.S2BFigures;
    if (FG && FG.dispos[dispo]) {  // figures (TASK-041) : œil, arbre de vie, Fibonacci… dessinées face à toi
      const plan = FG.dispos[dispo].plan;
      const place = etat.mode3d ? pose : plan === 'sol' ? pose : (n, x, y) => { n.fx = n.x = x; n.fy = n.y = -y; };
      FG.dispos[dispo]({ dispo, groupes, noms, noyau, h: graineTexte, place });
      if (etat.decor && String(R().decor).startsWith('fig_')) decorScene();  // la figure a bougé : son décor suit
      return;
    }
    if (dispo === 'spirale') {
      const K = Math.max(1, noms.length);
      noms.forEach((g, k) => {
        const { tete, membres } = groupes.get(g);
        const bras = (k / K) * Math.PI * 2;
        if (tete) pose(tete, Math.cos(bras) * 34, 0, Math.sin(bras) * 34);
        membres.sort((a, b) => String(a.id).localeCompare(String(b.id)));
        membres.forEach((n, j) => {
          const r = 42 + j * 2.6 + Math.sqrt(j) * 6, a = bras + Math.log(1 + j * 0.35) * 1.15;
          const ecart = (graineTexte(n.id) - 0.5) * (8 + r * 0.12), haut = (graineTexte(`${n.id}y`) - 0.5) * (14 - Math.min(10, r * 0.03));
          pose(n, Math.cos(a) * r + Math.cos(a + Math.PI / 2) * ecart, haut, Math.sin(a) * r + Math.sin(a + Math.PI / 2) * ecart);
        });
      });
      return;
    }
    const K = Math.max(1, noms.length), trier = (m) => m.sort((a, b) => String(a.id).localeCompare(String(b.id)));
    if (dispo === 'anneaux') {  // une orbite par catégorie autour du centre
      noms.forEach((g, k) => {
        const { tete, membres } = groupes.get(g); trier(membres);
        const r = 46 + k * 30, a0 = graineTexte(g) * Math.PI * 2;
        if (tete) pose(tete, Math.cos(a0) * r, 6, Math.sin(a0) * r);
        membres.forEach((n, j) => { const a = a0 + ((j + 1) / (membres.length + 1)) * Math.PI * 2; pose(n, Math.cos(a) * r, (graineTexte(n.id) - 0.5) * 6, Math.sin(a) * r); });
      });
      return;
    }
    if (dispo === 'sphere' || dispo === 'disque') {  // à la surface d'une planète, ou en spirale de graines à plat
      const tous = []; noms.forEach((g) => { const { tete, membres } = groupes.get(g); if (tete) tous.push(tete); trier(membres).forEach((n) => tous.push(n)); });
      const N = Math.max(1, tous.length), Rs = 30 + Math.sqrt(N) * 9;
      tous.forEach((n, i) => {
        if (dispo === 'sphere') {
          const y = 1 - ((i + 0.5) / N) * 2, rr = Math.sqrt(1 - y * y), a = i * 2.39996, h = estTete(n) ? 1.12 : 1;
          pose(n, Math.cos(a) * rr * Rs * h, y * Rs * h, Math.sin(a) * rr * Rs * h);
        } else {
          const r = 14 + Math.sqrt(i + 1) * 9, a = i * 2.39996;
          pose(n, Math.cos(a) * r, estTete(n) ? 8 : (graineTexte(n.id) - 0.5) * 3, Math.sin(a) * r);
        }
      });
      return;
    }
    if (dispo === 'helice') {  // double hélice : les catégories se suivent le long de l'axe
      let i = 0; const tous = []; noms.forEach((g) => { const { tete, membres } = groupes.get(g); if (tete) tous.push(tete); trier(membres).forEach((n) => tous.push(n)); });
      const N = tous.length, hauteur = Math.max(160, N * 2.6);
      tous.forEach((n) => { const t = i / Math.max(1, N - 1), a = t * Math.PI * 2 * Math.max(3, N / 22) + (i % 2) * Math.PI, rr = estTete(n) ? 10 : 34;
        pose(n, Math.cos(a) * rr, -hauteur / 2 + t * hauteur, Math.sin(a) * rr); i++; });
      return;
    }
    if (dispo === 'colonnes') {  // une rangée par catégorie : on voit tout de suite laquelle est la plus grosse
      noms.forEach((g, k) => {
        const { tete, membres } = groupes.get(g); trier(membres);
        const x = (k - (K - 1) / 2) * 34;
        if (tete) pose(tete, x, 0, -30);
        if (['immeuble', 'neon'].includes(R().forme)) membres.forEach((n, j) => pose(n, x + ((j % 3) - 1) * 9, 0, -14 + Math.floor(j / 3) * 9));
        else membres.forEach((n, j) => pose(n, x + ((j % 2) - 0.5) * 4.4, 3 + Math.floor(j / 4) * 4.4, ((j >> 1) % 2 - 0.5) * 4.4));  // une pile qui monte
      });
      return;
    }
    if (dispo === 'arbre') {  // le centre est le tronc; chaque catégorie une branche qui monte
      if (noyau) Object.assign(noyau, { fx: 0, fy: -60, fz: 0, x: 0, y: -60, z: 0 });
      noms.forEach((g, k) => {
        const { tete, membres } = groupes.get(g); trier(membres);
        const a = (k / K) * Math.PI * 2, hb = 10 + (k % 3) * 22, rb = 55 + (k % 2) * 20;
        const bx = Math.cos(a) * rb, bz = Math.sin(a) * rb;
        if (tete) pose(tete, bx, hb, bz);
        membres.forEach((n, j) => { const b = j * 2.39996, r = 8 + Math.sqrt(j) * 6; pose(n, bx + Math.cos(b) * r, hb + 14 + (graineTexte(n.id)) * 26, bz + Math.sin(b) * r); });
      });
      return;
    }
    // grille (ville) : quartiers sur une spirale carrée autour de la tour centrale
    const pas = 7.5;
    const tailles = noms.map((g) => Math.ceil(Math.sqrt(groupes.get(g).membres.length + 1)));
    const cote = (Math.max(1, ...tailles) + 2) * pas + 14;
    let cx = 0, cz = 0, dx = 1, dz = 0, seg = 1, fait = 0, tour = 0;
    noms.forEach((g) => {
      // case suivante de la spirale (on saute le centre, réservé à la tour du noyau)
      cx += dx; cz += dz; fait += 1;
      if (fait === seg) { fait = 0; [dx, dz] = [-dz, dx]; tour += 1; if (tour % 2 === 0) seg += 1; }
      const ox = cx * cote, oz = cz * cote;
      const { tete, membres } = groupes.get(g);
      membres.sort((a, b) => String(a.id).localeCompare(String(b.id)));
      const cols = Math.ceil(Math.sqrt(membres.length + 1));
      if (tete) pose(tete, ox - (cols / 2) * pas - 5, 0, oz - (cols / 2) * pas - 5);
      membres.forEach((n, i) => pose(n, ox + ((i % cols) - (cols - 1) / 2) * pas, 0, oz + (Math.floor(i / cols) - (cols - 1) / 2) * pas));
    });
  }
  // décor de la scène : étoiles, sol de la ville, poussière vivante
  function decorScene() {
    const G = etat.graphe, T = L.THREE;
    if (!G || !etat.mode3d) return;
    if (etat.decor) { etat.decor.forEach((o) => { G.scene().remove(o); o.geometry && o.geometry.dispose(); }); }
    etat.decor = [];
    G.scene().fog = null;
    const sombre = etat.theme === 'sombre';
    const nuage = (n, rayonMin, rayonMax, taille, couleurs, aplati = 1) => {
      const g = new T.BufferGeometry(), p = new Float32Array(n * 3), c = new Float32Array(n * 3), col = new T.Color();
      for (let i = 0; i < n; i++) {
        const u = Math.random() * 2 - 1, t = Math.random() * Math.PI * 2, r = rayonMin + Math.random() * (rayonMax - rayonMin), q = Math.sqrt(1 - u * u);
        p[i * 3] = Math.cos(t) * q * r; p[i * 3 + 1] = u * r * aplati; p[i * 3 + 2] = Math.sin(t) * q * r;
        col.set(couleurs[i % couleurs.length]); c[i * 3] = col.r; c[i * 3 + 1] = col.g; c[i * 3 + 2] = col.b;
      }
      g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('color', new T.BufferAttribute(c, 3));
      texture = texture || textureLueur();
      return new T.Points(g, new T.PointsMaterial({ size: taille, map: texture, vertexColors: true, transparent: true, opacity: sombre ? 0.75 : 0.35,
        depthWrite: false, sizeAttenuation: true, blending: sombre ? T.AdditiveBlending : T.NormalBlending }));
    };
    const dec = R().decor;
    if (dec === 'galaxie') {
      etat.decor.push(nuage(2600, 900, 2600, 9, ['#ffffff', '#cfe0ff', '#ffe9c4', '#c9b8ff']));
      const poussiere = nuage(1600, 25, 300, 3.2, ['#c9b8ff', '#7be0d6', '#ff7eb6', '#ffe9c4'], 0.1); poussiere.userData.tourne = 0.02;
      etat.decor.push(poussiere);
    } else if (dec === 'ville') {
      const grille = new T.GridHelper(2400, 160, sombre ? 0x2a3350 : 0xb9b2a0, sombre ? 0x151a2c : 0xd8d2c2);
      grille.position.y = -0.2; grille.material.transparent = true; grille.material.opacity = sombre ? 0.55 : 0.6;
      const sol = new T.Mesh(new T.PlaneGeometry(2400, 2400), new T.MeshBasicMaterial({ color: sombre ? 0x070a14 : 0xe9e4d8 }));
      sol.rotation.x = -Math.PI / 2; sol.position.y = -0.4;
      etat.decor.push(sol, grille);
      G.scene().fog = new T.Fog(fond(etat.theme), 400, 2200);
      etat.decor.push(nuage(900, 1400, 2400, 8, ['#ffffff', '#cfe0ff'], 0.5));
    } else if (dec === 'sol_neon') {  // sol noir, rues lumineuses, brume : la ville néon
      const acc2 = new T.Color(A().couleur_accent || '#9b7bff');
      const sol = new T.Mesh(new T.PlaneGeometry(3000, 3000), new T.MeshBasicMaterial({ color: sombre ? 0x020306 : 0xe4e1d8 }));
      sol.rotation.x = -Math.PI / 2; sol.position.y = -0.5;
      const rues = new T.GridHelper(3000, 200, acc2.clone().multiplyScalar(sombre ? 0.9 : 0.7), acc2.clone().multiplyScalar(sombre ? 0.35 : 0.85));
      rues.position.y = -0.2; rues.material.transparent = true; rues.material.opacity = sombre ? 0.45 : 0.4;
      etat.decor.push(sol, rues, nuage(700, 1400, 2400, 7, ['#ffffff', '#cfe0ff'], 0.5));
      G.scene().fog = new T.Fog(fond(etat.theme), 300, 1500);
    } else if (dec === 'eau') {
      const eau = new T.Mesh(new T.PlaneGeometry(3000, 3000), new T.MeshBasicMaterial({ color: sombre ? 0x04121f : 0xcfe3ee, transparent: true, opacity: 0.92 }));
      eau.rotation.x = -Math.PI / 2; eau.position.y = -42; etat.decor.push(eau);
      const reflets = nuage(500, 60, 900, 3, ['#7be0d6', '#9ad0ff'], 0.04); reflets.position.y = -40; reflets.userData.tourne = 0.004; etat.decor.push(reflets);
      G.scene().fog = new T.Fog(fond(etat.theme), 400, 1800);
    } else if (dec === 'etoiles') {
      etat.decor.push(nuage(2200, 900, 2400, 7, ['#ffffff', '#cfe0ff', '#ffe9c4']));
    } else if (dec === 'brume') {
      G.scene().fog = new T.Fog(fond(etat.theme), 250, 1300);
    } else if (dec === 'vivant') {
      const motes = nuage(900, 30, 420, 3.5, ['#ff9ecf', '#c9b8ff', '#9ef0e0', '#ffd6a5']); motes.userData.flotte = true;
      etat.decor.push(motes);
    }
    const FG = window.S2BFigures;
    if (FG && FG.decors[dec]) {  // décor vivant de la figure (TASK-041)
      const r = FG.reglages(), jeu = PALETTES[A().jeu_couleurs] || PALETTES.neon;
      etat.decor.push(...FG.decors[dec](T, { couleur: r.couleur || A().couleur_accent || '#9b7bff', sombre, fond: fond(etat.theme), couleurs: jeu.regions.slice(0, 6) }));
    }
    // décor de l'ambiance choisie (en plus de celui de la scène)
    const ex = etat.decorExtra, acc = new T.Color(A().couleur_accent || '#9b7bff');
    if (ex === 'etoiles' && dec !== 'galaxie' && dec !== 'etoiles') etat.decor.push(nuage(1800, 900, 2400, 7, ['#ffffff', '#cfe0ff', '#ffe9c4']));
    if (ex === 'grille' && dec !== 'ville' && dec !== 'sol_neon') {
      const g2 = new T.GridHelper(2400, 80, acc.clone().multiplyScalar(sombre ? 0.4 : 0.8), acc.clone().multiplyScalar(sombre ? 0.18 : 0.95));
      g2.position.y = -380; g2.material.transparent = true; g2.material.opacity = sombre ? 0.28 : 0.3; g2.material.depthWrite = false;
      etat.decor.push(g2);
    }
    if (ex === 'brume' && !G.scene().fog) G.scene().fog = new T.Fog(fond(etat.theme), 350, 1700);
    if (ex === 'lucioles') {
      const jeu = PALETTES[A().jeu_couleurs] || PALETTES.neon;
      const l = nuage(520, 40, 520, 4.5, jeu.regions.slice(0, 6)); l.userData.tourne = 0.012; etat.decor.push(l);
    }
    etat.decor.forEach((o) => G.scene().add(o));
  }
  // Ambiance : un clic change scène, thème, palette, fond, forme, lueur et décor. Rend les réglages à enregistrer.
  function appliquerAmbiance(id) {
    const a = AMBIANCES.find((x) => x.id === id);
    if (!a) return null;
    const pal = PALETTES[a.pal] || PALETTES.neon;
    const ch = { jeu_couleurs: a.pal === 'neon' ? '' : a.pal, palette: {}, fond_sombre: pal.fond, fond_clair: pal.fondClair || '#f3f0e8',
      couleur_noyau: pal.noyau, couleur_accent: pal.accent, forme_neurone: a.forme || 'sphere', ...(a.app || {}) };
    etat.decorExtra = a.decor || '';
    try { localStorage.setItem('s2b-decor', etat.decorExtra); localStorage.setItem('s2b-ambiance', id); } catch { /* stockage indisponible */ }
    if (a.theme && a.theme !== etat.theme) appliquerTheme(a.theme);
    appliquerApparence(ch);
    decorScene();  // la scène reste celle choisie : ambiance et scène sont indépendantes
    return ch;
  }
  function animerDecor(s) {
    if (!etat.decor) return;
    for (const o of etat.decor) {
      if (o.userData.tourne) o.rotation.y = s * o.userData.tourne;
      if (o.userData.flotte) { o.rotation.y = s * 0.015; o.position.y = Math.sin(s * 0.3) * 6; }
      if (o.userData.anime) o.userData.anime(s);
    }
  }
  function vueScene(immediat) {  // ville et galaxie se regardent d'en haut, en biais
    if (!etat.mode3d || !etat.graphe) return;
    const v = { biais: { x: 260, y: 230, z: 260 }, haut: { x: 0, y: 330, z: 230 }, dessus: { x: 0, y: 460, z: 1 }, face: { x: 0, y: 20, z: 520 } }[R().vue];
    if (v) etat.graphe.cameraPosition(v, { x: 0, y: 0, z: 0 }, immediat ? 0 : 800);
  }
  function choisirScene(sc) {
    if (!Object.hasOwn(SCENES, sc)) return;
    etat.scene = sc;
    try { localStorage.setItem('s2b-scene', sc); } catch { /* stockage indisponible */ }
    const G = etat.graphe;
    if (!G || !etat.donnees) return;
    etat.objets.clear();
    if (etat.mode3d) {
      G.nodeThreeObject(objetNoeud);
      if (!grand.actif) G.linkVisibility(lienVisible).linkCurvature(courbure);
    }
    const data = G.graphData();
    poserDonnees(construireDonnees(etat.donnees));
    if (grand.actif) construireGrand(G.graphData());
    decorScene();
    if (typeof G.d3ReheatSimulation === 'function') G.d3ReheatSimulation();
    vueScene(true);
    etat.distRef = null;
    etat.ajuste = false;  // la physique repart : on recadre aussi quand elle s'arrête
    setTimeout(() => ajuster(1100, 80), 350);
    if (SCENES[sc].dispo === 'physique' || SCENES[sc].dispo === 'arbre') setTimeout(() => ajuster(1100, 80), 2600);
    void data;
  }

  const opaciteLiens = () => (etat.theme === 'sombre' ? A().opacite_liens : Math.min(1, A().opacite_liens + 0.25));  // clair : liens plus marqués
  const courbure = (l) => (R().courbe != null ? (l.genre === 'synapse' ? R().courbe : 0) : R().forme === 'cellule'
    ? (l.genre === 'synapse' ? Math.max(0.35, A().courbure_synapses) : 0.22) : (l.genre === 'synapse' ? A().courbure_synapses : 0.06));
  const particules = (l) => (etat.effets === 'complet' ? (l.genre === 'axone' ? Math.min(1, A().particules) : A().particules)
    : l.genre === 'tronc' ? Math.min(2, A().particules) : 0);  // léger : des milliers d'objets en moins
  const vitesseParticules = (l) => (l.genre === 'synapse' ? 0.006 : 0.0035) * A().vitesse_particules;

  function creerGraphe3D() {
    const G = L.ForceGraph3D({ controlType: 'orbit', rendererConfig: { powerPreference: 'high-performance', antialias: true, alpha: true } })(el)
      .backgroundColor(fondGraphe(etat.theme))
      .showNavInfo(false)
      .nodeThreeObject(objetNoeud)
      .nodeLabel(() => '')
      .linkColor((l) => l.couleur)
      .linkOpacity(opaciteLiens())
      .linkWidth((l) => (l.genre === 'synapse' ? 0.45 : l.genre === 'tronc' ? 0.3 : 0))
      .linkVisibility(lienVisible)
      .linkCurvature(courbure)
      .linkDirectionalParticles(particules)
      .linkDirectionalParticleSpeed(vitesseParticules)
      .linkDirectionalParticleWidth((l) => (l.genre === 'tronc' ? 1.8 : 1.2))
      .linkDirectionalParticleColor((l) => l.couleur)
      .linkDirectionalParticleResolution(10)
      .onNodeClick(cliquer)
      .onNodeHover(survoler)
      .onEngineTick(() => { grand.sale = true; })
      .onEngineStop(() => { grand.sale = true; if (!etat.ajuste) { etat.ajuste = true; ajuster(900, 90); } });
    G.renderer().setPixelRatio(Math.min(devicePixelRatio || 1, 1.5));
    G.d3Force('charge').strength(-60);
    G.d3Force('link').distance((l) => ({ tronc: 70, axone: 24, synapse: 46 }[l.genre] || 40));
    const ctrl = G.controls();
    if (ctrl) { ctrl.autoRotate = VITESSES[etat.vitesse].rotation > 0; ctrl.autoRotateSpeed = VITESSES[etat.vitesse].rotation; }
    // Fond opaque dans la scène : sans ça, l'effet de lueur rend le fond gris-bleu (canal alpha).
    G.scene().background = fondScene(etat.theme);
    if (new URLSearchParams(location.search).has('sanslueur') || pref('s2b-sans-lueur') === '1') return G;  // ordis lents
    try {
      etat.bloom = new L.UnrealBloomPass(new L.THREE.Vector2(innerWidth, innerHeight), A().lueur_force, A().lueur_rayon, 0.5);  // seuil haut : pas de voile blanc
      const tailleBloom = etat.bloom.setSize.bind(etat.bloom);
      etat.bloom.setSize = (w, h) => { const f = grand.actif ? 0.5 : 1; tailleBloom(Math.round(w * f), Math.round(h * f)); };  // demi-résolution en grand mode seulement (sinon tout blanchit)
      G.postProcessingComposer().addPass(etat.bloom);
      // conversion de couleurs finale (sinon le fond sombre ressort gris-bleu)
      if (L.OutputPass) G.postProcessingComposer().addPass(new L.OutputPass());
      etat.bloom.enabled = etat.theme === 'sombre';
    } catch (e) { console.warn('Lueur indisponible', e); }
    return G;
  }

  // ---------------------------------------------------------------- mode « grand cerveau » (TASK-020)
  // Au-delà de quelques centaines de neurones, dessiner chaque neurone et chaque lien à part étouffe la carte
  // graphique (des milliers d'appels par image) et le repérage sous la souris teste chaque objet. Ici : toutes les
  // sphères en une seule instance, tous les halos en un seul nuage de points (pulsation calculée par la carte
  // graphique), tous les liens en un seul tracé, repérage à l'écran, physique arrêtée plus tôt, lueur en demi-résolution.
  const SEUIL_GRAND = 700;
  const grand = { actif: false, objets: [], noeuds: [], liens: [], coeurs: null, halos: null, traits: null, sale: true,
    recherche: undefined, survole: null, bas: null };
  function veutGrand(data) {
    const q = new URLSearchParams(location.search);
    if (q.has('petit') || pref('s2b-grand') === '0') return false;
    if (q.has('grand') || pref('s2b-grand') === '1') return true;
    return data.nodes.length > SEUIL_GRAND;
  }
  function detruireGrand() {
    const G = etat.graphe;
    for (const o of grand.objets) { if (G) G.scene().remove(o); o.geometry.dispose(); o.material.dispose(); }
    grand.objets = []; grand.coeurs = grand.halos = grand.traits = null; grand.survole = null;
  }
  const NUANCEUR_HALO = {
    vertexShader: `attribute vec3 couleur; attribute float taille; attribute float alpha; attribute float phase;
      uniform float temps; uniform float echelle; uniform float pulsation;
      varying vec3 vC; varying float vA;
      void main() {
        vC = couleur; vA = alpha;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        float k = 1.0 + 0.11 * pulsation * sin(temps * (1.0 + fract(phase * 7.0)) * 2.0 + phase * 6.2831);
        gl_PointSize = min(512.0, taille * k * echelle / max(1.0, -mv.z));
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `uniform sampler2D carte; uniform float douceur; varying vec3 vC; varying float vA;
      void main() { vec4 t = texture2D(carte, gl_PointCoord); gl_FragColor = vec4(vC, vA * t.a * t.r * douceur); }`,
  };
  function construireGrand(data) {
    const T = L.THREE, G = etat.graphe;
    detruireGrand();
    texture = texture || textureLueur();
    const sombre = etat.theme === 'sombre';
    const nodes = data.nodes, n = nodes.length;
    grand.noeuds = nodes;
    grand.liens = data.links.filter((l) => lienVisible(l) && (l.genre !== 'axone' || n < 4000));
    // sphères : une seule instance
    const coeurs = new T.InstancedMesh(['immeuble', 'neon'].includes(R().forme) ? new T.BoxGeometry(1, 1, 1) : new T.SphereGeometry(1, 10, 8),
      new T.MeshBasicMaterial({ transparent: true }), n);
    coeurs.instanceMatrix.setUsage(T.DynamicDrawUsage);
    coeurs.frustumCulled = false;
    // halos : un seul nuage de points
    const g = new T.BufferGeometry();
    const pos = new Float32Array(n * 3), col = new Float32Array(n * 3), taille = new Float32Array(n), alpha = new Float32Array(n), phase = new Float32Array(n);
    const c = new T.Color();
    nodes.forEach((nd, i) => {
      const neurone = nd.genre === 'neurone';
      const base = nd.rayon * (neurone ? A().taille_neurones : 1);
      nd.__base = base;
      nd.__halo = base * (nd.genre === 'noyau' ? 8 : nd.genre === 'region' ? 6.5 : nd.genre === 'sousregion' ? 6 : 5.5) * A().taille_halo / (neurone ? A().taille_neurones : 1);
      nd.__alpha = sombre ? (neurone ? 0.45 : 0.4) : (neurone ? 0.45 : 0.32);
      c.set(nd.couleur);
      col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
      const coeur = sombre ? c.clone().offsetHSL(0, 0.08, 0.04) : c.clone().multiplyScalar(0.72);
      coeurs.setColorAt(i, coeur);
      taille[i] = nd.__halo; alpha[i] = nd.__alpha; phase[i] = Math.random();
    });
    g.setAttribute('position', new T.BufferAttribute(pos, 3).setUsage(T.DynamicDrawUsage));
    g.setAttribute('couleur', new T.BufferAttribute(col, 3));
    g.setAttribute('taille', new T.BufferAttribute(taille, 1));
    g.setAttribute('alpha', new T.BufferAttribute(alpha, 1));
    g.setAttribute('phase', new T.BufferAttribute(phase, 1));
    const halos = new T.Points(g, new T.ShaderMaterial({
      uniforms: { carte: { value: texture }, temps: { value: 0 }, echelle: { value: 800 }, pulsation: { value: A().pulsation }, douceur: { value: 1 } },
      vertexShader: NUANCEUR_HALO.vertexShader, fragmentShader: NUANCEUR_HALO.fragmentShader,
      transparent: true, depthWrite: false, blending: sombre ? T.AdditiveBlending : T.NormalBlending,
    }));
    halos.frustumCulled = false;
    // liens : un seul tracé
    const m = grand.liens.length;
    const gl = new T.BufferGeometry();
    const lp = new Float32Array(m * 6), lc = new Float32Array(m * 6);
    grand.liens.forEach((l, i) => { c.set(l.couleur || '#9b7bff'); for (const k of [0, 3]) { lc[i * 6 + k] = c.r; lc[i * 6 + k + 1] = c.g; lc[i * 6 + k + 2] = c.b; } });
    gl.setAttribute('position', new T.BufferAttribute(lp, 3).setUsage(T.DynamicDrawUsage));
    gl.setAttribute('color', new T.BufferAttribute(lc, 3));
    const traits = new T.LineSegments(gl, new T.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: opaciteLiens() * 0.8, depthWrite: false }));
    traits.frustumCulled = false;
    grand.coeurs = coeurs; grand.halos = halos; grand.traits = traits;
    grand.objets = [traits, halos, coeurs];
    grand.objets.forEach((o) => G.scene().add(o));
    grand.sale = true; grand.recherche = undefined;
    majPositionsGrand();
  }
  const _m = () => grand._m || (grand._m = new L.THREE.Matrix4());
  function majPositionsGrand() {
    if (!grand.coeurs) return;
    const T = L.THREE, m = _m(), q = new T.Quaternion(), v = new T.Vector3(), s = new T.Vector3();
    const pos = grand.halos.geometry.attributes.position.array;
    grand.noeuds.forEach((nd, i) => {
      const x = nd.x || 0, y = nd.y || 0, z = nd.z || 0;
      pos[i * 3] = x; pos[i * 3 + 1] = y + (['immeuble', 'neon'].includes(R().forme) ? hauteurVille(nd) + 1 : 0); pos[i * 3 + 2] = z;
      if (['immeuble', 'neon'].includes(R().forme)) { const h = hauteurVille(nd), w = largeurVille(nd); v.set(x, y + h / 2, z); s.set(w, h, w); }
      else { v.set(x, y, z); s.setScalar(nd.__base * (R().forme === 'etoile' ? 0.6 : 1)); }
      m.compose(v, q, s);
      grand.coeurs.setMatrixAt(i, m);
    });
    grand.coeurs.instanceMatrix.needsUpdate = true;
    grand.halos.geometry.attributes.position.needsUpdate = true;
    const lp = grand.traits.geometry.attributes.position.array;
    grand.liens.forEach((l, i) => {
      const a = l.source, b = l.target;
      if (!a || typeof a !== 'object' || !b || typeof b !== 'object') return;
      lp[i * 6] = a.x || 0; lp[i * 6 + 1] = a.y || 0; lp[i * 6 + 2] = a.z || 0;
      lp[i * 6 + 3] = b.x || 0; lp[i * 6 + 4] = b.y || 0; lp[i * 6 + 5] = b.z || 0;
    });
    grand.traits.geometry.attributes.position.needsUpdate = true;
  }
  function majRechercheGrand() {
    if ((grand.recherche === etat.recherche && grand.focus === etat.focus) || !grand.halos) return;
    grand.recherche = etat.recherche; grand.focus = etat.focus;
    const a = grand.halos.geometry.attributes.alpha, t = grand.halos.geometry.attributes.taille;
    grand.noeuds.forEach((nd, i) => {
      const r = etat.recherche && nd.genre === 'neurone';
      const attenue = (r && !etat.recherche.has(nd.id)) || (etat.focus && !etat.focus.has(nd.id)), enAvant = r && etat.recherche.has(nd.id);
      a.array[i] = nd.__alpha * (attenue ? 0.12 : 1);
      t.array[i] = nd.__halo * (enAvant ? 1.5 : 1);
    });
    a.needsUpdate = true; t.needsUpdate = true;
  }
  function animerGrand(s) {
    const G = etat.graphe;
    const u = grand.halos.material.uniforms;
    u.temps.value = s;
    u.douceur.value = etat.douceur || 1;
    const cam = G.camera(), r = G.renderer();
    u.echelle.value = r.getDrawingBufferSize(new L.THREE.Vector2()).y / (2 * Math.tan((cam.fov * Math.PI) / 360));
    if (grand.sale) { majPositionsGrand(); grand.sale = false; }
    majRechercheGrand();
  }
  function trouverSousSouris(x, y) {
    const G = etat.graphe, cam = G.camera(), rect = el.getBoundingClientRect();
    const v = new L.THREE.Vector3(), h = rect.height, w = rect.width;
    const k = h / (2 * Math.tan((cam.fov * Math.PI) / 360));
    let meilleur = null, dmin = Infinity;
    for (const nd of grand.noeuds) {
      v.set(nd.x || 0, nd.y || 0, nd.z || 0);
      const dist = cam.position.distanceTo(v);
      v.project(cam);
      if (v.z > 1) continue;
      const sx = ((v.x + 1) / 2) * w, sy = ((1 - v.y) / 2) * h;
      const d = Math.hypot(sx - (x - rect.left), sy - (y - rect.top));
      const rayon = Math.max(7, Math.min(46, (nd.__base * 1.7 * k) / Math.max(1, dist)));
      if (d < rayon && d - rayon < dmin) { dmin = d - rayon; meilleur = nd; }
    }
    return meilleur;
  }
  let reperageDemande = false;
  el.addEventListener('pointermove', (e) => {
    if (!grand.actif || reperageDemande) return;
    reperageDemande = true;
    requestAnimationFrame(() => {
      reperageDemande = false;
      const n = trouverSousSouris(e.clientX, e.clientY);
      if (n !== grand.survole) { grand.survole = n; survoler(n || null); }
    });
  });
  el.addEventListener('pointerdown', (e) => { grand.bas = { x: e.clientX, y: e.clientY }; }, true);  // capture : les contrôles de caméra arrêtent l'évènement
  el.addEventListener('click', (e) => {
    if (!grand.actif || !grand.bas || Math.hypot(e.clientX - grand.bas.x, e.clientY - grand.bas.y) > 5) return;
    const n = trouverSousSouris(e.clientX, e.clientY);
    if (n) cliquer(n);
  });
  function regleBloom() {
    if (!etat.bloom || !etat.graphe) return;
    const r = etat.graphe.renderer(), t = r.getDrawingBufferSize(new L.THREE.Vector2());
    etat.bloom.setSize(t.x, t.y);
  }
  function passerEnGrand(oui) {
    const G = etat.graphe;
    if (oui === grand.actif) return;
    grand.actif = oui;
    if (oui) {
      G.nodeVisibility(false).linkVisibility(false).linkDirectionalParticles(0).enablePointerInteraction(false)
        .cooldownTime(6000).d3AlphaDecay(0.045);
    } else {
      detruireGrand();
      G.nodeVisibility(true).linkVisibility(lienVisible).linkDirectionalParticles(particules).enablePointerInteraction(true)
        .cooldownTime(15000).d3AlphaDecay(0.0228);
    }
    regleBloom();
  }
  function poserDonnees(data) {
    const G = etat.graphe;
    // en 2D, les nœuds se dessinent dans l'ordre de la liste : les gros points en dernier, donc par-dessus
    data.nodes.sort((a, b) => GROUPES.has(a.genre) - GROUPES.has(b.genre));
    etat.groupesIci = data.nodes.some((n) => n.genre === 'sousregion' || (n.genre === 'dossier' && etat.donnees && etat.donnees.vueLobe && !!etat.dans));
    placerScene(data);
    if (etat.mode3d) passerEnGrand(veutGrand(data));
    // carte déjà placée (retour sur une vue, sortie d'une région) : la physique ne repart que brièvement
    const place = data.nodes.length > 0 && data.nodes.every((n) => n.x != null && n.y != null);
    if (typeof G.cooldownTicks === 'function') G.cooldownTicks(place ? 40 : Infinity);
    if (typeof G.d3VelocityDecay === 'function') G.d3VelocityDecay(place ? 0.6 : 0.4);
    G.graphData(data);
    if (grand.actif) construireGrand(data);
  }
  const ficheOuverte = () => $('#panneau-fiche').classList.contains('ouvert');
  function ajuster(ms = 900, marge = 90, filtre = null, force = false) {
    const G = etat.graphe;
    // on reste sur la fiche choisie tant qu'elle est ouverte : pas de recul automatique vers tout le cerveau
    if (!force && (ficheOuverte() || performance.now() - (etat.volDepuis || 0) < 4000)) return;
    const tout = !filtre;
    filtre = filtre || (() => true);
    if (tout) setTimeout(retenirDistance, ms + 60);
    if (!grand.actif) { G.zoomToFit(ms, marge, filtre); return; }
    const choisis = grand.noeuds.filter(filtre);
    if (!choisis.length) return;
    const T = L.THREE, b = new T.Box3();
    choisis.forEach((nd) => b.expandByPoint(new T.Vector3(nd.x || 0, nd.y || 0, nd.z || 0)));
    const centre = b.getCenter(new T.Vector3()), rayon = b.getSize(new T.Vector3()).length() / 2 + marge * 0.3;
    const cam = G.camera(), dir = cam.position.clone().sub(centre).normalize();
    if (!Number.isFinite(dir.x) || dir.lengthSq() === 0) dir.set(0, 0, 1);
    const d = rayon / Math.sin((cam.fov * Math.PI) / 360) + 10;
    G.cameraPosition({ x: centre.x + dir.x * d, y: centre.y + dir.y * d, z: centre.z + dir.z * d }, centre, ms);
  }
  function retenirDistance() {
    const G = etat.graphe;
    if (!G || !etat.mode3d) return;
    const ctrl = G.controls();
    etat.cibleCam = ctrl && ctrl.target ? ctrl.target.clone() : new L.THREE.Vector3();
    etat.distRef = Math.max(1, G.camera().position.distanceTo(etat.cibleCam));
  }
  // ---- focus : un clic sur une catégorie ou un dossier la met en avant, le reste s'efface; Échap ou ✕ pour tout revoir
  function focaliser(ids, nom) {
    etat.focus = ids && ids.size ? ids : null;
    const z = $('#focus-puce');
    if (!etat.focus) { z.hidden = true; return; }
    z.replaceChildren(document.createTextNode(`Focus : ${nom}`));
    const x = document.createElement('button'); x.textContent = '✕'; x.title = _t('Tout revoir (Échap)');
    x.addEventListener('click', () => { focaliser(null); ajuster(900, 90, null, true); });
    z.appendChild(x);
    z.hidden = false;
  }

  // ---------------------------------------------------------------- rendu 2D (repli)
  const couleurLien2D = (l) => window.S2BGraphe2D.couleurLien(l.couleur, opaciteLiens());
  const rayon2D = (n) => n.rayon * (n.genre === 'neurone' ? A().taille_neurones : 1);
  function creerGraphe2D() {
    const G = L.ForceGraph()(el)
      .backgroundColor(fondGraphe(etat.theme))
      .autoPauseRedraw(false)
      .nodeLabel(() => '')
      .nodeCanvasObject((n, ctx) => {
        const t = performance.now() / 1000;
        let k = 1 + 0.1 * Math.sin(t * 1.4 + (n.id.length % 7));
        // musique et danse aussi en 2D : chaque catégorie suit sa bande de notes et flotte à son rythme
        const au = etat.audio && etat.audio.actif ? etat.audio : null;
        let dx = 0, dy = 0, eclat = 0;
        if (au || etat.danse) {
          const b = bandeDe(n), m = au ? (b >= 0 ? au.bandes[b % au.bandes.length] : au.basse) : 0;
          if (au) { k *= 1 + m * 0.7 + au.coup * 0.25; eclat = m * 22 + au.coup * 14; }
          const ph = (b + 2) * 1.7, amp = (etat.danse ? 3 : 0) + m * 9;
          dx = Math.sin(t * 0.55 + ph) * amp; dy = Math.cos(t * 0.41 + ph * 1.3) * amp;
        }
        const dim = etat.recherche && n.genre === 'neurone' && !etat.recherche.has(n.id);
        ctx.save();
        ctx.globalAlpha = dim ? 0.15 : 1;
        ctx.shadowColor = n.couleur; ctx.shadowBlur = (etat.theme === 'sombre' ? 18 : 6) * A().taille_halo * (A().lueur_force / 1.1) + eclat;
        ctx.fillStyle = n.couleur;
        const taille = rayon2D(n);
        const forme = n.genre === 'neurone' ? A().forme_neurone : 'sphere';
        window.S2BGraphe2D.dessinerForme(ctx, n.x + dx, n.y + dy, taille * 1.3 * k, forme);
        if (n.nouveaux > 0) {
          ctx.fillStyle = ctx.shadowColor = couleurPastille(n);
          ctx.beginPath(); ctx.arc(n.x + taille * 1.2, n.y - taille * 1.2, Math.max(1.6, taille * 0.6), 0, 2 * Math.PI); ctx.fill();
        }
        ctx.restore();
      })
      .onRenderFramePost((ctx, zoom) => {  // noms en 2D : taille fixe à l'écran, jamais l'un sur l'autre
        if (!nomsDuGrapheRendus()) return;
        const pris = [], fs = 12 / zoom;
        ctx.save(); ctx.font = `600 ${fs}px Inter, system-ui, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
        const liste = [...etat.noeuds.values()].filter((n) => n.x != null && avecNom(n))
          .sort((a, b) => (b.genre === 'noyau') - (a.genre === 'noyau') || (b.genre !== 'neurone') - (a.genre !== 'neurone') || (b.fiches || b.docs || 0) - (a.fiches || a.docs || 0));
        for (const n of liste) {
          const t = String(n.titre || '').replace(/_/g, ' '), court = t.length > 30 ? `${t.slice(0, 29)}…` : t;
          const w = ctx.measureText(court).width, x = n.x, y = n.y - rayon2D(n) * 1.6 - 2 / zoom;
          const r = { x0: x - w / 2 - 3 / zoom, x1: x + w / 2 + 3 / zoom, y0: y - fs - 2 / zoom, y1: y + 2 / zoom };
          if (pris.some((p) => r.x0 < p.x1 && r.x1 > p.x0 && r.y0 < p.y1 && r.y1 > p.y0)) continue;
          pris.push(r);
          ctx.fillStyle = etat.theme === 'sombre' ? 'rgba(0,0,0,.65)' : 'rgba(255,255,255,.75)'; ctx.fillText(court, x + 0.8 / zoom, y + 0.8 / zoom);
          ctx.fillStyle = etat.theme === 'sombre' ? 'rgba(220,224,240,.95)' : 'rgba(25,28,40,.95)'; ctx.fillText(court, x, y);
        }
        ctx.restore();
      })
      .nodePointerAreaPaint((n, couleur, ctx) => { ctx.fillStyle = couleur; ctx.beginPath(); ctx.arc(n.x, n.y, rayon2D(n) * 1.8, 0, 2 * Math.PI); ctx.fill(); })
      .linkColor(couleurLien2D)
      .linkCurvature((l) => (l.genre === 'synapse' ? 0.25 : 0))
      .linkDirectionalParticles((l) => (l.genre === 'axone' ? 1 : 2))
      .linkDirectionalParticleColor((l) => l.couleur)
      .linkDirectionalParticleWidth(2)
      .onNodeClick(cliquer)
      .onNodeHover(survoler)
      .onEngineStop(() => { if (!etat.ajuste && !ficheOuverte() && !etat.veille2d) { etat.ajuste = true; G.zoomToFit(700, 60); } });
    G.d3Force('link').distance((l) => ({ tronc: 70, axone: 26, synapse: 46, feuille: 13 }[l.genre] || 40));
    return G;
  }

  // ---------------------------------------------------------------- interactions
  function voler(n) {  // s'approcher d'une fiche sans quitter le niveau où l'on est
    if (!etat.mode3d) { etat.graphe.centerAt(n.x, n.y, 900); etat.graphe.zoom(4, 900); return; }
    const G = etat.graphe, cam = G.camera(), cible = new L.THREE.Vector3(n.x || 0, n.y || 0, n.z || 0);
    const dir = cam.position.clone().sub(cible).normalize();
    if (!Number.isFinite(dir.x) || dir.lengthSq() === 0) dir.set(0, 0, 1);
    const d = etat.dans ? Math.max(30, (etat.distRef || 90) * 0.6) : 120;
    etat.volDepuis = performance.now();
    G.cameraPosition({ x: cible.x + dir.x * d, y: cible.y + dir.y * d, z: cible.z + dir.z * d }, cible, 1100);
    if (etat.dans) setTimeout(() => { retenirDistance(); }, 1200);  // la nouvelle distance devient la référence
  }
  function cliquer(n) {
    if (!n) return;
    window.dispatchEvent(new CustomEvent('s2b-clic-noeud', { detail: { id: n.id } }));  // l'œil cligne (TASK-041)
    etat.choisiId = n.id;  // reste allumé : on voit où on est
    if (n.genre === 'neurone' && !etat.dans && !(etat.donnees && etat.donnees.vueLobe) && n.categorie) {
      const reg = [...etat.noeuds.values()].find((x) => x.genre === 'region' && x.categorie === n.categorie);
      if (reg) {
        const id = n.id;
        ouvrirFiche(id);
        entrer({ type: 'region', id: reg.id, categorie: reg.categorie, titre: reg.titre, couleur: reg.couleur, noeud: reg });
        // une fois dans le système de la catégorie : on rejoint la fiche (elle reste ouverte)
        setTimeout(() => { const m = etat.noeuds.get(id); if (m && etat.dans) { etat.choisiId = id; voler(m); } }, etat.mode3d ? 3500 : 1800);
        return;
      }
    }
    if (n.genre === 'neurone') { voler(n); if (etat.donnees && etat.donnees.vueLobe) ouvrirDocument(etat.vue, n.id); else ouvrirFiche(n.id); }
    else if (n.genre === 'region') entrer({ type: 'region', id: n.id, categorie: n.categorie, titre: n.titre, couleur: n.couleur, noeud: n });
    else if (n.genre === 'sousregion') {  // comme un dossier du lobe : on entre dedans, le reste disparaît
      entrer({ type: 'sousregion', id: n.id, categorie: n.categorie, sousCategorie: n.sousCategorie, titre: n.titre, couleur: n.couleur, noeud: n });
    }
    else if (n.genre === 'dossier' && etat.donnees && etat.donnees.vueLobe) {
      entrer({ type: 'dossier', id: n.id, dossier: n.dossier, niveau: n.niveau || 1, titre: n.titre, couleur: n.couleur, noeud: n });
    }
    else if ((n.genre === 'lobe' || n.genre === 'dossier' || n.genre === 'lobedoc') && n.lobe && !(etat.donnees && etat.donnees.vueLobe)) {
      // un lobe (ou un de ses dossiers) se visite comme une catégorie : on entre dedans, Échap pour revenir
      const retour = etat.vue, dossier = n.genre === 'dossier' || n.genre === 'lobedoc' ? n.dossier : null;
      choisirVue(n.lobe, () => {
        etat.vueRetour = retour; majAriane(); majLegende();
        const d2 = dossier && etat.noeuds.get(`d:${dossier}`);
        if (d2) setTimeout(() => cliquer(d2), 900);
      });
    }
    else if (n.genre === 'lobe' || n.genre === 'dossier') {
      const sous = (x) => (n.genre === 'dossier' && etat.donnees && etat.donnees.vueLobe
        ? x.id === n.id || (x.chemin || '').startsWith(`${n.dossier}/`) || (x.dossier || '').startsWith(`${n.dossier}/`) : x.lobe === n.lobe);
      focaliser(new Set([...etat.noeuds.values()].filter(sous).map((x) => x.id)), n.titre || n.dossier || 'lobe');
      ajuster(1000, 70, sous, true);
      window.dispatchEvent(new CustomEvent('s2b-lobe', { detail: { lobe: n.lobe, dossier: n.dossier || null } }));
    }
    else if (etat.dans) sortir();
    else { focaliser(null); ajuster(1000, 90, null, true); basculerPanneau('panneau-evolution', true); }
  }
  // ---- plonger dans une région / ressortir
  function entrer(p) {
    if (etat.transition || !etat.donnees) return;
    const G = etat.graphe, n = p.noeud;
    etat.transition = true;
    focaliser(null);
    etat.pile = etat.pile || [];
    etat.pile.push({ dans: etat.dans, noeuds: etat.noeuds });  // Échap remonte d'un niveau à la fois
    etat.noeudsAvant = etat.pile[0].noeuds;  // positions du cerveau entier (vue gardée)
    const fini = () => {
      etat.dans = { type: p.type, id: p.id, categorie: p.categorie, sousCategorie: p.sousCategorie, dossier: p.dossier, niveau: p.niveau, titre: p.titre, couleur: p.couleur };
      etat.noeuds = new Map(); etat.objets.clear(); etat.ajuste = false; etat.distRef = null;
      document.body.classList.add('plongee-flash');
      setTimeout(() => document.body.classList.remove('plongee-flash'), 700);
      poserDonnees(construireDonnees(etat.donnees));
      majAriane(); majLegende();
      etat.dansDepuis = performance.now();
      etat.transition = false;
      // le nouveau petit cerveau naît au centre : la caméra s'y place, puis suit son expansion
      if (etat.mode3d) {
        const dir = G.camera().position.clone().normalize();
        if (!Number.isFinite(dir.x) || dir.lengthSq() === 0) dir.set(0, 0, 1);
        G.cameraPosition({ x: dir.x * 90, y: dir.y * 90, z: dir.z * 90 }, { x: 0, y: 0, z: 0 }, 0);
        setTimeout(() => ajuster(900, 70, null, true), 500);
        setTimeout(() => { if (etat.dans) ajuster(1200, 70, null, true); }, 2200);
      }
    };
    if (etat.mode3d && n && n.x != null) {
      const cam = G.camera(), dir = cam.position.clone().sub(new L.THREE.Vector3(n.x, n.y, n.z)).normalize();
      const dist = Math.max(14, (n.rayon || 4) * 3.2);
      G.cameraPosition({ x: n.x + dir.x * dist, y: n.y + dir.y * dist, z: n.z + dir.z * dist }, n, 650);
      document.body.classList.add('plongee-aspire');
      setTimeout(() => { document.body.classList.remove('plongee-aspire'); fini(); }, 640);
    } else fini();
  }
  function sortir() {
    if (!etat.dans || etat.transition) return;
    const avant = etat.dans;
    const haut = (etat.pile || []).pop() || { dans: null, noeuds: etat.noeudsAvant || new Map() };
    etat.dans = haut.dans; etat.distRef = null;
    etat.noeuds = haut.noeuds || new Map(); etat.objets.clear();
    if (!etat.dans) { etat.noeudsAvant = null; etat.pile = []; }
    focaliser(null);
    majAriane();
    document.body.classList.add('plongee-flash');
    setTimeout(() => document.body.classList.remove('plongee-flash'), 700);
    poserDonnees(construireDonnees(etat.donnees));
    majLegende();
    // la caméra recule depuis la région quittée jusqu'au cerveau entier
    const n = etat.noeuds.get(avant.id);
    if (etat.mode3d && n && n.x != null) {
      const G = etat.graphe, dir = G.camera().position.clone().normalize();
      G.cameraPosition({ x: n.x + dir.x * 30, y: n.y + dir.y * 30, z: n.z + dir.z * 30 }, n, 0);
    }
    setTimeout(() => ajuster(1100, 90, null, true), 60);
    if (etat.dans) { etat.dansDepuis = performance.now(); setTimeout(() => { if (etat.dans) retenirDistance(); }, 1300); }
  }
  // panneaux : une bande en haut dès qu'on a fait défiler, pour que le × ne recouvre jamais le texte
  document.addEventListener('scroll', (e) => {
    const p = e.target;
    if (p && p.classList && p.classList.contains('panneau')) p.classList.toggle('defile', p.scrollTop > 6);
  }, true);
  function majAriane() {
    const z = $('#ariane');
    document.body.classList.toggle('dans-region', !!etat.dans);
    const lobeVisite = etat.vueRetour && etat.donnees && etat.donnees.vueLobe;
    if (!etat.dans && lobeVisite) {
      const c = elt('button', 'ariane-racine', _t('Cerveau')); c.title = _t('Revenir au cerveau (Échap)'); c.addEventListener('click', revenirDuLobe);
      const pt = elt('i'); pt.style.background = etat.donnees.noyauCouleur || '#c9a227';
      const info = elt('button', 'ariane-ranger', _t('Infos du cerveau relié'));
      info.addEventListener('click', () => window.dispatchEvent(new CustomEvent('s2b-lobe', { detail: { lobe: etat.vue, dossier: null } })));
      const x = elt('button', 'ariane-x', '✕'); x.title = _t('Revenir au cerveau (Échap)'); x.addEventListener('click', revenirDuLobe);
      z.replaceChildren(c, elt('span', 'ariane-sep', '›'), pt, elt('b', '', etat.donnees.vueLobe.nom), info, x);
      z.hidden = false; return;
    }
    if (!etat.dans) { z.hidden = true; return; }
    const racine = elt('button', 'ariane-racine', etat.donnees && etat.donnees.vueLobe ? _t("Cerveau relié · {0}", etat.donnees.vueLobe.nom) : _t('Cerveau'));
    racine.title = _t('Ressortir (Échap, ou dézoome)');
    racine.addEventListener('click', () => { const k = (etat.pile || []).length; for (let j = 0; j < Math.max(1, k); j++) setTimeout(sortir, j * 30); });
    if (lobeVisite) {
      const c0 = elt('button', 'ariane-racine', _t('Cerveau')); c0.addEventListener('click', revenirDuLobe);
      z.replaceChildren(c0, elt('span', 'ariane-sep', '›'), racine);
    }
    const point = elt('i'); point.style.background = etat.dans.couleur;
    const ici = elt('b', '', etat.dans.titre);
    if (!lobeVisite) z.replaceChildren(racine);
    (etat.pile || []).forEach((niv, i) => {  // niveaux au-dessus : un clic y remonte
      if (!niv.dans) return;
      const b = elt('button', 'ariane-racine', niv.dans.titre);
      b.addEventListener('click', () => { const k = etat.pile.length - i; for (let j = 0; j < k; j++) setTimeout(sortir, j * 30); });  // pile[i].dans est rendu après k sorties
      z.append(elt('span', 'ariane-sep', '›'), b);
    });
    z.append(elt('span', 'ariane-sep', '›'), point, ici);
    if (etat.dans.type === 'region') {
      const nb = etat.donnees.neurones.filter((x) => x.categorie === etat.dans.categorie).length;
      const r = elt('button', 'ariane-ranger', _t('Sous-catégories'));
      r.title = nb >= 12 ? _t('Ranger cette catégorie en sous-catégories (l’IA propose, tu décides)') : _t('Il faut au moins 12 fiches pour ranger en sous-catégories');
      r.disabled = nb < 12;
      r.addEventListener('click', () => window.dispatchEvent(new CustomEvent('s2b-sous-categories', { detail: { categorie: etat.dans.categorie } })));
      z.appendChild(r);
    }
    if (etat.dans.type === 'region' || etat.dans.type === 'sousregion') {  // le monde de la catégorie (cuisine, gym, serveurs…)
      const mo = elt('button', 'ariane-ranger', _t('Atlas'));  // TASK-050 : un seul chemin (ciel › planète › blocs › bâtisse)
      mo.title = _t('Voir cette catégorie dans l’Atlas, puis descendre dans son monde');
      mo.addEventListener('click', () => { if (!window.S2BAtlas) return; const cat = etat.dans.categorie; window.S2BAtlas.ouvrir().then(() => window.S2BAtlas.aller(cat)); });
      z.appendChild(mo);
    }
    const x = elt('button', 'ariane-x', '✕'); x.title = _t('Ressortir (Échap)');
    x.addEventListener('click', sortir);
    z.appendChild(x);
    z.hidden = false;
  }
  function survoler(n) {
    if (n && etat.dehors) n = null;  // souris sur une fiche, un panneau ou une fenêtre : rien derrière ne réagit
    etat.survolId = n ? n.id : null;
    const b = $('#infobulle');
    el.style.cursor = n ? 'pointer' : '';
    if (!n) { b.hidden = true; b.classList.remove('apercu'); return; }
    b.replaceChildren();
    const neurone = n.genre === 'neurone';
    b.classList.toggle('apercu', neurone);
    if (neurone) {  // aperçu : image de la fiche, ou vignette aux couleurs de la région si elle n'en a pas
      const cadre = elt('div', 'apercu-image');
      cadre.style.setProperty('--c', couleurRegion(n.categorie));
      if (n.image) {
        const img = new Image();
        img.alt = '';
        img.onload = () => placerInfobulle();
        img.onerror = () => { img.remove(); cadre.appendChild(dessinType(n.type)); };
        img.src = `/api/image?chemin=${encodeURIComponent(n.image)}`;
        cadre.appendChild(img);
      } else {
        cadre.appendChild(dessinType(n.type));
      }
      b.appendChild(cadre);
    }
    b.appendChild(elt('div', 'apercu-titre', n.titre));
    const reg = neurone && etat.donnees.regions.find((r) => r.nom === n.categorie);
    const pluriel = (k, mot) => _tp(k, mot);
    const ETAGES = { a_essayer: _t('à essayer'), adopte: _t('adopté'), remplace: _t('remplacé') };
    const sous = neurone && n.etat ? _t("Boîte à outils IA · {0} · {1}", n.genreIa || _t('élément'), ETAGES[n.etat] || n.etat)
      : neurone ? `${reg ? reg.libelle : n.categorie} · ${n.type ? nomType(n.type) : _t('fiche')}`
      : n.genre === 'region' ? _t("{0}{1} · clic : entrer dedans", pluriel(n.fiches, 'fiche'), n.sous ? ` · ${pluriel(n.sous, 'sous-catégorie')}` : '')
      : n.genre === 'sousregion' ? _t("Sous-catégorie · {0}", pluriel(n.fiches, 'fiche'))
      : n.genre === 'lobe' ? _t("Cerveau relié · {0}{1} · clic : ouvrir", pluriel(n.docs, 'document'), n.present === false ? _t(' · dossier introuvable') : '')
      : n.genre === 'lobedoc' ? _t("Documents de « {0} » ({1}) · clic : entrer dedans", n.dossier, pluriel(n.docs, 'document'))
      : n.genre === 'dossier' ? `${n.chemin && n.chemin.includes('/') ? n.chemin : _t('Dossier du cerveau relié')} · ${pluriel(n.docs, 'document')}${etat.donnees && etat.donnees.vueLobe ? _t(' · clic : entrer dedans') : ''}`
      : etat.dans ? _t('Clic : ressortir') : _t('Clique pour voir l\'évolution');
    b.appendChild(elt('small', '', sous));
    if (n.nouveaux > 0) b.appendChild(elt('small', 'apercu-nouveau', _t('{0} nouveauté{1} non vue{2}', n.nouveaux, n.nouveaux > 1 ? 's' : '', n.nouveaux > 1 ? 's' : '')));
    if (neurone && n.alerte) b.appendChild(elt('small', 'apercu-nouveau', _t('⚠ Signes de consigne piégée : à lire avec méfiance')));
    if (neurone && n.resume) b.appendChild(elt('p', 'apercu-resume', n.resume));
    b.hidden = false; placerInfobulle();
  }
  const dessinType = (type) => { const e = elt('span', 'apercu-icone'); if (window.S2BIconeType) e.appendChild(window.S2BIconeType(type)); return e; };
  function placerInfobulle() {
    const b = $('#infobulle');
    if (b.hidden) return;
    b.style.left = Math.min(innerWidth - b.offsetWidth - 10, etat.souris.x + 16) + 'px';
    b.style.top = Math.min(innerHeight - b.offsetHeight - 10, etat.souris.y + 16) + 'px';
  }
  addEventListener('mousemove', (e) => { etat.souris = { x: e.clientX, y: e.clientY }; placerInfobulle(); });
  el.addEventListener('mouseleave', () => survoler(null));
  el.addEventListener('wheel', () => { if (ficheOuverte()) { basculerPanneau('panneau-fiche', false); etat.volDepuis = performance.now(); } }, { passive: true });
  // La bibliothèque du graphe continue de viser la dernière position connue de la souris pendant que le cerveau
  // tourne : sans ceci, des neurones « réagissent » sous une fiche ouverte. Quand la souris sort du graphe, on le dit.
  el.addEventListener('pointerleave', () => { etat.dehors = true; survoler(null); el.style.cursor = ''; });
  el.addEventListener('pointerenter', () => { etat.dehors = false; });
  addEventListener('pointermove', (e) => {  // une fenêtre ou un panneau passe par-dessus : l'aperçu ne reste pas collé
    if (!$('#infobulle').hidden && !el.contains(e.target)) { grand.survole = null; survoler(null); }
  }, { passive: true });

  const clavier = (p, o) => { if (window.S2BClavier) window.S2BClavier.panneau(p, o); };
  function basculerPanneau(id, ouvrir) {
    const p = document.getElementById(id);
    const o = ouvrir ?? !p.classList.contains('ouvert');
    if (o) {
      for (const autre of document.querySelectorAll('.panneau.ouvert')) {
        const memeCote = autre.classList.contains('droite') === p.classList.contains('droite');
        if (autre !== p && (memeCote || innerWidth < 1100)) {
          autre.classList.remove('ouvert'); autre.setAttribute('aria-hidden', 'true'); clavier(autre, false);
          if (autre.id === 'panneau-evolution') $('#btn-evolution').classList.remove('actif');
          if (autre.id === 'panneau-mutations') $('#btn-mutations').classList.remove('actif');
          document.querySelectorAll(`[data-panneau="${autre.id}"]`).forEach((b) => b.classList.remove('actif'));
        }
      }
    }
    p.classList.toggle('ouvert', o);
    p.setAttribute('aria-hidden', String(!o)); clavier(p, o);
    document.querySelectorAll(`[data-panneau="${id}"]`).forEach((b) => b.classList.toggle('actif', o));
    window.dispatchEvent(new CustomEvent('s2b-panneau', { detail: { id, ouvert: o } }));
    if (id === 'panneau-evolution') { $('#btn-evolution').classList.toggle('actif', o); if (o) chargerEvolution(); }
    if (id === 'panneau-mutations') { $('#btn-mutations').classList.toggle('actif', o); if (o) chargerMutations(); }
  }
  async function actionOuvert(action) {
    const o = etat.ouvert;
    if (!o) return;
    const url = o.genre === 'fiche' ? '/api/fiche/montrer' : `/api/lobes/${encodeURIComponent(o.lobe)}/${action}`;
    try {
      const r = await fetch(url, { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' },
        body: JSON.stringify({ chemin: o.chemin }) });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status);
      toast(action === 'ouvrir' ? _t('Fichier ouvert avec son programme habituel') : _t('Dossier ouvert dans l\'explorateur'));
    } catch (e) { toast(_t("Impossible : {0}", e.message)); }
  }
  $('#btn-dossier-fiche').addEventListener('click', () => actionOuvert('montrer'));
  $('#btn-ouvrir-document').addEventListener('click', () => actionOuvert('ouvrir'));
  $('#btn-copier-chemin').addEventListener('click', () => copierTexte(etat.ouvert && etat.ouvert.chemin_complet));
  async function copierTexte(t) {
    if (!t) return;
    try { await navigator.clipboard.writeText(t); toast(_t('Chemin copié')); }
    catch {  // presse-papiers refusé : sélection manuelle
      const z = document.createElement('textarea'); z.value = t; document.body.appendChild(z); z.select();
      try { document.execCommand('copy'); toast(_t('Chemin copié')); } catch { toast(t); } z.remove();
    }
  }
  document.querySelectorAll('[data-fermer]').forEach((b) => b.addEventListener('click', () => basculerPanneau(b.dataset.fermer, false)));
  addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (etat.focus && !document.querySelector('.panneau.ouvert') && $('#fenetre').hidden) { focaliser(null); ajuster(900, 90, null, true); return; }
      if (etat.dans && !document.querySelector('.panneau.ouvert') && $('#fenetre').hidden) { sortir(); return; }
      if (!etat.dans && etat.vueRetour && !document.querySelector('.panneau.ouvert') && $('#fenetre').hidden) { revenirDuLobe(); return; }
      const rienDOuvert = !document.querySelector('.panneau.ouvert, #panneau-fiche.ouvert') && $('#fenetre').hidden && !document.getElementById('ouverture')
        && !['atlas-ouvert', 'cerveau3d-ouvert', 'veille', 'recherche-ouverte', 'plein-ecran'].some((c) => document.body.classList.contains(c))
        && !(document.activeElement && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) && !e.defaultPrevented;  // la recherche se ferme d'abord
      if (rienDOuvert && window.S2BOuverture && window.S2BOuverture.loin) { window.S2BOuverture.loin(); return; }  // tout en haut : la présentation
      document.querySelectorAll('.panneau.ouvert').forEach((p) => basculerPanneau(p.id, false));
    }
  });

  // ---------------------------------------------------------------- fiche
  function retirerEntete(md, resume) {
    const lignes = md.replace(/^\s+/, '').split('\n');
    if (lignes[0] && lignes[0].startsWith('# ')) lignes.shift();
    while (lignes.length && !lignes[0].trim()) lignes.shift();
    if (lignes[0] && resume && lignes[0].replace(/^>\s?/, '').trim() === resume.trim()) lignes.shift();
    return lignes.join('\n');
  }
  function encadres(racine) {
    racine.querySelectorAll('blockquote').forEach((bq) => {
      const p = bq.querySelector('p');
      if (!p) return;
      const m = p.textContent.match(/^\[!(\w+)\]\s*([^\n]*)/);
      if (!m) return;
      const div = elt('div', `encadre ${m[1].toLowerCase()}`);
      div.appendChild(elt('strong', 'tete', m[2] || m[1]));
      const reste = p.textContent.split('\n').slice(1).join('\n').trim();
      if (reste) div.appendChild(elt('div', '', reste));
      [...bq.children].slice(1).forEach((c) => div.appendChild(c));
      bq.replaceWith(div);
    });
  }
  // Le type est écrit en français dans les fiches (recette, astuce…) : on l'affiche dans la langue de l'interface.
  function nomType(t) {
    const noms = { recette: _t('recette'), technique: _t('technique'), astuce: _t('astuce'), outil: _t('outil'),
      information: _t('information'), info: _t('information'), divertissement: _t('divertissement'), tutoriel: _t('tutoriel'),
      element_ia: _t('Outil IA') };
    return noms[t] || t;
  }

  // « budget%.jpg » n'est pas une adresse encodée : le nom tel quel, et la fiche s'ouvre toujours
  const nomImage = (src) => { try { return decodeURIComponent(src); } catch { return src; } };
  /** La fiche tarde : son titre et son résumé, déjà connus, tout de suite. Sans ça, toucher une fiche semblait ne rien faire. */
  function annoncerFiche(chemin) {
    const n = etat.donnees && !etat.donnees.vueLobe && (etat.donnees.neurones || []).find((x) => x.id === chemin); if (!n) return false;
    const point = elt('i'); point.style.background = couleurRegion(n.categorie);
    const region = etat.donnees.regions.find((r) => r.nom === n.categorie);
    $('#fiche-categorie').replaceChildren(point, region ? region.libelle : n.categorie);
    $('#fiche-titre').textContent = n.titre || chemin; $('#fiche-resume').textContent = n.resume || '';
    afficherSource({}); afficherLiees(null); if (window.S2BVersions) window.S2BVersions.afficher(null); if (window.S2BCorbeille) window.S2BCorbeille.afficher(null);
    $('#fiche-contenu').replaceChildren(elt('p', 'petit-texte fiche-attente', _t('Ouverture de la fiche…')));
    $('#btn-ouvrir-document').hidden = $('#btn-copier-chemin').hidden = true;
    etat.ouvert = null; $('#panneau-fiche').scrollTop = 0; basculerPanneau('panneau-fiche', true);
    return true;
  }
  async function ouvrirFiche(chemin, encoreValide = () => true) {
    let d, annoncee = false;
    const deja = etat.ouvert && etat.ouvert.genre === 'fiche' && etat.ouvert.chemin === chemin && $('#panneau-fiche').classList.contains('ouvert'), haut = $('#panneau-fiche').scrollTop;
    const attente = setTimeout(() => { if (!deja && encoreValide()) annoncee = annoncerFiche(chemin); }, 250);
    try { d = await api(`/api/fiche?chemin=${encodeURIComponent(chemin)}`); clearTimeout(attente); }
    catch {
      clearTimeout(attente); if (annoncee && encoreValide()) basculerPanneau('panneau-fiche', false);
      const T = window.S2BTelephone, seul = T && T.horsLigne();  // sans réseau, « introuvable » serait faux : elle est sur l'ordinateur
      if (encoreValide()) toast(seul ? _t('Pas de réseau, et cette fiche n’est pas copiée sur ce téléphone.') : _t('Fiche introuvable'), null, seul);
      return false;
    }
    if (!encoreValide()) return false;
    const e = d.entete || {};
    const cat = String(e.categorie || chemin.split('/')[0]);
    const puce = $('#fiche-categorie');
    puce.replaceChildren();
    const point = elt('i'); point.style.background = couleurRegion(cat);
    const region = etat.donnees && etat.donnees.regions.find((r) => r.nom === cat);
    puce.append(point, (region ? region.libelle : cat) + (e.type ? ` · ${nomType(e.type)}` : ''));
    $('#fiche-titre').textContent = e.titre || chemin;
    etat.ouvert = { genre: 'fiche', chemin };
    majChoixSous(cat, e.type === 'element_ia' ? null : String(e.sous_categorie || ''));
    $('#btn-ouvrir-document').hidden = true;
    $('#btn-copier-chemin').hidden = true;
    $('#fiche-resume').textContent = e.resume || '';
    afficherSource(e);
    const html = L.DOMPurify.sanitize(L.marked.parse(retirerEntete(d.markdown, e.resume)), {
      FORBID_TAGS: ['style', 'form', 'input', 'button', 'textarea', 'select', 'iframe', 'object', 'embed', 'svg', 'math'],
      FORBID_ATTR: ['style'],
    });
    const c = $('#fiche-contenu');
    c.innerHTML = html;
    const dossier = chemin.split('/').slice(0, -1).join('/');
    c.querySelectorAll('img').forEach((img) => {
      const src = img.getAttribute('src') || '';
      if (/^(https?:|data:|\/\/)/i.test(src)) { img.remove(); return; }
      img.src = `/api/image?chemin=${encodeURIComponent(`${dossier}/${nomImage(src)}`)}`;
      img.loading = 'lazy';
    });
    c.querySelectorAll('a[href]').forEach((a) => {
      if (/^https?:/i.test(a.getAttribute('href'))) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
      else a.removeAttribute('href');
    });
    encadres(c);
    afficherLiees(chemin);
    if (window.S2BVersions) window.S2BVersions.afficher(chemin, d);
    if (window.S2BCorbeille) window.S2BCorbeille.afficher(chemin, d);
    $('#panneau-fiche').scrollTop = deja ? haut : 0;  // remise à jour pendant la lecture : on garde sa place
    basculerPanneau('panneau-fiche', true);
    majNavResultats();
    return true;
  }

  // Fiches liées (TASK-120, née d'une mutation proposée) : les liens déjà calculés pour le graphe, lisibles au bas de la
  // fiche. Rien n'est écrit dans les fiches. Un lien faible (« code », « prompts » en commun) n'est pas montré.
  const LIEN_FORT = 4;
  function afficherLiees(chemin) {
    let z = $('#fiche-liees');
    if (!z) { z = elt('nav', 'fiche-liees'); z.id = 'fiche-liees'; $('#fiche-contenu').after(z); }
    z.replaceChildren(); z.hidden = true;
    const d = etat.donnees;
    if (!chemin || !d || !d.synapses || d.vueLobe) return;
    const id = (x) => (x && typeof x === 'object' ? x.id : x), parId = new Map(d.neurones.map((n) => [n.id, n]));
    const liees = d.synapses.filter((s) => s.poids >= LIEN_FORT && (id(s.source) === chemin || id(s.target) === chemin))
      .sort((a, b) => b.poids - a.poids)
      .map((s) => ({ n: parId.get(id(s.source) === chemin ? id(s.target) : id(s.source)), communs: s.communs || [] })).filter((x) => x.n);
    if (!liees.length) return;
    z.setAttribute('aria-label', _t('Fiches liées'));
    z.append(elt('h3', '', _t('Fiches liées')));
    liees.forEach(({ n, communs }) => {
      const b = elt('button', 'fiche-liee'); b.type = 'button';
      const point = elt('i'); point.style.background = couleurRegion(n.categorie);
      const texte = elt('span', 'fiche-liee-texte');
      texte.append(elt('b', '', n.titre));
      if (communs.length) texte.append(elt('small', '', _t('En commun : {0}', communs.slice(0, 4).join(', '))));
      b.append(point, texte);
      b.addEventListener('click', () => { const m = etat.noeuds && etat.noeuds.get(n.id); if (m) voler(m); ouvrirFiche(n.id); });
      z.append(b);
    });
    z.hidden = false;
  }

  // d'où vient la fiche (TASK-086) : le lien de la vidéo en clair, ou le fichier reçu (nom, durée, poids, date)
  function dureeTexte(s) {
    s = Math.round(+s || 0); if (s <= 0) return '';
    const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = s % 60;
    return h ? `${h} h ${String(m).padStart(2, '0')} min` : m ? `${m} min ${String(x).padStart(2, '0')} s` : `${x} s`;
  }
  function tailleTexte(n) {
    n = +n || 0; if (!n) return '';
    const u = [_t('o'), _t('Ko'), _t('Mo'), _t('Go')]; let i = 0; while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
    return `${i ? n.toFixed(1).replace(/\.0$/, '') : n} ${u[i]}`;
  }
  function afficherSource(e) {
    let z = $('#fiche-source');
    if (!z) { z = elt('div', 'fiche-source'); z.id = 'fiche-source'; $('#fiche-resume').after(z); }
    z.replaceChildren();
    const src = String(e.source || '');
    z.hidden = !src;
    if (!src) return;
    const details = [dureeTexte(e.duree_s), e.date_publication ? _t('publiée le {0}', e.date_publication) : '', tailleTexte(e.taille_octets)].filter(Boolean);
    if (/^https?:\/\//i.test(src)) {
      z.append(elt('span', 'fiche-source-genre', _t('Vidéo d’origine')));
      const a = elt('a', 'fiche-source-lien', src.replace(/^https?:\/\/(www\.)?/i, ''));
      a.href = src; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.title = src;
      z.append(a);
      if (e.auteur) details.unshift(String(e.auteur));
    } else {
      z.append(elt('span', 'fiche-source-genre', _t('Fichier')), elt('span', 'fiche-source-lien', src));
      if (e.date_ajout) details.push(_t('ajouté le {0}', e.date_ajout));
    }
    if (details.length) z.append(elt('span', 'fiche-source-details', details.join(' · ')));
  }

  // sous-catégorie de la fiche ouverte : une étiquette qu'on change ici (rien n'est déplacé)
  function majChoixSous(cat, actuelle) {
    const z = $('#fiche-sous-zone'), sel = $('#fiche-sous'), champ = $('#fiche-sous-nouvelle');
    champ.hidden = true; champ.value = '';
    if (actuelle == null || !etat.donnees || etat.donnees.vueLobe) { z.hidden = true; return; }
    const noms = [...new Set(etat.donnees.neurones.filter((n) => n.categorie === cat && n.sous_categorie).map((n) => n.sous_categorie))].sort();
    if (actuelle && !noms.includes(actuelle)) noms.push(actuelle);
    sel.replaceChildren(new Option(_t('Sans sous-catégorie'), ''), ...noms.map((n) => new Option(`↳ ${n}`, n)), new Option(_t('＋ Nouvelle…'), '__nouvelle'));
    sel.value = actuelle;
    sel.dataset.cat = cat; sel.dataset.avant = actuelle;
    z.hidden = false;
  }
  async function changerSous(valeur) {
    const sel = $('#fiche-sous');
    if (!etat.ouvert || etat.ouvert.genre !== 'fiche') return;
    try {
      const r = await fetch('/api/sous_categories/etiqueter', { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' },
        body: JSON.stringify({ chemin: etat.ouvert.chemin, sous: valeur }) });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status);
      const d = await r.json();
      toast(d.nouvelle ? _t("Rangée dans « {0} »", d.nouvelle) : _t('Sans sous-catégorie'));
      sel.dataset.avant = d.nouvelle;
      rafraichirBientot();
    } catch (e) { toast(_t("Impossible : {0}", e.message)); sel.value = sel.dataset.avant || ''; }
  }
  $('#fiche-sous').addEventListener('change', (e) => {
    const champ = $('#fiche-sous-nouvelle');
    if (e.target.value === '__nouvelle') { champ.hidden = false; champ.focus(); return; }
    champ.hidden = true; changerSous(e.target.value);
  });
  $('#fiche-sous-nouvelle').addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && e.target.value.trim()) { e.preventDefault(); changerSous(e.target.value.trim()); e.target.hidden = true; }
    if (e.key === 'Escape') { e.stopPropagation(); e.target.hidden = true; $('#fiche-sous').value = $('#fiche-sous').dataset.avant || ''; }
  });

  async function ouvrirDocument(lobe, chemin, encoreValide = () => true) {
    let d;
    try { d = await api(`/api/lobes/${encodeURIComponent(lobe)}/document?chemin=${encodeURIComponent(chemin)}`); }
    catch { if (encoreValide()) toast(_t('Document introuvable (déplacé ou supprimé ?)')); return false; }
    if (!encoreValide()) return false;
    const puce = $('#fiche-categorie');
    const point = elt('i'); point.style.background = d.couleur;
    // Le type est fourni par l'indexeur; les noms de lobe, titres et contenus restent tels quels.
    const types = { fichier: _t('fichier'), image: _t('image'), média: _t('média'), bureautique: _t('bureautique'),
      code: _t('code'), texte: _t('texte'), pdf: _t('pdf'), document: _t('document'), courriel: _t('courriel') };
    const type = Object.hasOwn(types, d.genre) ? types[d.genre] : d.genre;
    puce.replaceChildren(point, _t('Cerveau relié · {0} · {1}', d.lobe_nom, type));
    $('#fiche-titre').textContent = d.titre;
    $('#fiche-resume').textContent = d.chemin;
    etat.ouvert = { genre: 'document', lobe, chemin };
    afficherLiees(null); if (window.S2BVersions) window.S2BVersions.afficher(null); if (window.S2BCorbeille) window.S2BCorbeille.afficher(null);  // rien de la fiche d'avant ne reste
    $('#fiche-sous-zone').hidden = true;
    $('#btn-ouvrir-document').hidden = !d.ouvrable;
    $('#btn-copier-chemin').hidden = false;
    etat.ouvert.chemin_complet = d.chemin_complet;
    const c = $('#fiche-contenu');
    c.replaceChildren();
    if (d.extension === '.md') {
      c.innerHTML = L.DOMPurify.sanitize(L.marked.parse(d.texte.replace(/^---[\s\S]*?\n---\n/, '')), {
        FORBID_TAGS: ['style', 'form', 'input', 'button', 'textarea', 'select', 'iframe', 'object', 'embed', 'svg', 'math', 'img'], FORBID_ATTR: ['style'] });
      c.querySelectorAll('a[href]').forEach((a) => {
        if (/^https?:/i.test(a.getAttribute('href'))) { a.target = '_blank'; a.rel = 'noopener noreferrer'; } else a.removeAttribute('href');
      });
    } else if (d.texte) {
      d.texte.split(/\n\s*\n/).slice(0, 400).forEach((p) => c.appendChild(elt('p', 'texte-document', p)));
    } else {
      c.appendChild(elt('p', 'vide-liste', d.genre === 'image' ? _t('Image : clique sur « Ouvrir le fichier » pour la voir.')
        : _t('Aucun texte lisible dans ce document. Ouvre le fichier pour le consulter.')));
    }
    if (d.tronque) c.appendChild(elt('p', 'vide-liste', _t('(Début du document seulement : ouvre le fichier pour tout lire.)')));
    $('#panneau-fiche').scrollTop = 0;
    basculerPanneau('panneau-fiche', true);
    majNavResultats();
    return true;
  }

  // ---------------------------------------------------------------- évolution
  async function chargerEvolution() {
    let d;
    try { d = await api('/api/evolution'); } catch { return; }
    bilanEvolution(d);
    const ol = $('#ligne-du-temps'), tout = d.evenements.slice().reverse();
    ol.replaceChildren();
    const plus = elt('li', 'evol-suite'), bPlus = elt('button', 'bouton petit', _t('Voir la suite')); bPlus.type = 'button'; plus.append(bPlus);
    let vus = 0;
    const suite = () => { ajouterHistoire(ol, tout.slice(vus, vus += 60)); if (vus < tout.length) ol.append(plus); else plus.remove(); };
    bPlus.addEventListener('click', suite); suite();
  }
  // niveau et jalons (TASK-144) : calculés par le serveur à partir de ce que le cerveau contient
  const nombre = (n) => Number(n || 0).toLocaleString(S2B_LOCALE);
  function jauge(valeur, haut, nom) {  // depuis zéro : « 5 sur 10 » se lit comme une barre à moitié pleine
    const b = elt('div', 'evol-jauge'), i = elt('i'); i.style.width = `${valeur ? Math.max(2, Math.min(100, Math.round(100 * valeur / Math.max(1, haut)))) : 0}%`;
    b.setAttribute('role', 'progressbar'); b.setAttribute('aria-label', nom); b.setAttribute('aria-valuemin', '0'); b.setAttribute('aria-valuemax', String(haut)); b.setAttribute('aria-valuenow', String(Math.min(valeur, haut)));
    b.append(i); return b;
  }
  function bilanEvolution(d) {
    const z = $('#evolution-bilan'), s = d.stade; z.replaceChildren(); z.hidden = !s; if (!s) return;
    const n = elt('div', 'evol-niveau');
    n.append(elt('span', 'evol-rang', _t('Niveau {0}', s.niveau)), elt('b', '', s.nom), jauge(s.fiches, s.prochain_seuil, _t('Vers le prochain niveau')),
      elt('small', '', s.prochain_nom && s.prochain_nom !== s.nom ? _t('{0} fiches. Prochain niveau à {1} : {2}.', nombre(s.fiches), nombre(s.prochain_seuil), s.prochain_nom)
        : _t('{0} fiches. Prochain niveau à {1}.', nombre(s.fiches), nombre(s.prochain_seuil))));
    const part = (j) => (j.prochain && j.valeur ? j.valeur / j.prochain : -1), l = d.jalons || [];
    const proche = l.filter((j) => part(j) >= 0.5).sort((a, b) => part(b) - part(a))[0];
    const ul = elt('ul', 'evol-jalons');
    for (const j of l) {
      const li = elt('li', j === proche ? 'proche' : ''), tete = elt('div', 'evol-tete');
      tete.append(elt('b', '', j.titre), elt('span', '', j.prochain ? _t('{0} sur {1}', nombre(j.valeur), nombre(j.prochain)) : _t('Complet')));
      const pas = elt('div', 'evol-paliers'); pas.setAttribute('aria-hidden', 'true');
      j.paliers.forEach((p, i) => pas.append(elt('i', i < j.atteints ? 'fait' : '')));
      li.append(tete, jauge(j.valeur, j.prochain || j.valeur, j.titre), elt('p', '', j.quoi), pas);
      if (j === proche) li.append(elt('em', '', _t('Le plus proche')));
      ul.append(li);
    }
    z.append(n, elt('h2', 'evol-titre', _t('Jalons')), ul);
  }
  function ajouterHistoire(ol, liste) {
    for (const e of liste) {
      const li = elt('li', e.type);
      if (e.categorie) li.style.setProperty('--c', couleurRegion(e.categorie));
      li.append(elt('span', 'quoi', e.texte || e.type), elt('span', 'date', dateFr(e.date)));
      if (e.type === 'neurone' && e.chemin && etat.noeuds.has(e.chemin)) {
        li.dataset.chemin = e.chemin;
        li.addEventListener('click', () => { const n = etat.noeuds.get(e.chemin); if (n) voler(n); ouvrirFiche(e.chemin); });
      }
      ol.appendChild(li);
    }
  }

  // ---------------------------------------------------------------- statut, légende
  function afficherStatut(d) {
    majFonds();  // couleurs des régions connues : le fond s'y accorde
    const s = d.stade;
    $('#stade').textContent = d.vueLobe ? s.nom : _t("Niveau {0} · {1}", s.niveau, s.nom);
    const c = $('#compteurs');
    c.replaceChildren();
    const ajout = (n, mot) => { c.append(elt('b', '', String(n)), ` ${_tm(n, mot)}`); };
    if (d.vueLobe) {
      ajout(d.total, 'document'); c.append(' · ');
      ajout(d.regions.filter((r) => r.nom !== '(racine)').length, 'dossier');
      c.append(' · '); ajout(d.dossiersTotal || 0, 'sous-dossier');
      c.append(document.createElement('br'), d.affiches < d.total ? _t("Les {0} documents les plus récents sont affichés", d.affiches) : _t('Lu sur place, jamais modifié'));
    } else {
      ajout(d.neurones.length, 'neurone'); c.append(' · ');
      ajout(d.regions.length, 'région'); c.append(' · ');
      ajout(d.synapses.length, 'synapse');
      c.append(document.createElement('br'), _t("Prochain niveau à {0} fiches", nombre(s.prochain_seuil)));
    }
    const frac = s.prochain_seuil ? s.fiches / s.prochain_seuil : 1;
    $('#barre-progression').style.width = `${Math.round(Math.max(0.03, Math.min(1, frac)) * 100)}%`;

    majLegende(d);
    $('#vide').hidden = d.neurones.length > 0 || (d.lobes || []).length > 0;
  }
  // Légende (en bas à gauche) : elle suit le niveau où l'on est. Dans une catégorie : ses sous-catégories (ou ses
  // fiches); dans une sous-catégorie : ses fiches; dans un dossier de lobe : ses sous-dossiers et documents.
  function majLegende(d0) {
    const d = d0 || etat.donnees; if (!d) return;
    const ul = $('#legende');
    ul.replaceChildren();
    if (etat.dans) {
      const haut = (etat.pile || []).length ? etat.pile[etat.pile.length - 1].dans : null;
      const retour = elt('li', 'legende-retour');
      retour.append(elt('span', 'fleche', '↑'), elt('span', '', haut ? haut.titre : (d.vueLobe ? _t("Cerveau relié · {0}", d.vueLobe.nom) : _t('Tout le cerveau'))));
      retour.title = _t('Remonter d’un niveau (Échap)'); retour.addEventListener('click', sortir);
      ul.appendChild(retour);
      const ici = elt('li', 'legende-ici');
      const pi = elt('span', 'point'); pi.style.background = etat.dans.couleur || '#9b7bff'; pi.style.boxShadow = `0 0 8px ${etat.dans.couleur || '#9b7bff'}`;
      ici.append(pi, elt('b', '', etat.dans.titre));
      ul.appendChild(ici);
      const noeuds = [...etat.noeuds.values()];
      const groupes = noeuds.filter((n) => n.genre === 'sousregion' || n.genre === 'dossier').sort((a, b) => (b.fiches || b.docs || 0) - (a.fiches || a.docs || 0));
      // les fiches déjà rangées dans une sous-catégorie affichée sont dedans : on liste seulement les autres
      const fiches = noeuds.filter((n) => n.genre === 'neurone' && !(groupes.length && n.sousCategorie && groupes.some((g) => g.sousCategorie === n.sousCategorie)));
      const ligne = (n, nb, cls) => {
        const li = elt('li', cls || '');
        const c = n.couleur || couleurRegion(n.categorie);
        const p = elt('span', 'point'); p.style.background = c; p.style.boxShadow = `0 0 8px ${c}`;
        li.append(p, elt('span', '', n.titre), elt('span', 'nb', nb == null ? '' : String(nb)));
        li.addEventListener('click', () => cliquer(n));
        li.addEventListener('mouseenter', () => { etat.survolId = n.id; });
        li.addEventListener('mouseleave', () => { if (etat.survolId === n.id) etat.survolId = null; });
        return li;
      };
      groupes.forEach((n) => ul.appendChild(ligne(n, n.fiches || n.docs)));
      const max = groupes.length ? 12 : 30;
      fiches.slice(0, max).forEach((n) => ul.appendChild(ligne(n, null, 'legende-fiche')));
      if (groupes.length && fiches.length) ul.insertBefore(elt('li', 'legende-plus', _t('Sans sous-catégorie :')), ul.children[2 + groupes.length]);
      if (fiches.length > max) ul.appendChild(elt('li', 'legende-plus', _t("+ {0} autre{1} fiche{2}", fiches.length - max, fiches.length - max > 1 ? 's' : '', fiches.length - max > 1 ? 's' : '')));
      return;
    }
    if (d.vueLobe && etat.vueRetour) {
      const retour = elt('li', 'legende-retour');
      retour.append(elt('span', 'fleche', '↑'), elt('span', '', _t('Tout le cerveau')));
      retour.title = _t('Revenir au cerveau (Échap)'); retour.addEventListener('click', revenirDuLobe);
      ul.appendChild(retour);
    }
    for (const r of d.regions) {
      const li = elt('li');
      const cr = couleurRegion(r.nom);
      const p = elt('span', 'point'); p.style.background = cr; p.style.boxShadow = `0 0 8px ${cr}`;
      li.append(p, elt('span', '', r.libelle), elt('span', 'nb', String(r.fiches)));
      li.addEventListener('click', () => {
        if (etat.dans) entrer({ type: 'region', id: r.id, categorie: r.nom, titre: r.libelle, couleur: couleurRegion(r.nom) });
        else cliquer(etat.noeuds.get(r.id));
      });
      ul.appendChild(li);
    }
    for (const l of d.lobes || []) {
      const li = elt('li', 'lobe');
      const cl = couleurLobe(l);
      const p = elt('span', 'point'); p.style.background = cl; p.style.boxShadow = `0 0 8px ${cl}`;
      li.append(p, elt('span', '', l.nom), elt('span', 'nb', String(l.docs)));
      li.title = _t('Cerveau relié');
      li.addEventListener('click', () => cliquer(etat.noeuds.get(`lobe:${l.id}`)));
      ul.appendChild(li);
    }
  }

  // ---------------------------------------------------------------- recherche
  let jetonRecherche = 0;  // seule la dernière demande a le droit d'afficher quelque chose
  // Entrée (ou la loupe du clavier) demande d'ouvrir les résultats. Sur un téléphone, le clavier confirme le mot APRÈS la
  // touche : la recherche repartait, annulait la première, et rien ne s'ouvrait (TASK-142). La demande suit donc le mot.
  let entree = null;
  function conclure(q) {
    if (entree === null || entree !== q) return;
    entree = null;
    const l = etat.resultats || [];
    if (l.length === 1) ouvrirResultat(l[0]);
    else if (l.length > 1) ouvrirListe();
    else toast(_t('Aucun résultat pour « {0} ».', q));
  }
  async function rechercher(q) {
    q = q.trim(); const moi = ++jetonRecherche;
    const liste = $('#resultats-recherche');
    if (!q) { etat.recherche = null; etat.resultats = []; $('#compteur-recherche').textContent = ''; liste.hidden = true; return; }
    try {
      const r = await api(`/api/chercher?q=${encodeURIComponent(q)}&n=50`);
      if (moi !== jetonRecherche) return false;
      const docs = r.lobes || [];
      etat.recherche = etat.donnees && etat.donnees.vueLobe
        ? new Set(docs.filter((x) => x.lobe === etat.vue && (!x.moins || docs.every((y) => y.moins))).map((x) => x.chemin))
        : new Set((r.resultats.some((x) => !x.moins) ? r.resultats.filter((x) => !x.moins) : r.resultats).map((x) => x.chemin));
      const n = [...r.resultats, ...docs].filter((x) => !x.moins).length || r.resultats.length + docs.length;
      const exacts = [...r.resultats, ...docs].some((x) => !x.moins);
      $('#compteur-recherche').textContent = !n ? _t('aucun résultat') : exacts ? _t("{0} trouvé{1}", n, n > 1 ? 's' : '') : n > 1 ? _t('{0} suggestions', n) : _t('1 suggestion');
      // les fiches un peu moins proches (TASK-122) toujours à la fin, dans un groupe à part
      const ensemble = [...r.resultats.map((x) => ({ ...x, genre: 'fiche' })), ...docs.map((x) => ({ ...x, genre: 'document', type: x.genre }))];
      etat.resultats = [...ensemble.filter((x) => !x.moins), ...ensemble.filter((x) => x.moins)];
      etat.requete = q;
      afficherResultats();
      if ($('#panneau-resultats').classList.contains('ouvert')) remplirListe();
      conclure(q);
      return true;
    } catch {
      if (moi !== jetonRecherche) return false;
      // l'ordinateur ne répond pas : on cherche au moins dans ce que la page a déjà, les titres et les résumés
      const plat = (x) => String(x || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), mots = plat(q).split(/\s+/).filter(Boolean);
      const locaux = etat.donnees && !etat.donnees.vueLobe ? (etat.donnees.neurones || []).filter((n) => { const t = plat(`${n.titre} ${n.resume} ${n.sous_categorie}`); return mots.every((m) => t.includes(m)); }) : [];
      if (!locaux.length) {
        oublierResultats(); $('#compteur-recherche').textContent = _t('recherche impossible : réessaie');
        if (entree === q) { entree = null; toast(_t('La recherche ne répond pas : ton ordinateur est injoignable.'), null, true); }
        return false;
      }
      etat.resultats = locaux.slice(0, 50).map((n) => ({ chemin: n.id, categorie: n.categorie, resume: n.resume, extrait: n.resume, genre: 'fiche' }));
      etat.recherche = new Set(etat.resultats.map((x) => x.chemin)); etat.requete = q;
      $('#compteur-recherche').textContent = _t('{0} dans les titres', etat.resultats.length);
      afficherResultats(); if ($('#panneau-resultats').classList.contains('ouvert')) remplirListe();
      conclure(q);
      return true;
    }
  }
  function oublierResultats() { etat.recherche = null; etat.resultats = []; etat.requete = ''; $('#compteur-recherche').textContent = ''; $('#resultats-recherche').hidden = true; }
  const chercher = anti(rechercher, 220);
  function ouvrirResultat(x) {
    $('#resultats-recherche').hidden = true;
    if (x.genre === 'fiche') { const n = etat.noeuds.get(x.chemin); if (n) voler(n); ouvrirFiche(x.chemin); }
    else ouvrirDocument(x.lobe, x.chemin);
  }
  const titreMoins = (forts) => (forts ? _t('Autres résultats') : _t('Aucun résultat exact. Suggestions :'));
  function afficherResultats() {
    const liste = $('#resultats-recherche');
    liste.replaceChildren();
    const forts = etat.resultats.filter((x) => !x.moins), moins = etat.resultats.filter((x) => x.moins);
    const montres = [...forts.slice(0, 12), ...moins.slice(0, forts.length ? 4 : 8)];
    for (const x of montres) {
      if (x.moins && x === moins[0]) liste.appendChild(elt('li', 'titre-moins', titreMoins(forts.length)));
      const li = elt('li', x.moins ? 'moins' : '');
      const etiquette = elt('span', 'source-resultat', x.genre === 'fiche' ? _t('Fiche vidéo') : _t("Cerveau relié · {0}", x.lobe_nom));
      etiquette.style.setProperty('--c', x.genre === 'fiche' ? couleurRegion(x.categorie) : x.couleur);
      const titre = elt('b', '', titreResultat(x));
      // la vue montre un cerveau relié : le graphe ne connaît pas les fiches, leur vrai titre vient d'elles
      if (x.genre === 'fiche' && !etat.noeuds.has(x.chemin)) apercuFiche(x.chemin).then((a) => { if (a.titre) titre.textContent = a.titre; });
      li.append(etiquette, titre);
      if (x.extrait) li.appendChild(elt('small', '', x.extrait.replace(/[\[\]]/g, '')));
      li.addEventListener('mousedown', (e) => { e.preventDefault(); ouvrirResultat(x); });
      liste.appendChild(li);
    }
    if (etat.resultats.length > 1) {  // tous les résultats côte à côte, avec image, à droite
      const tout = elt('li', 'voir-tout');
      tout.append(elt('b', '', _t("Voir les {0} résultats en aperçu", etat.resultats.length)), elt('small', '', _t('Entrée')));
      tout.addEventListener('mousedown', (e) => { e.preventDefault(); ouvrirListe(); });
      liste.appendChild(tout);
    }
    liste.hidden = !etat.resultats.length || document.activeElement !== $('#recherche');
  }
  const champ = $('#recherche');
  champ.addEventListener('input', () => { if (champ.value.trim() !== entree) entree = null; jetonRecherche += 1; if (champ.value.trim() !== etat.requete) oublierResultats(); chercher(champ.value); });
  champ.addEventListener('focus', () => { if (etat.resultats && etat.resultats.length) $('#resultats-recherche').hidden = false; });
  champ.addEventListener('blur', () => setTimeout(() => { $('#resultats-recherche').hidden = true; }, 150));
  champ.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { champ.value = ''; chercher(''); }
    if ((e.key === 'Enter' || e.keyCode === 13) && !e.isComposing && champ.value.trim()) { entree = champ.value.trim(); rechercher(champ.value); }
  });
  $('#compteur-recherche').addEventListener('mousedown', (e) => {  // « 11 trouvés » : cliquer montre la liste
    if (!(etat.resultats || []).length) return;
    e.preventDefault(); ouvrirListe();
  });

  // ---------------------------------------------------------------- résultats en aperçu
  // La liste reste « figée » sur la recherche qui l'a ouverte : on va d'une fiche à l'autre (‹ ›) et on y revient.
  const apercus = new Map();  // chemin -> promesse {titre, image}
  const panneauListe = $('#panneau-resultats');
  const observateur = 'IntersectionObserver' in window
    ? new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { observateur.unobserve(e.target); garnirCarte(e.target); } }),
      { root: panneauListe, rootMargin: '200px' })
    : null;
  function apercuFiche(chemin) {
    if (!apercus.has(chemin)) {
      apercus.set(chemin, api(`/api/fiche?chemin=${encodeURIComponent(chemin)}`).then((d) => {
        const m = (d.markdown || '').match(/!\[[^\]]*\]\(([^)\s]+)/);
        const src = m && !/^(https?:|data:|\/\/)/i.test(m[1]) ? m[1] : null;
        const dossier = chemin.split('/').slice(0, -1).join('/');
        return { titre: (d.entete || {}).titre,
          image: src ? `/api/image?chemin=${encodeURIComponent(`${dossier}/${nomImage(src)}`)}` : null };
      }).catch(() => ({})));
    }
    return apercus.get(chemin);
  }
  async function garnirCarte(li) {
    const x = li._x;
    if (x.genre !== 'fiche') return;
    const a = await apercuFiche(x.chemin);
    if (a.titre) li.querySelector('b').textContent = a.titre;
    if (a.image) {
      const img = new Image(); img.alt = ''; img.decoding = 'async';
      img.onload = () => img.classList.add('charge');
      img.src = a.image;
      li.querySelector('.vignette').replaceChildren(img);
    }
  }
  function titreResultat(x) {
    if (x.genre !== 'fiche') return x.titre;
    const n = etat.noeuds.get(x.chemin);
    return (n && n.titre) || x.chemin.split('/').pop().replace(/\.md$/i, '').replace(/[_-]+/g, ' ');
  }
  function ouvrirListe() {
    etat.liste = { requete: etat.requete, items: etat.resultats.slice(), i: -1 };
    $('#resultats-recherche').hidden = true;
    champ.blur();
    remplirListe();
    basculerPanneau('panneau-resultats', true);
    panneauListe.scrollTop = 0;
  }
  function remplirListe() {
    if (panneauListe.classList.contains('ouvert') && etat.requete !== (etat.liste || {}).requete)
      etat.liste = { requete: etat.requete, items: etat.resultats.slice(), i: -1 };  // nouvelle recherche, liste à jour
    const L2 = etat.liste; if (!L2) return;
    const n = L2.items.length;
    $('#resultats-titre').textContent = `« ${L2.requete} »`;
    const nMoins = L2.items.filter((x) => x.moins).length, forts = n - nMoins;
    $('#resultats-compte').textContent = !n ? _t('Aucun résultat') : [forts ? _t("{0} résultat{1}", forts, forts > 1 ? 's' : '') : '', nMoins ? _t('{0} autres résultats', nMoins) : ''].filter(Boolean).join(' · ');
    const ul = $('#liste-resultats');
    ul.replaceChildren();
    L2.items.forEach((x, i) => {
      if (x.moins && i === forts) ul.appendChild(elt('li', 'titre-moins', titreMoins(forts)));
      const li = elt('li', 'carte-resultat' + (x.moins ? ' moins' : '') + (i === L2.i ? ' courante' : ''));
      li.tabIndex = 0; li._x = x;
      const c = x.genre === 'fiche' ? couleurRegion(x.categorie) : x.couleur;
      li.style.setProperty('--c', c);
      const region = x.genre === 'fiche' && etat.donnees && (etat.donnees.regions || []).find((r) => r.nom === x.categorie);
      const vignette = elt('div', 'vignette', x.genre === 'fiche' ? '' : (x.chemin.split('.').pop() || '').toUpperCase().slice(0, 4));
      const texte = elt('div', 'texte');
      texte.append(elt('span', 'source-resultat', x.genre === 'fiche' ? (region ? region.libelle : (x.categorie || _t('Fiche vidéo'))) : _t("Cerveau relié · {0}", x.lobe_nom)),
        elt('b', '', titreResultat(x)));
      const extrait = (x.extrait || x.resume || '').replace(/[\[\]]/g, '').replace(/(^|\s)[>#*_]+(?=\s)/g, ' ').replace(/\s+/g, ' ').trim();
      if (extrait) texte.appendChild(elt('small', '', extrait));
      li.append(vignette, texte);
      li.addEventListener('click', () => choisirDansListe(i));
      li.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choisirDansListe(i); } });
      ul.appendChild(li);
      if (observateur) observateur.observe(li); else garnirCarte(li);
    });
  }
  function choisirDansListe(i) {
    const L2 = etat.liste; if (!L2 || !L2.items[i]) return;
    L2.i = i;
    ouvrirResultat(L2.items[i]);
  }
  function majNavResultats() {  // appelée à chaque fiche ouverte : « 3 / 11 » si elle fait partie de la liste
    const L2 = etat.liste, o = etat.ouvert, nav = $('#nav-resultats');
    const i = L2 && o ? L2.items.findIndex((x) => x.chemin === o.chemin && (x.genre === 'fiche' ? o.genre === 'fiche' : x.lobe === o.lobe)) : -1;
    nav.hidden = i < 0;
    if (i < 0) return;
    L2.i = i;
    $('#nav-liste').lastChild.textContent = _t(" Les {0} résultats", L2.items.length);
    $('#nav-position').textContent = `${i + 1} / ${L2.items.length}`;
    $('#nav-prec').disabled = i === 0;
    $('#nav-suiv').disabled = i === L2.items.length - 1;
  }
  function revenirListe() {
    if (!etat.liste) return;
    remplirListe();
    basculerPanneau('panneau-resultats', true);
    const cur = $('#liste-resultats').querySelectorAll('.carte-resultat')[etat.liste.i];
    if (cur) cur.scrollIntoView({ block: 'center' });
  }
  /** La fiche est à la corbeille (TASK-153) : elle quitte la liste des résultats, et l'on revient là d'où on l'avait ouverte. */
  async function fichePartie(chemin) {
    const L2 = etat.liste, i = L2 ? L2.items.findIndex((x) => x.genre === 'fiche' && x.chemin === chemin) : -1, liste = i >= 0 && !$('#nav-resultats').hidden;
    if (i >= 0) { L2.items.splice(i, 1); L2.i = Math.max(0, Math.min(i, L2.items.length - 1)); if (!L2.items.length) etat.liste = null; }
    etat.ouvert = null;
    try { await rafraichir(); } catch { rafraichirBientot(); }  // d'abord le cerveau : la galerie où l'on revient ne la montre plus
    const retour = $('#panneau-fiche > .ecrin-retour');
    if (!liste && retour && !retour.hidden) { retour.click(); return; }
    basculerPanneau('panneau-fiche', false);
    if (liste && etat.liste) revenirListe();
  }
  $('#nav-liste').addEventListener('click', revenirListe);
  $('#nav-prec').addEventListener('click', () => choisirDansListe(etat.liste.i - 1));
  $('#nav-suiv').addEventListener('click', () => choisirDansListe(etat.liste.i + 1));
  addEventListener('keydown', (e) => {  // ← → passent d'un résultat à l'autre quand une fiche de la liste est ouverte
    if ($('#nav-resultats').hidden || !$('#panneau-fiche').classList.contains('ouvert')) return;
    if (e.target.closest && e.target.closest('input, textarea, select, [contenteditable]')) return;
    if (e.key === 'ArrowLeft' && etat.liste.i > 0) choisirDansListe(etat.liste.i - 1);
    if (e.key === 'ArrowRight' && etat.liste.i < etat.liste.items.length - 1) choisirDansListe(etat.liste.i + 1);
  });

  // ---------------------------------------------------------------- thème
  function appliquerTheme(t) {
    etat.theme = t; sauverTheme(t);
    document.documentElement.dataset.theme = t;
    document.documentElement.style.setProperty('--fond', fond(t));
    majFonds();
    const G = etat.graphe;
    if (!G) return;
    G.backgroundColor(fondGraphe(t));
    if (etat.mode3d) {
      if (etat.bloom) etat.bloom.enabled = t === 'sombre';
      G.scene().background = fondScene(t);
      G.linkOpacity(opaciteLiens());
      etat.objets.clear();
      G.nodeThreeObject(objetNoeud);
      if (grand.actif) construireGrand(G.graphData());
      decorScene();
    }
  }
  window.addEventListener('s2b-figure', () => decorScene());  // couleur, vitesse ou densité de la figure changée
  $('#btn-theme').addEventListener('click', () => appliquerTheme(etat.theme === 'sombre' ? 'clair' : 'sombre'));
  // TASK-089 (OWNER : « un bouton en haut à droite pour mettre en plein écran ») : toute l'appli en plein écran,
  // sans la barre d'adresse ni la barre des tâches; le même bouton ou Échap en ressort
  (() => {
    const b = $('#btn-plein'), d = document.documentElement;
    if (!b) return;
    if (!d.requestFullscreen || document.fullscreenEnabled === false) { b.hidden = true; return; }
    const maj = () => {
      const on = !!document.fullscreenElement;
      b.classList.toggle('actif', on); b.setAttribute('aria-pressed', String(on));
      const txt = on ? _t('Quitter le plein écran') : _t('Plein écran');
      b.setAttribute('aria-label', txt); b.title = on ? txt : _t("Plein écran : cacher la barre d'adresse et la barre des tâches");
    };
    b.addEventListener('click', () => {
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      else d.requestFullscreen({ navigationUI: 'hide' }).catch(() => {});
    });
    document.addEventListener('fullscreenchange', maj);
    maj();
  })();
  $('#btn-evolution').addEventListener('click', () => basculerPanneau('panneau-evolution'));
  $('#btn-2d3d').textContent = etat.mode3d ? '3D' : '2D';
  $('#btn-2d3d').title = etat.mode3d ? _t('Vue en 3D — clic pour passer en 2D (plus léger)') : _t('Vue en 2D — clic pour passer en 3D');
  $('#btn-2d3d').addEventListener('click', basculer2D3D);
  $('#btn-noms').addEventListener('click', () => { choisirNoms(!etat.noms); toast(etat.noms ? _t('Noms : affichés') : _t('Noms : cachés')); });

  // ---- recherche : une bulle à droite (🔍 ou la touche /), la barre du haut garde la place pour les icônes
  function ouvrirRecherche(ouvrir) {
    const o = ouvrir == null ? !document.body.classList.contains('recherche-ouverte') : !!ouvrir;
    document.body.classList.toggle('recherche-ouverte', o);
    $('#btn-chercher').setAttribute('aria-expanded', String(o));
    if (o) $('#recherche').focus();  // tout de suite : 30 ms plus tard, qui tape vite perdait sa première lettre
  }
  $('#btn-chercher').addEventListener('click', () => ouvrirRecherche());
  // téléphone (TASK-143) : la recherche devant, au pouce, sans passer par le menu ☰. telephone.css la montre seulement sur un petit écran.
  const devant = elt('button', 'chercher-devant'); devant.type = 'button'; devant.id = 'chercher-devant';
  const loupe = $('#btn-chercher svg'); if (loupe) devant.append(loupe.cloneNode(true));
  devant.append(elt('span', '', _t('Chercher dans ton cerveau')));
  devant.addEventListener('click', () => ouvrirRecherche(true));
  document.body.append(devant);
  $('#recherche').addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('#recherche').value) { ouvrirRecherche(false); e.preventDefault(); e.target.blur(); } });
  $('#recherche').addEventListener('blur', () => setTimeout(() => {
    if (!$('#recherche').value && document.activeElement !== $('#recherche')) ouvrirRecherche(false);
  }, 200));
  addEventListener('keydown', (e) => {
    const t = e.target, tape = t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
    if (e.key === '/' && !tape && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); ouvrirRecherche(true); }
  });

  // ---- effets lumineux : complets ou légers, d'un clic
  const majEffets = () => { const b = $('#btn-effets'); b.setAttribute('aria-pressed', String(etat.effets === 'complet')); b.title = etat.effets === 'complet' ? _t('Effets complets (clic : légers, plus rapide)') : _t('Effets légers (clic : complets, plus beau)'); };
  $('#btn-effets').addEventListener('click', () => { choisirEffets(etat.effets === 'complet' ? 'leger' : 'complet'); majEffets(); toast(etat.effets === 'complet' ? _t('Effets complets') : _t('Effets légers')); });
  majEffets();

  // ---- lumière : un petit curseur sous le bouton
  const popLumiere = elt('div', 'pop-lumiere'); popLumiere.hidden = true;
  const curseurL = document.createElement('input'); curseurL.type = 'range'; curseurL.min = '0.3'; curseurL.max = '1.3'; curseurL.step = '0.05';
  const valeurL = elt('b', '', '');
  const majL = () => { curseurL.value = etat.luminosite; valeurL.textContent = `${Math.round(etat.luminosite * 100)} %`; };
  curseurL.addEventListener('input', () => { appliquerLuminosite(curseurL.value); majL(); });
  popLumiere.append(elt('span', '', _t('Lumière')), curseurL, valeurL);
  document.body.appendChild(popLumiere);
  $('#btn-lumiere').addEventListener('click', (e) => {
    e.stopPropagation();
    const b = $('#btn-lumiere').getBoundingClientRect();
    popLumiere.hidden = !popLumiere.hidden; majL();
    popLumiere.style.top = `${b.bottom + 8}px`; popLumiere.style.left = `${Math.max(8, Math.min(innerWidth - 290, b.left - 120))}px`;
    $('#btn-lumiere').setAttribute('aria-expanded', String(!popLumiere.hidden));
  });
  document.addEventListener('mousedown', (e) => {
    if (!popLumiere.hidden && !popLumiere.contains(e.target) && !e.target.closest('#btn-lumiere')) { popLumiere.hidden = true; $('#btn-lumiere').setAttribute('aria-expanded', 'false'); }
  });

  // ---- bulles d'aide : au survol d'un bouton ou d'un réglage, une explication courte (remplace les infobulles lentes)
  const bulle = elt('div', 'bulle-aide'); document.body.appendChild(bulle);
  let minuterieBulle = null, cibleBulle = null;
  const cacherBulle = () => { clearTimeout(minuterieBulle); bulle.classList.remove('vue'); cibleBulle = null; };
  document.addEventListener('mouseover', (e) => {
    const c = e.target.closest && e.target.closest('[data-aide], .barre [title], .panneau [title], .veille-barre [title], .pop-lumiere [title]');
    if (!c || c === cibleBulle) return;
    if (c.hasAttribute('title')) { c.dataset.aide = c.getAttribute('title'); c.removeAttribute('title'); }
    cacherBulle(); cibleBulle = c;
    minuterieBulle = setTimeout(() => {
      if (cibleBulle !== c || !c.isConnected) return;
      bulle.textContent = c.dataset.aide;
      const r = c.getBoundingClientRect(), w = Math.min(280, bulle.offsetWidth || 280);
      const bas = r.bottom + 10 + 60 < innerHeight;
      bulle.style.left = `${Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2))}px`;
      bulle.style.top = bas ? `${r.bottom + 8}px` : '';
      bulle.style.bottom = bas ? '' : `${innerHeight - r.top + 8}px`;
      bulle.classList.add('vue');
    }, 260);
  });
  document.addEventListener('mouseout', (e) => { if (cibleBulle && !cibleBulle.contains(e.relatedTarget)) cacherBulle(); });
  document.addEventListener('mousedown', cacherBulle, true);
  addEventListener('scroll', cacherBulle, true);
  majBoutonNoms();
  $('#btn-atlas').addEventListener('click', () => { if (window.S2BAtlas) window.S2BAtlas.ouvrir(); });
  // le logo ramène à la page de présentation (l'étoile centrale : Atlas ou graphe), sans recharger
  const logoBarre = document.querySelector('.barre .identite .logo');
  if (logoBarre) { logoBarre.style.cursor = 'pointer'; logoBarre.title = _t('Page de présentation'); logoBarre.addEventListener('click', () => { if (window.S2BOuverture && window.S2BOuverture.loin) window.S2BOuverture.loin(); }); }
  $('#btn-centrer').addEventListener('click', () => { if (etat.graphe) { focaliser(null); if (etat.dans) sortir(); else ajuster(900, 90, null, true); } });
  function appliquerVitesse(v) {
    etat.vitesse = v;
    try { localStorage.setItem('s2b-vitesse', String(v)); } catch { /* stockage indisponible */ }
    const V = VITESSES[v];
    $('#niveau-vitesse').textContent = V.court;
    $('#btn-vitesse').title = _t("Vitesse du mouvement : {0}", V.nom);
    $('#btn-vitesse').setAttribute('aria-label', `${_t("Vitesse du mouvement : {0}", V.nom)} (${V.court})`);
    const ctrl = etat.mode3d && etat.graphe && etat.graphe.controls();
    if (ctrl) { ctrl.autoRotate = V.rotation > 0; ctrl.autoRotateSpeed = V.rotation; }
  }
  $('#btn-vitesse').addEventListener('click', () => {
    appliquerVitesse((etat.vitesse + 1) % VITESSES.length);
    toast(_t("Mouvement : {0}", VITESSES[etat.vitesse].nom));
  });

  // ---------------------------------------------------------------- apparence (mutations graphiques)
  async function chargerApparence() {
    try { etat.apparence = Object.assign({}, etat.apparence, await api('/api/apparence')); } catch { /* défauts */ }
  }
  function appliquerAccent() {
    const c = A().couleur_accent;
    if (c && c !== '#9b7bff') document.documentElement.style.setProperty('--accent', c);
    else document.documentElement.style.removeProperty('--accent');
    const t = Number(pref('s2b-taille-texte') || 100);
    document.documentElement.style.fontSize = t !== 100 ? `${t}%` : '';
    document.body.classList.toggle('sans-legende', pref('s2b-legende') === '0');
  }
  function fondDecor() {  // appelé par fonds.js quand le fond change
    const G = etat.graphe;
    if (!G) return;
    G.backgroundColor(fondGraphe(etat.theme));
    if (etat.mode3d) {
      G.scene().background = fondScene(etat.theme);
      try { G.renderer().setClearColor(fond(etat.theme), decor() ? 0 : 1); } catch { /* */ }
    }
  }
  function majFonds() { if (window.S2BFonds) setTimeout(() => window.S2BFonds.maj(), 0); }
  function appliquerApparence(a) {
    etat.apparence = Object.assign({}, etat.apparence, a);
    appliquerAccent();
    document.documentElement.style.setProperty('--fond', fond(etat.theme));
    const G = etat.graphe;
    if (!G) return;
    G.backgroundColor(fondGraphe(etat.theme));
    if (etat.mode3d) {
      G.scene().background = fondScene(etat.theme);
      if (etat.bloom) { etat.bloom.strength = A().lueur_force; etat.bloom.radius = A().lueur_rayon; }
      G.linkOpacity(opaciteLiens()).linkCurvature(courbure).linkDirectionalParticles(particules)
        .linkDirectionalParticleSpeed(vitesseParticules);
      etat.objets.clear();
      G.nodeThreeObject(objetNoeud);
    } else {
      G.linkColor(couleurLien2D);
    }
    if (etat.donnees) { poserDonnees(construireDonnees(etat.donnees)); afficherStatut(etat.donnees); }
    majFonds();
  }

  // Première question sans attente : le moteur de recherche se prépare dès qu'on entre dans une case de recherche (TASK-130).
  // Seulement sur l'ordinateur du cerveau : un appareil relié cherche sur sa propre page.
  let recherchePreparee = 0;
  document.addEventListener('focusin', (e) => {
    if (!['127.0.0.1', 'localhost'].includes(location.hostname) || !e.target.matches('input[type="search"]')) return;
    if (recherchePreparee && Date.now() - recherchePreparee < 540000) return;  // le modèle reste chargé dix minutes
    recherchePreparee = Date.now();
    fetch('/api/sens/preparer', { method: 'POST', headers: { 'X-S2B': '1' } }).catch(() => { /* la recherche marche quand même */ });
  });

  // ---------------------------------------------------------------- mutations
  async function poster(url) {
    const r = await fetch(url, { method: 'POST', headers: { 'X-S2B': '1' } });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status);
    return r.json();
  }
  const NOMS_GENRES = { graphique: _t('Apparence'), raisonnement: _t('Raisonnement'), outil: _t('Outil') };
  const NOMS_STATUTS = { proposee: _t('En attente'), appliquee: _t('Appliquée'), approuvee: _t('Approuvée (prête pour le labo)'), refusee: _t('Refusée'), annulee: _t('Annulée'), archivee: _t('Archivée'),
    en_labo: _t('Au labo'), testee: _t('Testée au labo'), labo_echec: _t('Labo en échec'), integree: _t('Intégrée') };
  const classeVerdict = (v) => ({ Sain: 'sain', Douteux: 'douteux', 'Rejeté': 'rejete' }[v] || '');
  const nomVerdict = (v) => ({ Sain: _t('Aucun problème détecté'), Douteux: _t('À vérifier'), 'Rejeté': _t('Bloqué'), 'Impossible à vérifier': _t('Impossible à vérifier'), 'Non analysé': _t('Non analysé'), 'Aucun composant externe': _t('Aucun composant externe') }[v] || v);
  const NOMS_PARTIES = { interface: _t('interface'), 'graphe 3D': _t('graphe 3D'), 'analyse des vidéos': _t('analyse des vidéos'), transcription: _t('transcription'), recherche: _t('recherche'), 'organisation des fiches': _t('organisation des fiches'), 'boîte à outils': _t('boîte à outils'), 'moteur IA': _t('moteur IA'), installation: _t('installation') };
  const nomPartie = (p) => NOMS_PARTIES[p] || p;
  etat.apercu = null;

  async function chargerMutations() {
    let d;
    try { d = await api('/api/mutations'); } catch { return; }
    const b = $('#badge-mutations');
    b.hidden = !d.en_attente; b.textContent = String(d.en_attente || '');
    if (!$('#panneau-mutations').classList.contains('ouvert')) return;
    const liste = $('#liste-mutations');
    liste.replaceChildren();
    $('#btn-annuler-apparence').hidden = !d.mutations.some((m) => m.statut === 'appliquee');
    if (!d.mutations.length) {
      liste.appendChild(elt('p', 'vide-liste', _t('Aucune amélioration pour l\'instant. Quand une vidéo montrera un outil, un effet visuel ou une technique utile à ton application, une proposition apparaîtra ici.')));
      return;
    }
    // filtres : utiles d'abord; le reste n'est jamais supprimé, seulement rangé
    const groupes = {
      utiles: [_t('Utiles au projet'), d.mutations.filter((m) => m.statut === 'proposee')],
      archivees: [_t('Archivées'), d.mutations.filter((m) => m.statut === 'archivee')],
      faites: [_t('Décidées'), d.mutations.filter((m) => !['proposee', 'archivee'].includes(m.statut))],
    };
    if (!groupes[etat.filtreMut]) etat.filtreMut = 'utiles';
    const barre = elt('div', 'onglets-tri');
    Object.entries(groupes).forEach(([k, [lib, l]]) => {
      const b = elt('button', `onglet-tri${etat.filtreMut === k ? ' actif' : ''}`, `${lib} (${l.length})`);
      b.addEventListener('click', () => { etat.filtreMut = k; chargerMutations(); });
      barre.appendChild(b);
    });
    const re = elt('button', 'bouton petit', _t('Réévaluer avec l’IA'));
    re.title = _t('L’IA relit chaque idée ouverte et dit si elle améliore vraiment ton application, et quelle partie. Les peu utiles sont archivées (rien n’est supprimé).');
    re.addEventListener('click', async () => {
      re.disabled = true; re.textContent = _t('Réévaluation en cours…');
      try { const r = await poster('/api/mutations/reevaluer'); toast(_t("{0} idée(s) utile(s), {1} archivée(s){2}", r.utiles, r.archivees, r.par_ia ? '' : ' (estimation sans IA)'), '#5dd39e', true); }
      catch (e) { toast(_t("Impossible : {0}", e.message)); }
      chargerMutations();
    });
    liste.append(barre, re);
    const choisies = groupes[etat.filtreMut][1].slice().sort((a, b) => (b.pertinence || 0) - (a.pertinence || 0));
    if (!choisies.length) liste.appendChild(elt('p', 'vide-liste', etat.filtreMut === 'utiles' ? _t('Aucune idée utile en attente. Les idées peu utiles sont dans « archivées ».') : _t('Rien ici.')));
    for (const m of choisies) liste.appendChild(carteMutation(m));
  }

  function carteMutation(m) {
    const c = elt('div', 'carte');
    const puces = elt('div', 'puces');
    puces.append(elt('span', 'etiquette', NOMS_GENRES[m.genre] || m.genre), elt('span', 'etiquette', NOMS_STATUTS[m.statut] || m.statut));
    puces.appendChild(elt('span', `etiquette ${classeVerdict(m.sante && m.sante.verdict)}`, _t("Contrôle de sécurité : {0}", m.sante ? nomVerdict(m.sante.verdict) : '?')));
    if (m.partie) puces.appendChild(elt('span', 'etiquette partie', _t("Partie : {0}", nomPartie(m.partie))));
    const etoiles = elt('span', 'etoiles', '★'.repeat(m.pertinence || 0) + '☆'.repeat(5 - (m.pertinence || 0)));
    etoiles.title = _t("Utilité pour ton application : {0} sur 5", m.pertinence || '?');
    puces.appendChild(etoiles);
    c.append(puces, elt('h3', '', m.titre || m.idee));
    c.appendChild(elt('p', '', m.idee));
    if (m.pour_le_cerveau) {
      const pour = elt('p', 'pour-projet');
      pour.append(elt('b', '', _t('Ce que ça améliorerait : ')), document.createTextNode(m.pour_le_cerveau));
      c.appendChild(pour);
    }
    // références vérifiables : dépôt, paquet, page; et la vidéo d'où vient l'idée
    const refs = elt('div', 'refs-mutation');
    (m.references || []).forEach((r) => {
      if (r.url) { const a = document.createElement('a'); a.href = r.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.className = 'ref'; a.textContent = r.texte; refs.appendChild(a); }
      else refs.appendChild(elt('span', 'ref', r.texte));
    });
    if (!(m.references || []).length) refs.appendChild(elt('span', 'ref sans', _t('Aucune référence citée dans la vidéo')));
    if (m.source && /^https?:/.test(m.source)) { const a = document.createElement('a'); a.href = m.source; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.className = 'ref'; a.textContent = _t('▶ La vidéo d’origine'); refs.appendChild(a); }
    if (m.fiche) { const b = elt('button', 'ref bouton-ref', _t('Lire la fiche')); b.addEventListener('click', () => ouvrirFiche(m.fiche)); refs.appendChild(b); }
    c.appendChild(refs);
    if (m.explication) c.appendChild(elt('p', '', m.explication));
    if (m.changements && Object.keys(m.changements).length) {
      const ul = elt('ul', 'changements');
      for (const [k, v] of Object.entries(m.changements)) {
        const avant = etat.apparence[k];
        ul.appendChild(elt('li', '', `${k} : ${typeof avant === 'object' ? '…' : avant} → ${typeof v === 'object' ? JSON.stringify(v) : v}`));
      }
      c.appendChild(ul);
    }
    if (m.sante && m.sante.rapports && m.sante.rapports.length) {
      const det = elt('details');
      det.appendChild(elt('summary', '', _t("Rapport du contrôle de sécurité ({0} composant{1})", m.sante.rapports.length, m.sante.rapports.length > 1 ? 's' : '')));
      for (const r of m.sante.rapports) {
        det.appendChild(elt('p', '', `${nomVerdict(r.verdict)} — ${r.cible}`));
        det.appendChild(elt('p', '', r.resume));
        if (r.signaux && r.signaux.length) {
          const ul = elt('ul');
          r.signaux.forEach((sg) => ul.appendChild(elt('li', '', `[${nomGravite(sg.gravite)}] ${sg.quoi}${sg.ou ? ` (${sg.ou})` : ''}`)));
          det.appendChild(ul);
        }
      }
      c.appendChild(det);
    }
    const actions = elt('div', 'actions-carte');
    if (m.genre !== 'graphique' && ['approuvee', 'en_labo', 'testee', 'labo_echec', 'integree'].includes(m.statut)) {
      c.appendChild(sectionLabo(m));
    }
    if (m.statut === 'proposee') {
      if (m.genre === 'graphique' && m.apparence_proposee) {
        const essayer = elt('button', 'bouton petit', _t('Essayer l\'aperçu'));
        essayer.addEventListener('click', () => apercu(m));
        actions.appendChild(essayer);
      }
      const graphique = m.genre === 'graphique' && m.apparence_proposee;
      if (!graphique && m.sante && m.sante.verdict === 'Rejeté') {
        c.appendChild(elt('p', '', _t('Bloquée par le contrôle de sécurité : un composant cité semble malveillant. Seul un refus est possible.')));
      } else {
        const ok = elt('button', 'bouton petit vert', graphique ? _t('Approuver') : _t('Approuver'));
        ok.addEventListener('click', () => decider(m, true));
        actions.appendChild(ok);
      }
      const non = elt('button', 'bouton petit rouge', _t('Refuser'));
      non.addEventListener('click', () => decider(m, false));
      actions.appendChild(non);
    }
    if (m.statut === 'proposee' || m.statut === 'archivee') {
      const ar = elt('button', 'bouton petit', m.statut === 'archivee' ? _t('Remettre dans les utiles') : _t('Archiver'));
      ar.addEventListener('click', async () => { try { await poster(`/api/mutations/${encodeURIComponent(m.id)}/${m.statut === 'archivee' ? 'remettre' : 'archiver'}`); chargerMutations(); } catch (e) { toast(_t("Impossible : {0}", e.message)); } });
      actions.appendChild(ar);
    }
    if (actions.children.length) c.appendChild(actions);
    return c;
  }

  // ---------------------------------------------------------------- labo des mutations (TASK-033)
  const ETAPES_LABO = [['copie', _t('Copie du programme')], ['agent', _t("L'agent code l'amélioration")],
    ['controle', _t('Contrôle de sécurité')], ['tests', _t('Tests dans un conteneur isolé')]];
  const NOMS_GRAVITE = { critique: _t('critique'), eleve: _t('élevé'), moyen: _t('moyen'), info: _t('info') };
  const nomGravite = (g) => NOMS_GRAVITE[g] || g;
  async function posterJSON(url, corps) {
    const r = await fetch(url, { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(corps || {}) });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status);
    return r.json();
  }
  function sectionLabo(m) {
    const s = elt('div', 'labo');
    s.appendChild(elt('h4', '', _t('Labo')));
    const corps = elt('div', 'labo-corps');
    s.appendChild(corps);
    const url = `/api/mutations/${encodeURIComponent(m.id)}/labo`;
    if (m.statut === 'approuvee') {
      corps.appendChild(elt('p', 'labo-aide', _t("Ton agent (Claude Code, Codex…) code cette idée dans une copie du programme. Le labo fige la copie, contrôle ses changements et lance les tests dans un conteneur isolé (Docker ou Podman). Rien n'est intégré sans ton clic.")));
      const go = elt('button', 'bouton petit vert', _t('Lancer le labo'));
      go.addEventListener('click', async () => {
        go.disabled = true;
        try { await posterJSON(`${url}/lancer`); chargerMutations(); } catch (e) { go.disabled = false; toast(_t("Impossible : {0}", e.message)); }
      });
      corps.appendChild(go);
      return s;
    }
    corps.appendChild(elt('p', 'labo-aide', _t('Chargement…')));
    (async () => {
      let d;
      try { d = await api(url); }
      catch {  // la panne se voit, et la lecture reprend toute seule tant que le panneau est ouvert
        if (!s.isConnected) return;
        const re = elt('button', 'bouton petit', _t('Réessayer')); re.type = 'button'; re.addEventListener('click', () => chargerMutations());
        corps.replaceChildren(elt('p', 'labo-erreur', _t('L’avancement du labo n’a pas pu être lu.')), re);
        setTimeout(() => { if (s.isConnected && $('#panneau-mutations').classList.contains('ouvert')) chargerMutations(); }, 5000);
        return;
      }
      corps.replaceChildren();
      const e = d.etat || {};
      const en_cours = d.actif || e.statut === 'en_cours';
      const ol = elt('ol', 'labo-etapes');
      const ordre = ETAPES_LABO.map((x) => x[0]);
      const ici = ordre.indexOf(e.etape);
      ETAPES_LABO.forEach(([k, lib], i) => {
        const fini = e.statut === 'pret' || e.etape === 'fini' || (ici > i);
        const actuel = en_cours && e.etape === k;
        const rate = e.statut === 'echec' && e.etape === k;
        ol.appendChild(elt('li', fini ? 'fait' : actuel ? 'actuel' : rate ? 'rate' : '', `${fini ? '✓' : actuel ? '…' : rate ? '✗' : '·'} ${lib}`));
      });
      corps.appendChild(ol);
      if (en_cours) {
        corps.appendChild(elt('p', 'labo-aide', _t("Le labo travaille… (l'agent peut prendre plusieurs minutes)")));
        setTimeout(() => { if ($('#panneau-mutations').classList.contains('ouvert')) chargerMutations(); }, 2500);
        return;
      }
      if (e.statut === 'echec') corps.appendChild(elt('p', 'labo-erreur', _t("Échec : {0}", e.erreur || '?')));
      const r = d.rapport;
      if (r && m.statut !== 'labo_echec') {
        const c = r.controle, ts = r.tests;
        const puces = elt('div', 'puces');
        puces.append(elt('span', 'etiquette', _t("{0} fichier(s) · +{1} / −{2}", c.fichiers.length, c.plus, c.moins)),
          elt('span', `etiquette ${classeVerdict(c.verdict)}`, _t("Contrôle : {0}", nomVerdict(c.verdict))),
          elt('span', `etiquette ${ts.reussis ? 'sain' : ts.lances ? 'rejete' : 'douteux'}`,
            ts.reussis ? _t("Tests : {0} réussis", (ts.compte || {}).passed || 0) : ts.lances ? _t('Tests : en échec') : _t('Tests : non lancés')));
        corps.appendChild(puces);
        const ul = elt('ul', 'labo-fichiers');
        c.fichiers.slice(0, 12).forEach((f) => ul.appendChild(elt('li', '', `${f.etat === 'ajoute' ? '＋' : f.etat === 'supprime' ? '－' : '✎'} ${f.chemin}  (+${f.plus} / −${f.moins})`)));
        corps.appendChild(ul);
        if (c.signaux && c.signaux.length) {
          const det = elt('details');
          det.appendChild(elt('summary', '', _t("Signaux du contrôle ({0})", c.signaux.length)));
          const u2 = elt('ul');
          c.signaux.forEach((sg) => u2.appendChild(elt('li', '', `[${nomGravite(sg.gravite)}] ${sg.fichier} : ${sg.texte}${sg.ligne ? ` — ${sg.ligne}` : ''}`)));
          det.appendChild(u2);
          corps.appendChild(det);
        }
        const prep = ts.dependances || {};
        if (prep.roues && prep.roues.length) {
          const det = elt('details');
          det.appendChild(elt('summary', '', _t("Paquets ajoutés ({0})", prep.roues.length)));
          const verdicts = {};
          (prep.analyses || []).forEach((a) => { verdicts[a.nom] = a.verdict; });
          const u3 = elt('ul');
          prep.roues.forEach((x) => u3.appendChild(elt('li', '', `${x.nom} ${x.version} — ${nomVerdict(verdicts[x.nom] || '?')}`)));
          det.appendChild(u3);
          corps.appendChild(det);
        }
        if (r.agent && r.agent.resume) {
          const det = elt('details', 'labo-resume');
          det.appendChild(elt('summary', '', _t("Ce que l'agent a fait")));
          det.appendChild(elt('pre', '', r.agent.resume));
          corps.appendChild(det);
        }
        if (ts.lances && ts.conteneur) corps.appendChild(elt('p', 'labo-aide', _t("Tests lancés dans un conteneur {0} sans réseau, copie figée en lecture seule.", ts.conteneur)));
        if (!ts.reussis && ts.raison) corps.appendChild(elt('p', 'labo-aide', ts.raison));
        if (ts.paquet && ts.reussis) corps.appendChild(elt('p', 'labo-aide', _t("Tests faits sur le paquet qui sera installé (construit dans le conteneur, sans réseau).")));
      }
      const installEnCours = (m.integration && m.integration.etat === 'en_cours') || (m.annulation && m.annulation.etat === 'en_cours');
      if (installEnCours) {
        corps.appendChild(elt('p', 'labo-aide', _t("Installation en cours… le statut changera une fois les fichiers en service vérifiés.")));
        setTimeout(() => { if ($('#panneau-mutations').classList.contains('ouvert')) chargerMutations(); }, 5000);
      }
      if ((m.integration && m.integration.etat === 'echec') || (m.annulation && m.annulation.etat === 'echec'))
        corps.appendChild(elt('p', 'labo-erreur', _t("La dernière installation a échoué : rien n'a changé.")));
      const acts = elt('div', 'actions-carte');
      if (r && ['testee', 'integree'].includes(m.statut)) {
        const voir = elt('button', 'bouton petit', _t('Voir les changements'));
        voir.addEventListener('click', () => afficherDiff(m));
        acts.appendChild(voir);
      }
      if (m.statut === 'testee' && !installEnCours) {
        const bloque = r && r.controle.verdict === 'Rejeté';
        if (bloque) corps.appendChild(elt('p', 'labo-erreur', _t('Bloquée par le contrôle de sécurité : intégration impossible.')));
        else if (r && r.tests.reussis && !r.integrable) corps.appendChild(elt('p', 'labo-aide', r.raison_non_integrable || ''));
        else if (r && r.tests.reussis) {
          const ok = elt('button', 'bouton petit vert', _t('Intégrer'));
          ok.addEventListener('click', async () => {
            const douteux = r.controle.verdict === 'Douteux';
            if (douteux && !await window.S2BQuestion.confirmer(_t('Contrôle « à vérifier » : as-tu lu les signaux ? Intégrer quand même ?'))) return;
            ok.disabled = true;
            try { const res = await posterJSON(`${url}/integrer`, { empreinte: r.empreinte, confirmer: douteux }); toast(res.message || _t('Amélioration intégrée'), '#5dd39e', true); }
            catch (err) { toast(_t("Impossible : {0}", err.message)); }
            chargerMutations();
          });
          acts.appendChild(ok);
        } else if (r) corps.appendChild(elt('p', 'labo-erreur', _t("Intégration impossible tant que les tests n'ont pas réussi dans le conteneur.")));
      }
      if (['testee', 'labo_echec'].includes(m.statut) && !installEnCours) {
        const re = elt('button', 'bouton petit', _t('Relancer le labo'));
        re.addEventListener('click', async () => { try { await posterJSON(`${url}/lancer`); chargerMutations(); } catch (err) { toast(_t("Impossible : {0}", err.message)); } });
        const non = elt('button', 'bouton petit rouge', _t('Refuser'));
        non.addEventListener('click', async () => { try { await posterJSON(`${url}/refuser`); chargerMutations(); } catch (err) { toast(_t("Impossible : {0}", err.message)); } });
        acts.append(re, non);
      }
      if (m.statut === 'integree' && !installEnCours) {
        corps.appendChild(elt('p', 'labo-aide', (m.integration && m.integration.message) || _t('Amélioration intégrée')));
        const an = elt('button', 'bouton petit', _t("Annuler l'intégration"));
        an.addEventListener('click', async () => {
          an.disabled = true;
          try { const res = await posterJSON(`${url}/annuler`); toast(res.message, '#5dd39e', true); } catch (err) { toast(_t("Impossible : {0}", err.message)); }
          chargerMutations();
        });
        acts.appendChild(an);
      }
      if (acts.children.length) corps.appendChild(acts);
    })();
    return s;
  }
  async function afficherDiff(m) {
    let d;
    try { d = await api(`/api/mutations/${encodeURIComponent(m.id)}/labo/diff`); } catch (e) { toast(_t("Impossible : {0}", e.message)); return; }
    let f = $('#fenetre-diff');
    if (!f) {
      f = elt('div', 'fenetre-diff'); f.id = 'fenetre-diff';
      f.addEventListener('click', (ev) => { if (ev.target === f) f.hidden = true; });
      document.body.appendChild(f);
    }
    f.replaceChildren();
    const boite = elt('div', 'fenetre-diff-boite');
    const tete = elt('div', 'fenetre-diff-tete');
    const fermer = elt('button', 'bouton petit', '✕');
    fermer.addEventListener('click', () => { f.hidden = true; });
    tete.append(elt('b', '', _t("Changements proposés : {0}", m.titre || m.id)), fermer);
    const pre = elt('pre', 'diff');
    for (const ligne of (d.diff || _t('Aucun changement')).split('\n')) {
      const cl = ligne.startsWith('+++') || ligne.startsWith('---') ? 'd-fichier' : ligne.startsWith('@@') ? 'd-bloc'
        : ligne.startsWith('+') ? 'd-plus' : ligne.startsWith('-') ? 'd-moins' : '';
      pre.appendChild(elt('span', cl, `${ligne}\n`));
    }
    boite.append(tete, pre);
    f.appendChild(boite);
    f.hidden = false;
  }
  document.addEventListener('keydown', (ev) => { const f = $('#fenetre-diff'); if (ev.key === 'Escape' && f && !f.hidden) { f.hidden = true; ev.stopPropagation(); } }, true);

  function apercu(m) {
    if (!etat.apercu) etat.apercu = { sauvee: { ...etat.apparence }, mutation: m };
    else etat.apercu.mutation = m;
    appliquerApparence(m.apparence_proposee);
    $('#apercu-titre').textContent = `« ${m.titre} »`;
    $('#bandeau-apercu').hidden = false;
  }
  function finApercu(restaurer) {
    if (!etat.apercu) return;
    if (restaurer) appliquerApparence(etat.apercu.sauvee);
    etat.apercu = null;
    $('#bandeau-apercu').hidden = true;
  }
  async function decider(m, approuver) {
    try {
      await poster(`/api/mutations/${encodeURIComponent(m.id)}/${approuver ? 'approuver' : 'refuser'}`);
      finApercu(!approuver);
      if (approuver && m.genre === 'graphique') { await chargerApparence(); appliquerApparence(etat.apparence); }
      toast(approuver ? _t("Amélioration approuvée : {0}", m.titre) : _t("Amélioration refusée : {0}", m.titre), approuver ? '#5dd39e' : '#ef5b5b');
    } catch (e) { toast(_t("Impossible : {0}", e.message)); }
    chargerMutations();
  }
  $('#btn-mutations').addEventListener('click', () => basculerPanneau('panneau-mutations'));
  $('#apercu-revenir').addEventListener('click', () => finApercu(true));
  $('#apercu-approuver').addEventListener('click', () => etat.apercu && decider(etat.apercu.mutation, true));
  $('#btn-annuler-apparence').addEventListener('click', async () => {
    try {
      const r = await poster('/api/apparence/annuler');
      appliquerApparence(r.apparence);
      toast(_t('Dernière amélioration annulée : apparence précédente restaurée.'));
    } catch (e) { toast(_t("Impossible : {0}", e.message)); }
    chargerMutations();
  });

  // ---------------------------------------------------------------- toasts et direct
  function toast(texte, couleur, grand, action) {
    // « Mouvement : Rapide » remplace « Mouvement : Normal » au lieu de s'empiler
    const genre = String(texte).includes(' : ') ? String(texte).split(' : ')[0] : null;
    if (genre) $('#toasts').querySelectorAll('.toast').forEach((x) => { if (x.dataset.genre === genre) x.remove(); });
    const t = elt('div', `toast${grand ? ' grand' : ''}`);
    if (genre) t.dataset.genre = genre;
    if (couleur) { const i = elt('i'); i.style.background = couleur; i.style.color = couleur; t.appendChild(i); }
    t.appendChild(elt('span', '', texte));
    if (action) {  // TASK-093 : une fiche vient d'être apprise → l'ouvrir tout de suite (comme un téléchargement fini)
      const b = elt('button', 'bouton petit vert toast-action', action.libelle); b.type = 'button';
      b.addEventListener('click', () => { t.remove(); action.fn(); });
      t.appendChild(b);
    }
    $('#toasts').appendChild(t);
    const duree = action ? 9000 : grand ? 6000 : 3500;
    t.style.animationDuration = `${duree}ms`;
    setTimeout(() => t.remove(), duree + 100);
  }
  // Vue : « tout » (fiches + lobes résumés), « videos » (fiches seules) ou l'identifiant d'un lobe (lui seul, au complet).
  // On rouvre TOUJOURS sur son propre cerveau (TASK-126) : rouvrir sur un cerveau relié faisait croire que les fiches avaient disparu.
  etat.vue = (() => { try { return localStorage.getItem('s2b-vue') === 'videos' ? 'videos' : 'tout'; } catch { return 'tout'; } })();
  function vueLobe(g) {
    return { vueLobe: g.lobe, noyauTitre: _t("Cerveau relié · {0}", g.lobe.nom), noyauCouleur: g.lobe.couleur, regions: g.regions,
      dossiers: g.dossiers, dossiersTotal: g.nb_dossiers, neurones: g.neurones, synapses: [], lobes: [], total: g.total, affiches: g.affiches,
      stade: { niveau: 0, nom: _t("Cerveau relié · {0}", g.lobe.nom), fiches: g.total, prochain_seuil: null } };
  }
  async function rafraichir() {
    let d; const demandee = etat.vue, depasse = () => etat.vue !== demandee;  // un autre choix fait pendant la lecture gagne
    if (etat.vue === 'tout' || etat.vue === 'videos') {
      d = await api('/api/graphe');
      if (depasse()) return;
      window.dispatchEvent(new CustomEvent('s2b-atlas-catalogue', { detail: d }));
      remplirChoixVue(d.lobes || []);
      if (etat.vue === 'videos') d = { ...d, lobes: [] };
    } else {
      try { d = vueLobe(await api(`/api/lobes/${encodeURIComponent(etat.vue)}/graphe?n=10000`)); }
      catch { if (!depasse()) choisirVue('tout'); return; }  // lobe retiré entre-temps
      if (depasse()) return;
      // le menu de choix doit rester disponible même si on rouvre directement sur un lobe
      api('/api/lobes').then((r) => remplirChoixVue(r.lobes || [])).catch(() => {});
    }
    etat.donnees = d;
    if (d.droits_v) etat.droitsV = d.droits_v;  // invité : l'empreinte des droits de ce graphe (revue 048-10)
    window.dispatchEvent(new CustomEvent('s2b-vue', { detail: { vue: etat.vue, lobe: d.vueLobe || null } }));
    window.dispatchEvent(new CustomEvent('s2b-graphe', { detail: { stade: d.stade, neurones: (d.neurones || []).length,
      regions: (d.regions || []).map((r) => ({ nom: r.libelle || r.nom, couleur: r.couleur })) } }));  // page d'ouverture (TASK-038)
    if (typeof etat.graphe.dagMode === 'function') etat.graphe.dagMode(null);
    poserDonnees(construireDonnees(d));
    afficherStatut(d);
    etat.pret = true;
  }
  // La première lecture : tant qu'elle n'a pas réussi, on ne sait pas combien il y a de fiches. On le dit (jamais « 0 fiches »),
  // on offre « Réessayer » et on recommence tout seul, de moins en moins souvent.
  const lecture = { echec: false, essais: 0, minuterie: 0, faite: false };
  async function premiereLecture() {
    clearTimeout(lecture.minuterie);
    const dire = (echec) => { lecture.echec = echec; window.dispatchEvent(new CustomEvent('s2b-lecture', { detail: { echec } })); };
    try { await rafraichir(); }
    catch (e) {
      console.error(e); if (!lecture.echec) toast(_t('Le serveur du cerveau ne répond pas.'), '#ef5b5b');
      dire(true); $('#stade').textContent = _t('Cerveau injoignable');
      lecture.minuterie = setTimeout(premiereLecture, Math.min(30000, 2000 * 2 ** lecture.essais++)); return;
    }
    dire(false); lecture.essais = 0;
    if (!lecture.faite) { lecture.faite = true; ecouter(); chargerMutations(); decorScene(); vueScene(true); }
  }
  const rafraichirBientot = anti(() => rafraichir().catch(console.error), 400);
  function remplirChoixVue(liste) {
    const s = $('#choix-vue');
    const valeur = etat.vue;
    s.replaceChildren(new Option(_t('Mon cerveau'), 'tout'), new Option(_t('Mon cerveau, sans les cerveaux reliés'), 'videos'),
      ...liste.map((l) => new Option(_t('Cerveau relié : {0}', l.nom), l.id)));
    s.value = [...s.options].some((o) => o.value === valeur) ? valeur : 'tout';
    s.parentElement.hidden = !liste.length && valeur === 'tout';
  }
  function choisirVue(v, apres) {
    etat.vueRetour = null;
    // chaque vue garde sa carte : y revenir la remet telle quelle, sans tout recalculer (c'était lent)
    etat.memoVues = etat.memoVues || {};
    etat.memoVues[etat.vue] = etat.dans ? (etat.noeudsAvant || new Map()) : etat.noeuds;
    etat.vue = v;
    try { localStorage.setItem('s2b-vue', v === 'videos' ? v : 'tout'); } catch { /* stockage indisponible */ }
    $('#choix-vue').value = v;
    etat.noeuds = etat.memoVues[v] || new Map(); etat.objets.clear(); etat.ajuste = false; etat.recherche = null; focaliser(null);
    etat.dans = null; etat.noeudsAvant = null; etat.pile = []; majAriane();
    $('#recherche').value = ''; $('#compteur-recherche').textContent = '';
    basculerPanneau('panneau-fiche', false);
    rafraichir().then(() => { if (apres) apres(); setTimeout(() => ajuster(900, 90), 1600); }).catch(console.error);
  }
  $('#choix-vue').addEventListener('change', (e) => choisirVue(e.target.value));
  const revenirDuLobe = () => { const r = etat.vueRetour || 'tout'; choisirVue(r); };
  function ecouter() {
    const es = new EventSource('/api/evenements' + (etat.droitsV ? `?droits_v=${encodeURIComponent(etat.droitsV)}` : ''));
    es.addEventListener('travail', (m) => {  // file d'attente : relayé à l'atelier (atelier.js)
      let e; try { e = JSON.parse(m.data); } catch { return; }
      window.dispatchEvent(new CustomEvent('s2b-travail', { detail: e }));
    });
    es.addEventListener('droits', () => {  // invité : ce qu'il peut voir a changé → on recharge, sans rejouer l'ouverture
      toast(_t('Ce que tu peux voir a changé : mise à jour…'), '#5dd39e', true);
      if (window.S2BOuverture && window.S2BOuverture.sauterProchaine) window.S2BOuverture.sauterProchaine();
      setTimeout(() => location.reload(), 1500);
    });
    es.addEventListener('evolution', (m) => {
      let e; try { e = JSON.parse(m.data); } catch { return; }
      if (e.type === 'stade') toast(e.texte, '#5dd39e', true);
      else if (e.type === 'jalon') toast(e.texte, '#f2c94c', true, { libelle: _t('Voir'), fn: () => basculerPanneau('panneau-evolution', true) });
      else if (e.type === 'region') toast(e.texte, couleurRegion(e.categorie));
      else if (e.type === 'neurone') toast(e.texte, couleurRegion(e.categorie), false, e.chemin ? { libelle: _t('Ouvrir'), fn: () => ouvrirFiche(e.chemin) } : null);
      else if (e.type === 'outil_ia') toast(_t("Boîte à outils IA : {0} (à essayer)", e.texte), '#9b7bff', true);
      if (e.type === 'mutation') {
        if (e.statut === 'proposee') toast(e.texte, '#9b7bff', true);
        if ((e.statut === 'appliquee' || e.statut === 'annulee') && !etat.apercu) chargerApparence().then(() => appliquerApparence(etat.apparence));
        chargerMutations();
        return;
      }
      rafraichirBientot();
      if ($('#panneau-evolution').classList.contains('ouvert')) setTimeout(chargerEvolution, 700);
    });
  }

  // ---------------------------------------------------------------- démarrage
  // Lancé par atelier.js : tout de suite si le cerveau existe, sinon après l'assistant.
  document.documentElement.dataset.theme = etat.theme;
  addEventListener('resize', () => { if (etat.graphe) etat.graphe.width(innerWidth).height(innerHeight); });
  let demarre = false;
  function surligner(ids) { etat.recherche = ids; }
  window.S2B = { fondDecor, toast, basculerPanneau, ouvrirFiche, ouvrirDocument, fichePartie, demarrer, choisirVue, appliquerApparence, appliquerAccent,
    surligner, copierTexte, noeuds: () => etat.noeuds, cliquer: (id) => cliquer(etat.noeuds.get(id)), niveau: () => etat.dans && { ...etat.dans },
    rafraichir: () => rafraichirBientot(), lecture: () => ({ echec: lecture.echec }), reessayer: () => premiereLecture(), apparence: () => ({ ...etat.apparence }), donnees: () => etat.donnees,
    ficheOuverte: () => (etat.ouvert && etat.ouvert.genre === 'fiche' && $('#panneau-fiche').classList.contains('ouvert') ? etat.ouvert.chemin : null),
    couleurRegion: (c) => couleurRegion(c), couleurLobe: (l) => couleurLobe(l), vue: () => etat.vue, palettes: () => PALETTES,
    scenes: () => SCENES, scene: () => etat.scene, choisirScene,
    luminosite: () => etat.luminosite, appliquerLuminosite, effets: () => etat.effets, choisirEffets, noms: () => etat.noms, choisirNoms, mode3d: () => etat.mode3d, basculer2D3D,
    // le cerveau caché derrière un écran plein (veille, atlas, cerveau 3D…) ne se dessine plus; chaque écran a sa raison
    pauserRendu: (v, raison = 'veille') => {
      if (v) etat.pauses.add(raison); else etat.pauses.delete(raison);
      const G = etat.graphe; if (!G) return;
      try { if (etat.pauses.size) G.pauseAnimation(); else G.resumeAnimation(); } catch { /* */ }
    },
    reglerAudio: (a) => { etat.audio = a; }, audio: () => etat.audio, reglerDanse: (v) => { etat.danse = !!v; },
    // veille : place le centre du cerveau au point (px, py) de la fenêtre, à l'échelle voulue (null = normal)
    vueVeille, partageVeille, poserPartageVeille, vitesse: () => etat.vitesse, appliquerVitesse,
    ambiances: () => AMBIANCES, appliquerAmbiance, ambiance: () => { try { return localStorage.getItem('s2b-ambiance'); } catch { return null; } },
    grandMode: () => grand.actif,
    diagnostic: () => {  // pour mesurer (appels de dessin, objets) : rien n'est envoyé
      const G = etat.graphe; let objets = 0; if (G && G.scene) G.scene().traverse(() => { objets++; });
      const i = G && G.renderer ? G.renderer().info.render : {};
      const cam = G && etat.mode3d && G.camera ? G.camera().position : null, cib = G && G.controls && G.controls() ? G.controls().target : null;
      return { noeuds: etat.noeuds.size, objets, appels: i.calls, triangles: i.triangles, grand: grand.actif, effets: etat.effets,
        camera: cam && [cam.x, cam.y, cam.z].map(Math.round), cible: cib && [cib.x, cib.y, cib.z].map(Math.round),
        decalage: !etat.mode3d ? (G && etat.veille2d ? { x: Math.round(G.centerAt().x), y: Math.round(G.centerAt().y), zoom: +G.zoom().toFixed(2) } : null)
          : G && G.camera && G.camera().view && G.camera().view.enabled ? { x: Math.round(G.camera().view.offsetX), y: Math.round(G.camera().view.offsetY), zoom: +G.camera().zoom.toFixed(2) } : null };
    },
    ecran: (id) => { const n = etat.noeuds.get(id); return n && etat.graphe.graph2ScreenCoords(n.x || 0, n.y || 0, n.z || 0); } };
  // ---------------------------------------------------------------- veille : le cerveau placé n'importe où
  // o = { gx, gy, D, W, H, ox, oy } : centre du cerveau (gx, gy) et diamètre voulu D, en pixels, dans une grande
  // toile W × H qui couvre tous les écrans; (ox, oy) = coin de cette fenêtre dans la toile. null = vue normale.
  const veilleMesure = { t: 0, R: 1, c: [0, 0, 0], b: null };
  function mesurerCerveau() {
    const t = performance.now(); if (t - veilleMesure.t < 1500) return veilleMesure; veilleMesure.t = t;
    const pts = [...etat.noeuds.values()].filter((n) => Number.isFinite(n.x));
    if (!pts.length) return veilleMesure;
    if (etat.mode3d) {
      const G = etat.graphe, ctrl = G.controls(), c = ctrl && ctrl.target ? ctrl.target : { x: 0, y: 0, z: 0 };
      const d = pts.map((n) => Math.hypot(n.x - c.x, n.y - c.y, (n.z || 0) - c.z)).sort((a, b) => a - b);
      veilleMesure.R = Math.max(1, d[Math.floor(d.length * 0.92)] * 1.1);
    } else {
      const xs = pts.map((n) => n.x).sort((a, b) => a - b), ys = pts.map((n) => n.y).sort((a, b) => a - b), q = (a, f) => a[Math.floor((a.length - 1) * f)];
      const x0 = q(xs, 0.04), x1 = q(xs, 0.96), y0 = q(ys, 0.04), y1 = q(ys, 0.96);
      veilleMesure.b = { cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, taille: Math.max(1, x1 - x0, y1 - y0) * 1.08 };
    }
    return veilleMesure;
  }
  function vueVeille(o) {
    const G = etat.graphe; if (!G) return;
    const w = innerWidth, h = innerHeight;
    if (etat.mode3d) {
      const cam = G.camera();
      if (!o) { cam.clearViewOffset(); cam.zoom = 1; cam.aspect = w / h; cam.updateProjectionMatrix(); return; }
      const ctrl = G.controls(), c = ctrl && ctrl.target ? ctrl.target : new L.THREE.Vector3();
      const dist = Math.max(1, cam.position.distanceTo(c)), m = mesurerCerveau();
      const D1 = o.H * m.R / (dist * Math.tan((cam.fov * Math.PI) / 360));  // diamètre apparent au zoom 1
      cam.aspect = o.W / o.H; cam.zoom = Math.max(0.02, o.D / Math.max(1, D1));
      cam.setViewOffset(o.W, o.H, o.ox - o.gx + o.W / 2, o.oy - o.gy + o.H / 2, w, h); cam.updateProjectionMatrix();
    } else {
      if (!o) { etat.veille2d = false; G.zoomToFit(600, 60); return; }
      etat.veille2d = true;
      const b = mesurerCerveau().b; if (!b) return;
      const k = o.D / b.taille;  // pixels par unité du graphe
      G.zoom(k, 0); G.centerAt(b.cx + (o.ox + w / 2 - o.gx) / k, b.cy + (o.oy + h / 2 - o.gy) / k, 0);
    }
  }
  // fenêtres de veille sur plusieurs écrans : la fenêtre « meneuse » partage sa caméra et la place des nœuds
  function partageVeille(avecNoeuds) {
    const G = etat.graphe; if (!G) return null;
    const p = {};
    if (etat.mode3d) {
      const cam = G.camera(), ctrl = G.controls(), c = ctrl && ctrl.target ? ctrl.target : { x: 0, y: 0, z: 0 };
      p.cam = [cam.position.x, cam.position.y, cam.position.z, c.x, c.y, c.z];
    }
    if (avecNoeuds) p.noeuds = [...etat.noeuds.values()].filter((n) => Number.isFinite(n.x)).map((n) => [n.id, n.x, n.y, n.z || 0]);
    return p;
  }
  function poserPartageVeille(p) {
    const G = etat.graphe; if (!G || !p) return;
    if (p.cam && etat.mode3d) {
      const cam = G.camera(), ctrl = G.controls();
      if (ctrl) { ctrl.autoRotate = false; if (ctrl.target) ctrl.target.set(p.cam[3], p.cam[4], p.cam[5]); }
      cam.position.set(p.cam[0], p.cam[1], p.cam[2]); cam.lookAt(p.cam[3], p.cam[4], p.cam[5]);
    }
    if (p.noeuds) {
      let poses = 0;
      for (const [id, x, y, z] of p.noeuds) {
        const n = etat.noeuds.get(id); if (!n) continue;
        n.x = n.fx = x; n.y = n.fy = y; if (etat.mode3d) { n.z = n.fz = z; }
        poses++;
      }
      if (poses) { veilleMesure.t = 0; try { G.d3ReheatSimulation(); } catch { /* */ } }
    }
  }

  function demarrer() {
    if (demarre) return;
    demarre = true;
    chargerApparence().finally(() => {
    appliquerAccent();
    document.documentElement.style.setProperty('--fond', fond(etat.theme));
    try {
      etat.graphe = etat.mode3d ? creerGraphe3D() : creerGraphe2D();
    } catch (e) {
      console.warn('3D impossible, passage en 2D', e);
      etat.mode3d = false;
      el.replaceChildren();
      etat.graphe = creerGraphe2D();
    }
    // la présentation joue par-dessus : le graphe ne se dessine pas dessous (l'animation reste fluide); il reprend à sa fin
    if (document.getElementById('ouverture')) etat.pauses.add('ouverture');
    if (etat.pauses.size) { try { etat.graphe.pauseAnimation(); } catch { /* */ } }  // présentation ou tableau de bord par-dessus (TASK-085)
    appliquerVitesse(etat.vitesse);
    requestAnimationFrame(animer);
    premiereLecture();
    });
  }
})();
