"""TASK-154, à l'écran : permettre aux IA d'organiser, partager tous ses sujets, et voir ce qu'une IA vient de ranger."""
from __future__ import annotations

from reelcortex import gestes_ia, partage_ia

from .test_mes_ia import AUTRE, SUJET, cfg  # noqa: F401
from .test_mes_ia_ecran import DEBORDE, _carte, _image, _premiere, ecran, relais_ecran  # noqa: F401
from .test_telephone_sans_reseau import _attendre, navigateur, navigateur_requis  # noqa: F401

pytestmark = navigateur_requis
ORG, TOUS = "#essai .pia-organiser input", "#essai .pia-tous input"


def test_cocher_organiser_et_tous_mes_sujets(ecran, cfg):  # noqa: F811
    g = ecran
    _carte(g)
    assert not g.is_checked(ORG) and not g.is_checked(TOUS)
    g.check(ORG)
    _attendre(g, "document.querySelector('#essai .pia-etat').textContent.includes('organiser')")
    assert partage_ia.lire(cfg)["organiser"] is True and partage_ia.lire(cfg)["categories"] == [SUJET]
    g.check(TOUS)
    _attendre(g, "document.querySelector('#essai .pia-etat').textContent.includes('à venir')")
    p = partage_ia.lire(cfg)
    assert p["tout"] and p["organiser"] and p["modifier"] and p["ecriture"] == list(cfg.categories)
    cases = "[...document.querySelectorAll('#essai .pia-ligne input')]"
    assert g.evaluate(f"{cases}.every((x) => x.checked && x.disabled)") and g.evaluate(f"document.activeElement === document.querySelector('{TOUS}')")
    assert g.evaluate(DEBORDE) == ""
    _image(g, "organiser-reglage")
    g.uncheck(TOUS)  # tout reste coché, mais on peut de nouveau choisir
    _attendre(g, "!document.querySelector('#essai .pia-etat').textContent.includes('à venir')")
    assert not partage_ia.lire(cfg)["tout"] and g.evaluate(f"{cases}.every((x) => x.checked && !x.disabled)")
    g.locator("#essai .pia-ligne").nth(1).locator("input").first.uncheck()
    _attendre(g, "document.querySelector('#essai .pia-etat').textContent.includes('organiser')")
    g.wait_for_timeout(300)
    assert len(partage_ia.lire(cfg)["categories"]) == len(cfg.categories) - 1
    g.set_viewport_size({"width": 390, "height": 800})
    assert g.evaluate(DEBORDE) == ""
    _image(g, "organiser-etroit")


def test_l_ecran_suit_ce_qu_une_ia_a_range(ecran, cfg, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setenv("S2B_CORBEILLE", str(tmp_path / "bac"))
    g, f = ecran, _premiere(cfg)
    partage_ia.regler(cfg, categories=[SUJET, AUTRE], ecriture=[SUJET, AUTRE], organiser=True)
    n = g.evaluate("S2B.donnees().neurones.length")
    gestes_ia.faire(cfg, "cerveau_creer_categorie", {"nom": "Premiers soins", "description": "secourisme et trousse"}, "Claude")
    _attendre(g, "document.body.innerText.includes('Claude a créé la catégorie « Premiers soins »')")
    _image(g, "ia-categorie-creee")
    gestes_ia.faire(cfg, "cerveau_deplacer_fiche", {"rel": f.relative_to(cfg.cerveau).as_posix(), "sujet": AUTRE, "sous": ""}, "Claude")
    _attendre(g, f"S2B.donnees().neurones.some((x) => x.id === '{AUTRE}/{f.name}')")
    gestes_ia.faire(cfg, "cerveau_mettre_corbeille", {"rel": f"{AUTRE}/{f.name}"}, "Claude")
    _attendre(g, f"S2B.donnees().neurones.length === {n - 1}")
    assert "à la corbeille" in g.inner_text("body")
