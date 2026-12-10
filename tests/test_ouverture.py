"""Page d'ouverture (TASK-038) : chargée tôt, passable, désactivable, nourrie par le graphe."""
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "reelcortex" / "web"


def test_ouverture_chargee_avant_les_bibliotheques():
    page = (WEB / "index.html").read_text(encoding="utf-8")
    assert page.index("/web/i18n.js") < page.index("/web/ouverture.js") < page.index("/web/vendor/cerveau-libs.js")


def test_ouverture_passable_desactivable_et_sans_innerhtml():
    js = (WEB / "ouverture.js").read_text(encoding="utf-8")
    for attendu in ("s2b-ouverture", "sessionStorage", "prefers-reduced-motion", "keydown", "Passer ›", "s2b-graphe"):
        assert attendu in js
    assert "innerHTML" not in js and "eval(" not in js
    assert "s2b-graphe" in (WEB / "app.js").read_text(encoding="utf-8")
    assert "S2BOuverture" in (WEB / "atelier.js").read_text(encoding="utf-8")


def test_ouverture_attend_le_clic():
    js = (WEB / "ouverture.js").read_text(encoding="utf-8")
    assert "if (s * 1000 >= DUREE) attendre();" in js and "DUREE) finir()" not in js
    assert "_t('Atlas')" in js and "_t('Graphe')" in js and "ouverture-prete" in js and "loin: () => jouer(true, true)" in js
    assert "S2BAtlas.ouvrir()" in js and "'wheel'" in js  # zoomer sur l'étoile = plonger dans l'Atlas (TASK-050)
    assert ".ouverture.ouverture-prete .ouverture-choix" in (WEB / "style.css").read_text(encoding="utf-8")


def test_retour_a_la_presentation():
    """Reculer tout au loin dans l'Atlas (ou Échap à la carte du ciel, ou le logo) ramène à l'étoile centrale."""
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    assert "function versPresentation()" in atlas and "etat.recul >= 3" in atlas
    assert "S2BOuverture.loin" in (WEB / "app.js").read_text(encoding="utf-8")


def test_rejouee_a_chaque_chargement_sauf_rechargements_de_l_appli():
    """F5 rejoue l'ouverture (demande de OWNER); 2D/3D, langue, cerveau, apparence et mise à jour la sautent."""
    js = (WEB / "ouverture.js").read_text(encoding="utf-8")
    assert "sessionStorage.setItem(CLE, 'vu')" not in js and "sauterProchaine" in js
    for f in ("app.js", "atelier.js", "maj.js"):
        texte = (WEB / f).read_text(encoding="utf-8")
        assert texte.count("location.reload()") == texte.count("S2BOuverture.sauterProchaine()"), f


def test_rien_ne_se_dessine_sous_la_presentation():
    """Animation saccadée : le graphe se dessinait dessous. Il attend maintenant la fin de la présentation."""
    app, ouv = (WEB / "app.js").read_text(encoding="utf-8"), (WEB / "ouverture.js").read_text(encoding="utf-8")
    assert "if (!etat.mode3d || etat.pauses.size) return;" in app
    assert "etat.pauses.add('ouverture')" in app
    assert "pauserRendu(false, 'ouverture')" in ouv and "pauserRendu(true, 'ouverture')" in ouv
