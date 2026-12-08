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
