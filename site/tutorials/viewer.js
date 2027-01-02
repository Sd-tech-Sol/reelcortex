(() => {
  'use strict';
  const player = document.getElementById('guide-video');
  const wrap = document.getElementById('lecture');
  const title = document.getElementById('selected-title');
  const time = document.getElementById('selected-time');
  const error = document.getElementById('guide-error');
  const items = new Map(Array.from(document.querySelectorAll('a[data-episode]'), a => [a.dataset.episode, a]));
  const prefix = player.dataset.prefix;
  const inFrench = document.documentElement.lang === 'fr';
  let active = 'trailer';
  function select(key, play) {
    const link = items.get(key);
    if (!link) return;
    if (active !== key) {
      player.pause();
      error.hidden = true;
      while (player.firstChild) player.firstChild.remove();
      for (const lang of ['en', 'fr']) {
        const track = document.createElement('track');
        track.kind = 'subtitles';
        track.srclang = lang;
        track.label = lang === 'fr' ? 'Français' : 'English';
        track.src = prefix + 'media/' + key + '.' + lang + '.vtt' + (link.dataset.v ? '?v=' + link.dataset.v : '');
        if (inFrench && lang === 'fr') track.default = true;
        player.append(track);
      }
      player.src = link.href;
      title.textContent = link.dataset.title;
      time.textContent = link.dataset.time;
      for (const [id, item] of items) {
        if (id === key) item.setAttribute('aria-current', 'true');
        else item.removeAttribute('aria-current');
      }
      // ?v= : une nouvelle version des vidéos ou de l'image n'est jamais cachée par l'ancienne dans le navigateur
      if (key === 'trailer') player.poster = prefix + 'poster.webp' + (player.dataset.v ? '?v=' + player.dataset.v : ''); else player.removeAttribute('poster');
      active = key;
      player.load();
    }
    if (play) {
      wrap.scrollIntoView({ block: 'start' });
      player.focus({ preventScroll: true });
      player.play().catch(() => {});
    }
  }
  function requested() {
    const hit = /^(?:#ep-)(\d{2}|trailer)$/.exec(location.hash);
    return hit ? hit[1] : null;
  }
  for (const [id, link] of items) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      history.replaceState(null, '', '#ep-' + id);
      select(id, true);
    });
  }
  player.addEventListener('error', () => { error.hidden = false; });

  // TASK-098 (OWNER, 25 déc.) : « Tout regarder » enchaîne toutes les vidéos avec leur titre en transition; dès qu'une
  // vidéo joue, le lecteur prend toute la largeur du cadre (grand, pas plein écran) et, dessous, une bande permet de
  // passer d'une vidéo à l'autre.
  const hero = document.querySelector('.guides-hero');
  const strip = document.getElementById('guide-strip');
  const reduire = document.getElementById('guide-reduire');
  const carte = document.getElementById('guide-transition');
  const ordre = ['trailer'].concat(Array.from(document.querySelectorAll('.guide-card'), a => a.dataset.episode));
  const boutons = new Map(Array.from(strip ? strip.querySelectorAll('[data-strip]') : [], b => [b.dataset.strip, b]));
  let enchainer = false, attente = 0;
  function marquer(key) {
    for (const [id, b] of boutons) {
      if (id === key) { b.setAttribute('aria-current', 'true'); b.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' }); }
      else b.removeAttribute('aria-current');
    }
  }
  function cinema(oui) {
    if (!hero || !strip) return;
    hero.classList.toggle('cinema', oui); strip.hidden = !oui; reduire.hidden = !oui;
    if (oui) { marquer(active); wrap.scrollIntoView({ block: 'start', behavior: 'smooth' }); }
  }
  function choisir(key, depuisBande) {
    clearTimeout(attente); carte.hidden = true;
    history.replaceState(null, '', '#ep-' + key);
    select(key, true); marquer(key);
    if (!depuisBande) wrap.scrollIntoView({ block: 'start' });
  }
  player.addEventListener('play', () => { if (!hero.classList.contains('cinema')) cinema(true); });
  for (const [id, b] of boutons) b.addEventListener('click', () => choisir(id, true));
  if (reduire) reduire.addEventListener('click', () => { enchainer = false; cinema(false); });
  addEventListener('keydown', e => { if (e.key === 'Escape' && hero.classList.contains('cinema') && !document.fullscreenElement) { enchainer = false; cinema(false); } });
  const tout = document.getElementById('watch-all');
  if (tout) tout.addEventListener('click', () => { enchainer = true; cinema(true); choisir(ordre[1], false); });
  // OWNER (25 déc.) : « quand elle a fini, l'autre d'après embarque toute seule » : toujours, pas seulement avec
  // « Tout regarder » (« Revenir à la liste » ou Échap arrêtent l'enchaînement)
  player.addEventListener('play', () => { enchainer = true; });
  player.addEventListener('ended', () => {
    if (!enchainer) return;
    const suivant = ordre[ordre.indexOf(active) + 1];
    if (!suivant) { enchainer = false; return; }
    const lien = items.get(suivant);
    document.getElementById('transition-numero').textContent = suivant === 'trailer' ? '' : items.get(suivant).querySelector('.guide-number').textContent;
    document.getElementById('transition-titre').textContent = lien ? lien.dataset.title : '';
    carte.hidden = false; carte.classList.remove('vu'); void carte.offsetWidth; carte.classList.add('vu');
    attente = setTimeout(() => { choisir(suivant, true); }, 2600);
  });
  addEventListener('hashchange', () => { if (requested()) select(requested(), false); });
  if (requested()) {
    select(requested(), false);
    wrap.scrollIntoView({ block: 'start' });
  }
})();
