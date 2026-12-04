/* Appareils reliés (TASK-030) : téléphone compagnon et Réglages › Appareils.
 * - Chargé AVANT app.js : sur un téléphone, la 2D est choisie par défaut (si l'usager n'a rien choisi).
 * - Écran étroit : la barre d'outils se replie dans un menu ☰.
 * - Mode distant (page servie par le réseau local, <html data-distant>) : service worker, « ＋ Lien » pour envoyer
 *   une vidéo au PC; les boutons qui agissent sur l'hôte sont cachés (et refusés par le serveur de toute façon).
 * - Réglages › Appareils : activer, nom, jumeler (code + QR), appareils jumelés (retirer), Raccourci iPhone,
 *   découverte, appareils distants (lobe réseau, copie synchronisée).
 * Les textes venant du serveur passent par textContent (jamais innerHTML).
 */
(() => {
  'use strict';
  const etroit = () => matchMedia('(max-width: 760px), (pointer: coarse) and (max-width: 1024px)').matches;
  const distant = document.documentElement.hasAttribute('data-distant');
  try { if (etroit() && localStorage.getItem('s2b-2d') === null) localStorage.setItem('s2b-2d', '1'); } catch { /* */ }

  const $ = (s) => document.querySelector(s);
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const toast = (t, c) => (window.S2B ? window.S2B.toast(t, c) : null);
  const VERT = '#5dd39e', ROUGE = '#ef5b5b';
  async function lire(url) {
    const r = await fetch(url, { cache: 'no-store' });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.detail || `erreur ${r.status}`);
    return d;
  }
  async function envoyer(url, corps) {
    const r = await fetch(url, { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(corps || {}) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.detail || `erreur ${r.status}`);
    return d;
  }
  const copier = (texte) => {
    if (window.S2B && window.S2B.copierTexte) window.S2B.copierTexte(texte);
    else navigator.clipboard.writeText(texte).then(() => toast(_t('Copié'), VERT)).catch(() => {});
  };
  function ligneCopie(texte) {
    const l = elt('div', 'appareils-copie'); const c = elt('code', '', texte);
    const b = elt('button', 'bouton petit', _t('Copier')); b.type = 'button'; b.addEventListener('click', () => copier(texte));
    l.append(c, b); return l;
  }

  // ------------------------------------------------------------------ téléphone : menu ☰, libellés, mode distant
  function preparerTelephone() {
    const barre = $('.barre'); const actions = $('.barre .actions');
    if (!barre || !actions) return;
    const menu = elt('button', 'bouton icone bouton-menu', '☰');
    menu.type = 'button'; menu.setAttribute('aria-label', _t('Menu')); menu.setAttribute('aria-expanded', 'false');
    menu.addEventListener('click', (e) => {
      e.stopPropagation();
      const ouvert = barre.classList.toggle('menu-ouvert'); menu.setAttribute('aria-expanded', String(ouvert));
    });
    barre.appendChild(menu);
    actions.addEventListener('click', (e) => { if (e.target.closest('.bouton') && etroit()) { barre.classList.remove('menu-ouvert'); menu.setAttribute('aria-expanded', 'false'); } });
    document.addEventListener('click', (e) => { if (!e.target.closest('.barre')) barre.classList.remove('menu-ouvert'); });
    // dans le menu, chaque icône garde son nom écrit
    actions.querySelectorAll('.bouton').forEach((b) => {
      if (b.getAttribute('aria-label')) b.dataset.libelle = b.getAttribute('aria-label');
    });
    if (!distant) return;
    const lien = elt('button', 'bouton principal bouton-lien-distant');
    lien.type = 'button'; lien.setAttribute('aria-label', _t('＋ Envoyer une vidéo'));
    lien.append(elt('span', '', _t('＋ Lien')));
    lien.dataset.libelle = lien.getAttribute('aria-label');
    lien.addEventListener('click', ouvrirEnvoi);
    actions.prepend(lien);
    if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => { /* certificat non installé : pas d'appli */ });
  }

  function ouvrirEnvoi() {
    let f = $('#envoi-lien');
    if (!f) {
      f = elt('div', 'envoi-lien'); f.id = 'envoi-lien';
      const boite = elt('div'); boite.setAttribute('role', 'dialog'); boite.setAttribute('aria-modal', 'true');
      const zone = document.createElement('textarea'); zone.placeholder = _t('Colle le lien de la vidéo (TikTok, Instagram, YouTube…)');
      const msg = elt('p', 'petit-texte');
      const ok = elt('button', 'bouton petit vert', _t('Envoyer au cerveau')); ok.type = 'button';
      const non = elt('button', 'bouton petit', _t('Fermer')); non.type = 'button';
      non.addEventListener('click', () => { f.hidden = true; });
      ok.addEventListener('click', async () => {
        ok.disabled = true; msg.textContent = '…';
        try {
          const d = await envoyer('/api/apprendre', { texte: zone.value });
          msg.textContent = d.ajoutes ? _t('Ajoutée à la file d’apprentissage ✓') : _t('Déjà dans le cerveau ou dans la file.');
          zone.value = '';
        } catch (e) { msg.textContent = _t('Refusé : {0}', e.message); }
        ok.disabled = false;
      });
      const l = elt('div', 'ligne-boutons'); l.append(ok, non);
      boite.append(elt('h2', 'sous-titre', _t('Envoyer une vidéo au cerveau')), zone, l, msg);
      f.appendChild(boite); document.body.appendChild(f);
      f.addEventListener('click', (e) => { if (e.target === f) f.hidden = true; });
    }
    f.hidden = false; f.querySelector('textarea').focus();
  }

  // ------------------------------------------------------------------ Réglages › Appareils (sur l'ordi)
  function section() {
    const s = elt('section', 'reglage');
    s.append(elt('h2', 'sous-titre', _t('Appareils reliés')),
      elt('p', 'petit-texte', _t('Relie ton téléphone et tes autres ordis sur le même Wi-Fi : voir ce cerveau, lui envoyer des vidéos, en garder une copie. Désactivé tant que tu ne l’actives pas; chaque appareil doit être jumelé avec un code, et tu peux lui retirer l’accès à tout moment.')));
    const corps = elt('div'); s.appendChild(corps);
    let minuteur = null;
    let dernierCode = null;
    const dessiner = async () => {
      let e;
      try { e = await lire('/api/appareils'); } catch (err) { corps.replaceChildren(elt('p', 'resultat-test ko', err.message)); return; }
      const z = [];
      // activer + nom
      const act = document.createElement('input'); act.type = 'checkbox'; act.checked = e.actif;
      const lAct = elt('label', 'etiquette-champ'); lAct.append(act, document.createTextNode(' ' + _t('Relier mes appareils (réseau local)')));
      act.addEventListener('change', async () => {
        try { await envoyer('/api/appareils/reglage', { actif: act.checked }); toast(act.checked ? _t('Réseau local ouvert') : _t('Réseau local fermé'), VERT); }
        catch (err) { toast(err.message, ROUGE); }
        dessiner();
      });
      z.push(lAct);
      const nom = document.createElement('input'); nom.type = 'text'; nom.className = 'champ-texte'; nom.maxLength = 40; nom.value = e.moi.nom;
      nom.setAttribute('aria-label', _t('Nom de cet appareil'));
      nom.addEventListener('change', async () => {
        try { await envoyer('/api/appareils/reglage', { nom: nom.value }); toast(_t('Enregistré'), VERT); } catch (err) { toast(err.message, ROUGE); dessiner(); }
      });
      const lNom = elt('label', 'etiquette-champ', _t('Nom de cet appareil (montré aux autres) : ')); lNom.appendChild(nom);
      z.push(lNom);
      if (e.erreur) z.push(elt('p', 'resultat-test ko', e.erreur));
      if (e.en_ligne) {
        const adr = e.adresses.length ? e.adresses.map((a) => `${a}:${e.port}`).join(' · ') : _t('aucune adresse de réseau local trouvée');
        z.push(elt('p', 'petit-texte', _t('Ouvert sur : {0}', adr)));
        z.push(elt('p', 'appareils-empreinte', _t('Empreinte : {0}', e.empreinte_lisible)));
      }
      // jumeler (code + QR)
      if (e.en_ligne) {
        const bloc = elt('div');
        const bJ = elt('button', 'bouton petit vert', _t('Jumeler un appareil')); bJ.type = 'button';
        bJ.addEventListener('click', async () => {
          try { dernierCode = await envoyer('/api/appareils/code'); dessiner(); } catch (err) { toast(err.message, ROUGE); }
        });
        bloc.appendChild(bJ);
        if (dernierCode && e.code.actif) {
          const q = elt('div', 'appareils-qr');
          const img = document.createElement('img'); img.src = dernierCode.qr; img.alt = _t('QR de jumelage');
          const droite = elt('div');
          droite.append(elt('div', 'appareils-code', dernierCode.code),
            elt('p', 'petit-texte', _t('Scanne le QR avec l’appareil photo du téléphone, ou ouvre l’adresse et tape le code. Valable encore {0} s, {1} essai(s).', e.code.reste, e.code.essais_restants)));
          q.append(img, droite);
          bloc.append(q, elt('p', 'petit-texte', _t('Ou colle ce lien dans l’autre shorts2brain (Réglages › Appareils) :')));
          dernierCode.liens.forEach((l) => bloc.appendChild(ligneCopie(l)));
          const annuler = elt('button', 'bouton petit', _t('Annuler le code')); annuler.type = 'button';
          annuler.addEventListener('click', async () => { await envoyer('/api/appareils/code/annuler').catch(() => {}); dernierCode = null; dessiner(); });
          bloc.appendChild(annuler);
        } else if (dernierCode && e.code.verrouille) {
          bloc.appendChild(elt('p', 'resultat-test ko', _t('Code verrouillé après 5 essais ratés. Affiche un nouveau code.')));
        }
        z.push(bloc);
      }
      // appareils qui peuvent lire CE cerveau
      z.push(elt('h3', 'sous-titre', _t('Appareils qui ont accès à ce cerveau')));
      if (!e.jumeles.length) z.push(elt('p', 'petit-texte', _t('Aucun pour l’instant.')));
      const GENRES = { navigateur: _t('navigateur'), appareil: _t('autre shorts2brain'), raccourci: _t('Raccourci iPhone') };
      e.jumeles.forEach((j) => {
        const l = elt('div', 'appareils-ligne');
        l.append(elt('b', '', j.nom), elt('span', 'petit-texte', `${GENRES[j.genre] || j.genre} · ${_t('vu : {0}', j.vu ? new Date(j.vu).toLocaleString(window.S2B_LOCALE) : _t('jamais'))}`));
        const r = elt('button', 'bouton petit rouge', _t('Retirer l’accès')); r.type = 'button';
        r.addEventListener('click', async () => { try { await envoyer('/api/appareils/revoquer', { id: j.id }); toast(_t('Accès retiré'), VERT); } catch (err) { toast(err.message, ROUGE); } dessiner(); });
        l.appendChild(r); z.push(l);
      });
      // téléphone : Android (partage) et iPhone (Raccourci)
      if (e.en_ligne) {
        const det = elt('details'); det.appendChild(elt('summary', '', _t('📱 Envoyer des vidéos depuis le téléphone')));
        det.append(elt('p', 'petit-texte', _t('Android : jumelle le téléphone (QR), installe le certificat proposé sur la page de jumelage, puis « Ajouter à l’écran d’accueil ». shorts2brain apparaît alors dans le menu Partager de TikTok et d’Instagram.')),
          elt('p', 'petit-texte', _t('iPhone : crée un Raccourci qui envoie le lien partagé à ce PC. Il te faut un jeton à part (affiché une seule fois).')));
        const bR = elt('button', 'bouton petit', _t('Créer le Raccourci iPhone…')); bR.type = 'button';
        const sortie = elt('div');
        bR.addEventListener('click', async () => {
          try { afficherRaccourci(sortie, await envoyer('/api/appareils/raccourci', { nom: _t('Raccourci iPhone') })); dessinerJumeles(); }
          catch (err) { toast(err.message, ROUGE); }
        });
        const cert = elt('a', 'bouton petit', _t('Télécharger le certificat')); cert.href = '/api/appareils/certificat';
        const l = elt('div', 'ligne-boutons'); l.append(bR, cert);
        det.append(l, sortie);
        z.push(det);
      }
      // autres shorts2brain : découverte, jumelage, lobe réseau, copie
      z.push(elt('h3', 'sous-titre', _t('Mes autres shorts2brain')));
      const dec = document.createElement('input'); dec.type = 'checkbox'; dec.checked = e.decouverte; dec.disabled = !e.actif;
      const lDec = elt('label', 'etiquette-champ'); lDec.append(dec, document.createTextNode(' ' + _t('Me montrer et voir les autres shorts2brain du Wi-Fi')));
      dec.addEventListener('change', async () => { try { await envoyer('/api/appareils/reglage', { decouverte: dec.checked }); } catch (err) { toast(err.message, ROUGE); } dessiner(); });
      z.push(lDec);
      e.voisins.filter((v) => !v.jumele).forEach((v) => {
        const l = elt('div', 'appareils-ligne');
        l.append(elt('b', '', v.nom), elt('span', 'petit-texte', `${v.adresse}:${v.port}`));
        const code = document.createElement('input'); code.className = 'champ-texte'; code.inputMode = 'numeric'; code.maxLength = 6; code.placeholder = _t('Code affiché sur {0}', v.nom); code.style.maxWidth = '170px';
        const bJ = elt('button', 'bouton petit vert', _t('Jumeler')); bJ.type = 'button';
        bJ.addEventListener('click', async () => {
          if (!/^\d{6}$/.test(code.value.trim())) { code.focus(); toast(_t('Tape le code à 6 chiffres affiché sur l’autre appareil.')); return; }
          if (!confirm(_t('Vérifie que l’autre écran montre cette empreinte :\n{0}\nContinuer ?', v.empreinte_lisible))) return;
          try { await envoyer('/api/appareils/jumeler', { adresse: v.adresse, port: v.port, empreinte: v.empreinte, code: code.value.trim() }); toast(_t('Jumelé avec {0}', v.nom), VERT); }
          catch (err) { toast(err.message, ROUGE); }
          dessiner();
        });
        l.append(code, bJ); z.push(l);
      });
      const lien = document.createElement('input'); lien.className = 'champ-texte'; lien.placeholder = _t('…ou colle un lien de jumelage (https://…/jumeler?code=…)');
      const bL = elt('button', 'bouton petit', _t('Jumeler par lien')); bL.type = 'button';
      bL.addEventListener('click', async () => {
        try { await envoyer('/api/appareils/jumeler', { lien: lien.value.trim() }); toast(_t('Jumelé'), VERT); } catch (err) { toast(err.message, ROUGE); }
        dessiner();
      });
      const lL = elt('div', 'ligne-boutons'); lL.append(lien, bL); z.push(lL);
      e.distants.forEach((d) => z.push(ligneDistant(d, dessiner)));
      // journal des tentatives
      if (e.journal.length) {
        const det = elt('details'); det.appendChild(elt('summary', '', _t('Journal des connexions ({0})', e.journal.length)));
        const j = elt('div', 'appareils-journal');
        e.journal.forEach((x) => j.appendChild(elt('div', '', `${x.quand.replace('T', ' ')} · ${x.evenement} · ${x.adresse} ${x.detail}`)));
        det.appendChild(j); z.push(det);
      }
      corps.replaceChildren(...z);
      clearTimeout(minuteur);
      if (s.isConnected && !s.hidden && (e.code.actif || e.decouverte)) minuteur = setTimeout(dessiner, e.code.actif ? 3000 : 6000);
    };
    const dessinerJumeles = () => setTimeout(dessiner, 200);
    dessiner();
    new MutationObserver(() => { if (!s.hidden && s.isConnected) dessiner(); }).observe(s, { attributes: true, attributeFilter: ['hidden'] });
    return s;
  }

  function afficherRaccourci(z, r) {
    const url = r.urls[0];
    z.replaceChildren(
      elt('p', 'resultat-test ok', _t('Jeton créé pour « {0} ». Il ne sera plus jamais affiché : fais le Raccourci maintenant.', r.nom)),
      elt('ol', ''));
    const ol = z.lastChild;
    const etape = (texte, ...extra) => { const li = elt('li', '', texte); extra.forEach((x) => li.appendChild(x)); ol.appendChild(li); };
    etape(_t('Sur l’iPhone (même Wi-Fi), ouvre l’adresse du certificat dans Safari, installe le profil (Réglages › Profil téléchargé), puis Réglages › Général › Informations › Réglages des certificats : active la confiance totale pour « shorts2brain AC locale ».'), ligneCopie(r.certificat[0]));
    etape(_t('App Raccourcis › + › Détails : active « Afficher dans la feuille de partage » (types : URL, texte).'));
    etape(_t('Ajoute l’action « Obtenir le contenu de l’URL » avec cette adresse :'), ligneCopie(url));
    etape(_t('Méthode : POST. En-têtes : ajoute ces deux lignes :'), ligneCopie(`Authorization: ${r.entetes.Authorization}`), ligneCopie('Content-Type: application/json'));
    etape(_t('Corps de la requête : JSON, un champ « url » (texte) = « Entrée du raccourci ».'));
    etape(_t('Dans TikTok ou Instagram : Partager › ton Raccourci. La vidéo arrive dans la file d’apprentissage de ce PC.'));
    if (r.urls.length > 1) z.appendChild(elt('p', 'petit-texte', _t('Autres adresses de ce PC : {0}', r.urls.slice(1).join(' · '))));
  }

  function ligneDistant(d, redessiner) {
    const l = elt('div', 'appareils-ligne');
    l.append(elt('b', '', d.nom), elt('span', 'petit-texte', `${d.adresse}:${d.port}`));
    const bLobe = elt('button', 'bouton petit', _t('Afficher comme lobe')); bLobe.type = 'button';
    bLobe.title = _t('Ses fiches en lecture seule, comme tes autres cerveaux reliés (copie gardée ici, rafraîchie quand il est joignable)');
    bLobe.addEventListener('click', async () => {
      bLobe.disabled = true;
      try { const r = await envoyer(`/api/appareils/distants/${encodeURIComponent(d.id)}/lobe`); toast(_t('Lobe « {0} » : {1} fiche(s)', r.lobe.nom, r.synchro.fichiers), VERT); if (window.S2B) window.S2B.rafraichir(); }
      catch (err) { toast(err.message, ROUGE); }
      bLobe.disabled = false;
    });
    const bSync = elt('button', 'bouton petit', _t('Synchroniser une copie…')); bSync.type = 'button';
    const rapport = elt('div', 'appareils-conflits');
    bSync.addEventListener('click', async () => {
      const dossier = prompt(_t('Dossier où garder la copie (vide = Documents/shorts2brain-copies/{0}) :', d.nom), d.copie || '');
      if (dossier === null) return;
      bSync.disabled = true;
      try { afficherSynchro(rapport, d, await envoyer(`/api/appareils/distants/${encodeURIComponent(d.id)}/synchroniser`, { dossier })); }
      catch (err) { toast(err.message, ROUGE); }
      bSync.disabled = false;
    });
    const bOub = elt('button', 'bouton petit rouge', _t('Oublier')); bOub.type = 'button';
    bOub.addEventListener('click', async () => {
      if (!confirm(_t('Oublier {0} ? (sa copie et son lobe restent sur ce PC)', d.nom))) return;
      try { await envoyer(`/api/appareils/distants/${encodeURIComponent(d.id)}/oublier`); } catch (err) { toast(err.message, ROUGE); }
      redessiner();
    });
    l.append(bLobe, bSync, bOub, rapport);
    return l;
  }

  function afficherSynchro(z, d, r) {
    z.replaceChildren(elt('p', 'resultat-test ok', _t('Copie à jour dans {0} : {1} nouveau(x), {2} mis à jour, {3} conflit(s).', r.dossier, r.nouveaux, r.mis_a_jour, r.conflits.length)));
    if (r.conflits.length) {
      z.appendChild(elt('p', 'petit-texte', _t('Conflits : tes deux versions sont gardées (la version de l’autre appareil porte « (conflit …) » dans son nom).')));
      r.conflits.slice(0, 20).forEach((c) => z.appendChild(elt('div', '', `• ${c.chemin} → ${c.copie}`)));
    }
    if (r.suppressions_proposees.length) {
      z.appendChild(elt('p', 'petit-texte', _t('{0} fiche(s) supprimée(s) sur {1}. Rien n’est supprimé ici sans ton accord :', r.suppressions_proposees.length, d.nom)));
      r.suppressions_proposees.slice(0, 20).forEach((c) => z.appendChild(elt('div', '', `• ${c}`)));
      const b = elt('button', 'bouton petit', _t('Mettre ces fiches de côté (corbeille de la copie)')); b.type = 'button';
      b.addEventListener('click', async () => {
        try { const x = await envoyer(`/api/appareils/distants/${encodeURIComponent(d.id)}/mettre_de_cote`, { chemins: r.suppressions_proposees }); toast(_t('{0} fiche(s) mise(s) de côté dans {1}', x.deplaces, x.corbeille), VERT); b.remove(); }
        catch (err) { toast(err.message, ROUGE); }
      });
      z.appendChild(b);
    }
  }

  window.S2BAppareils = { section, distant, etroit };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', preparerTelephone);
  else preparerTelephone();
})();
