"""TASK-093 : comme les téléchargements d'un navigateur, une vidéo apprise s'ouvre tout de suite depuis Apprendre
(liste « Apprises récemment » en haut, bouton « Ouvrir la fiche ») et depuis l'avis « nouvelle fiche » (bouton Ouvrir)."""
from __future__ import annotations

import json
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "reelcortex" / "web"


def test_apprises_en_haut_avec_ouvrir():
    js = (WEB / "atelier.js").read_text(encoding="utf-8")
    groupes = js[js.index("const groupes = [['fait'"):]
    assert groupes.index("'fait'") < groupes.index("'a_faire'") < groupes.index("'echec'")
    assert "sort((a, b) => recent(b).localeCompare(recent(a)))" in js  # la plus récente d'abord
    assert "_t('Ouvrir la fiche')" in js and "S().ouvrirFiche(e.fiche)" in js
    assert "if (statut === 'fait' && partage) liste.appendChild(partage);" in js  # les chiffres viennent après


def test_avis_nouvelle_fiche_a_un_bouton_ouvrir():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert "function toast(texte, couleur, grand, action)" in js
    assert "e.chemin ? { libelle: _t('Ouvrir'), fn: () => ouvrirFiche(e.chemin) } : null" in js
    en = json.loads((WEB.parent / "langues" / "en.json").read_text(encoding="utf-8"))
    assert en["Ouvrir la fiche"] == "Open the note" and en["Ajouts récents"] == "Recently added"


def test_on_rouvre_toujours_sur_son_propre_cerveau():
    """OWNER, 2026-12-29 : rouvert sur un cerveau relié, l'accueil disait « 0 fiches »; il a cru ses fiches perdues (TASK-126)."""
    app = (WEB / "app.js").read_text(encoding="utf-8")
    assert "localStorage.getItem('s2b-vue') === 'videos' ? 'videos' : 'tout'" in app
    assert "localStorage.setItem('s2b-vue', v === 'videos' ? v : 'tout')" in app
    cerveau = (WEB / "cerveau3d.js").read_text(encoding="utf-8")
    assert cerveau.index("else if (E.vueLobe)") < cerveau.index("_t('Ton cerveau : ')")
