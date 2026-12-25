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
    marquerImagesManquantes();
    if (sauver) {
      try { localStorage.setItem(CLE_LANGUE, langue); } catch (e) { /* stockage refusé : tant pis */ }
    }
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

  // le cycle : naissance (2,8 s) → cerveau → poussière → graphe → poussière → cerveau…
  var NAIT = 2.8, CERVEAU = 8, VERS = 3.4, GRAPHE = 6.5, CYCLE = CERVEAU + VERS + GRAPHE + VERS;
  function etat(age) {
    if (age < NAIT) return { m: 0, naissance: age / NAIT };
    var t = (age - NAIT) % CYCLE;
    if (t < CERVEAU) return { m: 0 };
    if (t < CERVEAU + VERS) return { m: (t - CERVEAU) / VERS, sens: 1 };
    if (t < CERVEAU + VERS + GRAPHE) return { m: 1 };
    return { m: 1 - (t - CERVEAU - VERS - GRAPHE) / VERS, sens: -1 };
  }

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
      // le passage : chacun part à son moment, se disperse en poussière, puis se pose
      var u = e.m;
      if (e.sens) u = lisser((u * 2.2 - q.retard) / 1.3);  // chacun à son tour : le passage dure, la poussière se voit
      var pous = Math.sin(Math.PI * u) * (e.sens ? 1 : 0);
      var X = bx + (fx - bx) * u + q.ecart[0] * pous * echelle * .9, Y = by + (fy - by) * u + q.ecart[1] * pous * echelle * .9;
      proj[j] = { x: X, y: Y, z: z * (1 - u), vie: vie, pous: pous, u: u };
    }
    // les fils (s'effacent pendant la poussière)
    var liens = e.m < .5 ? liensCerveau : liensGraphe, fil = e.sens ? Math.pow(Math.abs(e.m * 2 - 1), 3) : 1;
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
      var t = (q2.fiche ? 8 : 3 + prof * 2.8) * pouls * (mobile ? .8 : 1) * (.5 + .5 * r.vie) * (mobile ? 1 - .45 * r.u : 1 + r.u * (q2.fiche ? .4 : .6));  // petit écran : groupes serrés, lueurs plus fines
      ctx.globalAlpha = r.vie * (q2.fiche ? .95 : (.25 + .6 * prof)) * (mobile ? 1 - .45 * r.u : 1);
      ctx.drawImage(sprite(coul), r.x - t, r.y - t, t * 2, t * 2);
    }
    ctx.globalCompositeOperation = 'source-over';
    // les noms : quelques fiches sur le cerveau, les sujets sur le graphe
    if (!mobile && L > 980 && e.naissance === undefined) {
      ctx.font = '500 12.5px ' + getComputedStyle(document.body).fontFamily; ctx.textBaseline = 'middle';
      var fr = langue === 'fr';
      if (e.m < .15) {
        var noms = fr && FR.etiquettes && FR.etiquettes.length ? FR.etiquettes : ETIQUETTES_EN, places = [];
        etiquetes.forEach(function (et) {
          var q3 = proj[et.i], vis = lisser((q3.z - .15) / .35) * (1 - e.m / .15);
          if (vis <= .02) return;
          var texte = noms[et.texte], larg = ctx.measureText(texte).width;
          var gauche = q3.x + 16 + larg + 12 > L - 8, tx = gauche ? q3.x - 16 - larg : q3.x + 16, ty = q3.y - 14, boite = [tx - 6, ty - 11, larg + 12, 22];
          if (places.some(function (b2) { return boite[0] < b2[0] + b2[2] + 6 && b2[0] < boite[0] + boite[2] + 6 && boite[1] < b2[1] + b2[3] + 4 && b2[1] < boite[1] + boite[3] + 4; })) return;
          places.push(boite);
          ctx.globalAlpha = vis * .9; ctx.strokeStyle = COULEURS[points[et.i].s];
          ctx.beginPath(); ctx.moveTo(q3.x + (gauche ? -4 : 4), q3.y - 3); ctx.lineTo(gauche ? tx + larg + 3 : tx - 3, ty + 2); ctx.stroke();
          ctx.fillStyle = 'rgba(4,6,12,.72)'; ctx.fillRect(boite[0], boite[1], boite[2], boite[3]);
          ctx.fillStyle = '#e8ebf5'; ctx.fillText(texte, tx, ty);
        });
      }
      if (e.m > .85) {
        ctx.textAlign = 'center';
        CENTRES.forEach(function (c2, s) {
          var tx = gcx + c2[0] * gx, ty = cy + (c2[1] - .07 - .05 * Math.sqrt(parSujet[s].length / 40)) * gy;
          ctx.globalAlpha = (e.m - .85) / .15 * .95; ctx.fillStyle = COULEURS[s];
          ctx.fillText((fr ? SUJETS_FR : SUJETS_EN)[s], tx, ty);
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
