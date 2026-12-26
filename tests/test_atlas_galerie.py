"""L’Atlas ouvre la galerie manuellement et garde sa visite 3D automatique."""
from pathlib import Path
import json
import shutil
import subprocess

import pytest

R = Path(__file__).resolve().parents[1]
W = R / "reelcortex" / "web"


def test_galerie_local_theme_and_media():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node absent")
    js = r"""
const assert=require('node:assert/strict'), vm=require('node:vm'), fs=require('node:fs');
const window={};
vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),{window});
const G=window.S2BAtlasGalerie;
assert.equal(G.theme('06_SPORT_ENTRAINEMENT','Nouveaux exercices'),'sport');
assert.equal(G.theme('02_CAMPING_OUTDOORS','Nœuds de pêche'),'peche');
assert.equal(G.theme('02_CAMPING_OUTDOORS','Nœuds de camping'),'camping');
assert.equal(G.theme('07_CERAMIQUE','Modelage inédit'),'autre');
assert.equal(G.cheminImage({image:'06_SPORT/img/une note/01.webp'}),'/api/image?chemin=06_SPORT%2Fimg%2Fune%20note%2F01.webp');
assert.equal(G.cheminImage({}), '');
"""
    subprocess.run([node, "-e", js, str(W / "atlas_galerie.js")], check=True, timeout=20)
    assert all((W / f"atlas-sport-{n}.webp").read_bytes()[8:12] == b"WEBP" for n in ("athlete", "gear", "track"))


def test_entree_galerie_et_retour_lecture_restent_separes_de_la_veille():
    atlas = (W / "atlas.js").read_text(encoding="utf-8")
    html = (W / "index.html").read_text(encoding="utf-8")
    en = json.loads((R / "reelcortex" / "langues" / "en.json").read_text(encoding="utf-8"))
    assert html.index("atlas_galerie.js") < html.index('"/web/atlas.js"')
    assert "atlas_galerie.css" in html
    assert "ouvrirGalerie()" in atlas and "ouvrirDiorama({ auto" in atlas
    assert "etat.galerie?.fermer" in atlas
    for label in ("Ouvrir la galerie", "Fermer la galerie", "Fiches de la planète", "Ouvrir la fiche vedette"):
        assert label in en and label != en[label]

def test_photos_et_style_sont_servis_localement():
    from fastapi.testclient import TestClient
    from reelcortex.serveur import creer_app

    client = TestClient(creer_app(None), base_url="http://127.0.0.1:8765")
    for nom in ("atlas-sport-athlete.webp", "atlas-sport-track.webp", "atlas-sport-gear.webp", "atlas_galerie.css"):
        res = client.get("/web/" + nom)
        assert res.status_code == 200
        assert res.content == (W / nom).read_bytes()


def test_console_et_fermeture_galerie_sont_epurees():
    atlas = (W / "atlas.js").read_text(encoding="utf-8")
    galerie = (W / "atlas_galerie.js").read_text(encoding="utf-8")
    survol = atlas.split("canvas.addEventListener('pointermove'", 1)[1].split("canvas.addEventListener('pointerdown'", 1)[0]
    assert "panneau(" not in survol  # ne pas écraser les destinations au passage de la souris
    assert "barre.append(lieu,fermer)" in galerie
    assert "Fermer la galerie" in galerie and "Explorer en 3D" not in galerie
    retour = atlas.split("const retour=(focus)=>", 1)[1].split("bulle.hidden=true;", 1)[0]
    assert "distanceRetour" in retour and "vuePlanete(" not in retour


def test_colonne_fermee_et_selection_de_planete_sans_galerie():
    atlas = (W / "atlas.js").read_text(encoding="utf-8")
    trajet = atlas.split("async function allerPlanete(", 1)[1].split("canvas.addEventListener('wheel'", 1)[0]
    assert "vuePlanete(region, nom, liste);" in trajet
    assert "ouvrirGalerie" not in trajet and "ouvrirDiorama" not in trajet
    assert "colonneOuverte: false" in atlas
    assert "consoleP.hidden = !repliable || !etat.colonneOuverte;" in atlas
    assert "w > 900 && !consoleP.hidden" in atlas
    assert "canvas.setAttribute('role', 'button');" in atlas
    assert "['Enter', ' '].includes(ev.key)" in atlas
    assert "panneau(null, [], []);" in atlas


def test_zoomer_sur_une_planete_ouvre_la_galerie_et_jamais_la_vue_au_sol():
    """TASK-106 : à la main, une planète mène à sa galerie; la vue au sol reste réservée à la veille et au parcours guidé."""
    atlas = (W / "atlas.js").read_text(encoding="utf-8")
    roulette = atlas.split("canvas.addEventListener('wheel'", 1)[1].split("function etoileAuCentre(", 1)[0]
    assert "ouvrirGalerie()" in roulette
    assert "ouvrirDiorama" not in roulette
