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
    if (demo) demo.href = 'demo/?lang=' + langue;  // la démo s'ouvre dans la langue de la page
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

  // ------------------------------------------------------------------ le cerveau vivant
  var toile = document.getElementById('cerveau');
  if (!toile || !toile.getContext) return;
  var ctx = toile.getContext('2d');
  var calme = window.matchMedia('(prefers-reduced-motion: reduce)');
  var REGIONS = ['#F2994A', '#5DD39E', '#EF5B5B', '#9B7BFF', '#F2C94C', '#4FC3F7'];
  var ETIQUETTES_EN = ['No-knead crusty bread', 'Bowline: the rescue loop knot', 'Use a password manager',
    'Run a local model with Ollama', 'Fix a leaky faucet', 'Spot a phishing email'];

  // graine fixe : le même cerveau à chaque visite
  var graine = 7;
  function hasard() { graine = (graine * 16807) % 2147483647; return (graine - 1) / 2147483646; }

  var neurones = [];
  var synapses = [];
  var etiquetes = [];
  function construire(n) {
    graine = 7; neurones = []; synapses = []; etiquetes = [];
    // centres des régions, à la surface du cerveau (comme les régions de l'application)
    var centres = [[-.75, .25, .55], [.7, .3, .5], [-.55, -.35, -.55], [.6, -.3, -.55], [0, .75, -.1], [0, -.6, .35]];
    while (neurones.length < n) {
      var x = hasard() * 2 - 1, y = hasard() * 2 - 1, z = hasard() * 2 - 1;
      var gauche = x < 0;
      var hx = (x + (gauche ? .5 : -.5)) / .62, hy = y / .78, hz = z / .95;   // deux hémisphères
      if (hx * hx + hy * hy + hz * hz > 1) continue;
      if (Math.abs(x) < .05) continue;                                      // la scissure entre les deux
      var meilleur = 0, d0 = 9;
      centres.forEach(function (c, i) {
        var d = (x - c[0]) * (x - c[0]) + (y - c[1]) * (y - c[1]) + (z - c[2]) * (z - c[2]);
        if (d < d0) { d0 = d; meilleur = i; }
      });
      var dist = Math.sqrt(x * x + y * y + z * z);
      neurones.push({ x: x * 1.15, y: y * .95, z: z, r: meilleur, taille: .7 + hasard() * .9,
        naissance: .15 + dist * .75 + hasard() * .25, phase: hasard() * 6.28 });
    }
    neurones.forEach(function (a, i) {
      var proches = neurones.map(function (b, j) {
        var d = (a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y) + (a.z - b.z) * (a.z - b.z);
        return { j: j, d: d + (b.r === a.r ? 0 : .35) };
      }).filter(function (p) { return p.j !== i; }).sort(function (p, q) { return p.d - q.d; });
      proches.slice(0, 2).forEach(function (p) {
        if (p.j > i || neurones[p.j].r !== a.r) synapses.push([i, p.j]);
      });
    });
    // une fiche nommée par région : ce que le cerveau a appris
    for (var r = 0; r < 6; r++) {
      var choix = null;
      neurones.forEach(function (nn, i) { if (nn.r === r && nn.z > .1 && (!choix || nn.z > neurones[choix].z)) choix = i; });
      if (choix !== null) etiquetes.push({ i: choix, texte: r });
    }
  }

  var sprites = {};
  function sprite(couleur) {
    if (sprites[couleur]) return sprites[couleur];
    var c = document.createElement('canvas'); c.width = c.height = 64;
    var g = c.getContext('2d');
    var d = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    d.addColorStop(0, 'rgba(255,255,255,1)');
    d.addColorStop(.12, couleur);
    d.addColorStop(.4, couleur + '55');
    d.addColorStop(1, couleur + '00');
    g.fillStyle = d; g.fillRect(0, 0, 64, 64);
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
    cx = mobile ? L / 2 : L * .7;
    cy = H * (mobile ? .5 : .5);
    echelle = Math.min(mobile ? L * .36 : L * .21, H * .37);
    var voulu = mobile ? 110 : 190;
    if (neurones.length !== voulu) construire(voulu);
  }

  var inclinaison = .28, cibleInclinaison = .28, decalage = 0, cibleDecalage = 0;
  toile.parentElement.addEventListener('pointermove', function (e) {
    var r = toile.getBoundingClientRect();
    cibleDecalage = ((e.clientX - r.left) / r.width - .5) * .5;
    cibleInclinaison = .28 + ((e.clientY - r.top) / r.height - .5) * .3;
  });

  function lisser(t) { return t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t); }

  function dessiner(temps) {
    var age = temps / 1000;
    var angle = age * .07 + decalage - .5;
    inclinaison += (cibleInclinaison - inclinaison) * .04;
    decalage += (cibleDecalage - decalage) * .04;
    var ca = Math.cos(angle), sa = Math.sin(angle), ci = Math.cos(inclinaison), si = Math.sin(inclinaison);
    ctx.clearRect(0, 0, L, H);
    var proj = neurones.map(function (n) {
      var x = n.x * ca + n.z * sa, z = -n.x * sa + n.z * ca;
      var y = n.y * ci - z * si; z = n.y * si + z * ci;
      var p = 3.2 / (3.2 - z);
      var vie = lisser((age * .55 - n.naissance) / .35);
      return { x: cx + x * echelle * p, y: cy + y * echelle * p, z: z, p: p, vie: vie };
    });
    // la cellule de départ : le cerveau commence par une seule cellule
    var noyau = 1 - lisser((age * .55 - .55) / .6) * .55;
    ctx.globalCompositeOperation = 'lighter';
    ctx.drawImage(sprite('#9B7BFF'), cx - 70 * noyau, cy - 70 * noyau, 140 * noyau, 140 * noyau);
    // synapses
    ctx.lineWidth = 1;
    synapses.forEach(function (s) {
      var a = proj[s[0]], b = proj[s[1]];
      var vie = Math.min(a.vie, b.vie);
      if (vie <= 0) return;
      var profondeur = (a.z + b.z + 2.4) / 4.8;
      ctx.strokeStyle = REGIONS[neurones[s[0]].r];
      ctx.globalAlpha = vie * (.06 + .22 * profondeur);
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
    });
    // neurones
    proj.forEach(function (q, i) {
      if (q.vie <= 0) return;
      var n = neurones[i];
      var pouls = 1 + Math.sin(age * 1.6 + n.phase) * .12;
      var t = (8 + n.taille * 10) * q.p * pouls * (mobile ? .8 : 1) * (.4 + .6 * q.vie);
      ctx.globalAlpha = q.vie * (.35 + .65 * (q.z + 1.2) / 2.4);
      ctx.drawImage(sprite(REGIONS[n.r]), q.x - t, q.y - t, t * 2, t * 2);
    });
    ctx.globalCompositeOperation = 'source-over';
    // quelques fiches nommées, à l'avant seulement (grand écran)
    if (!mobile && L > 980) {
      var noms = langue === 'fr' && FR.etiquettes && FR.etiquettes.length ? FR.etiquettes : ETIQUETTES_EN;
      ctx.font = '500 12.5px ' + getComputedStyle(document.body).fontFamily;
      ctx.textBaseline = 'middle';
      var places = [];
      etiquetes.forEach(function (e) {
        var q = proj[e.i];
        var vis = lisser((q.z - .05) / .4) * lisser((age * .55 - 1.6) / .5);
        if (vis <= 0.02) return;
        var texte = noms[e.texte];
        var largeur = ctx.measureText(texte).width;
        var aGauche = q.x + 16 + largeur + 12 > L - 8;            // jamais coupée par le bord de l'écran
        var tx = aGauche ? q.x - 16 - largeur : q.x + 16, ty = q.y - 14;
        var boite = [tx - 6, ty - 11, largeur + 12, 22];
        var chevauche = places.some(function (b) {
          return boite[0] < b[0] + b[2] + 6 && b[0] < boite[0] + boite[2] + 6 && boite[1] < b[1] + b[3] + 4 && b[1] < boite[1] + boite[3] + 4;
        });
        if (chevauche) return;                                    // une étiquette à la fois par endroit
        places.push(boite);
        ctx.globalAlpha = vis * .9;
        ctx.strokeStyle = REGIONS[neurones[e.i].r];
        ctx.beginPath(); ctx.moveTo(q.x + (aGauche ? -4 : 4), q.y - 3); ctx.lineTo(aGauche ? tx + largeur + 3 : tx - 3, ty + 2); ctx.stroke();
        ctx.fillStyle = 'rgba(4,6,12,.72)';
        ctx.fillRect(boite[0], boite[1], boite[2], boite[3]);
        ctx.fillStyle = '#e8ebf5';
        ctx.fillText(texte, tx, ty);
      });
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
    if (calme.matches) { dessiner(12000); return; }  // mouvement réduit : le cerveau adulte, immobile
    if (!enCours && visible) { enCours = true; requestAnimationFrame(boucle); }
  }
  dimensionner();
  lancer();
  window.addEventListener('resize', function () { dimensionner(); if (calme.matches) dessiner(12000); });
  document.addEventListener('visibilitychange', lancer);
  if (calme.addEventListener) calme.addEventListener('change', lancer);
  document.querySelectorAll('[data-langue]').forEach(function (b) {
    b.addEventListener('click', function () { if (calme.matches) dessiner(12000); });
  });
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (entrees) {
      visible = entrees[0].isIntersecting;
      lancer();
    }).observe(toile);
  }
})();
