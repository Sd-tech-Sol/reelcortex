"""TASK-094 : le cerveau ne passe plus de vide à plein d'un coup (les fiches naissent une à une, liens compris)."""
from pathlib import Path

JS = (Path(__file__).resolve().parents[1] / "reelcortex/web/cerveau3d.js").read_text(encoding="utf-8")


def test_ouverture_jouee_meme_sans_fiches():
    # avant : « if (E.intro && E.matN) » sautait toute l'ouverture tant que les fiches n'étaient pas arrivées
    assert "if (E.intro && E.matN)" not in JS
    assert "if (E.intro) {" in JS


def test_les_fiches_naissent_a_leur_arrivee():
    assert "function naitre(" in JS and "function suivreNaissance(" in JS
    assert "if (!E.ne && (d.neurones || []).length)" in JS  # la première arrivée des fiches
    assert "R.ouverture !== 'jamais'" in JS  # le réglage « Jamais » reste respecté


def test_les_liens_se_tracent_un_apres_l_autre():
    assert "setDrawRange(0, Math.floor(" in JS
    assert "sort((a, b) => delais[a] - delais[b])" in JS  # dans l'ordre où naissent les neurones


def test_les_regions_changent_de_teinte_en_douceur():
    assert "E.teinte" in JS and "uPeau.value.lerp(" in JS
