/* Mondes entièrement locaux : plans stables par cerveau, catégorie et planète. */
(() => {
  'use strict';
  const propre = (x) => String(x ?? '').toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu, '');
  const peche = /\b(?:peche|peches|pecheurs?|fishing|angling|fishery|leurres?|lures?|appats?|bait|tackle|hamecons?)\b/;
  const camping = /\b(?:camping|campement|campground|campcraft|outdoors|haubans?|tente|tent)\b/;
  const themes = [
    ['peche', peche, 188],
    ['cuisine', /cuisine|recette|cooking|bakery|boulanger|patisser|gastronom/, 41],
    ['refuge', /camping|outdoors|plein.air|foret|randon|hiking|peche|fishing/, 137],
    ['laboratoire', /cyber|robot|artificial intelligence|\bia\b|informat|technolog|scien|\bstem\b|electron|astrono|espace/, 250],
    ['atelier', /bricolage|\bdiy\b|bois|woodworking|artisan|repar|plomberie|mecani|garage/, 29],
    ['studio', /musique|music|audio|cinema|photogra|danse|chanson|guitar|piano|podcast|instrument|sound/, 304],
    ['serre', /jardin|garden|horti|botan|plant|legum|potager|floral/, 149],
    ['arena', /sport|workout|fitness|athlet|basket|hockey|soccer|entrainement|\byoga\b/, 14],
    ['galerie', /art\b|artis|design|dessin|paint|peinture|sculpture|illustrat|mode|fashion|museum/, 328],
    ['observatoire', /voyage|travel|geograph|nature|meteo|weather|architecture|patrimoine|urban/, 198],
    ['archives', /histoi|history|livre|book|lecture|language|langue|fi[nn]ance|budget|compta/, 221]
  ];
  const connus = {
    '01_COOKING_RECIPES':'cuisine','02_CAMPING_OUTDOORS':'refuge','03_CYBERSECURITY':'laboratoire',
    '04_AI_TECHNOLOGY':'laboratoire','05_DIY_HOME':'atelier'
  };
  const profils = {
    peche: ['arc','verriere','plat'], cuisine: ['arc','pignon','verriere'], refuge: ['pignon','pignon','arc'],
    laboratoire: ['gradins','verriere','plat'], atelier: ['pignon','gradins','plat'],
    studio: ['gradins','arc','plat'], serre: ['verriere','arc','pignon'],
    arena: ['arc','gradins','plat'], galerie: ['verriere','gradins','plat'],
    observatoire: ['arc','verriere','gradins'], archives: ['arc','pignon','plat']
  };
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  function h32(texte) {
    let h = 2166136261;
    for (const c of String(texte)) h = Math.imul(h ^ c.codePointAt(0), 16777619);
    h = Math.imul(h ^ h >>> 16, 0x7feb352d);
    h = Math.imul(h ^ h >>> 15, 0x846ca68b);
    return (h ^ h >>> 16) >>> 0;
  }
  function rgb(h,s,l) {
    const a = s*Math.min(l,1-l), f = (n) => {
      const k = (n+(h%360+360)%360/30)%12;
      return Math.round(255*(l-a*Math.max(-1,Math.min(k-3,9-k,1))));
    };
    return (f(0)<<16)|(f(8)<<8)|f(4);
  }
  function parCategorie(categorie, planete, libelle) {
    const sous = propre(planete).replace(/_/g,' ');
    // Une sous-catégorie explicitement dédiée à la pêche ne prend pas le camping de son parent.
    if (peche.test(sous)) return 'peche';
    if (camping.test(sous)) return 'refuge';
    for (const texte of [categorie, libelle]) {
      const x=propre(texte).replace(/_/g,' ');
      if (peche.test(x)) return 'peche';
    }
    if (Object.hasOwn(connus,categorie)) return connus[categorie];
    for (const texte of [categorie, libelle, planete]) {
      const cible = propre(texte).replace(/_/g,' ');
      const correspondance = themes.find(([,r])=>r.test(cible));
      if (correspondance) return correspondance[0];
    }
    return 'archives';
  }
  function planMonde(identite, categorie, planete, libelle) {
    const racine = JSON.stringify(['reelcortex-atlas-v1', identite || 'public', categorie, planete]);
    const u = (champ) => h32(racine+'|'+champ)/4294967296;
    const type = parCategorie(categorie,planete,libelle);
    const theme = themes.find(([id])=>id===type);
    const teinte = (theme[2]+(u('teinte')-.5)*(type==='archives'?245:88)+360)%360;
    const tailleFenetre = 4+Math.floor(u('fenetres')*5);
    const facades = profils[type];
    const toit = facades[Math.floor(u('toit')*facades.length)];
    const ordre = [0,1,2,3];
    for (let i=3;i>0;i--) {
      const j=Math.floor(u('ordre-'+i)*(i+1));
      [ordre[i],ordre[j]]=[ordre[j],ordre[i]];
    }
    return {
      id: h32(racine+'|plan').toString(16)+h32(racine+'|matiere').toString(16),
      seed:h32(racine+'|texture'), type, toit, ordre,
      teinte, tailleFenetre, hauteur:.48+u('hauteur')*1.08,
      pente: .65+u('pente')*.64, rive: u('rive')*6.28,
      terrasse: 6+Math.floor(u('terrasse')*9),
      inverse:u('chemin')>.5?-1:1,
      lampes:2+Math.floor(u('lampes')*3),
      verriere: u('verriere')>.42,
      rainure:Math.floor(u('rainure')*4),
      repere:Math.floor(u('repere')*3),
      sol:rgb(teinte,.24+u('sol')*.2,.22+u('clair')*.17),
      murs:rgb(teinte+11,.26+u('murs')*.22,.16+u('contraste')*.13),
      couverture:rgb(teinte-13,.30,.22+u('couverture')*.18),
      bois:rgb(20+u('bois')*29,.22+u('saturation')*.24,.37+u('matiere')*.15),
      accent:rgb(teinte+30+u('accent')*46,.58,.64+u('eclat')*.13),
      horizon:rgb(teinte,.38,.26+u('horizon')*.17),
      variations: [u('decor-0'),u('decor-1'),u('decor-2'),u('decor-3')]
    };
  }
  function secours() {
    const cle='reelcortex-atlas-personnalisation-locale';
    try {
      const stock=localStorage.getItem(cle);
      if (/^[0-9a-f]{32}$/.test(stock || '')) return stock;
      const flux=crypto.getRandomValues(new Uint8Array(16));
      const valeur=Array.from(flux,x=>x.toString(16).padStart(2,'0')).join('');
      localStorage.setItem(cle,valeur);
      return valeur;
    } catch { return 'reelcortex-atlas-secours-local'; }
  }
  function hauteurToit(plan,fraction) {
    const x=clamp(Math.abs(fraction),0,1);
    switch (plan.toit) {
      case 'pignon': return plan.hauteur*(1-x)**plan.pente;
      case 'gradins': return plan.hauteur*Math.max(0,Math.min(.93, (1-x)*1.55));
      case 'plat': return plan.hauteur*.37*(x>.86?(1-x)/.14:1);
      case 'verriere': return plan.hauteur*(1-x**2.4);
      default: return plan.hauteur*Math.sqrt(Math.max(0,1-x*x));
    }
  }
  window.S2BAtlasGeneration={planMonde,secours,hauteurToit};
})();
