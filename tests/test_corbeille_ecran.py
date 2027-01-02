"""TASK-153, à l'écran : mettre une fiche à la corbeille depuis le cerveau, une recherche et la galerie."""
from __future__ import annotations

import pytest

from .test_mes_ia import cfg  # noqa: F401
from .test_mes_ia_ecran import _image, _premiere, ecran, relais_ecran  # noqa: F401
from .test_telephone_sans_reseau import _attendre, navigateur, navigateur_requis  # noqa: F401

pytestmark = navigateur_requis
BOUTON = "#fiche-corbeille button"


@pytest.fixture(autouse=True)
def bac(tmp_path, monkeypatch):
    monkeypatch.setenv("S2B_CORBEILLE", str(tmp_path / "bac"))
    return tmp_path / "bac"


def _n(g):
    return g.evaluate("S2B.donnees().neurones.length")


def _ouvrir(g, rel):
    g.evaluate("(c) => S2B.ouvrirFiche(c)", rel)
    _attendre(g, f"!!document.querySelector('{BOUTON}')")


def _ferme(g):
    _attendre(g, "!document.querySelector('#panneau-fiche').classList.contains('ouvert')")


def test_annuler_puis_mettre_a_la_corbeille(ecran, cfg, bac):  # noqa: F811
    g, f, n = ecran, _premiere(cfg), _n(ecran)
    rel, titre = f.relative_to(cfg.cerveau).as_posix(), ecran.evaluate("(c) => S2B.donnees().neurones.find((x) => x.id === c).titre", _premiere(cfg).relative_to(cfg.cerveau).as_posix())
    _ouvrir(g, rel)
    assert g.evaluate(f"document.querySelector('#panneau-fiche').lastElementChild === document.querySelector('{BOUTON}').parentElement")  # tout au bas
    g.locator(BOUTON).scroll_into_view_if_needed()
    _image(g, "corbeille-bouton")
    g.locator(BOUTON).click()
    assert titre in g.inner_text("dialog.question") and g.evaluate("document.activeElement.textContent") == "Annuler"  # Entrée par réflexe n'efface rien
    _image(g, "corbeille-question")
    g.locator("dialog.question button", has_text="Annuler").click()
    assert f.exists() and not bac.exists()
    g.locator(BOUTON).click()
    g.locator("dialog.question button", has_text="Mettre à la corbeille").click()
    _ferme(g)
    assert not f.exists() and (bac / f.name).exists() and _n(g) == n - 1
    assert "dans la corbeille de ton ordinateur" in g.inner_text("body")
    _image(g, "corbeille-fait")


def test_depuis_une_recherche_on_revient_a_la_liste(ecran, cfg, bac):  # noqa: F811
    g = ecran
    g.fill("#recherche", "fiche")
    g.press("#recherche", "Enter")
    _attendre(g, "document.querySelectorAll('#liste-resultats .carte-resultat').length > 2")
    n = g.evaluate("document.querySelectorAll('#liste-resultats .carte-resultat').length")
    g.locator("#liste-resultats .carte-resultat").nth(1).click()
    _attendre(g, f"!!document.querySelector('{BOUTON}') && !document.querySelector('#nav-resultats').hidden")
    g.locator(BOUTON).click()
    g.locator("dialog.question button", has_text="Mettre à la corbeille").click()
    _attendre(g, "document.querySelector('#panneau-resultats').classList.contains('ouvert')")
    assert g.evaluate("document.querySelectorAll('#liste-resultats .carte-resultat').length") == n - 1


def test_ouverte_ailleurs_le_dit_et_reste(ecran, cfg, monkeypatch):  # noqa: F811
    from reelcortex import corbeille

    monkeypatch.setattr(corbeille, "_jeter", lambda f: (_ for _ in ()).throw(PermissionError(13, "occupé", str(f))))
    g, f = ecran, _premiere(cfg)
    _ouvrir(g, f.relative_to(cfg.cerveau).as_posix())
    g.locator(BOUTON).click()
    g.locator("dialog.question button", has_text="Mettre à la corbeille").click()
    _attendre(g, "document.body.innerText.includes('ouverte dans un autre programme')")
    assert f.exists() and g.evaluate("document.querySelector('#panneau-fiche').classList.contains('ouvert')") and g.locator(BOUTON).is_enabled()


def test_rien_ne_reste_sur_un_document_d_un_cerveau_relie(ecran, cfg):  # noqa: F811
    """Le bouton de la fiche d'avant ne doit jamais traîner sous un document qu'on ne peut que lire."""
    g = ecran
    _ouvrir(g, _premiere(cfg).relative_to(cfg.cerveau).as_posix())
    g.route("**/api/lobes/*/document?*", lambda r: r.fulfill(json={"couleur": "#fff", "genre": "texte", "lobe_nom": "Autre", "titre": "Lu seulement", "chemin": "x.txt",
                                                                  "chemin_complet": "x.txt", "ouvrable": False, "extension": ".txt", "texte": "Bonjour", "tronque": False}))
    g.evaluate("S2B.ouvrirDocument('autre', 'x.txt')")
    _attendre(g, "document.querySelector('#fiche-titre').textContent === 'Lu seulement'")
    assert g.locator(BOUTON).count() == 0


@pytest.mark.parametrize("largeur", [390, 360])
def test_petit_ecran(ecran, cfg, largeur):  # noqa: F811
    g = ecran
    g.set_viewport_size({"width": largeur, "height": 780})
    _ouvrir(g, _premiere(cfg).relative_to(cfg.cerveau).as_posix())
    g.locator(BOUTON).scroll_into_view_if_needed()
    b = g.locator(BOUTON).bounding_box()
    assert b["x"] >= 0 and b["x"] + b["width"] <= largeur and b["height"] >= 28
    _image(g, f"corbeille-{largeur}")
