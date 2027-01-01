/* Cet appareil, enfant d'un ReelCortex « mère » (TASK-090).
 * OWNER : « j'installe sur mon laptop, je dis que j'ai déjà un ReelCortex (mère), et ça me donne accès au même
 * cerveau, synchronisé ». Trois morceaux :
 * - l'assistant « Relier à ma mère » (premier lancement, ou Réglages › Appareils) : trouver la mère par son adresse
 *   (Wi-Fi ou Tailscale) ou par le lien de son QR, comparer ses mots d'empreinte, taper son code à 6 chiffres, choisir
 *   où garder la copie, première copie;
 * - dans Réglages › Appareils, sur un appareil déjà jumelé : « Suivre comme mère »;
 * - une pastille dans la barre du haut : « Relié à … · à jour » ou « Hors ligne · n liens en attente » (un clic
 *   synchronise tout de suite).
 * La mère fait toujours les fiches; ici, on garde une copie qu'on lit même hors ligne. */
(() => {
  'use strict';
  const _t = window._t || ((s, ...a) => s.replace(/\{(\d+)\}/g, (m, i) => (a[i] != null ? a[i] : m)));
  const $ = (s) => document.querySelector(s);
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const lire = async (u) => { const r = await fetch(u, { headers: { 'X-S2B': '1' } }); const d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(d.detail || `erreur ${r.status}`); return d; };
  const envoyer = async (u, corps) => {
    const r = await fetch(u, { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(corps || {}) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(typeof d.detail === 'string' ? d.detail : `erreur ${r.status}`);
    return d;
  };
  const champ = (placeholder, valeur = '') => { const c = elt('input', 'champ-texte'); c.type = 'text'; c.placeholder = placeholder; c.value = valeur; c.spellcheck = false; return c; };
  const bouton = (texte, cls = 'bouton petit') => { const b = elt('button', cls, texte); b.type = 'button'; return b; };
  const ilYa = (iso) => {
    if (!iso) return _t('jamais');
    const s = Math.max(0, (Date.now() - new Date(iso)) / 1000);
    if (s < 90) return _t('à l’instant'); if (s < 3600) return _t('il y a {0} min', Math.round(s / 60));
    if (s < 86400) return _t('il y a {0} h', Math.round(s / 3600)); return _t('il y a {0} j', Math.round(s / 86400));
  };

  // ------------------------------------------------------------------ l'assistant « Relier à ma mère »
  function assistant(zone, fini, annuler) {
    const erreur = elt('p', 'resultat-test ko');
    const etape1 = () => {
      const adresse = champ(_t('Adresse de ton appareil principal, ex. 192.168.1.20 ou 100.101.102.103'));
      const port = champ('8766', '8766'); port.inputMode = 'numeric'; port.style.maxWidth = '90px';
      const lien = champ(_t('…ou colle le lien de son QR (https://…/jumeler?code=…)'));
      const trouver = bouton(_t('Trouver mon appareil principal'), 'bouton principal');
      const ligne = elt('div', 'ligne-boutons'); ligne.append(adresse, port);
      const guide = elt('ol', 'liste-astuces');
      [_t('Sur ton PC (l’appareil principal) : Réglages › Appareils › coche « Relier mes appareils (réseau local) ».'),
        _t('Toujours sur l’appareil principal : « Jumeler un appareil ». Un code à 6 chiffres, un QR et ses adresses s’affichent.'),
        _t('Ici : tape une de ses adresses (ou colle le lien du QR), puis « Trouver mon appareil principal ».')].forEach((x) => guide.appendChild(elt('li', '', x)));
      const loin = elt('details', 'petit-texte');
      loin.append(elt('summary', '', _t('Hors de la maison (travail, chalet, cellulaire) ?')),
        elt('p', '', _t('Installe Tailscale (gratuit) sur ton appareil principal et sur cet appareil, et connecte-les au même compte. Ton appareil principal a alors une adresse en 100.x.x.x qui fonctionne de partout, sans rien ouvrir sur Internet. Relie-toi une fois à la maison : ReelCortex retient toutes ses adresses et essaie la bonne automatiquement.')));
      trouver.addEventListener('click', async () => {
        erreur.textContent = ''; trouver.disabled = true;
        const cible = lien.value.trim() ? { lien: lien.value.trim() } : { adresse: adresse.value.trim(), port: parseInt(port.value, 10) || 8766 };
        try { etape2(cible, await envoyer('/api/appareils/sonder', cible)); }
        catch (e) { erreur.textContent = e.message; trouver.disabled = false; }
      });
      const fin = elt('div', 'ligne-boutons fin');
      if (annuler) { const b = bouton(_t('Retour'), 'bouton petit'); b.addEventListener('click', annuler); fin.append(b); }
      fin.append(trouver);
      zone.replaceChildren(elt('h1', '', _t('Relier à mon appareil principal')),
        elt('p', 'resume', _t('Ton appareil principal est celui où ReelCortex est déjà installé, ton PC de la maison. Cet appareil-ci en gardera une copie lisible même hors ligne, et l’appareil principal fera les fiches des vidéos que tu ajoutes ici.')),
        guide, ligne, lien, loin, erreur, fin);
      adresse.focus();
    };
    const etape2 = (cible, info) => {
      const code = champ(_t('Code à 6 chiffres affiché sur ton appareil principal')); code.inputMode = 'numeric'; code.maxLength = 6; code.style.maxWidth = '260px';
      if (cible.lien) { try { code.value = new URL(cible.lien).searchParams.get('code') || ''; } catch { /* */ } }
      const relier = bouton(_t('Relier'), 'bouton principal');
      relier.addEventListener('click', async () => {
        if (!/^\d{6}$/.test(code.value.trim())) { code.focus(); erreur.textContent = _t('Tape le code à 6 chiffres affiché sur ton appareil principal.'); return; }
        erreur.textContent = ''; relier.disabled = true;
        try {
          const corps = cible.lien ? { lien: cible.lien } : { adresse: cible.adresse, port: cible.port, empreinte: info.empreinte, code: code.value.trim() };
          if (cible.lien && !new URL(cible.lien).searchParams.get('code')) corps.lien = `${cible.lien}${cible.lien.includes('?') ? '&' : '?'}code=${code.value.trim()}`;
          await envoyer('/api/appareils/jumeler', corps);
          etape3(info);
        } catch (e) { erreur.textContent = e.message; relier.disabled = false; }
      });
      const retour = bouton(_t('Retour'), 'bouton petit'); retour.addEventListener('click', etape1);
      const fin = elt('div', 'ligne-boutons fin'); fin.append(retour, relier);
      const mots = elt('p', 'empreinte', info.empreinte_lisible || '');
      zone.replaceChildren(elt('h1', '', _t('Est-ce le bon appareil ?')),
        elt('p', 'resume', _t('Trouvé : « {0} ». Vérifie que ton appareil principal affiche exactement cette empreinte (elle prouve que personne ne se fait passer pour lui) :', info.nom || '?')),
        mots, code, erreur, fin);
      code.focus();
    };
    const etape3 = async (info) => {
      let defaut = '';
      try { defaut = (await lire('/api/enfant')).dossier_defaut || ''; } catch { /* */ }
      const dossier = champ(_t('Dossier de la copie'), defaut);
      const parcourir = bouton(_t('Parcourir…'), 'bouton petit');
      parcourir.addEventListener('click', async () => { try { const d = await envoyer('/api/cerveau/parcourir'); if (d.chemin) dossier.value = d.chemin; } catch (e) { erreur.textContent = e.message; } });
      const copier = bouton(_t('Copier mon cerveau ici'), 'bouton principal');
      const progres = elt('p', 'petit-texte');
      copier.addEventListener('click', async () => {
        erreur.textContent = ''; copier.disabled = true; parcourir.disabled = true;
        progres.textContent = _t('Copie en cours : toutes tes fiches et leurs images. La première fois, ça peut prendre quelques minutes…');
        try {
          const e = await envoyer('/api/enfant/devenir', { id: info.id, dossier: dossier.value.trim() });
          const n = (e.rapport && e.rapport.fichiers) || 0;
          progres.textContent = e.en_ligne ? _t('Copie faite : {0} fichier(s). Cet appareil suit maintenant {1}.', n, e.nom) : _t('Relié à {0}, mais la copie n’a pas pu se faire maintenant ({1}). Elle se fera automatiquement dès que ton appareil principal sera joignable.', e.nom, e.erreur || '?');
          majPastille(e);
          setTimeout(() => fini(e), 1200);
        } catch (err) { erreur.textContent = err.message; copier.disabled = false; parcourir.disabled = false; progres.textContent = ''; }
      });
      const ligne = elt('div', 'ligne-boutons'); ligne.append(dossier, parcourir);
      const fin = elt('div', 'ligne-boutons fin'); fin.append(copier);
      zone.replaceChildren(elt('h1', '', _t('Où garder la copie ?')),
        elt('p', 'resume', _t('Relié à « {0} ». Ses fiches seront copiées dans ce dossier, qui devient le cerveau de cet appareil. La copie se met à jour automatiquement, toutes les 3 minutes quand ton appareil principal est joignable.', info.nom || '?')),
        ligne, progres, erreur, fin);
    };
    etape1();
  }

  // ------------------------------------------------------------------ Réglages › Appareils : « Suivre comme mère »
  function blocDistant(d, etatEnfant, redessiner) {
    const z = elt('div', 'ligne-boutons');
    if (etatEnfant && etatEnfant.actif && etatEnfant.id === d.id) {
      z.append(elt('span', 'petit-texte', _t('Appareil principal · copie dans {0} · {1}', etatEnfant.dossier || '?', ilYa(etatEnfant.derniere))));
      const s = bouton(_t('Synchroniser maintenant'), 'bouton petit vert');
      s.addEventListener('click', async () => { s.disabled = true; try { majPastille(await envoyer('/api/enfant/synchroniser')); } catch (e) { window.S2BQuestion.avertir(e.message); } s.disabled = false; redessiner(); });
      const q = bouton(_t('Ne plus suivre'), 'bouton petit');
      q.addEventListener('click', async () => {
        const liens = (etatEnfant.en_attente || 0) + (etatEnfant.refuses || []).length;
        if (!await window.S2BQuestion.confirmer(_t('Ne plus suivre {0} ? La copie reste dans {1}; les vidéos ajoutées ici seront apprises par cet appareil.', d.nom, etatEnfant.dossier)
          + (liens ? ` ${_t('Les {0} envoi(s) en attente ne sont pas perdus : ils vont dans la boîte de dépôt de cette copie.', liens)}` : ''))) return;
        try { majPastille(await envoyer('/api/enfant/quitter')); } catch (e) { window.S2BQuestion.avertir(e.message); }
        redessiner();
      });
      z.append(s, q);
      const refuses = etatEnfant.refuses || [];
      if (refuses.length) {
        const r = bouton(_t('Retirer ces liens'), 'bouton petit');
        r.addEventListener('click', async () => { try { majPastille(await envoyer('/api/enfant/oublier-refuses')); } catch (e) { window.S2BQuestion.avertir(e.message); } redessiner(); });
        z.append(elt('p', 'petit-texte', _t('{0} lien(s) refusé(s) par l’appareil principal : {1}', refuses.length, refuses[0].refus)), r);
      }
    } else {
      const b = bouton(_t('Suivre comme appareil principal…'), 'bouton petit');
      b.title = _t('Cet appareil garde une copie de ses fiches (lisible hors ligne) et lui envoie les vidéos à apprendre');
      b.addEventListener('click', async () => {
        let defaut = ''; try { defaut = (await lire('/api/enfant')).dossier_defaut || ''; } catch { /* */ }
        const dossier = await window.S2BQuestion.saisir(_t('Dossier où garder la copie de {0} (il deviendra le cerveau de cet appareil) :', d.nom), d.copie || defaut);
        if (!dossier) return;
        b.disabled = true;
        try { const e = await envoyer('/api/enfant/devenir', { id: d.id, dossier }); majPastille(e); if (window.S2B) window.S2B.rafraichir(); }
        catch (err) { window.S2BQuestion.avertir(err.message); }
        b.disabled = false; redessiner();
      });
      z.append(b);
    }
    return z;
  }

  // ------------------------------------------------------------------ la pastille d'état, dans la barre du haut
  let pastille = null, derniere = null;
  function majPastille(e) {
    if (!pastille) {
      const actions = $('.barre .actions'); if (!actions) return;
      pastille = elt('button', 'pastille-enfant'); pastille.type = 'button';
      pastille.append(elt('i'), elt('span'));
      pastille.addEventListener('click', async () => {
        pastille.classList.add('travaille');
        try { majPastille(await envoyer('/api/enfant/synchroniser')); } catch { /* */ }
        pastille.classList.remove('travaille');
      });
      actions.prepend(pastille);
    }
    pastille.hidden = !(e && e.actif);
    if (!e || !e.actif) return;
    const attente = e.en_attente ? _t(' · {0} lien(s) en attente', e.en_attente) : '';
    pastille.classList.toggle('hors-ligne', !e.en_ligne);
    pastille.lastChild.textContent = e.en_ligne ? (e.erreur ? _t('{0} · copie à vérifier', e.nom) : _t('{0} · à jour', e.nom)) + attente : _t('Hors ligne') + attente;
    pastille.title = (e.en_ligne && e.erreur ? e.erreur : e.en_ligne ? _t('Relié à ton appareil principal {0}. Dernière copie : {1}. Clique pour synchroniser maintenant.', e.nom, ilYa(e.derniere))
      : _t('Ton appareil principal {0} est injoignable ({1}). Tu lis la copie d’ici; les liens ajoutés partiront dès qu’il répondra. Clique pour réessayer.', e.nom, e.erreur || '?'));
    // de nouvelles fiches sont arrivées : le cerveau se redessine
    if (derniere && e.derniere && e.derniere !== derniere && e.rapport && (e.rapport.nouveaux || e.rapport.mis_a_jour) && window.S2B) window.S2B.rafraichir();
    derniere = e.derniere || derniere;
  }
  async function suivre() {
    try { majPastille(await lire('/api/enfant')); } catch { /* serveur pas prêt */ }
    setTimeout(suivre, 30000);
  }
  const distant = document.documentElement.hasAttribute('data-distant');  // un téléphone relié n'est pas un « enfant »
  if (!distant) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => setTimeout(suivre, 1500));
    else setTimeout(suivre, 1500);
  }

  window.S2BEnfant = { assistant, blocDistant, majPastille, etat: () => (distant ? Promise.resolve(null) : lire('/api/enfant')) };
})();
