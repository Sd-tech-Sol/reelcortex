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
  addEventListener('hashchange', () => { if (requested()) select(requested(), false); });
  if (requested()) {
    select(requested(), false);
    wrap.scrollIntoView({ block: 'start' });
  }
})();
