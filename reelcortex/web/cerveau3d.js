/* Accueil « Cerveau » (TASK-088) : un vrai cerveau humain en 3D, vu de face, translucide et lumineux comme une
 * méduse dans l'eau. Modèle anatomique du Human Reference Atlas (HuBMAP, d'après l'atlas du cerveau Allen,
 * CC BY 4.0) : 282 structures nommées, allégé pour le navigateur (web/cerveau3d/).
 * - chaque catégorie s'installe dans une région (groupe de circonvolutions), chaque fiche y est un neurone brillant;
 *   les régions sans catégorie dorment et s'éveillent quand une nouvelle catégorie naît (le cerveau grandit);
 * - l'apprentissage se voit en direct : l'option « Apprendre » → l'hippocampe (ce qui vient d'arriver) → les aires
 *   qui perçoivent (voix : temporal, images : occipital, analyse : frontal) → la région du sujet de la nouvelle fiche;
 * - survol : le nom de la région apparaît; clic : la caméra plonge dans la catégorie et ses fiches s'ouvrent d'un clic;
 * - la musique (veille, bouton 🎵) fait vibrer les régions; `S2BCerveau3D.activite(n)` servira à une voix (Jarvis);
 * - les autres vues (Fiches, Graphe, Atlas) et toutes les fonctions restent : les options autour y mènent.
 * Réglages par navigateur (localStorage `s2b-cerveau3d`). Rien n'est envoyé nulle part. */
