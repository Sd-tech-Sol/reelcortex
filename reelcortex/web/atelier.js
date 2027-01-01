/* Atelier de reelcortex : tout faire depuis l'interface, sans terminal ni fichier.
 * - assistant de premier lancement (dossier du cerveau, moteur IA) ;
 * - « + Apprendre » : liens, vidéos glissées, exports Messenger ; file d'attente en direct ;
 * - Réglages : moteur (avec Tester), « Tester mon ordi », transcription, fiches, cookies.
 * Les textes venant du serveur passent toujours par textContent (jamais innerHTML).
 */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const S = () => window.S2B;
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const toast = (t, c, g) => S().toast(t, c, g);
  const VERT = '#5dd39e', ROUGE = '#ef5b5b', ORANGE = '#f2994a';
  let info = {};

  async function lire(url) {
    const r = await fetch(url, { cache: 'no-store' });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || `erreur ${r.status}`);
    return r.json();
  }
  async function envoyer(url, corps, brut) {
    const opts = { method: 'POST', headers: { 'X-S2B': '1' } };
    if (brut !== undefined) { opts.body = brut; }
    else if (corps !== undefined) { opts.headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(corps); }
    const r = await fetch(url, opts);
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.detail || `erreur ${r.status}`);
    return d;
  }
  const court = (s, n = 60) => (s.length > n ? s.slice(0, n - 1) + '…' : s);
  function affiche(e) {
    if (e.titre) return court(e.titre, 54);
    if (e.affiche) return e.affiche;
    try { const u = new URL(e.source); return court(u.hostname.replace(/^www\./, '') + u.pathname, 54); } catch { return court(e.source); }
  }

  // ================================================================ moteurs (partagé assistant / réglages)
  const MOTEURS = [
    { nom: 'claude-code', outil: 'claude', titre: _t('Claude (ton abonnement)'),
      texte: _t('Le meilleur résultat. Il faut Claude Code installé et connecté à ton compte Claude (Pro ou Max).') },
    { nom: 'codex', outil: 'codex', titre: _t('Codex (abonnement ChatGPT)'),
      texte: _t('Il faut Codex installé et connecté à ton compte ChatGPT. Nouveau dans ReelCortex : à essayer.') },
    { nom: 'anthropic', outil: null, titre: _t('Clé API Anthropic'),
      texte: _t('Sans abonnement : payé à l’usage, selon les tarifs d’Anthropic. Colle ta clé ci-dessous.') },
    { nom: 'ollama', outil: 'ollama', titre: '100 % local (Ollama)',
      texte: _t('Gratuit et hors ligne, mais fiches moins bonnes. Il faut Ollama et, idéalement, une carte NVIDIA de 8 Go. Clique sur « Tester mon ordinateur ».') },
  ];

  function blocMoteurs(r, apresChoix) {
    const boite = elt('div', 'moteurs');
    const resultat = elt('p', 'resultat-test');
    const cle = elt('div', 'cle-api');
    const groupe = `moteur-${Math.random().toString(36).slice(2)}`;  // assistant et réglages : groupes distincts
    MOTEURS.forEach((m) => {
      const carte = elt('label', 'choix-moteur');
      const radio = document.createElement('input');
      radio.type = 'radio'; radio.name = groupe; radio.value = m.nom; radio.checked = r.valeurs['moteur.nom'] === m.nom;
      const corps = elt('div');
      const tete = elt('div', 'tete');
      tete.appendChild(elt('b', '', m.titre));
      if (m.outil) {
        const ok = r.outils && r.outils[m.outil];
        tete.appendChild(elt('span', `etiquette ${ok ? 'sain' : 'douteux'}`, ok ? _t('installé') : _t('non détecté')));
      } else if (m.nom === 'anthropic') {
        tete.appendChild(elt('span', `etiquette ${r.cle_api ? 'sain' : 'douteux'}`, r.cle_api ? _t('clé enregistrée') : _t('pas de clé')));
      }
      corps.append(tete, elt('p', '', m.texte));
      carte.append(radio, corps);
      radio.addEventListener('change', async () => {
        try {
          await envoyer('/api/reglages', { 'moteur.nom': m.nom });
          r.valeurs['moteur.nom'] = m.nom;
          cle.hidden = m.nom !== 'anthropic';
          ollama.montrer(m.nom === 'ollama');
          resultat.textContent = '';
          toast(_t("Moteur choisi : {0}", m.titre));
          if (apresChoix) apresChoix(m.nom);
        } catch (e) {
          boite.querySelectorAll('input[type="radio"]').forEach((x) => { x.checked = x.value === r.valeurs['moteur.nom']; });
          resultat.className = 'resultat-test ko'; resultat.textContent = _t("Impossible : {0}", e.message);
        }
      });
      boite.appendChild(carte);
    });
    // clé API : écrite dans le coffre, jamais réaffichée
    const champ = document.createElement('input');
    champ.type = 'password'; champ.placeholder = r.cle_api ? _t('Clé enregistrée (colle une nouvelle clé pour la remplacer)') : 'sk-ant-…';
    champ.autocomplete = 'off'; champ.spellcheck = false;
    const btnCle = elt('button', 'bouton petit', _t('Enregistrer la clé'));
    const btnEff = elt('button', 'bouton petit rouge', _t('Effacer la clé'));
    btnEff.hidden = !r.cle_api;
    btnCle.addEventListener('click', async () => {
      if (!champ.value.trim()) return;
      try { await envoyer('/api/reglages/cle', { cle: champ.value.trim() }); champ.value = ''; champ.placeholder = _t('Clé enregistrée'); r.cle_api = true; btnEff.hidden = false; toast(_t('Clé enregistrée (rangée hors du cerveau)'), VERT); }
      catch (e) { toast(_t("Impossible : {0}", e.message), ROUGE); }
    });
    btnEff.addEventListener('click', async () => {
      try { await envoyer('/api/reglages/cle', { cle: '' }); r.cle_api = false; btnEff.hidden = true; champ.placeholder = 'sk-ant-…'; toast(_t('Clé effacée')); }
      catch (e) { toast(_t("Impossible : {0}", e.message), ROUGE); }
    });
    cle.append(champ, elt('div', 'ligne-boutons'));
    cle.lastChild.append(btnCle, btnEff);
    cle.appendChild(elt('p', 'petit-texte', _t('La clé reste sur cet ordinateur, dans tes réglages personnels, jamais dans le cerveau. Elle n’est jamais réaffichée.')));
    cle.hidden = r.valeurs['moteur.nom'] !== 'anthropic';
    const ollama = blocOllama();
    ollama.montrer(r.valeurs['moteur.nom'] === 'ollama');

    const tester = elt('button', 'bouton petit vert', _t('Tester le moteur choisi'));
    tester.addEventListener('click', async () => {
      tester.disabled = true; resultat.className = 'resultat-test'; resultat.textContent = _t('Test en cours… (jusqu’à une minute)');
      try {
        const t = await envoyer('/api/moteur/tester', { nom: r.valeurs['moteur.nom'] });
        resultat.className = `resultat-test ${t.ok ? 'ok' : 'ko'}`;
        resultat.textContent = (t.ok ? '✓ ' : '✗ ') + t.detail;
      } catch (e) { resultat.className = 'resultat-test ko'; resultat.textContent = `✗ ${e.message}`; }
      tester.disabled = false;
    });
    const ligne = elt('div', 'ligne-boutons');
    ligne.append(tester, boutonOrdi());
    const tout = elt('div');
    tout.append(boite, cle, ollama.el, ligne, resultat, zoneOrdi);
    return tout;
  }

  // --- Ollama sans terminal : installer (page officielle), le lancer, télécharger le modèle avec une barre de progression
  function blocOllama() {
    const el = elt('div', 'bloc-ollama');
    const texte = elt('p', 'etat-ollama');  // un état qui change, pas une aide : il ne devient pas une bulle ⓘ
    const barre = elt('div', 'barre-ollama'); const plein = elt('span'); barre.appendChild(plein); barre.hidden = true;
    const installer = elt('a', 'bouton petit', _t('Installer Ollama (site officiel)'));
    installer.href = 'https://ollama.com/download'; installer.target = '_blank'; installer.rel = 'noopener';
    const telecharger = elt('button', 'bouton petit vert');
    const reverifier = elt('button', 'bouton petit', _t('Vérifier à nouveau'));
    const boutons = elt('div', 'ligne-boutons'); boutons.append(installer, telecharger, reverifier);
    el.append(texte, barre, boutons);
    let minuterie = null, visible = false;
    const suivre = (oui) => { clearInterval(minuterie); minuterie = oui && visible ? setInterval(rafraichir, 1500) : null; };
    async function rafraichir() {
      let e; try { e = await lire('/api/ollama/etat'); } catch { return; }
      const dl = e.telechargement || {};
      installer.hidden = e.en_marche; telecharger.hidden = !e.en_marche || e.modele_pret || dl.actif;
      telecharger.textContent = _t('Télécharger le modèle {0} (environ 6 Go)', e.modele);
      barre.hidden = !dl.actif; plein.style.width = `${dl.pct || 0}%`;
      if (dl.actif) texte.textContent = _t('Téléchargement du modèle : {0} %. Tu peux continuer à utiliser l’application.', dl.pct || 0);
      else if (e.modele_pret) texte.textContent = _t('✓ Ollama est lancé et le modèle {0} est prêt : clique sur « Tester le moteur choisi ».', e.modele);
      else if (e.en_marche) texte.textContent = dl.erreur ? _t('Le téléchargement s’est arrêté : {0}. Tu peux réessayer.', dl.erreur) : _t('Ollama est lancé. Il reste à télécharger le modèle qui écrit les fiches.');
      else if (e.installe) texte.textContent = _t('Ollama est installé mais pas lancé : ouvre l’application Ollama, puis clique sur « Vérifier à nouveau ».');
      else texte.textContent = _t('Ollama n’est pas encore installé. Installe-le depuis son site officiel (gratuit), puis clique sur « Vérifier à nouveau ».');
      if (e.ailleurs) texte.textContent += ` ${_t('Attention : il est sur un autre ordinateur ({0}). Tes images et tes textes y sont envoyés.', e.ailleurs)}`;
      suivre(dl.actif || !e.en_marche);  // on suit pendant le téléchargement, ou en attendant qu'Ollama démarre
    }
    telecharger.addEventListener('click', async () => {
      telecharger.disabled = true;
      try { await envoyer('/api/ollama/telecharger', {}); } catch (err) { toast(_t('Impossible : {0}', err.message), ROUGE); }
      telecharger.disabled = false; rafraichir();
    });
    reverifier.addEventListener('click', rafraichir);
    return { el, montrer(oui) { visible = oui; el.hidden = !oui; if (oui) rafraichir(); else suivre(false); } };
  }

  // --- en parallèle : plusieurs moteurs apprennent en même temps, chacun sa vidéo
  function blocParallele(r, sauver) {
    const z = elt('div', 'bloc-ia');
    z.appendChild(elt('h3', 'petit-titre', _t('Apprendre en parallèle')));
    z.appendChild(elt('p', 'petit-texte', _t('Coche au moins deux moteurs : ils apprennent en même temps, chacun sa vidéo de la même file (environ deux fois plus vite avec deux). Une vidéo n’est jamais prise par deux moteurs, les fiches s’écrivent une à la fois (pas de doublon), et si un moteur atteint sa limite, les autres continuent. Moins de deux cochés : un seul moteur à la fois, avec les moteurs de secours ci-dessous.')));
    const choisis = String(r.valeurs['moteur.paralleles'] || '').split(',').filter(Boolean);
    const liste = elt('div', 'releve');
    const enregistrer = () => sauver('moteur.paralleles', [...liste.querySelectorAll('input:checked')].map((c) => c.value).join(','));
    MOTEURS.forEach((m) => {
      const c = document.createElement('input'); c.type = 'checkbox'; c.value = m.nom; c.checked = choisis.includes(m.nom);
      c.addEventListener('change', enregistrer);
      const pret = m.outil ? (r.outils && r.outils[m.outil]) : (m.nom === 'anthropic' ? r.cle_api : true);
      const l = elt('label', 'case'); l.append(c, document.createTextNode(` ${m.titre}`));
      if (!pret) l.appendChild(elt('span', 'etiquette douteux', m.outil ? _t('non détecté') : _t('pas de clé')));
      liste.appendChild(l);
    });
    z.appendChild(liste);
    const prep = elt('label', 'curseur');
    const sel = document.createElement('select');
    [['1', _t('1 à la fois (ordinateur léger)')], ['2', _t('2 à la fois')], ['3', _t('3 à la fois (ordinateur puissant)')]].forEach(([v, t]) => sel.appendChild(new Option(t, v)));
    sel.value = String(r.valeurs['moteur.preparations'] || 1);
    sel.addEventListener('change', () => sauver('moteur.preparations', Number(sel.value)));
    prep.append(elt('span', '', _t('Préparations en même temps (téléchargement, voix, images : le travail de ton ordinateur)')), sel);
    z.appendChild(prep);
    z.appendChild(elt('p', 'petit-texte', _t('S’applique au prochain « Lancer le traitement ».')));
    return z;
  }

  // --- relève : quand le moteur choisi atteint sa limite d'utilisation, on continue avec le suivant
  function blocReleve(r, sauver) {
    const z = elt('div', 'bloc-ia');
    z.appendChild(elt('h3', 'petit-titre', _t('Moteurs de secours')));
    z.appendChild(elt('p', 'petit-texte', _t('Quand ton abonnement atteint sa limite, la file ne s’arrête pas : elle continue avec le premier moteur coché ci-dessous, puis revient au moteur choisi dès qu’il est rechargé. Sans moteur de secours, elle attend automatiquement l’heure de reprise. Rien n’est jamais compté comme un échec.')));
    const choisis = String(r.valeurs['moteur.releve'] || '').split(',').filter(Boolean);
    const liste = elt('div', 'releve');
    const enregistrer = () => sauver('moteur.releve', [...liste.querySelectorAll('input:checked')].map((c) => c.value).join(','));
    MOTEURS.forEach((m) => {
      const c = document.createElement('input'); c.type = 'checkbox'; c.value = m.nom; c.checked = choisis.includes(m.nom);
      c.addEventListener('change', enregistrer);
      const pret = m.outil ? (r.outils && r.outils[m.outil]) : (m.nom === 'anthropic' ? r.cle_api : true);
      const l = elt('label', 'case'); l.append(c, document.createTextNode(` ${m.titre}`));
      if (!pret) l.appendChild(elt('span', 'etiquette douteux', m.outil ? _t('non détecté') : _t('pas de clé')));
      liste.appendChild(l);
    });
    z.appendChild(liste);
    z.appendChild(elt('p', 'petit-texte', _t('Le moteur choisi en haut est toujours essayé en premier; s’il est aussi coché ici, il est simplement ignoré comme moteur de secours.')));
    return z;
  }

  // --- modèle et force de pensée, pour les fiches et pour les petites tâches (doublons, tri)
  const EFFORTS = [['', _t('Par défaut')], ['low', _t('Faible (rapide, économe)')], ['medium', _t('Moyenne')], ['high', _t('Élevée')],
    ['xhigh', _t('Très élevée')], ['max', _t('Maximale (Claude seulement)')]];
  function blocForce(r, sauver) {
    const z = elt('div', 'bloc-ia');
    z.appendChild(elt('h3', 'petit-titre', _t('Modèle et niveau de réflexion')));
    z.appendChild(elt('p', 'petit-texte', _t('Le niveau de réflexion règle combien l’IA réfléchit avant de répondre. Plus fort = fiches plus soignées, mais plus de ton abonnement utilisé. Astuce : un modèle léger pour les petites tâches (doublons, tri) te laisse faire plus de vidéos avant la limite. Laisse vide pour garder les réglages de ton compte.')));
    const MODELES = { claude_code: ['sonnet', 'opus', 'haiku'], codex: [] };
    for (const [moteur, nom] of [['claude_code', 'Claude Code'], ['codex', 'Codex']]) {
      const g = elt('div', 'grille-force');
      g.appendChild(elt('b', 'nom-moteur', nom));
      for (const [suffixe, lib] of [['', _t('Fiches')], ['_leger', _t('Petites tâches')]]) {
        const ligne = elt('div', 'ligne-force');
        ligne.appendChild(elt('span', 'lib', lib));
        const m = document.createElement('input'); m.type = 'text'; m.className = 'champ-texte'; m.maxLength = 80; m.spellcheck = false;
        m.placeholder = moteur === 'claude_code' ? _t('modèle (ex. sonnet, opus, haiku)') : _t('modèle (vide = celui du compte)');
        m.value = r.valeurs[`${moteur}.modele${suffixe}`] || '';
        if (MODELES[moteur].length) {
          const id = `liste-${moteur}${suffixe}`; m.setAttribute('list', id);
          const dl = document.createElement('datalist'); dl.id = id; MODELES[moteur].forEach((x) => dl.appendChild(new Option(x, x))); ligne.appendChild(dl);
        }
        m.addEventListener('change', () => sauver(`${moteur}.modele${suffixe}`, m.value.trim()));
        const e = document.createElement('select');
        EFFORTS.filter(([v]) => moteur === 'claude_code' || v !== 'max').forEach(([v, t]) => e.appendChild(new Option(t, v)));
        e.value = r.valeurs[`${moteur}.effort${suffixe}`] || ''; e.setAttribute('aria-label', _t('Niveau de réflexion : {0}, {1}', nom, lib)); m.setAttribute('aria-label', _t('Modèle : {0}, {1}', nom, lib));
        e.addEventListener('change', () => sauver(`${moteur}.effort${suffixe}`, e.value));
        ligne.append(m, e);
        g.appendChild(ligne);
      }
      z.appendChild(g);
    }
    return z;
  }

  // ================================================================ tester mon ordi
  const zoneOrdi = elt('div', 'zone-ordi');
  function boutonOrdi() {
    const b = elt('button', 'bouton petit', _t('Tester mon ordinateur'));
    b.addEventListener('click', async () => {
      b.disabled = true; zoneOrdi.replaceChildren(elt('p', 'petit-texte', _t('Analyse de l’ordinateur…')));
      try {
        const o = await lire('/api/ordi');
        const carte = elt('div', 'carte');
        const gpu = o.cartes.length ? o.cartes.map((c) => `${c.nom} (${c.vram_go} Go)`).join(', ') : _t('aucune carte NVIDIA détectée');
        const lignes = [
          [_t('Système'), _t("{0}, {1} cœurs", o.systeme, o.processeurs || '?')],
          [_t('Mémoire'), o.memoire_go ? `${o.memoire_go} Go` : 'inconnue'],
          [_t('Carte graphique'), gpu],
          [_t('Espace libre'), o.disque_libre_go != null ? `${o.disque_libre_go} Go` : 'inconnu'],
          [_t('Outils trouvés'), Object.entries(o.outils).filter(([, v]) => v).map(([k]) => k).join(', ') || 'aucun'],
        ];
        const dl = elt('dl', 'specs');
        lignes.forEach(([k, v]) => { dl.append(elt('dt', '', k), elt('dd', '', v)); });
        carte.appendChild(dl);
        o.conseils.forEach((c) => {
          const p = elt('p', `conseil ${c.niveau}`);
          p.append(elt('b', '', `${c.sujet} : `), document.createTextNode(c.texte));
          carte.appendChild(p);
        });
        zoneOrdi.replaceChildren(carte);
      } catch (e) { zoneOrdi.replaceChildren(elt('p', 'resultat-test ko', `✗ ${e.message}`)); }
      b.disabled = false;
    });
    return b;
  }

  // ================================================================ assistant de premier lancement
  const ETAPES = [_t('Ton cerveau'), _t('Moteur IA'), _t('C’est prêt')];
  function etapesAssistant(i) {
    const z = $('#assistant-etapes');
    z.replaceChildren(...ETAPES.map((t, k) => elt('span', k === i ? 'actuelle' : (k < i ? 'faite' : ''), `${k + 1}. ${t}`)));
  }
  function assistantDossier() {
    etapesAssistant(0);
    const c = $('#assistant-contenu');
    const champ = document.createElement('input');
    champ.type = 'text'; champ.value = info.defaut || ''; champ.className = 'champ-texte'; champ.spellcheck = false;
    const erreur = elt('p', 'resultat-test ko');
    const parcourir = elt('button', 'bouton petit', _t('Parcourir…'));
    const creer = elt('button', 'bouton principal', _t('Créer mon cerveau'));
    parcourir.addEventListener('click', async () => {
      try { const d = await envoyer('/api/cerveau/parcourir'); if (d.chemin) champ.value = d.chemin; }
      catch (e) { erreur.textContent = e.message; }
    });
    creer.addEventListener('click', async () => {
      creer.disabled = true; erreur.textContent = '';
      try {
        const d = await envoyer('/api/cerveau', { chemin: champ.value });
        info.pret = true; info.chemin = d.chemin;
        assistantMoteur();
      } catch (e) { erreur.textContent = e.message; creer.disabled = false; }
    });
    const ligne = elt('div', 'ligne-boutons'); ligne.append(champ, parcourir);
    // TASK-090 : « j'ai déjà un ReelCortex » : cet appareil devient l'enfant de la mère (copie, la mère apprend)
    const dejaUn = elt('button', 'bouton petit', _t('J’ai déjà un ReelCortex sur un autre appareil'));
    dejaUn.type = 'button';
    dejaUn.addEventListener('click', () => {
      if (!window.S2BEnfant) return;
      etapesAssistant(0);
      window.S2BEnfant.assistant(c, (e) => { info.pret = true; assistantFin(e || { nom: '?' }); }, assistantDossier);
    });
    c.replaceChildren(
      elt('h1', '', _t('Bienvenue !')),
      elt('p', 'resume', _t('Ton cerveau est un simple dossier sur ton ordinateur : chaque vidéo apprise y devient une fiche. Choisis où le ranger (le dossier proposé convient très bien).')),
      ligne,
      elt('p', 'petit-texte', _t('Si tu choisis un dossier déjà rempli (comme Documents), un sous-dossier « {0} » y est créé.', _t('Cerveau_Videos'))),
      erreur, elt('div', 'ligne-boutons fin', null),
      elt('p', 'petit-texte', _t('Tu as déjà ReelCortex sur ton PC de la maison ? Relie cet appareil à lui : tu auras le même cerveau ici, synchronisé.')),
      elt('div', 'ligne-boutons', null));
    c.children[c.children.length - 3].appendChild(creer);
    c.lastChild.appendChild(dejaUn);
  }
  async function assistantMoteur() {
    etapesAssistant(1);
    const c = $('#assistant-contenu');
    let r;
    try { r = await lire('/api/reglages'); } catch (e) { c.replaceChildren(elt('p', 'resultat-test ko', e.message)); return; }
    const suite = elt('button', 'bouton principal', _t('Continuer'));
    suite.addEventListener('click', assistantFin);
    c.replaceChildren(
      elt('h1', '', _t('Quel moteur IA ?')),
      elt('p', 'resume', _t('C’est l’IA qui regarde la vidéo et écrit la fiche. Choisis-en un, puis clique sur « Tester ». Tu pourras changer plus tard dans Réglages.')),
      blocMoteurs(r), elt('div', 'ligne-boutons fin'));
    c.lastChild.appendChild(suite);
  }
  function assistantFin(mere) {
    etapesAssistant(2);
    const c = $('#assistant-contenu');
    const go = elt('button', 'bouton principal', _t('Commencer'));
    go.addEventListener('click', () => {
      $('#assistant').hidden = true;
      demarrerTout();
      if (!mere) setTimeout(() => S().basculerPanneau('panneau-apprendre', true), 900);
    });
    const liste = elt('ul', 'liste-astuces');
    if (mere) liste.append(  // TASK-090 : un enfant lit sa copie; c'est la mère qui apprend
      elt('li', '', _t('Ici, tu as la copie du cerveau de {0} : tu la lis même hors ligne.', mere.nom)),
      elt('li', '', _t('Un lien collé dans « Apprendre » part à {0}, qui en fait la fiche; elle arrive ici automatiquement.', mere.nom)),
      elt('li', '', _t('La pastille en haut à droite dit si tu es relié. Un clic dessus synchronise tout de suite.')));
    else liste.append(
      elt('li', '', _t('Clique sur « + Apprendre » et colle un lien de vidéo, ou glisse une vidéo n’importe où sur la page.')),
      elt('li', '', _t('Chaque vidéo apprise fait naître un neurone lumineux. Clique dessus pour lire sa fiche.')),
      elt('li', '', _t('Cherche en haut : « nœud bâche », « recette poulet »…')));
    if (info.windows) liste.appendChild(elt('li', '', _t('Astuce : Windows + H permet de dicter au lieu de taper, dans n’importe quel champ.')));
    c.replaceChildren(elt('h1', '', _t('C’est prêt !')), liste, elt('div', 'ligne-boutons fin'));
    c.lastChild.appendChild(go);
  }

  // ================================================================ apprendre + file d'attente
  async function apprendreLiens() {
    const champ = $('#apprendre-liens');
    const texte = champ.value.trim();
    if (!texte) { champ.focus(); return; }
    if (!/https?:\/\//i.test(texte) && texte.length >= 40) { await rangerOutil(texte, champ); return; }  // TASK-087
    try {
      const d = await envoyer('/api/apprendre', { texte });
      champ.value = '';
      if (d.tri) { toast(_t("{0} lien(s) envoyés au tri rapide{1}", d.ajoutes, d.deja ? _t(" ({0} déjà connus)", d.deja) : ''), VERT); majCarteTri(); fenetreTri(); return; }
      if (d.enfant) {  // TASK-090 : sur un enfant, c'est la mère qui apprend
        toast(d.enfant.envoye ? _t('{0} lien(s) envoyé(s) à ton appareil principal {1} : il en fera les fiches, qui arriveront ici automatiquement.', d.trouves, d.enfant.mere)
          : _t('Ton appareil principal {0} est injoignable : {1} lien(s) en attente ici, ils partiront dès qu’il répondra.', d.enfant.mere, d.enfant.en_attente), d.enfant.envoye ? VERT : undefined, true);
        if (window.S2BEnfant) window.S2BEnfant.etat().then(window.S2BEnfant.majPastille).catch(() => {});
        return;
      }
      toast(d.ajoutes ? _t("{0} vidéo(s) ajoutée(s) à la file{1}", d.ajoutes, d.deja ? _t(" ({0} déjà connue(s))", d.deja) : '') : _t('Déjà dans le cerveau ou dans la file.'), VERT);
      chargerFile();
    } catch (e) { toast(e.message, ROUGE); }
  }
  // ---- prompts et skills à toi (TASK-087) : l'IA les range dans la boîte à outils, avec un mode d'emploi
  async function rangerOutil(texte, champ) {
    try {
      const d = await envoyer('/api/apprendre/outil', { texte });
      if (champ) champ.value = '';
      toast(d.ajoutes ? _t('Prompt ou skill reçu : l’IA le range dans ta boîte à outils, avec son mode d’emploi.') : _t('Déjà dans ta boîte à outils ou dans la file.'), VERT, true);
      chargerFile();
      return true;
    } catch (e) { toast(e.message, ROUGE); return false; }
  }
  async function envoyerFichiers(fichiers, outil = false) {
    for (const f of fichiers) {
      toast(_t("Envoi de {0}…", court(f.name, 40)));
      try {
        const d = await envoyer(`/api/apprendre/fichier?nom=${encodeURIComponent(f.name)}${outil ? '&outil=1' : ''}`, undefined, f);
        if (d.genre === 'outil') toast(d.ajoutes ? _t("Prompt ou skill reçu : {0}", court(f.name, 40)) : _t('Déjà dans ta boîte à outils ou dans la file.'), VERT);
        else if (d.genre === 'video') toast(d.ajoutes ? _t("Vidéo ajoutée : {0}", court(f.name, 40)) : _t('Vidéo déjà dans la file.'), VERT);
        else if (d.genre === 'document') toast(d.ajoutes ? _t("Document ajouté : {0}", court(f.name, 40)) : _t('Document déjà dans la file.'), VERT);
        else if (d.tri) { toast(_t("{0} lien(s) trouvé(s) dans {1} : {2} au tri rapide{3}", d.trouves, court(f.name, 30), d.ajoutes, d.deja ? _t(", {0} déjà connus", d.deja) : ''), VERT, true); majCarteTri(); fenetreTri(); }
        else toast(_t("{0} lien(s) trouvé(s) dans {1}, {2} nouveau(x)", d.trouves, court(f.name, 30), d.ajoutes), VERT);
      } catch (e) { toast(`${court(f.name, 30)} : ${e.message}`, ROUGE); }
    }
    chargerFile();
  }

  const NOMS_ETAPES = ['', _t('Téléchargement'), _t('Transcription de la voix'), _t('Images clés'), _t('Analyse par l’IA'), _t('Écriture de la fiche')];
  let fileCourante = null;
  async function chargerFile() {
    let d;
    try { d = await lire('/api/file'); } catch { return; }
    fileCourante = d;
    const c = d.compte || {};
    const attente = c.a_faire || 0;
    const badge = $('#badge-file');
    badge.hidden = !attente && !d.ouvrier.actif; badge.textContent = d.ouvrier.actif ? '…' : String(attente);
    if (!$('#panneau-apprendre').classList.contains('ouvert')) return;
    $('#file-resume').textContent = _t("· {0} apprise(s), {1} en attente, {2} échec(s)", c.fait || 0, c.a_faire || 0, c.echec || 0);
    dessinerEnCours(d.ouvrier);
    const boutons = $('#file-boutons');
    boutons.replaceChildren();
    if (!d.ouvrier.actif && c.a_faire) boutons.appendChild(bouton(_t('Lancer le traitement'), 'vert', () => envoyer('/api/file/lancer')));
    if (d.ouvrier.actif) boutons.appendChild(bouton(d.ouvrier.source ? _t('Pause (après celle-ci)') : _t('Pause'), '', () => envoyer('/api/file/arreter').then(() => toast(_t('Pause après la vidéo en cours. « Lancer le traitement » reprend.')))));
    const bj = bouton(_t('Journal'), '', fenetreJournal);
    bj.title = _t('Ce que l’application a fait et les erreurs : copier, ou demander à l’IA ce qui se passe');
    boutons.appendChild(bj);
    if (c.echec > 1) {
      const b = bouton(_t("Réessayer les {0} échecs", c.echec), '', () => envoyer('/api/file/reessayer', {})
        .then((r) => toast(_t("{0} échec(s) remis dans la file. Les vidéos déjà apprises ne sont pas refaites.", r.remis), VERT)));
      b.title = _t('Remet seulement les vidéos en échec dans la file d’attente. Celles déjà apprises ne sont jamais refaites.');
      boutons.appendChild(b);
    }
    const liste = $('#file-liste');
    liste.replaceChildren();
    const partage = blocPartage(d);  // placé sous les fiches apprises : ce qui vient d'arriver passe d'abord
    const echecs = d.elements.filter((e) => e.statut === 'echec');
    if (echecs.length) {  // pourquoi ça a échoué, en un coup d'œil
      const raisons = new Map();
      echecs.forEach((e) => { const k = raisonCourte(e); raisons.set(k, (raisons.get(k) || 0) + 1); });
      const resume = elt('div', 'resume-echecs');
      resume.appendChild(elt('b', '', _t("{0} échec(s) :", c.echec)));
      [...raisons].sort((a, b) => b[1] - a[1]).forEach(([k, n]) => resume.appendChild(elt('span', 'puce-raison', `${n} × ${k}`)));
      resume.appendChild(elt('p', 'petit-texte', _t('« Réessayer » remet seulement les échecs dans la file; ce qui est déjà appris n’est jamais refait. Les échecs dus à une limite d’IA repartent automatiquement au prochain lancement.')));
      liste.appendChild(resume);
    }
    // TASK-093 : comme les téléchargements d'un navigateur, ce qui vient d'être appris est en haut, prêt à ouvrir
    const groupes = [['fait', _t('Ajouts récents')], ['a_faire', _t('En attente')], ['echec', _t('À vérifier')]];
    const recent = (e) => e.traite_le || e.ajoute_le || '';
    for (const [statut, titre] of groupes) {
      let items = d.elements.filter((e) => e.statut === statut && e.source !== d.ouvrier.source);
      if (statut === 'fait') items = items.filter((e) => e.fiche).sort((a, b) => recent(b).localeCompare(recent(a)));
      items = items.slice(0, statut === 'fait' ? 8 : 60);
      if (items.length) {
        liste.appendChild(elt('h3', 'groupe', titre));
        items.forEach((e) => liste.appendChild(ligneFile(e)));
      }
      if (statut === 'fait' && partage) liste.appendChild(partage);
    }
    if (!d.elements.length) liste.appendChild(elt('p', 'vide-liste', _t('Rien pour l’instant. Colle un lien ci-dessus pour commencer.')));
  }
  function raisonCourte(e) {
    const x = `${e.erreur || ''} ${e.conseil || ''}`.toLowerCase();
    if (/limit|limite d.utilisation|out of usage|quota/.test(x)) return _t('limite d’IA atteinte');
    if (/cookies|privée|connecté|login|âge/.test(x)) return _t('vidéo privée ou connexion requise');
    if (/n.existe plus|retirée|404|not found|removed/.test(x)) return _t('vidéo retirée');
    if (/connexion internet|timed out|timeout|network/.test(x)) return 'connexion';
    if (/json|mal répondu/.test(x)) return _t('réponse de l’IA illisible');
    if (/ne répond pas|introuvable/.test(x)) return _t('moteur d’IA indisponible');
    return 'autre';
  }
  function heureTexte(iso) {
    const d = new Date(iso);
    return isNaN(d) ? '' : `${d.getHours()} h ${String(d.getMinutes()).padStart(2, '0')}`;
  }
  function bouton(texte, cls, action) {
    const b = elt('button', `bouton petit ${cls}`, texte);
    b.addEventListener('click', async () => { b.disabled = true; try { await action(); } catch (e) { toast(e.message, ROUGE); } chargerFile(); });
    return b;
  }
  function depuis(iso) {  // « il y a 3 min », « il y a 2 h », sinon la date
    const t = new Date(iso); if (isNaN(t)) return '';
    const m = Math.round((Date.now() - t) / 60000);
    if (m < 1) return _t('à l’instant');
    if (m < 60) return _t('il y a {0} min', m);
    if (m < 24 * 60) return _t('il y a {0} h', Math.round(m / 60));
    return t.toLocaleDateString(document.documentElement.lang || 'fr', { day: 'numeric', month: 'short' });
  }
  function ligneFile(e) {
    const li = elt('div', `ligne-file ${e.statut}`);
    const tete = elt('div', 'tete');
    const g = (S().donnees && S().donnees()) || {};
    const neurone = e.statut === 'fait' && e.fiche ? (g.neurones || []).find((n) => n.id === e.fiche) : null;
    const domaine = neurone ? ((g.regions || []).find((r) => r.nom === neurone.categorie) || {}).libelle : '';
    if (neurone) {  // le titre de la fiche plutôt que l'adresse de la vidéo
      const bloc = elt('span', 'source appris');
      bloc.append(elt('b', '', `✓ ${neurone.titre}`),
        elt('small', '', [domaine || neurone.categorie, depuis(e.traite_le), affiche(e)].filter(Boolean).join(' · ')));
      tete.appendChild(bloc);
    } else tete.appendChild(elt('span', 'source', affiche(e)));
    if (e.moteur && e.statut !== 'a_faire') tete.appendChild(puceMoteur(e.moteur));
    li.appendChild(tete);
    if (e.statut === 'echec') {
      li.appendChild(elt('p', 'conseil attention', e.conseil || _t('Échec.')));
      const det = elt('details');
      det.append(elt('summary', '', _t('Détail technique')), elt('code', 'erreur', court(e.erreur || '', 400)));
      li.appendChild(det);
    }
    const actions = elt('div', 'actions-ligne');
    if (e.statut === 'echec') actions.appendChild(bouton(_t('Réessayer'), 'vert', () => envoyer('/api/file/reessayer', { source: e.source })));
    if (e.statut === 'a_faire' || e.statut === 'echec') actions.appendChild(bouton(_t('Retirer'), '', () => envoyer('/api/file/retirer', { source: e.source })));
    if (e.statut === 'fait' && e.fiche) {
      const b = elt('button', 'bouton petit vert', _t('Ouvrir la fiche'));
      b.addEventListener('click', () => S().ouvrirFiche(e.fiche));
      actions.appendChild(b);
    }
    if (actions.childNodes.length) tete.appendChild(actions);
    return li;
  }
  function carteLimite(o) {
    const l = o.limite;
    const carte = elt('div', 'carte en-cours limite');
    carte.appendChild(elt('b', '', _t("Limite d’utilisation atteinte sur {0}", l.moteur)));
    carte.appendChild(elt('p', '', o.actif
      ? _t("Rien n’est perdu : les vidéos restent dans la file et le traitement repart automatiquement à {0}. Tu peux laisser l’application ouverte.", heureTexte(l.reprise))
      : _t("Rien n’est perdu : les vidéos restent dans la file. Relance après {0}.", heureTexte(l.reprise))));
    carte.appendChild(elt('p', 'petit-texte', _t('Pour ne pas attendre : ajoute un moteur de secours (Réglages › Moteur IA). Pour faire plus de vidéos avant la limite : choisis un modèle plus léger pour les petites tâches.')));
    const det = elt('details');
    det.append(elt('summary', '', _t('Message de l’IA')), elt('code', 'erreur', court(l.message || '', 300)));
    carte.appendChild(det);
    return carte;
  }
  const NOMS_MOTEURS = { 'claude-code': _t('Claude Code'), codex: 'Codex', anthropic: _t('API Anthropic'), ollama: 'Ollama', factice: _t('Démo'), inconnu: _t('Avant le suivi') };
  const COULEURS_MOTEURS = { 'claude-code': '#d97757', codex: '#3fb68b', anthropic: '#c9a227', ollama: '#6aa0ff', factice: '#9b7bff', inconnu: '#6b7280' };
  const couleurMoteur = (n) => COULEURS_MOTEURS[n] || '#8a8fa3';
  function puceMoteur(nom) {
    const p = elt('span', 'puce-moteur', NOMS_MOTEURS[nom] || nom);
    p.style.setProperty('--c', couleurMoteur(nom));
    return p;
  }
  function barrePartage(titre, valeurs, detail) {  // valeurs : [[moteur, nombre]]
    const total = valeurs.reduce((a, [, n]) => a + n, 0);
    const bloc = elt('div', 'partage-ligne');
    bloc.appendChild(elt('div', 'petit-texte', _t("{0} · {1} vidéo{2}", titre, total, total > 1 ? 's' : '')));
    const barre = elt('div', 'partage-barre');
    valeurs.forEach(([nom, n]) => {
      if (!n) return;
      const seg = elt('div', 'partage-seg', n / total > 0.08 ? String(n) : '');
      seg.style.flex = String(n); seg.style.background = couleurMoteur(nom);
      seg.title = `${NOMS_MOTEURS[nom] || nom} : ${n} (${Math.round((n / total) * 100)} %)`;
      barre.appendChild(seg);
    });
    bloc.appendChild(barre);
    const legende = elt('div', 'partage-legende');
    valeurs.forEach(([nom, n]) => {
      if (!n) return;
      const l = elt('span', '');
      l.appendChild(puceMoteur(nom));
      l.appendChild(document.createTextNode(` ${n} (${Math.round((n / total) * 100)} %)${detail ? detail(nom) : ''}`));
      legende.appendChild(l);
    });
    bloc.appendChild(legende);
    return bloc;
  }
  function blocPartage(d) {  // qui apprend quoi : cette séance et depuis le début
    const seance = Object.entries(d.ouvrier.par_moteur || {}).map(([n, c]) => [n, (c.ok || 0) + (c.hors_sujet || 0) + (c.echecs || 0), c]);
    const base = Object.entries(d.par_moteur || {}).map(([n, c]) => [n, c.fait || 0]).sort((a, b) => (a[0] === 'inconnu') - (b[0] === 'inconnu') || b[1] - a[1]);
    if (!base.some(([n, v]) => v && n !== 'inconnu') && !(seance.some(([, n]) => n) && !(d.ouvrier.actif && d.ouvrier.paralleles))) return null;
    const carte = elt('div', 'carte partage');
    carte.appendChild(elt('b', '', _t('Répartition du travail')));
    if (seance.some(([, n]) => n) && !(d.ouvrier.actif && d.ouvrier.paralleles)) {  // en parallèle : déjà dans la carte des voies
      const parN = Object.fromEntries(seance.map(([n, , c]) => [n, c]));
      carte.appendChild(barrePartage(_t('Cette séance'), seance.map(([n, v]) => [n, v]), (nom) => {
        const c = parN[nom], nb = (c.ok || 0) + (c.hors_sujet || 0) + (c.echecs || 0);
        const bits = [];
        if (nb && c.secondes) bits.push(_t("≈ {0} s/vidéo", Math.round(c.secondes / nb)));
        if (c.echecs) bits.push(_t("{0} échec{1}", c.echecs, c.echecs > 1 ? 's' : ''));
        return bits.length ? ` · ${bits.join(' · ')}` : '';
      }));
    }
    if (base.some(([, v]) => v)) carte.appendChild(barrePartage(_t('Fiches apprises depuis le début'), base));
    return carte;
  }
  function dessinerVoies(o) {  // apprentissage en parallèle : une carte par moteur
    const z = $('#file-en-cours');
    const carte = elt('div', 'carte en-cours voies');
    const total = Math.max(o.lot_total, o.lot_fait + 1);
    const global = elt('div', 'progression-globale');
    global.appendChild(anneau(o.lot_fait / total, `${o.lot_fait}/${total}`, ''));
    global.appendChild(elt('div', 'petit-texte', o.restant_s != null ? _t("Temps restant {0} avec {1} moteurs en même temps", dureeTexte(o.restant_s), Object.keys(o.voies).length) : _t('Calcul du temps restant après les premières vidéos…')));
    carte.appendChild(global);
    const seance = Object.entries(o.par_moteur || {}).map(([n, c]) => [n, (c.ok || 0) + (c.hors_sujet || 0) + (c.echecs || 0)]);
    if (seance.some(([, n]) => n)) carte.appendChild(barrePartage(_t('Partage du travail cette séance'), seance));
    Object.entries(o.voies).forEach(([nom, v]) => {
      const ligne = elt('div', `voie${v.limite ? ' en-limite' : ''}`);
      ligne.style.setProperty('--c', couleurMoteur(nom));
      const fait = (o.par_moteur || {})[nom];
      const tete = elt('div', 'voie-tete');
      tete.appendChild(puceMoteur(nom));
      if (fait) tete.appendChild(elt('span', 'petit-texte', _t("✓ {0} apprise{1} cette séance{2}", fait.ok || 0, (fait.ok || 0) > 1 ? 's' : '', fait.echecs ? _t(" · {0} échec{1}", fait.echecs, fait.echecs > 1 ? 's' : '') : '')));
      ligne.appendChild(tete);
      if (v.limite) ligne.appendChild(elt('span', 'petit-texte', _t("Limite atteinte, reprise à {0} — les autres continuent", heureTexte(v.limite.reprise))));
      else if (v.source) {
        const titre = v.source.startsWith('http') ? affiche({ source: v.source }) : v.source.split(/[\\/]/).pop();
        const barre = elt('div', 'progression'); const rempli = elt('div'); rempli.style.width = `${Math.max(4, ((v.etape || 0) / 5) * 100)}%`; barre.appendChild(rempli);
        ligne.append(elt('span', 'source', titre), barre, elt('span', 'petit-texte', v.etape ? _t("Étape {0}/5 : {1}", v.etape, NOMS_ETAPES[v.etape] || v.texte) : (v.texte || _t('Préparation…'))));
      } else ligne.appendChild(elt('span', 'petit-texte', v.texte || _t('en attente de la prochaine vidéo')));
      carte.appendChild(ligne);
    });
    z.replaceChildren(carte);
  }
  function dessinerEnCours(o) {
    const z = $('#file-en-cours');
    if (o.actif && o.paralleles && o.voies && Object.keys(o.voies).length) { dessinerVoies(o); return; }
    if (o.limite && !o.source) { z.replaceChildren(carteLimite(o)); return; }
    if (!o.actif || !o.source) { z.replaceChildren(); return; }
    const carte = elt('div', 'carte en-cours');
    const titre = o.source.startsWith('http') ? affiche({ source: o.source }) : o.source.split(/[\\/]/).pop();
    const total = Math.max(o.lot_total, o.lot_fait + 1);
    const global = elt('div', 'progression-globale');
    global.appendChild(anneau((o.lot_fait) / total, `${o.lot_fait + 1}/${total}`, ''));
    global.appendChild(elt('div', 'petit-texte', o.restant_s != null ? _t("Temps restant {0}{1}", dureeTexte(o.restant_s), o.moyenne_s ? _t(" · environ {0} s par vidéo", Math.round(o.moyenne_s)) : '') : _t('Calcul du temps restant après la première vidéo…')));
    carte.appendChild(global);
    const src = elt('div', 'source', _t("En cours : {0}", titre));
    if (o.moteur) { src.appendChild(document.createTextNode(' ')); src.appendChild(puceMoteur(o.moteur)); }
    carte.appendChild(src);
    const barre = elt('div', 'progression'); const rempli = elt('div'); rempli.style.width = `${Math.max(4, (o.etape / 5) * 100)}%`; barre.appendChild(rempli);
    carte.append(barre, elt('div', 'petit-texte', o.etape ? _t("Étape {0}/5 : {1}", o.etape, NOMS_ETAPES[o.etape] || o.texte) : _t('Préparation…')));
    z.replaceChildren(carte);
  }
  window.addEventListener('s2b-travail', (ev) => {
    const e = ev.detail;
    if (e.genre === 'element' && fileCourante) {
      fileCourante.ouvrier = { ...fileCourante.ouvrier, lot_fait: e.lot_fait, lot_total: e.lot_total, restant_s: e.restant_s };
    }
    if (e.genre === 'etape' && fileCourante) {
      const o = fileCourante.ouvrier;
      if (e.voie && o.voies) o.voies[e.voie] = { ...(o.voies[e.voie] || {}), source: e.source, etape: e.etape, texte: e.texte, limite: null };
      fileCourante.ouvrier = { ...o, actif: true, source: e.source, etape: e.etape, texte: e.texte };
      if ($('#panneau-apprendre').classList.contains('ouvert')) dessinerEnCours(fileCourante.ouvrier);
      return;
    }
    if (e.genre === 'hors_sujet') toast(_t("Mise de côté (hors de tes sujets) : {0}", court(e.raison || '', 90)), ORANGE);
    if (e.genre === 'limite') toast(e.autres
      ? _t("Limite atteinte sur {0} : les autres moteurs continuent, {1} reprendra à {2}.", e.moteur, e.moteur, heureTexte(e.reprise))
      : e.releve
      ? _t("Limite atteinte sur {0} : on continue avec {1}. Rien n’est perdu.", e.moteur, e.releve)
      : _t("Limite atteinte sur {0} : pause automatique, reprise à {1}. Rien n’est perdu.", e.moteur, heureTexte(e.reprise)), ORANGE, true);
    if (e.genre === 'echec') toast(_t("Échec : {0}", e.conseil), ORANGE);
    if (e.genre === 'erreur') toast(`${e.message} ${e.conseil || ''}`, ROUGE, true);
    if (e.genre === 'info') toast(e.texte, '#9b7bff');
    if (e.genre === 'fin' && (e.ok || e.echecs)) toast(_t("Terminé : {0} fiche(s) apprise(s){1}", e.ok, e.echecs ? _t(", {0} échec(s)", e.echecs) : ''), VERT);
    chargerFile();
  });
  window.addEventListener('s2b-panneau', (ev) => {
    if (ev.detail.id === 'panneau-apprendre' && ev.detail.ouvert) { chargerFile(); majCarteTri(); }
    if (ev.detail.id === 'panneau-reglages' && ev.detail.ouvert) chargerReglages();
    if (ev.detail.id === 'panneau-apparence' && ev.detail.ouvert) chargerApparence();
  });

  // ================================================================ tri rapide d'une grosse liste (TASK-018)
  const VERDICTS_TRI = { garder: [_t('Garder'), VERT], revoir: [_t('À revoir'), '#f2c94c'], ecarter: [_t('Écarter'), ROUGE] };
  function dureeTexte(s) {
    if (s == null) return '';
    if (s < 60) return _t('moins d’une minute');
    if (s < 3600) return `≈ ${Math.round(s / 60)} min`;
    const h = Math.floor(s / 3600), m = Math.round((s % 3600) / 60);
    return `≈ ${h} h ${String(m).padStart(2, '0')}`;
  }
  let triVue = null;          // 'progression' | 'decision' quand la fenêtre de tri est ouverte
  let triOnglet = 'ecarter';
  let triPage = 60;
  function anneau(pourcent, centre, sous) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', '0 0 120 120'); svg.classList.add('anneau-tri');
    const fond = document.createElementNS(ns, 'circle');
    fond.setAttribute('cx', '60'); fond.setAttribute('cy', '60'); fond.setAttribute('r', '52'); fond.setAttribute('class', 'anneau-fond');
    const arc = document.createElementNS(ns, 'circle');
    arc.setAttribute('cx', '60'); arc.setAttribute('cy', '60'); arc.setAttribute('r', '52'); arc.setAttribute('class', 'anneau-arc');
    const L = 2 * Math.PI * 52;
    arc.style.strokeDasharray = `${L}`; arc.style.strokeDashoffset = `${L * (1 - Math.min(1, Math.max(0, pourcent)))}`;
    const t1 = document.createElementNS(ns, 'text'); t1.setAttribute('x', '60'); t1.setAttribute('y', '58'); t1.setAttribute('class', 'anneau-centre'); t1.textContent = centre;
    const t2 = document.createElementNS(ns, 'text'); t2.setAttribute('x', '60'); t2.setAttribute('y', '78'); t2.setAttribute('class', 'anneau-sous'); t2.textContent = sous;
    svg.append(fond, arc, t1, t2);
    return svg;
  }
  async function fenetreTri() {
    let d;
    try { d = await lire('/api/tri'); } catch (e) { toast(e.message, ROUGE); return; }
    const r = d.resume;
    if (d.actif || r.a_lire || r.a_classer) return vueProgressionTri(d);
    if (r.en_cours) return vueDecisionTri(d);
    triVue = null;
    const blocs = [elt('p', 'resume', _t('Rien à trier pour l’instant. Glisse une grosse liste de liens (un .txt, un export Messenger) dans « + Apprendre » : à partir de ') + _t('quelques dizaines de liens, elle passe d’abord par ici.'))];
    if (r.decides) {
      const b = elt('button', 'bouton petit', _t("Revoir mes {0} décision(s) déjà appliquée(s)", r.decides));
      b.title = _t('Changer d’avis : remettre une vidéo écartée, ou sortir de la file une vidéo pas encore apprise.');
      b.addEventListener('click', () => { triOnglet = 'decides'; vueDecisionTri(d); });
      blocs.push(b);
    }
    ouvrirFenetre(_t('Tri rapide'), blocs);
  }
  function vueProgressionTri(d) {
    triVue = 'progression';
    const s = d.statut || {};
    const r = d.resume;
    const phase = s.phase === 'classement' ? _t('Classement par l’IA') : s.phase === 'pause' ? _t('En pause') : _t('Lecture des cartes des vidéos');
    const fait = s.fait || 0, total = s.total || (r.a_lire + r.a_classer) || 0;
    const scene = elt('div', 'scene-tri');
    const gauche = elt('div', 'scene-anneau');
    gauche.appendChild(anneau(total ? fait / total : 0, total ? `${Math.round((fait / total) * 100)} %` : '…', `${fait} / ${total}`));
    gauche.appendChild(elt('div', 'phase-tri', phase));
    gauche.appendChild(elt('div', 'petit-texte', s.restant_s != null ? _t("Temps restant {0}", dureeTexte(s.restant_s)) : (d.actif ? _t('Calcul du temps restant…') : '')));
    const bacs = elt('div', 'bacs-tri');
    for (const v of ['garder', 'revoir', 'ecarter']) {
      const b = elt('div', `bac bac-${v}`);
      b.dataset.verdict = v;
      b.append(elt('div', 'bac-nombre', String(r[v] || 0)), elt('div', 'bac-nom', VERDICTS_TRI[v][0]));
      bacs.appendChild(b);
    }
    scene.append(gauche, bacs);
    const fil = elt('div', 'fil-tri');
    fil.id = 'fil-tri';
    if (s.dernier && s.dernier.titre) fil.appendChild(elt('span', 'puce-tri', court(s.dernier.titre, 60)));
    const blocs = [etapesTri(s.phase === 'classement' ? 2 : 1), scene, fil];
    if (r.continu) blocs.push(elt('p', 'bandeau-continu', _t("Mode continu : les vidéos sûres partent à l’apprentissage au fil du classement. {0}", r.revoir_seuls ? _t("{0} « à revoir » t’attendent déjà.", r.revoir_seuls) : '')));
    if (r.continu && r.revoir_seuls) {
      const dec = elt('button', 'bouton petit', r.revoir_seuls > 1 ? _t("Décider les {0} « à revoir » maintenant", r.revoir_seuls) : _t("Décider la vidéo « à revoir » maintenant"));
      dec.addEventListener('click', () => deciderRevoirContinu(d));
      blocs.push(dec);
    }
    if (s.erreur) blocs.push(elt('p', 'resultat-test ko', s.erreur));
    const ligne = elt('div', 'ligne-boutons fin');
    if (d.actif) {
      const p = elt('button', 'bouton petit', _t('Pause'));
      p.addEventListener('click', async () => { p.disabled = true; await envoyer('/api/tri/pause').catch((e) => toast(e.message, ROUGE)); toast(_t('Pause après le paquet en cours.')); });
      ligne.appendChild(p);
      if (!r.continu) {
        const cont = elt('button', 'bouton petit principal', _t('Commencer à apprendre pendant le tri'));
        cont.title = _t('Les vidéos que l’IA met dans « garder » (et « écarter ») partent tout de suite. Tu décideras les « à revoir » pendant l’apprentissage.');
        cont.addEventListener('click', async () => {
          try { const res = await envoyer('/api/tri/appliquer_surs', { continu: true }); toast(_t("Mode continu : {0} vidéo(s) déjà en apprentissage; les prochaines partiront au fil du classement.", res.gardes), VERT, true); chargerFile(); fenetreTri(); }
          catch (e) { toast(e.message, ROUGE); }
        });
        ligne.appendChild(cont);
      }
    } else {
      const go = elt('button', 'bouton principal', (r.a_lire || r.a_classer) ? _t('Reprendre le tri') : _t('Voir et décider'));
      go.addEventListener('click', async () => {
        if (r.a_lire || r.a_classer) { await envoyer('/api/tri/lancer').catch((e) => toast(e.message, ROUGE)); setTimeout(fenetreTri, 400); } else fenetreTri();
      });
      ligne.appendChild(go);
      if ((r.garder + r.revoir + r.ecarter) > 0 && (r.a_lire || r.a_classer)) {
        const voir = elt('button', 'bouton petit', _t('Décider pour ce qui est déjà trié'));
        voir.addEventListener('click', () => vueDecisionTri(d));
        ligne.appendChild(voir);
      }
    }
    blocs.push(ligne);
    ouvrirFenetre(_t('Tri rapide'), blocs, true);
  }
  // les trois étapes du tri, avec le pourquoi : l'usager sait toujours où on en est et ce qui suit
  function etapesTri(courante) {
    const defs = [
      [_t('Lecture des cartes'), _t('Lecture du titre, de l’auteur, de la durée et de l’image de chaque vidéo, sans la télécharger. Environ 1 seconde par vidéo : c’est l’étape la plus longue.')],
      [_t('Classement par l’IA'), _t('L’IA lit ces cartes par paquets de 40 et propose garder, à revoir ou écarter, selon tes critères (Réglages › Tri rapide). Les vidéos sans titre ou inaccessibles vont directement dans « À revoir ». L’anneau repart à zéro pour cette étape : c’est normal.')],
      [_t('Ta décision'), _t('Tu regardes ce que l’IA propose, une à une ou en grille, et tu décides. Rien n’est effacé : ce que tu écartes est mis de côté et peut revenir.')],
    ];
    const z = elt('div', 'etapes-tri');
    const rang = elt('div', 'rang-etapes');
    defs.forEach(([nom], i) => {
      const n = i + 1;
      const e = elt('div', `etape-tri${n < courante ? ' faite' : n === courante ? ' courante' : ''}`);
      e.append(elt('span', 'pastille-etape', n < courante ? '✓' : String(n)), elt('span', '', nom));
      rang.appendChild(e);
      if (n < defs.length) rang.appendChild(elt('span', 'fleche-etape', '→'));
    });
    z.append(rang, elt('p', 'pourquoi-etape', defs[courante - 1][1]));
    return z;
  }
  function lancerPuces(derniers) {
    const fil = $('#fil-tri');
    if (!fil || !derniers) return;
    derniers.forEach((x, i) => setTimeout(() => {
      const v = VERDICTS_TRI[x.verdict] ? x.verdict : 'revoir';
      const puce = elt('span', `puce-tri vers-${v}`, court(x.titre || '(sans titre)', 42));
      puce.style.setProperty('--teinte', VERDICTS_TRI[v][1]);
      fil.prepend(puce);
      while (fil.childNodes.length > 14) fil.lastChild.remove();
      const bac = document.querySelector(`.bac-${v}`);
      if (bac) { bac.classList.remove('pulse'); void bac.offsetWidth; bac.classList.add('pulse'); }
    }, i * 120));
  }
  async function vueDecisionTri(d) {
    quitterUneAUne();
    triVue = 'decision';
    try { d = await lire('/api/tri'); } catch { /* garder l'ancien résumé */ }
    const r = d.resume;
    const onglets = elt('div', 'onglets-tri');
    const defs = [['ecarter', _t("À écarter ({0})", r.ecarter)], ['revoir', _t("À revoir ({0})", r.revoir)], ['garder', _t("À garder ({0})", r.garder)]];
    if (r.decides) defs.push(['decides', _t("Déjà décidées ({0})", r.decides)]);
    if (!defs.some(([k]) => k === triOnglet)) triOnglet = 'ecarter';
    defs.forEach(([k, lib]) => {
      const b = elt('button', `onglet-tri${triOnglet === k ? ' actif' : ''}`, lib);
      b.addEventListener('click', () => { triOnglet = k; triPage = 60; vueDecisionTri(d); });
      onglets.appendChild(b);
    });
    // une seule lecture pour la liste, le compte et les boutons : ils disent toujours la même chose. Ratée : aucun bouton.
    let els = [], tousEls = [];
    try {
      const u = triOnglet === 'decides' ? '/api/tri/elements?decides=1' : triOnglet === 'deja' ? '/api/tri/elements?ecartes=1' : '/api/tri/elements';
      tousEls = (await lire(u)).elements;
      els = u.includes('?') ? tousEls : tousEls.filter((x) => x.verdict === triOnglet);
    } catch (e) {
      const re = elt('button', 'bouton principal', _t('Réessayer')); re.addEventListener('click', () => vueDecisionTri(d));
      ouvrirFenetre(_t('Tri terminé : à valider'), [onglets, elt('p', 'resultat-test ko', _t('La liste n’a pas pu être lue : {0}. Rien n’a été appliqué.', e.message)), re], true);
      return;
    }
    const grille = elt('div', 'grille-tri');
    const deja = triOnglet === 'deja' || triOnglet === 'decides';
    els.slice(0, triPage).forEach((x) => grille.appendChild(triOnglet === 'decides' ? carteDecidee(x) : carteTri(x, deja)));
    const blocs = [deja ? elt('p', 'resume', _t('Tes décisions déjà appliquées. Tu peux changer d’avis tant qu’une vidéo n’est pas encore apprise : « Garder » la renvoie à l’apprentissage, « Écarter » la sort de la file. Rien n’est effacé.')) : etapesTri(3), onglets];
    if (!deja && els.length) {
      const masse = elt('div', 'ligne-boutons');
      const tout = elt('button', 'bouton petit', _t('Tout garder dans cet onglet'));
      tout.addEventListener('click', () => choisirTri(els.map((x) => x.source), 'garder', d));
      const rien = elt('button', 'bouton petit', _t('Tout écarter dans cet onglet'));
      rien.addEventListener('click', () => choisirTri(els.map((x) => x.source), 'ecarter', d));
      const une = elt('button', 'bouton petit principal', _t("Décider une à une ({0})", els.length));
      une.addEventListener('click', () => decideUneAUne(els, d, triOnglet));
      masse.prepend(une);
      masse.append(tout, rien);
      blocs.push(masse);
    }
    blocs.push(els.length ? grille : elt('p', 'vide-liste', _t('Rien dans cet onglet.')));
    if (els.length > triPage) {
      const plus = elt('button', 'bouton petit', _t("Afficher plus ({0} autres)", els.length - triPage));
      plus.addEventListener('click', () => { triPage += 120; vueDecisionTri(d); });
      blocs.push(plus);
    }
    if (!deja) {
      const gardes = tousEls.filter((x) => x.garde).length;
      const moyenne = (fileCourante && fileCourante.ouvrier && fileCourante.ouvrier.moyenne_s) || 90;
      const pied = elt('div', 'pied-tri');
      pied.appendChild(elt('div', 'petit-texte', _t("Tu gardes {0} vidéo(s) et tu en écartes {1}. Apprentissage estimé : {2}.", gardes, tousEls.length - gardes, dureeTexte(gardes * moyenne))));
      const ap = elt('button', 'bouton principal', _t("Appliquer et apprendre les {0} vidéo(s)", gardes));
      ap.addEventListener('click', () => appliquerTri(ap));
      if (r.revoir_seuls) {  // apprendre les sûres tout de suite, décider les « à revoir » pendant ce temps
        const vite = elt('button', 'bouton principal', _t("Traiter maintenant les vidéos retenues ({0} restent à valider)", r.revoir_seuls));
        vite.title = _t('Tes choix et les avis « garder » / « écarter » de l’IA partent maintenant. Les « à revoir » sans choix restent ici : tu les regardes une à une pendant que l’apprentissage tourne, et chaque décision part aussitôt.');
        vite.addEventListener('click', async () => {
          vite.disabled = true;
          try {
            const res = await envoyer('/api/tri/appliquer_surs', { continu: true });
            toast(_t("{0} vidéo(s) en apprentissage, {1} mise(s) de côté. Des vidéos restent à valider.", res.gardes, res.ecartes), VERT, true);
            chargerFile(); deciderRevoirContinu(d);
          } catch (e) { vite.disabled = false; toast(e.message, ROUGE); }
        });
        pied.appendChild(vite);
        ap.className = 'bouton petit';
        ap.textContent = _t("Tout appliquer maintenant (les « à revoir » non touchées seront gardées)");
      }
      pied.appendChild(ap);
      blocs.push(pied);
    }
    ouvrirFenetre(_t('Tri terminé : à valider'), blocs, true);
  }
  // --- lire la vidéo dans la carte : petite copie préparée par le programme (jamais gardée dans le cerveau)
  function boutonLecture(conteneur, x) {
    const b = elt('button', 'bouton-lecture', '▶');
    b.title = _t('Regarder ici'); b.setAttribute('aria-label', _t('Regarder la vidéo ici'));
    b.addEventListener('pointerdown', (e) => e.stopPropagation());
    b.addEventListener('click', (e) => { e.stopPropagation(); jouerDans(conteneur, x); });
    conteneur.appendChild(b);
  }
  function jouerDans(conteneur, x) {
    conteneur.querySelectorAll('img, .vignette-vide, .bouton-lecture').forEach((n) => n.remove());
    const carteUne = conteneur.closest('.une-carte'); if (carteUne) carteUne.classList.add('en-lecture');  // vidéo verticale : plus de place
    const attente = elt('div', 'attente-video', _t('Préparation de la vidéo…'));
    const v = document.createElement('video');
    v.controls = true; v.autoplay = true; v.playsInline = true; v.preload = 'auto';
    v.addEventListener('pointerdown', (e) => e.stopPropagation());
    v.addEventListener('canplay', () => attente.remove(), { once: true });
    v.addEventListener('error', async () => {
      let msg = _t('Cette vidéo ne joue pas ici (privée ou retirée ?). Essaie « Voir la vidéo ».');
      try { const r = await fetch(v.src, { method: 'GET', headers: { Range: 'bytes=0-0' } }); if (!r.ok) msg = (await r.json()).detail || msg; } catch { /* rien */ }
      attente.textContent = msg; attente.classList.add('echec-video');
    }, { once: true });
    v.src = `/api/tri/apercu?source=${encodeURIComponent(x.source)}`;
    conteneur.prepend(v);
    conteneur.appendChild(attente);
  }
  const preparerApercu = (x) => { if (x && !x.inaccessible) envoyer('/api/tri/apercu/preparer', { source: x.source }).catch(() => {}); };

  // --- décider une à une, à la Tinder : ← écarter, → garder, glisser la carte, Annuler
  let toucheUne = null;
  function quitterUneAUne() { if (toucheUne) { removeEventListener('keydown', toucheUne); toucheUne = null; } }
  async function deciderRevoirContinu(d) {
    let els = [];
    try { els = (await lire('/api/tri/elements?verdict=revoir')).elements.filter((x) => !x.choix); } catch (e) { toast(e.message, ROUGE); return; }
    if (!els.length) { toast(_t('Plus rien à revoir : tout est décidé.'), VERT); fenetreTri(); return; }
    decideUneAUne(els, d, 'revoir', true);
  }
  function decideUneAUne(els, d, onglet, continu = false) {
    quitterUneAUne();
    triVue = 'une';
    let i = 0;
    const historique = [];  // { x, avant }
    const bilan = { garder: 0, ecarter: 0 };
    const zone = elt('div', 'une-a-une');
    const barre = elt('div', 'progression une-barre'); const rempli = elt('div'); barre.appendChild(rempli);
    const compteur = elt('div', 'petit-texte une-compteur');
    const scene = elt('div', 'une-scene');
    const boutons = elt('div', 'une-boutons');
    const bNon = elt('button', 'une-rond une-non', '✕'); bNon.title = _t('Écarter (flèche gauche)'); bNon.setAttribute('aria-label', _t('Écarter'));
    const bAnnuler = elt('button', 'bouton petit', _t('↶ Annuler')); bAnnuler.title = _t('Annuler la dernière décision (Retour arrière)');
    const bOui = elt('button', 'une-rond une-oui', '✓'); bOui.title = _t('Garder (flèche droite)'); bOui.setAttribute('aria-label', _t('Garder'));
    boutons.append(bNon, bAnnuler, bOui);
    const aide = elt('p', 'petit-texte une-aide', _t('Clavier : ← écarter · → garder · Retour arrière pour annuler. Ou glisse la carte.'));
    zone.append(barre, compteur, scene, boutons, aide);
    if (continu) zone.prepend(elt('p', 'bandeau-continu', _t('Pendant l’apprentissage : chaque « garder » part tout de suite à l’apprentissage, chaque « écarter » est mis de côté (récupérable).')));
    const retour = elt('button', 'bouton petit', _t('← Retour à la grille'));
    retour.addEventListener('click', () => { quitterUneAUne(); vueDecisionTri(d); });
    const piedRetour = elt('div', 'ligne-boutons fin'); piedRetour.appendChild(retour);
    ouvrirFenetre(_t("Décider une à une : {0}", ({ ecarter: _t('à écarter'), revoir: _t('à revoir'), garder: _t('à garder') })[onglet] || ''), [zone, piedRetour], true);

    function majCompteur() {
      compteur.textContent = i < els.length ? _t("{0} / {1} · {2} gardée(s), {3} écartée(s)", i + 1, els.length, bilan.garder, bilan.ecarter) : `${els.length} / ${els.length}`;
      rempli.style.width = `${Math.max(2, (i / Math.max(1, els.length)) * 100)}%`;
      bAnnuler.disabled = !historique.length;
    }
    function carte(x) {
      const c = elt('div', 'une-carte');
      const img = elt('div', 'une-vignette');
      if (x.image) {
        const im = document.createElement('img'); im.alt = ''; im.src = `/api/tri/miniature?source=${encodeURIComponent(x.source)}`;
        im.addEventListener('error', () => im.remove()); img.appendChild(im);
      } else if (x.inaccessible) img.appendChild(elt('span', 'vignette-vide', '⚠'));
      if (!x.inaccessible) boutonLecture(img, x);
      const v = VERDICTS_TRI[x.verdict] || VERDICTS_TRI.revoir;
      const et = elt('span', 'etiquette-verdict', _t("L’IA : {0}", v[0].toLowerCase())); et.style.setProperty('--teinte', v[1]);
      img.appendChild(et);
      const tampon = elt('div', 'une-tampon'); img.appendChild(tampon);
      c.appendChild(img);
      const corps = elt('div', 'une-corps');
      corps.appendChild(elt('h3', '', x.titre || '(sans titre)'));
      const meta = [x.auteur, x.duree ? `${x.duree} s` : '', x.theme].filter(Boolean).join(' · ');
      if (meta) corps.appendChild(elt('div', 'petit-texte', meta));
      if (x.description) corps.appendChild(elt('p', 'une-description', court(x.description, 220)));
      corps.appendChild(elt('div', 'raison-tri', x.raison || ''));
      const lien = document.createElement('a'); lien.href = x.source; lien.target = '_blank'; lien.rel = 'noopener noreferrer'; lien.className = 'petit-texte'; lien.textContent = _t('Voir la vidéo dans le navigateur ↗');
      corps.appendChild(lien);
      c.appendChild(corps);
      // glisser la carte (souris, doigt, stylet)
      let x0 = null, dx = 0;
      c.addEventListener('pointerdown', (e) => { if (e.target.closest('a, video, button')) return; x0 = e.clientX; dx = 0; c.setPointerCapture(e.pointerId); c.classList.add('tenue'); });
      c.addEventListener('pointermove', (e) => {
        if (x0 == null) return;
        dx = e.clientX - x0;
        c.style.transform = `translateX(${dx}px) rotate(${dx / 18}deg)`;
        tampon.textContent = dx > 40 ? 'GARDER' : dx < -40 ? _t('ÉCARTER') : '';
        tampon.className = `une-tampon ${dx > 40 ? 'oui' : dx < -40 ? 'non' : ''}`;
      });
      const lacher = () => {
        if (x0 == null) return;
        x0 = null; c.classList.remove('tenue');
        if (dx > 110) decider('garder'); else if (dx < -110) decider('ecarter');
        else { c.style.transform = ''; tampon.textContent = ''; tampon.className = 'une-tampon'; }
      };
      c.addEventListener('pointerup', lacher); c.addEventListener('pointercancel', lacher);
      return c;
    }
    function montrer() {
      majCompteur();
      if (i >= els.length) return fin();
      scene.replaceChildren(carte(els[i]));
      if (els[i + 1]) { const suivante = carte(els[i + 1]); suivante.classList.add('derriere'); scene.prepend(suivante); }
      preparerApercu(els[i]); preparerApercu(els[i + 1]);  // prête avant même le clic sur ▶
    }
    async function decider(choix) {
      if (i >= els.length) return;
      const x = els[i];
      const c = scene.lastChild;
      if (c) { c.classList.add(choix === 'garder' ? 'part-droite' : 'part-gauche'); }
      historique.push({ x, avant: x.choix || null, choix });
      bilan[choix] += 1;
      i += 1;
      (continu ? envoyer('/api/tri/decider', { source: x.source, choix }).then(() => chargerFile())
        : envoyer('/api/tri/choisir', { sources: [x.source], choix })).catch((e) => toast(e.message, ROUGE));
      x.choix = choix; x.garde = choix === 'garder';
      setTimeout(montrer, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 260);
    }
    async function annuler() {
      const h = historique.pop();
      if (!h) return;
      i -= 1; bilan[h.choix] -= 1;
      h.x.choix = h.avant; h.x.garde = (h.avant || defautTri(h.x)) === 'garder';
      if (continu) envoyer('/api/tri/annuler', { source: h.x.source }).then((r) => { if (!r.annule) toast(_t('Trop tard : cette vidéo est déjà en apprentissage.'), ORANGE); chargerFile(); }).catch((e) => toast(e.message, ROUGE));
      else envoyer('/api/tri/choisir', { sources: [h.x.source], choix: h.avant }).catch((e) => toast(e.message, ROUGE));
      montrer();
    }
    function fin() {
      quitterUneAUne();
      const blocFin = elt('div', 'une-fin');
      blocFin.append(elt('div', 'une-fin-titre', _t('Terminé !')), elt('p', '', _t("{0} gardée(s) · {1} écartée(s)", bilan.garder, bilan.ecarter)));
      const lb = elt('div', 'ligne-boutons');
      const ann = elt('button', 'bouton petit', _t('↶ Annuler la dernière')); ann.addEventListener('click', () => { annuler(); armerTouches(); });
      const grille = elt('button', 'bouton petit', _t('Revoir la grille et les autres onglets')); grille.addEventListener('click', () => vueDecisionTri(d));
      const ap = elt('button', 'bouton principal', _t('Appliquer et apprendre')); ap.title = _t('Applique tes choix dans tous les onglets');
      ap.addEventListener('click', () => appliquerTri(ap));
      if (continu) {
        blocFin.querySelector('p').textContent = _t("{0} gardée(s) · {1} écartée(s) : déjà parties, rien d’autre à faire.", bilan.garder, bilan.ecarter);
        const voir = elt('button', 'bouton principal', _t('Voir la file d’apprentissage'));
        voir.addEventListener('click', () => { fermerFenetre(); S().basculerPanneau('panneau-apprendre', true); chargerFile(); });
        lb.append(ann, grille, voir);
      } else lb.append(ann, grille, ap);
      blocFin.appendChild(lb);
      scene.replaceChildren(blocFin);
      bAnnuler.disabled = !historique.length;
    }
    function armerTouches() {
      quitterUneAUne();
      toucheUne = (e) => {
        if (triVue !== 'une' || $('#fenetre').hidden) { quitterUneAUne(); return; }
        if (e.key === 'ArrowRight') { e.preventDefault(); decider('garder'); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); decider('ecarter'); }
        else if (e.key === 'Backspace' || (e.key === 'z' && (e.ctrlKey || e.metaKey))) { e.preventDefault(); annuler(); }
      };
      addEventListener('keydown', toucheUne);
    }
    bOui.addEventListener('click', () => decider('garder'));
    bNon.addEventListener('click', () => decider('ecarter'));
    bAnnuler.addEventListener('click', annuler);
    armerTouches();
    montrer();
  }
  const defautTri = (x) => (x.inaccessible || x.verdict === 'ecarter' ? 'ecarter' : 'garder');
  async function appliquerTri(bouton) {
    bouton.disabled = true;
    try {
      const res = await envoyer('/api/tri/appliquer', { lancer: true });
      toast(_t("{0} vidéo(s) envoyée(s) à l’apprentissage, {1} mise(s) de côté.", res.gardes, res.ecartes), VERT, true);
      fermerFenetre(); chargerFile(); majCarteTri();
      S().basculerPanneau('panneau-apprendre', true);
    } catch (e) { bouton.disabled = false; toast(e.message, ROUGE, true); }
  }
  function carteTri(x, deja) {
    const c = elt('div', `carte-tri${x.garde ? ' gardee' : ''}`);
    const img = elt('div', 'vignette-tri');
    if (x.image) {
      const i = document.createElement('img');
      i.loading = 'lazy'; i.alt = '';
      i.src = `/api/tri/miniature?source=${encodeURIComponent(x.source)}`;
      i.addEventListener('error', () => i.remove());
      img.appendChild(i);
    } else if (x.inaccessible) img.appendChild(elt('span', 'vignette-vide', '⚠'));
    if (!x.inaccessible && !deja) boutonLecture(img, x);
    const v = VERDICTS_TRI[x.verdict] || VERDICTS_TRI.revoir;
    const etiquette = elt('span', 'etiquette-verdict', v[0]); etiquette.style.setProperty('--teinte', v[1]);
    img.appendChild(etiquette);
    c.appendChild(img);
    const corps = elt('div', 'corps-tri');
    corps.appendChild(elt('b', '', x.titre ? court(x.titre, 90) : '(sans titre)'));
    const meta = [x.auteur, x.duree ? `${x.duree} s` : '', x.theme].filter(Boolean).join(' · ');
    if (meta) corps.appendChild(elt('div', 'petit-texte', meta));
    corps.appendChild(elt('div', 'raison-tri', x.raison || ''));
    const bas = elt('div', 'bas-tri');
    if (deja) {
      const rem = elt('button', 'bouton petit', _t('Remettre'));
      rem.addEventListener('click', async () => { try { await envoyer('/api/tri/remettre', { source: x.source }); toast(_t('Remise à l’apprentissage'), VERT); c.remove(); chargerFile(); } catch (e) { toast(e.message, ROUGE); } });
      bas.appendChild(rem);
    } else {
      const lbl = elt('label', 'case garder-tri');
      const cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = x.garde;
      cb.addEventListener('change', async () => {
        c.classList.toggle('gardee', cb.checked);
        try { await envoyer('/api/tri/choisir', { sources: [x.source], choix: cb.checked ? 'garder' : 'ecarter' }); } catch (e) { toast(e.message, ROUGE); cb.checked = !cb.checked; }
      });
      lbl.append(cb, document.createTextNode(_t(' Garder')));
      bas.appendChild(lbl);
    }
    const lien = document.createElement('a'); lien.href = x.source; lien.target = '_blank'; lien.rel = 'noopener noreferrer'; lien.className = 'petit-texte'; lien.textContent = _t('Voir la vidéo ↗');
    bas.appendChild(lien);
    corps.appendChild(bas);
    c.appendChild(corps);
    return c;
  }
  const ETAT_FILE = { a_faire: [_t('à apprendre'), '#40c4ff'], fait: ['apprise ✓', VERT], ignore: [_t('mise de côté'), '#8b93ad'], echec: [_t('en échec'), ORANGE] };
  function carteDecidee(x) {
    const c = carteTri({ ...x, garde: x.final === 'garder' }, true);
    const bas = c.querySelector('.bas-tri');
    bas.querySelectorAll('button').forEach((b) => b.remove());
    const e = ETAT_FILE[x.statut_file] || ['', '#8b93ad'];
    const et = elt('span', 'etat-projet', e[0]); et.style.setProperty('--teinte', e[1]);
    bas.prepend(et);
    if (x.statut_file !== 'fait') {
      const autre = x.final === 'garder' ? 'ecarter' : 'garder';
      const b = elt('button', 'bouton petit', autre === 'garder' ? _t('↩ Garder finalement') : _t('Écarter finalement'));
      b.addEventListener('click', async () => {
        try {
          const r = await envoyer('/api/tri/decider', { source: x.source, choix: autre });
          if (!r.applique) { toast(r.raison || _t('Impossible'), ORANGE); return; }
          toast(autre === 'garder' ? _t('Renvoyée à l’apprentissage') : _t('Sortie de la file (mise de côté)'), VERT);
          chargerFile(); vueDecisionTri({ resume: {} });
        } catch (er) { toast(er.message, ROUGE); }
      });
      bas.appendChild(b);
    }
    return c;
  }
  async function choisirTri(sources, choix, d) {
    try { await envoyer('/api/tri/choisir', { sources, choix }); } catch (e) { toast(e.message, ROUGE); return; }
    vueDecisionTri(d);
  }
  async function majCarteTri() {
    const z = $('#tri-carte');
    if (!z) return;
    let d;
    try { d = await lire('/api/tri'); } catch { return; }
    const r = d.resume, s = d.statut || {};
    if (!d.actif && !r.en_cours) {
      if (!r.decides) { z.replaceChildren(); return; }
      const lien = elt('button', 'bouton petit lien-decisions', _t("Tri : revoir mes {0} décision(s)", r.decides));
      lien.addEventListener('click', () => { triOnglet = 'decides'; vueDecisionTri(d); });
      z.replaceChildren(lien); return;
    }
    const carte = elt('div', 'carte carte-tri-resume');
    const fait = s.fait || 0, total = s.total || 0;
    carte.appendChild(anneau(total ? fait / total : (d.actif ? 0 : 1), d.actif ? (total ? `${Math.round((fait / total) * 100)} %` : '…') : '✓', ''));
    const txt = elt('div', '');
    const etape = s.phase === 'classement' ? _t('étape 2 sur 3 : classement par l’IA') : _t('étape 1 sur 3 : lecture des cartes');
    txt.appendChild(elt('b', '', d.actif ? _t("Tri rapide · {0}", etape) : (r.a_lire || r.a_classer) ? _t('Tri en pause') : _t('Tri terminé : à valider')));
    txt.appendChild(elt('div', 'petit-texte', d.actif ? `${fait} / ${total} · ${dureeTexte(s.restant_s) || 'calcul…'}` : _t("{0} à garder · {1} à revoir · {2} à écarter", r.garder, r.revoir, r.ecarter)));
    if (d.actif) txt.appendChild(elt('div', 'petit-texte', s.phase === 'classement' ? _t('Ensuite : tu décides ce qu’on garde.') : _t('Ensuite : l’IA classe (l’anneau repartira à zéro), puis tu décides.')));
    if (r.continu) txt.appendChild(elt('div', 'petit-texte', _t('Mode continu : les vidéos sûres partent à l’apprentissage au fil du tri.')));
    const lb = elt('div', 'ligne-boutons');
    if (r.revoir_seuls && (r.continu || !d.actif)) {
      const dec = elt('button', 'bouton petit principal', r.revoir_seuls > 1 ? _t("Décider les {0} « à revoir »", r.revoir_seuls) : _t("Décider la vidéo « à revoir »"));
      dec.title = _t('Pendant l’apprentissage : chaque décision part tout de suite.');
      dec.addEventListener('click', async () => {
        if (!r.continu) { try { await envoyer('/api/tri/appliquer_surs', { continu: true }); chargerFile(); } catch (e) { toast(e.message, ROUGE); return; } }
        deciderRevoirContinu(d);
      });
      lb.appendChild(dec);
    }
    const b = elt('button', `bouton petit${lb.childNodes.length ? '' : ' principal'}`, _t('Ouvrir le tri'));
    b.addEventListener('click', fenetreTri);
    lb.appendChild(b);
    txt.appendChild(lb);
    carte.appendChild(txt);
    z.replaceChildren(carte);
  }
  window.addEventListener('s2b-travail', (ev) => {
    const e = ev.detail;
    if (e.genre === 'tri') {
      if (triVue === 'progression' && !$('#fenetre').hidden) {
        if (e.derniers) lancerPuces(e.derniers);
        if (!e.actif || !e.derniers) { clearTimeout(window.__majTri); window.__majTri = setTimeout(fenetreTri, e.actif ? 900 : 200); }
        else { clearTimeout(window.__majTri); window.__majTri = setTimeout(fenetreTri, 1800); }
      }
      if (!e.actif && e.phase === 'fini') toast(_t('Tri terminé : choisis les vidéos à garder.'), VERT, true);
      if (!e.actif && e.phase === 'erreur') toast(_t("Tri interrompu : {0} « Reprendre le tri » repartira où il était.", e.erreur), ORANGE, true);
      majCarteTri();
    }
    if (e.genre === 'reussi') envolerNeurone();
  });
  function envolerNeurone() {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const depart = $('#panneau-apprendre').classList.contains('ouvert') ? $('#file-en-cours').getBoundingClientRect() : { left: 40, top: innerHeight - 80, width: 0, height: 0 };
    const n = elt('div', 'neurone-vol');
    n.style.left = `${depart.left + depart.width / 2}px`; n.style.top = `${depart.top + depart.height / 2}px`;
    n.style.setProperty('--dx', `${innerWidth / 2 - (depart.left + depart.width / 2)}px`);
    n.style.setProperty('--dy', `${innerHeight / 2 - (depart.top + depart.height / 2)}px`);
    document.body.appendChild(n);
    setTimeout(() => n.remove(), 1500);
  }

  // ================================================================ journal : voir, copier, demander à l'IA
  async function fenetreJournal() {
    let d;
    try { d = await lire('/api/journal?n=500'); } catch (e) { toast(e.message, ROUGE); return; }
    const blocs = [elt('p', 'resume', _t('Ce que l’application a fait et les erreurs, du plus ancien au plus récent. Tu peux le copier pour le donner à quelqu’un, ou demander à ton IA de le lire et de t’expliquer le problème. Les cookies, clés et jetons sont masqués.'))];
    const zone = elt('div', 'journal-lignes');
    if (!d.lignes.length) zone.appendChild(elt('p', 'vide-liste', _t('Le journal est vide pour l’instant.')));
    d.lignes.forEach((l) => {
      const cls = /^\S+ \S+ ERREUR/.test(l) ? 'erreur' : /^\S+ \S+ ATTENTION/.test(l) ? 'attention' : /^ {4}/.test(l) ? 'trace' : '';
      zone.appendChild(elt('div', `ligne-journal ${cls}`, l));
    });
    blocs.push(elt('p', 'petit-texte', _t('{0} ligne(s) · {1} erreur(s) · fichier : {2}', d.lignes.length, d.erreurs, d.chemin)), zone);
    const lb = elt('div', 'ligne-boutons');
    const copier = elt('button', 'bouton petit', _t('Copier le journal'));
    copier.addEventListener('click', async () => {
      const texte = d.lignes.join('\n');
      try { await navigator.clipboard.writeText(texte); toast(_t('Journal copié : colle-le où tu veux (Ctrl+V).'), VERT); }
      catch {  // presse-papiers refusé (fenêtre dédiée) : on sélectionne le texte pour Ctrl+C
        const ta = document.createElement('textarea'); ta.value = texte; ta.className = 'journal-copie'; zone.before(ta); ta.select();
        toast(_t('Le texte est sélectionné : fais Ctrl+C.'), ORANGE);
      }
    });
    lb.appendChild(copier);
    const resultat = elt('div', 'diag-resultat');
    for (const [nom, lib] of [['claude-code', 'Claude Code'], ['codex', 'Codex']]) {
      const b = elt('button', 'bouton petit principal', _t("Demander à {0}", lib));
      b.title = _t("{0} lit les dernières lignes du journal et t’explique le problème en clair (quelques secondes à une minute; utilise ton abonnement).", lib);
      b.addEventListener('click', async () => {
        lb.querySelectorAll('button').forEach((x) => { x.disabled = true; });
        resultat.replaceChildren(elt('p', 'petit-texte', _t("{0} lit le journal…", lib)));
        try { afficherDiagnostic(resultat, await envoyer('/api/journal/diagnostic', { moteur: nom }), lib); }
        catch (e) { resultat.replaceChildren(elt('p', 'resultat-test ko', e.message)); }
        lb.querySelectorAll('button').forEach((x) => { x.disabled = false; });
      });
      lb.appendChild(b);
    }
    blocs.push(lb, resultat);
    if (d.source_appli) {
      const lb2 = elt('div', 'ligne-boutons');
      lb2.appendChild(elt('span', 'petit-texte', _t('Pour corriger le programme lui-même :')));
      for (const [id, lib] of [['claude', 'Claude Code'], ['codex', 'Codex']]) {
        const b = elt('button', 'bouton petit', _t("Ouvrir {0} sur l’application", lib));
        b.title = _t("Ouvre {0} dans une console, dans le dossier du code de l’application, avec le journal à lire. Il proposera une correction et attendra ton accord.", lib);
        b.addEventListener('click', async () => { try { const r = await envoyer('/api/journal/agent', { agent: id }); toast(_t("{0} est ouvert sur le code de l’application.", r.ouvert), VERT); } catch (e) { toast(e.message, ROUGE); } });
        lb2.appendChild(b);
      }
      blocs.push(lb2);
    }
    ouvrirFenetre(_t('Journal de l’application'), blocs, true);
    zone.scrollTop = zone.scrollHeight;
  }
  function afficherDiagnostic(z, r, lib) {
    const carte = elt('div', `carte-diag ${r.gravite || 'info'}`);
    carte.appendChild(elt('b', '', `${{ bloquant: '⛔', a_surveiller: '⚠️', info: 'ℹ️' }[r.gravite] || 'ℹ️'} ${r.resume || ''}`));
    if (r.cause) carte.appendChild(elt('p', '', _t("Cause probable : {0}", r.cause)));
    if ((r.a_faire || []).length) {
      const ol = elt('ol', '');
      r.a_faire.forEach((x) => ol.appendChild(elt('li', '', x)));
      carte.append(elt('p', 'petit-texte', _t('À faire :')), ol);
    }
    if (r.pour_le_developpeur) carte.appendChild(elt('p', 'petit-texte', _t("Pour le développeur : {0}", r.pour_le_developpeur)));
    carte.appendChild(elt('p', 'petit-texte', _t("Réponse de {0}. Elle peut se tromper : en cas de doute, copie le journal et donne-le à ton assistant.", lib)));
    z.replaceChildren(carte);
  }
  window.addEventListener('s2b-journal', fenetreJournal);

  // ================================================================ sous-catégories (étiquette dans les fiches)
  let sousVue = null;  // catégorie affichée dans la fenêtre, s'il y en a une
  async function fenetreSousCategories(categorie) {
    let d;
    try { d = await lire('/api/sous_categories'); } catch (e) { toast(e.message, ROUGE); return; }
    const c = d.categories.find((x) => x.nom === categorie);
    if (!c) { toast(_t('Catégorie introuvable'), ROUGE); return; }
    sousVue = categorie;
    const blocs = [];
    const st = d.statut || {};
    const existantes = Object.entries(c.sous).sort((a, b) => b[1] - a[1]);
    if (st.actif && st.categorie === categorie) {
      const z = elt('div', 'scene-tri');
      const g = elt('div', 'scene-anneau');
      g.appendChild(anneau(st.total ? st.fait / st.total : 0, st.total ? `${st.fait}/${st.total}` : '…', 'paquets'));
      g.appendChild(elt('div', 'phase-tri', st.fait ? _t('L’IA range chaque fiche') : _t('L’IA propose des sous-catégories')));
      z.appendChild(g);
      blocs.push(elt('p', 'resume', _t('L’IA lit seulement les titres et les résumés. Rien n’est encore écrit dans tes fiches : tu verras la proposition avant.')), z);
      ouvrirFenetre(_t("Sous-catégories : {0}", c.libelle), blocs, true);
      return;
    }
    if (st.erreur && st.categorie === categorie && !c.proposition) blocs.push(elt('p', 'resultat-test ko', _t("Dernier essai : {0}", st.erreur)));
    if (c.proposition) {
      let p;
      try { p = await lire(`/api/sous_categories/proposition?categorie=${encodeURIComponent(categorie)}`); } catch (e) { toast(e.message, ROUGE); return; }
      blocs.push(elt('p', 'resume', _t("L’IA propose de ranger les {0} fiches de « {1} » ainsi. Tu peux renommer une sous-catégorie avant d’appliquer. Appliquer écrit seulement une étiquette dans l’entête de chaque fiche : aucun fichier n’est déplacé, et « Défaire » remet tout comme avant.", c.fiches, c.libelle)));
      const grille = elt('div', 'grille-sous');
      const renommer = {};
      p.groupes.forEach((g) => {
        const carte = elt('div', 'carte-sous');
        const tete = elt('div', 'tete-sous');
        const nom = document.createElement('input'); nom.type = 'text'; nom.value = g.nom; nom.className = 'champ-texte nom-sous'; nom.maxLength = 40;
        nom.disabled = g.nom === 'Autre';
        nom.addEventListener('input', () => { renommer[g.nom] = nom.value.trim(); });
        tete.append(nom, elt('span', 'nb-sous', `${g.nb}`));
        carte.appendChild(tete);
        const ul = elt('ul', 'exemples-sous');
        g.exemples.forEach((t) => ul.appendChild(elt('li', '', court(t, 70))));
        if (g.nb > g.exemples.length) ul.appendChild(elt('li', 'petit-texte', _t("… et {0} autre(s)", g.nb - g.exemples.length)));
        carte.appendChild(ul);
        if (g.nom === 'Autre') carte.appendChild(elt('p', 'petit-texte', _t('Ces fiches restent directement dans la catégorie (sans sous-catégorie).')));
        grille.appendChild(carte);
      });
      blocs.push(grille);
      const lb = elt('div', 'ligne-boutons fin');
      const ap = elt('button', 'bouton principal', _t("Appliquer aux {0} fiches", c.fiches));
      ap.addEventListener('click', async () => {
        ap.disabled = true;
        try { const r = await envoyer('/api/sous_categories/appliquer', { categorie, renommer }); toast(_t("{0} fiche(s) rangée(s) en sous-catégories", r.etiquetees), VERT, true); S().rafraichir(); fenetreSousCategories(categorie); }
        catch (e) { ap.disabled = false; toast(e.message, ROUGE); }
      });
      const re = elt('button', 'bouton petit', _t('Nouvelle proposition'));
      re.addEventListener('click', async () => { try { await envoyer('/api/sous_categories/proposer', { categorie }); fenetreSousCategories(categorie); } catch (e) { toast(e.message, ROUGE); } });
      const ab = elt('button', 'bouton petit', _t('Abandonner'));
      ab.addEventListener('click', async () => { await envoyer('/api/sous_categories/abandonner', { categorie }).catch(() => {}); fenetreSousCategories(categorie); });
      lb.append(ab, re, ap);
      blocs.push(lb);
      ouvrirFenetre(_t("Sous-catégories : {0}", c.libelle), blocs, true);
      return;
    }
    blocs.push(elt('p', 'resume', _t("Quand une catégorie grossit, on s’y perd. L’IA peut proposer quelques sous-catégories (ex. Cuisine → Poulet, Desserts, Pains) et y ranger tes fiches. Tu vois la proposition avant, tu peux renommer, et rien n’est déplacé : chaque fiche reçoit seulement une étiquette dans son entête. Les nouvelles vidéos de cette catégorie reçoivent directement la leur.")));
    if (existantes.length) {
      const ul = elt('div', 'puces-sous');
      existantes.forEach(([n, k]) => ul.appendChild(elt('span', 'puce-raison', `${n} · ${k}`)));
      if (c.sans) ul.appendChild(elt('span', 'puce-raison', _t("sans sous-catégorie · {0}", c.sans)));
      blocs.push(elt('h3', 'petit-titre', _t('Déjà rangées')), ul);
    }
    const lb = elt('div', 'ligne-boutons fin');
    if (c.peut_defaire) {
      const df = elt('button', 'bouton petit rouge', _t('Défaire le dernier rangement'));
      df.addEventListener('click', async () => { try { const r = await envoyer('/api/sous_categories/defaire', { categorie }); toast(_t("{0} fiche(s) remises comme avant", r.remises), VERT); S().rafraichir(); fenetreSousCategories(categorie); } catch (e) { toast(e.message, ROUGE); } });
      lb.appendChild(df);
    }
    const go = elt('button', 'bouton principal', existantes.length ? _t('Proposer un nouveau rangement') : _t('Demander à l’IA de proposer'));
    go.disabled = !c.rangeable;
    if (!c.rangeable) blocs.push(elt('p', 'petit-texte', _t("Il faut au moins {0} fiches (il y en a {1}).", d.seuil, c.fiches)));
    go.addEventListener('click', async () => { try { await envoyer('/api/sous_categories/proposer', { categorie }); fenetreSousCategories(categorie); } catch (e) { toast(e.message, ROUGE); } });
    lb.appendChild(go);
    blocs.push(elt('p', 'petit-texte', _t('Utilise le moteur d’IA choisi, avec le réglage « petites tâches » s’il y en a un : quelques appels seulement.')), lb);
    ouvrirFenetre(_t("Sous-catégories : {0}", c.libelle), blocs, true);
  }
  window.addEventListener('s2b-sous-categories', (ev) => fenetreSousCategories(ev.detail.categorie));

  // ---- retirer une catégorie : choisir où va chaque fiche
  async function fenetreRetirerCategorie(cat, libelle) {
    let d;
    try { d = await lire(`/api/categories/fiches?categorie=${encodeURIComponent(cat)}`); } catch (e) { toast(e.message, ROUGE); return; }
    const options = (sel, valeur) => {
      sel.appendChild(new Option(_t('Fiches écartées (récupérables)'), ''));
      d.autres.forEach((a) => sel.appendChild(new Option(`→ ${a.libelle}`, a.nom)));
      sel.value = valeur;
    };
    const blocs = [elt('p', 'resume', _t("« {0} » ne recevra plus de vidéos. Choisis où va chacune de ses {1} fiche(s) : une autre catégorie, ou les fiches écartées (00_BOITE_DEPOT › 05_FICHES_ECARTEES, d’où tu peux les reprendre). Rien n’est supprimé. Les vidéos qui ne rentrent dans aucun de tes sujets seront ensuite mises de côté, sans fiche.", libelle, d.fiches.length))];
    const tout = elt('label', 'curseur');
    const selTout = document.createElement('select'); options(selTout, '');
    tout.append(elt('span', '', _t('Tout envoyer vers')), selTout);
    blocs.push(tout);
    const liste = elt('div', 'liste-retrait');
    const sels = [];
    d.fiches.forEach((f) => {
      const ligne = elt('div', 'ligne-retrait');
      const t = elt('div', 'texte');
      t.append(elt('b', '', f.titre), elt('span', 'petit-texte', court(f.resume, 120)));
      const sel = document.createElement('select'); options(sel, ''); sel.dataset.chemin = f.chemin;
      sels.push(sel);
      ligne.append(t, sel);
      liste.appendChild(ligne);
    });
    selTout.addEventListener('change', () => sels.forEach((x) => { x.value = selTout.value; }));
    blocs.push(liste);
    const lb = elt('div', 'ligne-boutons fin');
    const go = elt('button', 'bouton principal rouge', _t("Retirer « {0} »", libelle));
    go.addEventListener('click', async () => {
      go.disabled = true;
      const destinations = Object.fromEntries(sels.map((x) => [x.dataset.chemin, x.value]));
      try {
        const r = await envoyer('/api/categories/retirer', { categorie: cat, destinations });
        toast(_t("« {0} » retirée : {1} fiche(s) déplacée(s).", libelle, Object.keys(r.deplacees).length), VERT, true);
        fermerFenetre(); S().rafraichir();
      } catch (e) { go.disabled = false; toast(e.message, ROUGE); }
    });
    lb.appendChild(go);
    blocs.push(lb);
    ouvrirFenetre(_t("Retirer une catégorie : {0}", libelle), blocs, true);
  }
  window.addEventListener('s2b-travail', (ev) => {
    const e = ev.detail;
    if (e.genre !== 'sous_categories') return;
    if (e.fini) toast(e.erreur ? _t("Sous-catégories : {0}", e.erreur) : _t('Proposition de sous-catégories prête : à valider.'), e.erreur ? ORANGE : VERT, true);
    if (sousVue === e.categorie && !$('#fenetre').hidden && $('#fenetre-titre').textContent.startsWith(_t('Sous-catégories'))) {
      clearTimeout(window.__majSous); window.__majSous = setTimeout(() => fenetreSousCategories(e.categorie), e.fini ? 50 : 400);
    }
  });

  // ================================================================ mes projets de code (TASK-019)
  const ETATS_PROJET = { propre: [_t('à jour'), VERT], modifs: [_t('changements pas sauvegardés'), ORANGE], a_pousser: [_t('commits à envoyer'), '#40c4ff'], sommeil: ['en sommeil', '#8b93ad'] };
  let filtreProjets = 'actifs';
  let rechercheProjets = '';
  let ghAbsents = null;
  function ilYa(sec) {
    if (!sec) return _t('jamais');
    const j = (Date.now() / 1000 - sec) / 86400;
    if (j < 1 / 24) return _t('il y a quelques minutes');
    if (j < 1) return _t("il y a {0} h", Math.round(j * 24));
    if (j < 30) return _t("il y a {0} j", Math.round(j));
    if (j < 365) return _t("il y a {0} mois", Math.round(j / 30));
    return _t("il y a {0} an(s)", Math.round(j / 365));
  }
  async function fenetreProjets(rafraichir = false, focusRecherche = false) {
    let d;
    try { d = await lire(`/api/projets${rafraichir ? '?rafraichir=1' : ''}`); } catch (e) { toast(e.message, ROUGE); return; }
    const tous = d.projets;
    const actifs = tous.filter((p) => !p.masque && p.etat !== 'sommeil');
    const groupes = {
      actifs: [_t('Actifs'), actifs],
      modifs: [_t('À sauvegarder'), tous.filter((p) => !p.masque && (p.etat === 'modifs' || p.etat === 'a_pousser'))],
      sommeil: [_t('En sommeil'), tous.filter((p) => !p.masque && p.etat === 'sommeil')],
      tous: [_t('Tous'), tous.filter((p) => !p.masque)],
      masques: [_t('Masqués'), tous.filter((p) => p.masque)],
      github: [_t('Pas sur ce PC'), null],
    };
    const blocs = [];
    const haut = elt('div', 'ligne-boutons haut-projets');
    const champ = document.createElement('input');
    champ.type = 'search'; champ.className = 'champ-texte recherche-projets'; champ.placeholder = _t('Chercher un projet… (Ctrl+K de partout)');
    champ.value = rechercheProjets;
    const rafr = elt('button', 'bouton petit', _t('↻ Rafraîchir')); rafr.addEventListener('click', () => fenetreProjets(true));
    haut.append(champ, rafr);
    blocs.push(haut);
    const onglets = elt('div', 'onglets-tri');
    Object.entries(groupes).forEach(([k, [lib, liste]]) => {
      const b = elt('button', `onglet-tri${filtreProjets === k ? ' actif' : ''}`, liste ? `${lib} (${liste.length})` : `${lib}${ghAbsents ? ` (${ghAbsents.length})` : ''}`);
      b.addEventListener('click', () => { filtreProjets = k; fenetreProjets(); });
      onglets.appendChild(b);
    });
    blocs.push(onglets);
    const grille = elt('div', 'grille-projets');
    blocs.push(grille);
    const dessiner = async () => {
      const q = champ.value.trim().toLowerCase();
      rechercheProjets = champ.value;
      grille.replaceChildren();
      if (filtreProjets === 'github') {
        if (ghAbsents == null) {
          grille.appendChild(elt('p', 'vide-liste', _t('Chargement de la liste depuis GitHub…')));
          try {
            const g = await lire('/api/projets/github');
            if (!g.ok) { grille.replaceChildren(elt('p', 'resultat-test ko', g.message)); return; }
            ghAbsents = g.absents;
          } catch (e) { grille.replaceChildren(elt('p', 'resultat-test ko', e.message)); return; }
          return fenetreProjets();
        }
        const liste = ghAbsents.filter((a) => !q || a.nom.toLowerCase().includes(q) || (a.description || '').toLowerCase().includes(q));
        if (!liste.length) grille.appendChild(elt('p', 'vide-liste', _t('Tous tes dépôts GitHub sont déjà sur ce PC.')));
        liste.forEach((a) => grille.appendChild(carteAbsent(a)));
        return;
      }
      const liste = groupes[filtreProjets][1].filter((p) => !q || p.nom.toLowerCase().includes(q) || (p.description || '').toLowerCase().includes(q));
      if (!liste.length) grille.appendChild(elt('p', 'vide-liste', tous.length ? _t('Aucun projet ici.') : _t('Aucun projet Git trouvé dans les dossiers surveillés (en bas).')));
      liste.forEach((p) => grille.appendChild(carteProjet(p, d)));
    };
    champ.addEventListener('input', dessiner);
    champ.addEventListener('keydown', (e) => {
      if (e.key !== 'Enter') return;
      const premiere = grille.querySelector('.carte-projet');
      if (premiere) premiere.querySelector('.ouvrir-principal')?.click();
    });
    // dossiers surveillés
    const pied = elt('div', 'pied-projets');
    pied.appendChild(elt('span', 'petit-texte', _t('Dossiers surveillés : ')));
    d.racines.forEach((r) => {
      const puce = elt('span', 'etiquette', r.split(/[\\/]/).slice(-2).join('\\'));
      puce.title = r;
      if (d.racines.length > 1) {
        const x = elt('button', 'mini-x', '×'); x.title = _t('Ne plus surveiller ce dossier');
        x.addEventListener('click', async () => { await envoyer('/api/projets/racine_retirer', { chemin: r }); fenetreProjets(true); });
        puce.appendChild(x);
      }
      pied.appendChild(puce);
    });
    const ajout = elt('button', 'bouton petit', _t('+ Ajouter un dossier'));
    ajout.addEventListener('click', async () => {
      try {
        const r = await envoyer('/api/projets/parcourir');
        if (r.chemin) { await envoyer('/api/projets/racine_ajouter', { chemin: r.chemin }); fenetreProjets(true); }
      } catch (e) { toast(e.message, ROUGE); }
    });
    pied.appendChild(ajout);
    blocs.push(pied);
    ouvrirFenetre(_t('Mes projets'), blocs, true);
    dessiner();
    if (focusRecherche) setTimeout(() => champ.focus(), 50);
  }
  function carteProjet(p, d) {
    const c = elt('div', `carte-projet etat-${p.etat}`);
    const tete = elt('div', 'tete-projet');
    tete.appendChild(elt('b', 'nom-projet', p.nom));
    const e = ETATS_PROJET[p.etat] || ETATS_PROJET.propre;
    const statut = p.etat !== 'modifs' ? e[0] : p.changements === 1
      ? _t('{0} changement', p.changements) : _t('{0} changements', p.changements);
    const et = elt('span', 'etat-projet', statut); et.style.setProperty('--teinte', e[1]);
    tete.appendChild(et);
    c.appendChild(tete);
    const meta = [p.branche && `⎇ ${p.branche}`, ilYa(p.dernier_commit), p.methode ? _t('méthode ✓') : ''].filter(Boolean).join(' · ');
    c.appendChild(elt('div', 'petit-texte', meta));
    if (p.description) c.appendChild(elt('p', 'desc-projet', p.description));
    if (p.prochaine_action) {
      const pa = elt('div', 'prochaine-projet');
      pa.append(elt('span', 'etiquette-prochaine', _t('Prochaine action')), document.createTextNode(` ${court(p.prochaine_action, 160)}`));
      c.appendChild(pa);
    }
    if (p.erreur) c.appendChild(elt('p', 'petit-texte resultat-test ko', p.erreur));
    const actions = elt('div', 'actions-projet');
    const agents = d.agents || [];
    const prefere = agents.find((a) => a.id === p.dernier_agent) || agents[0];
    agents.slice(0, 3).forEach((a) => {
      const b = elt('button', `bouton petit${a === prefere ? ' principal ouvrir-principal' : ''}`, a.nom);
      b.title = a === prefere ? _t("Ouvrir {0} dans ce projet (Entrée)", a.nom) : _t("Ouvrir {0} dans ce projet", a.nom);
      b.addEventListener('click', () => ouvrirAgentProjet(p, a));
      actions.appendChild(b);
    });
    const dos = elt('button', 'bouton petit', _t('Dossier'));
    dos.addEventListener('click', () => envoyer('/api/projets/dossier', { chemin: p.chemin }).catch((er) => toast(er.message, ROUGE)));
    actions.appendChild(dos);
    if (d.vscode) {
      const vs = elt('button', 'bouton petit', _t('VS Code'));
      vs.addEventListener('click', () => envoyer('/api/projets/vscode', { chemin: p.chemin }).catch((er) => toast(er.message, ROUGE)));
      actions.appendChild(vs);
    }
    const plus = document.createElement('details'); plus.className = 'plus-projet';
    plus.appendChild(elt('summary', 'bouton petit', '⋯'));
    const menu = elt('div', 'menu-projet');
    const item = (lib, fn) => { const b = elt('button', 'bouton petit', lib); b.addEventListener('click', () => { plus.open = false; fn(); }); menu.appendChild(b); };
    if (p.github) item(_t('Voir sur GitHub ↗'), () => envoyer('/api/projets/github_web', { chemin: p.chemin }).catch((er) => toast(er.message, ROUGE)));
    if (p.github) item(_t('Vérifier GitHub (fetch)'), async () => {
      try { const r = await envoyer('/api/projets/verifier', { chemin: p.chemin }); toast(r.en_retard ? _t("{0} : {1} commit(s) sur GitHub pas encore ici", r.nom, r.en_retard) : _t("{0} : à jour avec GitHub", r.nom), r.en_retard ? ORANGE : VERT, true); fenetreProjets(); } catch (er) { toast(er.message, ROUGE, true); }
    });
    if (info.pret) item(_t('Relier ce cerveau (chercher dans ses documents)'), async () => {
      try { await envoyer('/api/projets/lobe', { chemin: p.chemin }); toast(_t("{0} relié au cerveau (lecture seule)", p.nom), VERT); S().rafraichir(); } catch (er) { toast(er.message, ROUGE); }
    });
    item(p.masque ? _t('Ne plus masquer') : _t('Masquer (copie, sauvegarde…)'), async () => { await envoyer('/api/projets/masquer', { chemin: p.chemin, masque: !p.masque }); fenetreProjets(); });
    plus.appendChild(menu);
    actions.appendChild(plus);
    c.appendChild(actions);
    return c;
  }
  function carteAbsent(a) {
    const c = elt('div', 'carte-projet absent');
    const tete = elt('div', 'tete-projet');
    tete.append(elt('b', 'nom-projet', a.nom), elt('span', 'etat-projet', a.prive ? _t('privé') : 'public'));
    c.appendChild(tete);
    c.appendChild(elt('div', 'petit-texte', _t("GitHub · pas sur ce PC{0}", a.archive ? _t(' · archivé') : '')));
    if (a.description) c.appendChild(elt('p', 'desc-projet', a.description));
    const actions = elt('div', 'actions-projet');
    const b = elt('button', 'bouton petit principal', _t('Cloner dans mes projets'));
    b.addEventListener('click', async () => {
      b.disabled = true; b.textContent = _t('Clonage…');
      try { const r = await envoyer('/api/projets/cloner', { depot: a.depot }); toast(_t("{0} cloné dans {1}", a.nom, r.chemin), VERT, true); ghAbsents = null; filtreProjets = 'actifs'; fenetreProjets(true); } catch (e) { b.disabled = false; b.textContent = _t('Cloner dans mes projets'); toast(e.message, ROUGE, true); }
    });
    actions.appendChild(b);
    c.appendChild(actions);
    return c;
  }
  async function ouvrirAgentProjet(p, a) {
    try {
      const r = await envoyer('/api/projets/agent', { chemin: p.chemin, agent: a.id });
      if (r.copier) { S().copierTexte(r.copier); toast(_t("{0} ouvert. Phrase copiée : colle-la avec Ctrl+V.", a.nom), VERT, true); }
      else toast(_t("{0} s’ouvre dans {1}{2}", a.nom, p.nom, projetConsigne(p, a) ? _t(" avec « {0} »", projetConsigne(p, a)) : ''), VERT);
    } catch (e) { toast(e.message, ROUGE, true); }
  }
  const projetConsigne = (p, a) => (a.id === 'claude' && p.debut_claude ? '/debut-session' : a.id === 'codex' && p.debut_codex ? '$debut-session' : '');
  $('#btn-projets').addEventListener('click', () => fenetreProjets());
  addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && (e.key === 'k' || e.key === 'K')) { e.preventDefault(); fenetreProjets(false, true); }
  });

  // glisser-déposer n'importe où sur la page
  let profondeur = 0;
  const avecFichiers = (e) => e.dataTransfer && [...e.dataTransfer.types].includes('Files');
  // Apprendre ouvert : pas de grand voile, c'est le rectangle des liens qui attend le dépôt.
  const apprendreOuvert = () => $('#panneau-apprendre').classList.contains('ouvert');
  const champDepot = $('#champ-depot');
  const finGlisser = () => { profondeur = 0; $('#zone-depot').hidden = true; document.body.classList.remove('glisse-fichier'); champDepot.classList.remove('survol'); };
  addEventListener('dragenter', (e) => {
    if (!avecFichiers(e) || !info.pret) return;
    profondeur++;
    if (apprendreOuvert() && !fenetreDepot) document.body.classList.add('glisse-fichier');
    else $('#zone-depot').hidden = false;
  });
  addEventListener('dragleave', () => { profondeur = Math.max(0, profondeur - 1); if (!profondeur) finGlisser(); });
  addEventListener('dragover', (e) => { if (avecFichiers(e)) e.preventDefault(); });
  champDepot.addEventListener('dragover', (e) => { if (avecFichiers(e)) { e.preventDefault(); champDepot.classList.add('survol'); } });
  champDepot.addEventListener('dragleave', (e) => { if (!champDepot.contains(e.relatedTarget)) champDepot.classList.remove('survol'); });
  addEventListener('drop', (e) => {
    if (!avecFichiers(e)) return;
    e.preventDefault();
    const dansRectangle = champDepot.contains(e.target);
    finGlisser();
    if (!info.pret) return;
    if (apprendreOuvert() && !(fenetreDepot && !$('#fenetre').hidden)) {
      if (!dansRectangle) { toast(_t('Glisse tes fichiers dans le rectangle des liens.'), ORANGE); return; }
      envoyerFichiers([...e.dataTransfer.files]);
      return;
    }
    const v = S().vue();
    if (fenetreDepot && !$('#fenetre').hidden) { deposerFichiers([...e.dataTransfer.files]); return; }
    if (v && v !== 'tout' && v !== 'videos') {
      const fichiers = [...e.dataTransfer.files];
      fenetreDeposer(v).then(() => { if (fenetreDepot && fenetreDepot.info.choix.depot_autorise && fenetreDepot.info.choix.depot != null) deposerFichiers(fichiers); });
      return;
    }
    S().basculerPanneau('panneau-apprendre', true);
    envoyerFichiers([...e.dataTransfer.files]);
  });

  // ================================================================ réglages
  const TRANSCRIPTION = [['tiny', _t('Très rapide, peu précise')], ['base', _t('Rapide')], ['small', _t('Bon compromis (conseillé)')],
    ['medium', _t('Précise, plus lente')], ['large-v3', _t('Très précise, lente (carte graphique conseillée)')], ['turbo', _t('Précise et rapide (carte graphique)')]];
  // Un réglage refusé revient à sa valeur enregistrée, et l'erreur reste écrite à côté (TASK-135) : avant, la case restait
  // comme on l'avait laissée alors que rien n'était changé.
  const enregistre = new WeakMap(); let reglageTouche = null;
  const retenir = (c) => enregistre.set(c, c.type === 'checkbox' || c.type === 'radio' ? c.checked : c.value);
  const remettre = (c) => { if (!enregistre.has(c)) return; if (c.type === 'checkbox' || c.type === 'radio') c.checked = enregistre.get(c); else c.value = enregistre.get(c); };
  function erreurReglage(c, texte) {
    const l = c.closest('label') || c; let m = l.nextElementSibling;
    if (!m || !m.classList.contains('erreur-reglage')) { if (!texte) return; m = elt('p', 'resultat-test ko erreur-reglage'); m.setAttribute('role', 'alert'); l.after(m); }
    if (texte) m.textContent = texte; else m.remove();
  }
  $('#reglages-contenu').addEventListener('change', (e) => { reglageTouche = e.target; }, true);
  async function chargerReglages() {
    const z = $('#reglages-contenu');
    if (window.S2BAppareils && window.S2BAppareils.distant) { window.S2BAppareils.reglagesTelephone(z); return; }  // ceux du téléphone
    let r;
    try { r = await lire('/api/reglages'); } catch (e) { z.replaceChildren(elt('p', 'resultat-test ko', e.message)); return; }
    const sauver = async (cle, valeur) => {
      const c = reglageTouche; reglageTouche = null;  // la commande qu'on vient de changer
      try { await envoyer('/api/reglages', { [cle]: valeur }); r.valeurs[cle] = valeur; if (c) { retenir(c); erreurReglage(c, ''); } toast(_t('Enregistré'), VERT); return true; }
      catch (e) {
        if (c) { remettre(c); erreurReglage(c, _t('Pas enregistré : {0}. Le réglage d’avant est toujours en place.', e.message)); }
        toast(_t("Impossible : {0}", e.message), ROUGE); return false;
      }
    };
    const section = (titre, texte) => { const s = elt('section', 'reglage'); s.appendChild(elt('h2', 'sous-titre', titre)); if (texte) s.appendChild(elt('p', 'petit-texte', texte)); return s; };

    // Langue (réglage de l'usager, pas du cerveau) : les deux noms sont toujours écrits dans leur langue
    const sLangue = section('Language · Langue', null);
    const selLangue = document.createElement('select'); selLangue.className = 'champ-texte'; selLangue.setAttribute('aria-label', 'Language · Langue');
    const LG = window.S2B_LANGUE || { choix: 'auto', systeme: 'en' };
    [['auto', `${_t('Automatique (langue du système)')} — ${LG.systeme === 'fr' ? 'Français' : 'English'}`], ['en', 'English'], ['fr', 'Français']]
      .forEach(([v, lib]) => selLangue.appendChild(new Option(lib, v)));
    selLangue.value = LG.choix || 'auto';
    selLangue.addEventListener('change', async () => {
      try { await envoyer('/api/langue', { choix: selLangue.value }); if (window.S2BOuverture) window.S2BOuverture.sauterProchaine(); location.reload(); }
      catch (e) { toast(_t("Impossible : {0}", e.message), ROUGE); }
    });
    sLangue.appendChild(selLangue);

    // Cerveau
    const sCerveau = section(_t('Cerveau'), null);
    sCerveau.appendChild(elt('code', 'chemin', r.chemin));
    const changer = elt('button', 'bouton petit', _t('Changer de dossier…'));
    const autre = document.createElement('input');
    autre.type = 'text'; autre.className = 'champ-texte'; autre.value = r.chemin; autre.spellcheck = false; autre.hidden = true;
    const utiliser = elt('button', 'bouton petit vert', _t('Utiliser ce dossier')); utiliser.hidden = true;
    const basculer = async (chemin) => {
      try { await envoyer('/api/cerveau', { chemin }); toast(_t('Cerveau changé : rechargement…'), VERT); if (window.S2BOuverture) window.S2BOuverture.sauterProchaine(); setTimeout(() => location.reload(), 900); }
      catch (e) { toast(e.message, ROUGE); }
    };
    changer.addEventListener('click', async () => {
      try { const d = await envoyer('/api/cerveau/parcourir'); if (d.chemin) basculer(d.chemin); }
      catch { autre.hidden = false; utiliser.hidden = false; autre.focus(); }  // pas de fenêtre de choix : on tape le chemin
    });
    utiliser.addEventListener('click', () => basculer(autre.value));
    sCerveau.appendChild(elt('div', 'ligne-boutons')); sCerveau.lastChild.append(changer, autre, utiliser);

    const sMoteur = section(_t('Moteur IA'), _t('L’IA qui regarde chaque vidéo et écrit la fiche.'));
    sMoteur.appendChild(blocMoteurs(r));
    const sVitesse = section(_t('Vitesse et secours'), _t('Plusieurs moteurs en même temps, secours quand un abonnement atteint sa limite, et niveau de réflexion de l’IA.'));
    sVitesse.append(blocParallele(r, sauver), blocReleve(r, sauver), blocForce(r, sauver));

    const sSous = section(_t('Sous-catégories'), _t('Ranger une grosse catégorie en sous-catégories (l’IA propose, tu décides; aucun fichier déplacé). Aussi accessible en cliquant sur une région du cerveau, puis « Sous-catégories ».'));
    try {
      const ds = await lire('/api/sous_categories');
      const liste = elt('div', 'liste-sous');
      ds.categories.forEach((c) => {
        const ligne = elt('div', 'ligne-sous');
        const nbSous = Object.keys(c.sous).length;
        ligne.append(elt('b', '', c.libelle), elt('span', 'petit-texte', _t("{0} fiche(s){1}{2}", c.fiches, nbSous ? _t(" · {0} sous-catégorie(s)", nbSous) : '', c.proposition ? _t(' · proposition à voir') : '')));
        const b = elt('button', 'bouton petit', c.proposition ? _t('Voir la proposition') : _t('Ranger…'));
        b.disabled = !c.rangeable && !nbSous;
        b.addEventListener('click', () => fenetreSousCategories(c.nom));
        const ret = elt('button', 'bouton petit rouge', _t('Retirer…'));
        ret.title = _t('Retirer cette catégorie : ses fiches vont dans une autre catégorie ou dans les fiches écartées (rien n’est supprimé)');
        ret.addEventListener('click', () => fenetreRetirerCategorie(c.nom, c.libelle));
        ligne.append(b, ret);
        liste.appendChild(ligne);
      });
      sSous.appendChild(liste);
    } catch { /* rien */ }

    const sTrans = section(_t('Transcription de la voix'), _t('Plus précis = plus lent. Sans carte graphique NVIDIA, reste sur « small » ou moins.'));
    const choixT = document.createElement('select');
    TRANSCRIPTION.forEach(([v, t]) => { const o = new Option(`${v} — ${t}`, v); choixT.appendChild(o); });
    choixT.value = r.valeurs['transcription.modele_whisper']; choixT.setAttribute('aria-label', _t('Transcription de la voix'));
    choixT.addEventListener('change', () => sauver('transcription.modele_whisper', choixT.value));
    sTrans.appendChild(choixT);

    const sFiches = section(_t('Fiches'), null);
    const region = document.createElement('input');
    region.type = 'text'; region.value = r.valeurs['general.region'] || ''; region.className = 'champ-texte';
    region.addEventListener('change', () => sauver('general.region', region.value));
    const lblR = elt('label', 'etiquette-champ', _t('Région (unités, prix, lois) : ')); lblR.appendChild(region);
    const auto = document.createElement('input'); auto.type = 'checkbox'; auto.checked = !!r.valeurs['general.creer_categories'];
    auto.addEventListener('change', () => sauver('general.creer_categories', auto.checked));
    const lblA = elt('label', 'case'); lblA.append(auto, document.createTextNode(_t(' L’IA peut créer une nouvelle catégorie quand aucune ne convient')));
    const supp = document.createElement('input'); supp.type = 'checkbox'; supp.checked = !!r.valeurs['video.supprimer_videos_deposees'];
    supp.addEventListener('change', () => sauver('video.supprimer_videos_deposees', supp.checked));
    const lblS = elt('label', 'case'); lblS.append(supp, document.createTextNode(_t(' Supprimer mes vidéos déposées une fois apprises (sinon : rangées dans 03_VIDEOS_TRAITEES)')));
    sFiches.append(lblR, lblA, lblS);

    // Doublons
    const sDoub = section(_t('Doublons'), _t('Avant d\u2019ajouter une fiche, le cerveau vérifie s\u2019il détient déjà la même information. Rien de nouveau : pas de nouvelle fiche (la vidéo est notée comme source). Du nouveau : les deux fiches sont gardées et reliées. Plus complète : l\u2019ancienne est archivée, jamais supprimée.'));
    const verif = document.createElement('input'); verif.type = 'checkbox'; verif.checked = r.valeurs['doublons.verifier'] !== false;
    verif.addEventListener('change', () => sauver('doublons.verifier', verif.checked));
    const lblV = elt('label', 'case'); lblV.append(verif, document.createTextNode(_t(' Vérifier les doublons avant d\u2019ajouter une fiche')));
    const zoneDoub = elt('div');
    const chercherD = elt('button', 'bouton petit', _t('Chercher les doublons déjà dans mon cerveau'));
    chercherD.addEventListener('click', () => afficherDoublons(zoneDoub));
    sDoub.append(lblV, elt('div', 'ligne-boutons'), zoneDoub);
    sDoub.querySelector('.ligne-boutons').appendChild(chercherD);

    // Boîte à outils IA
    const sBoite = section(_t('Boîte à outils IA'), _t('Tirer des vidéos les prompts, skills, plugins, modes et serveurs MCP, rangés « à essayer ». Rien n\u2019est jamais installé ni exécuté : c\u2019est toi qui adoptes.'));
    const actB = document.createElement('input'); actB.type = 'checkbox'; actB.checked = r.valeurs['boite.active'] !== false;
    actB.addEventListener('change', () => sauver('boite.active', actB.checked));
    const lblB = elt('label', 'case'); lblB.append(actB, document.createTextNode(_t(' Remplir la boîte à outils avec les vidéos')));
    const fr = document.createElement('input'); fr.type = 'number'; fr.min = '0'; fr.max = '60'; fr.className = 'champ-texte court';
    fr.value = r.valeurs['boite.fraicheur_mois'] ?? 6;
    fr.addEventListener('change', () => sauver('boite.fraicheur_mois', parseInt(fr.value, 10) || 0));
    const lblF = elt('label', 'etiquette-champ', _t('Rappeler de revérifier un élément adopté après (mois, 0 = jamais)')); lblF.appendChild(fr);
    const res = document.createElement('input'); res.type = 'checkbox'; res.checked = r.valeurs['boite.reseau'] === true;
    res.addEventListener('change', () => sauver('boite.reseau', res.checked));
    const lblRes = elt('label', 'case'); lblRes.append(res, document.createTextNode(_t(' Permettre d\u2019aller chercher la source complète sur Internet (seulement quand je clique, liens cités par la vidéo)')));
    sBoite.append(lblB, lblF, lblRes);

    // Tri rapide
    const sTri = section(_t('Tri rapide des grosses listes'), _t('Avant d\u2019apprendre une grosse liste, l\u2019IA lit seulement le titre de chaque vidéo et propose : garder, à revoir, écarter. Tu décides à la fin; rien n\u2019est effacé.'));
    const seuil = document.createElement('input'); seuil.type = 'number'; seuil.min = '0'; seuil.max = '100000'; seuil.className = 'champ-texte court';
    seuil.value = r.valeurs['tri.seuil'] ?? 20;
    seuil.addEventListener('change', () => sauver('tri.seuil', parseInt(seuil.value, 10) || 0));
    const lblSeuil = elt('label', 'etiquette-champ', _t('Trier d\u2019abord à partir de combien de liens (0 = jamais)')); lblSeuil.appendChild(seuil);
    sTri.appendChild(lblSeuil);
    let critDefaut = {};
    try { critDefaut = (await lire('/api/tri')).criteres || {}; } catch { /* rien */ }
    for (const [cle, lib] of [['garder', _t('Sujets à garder')], ['ecarter', _t('Sujets à écarter')]]) {
      const ta = document.createElement('textarea'); ta.rows = 2; ta.className = 'champ-texte'; ta.maxLength = 600;
      ta.value = r.valeurs[`tri.${cle}`] || ''; ta.placeholder = _t("Par défaut : {0}", critDefaut[cle] || '');
      ta.addEventListener('change', () => sauver(`tri.${cle}`, ta.value.trim()));
      const l = elt('label', 'etiquette-champ', _t("{0} (en mots simples; vide = par défaut)", lib)); l.appendChild(ta);
      sTri.appendChild(l);
    }

    const sCookies = section(_t('Vidéos privées ou avec restriction d\u2019âge'),
      _t('Certaines vidéos exigent d’être connecté. Le cerveau utilise alors tes « cookies » : la clé de ta session, comme si tu étais connecté.'));
    const etapes = elt('ol', 'etapes-illustrees');
    [['1', _t('Ouvre Facebook (ou Instagram) dans ton navigateur et connecte-toi.')],
      ['2', _t('Exporte tes cookies au format « cookies.txt » (Netscape) avec un outil de confiance.')],
      ['3', _t('Dépose ce fichier ici. Il reste sur cet ordinateur, rangé hors du cerveau, et n’est jamais affiché.')]]
      .forEach(([ic, t]) => { const li = elt('li'); li.append(elt('span', 'icone-etape', ic), elt('span', '', t)); etapes.appendChild(li); });
    const statut = elt('p', `resultat-test ${r.cookies ? 'ok' : ''}`, r.cookies ? _t('✓ Cookies enregistrés') : _t('Aucun fichier de cookies.'));
    const fichier = document.createElement('input'); fichier.type = 'file'; fichier.accept = '.txt'; fichier.hidden = true; fichier.id = 'fichier-cookies';
    const lbl = elt('label', 'bouton petit', _t('Choisir le fichier cookies.txt…')); lbl.htmlFor = 'fichier-cookies';
    fichier.addEventListener('change', async () => {
      const f = fichier.files[0]; if (!f) return;
      try { await envoyer('/api/reglages/cookies', undefined, f); statut.className = 'resultat-test ok'; statut.textContent = _t('✓ Cookies enregistrés'); retirer.hidden = false; toast(_t('Cookies enregistrés. Réessaie tes vidéos en échec.'), VERT); }
      catch (e) { statut.className = 'resultat-test ko'; statut.textContent = `✗ ${e.message}`; }
      fichier.value = '';
    });
    const retirer = elt('button', 'bouton petit rouge', _t('Ne plus utiliser ces cookies'));
    retirer.hidden = !r.cookies;
    retirer.addEventListener('click', async () => { if (!await sauver('video.cookies_fichier', '')) return; statut.className = 'resultat-test'; statut.textContent = _t('Aucun fichier de cookies.'); retirer.hidden = true; });
    const nav = document.createElement('select');
    [['', _t('Pas de navigateur (fichier seulement)')], ['firefox', _t('Firefox (conseillé sous Windows)')], ['chrome', 'Chrome'], ['edge', 'Edge'], ['brave', 'Brave']]
      .forEach(([v, t]) => nav.appendChild(new Option(t, v)));
    nav.value = r.valeurs['video.cookies_navigateur'] || '';
    nav.addEventListener('change', () => sauver('video.cookies_navigateur', nav.value));
    const lblN = elt('label', 'etiquette-champ', _t('Ou lire les cookies directement du navigateur : ')); lblN.appendChild(nav);
    sCookies.append(etapes, elt('div', 'ligne-boutons'), statut, lblN);
    sCookies.querySelector('.ligne-boutons').append(lbl, fichier, retirer);

    const sAide = section(_t('Aide'), null);
    if (info.windows) sAide.appendChild(elt('p', 'petit-texte', _t('Dicter au lieu de taper : Windows + H, dans n’importe quel champ.')));
    sAide.appendChild(elt('p', 'petit-texte', `reelcortex ${info.version || ''}`));

    const sLobes = sectionLobes();
    sLobes.querySelector('div').id = 'reglages-lobes';
    const aide = elt('button', 'bouton petit', _t('Ouvrir l\u2019aide'));
    aide.addEventListener('click', () => S().basculerPanneau('panneau-aide', true));
    const bj = elt('button', 'bouton petit', _t('Journal de l’application'));
    bj.title = _t('Voir les erreurs, les copier, ou demander à Claude ou Codex ce qui se passe');
    bj.addEventListener('click', fenetreJournal);
    sAide.append(aide, bj);
    // quatre onglets au lieu d'une longue page : on ne voit qu'un groupe de réglages à la fois
    const ONGLETS = [['essentiel', _t('Essentiel'), [sLangue, sCerveau, ...(info.windows ? [sectionDemarrage()] : []), ...(['127.0.0.1', 'localhost'].includes(location.hostname) ? [sectionQuitter()] : []), sectionSens(), sectionSauvegarde(), sMoteur, sTrans, sFiches]],
      ['apprendre', _t('Apprentissage'), [sectionAutodidacte(section), sVitesse, sDoub, sTri, sBoite]],
      ['cerveaux', _t('Cerveaux'), [sLobes, sSous]],
      ['avance', _t('Avancé'), [sCookies, sAide]]];
    if (window.S2BAppareils) ONGLETS.splice(3, 0, ['appareils', _t('Appareils'), [window.S2BAppareils.section()]]);  // TASK-030
    if (window.S2BPartageIA) ONGLETS.splice(ONGLETS.length - 1, 0, ['ia', _t('IA'), [window.S2BPartageIA.section()]]);  // TASK-108
    let actif = 'essentiel';
    try { actif = localStorage.getItem('s2b-reglages-onglet') || actif; } catch { /* */ }
    if (!ONGLETS.some(([id]) => id === actif)) actif = 'essentiel';
    const barreOnglets = elt('nav', 'onglets-reglages');
    const montrer = (id) => {
      actif = id;
      try { localStorage.setItem('s2b-reglages-onglet', id); } catch { /* */ }
      barreOnglets.querySelectorAll('button').forEach((b) => b.classList.toggle('actif', b.dataset.onglet === id));
      z.querySelectorAll('section.reglage').forEach((sec) => { sec.hidden = sec.dataset.onglet !== id; });
    };
    ONGLETS.forEach(([id, nom, secs]) => {
      const b = elt('button', 'puce-onglet', nom); b.dataset.onglet = id; b.type = 'button';
      b.addEventListener('click', () => montrer(id)); barreOnglets.appendChild(b);
      secs.forEach((sec) => { sec.dataset.onglet = id; });
    });
    z.replaceChildren(barreOnglets, ...ONGLETS.flatMap(([, , secs]) => secs));
    simplifierReglages(z); montrer(actif);
    z.querySelectorAll('input, select, textarea').forEach(retenir);
    const ajouter = (sec) => { sec.dataset.onglet = 'cerveaux'; if (sSous.parentNode === z) z.insertBefore(sec, sSous); else z.appendChild(sec);  // panneau redessiné entre-temps
      simplifierReglages(sec); montrer(actif); };
    sectionAgents().then(ajouter);
    sectionModelesReflexes().then(ajouter);
  }
  // ================================================================ démarrer avec Windows (TASK-119)
  function sectionDemarrage() {
    const s = elt('section', 'reglage'); s.id = 'reglage-demarrage';
    const l = elt('label', 'case'), c = document.createElement('input'); c.type = 'checkbox'; c.disabled = true;
    l.append(c, elt('span', '', _t('Démarrer ReelCortex avec Windows')));
    const mot = elt('p', 'resultat-test'); mot.setAttribute('role', 'status');
    s.append(elt('h2', 'sous-titre', _t('Démarrage')), l,
      elt('p', 'petit-texte', _t('En silence, à l’ouverture de ta session : aucune page ne s’ouvre. Ton téléphone peut le joindre dès que l’ordinateur est allumé.')), mot);
    const montrer = (e) => {
      c.checked = e.actif && !e.autre_copie; c.disabled = false;
      mot.textContent = e.eteint_windows ? _t('Éteint dans Windows : rallume « ReelCortex » dans Paramètres › Applications › Démarrage.')
        : e.autre_copie ? _t('Une autre copie de ReelCortex démarre avec Windows. Coche pour que ce soit celle-ci.') : '';
    };
    lire('/api/demarrage').then(montrer).catch(() => { s.hidden = true; });
    c.addEventListener('change', async () => {
      c.disabled = true;
      try { montrer(await envoyer('/api/demarrage', { actif: c.checked })); toast(c.checked ? _t('ReelCortex démarrera avec Windows') : _t('ReelCortex ne démarrera plus avec Windows'), VERT); }
      catch (e) { c.checked = !c.checked; c.disabled = false; toast(_t('Impossible : {0}', e.message), ROUGE); }
    });
    return s;
  }

  // ================================================================ fermer ReelCortex (TASK-132) : il n'a plus de fenêtre à lui
  function sectionQuitter() {
    const s = elt('section', 'reglage'); s.id = 'reglage-quitter';
    const b = elt('button', 'bouton petit', _t('Fermer ReelCortex')); b.type = 'button';
    s.append(elt('h2', 'sous-titre', _t('Fermeture')),
      elt('p', 'petit-texte', _t('Fermer l’onglet du navigateur ne l’arrête pas : il reste prêt, et ton téléphone peut encore le joindre. Ce bouton l’arrête pour de bon.')), b);
    b.addEventListener('click', async () => {
      if (!await window.S2BQuestion.confirmer(_t('Fermer ReelCortex ? Une lecture en cours s’arrête et reprendra à la prochaine ouverture. Ton téléphone ne pourra plus le joindre.'), { oui: _t('Fermer ReelCortex') })) return;
      b.disabled = true;
      try { await envoyer('/api/quitter', {}); }
      catch (e) { b.disabled = false; toast(_t('Impossible : {0}', e.message), ROUGE); return; }
      const fin = elt('div', 'ecran-ferme'); fin.setAttribute('role', 'status');
      fin.append(elt('h1', '', _t('ReelCortex est fermé')), elt('p', '', _t('Tu peux fermer cet onglet. Pour le rouvrir, double-clique sur l’icône ReelCortex.')));
      document.body.replaceChildren(fin);
    });
    return s;
  }

  // ================================================================ recherche par le sens (TASK-121)
  function sectionSens() {
    const s = elt('section', 'reglage'); s.id = 'reglage-sens';
    const l = elt('label', 'case'), c = document.createElement('input'); c.type = 'checkbox'; c.disabled = true;
    l.append(c, elt('span', '', _t('Chercher aussi par le sens')));
    const mot = elt('p', 'resultat-test'); mot.setAttribute('role', 'status');
    const barre = elt('div', 'progression'), plein = elt('div'); barre.append(plein); barre.hidden = true;
    const aide = elt('p', 'petit-texte', _t('Trouve une fiche même sans le mot exact : « me préparer pour un employeur » trouve tes fiches sur l’entrevue d’embauche. Tout se passe sur cet ordinateur.'));
    s.append(elt('h2', 'sous-titre', _t('Recherche par le sens')), l, aide, barre, mot);
    let minuterie = 0;
    const montrer = (e) => {
      clearTimeout(minuterie);
      const tel = e.telechargement, lu = e.lecture, occupe = e.actif && (tel.actif || lu.actif);
      c.checked = e.actif; c.disabled = tel.actif;
      const pct = tel.actif ? tel.pct : lu.total ? Math.round((lu.fait * 100) / lu.total) : 0;
      barre.hidden = !occupe; plein.style.width = `${pct}%`;
      mot.textContent = !e.actif ? (e.modele_pret ? '' : _t('Un modèle gratuit de {0} Mo se télécharge une seule fois, quand tu coches.', e.taille_mo)) : tel.actif ? _t('Téléchargement du modèle : {0} %', tel.pct)
        : tel.erreur || lu.erreur ? _t('Échec : {0}. Décoche, puis recoche pour réessayer. La recherche par mots reste disponible.', tel.erreur || lu.erreur)
          : !e.modele_pret ? _t('Modèle absent : décoche, puis recoche pour le télécharger.')
            : lu.actif ? _t('Indexation des fiches : {0} sur {1}', lu.fait, lu.total || '…')
              : _t('Active : {0} fiches indexées', e.fiches);
      if (occupe) minuterie = setTimeout(() => { if (s.isConnected) lire('/api/sens').then(montrer).catch(() => { }); }, 1200);
    };
    lire('/api/sens').then(montrer).catch(() => { s.hidden = true; });
    c.addEventListener('change', async () => {
      c.disabled = true;
      try { montrer(await envoyer('/api/sens', { actif: c.checked })); }
      catch (e) { c.checked = !c.checked; c.disabled = false; toast(_t('Impossible : {0}', e.message), ROUGE); }
    });
    return s;
  }

  // ================================================================ sauvegarde dans un dossier de nuage (TASK-103)
  function sectionSauvegarde() {
    const s = elt('section', 'reglage bloc-sauvegarde');
    s.append(elt('h2', 'sous-titre', _t('Sauvegarde dans le nuage')),
      elt('p', 'petit-texte', _t('Une copie de ton cerveau dans un dossier synchronisé (OneDrive, Google Drive, Dropbox, iCloud Drive ou une clé USB). C’est ton service de nuage qui l’envoie sur Internet : rien ne passe par un serveur à nous. Seul ce qui a changé est recopié; rien n’est jamais effacé de la sauvegarde.')));
    const corps = elt('div', 'svg-corps');
    s.appendChild(corps);
    const poster = async (champs) => {
      try { dessiner(await envoyer('/api/sauvegarde', champs)); } catch (e) { toast(e.message, ROUGE); charger(); }
    };
    const nomFreq = { 1: _t('Toutes les heures'), 6: _t('Toutes les 6 heures'), 24: _t('Chaque jour'), 168: _t('Chaque semaine') };
    const quand = (iso) => { try { return new Date(iso).toLocaleString(); } catch { return iso; } };
    const taille = (o) => (o >= 1e9 ? _t('{0} Go', (o / 1e9).toFixed(1)) : o >= 1e6 ? _t('{0} Mo', (o / 1e6).toFixed(1)) : _t('{0} ko', Math.ceil(o / 1e3)));
    function dessiner(d) {
      corps.replaceChildren();
      // 1. le dossier
      const ligne = elt('div', 'svg-dossier');
      const chemin = document.createElement('input');
      chemin.type = 'text'; chemin.className = 'champ-texte'; chemin.spellcheck = false; chemin.value = d.dossier || '';
      chemin.placeholder = _t('Dossier de ton nuage (ex. C:\\Users\\toi\\OneDrive)');
      chemin.addEventListener('change', () => poster({ dossier: chemin.value.trim() }));
      const parcourir = elt('button', 'bouton petit', _t('Parcourir…'));
      parcourir.addEventListener('click', async () => {
        try { const r = await envoyer('/api/sauvegarde/parcourir'); if (r.chemin) poster({ dossier: r.chemin }); } catch (e) { toast(e.message, ORANGE); }
      });
      ligne.append(chemin, parcourir);
      const lbl = elt('label', 'etiquette-champ', _t('Où mettre la copie')); lbl.appendChild(ligne);
      corps.appendChild(lbl);
      if (d.suggestions && d.suggestions.length) {
        const puces = elt('div', 'svg-suggestions');
        puces.appendChild(elt('span', 'svg-trouves', _t('Trouvés sur cet ordinateur :')));
        d.suggestions.forEach((x) => {
          const b = elt('button', `puce-onglet${x.chemin === d.dossier ? ' actif' : ''}`, x.nom); b.type = 'button'; b.title = x.chemin;
          b.addEventListener('click', () => poster({ dossier: x.chemin }));
          puces.appendChild(b);
        });
        corps.appendChild(puces);
      }
      if (d.destination) corps.appendChild(elt('p', 'resultat-test svg-dest', _t('La copie va dans : {0}', d.destination)));
      if (d.copie_claire) corps.appendChild(elt('p', 'resultat-test ko svg-dest', _t('Une ancienne copie non chiffrée reste dans {0}. Elle n’est pas effacée : supprime-la toi-même si le nuage ne doit rien pouvoir lire.', d.copie_claire)));
      // 2. quand et quoi
      const auto = document.createElement('input'); auto.type = 'checkbox'; auto.checked = !!d.actif; auto.disabled = !d.dossier;
      auto.addEventListener('change', () => poster({ actif: auto.checked }));
      const lAuto = elt('label', 'case'); lAuto.append(auto, document.createTextNode(_t(' Sauvegarde automatique')));
      const freq = document.createElement('select');
      (d.frequences || [24]).forEach((h) => freq.appendChild(new Option(nomFreq[h] || `${h} h`, String(h))));
      freq.value = String(d.frequence_h); freq.disabled = !d.actif; freq.setAttribute('aria-label', _t('Fréquence de la sauvegarde'));
      freq.addEventListener('change', () => poster({ frequence_h: parseInt(freq.value, 10) }));
      const vids = document.createElement('input'); vids.type = 'checkbox'; vids.checked = !!d.videos;
      vids.addEventListener('change', () => poster({ videos: vids.checked }));
      const lVid = elt('label', 'case'); lVid.append(vids, document.createTextNode(_t(' Copier aussi les fichiers vidéo (lourds)')));
      const rangee = elt('div', 'svg-rangee'); rangee.append(lAuto, freq);
      corps.append(rangee, lVid);
      // 3. chiffrement
      const chif = document.createElement('input'); chif.type = 'checkbox'; chif.checked = !!d.chiffrer;
      const lChif = elt('label', 'case'); lChif.append(chif, document.createTextNode(_t(' Chiffrer avec un mot de passe (le nuage ne peut rien lire)')));
      corps.appendChild(lChif);
      const zoneMdp = elt('div', 'svg-mdp');
      const mdp = document.createElement('input'); mdp.type = 'password'; mdp.className = 'champ-texte'; mdp.autocomplete = 'new-password';
      mdp.placeholder = d.mot_de_passe ? _t('Changer le mot de passe (8 caractères ou plus)') : _t('Mot de passe (8 caractères ou plus)');
      const mdp2 = document.createElement('input'); mdp2.type = 'password'; mdp2.className = 'champ-texte'; mdp2.autocomplete = 'new-password';
      mdp2.placeholder = _t('Confirmer le mot de passe');
      const ok = elt('button', 'bouton petit vert', d.mot_de_passe ? _t('Changer') : _t('Chiffrer'));
      ok.addEventListener('click', () => {
        if (mdp.value.length < 8) { toast(_t('Le mot de passe doit avoir au moins 8 caractères.'), ORANGE); return; }
        if (mdp.value !== mdp2.value) { toast(_t('Les mots de passe ne correspondent pas.'), ORANGE); return; }
        poster({ mot_de_passe: mdp.value, chiffrer: true });
      });
      zoneMdp.append(mdp, mdp2, ok,
        elt('p', 'resultat-test ko svg-avert', _t('Note ce mot de passe à un endroit sûr : sans lui, la sauvegarde chiffrée ne peut pas être récupérée, même par nous.')));
      zoneMdp.hidden = !(chif.checked && !d.mot_de_passe);
      chif.addEventListener('change', () => {
        if (chif.checked && !d.mot_de_passe) { zoneMdp.hidden = false; mdp.focus(); return; }
        zoneMdp.hidden = true; poster({ chiffrer: chif.checked });
      });
      corps.appendChild(zoneMdp);
      if (d.mot_de_passe) {
        const changer = elt('button', 'bouton petit', d.chiffrer ? _t('Changer le mot de passe…') : _t('Un mot de passe est gardé sur cet ordinateur'));
        changer.type = 'button';
        changer.addEventListener('click', () => { zoneMdp.hidden = false; mdp.focus(); });
        corps.appendChild(changer);
      }
      // 4. état et bouton
      const etat = elt('p', `resultat-test svg-etat ${d.erreur ? 'ko' : d.derniere ? 'ok' : ''}`);
      if (d.erreur) etat.textContent = _t('Échec de la dernière sauvegarde : {0}', d.erreur);
      else if (d.derniere) {
        const b = d.bilan || {};
        etat.textContent = _t('✓ Dernière sauvegarde : {0} — {1} fichiers, {2} recopiés ({3})', quand(d.derniere), b.fichiers ?? '?', b.copies ?? 0, taille(b.octets || 0))
          + (b.reparees ? ` ${_t('{0} copie(s) abîmée(s) refaite(s).', b.reparees)}` : '');
      } else etat.textContent = _t('Pas encore de sauvegarde.');
      const maint = elt('button', 'bouton vert', _t('Sauvegarder maintenant'));
      maint.disabled = !d.dossier;
      maint.addEventListener('click', async () => {
        maint.disabled = true; maint.textContent = _t('Sauvegarde en cours…');
        try {
          const r = await envoyer('/api/sauvegarde/maintenant');
          dessiner(r); toast(_t('Sauvegarde faite : {0} fichiers recopiés.', r.bilan.copies), VERT);
        } catch (e) { toast(e.message, ROUGE); charger(); }
      });
      const rest = elt('button', 'bouton petit', _t('Restaurer une sauvegarde…'));
      rest.addEventListener('click', fenetreRestaurer);
      const boutons = elt('div', 'ligne-boutons'); boutons.append(maint, rest);
      corps.append(etat, boutons);
    }
    async function charger() {
      try { dessiner(await lire('/api/sauvegarde')); } catch (e) { corps.replaceChildren(elt('p', 'resultat-test ko', e.message)); }
    }
    charger();
    return s;
  }

  function fenetreRestaurer() {
    const intro = elt('p', 'resultat-test', _t('Pour un nouvel ordinateur ou après une perte : la sauvegarde est recopiée dans un dossier vide, qui devient un cerveau complet. Ton cerveau actuel n’est pas touché.'));
    const champ = (ph) => { const i = document.createElement('input'); i.type = 'text'; i.className = 'champ-texte'; i.spellcheck = false; i.placeholder = ph; return i; };
    const src = champ(_t('Dossier de la sauvegarde (ex. …\\OneDrive\\ReelCortex-sauvegarde)'));
    const cib = champ(_t('Dossier vide où la recopier (ex. …\\Documents\\Mon cerveau)'));
    const mdp = document.createElement('input'); mdp.type = 'password'; mdp.className = 'champ-texte'; mdp.placeholder = _t('Mot de passe de la sauvegarde'); mdp.hidden = true;
    const etat = elt('p', 'resultat-test');
    const choix = elt('div', 'svg-suggestions');
    const parc = (input, titre) => {
      const b = elt('button', 'bouton petit', _t('Parcourir…'));
      b.addEventListener('click', async () => {
        try { const r = await envoyer('/api/sauvegarde/parcourir'); if (r.chemin) { input.value = r.chemin; input.dispatchEvent(new Event('change')); } } catch (e) { toast(e.message, ORANGE); }
      });
      const l = elt('label', 'etiquette-champ', titre); const d = elt('div', 'svg-dossier'); d.append(input, b); l.appendChild(d); return l;
    };
    src.addEventListener('change', async () => {
      if (!src.value.trim()) return;
      try {
        const r = await envoyer('/api/sauvegarde/examiner', { source: src.value.trim() });
        choix.replaceChildren();
        if (!r.source) {  // plusieurs : la personne choisit
          etat.className = 'resultat-test'; etat.textContent = _t('Plusieurs sauvegardes ici : choisis laquelle.');
          r.choix.forEach((x) => {
            let date = x.date; try { date = new Date(x.date).toLocaleString(); } catch { /* */ }
            const b = elt('button', 'puce-onglet', `${x.nom} · ${date}${x.chiffree ? ` · ${_t('chiffrée')}` : ''}`); b.type = 'button'; b.title = x.chemin;
            b.addEventListener('click', () => { src.value = x.chemin; src.dispatchEvent(new Event('change')); });
            choix.appendChild(b);
          });
          mdp.hidden = true; return;
        }
        src.value = r.source; mdp.hidden = !r.chiffree;
        etat.className = 'resultat-test ok'; etat.textContent = r.chiffree ? _t('✓ Sauvegarde chiffrée trouvée : entre son mot de passe.') : _t('✓ Sauvegarde trouvée.');
      } catch (e) { etat.className = 'resultat-test ko'; etat.textContent = `✗ ${e.message}`; }
    });
    const go = elt('button', 'bouton vert', _t('Restaurer'));
    go.addEventListener('click', async () => {
      go.disabled = true; etat.className = 'resultat-test'; etat.textContent = _t('Restauration en cours…');
      try {
        const demande = { source: src.value.trim(), cible: cib.value.trim(), mot_de_passe: mdp.value };
        let r = await envoyer('/api/sauvegarde/restaurer', demande);
        if (r.confirmer) {  // ce mot de passe n'ouvre pas la plus récente : on le dit avant d'écrire quoi que ce soit
          let date = r.confirmer; try { date = new Date(date).toLocaleString(); } catch { /* */ }
          if (!await window.S2BQuestion.confirmer(_t('Ce mot de passe n’ouvre pas la sauvegarde la plus récente, seulement celle d’avant, faite le {0}. Restaurer celle-là ?', date), { oui: _t('Restaurer celle d’avant') })) {
            etat.textContent = _t('Rien n’a été recopié. Entre le mot de passe le plus récent pour avoir la dernière sauvegarde.'); go.disabled = false; return;
          }
          r = await envoyer('/api/sauvegarde/restaurer', { ...demande, precedente: true });
        }
        etat.className = 'resultat-test ok';
        etat.textContent = _t('✓ {0} fichiers recopiés dans {1}. Pour l’ouvrir : Réglages › Essentiel › Cerveau › Changer de dossier.', r.fichiers, r.cible);
      } catch (e) { etat.className = 'resultat-test ko'; etat.textContent = `✗ ${e.message}`; }
      go.disabled = false;
    });
    const boutons = elt('div', 'ligne-boutons'); boutons.append(go);
    ouvrirFenetre(_t('Restaurer une sauvegarde'), [intro, parc(src, _t('La sauvegarde')), choix, parc(cib, _t('Où la recopier')), mdp, etat, boutons]);
    setTimeout(() => src.focus(), 50);
  }

  // moins de texte : les explications deviennent une bulle ⓘ (au survol), les libellés trop longs sont raccourcis
  function simplifierReglages(racine) {
    const bulle = (cible, texte) => {
      if (!cible || !texte) return;
      const i = elt('span', 'info-aide', 'i'); i.dataset.aide = texte; i.setAttribute('aria-label', texte); i.tabIndex = 0;
      cible.appendChild(i);
    };
    racine.querySelectorAll('p.petit-texte').forEach((p) => {
      if (p.closest('.liste-sous, .lobe-carte, .carte')) return;  // les états dans les listes restent visibles
      let titre = null;
      for (let x = p.previousElementSibling; x && !titre; x = x.previousElementSibling) if (/^H[23]$/.test(x.tagName)) titre = x;
      if (!titre) { const sec = p.closest('section.reglage, .bloc-ia'); titre = sec && sec.querySelector('h2, h3'); }
      if (!titre) return;
      const deja = titre.querySelector('.info-aide');
      if (deja) deja.dataset.aide += `\n\n${p.textContent}`; else bulle(titre, p.textContent);
      p.remove();
    });
    racine.querySelectorAll('.choix-moteur').forEach((carte) => {  // la description du moteur : en bulle sur sa carte
      const p = carte.querySelector('div > p'); if (!p) return;
      carte.dataset.aide = p.textContent; p.remove();
    });
    racine.querySelectorAll('label.case, label.etiquette-champ, label.curseur > span').forEach((l) => {
      const n = [...l.childNodes].find((x) => x.nodeType === 3 && x.textContent.trim().length > 55);
      if (!n) return;
      const t = n.textContent, coupe = t.search(/\s[(:]/);
      if (coupe < 12) return;
      l.dataset.aide = t.trim(); n.textContent = `${t.slice(0, coupe)} `;
    });
  }

  // ================================================================ lobes : autres cerveaux reliés
  const NOMS_ETAT_LOBE = { a_faire: _t('à lire'), en_cours: 'lecture en cours…', fini: _t('à jour'), interrompu: 'lecture interrompue' };
  function sectionLobes(z) {
    const s = elt('section', 'reglage');
    s.append(elt('h2', 'sous-titre', _t('Cerveaux reliés')),
      elt('p', 'petit-texte', _t('Relie un dossier que tu as déjà (ex. un cerveau de projet). Il est lu sur place : jamais déplacé, renommé ni modifié. Tu continues de le travailler avec Codex ou Claude Code comme avant.')));
    const liste = elt('div');
    s.appendChild(liste);
    const chemin = document.createElement('input');
    chemin.type = 'text'; chemin.className = 'champ-texte'; chemin.placeholder = _t('Chemin du dossier (ex. C:\\Users\\toi\\Documents\\Mon_cerveau)'); chemin.spellcheck = false;
    const nom = document.createElement('input');
    nom.type = 'text'; nom.className = 'champ-texte'; nom.placeholder = _t('Nom affiché (facultatif)');
    const parcourir = elt('button', 'bouton petit', _t('Parcourir…'));
    const relier = elt('button', 'bouton petit vert', _t('Relier ce dossier'));
    parcourir.addEventListener('click', async () => {
      try { const d = await envoyer('/api/cerveau/parcourir'); if (d.chemin) chemin.value = d.chemin; }
      catch { chemin.focus(); toast(_t('Tape le chemin complet du dossier.')); }
    });
    relier.addEventListener('click', async () => {
      if (!chemin.value.trim()) { chemin.focus(); return; }
      relier.disabled = true;
      try {
        const l = await envoyer('/api/lobes', { chemin: chemin.value, nom: nom.value });
        chemin.value = ''; nom.value = '';
        toast(_t("Cerveau « {0} » relié : lecture des documents en cours…", l.nom), l.couleur, true);
        dessinerLobes(liste); S().rafraichir();
      } catch (e) { toast(e.message, ROUGE); }
      relier.disabled = false;
    });
    const surv = document.createElement('select');
    [[0, _t('jamais (seulement à l\u2019ouverture)')], [1, _t('chaque minute')], [2, _t('toutes les 2 minutes')], [5, _t('toutes les 5 minutes')], [15, _t('toutes les 15 minutes')]]
      .forEach(([v, t]) => surv.appendChild(new Option(t, String(v))));
    lire('/api/reglages').then((r) => { surv.value = String(r.valeurs['lobes.surveillance_minutes'] ?? 2); }).catch(() => {});
    surv.addEventListener('change', async () => {
      try { await envoyer('/api/reglages', { 'lobes.surveillance_minutes': Number(surv.value) }); toast(_t('Enregistré'), VERT); } catch (e) { toast(e.message, ROUGE); }
    });
    const ls = elt('label', 'etiquette-champ', _t('Vérifier les nouveautés de tes cerveaux reliés : ')); ls.appendChild(surv);
    s.appendChild(ls);
    const lireImages = document.createElement('input'); lireImages.type = 'checkbox'; lireImages.checked = true;
    lire('/api/reglages').then((r) => { lireImages.checked = r.valeurs['lobes.lire_images'] !== false; }).catch(() => {});
    lireImages.addEventListener('change', async () => {
      try { await envoyer('/api/reglages', { 'lobes.lire_images': lireImages.checked }); toast(_t('Enregistré'), VERT); } catch (e) { toast(e.message, ROUGE); }
    });
    const li = elt('label', 'case'); li.append(lireImages, document.createTextNode(_t(' Lire le texte des photos, captures d’écran et PDF numérisés, pour pouvoir les chercher. Tout se fait sur ton ordinateur.')));
    s.appendChild(li);
    const l1 = elt('div', 'ligne-boutons'); l1.append(chemin, parcourir);
    const l2 = elt('div', 'ligne-boutons'); l2.append(nom, relier);
    s.append(l1, l2);
    dessinerLobes(liste);
    return s;
  }
  async function dessinerLobes(liste) {
    let d;
    try { d = await lire('/api/lobes'); } catch { return; }
    liste.replaceChildren();
    if (!d.lobes.length) { liste.appendChild(elt('p', 'vide-liste', _t('Aucun cerveau relié pour l’instant.'))); return; }
    d.lobes.forEach((l) => {
      const carte = elt('div', 'carte lobe-carte');
      carte.style.setProperty('--c', l.couleur);
      const tete = elt('div', 'tete');
      const couleur = document.createElement('input'); couleur.type = 'color'; couleur.value = l.couleur; couleur.title = _t('Couleur du cerveau relié');
      couleur.addEventListener('change', async () => {
        try { await envoyer(`/api/lobes/${l.id}/reglage`, { couleur: couleur.value }); S().rafraichir(); toast(_t('Couleur du cerveau relié changée'), couleur.value); }
        catch (e) { toast(e.message, ROUGE); }
      });
      tete.append(couleur, elt('b', '', l.nom));
      const etat = l.indexation ? _t('lecture : {0} document(s) lus…', l.indexation.lus || 0) : (NOMS_ETAT_LOBE[l.etat] || l.etat);
      tete.appendChild(elt('span', `etiquette ${l.present ? 'sain' : 'douteux'}`, l.present ? `${l.docs} documents · ${etat}` : _t('dossier introuvable')));
      if (l.nouveaux) tete.appendChild(elt('span', 'etiquette sain', _t("● {0} nouveauté(s)", l.nouveaux)));
      carte.append(tete, elt('code', 'chemin', l.chemin));
      const im = l.images || {};
      if (im.lus || im.en_cours) {
        const total = (im.lus || 0) + (im.reste || 0);
        carte.appendChild(elt('p', 'pia-note', im.reste
          ? _t('Texte des images : {0} sur {1} vérifiés, la lecture continue en arrière-plan', im.lus || 0, total)
          : _t('Texte des images : {0} vérifiés, {1} avec du texte à chercher', im.lus, im.avec_texte)));
      }
      const ia = document.createElement('input'); ia.type = 'checkbox'; ia.checked = !!l.ia_peut_lire;
      ia.addEventListener('change', async () => {
        try { await envoyer(`/api/lobes/${l.id}/reglage`, { ia_peut_lire: ia.checked }); toast(_t('Enregistré'), VERT); }
        catch (e) { toast(e.message, ROUGE); }
      });
      const lbl = elt('label', 'case'); lbl.append(ia, document.createTextNode(_t(' L’IA peut lire ce cerveau relié (pour les futures questions au cerveau). Décoche pour « local seulement ».')));
      const actions = elt('div', 'ligne-boutons');
      const voir = elt('button', 'bouton petit vert', _t('Voir ce cerveau seul'));
      voir.addEventListener('click', () => { S().basculerPanneau('panneau-reglages', false); S().choisirVue(l.id); });
      const relire = elt('button', 'bouton petit', _t('Relire maintenant'));
      relire.addEventListener('click', async () => { await envoyer(`/api/lobes/${l.id}/reindexer`); toast(_t('Relecture demandée')); dessinerLobes(liste); });
      const retirer = elt('button', 'bouton petit rouge', _t('Délier'));
      retirer.title = _t('Retire le lien et l\u2019index. Ton dossier n\u2019est pas touché.');
      retirer.addEventListener('click', async () => {
        if (retirer.dataset.confirme !== '1') { retirer.dataset.confirme = '1'; retirer.textContent = _t('Confirmer : délier (ton dossier reste intact)'); return; }
        try { await envoyer(`/api/lobes/${l.id}/retirer`); toast(_t("Cerveau « {0} » délié. Ton dossier n’a pas été touché.", l.nom)); if (S().vue() === l.id) S().choisirVue('tout'); else S().rafraichir(); dessinerLobes(liste); }
        catch (e) { toast(e.message, ROUGE); }
      });
      actions.append(voir, relire, retirer);
      carte.append(lbl, actions);
      liste.appendChild(carte);
    });
  }

  // panneau d'un lobe (clic sur un lobe ou un de ses dossiers dans le cerveau)
  async function ouvrirLobe(id, dossier) {
    let d, docs;
    try {
      d = (await lire('/api/lobes')).lobes.find((x) => x.id === id);
      docs = (await lire(`/api/lobes/${id}/documents?n=80${dossier ? `&dossier=${encodeURIComponent(dossier)}` : ''}`)).documents;
    } catch (e) { toast(e.message, ROUGE); return; }
    if (!d) return;
    const puce = $('#lobe-puce');
    const point = elt('i'); point.style.background = d.couleur;
    puce.replaceChildren(point, _t('Cerveau relié · lu sur place'));
    $('#lobe-titre').textContent = d.nom;
    $('#lobe-resume').textContent = `${d.docs} documents · ${d.chemin}`;
    const chips = $('#lobe-dossiers');
    chips.replaceChildren();
    const tous = elt('button', `etiquette bouton-etiquette${dossier ? '' : ' actif'}`, _t('Tous'));
    tous.addEventListener('click', () => ouvrirLobe(id, null));
    chips.appendChild(tous);
    (d.dossiers || []).forEach((x) => {
      const b = elt('button', `etiquette bouton-etiquette${dossier === x.nom ? ' actif' : ''}`, `${x.nom} (${x.docs})`);
      b.addEventListener('click', () => ouvrirLobe(id, x.nom));
      chips.appendChild(b);
    });
    const seul = elt('button', 'etiquette bouton-etiquette vert', _t('Voir ce cerveau seul'));
    seul.addEventListener('click', () => { S().basculerPanneau('panneau-lobe', false); S().choisirVue(id); });
    chips.appendChild(seul);
    // actions sur le dossier (ou le lobe entier) : explorateur, chemin, nouveautés
    const actions = $('#lobe-actions');
    actions.replaceChildren();
    let chg = { changements: [], chemin_complet: d.chemin };
    try { chg = await lire(`/api/lobes/${id}/changements?n=60${dossier ? `&dossier=${encodeURIComponent(dossier)}` : ''}`); } catch { /* */ }
    const ouvrirExp = elt('button', 'bouton petit', _t('Ouvrir dans l\u2019Explorateur'));
    ouvrirExp.addEventListener('click', async () => {
      try { await envoyer(`/api/lobes/${id}/montrer_dossier`, { chemin: dossier || '' }); toast(_t('Dossier ouvert dans l\u2019explorateur')); }
      catch (e) { toast(e.message, ROUGE); }
    });
    const copier = elt('button', 'bouton petit', _t('Copier le chemin'));
    copier.addEventListener('click', () => S().copierTexte(chg.chemin_complet));
    const deposer = elt('button', 'bouton petit vert', _t('Déposer dans ce cerveau'));
    deposer.addEventListener('click', () => fenetreDeposer(id));
    const agent = elt('button', 'bouton petit', _t('Ouvrir un agent ici…'));
    agent.addEventListener('click', () => fenetreAgent(id));
    actions.append(deposer, agent, ouvrirExp, copier);
    const nonVus = chg.changements.filter((x) => !x.vu);
    const zN = $('#lobe-nouveautes');
    zN.replaceChildren();
    if (chg.changements.length) {
      const carte = elt('div', 'carte nouveautes');
      const h = elt('h3', '', nonVus.length ? _t("{0} nouveauté{1} non vue{2}", nonVus.length, nonVus.length > 1 ? 's' : '', nonVus.length > 1 ? 's' : '') : _t('Changements récents (tous vus)'));
      carte.appendChild(h);
      const boutons = elt('div', 'ligne-boutons');
      if (nonVus.length) {
        const vu = elt('button', 'bouton petit vert', dossier ? _t('Marquer ce dossier comme vu') : _t('Marquer tout comme vu'));
        vu.addEventListener('click', async () => {
          await envoyer(`/api/lobes/${id}/vu`, dossier ? { dossier } : {}); toast(_t('Marqué comme vu')); S().rafraichir(); ouvrirLobe(id, dossier);
        });
        const filtre = elt('button', 'bouton petit', _t('Voir seulement les nouveautés'));
        filtre.addEventListener('click', () => {
          const ids = new Set([...S().noeuds().values()].filter((n) => n.nouveaux > 0 && n.genre === 'neurone').map((n) => n.id));
          if (S().vue() !== id) { S().choisirVue(id); setTimeout(() => { const i2 = new Set([...S().noeuds().values()].filter((n) => n.nouveaux > 0 && n.genre === 'neurone').map((n) => n.id)); S().surligner(i2); }, 2500); }
          else S().surligner(ids);
          toast(_t('Seules les nouveautés restent allumées. Efface la recherche (Échap) pour tout revoir.'));
        });
        boutons.append(vu, filtre);
      }
      carte.appendChild(boutons);
      const ICONES = { ajoute: '+', modifie: '~', supprime: '−', deplace: '↪' };
      const NOMS = { ajoute: _t('ajouté'), modifie: _t('modifié'), supprime: _t('supprimé'), deplace: _t('déplacé') };
      [...nonVus, ...chg.changements.filter((x) => x.vu)].slice(0, 40).forEach((x) => {
        const li = elt('div', `changement ${x.genre}${x.vu ? ' vu' : ''}`);
        const txt = elt('div');
        txt.append(document.createTextNode(x.chemin.split('/').pop()),
          elt('small', '', `${x.type === 'dossier' ? 'Dossier' : 'Fichier'} ${NOMS[x.genre]}${x.ancien ? ` (avant : ${x.ancien})` : ''} · ${x.quand.replace('T', ' ').slice(0, 16)} · ${x.chemin}`));
        li.append(elt('span', 'icone-chg', ICONES[x.genre] || '•'), txt);
        if (x.type === 'fichier' && x.genre !== 'supprime') li.addEventListener('click', () => S().ouvrirDocument(id, x.chemin));
        carte.appendChild(li);
      });
      zN.appendChild(carte);
    }
    $('#lobe-sous-titre').textContent = dossier ? _t("Documents récents de « {0} »", dossier) : _t('Documents récents');
    const z = $('#lobe-documents');
    z.replaceChildren();
    if (!docs.length) z.appendChild(elt('p', 'vide-liste', d.etat === 'fini' ? _t('Aucun document lisible ici.') : _t('Lecture en cours : reviens dans un instant.')));
    docs.forEach((x) => {
      const li = elt('div', 'ligne-file document');
      li.append(elt('span', 'source', x.titre), elt('small', '', `${x.genre} · ${x.chemin}`));
      li.addEventListener('click', () => S().ouvrirDocument(id, x.chemin));
      z.appendChild(li);
    });
    S().basculerPanneau('panneau-lobe', true);
  }
  window.addEventListener('s2b-lobe', (ev) => ouvrirLobe(ev.detail.lobe, ev.detail.dossier));
  let rafraichirLobes = 0;
  window.addEventListener('s2b-travail', (ev) => {
    const e = ev.detail;
    if (e.genre !== 'lobe') return;
    const c = e.changements || {};
    const morceaux = [[c.ajoutes, _t('nouveau fichier'), 'nouveaux fichiers'], [c.modifies, _t('modifié'), _t('modifiés')],
      [c.deplaces, _t('déplacé'), _t('déplacés')], [c.supprimes, _t('supprimé'), _t('supprimés')], [c.dossiers, _t('dossier ajouté ou retiré'), _t('dossiers ajoutés ou retirés')]]
      .filter(([k]) => k).map(([k, un, plus]) => `${k} ${k > 1 ? plus : un}`);
    if (e.etape === 'fin' && morceaux.length) toast(`${e.nom} : ${morceaux.join(', ')}`, '#5dd39e', true);
    else if (e.etape === 'fin' && e.lus && !morceaux.length && e.lus === e.total) toast(_t("Cerveau relié « {0} » : {1} documents prêts à chercher", e.nom, e.total), VERT);
    if (e.etape === 'erreur') toast(_t("Cerveau relié « {0} » : {1}", e.nom, e.message), ROUGE);
    if (e.etape === 'images' && e.complet && e.avec_texte) toast(_t('« {0} » : texte lu dans {1} image(s) ou PDF, prêts à chercher', e.nom, e.avec_texte), VERT);
    const ouvert = $('#panneau-reglages').classList.contains('ouvert') && $('#reglages-lobes');
    if (ouvert && Date.now() - rafraichirLobes > 1500) { rafraichirLobes = Date.now(); dessinerLobes($('#reglages-lobes')); }
    if (e.etape === 'fin' || (e.etape === 'progres' && e.lus % 200 === 0)) S().rafraichir();
  });

  // ================================================================ doublons déjà présents
  async function afficherDoublons(zone) {
    zone.replaceChildren(elt('p', 'petit-texte', _t('Recherche des fiches qui se ressemblent…')));
    let d;
    try { d = await lire('/api/doublons'); } catch (e) { zone.replaceChildren(elt('p', 'resultat-test ko', e.message)); return; }
    zone.replaceChildren();
    if (!d.paires.length) { zone.appendChild(elt('p', 'resultat-test ok', _t('✓ Aucun doublon probable trouvé.'))); return; }
    zone.appendChild(elt('p', 'petit-texte', _t("{0} paire(s) de fiches qui se ressemblent beaucoup. Lis-les, puis choisis.", d.paires.length)));
    d.paires.forEach((p) => {
      const carte = elt('div', 'carte paire-doublon');
      carte.appendChild(elt('div', 'petit-texte', _t("Ressemblance : {0} %", Math.round(p.score * 100))));
      const cols = elt('div', 'deux-colonnes');
      [[p.a, p.b], [p.b, p.a]].forEach(([x, autre]) => {
        const col = elt('div');
        col.append(elt('b', '', x.titre), elt('small', '', `${x.date || ''} · ${x.chemin}`));
        if (x.resume) col.appendChild(elt('p', '', x.resume));
        const lireB = elt('button', 'bouton petit', _t('Lire'));
        lireB.addEventListener('click', () => S().ouvrirFiche(x.chemin));
        const arch = elt('button', 'bouton petit rouge', _t('Archiver celle-ci'));
        arch.addEventListener('click', async () => {
          if (arch.dataset.confirme !== '1') { arch.dataset.confirme = '1'; arch.textContent = _t('Confirmer (rangée dans 04_FICHES_REMPLACEES)'); return; }
          try { await envoyer('/api/doublons/archiver', { archiver: x.chemin, garder: autre.chemin }); toast(_t('Fiche archivée (pas supprimée)'), VERT); S().rafraichir(); afficherDoublons(zone); }
          catch (e) { toast(e.message, ROUGE); }
        });
        const l = elt('div', 'ligne-boutons'); l.append(lireB, arch); col.appendChild(l);
        cols.appendChild(col);
      });
      const garder = elt('button', 'bouton petit vert', _t('Garder les deux'));
      garder.addEventListener('click', async () => {
        try { await envoyer('/api/doublons/ignorer', { a: p.a.chemin, b: p.b.chemin }); carte.remove(); toast(_t('Les deux sont gardées')); }
        catch (e) { toast(e.message, ROUGE); }
      });
      carte.append(cols, elt('div', 'ligne-boutons'));
      carte.lastChild.appendChild(garder);
      zone.appendChild(carte);
    });
  }

  // ================================================================ personnalisation
  const NUMS = [
    ['lueur_force', _t('Intensité de la lueur'), 0, 2.5, 0.05], ['lueur_rayon', _t('Étalement de la lueur'), 0, 1, 0.05],
    ['taille_neurones', _t('Taille des neurones'), 0.5, 2, 0.05], ['taille_halo', _t('Taille du halo'), 0.4, 2.5, 0.05],
    ['pulsation', _t('Respiration des neurones'), 0, 2.5, 0.05], ['particules', _t('Particules sur les liens'), 0, 6, 1],
    ['vitesse_particules', _t('Vitesse des particules'), 0.2, 3, 0.1], ['courbure_synapses', _t('Courbure des liens'), 0, 0.8, 0.02],
    ['opacite_liens', _t('Visibilité des liens'), 0.05, 1, 0.05]];
  const COULEURS_PERSO = [['couleur_accent', _t('Couleur de l\u2019interface')], ['couleur_noyau', _t('Couleur du noyau')],
    ['fond_sombre', _t('Fond du thème sombre')], ['fond_clair', _t('Fond du thème clair')]];
  const FORMES = [['sphere', _t('Sphère')], ['cristal', _t('Cristal')], ['anneau', _t('Anneau')], ['diamant', _t('Diamant')]];
  // panneau Apparence (bouton 🎨 de la barre du haut) : la personnalisation, ouverte, avec des raccourcis de section
  let arretApparence = null;  // les écouteurs du panneau d'avant partent avec lui (sinon chacun gardait tout l'ancien panneau en mémoire)
  function chargerApparence() {
    const z = $('#apparence-contenu'); if (!z) return;
    if (arretApparence) arretApparence.abort();
    arretApparence = new AbortController();
    const det = sectionPerso(arretApparence.signal);
    det.open = true; det.classList.add('dans-apparence');
    const nav = elt('div', 'nav-apparence');
    [[_t('Lumière'), null], [_t('Fond'), _t('Fond d’écran')], [_t('Ambiances'), _t('Ambiances')], [_t('Scène'), _t('Scène du cerveau')], [_t('Ciel'), _t('Ciel de l’Atlas')], [_t('Palettes'), _t('Palettes de couleurs')]].forEach(([nom, titre]) => {
      const b = elt('button', 'filtre-ambiance', nom);
      b.addEventListener('click', () => {
        const cible = titre ? [...det.querySelectorAll('h3.groupe')].find((h) => h.textContent.startsWith(titre)) : det;
        if (cible) cible.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
      nav.appendChild(b);
    });
    z.replaceChildren(nav, det);
  }
  // réglages des figures (TASK-041) : couleur, vitesse, densité, animation (pour ce navigateur)
  function reglagesFigures() {
    const FG = window.S2BFigures, r = FG.reglages();
    const z = elt('details', 'reglages-figures');
    z.appendChild(elt('summary', '', _t('Réglages des figures (œil, arbre de vie, spirale…)')));
    const coul = document.createElement('input'); coul.type = 'color'; coul.value = r.couleur || '#9b7bff';
    const auto = document.createElement('input'); auto.type = 'checkbox'; auto.checked = !r.couleur;
    coul.addEventListener('input', () => { auto.checked = false; FG.regler('couleur', coul.value); });
    auto.addEventListener('change', () => FG.regler('couleur', auto.checked ? '' : coul.value));
    const lC = elt('label', 'case'); lC.append(auto, elt('span', '', _t(' Couleur de l’ambiance')), coul);
    const curseur = (texte, cle, min, max, pas) => {
      const l = elt('label', 'curseur'); const i = document.createElement('input'); i.type = 'range'; i.min = min; i.max = max; i.step = pas; i.value = r[cle];
      const v = elt('span', 'valeur', `${Math.round(r[cle] * 100)} %`);
      i.addEventListener('change', () => { FG.regler(cle, parseFloat(i.value)); v.textContent = `${Math.round(i.value * 100)} %`; });
      l.append(elt('span', '', texte), i, v); return l;
    };
    const an = document.createElement('input'); an.type = 'checkbox'; an.checked = r.anime;
    an.addEventListener('change', () => FG.regler('anime', an.checked));
    const lA = elt('label', 'case'); lA.append(an, elt('span', '', _t(' Figure animée (l’œil cligne, l’arbre pulse, les orbites tournent)')));
    z.append(lC, curseur(_t('Vitesse'), 'vitesse', 0, 3, 0.1), curseur(_t('Densité des particules'), 'densite', 0.3, 2, 0.1), lA,
      elt('p', 'petit-texte', _t('Choisis une figure dans la galerie ci-dessus; ces réglages valent pour toutes les figures, sur ce navigateur.')));
    return z;
  }
  // mode autodidacte (TASK-042) : un sujet, et le cerveau cherche seul des vidéos chaque jour
  function sectionAutodidacte(section) {
    const s = section(_t('Suivre un sujet automatiquement'), _t('Donne un sujet : chaque jour, ton cerveau cherche des vidéos courtes sur YouTube (sans compte ni clé) et te les propose. Par défaut, elles attendent ton ✓ avant d’être apprises.'));
    const corps = elt('div'); s.appendChild(corps);
    const dessiner = async () => {
      let d; try { d = await lire('/api/autodidacte'); } catch (e) { corps.replaceChildren(elt('p', 'resultat-test ko', e.message)); return; }
      const z = [];
      const f = elt('div', 'auto-form');
      const sujet = Object.assign(elt('input', 'champ-texte'), { placeholder: _t('ex. la cuisine du bœuf'), maxLength: 120 });
      const sous = Object.assign(elt('input', 'champ-texte'), { placeholder: _t('sous-sujets, séparés par des virgules (facultatif) : marinade, fumage…'), maxLength: 400 });
      const ajouter = elt('button', 'bouton petit vert', _t('Apprendre ce sujet')); ajouter.type = 'button';
      ajouter.addEventListener('click', async () => {
        try { await envoyer('/api/autodidacte', { sujet: sujet.value, sous_sujets: sous.value }); toast(_t('Recherche de vidéos en cours : « {0} »…', sujet.value), VERT); setTimeout(dessiner, 4000); }
        catch (e) { toast(e.message, ROUGE); }
        dessiner();
      });
      f.append(sujet, sous, ajouter); z.push(f);
      (d.sujets || []).forEach((sj) => {
        const c = elt('div', 'auto-sujet');
        const tete = elt('div', 'auto-tete');
        const act = Object.assign(elt('input'), { type: 'checkbox', checked: sj.actif });
        act.setAttribute('aria-label', _t('Chercher des vidéos sur « {0} »', sj.sujet));
        act.addEventListener('change', () => envoyer(`/api/autodidacte/${sj.id}`, { actif: act.checked }).catch((e) => { act.checked = !act.checked; toast(e.message, ROUGE); }));
        tete.append(act, elt('b', '', sj.sujet), elt('span', 'petit-texte', sj.dernier ? _t('dernière recherche : {0}', sj.dernier) : _t('pas encore cherché')));
        c.appendChild(tete);
        // réglages : par jour, durée, mode, mots exclus
        const r = elt('div', 'auto-reglages');
        const nb = Object.assign(elt('input', 'champ-texte court'), { type: 'number', min: 1, max: 30, value: sj.par_jour });
        nb.addEventListener('change', () => envoyer(`/api/autodidacte/${sj.id}`, { par_jour: parseInt(nb.value, 10) || 5 }).catch((e) => { toast(e.message, ROUGE); dessiner(); }));
        const du = Object.assign(elt('input', 'champ-texte court'), { type: 'number', min: 15, max: 1200, value: sj.duree_max });
        du.addEventListener('change', () => envoyer(`/api/autodidacte/${sj.id}`, { duree_max: parseInt(du.value, 10) || 180 }).catch((e) => { toast(e.message, ROUGE); dessiner(); }));
        const mode = elt('select', 'champ-texte');
        mode.append(new Option(_t('À valider avant l’apprentissage'), 'a_valider'), new Option(_t('Direct (apprendre tout de suite)'), 'direct')); mode.value = sj.mode;
        mode.addEventListener('change', () => envoyer(`/api/autodidacte/${sj.id}`, { mode: mode.value }).catch((e) => { toast(e.message, ROUGE); dessiner(); }));
        const ex = Object.assign(elt('input', 'champ-texte'), { value: (sj.mots_exclus || []).join(', '), placeholder: _t('mots exclus (ex. publicité, réaction)') });
        ex.addEventListener('change', () => envoyer(`/api/autodidacte/${sj.id}`, { mots_exclus: ex.value }).catch((e) => { toast(e.message, ROUGE); dessiner(); }));
        const l = (t2, el) => { const x = elt('label', 'etiquette-champ', t2); x.appendChild(el); return x; };
        r.append(l(_t('Vidéos par jour '), nb), l(_t('Durée max (s) '), du), l(_t('Mode '), mode), l(_t('Mots exclus '), ex));
        c.appendChild(r);
        const boutons = elt('div', 'ligne-boutons');
        const bc = elt('button', 'bouton petit', _t('Chercher maintenant')); bc.type = 'button';
        bc.addEventListener('click', async () => { bc.disabled = true; try { const x = await envoyer(`/api/autodidacte/${sj.id}/chercher`); toast(_t('{0} vidéo(s) trouvée(s)', x.trouves || 0), VERT); } catch (e) { toast(e.message, ROUGE); } dessiner(); });
        const br = elt('button', 'bouton petit rouge', _t('Retirer ce sujet')); br.type = 'button';
        br.addEventListener('click', async () => { if (!await window.S2BQuestion.confirmer(_t('Retirer le sujet « {0} » ? Les fiches déjà apprises restent.', sj.sujet), { oui: _t('Retirer ce sujet'), danger: true })) return; await envoyer(`/api/autodidacte/${sj.id}/retirer`).catch(() => {}); dessiner(); });
        boutons.append(bc, br); c.appendChild(boutons);
        // à valider
        if ((sj.propositions || []).length) {
          c.appendChild(elt('p', 'etiquette-champ', _t('À valider ({0}) :', sj.propositions.length)));
          sj.propositions.forEach((pr) => {
            const li = elt('div', 'auto-prop');
            const lien = Object.assign(elt('a', '', pr.titre || pr.url), { href: pr.url, target: '_blank', rel: 'noopener noreferrer' });
            const meta = elt('span', 'petit-texte', `${pr.chaine || ''} · ${Math.round(pr.duree || 0)} s`);
            const oui = elt('button', 'bouton petit vert', '✓'); oui.type = 'button'; oui.title = _t('Apprendre cette vidéo');
            const non = elt('button', 'bouton petit', '✗'); non.type = 'button'; non.title = _t('Écarter (une chaîne écartée 3 fois n’est plus proposée)');
            const decide = async (garder) => { try { await envoyer(`/api/autodidacte/${sj.id}/decider`, { video: pr.id, garder }); if (garder) toast(_t('Ajoutée à la file d’apprentissage ✓'), VERT); } catch (e) { toast(e.message, ROUGE); } dessiner(); };
            oui.addEventListener('click', () => decide(true)); non.addEventListener('click', () => decide(false));
            li.append(lien, meta, oui, non); c.appendChild(li);
          });
        }
        const err = (sj.journal || []).find((j) => j.erreur);
        if (err && sj.journal[0] === err) c.appendChild(elt('p', 'resultat-test ko', _t('Échec de la dernière recherche : {0}', err.erreur)));
        z.push(c);
      });
      corps.replaceChildren(...z);
    };
    dessiner();
    new MutationObserver(() => { if (!s.hidden && s.isConnected) dessiner(); }).observe(s, { attributes: true, attributeFilter: ['hidden'] });
    return s;
  }
  function sectionFond() {
    const F = window.S2BFonds;
    const z = elt('div', 'bloc-fond');
    z.appendChild(elt('h3', 'groupe', _t('Fond d’écran — le décor derrière le cerveau')));
    const grille = elt('div', 'grille-ambiances');
    const dessiner = () => {
      const r = F.reglages();
      grille.replaceChildren();
      F.liste().forEach(([id, icone, nom]) => {
        const b = elt('button', `ambiance${r.fond === id ? ' active' : ''}`); b.type = 'button';
        const ap = elt('span', 'apercu-ambiance apercu-fond');
        try { const c = F.apercu(id, 150, 70); ap.appendChild(c); } catch { ap.textContent = icone; }
        b.append(ap, elt('b', '', `${icone} ${nom}`));
        if (id === 'auto') {
        const actuel = (F.liste().find((x) => x[0] === F.type()) || [, , F.type()])[2];
        b.title = window.S2B_DEMO ? _t('Auto (selon l’ambiance)') + ' : ' + actuel
          : _t('Chaque ambiance a son fond : nébuleuse, étoiles ou dégradé… (en ce moment : {0})', actuel);
      }
        b.addEventListener('click', () => {
          if (id === 'image' && !F.reglages().image) { choix.click(); return; }
          F.choisir(id); dessiner();
        });
        grille.appendChild(b);
      });
    };
    const choix = document.createElement('input'); choix.type = 'file'; choix.accept = 'image/*'; choix.hidden = true;
    choix.addEventListener('change', () => {
      const f = choix.files && choix.files[0]; if (!f) return;
      F.mettreImage(f).then(() => { toast(_t('Fond : ton image'), VERT); dessiner(); }).catch((e) => toast(e.message, ROUGE));
      choix.value = '';
    });
    const bImage = elt('button', 'bouton petit', _t('Choisir une image…')); bImage.type = 'button';
    bImage.addEventListener('click', () => choix.click());
    const r = F.reglages();
    const intens = elt('label', 'curseur');
    const ri = document.createElement('input'); ri.type = 'range'; ri.min = '0.15'; ri.max = '1'; ri.step = '0.05'; ri.value = r.intensite;
    const vi = elt('span', 'valeur', `${Math.round(r.intensite * 100)} %`);
    ri.addEventListener('input', () => { F.regler('intensite', parseFloat(ri.value)); vi.textContent = `${Math.round(ri.value * 100)} %`; });
    intens.append(elt('span', '', _t('Intensité du fond')), ri, vi);
    const anime = elt('label', 'case');
    const ca = document.createElement('input'); ca.type = 'checkbox'; ca.checked = r.anime;
    ca.addEventListener('change', () => F.regler('anime', ca.checked));
    anime.append(ca, elt('span', '', _t(' Fond animé (il tourne et scintille doucement; fixe en effets légers)')));
    const ouv = elt('label', 'case');
    const co = document.createElement('input'); co.type = 'checkbox'; co.checked = !window.S2BOuverture || window.S2BOuverture.active();
    co.addEventListener('change', () => { if (window.S2BOuverture) window.S2BOuverture.regler(co.checked); });
    const revoir = elt('button', 'bouton petit', _t('▶ Revoir l’ouverture')); revoir.type = 'button';
    revoir.addEventListener('click', () => { if (window.S2BOuverture) window.S2BOuverture.jouer(true); });
    ouv.append(co, elt('span', '', _t(' Ouverture animée au lancement (une fois par onglet; un clic la passe)')));
    dessiner();
    z.append(grille, intens, anime, ouv, revoir, bImage, choix,
      elt('p', 'petit-texte', _t('Le fond est réglé pour ce navigateur. Ton image reste sur cet appareil; elle n’est envoyée nulle part.')));
    return z;
  }
  function sectionPerso(signal) {
    const det = elt('details', 'reglage perso');
    det.appendChild(elt('summary', 'sous-titre', _t('Personnalisation (scène, luminosité, palettes, couleurs, formes…)')));
    const a = S().apparence();
    let attente = null;
    const sauver = (changement) => {
      Object.assign(a, changement);
      S().appliquerApparence(changement);
      clearTimeout(attente);
      attente = setTimeout(async () => {
        try { await envoyer('/api/apparence', changement.palette ? { palette: a.palette } : changement); } catch (e) { toast(e.message, ROUGE); }
      }, 350);
    };
    // luminosité générale : le premier réglage, parce que c'est celui qu'on cherche
    const lum = elt('label', 'curseur curseur-vedette');
    const rl = document.createElement('input'); rl.type = 'range'; rl.min = '0.3'; rl.max = '1.3'; rl.step = '0.05'; rl.value = S().luminosite();
    const vl = elt('span', 'valeur', `${Math.round(S().luminosite() * 100)} %`);
    rl.addEventListener('input', () => { S().appliquerLuminosite(rl.value); vl.textContent = `${Math.round(rl.value * 100)} %`; });
    lum.append(elt('span', '', _t('Luminosité générale (cet ordinateur)')), rl, vl);
    det.appendChild(lum);
    det.appendChild(elt('p', 'petit-texte', _t('Baisse-la si le cerveau éblouit. De près (dans une région), la lueur baisse encore automatiquement.')));
    const b23 = elt('button', 'bouton petit', S().mode3d() ? _t('Passer en 2D (plus léger)') : _t('Passer en 3D'));
    b23.addEventListener('click', () => S().basculer2D3D());
    det.appendChild(b23);
    const casNoms = elt('label', 'case');
    const cn = document.createElement('input'); cn.type = 'checkbox'; cn.checked = S().noms();
    cn.addEventListener('change', () => { S().choisirNoms(cn.checked); toast(cn.checked ? _t('Noms : affichés') : _t('Noms : cachés')); });
    window.addEventListener('s2b-noms', (e) => { cn.checked = e.detail.visibles; }, { signal });
    casNoms.append(cn, elt('span', '', _t(' Afficher les noms écrits (catégories, dossiers, étoiles de l’atlas)')));
    det.appendChild(casNoms);
    const eff = elt('label', 'case');
    const ce = document.createElement('input'); ce.type = 'checkbox'; ce.checked = S().effets() === 'complet';
    ce.addEventListener('change', () => { S().choisirEffets(ce.checked ? 'complet' : 'leger'); toast(ce.checked ? _t('Effets complets : plus beau, plus lourd.') : _t('Effets légers : plus fluide.')); });
    eff.append(ce, elt('span', '', _t(' Effets complets (particules sur chaque lien — plus lourd)')));
    det.appendChild(eff);
    // fond d'écran (TASK-040) : le décor derrière le cerveau, dessiné en code; « Auto » suit l'ambiance
    if (window.S2BFonds) det.appendChild(sectionFond());
    // ambiances : un clic, tout le look change (scène, palette, fond, lueur, décor)
    det.appendChild(elt('h3', 'groupe', _t("Ambiances ({0}) — couleurs et lumière", S().ambiances().length)));
    const groupes = [...new Set(S().ambiances().map((x) => x.groupe))];
    const filtres = elt('div', 'filtres-ambiances');
    const grilleAmb = elt('div', 'grille-ambiances');
    let groupeVu = 'Tous';
    const ICONES = { classique: '🧠', vivant: '🧫', galaxie: '🌌', ville: '🏙️' };
    const dessinerAmbiances = () => {
      grilleAmb.replaceChildren();
      S().ambiances().filter((x) => groupeVu === 'Tous' || x.groupe === groupeVu).forEach((x) => {
        const pal = S().palettes()[x.pal] || S().palettes().neon;
        const b = elt('button', `ambiance${S().ambiance() === x.id ? ' active' : ''}`);
        const ap = elt('span', 'apercu-ambiance');
        ap.style.background = x.theme === 'clair' ? (pal.fondClair || '#f3f0e8') : pal.fond;
        pal.regions.slice(0, 5).forEach((c, i) => {
          const p = elt('i'); p.style.background = c; p.style.left = `${12 + i * 17}%`; p.style.top = `${30 + ((i * 37) % 40)}%`;
          if (x.app && x.app.lueur_force > 0.3 && x.theme !== 'clair') p.style.boxShadow = `0 0 8px ${c}`;
          ap.appendChild(p);
        });

        b.append(ap, elt('b', '', x.nom));
        b.title = x.texte;
        b.addEventListener('click', () => {
          const ch = S().appliquerAmbiance(x.id);
          if (!ch) return;
          Object.assign(a, ch);
          grilleAmb.querySelectorAll('.ambiance').forEach((y) => y.classList.remove('active')); b.classList.add('active');
          envoyer('/api/apparence', ch).then(() => toast(_t("Ambiance : {0}", x.nom), pal.accent)).catch((e) => toast(e.message, ROUGE));
        });
        grilleAmb.appendChild(b);
      });
    };
    ['Tous', ...groupes].forEach((gr) => {
      const c = elt('button', `filtre-ambiance${gr === groupeVu ? ' actif' : ''}`, gr === 'Tous' ? _t('Tous') : gr);
      c.addEventListener('click', () => { groupeVu = gr; filtres.querySelectorAll('.filtre-ambiance').forEach((y) => y.classList.toggle('actif', y === c)); dessinerAmbiances(); });
      filtres.appendChild(c);
    });
    dessinerAmbiances();
    det.append(filtres, grilleAmb);
    det.appendChild(elt('p', 'petit-texte', _t('L’ambiance change les couleurs, le fond et la lumière; la scène (plus bas) reste la même. Tu peux mélanger les deux.')));
    // scènes : même cerveau, autre façon de le montrer
    const scenes = Object.values(S().scenes());
    det.appendChild(elt('h3', 'groupe', _t("Scène du cerveau ({0}) — la forme du cerveau", scenes.length)));
    const filtresSc = elt('div', 'filtres-ambiances');
    const grilleSc = elt('div', 'grille-scenes compacte');
    let groupeSc = 'Tous';
    const dessinerScenes = () => {
      grilleSc.replaceChildren();
      scenes.filter((sc) => groupeSc === 'Tous' || sc.groupe === groupeSc).forEach((sc) => {
        const b = elt('button', `scene-choix${S().scene() === sc.id ? ' active' : ''}`);
        b.dataset.scene = sc.id; b.title = sc.texte;
        if (sc.figure && window.S2BFigures) {  // figures (TASK-041) : aperçu animé de la vraie disposition
          const ap = elt('span', 'apercu-figure'); ap.appendChild(window.S2BFigures.apercu(sc, 150, 84)); b.classList.add('scene-figure');
          b.append(ap, elt('b', '', sc.nom), elt('span', 'petit-texte', sc.texte));
        } else b.append(elt('b', '', sc.nom), elt('span', 'petit-texte', sc.texte));
        b.addEventListener('click', () => {
          grilleSc.querySelectorAll('.scene-choix').forEach((x) => x.classList.remove('active')); b.classList.add('active');
          S().choisirScene(sc.id); toast(_t("Scène : {0}", sc.nom));
        });
        grilleSc.appendChild(b);
      });
    };
    ['Tous', ...new Set(scenes.map((sc) => sc.groupe))].forEach((gr) => {
      const c = elt('button', `filtre-ambiance${gr === groupeSc ? ' actif' : ''}`, gr === 'Tous' ? _t('Tous') : gr);
      c.addEventListener('click', () => { groupeSc = gr; filtresSc.querySelectorAll('.filtre-ambiance').forEach((y) => y.classList.toggle('actif', y === c)); dessinerScenes(); });
      filtresSc.appendChild(c);
    });
    dessinerScenes();
    det.append(filtresSc, grilleSc);
    if (window.S2BFigures) det.appendChild(reglagesFigures());
    // TASK-057 : le style du ciel de l'Atlas (50 au choix) : un aperçu par style, comme dans l'Atlas (🎨)
    if (window.S2BAtlasStyles) {
      const ST = window.S2BAtlasStyles;
      det.appendChild(elt('h3', 'groupe', _t('Ciel de l’Atlas ({0}) — la carte des étoiles', ST.STYLES.length)));
      const grilleCiel = elt('div', 'atlas-styles-grille ciel-apparence');
      const dessinerCiel = () => {
        const actuel = ST.actuel().id;
        grilleCiel.replaceChildren(...ST.STYLES.map((s) => {
          const b = elt('button', 'atlas-style' + (s.id === actuel ? ' choisi' : '')); const [c0, c1, c2] = s.palette.c;
          b.style.background = `radial-gradient(circle at 30% 35%, ${c0}${s.nebuleuse > 0.5 ? 'cc' : '66'}, transparent 55%), radial-gradient(circle at 70% 65%, ${c1}${s.nebuleuse > 0.5 ? 'aa' : '55'}, transparent 60%), radial-gradient(circle at 55% 45%, ${c2}55, transparent 35%), ${s.palette.fond}`;
          b.append(elt('span', '', ST.nom(s))); b.title = ST.nom(s);
          b.addEventListener('click', () => { ST.choisir(s.id); dessinerCiel(); toast(_t('Style du ciel : {0}', ST.nom(s))); });
          return b;
        }));
      };
      dessinerCiel(); det.appendChild(grilleCiel);
    }
    // palettes toutes faites
    det.appendChild(elt('h3', 'groupe', _t('Palettes de couleurs')));
    const grillePal = elt('div', 'grille-palettes');
    const pals = S().palettes();
    Object.entries(pals).forEach(([cle, pal]) => {
      const b = elt('button', `palette${(a.jeu_couleurs || 'neon') === cle ? ' active' : ''}`);
      const bande = elt('span', 'bande-palette');
      bande.style.background = `linear-gradient(90deg, ${pal.regions.slice(0, 6).map((c, i) => `${c} ${i * 16.6}% ${(i + 1) * 16.6}%`).join(', ')})`;
      const fondP = elt('span', 'fond-palette'); fondP.style.background = pal.fond;
      fondP.appendChild(bande);
      b.append(fondP, elt('span', 'nom-palette', pal.nom));
      b.title = _t("Appliquer « {0} » (couleurs des régions, fond, noyau et interface)", pal.nom);
      b.addEventListener('click', () => {
        grillePal.querySelectorAll('.palette').forEach((x) => x.classList.remove('active')); b.classList.add('active');
        const ch = { jeu_couleurs: cle === 'neon' ? '' : cle, palette: {}, fond_sombre: pal.fond, couleur_noyau: pal.noyau, couleur_accent: pal.accent };
        Object.assign(a, ch); S().appliquerApparence(ch);
        envoyer('/api/apparence', ch).then(() => toast(_t("Palette « {0} »", pal.nom), pal.accent)).catch((e) => toast(e.message, ROUGE));
      });
      grillePal.appendChild(b);
    });
    det.appendChild(grillePal);
    det.appendChild(elt('p', 'petit-texte', _t('Une palette remplace les couleurs choisies une à une plus bas; tu peux ensuite retoucher une région.')));
    const grille = elt('div', 'grille-perso');
    COULEURS_PERSO.forEach(([cle, texte]) => {
      const lbl = elt('label', 'perso-couleur');
      const c = document.createElement('input'); c.type = 'color'; c.value = a[cle];
      c.addEventListener('input', () => sauver({ [cle]: c.value }));
      lbl.append(c, elt('span', '', texte));
      grille.appendChild(lbl);
    });
    det.appendChild(grille);
    const forme = document.createElement('select');
    FORMES.forEach(([v, t]) => forme.appendChild(new Option(t, v)));
    forme.value = a.forme_neurone;
    forme.addEventListener('change', () => sauver({ forme_neurone: forme.value }));
    const lf = elt('label', 'etiquette-champ', _t('Forme des neurones : ')); lf.appendChild(forme);
    det.appendChild(lf);
    NUMS.forEach(([cle, texte, mini, maxi, pas]) => {
      const lbl = elt('label', 'curseur');
      const r = document.createElement('input'); r.type = 'range'; r.min = mini; r.max = maxi; r.step = pas; r.value = a[cle];
      const val = elt('span', 'valeur', String(a[cle]));
      r.addEventListener('input', () => { val.textContent = r.value; sauver({ [cle]: Number(r.value) }); });
      lbl.append(elt('span', '', texte), r, val);
      det.appendChild(lbl);
    });
    // couleurs des régions (catégories) du cerveau vidéo
    const d = S().donnees();
    if (d && d.regions && !d.vueLobe && d.regions.length) {
      det.appendChild(elt('h3', 'groupe', _t('Couleur de chaque région')));
      const g2 = elt('div', 'grille-perso');
      d.regions.forEach((r) => {
        const lbl = elt('label', 'perso-couleur');
        const c = document.createElement('input'); c.type = 'color'; c.value = S().couleurRegion(r.nom);
        c.addEventListener('input', () => { a.palette = { ...(a.palette || {}), [r.nom]: c.value }; sauver({ palette: a.palette }); });
        lbl.append(c, elt('span', '', r.libelle));
        g2.appendChild(lbl);
      });
      det.appendChild(g2);
    }
    // préférences de cet ordi (navigateur)
    det.appendChild(elt('h3', 'groupe', _t('Sur cet ordinateur')));
    const prefCase = (cle, texte, rechargement, inverse) => {
      const c = document.createElement('input'); c.type = 'checkbox';
      const v = (() => { try { return localStorage.getItem(cle); } catch { return null; } })();
      c.checked = inverse ? v !== '0' : v === '1';
      c.addEventListener('change', () => {
        try { localStorage.setItem(cle, (inverse ? c.checked : c.checked) ? '1' : '0'); } catch { /* indisponible */ }
        if (rechargement) { toast(_t('Rechargement…')); if (window.S2BOuverture) window.S2BOuverture.sauterProchaine(); setTimeout(() => location.reload(), 600); } else S().appliquerAccent();
      });
      const lbl = elt('label', 'case'); lbl.append(c, document.createTextNode(` ${texte}`));
      return lbl;
    };
    det.append(prefCase('s2b-2d', _t('Affichage 2D (pour un ordinateur lent ou sans carte graphique)'), true),
      prefCase('s2b-sans-lueur', _t('Sans effet de lueur (plus léger)'), true),
      prefCase('s2b-legende', _t('Afficher la légende des régions'), false, true));
    const modeGrand = document.createElement('select');
    [['', _t('Automatique (au-delà de 700 points)')], ['1', _t('Toujours (le plus fluide)')], ['0', _t('Jamais (détail maximal, particules)')]].forEach(([v, x]) => modeGrand.appendChild(new Option(x, v)));
    modeGrand.value = (() => { try { return localStorage.getItem('s2b-grand') || ''; } catch { return ''; } })();
    modeGrand.addEventListener('change', () => {
      try { if (modeGrand.value) localStorage.setItem('s2b-grand', modeGrand.value); else localStorage.removeItem('s2b-grand'); } catch { /* */ }
      toast(_t('Rechargement…')); if (window.S2BOuverture) window.S2BOuverture.sauterProchaine(); setTimeout(() => location.reload(), 600);
    });
    const lg = elt('label', 'etiquette-champ', _t('Mode « grand cerveau », dessin rapide pour les gros cerveaux : ')); lg.appendChild(modeGrand);
    det.appendChild(lg);
    const taille = document.createElement('select');
    [['90', _t('Petit')], ['100', _t('Normal')], ['115', _t('Grand')], ['130', _t('Très grand')]].forEach(([v, t]) => taille.appendChild(new Option(t, v)));
    taille.value = (() => { try { return localStorage.getItem('s2b-taille-texte') || '100'; } catch { return '100'; } })();
    taille.addEventListener('change', () => { try { localStorage.setItem('s2b-taille-texte', taille.value); } catch { /* */ } S().appliquerAccent(); });
    const lt = elt('label', 'etiquette-champ', _t('Taille du texte : ')); lt.appendChild(taille);
    det.appendChild(lt);
    const defaut = elt('button', 'bouton petit rouge', _t('Tout remettre par défaut'));
    defaut.addEventListener('click', async () => {
      try { const n = await envoyer('/api/apparence/defaut'); S().appliquerApparence(n); toast(_t('Apparence par défaut remise (l\u2019ancienne est gardée dans l\u2019historique)')); chargerReglages(); }
      catch (e) { toast(e.message, ROUGE); }
    });
    det.appendChild(elt('div', 'ligne-boutons')); det.lastChild.appendChild(defaut);
    det.appendChild(elt('p', 'petit-texte', _t('Le thème clair/sombre et la vitesse du mouvement sont aussi dans la barre du haut.')));
    return det;
  }

  // ================================================================ fenêtres : déposer dans un cerveau, ouvrir un agent
  function ouvrirFenetre(titre, contenu, large = false) {
    const f = $('#fenetre');
    f.querySelector('.fenetre-boite').classList.toggle('large', !!large);
    if (!large) triVue = null;
    $('#fenetre-titre').textContent = titre;
    $('#fenetre-contenu').replaceChildren(...contenu);
    f.hidden = false;
  }
  function fermerFenetre() { $('#fenetre').hidden = true; fenetreDepot = null; triVue = null; quitterUneAUne(); arreterVocal(true); }
  $('#fenetre-fermer').addEventListener('click', fermerFenetre);
  // cliquer à côté la ferme : fermer_dehors.js (sans perdre un texte commencé)
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('#fenetre').hidden) fermerFenetre(); });
  const horodatage = () => { const d = new Date(); const p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`; };
  const libelleDossier = (d) => (d ? d : _t('(racine du cerveau)'));

  let fenetreDepot = null;  // { lobe, info } quand la fenêtre de dépôt est ouverte
  async function fenetreDeposer(lobeId) {
    let lobe, e;
    try {
      lobe = (await lire('/api/lobes')).lobes.find((x) => x.id === lobeId);
      e = await lire(`/api/lobes/${lobeId}/emplacements`);
    } catch (err) { toast(err.message, ROUGE); return; }
    if (!lobe) return;
    fenetreDepot = { lobe, info: e };
    const pret = e.choix.depot != null && e.choix.depot_autorise;
    const blocs = [];
    // --- réglage de la boîte de dépôt (proposée la première fois, modifiable ensuite)
    const reglage = elt('div', 'carte');
    reglage.appendChild(elt('h3', '', pret ? _t('Boîte de dépôt de ce cerveau') : _t('Première fois : où déposer dans ce cerveau ?')));
    const choix = document.createElement('select');
    const options = [...new Set([...(e.choix.depot != null ? [e.choix.depot] : []), ...e.depots])];
    options.forEach((d) => choix.appendChild(new Option(libelleDossier(d), d)));
    choix.appendChild(new Option(_t('Autre dossier…'), '__autre__'));
    const autre = document.createElement('input'); autre.type = 'text'; autre.className = 'champ-texte'; autre.hidden = true;
    autre.placeholder = _t('Chemin du dossier dans ce cerveau (ex. Mon_dossier/00_BOITE_DEPOT)');
    choix.addEventListener('change', () => { autre.hidden = choix.value !== '__autre__'; });
    const ok = document.createElement('input'); ok.type = 'checkbox'; ok.checked = e.choix.depot_autorise;
    const lblOk = elt('label', 'case'); lblOk.append(ok, document.createTextNode(_t(' Autoriser le dépôt dans ce cerveau. Le programme ne fait qu’ajouter des copies : il n’écrase, ne déplace et ne supprime jamais rien.')));
    const enreg = elt('button', 'bouton petit vert', _t('Enregistrer'));
    enreg.addEventListener('click', async () => {
      const depot = choix.value === '__autre__' ? autre.value.trim().replace(/\\/g, '/').replace(/^\/+|\/+$/g, '') : choix.value;
      try {
        await envoyer(`/api/lobes/${lobeId}/reglage`, { depot: depot || '(racine)', depot_autorise: ok.checked });
        toast(ok.checked ? _t("Boîte de dépôt retenue : {0}", libelleDossier(depot)) : _t('Enregistré (dépôt non autorisé)'), VERT);
        fenetreDeposer(lobeId);
      } catch (err) { toast(err.message, ROUGE); }
    });
    if (!e.depots.length && e.choix.depot == null) reglage.appendChild(elt('p', 'petit-texte', _t('Aucune boîte de dépôt reconnue : choisis « Autre dossier… ».')));
    const ligne = elt('div', 'ligne-boutons'); ligne.append(choix, enreg);
    reglage.append(ligne, autre, lblOk);
    if (pret) {
      const det = elt('details'); det.appendChild(elt('summary', 'petit-texte', _t("Dépôts dans : {0} (changer)", libelleDossier(e.choix.depot))));
      det.appendChild(reglage);
      blocs.push(det);
    } else blocs.push(reglage);
    if (pret) {
      // --- dépôt : fichiers, texte ou capture collés, vocal
      const zone = elt('div', 'zone-depot-fenetre');
      zone.append(elt('b', '', _t('Glisse ici tes fichiers')), elt('span', 'petit-texte', _t('PDF, captures, enregistrements audio, documents…')));
      const choisir = document.createElement('input'); choisir.type = 'file'; choisir.multiple = true; choisir.hidden = true; choisir.id = 'depot-fichiers';
      const lblC = elt('label', 'bouton petit', _t('Choisir des fichiers…')); lblC.htmlFor = 'depot-fichiers';
      choisir.addEventListener('change', () => { deposerFichiers([...choisir.files]); choisir.value = ''; });
      zone.append(lblC, choisir);
      const titre = document.createElement('input'); titre.type = 'text'; titre.className = 'champ-texte'; titre.placeholder = _t('Titre (facultatif), ex. Courriel de l’école');
      const texte = document.createElement('textarea'); texte.rows = 4; texte.id = 'depot-texte';
      texte.placeholder = _t('Colle ici un courriel, un texto ou une note… ou une capture d’écran (Windows + Maj + S, puis Ctrl + V).');
      const envoyerTexte = elt('button', 'bouton petit vert', _t('Déposer ce texte'));
      envoyerTexte.addEventListener('click', async () => {
        try { const r = await envoyer(`/api/lobes/${lobeId}/deposer_texte`, { texte: texte.value, titre: titre.value }); texte.value = ''; titre.value = ''; toast(_t("Déposé : {0}", r.fichier), VERT); fenetreDeposer(lobeId); }
        catch (err) { toast(err.message, ROUGE); }
      });
      const vocal = elt('button', 'bouton petit', _t('Enregistrer un vocal'));
      vocal.id = 'btn-vocal';
      vocal.addEventListener('click', () => (enregistreur ? arreterVocal(false) : demarrerVocal(vocal)));
      const lt = elt('div', 'ligne-boutons'); lt.append(envoyerTexte, vocal);
      blocs.push(zone, titre, texte, lt);
      if (info.windows) blocs.push(elt('p', 'astuce', _t('Astuce : Windows + H pour dicter dans le champ de texte.')));
      // --- suite : consigne et agent
      const suite = elt('div', 'ligne-boutons fin');
      const copier = elt('button', 'bouton petit', _t('Copier la consigne'));
      copier.addEventListener('click', () => S().copierTexte((e.choix.phrases || [])[0] || ''));
      const exp = elt('button', 'bouton petit', _t('Ouvrir la boîte dans l’Explorateur'));
      exp.addEventListener('click', () => envoyer(`/api/lobes/${lobeId}/montrer_dossier`, { chemin: e.choix.depot || '' }).catch((err) => toast(err.message, ROUGE)));
      const agent = elt('button', 'bouton principal', _t('Ouvrir un agent ici…'));
      agent.addEventListener('click', () => fenetreAgent(lobeId));
      suite.append(exp, copier, agent);
      blocs.push(suite);
    }
    if (e.derniers.length) {
      const d = elt('div', 'derniers-depots');
      d.appendChild(elt('h3', 'groupe', _t('Derniers dépôts')));
      e.derniers.slice(0, 8).forEach((x) => d.appendChild(elt('div', 'petit-texte', `${x.date.replace('T', ' ').slice(0, 16)} · ${x.fichier} · ${x.origine}`)));
      blocs.push(d);
    }
    ouvrirFenetre(_t("Déposer dans « {0} »", lobe.nom), blocs);
  }
  async function deposerFichiers(fichiers, nomForce, vocal) {
    if (!fenetreDepot) return;
    const id = fenetreDepot.lobe.id;
    for (const f of fichiers) {
      const nom = nomForce || f.name || `capture_${horodatage()}.png`;
      try {
        const r = await envoyer(`/api/lobes/${id}/deposer?nom=${encodeURIComponent(nom)}${vocal ? '&vocal=1' : ''}`, undefined, f);
        toast(_t("Déposé dans {0} : {1}", r.dossier, r.fichier), VERT);
      } catch (err) { toast(`${nom} : ${err.message}`, ROUGE); }
    }
    fenetreDeposer(id);
  }
  // captures d'écran collées (Ctrl + V) quand la fenêtre de dépôt est ouverte
  document.addEventListener('paste', (ev) => {
    if (!fenetreDepot || $('#fenetre').hidden) return;
    const images = [...(ev.clipboardData ? ev.clipboardData.items : [])].filter((i) => i.kind === 'file');
    if (!images.length) return;  // du texte : il va normalement dans le champ
    ev.preventDefault();
    images.forEach((i, k) => { const f = i.getAsFile(); if (f) deposerFichiers([f], f.name && f.name !== 'image.png' ? f.name : `capture_${horodatage()}${k ? `_${k}` : ''}.png`); });
  });
  // vocal enregistré avec le micro de l'ordi (converti en .m4a par le serveur)
  let enregistreur = null, morceaux = [], minuterie = null;
  async function demarrerVocal(bouton) {
    try {
      const flux = await navigator.mediaDevices.getUserMedia({ audio: true });
      morceaux = [];
      enregistreur = new MediaRecorder(flux);
      enregistreur.ondataavailable = (e) => { if (e.data.size) morceaux.push(e.data); };
      enregistreur.onstop = () => {
        flux.getTracks().forEach((t) => t.stop());
        if (enregistreur && enregistreur.annule) { enregistreur = null; return; }
        enregistreur = null;
        const blob = new Blob(morceaux, { type: 'audio/webm' });
        if (blob.size) deposerFichiers([blob], `vocal_${horodatage()}.webm`, true);
      };
      enregistreur.start();
      const debut = Date.now();
      bouton.classList.add('rouge');
      minuterie = setInterval(() => { const s = Math.round((Date.now() - debut) / 1000); bouton.textContent = _t("Arrêter et déposer ({0}:{1})", Math.floor(s / 60), String(s % 60).padStart(2, '0')); }, 500);
    } catch (err) { toast(_t("Micro indisponible : {0}", err.message), ROUGE); }
  }
  function arreterVocal(annuler) {
    clearInterval(minuterie);
    if (enregistreur && enregistreur.state !== 'inactive') { enregistreur.annule = annuler; enregistreur.stop(); }
  }

  async function fenetreAgent(lobeId, consigneInitiale) {
    let lobe, e, ag;
    try {
      lobe = (await lire('/api/lobes')).lobes.find((x) => x.id === lobeId);
      e = await lire(`/api/lobes/${lobeId}/emplacements`);
      ag = await lire('/api/agents');
    } catch (err) { toast(err.message, ROUGE); return; }
    if (!lobe) return;
    const premiere = e.choix.travail == null;
    const blocs = [];
    blocs.push(elt('p', 'resume', _t('L’agent s’ouvre dans une fenêtre visible, dans le dossier choisi : tu vois ce qu’il fait et tu approuves comme d’habitude.')));
    const agentSel = document.createElement('select');
    ag.agents.forEach((a) => agentSel.appendChild(new Option(`${a.nom}${a.genre === 'web' ? ' (site web)' : ag.installes[a.id] === false ? _t(' — non détecté') : ''}`, a.id)));
    agentSel.value = e.choix.agent || 'claude';
    const la = elt('label', 'etiquette-champ', _t('Agent : ')); la.appendChild(agentSel);
    const dosSel = document.createElement('select');
    e.travail.forEach((d) => dosSel.appendChild(new Option(libelleDossier(d), d)));
    // par défaut : le dossier retenu; sinon le cerveau qui contient la boîte de dépôt; sinon le premier sous-cerveau
    const contientDepot = e.choix.depot ? e.travail.filter((d) => d && e.choix.depot.startsWith(`${d}/`)).sort((a, b) => b.length - a.length)[0] : null;
    dosSel.value = e.choix.travail != null ? e.choix.travail : (contientDepot ?? e.travail.find((d) => d) ?? '');
    const ld = elt('label', 'etiquette-champ', premiere ? _t('Première fois : dans quel dossier l’ouvrir ? ') : _t('Dossier : ')); ld.appendChild(dosSel);
    const retenir = document.createElement('input'); retenir.type = 'checkbox'; retenir.checked = premiere;
    const lr = elt('label', 'case'); lr.append(retenir, document.createTextNode(_t(' Retenir cet agent et ce dossier par défaut pour ce cerveau')));
    const consigne = document.createElement('textarea'); consigne.rows = 3; consigne.value = consigneInitiale || (e.choix.phrases || [])[0] || '';
    const puces = elt('div', 'puces');
    (e.choix.phrases || []).forEach((p) => { const b = elt('button', 'etiquette bouton-etiquette', p.length > 60 ? `${p.slice(0, 59)}…` : p); b.title = p; b.addEventListener('click', () => { consigne.value = p; }); puces.appendChild(b); });
    let refl = [];
    try { refl = (await lire('/api/reflexes')).reflexes; } catch { /* */ }
    const puceRefl = elt('div', 'puces');
    refl.forEach((x) => { const b = elt('button', 'etiquette bouton-etiquette reflexe', x.titre); b.title = x.texte; b.addEventListener('click', () => { consigne.value = x.texte; }); puceRefl.appendChild(b); });
    const gerer = elt('details');
    gerer.appendChild(elt('summary', 'petit-texte', _t('Modifier les phrases toutes prêtes de ce cerveau')));
    const listeP = document.createElement('textarea'); listeP.rows = 4; listeP.value = (e.choix.phrases || []).join('\n');
    const sauverP = elt('button', 'bouton petit', _t('Enregistrer les phrases (une par ligne)'));
    sauverP.addEventListener('click', async () => {
      try { await envoyer(`/api/lobes/${lobeId}/reglage`, { phrases: listeP.value.split('\n').map((x) => x.trim()).filter(Boolean) }); toast(_t('Phrases enregistrées'), VERT); fenetreAgent(lobeId); }
      catch (err) { toast(err.message, ROUGE); }
    });
    gerer.append(listeP, sauverP);
    const ouvrir = elt('button', 'bouton principal', _t('Ouvrir'));
    ouvrir.addEventListener('click', async () => {
      ouvrir.disabled = true;
      try {
        const r = await envoyer(`/api/lobes/${lobeId}/agent`, { agent: agentSel.value, dossier: dosSel.value, consigne: consigne.value, memoriser: retenir.checked });
        toast(_t("{0} s’ouvre dans « {1} »", r.ouvert, libelleDossier(dosSel.value)), VERT, true);
        if (r.copier) { await S().copierTexte(r.copier); toast(_t('Consigne copiée : colle-la dans l’agent (Ctrl + V)')); }
        fermerFenetre();
      } catch (err) { toast(err.message, ROUGE); ouvrir.disabled = false; }
    });
    const lo = elt('div', 'ligne-boutons fin'); lo.appendChild(ouvrir);
    blocs.push(la, ld, lr, elt('h3', 'groupe', _t('Consigne')), puces);
    if (refl.length) blocs.push(elt('h3', 'groupe', _t('Consignes enregistrées')), puceRefl);
    blocs.push(consigne);
    if (info.windows) blocs.push(elt('p', 'astuce', _t('Astuce : Windows + H pour dicter la consigne.')));
    blocs.push(gerer, lo);
    ouvrirFenetre(_t("Ouvrir un agent dans « {0} »", lobe.nom), blocs);
  }

  // en vue d'un lobe, « + Apprendre » devient « + Déposer », et le bouton Agent apparaît
  window.addEventListener('s2b-vue', (ev) => {
    const lobe = ev.detail.lobe;
    $('#btn-apprendre span').textContent = lobe ? _t('Déposer') : _t('Apprendre');
    $('#btn-apprendre').title = lobe ? _t("Déposer dans « {0} »", lobe.nom) : _t('Ajouter des vidéos à apprendre');
    $('#btn-agent').hidden = !lobe;
  });
  $('#btn-agent').addEventListener('click', () => { const v = S().vue(); if (v && v !== 'tout' && v !== 'videos') fenetreAgent(v); });

  // ================================================================ agents IA (réglages)
  async function sectionAgents() {
    const s = elt('section', 'reglage');
    s.append(elt('h2', 'sous-titre', _t('Agents IA (pour tes cerveaux reliés)')),
      elt('p', 'petit-texte', _t('Les programmes qu’on peut ouvrir dans un cerveau relié. Claude Code et Codex par défaut; ajoute-en d’autres (Gemini, Mistral, un modèle local…) ou un site web (Mammouth AI…).')));
    let d;
    try { d = await lire('/api/agents'); } catch { return s; }
    const liste = elt('div');
    const dessiner = () => {
      liste.replaceChildren();
      d.agents.forEach((a, i) => {
        const l = elt('div', 'ligne-file');
        const tete = elt('div', 'tete');
        tete.appendChild(elt('span', 'source', `${a.nom} — ${a.genre === 'web' ? a.url : [a.commande, ...(a.arguments || [])].join(' ')}`));
        if (a.genre === 'terminal') tete.appendChild(elt('span', `etiquette ${d.installes[a.id] ? 'sain' : 'douteux'}`, d.installes[a.id] ? _t('installé') : _t('non détecté')));
        if (d.agents.length > 1) {
          const x = elt('button', 'bouton petit rouge', _t('Retirer'));
          x.addEventListener('click', async () => {
            try { d = { ...d, agents: (await envoyer('/api/agents', { agents: d.agents.filter((_, k) => k !== i) })).agents }; dessiner(); }
            catch (err) { toast(err.message, ROUGE); }
          });
          tete.appendChild(x);
        }
        l.appendChild(tete);
        liste.appendChild(l);
      });
    };
    dessiner();
    const nom = document.createElement('input'); nom.className = 'champ-texte'; nom.placeholder = _t('Nom (ex. Gemini CLI)');
    const genre = document.createElement('select');
    genre.append(new Option(_t('Programme (terminal)'), 'terminal'), new Option(_t('Site web'), 'web')); genre.setAttribute('aria-label', _t('Genre d’agent')); nom.setAttribute('aria-label', _t('Nom de l’agent'));
    const cmd = document.createElement('input'); cmd.className = 'champ-texte'; cmd.placeholder = _t('Commande (ex. gemini) ou adresse https://…');
    const mode = document.createElement('select');
    mode.append(new Option(_t('La consigne est passée au programme'), 'argument'), new Option(_t('La consigne est copiée (à coller)'), 'presse-papiers')); mode.setAttribute('aria-label', _t('Comment donner la consigne')); cmd.setAttribute('aria-label', _t('Commande ou adresse'));
    genre.addEventListener('change', () => { mode.hidden = genre.value === 'web'; });
    const ajouter = elt('button', 'bouton petit vert', _t('Ajouter cet agent'));
    ajouter.addEventListener('click', async () => {
      const ident = (nom.value || cmd.value).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 30);
      const morceauxCmd = cmd.value.trim().split(/\s+/);
      const nouvel = genre.value === 'web' ? { id: ident, nom: nom.value.trim(), genre: 'web', url: cmd.value.trim() }
        : { id: ident, nom: nom.value.trim(), genre: 'terminal', commande: morceauxCmd[0] || '', arguments: morceauxCmd.slice(1), consigne: mode.value };
      try { d = { ...d, agents: (await envoyer('/api/agents', { agents: [...d.agents, nouvel] })).agents }; nom.value = ''; cmd.value = ''; dessiner(); toast(_t('Agent ajouté'), VERT); }
      catch (err) { toast(err.message, ROUGE); }
    });
    const l1 = elt('div', 'ligne-boutons'); l1.append(nom, genre);
    const l2 = elt('div', 'ligne-boutons'); l2.append(cmd, mode, ajouter);
    s.append(liste, l1, l2);
    return s;
  }

  // ================================================================ « Nouveau » : cerveau ou projet depuis tes modèles
  async function fenetreNouveau() {
    let d;
    try { d = await lire('/api/modeles'); } catch (err) { toast(err.message, ROUGE); return; }
    const blocs = [elt('p', 'resume', _t('Choisis un de tes modèles. Le programme copie le modèle (sans jamais le modifier), remplit les champs, crée les dossiers, puis relie le nouveau dossier au cerveau visuel.'))];
    if (!d.modeles.length) blocs.push(elt('p', 'vide-liste', _t('Aucun modèle trouvé dans Documents (dossiers _MODELE_…). Ajoute-en un dans Réglages › Modèles.')));
    const TYPES = { cerveau: _t('Nouveau cerveau (dossier)'), code: _t('Nouveau projet de code'), generique: _t('Nouveau dossier') };
    d.modeles.forEach((m) => {
      const carte = elt('button', 'carte choix-modele');
      const t = elt('div'); t.append(elt('b', '', TYPES[m.genre]), elt('small', '', m.nom));
      if (m.description) t.appendChild(elt('p', '', m.description));
      carte.appendChild(t);
      carte.addEventListener('click', () => formulaireNouveau(m, d.parent));
      blocs.push(carte);
    });
    ouvrirFenetre(_t('Nouveau'), blocs);
  }
  function champ(libelle, valeur, aide) {
    const l = elt('label', 'etiquette-champ', libelle);
    const i = document.createElement('input'); i.type = 'text'; i.className = 'champ-texte'; i.value = valeur || '';
    if (aide) i.placeholder = aide;
    l.appendChild(i);
    return [l, i];
  }
  function choixListe(libelle, options, valeur) {
    const l = elt('label', 'etiquette-champ', libelle);
    const s = document.createElement('select');
    options.forEach(([v, t]) => s.appendChild(new Option(t, v)));
    s.value = valeur;
    l.appendChild(s);
    return [l, s];
  }
  function formulaireNouveau(m, parentDefaut) {
    const blocs = [];
    const valeurs = {};
    const [lNom, iNom] = champ(_t('Nom court du dossier : '), '', m.genre === 'code' ? 'ex. MonOutil' : 'ex. Plainte_SAAQ_2026');
    blocs.push(lNom);
    if (m.genre === 'cerveau') {
      const [lS, iS] = champ(_t('En une phrase, c’est quoi ce dossier ? '), '');
      const types = Object.entries(m.presets || {}).map(([k, v]) => [k, `${k}. ${v.libelle}`]);
      const [lT, sT] = choixListe(_t('Genre de dossier : '), types.length ? types : [['4', _t('Autre')]], types.length ? types[types.length - 1][0] : '4');
      const [lO, iO] = champ(_t('Qu’est-ce que tu veux obtenir à la fin ? '), '');
      const dossiers = document.createElement('textarea'); dossiers.rows = 4;
      const majDossiers = () => { dossiers.value = ((m.presets || {})[sT.value] || { dossiers: [] }).dossiers.join('\n'); };
      sT.addEventListener('change', majDossiers); majDossiers();
      const lD = elt('label', 'etiquette-champ', _t('Dossiers 01 à 09 (un par ligne, change-les si tu veux) :')); lD.appendChild(dossiers);
      blocs.push(lS, lT, lO, lD);
      Object.assign(valeurs, { sujet: iS, type: sT, objectif: iO, dossiers });
    } else if (m.genre === 'code') {
      const [lB, iB] = champ(_t('En une phrase, à quoi sert ce projet ? '), '');
      const [lV, sV] = choixListe(_t('Dépôt GitHub (plus tard) : '), [['prive', _t('Privé')], ['public', _t('Public')]], 'prive');
      const [lOr, iOr] = champ(_t('Organisation ou compte GitHub : '), 'Sd-tech-Sol');
      const [lR, sR] = choixListe(_t('Niveau de rigueur : '), [['leger', _t('Léger (outil perso, prototype)')], ['complet', _t('Complet (public, données sensibles)')]], 'leger');
      sV.addEventListener('change', () => { sR.value = sV.value === 'public' ? 'complet' : 'leger'; });
      const audit = document.createElement('input'); audit.type = 'checkbox'; audit.checked = true;
      const lA = elt('label', 'case'); lA.append(audit, document.createTextNode(_t(' Stack pas encore choisie : préparer l’audit de réutilisation (TASK-001)')));
      blocs.push(lB, lV, lOr, lR, lA);
      Object.assign(valeurs, { but: iB, visibilite: sV, org: iOr, rigueur: sR, audit });
    }
    // dossier parent
    const [lP, iP] = champ(_t('Créer dans : '), parentDefaut);
    const parcourir = elt('button', 'bouton petit', _t('Parcourir…'));
    parcourir.addEventListener('click', async () => { try { const r = await envoyer('/api/cerveau/parcourir'); if (r.chemin) iP.value = r.chemin; } catch { iP.focus(); } });
    lP.appendChild(parcourir);
    blocs.push(lP);
    const relier = document.createElement('input'); relier.type = 'checkbox'; relier.checked = true;
    const lRel = elt('label', 'case'); lRel.append(relier, document.createTextNode(_t(' Le relier au cerveau visuel (il apparaît comme un cerveau relié)')));
    const depot = document.createElement('input'); depot.type = 'checkbox'; depot.checked = true;
    const lDep = elt('label', 'case'); lDep.append(depot, document.createTextNode(_t(' Autoriser le dépôt dans sa boîte de dépôt depuis l’interface')));
    blocs.push(lRel);
    if (m.genre === 'cerveau') blocs.push(lDep);
    // questions facultatives du questionnaire du modèle
    const reponses = {};
    if ((m.questionnaire || []).length) {
      const det = elt('details', 'questionnaire');
      det.appendChild(elt('summary', 'sous-titre', _t('Questions facultatives : réponds maintenant, ou laisse l’agent te les poser')));
      m.questionnaire.forEach((b) => {
        det.appendChild(elt('h3', 'groupe', b.titre));
        b.questions.forEach((q) => {
          const l = elt('label', 'etiquette-champ', `${q.id}. ${q.question.replace(/\s*\[[^\]]*\]/g, '')}`);
          const i = document.createElement('input'); i.type = 'text'; i.className = 'champ-texte'; i.placeholder = q.defaut ? _t("par défaut : {0}", q.defaut) : '';
          l.appendChild(i); det.appendChild(l); reponses[q.id] = i;
        });
      });
      blocs.push(det);
    }
    if (info.windows) blocs.push(elt('p', 'astuce', _t('Astuce : Windows + H pour dicter dans les champs.')));
    const creer = elt('button', 'bouton principal', _t('Créer'));
    const retour = elt('button', 'bouton petit', _t('← Autre modèle'));
    retour.addEventListener('click', fenetreNouveau);
    creer.addEventListener('click', async () => {
      creer.disabled = true;
      const champs = { nom: iNom.value };
      for (const [k, el] of Object.entries(valeurs)) champs[k] = el.type === 'checkbox' ? el.checked : el.value;
      if (champs.dossiers != null) champs.dossiers = champs.dossiers.split('\n').map((x) => x.trim()).filter(Boolean);
      const rep = Object.fromEntries(Object.entries(reponses).map(([k, el]) => [k, el.value.trim()]).filter(([, v]) => v));
      try {
        const r = await envoyer('/api/nouveau', { modele: m.id, parent: iP.value, champs, reponses: rep, relier: relier.checked, autoriser_depot: depot.checked });
        resultatNouveau(m, r);
      } catch (err) { toast(err.message, ROUGE); creer.disabled = false; }
    });
    const lb = elt('div', 'ligne-boutons fin'); lb.append(retour, creer);
    blocs.push(lb);
    ouvrirFenetre(m.genre === 'code' ? _t('Nouveau projet de code') : m.genre === 'cerveau' ? _t('Nouveau cerveau') : _t('Nouveau dossier'), blocs);
    iNom.focus();
  }
  function resultatNouveau(m, r) {
    const etatsGit = { 'initialisé (main)': _t('initialisé (main)'), échec: _t('échec'), absent: _t('absent') };
    const git = Object.hasOwn(etatsGit, r.git) ? etatsGit[r.git] : r.git;
    const blocs = [elt('p', 'resultat-test ok', _t("✓ Créé : {0}", r.chemin)),
      elt('p', 'petit-texte', _t("{0} fichier(s) copiés depuis le modèle{1}{2}.", r.copies, r.gardes ? _t(", {0} fichier(s) déjà présents gardés tels quels", r.gardes) : '', r.git ? _t(" · Git : {0} (rien sur GitHub)", git) : ''))];
    if (r.dossiers) blocs.push(elt('p', 'petit-texte', _t("Dossiers : {0}", r.dossiers.join(', '))));
    if (r.champs_restants && r.champs_restants.length) blocs.push(elt('p', 'resultat-test ko', _t("Champs encore à remplir dans : {0}", r.champs_restants.join(', '))));
    if (r.lobe_erreur) blocs.push(elt('p', 'resultat-test ko', _t("Pas relié : {0}", r.lobe_erreur)));
    blocs.push(elt('h3', 'groupe', _t('Ensuite')), elt('p', 'petit-texte', _t('Ouvre ton agent dans le nouveau dossier : il pose le reste du questionnaire et note chaque réponse au bon endroit.')));
    const ligne = elt('div', 'ligne-boutons fin');
    if (r.lobe) {
      const voir = elt('button', 'bouton petit', _t('Voir ce cerveau'));
      voir.addEventListener('click', () => { fermerFenetre(); S().choisirVue(r.lobe); });
      const agent = elt('button', 'bouton principal', _t('Ouvrir un agent pour le questionnaire…'));
      agent.addEventListener('click', () => fenetreAgent(r.lobe, r.consigne));
      ligne.append(voir, agent);
    } else {
      const copier = elt('button', 'bouton petit', _t('Copier la consigne'));
      copier.addEventListener('click', () => S().copierTexte(r.consigne));
      ligne.append(copier);
    }
    blocs.push(ligne);
    ouvrirFenetre(_t('C’est créé !'), blocs);
    S().rafraichir();
  }
  $('#btn-nouveau').addEventListener('click', fenetreNouveau);

  // ================================================================ boîte à outils IA (TASK-016)
  // Les éléments viennent de vidéos : affichés en texte brut, jamais installés ni exécutés; l'usager adopte.
  const ETAGES = { a_essayer: _t('À essayer'), adopte: _t('Adopté'), remplace: _t('Remplacé') };
  let filtreBoite = 'tout';
  async function fenetreBoite() {
    let d;
    try { d = await lire('/api/boite'); } catch (err) { toast(err.message, ROUGE); return; }
    const blocs = [elt('p', 'resume', _t('Les prompts, skills, plugins, modes et serveurs MCP tirés de tes vidéos ou ajoutés par toi. Rien n’est installé ni exécuté : tout entre « à essayer », et tu adoptes ce qui te sert. Un prompt adopté devient une consigne enregistrée.'))];
    const filtres = elt('div', 'ligne-boutons');
    const compte = (f) => d.elements.filter((x) => f === 'tout' || (f === 'reverifier' ? x.a_reverifier : x.etat === f)).length;
    [['tout', _t('Tout')], ['a_essayer', _t('À essayer')], ['adopte', _t('Adoptés')], ['reverifier', _t('À revérifier')]].forEach(([f, lib]) => {
      const b = elt('button', `etiquette bouton-etiquette${filtreBoite === f ? ' actif' : ''}`, `${lib} (${compte(f)})`);
      b.addEventListener('click', () => { filtreBoite = f; fenetreBoite(); });
      filtres.appendChild(b);
    });
    blocs.push(filtres);
    const outils = elt('div', 'ligne-boutons');
    const bAjout = elt('button', 'bouton principal petit', _t('＋ Ajouter un prompt ou un skill…')); bAjout.addEventListener('click', fenetreAjoutOutil);
    outils.appendChild(bAjout);
    const bSkill = elt('button', 'bouton petit', _t('Skill pour tous mes projets…')); bSkill.addEventListener('click', fenetreSkill);
    const bMenage = elt('button', 'bouton petit', _t('Réorganiser les catégories…')); bMenage.addEventListener('click', fenetreMenage);
    outils.append(bSkill, bMenage);
    blocs.push(outils);
    const liste = d.elements.filter((x) => filtreBoite === 'tout' || (filtreBoite === 'reverifier' ? x.a_reverifier : x.etat === filtreBoite));
    if (!d.elements.length) blocs.push(elt('p', 'vide-liste', _t('Vide pour l’instant. Ajoute un prompt ou un skill à toi, ou une vidéo qui en montre un : il apparaîtra ici.')));
    else if (!liste.length) blocs.push(elt('p', 'vide-liste', _t('Rien dans ce filtre.')));
    let genre = null;
    liste.forEach((x) => {
      if (x.genre !== genre) { genre = x.genre; blocs.push(elt('h3', 'groupe', d.libelles[genre] || genre)); }
      const carte = elt('div', 'carte element-ia');
      const tete = elt('div', 'ligne-boutons');
      tete.append(elt('b', '', x.titre), elt('span', `etiquette ${x.etat === 'adopte' ? 'sain' : ''}`, ETAGES[x.etat] || x.etat),
        elt('span', 'etiquette', x.domaine.replace(/_/g, ' ').toLowerCase()));
      if (x.version > 1) tete.appendChild(elt('span', 'etiquette', `v${x.version}`));
      if (!x.complet) tete.appendChild(elt('span', 'etiquette douteux', _t('partiel')));
      if (x.alerte.length) tete.appendChild(elt('span', 'etiquette rejete', _t('⚠ alerte')));
      if (x.a_reverifier) tete.appendChild(elt('span', 'etiquette douteux', _t('à revérifier')));
      if (x.origine === 'perso') tete.appendChild(elt('span', 'etiquette', _t('à toi')));
      carte.appendChild(tete);
      if (x.resume) carte.appendChild(elt('p', 'petit-texte', x.resume));
      if (x.alerte.length) carte.appendChild(elt('p', 'resultat-test ko', _t("Signes de consigne piégée : {0}. Lis-le avant tout.", x.alerte.join('; '))));
      if (x.remplacera) carte.appendChild(elt('p', 'petit-texte', _t('Nouvelle version : l’adopter remplacera la version précédente (gardée dans les remplacées, jamais supprimée).')));
      const ligne = elt('div', 'ligne-boutons');
      const voir = elt('button', 'bouton petit', _t('Lire'));
      voir.addEventListener('click', () => lireElement(x));
      ligne.appendChild(voir);
      if (x.etat !== 'adopte') {
        const adopter = elt('button', 'bouton principal petit', _t('Adopter'));
        adopter.addEventListener('click', () => adopterElement(x));
        ligne.appendChild(adopter);
      } else {
        const retirer = elt('button', 'bouton petit', _t('Remettre à essayer'));
        retirer.addEventListener('click', async () => { try { await envoyer('/api/boite/retirer', { chemin: x.chemin }); fenetreBoite(); } catch (e) { toast(e.message, ROUGE); } });
        ligne.appendChild(retirer);
        if (x.a_reverifier) {
          const ok = elt('button', 'bouton petit', _t('Revérifié aujourd’hui'));
          ok.addEventListener('click', async () => { try { await envoyer('/api/boite/reverifie', { chemin: x.chemin }); fenetreBoite(); } catch (e) { toast(e.message, ROUGE); } });
          ligne.appendChild(ok);
        }
      }
      if (x.sources && x.sources.length) {
        const src = elt('button', 'bouton petit', x.complet ? _t('Chercher une version plus récente') : _t('Chercher la source complète'));
        src.title = x.sources.join('\n');
        src.addEventListener('click', () => chercherSource(x, src));
        ligne.appendChild(src);
      }
      if (x.fiche) { const fiche = elt('button', 'bouton petit', _t('Fiche de la vidéo')); fiche.addEventListener('click', () => { fermerFenetre(); S().ouvrirFiche(x.fiche); }); ligne.appendChild(fiche); }
      const dossier = elt('button', 'bouton petit', _t('Ouvrir le dossier'));
      dossier.addEventListener('click', () => envoyer('/api/boite/montrer', { chemin: x.chemin }).catch((e) => toast(e.message, ROUGE)));
      ligne.appendChild(dossier);
      carte.appendChild(ligne);
      blocs.push(carte);
    });
    ouvrirFenetre(_t('Boîte à outils IA'), blocs);
  }
  function fenetreAjoutOutil() {
    const blocs = [elt('p', 'resume', _t('Colle un prompt ou un skill à toi (un SKILL.md, par exemple), ou choisis un fichier .md, .txt, .prompt, .skill ou .zip. L’IA choisit sa catégorie dans ta boîte à outils (ou en crée une) et écrit en haut à quoi il sert et comment t’en servir. Le texte est gardé tel quel, jamais installé ni exécuté.'))];
    const zone = document.createElement('textarea'); zone.rows = 10; zone.className = 'champ-texte zone-outil';
    zone.placeholder = _t('Colle ton prompt ou ton SKILL.md ici…'); zone.setAttribute('aria-label', _t('Prompt ou skill'));
    blocs.push(zone);
    const choix = document.createElement('input'); choix.type = 'file'; choix.multiple = true; choix.hidden = true;
    choix.accept = '.md,.markdown,.txt,.prompt,.mdc,.skill,.zip';
    choix.addEventListener('change', async () => { const fs = [...choix.files]; choix.value = ''; if (fs.length) { await envoyerFichiers(fs, true); fenetreBoite(); } });
    const bFichier = elt('button', 'bouton petit', _t('Choisir des fichiers…')); bFichier.addEventListener('click', () => choix.click());
    const retour = elt('button', 'bouton petit', _t('← Boîte à outils')); retour.addEventListener('click', fenetreBoite);
    const ranger = elt('button', 'bouton principal', _t('Ranger dans ma boîte à outils'));
    ranger.addEventListener('click', async () => {
      if (!zone.value.trim()) { zone.focus(); return; }
      ranger.disabled = true;
      if (await rangerOutil(zone.value.trim(), zone)) fenetreBoite(); else ranger.disabled = false;
    });
    const ligne = elt('div', 'ligne-boutons fin'); ligne.append(retour, bFichier, choix, ranger);
    blocs.push(ligne, elt('p', 'petit-texte', _t('Astuce : tu peux aussi coller un prompt dans « Apprendre », ou glisser un fichier .skill ou .prompt n’importe où sur la page.')));
    ouvrirFenetre(_t('Ajouter un prompt ou un skill'), blocs);
    zone.focus();
  }
  async function lireElement(x) {
    let d;
    try { d = await lire(`/api/boite/element?chemin=${encodeURIComponent(x.chemin)}`); } catch (e) { toast(e.message, ROUGE); return; }
    const blocs = [elt('p', 'petit-texte', x.origine === 'perso' ? _t('Texte que tu as donné, affiché tel quel. Le programme ne l’exécute jamais.') : _t('Texte tiré de la vidéo, affiché tel quel. Le programme ne l’exécute jamais.'))];
    if (x.resume) blocs.push(elt('p', 'resume', x.resume));
    if (x.alerte.length) blocs.push(elt('p', 'resultat-test ko', `⚠ ${x.alerte.join('; ')}`));
    if (!x.complet) blocs.push(elt('p', 'resultat-test ko', _t('Partiel : la vidéo n’en montre qu’une partie.')));
    const zone = elt('pre', 'texte-document contenu-element', d.contenu);
    blocs.push(zone);
    const srcs = (d.entete.sources_citees || []);
    if (srcs.length) blocs.push(elt('p', 'petit-texte', _t("Sources citées : {0}", srcs.join(' · '))));
    const ligne = elt('div', 'ligne-boutons fin');
    const retour = elt('button', 'bouton petit', _t('← Boîte à outils')); retour.addEventListener('click', fenetreBoite);
    const copier = elt('button', 'bouton petit', _t('Copier le texte')); copier.addEventListener('click', () => S().copierTexte(d.contenu));
    const emploi = elt('button', 'bouton petit', _t('Mode d’emploi')); emploi.addEventListener('click', () => { fermerFenetre(); S().ouvrirFiche(x.chemin); });
    ligne.append(retour, copier, emploi);
    if (x.etat !== 'adopte') { const a = elt('button', 'bouton principal', _t('Adopter')); a.addEventListener('click', () => adopterElement(x)); ligne.appendChild(a); }
    blocs.push(ligne);
    ouvrirFenetre(x.titre, blocs);
  }
  async function chercherSource(x, bouton) {
    bouton.disabled = true; bouton.textContent = _t('Recherche…');
    try {
      const r = await envoyer('/api/boite/source', { chemin: x.chemin });
      if (r.deja) toast(_t('La source est identique à ce que tu as déjà.'), VERT);
      else toast(r.alerte ? _t("Version {0} récupérée, ⚠ avec des signes d’alerte : lis-la avant tout.", r.version) : _t("Version {0} récupérée (à essayer).", r.version), r.alerte ? ORANGE : VERT, true);
      S().rafraichir();
      fenetreBoite();
    } catch (e) {
      bouton.disabled = false; bouton.textContent = _t('Chercher la source complète');
      toast(e.message, ROUGE, true);
    }
  }
  async function fenetreSkill() {
    let d;
    try { d = await lire('/api/boite/skill/etat'); } catch (e) { toast(e.message, ROUGE); return; }
    const ETATS_SKILL = { absent: _t('pas installé'), a_jour: _t('✓ installé, à jour'), a_mettre_a_jour: _t('installé, à mettre à jour (tes cerveaux ont changé)'), autre: _t('un autre skill porte déjà ce nom : jamais touché') };
    const blocs = [elt('p', 'resume', _t("Un skill « {0} » pour Claude Code et Codex, valable dans tous tes projets : l’agent cherche d’abord dans ton cerveau, tes cerveaux reliés et tes éléments adoptés, puis sur le web, et te propose d’ajouter au cerveau ce qui est mieux ailleurs. Il n’écrit jamais dans tes cerveaux.", d.nom))];
    d.destinations.forEach((x) => {
      const l = elt('p', `petit-texte${x.etat === 'a_jour' ? ' resultat-test ok' : x.etat === 'autre' ? ' resultat-test ko' : ''}`);
      l.append(elt('b', '', _t('{0} : ', x.agent === 'Codex et autres agents' ? _t('Codex et autres agents') : x.agent)), document.createTextNode(`${ETATS_SKILL[x.etat] || x.etat} — `), elt('code', '', x.chemin));
      blocs.push(l);
    });
    blocs.push(elt('h3', 'groupe', _t('Aperçu')), elt('pre', 'texte-document contenu-element', d.contenu));
    const ligne = elt('div', 'ligne-boutons fin');
    const retour = elt('button', 'bouton petit', _t('← Boîte à outils')); retour.addEventListener('click', fenetreBoite);
    ligne.appendChild(retour);
    const nos = d.destinations.filter((x) => x.etat === 'a_jour' || x.etat === 'a_mettre_a_jour');
    if (nos.length) {
      const ret = elt('button', 'bouton petit', _t('Retirer'));
      ret.addEventListener('click', async () => { try { await envoyer('/api/boite/skill/retirer'); toast(_t('Skill retiré')); fenetreSkill(); } catch (e) { toast(e.message, ROUGE); } });
      ligne.appendChild(ret);
    }
    if (d.destinations.some((x) => x.etat === 'absent' || x.etat === 'a_mettre_a_jour')) {
      const ins = elt('button', 'bouton principal', nos.length ? _t('Mettre à jour') : _t('Installer'));
      ins.addEventListener('click', async () => { try { await envoyer('/api/boite/skill/installer'); toast(_t('Skill installé : redémarre Claude Code ou Codex pour qu’il le voie.'), VERT, true); fenetreSkill(); } catch (e) { toast(e.message, ROUGE); } });
      ligne.appendChild(ins);
    }
    blocs.push(ligne);
    ouvrirFenetre(_t('Skill pour tous mes projets'), blocs);
  }
  async function fenetreMenage() {
    let d;
    try { d = await lire('/api/boite/menage/propositions'); } catch (e) { toast(e.message, ROUGE); return; }
    const blocs = [elt('p', 'resume', _t('Propositions pour garder la boîte bien rangée. Rien n’est déplacé sans ton clic; tout est noté au journal.'))];
    if (!d.fusions.length && !d.separer.length) blocs.push(elt('p', 'resultat-test ok', _t('✓ Rien à ranger : le classement est propre.')));
    d.fusions.forEach((f) => {
      const carte = elt('div', 'carte');
      carte.appendChild(elt('p', '', _t("{0} : « {1} » ressemble à « {2} » ({3} élément{4} à déplacer).", f.libelle, f.source.replace(/_/g, ' ').toLowerCase(), f.cible.replace(/_/g, ' ').toLowerCase(), f.elements, f.elements > 1 ? 's' : '')));
      const b = elt('button', 'bouton principal petit', _t("Fusionner dans « {0} »", f.cible.replace(/_/g, ' ').toLowerCase()));
      b.addEventListener('click', async () => { try { const r = await envoyer('/api/boite/menage/fusionner', f); toast(_t("{0} élément(s) déplacé(s)", r.deplaces), VERT); S().rafraichir(); fenetreMenage(); } catch (e) { toast(e.message, ROUGE); } });
      carte.appendChild(b);
      blocs.push(carte);
    });
    d.separer.forEach((s) => blocs.push(elt('p', 'petit-texte', _t("{0} › {1} : {2} éléments. Ce domaine devient gros : demande à ton agent de proposer des sous-domaines.", s.libelle, s.domaine.replace(/_/g, ' ').toLowerCase(), s.elements))));
    const ligne = elt('div', 'ligne-boutons fin');
    const retour = elt('button', 'bouton petit', _t('← Boîte à outils')); retour.addEventListener('click', fenetreBoite);
    ligne.appendChild(retour); blocs.push(ligne);
    ouvrirFenetre(_t('Réorganiser les catégories'), blocs);
  }
  async function adopterElement(x) {
    let confirmer = false;
    if (x.alerte.length) {
      if (!await window.S2BQuestion.confirmer(_t("Cet élément porte des signes de consigne piégée ({0}).\n\nL’as-tu lu et veux-tu vraiment l’adopter ?", x.alerte.join('; ')))) return;
      confirmer = true;
    } else if (x.genre === 'prompt') {
      if (!await window.S2BQuestion.confirmer(_t("Ce prompt vient d’une vidéo et deviendra une consigne donnée à ton agent. La détection de pièges n’est qu’indicative.\n\nL’as-tu lu en entier ?"))) return;
      confirmer = true;
    }
    try {
      const r = await envoyer('/api/boite/adopter', { chemin: x.chemin, confirmer });
      toast(r.reflexe ? _t('Adopté : il est maintenant dans tes consignes enregistrées') : _t('Adopté'), VERT);
      S().rafraichir();
      fenetreBoite();
    } catch (e) { toast(e.message, ROUGE); }
  }
  $('#btn-boite').addEventListener('click', fenetreBoite);

  // ================================================================ réglages : modèles et réflexes
  async function sectionModelesReflexes() {
    const s = elt('section', 'reglage');
    s.append(elt('h2', 'sous-titre', _t('Modèles et consignes enregistrées')),
      elt('p', 'petit-texte', _t('Modèles : les dossiers _MODELE_… de Documents sont trouvés automatiquement (jamais modifiés). Consignes enregistrées : tes consignes réutilisables, proposées dans la fenêtre Agent de chaque cerveau.')));
    let m, r;
    try { m = await lire('/api/modeles'); r = await lire('/api/reflexes'); } catch { return s; }
    m.modeles.forEach((x) => s.appendChild(elt('div', 'petit-texte', `• ${x.nom} (${x.genre}) — ${x.chemin}`)));
    const ch = document.createElement('input'); ch.className = 'champ-texte'; ch.placeholder = _t('Ajouter un modèle ailleurs : chemin du dossier');
    const parc = elt('button', 'bouton petit', _t('Parcourir…'));
    parc.addEventListener('click', async () => { try { const x = await envoyer('/api/cerveau/parcourir'); if (x.chemin) ch.value = x.chemin; } catch { ch.focus(); } });
    const aj = elt('button', 'bouton petit vert', _t('Ajouter'));
    aj.addEventListener('click', async () => { try { await envoyer('/api/modeles/ajouter', { chemin: ch.value }); toast(_t('Modèle ajouté'), VERT); chargerReglages(); } catch (err) { toast(err.message, ROUGE); } });
    const l1 = elt('div', 'ligne-boutons'); l1.append(ch, parc, aj);
    s.appendChild(l1);
    s.appendChild(elt('h3', 'groupe', _t('Consignes enregistrées')));
    const liste = elt('div');
    let reflexes = r.reflexes;
    const sauver = async (nouvelle) => {
      try { reflexes = (await envoyer('/api/reflexes', { reflexes: nouvelle })).reflexes; dessiner(); } catch (err) { toast(err.message, ROUGE); }
    };
    const dessiner = () => {
      liste.replaceChildren();
      reflexes.forEach((x, i) => {
        const l = elt('div', 'ligne-file');
        const tete = elt('div', 'tete');
        const t = elt('span', 'source'); t.append(elt('b', '', `${x.titre} : `), document.createTextNode(x.texte));
        const cp = elt('button', 'bouton petit', _t('Copier')); cp.addEventListener('click', () => S().copierTexte(x.texte));
        const del = elt('button', 'bouton petit rouge', _t('Retirer')); del.addEventListener('click', () => sauver(reflexes.filter((_, k) => k !== i)));
        const actions = elt('div', 'actions-ligne'); actions.append(cp, del);
        tete.append(t, actions); l.appendChild(tete); liste.appendChild(l);
      });
    };
    dessiner();
    const ti = document.createElement('input'); ti.className = 'champ-texte'; ti.placeholder = _t('Titre (ex. Résumé de la semaine)');
    const tx = document.createElement('input'); tx.className = 'champ-texte'; tx.placeholder = _t('Consigne (ex. Résume ce qui s’est passé cette semaine selon la chronologie)');
    const ajR = elt('button', 'bouton petit vert', _t('Ajouter la consigne'));
    ajR.addEventListener('click', () => { sauver([...reflexes, { titre: ti.value, texte: tx.value }]); ti.value = ''; tx.value = ''; });
    const imp = elt('button', 'bouton petit', _t('Importer les prompts de mes modèles'));
    imp.addEventListener('click', async () => {
      try { const x = await envoyer('/api/reflexes', { importer: true }); reflexes = x.reflexes; dessiner(); toast(_t("{0} consigne(s) importée(s)", x.importes), VERT); }
      catch (err) { toast(err.message, ROUGE); }
    });
    const l2 = elt('div', 'ligne-boutons'); l2.append(ti);
    const l3 = elt('div', 'ligne-boutons'); l3.append(tx, ajR, imp);
    s.append(liste, l2, l3);
    return s;
  }

  // ================================================================ démarrage
  function demarrerTout() {
    S().demarrer();
    chargerFile();
  }
  document.querySelectorAll('[data-windows]').forEach((e) => { e.hidden = true; });
  $('#btn-apprendre').addEventListener('click', () => {
    const v = S().vue();
    if (v && v !== 'tout' && v !== 'videos') fenetreDeposer(v);  // vue d'un cerveau relié : déposer dans sa boîte
    else S().basculerPanneau('panneau-apprendre');
  });
  $('#btn-reglages').addEventListener('click', () => S().basculerPanneau('panneau-reglages'));
  $('#btn-apparence').addEventListener('click', () => S().basculerPanneau('panneau-apparence'));
  $('#btn-journal').addEventListener('click', fenetreJournal);
  $('#btn-aide').addEventListener('click', () => S().basculerPanneau('panneau-aide'));
  $('#apprendre-envoyer').addEventListener('click', apprendreLiens);
  $('#apprendre-liens').addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) apprendreLiens(); });
  $('#apprendre-fichiers').addEventListener('change', (e) => { envoyerFichiers([...e.target.files]); e.target.value = ''; });
  document.querySelectorAll('[data-micro]').forEach((b) => b.addEventListener('click', () => {
    document.getElementById(b.dataset.micro).focus();
    toast(info.windows ? _t('Appuie sur Windows + H pour dicter dans ce champ.') : _t('Utilise la dictée de ton système pour parler au lieu de taper.'));
  }));
  (async () => {
    try { info = await lire('/api/info'); } catch { toast(_t('Le serveur du cerveau ne répond pas.'), ROUGE); return; }
    if (info.windows) document.querySelectorAll('[data-windows]').forEach((e) => { e.hidden = false; });
    if (info.pret) { demarrerTout(); return; }
    $('#assistant').hidden = false;
    assistantDossier();
  })();
})();
