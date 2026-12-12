/* Lecteur de l'Atlas : déplacer temporairement le panneau existant dans un vrai dialogue. */
(() => {
  'use strict';
  let active = null;
  function fermer(dans, focus = true) {
    const e = active;
    if (!e || (dans && dans !== e.conteneur)) return;
    active = null; // Les événements de fermeture qui suivent ne peuvent pas rentrer ici.
    e.anim?.cancel();
    window.removeEventListener('s2b-panneau', e.surveiller);
    window.removeEventListener('keydown', e.echap, true);
    if (e.panneau.classList.contains('ouvert')) window.S2B.basculerPanneau('panneau-fiche', false);
    if (e.dialogue.open) e.dialogue.close();
    if (e.ancre.isConnected) e.ancre.replaceWith(e.panneau);
    else document.body.append(e.panneau);
    e.dialogue.remove();
    if (focus && e.declencheur?.isConnected) e.declencheur.focus({preventScroll:true});
    e.retablir?.();
  }
  function animer(e, retour) {
    if (!e.zoom || !e.dialogue.open || !e.dialogue.animate || window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return null;
    const a=e.declencheur?.getBoundingClientRect(), b=e.dialogue.getBoundingClientRect();
    if (!a?.width || !a.height || !b.width || !b.height || a.right<0 || a.bottom<0
        || a.left>window.innerWidth || a.top>window.innerHeight) return null;
    const petit={transform:'translate('+(a.left-b.left)+'px,'+(a.top-b.top)+'px) scale('+a.width/b.width+','+a.height/b.height+')',opacity:.56};
    const grand={transform:'none',opacity:1};
    return e.dialogue.animate(retour?[grand,petit]:[petit,grand], {
      duration:retour?260:355,easing:'cubic-bezier(.22,.73,.17,1)',fill:retour?'forwards':'none'
    });
  }
  function demanderFermeture(e) {
    if (active!==e || e.fermeture) return;
    e.anim?.cancel();
    e.retablir?.();
    const animation=animer(e,true);
    if (!animation) { fermer(); return; }
    e.fermeture=true;e.anim=animation;
    const finir=()=>{if(active===e)fermer();};
    animation.finished.then(finir,finir);
  }
  async function ouvrir({ conteneur = document.fullscreenElement || document.body, declencheur = document.activeElement, charger, zoom = false, affiche, retablir } = {}) {
    if (active || !conteneur?.isConnected || !charger) return false;
    const panneau = document.getElementById('panneau-fiche');
    if (!panneau || !window.S2B) return false;
    if (panneau.classList.contains('ouvert')) window.S2B.basculerPanneau('panneau-fiche', false);
    const dialogue = document.createElement('dialog');
    dialogue.className='atlas-lecture-fiche';
    dialogue.setAttribute('aria-labelledby','fiche-titre');
    if (zoom) dialogue.style.transformOrigin='top left';
    if (affiche?.cloneNode) {
      dialogue.classList.add('atlas-lecture-illustree');
      dialogue.append(affiche.cloneNode(true));
    }
    const ancre = document.createComment('emplacement panneau fiche');
    panneau.before(ancre);
    dialogue.append(panneau);
    conteneur.append(dialogue);
    const e = { conteneur, declencheur, panneau, dialogue, ancre, zoom, retablir };
    active = e;
    e.surveiller = ({ detail }) => {
      if (active===e && detail?.id==='panneau-fiche' && !detail.ouvert) fermer();
    };
    e.echap = (ev) => {
      if (ev.key !== 'Escape' || active!==e) return;
      ev.preventDefault();
      ev.stopImmediatePropagation();
      demanderFermeture(e);
    };
    window.addEventListener('s2b-panneau', e.surveiller);
    window.addEventListener('keydown', e.echap, true);
    dialogue.addEventListener('cancel', (ev) => { ev.preventDefault(); demanderFermeture(e); });
    if (zoom) dialogue.addEventListener('click', (ev) => {
      if (!ev.target.closest?.('[data-fermer="panneau-fiche"]')) return;
      ev.preventDefault();ev.stopImmediatePropagation();demanderFermeture(e);
    }, true);
    dialogue.addEventListener('keydown', (ev) => {
      // Les raccourcis de caméra et de résultats du graphe ne contrôlent pas le lecteur.
      ev.stopPropagation();
    });
    try {
      const valable = () => active===e && e.conteneur.isConnected;
      const ok = await charger(valable);
      if (!valable()) return false;
      if (ok === false || !panneau.classList.contains('ouvert')) { fermer(); return false; }
      dialogue.showModal();
      e.retablir?.();
      e.anim=animer(e,false);
      panneau.scrollTop=0;
      panneau.querySelector('[data-fermer="panneau-fiche"]')?.focus({preventScroll:true});
      return true;
    } catch (err) {
      if (active===e) fermer();
      console.warn('Atlas lecture :',err);
      return false;
    }
  }
  window.S2BAtlasLecture = { ouvrir, fermer, actif:()=>!!active };
})();