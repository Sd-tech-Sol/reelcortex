/* Vue de consultation par planète. Les fiches, leur classement et leurs captures restent celles du catalogue. */
(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  const el=(tag, cls, str)=>{const e=document.createElement(tag); if(cls)e.className=cls;if(str!=null)e.textContent=str;return e;};
  const bouton=(cls,nom)=>{const b=el('button',cls,nom);b.type='button';return b;};
  const sansAccent=(s)=>String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[_-]/g,' ');
  const hash=(s)=>{let h=2166136261;for(const c of String(s))h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0;};
  const SPORTS=['athlete','gear','track'];
  const ICONES={
    sport:'M3 11v2m3-5v8m12-8v8m3-5v2M6 12h12',
    cuisine:'M4 3v6a3 3 0 0 0 6 0V3M7 3v18m11-18c-2 2-4 5-4 9h5m0-9v18',
    peche:'M3 12s3-5 8-5c4 0 6 3 6 5s-2 5-6 5c-5 0-8-5-8-5zm14 0 4-4v8l-4-4m-9-1v.1',
    camping:'M2 20 12 4l10 16zM8 20l4-7 4 7',
    musique:'M10 17V5l10-2v11M10 17c0 2-5 4-6 1-1-2 2-4 6-3m10-1c0 2-5 4-6 1-1-2 2-4 6-3',
    tech:'M8 8 4 12l4 4m8-8 4 4-4 4m-3-9-2 10',
    autre:'M12 2.5 21 8v8l-9 5.5L3 16V8l9-5.5ZM3 8l9 5 9-5m-9 5v8.5',
    livre:'M4 4h6l2 2 2-2h6v15h-6l-2 2-2-2H4zM12 6v15',
  };
  function theme(region, nom='') {
    const r=sansAccent(region), l=sansAccent(nom);
    // Précision locale : ne pas réutiliser la forêt du camping pour les nœuds de pêche.
    if(/\b(peche|fishing|leurres?|lures?)\b/.test(l))return 'peche';
    if(/\b(camping|haubans?|guyline|tarp)\b/.test(l))return 'camping';
    if(/\b(sports?|entrainement|training|fitness|workouts?|musculation)\b/.test(r))return 'sport';
    if(/\b(repas|cuisine|cooking|recipes?|recettes?|baking)\b/.test(r))return 'cuisine';
    if(/\b(peche|fishing)\b/.test(r))return 'peche';
    if(/\b(camping|outdoors?)\b/.test(r))return 'camping';
    if(/\b(music|musique|audio)\b/.test(r))return 'musique';
    if(/\b(ai|ia|tech|technology|cybersecurity|cybersecurite|programmation)\b/.test(r))return 'tech';
    return 'autre';
  }
  function pictogramme(cle){
    const svg=document.createElementNS(NS,'svg'),path=document.createElementNS(NS,'path');
    svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
    path.setAttribute('d',ICONES[cle] || ICONES.autre);svg.append(path);return svg;
  }
  const cheminImage=(n)=>typeof n?.image==='string' && n.image
    ? '/api/image?chemin='+encodeURIComponent(n.image) : '';
  const sportUrl=(n)=>'/web/atlas-sport-'+n+'.webp';
  const sportDe=(n)=>{
    const texte=sansAccent(n?.titre);
    if(/\b(force|poids|halteres?|weights?|strength|kettlebell)\b/.test(texte))return 'gear';
    if(/\b(piste|course|sprint|running|track|intervalles?)\b/.test(texte))return 'track';
    const h=hash(n?.id || n?.titre || '');
    return SPORTS[((h ^ (h >>> 16)) >>> 0) % SPORTS.length];
  };
  function visuel(n, t, teinte, hero=false) {
    const v=el('span','atlas-vignette');v.dataset.theme=t;v.setAttribute('aria-hidden','true');
    v.append(pictogramme(t));
    const hue=hash(n?.id || n?.titre || t)%80-40;
    v.style.setProperty('--rotation-couverture',hue+'deg');
    if(teinte)v.style.setProperty('--atlas-teinte',teinte);
    const capture=cheminImage(n);
    const origine=t==='sport' && hero ? sportUrl('athlete') : capture || (t==='sport' ? sportUrl(sportDe(n)) : '');
    if(origine){
      const img=el('img','');img.alt='';img.decoding='async';img.loading=hero?'eager':'lazy';
      img.addEventListener('error',()=>{
        if(t==='sport' && capture && img.getAttribute('src')===capture)img.src=sportUrl(sportDe(n));
        else img.remove();
      });
      img.src=origine;v.append(img);
    }
    return v;
  }
  function ouvrir({conteneur, region, libelle, couleur, nom, groupes, liste, mot, t, pluriel, ouvrirFiche, retour}){
    const d=el('dialog','atlas-galerie');
    const teinte=/^#[0-9a-f]{3}(?:[0-9a-f]{3})?$/i.test(couleur||'')?couleur:'';
    if(teinte)d.style.setProperty('--atlas-teinte',teinte);
    d.setAttribute('aria-labelledby','atlas-galerie-titre');
    const barre=el('header','atlas-galerie-barre'), lieu=el('div','atlas-galerie-lieu');
    const marque=el('strong','', 'ReelCortex'), ariane=el('span','',t('Atlas')+' / '+libelle);
    lieu.append(marque,ariane);
    const fermer=bouton('atlas-galerie-fermer','×');
    fermer.setAttribute('aria-label',t('Fermer la galerie'));fermer.title=t('Fermer la galerie');
    barre.append(lieu,fermer);
    const defile=el('div','atlas-galerie-defile'), hero=el('section','atlas-galerie-hero'),
      contenu=el('section','atlas-galerie-contenu'), tabs=el('div','atlas-galerie-onglets'),
      titreRang=el('div','atlas-galerie-section'), grille=el('div','atlas-galerie-grille');
    tabs.setAttribute('role','group');tabs.setAttribute('aria-label',t('Sous-catégorie'));
    const titreGrille=el('h2','',t('Fiches de la planète')), compteur=el('span',''), encore=bouton('atlas-galerie-discret atlas-galerie-suite',t('Afficher plus'));
    if(mot==='document')titreGrille.textContent=t('Documents de la planète');
    compteur.setAttribute('aria-live','polite');titreRang.append(titreGrille,compteur);
    contenu.append(tabs,titreRang,grille,encore);defile.append(hero,contenu);d.append(barre,defile);
    const SEUIL=36;
    let actuel=nom, notes=liste, limite=0, fini=false;
    const tabsDe=new Map();
    const lire=(n,b,affiche)=>{
      const haut=defile.scrollTop, gauche=defile.scrollLeft;
      const retablir=()=>defile.scrollTo({top:haut,left:gauche,behavior:'instant'});
      return ouvrirFiche(n,{conteneur:d,declencheur:b,affiche,zoom:true,retablir});
    };
    const afficherPlus=(focus=false)=>{
      const fin=Math.min(limite+SEUIL,notes.length), nouvelles=document.createDocumentFragment();
      let premiere;
      for(let i=limite;i<fin;i++){
        const n=notes[i], b=bouton('atlas-affiche');
        const image=visuel(n,theme(region,actuel),teinte);
        const bas=el('span','atlas-affiche-caption'), titre=el('strong','',n.titre), des=el('small','',n.resume || '');
        bas.append(titre);if(n.resume)bas.append(des);b.append(image,bas);
        b.addEventListener('click',()=>lire(n,b,image));
        nouvelles.append(b);if(!premiere)premiere=b;
      }
      grille.append(nouvelles);limite=fin;encore.hidden=limite>=notes.length;
      if(focus)premiere?.focus({preventScroll:false});
    };
    function afficher(label, fiches){
      actuel=label;notes=fiches;limite=0;
      for(const [nom,b] of tabsDe)b.setAttribute('aria-pressed',String(nom===label));
      compteur.textContent=pluriel(notes.length,mot);
      const vedette=notes.find((n)=>cheminImage(n)) || notes[0];
      const affiche=visuel(vedette,theme(region,label),teinte,true);
      const enTete=el('div','atlas-galerie-hero-texte');
      const titre=el('h1','',label);titre.id='atlas-galerie-titre';
      const accroche=el('span','atlas-galerie-surtitre',t('Planète {0}',libelle));
      enTete.append(accroche,titre);
      if(vedette){
        const description=el('p','',vedette.titre);
        const b=bouton('atlas-galerie-actif',t('Ouvrir la fiche vedette'));b.prepend(pictogramme('livre'));
        if(mot==='document')b.lastChild.textContent=t('Ouvrir le document vedette');
        b.addEventListener('click',()=>lire(vedette,b,affiche));
        enTete.append(description,b);
      }
      hero.replaceChildren(affiche,enTete);grille.replaceChildren();afficherPlus();
    }
    (groupes || []).forEach(([label,fiches])=>{
      if(!fiches.length || fiches[0]?.aCharger)return;
      const b=bouton('atlas-galerie-onglet',label);tabsDe.set(label,b);tabs.append(b);
      b.addEventListener('click',()=>{if(actuel!==label)afficher(label,fiches);});
    });
    tabs.hidden=tabsDe.size<2;
    function fermerGalerie({focus=true}={}){
      if(fini)return;fini=true;
      window.S2BAtlasLecture?.fermer(d,false);
      if(d.open)d.close();d.remove();
      retour?.(focus);
    }
    fermer.addEventListener('click',()=>fermerGalerie());
    encore.addEventListener('click',()=>afficherPlus(true));
    d.addEventListener('cancel',(e)=>{e.preventDefault();if(!window.S2BAtlasLecture?.actif())fermerGalerie();});
    d.addEventListener('close',()=>{if(!fini)fermerGalerie();});
    afficher(nom,liste);
    conteneur.append(d);
    try{d.showModal();}catch(e){d.remove();throw e;}
    fermer.focus({preventScroll:true});
    return {fermer:fermerGalerie};
  }
  window.S2BAtlasGalerie={ouvrir,theme,cheminImage};
})();
