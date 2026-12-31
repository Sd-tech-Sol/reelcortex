"""TASK-129 : l'égaliseur du cerveau (lumière, activité, ambiances)."""
import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
WEB = RACINE / "reelcortex" / "web"
SCENE = (WEB / "cerveau3d.js").read_text(encoding="utf-8")
PANNEAU = (WEB / "cerveau3d_egaliseur.js").read_text(encoding="utf-8")
CLES = re.findall(r"(\w+): \d+", re.search(r"const EQ = \{([^}]*)\}", SCENE)[1])


def test_chaque_curseur_agit_sur_le_cerveau():
    assert len(CLES) == 11
    for cle in CLES:
        assert re.search(rf"\['{cle}', _t\(", PANNEAU), f"{cle} : pas de curseur"
        assert f"eq('{cle}')" in SCENE, f"{cle} : le curseur ne ferait rien"


def test_les_ambiances_pretes_sont_valides_et_differentes():
    bloc = PANNEAU[PANNEAU.index("const PRETES"):PANNEAU.index("].map(")]
    pretes = re.findall(r"\['(\w+)', _t\(.*?\), _t\(.*?\), \{([^}]*)\}\]", bloc)
    assert [i for i, _ in pretes] == ["equilibre", "douce", "fiches", "dentelle", "vivante", "calme"]
    vues = set()
    for ident, corps in pretes:
        v = {k: int(n) for k, n in re.findall(r"(\w+): (\d+)", corps)}
        assert set(v) <= set(CLES) and all(0 <= n <= 200 for n in v.values()), ident
        vues.add(json.dumps(v, sort_keys=True))
        # OWNER a signalé trois fois que ça éblouit : aucune ambiance ne monte à la fois les points et la lueur
        assert not (v.get("points", 100) > 100 and v.get("lueur", 100) > 90), ident
    assert len(vues) == 6 and pretes[0][1].strip() == ""  # « Équilibré » = d'origine


def test_les_anciens_reglages_sont_repris_et_bornes():
    assert "douce: { tout: 65 }" in SCENE and "calme: { courants: 50 }" in SCENE and "r.rotation === false ? { mouvement: 0 }" in SCENE
    assert "Math.max(0, Math.min(200" in SCENE  # une valeur abîmée ne casse pas le cerveau


def test_le_cerveau_reste_visible_pendant_le_reglage():
    assert "C.decaler(" in PANNEAU and "setViewOffset" in SCENE
    css = (WEB / "cerveau3d_egaliseur.css").read_text(encoding="utf-8")
    assert ".c3d-eq { position: absolute" in css and "max-height: 48%" in css
    assert "innerHTML" not in PANNEAU  # le nom d'une ambiance est du texte, jamais du code


def test_le_point_d_attente_s_eteint():
    css = (WEB / "cerveau3d.css").read_text(encoding="utf-8")
    assert ".c3d.c3d-pret .c3d-attente { opacity: 0; animation: none; }" in css


def test_les_rayons_sont_eteints_au_depart():
    """TASK-131, OWNER : « les rayons de lumière de haut en bas, ça fait trop »."""
    assert "rayons: 0," in SCENE and "rayons:" not in PANNEAU  # aucune ambiance prête ne les rallume
    assert "2.6 * eq('rayons')" in SCENE and "if (uForce <= 0.0)" in SCENE
