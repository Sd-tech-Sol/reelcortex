"""Pilote isolé de Boulangerie : périmètre et assets réellement servis."""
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


def test_chaque_planete_avec_fiches_a_un_diorama_et_le_mode_classique_reste():
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    planete = atlas.split("function vuePlanete(", 1)[1].split("function ouvrirDiorama(", 1)[0]
    assert planete.count("if (piloteAtelier && liste.length)") == 2 and "Explorer le diorama 3D" in planete
    assert "Explorer dans BrainCraft" in planete
    assert "(piloteAtelier && window.S2BAtlasRelief?.modele" in planete
    assert "visiterDioramaEnVeille(tr)" in atlas and "ouvrirN(n);" in atlas


def test_diorama_assets_locaux_et_labels_anglais():
    from fastapi.testclient import TestClient
    from reelcortex.serveur import creer_app

    client = TestClient(creer_app(None), base_url="http://127.0.0.1:8765")
    for nom in ("atlas_diorama.js", "atlas_diorama_logiciel.js", "atlas_visite.js", "atlas_relief.js", "atlas_ingredients.js", "atlas_decors.js"):
        res = client.get("/web/" + nom)
        assert res.status_code == 200
        assert "javascript" in res.headers["content-type"]
        assert res.content == (WEB / nom).read_bytes()
    en = json.loads((ROOT / "reelcortex/langues/en.json").read_text(encoding="utf-8"))
    assert en["Explorer le diorama 3D"] == "Explore the 3D diorama"
    assert en["Entrer dans la pièce"] == "Enter the room"

def test_balise_visible_et_actions_du_parcours():
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    vue = atlas.split("function vuePlanete(", 1)[1].split("function ouvrirDiorama(", 1)[0]
    assert "etat.surfaceClic = piloteAtelier ? sol : null" in vue
    assert "devant.distance + .015 < h.distance" in atlas
    assert "p.type === 'diorama' ? _t('Balise d’atterrissage" in atlas
    guide = (WEB / "atlas_diorama.js").read_text(encoding="utf-8")
    assert "Prendre la main" in guide and "terminerGuide(true)" in guide and "if (fiches && vedette) montrer(vedette)" in guide
    page = (ROOT / "site/atlas-immersif.html").read_text(encoding="utf-8")
    assert "parcours=express" in page and "Explorer librement" in page


def test_point_de_vue_repris_apres_la_fiche():
    atlas = (WEB / "atlas.js").read_text(encoding="utf-8")
    assert "etat.repriseDiorama = {planete:p, vue}" in atlas
    assert "piloteAtelier && !accueilPiloteJoue" in atlas
    guide = (WEB / "atlas_diorama.js").read_text(encoding="utf-8")
    assert "ouvrirFiche(fiche, position)" in guide and "Object.assign(vue, reprise)" in guide


def test_accueil_atlas_reutilise_la_charte_et_garde_les_cinq_mondes():
    from html.parser import HTMLParser
    from urllib.parse import parse_qs, urlsplit

    class Accueil(HTMLParser):
        def __init__(self):
            super().__init__()
            self.feuilles = []
            self.mondes = set()

        def handle_starttag(self, balise, attributs):
            attr = dict(attributs)
            lien = attr.get("href", "")
            if balise == "link" and attr.get("rel") == "stylesheet":
                self.feuilles.append(lien)
            if balise == "a":
                assert not urlsplit(lien).netloc
                monde = parse_qs(urlsplit(lien).query).get("monde")
                if monde:
                    self.mondes.add(monde[0])

    site = ROOT / "site"
    accueil = Accueil()
    accueil.feed((site / "atlas-immersif.html").read_text(encoding="utf-8"))
    assert accueil.feuilles == ["style.css", "atlas-immersif.css"]
    assert all((site / nom).is_file() for nom in accueil.feuilles)
    assert accueil.mondes == {"cuisine", "camping", "cyber", "ia", "atelier"}
    assert "Georgia" not in (site / "atlas-immersif.css").read_text(encoding="utf-8")
