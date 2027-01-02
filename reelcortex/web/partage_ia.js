/* Partage avec les IA (TASK-108) : Réglages › 🤝 IA.
 * L'usager coche ce qu'une autre IA (Claude Desktop, Claude Code…) peut lire, et où elle peut ajouter des fiches.
 * Rien n'est coché au départ. Chaque changement est enregistré tout de suite et vaut dès la question suivante de l'IA.
 * Les cases disent toujours vrai : un seul envoi à la fois, le dernier clic gagne, et un refus remontre le choix du serveur.
 * Seulement sur cet ordinateur : la page servie aux appareils reliés n'a pas cet onglet (et le serveur ne le relaie pas).
 * Les textes venant du serveur passent par textContent (jamais innerHTML).
 */
(() => {
  'use strict';
  if (document.documentElement.hasAttribute('data-distant')) return;
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const toast = (t, c) => (window.S2B ? window.S2B.toast(t, c) : null);
  const VERT = '#5dd39e', ROUGE = '#ef5b5b';
  const SIGLES = new Set(['ai', 'ia', 'diy', 'pdf', 'tv', 'pc', 'tcg', 'gps', 'vpn', 'usb', '3d', 'ui', 'api']);
  const nomCat = (c) => c.replace(/^\d+_/, '').split('_').map((m, i) => {
    const b = m.toLowerCase();
    return SIGLES.has(b) ? b.toUpperCase() : (i === 0 ? b.charAt(0).toUpperCase() + b.slice(1) : b);
  }).join(' ');
  async function lire(url) {
    const r = await fetch(url, { cache: 'no-store' });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.detail || `erreur ${r.status}`);
    return d;
  }
  async function envoyer(url, corps) {
    const r = await fetch(url, { method: 'POST', keepalive: true, headers: { 'X-S2B': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(corps || {}) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.detail || `erreur ${r.status}`);
    return d;
  }
  const copier = (texte) => {
    if (window.S2B && window.S2B.copierTexte) window.S2B.copierTexte(texte);
    else navigator.clipboard.writeText(texte).then(() => toast(_t('Copié'), VERT)).catch(() => {});
  };
  const case_ = (coche, texte, titre) => {
    const x = document.createElement('input'); x.type = 'checkbox'; x.checked = !!coche;
    const l = elt('label', 'pia-case'); l.append(x, document.createTextNode(' ' + texte));
    if (titre) l.title = titre;
    return [l, x];
  };

  function resume(choix) {
    const n = choix.categories.length, e = choix.ecriture.length, l = Object.keys(choix.lobes).length;
    if (!n && !l && !choix.tout) return _t('Rien n’est partagé : une IA connectée ne voit rien de ton cerveau.');
    const parts = [];
    if (choix.tout) parts.push(_t('tous tes sujets, même ceux à venir'));
    else if (n) parts.push(_t('{0} sujet(s) en lecture', n));
    if (e) parts.push(choix.modifier ? _t('{0} où elle peut ajouter et modifier des fiches', e) : _t('{0} où elle peut ajouter des fiches', e));
    if (e && choix.organiser) parts.push(_t('elle peut organiser, avec ton accord'));
    if (l) parts.push(_t('{0} cerveau(x) relié(s)', l));
    return _t('Partagé : {0}.', parts.join(', '));
  }

  function section() {
    const s = elt('section', 'reglage bloc-partage-ia');
    s.append(elt('h2', 'sous-titre', _t('Partage avec les IA')),
      elt('p', 'pia-intro', _t('Une autre IA (Claude, ChatGPT…) peut chercher dans ton cerveau avant d’aller ailleurs, et y ajouter des fiches au bon format. Elle ne voit que ce que tu coches ici. Rien n’est coché au départ, et décocher coupe l’accès tout de suite.')));
    const etat = elt('p', 'pia-etat');
    const corps = elt('div', 'pia-corps');
    const brancher = elt('div', 'pia-brancher');
    s.append(etat, corps, brancher);
    let choix = null, marque = '', voulu = 0, fait = 0, enCours = false;

    const enregistrer = () => { voulu += 1; etat.textContent = _t('J’enregistre…'); if (!enCours) pousser(); };
    async function pousser() {
      enCours = true;
      try {
        while (fait !== voulu) {
          const envoi = voulu, r = await envoyer('/api/partage_ia', { ...choix, marque });
          marque = r.marque; fait = envoi;
          if (envoi === voulu) { choix = r.choix; etat.textContent = resume(choix); toast(_t('Partage enregistré'), VERT); }
        }
      } catch (err) {
        toast(_t('Partage non enregistré : {0}', err.message), ROUGE);
        fait = voulu;
        await charger();
      } finally { enCours = false; }
      if (fait !== voulu) pousser();
    }

    function dessinerSujets(sujets) {
      const bloc = elt('div', 'pia-bloc');
      bloc.appendChild(elt('h3', 'pia-titre', _t('Mes sujets')));
      if (!sujets.length) { bloc.appendChild(elt('p', 'pia-vide', _t('Aucun sujet pour l’instant.'))); return bloc; }
      const [lTous, xTous] = case_(choix.tout, _t('Tous mes sujets, même ceux à venir : lire et ajouter'));
      lTous.classList.add('pia-tous');
      xTous.addEventListener('change', () => {
        choix.tout = xTous.checked;
        if (choix.tout) { choix.categories = sujets.map((s) => s.nom); choix.ecriture = [...choix.categories]; }
        const neuf = dessinerSujets(sujets);
        bloc.replaceWith(neuf); neuf.querySelector('.pia-tous input').focus();
        enregistrer();
      });
      bloc.appendChild(lTous);
      const table = elt('div', 'pia-table');
      const tete = elt('div', 'pia-ligne pia-tete');
      tete.append(elt('span', '', _t('Sujet')), elt('span', '', _t('L’IA peut lire')), elt('span', '', _t('…et ajouter des fiches')));
      table.appendChild(tete);
      sujets.forEach((sj) => {
        const ligne = elt('div', 'pia-ligne');
        const nom = elt('span', 'pia-nom'); nom.append(elt('b', '', nomCat(sj.nom)), elt('small', '', ' ' + _t('{0} fiche(s)', sj.fiches)));
        if (sj.description) nom.title = sj.description;
        const [lLire, xLire] = case_(choix.categories.includes(sj.nom), _t('Lire'));
        const [lAj, xAj] = case_(choix.ecriture.includes(sj.nom), _t('Ajouter'), _t('Elle crée des fiches neuves, au même format que les tiennes.'));
        const maj = () => { xLire.disabled = choix.tout; xAj.disabled = choix.tout || !xLire.checked; lAj.classList.toggle('pia-inactif', !xLire.checked); ligne.classList.toggle('pia-oui', xLire.checked); };
        xLire.addEventListener('change', () => {
          choix.categories = choix.categories.filter((c) => c !== sj.nom);
          if (xLire.checked) choix.categories.push(sj.nom);
          else { xAj.checked = false; choix.ecriture = choix.ecriture.filter((c) => c !== sj.nom); }
          maj(); enregistrer();
        });
        xAj.addEventListener('change', () => {
          choix.ecriture = choix.ecriture.filter((c) => c !== sj.nom);
          if (xAj.checked) choix.ecriture.push(sj.nom);
          enregistrer();
        });
        maj();
        ligne.append(nom, lLire, lAj); table.appendChild(ligne);
      });
      bloc.appendChild(table);
      const [lMod, xMod] = case_(choix.modifier, _t('Elle peut aussi modifier les fiches des sujets cochés « Ajouter », quand je le demande'));
      lMod.classList.add('pia-modifier');
      xMod.addEventListener('change', () => { choix.modifier = xMod.checked; enregistrer(); });
      const [lOrg, xOrg] = case_(choix.organiser, _t('Elle peut aussi organiser : créer une catégorie, déplacer une fiche, en mettre une à la corbeille. Elle te demande ton accord à chaque fois'));
      lOrg.classList.add('pia-organiser');
      xOrg.addEventListener('change', () => { choix.organiser = xOrg.checked; enregistrer(); });
      bloc.append(lMod, lOrg, elt('p', 'pia-note', _t('L’ancienne version est toujours gardée : tu reviens en arrière au bas de la fiche. Une IA ne peut jamais effacer une fiche pour de bon.')));
      return bloc;
    }

    function dessinerLobes(lobes) {
      const bloc = elt('div', 'pia-bloc');
      bloc.appendChild(elt('h3', 'pia-titre', _t('Mes cerveaux reliés (lecture seulement)')));
      if (!lobes.length) { bloc.appendChild(elt('p', 'pia-vide', _t('Aucun cerveau relié sur cet ordinateur.'))); return bloc; }
      lobes.forEach((lb) => {
        const carte = elt('div', 'pia-lobe');
        const actuel = choix.lobes[lb.id] || [];
        const [lTout, xTout] = case_(actuel.includes('*'), _t('Tout « {0} »', lb.nom));
        lTout.append(elt('small', '', ' ' + _t('{0} document(s)', lb.docs)));
        const puces = elt('div', 'pia-puces');
        const cases = lb.dossiers.map((d) => {
          const [l, x] = case_(actuel.includes('*') || actuel.includes(d.nom), d.nom);
          l.classList.add('pia-puce'); l.append(elt('small', '', ' ' + d.docs)); x.value = d.nom;
          puces.appendChild(l); return x;
        });
        if (!lb.dossiers.length) puces.appendChild(elt('small', 'pia-vide', _t('(pas de sous-dossier : « Tout » partage le dossier entier)')));
        const lireCases = () => {
          if (xTout.checked) choix.lobes[lb.id] = ['*'];
          else {
            const pris = cases.filter((x) => x.checked).map((x) => x.value);
            if (pris.length) choix.lobes[lb.id] = pris; else delete choix.lobes[lb.id];
          }
          puces.classList.toggle('pia-inactif', xTout.checked);
          carte.classList.toggle('pia-oui', !!choix.lobes[lb.id]);
          enregistrer();
        };
        xTout.addEventListener('change', () => { cases.forEach((x) => { x.checked = xTout.checked; x.disabled = xTout.checked; }); lireCases(); });
        cases.forEach((x) => { x.disabled = xTout.checked; x.addEventListener('change', lireCases); });
        puces.classList.toggle('pia-inactif', xTout.checked);
        carte.classList.toggle('pia-oui', !!choix.lobes[lb.id]);
        carte.append(lTout, puces); bloc.appendChild(carte);
      });
      return bloc;
    }

    function dessinerBrancher(d) {
      const cd = d.claude_desktop;
      const z = [elt('h3', 'pia-titre', _t('Connecter une IA'))];
      const carte = elt('div', 'pia-appli');
      carte.appendChild(elt('b', '', 'Claude Desktop'));
      const msg = elt('p', 'pia-etat-appli');
      const bouton = elt('button', 'bouton petit'); bouton.type = 'button';
      const montrer = (e) => {
        if (!e.installe) { msg.textContent = _t('Claude Desktop n’est pas trouvé sur cet ordinateur. Installe-le (claude.ai/download), ouvre-le une fois, puis reviens ici.'); bouton.hidden = true; return; }
        bouton.hidden = false;
        msg.textContent = e.branche ? _t('Connecté. Dans Claude, demande par exemple : « Cherche dans mon cerveau ReelCortex… »') : _t('Pas encore connecté.');
        bouton.textContent = e.branche ? _t('Déconnecter') : _t('Connecter à Claude Desktop');
        bouton.dataset.action = e.branche ? 'retirer' : 'brancher';
      };
      bouton.addEventListener('click', async () => {
        bouton.disabled = true;
        try {
          const e = await envoyer(`/api/partage_ia/claude_desktop/${bouton.dataset.action}`);
          montrer(e);
          toast(e.branche ? _t('Connecté : ferme complètement Claude Desktop, puis rouvre-le.') : _t('Déconnecté : ferme et rouvre Claude Desktop.'), VERT);
        } catch (err) { toast(err.message, ROUGE); } finally { bouton.disabled = false; }
      });
      montrer(cd);
      carte.append(msg, bouton);
      const code = elt('div', 'pia-appli');
      code.append(elt('b', '', 'Claude Code'), elt('p', 'pia-etat-appli', _t('Colle cette commande une fois dans un terminal :')));
      const l = elt('div', 'appareils-copie'); const c = elt('code', '', d.claude_code);
      const bc = elt('button', 'bouton petit', _t('Copier')); bc.type = 'button'; bc.addEventListener('click', () => copier(d.claude_code));
      l.append(c, bc); code.appendChild(l);
      brancher.replaceChildren(...z, window.S2BMesIA.carte(() => choix), carte, code);
    }

    async function charger() {
      let d;
      try { d = await lire('/api/partage_ia'); } catch (err) { etat.textContent = ''; corps.replaceChildren(elt('p', 'resultat-test ko', err.message)); return; }
      marque = d.marque;
      choix = { categories: [...d.choix.categories], ecriture: [...d.choix.ecriture], lobes: { ...d.choix.lobes }, modifier: !!d.choix.modifier, organiser: !!d.choix.organiser, tout: !!d.choix.tout };
      etat.textContent = resume(choix);
      corps.replaceChildren(dessinerSujets(d.sujets), dessinerLobes(d.lobes));
      if (!brancher.childElementCount) dessinerBrancher(d);
    }
    charger();
    return s;
  }

  window.S2BPartageIA = { section };
})();
