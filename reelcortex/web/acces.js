/* Tableau « Qui peut voir mon cerveau » (TASK-048), dans Réglages › Appareils, sur l'ordi seulement.
 * - Inviter quelqu'un : un nom, ce qu'il peut voir (tout ou quelques catégories), s'il peut envoyer des vidéos,
 *   la durée du lien → un QR et un lien personnel à usage unique. Rien à installer chez l'autre : un navigateur.
 * - Chaque personne ou appareil : ses droits modifiables en un clic, sa dernière visite, « Retirer l'accès ».
 * - Accès par Internet : Tailscale Funnel en trois étapes (état détecté, commande prête, interrupteur).
 * Tout est appliqué par le serveur du réseau local; ce tableau ne fait que le régler. */
(() => {
  'use strict';
  const VERT = '#5dd39e', ROUGE = '#ef5b5b';
  const toast = (t, c) => (window.S2B ? window.S2B.toast(t, c) : null);
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const bouton = (texte, cls) => { const b = elt('button', 'bouton petit' + (cls ? ' ' + cls : ''), texte); b.type = 'button'; return b; };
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
    const b = bouton(_t('Copier')); b.addEventListener('click', () => copier(texte));
    l.append(c, b); return l;
  }
  const nomCat = (c) => c.replace(/_/g, ' ');
  const GENRES = () => ({ navigateur: _t('navigateur'), appareil: _t('autre ReelCortex'), raccourci: _t('Raccourci iPhone'), invite: _t('invité') });
  const NOMS_RESEAU = () => ({ internet: _t('Internet (de partout, rien à installer)'), local: _t('Même Wi-Fi'), tailscale: _t('Tailscale') });
  const DUREES = () => ({ 1: _t('1 heure'), 24: _t('1 jour'), 72: _t('3 jours'), 168: _t('1 semaine'), 720: _t('30 jours') });

  function resumeDroits(d, total) {
    const parts = [];
    parts.push(d.categories === 'toutes' ? _t('voit tout') : _t('voit {0} catégorie(s) sur {1}', d.categories.length, total));
    parts.push(d.envoyer ? _t('peut envoyer des vidéos') : _t('ne peut rien envoyer'));
    if (d.copie) parts.push(_t('peut copier'));
    if (!d.internet) parts.push(_t('pas par Internet'));
    return parts.join(' · ');
  }

  // éditeur de droits réutilisé par « Inviter » et « Modifier ». Ce qui n'est pas montré n'est jamais changé : la case de la copie manquait
  // pour un téléphone, et enregistrer lui retirait ce droit sans le dire (OWNER, 2027-01-01)
  function editeurDroits(droits, categories, avecCopie) {
    const z = elt('div', 'acces-droits');
    const nom = 'voir-' + Math.random().toString(36).slice(2);
    const rTout = document.createElement('input'); rTout.type = 'radio'; rTout.name = nom; rTout.checked = droits.categories === 'toutes';
    const rPart = document.createElement('input'); rPart.type = 'radio'; rPart.name = nom; rPart.checked = droits.categories !== 'toutes';
    const lTout = elt('label', 'etiquette-champ'); lTout.append(rTout, document.createTextNode(' ' + _t('Tout mon cerveau')));
    const lPart = elt('label', 'etiquette-champ'); lPart.append(rPart, document.createTextNode(' ' + _t('Seulement ces catégories :')));
    const puces = elt('div', 'acces-puces');
    const choisies = new Set(droits.categories === 'toutes' ? [] : droits.categories);
    categories.forEach((c) => {
      const l = elt('label', 'acces-puce'); const x = document.createElement('input'); x.type = 'checkbox'; x.checked = choisies.has(c); x.value = c;
      x.addEventListener('change', () => { if (x.checked) rPart.checked = true; });
      l.append(x, document.createTextNode(' ' + nomCat(c))); puces.appendChild(l);
    });
    if (!categories.length) puces.appendChild(elt('span', 'petit-texte', _t('Aucune catégorie pour l’instant.')));
    const maj = () => { puces.classList.toggle('acces-inactif', rTout.checked); };
    rTout.addEventListener('change', maj); rPart.addEventListener('change', maj); maj();
    const cocher = (texte, valeur) => {
      const x = document.createElement('input'); x.type = 'checkbox'; x.checked = !!valeur;
      const l = elt('label', 'etiquette-champ'); l.append(x, document.createTextNode(' ' + texte)); return [l, x];
    };
    const [lEnv, xEnv] = cocher(_t('Peut m’envoyer des vidéos (elles vont dans ma file d’apprentissage)'), droits.envoyer);
    const [lInt, xInt] = cocher(_t('Peut entrer par Internet (inutile sur ton Wi-Fi ou avec Tailscale)'), droits.internet);
    const [lCop, xCop] = cocher(_t('Peut garder une copie de mes fiches (pour les lire sans réseau)'), droits.copie);
    z.append(lTout, lPart, puces, lEnv, lInt);
    if (avecCopie) z.append(lCop);
    z.valeur = () => ({
      categories: rTout.checked ? 'toutes' : [...puces.querySelectorAll('input:checked')].map((x) => x.value),
      envoyer: xEnv.checked, internet: xInt.checked, copie: avecCopie ? xCop.checked : !!droits.copie,
    });
    return z;
  }

  function afficherInvitation(z, r) {
    const nomsR = NOMS_RESEAU();
    const boite = elt('div', 'acces-invitation-pret');
    boite.appendChild(elt('h4', '', _t('Invitation pour {0}', r.invitation.nom)));
    const images = elt('div', 'appareils-qrs');
    r.qrs.forEach((x) => {
      const fig = elt('figure', 'appareils-qr-un');
      const img = document.createElement('img'); img.src = x.qr; img.alt = _t('QR d’invitation');
      fig.append(img, elt('figcaption', 'petit-texte', nomsR[x.genre] || x.genre));
      images.appendChild(fig);
    });
    boite.append(images,
      elt('p', 'petit-texte', _t('Envoie-lui ce lien (texto, courriel) ou fais-lui scanner le QR. Il ne sert qu’une fois et expire le {0}.', new Date(r.invitation.expire).toLocaleString(window.S2B_LOCALE))));
    r.liens.forEach((x) => {
      const l = ligneCopie(x.lien); l.prepend(elt('span', 'petit-texte', (nomsR[x.genre] || x.genre).split(' (')[0])); boite.appendChild(l);
    });
    if (!r.liens.some((x) => x.genre === 'internet')) {
      boite.appendChild(elt('p', 'petit-texte acces-note', _t('Ces liens marchent sur ton Wi-Fi (ou avec Tailscale). Pour qu’elle entre de chez elle sans rien installer, ouvre « Accès par Internet » plus bas, puis crée un nouveau lien.')));
    }
    z.replaceChildren(boite);
  }

  function tableau() {
    const s = elt('div', 'acces-tableau');
    let edition = 0;  // > 0 : un formulaire est ouvert, on ne redessine pas tout seul
    let minuteur = null;
    let internetOuvert = false;

    const dessiner = async () => {
      let e;
      try { e = await lire('/api/appareils'); } catch (err) { s.replaceChildren(elt('p', 'resultat-test ko', err.message)); return; }
      const z = [elt('h3', 'sous-titre', _t('Personnes ayant accès'))];
      if (!e.en_ligne) {
        const b = bouton(_t('Ouvrir mon cerveau à mes invités'), 'vert');
        b.addEventListener('click', async () => {
          try { await envoyer('/api/appareils/reglage', { actif: true }); toast(_t('Réseau local ouvert'), VERT); } catch (err) { toast(err.message, ROUGE); }
          dessiner(); document.dispatchEvent(new Event('s2b-appareils-maj'));
        });
        z.push(elt('p', 'petit-texte', _t('Pour inviter quelqu’un, ton cerveau doit d’abord être ouvert à tes appareils (rien n’est visible sans invitation ou jumelage).')), b);
        s.replaceChildren(...z); return;
      }
      // inviter
      const zoneInv = elt('div', 'acces-inviter');
      const bInv = bouton(_t('＋ Inviter quelqu’un'), 'vert');
      bInv.addEventListener('click', () => {
        edition++;
        const f = elt('div', 'acces-carte');
        const nom = document.createElement('input'); nom.type = 'text'; nom.className = 'champ-texte'; nom.maxLength = 40; nom.placeholder = _t('Son nom (ex. Julie)');
        const lNom = elt('label', 'etiquette-champ', _t('Qui ? ')); lNom.appendChild(nom);
        const droits = editeurDroits({ categories: 'toutes', envoyer: false, internet: true, copie: false }, e.categories, false);
        const duree = document.createElement('select'); duree.className = 'champ-texte';
        const noms = DUREES();
        (e.durees || [72]).forEach((h) => { const o = elt('option', '', noms[h] || `${h} h`); o.value = String(h); if (h === 72) o.selected = true; duree.appendChild(o); });
        const lDur = elt('label', 'etiquette-champ', _t('Le lien reste valable : ')); lDur.appendChild(duree);
        const bc = document.createElement('input'); bc.type = 'checkbox';
        const lBc = elt('label', 'etiquette-champ'); lBc.append(bc, document.createTextNode(' ' + _t('Arriver directement dans l’Atlas (les étoiles et les planètes de mon cerveau)')));
        const ok = bouton(_t('Créer l’invitation'), 'vert'); const non = bouton(_t('Annuler'));
        const sortie = elt('div');
        non.addEventListener('click', () => { edition = Math.max(0, edition - 1); dessiner(); });
        ok.addEventListener('click', async () => {
          if (!nom.value.trim()) { nom.focus(); toast(_t('Écris son nom.')); return; }
          const v = droits.valeur();
          if (v.categories !== 'toutes' && !v.categories.length) { toast(_t('Choisis au moins une catégorie, ou « Tout mon cerveau ».')); return; }
          try {
            const r = await envoyer('/api/appareils/inviter', { nom: nom.value.trim(), droits: v, heures: Number(duree.value), accueil: bc.checked ? 'braincraft' : 'cerveau' });
            afficherInvitation(sortie, r);
            ok.remove(); non.textContent = _t('Terminé');
          } catch (err) { toast(err.message, ROUGE); }
        });
        const l = elt('div', 'ligne-boutons'); l.append(ok, non);
        f.append(lNom, elt('p', 'etiquette-champ', _t('Ce qu’elle ou il peut voir et faire :')), droits, lDur, lBc, l, sortie);
        zoneInv.replaceChildren(f); nom.focus();
      });
      zoneInv.appendChild(bInv);
      z.push(zoneInv);

      // personnes et appareils
      const total = (e.categories || []).length;
      const genres = GENRES();
      if (!e.jumeles.length) z.push(elt('p', 'petit-texte', _t('Aucun invité. Invite quelqu’un, ou jumelle ton téléphone plus bas.')));
      e.jumeles.forEach((j) => {
        const c = elt('div', 'acces-carte');
        const vu = j.vu ? new Date(j.vu) : null;
        const recent = vu && Date.now() - vu.getTime() < 5 * 60 * 1000;
        const tete = elt('div', 'acces-tete');
        tete.append(elt('span', 'acces-point' + (recent ? ' actif' : ''), '●'), elt('b', '', j.nom),
          elt('span', 'petit-texte', `${genres[j.genre] || j.genre} · ${vu ? _t('vu : {0}', vu.toLocaleString(window.S2B_LOCALE)) : _t('aucune visite')}`));
        const resume = elt('p', 'petit-texte acces-resume', resumeDroits(j.droits, total));
        const bMod = bouton(_t('Modifier l’accès'));
        const bRet = bouton(_t('Retirer l’accès'), 'rouge');
        bRet.addEventListener('click', async () => {
          if (!await window.S2BQuestion.confirmer(_t('Retirer l’accès de {0} ? Il faudra une nouvelle invitation pour revenir.', j.nom), { oui: _t('Retirer l’accès'), danger: true })) return;
          try { await envoyer('/api/appareils/revoquer', { id: j.id }); toast(_t('Accès retiré'), VERT); } catch (err) { toast(err.message, ROUGE); }
          dessiner();
        });
        const boutons = elt('div', 'ligne-boutons');
        if (j.en_pause) {  // autorisé pour un autre cerveau : rien ne passe tant que l'hôte n'a pas choisi
          const bOui = bouton(_t('Autoriser sur ce cerveau'), 'vert');
          bOui.addEventListener('click', async () => {
            if (!await window.S2BQuestion.confirmer(_t('{0} avait accès à un autre cerveau. Lui donner accès à celui-ci, avec les mêmes choix ?', j.nom), { oui: _t('Autoriser sur ce cerveau') })) return;
            try { await envoyer('/api/appareils/rattacher', { id: j.id }); toast(_t('Accès donné sur ce cerveau'), VERT); } catch (err) { toast(err.message, ROUGE); }
            dessiner();
          });
          boutons.append(bOui);
        }
        boutons.append(bMod, bRet);
        bMod.addEventListener('click', () => {
          edition++;
          const ed = editeurDroits(j.droits, e.categories, true);
          const ok = bouton(_t('Enregistrer'), 'vert'); const non = bouton(_t('Annuler'));
          non.addEventListener('click', () => { edition = Math.max(0, edition - 1); dessiner(); });
          ok.addEventListener('click', async () => {
            const v = ed.valeur();
            if (j.droits.copie && !v.copie && !await window.S2BQuestion.confirmer(_t('Retirer la copie à {0} ? Ses fiches gardées seront effacées de cet appareil : il ne pourra plus les lire sans réseau.', j.nom), { oui: _t('Retirer la copie'), danger: true })) return;
            if (v.categories !== 'toutes' && !v.categories.length) { toast(_t('Choisis au moins une catégorie, ou « Tout mon cerveau ».')); return; }
            try { await envoyer('/api/appareils/droits', { id: j.id, droits: v }); toast(_t('Enregistré'), VERT); edition = Math.max(0, edition - 1); dessiner(); }
            catch (err) { toast(err.message, ROUGE); }
          });
          const l = elt('div', 'ligne-boutons'); l.append(ok, non);
          c.replaceChildren(tete, ed, l);
        });
        c.append(tete, resume);
        if (j.en_pause) c.append(elt('p', 'petit-texte acces-pause', _t('Accès en pause : il a été donné pour un autre cerveau.')));
        c.append(boutons);
        z.push(c);
      });
      // invitations en attente
      if ((e.invitations || []).length) {
        z.push(elt('h4', '', _t('Invitations pas encore utilisées')));
        e.invitations.forEach((i) => {
          const l = elt('div', 'appareils-ligne');
          l.append(elt('b', '', i.nom), elt('span', 'petit-texte', _t('expire le {0}', new Date(i.expire).toLocaleString(window.S2B_LOCALE))));
          const b = bouton(_t('Annuler'), 'rouge');
          b.addEventListener('click', async () => { try { await envoyer(`/api/appareils/invitations/${encodeURIComponent(i.id)}/annuler`); } catch (err) { toast(err.message, ROUGE); } dessiner(); });
          l.appendChild(b); z.push(l);
        });
      }
      z.push(sectionInternet(e, dessiner));
      s.replaceChildren(...z);
      clearTimeout(minuteur);
      minuteur = setTimeout(() => { if (s.isConnected && !edition && !s.contains(document.activeElement)) dessiner(); else if (s.isConnected) minuteur = setTimeout(dessiner, 15000); }, 15000);
    };

    function sectionInternet(e, redessiner) {
      const det = elt('details', 'acces-internet');
      det.open = !!e.distance.actif || internetOuvert;
      det.appendChild(elt('summary', '', e.distance.actif ? _t('Accès par Internet : ouvert ({0})', e.distance.hote) : _t('Accès par Internet (pour inviter quelqu’un de chez lui)')));
      det.appendChild(elt('p', 'petit-texte', _t('Tes invités ouvrent un simple lien https dans leur navigateur : rien à installer chez eux. Ton ordinateur sert tout; Tailscale Funnel (gratuit) ne fait que relayer. Seules les invitations personnelles entrent par là, jamais le code à 6 chiffres.')));
      const etat = elt('div', 'acces-etapes'); etat.appendChild(elt('p', 'petit-texte', _t('Vérification de Tailscale…')));
      det.appendChild(etat);
      const remplir = async () => {
        let ts;
        try { ts = await lire('/api/appareils/internet'); } catch (err) { etat.replaceChildren(elt('p', 'resultat-test ko', err.message)); return; }
        const ol = elt('ol', 'acces-liste');
        let av = null;
        if (ts.public_autres) {  // affiché que le relais de ReelCortex soit ouvert ou fermé (revue 048-7)
          av = elt('div', 'resultat-test ko');
          av.appendChild(elt('p', '', _t('Attention : d’autres services Tailscale sont publics sur le port 443 de ce PC (pas ceux de ReelCortex). Vérifie-les dans Tailscale.')));
        }
        if (ts.alerte) {  // alerte de sécurité gardée jusqu'à ce qu'elle soit lue ET que plus rien d'autre ne soit public
          av = av || elt('div', 'resultat-test ko');
          const vu = bouton(_t('J’ai vérifié dans Tailscale'));
          vu.addEventListener('click', async () => {
            try { const r = await envoyer('/api/appareils/internet', { alerte_vue: true }); toast(r.alerte === 'effacee' ? _t('Alerte effacée') : _t('Il reste quelque chose de public : l’alerte reste.'), r.alerte === 'effacee' ? VERT : ROUGE); } catch (err) { toast(err.message, ROUGE); }
            redessiner();
          });
          av.prepend(elt('p', '', '⚠️ ' + ts.alerte), vu);
        }
        if (ts.relais_manuel || ts.relais_partage || ts.funnel === null && e.distance.funnel) {  // posé à la main, port partagé, ou retrait à refaire
          av = av || elt('div', 'resultat-test ko');
          const b = bouton(_t('Mettre le relais en ordre'), 'vert');
          b.addEventListener('click', async () => {
            try { const r = await envoyer('/api/appareils/internet', { reconcilier: true }); toast(_t('Relais : {0}', (r.relais && r.relais.etat) || '?'), VERT); } catch (err) { toast(err.message, ROUGE); }
            redessiner();
          });
          av.append(elt('p', '', ts.relais_partage ? _t('Le relais de ReelCortex est sur un port 443 qui sert aussi autre chose : il doit être retiré.')
            : ts.relais_manuel ? _t('Un relais Funnel vise ReelCortex sans être géré ici (posé à la main ?).') : _t('L’état du relais Funnel est inconnu : son retrait est à refaire.')), b);
        }
        if (ts.funnel_ancien) {  // 0.7.0 : Funnel posé vers le port du réseau local; on le referme
          av = av || elt('div', 'resultat-test ko');
          av.append(elt('p', '', _t('Un ancien relais Funnel vise encore le réseau local de ce PC (réglage de la version 0.7.0). Ferme-le avec cette commande, puis rouvre-le ici :')), ligneCopie('tailscale funnel --https=443 --set-path=/ off'));
        }
        const etape = (fait, texte, ...extra) => { const li = elt('li', fait ? 'fait' : ''); li.append(elt('span', '', (fait ? '✓ ' : '○ ') + texte), ...extra); ol.appendChild(li); };
        // 1. Tailscale
        if (!ts.installe) {
          const a = elt('a', 'bouton petit', _t('Télécharger Tailscale')); a.href = 'https://tailscale.com/download'; a.target = '_blank'; a.rel = 'noopener noreferrer';
          etape(false, _t('Installe Tailscale sur CET ordinateur et connecte-toi (une seule fois).'), a);
        } else etape(ts.connecte, ts.connecte ? _t('Tailscale est installé et connecté ({0}).', ts.nom) : _t('Tailscale est installé mais pas connecté : ouvre-le et connecte-toi.'));
        // 2. interrupteur + adresse publique : la porte de ReelCortex (point d'entrée Internet sur ce PC)
        const hote = document.createElement('input'); hote.type = 'text'; hote.className = 'champ-texte'; hote.placeholder = 'mon-pc.mon-reseau.ts.net';
        hote.value = e.distance.hote || ts.nom || '';
        const act = document.createElement('input'); act.type = 'checkbox'; act.checked = e.distance.actif;
        const lAct = elt('label', 'etiquette-champ'); lAct.append(act, document.createTextNode(' ' + _t('Accepter mes invités par Internet')));
        act.addEventListener('change', async () => {
          try {
            await envoyer('/api/appareils/internet', { hote: hote.value.trim(), actif: act.checked });
            toast(act.checked ? _t('Accès par Internet ouvert : crée maintenant une invitation.') : _t('Accès par Internet fermé'), VERT);
          } catch (err) { toast(err.message, ROUGE); act.checked = !act.checked; }
          redessiner();
        });
        const lHote = elt('label', 'etiquette-champ', _t('Adresse publique : ')); lHote.appendChild(hote);
        etape(e.distance.actif && ts.tunnel_en_ligne, _t('Ouvre la porte aux invités.'), lHote, lAct,
          ...(e.distance.actif && !ts.tunnel_en_ligne ? [elt('p', 'resultat-test ko', e.erreur || _t('La porte n’a pas pu s’ouvrir sur ce PC.'))] : []));
        // 3. Funnel : seulement vers la porte de ReelCortex, ouverte et en service
        const cmd = ts.commandes.activer;
        const extra2 = [];
        const porte = e.distance.actif && ts.tunnel_en_ligne;
        // mêmes conditions que le serveur : porte ouverte, état connu, port 443 libre (Funnel le rend public en entier)
        if (ts.funnel === true) { /* fermeture plus bas */ }
        else if (!porte) extra2.push(elt('p', 'petit-texte', _t('Ouvre d’abord la porte aux invités (étape 2).')));
        else if (ts.installe && ts.funnel === null) extra2.push(elt('p', 'resultat-test ko', _t('État de Funnel inconnu : réessaie (Tailscale est-il ouvert ?).')));
        else if (ts.port_occupe) extra2.push(elt('p', 'resultat-test ko', _t('Tailscale sert déjà autre chose sur le port 443 de ce PC : Funnel le rendrait public. Retire-le d’abord (ou garde ReelCortex sans Internet).')));
        if (ts.funnel === true || !porte || ts.funnel === null || ts.port_occupe) { /* pas d'ouverture proposée */ }
        else if (ts.installe && ts.connecte && ts.funnel === false) {
          const b = bouton(_t('Ouvrir le relais pour moi'), 'vert');
          const sortie = elt('div');
          b.addEventListener('click', async () => {
            b.disabled = true; sortie.replaceChildren(elt('p', 'petit-texte', '…'));
            try {
              const r = await envoyer('/api/appareils/internet', { funnel: 'activer' });
              const f = r.funnel || {};
              if (f.ok) { toast(_t('Relais ouvert'), VERT); remplir(); return; }
              const z2 = [elt('p', 'resultat-test ko', _t('Tailscale demande une étape de plus.'))];
              if (f.lien) {
                const a = elt('a', 'bouton petit vert', _t('Autoriser Funnel sur mon compte Tailscale')); a.href = f.lien; a.target = '_blank'; a.rel = 'noopener noreferrer';
                z2.push(elt('p', 'petit-texte', _t('La première fois, Tailscale veut ton accord (une page de ton compte). Ensuite, reclique ici.')), a);
              } else {
                if (f.refus !== 'autre') z2.push(elt('p', 'petit-texte', _t('Sous Windows, il faut parfois une fenêtre PowerShell « Exécuter en tant qu’administrateur ». Colle cette commande, puis clique « Mettre le relais en ordre » : ReelCortex vérifiera le port avant de le garder.')), ligneCopie(cmd));
              }
              if (f.sortie) { const d = elt('details'); d.append(elt('summary', '', _t('Détails')), elt('pre', 'acces-sortie', f.sortie)); z2.push(d); }
              sortie.replaceChildren(...z2);
            } catch (err) { sortie.replaceChildren(elt('p', 'resultat-test ko', err.message)); }
            b.disabled = false;
          });
          extra2.push(b, sortie);
        }
        if (ts.funnel === true) {
          const b = bouton(_t('Fermer le relais'));
          b.addEventListener('click', async () => {
            try {
              const r = await envoyer('/api/appareils/internet', { funnel: 'desactiver' });
              if (r.funnel && r.funnel.ok && r.funnel.verifie) toast(r.funnel.public_autres ? _t('Relais de ReelCortex fermé (vérifié) — mais d’autres services restent publics sur le port 443 : retire-les dans Tailscale.') : _t('Relais de ReelCortex fermé (vérifié)'), r.funnel.public_autres ? ROUGE : VERT);
              else toast((r.funnel && r.funnel.sortie) || _t('Le relais n’a pas pu être fermé : réessaie, ou ferme-le dans Tailscale.'), ROUGE);
            } catch (err) { toast(err.message, ROUGE); }
            redessiner();
          });
          extra2.push(b);
        }
        etape(ts.funnel && porte, ts.funnel ? _t('Le relais Funnel est ouvert vers ce cerveau.') : _t('Ouvre le relais Tailscale Funnel vers ce cerveau.'), ...extra2);
        etat.replaceChildren(...(av ? [av] : []), ol);
        if (e.distance.actif) {
          etat.appendChild(elt('p', 'petit-texte', _t('Pour tout fermer d’un coup : décoche ci-dessus. Les invités gardent leur accès sur ton Wi-Fi, s’ils l’avaient.')));
        }
      };
      let rempli = false;
      det.addEventListener('toggle', () => { internetOuvert = det.open; if (det.open && !rempli) { rempli = true; remplir(); } });
      if (det.open) { rempli = true; remplir(); }
      return det;
    }

    dessiner();
    s.rafraichir = () => { if (!edition) dessiner(); };
    return s;
  }

  window.S2BAcces = { tableau };
})();
