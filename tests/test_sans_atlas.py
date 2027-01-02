"""TASK-155 : l'Atlas a quitté ReelCortex (OWNER, 2027-01-02). Rien n'y mène plus, et rien de ce qu'il avait gardé n'est effacé."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from reelcortex import partage_ia
from reelcortex.serveur import creer_app

from .test_mes_ia import cfg  # noqa: F401
from .test_mes_ia_ecran import _image, ecran, relais_ecran  # noqa: F401
from .test_telephone_sans_reseau import _attendre, navigateur, navigateur_requis  # noqa: F401

RACINE = Path(__file__).resolve().parents[1]


def test_plus_rien_de_l_atlas_dans_l_application():
    web = RACINE / "reelcortex" / "web"
    assert not [f.name for f in web.iterdir() if "atlas" in f.name.lower()]
    for f in [*web.glob("*.js"), *web.glob("*.css"), *web.glob("*.html")]:
        reste = re.sub(r"Human Reference Atlas|l['’]atlas du cerveau Allen", "", f.read_text(encoding="utf-8"))  # le modèle du cerveau s'appelle ainsi
        assert "atlas" not in reste.lower(), f.name
    en = json.loads((RACINE / "reelcortex" / "langues" / "en.json").read_text(encoding="utf-8"))
    assert [k for k in en if "atlas" in k.lower()] == [k for k in en if "Human Reference Atlas" in k]


def test_ce_que_l_atlas_avait_garde_reste(cfg):  # noqa: F811
    gardes = {"mondes.json": b'{"01_CUISINE_RECETTES": {"type": "cuisine"}}', "atlas-graine-v1": b"graine"}
    for nom, octets in gardes.items():
        (cfg.interne / nom).write_bytes(octets)
    cfg.data["mondes"] = {"ia_auto": False}
    cfg.sauver()
    c = TestClient(creer_app(cfg))
    assert "atlas_graine" not in c.get("/api/graphe").json()
    partage_ia.regler(cfg, categories=[])
    cfg.data["general"]["region"] = "Ici"
    cfg.sauver()
    assert {n: (cfg.interne / n).read_bytes() for n in gardes} == gardes and "ia_auto = false" in cfg.fichier.read_text(encoding="utf-8")


def test_un_telephone_pas_encore_a_jour_ne_croit_pas_sa_copie_incomplete(cfg):  # noqa: F811
    c = TestClient(creer_app(cfg))
    assert c.get("/api/mondes").json() == {"types": {}, "categories": []}
    assert c.get("/api/monde?categorie=01_CUISINE_RECETTES").json() == {}


@navigateur_requis
@pytest.mark.parametrize("largeur", [1280, 390, 360])
def test_les_trois_vues_sont_a_un_clic(ecran, largeur):  # noqa: F811
    g = ecran
    g.set_viewport_size({"width": largeur, "height": 800})
    g.wait_for_timeout(300)
    boutons = g.locator(".vues-principales .vue-principale")
    assert boutons.all_inner_texts() == ["Cerveau", "Fiches", "Graphe"]
    if largeur > 1000:
        for nom, classe in (("Graphe", ""), ("Fiches", "tableau-ouvert"), ("Cerveau", "cerveau3d-ouvert")):
            g.locator(".vue-principale", has_text=nom).click()
            _attendre(g, f"document.querySelector('.vue-principale[aria-pressed=\"true\"]').textContent === '{nom}'")
            assert not classe or g.evaluate(f"document.body.classList.contains('{classe}')")
            _image(g, f"vue-{nom.lower()}")
        g.locator(".vue-principale", has_text="Graphe").click()
        g.locator(".barre .identite .logo").click()  # le logo ramène à l'accueil
        _attendre(g, "document.body.classList.contains('cerveau3d-ouvert')")
    barre = g.locator(".barre").first.bounding_box()
    assert barre["x"] >= 0 and barre["x"] + barre["width"] <= largeur + 1 and g.evaluate("document.documentElement.scrollWidth <= innerWidth")
    _image(g, f"barre-{largeur}")


@navigateur_requis
def test_la_presentation_s_efface_toute_seule_ou_d_une_touche(ecran):  # noqa: F811
    g = ecran
    g.evaluate("S2BOuverture.jouer(true)")
    g.wait_for_timeout(2600)
    _image(g, "presentation")
    assert g.evaluate("S2BOuverture.ouverte()")
    _attendre(g, "!S2BOuverture.ouverte()", 20)
    g.evaluate("S2BOuverture.jouer(true)")
    g.keyboard.press("Escape")
    _attendre(g, "!S2BOuverture.ouverte()", 3)


@navigateur_requis
def test_la_veille_montre_le_cerveau(ecran):  # noqa: F811
    g = ecran
    g.evaluate("localStorage.setItem('s2b-veille-mode', 'atlas'); S2BVeille.entrer(true)")  # l'ancien choix ne bloque rien
    _attendre(g, "document.body.classList.contains('veille')")
    assert "Atlas" not in g.inner_text(".veille-barre")
    g.wait_for_timeout(1800)
    _image(g, "veille")
    g.evaluate("S2BVeille.quitter()")
    _attendre(g, "!document.body.classList.contains('veille')")
