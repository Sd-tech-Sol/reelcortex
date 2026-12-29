/* Page de projet de reelcortex : langue (EN par défaut, FR au choix, mémorisée), onglets d'installation, boutons
   « Copier », visionneuse de captures, et le cerveau vivant du héros (canevas 2D, sans bibliothèque).
   Aucune requête réseau : tout est local à la page. */
(function () {
  'use strict';

  var FR = window.S2B_FR || { textes: {}, attributs: {}, etiquettes: [] };
  var CLE_LANGUE = 's2b-site-langue';
  var langue = 'en';

  // ------------------------------------------------------------------ langue
  function memoriser(el, attr) {
    var cle = 'orig' + attr.replace(/[^a-z]/gi, '');
    if (!(cle in el.dataset)) el.dataset[cle] = attr === 'html' ? el.innerHTML : (el.getAttribute(attr) || '');
    return el.dataset[cle];
  }

  function appliquerLangue(code, sauver) {
    langue = code === 'fr' ? 'fr' : 'en';
    var fr = langue === 'fr';
    document.documentElement.lang = langue;
    document.querySelectorAll('[data-tutorials-link]').forEach(function (el) {
      el.href = fr ? 'tutorials/fr/' : 'tutorials/';
    });
    var demo = document.getElementById('lien-demo');
    if (demo) demo.href = fr ? 'demo/?lang=fr' : 'demo/?lang=en';
    document.querySelectorAll('[data-i18n]').forEach(function (el) {
      var orig = memoriser(el, 'html');
      var t = FR.textes[el.dataset.i18n];
      el.innerHTML = fr && t ? t : orig;
    });
    [['data-i18n-alt', 'alt'], ['data-i18n-aria', 'aria-label']].forEach(function (paire) {
      document.querySelectorAll('[' + paire[0] + ']').forEach(function (el) {
        var orig = memoriser(el, paire[1]);
        var t = FR.attributs[el.getAttribute(paire[0])];
        el.setAttribute(paire[1], fr && t ? t : orig);
      });
    });
    var titre = document.querySelector('title');
    memoriser(titre, 'html');
    titre.textContent = fr && FR.titre ? FR.titre : titre.dataset.orightml;
    var desc = document.querySelector('meta[name="description"]');
    var origDesc = memoriser(desc, 'content');
    desc.setAttribute('content', fr && FR.description ? FR.description : origDesc);
    document.querySelectorAll('[data-langue]').forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.dataset.langue === langue));
    });
    etiqueterTableaux();
    marquerImagesManquantes();
    if (sauver) {
      try { localStorage.setItem(CLE_LANGUE, langue); } catch (e) { /* stockage refusé : tant pis */ }
    }
  }

  // sur un petit écran, chaque ligne d'un tableau devient une fiche : le nom de la colonne s'écrit devant sa valeur
  function etiqueterTableaux() {
    document.querySelectorAll('table').forEach(function (tab) {
      var noms = Array.prototype.map.call(tab.querySelectorAll('thead th'), function (th) { return th.textContent; });
      tab.querySelectorAll('tbody tr').forEach(function (tr) {
        Array.prototype.forEach.call(tr.children, function (c, i) { if (i) c.setAttribute('data-colonne', noms[i]); });
      });
    });
  }

  function langueDeDepart() {
    var demande = new URLSearchParams(location.search).get('lang');
    if (demande === 'fr' || demande === 'en') return demande;
    try { return localStorage.getItem(CLE_LANGUE) || 'en'; } catch (e) { return 'en'; }
  }

  document.querySelectorAll('[data-langue]').forEach(function (b) {
    b.addEventListener('click', function () { appliquerLangue(b.dataset.langue, true); });
  });

  // ------------------------------------------------------------------ onglets d'installation
  var onglets = Array.prototype.slice.call(document.querySelectorAll('[role="tab"]'));
  function choisirOnglet(onglet, focus) {
    onglets.forEach(function (o) {
      var actif = o === onglet;
      o.setAttribute('aria-selected', String(actif));
      o.tabIndex = actif ? 0 : -1;
      document.getElementById(o.getAttribute('aria-controls')).hidden = !actif;
    });
    if (focus) onglet.focus();
  }
  onglets.forEach(function (o, i) {
    o.addEventListener('click', function () { choisirOnglet(o, false); });
    o.addEventListener('keydown', function (e) {
      var j = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: onglets.length - 1 }[e.key];
      if (j === undefined) return;
      e.preventDefault();
      choisirOnglet(onglets[(j + onglets.length) % onglets.length], true);
    });
  });
  (function ongletDuSysteme() {
    var ua = navigator.userAgent || '';
    var id = /Windows/i.test(ua) ? 'tab-windows'
      : /Macintosh|Mac OS X/i.test(ua) && !/iPhone|iPad/i.test(ua) ? 'tab-macos'
      : /Linux|X11/i.test(ua) && !/Android/i.test(ua) ? 'tab-linux' : null;
    var o = id && document.getElementById(id);
    if (o) choisirOnglet(o, false);
  })();

  // ------------------------------------------------------------------ copier une commande
  var annonce = document.querySelector('.annonce');
  function copierTexte(texte) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(texte);
    return new Promise(function (ok, ko) {
      var zone = document.createElement('textarea');
      zone.value = texte; zone.setAttribute('readonly', ''); zone.className = 'visuellement-cache';
      document.body.appendChild(zone); zone.select();
      try { document.execCommand('copy') ? ok() : ko(); } catch (e) { ko(e); }
      zone.remove();
    });
  }
  document.querySelectorAll('.copier').forEach(function (b) {
    b.addEventListener('click', function () {
      var code = b.parentElement.querySelector('code').textContent.trim();
      var fr = langue === 'fr';
      copierTexte(code).then(function () {
        b.textContent = fr ? 'Copié' : 'Copied';
        b.classList.add('fait');
        if (annonce) annonce.textContent = fr ? 'Commande copiée.' : 'Command copied.';
      }, function () {
        b.textContent = fr ? 'Sélectionne et copie' : 'Select and copy';
      });
      setTimeout(function () {
        b.textContent = fr ? (FR.textes.copy || 'Copier') : 'Copy';
        b.classList.remove('fait');
      }, 2200);
    });
  });

  // ------------------------------------------------------------------ captures : visionneuse et repli
  function marquerImagesManquantes() {
    document.querySelectorAll('.galerie img, .cadre-telephone img').forEach(function (img) {
      var fig = img.closest('figure');
      var cible = img.closest('.agrandir') || fig;
      if (img.complete && img.naturalWidth === 0 && img.getAttribute('src')) fig.classList.add('manque');
      if (fig.classList.contains('manque')) {
        cible.setAttribute('data-texte', img.alt + (langue === 'fr' ? ' (capture à venir)' : ' (screenshot coming soon)'));
      }
    });
  }
  document.querySelectorAll('.galerie img, .cadre-telephone img').forEach(function (img) {
    img.addEventListener('error', function () { img.closest('figure').classList.add('manque'); marquerImagesManquantes(); });
  });
  var visionneuse = document.querySelector('.visionneuse');
  document.querySelectorAll('.agrandir').forEach(function (b) {
    b.addEventListener('click', function () {
      if (b.closest('.manque') || !visionneuse || !visionneuse.showModal) return;
      var img = b.querySelector('img');
      var grande = visionneuse.querySelector('img');
      grande.src = img.currentSrc || img.src;
      grande.alt = img.alt;
      visionneuse.showModal();
    });
  });
  if (visionneuse) {
    visionneuse.querySelector('.fermer').addEventListener('click', function () { visionneuse.close(); });
    visionneuse.addEventListener('click', function (e) { if (e.target === visionneuse) visionneuse.close(); });
  }

  // le film joue seulement quand on le voit, et jamais si l'appareil demande moins de mouvement
  var film = document.querySelector('.film');
  if (film && 'IntersectionObserver' in window && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    new IntersectionObserver(function (es) {
      if (es[0].isIntersecting) { var p = film.play(); if (p && p.catch) p.catch(function () { /* lecture refusée : les boutons restent */ }); } else film.pause();
    }, { threshold: .5 }).observe(film);
  }

  appliquerLangue(langueDeDepart(), false);

  // ------------------------------------------------------------------ le cerveau vivant (TASK-095)
  // OWNER (25 déc.) : « mettre le cerveau qu'on a au lieu d'un graphe, ou faire l'alternance : un cerveau, après ça le
  // graphe, ça revient, en se défaisant et en se refaisant en petits points ». Les points sont ceux du vrai cerveau 3D
  // de l'appli (cerveau-points.js); ils naissent d'un point lumineux, tournent, se défont en poussière et se refont en
  // graphe (les mêmes fiches, groupées par sujet), puis redeviennent cerveau. Canevas 2D, sans bibliothèque.
  var toile = document.getElementById('cerveau');
  if (!toile || !toile.getContext || !window.RC_CERVEAU) return;
  var ctx = toile.getContext('2d');
  var calme = window.matchMedia('(prefers-reduced-motion: reduce)');
  var COULEURS = ['#4fd8ff', '#b07bff', '#3cf0c8', '#ff6fd8', '#7f9bff'];
  var SUJETS_EN = ['Cooking', 'Outdoors', 'Security', 'AI tools', 'Home repair'];
  var SUJETS_FR = ['Cuisine', 'Plein air', 'Sécurité', 'Outils IA', 'Réparations'];
  var ETIQUETTES_EN = ['No-knead crusty bread', 'Bowline: the rescue loop knot', 'Use a password manager',
    'Run a local model with Ollama', 'Fix a leaky faucet', 'Spot a phishing email'];
  var graine = 7;
  function hasard() { graine = (graine * 16807) % 2147483647; return (graine - 1) / 2147483646; }
  function lisser(t) { return t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t); }

  // les points du cerveau : x, y, z (int16) puis sujet | fiche << 3
  var brut = atob(window.RC_CERVEAU.donnees), N = window.RC_CERVEAU.n, octets = new Uint8Array(brut.length);
  for (var k = 0; k < brut.length; k++) octets[k] = brut.charCodeAt(k);
  var vue = new DataView(octets.buffer), points = [];
  for (var i = 0; i < N; i++) {
    var b = octets[N * 6 + i];
    points.push({ x: vue.getInt16(i * 6, true) / 32767, y: vue.getInt16(i * 6 + 2, true) / 32767, z: vue.getInt16(i * 6 + 4, true) / 32767,
      s: b & 7, fiche: (b >> 3) & 1, phase: hasard() * 6.28, retard: hasard() * .9, ecart: [hasard() - .5, hasard() - .5] });
  }
  // le graphe : les mêmes points, groupés par sujet en disques (spirale dorée), les fiches au centre de leur groupe
  var CENTRES = [[-.78, -.3], [-.3, .38], [.12, -.42], [.5, .3], [.86, -.16]];
  var parSujet = [[], [], [], [], []];
  points.forEach(function (q) { parSujet[q.s].push(q); });
  parSujet.forEach(function (liste, s) {
    liste.sort(function (a, c) { return c.fiche - a.fiche || a.phase - c.phase; });
    var r0 = .05 * Math.sqrt(liste.length / 40);
    liste.forEach(function (q, j) {  // un nuage autour du sujet, plus dense au centre (pas une spirale régulière)
      var a = hasard() * 6.2832, r = r0 * Math.pow(hasard(), .75) * (q.fiche ? .45 : 1);
      q.gx = CENTRES[s][0] + Math.cos(a) * r * 1.2; q.gy = CENTRES[s][1] + Math.sin(a) * r;
    });
  });
  // fils : chaque point se lie à ses voisins (dans le cerveau, puis dans le graphe)
  function voisins(cle, rayon, max) {
    var grille = {}, liens = [];
    points.forEach(function (q, j) { var c = cle(q).map(function (v) { return Math.floor(v / rayon); }).join(','); (grille[c] = grille[c] || []).push(j); });
    points.forEach(function (q, j) {
      if (j % 3) return;
      var c = cle(q).map(function (v) { return Math.floor(v / rayon); }), vus = 0;
      for (var dx = -1; dx <= 1 && vus < max; dx++) for (var dy = -1; dy <= 1 && vus < max; dy++) for (var dz = (c.length > 2 ? -1 : 0); dz <= (c.length > 2 ? 1 : 0) && vus < max; dz++) {
        (grille[[c[0] + dx, c[1] + dy].concat(c.length > 2 ? [c[2] + dz] : []).join(',')] || []).forEach(function (o) {
          if (vus >= max || o === j) return;
          var a = cle(q), b2 = cle(points[o]), d = 0;
          for (var m = 0; m < a.length; m++) d += (a[m] - b2[m]) * (a[m] - b2[m]);
          if (d < rayon * rayon && points[o].s === q.s) { liens.push([j, o]); vus++; }
        });
      }
    });
    return liens;
  }
  var liensCerveau = voisins(function (q) { return [q.x, q.y, q.z]; }, .085, 2);
  var liensGraphe = voisins(function (q) { return [q.gx, q.gy]; }, .035, 2);
  // et des fils entre sujets, de fiche à fiche : c'est ce qui en fait un graphe
  (function () { var f = []; points.forEach(function (q, j) { if (q.fiche) f.push(j); });
    f.forEach(function (j, n) { var o = f[(n * 7 + 3) % f.length]; if (points[o].s !== points[j].s) liensGraphe.push([j, o]); }); })();
  // l'Atlas : chaque sujet est une étoile (ses fiches au cœur) avec des planètes en orbite; au centre, ton cerveau;
  // le reste des points devient le ciel étoilé (OWNER, 25 déc. : « qu'elle ait les 3 vues »)
  var ETOILES = [[-.72, -.34], [-.5, .42], [.08, -.5], [.6, .36], [.8, -.22]];
  points.forEach(function (q) {
    var h = hasard();
    if (q.phase < .2) { q.role = 3; var a0 = hasard() * 6.28, r1 = .028 * Math.sqrt(hasard()); q.ax = Math.cos(a0) * r1; q.ay = Math.sin(a0) * r1 * .8; }
    else if (q.fiche) { q.role = 1; var a1 = hasard() * 6.28, r2 = .024 * Math.sqrt(hasard()); q.ax = ETOILES[q.s][0] + Math.cos(a1) * r2; q.ay = ETOILES[q.s][1] + Math.sin(a1) * r2; }
    else if (h < .2) { q.role = 2; q.orbite = Math.floor(hasard() * 3); q.theta = (q.orbite * 2.1 + q.s) + (hasard() - .5) * .16; q.ray = .065 + q.orbite * .038; q.vit = .35 - q.orbite * .08; }
    else { q.role = 0; q.ax = -1.25 + hasard() * 2.55; q.ay = -.95 + hasard() * 1.9; }
  });
  var etiquetes = [];
  (function () { var f = points.map(function (q, j) { return j; }).filter(function (j) { return points[j].fiche; });
    for (var e = 0; e < 6 && e < f.length; e++) etiquetes.push({ i: f[Math.floor(e * f.length / 6)], texte: e }); })();

  var sprites = {};
  function sprite(couleur) {
    if (sprites[couleur]) return sprites[couleur];
    var c = document.createElement('canvas'); c.width = c.height = 32;
    var g = c.getContext('2d'), d = g.createRadialGradient(16, 16, 0, 16, 16, 16);
    d.addColorStop(0, 'rgba(255,255,255,1)'); d.addColorStop(.18, couleur); d.addColorStop(.45, couleur + '55'); d.addColorStop(1, couleur + '00');
    g.fillStyle = d; g.fillRect(0, 0, 32, 32);
    return (sprites[couleur] = c);
  }

  // une étiquette « verre » (OWNER : « plus technologique, moderne et uniforme ») : pilule sombre translucide, liseré
  // et texte à la couleur du sujet, petite lueur; la même pour les fiches, les sujets du graphe et les étoiles de l'Atlas
  function teinte(hex, k) {  // vers le blanc (k > 0)
    var n = parseInt(hex.slice(1), 16), r = n >> 16, g = (n >> 8) & 255, b = n & 255;
    return 'rgb(' + Math.round(r + (255 - r) * k) + ',' + Math.round(g + (255 - g) * k) + ',' + Math.round(b + (255 - b) * k) + ')';
  }
  // dessinée une fois à part, puis posée d'un bloc : pendant un fondu, le texte, le fond et le liseré ne se voient pas
  // l'un à travers l'autre (et ça coûte moins à chaque image)
  var pilules = {}, POLICE = '';
  function pilule(x, y, texte, couleur, alpha, centre) {
    var cle = texte + couleur + dpr, p = pilules[cle], marge = 16;
    if (!p) {
      ctx.textAlign = 'start';
      var l = ctx.measureText(texte).width + 26, h = 26, c = document.createElement('canvas');
      c.width = Math.ceil((l + marge * 2) * dpr); c.height = Math.ceil((h + marge * 2) * dpr);
      var g = c.getContext('2d'); g.scale(dpr, dpr); g.translate(marge, marge);
      g.font = POLICE; g.textBaseline = 'middle';
      g.shadowColor = couleur; g.shadowBlur = 14 * dpr; g.fillStyle = 'rgba(6,10,24,.62)';
      g.beginPath(); g.roundRect ? g.roundRect(0, 0, l, h, 13) : g.rect(0, 0, l, h); g.fill();
      g.shadowBlur = 0; g.globalAlpha = .7; g.strokeStyle = couleur; g.lineWidth = 1; g.stroke();
      g.globalAlpha = 1; g.fillStyle = couleur; g.beginPath(); g.arc(12, h / 2, 3, 0, 6.2832); g.fill();
      g.fillStyle = teinte(couleur, .55); g.fillText(texte, 20, h / 2 + .5);
      p = pilules[cle] = { c: c, l: l, h: h };
    }
    ctx.globalAlpha = alpha;
    ctx.drawImage(p.c, (centre ? x - p.l / 2 : x) - marge, y - p.h / 2 - marge, p.l + marge * 2, p.h + marge * 2);
  }

  var L = 0, H = 0, dpr = 1, cx = 0, cy = 0, echelle = 1, mobile = false;
  function dimensionner() {
    var rect = toile.getBoundingClientRect();
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    L = rect.width; H = rect.height;
    toile.width = Math.round(L * dpr); toile.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    mobile = L < 640;
    cx = mobile ? L / 2 : L * .7; cy = H * .5;
    echelle = Math.min(mobile ? L * .4 : L * .22, H * .4);
  }
  var tourneVers = 0, tourne = 0, penche = .18, pencheVers = .18;
  toile.parentElement.addEventListener('pointermove', function (e) {
    var r = toile.getBoundingClientRect();
    tourneVers = ((e.clientX - r.left) / r.width - .5) * .6;
    pencheVers = .18 + ((e.clientY - r.top) / r.height - .5) * .25;
  });

  // le cycle : naissance (2,8 s) → cerveau → poussière → graphe → poussière → Atlas → poussière → cerveau…
  var NAIT = 2.8, VERS = 3.4, TENUE = [8, 6.5, 6.5], CYCLE = TENUE[0] + TENUE[1] + TENUE[2] + 3 * VERS;
  function etat(age) {
    if (age < NAIT) return { de: 0, vers: 0, m: 0, naissance: age / NAIT };
    var t = (age - NAIT) % CYCLE;
    for (var v = 0; v < 3; v++) {
      if (t < TENUE[v]) return { de: v, vers: v, m: 0 };
      t -= TENUE[v];
      if (t < VERS) return { de: v, vers: (v + 1) % 3, m: t / VERS, sens: 1 };
      t -= VERS;
    }
    return { de: 0, vers: 0, m: 0 };
  }
  var TAILLE_VUE = [1, 1.5, 1], TAILLE_ROLE = [.42, 1.35, .95, 1.5];
  function dessiner(temps) {
    var age = temps / 1000, e = etat(age);
    tourne += (tourneVers - tourne) * .04; penche += (pencheVers - penche) * .04;
    var angle = age * .16 + tourne - .3, ca = Math.cos(angle), sa = Math.sin(angle), ci = Math.cos(penche), si = Math.sin(penche);
    var gx = mobile ? echelle * .95 : echelle * .95, gy = echelle * .95, gcx = cx + (mobile ? 0 : echelle * .14);  // le graphe, un peu à droite : jamais sous le titre
    ctx.clearRect(0, 0, L, H);
    ctx.globalCompositeOperation = 'lighter';
    // le point lumineux du début
    if (e.naissance !== undefined && e.naissance < 1) {
      var r0 = 60 * (1 - lisser((e.naissance - .35) / .6));
      ctx.globalAlpha = .9; ctx.drawImage(sprite('#9fd8ff'), cx - r0, cy - r0, r0 * 2, r0 * 2);
    }
    var proj = new Array(N);
    for (var j = 0; j < N; j++) {
      var q = points[j];
      // position dans le cerveau (tournant)
      var x = q.x * ca + q.z * sa, z = -q.x * sa + q.z * ca, y = -q.y;
      var y2 = y * ci - z * si; z = y * si + z * ci;
      var p = 3.4 / (3.4 - z), bx = cx + x * echelle * p, by = cy + y2 * echelle * p;
      var vie = 1;
      if (e.naissance !== undefined) {  // chaque point quitte le point lumineux à son tour
        vie = lisser((e.naissance * 1.5 - q.retard * .55 - .15) / .6);
        bx = cx + (bx - cx) * vie; by = cy + (by - cy) * vie;
      }
      // position dans le graphe (flotte doucement)
      var fx = gcx + (q.gx + Math.sin(age * .7 + q.phase) * .006) * gx, fy = cy + (q.gy + Math.cos(age * .6 + q.phase) * .006) * gy;
      // position dans l'Atlas (les planètes tournent autour de leur étoile)
      var axx = q.ax, ayy = q.ay;
      if (q.role === 2) { var th = q.theta + age * q.vit; axx = ETOILES[q.s][0] + Math.cos(th) * q.ray * 1.35; ayy = ETOILES[q.s][1] + Math.sin(th) * q.ray * .55; }
      var tx0 = gcx + axx * gx, ty0 = cy + ayy * gy;
      var P = [[bx, by, z], [fx, fy, 0], [tx0, ty0, 0]], A = P[e.de], B = P[e.vers];
      // le passage : chacun part à son moment, se disperse en poussière, puis se pose
      var u = e.m;
      if (e.sens) u = lisser((u * 2.2 - q.retard) / 1.3);  // chacun à son tour : le passage dure, la poussière se voit
      var pous = Math.sin(Math.PI * u) * (e.sens ? 1 : 0);
      var X = A[0] + (B[0] - A[0]) * u + q.ecart[0] * pous * echelle * .9, Y = A[1] + (B[1] - A[1]) * u + q.ecart[1] * pous * echelle * .9;
      var ta = e.de === 2 ? TAILLE_ROLE[q.role] : TAILLE_VUE[e.de], tb = e.vers === 2 ? TAILLE_ROLE[q.role] : TAILLE_VUE[e.vers];
      proj[j] = { x: X, y: Y, z: A[2] + (B[2] - A[2]) * u, vie: vie, pous: pous, u: u, g: ta + (tb - ta) * u,
        ciel: (e.de === 2 ? (q.role === 0) * (1 - u) : 0) + (e.vers === 2 ? (q.role === 0) * u : 0) };
    }
    // les fils (s'effacent pendant la poussière)
    var vueFil = e.m < .5 ? e.de : e.vers, liens = vueFil === 0 ? liensCerveau : vueFil === 1 ? liensGraphe : [];
    var fil = e.sens ? Math.pow(Math.abs(e.m * 2 - 1), 3) : 1;
    if (vueFil === 2 && fil > .02) {  // l'Atlas : ton cerveau relié à chaque sujet, et les orbites
      ctx.lineWidth = 1;
      ETOILES.forEach(function (et, s3) {
        var ex = gcx + et[0] * gx, ey = cy + et[1] * gy;
        ctx.globalAlpha = fil * .22; ctx.strokeStyle = COULEURS[s3];
        ctx.beginPath(); ctx.moveTo(gcx, cy); ctx.lineTo(ex, ey); ctx.stroke();
        ctx.globalAlpha = fil * .1;
        for (var o = 0; o < 3; o++) { ctx.beginPath(); ctx.ellipse(ex, ey, (.065 + o * .038) * 1.35 * gx, (.065 + o * .038) * .55 * gy, 0, 0, 6.2832); ctx.stroke(); }
      });
    }
    if (e.naissance !== undefined) fil *= lisser((e.naissance - .55) / .45);
    ctx.lineWidth = 1;
    for (var l = 0; l < liens.length && fil > .02; l++) {
      var a = proj[liens[l][0]], c = proj[liens[l][1]];
      ctx.strokeStyle = COULEURS[points[liens[l][0]].s];
      ctx.globalAlpha = fil * (.05 + .16 * (a.z + 1.2) / 2.4);
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(c.x, c.y); ctx.stroke();
    }
    // les points : des lueurs, qui deviennent de petits pixels pendant le passage
    for (var j2 = 0; j2 < N; j2++) {
      var r = proj[j2], q2 = points[j2];
      if (r.vie <= 0) continue;
      var coul = COULEURS[q2.s], prof = (r.z + 1.2) / 2.4;
      var pouls = 1 + Math.sin(age * 2 + q2.phase) * .15;
      if (r.pous > .25) {  // la poussière : un pixel net
        ctx.globalAlpha = r.vie * (.55 + .45 * r.pous); ctx.fillStyle = coul;
        var px = mobile ? 1.5 : 2; ctx.fillRect(r.x - px / 2, r.y - px / 2, px, px);
        continue;
      }
      var plat = e.de === 0 && e.vers === 0 ? 0 : 1 - (e.de === 0 ? 1 - r.u : e.vers === 0 ? r.u : 0);  // hors du cerveau
      var scint = r.ciel ? .55 + .45 * Math.sin(age * 3 + q2.phase * 9) : 1;
      var t = (q2.fiche ? 8 : 3 + prof * 2.8) * pouls * (mobile ? .8 : 1) * (.5 + .5 * r.vie) * (mobile ? r.g * (1 - .5 * plat) : r.g);  // petit écran : groupes serrés, lueurs plus fines
      ctx.globalAlpha = r.vie * (q2.fiche ? .95 : (.25 + .6 * prof)) * (mobile ? 1 - .45 * plat : 1) * (1 - .45 * r.ciel) * scint;
      ctx.drawImage(sprite(coul), r.x - t, r.y - t, t * 2, t * 2);
    }
    ctx.globalCompositeOperation = 'source-over';
    // les noms : quelques fiches sur le cerveau, les sujets sur le graphe
    if (!mobile && L > 980 && e.naissance === undefined) {
      POLICE = POLICE || '500 14px ' + getComputedStyle(document.body).fontFamily; ctx.font = POLICE; ctx.textBaseline = 'middle';
      var fr = langue === 'fr';
      if (e.de === 0 && e.vers === 0 || e.de === 0 && e.m < .15) {
        var noms = fr && FR.etiquettes && FR.etiquettes.length ? FR.etiquettes : ETIQUETTES_EN, places = [];
        etiquetes.forEach(function (et) {
          var q3 = proj[et.i], vis = lisser((q3.z - .15) / .35) * (1 - e.m / .15);
          if (vis <= .02) return;
          var texte = noms[et.texte], l = ctx.measureText(texte).width + 26, coul = COULEURS[points[et.i].s];
          var gauche = q3.x + 18 + l > L - 8, tx = gauche ? q3.x - 18 - l : q3.x + 18, ty = q3.y - 16, boite = [tx, ty - 13, l, 26];
          if (places.some(function (b2) { return boite[0] < b2[0] + b2[2] + 6 && b2[0] < boite[0] + boite[2] + 6 && boite[1] < b2[1] + b2[3] + 4 && b2[1] < boite[1] + boite[3] + 4; })) return;
          places.push(boite);
          ctx.globalAlpha = vis * .8; ctx.strokeStyle = coul; ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(q3.x, q3.y); ctx.lineTo(gauche ? tx + l : tx, ty); ctx.stroke();
          pilule(tx, ty, texte, coul, vis * .95, false);
        });
      }
      var nomsVue = e.sens ? (e.m > .85 ? e.vers : -1) : e.de, fondu = e.sens ? (e.m - .85) / .15 : 1;
      if (nomsVue === 2) {  // l'Atlas : le nom de chaque étoile, et ton cerveau au centre
        ctx.textAlign = 'center';
        ctx.textAlign = 'start';
        pilule(gcx, cy + .085 * gy, fr ? 'Ton cerveau' : 'Your brain', '#cfd8ff', fondu * .95, true);
        ETOILES.forEach(function (et, s4) { pilule(gcx + et[0] * gx, cy + (et[1] + .16) * gy, (fr ? SUJETS_FR : SUJETS_EN)[s4], COULEURS[s4], fondu * .95, true); });
      }
      if (nomsVue === 1) {
        ctx.textAlign = 'center';
        CENTRES.forEach(function (c2, s) {
          var tx = gcx + c2[0] * gx, ty = cy + (c2[1] - .07 - .05 * Math.sqrt(parSujet[s].length / 40)) * gy;
          pilule(tx, ty, (fr ? SUJETS_FR : SUJETS_EN)[s], COULEURS[s], fondu * .95, true);
        });
        ctx.textAlign = 'start';
      }
    }
    ctx.globalAlpha = 1;
  }

  var visible = true, enCours = false, depart = null;
  function boucle(t) {
    if (depart === null) depart = t;
    dessiner(t - depart);
    if (visible && !calme.matches && !document.hidden) requestAnimationFrame(boucle); else enCours = false;
  }
  function lancer() {
    if (calme.matches) { dessiner(1000 * (NAIT + 3)); return; }  // mouvement réduit : le cerveau, immobile
    if (!enCours && visible) { enCours = true; requestAnimationFrame(boucle); }
  }
  dimensionner();
  lancer();
  window.addEventListener('resize', function () { dimensionner(); if (calme.matches) dessiner(1000 * (NAIT + 3)); });
  document.addEventListener('visibilitychange', lancer);
  if (calme.addEventListener) calme.addEventListener('change', lancer);
  document.querySelectorAll('[data-langue]').forEach(function (b) {
    b.addEventListener('click', function () { if (calme.matches) dessiner(1000 * (NAIT + 3)); });
  });
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (entrees) {
      visible = entrees[0].isIntersecting;
      lancer();
    }).observe(toile);
  }
})();
