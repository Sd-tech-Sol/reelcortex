/* Versions d'avant d'une fiche (TASK-145) : une IA l'a modifiée, l'ancienne est gardée, et on y revient d'un bouton.
 * Repliées au bas de la fiche; rien ne s'affiche quand il n'y en a pas. Seulement sur l'ordinateur principal.
 */
(() => {
  'use strict';
  const elt = (tag, cls, texte) => { const e = document.createElement(tag); if (cls) e.className = cls; if (texte != null) e.textContent = texte; return e; };
  const quand = (iso) => { try { return new Date(iso).toLocaleString(document.documentElement.lang || 'fr', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' }); } catch { return iso; } };
  const lire = async (url, options) => { const r = await fetch(url, { cache: 'no-store', ...options }), d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(d.detail || String(r.status)); return d; };
  const VERT = '#5dd39e', ROUGE = '#ef5b5b';

  function afficher(chemin, fiche) {
    document.querySelector('#fiche-versions')?.remove();
    const n = (fiche && fiche.versions) || 0; if (!chemin || !n) return;
    const e = fiche.entete || {}, d = elt('details', 'fiche-versions'); d.id = 'fiche-versions';
    d.append(elt('summary', '', e.modifie_par ? _t('Modifiée par {0} · versions d’avant ({1})', e.modifie_par, n) : _t('Versions d’avant ({0})', n)));
    const corps = elt('div'); d.append(corps);
    d.addEventListener('toggle', async () => {
      if (!d.open || corps.firstChild) return;
      try { (await lire(`/api/versions?chemin=${encodeURIComponent(chemin)}`)).versions.forEach((v) => corps.append(ligne(chemin, v))); }
      catch (err) { corps.append(elt('p', 'resultat-test ko', err.message)); }
    });
    (document.querySelector('#fiche-liees') || document.querySelector('#fiche-contenu')).after(d);
  }

  function ligne(chemin, v) {
    const z = elt('div', 'fiche-version'), tete = elt('div', 'fiche-version-tete'), diff = elt('div', 'fiche-version-diff'); diff.hidden = true;
    const quoi = elt('span', '', _t('Avant le changement du {0}, par {1}', quand(v.quand), v.par));
    if (v.origine) { quoi.append(' '); quoi.append(elt('b', 'fiche-version-origine', _t('Texte d’avant les IA'))); }
    tete.append(quoi);
    const voir = elt('button', 'bouton petit', _t('Voir la différence')), remettre = elt('button', 'bouton petit', _t('Remettre cette version'));
    voir.type = remettre.type = 'button'; voir.setAttribute('aria-expanded', 'false');
    const url = `chemin=${encodeURIComponent(chemin)}&version=${encodeURIComponent(v.id)}`;
    voir.addEventListener('click', async () => {
      diff.hidden = !diff.hidden; voir.setAttribute('aria-expanded', String(!diff.hidden));
      if (diff.hidden || diff.firstChild) return;
      try {
        const { lignes } = await lire(`/api/versions/comparer?${url}`);
        diff.append(elt('p', 'petit', lignes.length ? _t('En la remettant, le rouge s’en va et le vert revient.') : _t('Aucune différence avec la fiche actuelle.')));
        lignes.forEach((l) => diff.append(elt('div', l[0] === '-' ? 'moins' : l[0] === '+' ? 'plus' : '', `${l[0] === '-' ? '− ' : l[0] === '+' ? '+ ' : ''}${l.slice(1)}`)));
      } catch (err) { diff.append(elt('p', 'resultat-test ko', err.message)); }
    });
    remettre.addEventListener('click', async () => {
      if (!await window.S2BQuestion.confirmer(_t('Remettre cette version ? La fiche actuelle est gardée elle aussi : tu pourras y revenir.'), { oui: _t('Remettre') })) return;
      remettre.disabled = true;
      try {
        await lire('/api/versions/remettre', { method: 'POST', headers: { 'X-S2B': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ chemin, version: v.id }) });
        window.S2B.toast(_t('Version remise'), VERT); await window.S2B.ouvrirFiche(chemin); window.S2B.rafraichir();
      } catch (err) { window.S2B.toast(err.message, ROUGE); remettre.disabled = false; }
    });
    tete.append(voir, remettre); z.append(tete, diff); return z;
  }
  window.S2BVersions = { afficher };
})();
