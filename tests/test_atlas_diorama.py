"""Atlas immersif dans l’application : parcours, mouvements et ressources locales."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "reelcortex" / "web"


def test_mouvement_dans_le_pavillon_et_camera_3d():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r"""
import assert from 'node:assert/strict';
const M = await import(process.argv[1]);
const v=M.entreeVisiteur();
const y=v.z;
for(let i=0;i<150;i++) M.deplacer(v,1,1,.06);
assert.ok(v.z < y);
assert.equal(v.z,M.SOL.zmin);
assert.equal(v.x,M.SOL.xmax);
M.regarder(v,[-2.3,2.1,v.z]);
assert.ok(M.direction(v)[0]<-.9);
for(let i=0;i<150;i++) M.orienter(v,4,-1);
assert.ok(Math.abs(v.lacet)<=Math.PI && v.site===-1.08);
assert.ok(M.direction(v).every(Number.isFinite));
"""
    subprocess.run([node, "--input-type=module", "-e", js, (WEB/"atlas_visite.js").as_uri()], check=True, timeout=15)


def test_chaque_planete_avec_fiches_a_une_galerie_et_le_diorama_reste_en_veille():
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    planete = atlas.split("function vuePlanete(", 1)[1].split("function ouvrirDiorama(", 1)[0]
    assert "if (liste.length)" in planete and "ouvrirGalerie()" in atlas
    assert "panneau(null, [], []);" in planete and ".map(lienFiche)" not in planete
    assert "ouvrirDiorama({ auto:" in atlas
    assert "Explorer dans BrainCraft" not in planete
    assert "S2BAtlasRelief?.modele" in planete
    assert "visiterDioramaEnVeille(tr)" in atlas and "ouvrirFiche: ouvrirN" in atlas


def test_diorama_assets_locaux_et_labels_anglais():
    from fastapi.testclient import TestClient
    from reelcortex.serveur import creer_app

    client = TestClient(creer_app(None), base_url="http://127.0.0.1:8765")
    for nom in ("atlas_diorama.js", "atlas_lecture.js", "atlas_galerie.js", "atlas_diorama_logiciel.js", "atlas_visite.js", "atlas_relief.js", "atlas_ingredients.js", "atlas_decors.js"):
        res = client.get("/web/" + nom)
        assert res.status_code == 200
        assert "javascript" in res.headers["content-type"]
        assert res.content == (WEB / nom).read_bytes()
    en = json.loads((ROOT / "reelcortex/langues/en.json").read_text(encoding="utf-8"))
    assert en["Explorer le diorama 3D"] == "Explore the 3D diorama"
    assert en["Atterrir"] == "Land"

def test_balise_visible_et_actions_du_parcours():
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    vue = atlas.split("function vuePlanete(", 1)[1].split("function ouvrirDiorama(", 1)[0]
    assert "etat.surfaceClic = sol" in vue
    assert "devant.distance + .015 < h.distance" in atlas
    assert "p.type === 'diorama' || p.type === 'batiment') ouvrirGalerie()" in atlas
    guide = (WEB / "atlas_diorama.js").read_text(encoding="utf-8")
    assert "Prendre la main" in guide and "terminerGuide(true)" in guide and "if (fiches && vedette) montrer(vedette)" in guide


def test_lecture_dans_le_meme_monde_sans_detruire_la_scene():
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    assert "piloteAtelier && !accueilPiloteJoue" in atlas
    guide = (WEB / "atlas_diorama.js").read_text(encoding="utf-8")
    assert "ouvrirFiche(fiche, { conteneur:p, declencheur:b })" in guide
    assert "detruire(false); ouvrirFiche" not in guide


def test_orbite_bornee_et_toutes_les_fiches_dans_la_piece():
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    assert "MAX_REPERES_ORBITE = 96" in atlas
    assert "accesPlanetes" in atlas and "Fiches sans sous-catégorie" in atlas
    diorama = (WEB / "atlas_diorama.js").read_text(encoding="utf-8")
    assert "const fiches = poste ? poste.fiches : planete.liste" in diorama
    assert "window.S2BAtlasStyles?.actuel()?.palette" in diorama


def test_veille_partage_la_meme_visite_avec_les_autres_ecrans():
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    assert "visiteMode: etat.visite3D?.mode" in atlas
    assert "visiterDioramaEnVeille(null, p.visiteDebut)" in atlas

def test_ni_panneau_superpose_ni_blocage_sans_webgl():
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    assert "La 3D est indisponible" in atlas
    assert "basculerPanneau?.(p.id, false)" in atlas
