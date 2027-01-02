/* Mes IA à distance (TASK-145) : Réglages › IA › « À distance ».
 * Une seule carte : fermé (un bouton pour ouvrir), ouvert (brancher une IA, les IA branchées, fermer).
 * Brancher montre trois étapes et un code qui vaut dix minutes; l'écran dit de lui-même quand c'est fait.
 * Seulement sur cet ordinateur. Les textes venant du serveur passent par textContent.
 */
(() => {
  'use strict';
  if (document.documentElement.hasAttribute('data-distant')) return;
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const VERT = '#5dd39e', ROUGE = '#ef5b5b';
  const toast = (t, c) => (window.S2B ? window.S2B.toast(t, c) : null);
  const bouton = (texte, cls, faire) => { const b = elt('button', cls || 'bouton petit', texte); b.type = 'button'; b.addEventListener('click', faire); return b; };
  const quand = (iso) => { try { return new Date(iso).toLocaleString(document.documentElement.lang || 'fr', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }); } catch { return iso; } };
  const copier = (texte) => {
    if (window.S2B && window.S2B.copierTexte) window.S2B.copierTexte(texte);
    else navigator.clipboard.writeText(texte).then(() => toast(_t('Copié'), VERT)).catch(() => {});
  };
  async function appel(chemin, corps) {
    const r = await fetch(`/api/mes_ia${chemin}`, corps === undefined ? { cache: 'no-store' }
      : { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(corps) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.detail || String(r.status));
    return d;
  }

  /** `partage()` : le choix affiché plus haut, pour dire ce que ces IA verront. */
  function carte(partage) {
    const c = elt('div', 'pia-appli mia'), corps = elt('div');
    c.append(elt('b', '', _t('À distance : Claude sur le Web et au téléphone, Claude Duet, ChatGPT')), corps);
    let etat = null, suivi = 0, etapes = false;
    const agir = (b, faire) => async () => {
      b.disabled = true;
      try { await faire(); } catch (err) { toast(err.message, ROUGE); }
      b.disabled = false;
    };
    const montrer = (e) => { etat = e; dessiner(); };

    async function ouvrir() {
      const p = partage();
      if (!p.categories.length) { toast(_t('Coche d’abord au moins un sujet, plus haut : sans ça, tes IA ne verraient rien.'), ROUGE); return; }
      if (!await window.S2BQuestion.confirmer(_t('Ouvrir une adresse sur Internet pour tes IA ? Personne n’entre sans un code affiché ici, sur cet ordinateur. Tes IA verront seulement les sujets cochés plus haut. Les fiches qu’elles lisent passent par les serveurs de Claude ou de ChatGPT.'), { oui: _t('Ouvrir') })) return;
      const r = await appel('/ouvrir', {});
      montrer(r.etat);
      if (r.ok) { toast(r.message, VERT); return; }
      const avis = elt('p', 'resultat-test ko', r.message); avis.setAttribute('role', 'alert');
      corps.prepend(avis);
      if (r.lien && /^https:\/\/login\.tailscale\.com\//.test(r.lien)) {
        const a = elt('a', 'bouton petit', _t('Ouvrir la page de Tailscale')); a.href = r.lien; a.target = '_blank'; a.rel = 'noopener noreferrer';
        avis.after(a);
      }
    }

    function suivre() {  // le code est affiché : on regarde si l'IA vient d'entrer
      clearTimeout(suivi);
      suivi = setTimeout(async () => {
        if (!c.isConnected || !etapes) return;
        try {
          const e = await appel('?vite=1');
          if (e.code.branche) {
            etapes = false; toast(_t('✓ {0} est branché à ton cerveau', e.code.branche), VERT);
            montrer(await appel(''));
            return;
          }
          etat.code = e.code;
          const z = corps.querySelector('.mia-reste');
          if (!e.code.code) { dessiner(); return; }
          essais(corps.querySelector('.mia-essais'));
          if (z) z.textContent = reste(e.code.reste_s);
        } catch { /* au prochain tour */ }
        suivre();
      }, 2000);
    }
    const essais = (p) => { if (p) p.textContent = etat.code.mauvais < 3 ? '' : _t('{0} mauvais codes reçus. Si ce n’est pas toi, quelqu’un d’autre essaie. Il ne peut pas annuler le tien : ton code reste bon.', etat.code.mauvais); };
    const reste = (s) => (s >= 90 ? _t('Encore bon {0} minutes', Math.round(s / 60)) : _t('Encore bon {0} secondes', s));

    function lesEtapes() {
      const ol = elt('ol', 'mia-etapes');
      const un = elt('li'); un.append(elt('span', '', _t('Copie cette adresse :')));
      const ligne = elt('div', 'appareils-copie'); ligne.append(elt('code', '', etat.adresse), bouton(_t('Copier'), 'bouton petit', () => copier(etat.adresse)));
      un.append(ligne);
      const deux = elt('li'); deux.append(elt('span', '', _t('Ajoute-la à ton IA, dans un navigateur sur un ordinateur :')));
      const ou = elt('ul');
      for (const [nom, lien, texte] of [
        ['Claude', 'https://claude.ai/customize/connectors', _t('Plugins (ou Connecteurs), « Ajouter », « Ajouter un connecteur personnalisé », puis colle l’adresse. Claude au téléphone et Claude Duet l’auront aussi.')],
        ['ChatGPT', 'https://chatgpt.com/plugins', _t('Plugins, le bouton « + », « Ajouter un serveur MCP personnalisé », puis colle l’adresse et choisis OAuth. Modifier une fiche dépend de ton forfait.')]]) {
        const li = elt('li'), a = elt('a', '', nom); a.href = lien; a.target = '_blank'; a.rel = 'noopener noreferrer';
        li.append(a, document.createTextNode(` : ${texte}`)); ou.append(li);
      }
      deux.append(ou);
      const trois = elt('li'); trois.append(elt('span', '', _t('Une page te demande un code. Écris celui-ci :')));
      if (etat.code.code) {
        const code = elt('output', 'mia-code', etat.code.code); code.setAttribute('aria-label', _t('Code à écrire : {0}', etat.code.code.split('').join(' ')));
        trois.append(code, elt('p', 'pia-note mia-reste', reste(etat.code.reste_s)),
          elt('p', 'pia-note', _t('Écris ce code seulement sur la page que tu viens d’ouvrir toi-même depuis ton IA, jamais sur un lien reçu de quelqu’un.')));
        const a = elt('p', 'resultat-test ko mia-essais'); a.setAttribute('role', 'status'); trois.append(a); essais(a);
      } else {
        trois.append(elt('p', 'pia-note', _t('Ce code est expiré.')), bouton(_t('Un nouveau code'), 'bouton petit', () => nouveau()));
      }
      ol.append(un, deux, trois);
      return ol;
    }
    async function nouveau() {
      try { etat.code = await appel('/code', {}); etapes = true; dessiner(); suivre(); corps.querySelector('.mia-etapes').scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
      catch (err) { toast(err.message, ROUGE); }
    }

    function dessiner() {
      const z = [], d = etat;
      const avertir = (texte) => { const a = elt('p', 'resultat-test ko', texte); a.setAttribute('role', 'alert'); z.push(a); };
      if (d.a_retirer) {
        avertir(_t('ReelCortex ne répond plus à tes IA, mais Tailscale n’a pas confirmé que l’adresse est retirée. ReelCortex réessaie tant qu’il est ouvert.'));
        const b = bouton(_t('Réessayer maintenant')); b.addEventListener('click', agir(b, async () => montrer((await appel('/fermer', {})).etat))); z.push(b);
      }
      if (d.autre_public) avertir(_t('Attention : autre chose que ReelCortex est visible par Internet à l’adresse de cet ordinateur. Regarde dans Tailscale ce que c’est, et ferme-le si tu ne le reconnais pas.'));
      if (!d.voulue) {
        z.push(elt('p', 'pia-etat-appli', _t('Demande à ton IA « cherche dans mon cerveau », même loin de la maison. Cet ordinateur doit être allumé, avec ReelCortex ouvert.')));
        if (!d.installe || !d.connecte) {
          z.push(elt('p', 'pia-etat-appli', d.installe ? _t('Tailscale est installé, mais il n’est pas connecté. Ouvre-le, connecte-toi, puis reviens ici.')
            : _t('Il faut d’abord Tailscale sur cet ordinateur (gratuit) : c’est lui qui donne une adresse sûre à ton ordinateur.')));
          if (!d.installe) { const a = elt('a', 'bouton petit', _t('Installer Tailscale')); a.href = 'https://tailscale.com/download'; a.target = '_blank'; a.rel = 'noopener noreferrer'; z.push(a); }
          z.push(bouton(_t('Vérifier encore'), 'bouton petit', () => charger()));
        } else {
          const b = bouton(_t('Ouvrir l’accès à distance'), 'bouton petit vert'); b.addEventListener('click', agir(b, ouvrir)); z.push(b);
        }
        corps.replaceChildren(...z); return;
      }
      const ligne = elt('p', 'pia-etat-appli'); ligne.append(elt('span', `mia-point${d.ouverte ? ' oui' : ''}`), document.createTextNode(d.ouverte ? _t('Accès ouvert. Personne n’entre sans un code de cet ordinateur.') : _t('En attente de Tailscale. L’accès revient dès qu’il répond.')));
      z.push(ligne);
      if (d.services.length) {
        const ul = elt('ul', 'mia-services');
        d.services.forEach((s) => {
          const li = elt('li'), texte = elt('span'); texte.append(elt('b', '', s.nom));
          texte.append(elt('small', '', ` ${!s.ici ? _t('branché à un autre de tes cerveaux') : s.vu ? _t('dernière visite : {0}', quand(s.vu)) : _t('branché le {0}', quand(s.cree))}${s.modifiee ? ` · ${_t('a écrit le {0}', quand(s.modifiee))}` : ''}`));
          const b = bouton(_t('Retirer')); b.setAttribute('aria-label', _t('Retirer l’accès de {0}', s.nom));
          b.addEventListener('click', agir(b, async () => {
            if (!await window.S2BQuestion.confirmer(_t('Retirer l’accès de {0} ? Il ne verra plus rien. Pour le remettre, il faudra un nouveau code.', s.nom), { oui: _t('Retirer'), danger: true })) return;
            montrer(await appel('/retirer', { id: s.id }));
          }));
          li.append(texte, b); ul.append(li);
        });
        z.push(ul);
      } else if (!etapes) z.push(elt('p', 'pia-etat-appli', _t('Aucune IA branchée pour l’instant.')));
      if (etapes) z.push(lesEtapes());
      const bas = elt('div', 'ligne-boutons');
      if (!etapes) { const b = bouton(_t('Brancher une IA'), 'bouton petit vert', () => nouveau()); b.disabled = !d.ouverte; bas.append(b); }
      else bas.append(bouton(_t('Terminer'), 'bouton petit', async () => { etapes = false; clearTimeout(suivi); await appel('/annuler_code', {}).catch(() => {}); charger(); }));
      const f = bouton(_t('Fermer l’accès à distance')); f.addEventListener('click', agir(f, async () => {
        const r = await appel('/fermer', {}); etapes = false; montrer(r.etat);
        if (r.ok && !r.etat.autre_public) toast(_t('Accès fermé. Tes IA à distance ne voient plus rien.'), VERT);
      }));
      bas.append(f); z.push(bas);
      if (Object.keys(partage().lobes).length || d.lobes) {
        const x = document.createElement('input'); x.type = 'checkbox'; x.checked = d.lobes;
        const l = elt('label', 'pia-case mia-lobes'); l.append(x, document.createTextNode(` ${_t('Leur montrer aussi mes cerveaux reliés cochés plus haut')}`));
        x.addEventListener('change', async () => {
          x.disabled = true;  // un clic à la fois : la case dit toujours vrai
          try { etat.lobes = (await appel('/lobes', { oui: x.checked })).lobes; } catch (err) { toast(err.message, ROUGE); }
          x.checked = etat.lobes; x.disabled = false;
        });
        z.push(l);
      }
      corps.replaceChildren(...z);
    }

    async function charger() {
      if (!etat) corps.replaceChildren(elt('p', 'pia-etat-appli', _t('Je regarde…')));
      try { montrer(await appel('')); } catch (err) { corps.replaceChildren(elt('p', 'resultat-test ko', err.message)); }
    }
    charger();
    return c;
  }
  window.S2BMesIA = { carte };
})();
