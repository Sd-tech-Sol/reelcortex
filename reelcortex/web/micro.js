/* Parler au lieu d'écrire (TASK-137, OWNER : « le micro là, pour qu'on parle »). On clique, on parle, les mots s'écrivent
 * dans la recherche, et on peut les corriger. La voix est transcrite par cet ordinateur (Whisper, celui des vidéos) puis
 * effacée; rien ne part sur Internet. Le micro ne s'ouvre que sur un clic et se ferme dès qu'on a fini.
 * Sur un téléphone relié : pas de bouton, son clavier a déjà le sien. Dans la démo en ligne non plus : rien n'y transcrit la voix. */
(() => {
  'use strict';
  if (document.documentElement.hasAttribute('data-distant') || window.S2B_DEMO) return;
  const $ = (s) => document.querySelector(s);
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const S = () => window.S2B || {};
  const dire = (t) => { if (S().toast) S().toast(t, '#ffd166'); };
  const SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>';
  const SILENCE = 1500, RIEN = 8000, MAXI = 45000;  // ms : fin de phrase, personne ne parle, durée la plus longue

  async function poster(url, corps) {
    const r = await fetch(url, { method: 'POST', headers: { 'X-S2B': '1' }, body: corps });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(typeof d.detail === 'string' ? d.detail : String(r.status));
    return d;
  }

  // ------------------------------------------------------------ la bulle : elle écoute, puis elle écrit
  const bulle = elt('div', 'micro-bulle'); bulle.hidden = true; bulle.setAttribute('role', 'status');
  const ondes = elt('span', 'micro-ondes'); const barres = Array.from({ length: 5 }, () => { const i = elt('i'); ondes.append(i); return i; });
  const mot = elt('span', 'micro-mot');
  const fini = elt('button', 'bouton petit', _t('J’ai fini')), annuler = elt('button', 'bouton petit', _t('Annuler'));
  fini.type = annuler.type = 'button';
  bulle.append(ondes, mot, fini, annuler); document.body.append(bulle);

  let seance = null;  // { flux, enr, ctx, bouton, champ, annule }
  function montrer(etat, bouton) {
    bulle.hidden = false; bulle.dataset.etat = etat;
    mot.textContent = etat === 'ecoute' ? _t('Je t’écoute…') : etat === 'ouvre' ? _t('J’ouvre le micro…') : _t('J’écris ce que tu as dit…');
    fini.hidden = etat !== 'ecoute';
    let r = bouton.getBoundingClientRect();
    if (!r.width) r = ($('.barre') || document.body).getBoundingClientRect();  // fenêtre étroite : le bouton vient de se refermer avec le menu ☰
    bulle.style.top = `${Math.round(r.bottom + 10)}px`;
    bulle.style.right = `${Math.max(12, Math.round(innerWidth - r.right))}px`;
    document.querySelectorAll('.micro-bouton').forEach((b) => b.setAttribute('aria-pressed', String(etat === 'ecoute')));
  }
  function ranger() {
    bulle.hidden = true; seance = null;
    document.querySelectorAll('.micro-bouton').forEach((b) => b.setAttribute('aria-pressed', 'false'));
  }
  const fermerMicro = (s) => { if (s.flux) s.flux.getTracks().forEach((t) => t.stop()); if (s.ctx) s.ctx.close().catch(() => {}); cancelAnimationFrame(s.raf); clearInterval(s.garde); };
  const arreter = (jeter) => { const s = seance; if (!s) return; s.annule = s.annule || !!jeter; if (s.enr && s.enr.state !== 'inactive') s.enr.stop(); else { fermerMicro(s); if (jeter) ranger(); } };

  /** Le niveau de la voix : il fait bouger les barres et dit quand la phrase est finie. */
  function surveiller(s) {
    s.ctx = new (window.AudioContext || window.webkitAudioContext)();
    const a = s.ctx.createAnalyser(); a.fftSize = 1024; s.ctx.createMediaStreamSource(s.flux).connect(a);
    const v = new Float32Array(a.fftSize), debut = performance.now(); let fond = 0.004, parle = 0, derniere = debut;
    s.garde = setInterval(() => {  // par le temps, pas par l'image : la phrase finit même si la page est ralentie
      a.getFloatTimeDomainData(v); let e = 0; for (const x of v) e += x * x; const force = Math.sqrt(e / v.length), t = performance.now();
      if (t - debut < 300) fond = Math.max(fond, Math.min(0.02, force));
      if (force > Math.max(0.01, fond * 2.5)) { parle += 1; derniere = t; }
      s.force = force; s.parle = parle > 2;
      if ((s.parle && t - derniere > SILENCE) || (!s.parle && t - debut > RIEN) || t - debut > MAXI) arreter(false);
    }, 60);
    const calme = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const bouge = (t) => { const n = Math.min(1, (s.force || 0) * 9); barres.forEach((b, i) => { b.style.transform = `scaleY(${(0.18 + n * (0.55 + 0.45 * Math.sin(t / 90 + i * 1.7))).toFixed(2)})`; }); if (!calme) s.raf = requestAnimationFrame(bouge); };
    s.raf = requestAnimationFrame(bouge);
  }

  function ecrire(champ, texte) {
    champ.value = texte; champ.dispatchEvent(new Event('input', { bubbles: true }));
    champ.focus(); champ.setSelectionRange(texte.length, texte.length);  // prêt à être corrigé
  }
  const raison = (e) => (e.name === 'NotAllowedError' ? _t('Le micro est bloqué. Clique sur l’icône à gauche de l’adresse, puis autorise le micro.')
    : e.name === 'NotFoundError' ? _t('Aucun micro trouvé sur cet ordinateur.')
      : e.name === 'NotReadableError' ? _t('Le micro est déjà pris par un autre programme.') : _t('Micro indisponible : {0}', e.message));

  async function parler(bouton, ouChercher) {
    if (seance) { if (seance.enr) arreter(false); return; }  // deuxième clic : « j'ai fini »
    const s = seance = { bouton };
    montrer('ouvre', bouton);
    try {
      const etat = await (await fetch('/api/dictee', { cache: 'no-store' })).json().catch(() => ({ pret: true }));
      if (s.annule) { ranger(); return; }
      if (etat.pret === false) {  // rien ne se télécharge sans le dire
        ranger();
        if (!await window.S2BQuestion.confirmer(_t('Pour t’écouter, ReelCortex a besoin de son modèle de voix ({0} Mo, gratuit). Il se télécharge une seule fois, puis tout se passe sur cet ordinateur.', etat.taille_mo || '?'), { oui: _t('Télécharger') })) return;
        dire(_t('Téléchargement du modèle de voix… Tu peux continuer; je te le dis quand c’est prêt.'));
        poster('/api/dictee/preparer').then(() => S().toast(_t('Le micro est prêt : clique dessus et parle.'), '#5dd39e', true), (e) => dire(e.message));
        return;
      }
      if (!navigator.mediaDevices || !window.MediaRecorder) throw new Error(_t('ce navigateur ne le permet pas'));
      s.flux = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      if (s.annule) { fermerMicro(s); ranger(); return; }
    } catch (e) { fermerMicro(s); ranger(); dire(raison(e)); return; }
    poster('/api/dictee/preparer').catch(() => { /* la vraie erreur sera dite à la transcription */ });  // le modèle se charge pendant qu'on parle
    const morceaux = []; s.enr = new MediaRecorder(s.flux);
    s.enr.ondataavailable = (e) => { if (e.data.size) morceaux.push(e.data); };
    s.enr.onstop = async () => {
      fermerMicro(s);  // le micro se ferme avant tout le reste
      if (s.annule) { ranger(); return; }
      if (!s.parle) { ranger(); dire(_t('Je n’ai rien entendu. Vérifie ton micro et réessaie.')); return; }
      montrer('ecrit', bouton);
      try {
        const d = await poster('/api/dictee', new Blob(morceaux, { type: 'audio/webm' }));
        if (s.annule) return;
        if (d.recherche) ecrire(ouChercher(), d.recherche); else dire(_t('Je n’ai pas compris de mots. Réessaie en parlant un peu plus près du micro.'));
      } catch (e) { if (!s.annule) dire(e.message); } finally { if (seance === s) ranger(); }
    };
    s.enr.start(); surveiller(s); montrer('ecoute', bouton);
  }
  fini.addEventListener('click', () => arreter(false));
  annuler.addEventListener('click', () => { if (!seance) return; seance.annule = true; const ecrit = bulle.dataset.etat === 'ecrit'; arreter(true); if (ecrit) ranger(); });
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && seance) { e.preventDefault(); e.stopImmediatePropagation(); annuler.click(); } }, true);
  document.addEventListener('visibilitychange', () => { if (document.hidden && seance && seance.enr) arreter(false); });  // jamais un micro ouvert derrière une autre page

  // ------------------------------------------------------------ les boutons
  function bouton(cls) {
    const b = elt('button', `${cls} micro-bouton`); b.type = 'button'; b.innerHTML = SVG; b.setAttribute('aria-pressed', 'false');
    b.title = _t('Parler pour chercher'); b.setAttribute('aria-label', _t('Parler pour chercher')); return b;
  }
  const chercher = $('#btn-chercher');
  if (chercher) {
    const b = bouton('bouton icone'); b.id = 'btn-micro'; chercher.after(b);
    b.addEventListener('click', () => parler(b, () => { document.body.classList.add('recherche-ouverte'); chercher.setAttribute('aria-expanded', 'true'); return $('#recherche'); }));
  }
  /** Un micro dans un champ de recherche : le tableau complet, et la fenêtre Fiches du cerveau. */
  function dansChamp(zone, champ) {
    const b = bouton('micro-champ'); zone.append(b);
    b.addEventListener('click', (e) => { e.preventDefault(); parler(b, () => champ); });
  }
  window.S2BMicro = { dansChamp, actif: () => !!seance };
  document.querySelectorAll('.tb-recherche').forEach((z) => dansChamp(z, z.querySelector('input')));
})();