(() => {
  'use strict';
  const _t = window._t || ((s, ...a) => s.replace(/\{(\d+)\}/g, (m, i) => (a[i] != null ? a[i] : m)));
  const S = () => window.S2B || {};
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const L = window.CerveauLibs;
  const glOk = (() => { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch { return false; } })();
  if (!L || !L.THREE || !L.GLTFLoader || !glOk) { window.S2BCerveau3D = { disponible: false }; return; }
  const T = L.THREE;

  // ------------------------------------------------------------ réglages
  const CLE = 's2b-cerveau3d';
  const DEFAUT = { couleur: 'meduse', details: 'auto', lueur: true, ouverture: 'session', noms: 'survol',
    musique: true, options: true };
  // l'égaliseur (TASK-129, OWNER : « un réglage qu'on puisse ajuster la luminosité de tout et aussi l'activité… comme un
  // égaliseur ») : onze curseurs de 0 à 200, 100 = le cerveau tel qu'il est réglé d'origine. L'interface : cerveau3d_egaliseur.js
  const EQ = { tout: 100, points: 100, taille: 100, cerveau: 100, liens: 100, lueur: 100, eau: 100, rayons: 0, courants: 100, mouvement: 100, reactions: 100 };  // rayons éteints au départ : « ça fait trop » (OWNER, TASK-131)
  const borner = (v, k) => Math.max(0, Math.min(200, Number.isFinite(Number(v)) ? Number(v) : EQ[k]));
  const lireReglages = () => {
    let r; try { r = JSON.parse(localStorage.getItem(CLE) || '{}') || {}; } catch { r = {}; }
    // les anciens choix (Douce/Vive, Calme/Vive, rotation) deviennent des positions de curseur
    const vieux = { ...({ douce: { tout: 65 }, vive: { tout: 150 } }[r.lumiere] || {}), ...({ calme: { courants: 50 }, vive: { courants: 180 } }[r.activite] || {}), ...(r.rotation === false ? { mouvement: 0 } : {}) };
    const eq = { ...EQ, ...(r.eq || vieux) }; Object.keys(eq).forEach((k) => { if (k in EQ) eq[k] = borner(eq[k], k); else delete eq[k]; });
    delete r.lumiere; delete r.activite; delete r.rotation;
    return { ...DEFAUT, ...r, eq };
  };
  let R = lireReglages();
  const eq = (k) => R.eq[k] / 100;
  const ecrireReglages = () => { try { localStorage.setItem(CLE, JSON.stringify(R)); } catch { /* */ } };

  const COULEURS = {
    meduse: { nom: _t('Méduse'), peau: '#5fd8ff', bord: '#a8f0ff', profond: '#ff5fd2', eau1: '#02101f', eau2: '#06305a', neige: '#9fe8ff',
      sujets: ['#4fd8ff', '#b07bff', '#3cf0c8', '#ff6fd8', '#7f9bff', '#5ef08a', '#ffd166', '#ff8f6b', '#6fe3ff', '#d59bff', '#9ef0c8', '#ffb3e6'] },
    abysse: { nom: _t('Abysse'), peau: '#8a7bff', bord: '#e0c8ff', profond: '#3cf0c8', eau1: '#05031a', eau2: '#1c0b4a', neige: '#d8c8ff',
      sujets: ['#a98bff', '#ff7ac8', '#4fd8ff', '#ffd166', '#5ef0a8', '#ff9f6e', '#7fe0ff', '#f6a5ff', '#c2b5ff', '#ffa3d9', '#8ff0ff', '#ffe0a3'] },
    corail: { nom: _t('Corail'), peau: '#ff9f7a', bord: '#ffe0c8', profond: '#5fe8ff', eau1: '#0a0610', eau2: '#3a1426', neige: '#ffd8c8',
      sujets: ['#ffb36b', '#ff6f91', '#ffe066', '#9be15d', '#7fdcff', '#d59bff', '#ff8f6b', '#6ef0d0', '#ffc9a3', '#ff9fb8', '#fff0a3', '#bdf59b'] },
  };
  const th = () => COULEURS[R.couleur] || COULEURS.meduse;

  // ------------------------------------------------------------ anatomie : quelles structures, quelles régions
  const LOBES = {  // groupes de circonvolutions, dans l'ordre où on les voit de face
    frontal_sup: /superior_frontal|frontal_pole|frontomarginal/,
    frontal_moy: /middle_frontal/,
    temporal: /superior_temporal|middle_temporal|temporal_pole|planum|heschl|transverse_temporal/,
    frontal_inf: /inferior_frontal|frontal_operculum|orbital|rectus|rostral_gyrus|subcallosal/,
    central: /precentral|postcentral|paracentral/,
    temporal_inf: /inferior_temporal|fusiform|parahippocampal|perirhinal|ambiens/,
    parietal: /supramarginal|angular|supraparietal|precuneus|parietal_operculum/,
    occipital: /occipital|cuneus|lingual/,
    insula: /insula|insular|limen/,
    cingulaire: /cingul|paracingulate|isthmus/,
  };
  const ORDRE = Object.keys(LOBES).flatMap((k) => [`${k}_L`, `${k}_R`]);
  const NOM_REGION = { frontal_sup: _t('lobe frontal (haut)'), frontal_moy: _t('lobe frontal (milieu)'), temporal: _t('lobe temporal'),
    frontal_inf: _t('lobe frontal (bas)'), central: _t('aires centrales'), temporal_inf: _t('lobe temporal (bas)'), parietal: _t('lobe pariétal'),
    occipital: _t('lobe occipital'), insula: _t('insula'), cingulaire: _t('cortex cingulaire') };
  const COTE = { L: _t('gauche'), R: _t('droit') };
  const PERCEPTION = { voix: ['temporal_L', 'temporal_R'], images: ['occipital_L', 'occipital_R'], analyse: ['frontal_sup_L', 'frontal_sup_R', 'frontal_moy_L', 'frontal_moy_R'] };
  const CACHER = /white_matter|ventricle|canal|commissure|corpus_callosum|optic_radiation|optic_tract|olfactory_tract|mammillothalamic|stria/;
  const MINUSCULE = /pallidus|accumbens|hypothal|claustrum|septal|fornix|habenul|geniculate|pulvinar|subthalamic|nigra|red_nucleus|zona_incerta|basal_forebrain|mammill|nucleus|nuclei|region|area|complex|olfactory|piriform|limen|gyrus_ambiens|central_nuclear/;
  const PROFOND = /hippocamp|amygd|thalamus$|caudate|putamen/;
  const CERVELET = /cerebell|vermis/;
  const TRONC = /pons|medulla|midbrain|colliculus|peduncle|tegmentum|olive|pretectal|pineal|aqueduct/;
  function classer(nom) {
    const n = String(nom || '').replace(/^Allen_/, '').toLowerCase(), cote = /_l$/.test(n) ? 'L' : 'R';
    if (CACHER.test(n)) return { genre: 'cache' };
    if (CERVELET.test(n)) return { genre: 'cervelet', cote };
    if (TRONC.test(n)) return { genre: 'tronc', cote };
    if (/hippocamp/.test(n)) return { genre: 'hippocampe', cote };
    if (MINUSCULE.test(n) && !/gyrus|gyri|lobule|pole/.test(n)) return { genre: 'cache' };
    if (PROFOND.test(n)) return { genre: 'profond', cote };
    for (const [lobe, re] of Object.entries(LOBES)) if (re.test(n)) return { genre: 'cortex', lobe, region: `${lobe}_${cote}`, cote };
    return { genre: 'profond', cote };
  }
  const nomRegion = (r) => { const [lobe, c] = [r.replace(/_[LR]$/, ''), r.slice(-1)]; return `${NOM_REGION[lobe] || lobe} ${COTE[c] || ''}`.trim(); };

  // ------------------------------------------------------------ hasard reproductible (une fiche garde sa place)
  const hacher = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; };
  const hasard = (graine) => { let s = graine >>> 0 || 1; return () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296); };

  // ------------------------------------------------------------ matières
  const VERT = `
    uniform float uTemps; uniform float uRespire;
    varying vec3 vN; varying vec3 vV; varying vec3 vP;
    void main() {
      vec3 p = position + normal * (sin(uTemps * 1.1 + position.y * 9.0 + position.x * 5.0) * uRespire);
      vec4 mv = modelViewMatrix * vec4(p, 1.0);
      vN = normalMatrix * normal; vV = -mv.xyz; vP = (modelMatrix * vec4(p, 1.0)).xyz;
      gl_Position = projectionMatrix * mv;
    }`;
  const FRAG = `
    uniform vec3 uPeau; uniform vec3 uBord; uniform float uTemps; uniform float uEveil; uniform float uActif;
    uniform float uAlpha; uniform float uChoisi; uniform float uVoile; uniform float uSon;
    varying vec3 vN; varying vec3 vV; varying vec3 vP;
    void main() {
      // jamais de NaN : une normale nulle (modèle allégé) ou un arrondi (|cos| > 1) donnait pow(négatif) → la lueur
      // propageait le NaN à tout l'écran → une image noire de temps en temps (le « stroboscope » vu par OWNER)
      vec3 n = vN / max(length(vN), 1e-5), v = vV / max(length(vV), 1e-5);
      float f = clamp(1.0 - abs(dot(n, v)), 0.0, 1.0);
      float bord = pow(f, 2.4);
      float ondes = 0.5 + 0.5 * sin(vP.y * 38.0 - uTemps * 1.6 + sin(vP.x * 21.0 + uTemps * 0.7) * 1.4);
      float vie = uEveil * (0.55 + 0.45 * ondes) + uSon * 0.45;
      vec3 c = mix(uPeau, uBord, bord * bord) * (0.06 + bord * 1.5) * (0.3 + vie) + uPeau * uActif * 0.55 + uBord * uChoisi * 0.45 * bord;
      float a = (0.016 + bord * 0.3) * uAlpha * (0.35 + 0.65 * uEveil) + uActif * 0.12 + uChoisi * 0.06 + uSon * 0.03;
      gl_FragColor = vec4(max(c, 0.0) * uVoile, clamp(a, 0.0, 1.0) * uVoile);
    }`;
  const VERT_N = `
    attribute float aTaille; attribute vec3 aCouleur; attribute float aPhase; attribute float aEtat; attribute float aDelai; attribute float aSujet;
    attribute float aEveil; uniform vec3 uEveilC; uniform float uEveilF; uniform float uEveilV; uniform float uEveilE; varying float vE;  // réaction à un bouton : l'instant où la vague atteint ce point
    uniform float uTemps; uniform float uEchelle; uniform float uRecherche; uniform float uIntro; uniform float uU; uniform float uEnvol;
    uniform float uZoom; uniform float uSujetZoom; uniform float uSurvol; uniform float uEclat;
    uniform float uBandes[12];  // 0..1 par sujet : la musique et les arrivées d'électrons (TASK-088)
    varying vec3 vC; varying float vA; varying float vF;
    void main() {
      float t = clamp((uIntro - aDelai) / 1.6, 0.0, 1.0);
      float e = 1.0 - pow(1.0 - t, 3.0);
      vec3 nage = vec3(sin(aPhase * 23.0 + uTemps * 3.1), cos(aPhase * 17.0 + uTemps * 2.7), sin(aPhase * 11.0 + uTemps * 2.3)) * 0.11 * uU * sin(e * 3.14159);
      vec3 pos = mix(position * (1.0 - uEnvol), position, e) + nage;  // uEnvol 1 : du point lumineux; petit : sur place
      vec4 mv = modelViewMatrix * vec4(pos, 1.0);
      float scint = 0.55 + 0.45 * sin(uTemps * (1.2 + aPhase * 2.0) + aPhase * 40.0);
      bool fiche = aEtat > 0.5;
      float vu = uRecherche > 0.5 ? (aEtat > 1.5 ? 1.7 : 0.16) : 1.0;
      float zoomVu = uZoom > 0.5 ? (abs(aSujet - uSujetZoom) < 0.5 ? 1.25 : 0.1) : 1.0;
      float survol = abs(aEtat - 3.0) < 0.5 ? 1.0 : 0.0;
      vF = fiche ? 1.0 : 0.0;
      // en ouverture : chaque neurone apparaît en fondu en quittant le point (plus de saut de 25 % à 100 %)
      // pulsation fine : chaque neurone a sa propre phase rapide, la bande de son sujet décide combien il s'allume
      float bande = aSujet >= 0.0 ? uBandes[int(mod(aSujet, 12.0))] : 0.0;
      float vif = bande * pow(0.5 + 0.5 * sin(uTemps * (9.0 + aPhase * 14.0) + aPhase * 80.0), 6.0);
      vC = mix(aCouleur, vec3(1.0), vif * 0.5); 
      // uEclat : plus il y a de fiches serrées à l'écran, moins chacune éclaire (sinon leur somme devient une tache blanche);
      // ce qu'on cherche ou le sujet où on est entré garde presque toute sa lumière
      float eclat = mix(uEclat, 1.0, max(step(0.5, uRecherche), step(0.5, uZoom)) * 0.6);
      float de = uTemps - aEveil, vague = de > 0.0 && de < 3.0 ? min(1.0, de * 11.0) * exp(-de * uEveilV) * uEveilF : 0.0;
      vE = min(1.0, vague * 1.4); vC = mix(vC, uEveilC, vE);
      // le reste baisse un instant (uEveilE) : la vague se voit sans ajouter de lumière
      vA = (scint + vif * 1.05) * vu * zoomVu * smoothstep(0.0, 0.35, t) * eclat * (1.0 - 0.45 * uEveilE * (1.0 - vE)) + survol + vague * (fiche ? 0.85 : 0.65) * mix(uEclat, 1.0, 0.35);
      float grand = (aEtat > 1.5 && uRecherche > 0.5 ? 1.8 : 1.0) * (uZoom > 0.5 && fiche && abs(aSujet - uSujetZoom) < 0.5 ? 1.7 : 1.0) * (1.0 + survol * 1.2);
      gl_PointSize = aTaille * uEchelle * (0.7 + 0.5 * scint + vif * 0.35 + vague * 0.5) * grand * (1.0 + (1.0 - e) * 0.25) / max(-mv.z, 0.05);
      gl_PointSize = min(gl_PointSize, uEchelle * 16.0 * (1.0 + survol));  // vu de tout près, un point reste un point, pas une boule de lumière
      gl_Position = projectionMatrix * mv;
    }`;
  const FRAG_N = `
    uniform vec3 uEveilC; varying float vE;
    varying vec3 vC; varying float vA; varying float vF;
    void main() {
      vec2 d = gl_PointCoord - 0.5; float r = length(d);
      float g = 1.0 - smoothstep(0.0, 0.5, r); g *= g;  // (smoothstep à bornes inversées : indéfini en GLSL)
      float coeur = 1.0 - smoothstep(0.0, 0.12 + vF * 0.1, r);
      float k = 1.0 + vF * 0.9;  // une fiche brille plus fort que la poussière de structure
      gl_FragColor = vec4(vC * g * vA * 0.9 * k + mix(vec3(1.0), uEveilC, vE * 0.75) * coeur * vA * (0.7 + vF * 0.6), g * vA);
    }`;
  // le courant : des traces fines qui s'allument au passage du front (aArrive = l'instant où le front atteint ce point)
  // un trait du courant = un ruban de 2 triangles tourné vers la caméra, de largeur fixe à l'écran (les lignes WebGL
  // font 1 pixel : trop fin pour se voir). aArrive = l'instant où le front atteint ce bout du trait.
  const VERT_C = `
    attribute vec3 aA; attribute vec3 aB; attribute vec2 aCote; attribute float aArrive; attribute vec3 aCouleur; attribute float aForce;
    uniform vec2 uRes; uniform float uLarg;
    varying float vArr; varying vec3 vC; varying float vF; varying float vLat;
    void main() {
      vec4 pa = projectionMatrix * modelViewMatrix * vec4(aA, 1.0), pb = projectionMatrix * modelViewMatrix * vec4(aB, 1.0);
      vec4 p = aCote.x < 0.5 ? pa : pb;
      vec2 sa = pa.xy / max(pa.w, 1e-4), sb = pb.xy / max(pb.w, 1e-4), d = (sb - sa) * uRes;
      float l = length(d); vec2 dir = l > 1e-5 ? d / l : vec2(1.0, 0.0);  // jamais de division par zéro (NaN → image noire)
      p.xy += vec2(-dir.y, dir.x) * aCote.y * 2.0 * uLarg / uRes * p.w;  // uLarg = demi-largeur en pixels
      vArr = aArrive; vC = aCouleur; vF = aForce; vLat = aCote.y; gl_Position = p;
    }`;
  const FRAG_C = `
    uniform float uTemps; varying float vArr; varying vec3 vC; varying float vF; varying float vLat;
    void main() {
      float d = uTemps - vArr;
      if (d < 0.0 || d > 2.6) discard;                       // pas encore atteint, ou éteint
      float front = exp(-d * 7.0);                          // le front : un trait blanc qui court
      float reste = exp(-d * 1.35) * 0.62;                   // la piste reste allumée un instant, puis s'éteint
      float gresil = 0.85 + 0.15 * sin(uTemps * 57.0 + vArr * 431.0);  // un léger grésillement électrique
      float bord = 1.0 - smoothstep(0.0, 1.0, abs(vLat)); bord *= bord;   // cœur net, bords doux
      vec3 c = mix(vC, vec3(1.0), front * 0.7 + (1.0 - abs(vLat)) * 0.15);
      // plus fort que 1 : la lueur (bloom) fait briller la piste au-dessus de la peau, sans l'élargir
      float I = clamp((front * 2.6 + reste * 1.1) * gresil * vF * bord, 0.0, 3.0);
      gl_FragColor = vec4(c * I, 1.0);
    }`;
  function matiere(peau, bord, opts = {}) {
    return new T.ShaderMaterial({
      vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, blending: T.AdditiveBlending, side: T.FrontSide,
      uniforms: { uTemps: { value: 0 }, uRespire: { value: opts.respire ?? 0.0006 }, uPeau: { value: new T.Color(peau) }, uBord: { value: new T.Color(bord) },
        uEveil: { value: opts.eveil ?? 1 }, uActif: { value: 0 }, uAlpha: { value: opts.alpha ?? 1 }, uChoisi: { value: 0 }, uVoile: { value: 1 }, uSon: { value: 0 } },
    });
  }
  const tache = (() => { // halo rond (le point lumineux de l'ouverture)
    const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d');
    const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.2, 'rgba(255,255,255,.8)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new T.CanvasTexture(c);
  })();

  // ------------------------------------------------------------ interface (options autour, survol, zoom, pied)
  const NS = 'http://www.w3.org/2000/svg';
  const ICONES = {
    apprendre: '<path d="M12 5v14M5 12h14"/><circle cx="12" cy="12" r="10"/>',
    fiches: '<rect x="3" y="4" width="8" height="7" rx="1.5"/><rect x="13" y="4" width="8" height="7" rx="1.5"/><rect x="3" y="13" width="8" height="7" rx="1.5"/><rect x="13" y="13" width="8" height="7" rx="1.5"/>',
    boite: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M3 12h18M11 12v2h2v-2"/>',
    graphe: '<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="8" r="2.5"/><circle cx="10" cy="18" r="2.5"/><path d="M8 7l8 1M7 8l2 8M12 17l5-7"/>',
    atlas: '<circle cx="12" cy="12" r="5"/><ellipse cx="12" cy="12" rx="10" ry="3.6" transform="rotate(-20 12 12)"/>',
    lobes: '<circle cx="8" cy="9" r="4.5"/><circle cx="16" cy="15" r="4.5"/><path d="M11 12l2 1"/>',
    evolution: '<path d="M3 12h4l3-8 4 16 3-8h4"/>',
    mutations: '<path d="M7 3c0 6 10 6 10 12s-10 6-10 6M17 3c0 6-10 6-10 12M8.5 7h7M8.5 17h7"/>',
    appareils: '<rect x="7" y="2.5" width="10" height="19" rx="2.2"/><path d="M11 18.5h2"/>',
    apparence: '<path d="M12 3a9 9 0 1 0 0 18c1.2 0 1.6-.9 1.2-1.8-.5-1 .2-2.2 1.4-2.2H17a4 4 0 0 0 4-4c0-5-4-10-9-10z"/><circle cx="7.5" cy="11" r="1.2"/><circle cx="10.5" cy="7" r="1.2"/><circle cx="15" cy="7.5" r="1.2"/>',
    nouveau: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M12 10v6M9 13h6"/>',
    projets: '<path d="M8 8l-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14"/>',
    journal: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6M9 12h6M9 16h4"/>',
    plus: '<circle cx="5.5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="18.5" cy="12" r="1.6"/>',
    reglages: '<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
  };
  const clic = (sel) => () => { const b = document.querySelector(sel); if (b) b.click(); };
  const E2 = () => window.S2BEcrins || {};  // les fenêtres centrées (cerveau3d_ecrins.js)
  // un appareil relié (téléphone) lit et envoie des liens; tout le reste se décide sur l'ordinateur (reseau_local.py le
  // refuse de toute façon). On n'y montre donc que ce qui marche, dans sa version téléphone (TASK-116 : avant, la Boîte à
  // outils et les Réglages répondaient « Not Found »).
  const distant = document.documentElement.hasAttribute('data-distant');
  const App = () => window.S2BAppareils || {};
  const BOITE = '98_BOITE_A_OUTILS_IA';
  const OPTIONS = [
    // TASK-088 · lois d'interface : 7 options au plus (Miller), Apprendre ressort (Von Restorff), le reste est rangé
    // dans « Plus » (Hick); Graphe et Atlas restent accessibles sans être mis de l'avant (demande d'OWNER)
    { cle: 'apprendre', nom: _t('Apprendre'), cote: -1, action: distant ? () => App().envoyerVideo() : clic('#btn-apprendre'), badge: '#badge-file', principale: true, fenetre: distant },
    { cle: 'fiches', nom: _t('Fiches'), cote: -1, action: () => (window.S2BEcrins ? window.S2BEcrins.fiches() : window.S2BTableau && window.S2BTableau.ouvrir()) },
    { cle: 'boite', nom: _t('Boîte à outils'), cote: -1,
      action: distant ? () => E2().fiches('boite', BOITE) : () => { E2().atelier && E2().atelier('boite'); clic('#btn-boite')(); } },
    { cle: 'evolution', nom: _t('Évolution'), cote: 1, action: clic('#btn-evolution') },
    { cle: 'mutations', nom: _t('Auto-amélioration'), cote: 1, action: clic('#btn-mutations'), badge: '#badge-mutations', si: () => !distant },
    { cle: 'reglages', nom: _t('Réglages'), cote: 1, action: clic('#btn-reglages') },
    { cle: 'plus', nom: _t('Plus'), cote: 1, action: () => menuPlus() },
  ];
  // « Plus » : par petits groupes (Miller), chaque entrée avec sa phrase d'aide
  const SUR_ORDI = new Set(['mutations', 'lobes', 'appareils', 'apparence', 'nouveau', 'projets', 'journal']);
  const PLUS = [
    // sur téléphone, la barre du bas garde 5 options (Fitts : de grandes cibles); Évolution et Mutations passent ici
    [_t('Suivi'), [
      ['evolution', _t('Évolution'), _t('niveaux, jalons, histoire'), clic('#btn-evolution'), 'petit'],
      ['mutations', _t('Auto-amélioration'), _t('améliorations proposées'), clic('#btn-mutations'), 'petit']]],
    [_t('Ton cerveau'), [
      ['lobes', _t('Cerveaux reliés'), _t('tes autres dossiers de notes'), () => listeLobes()],
      ['appareils', _t('Appareils'), _t('ton téléphone, tes autres ordinateurs'), clic('#btn-appareils')],
      ['apparence', _t('Apparence'), _t('couleurs, fonds, lumière'), clic('#btn-apparence')]]],
    [_t('Autres vues'), [
      ['graphe', _t('Graphe'), _t('le cerveau en neurones, 2D ou 3D'), () => window.S2BTableau && window.S2BTableau.fermer()],
      ['atlas', _t('Atlas'), _t('tes domaines en étoiles et planètes'), () => plonger(() => window.S2BAtlas && window.S2BAtlas.ouvrir())]]],
    [_t('Atelier'), [
      ['nouveau', _t('Nouveau cerveau'), _t('ou projet, depuis tes modèles'), clic('#btn-nouveau')],
      ['projets', _t('Mes projets'), _t('tes projets de code'), clic('#btn-projets')],
      ['journal', _t('Journal'), _t('activité et erreurs'), clic('#btn-journal')]]],
  ];
  const racine = elt('section', 'c3d'); racine.id = 'cerveau3d'; racine.hidden = true;
  racine.setAttribute('aria-label', _t('Ton cerveau en 3D : chaque point lumineux est une fiche'));
  const scene3d = elt('div', 'c3d-scene');
  const rayons = elt('div', 'c3d-rayons');
  const circuits = document.createElementNS(NS, 'svg'); circuits.classList.add('c3d-circuits');
  const options = elt('nav', 'c3d-options'); options.setAttribute('aria-label', _t('Ce que tu peux faire'));
  const noms = elt('div', 'c3d-noms');
  const survolBulle = elt('div', 'c3d-survol'); survolBulle.setAttribute('aria-live', 'polite');
  const zoomTete = elt('div', 'c3d-zoom-tete'); const zoomRetour = elt('button', 'c3d-retour'); zoomRetour.type = 'button'; zoomRetour.textContent = _t('← Tout le cerveau');
  const zoomListe = elt('aside', 'c3d-zoom-liste');
  const pied = elt('div', 'c3d-pied');
  // OWNER (« une barre de zoom… sur mon laptop j'ai de la misère à zoomer avec le pad ») : − glissière + et vue d'ensemble
  const zoomBarre = elt('div', 'c3d-zoombarre'); zoomBarre.setAttribute('role', 'group'); zoomBarre.setAttribute('aria-label', _t('Zoom'));
  const zMoins = elt('button', 'c3d-z-btn', '−'), zPlus = elt('button', 'c3d-z-btn', '+'), zVue = elt('button', 'c3d-z-vue');
  const zGlisse = elt('input', 'c3d-z-glisse');
  Object.assign(zGlisse, { type: 'range', min: '0', max: '100', step: '1', value: '30' });
  zGlisse.setAttribute('aria-label', _t('Zoom'));
  [zMoins, zPlus, zVue].forEach((b) => { b.type = 'button'; });
  zMoins.title = _t('Éloigner (touche −)'); zMoins.setAttribute('aria-label', _t('Éloigner'));
  zPlus.title = _t('Rapprocher (touche +)'); zPlus.setAttribute('aria-label', _t('Rapprocher'));
  zVue.title = _t('Vue d’ensemble'); zVue.setAttribute('aria-label', _t('Vue d’ensemble'));
  zVue.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="7"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/></svg>';  // recentrer (pas l'icône du plein écran)
  // OWNER (TASK-129) : la lumière et l'activité se règlent en regardant le cerveau, donc d'ici et pas dans une fenêtre qui le cache
  const zEq = elt('button', 'c3d-z-vue c3d-z-eq'); zEq.type = 'button'; zEq.title = _t('Lumière et activité du cerveau'); zEq.setAttribute('aria-label', zEq.title); zEq.setAttribute('aria-expanded', 'false');
  zEq.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3v7M6 15v6M12 3v2M12 10v11M18 3v10M18 18v3"/><circle cx="6" cy="12.5" r="2.4"/><circle cx="12" cy="7.5" r="2.4"/><circle cx="18" cy="15.5" r="2.4"/></svg>';
  zEq.addEventListener('click', (e) => { e.stopPropagation(); if (window.S2BEgaliseur) window.S2BEgaliseur.basculer(); });
  zoomBarre.append(zMoins, zGlisse, zPlus, zVue, zEq);
  const lobesBoite = elt('div', 'c3d-lobes'); lobesBoite.hidden = true;
  const plusBoite = elt('div', 'c3d-plus'); plusBoite.hidden = true; plusBoite.setAttribute('role', 'menu');
  // moments forts (loi peak-end) : une fiche apprise, une séance finie
  const fete = elt('button', 'c3d-fete'); fete.type = 'button'; fete.hidden = true;
  const attente = elt('div', 'c3d-attente'); attente.setAttribute('aria-hidden', 'true');  // réponse immédiate (Doherty)
  zoomTete.append(zoomRetour);
  racine.append(scene3d, attente, rayons, circuits, noms, options, survolBulle, zoomTete, zoomListe, lobesBoite, fete, zoomBarre, pied);
  document.body.appendChild(racine);
  document.body.appendChild(plusBoite);  // hors du cerveau : la vitre « Plus » passe au-dessus du voile

  const boutonsOptions = new Map();
  let ouvertureDue = 0, survolDu = 0;
  function construireOptions() {
    options.innerHTML = '';
    OPTIONS.forEach((op) => {
      if (op.si && !op.si()) return;
      const b = elt('button', `c3d-option c3d-${op.cote < 0 ? 'gauche' : 'droite'}${op.principale ? ' c3d-principale' : ''}`); b.type = 'button'; b.dataset.cle = op.cle;
      if (op.cle === 'plus') { b.setAttribute('aria-haspopup', 'menu'); b.setAttribute('aria-expanded', 'false'); }
      const rond = elt('span', 'c3d-rond'); rond.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONES[op.cle]}</svg>`;
      const pastille = elt('b', 'c3d-pastille'); pastille.hidden = true; rond.appendChild(pastille);
      b.append(rond, elt('span', 'c3d-option-nom', op.nom), elt('em', 'c3d-option-info'));
      b.addEventListener('click', (e) => {
        e.stopPropagation(); clearTimeout(ouvertureDue); clearTimeout(survolDu);
        if (op.cle !== 'plus') fermerPlus();
        const couvert = document.body.classList.contains('ecrin-ouvert');
        if (!op.fenetre && E2().depuis && E2().depuis(op.cle, b)) return;  // elle était ouverte : elle se referme
        // le cerveau réagit d'abord, la vitre en sort un instant après : ouverte tout de suite, elle cachait la réaction
        const joue = reagir(op.cle); if (!joue) impulsionOption(op.cle);
        if (joue && !couvert && !sansMouvement()) ouvertureDue = setTimeout(() => { if (E.ouvert) op.action(); }, tactile ? 240 : 340); else op.action();
      });
      // la souris posée sur le bouton suffit : c'est là qu'on voit le mieux la réaction, rien ne cache le cerveau
      b.addEventListener('pointerenter', (e) => { clearTimeout(survolDu); if (e.pointerType === 'mouse' && !document.body.classList.contains('ecrin-ouvert')) survolDu = setTimeout(() => reagir(op.cle, true), 130); });
      b.addEventListener('pointerleave', () => clearTimeout(survolDu));
      options.appendChild(b); boutonsOptions.set(op.cle, { b, op, pastille, info: b.querySelector('em') });
    });
    placerOptions();
  }
  // les pastilles (file d'attente, mutations) suivent celles de la barre
  function suivrePastilles() {
    boutonsOptions.forEach(({ op, pastille }) => {
      const src = op.badge && document.querySelector(op.badge);
      if (!src) return;
      const cache = src.hidden || !src.textContent.trim();
      if (pastille.hidden !== cache) pastille.hidden = cache;
      if (pastille.textContent !== src.textContent) pastille.textContent = src.textContent;
    });
  }
  function placerOptions() {
    const W = innerWidth, H = innerHeight, petit = W < 760;
    racine.classList.toggle('c3d-petit', petit);
    circuits.innerHTML = '';
    if (petit) return;  // téléphone : les options forment une barre en bas
    const cotes = { '-1': [], 1: [] };
    boutonsOptions.forEach((x) => cotes[x.op.cote].push(x));
    for (const [cote, liste] of Object.entries(cotes)) {
      const c = Number(cote), n = liste.length;
      liste.forEach((x, i) => {
        const y = H * (0.2 + (i + 0.5) * (0.66 / Math.max(1, n))), xx = c < 0 ? Math.max(70, W * 0.075) : Math.min(W - 70, W * 0.925);
        x.b.style.left = `${xx}px`; x.b.style.top = `${y}px`;
        x.ancre = [xx - c * 37, y - 6];
        // circuit : à l'horizontale vers le cerveau, puis en biais jusqu'à son bord
        const bordX = W / 2 + c * Math.min(W * 0.2, H * 0.36), cible = [bordX, H * 0.5 + (y - H * 0.53) * 0.62];
        const coude = [cible[0] + c * Math.abs(cible[1] - x.ancre[1]) * 0.9, x.ancre[1]];
        const entre = (coude[0] - x.ancre[0]) * -c > 0;
        const pts = entre ? [x.ancre, coude, cible] : [x.ancre, cible];
        const pl = document.createElementNS(NS, 'polyline'); pl.setAttribute('points', pts.map((p) => p.join(',')).join(' '));
        const pt = document.createElementNS(NS, 'circle'); pt.setAttribute('cx', cible[0]); pt.setAttribute('cy', cible[1]); pt.setAttribute('r', '2.5');
        circuits.append(pl, pt); x.trace = pl;
      });
    }
  }
  // un point lumineux court le long du circuit d'une option (clic, ou ce qui arrive par elle)
  function impulsionOption(cle) {
    const x = boutonsOptions.get(cle); if (!x || !x.trace || racine.hidden) return;
    const L2 = x.trace.getTotalLength(); const pt = document.createElementNS(NS, 'circle'); pt.setAttribute('r', '5'); pt.classList.add('c3d-etincelle');
    circuits.appendChild(pt); const t0 = performance.now();
    const pas = (t) => { const f = Math.min(1, (t - t0) / 650), q = x.trace.getPointAtLength(L2 * f); pt.setAttribute('cx', q.x); pt.setAttribute('cy', q.y); if (f < 1) requestAnimationFrame(pas); else pt.remove(); };
    requestAnimationFrame(pas);
  }
  function fermerPlus() { plusBoite.hidden = true; boutonsOptions.get('plus')?.b.setAttribute('aria-expanded', 'false'); E2().majVoile && E2().majVoile(); }
  function menuPlus() {
    if (!plusBoite.hidden) { fermerPlus(); return; }
    lobesBoite.hidden = true;
    plusBoite.innerHTML = '';
    const petit = racine.classList.contains('c3d-petit');
    PLUS.forEach(([titre, entrees]) => {
      const visibles = entrees.filter(([cle, , , , seul]) => !(cle === 'atlas' && !window.S2BAtlas) && !(distant && SUR_ORDI.has(cle)) && (seul !== 'petit' || petit));
      if (!visibles.length) return;
      const groupe = elt('div', 'c3d-plus-groupe'); groupe.setAttribute('role', 'group'); groupe.append(elt('h4', '', titre)); plusBoite.append(groupe);
      visibles.forEach(([cle, nom, aide, fn]) => {
        const b = elt('button', 'c3d-plus-item'); b.type = 'button'; b.setAttribute('role', 'menuitem');
        b.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONES[cle] || ICONES.plus}</svg>`;
        const txt = elt('span'); txt.append(elt('b', '', nom), elt('small', '', aide)); b.append(txt);
        b.addEventListener('click', (e) => {
          e.stopPropagation(); fermerPlus(); E2().depuis && E2().depuis(cle, boutonsOptions.get('plus')?.b);
          if (['nouveau', 'projets', 'journal'].includes(cle) && E2().atelier) E2().atelier(cle);
          fn();
        });
        groupe.append(b);
      });
    });
    plusBoite.hidden = false;
    if (E2().plus) E2().plus(plusBoite);
    boutonsOptions.get('plus')?.b.setAttribute('aria-expanded', 'true');
    plusBoite.querySelector('button')?.focus({ preventScroll: true });
  }
  document.addEventListener('click', (e) => { if (!plusBoite.hidden && !plusBoite.contains(e.target)) fermerPlus(); });
  function listeLobes() {
    if (!lobesBoite.hidden) { lobesBoite.hidden = true; return; }
    const d = (S().donnees && S().donnees()) || {};
    const lobes = d.lobes || [];
    lobesBoite.innerHTML = '';
    lobesBoite.append(elt('h3', '', _t('Cerveaux reliés')));
    if (!lobes.length) lobesBoite.append(elt('p', '', _t('Aucun pour l’instant. Relie un dossier que tu as déjà (notes, coffre Obsidian, documents) dans Réglages › Cerveaux.')));
    lobes.forEach((l) => {
      const b = elt('button', 'c3d-lobe'); b.type = 'button';
      b.append(elt('i'), elt('span', '', l.nom || l.id), elt('em', '', String(l.docs || l.documents || '')));
      b.querySelector('i').style.background = (S().couleurLobe && S().couleurLobe(l)) || th().peau;
      b.addEventListener('click', () => { lobesBoite.hidden = true; if (S().choisirVue) S().choisirVue(l.id); if (window.S2BTableau) window.S2BTableau.fermer(); });
      lobesBoite.append(b);
    });
    const reg = elt('button', 'c3d-lien', _t('Relier un autre dossier…')); reg.type = 'button';
    reg.addEventListener('click', () => { lobesBoite.hidden = true; clic('#btn-reglages')(); });
    lobesBoite.append(reg);
    lobesBoite.hidden = false;
  }
  document.addEventListener('pointerdown', (e) => { if (!lobesBoite.hidden && !lobesBoite.contains(e.target) && !e.target.closest('[data-cle="lobes"]')) lobesBoite.hidden = true; });

  // ------------------------------------------------------------ état
  const E = {
    eclats: [],  // éclats fins par sujet (arrivée d'un électron), 0..1, qui s'éteignent
    ouvert: false, pret: false, chargement: null, rendu: null, scene: null, camera: null, controles: null, composeur: null, bloom: null,
    cerveau: null, U: 1, regions: {}, actifs: [], surfaces: [], neurones: null, matN: null, attEtat: null, dendrites: null, liens: null, faisceaux: [],
    fl: null, point: null, neige: null, pos: [], fiches: [], ficheIndex: new Map(), regionDe: new Map(), categories: [],
    temps: 0, derniere: 0, debutIntro: 0, vol: null, zoom: null, survolRegion: null, survolFiche: -1, recherche: null, travail: null,
    mesures: [], qualite: null, donnees: null, signature: '', activite: 0, raf: 0, visible: true,
  };
  // recul de la caméra : tout le cerveau tient dans l'écran, en hauteur comme en largeur (téléphone debout compris)
  const regarder = () => { const a = innerWidth / Math.max(1, innerHeight), t = Math.tan(T.MathUtils.degToRad(16));
    return [0, 0.2, Math.max(innerWidth < 760 ? 3.9 : 3.35, 0.9 / (t * a))]; };

  // ------------------------------------------------------------ construction de la scène (une seule fois)
  const tactile = matchMedia('(pointer: coarse)').matches;
  const petitEcran = () => racine.classList.contains('c3d-petit');
  // la lueur (4 passes de flou plein écran) : jamais d'office sur un appareil léger; le choix explicite est respecté
  const avecLueur = () => R.lueur === 'oui' || (R.lueur && !(R.details === 'auto' && niveauDetails() === 'leger'));
  // la taille du cerveau à l'écran décide de la taille des points et de leur éclat : le même cerveau tient dans 360 px
  // de large sur un téléphone, et ses points s'y empilaient jusqu'au blanc
  function reglerLumiere() {
    if (!E.matN || !E.rendu) return;
    const d = Math.hypot(...regarder()), large = 1.6 * innerHeight / (2 * Math.tan(T.MathUtils.degToRad(16)) * d);  // px du cerveau
    const taille = Math.min(1, Math.max(0.5, large / 640));
    const n = (E.fiches || []).length, cote = 30 * 2.2 * taille / d;  // côté d'un point de fiche, en px
    const couverture = n * cote * cote * 0.35 / (large * large * 0.6);  // combien de points se superposent en moyenne
    const choix = eq('tout');
    E.eclat = Math.min(1.8, Math.min(1, Math.pow(0.4 / Math.max(0.05, couverture), 0.8)) * choix);
    // avec la lueur, chaque point déborde déjà de lumière : plus fin et moins fort, sinon les régions pleines éblouissent (OWNER, TASK-127)
    const doux = avecLueur() ? 0.8 : 1;
    E.matN.uniforms.uEchelle.value = E.rendu.getPixelRatio() * 2.2 * taille * doux * (0.25 + 0.75 * eq('taille'));
    E.matN.uniforms.uEclat.value = E.eclat * doux * eq('points');
    // les liens entre fiches passent tous par le milieu : sur un petit écran, 1500 traits additionnés faisaient une grande
    // tache blanche. Leur force suit donc le nombre de traits qui se superposent (en px réellement dessinés).
    const serres = (E.nLiens || 0) * 1.5 / Math.max(1, large * E.rendu.getPixelRatio()), sansLueur = !avecLueur();
    const forceLiens = Math.min(1, Math.max(0.1, (sansLueur ? 0.75 : 0.5) / Math.max(0.1, serres))) * choix;
    const liens = eq('liens');
    [[E.dendrites, Math.min(1, 0.4 + 0.6 * E.eclat) * Math.min(1, choix * 2)], [E.liens, forceLiens]].forEach(([x, f]) => {
      if (!x) return; x.userData.opacite = Math.min(1, x.userData.base * f) * liens;
      if (!E.intro && !(E.zoom && x === E.dendrites)) x.material.opacity = x.userData.opacite;
    });
    // sans la lueur, il n'y a pas non plus la correction des tons : la peau s'additionne telle quelle, on la baisse
    E.peauVue = Math.min(2, Math.min(1.2, (sansLueur ? 0.62 : 0.85) * choix) * eq('cerveau'));
    if (!E.intro) { E.actifs.forEach((m) => { m.uniforms.uVoile.value = E.peauVue; }); if (E.fl) E.fl.material.opacity = Math.min(1, liens * choix); }
    reglerEau();
  }
  function reglerEau() {  // l'eau : le dégradé, la neige marine; à part, les rayons et les reflets de la surface
    const f = eq('eau') * Math.min(1.5, eq('tout')), t = th(), fond = Math.min(1.6, 0.25 + 0.75 * f);
    if (E.fond) { const u = E.fond.material.uniforms; u.uForce.value = 2.6 * eq('rayons') * Math.min(1.5, eq('tout')); u.uEau1.value.set(t.eau1).multiplyScalar(fond); u.uEau2.value.set(t.eau2).multiplyScalar(fond); }
    if (E.scene && 'backgroundIntensity' in E.scene) E.scene.backgroundIntensity = fond;
    if (E.neige) E.neige.material.opacity = Math.min(1, 0.35 * f);
    rayons.style.opacity = eq('rayons') > 0 ? '' : '0';  // sinon la feuille de style décide (plus discrets derrière une fenêtre ouverte)
  }
  const appareilFaible = () => (navigator.hardwareConcurrency || 4) <= 4 || tactile;  // jamais la largeur : une fenêtre rétrécie n'est pas un ordinateur lent
  function niveauDetails() {
    if (R.details !== 'auto') return R.details;
    if (E.qualite) return E.qualite;
    return appareilFaible() ? 'leger' : 'normal';
  }
  async function construireScene() {
    if (E.chargement) return E.chargement;
    E.chargement = (async () => {
      const t = th(), detail = niveauDetails();
      const rendu = new T.WebGLRenderer({ antialias: detail !== 'leger', alpha: false, powerPreference: 'high-performance' });
      rendu.setPixelRatio(Math.min(detail === 'leger' ? 1.25 : 2, devicePixelRatio || 1));
      rendu.setSize(innerWidth, innerHeight);
      rendu.toneMapping = T.ACESFilmicToneMapping; rendu.toneMappingExposure = 0.22;
      scene3d.appendChild(rendu.domElement);
      const scene = new T.Scene();
      const camera = new T.PerspectiveCamera(32, innerWidth / innerHeight, 0.01, 100);
      const controles = new L.OrbitControls(camera, rendu.domElement);
      Object.assign(controles, { enableDamping: true, enablePan: false, minDistance: 1.1, maxDistance: 9, rotateSpeed: 0.6, zoomSpeed: 0.7 });
      const composeur = new L.EffectComposer(rendu);
      composeur.addPass(new L.RenderPass(scene, camera));
      const bloom = new L.UnrealBloomPass(new T.Vector2(innerWidth, innerHeight), 0.38, 0.5, 0.32);
      composeur.addPass(bloom); composeur.addPass(new L.OutputPass());
      Object.assign(E, { rendu, scene, camera, controles, composeur, bloom });
      eau();
      const gltf = await new L.GLTFLoader().loadAsync('/web/cerveau3d/' + (detail === 'leger' ? 'cerveau-leger' : 'cerveau') + '.glb');  // « '/web/ » : la démo en ligne le rend relatif
      const modele = gltf.scene;
      const boite = new T.Box3().setFromObject(modele), taille = new T.Vector3(), centre = new T.Vector3();
      boite.getSize(taille); boite.getCenter(centre);
      E.U = Math.max(taille.x, taille.y, taille.z); E.echelle = 1.6 / E.U;
      const cerveau = new T.Group(); cerveau.add(modele); modele.position.sub(centre);
      scene.add(cerveau); E.cerveau = cerveau; E.modele = modele;
      cerveau.scale.setScalar(E.echelle); cerveau.updateMatrixWorld(true);
      E.regions = {}; E.actifs = []; E.surfaces = [];
      modele.traverse((m) => {
        if (!m.isMesh) return;
        const c = classer(m.name);
        if (c.genre === 'cache') { m.visible = false; return; }
        const mat = matiere(t.peau, t.bord, { alpha: c.genre === 'cortex' ? 1 : c.genre === 'hippocampe' ? 3.2 : c.genre === 'profond' ? 1.6 : 0.8 });
        m.material = mat; m.userData.genre = c.genre; m.userData.region = c.region || c.genre; E.actifs.push(mat);
        if (c.genre === 'cortex' || c.genre === 'hippocampe') (E.regions[m.userData.region] ||= { nom: m.userData.region, meshes: [], categories: [] }).meshes.push(m);
        if (c.genre === 'cortex') E.surfaces.push(m);
      });
      Object.values(E.regions).forEach((r) => { const b = new T.Box3(); r.meshes.forEach((m) => b.expandByObject(m)); r.centre = b.getCenter(new T.Vector3()); r.local = cerveau.worldToLocal(r.centre.clone()); });
      // le point lumineux du début (l'ouverture)
      E.point = new T.Sprite(new T.SpriteMaterial({ map: tache, color: new T.Color(t.bord), blending: T.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0 }));
      E.point.scale.setScalar(0.16 * E.U); cerveau.add(E.point);
      camera.position.set(...regarder()); controles.target.set(0, 0, 0); controles.update();
      brancherSouris();
      E.pret = true; racine.classList.add('c3d-pret');
    })();
    return E.chargement;
  }
  // le fond : l'eau (plus claire en haut), des rayons de lumière qui descendent de la surface (brouillard volumétrique
  // simulé) et des caustiques qui ondulent en haut (TASK-105). Calculé dans un shader plein écran, derrière tout;
  // en détails « léger », l'ancien dégradé fixe reste. Mouvement réduit : la lumière reste, sans ondulation.
  const VERT_EAU = `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.9999, 1.0); }`;
  const FRAG_EAU = `
    uniform vec3 uEau1; uniform vec3 uEau2; uniform vec3 uLueur; uniform float uTemps; uniform vec2 uRes; uniform float uForce;
    varying vec2 vUv;
    vec2 h2(vec2 p) { p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3))); return fract(sin(p) * 43758.5453); }
    float bruit(vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
      float a = h2(i).x, b = h2(i + vec2(1.0, 0.0)).x, c = h2(i + vec2(0.0, 1.0)).x, d = h2(i + vec2(1.0, 1.0)).x;
      return mix(mix(a, b, u.x), mix(c, d, u.x), u.y); }
    // caustique : bord des cellules de Voronoï qui bougent (F2 - F1 petit = ligne lumineuse), deux échelles mêlées
    float cellules(vec2 p, float t) {
      vec2 i = floor(p), f = fract(p); float d1 = 8.0, d2 = 8.0;
      for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
        vec2 g = vec2(float(x), float(y)), o = h2(i + g); o = 0.5 + 0.42 * sin(t * 0.55 + 6.2831 * o);
        float d = length(g + o - f); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
      return pow(1.0 - smoothstep(0.0, 0.16, d2 - d1), 3.0);
    }
    void main() {
      vec2 px = vUv * uRes, asp = vec2(uRes.x / uRes.y, 1.0);
      // le dégradé d'avant (centre clair un peu au-dessus du milieu)
      float r = length((vUv - vec2(0.5, 0.6)) * asp) / 0.82;
      vec3 c = mix(uEau2, uEau1, smoothstep(0.02, 1.0, r));
      if (uForce <= 0.0) { gl_FragColor = vec4(c, 1.0); return; }  // éteints : rien à calculer
      // rayons : bandes inclinées, élargies vers le bas, qui respirent lentement
      float x = (vUv.x - 0.5) * asp.x + (1.0 - vUv.y) * 0.32;
      float rayons = 0.0;
      rayons += pow(0.5 + 0.5 * sin(x * 9.0 + sin(uTemps * 0.13) * 1.2), 6.0) * (0.55 + 0.45 * bruit(vec2(x * 3.0, uTemps * 0.06)));
      rayons += pow(0.5 + 0.5 * sin(x * 15.0 - uTemps * 0.09 + 2.0), 8.0) * 0.6;
      rayons *= smoothstep(0.05, 0.95, vUv.y) * (0.6 + 0.4 * bruit(vec2(x * 1.7 + 3.0, vUv.y * 2.0 - uTemps * 0.04)));
      // caustiques, seulement près de la surface
      vec2 q = vUv * asp * 13.0 + vec2(bruit(vUv * 4.0 + uTemps * 0.07), bruit(vUv * 4.0 - uTemps * 0.06)) * 1.4;
      float caus = cellules(q, uTemps) * 0.65 + cellules(q * 1.9 + 4.0, uTemps * 1.3) * 0.35;
      caus *= pow(smoothstep(0.52, 1.0, vUv.y), 1.7) * (0.55 + 0.45 * bruit(vUv * 2.5 + uTemps * 0.03));
      vec3 lum = uLueur * (rayons * 0.26 + caus * 0.16) * uForce;
      gl_FragColor = vec4(c + lum * (0.35 + length(c) * 2.4), 1.0);
    }`;
  function eau() {  // fond (l'eau, plus claire en haut) et neige marine
    const t = th(), c = document.createElement('canvas'); c.width = 512; c.height = 512; const x = c.getContext('2d');
    const g = x.createRadialGradient(256, 190, 10, 256, 230, 420); g.addColorStop(0, t.eau2); g.addColorStop(1, t.eau1);
    x.fillStyle = g; x.fillRect(0, 0, 512, 512); const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace;
    if (E.scene.background && E.scene.background.dispose) E.scene.background.dispose();
    if (E.fond) { E.scene.remove(E.fond); E.fond.geometry.dispose(); E.fond.material.dispose(); E.fond = null; }
    if (niveauDetails() === 'leger') E.scene.background = tex;
    else {
      tex.dispose(); E.scene.background = null;
      const doux = matchMedia('(prefers-reduced-motion: reduce)').matches;
      E.fond = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({
        vertexShader: VERT_EAU, fragmentShader: FRAG_EAU, depthWrite: false, depthTest: false,
        uniforms: { uEau1: { value: new T.Color(t.eau1) }, uEau2: { value: new T.Color(t.eau2) }, uLueur: { value: new T.Color(t.neige) },
          uTemps: { value: doux ? 12 : 0 }, uRes: { value: new T.Vector2(innerWidth, innerHeight) }, uForce: { value: 2.6 } },
      }));
      E.fond.frustumCulled = false; E.fond.renderOrder = -1000; E.fond.userData.fixe = doux;
      E.scene.add(E.fond);
    }
    if (E.neige) { E.scene.remove(E.neige); E.neige.geometry.dispose(); }
    const n = niveauDetails() === 'leger' ? 400 : 900, p = [], rnd = hasard(5);
    for (let i = 0; i < n; i++) p.push((rnd() - 0.5) * 6, (rnd() - 0.5) * 4, (rnd() - 0.5) * 4 - 0.5);
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(p, 3));
    E.neige = new T.Points(geo, new T.PointsMaterial({ color: t.neige, size: 0.012, transparent: true, opacity: 0.35, blending: T.AdditiveBlending, depthWrite: false }));
    E.scene.add(E.neige);
    document.documentElement.style.setProperty('--c3d-eau1', t.eau1); document.documentElement.style.setProperty('--c3d-eau2', t.eau2);
    document.documentElement.style.setProperty('--c3d-peau', t.peau); document.documentElement.style.setProperty('--c3d-bord', t.bord);    reglerEau();
  }

  // ------------------------------------------------------------ les données : catégories → régions, fiches → neurones
  // ce qu'on regarde se compte et s'ouvre selon le cerveau à l'écran : ses fiches, ou les documents d'un cerveau relié
  const compte = (n) => (E.vueLobe ? _tp(n, 'document') : _t('{0} fiches', n));
  const ouvrirPoint = (id) => { if (E.vueLobe) S().ouvrirDocument(E.vueLobe.id, id); else if (S().ouvrirFiche) S().ouvrirFiche(id); };
  function lier(d) {
    if (!E.pret || !d) return;
    E.donnees = d;
    const t = th(), regionsD = (d.regions || []).filter((r) => !r.lobe);
    const sig = JSON.stringify([E.vueLobe && E.vueLobe.id, R.couleur, niveauDetails(), regionsD.map((r) => [r.nom, r.fiches]), (d.neurones || []).length, (d.synapses || []).length]);
    if (sig === E.signature) return;
    E.signature = sig;
    E.categories = regionsD.map((r, k) => ({ nom: r.nom, libelle: r.libelle || r.nom, couleur: t.sujets[k % t.sujets.length], couleurApp: r.couleur, fiches: r.fiches || 0, region: ORDRE[k % ORDRE.length], k }));
    E.regionDe = new Map(E.categories.map((c) => [c.nom, c]));
    Object.values(E.regions).forEach((r) => { r.categories = []; });
    E.categories.forEach((c) => E.regions[c.region] && E.regions[c.region].categories.push(c));
    // la peau : une région habitée prend la couleur de sa catégorie; les autres dorment
    const stade = E.vueLobe ? Math.min(4, Math.log10(1 + (d.total || 0)) * 1.6) : (d.stade && d.stade.niveau) || 0, maturite = Math.min(1, 0.25 + stade * 0.19);
    E.maturite = maturite;
    // les couleurs des régions glissent vers leur nouvelle teinte (en ~1 s) au lieu de changer d'un coup
    const fondu = R.ouverture !== 'jamais';
    E.modele.traverse((m) => {
      if (!m.isMesh || !m.visible) return;
      const u = m.material.uniforms, g = m.userData.genre;
      let peau, bord = t.bord, eveil;
      if (g === 'cortex') {
        const c = (E.regions[m.userData.region] || {}).categories?.[0];
        peau = c ? c.couleur : t.peau; eveil = c ? Math.min(1, 0.45 + c.fiches / 18) : 0.22 + 0.25 * maturite;
      } else if (g === 'hippocampe' || g === 'profond') { peau = t.profond; eveil = g === 'hippocampe' ? 0.9 : 0.4; }
      else { peau = t.peau; eveil = g === 'cervelet' ? 0.2 + 0.5 * maturite : 0.3; }
      if (fondu) m.material.userData.cible = { peau: new T.Color(peau), bord: new T.Color(bord), eveil };
      else { u.uPeau.value.set(peau); u.uBord.value.set(bord); u.uEveil.value = eveil; m.material.userData.cible = null; }
    });
    if (fondu) E.teinte = 1.6;
    E.cerveau.scale.setScalar(E.echelle * (0.84 + 0.16 * maturite)); E.cerveau.updateMatrixWorld(true);
    construireNeurones(d, maturite);
  }
  function surfacePoint(m, rnd, out) {  // un point au hasard sur la surface d'une circonvolution (un peu sous la peau)
    const g = m.geometry, P = g.attributes.position, N = g.attributes.normal, I = g.index;
    const nt = I ? I.count / 3 : P.count / 3, tri = Math.floor(rnd() * nt);
    const a = I ? I.getX(tri * 3) : tri * 3, b = I ? I.getX(tri * 3 + 1) : tri * 3 + 1, c = I ? I.getX(tri * 3 + 2) : tri * 3 + 2;
    let r1 = rnd(), r2 = rnd(); if (r1 + r2 > 1) { r1 = 1 - r1; r2 = 1 - r2; }
    const v = new T.Vector3().fromBufferAttribute(P, a), w = new T.Vector3().fromBufferAttribute(P, b), u = new T.Vector3().fromBufferAttribute(P, c);
    v.multiplyScalar(1 - r1 - r2).addScaledVector(w, r1).addScaledVector(u, r2);
    const n = new T.Vector3().fromBufferAttribute(N, a);
    v.addScaledVector(n, -(0.002 + rnd() * 0.007) * E.U / Math.max(1e-6, m.matrixWorld.getMaxScaleOnAxis() / E.echelle));
    m.localToWorld(v); E.cerveau.worldToLocal(v); out.push(v.x, v.y, v.z);
  }
  function construireNeurones(d, maturite) {
    ['neurones', 'dendrites', 'liens', 'fl'].forEach((k) => { if (E[k]) { E.cerveau.remove(E[k]); E[k].geometry.dispose(); E[k].material.dispose(); E[k] = null; } });
    const t = th(), det = niveauDetails(), facteur = { leger: 0.45, normal: 0.75, riche: 1.1 }[det] || 0.75;
    const pos = [], coul = [], tailles = [], phases = [], etats = [], delais = [], sujets = [];
    const parRegion = new Map(); E.surfaces.forEach((m) => { const r = m.userData.region; (parRegion.get(r) || parRegion.set(r, []).get(r)).push(m); });
    const aires = E.surfaces.map((m) => (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3);
    const total = aires.reduce((a, b) => a + b, 0) || 1;
    const blanc = new T.Color('#ffffff');
    // 1. les neurones de structure (le tissu) : plus nombreux dans un cerveau mûr
    const nStruct = Math.round((700 + 5200 * maturite) * facteur), rnd = hasard(7);
    E.surfaces.forEach((m, k) => {
      const n = Math.round(nStruct * aires[k] / total), reg = E.regions[m.userData.region], cat = reg && reg.categories[0];
      const col = new T.Color(cat ? cat.couleur : t.neige).multiplyScalar(cat ? 0.75 : 0.45);
      for (let i = 0; i < n; i++) {
        surfacePoint(m, rnd, pos); coul.push(col.r, col.g, col.b); tailles.push(2.2 + rnd() * 2.4); phases.push(rnd()); etats.push(0);
        sujets.push(cat ? cat.k : -1); delais.push((cat ? (cat.k % 10) * 0.26 : 2.4) + rnd() * 1.1);
      }
    });
    // 2. une fiche = un neurone brillant, toujours au même endroit dans la région de sa catégorie
    E.fiches = []; E.ficheIndex = new Map();
    (d.neurones || []).forEach((f) => {
      const cat = E.regionDe.get(f.categorie); if (!cat) return;
      const meshes = parRegion.get(cat.region); if (!meshes || !meshes.length) return;
      const r2 = hasard(hacher(f.id)), m = meshes[Math.floor(r2() * meshes.length)];
      surfacePoint(m, r2, pos);
      const c = new T.Color(cat.couleur).lerp(blanc, 0.25); coul.push(c.r, c.g, c.b);
      tailles.push(f.type === 'element_ia' ? 26 : 30); phases.push(r2()); etats.push(1); sujets.push(cat.k);
      delais.push((cat.k % 10) * 0.26 + r2() * 1.1);
      const i = pos.length / 3 - 1; E.fiches.push({ i, id: f.id, titre: f.titre, cat, date: f.date || '', outil: f.type === 'element_ia' }); E.ficheIndex.set(f.id, i);
    });
    E.pos = pos;
    const geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
    geo.setAttribute('aCouleur', new T.Float32BufferAttribute(coul, 3));
    geo.setAttribute('aTaille', new T.Float32BufferAttribute(tailles, 1));
    geo.setAttribute('aPhase', new T.Float32BufferAttribute(phases, 1));
    E.attEtat = new T.Float32BufferAttribute(etats, 1); geo.setAttribute('aEtat', E.attEtat);
    geo.setAttribute('aDelai', new T.Float32BufferAttribute(delais, 1));
    geo.setAttribute('aSujet', new T.Float32BufferAttribute(sujets, 1));
    E.attEveil = new T.Float32BufferAttribute(new Float32Array(pos.length / 3).fill(-1e4), 1); geo.setAttribute('aEveil', E.attEveil); E.reperes = null;
    const ancien = E.matN && E.matN.uniforms;
    E.matN = new T.ShaderMaterial({ vertexShader: VERT_N, fragmentShader: FRAG_N, transparent: true, depthWrite: false, blending: T.AdditiveBlending,
      uniforms: { uTemps: { value: 0 }, uEchelle: { value: 1 }, uRecherche: { value: 0 }, uIntro: { value: ancien ? ancien.uIntro.value : 99 },
        uU: { value: E.U }, uEnvol: { value: ancien ? ancien.uEnvol.value : 1 }, uZoom: { value: 0 }, uSujetZoom: { value: -9 }, uSurvol: { value: -1 }, uEclat: { value: 1 }, uEveilC: { value: new T.Color('#ffffff') }, uEveilF: { value: 0 }, uEveilV: { value: 3 }, uEveilE: { value: 0 }, uBandes: { value: new Array(12).fill(0) } } });
    E.neurones = new T.Points(geo, E.matN); E.neurones.frustumCulled = false; E.cerveau.add(E.neurones);
    // 3. dendrites : chaque neurone se lie à ses voisins (plus de liens autour des fiches)
    const lignes = [], lc = [], cel = 0.05 * E.U, grille = new Map();
    const cle = (x, y, z) => `${Math.floor(x / cel)},${Math.floor(y / cel)},${Math.floor(z / cel)}`;
    const N = pos.length / 3;
    for (let i = 0; i < N; i++) { const k = cle(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]); (grille.get(k) || grille.set(k, []).get(k)).push(i); }
    const densite = (0.22 + 0.45 * maturite) * facteur, rd = hasard(11);
    // les liens sont rangés dans l'ordre où naissent les neurones : à l'ouverture, ils se tracent un après l'autre
    const ordre = Array.from({ length: N }, (_, i) => i).sort((a, b) => delais[a] - delais[b]);
    for (const i of ordre) {
      const fiche = etats[i] > 0.5;
      if (rd() > densite * (fiche ? 1.6 : 0.5)) continue;
      const rayon = (fiche ? 0.05 : 0.026) * E.U, max = fiche ? 5 : 2, x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
      const cx = Math.floor(x / cel), cy = Math.floor(y / cel), cz = Math.floor(z / cel), voisins = [];
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (let c = -1; c <= 1; c++) {
        (grille.get(`${cx + a},${cy + b},${cz + c}`) || []).forEach((j) => { if (j !== i && Math.hypot(pos[j * 3] - x, pos[j * 3 + 1] - y, pos[j * 3 + 2] - z) < rayon) voisins.push(j); });
      }
      for (let k = 0; k < Math.min(max, voisins.length); k++) {
        const j = voisins[Math.floor(rd() * voisins.length)], f = fiche ? 0.55 : 0.22;
        lignes.push(x, y, z, pos[j * 3], pos[j * 3 + 1], pos[j * 3 + 2]);
        lc.push(coul[i * 3] * f, coul[i * 3 + 1] * f, coul[i * 3 + 2] * f, coul[j * 3] * f, coul[j * 3 + 1] * f, coul[j * 3 + 2] * f);
      }
    }
    E.dendrites = lignesAdditives(lignes, lc, 0.55); E.cerveau.add(E.dendrites);
    // 4. les vrais liens entre fiches (mots en commun) : des courbes fines par l'intérieur
    const ll = [], llc = [];
    const delaiLien = (s) => Math.max(delais[E.ficheIndex.get(s.source && s.source.id ? s.source.id : s.source)] ?? 9, delais[E.ficheIndex.get(s.target && s.target.id ? s.target.id : s.target)] ?? 9);
    const montres = (d.synapses || []).slice(0, det === 'leger' ? 700 : 1500); E.nLiens = montres.length;
    montres.sort((a, b) => delaiLien(a) - delaiLien(b)).forEach((s) => {
      const a = E.ficheIndex.get(s.source && s.source.id ? s.source.id : s.source), b = E.ficheIndex.get(s.target && s.target.id ? s.target.id : s.target);
      if (a == null || b == null) return;
      const A = new T.Vector3(pos[a * 3], pos[a * 3 + 1], pos[a * 3 + 2]), B = new T.Vector3(pos[b * 3], pos[b * 3 + 1], pos[b * 3 + 2]);
      const mil = A.clone().add(B).multiplyScalar(0.5 * 0.7), c = new T.QuadraticBezierCurve3(A, mil, B).getPoints(10);
      for (let k = 0; k < c.length - 1; k++) { ll.push(c[k].x, c[k].y, c[k].z, c[k + 1].x, c[k + 1].y, c[k + 1].z); llc.push(coul[a * 3] * 0.35, coul[a * 3 + 1] * 0.35, coul[a * 3 + 2] * 0.35, coul[b * 3] * 0.35, coul[b * 3 + 1] * 0.35, coul[b * 3 + 2] * 0.35); }
    });
    E.liens = lignesAdditives(ll, llc, 0.8); E.cerveau.add(E.liens);
    // 5. faisceaux entre catégories (ce que parcourent les impulsions)
    E.faisceaux = [];
    const habitees = [...new Set(E.categories.map((c) => c.region))].map((r) => E.regions[r]).filter(Boolean);
    const fp = [], fc = [];
    habitees.forEach((a, i) => habitees.slice(i + 1).forEach((b) => {
      const c = courbe(a.local, b.local); E.faisceaux.push({ a, b, c });
      const pts = c.getPoints(30), ca = new T.Color(a.categories[0].couleur), cb = new T.Color(b.categories[0].couleur);
      for (let k = 0; k < pts.length - 1; k++) {
        fp.push(pts[k].x, pts[k].y, pts[k].z, pts[k + 1].x, pts[k + 1].y, pts[k + 1].z);
        const x = ca.clone().lerp(cb, k / 30).multiplyScalar(0.12 * maturite), y = ca.clone().lerp(cb, (k + 1) / 30).multiplyScalar(0.12 * maturite);
        fc.push(x.r, x.g, x.b, y.r, y.g, y.b);
      }
    }));
    E.fl = lignesAdditives(fp, fc, 1); E.cerveau.add(E.fl);
    E.delaiMax = delais.reduce((a, b) => Math.max(a, b), 0);
    // OWNER (25 déc.) : « quand je le rouvre, le cerveau apparaît vide, puis tout d'un coup plein ». Les fiches d'un
    // gros cerveau arrivent souvent après la fin de l'ouverture. La première fois qu'elles arrivent, elles naissent
    // donc toujours : chaque point s'allume puis se relie aux autres, vite, au lieu d'apparaître d'un coup.
    if (!E.ne && (d.neurones || []).length) {
      E.ne = true;
      const enRetard = E.naissance && E.naissance.envol === 1 && E.tempsIntro - E.naissance.t0 > 1.2;
      if (R.ouverture !== 'jamais' && (!E.naissance || enRetard)) naitre(E.intro ? 1.3 : 1.7, 0.3);
    }
    reglerLumiere();
    if (E.naissance) suivreNaissance();
    preparerCircuits(facteur);
    if (E.recherche) appliquerRecherche(E.recherche, E.suggestions);
    majNoms(true); majPied();
  }
  // ------------------------------------------------------------ circuits électriques (TASK-088, OWNER : « les circuits
  // électriques qui se promènent dans le cerveau quand il y a de l'activité »). Chaque région a un petit réseau de
  // points sous sa peau, reliés à leurs plus proches voisins; une activité fait courir un front qui se ramifie dans ce
  // réseau en traces coudées, comme un circuit imprimé qui s'allume, puis s'éteint.
  let MAX_SEG = 7000;  // 2200 en détails légers : chaque trait passe dans la carte graphique à chaque image, allumé ou non
  function preparerCircuits(facteur) {
    if (E.courant) { E.cerveau.remove(E.courant); E.courant.geometry.dispose(); E.courant.material.dispose(); }
    MAX_SEG = niveauDetails() === 'leger' ? 2200 : 7000;
    const g = new T.BufferGeometry(), V = MAX_SEG * 6;
    const att = (nom, n, plein) => { const a = new T.BufferAttribute(new Float32Array(V * n), n); if (plein != null) a.array.fill(plein); a.setUsage(T.DynamicDrawUsage); g.setAttribute(nom, a); };
    att('position', 3, 0); att('aA', 3); att('aB', 3); att('aArrive', 1, -1e4); att('aCouleur', 3); att('aForce', 1);
    const cote = new Float32Array(V * 2), motif = [[0, -1], [1, -1], [1, 1], [0, -1], [1, 1], [0, 1]];
    for (let i = 0; i < MAX_SEG; i++) motif.forEach(([x, y], k) => { cote[(i * 6 + k) * 2] = x; cote[(i * 6 + k) * 2 + 1] = y; });
    g.setAttribute('aCote', new T.BufferAttribute(cote, 2));
    const pr = E.rendu.getPixelRatio();
    const m = new T.ShaderMaterial({ vertexShader: VERT_C, fragmentShader: FRAG_C, transparent: true, depthWrite: false, depthTest: false, side: T.DoubleSide, blending: T.AdditiveBlending,
      uniforms: { uTemps: { value: E.temps || 0 }, uRes: { value: new T.Vector2(innerWidth * pr, innerHeight * pr) }, uLarg: { value: 1.1 * pr } } });
    E.courant = new T.Mesh(g, m); E.courant.frustumCulled = false; E.cerveau.add(E.courant); E.curseur = 0; E.sale = null;
    // le réseau de chaque région : ~140 points (moins en détails légers), chacun lié à ses 4 plus proches voisins
    E.circuits = {};
    Object.values(E.regions).forEach((r, k) => {
      const rnd = hasard(31 + k), pts = [], n = Math.round(300 * Math.max(0.6, facteur));
      for (let i = 0; i < n; i++) surfacePoint(r.meshes[Math.floor(rnd() * r.meshes.length)], rnd, pts);
      const V = []; for (let i = 0; i < pts.length; i += 3) V.push(new T.Vector3(pts[i], pts[i + 1], pts[i + 2]));
      const proches = V.map((a, i) => V.map((b, j) => [j, a.distanceToSquared(b)]).filter(([j]) => j !== i).sort((x, y) => x[1] - y[1]).slice(0, 5));
      // pas de longues pistes à travers la région : on garde les voisins à moins de 2,2 fois la distance habituelle
      const med = proches.map((v) => v[0][1]).sort((x, y) => x - y)[Math.floor(proches.length / 2)] || 0;
      const voisins = proches.map((v) => v.filter(([, d]) => d < med * 4.8).map(([j]) => j));
      E.circuits[r.nom] = { V, voisins };
    });
  }
  function trace(a, b, ta, tb, couleur, force) {  // un trait du courant, allumé de ta (en a) à tb (en b)
    const i = E.curseur; E.curseur = (i + 1) % MAX_SEG;
    const g = E.courant.geometry.attributes;
    for (let k = 0; k < 6; k++) {
      const v = i * 6 + k, bout = g.aCote.array[v * 2] > 0.5;
      g.aA.array.set([a.x, a.y, a.z], v * 3); g.aB.array.set([b.x, b.y, b.z], v * 3);
      g.position.array.set(bout ? [b.x, b.y, b.z] : [a.x, a.y, a.z], v * 3);
      g.aArrive.array[v] = bout ? tb : ta; g.aCouleur.array.set([couleur.r, couleur.g, couleur.b], v * 3); g.aForce.array[v] = force;
    }
    // la partie du tampon à renvoyer à la carte graphique (seulement ce qui a changé)
    if (!E.sale) E.sale = { de: i, a: i }; else if (i < E.sale.de) E.sale = { de: 0, a: MAX_SEG - 1 }; else E.sale.a = Math.max(E.sale.a, i);
  }
  // une piste coudée de a à b (deux traits, un angle) : l'allure d'un circuit plutôt que d'une ligne droite
  function piste(a, b, ta, tb, couleur, force) {
    if (Math.random() < 0.3) { trace(a, b, ta, tb, couleur, force); return; }
    const axe = Math.floor(Math.random() * 3), coude = a.clone(); coude.setComponent(axe, b.getComponent(axe));
    const l1 = a.distanceTo(coude), l2 = coude.distanceTo(b), tm = ta + (tb - ta) * l1 / Math.max(1e-9, l1 + l2);
    trace(a, coude, ta, tm, couleur, force); trace(coude, b, tm, tb, couleur, force);
  }
  // un circuit qui s'allume dans une région : un front part de quelques points et se ramifie de voisin en voisin
  function circuit(region, couleur, force = 1, retard = 0, sources = 2) {
    const C = E.circuits && E.circuits[region]; if (!C || !E.courant) return;
    const col = new T.Color(couleur).lerp(new T.Color('#ffffff'), 0.3), vitesse = 0.42 * E.U, t0 = E.temps + retard;
    const vus = new Set(), file = [];
    for (let s = 0; s < sources; s++) { const i = Math.floor(Math.random() * C.V.length); if (!vus.has(i)) { vus.add(i); file.push([i, t0 + s * 0.08, 0]); } }
    let n = 0; const max = Math.round(120 + 110 * force), profMax = 12 + Math.round(force * 6);
    while (file.length && n < max) {
      const [i, t, prof] = file.shift(); if (prof >= profMax) continue;
      const libres = C.voisins[i].filter((j) => !vus.has(j)); if (!libres.length) continue;
      const branches = prof < 3 ? 2 : (Math.random() < 0.3 ? 2 : 1);
      for (let b = 0; b < Math.min(branches, libres.length); b++) {
        const j = libres.splice(Math.floor(Math.random() * libres.length), 1)[0]; vus.add(j);
        const tb = t + C.V[i].distanceTo(C.V[j]) / vitesse;
        piste(C.V[i], C.V[j], t, tb, col, Math.min(1, force) * (1 - 0.6 * prof / profMax)); n++;
        file.push([j, tb, prof + 1]);
      }
    }
  }
  // un courant qui file d'une région à l'autre le long d'un faisceau : un trait qui zigzague un peu, avec des épines
  function eclair(c, couleur, duree, force = 1) {
    if (!E.courant) return;
    const col = new T.Color(couleur).lerp(new T.Color('#ffffff'), 0.4), n = 40, t0 = E.temps, amp = 0.008 * E.U;
    for (let brin = 0; brin < 2; brin++) {
      let prec = c.getPoint(0);
      for (let k = 1; k <= n; k++) {
        const u = k / n, p = c.getPoint(u), cloche = Math.sin(Math.PI * u);
        if (k < n) p.add(new T.Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).multiplyScalar(amp * 2 * cloche * (brin ? 1.6 : 1)));
        const ta = t0 + duree * (k - 1) / n, tb = t0 + duree * u;
        trace(prec, p, ta, tb, col, force * (brin ? 0.35 : 0.85));
        if (!brin && k % 7 === 3 && Math.random() < 0.6) {  // une épine : une petite branche qui part et meurt
          const e = p.clone().add(new T.Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).multiplyScalar(amp * 4));
          trace(p, e, tb, tb + 0.06, col, force * 0.5);
        }
        prec = p;
      }
    }
  }
  // chaque option a sa région : la vitre de l'option sort de là
  const REGION_OPTION = { apprendre: 'hippocampe', fiches: 'temporal_L', boite: 'frontal_moy_L', evolution: 'parietal_R',
    mutations: 'cingulaire_R', reglages: 'central_R', plus: 'occipital_R', apparence: 'occipital_L', fiche: 'temporal_R',
    journal: 'frontal_inf_R', projets: 'frontal_sup_L', nouveau: 'insula_L', lobes: 'parietal_L', appareils: 'central_L' };
  // ---------- une réaction par bouton (TASK-139). OWNER : « quand on touche à Apprendre, Fiches, Boîte à outils… il faut qu'il
  // s'active un peu, mais pas pareil à chaque fois, il faut que ça soit unique à chaque tâche ». Chacune montre ce que fait le
  // bouton, avec ce que le cerveau a déjà : ses points, ses courants, un petit mouvement. Rien de posé par-dessus.
  const cloche = (x, de, duree) => { const u = (x - de) / duree; return u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u) ** 2; };
  const relier = (a, b, couleur, duree, force) => { const A = E.regions[a], B = E.regions[b]; if (A && B) eclair(courbe(A.local, B.local), couleur, duree, force); };
  const COUPS = [0, 0.38, 0.76];
  const toucher = (region, force) => (E.regions[region]?.meshes || []).forEach((m) => { const u = m.material.uniforms.uActif; u.value = Math.max(u.value, force); });
  const regionOutils = () => { const f = E.fiches.find((x) => x.outil); return f ? f.cat.region : 'frontal_moy_L'; };
  const REACTIONS = {
    // Apprendre : tout converge vers la mémoire, et le cerveau inspire
    apprendre: { couleur: '#f2c94c', duree: 1.9, chute: 4.4, point: (p) => 1.05 * (1 - p.rayon),
      courants: (c, f) => { [...PERCEPTION.images, ...PERCEPTION.voix].forEach((r, i) => plusTard(i * 0.1, () => relier(r, 'hippocampe', c, 0.55, 0.9 * f))); circuit('hippocampe', c, 1.1 * f, 0.75, 3); },
      geste: (x) => ({ s: 0.04 * cloche(x, 0, 1.9), x: -0.05 * cloche(x, 0, 1.9) }) },
    // Fiches : une vague passe d'un sujet à l'autre, de gauche à droite, comme si on les feuilletait
    fiches: { couleur: '#bff1ff', duree: 1.9, chute: 5, point: (p) => 1.15 * p.x,
      courants: (c, f) => habitees().slice(0, niveauDetails() === 'leger' ? 4 : 8).forEach((r, i, l) => circuit(r.nom, r.categories[0].couleur, 0.6 * f, 1.05 * i / l.length, 1)),
      geste: (x) => ({ y: 0.2 * Math.sin(x * Math.PI * 2 / 1.9) * cloche(x, -0.4, 2.7) }) },
    // Boîte à outils : trois petits coups secs : les outils répondent, et chaque coup fait une onde autour
    boite: { couleur: '#b896ff', gain: 1.7, duree: 1.7, chute: 2.7, point: (p) => { const d = COUPS[Math.floor(p.sort * 2.999)]; return p.outil ? d : p.pres < 0.42 ? d + p.pres * 0.8 : null; },
      courants: (c, f) => { COUPS.forEach((d) => plusTard(d, () => toucher(regionOutils(), 0.55 * f))); ['frontal_moy_L', 'central_L', 'frontal_inf_L'].forEach((r, i) => circuit(r, c, 0.7 * f, COUPS[i], 2)); },
      geste: (x) => { const coup = COUPS.reduce((s, d) => s + cloche(x, d, 0.42), 0); return { x: 0.055 * coup, s: -0.015 * coup }; } },
    // Évolution : les fiches se rallument dans l'ordre où elles sont arrivées, et le cerveau grandit un peu
    evolution: { couleur: '#6ee7a8', duree: 2.3, chute: 1.5, point: (p) => (p.fiche ? 1.6 * p.rang : null),
      courants: (c, f) => habitees('y').slice(0, 5).forEach((r, i) => plusTard(0.15 + i * 0.28, () => relier('hippocampe', r.nom, c, 0.5, 0.6 * f))),
      geste: (x) => ({ s: -0.03 * cloche(x, 0, 1.1) + 0.035 * cloche(x, 0.7, 1.6) }) },
    // Auto-amélioration : une double hélice monte, et les deux moitiés s'échangent des courants
    mutations: { couleur: '#ff9fd8', duree: 2.1, chute: 3, point: (p) => { const d = ((p.angle - p.y * Math.PI * 2.4) % Math.PI + Math.PI) % Math.PI; return Math.min(d, Math.PI - d) < 0.42 ? 1.2 * p.y : null; },
      courants: (c, f) => ['temporal', 'frontal_moy', 'parietal'].forEach((r, i) => plusTard(0.1 + i * 0.3, () => { relier(`${r}_L`, `${r}_R`, c, 0.5, 0.75 * f); relier(`${r}_R`, `${r}_L`, '#9fd8ff', 0.5, 0.75 * f); })),
      liens: (x) => 0.8 * cloche(x, 0, 2.1), geste: (x) => ({ y: 0.24 * cloche(x, 0, 2.1), z: 0.03 * Math.sin(x * 3) * cloche(x, 0, 2.1) }) },
    // Réglages : un trait passe de haut en bas, et le cerveau tourne par crans, comme un bouton qu'on ajuste
    reglages: { couleur: '#b9c7ff', duree: 1.7, chute: 7, point: (p) => 1.15 * (1 - p.y),
      courants: () => {}, geste: (x) => ({ y: 0.075 * [0.02, 0.48].reduce((s, d) => s + T.MathUtils.smoothstep(x, d, d + 0.34), 0) * (1 - T.MathUtils.smoothstep(x, 1, 1.7)) }) },
    // Plus : trois points, l'un après l'autre
    plus: { couleur: '#e6f4ff', gain: 1.35, duree: 1.5, chute: 3.6, point: (p) => { for (let i = 0; i < 3; i++) { const d = Math.hypot(p.x - (0.22 + i * 0.28), (p.y - 0.5) * 0.8); if (d < (i === 1 ? 0.19 : 0.12)) return i * 0.3 + d * 0.8; } return null; },
      courants: (c, f) => plusTard(0.3, () => toucher('hippocampe', 0.8 * f)), geste: (x) => ({ z: 0.036 * Math.sin(x * Math.PI * 2 / 1.5) * cloche(x, -0.3, 2.1) }) },
  };
  // les régions qui ont des fiches, de gauche à droite (ou de bas en haut)
  const habitees = (axe = 'x') => [...new Set(E.categories.map((c) => c.region))].map((r) => E.regions[r]).filter((r) => r && r.categories.length).sort((a, b) => a.local[axe] - b.local[axe]);
  /** Où est chaque point, une fois pour toutes : gauche-droite, bas-haut, loin de la mémoire, autour de l'axe, rang d'arrivée. */
  function reperes() {
    if (E.reperes) return E.reperes;
    const P = E.pos, n = P.length / 3, min = [1e9, 1e9, 1e9], max = [-1e9, -1e9, -1e9];
    for (let i = 0; i < P.length; i++) { const k = i % 3; if (P[i] < min[k]) min[k] = P[i]; if (P[i] > max[k]) max[k] = P[i]; }
    const h = E.regions.hippocampe ? E.regions.hippocampe.local : new T.Vector3((min[0] + max[0]) / 2, (min[1] + max[1]) / 2, (min[2] + max[2]) / 2);
    const l = Array.from({ length: n }, (_, i) => { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2];
      return { x: (x - min[0]) / (max[0] - min[0] || 1), y: (y - min[1]) / (max[1] - min[1] || 1), angle: Math.atan2(z - (min[2] + max[2]) / 2, x - (min[0] + max[0]) / 2),
        rayon: Math.hypot(x - h.x, y - h.y, z - h.z), sort: (Math.sin(i * 12.9898) * 43758.5453 % 1 + 1) % 1, fiche: false, outil: false, rang: 0 }; });
    const loin = l.reduce((m, p) => Math.max(m, p.rayon), 1e-6); l.forEach((p) => { p.rayon /= loin; });
    const dates = E.fiches.slice().sort((a, b) => a.date.localeCompare(b.date)); dates.forEach((f, i) => { l[f.i].fiche = true; l[f.i].rang = i / dates.length; l[f.i].outil = f.outil; });
    if (E.fiches.filter((f) => f.outil).length < 6) l.forEach((p) => { p.outil = p.x < 0.45 && p.y > 0.55; });  // pas encore d'outils : l'avant gauche répond
    // le milieu des outils : l'onde de la Boîte à outils part de là
    const o = l.map((p, i) => (p.outil ? i : -1)).filter((i) => i >= 0), m = [0, 1, 2].map((k) => o.reduce((s, i) => s + P[i * 3 + k], 0) / Math.max(1, o.length));
    l.forEach((p, i) => { p.pres = Math.hypot(P[i * 3] - m[0], P[i * 3 + 1] - m[1], P[i * 3 + 2] - m[2]) / loin; });
    return (E.reperes = l);
  }
  const sansMouvement = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  /** Vrai si le cerveau réagit (ou réagit déjà à ce bouton). */
  function reagir(cle, survol = false) {
    const r = REACTIONS[cle], f = Math.min(1.5, eq('reactions'));
    if (!r || !f || !E.pret || !E.ouvert || E.intro || E.zoom || !E.attEveil || document.body.classList.contains('veille')) return false;
    const avant = E.reaction;
    if (avant && avant.suite === cle) return true;
    if (avant && avant.suite && avant.cle === cle) { avant.suite = null; avant.sort = null; E.matN.uniforms.uEveilF.value = avant.f * (avant.r.gain || 1); return true; }  // revenu au premier à temps
    if (avant && !avant.suite && avant.cle === cle && E.temps - avant.t0 < (survol ? r.duree + 1.5 : r.duree)) return true;
    if (avant && avant.cle !== cle && E.temps - avant.t0 > 0.05 && E.temps - avant.t0 < avant.r.duree) {  // la lueur d'avant s'efface d'abord (un dixième de seconde)
      avant.suite = cle; if (avant.sort == null) avant.sort = E.temps; relancer(); return true;
    }
    return commencer(cle, r, f);
  }
  function commencer(cle, r, f) {
    const t0 = E.temps; E.reaction = { cle, r, f, t0 }; E.vifJusqua = performance.now() + (r.duree + 1) * 1000;
    const a = E.attEveil.array; reperes().forEach((p, i) => { const d = r.point(p); a[i] = d == null ? -1e4 : t0 + d; }); E.attEveil.needsUpdate = true;
    const u = E.matN.uniforms; u.uEveilC.value.set(r.couleur); u.uEveilF.value = f * (r.gain || 1); u.uEveilV.value = r.chute;
    r.courants(r.couleur, Math.min(1, f)); impulsionOption(cle); relancer();
    return true;
  }
  // OWNER (TASK-152) : « c'est saccadé… on veut ça fluide ». Passer d'un bouton à l'autre coupait le mouvement d'avant net : treize
  // degrés en une image. Le cerveau ne saute plus jamais vers un geste : il y va comme tiré par un ressort amorti, qui garde son
  // élan quand le geste change. Calcul exact : même résultat à 30, 60 ou 240 images par seconde, et jamais de dépassement fou.
  const VIF = 13;
  function ressort(p, cle, cible, force, dt) {
    const d = (p[cle] || 0) - cible, v = (p.v[cle] || 0), c = v + force * d, e = Math.exp(-force * dt);
    p[cle] = cible + (d + c * dt) * e; p.v[cle] = (v - force * c * dt) * e;
    return p[cle];
  }
  const pose = () => ({ x: 0, y: 0, z: 0, s: 0, ombre: 0, fils: 0, v: {} });
  const suivreGeste = (p, r, x, f, dt) => { const g = r ? r.geste(x) : {}; ['x', 'y', 'z', 's'].forEach((k) => ressort(p, k, (g[k] || 0) * f, VIF, dt)); return p; };
  /** Le petit mouvement de la réaction, ajouté à celui du cerveau; revient toujours exactement à zéro. */
  function gesteDuMoment(t, dt) {
    const p = (E.pose ||= pose());
    let e = E.reaction;
    if (e && e.suite) {  // un autre bouton : la lueur d'avant s'éteint en un dixième de seconde, puis la suivante part
      const reste = 1 - (t - e.sort) / 0.1;
      if (reste > 0) E.matN.uniforms.uEveilF.value = e.f * (e.r.gain || 1) * reste;
      else { commencer(e.suite, REACTIONS[e.suite], e.f); e = E.reaction; }
    }
    const ailleurs = E.zoom || E.intro || !E.matN;  // entré dans une région : la lumière est rendue tout de suite, le geste finit en douceur
    if (e && (t - e.t0 > e.r.duree + 0.5 || ailleurs)) e = E.reaction = null;
    if (!e && !E.poseVive) return p;
    if (ailleurs && (p.ombre || p.fils)) { p.ombre = p.fils = p.v.ombre = p.v.fils = 0; if (E.matN) E.matN.uniforms.uEveilE.value = 0; reglerLumiere(); }
    const x = e ? t - e.t0 : 0, calme = sansMouvement();
    suivreGeste(p, e && !calme ? e.r : null, x, e ? e.f : 0, dt);
    // ce qui ne réagit pas baisse, puis revient : points (dans le dessin), peau, fils
    const ombre = Math.max(0, ressort(p, 'ombre', e ? (1 - T.MathUtils.smoothstep(x, e.r.duree - 0.5, e.r.duree + 0.3)) * Math.min(1, e.f) : 0, VIF, dt));
    const fils = ressort(p, 'fils', e ? (e.r.liens ? e.r.liens(x) * e.f : -0.4 * ombre) : 0, VIF, dt);
    E.poseVive = true;
    if (!e && ['x', 'y', 'z', 's', 'ombre', 'fils'].every((k) => Math.abs(p[k]) < 2e-4 && Math.abs(p.v[k] || 0) < 2e-3)) {  // arrivé : exactement à sa place
      E.pose = null; E.poseVive = false; if (E.matN) E.matN.uniforms.uEveilE.value = 0; reglerLumiere(); return pose();
    }
    if (ailleurs) return p;
    E.matN.uniforms.uEveilE.value = ombre;
    E.actifs.forEach((m) => { m.uniforms.uVoile.value = E.peauVue * (1 - 0.24 * ombre); });
    if (E.liens) E.liens.material.opacity = Math.max(0, Math.min(1, E.liens.userData.opacite * (1 + fils)));
    if (E.dendrites) E.dendrites.material.opacity = E.dendrites.userData.opacite * (1 - 0.3 * ombre);
    return p;
  }
  /** Pour les essais : le mouvement image par image d'une suite de boutons ([[seconde, bouton]…]), sans rien dessiner. */
  function trajet(suite, duree, images = 60) {
    const p = pose(), l = []; let r = null, t0 = 0, i = 0;
    for (let n = 0; n <= duree * images; n++) {
      const t = n / images; while (i < suite.length && suite[i][0] <= t) { r = REACTIONS[suite[i][1]]; t0 = suite[i][0]; i++; }
      suivreGeste(p, r && t - t0 <= r.duree + 0.5 ? r : null, t - t0, 1, 1 / images); l.push([p.x, p.y, p.z, p.s]);
    }
    return l;
  }
  function eveilOption(cle) {
    if (!E.pret || !E.ouvert) return null;
    const nom = REGION_OPTION[cle] || 'hippocampe', r = E.regions[nom] || E.regions.hippocampe; if (!r) return null;
    const couleur = { apprendre: '#f2c94c', fiches: '#6fe3ff', boite: '#b69cff', evolution: '#6ee7a8', mutations: '#ff8fd0', reglages: '#9fb4ff' }[cle] || th().bord;
    if (!reagir(cle) && eq('reactions')) {  // les entrées de « Plus », une fiche : la région s'allume, sans plus
      circuit(r.nom, couleur, 1.4, 0, 3);
      if (r.nom !== 'hippocampe' && E.regions.hippocampe) eclair(courbe(E.regions.hippocampe.local, r.local), couleur, 0.45, 1);
    }
    const q = r.local.clone(); E.cerveau.localToWorld(q); q.project(E.camera);
    return { x: (q.x + 1) / 2 * innerWidth, y: (1 - q.y) / 2 * innerHeight };
  }
  function plusTard(delai, fn) { (E.minuteries ||= []).push({ t: E.temps + delai, fn }); }
  function lignesAdditives(p, c, opacite) {
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.setAttribute('color', new T.Float32BufferAttribute(c, 3));
    const l = new T.LineSegments(g, new T.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: opacite, blending: T.AdditiveBlending, depthWrite: false }));
    l.userData.opacite = l.userData.base = opacite; l.frustumCulled = false; return l;
  }
  function courbe(a, b) { const m = a.clone().add(b).multiplyScalar(0.5 * 0.35); return new T.CatmullRomCurve3([a, a.clone().lerp(m, 0.55), m, b.clone().lerp(m, 0.55), b]); }

  // ------------------------------------------------------------ impulsions et éveil des régions
  // OWNER (16 déc.) : ni boules de lumière ni « petits spermatozoïdes » : des circuits électriques. Une impulsion est un
  // courant qui file le long d'un faisceau; à l'arrivée (fin), la région d'arrivée s'allume en circuit.
  function impulsion(c, couleur, duree = 1.5, fin) {
    if (!E.pret) return;
    eclair(c, couleur, duree);
    if (fin) plusTard(duree, fin);
  }
  function allumer(region, force = 1) {
    // la région ne s'allume plus en grosse tache : à peine un voile, et ce sont ses neurones qui scintillent finement
    (E.regions[region]?.meshes || []).forEach((m) => { const u = m.material.uniforms.uActif; u.value = Math.max(u.value, force * 0.25); });
    const c = E.categories.find((x) => x.region === region); if (c) E.eclats[c.k % 12] = Math.max(E.eclats[c.k % 12] || 0, Math.min(1, force * 0.7));
    circuit(region, c ? c.couleur : th().bord, Math.min(1.4, force), 0, force > 1 ? 3 : 2);
  }
  const inverse = (c) => new T.CatmullRomCurve3(c.points.slice().reverse());
  function entre(regA, regB, couleur, duree = 1.4, fin) {
    const a = E.regions[regA], b = E.regions[regB]; if (!a || !b) return;
    impulsion(courbe(a.local, b.local), new T.Color(couleur || th().bord), duree, () => { allumer(regB, 0.9); fin && fin(); });
  }
  const regionsCategorie = (nom) => { const c = E.regionDe.get(nom); return c ? c.region : null; };
  // ce qui se passe dans la file d'attente (travaux.py → /api/evenements → s2b-travail)
  window.addEventListener('s2b-travail', (ev) => {
    const e = ev.detail || {}; if (!E.pret) return;
    const opt = boutonsOptions.get('apprendre');
    if (e.type === 'debut') E.seance = { appris: 0, cats: new Set() };
    if (e.type === 'debut' || e.type === 'element') {
      E.travail = { source: e.source, texte: _t('préparation'), etape: 0 };
      if (opt) opt.b.classList.add('vivant');
      impulsionOption('apprendre'); setTimeout(() => allumer('hippocampe', 1.1), 600);
    } else if (e.type === 'etape') {
      E.travail = { ...(E.travail || {}), etape: e.etape, texte: e.texte || '' };
      const h = 'hippocampe', c = th();
      if (e.etape === 1) { impulsionOption('apprendre'); setTimeout(() => allumer(h, 1), 600); }
      else if (e.etape === 2) PERCEPTION.voix.forEach((r, i) => setTimeout(() => entre(r, h, c.profond), i * 300));
      else if (e.etape === 3) PERCEPTION.images.forEach((r, i) => setTimeout(() => entre(r, h, c.profond), i * 300));
      else if (e.etape === 4) PERCEPTION.analyse.forEach((r, i) => setTimeout(() => { entre(h, r, c.bord); setTimeout(() => entre(r, h, c.profond), 900); }, i * 260));
      else if (e.etape === 5) allumer(h, 1.4);
    } else if (e.type === 'reussi') {
      const cat = String(e.fiche || '').split('/')[0], reg = regionsCategorie(cat), info = E.regionDe.get(cat);
      if (reg) entre('hippocampe', reg, info.couleur, 1.4, () => {
        E.faisceaux.filter((f) => f.a.nom === reg || f.b.nom === reg).slice(0, 3).forEach((f, i) => setTimeout(() => {
          const autre = f.a.nom === reg ? f.b : f.a; impulsion(f.a.nom === reg ? f.c : inverse(f.c), new T.Color(info.couleur), 1.5, () => allumer(autre.nom, 0.7));
        }, i * 260));
      });
      E.travail = null;
      if (!E.seance) E.seance = { appris: 0, cats: new Set() };
      E.seance.appris += 1; if (info) E.seance.cats.add(cat);
      feter(info ? _t('Nouvelle fiche dans {0}', info.libelle) : _t('Nouvelle fiche apprise'), info ? () => zoomer(cat) : null, 5200);
    } else if (e.type === 'fin' || e.type === 'echec' || e.type === 'hors_sujet') {
      if (e.type === 'fin' && opt) opt.b.classList.remove('vivant');
      E.travail = null;
      if (e.type === 'fin' && E.seance && E.seance.appris) {
        // la fin d'une séance : tout le cerveau s'illumine doucement, une région après l'autre
        const n = E.seance.appris, cats = [...E.seance.cats];
        E.categories.forEach((c, i) => setTimeout(() => allumer(c.region, 0.8), 400 + i * 180));
        setTimeout(() => feter(n > 1 ? _t('Traitement terminé : {0} nouvelles fiches', n) : _t('Traitement terminé : 1 nouvelle fiche'),
          cats.length === 1 ? () => zoomer(cats[0]) : null, 7000), 900);
      }
      if (e.type === 'fin') E.seance = null;
    }
    majPied();
  });

  // ------------------------------------------------------------ souris : survol, clic, zoom
  const ray = new T.Raycaster();
  function viser(x, y) {
    const r = E.rendu.domElement.getBoundingClientRect();
    ray.setFromCamera(new T.Vector2(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1), E.camera);
    ray.params.Points.threshold = 0.022 * (E.zoom ? 0.55 : 1);  // en unités du monde (le cerveau fait 1,6)
    let fiche = -1;
    if (E.neurones) {
      // pendant une recherche, seules les fiches trouvées répondent : les autres sont éteintes mais encore là, et la souris les
      // attrapait (OWNER : « j'ai cherché poulet… sur un des points, c'était pas du poulet »)
      const touches = ray.intersectObject(E.neurones, false).filter((h) => E.attEtat.array[h.index] > 0.5 && (!E.recherche || E.rechercheIds.has(h.index))
        && (!E.zoom || Math.abs(E.neurones.geometry.attributes.aSujet.array[h.index] - E.zoom.k) < 0.5));
      if (touches.length) fiche = touches.reduce((a, b) => (b.distanceToRay < a.distanceToRay ? b : a)).index;  // le point le plus près du curseur, pas le premier en profondeur
    }
    const meshes = Object.values(E.regions).flatMap((g) => g.meshes);
    const h = ray.intersectObjects(meshes, false)[0];
    return { fiche, region: h ? h.object.userData.region : null };
  }
  function brancherSouris() {
    const can = E.rendu.domElement;
    let bas = null;
    can.addEventListener('pointermove', (e) => {
      E.vifJusqua = performance.now() + 900;
      if (document.body.classList.contains('veille')) return;
      if (e.pointerType !== 'mouse') return;  // un doigt ne survole pas : il tourne le cerveau (chercher la fiche sous le doigt à chaque mouvement saccadait)
      const v = viser(e.clientX, e.clientY); survoler(v, e.clientX, e.clientY);
    });
    can.addEventListener('pointerleave', () => survoler({ fiche: -1, region: null }));
    can.addEventListener('pointerdown', (e) => { bas = [e.clientX, e.clientY]; E.vifJusqua = performance.now() + 900; });
    can.addEventListener('pointerup', (e) => {
      if (!bas || Math.hypot(e.clientX - bas[0], e.clientY - bas[1]) > 6) return;  // c'était une rotation
      if (document.body.classList.contains('veille')) return;
      const v = viser(e.clientX, e.clientY);
      // au doigt, vu de loin, un point est plus petit que le doigt : une fiche s'ouvrait au hasard. On entre d'abord dans la
      // région (sa liste s'ouvre), puis on touche la fiche voulue
      if (v.fiche >= 0 && (E.zoom || e.pointerType === 'mouse' || !v.region)) { const f = E.fiches.find((x) => x.i === v.fiche); if (f) ouvrirPoint(f.id); return; }
      const c = v.region && (E.regions[v.region] || {}).categories?.[0];
      if (c && (!E.zoom || E.zoom.region !== v.region)) zoomer(c);
      else if (!v.region && E.zoom) zoomer(null);
    });
    can.addEventListener('dblclick', () => { if (E.zoom) zoomer(null); });
  }
  function survoler(v, x, y) {
    const a = E.attEtat && E.attEtat.array;
    if (a && E.survolFiche >= 0 && a[E.survolFiche] === 3) a[E.survolFiche] = E.recherche && E.rechercheIds && E.rechercheIds.has(E.survolFiche) ? 2 : 1;
    E.survolFiche = v.fiche;
    if (a && v.fiche >= 0) a[v.fiche] = 3;
    if (a) E.attEtat.needsUpdate = true;
    const reg = v.region && E.regions[v.region], cats = reg ? reg.categories : [];
    E.survolRegion = cats.length ? v.region : null;
    if (!E.zoom) Object.values(E.regions).forEach((r) => r.meshes.forEach((m) => { m.material.uniforms.uChoisi.value = r.nom === E.survolRegion ? 0.7 : 0; }));
    E.rendu.domElement.style.cursor = v.fiche >= 0 || (cats.length && !E.zoom) ? 'pointer' : '';
    if (v.fiche >= 0) {
      const f = E.fiches.find((z) => z.i === v.fiche);
      survolBulle.style.setProperty('--c', f ? f.cat.couleur : th().bord);
      survolBulle.innerHTML = ''; survolBulle.append(elt('b', '', f ? f.titre : ''), elt('small', '', E.vueLobe ? _t('clique pour ouvrir le document') : _t('clique pour ouvrir la fiche')));
    } else if (cats.length && !E.zoom) {
      const c = cats[0];
      survolBulle.style.setProperty('--c', c.couleur);
      survolBulle.innerHTML = '';
      survolBulle.append(elt('b', '', cats.map((z) => z.libelle).join(' · ')), elt('small', '', _t('{0} · {1} · clique pour entrer', compte(cats.reduce((s, z) => s + z.fiches, 0)), nomRegion(v.region))));
    } else { survolBulle.classList.remove('vu'); return; }
    if (tactile) return;  // au doigt : pas de bulle (elle restait affichée à l'endroit d'avant)
    if (x == null) return;  // survolé depuis la liste : le point s'allume, l'étiquette n'a pas de place à elle
    survolBulle.style.left = `${x}px`; survolBulle.style.top = `${y}px`;
    survolBulle.classList.add('vu');
  }
  function zoomer(cat) {
    const r = cat && E.regions[cat.region];
    E.zoom = r ? { region: cat.region, k: cat.k, cat } : null;
    Object.values(E.regions).forEach((x) => x.meshes.forEach((m) => { const u = m.material.uniforms; u.uAlpha.value = r && x !== r ? 0.12 : 1; u.uChoisi.value = r && x === r ? 0.6 : 0; }));
    E.matN.uniforms.uZoom.value = r ? 1 : 0; E.matN.uniforms.uSujetZoom.value = r ? cat.k : -9;
    if (E.dendrites) E.dendrites.material.opacity = r ? 0.22 : E.dendrites.userData.opacite;
    let cible = new T.Vector3();
    if (r) {
      E.tour = 0; E.reaction = null; E.cerveau.rotation.set(0, 0, 0); E.cerveau.updateMatrixWorld(true);
      const avant = E.fiches.filter((f) => f.cat.k === cat.k).map((f) => E.cerveau.localToWorld(new T.Vector3(E.pos[f.i * 3], E.pos[f.i * 3 + 1], E.pos[f.i * 3 + 2]))).sort((a, b) => b.z - a.z).slice(0, 8);
      if (!avant.length) avant.push(r.centre.clone());
      avant.forEach((v3) => cible.add(v3)); cible.multiplyScalar(1 / avant.length);
    }
    const dir = r ? new T.Vector3(cible.x * 0.6, cible.y * 0.4 + 0.1, 1).normalize() : null;
    E.vol = { t: 0, duree: 1.6, de: E.camera.position.clone(), vers: r ? cible.clone().addScaledVector(dir, 2.1) : new T.Vector3(...regarder()), cibleDe: E.controles.target.clone(), cibleVers: r ? cible : new T.Vector3() };
    survolBulle.classList.remove('vu');
    racine.classList.toggle('c3d-zoom', !!r);
    if (r) {
      zoomRetour.innerHTML = ''; zoomRetour.style.setProperty('--c', cat.couleur);
      zoomRetour.append(document.createTextNode(_t('← Tout le cerveau')), elt('b', '', ` · ${cat.libelle} · ${compte(cat.fiches)}`));
      remplirListe(cat);
    }
  }
  zoomRetour.addEventListener('click', () => zoomer(null));
  function remplirListe(cat) {
    zoomListe.innerHTML = '';
    const d = E.donnees || {};
    const liste = (d.neurones || []).filter((f) => f.categorie === cat.nom).sort((a, b) => String(b.date || '').localeCompare(String(a.date || '')));
    zoomListe.style.setProperty('--c', cat.couleur);
    zoomListe.append(elt('h3', '', cat.libelle), elt('p', '', `${compte(liste.length)} · ${nomRegion(cat.region)}`));
    const ul = elt('ul');
    liste.slice(0, E.vueLobe ? 300 : 60).forEach((f) => {
      const li = elt('li'); const b = elt('button', '', f.titre); b.type = 'button';
      b.addEventListener('click', () => ouvrirPoint(f.id));
      b.addEventListener('mouseenter', () => { const i = E.ficheIndex.get(f.id); if (i != null) survoler({ fiche: i, region: null }); });
      li.append(b); ul.append(li);
    });
    if (liste.length > 60 && !E.vueLobe) { const plus = elt('button', 'c3d-lien', _t('Voir les {0} fiches', liste.length)); plus.type = 'button'; plus.addEventListener('click', () => (E2().fiches ? E2().fiches('fiches', cat.nom) : window.S2BTableau && window.S2BTableau.ouvrir())); ul.append(plus); }
    zoomListe.append(ul);
  }

  // ------------------------------------------------------------ recherche (la recherche de la barre allume les fiches)
  let minuterieRecherche = 0;
  const champ = document.getElementById('recherche');
  if (champ) champ.addEventListener('input', () => {
    clearTimeout(minuterieRecherche);
    const q = champ.value.trim();
    minuterieRecherche = setTimeout(async () => {
      if (!q) { appliquerRecherche(null); return; }
      try { const r = await (await fetch(`/api/chercher?q=${encodeURIComponent(q)}&n=60`, { cache: 'no-store' })).json(); const l = E.vueLobe ? (r.lobes || []).filter((x) => x.lobe === E.vueLobe.id) : r.resultats || r.fiches || [], forts = l.filter((x) => !x.moins); appliquerRecherche((forts.length ? forts : l).map((x) => x.chemin || x.id), !forts.length); } catch { /* */ }
    }, 260);
  });
  function appliquerRecherche(ids, suggestions = false) {
    E.recherche = ids && ids.length ? ids : null; E.suggestions = !!(E.recherche && suggestions);
    if (!E.attEtat) return;
    const a = E.attEtat.array; E.rechercheIds = new Set();
    E.fiches.forEach((f) => { const vu = E.recherche && E.recherche.includes(f.id); a[f.i] = vu ? 2 : 1; if (vu) E.rechercheIds.add(f.i); });
    E.attEtat.needsUpdate = true; E.matN.uniforms.uRecherche.value = E.recherche ? 1 : 0;
    const cats = new Set(E.fiches.filter((f) => E.rechercheIds.has(f.i)).map((f) => f.cat.region));
    Object.values(E.regions).forEach((r) => r.meshes.forEach((m) => { m.material.uniforms.uAlpha.value = E.recherche && !cats.has(r.nom) ? 0.35 : (E.zoom && E.zoom.region !== r.nom ? 0.12 : 1); }));
    majPied();
  }

  // ------------------------------------------------------------ noms toujours visibles (réglage) et pied
  function majNoms(refaire) {
    if (R.noms !== 'toujours' || !E.pret || racine.hidden) { noms.innerHTML = ''; return; }
    if (refaire || noms.children.length !== E.categories.length) {
      noms.innerHTML = '';
      E.categories.forEach((c) => { const e = elt('div', 'c3d-nom'); e.style.setProperty('--c', c.couleur); e.textContent = c.libelle; noms.appendChild(e); });
    }
    E.categories.forEach((c, i) => {
      const r = E.regions[c.region], e = noms.children[i]; if (!r || !e) return;
      const p = r.local.clone(); E.cerveau.localToWorld(p); p.project(E.camera);
      e.style.left = `${(p.x + 1) / 2 * innerWidth}px`; e.style.top = `${(1 - p.y) / 2 * innerHeight}px`;
    });
  }
  let minuterieFete = 0;
  function feter(texte, action, duree) {
    fete.textContent = texte; fete.hidden = false; fete.classList.remove('sort'); fete.classList.toggle('cliquable', !!action);
    fete.onclick = action ? () => { fete.hidden = true; action(); } : null;
    clearTimeout(minuterieFete);
    minuterieFete = setTimeout(() => { fete.classList.add('sort'); setTimeout(() => { fete.hidden = true; }, 600); }, duree);
  }
  function majPied() {
    const d = E.donnees || {}, n = (d.neurones || []).length, k = E.categories.length;
    pied.innerHTML = '';
    const pouls = elt('i', 'c3d-pouls');
    if (E.travail) {
      // la progression se voit (goal-gradient) : étape n sur 5, une barre qui avance, et la file qui reste
      pied.classList.add('actif');
      const et = Math.max(0, Math.min(5, E.travail.etape || 0)), file = (document.querySelector('#badge-file')?.textContent || '').trim();
      pied.append(pouls, elt('b', '', _t('En train d’apprendre')), document.createTextNode(` · ${et ? _t('étape {0} sur 5', et) : _t('préparation')}${E.travail.texte && et ? ' · ' + E.travail.texte : ''}`));
      if (file && file !== '0') pied.append(document.createTextNode(` · ${_t('{0} en attente', file)}`));
      const barre = elt('span', 'c3d-progres'); const rempli = elt('i'); rempli.style.width = `${Math.max(6, et * 20)}%`; barre.append(rempli); pied.append(barre);
    } else if (E.recherche && E.suggestions) {
      pied.classList.remove('actif');
      pied.append(elt('b', '', _t('Aucun résultat exact')), document.createTextNode(` · ${_t('les suggestions brillent dans le cerveau')}`));
    } else if (E.recherche) {
      pied.classList.remove('actif');
      pied.append(elt('b', '', E.vueLobe ? (E.rechercheIds && E.rechercheIds.size === 1 ? _t('1 document trouvé') : _t('{0} documents trouvés', E.rechercheIds ? E.rechercheIds.size : 0)) : E.rechercheIds && E.rechercheIds.size === 1 ? _t('1 fiche trouvée') : _t('{0} fiches trouvées', E.rechercheIds ? E.rechercheIds.size : 0)), document.createTextNode(` · ${_t('elles brillent dans le cerveau')}`));
    } else if (E.vueLobe) {  // un cerveau relié à l'écran : on dit lequel, et comment revenir au sien (jamais « Ton cerveau : 0 fiches »)
      pied.classList.remove('actif');
      const revenir = elt('button', 'c3d-pied-retour', _t('Revenir à mon cerveau')); revenir.type = 'button';
      revenir.addEventListener('click', () => S().choisirVue('tout'));
      pied.append(pouls, elt('b', '', E.vueLobe.nom), document.createTextNode(` · ${_tp(d.total || 0, 'document')} · ${k > 1 ? _t('{0} dossiers', k) : _t('{0} dossier', k)}`), revenir);
    } else if (!E.donnees) {  // pas encore lu, ou lecture ratée : on ne connaît pas le nombre de fiches
      const echec = S().lecture && S().lecture().echec;
      pied.classList.remove('actif'); pied.append(pouls, elt('b', '', echec ? _t('Ton cerveau ne répond pas') : _t('Lecture de ton cerveau…')));
      if (echec) { const re = elt('button', 'c3d-pied-retour', _t('Réessayer')); re.type = 'button'; re.addEventListener('click', () => S().reessayer()); pied.append(re); }
    } else {
      pied.classList.remove('actif');
      pied.append(pouls, elt('span', 'c3d-pied-debut', _t('Ton cerveau : ')), elt('b', '', _t('{0} fiches', n)), document.createTextNode(` · ${k > 1 ? _t('{0} sujets', k) : _t('{0} sujet', k)}`));
      if (d.stade && d.stade.nom) pied.append(document.createTextNode(` · ${d.stade.nom}`));
    }
    if (!E.vueLobe && boutonsOptions.get('fiches')?.info) boutonsOptions.get('fiches').info.textContent = n ? String(n) : '';  // « Fiches » compte toujours les siennes
  }

  // ------------------------------------------------------------ ouverture (point lumineux → neurones → cerveau)
  function doitOuvrir() {
    if (R.ouverture === 'jamais' || new URLSearchParams(location.search).get('ouverture') === '0') return false;
    if (R.ouverture === 'toujours') return true;
    try { if (sessionStorage.getItem('s2b-c3d-ouvert')) return false; sessionStorage.setItem('s2b-c3d-ouvert', '1'); } catch { /* */ }
    return true;
  }
  function lancerOuverture(apres = 0.7) {
    E.debutIntro = (E.tempsIntro || 0) + apres; E.intro = true;
    E.naissance = { t0: E.debutIntro, vitesse: 1, envol: 1 }; suivreNaissance();
  }
  // la naissance des neurones : chacun s'allume à son tour (aDelai), et les liens se tracent dans le même ordre
  function naitre(vitesse, envol) { E.naissance = { t0: (E.tempsIntro || 0) + 0.15, vitesse, envol }; suivreNaissance(); }
  function suivreNaissance() {
    const n = E.naissance; if (!n || !E.matN) return;
    const tn = Math.max(0, ((E.tempsIntro || 0) - n.t0) * n.vitesse), fin = (E.delaiMax || 3.5) + 1.7;
    E.matN.uniforms.uIntro.value = tn; E.matN.uniforms.uEnvol.value = n.envol;
    const part = Math.min(1, Math.max(0, (tn - 0.5) / Math.max(0.5, fin - 1.2)));
    [E.dendrites, E.liens].forEach((x) => { if (x) x.geometry.setDrawRange(0, Math.floor(x.geometry.attributes.position.count * part / 2) * 2); });
    if (tn > fin) {
      E.naissance = null; E.matN.uniforms.uIntro.value = 99;
      [E.dendrites, E.liens].forEach((x) => x && x.geometry.setDrawRange(0, Infinity));
    }
  }

  // ------------------------------------------------------------ musique et voix
  // S2B.audio() : ce que la musique fait (veille.js); activite(n) : un niveau de 0 à 1 (ex. une voix qui parle).
  let activiteExterne = 0, activiteDate = 0;
  function audio() {
    const a = R.musique && S().audio ? S().audio() : null;
    return a && a.actif ? a : null;
  }

  // ------------------------------------------------------------ la boucle
  function image(now) {
    E.raf = 0;
    if (!E.ouvert || !E.pret || document.hidden) return;
    if (document.body.classList.contains('atlas-ouvert')) return;  // l'Atlas couvre tout : on ne dessine plus dessous
    // téléphone : une vitre couvre presque tout l'écran; une fois ouverte, on ne redessine plus derrière (elle répond mieux)
    if (petitEcran() && document.body.classList.contains('ecrin-ouvert')) {
      if (!E.couvertDepuis) E.couvertDepuis = now;
      if (now - E.couvertDepuis > 900) return;  // relancé à la fermeture (observateur de la page)
    } else E.couvertDepuis = 0;
    // au repos, un appareil tactile dessine 30 images régulières par seconde (moins de chaleur, pas de saccades);
    // sous le doigt, pendant l'ouverture ou un vol de caméra : toutes les images
    if (tactile && !E.intro && !E.vol && !E.naissance && now > (E.vifJusqua || 0) && now - (E.derniere || 0) < 27) { E.raf = requestAnimationFrame(image); return; }
    const brut = Math.max(0, (now - (E.derniere || now)) / 1000); E.derniere = now;
    const dt = Math.min(0.05, brut); E.temps += dt;
    E.tempsIntro = (E.tempsIntro || 0) + Math.min(0.25, brut);  // l'ouverture garde sa durée même sur une machine lente
    const t = E.temps;
    E.actifs.forEach((m) => { m.uniforms.uTemps.value = t; m.uniforms.uActif.value *= Math.pow(0.25, dt); });
    if (E.matN) E.matN.uniforms.uTemps.value = t;
    if (E.fond && !E.fond.userData.fixe) E.fond.material.uniforms.uTemps.value = t;
    // ouverture
    // l'ouverture se joue même si les fiches ne sont pas encore arrivées (gros cerveau : avant, elle était sautée et
    // le cerveau apparaissait tout allumé d'un coup); les fiches naîtront à leur arrivée (suivreNaissance)
    if (E.intro) {
      const ti = E.tempsIntro - E.debutIntro;
      const voile = T.MathUtils.smoothstep(ti, 2.6, 5.2);
      E.actifs.forEach((m) => { m.uniforms.uVoile.value = voile * (E.peauVue || 1); });
      [E.dendrites, E.liens].forEach((x) => x && (x.material.opacity = x.userData.opacite * T.MathUtils.smoothstep(ti, 3.6, 5.6)));
      if (E.fl) E.fl.material.opacity = T.MathUtils.smoothstep(ti, 4, 6) * Math.min(1, eq('liens') * eq('tout'));
      // le point lumineux respire lentement (moins d'une fois par seconde), puis s'efface en douceur
      E.point.material.opacity = ti < 0 ? 0.8 + 0.12 * Math.sin(t * 2.2) : 0.92 * (1 - T.MathUtils.smoothstep(ti, 0.2, 2.4));
      E.point.scale.setScalar(E.U * (ti < 0 ? 0.16 + 0.015 * Math.sin(t * 2.2) : 0.16 + T.MathUtils.smoothstep(ti, 0, 2.4) * 0.3));
      if (ti > 7) { E.intro = false; E.point.material.opacity = 0; E.actifs.forEach((m) => { m.uniforms.uVoile.value = E.peauVue || 1; }); reglerLumiere(); }
    }
    if (E.naissance) suivreNaissance();
    if (E.teinte > 0) {  // les régions prennent leur teinte en douceur
      E.teinte -= dt; const k = 1 - Math.exp(-dt * 3.2);
      E.actifs.forEach((m) => { const c = m.userData.cible; if (!c) return; const u = m.uniforms;
        u.uPeau.value.lerp(c.peau, k); u.uBord.value.lerp(c.bord, k); u.uEveil.value += (c.eveil - u.uEveil.value) * k;
        if (E.teinte <= 0) { u.uPeau.value.copy(c.peau); u.uBord.value.copy(c.bord); u.uEveil.value = c.eveil; m.userData.cible = null; } });
    }
    // musique : chaque région suit sa bande de notes, les basses font battre le cerveau
    const a = audio(), vivace = eq('courants');
    const voix = performance.now() - activiteDate < 400 ? activiteExterne : 0;
    // OWNER : « quand il suit la musique, les effets sont trop éblouissants ». Maintenant : des valeurs lissées
    // (montée en ~0,15 s, descente en ~0,6 s : plus d'éclairs d'une image à l'autre), une lueur plafonnée, des
    // étincelles rares, et l'intensité suit le curseur « Courants » de l'égaliseur.
    const force = Math.min(1.3, vivace);
    const lisser = (ancien, cible) => ancien + (cible - ancien) * (1 - Math.exp(-dt * (cible > ancien ? 7 : 1.8)));
    let cibleBat = voix * 0.6;
    if (a) {
      const bandes = a.bandes || [];
      E.son = E.son || [];
      E.categories.forEach((c, i) => {
        const v = E.son[i] = lisser(E.son[i] || 0, Math.min(1, bandes[i % 12] || 0) * 0.32 * force);
        (E.regions[c.region]?.meshes || []).forEach((m) => { m.material.uniforms.uSon.value = v * 0.3; });
      });
      cibleBat = Math.max(cibleBat, ((a.basse || 0) * 0.6 + (a.coup || 0) * 0.4) * force);
      // OWNER : « comme un battement de cœur qui suit le beat, mais on le voit pas assez ». À chaque coup (le moment où
      // « coup » saute à 1), le cerveau bat en deux temps, boum-boum : c'est un mouvement, pas de la lumière en plus.
      const coup = a.coup || 0;
      if (coup > 0.85 && coup > (E.coupAvant || 0) + 0.15 && t - (E.dernierPouls || 0) > 0.22) {
        E.dernierPouls = t; (E.pouls ||= []).push({ t0: t, a: 1 }, { t0: t + 0.17, a: 0.45 });
        if (t - (E.derniereEtincelle || 0) > 0.9) { E.derniereEtincelle = t; aleatoire(); }  // un courant de temps en temps
      }
      E.coupAvant = coup;
    } else if (voix) E.actifs.forEach((m) => { m.uniforms.uSon.value = lisser(m.uniforms.uSon.value, voix * 0.35); });
    else E.actifs.forEach((m) => { if (m.uniforms.uSon.value) m.uniforms.uSon.value *= 0.9; });
    E.battement = lisser(E.battement || 0, Math.min(1, cibleBat));
    if (E.matN && E.matN.uniforms.uBandes) {
      const ub = E.matN.uniforms.uBandes.value; E.eclats = E.eclats || [];
      for (let i = 0; i < 12; i++) {
        E.eclats[i] = (E.eclats[i] || 0) * Math.exp(-dt * 1.6);
        const musique = a ? Math.min(1, ((E.son && E.son[i]) || 0) / 0.32) * 0.8 : 0;
        ub[i] = Math.max(musique, E.eclats[i] || 0, voix * 0.6);
      }
    }
    const battement = E.battement;
    // la lueur monte doucement pendant l'ouverture (sinon la nuée de neurones au centre éblouit); la musique ajoute au
    // plus +0,12 de lueur (avant : +0,5, ce qui éblouissait)
    if (E.bloom) E.bloom.strength = (E.intro ? 0.12 + 0.26 * T.MathUtils.smoothstep(E.tempsIntro - E.debutIntro, 1.0, 5.0) : 0.38) * eq('lueur') + battement * 0.12 * Math.min(1, eq('lueur'));
    // le pouls : montée en 60 ms, retour en ~0,25 s; amplitude 4,5 % (avant : 1,2 % en continu, invisible)
    let pouls = 0;
    if (E.pouls && E.pouls.length) {
      E.pouls = E.pouls.filter((p) => t - p.t0 < 0.8);
      E.pouls.forEach((p) => { const x = t - p.t0; if (x >= 0) pouls += p.a * (x < 0.06 ? x / 0.06 : Math.exp(-(x - 0.06) * 9)); });
    }
    E.poulsValeur = pouls = Math.min(1.3, pouls) * force * Math.min(1.5, eq('mouvement'));
    const geste = gesteDuMoment(t, dt);
    if (E.cerveau && !E.intro) {
      // une vitre ouverte : le cerveau recule de 10 % (profondeur), en douceur, et revient quand elle se ferme
      E.reculV = ressort(E.elan ||= { v: {} }, 'recul', E.recul || 0, 6.5, dt);  // part et s'arrête en douceur
      const base = E.echelle * (0.84 + 0.16 * (E.maturite || 0.5)) * (1 - 0.1 * E.reculV), k = (1 + pouls * 0.045 + battement * 0.006) * (1 + geste.s);
      E.cerveau.scale.set(base * k, base * (1 + (k - 1) * 0.85), base * k);  // un peu plus en largeur : il se gonfle
    }
    // caméra
    if (E.vol) {
      // les vols de caméra aussi gardent leur durée sur une machine lente
      E.vol.t = Math.min(1, E.vol.t + Math.min(0.25, brut) / E.vol.duree); const k = E.vol.t * E.vol.t * (3 - 2 * E.vol.t);
      E.camera.position.lerpVectors(E.vol.de, E.vol.vers, k); E.controles.target.lerpVectors(E.vol.cibleDe, E.vol.cibleVers, k);
      if (E.vol.t >= 1) E.vol = null;
    }
    const veille = document.body.classList.contains('veille');
    if (E.decalVers) suivreDecal(brut > 0.25 ? 0.25 : brut);
    const mvt = eq('mouvement'); E.phaseTour = (E.phaseTour || 0) + dt * 0.3 * Math.max(0.3, mvt);  // la phase avance toujours : bouger le curseur ne fait pas sauter le cerveau
    if (!E.zoom && !E.vol) {
      if (veille) E.tour = Math.sin(t * 0.22) * 0.9;
      else E.tour = (E.tour || 0) + (Math.sin(E.phaseTour) * 0.34 * Math.min(1.5, mvt) - (E.tour || 0)) * (1 - Math.exp(-dt * 4));
      E.cerveau.rotation.set(geste.x, E.tour + geste.y, geste.z);
    }
    if (E.neige) { E.neige.position.y = (t * 0.02) % 0.4; E.neige.rotation.y = t * 0.01; }
    // le courant suit l'horloge; ce qui attendait la fin d'un courant se déclenche
    if (E.courant) {
      E.courant.material.uniforms.uTemps.value = t;
      if (E.sale) {
        const g = E.courant.geometry.attributes, de = E.sale.de * 6, n = (E.sale.a - E.sale.de + 1) * 6;
        [['position', 3], ['aA', 3], ['aB', 3], ['aArrive', 1], ['aCouleur', 3], ['aForce', 1]].forEach(([k, c]) => { g[k].clearUpdateRanges(); g[k].addUpdateRange(de * c, n * c); g[k].needsUpdate = true; });
        E.sale = null;
      }
    }
    if (E.minuteries && E.minuteries.length) {
      const prets = E.minuteries.filter((m) => m.t <= t); E.minuteries = E.minuteries.filter((m) => m.t > t);
      prets.forEach((m) => { try { m.fn(); } catch (e) { console.warn(e); } });
    }
    // activité de repos : des faisceaux s'allument au hasard (plus dans un cerveau mûr, jamais pendant un zoom)
    if (!E.zoom && !E.intro && E.faisceaux.length && Math.random() < dt * (0.2 + 1.1 * (E.maturite || 0.5)) * vivace * (veille ? 1.5 : 1)) aleatoire();
    E.controles.update();
    if ((E.image = (E.image || 0) + 1) % 6 === 0) majZoomBarre();
    if (avecLueur()) E.composeur.render(); else E.rendu.render(E.scene, E.camera);
    majNoms(false);
    mesurer(brut);
    E.raf = requestAnimationFrame(image);
  }
  function aleatoire() {
    const f = E.faisceaux[Math.floor(Math.random() * E.faisceaux.length)]; if (!f) return;
    const sens = Math.random() < 0.5;
    impulsion(sens ? f.c : inverse(f.c), new T.Color((sens ? f.b : f.a).categories[0].couleur), 1.8, () => allumer(sens ? f.b.nom : f.a.nom, 0.5));
  }
  // qualité automatique. OWNER (TASK-127) : « il a perdu de la finesse ». Une fenêtre recouverte (Netflix devant) ne reçoit
  // plus qu'une image de temps en temps : c'était pris pour un ordinateur trop lent, et le modèle allégé restait 7 jours.
  // Maintenant : on ne mesure que la page au premier plan, les trous ne comptent pas, il faut quatre séries lentes de suite,
  // et sur un ordinateur l'allègement se voit, se refuse d'un clic et s'oublie à la fermeture.
  function mesurer(brut) {
    if (R.details !== 'auto' || E.sansAllegement || E.intro || !brut) return;
    if (!document.hasFocus() || brut > 0.25) { E.mesures = []; E.lentes = 0; return; }
    E.mesures.push(brut); if (E.mesures.length < 120) return;
    const moy = E.mesures.reduce((a, b) => a + b, 0) / E.mesures.length; E.mesures = [];
    if (moy <= 0.04) { E.lentes = 0; return; }
    E.lentes = (E.lentes || 0) + 1;
    if (E.lentes < (tactile ? 1 : 4)) return;
    E.lentes = 0;
    if (niveauDetails() !== 'leger') {
      E.qualite = 'leger';
      eau(); E.signature = ''; lier(E.donnees);
      if (!tactile) avisAllege();
      return;
    }
    // déjà léger et ça peine encore : moins de pixels à dessiner (jamais sous la netteté de l'écran sur un ordinateur)
    const pr = E.rendu.getPixelRatio(), plancher = tactile ? 0.75 : Math.min(1, devicePixelRatio || 1);
    if (pr > plancher + 0.01) { E.rendu.setPixelRatio(Math.max(plancher, pr - 0.25)); E.composeur.setPixelRatio(E.rendu.getPixelRatio()); redimensionner(true); }
  }
  function avisAllege() {  // en veille, les messages sont cachés : l'avis attend le retour
    if (document.body.classList.contains('veille')) { E.avisDu = true; return; }
    E.avisDu = false;
    if (E.qualite === 'leger' && S().toast) S().toast(_t('Affichage allégé : l’ordinateur ralentit en ce moment.'), '#ffd166', false, { libelle: _t('Garder la pleine qualité'), fn: pleineQualite });
  }
  function pleineQualite() {
    E.qualite = null; E.sansAllegement = true;
    const pr = Math.min(2, devicePixelRatio || 1); E.rendu.setPixelRatio(pr); E.composeur.setPixelRatio(pr);
    eau(); E.signature = ''; lier(E.donnees); redimensionner(true);
  }
  function relancer() { if (!E.raf && E.ouvert && E.pret) { E.derniere = performance.now(); E.raf = requestAnimationFrame(image); } }
  document.addEventListener('visibilitychange', relancer);

  // ------------------------------------------------------------ ouvrir, fermer
  async function ouvrir() {
    racine.hidden = false; document.body.classList.add('cerveau3d-ouvert'); E.ouvert = true;
    if (S().pauserRendu) S().pauserRendu(true, 'cerveau3d');
    construireOptions(); suivrePastilles();
    const premiere = !E.pret;
    try { await construireScene(); } catch (err) {
      console.error('cerveau 3D', err); fermer(); if (window.S2BTableau) window.S2BTableau.ouvrir(); return;
    }
    if (S().vue && S().vue() === 'videos') S().choisirVue('tout');  // « Vidéos seulement » ne concerne que le graphe
    if (premiere && doitOuvrir()) lancerOuverture(0.6);
    lier(E.donnees || (S().donnees && S().donnees()));
    redimensionner(); relancer(); majPied();
  }
  function fermer() {
    racine.hidden = true; document.body.classList.remove('cerveau3d-ouvert', 'c3d-zoom'); E.ouvert = false;
    if (S().pauserRendu) S().pauserRendu(false, 'cerveau3d');
    survolBulle.classList.remove('vu'); lobesBoite.hidden = true;
  }
  // ------------------------------------------------------------ la barre de zoom
  const DIST_MIN = 1.1, DIST_MAX = 9;
  const versValeur = (d) => 100 * (Math.log(DIST_MAX) - Math.log(Math.min(DIST_MAX, Math.max(DIST_MIN, d)))) / (Math.log(DIST_MAX) - Math.log(DIST_MIN));
  const versDistance = (v) => Math.exp(Math.log(DIST_MAX) - (Math.max(0, Math.min(100, v)) / 100) * (Math.log(DIST_MAX) - Math.log(DIST_MIN)));
  function allerA(distance, duree = 0.28) {
    if (!E.pret || !E.camera) return;
    const cible = E.controles.target, dir = E.camera.position.clone().sub(cible);
    if (dir.lengthSq() < 1e-9) dir.set(0, 0, 1);
    dir.setLength(Math.min(DIST_MAX, Math.max(DIST_MIN, distance)));
    E.vol = { t: 0, duree, de: E.camera.position.clone(), vers: cible.clone().add(dir), cibleDe: cible.clone(), cibleVers: cible.clone() };
  }
  const distance = () => (E.camera ? E.camera.position.distanceTo(E.controles.target) : 4);
  const pas = (sens) => allerA(versDistance(versValeur(distance()) + sens * 12));
  zMoins.addEventListener('click', (e) => { e.stopPropagation(); pas(-1); });
  zPlus.addEventListener('click', (e) => { e.stopPropagation(); pas(1); });
  zGlisse.addEventListener('input', () => { E.zGlisse = true; allerA(versDistance(+zGlisse.value), 0.12); });
  zGlisse.addEventListener('change', () => { E.zGlisse = false; });
  zVue.addEventListener('click', (e) => { e.stopPropagation(); if (E.zoom) zoomer(null); else if (E.pret) E.vol = { t: 0, duree: 0.6, de: E.camera.position.clone(), vers: new T.Vector3(...regarder()), cibleDe: E.controles.target.clone(), cibleVers: new T.Vector3() }; });
  zoomBarre.addEventListener('pointerdown', (e) => e.stopPropagation());
  function majZoomBarre() {  // la glissière suit aussi le zoom fait à la molette ou au pavé tactile
    if (E.zGlisse || !E.camera) return;
    const v = Math.round(versValeur(distance()));
    if (+zGlisse.value !== v) zGlisse.value = String(v);
    zMoins.disabled = v <= 0; zPlus.disabled = v >= 100;
  }
  // l'égaliseur prend un côté de l'écran : l'image glisse d'autant, le cerveau reste entier à côté (fractions de l'écran)
  function decaler(x, y) { E.decalVers = { x, y }; if (!E.decal) E.decal = { x: 0, y: 0 }; relancer(); }
  function suivreDecal(dt) {
    const d = E.decal, v = E.decalVers; if (!d || !v) return;
    const k = 1 - Math.exp(-dt * 7); d.x += (v.x - d.x) * k; d.y += (v.y - d.y) * k;
    const fini = Math.abs(v.x - d.x) + Math.abs(v.y - d.y) < 0.0008; if (fini) { d.x = v.x; d.y = v.y; E.decalVers = null; }
    if (fini && !d.x && !d.y) E.camera.clearViewOffset(); else E.camera.setViewOffset(innerWidth, innerHeight, d.x * innerWidth, d.y * innerHeight, innerWidth, innerHeight);
  }
  function redimensionner(surPlace) {
    if (!E.rendu) return;
    E.camera.aspect = innerWidth / innerHeight; E.camera.updateProjectionMatrix();
    if (E.decal && (E.decal.x || E.decal.y)) E.decalVers = E.decalVers || { ...E.decal };
    E.rendu.setSize(innerWidth, innerHeight); E.composeur.setSize(innerWidth, innerHeight);
    if (E.fond) E.fond.material.uniforms.uRes.value.set(innerWidth, innerHeight);
    if (E.courant) { const pr = E.rendu.getPixelRatio(); E.courant.material.uniforms.uRes.value.set(innerWidth * pr, innerHeight * pr); }
    reglerLumiere();
    if (surPlace === true) return;
    if (!E.zoom && !E.vol) E.vol = { t: 0, duree: 0.6, de: E.camera.position.clone(), vers: new T.Vector3(...regarder()), cibleDe: E.controles.target.clone(), cibleVers: new T.Vector3() };
    placerOptions();
  }
  addEventListener('resize', () => { if (E.ouvert) redimensionner(); });
  // le menu du haut (TASK-128) : le cerveau montre ce qu'on choisit. Un cerveau relié : ses dossiers sont les régions, ses
  // documents les points; retour au sien : le catalogue (événement ci-dessous) vient de le remettre.
  window.addEventListener('s2b-vue', (e) => {
    const lobe = (e.detail && e.detail.lobe) || null, change = (lobe && lobe.id) !== (E.vueLobe && E.vueLobe.id);
    if (!lobe && !E.vueLobe) return;
    E.vueLobe = lobe;
    if (lobe) E.donnees = S().donnees();
    if (!E.pret) return;
    if (change) { if (E.zoom) zoomer(null); appliquerRecherche(null); E.signature = ''; }
    lier(E.donnees);
    if (change && R.ouverture !== 'jamais') naitre(1.7, 0.3);  // ses points s'allument un à un : on voit que le cerveau a changé
    majPied();
  });
  window.addEventListener('s2b-atlas-catalogue', (e) => { E.donnees = e.detail; if (E.pret) lier(e.detail); });
  window.addEventListener('s2b-lecture', () => { if (E.ouvert) majPied(); });
  const MULTI_ECRANS = new URLSearchParams(location.search).has('ecran');
  // la veille montre le cerveau 3D (un seul écran) : les options s'effacent, il tourne plus large
  new MutationObserver(() => {
    const veille = document.body.classList.contains('veille');
    if (racine.classList.contains('c3d-veille') !== veille) racine.classList.toggle('c3d-veille', veille);
    if (E.ouvert && S().pauserRendu) S().pauserRendu(true, 'cerveau3d');
    if (veille && E.zoom) zoomer(null);
    if (!veille && E.avisDu) avisAllege();
    // veille sur plusieurs écrans : le graphe sait voyager d'une fenêtre à l'autre, il reprend la main le temps de la veille
    if (veille && MULTI_ECRANS && E.ouvert) { E.repliVeille = true; fermer(); return; }
    if (!veille && E.repliVeille) { E.repliVeille = false; ouvrir(); return; }
    if (!document.body.classList.contains('atlas-ouvert')) { racine.classList.remove('c3d-plonge'); relancer(); }
  }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  // seulement les pastilles de la barre (jamais tout le document : nos propres changements relanceraient l'observateur)
  const obsPastilles = new MutationObserver(suivrePastilles);
  ['#badge-file', '#badge-mutations'].forEach((sel) => { const b = document.querySelector(sel); if (b) obsPastilles.observe(b, { attributes: true, attributeFilter: ['hidden'], childList: true, characterData: true, subtree: true }); });
  addEventListener('keydown', (e) => {
    // + et − du clavier : rapprocher, éloigner (pas dans un champ de texte, pas sous une vitre ouverte)
    if (E.ouvert && E.pret && (e.key === '+' || e.key === '=' || e.key === '-' || e.key === '−') && !e.ctrlKey && !e.metaKey && !e.altKey
        && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName || '') && !document.activeElement?.isContentEditable
        && !document.body.classList.contains('ecrin-ouvert')) { e.preventDefault(); pas(e.key === '+' || e.key === '=' ? 1 : -1); return; }
    if (!E.ouvert || e.key !== 'Escape' || document.querySelector('.panneau.ouvert')) return;
    if (!plusBoite.hidden) { e.preventDefault(); fermerPlus(); boutonsOptions.get('plus')?.b.focus(); return; }
    if (!lobesBoite.hidden) { e.preventDefault(); lobesBoite.hidden = true; return; }
    if (E.zoom) { e.preventDefault(); zoomer(null); }
  });

  // passage du cerveau à l'Atlas : on plonge dans la lueur, puis l'Atlas prend la place (même eau, même couleur)
  function plonger(ensuite) {
    const doux = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!E.ouvert || !E.pret || doux) { ensuite(); return; }
    if (E.zoom) zoomer(null);
    const de = E.camera.position.clone();
    E.vol = { t: 0, duree: 0.7, de, vers: de.clone().multiplyScalar(0.45), cibleDe: E.controles.target.clone(), cibleVers: new T.Vector3() };
    racine.classList.add('c3d-plonge');
    setTimeout(() => { ensuite(); setTimeout(() => { E.camera.position.copy(de); racine.classList.remove('c3d-plonge'); }, 400); }, 560);
  }

  function regler(cle, valeur) {
    R = { ...R, [cle]: valeur }; ecrireReglages();
    if (!E.pret) return;
    if (cle === 'couleur') { eau(); E.signature = ''; lier(E.donnees); }
    if (cle === 'details') { E.qualite = null; eau(); E.signature = ''; lier(E.donnees); }
    if (cle === 'eq') reglerLumiere();
    if (cle === 'noms') majNoms(true);
    if (cle === 'options') racine.classList.toggle('c3d-sans-options', !valeur);
  }
  racine.classList.toggle('c3d-sans-options', !R.options);
  // l'égaliseur pose ses valeurs en direct (à chaque image d'un glissement) et n'écrit qu'à la fin
  function poserEq(valeurs, garder = true) {
    const n = { ...R.eq }; Object.entries(valeurs || {}).forEach(([k, v]) => { if (k in EQ) n[k] = borner(v, k); });
    R = { ...R, eq: n }; if (garder) ecrireReglages();
    if (E.pret) reglerLumiere();
  }

  // ------------------------------------------------------------ réglages (Apparence › Cerveau 3D)
  function remplirReglages(ou) {
    const z = ou instanceof Element ? ou : document.getElementById('c3d-reglages'); if (!z) return;
    z.innerHTML = ''; z.className = 'c3d-reglages';
    z.append(elt('h3', '', _t('Cerveau 3D (accueil)')));
    const ligne = (titre, cle, choix, apres) => {
      const l = elt('div', 'c3d-ligne'), g = elt('span', 'c3d-choix');
      l.append(elt('span', '', titre), g);
      choix.forEach(([v, lib, teinte]) => {
        const b = elt('button'); b.type = 'button'; b.setAttribute('aria-pressed', String(R[cle] === v));
        if (teinte) { const t2 = elt('i', 'c3d-teinte'); t2.style.background = teinte; t2.style.color = teinte; b.append(t2); }
        b.append(document.createTextNode(lib));
        b.addEventListener('click', () => { regler(cle, v); if (apres) apres(v); remplirReglages(z); });
        g.append(b);
      });
      z.append(l); return l;
    };
    const accueil = (() => { try { return localStorage.getItem('s2b-ecran-accueil') || 'cerveau'; } catch { return 'cerveau'; } })();
    const lA = elt('div', 'c3d-ligne'), gA = elt('span', 'c3d-choix'); lA.append(elt('span', '', _t('Écran d’accueil')), gA);
    [['cerveau', _t('Cerveau 3D')], ['tableau', _t('Fiches')], ['graphe', _t('Graphe')]].forEach(([v, lib]) => {
      const b = elt('button', '', lib); b.type = 'button'; b.setAttribute('aria-pressed', String(accueil === v));
      b.addEventListener('click', () => { try { localStorage.setItem('s2b-ecran-accueil', v); } catch { /* */ } remplirReglages(z); });
      gA.append(b);
    });
    z.append(lA);
    ligne(_t('Couleurs'), 'couleur', Object.entries(COULEURS).map(([k, c]) => [k, c.nom, c.peau]));
    ligne(_t('Détails'), 'details', [['auto', _t('Auto')], ['leger', _t('Léger')], ['normal', _t('Normal')], ['riche', _t('Riche')]]);
    if (R.details === 'auto') z.append(elt('p', 'petit-texte', E.qualite === 'leger' ? _t('Auto : léger en ce moment, parce que l’ordinateur ralentissait.') : niveauDetails() === 'leger' ? _t('Auto : léger sur cet appareil, pour rester fluide.') : _t('Auto : pleine qualité.')));
    const eg = window.S2BEgaliseur;
    if (eg) {
      const l = elt('div', 'c3d-ligne'), b = elt('button', 'bouton petit', _t('Régler en direct…')); b.type = 'button'; b.addEventListener('click', () => eg.ouvrir());
      l.append(elt('span', '', _t('Lumière et activité')), elt('b', 'c3d-eq-nom', eg.nom()), b); z.append(l);
    }
    ligne(_t('Lueur'), 'lueur', [['oui', _t('Oui')], [false, _t('Non (plus rapide)')]], () => reglerLumiere()).querySelectorAll('button')
      .forEach((b, i) => b.setAttribute('aria-pressed', String(avecLueur() === !i)));  // ce qui est vraiment à l'écran, pas seulement le réglage
    const o = ligne(_t('Ouverture animée'), 'ouverture', [['session', _t('Au lancement')], ['toujours', _t('Chaque fois')], ['jamais', _t('Jamais')]]);
    const rej = elt('button', 'c3d-lien', _t('▶ Revoir')); rej.type = 'button';
    rej.addEventListener('click', () => { if (window.S2BTableau && window.S2BTableau.cerveau) window.S2BTableau.cerveau(); window.S2BCerveau3D.rejouerOuverture(); });
    o.append(rej);
    if (!distant) ligne(_t('Noms des régions'), 'noms', [['survol', _t('Au survol')], ['toujours', _t('Toujours')]]);
    if (!distant) ligne(_t('Suivre la musique'), 'musique', [[true, _t('Oui')], [false, _t('Non')]]);
    if (!distant) ligne(_t('Options autour'), 'options', [[true, _t('Affichées')], [false, _t('Cachées')]]);
    z.append(elt('p', 'c3d-note', _t('Modèle du cerveau : Human Reference Atlas (HuBMAP), d’après l’atlas du cerveau Allen — licence CC BY 4.0.')));
  }
  window.addEventListener('s2b-panneau', (e) => { if (e.detail && e.detail.id === 'panneau-apparence' && e.detail.ouvert) remplirReglages(); });
  remplirReglages();

  window.S2BCerveau3D = {
    disponible: true, remplirReglages, ouvrir, fermer, ouvert: () => E.ouvert, reglages: () => ({ ...R }), regler,
    eq: () => ({ ...R.eq }), eqOrigine: () => ({ ...EQ }), poserEq, decaler, petit: petitEcran, avecLueur, racine: () => racine, courant: () => { if (E.pret && !E.zoom && E.faisceaux.length) aleatoire(); }, couleurs: () => COULEURS,
    rejouerOuverture: () => { if (E.pret) { lancerOuverture(0.3); relancer(); } },
    // une voix (Jarvis, plus tard) ou autre chose qui parle : 0 à 1, à appeler en continu pendant qu'elle parle
    activite: (n) => { activiteExterne = Math.max(0, Math.min(1, Number(n) || 0)); activiteDate = performance.now(); },
    zoomer: (nom) => { const c = E.regionDe.get(nom); if (c) zoomer(c); },
    _etat: () => E,
    // OWNER (« une transition qui part du cerveau, qui nous amène une fenêtre ») : une option réveille sa région (un
    // circuit s'y allume, un courant y arrive depuis l'hippocampe) et dit où elle est à l'écran : la vitre en sortira
    eveil: (cle) => eveilOption(cle), reagir: (cle) => reagir(cle), reactions: () => Object.keys(REACTIONS),
    // le bouton Retour du téléphone : d'une région à tout le cerveau; faux s'il n'y a rien à refermer
    sortirDuZoom: () => { if (!E.ouvert || !E.zoom) return false; zoomer(null); return true; },
    zoome: () => !!(E.ouvert && E.zoom),
    reculer: (oui) => { E.recul = oui ? 1 : 0; },
    _essai: { mesurer, qualite: niveauDetails, circuit: (r, f) => circuit(r, th().bord, f || 1), allumer: (r, f) => allumer(r, f || 1), aleatoire: () => aleatoire(), trajet },  // pour les tests
  };
})();
