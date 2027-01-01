"""Sous-catégories : étiquette dans l'entête, proposition par l'IA, appliquer et défaire (synthétique)."""
from pathlib import Path

import pytest

from reelcortex import consigne, graphe, sous_categories as sc
from reelcortex.fiches import lire_entete
from reelcortex.moteurs import Factice

from .aide_cerveau import fiche


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    from reelcortex.serveur import preparer_cerveau
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "_cfg"))
    racine = tmp_path / "cerveau"
    racine.mkdir()
    c = preparer_cerveau(racine)
    sujets = ["poulet au four", "poulet grillé", "pain maison", "pain aux noix", "sauce soja", "sauce piquante"]
    for i in range(18):
        s = sujets[i % len(sujets)]
        fiche(racine, "01_CUISINE_RECETTES", f"f{i:02d}", f"Recette {s} no {i}", s.split())
    fiche(racine, "02_CAMPING_PLEIN_AIR", "n1", "Nœud de chaise", ["nœud"])
    return c


def test_etiqueter_garde_le_reste_intact_et_rend_l_ancienne(cfg):
    f = cfg.cerveau / "01_CUISINE_RECETTES" / "f00.md"
    avant = f.read_text(encoding="utf-8")
    assert sc.etiqueter(f, "poulet") == ""
    e, corps = lire_entete(f)
    assert e["sous_categorie"] == "Poulet" and e["titre"].startswith("Recette")
    assert sc.etiqueter(f, "Volaille") == "Poulet"
    assert sc.etiqueter(f, "") == "Volaille"
    assert f.read_text(encoding="utf-8") == avant  # retiré : identique à l'origine


def test_proposer_appliquer_defaire(cfg):
    etapes = []
    prop = sc.proposer(cfg, "01_CUISINE_RECETTES", Factice(), lambda f, t: etapes.append((f, t)))
    assert {"Poulet", "Pain", "Sauce"} <= set(prop["noms"]) and etapes[-1][0] == etapes[-1][1]
    # rien n'est encore écrit dans les fiches
    assert not any("sous_categorie" in lire_entete(f)[0] for f in (cfg.cerveau / "01_CUISINE_RECETTES").glob("*.md"))
    vue = sc.proposition(cfg, "01_CUISINE_RECETTES")
    assert any(g["nom"] == "Poulet" and g["nb"] == 6 for g in vue["groupes"])
    n = sc.appliquer(cfg, "01_CUISINE_RECETTES", {"Pain": "Boulangerie"})
    assert n == 18
    ex = sc.existantes(cfg)["01_CUISINE_RECETTES"]
    assert ex["Poulet"] == 6 and ex["Boulangerie"] == 6 and "Pain" not in ex
    assert sc.peut_defaire(cfg, "01_CUISINE_RECETTES")
    assert sc.defaire(cfg, "01_CUISINE_RECETTES") == 18
    assert sc.existantes(cfg).get("01_CUISINE_RECETTES", {}) == {}


def test_trop_petite_categorie_refusee(cfg):
    with pytest.raises(ValueError):
        sc.proposer(cfg, "02_CAMPING_PLEIN_AIR", Factice())


def test_graphe_et_consigne_connaissent_les_sous_categories(cfg):
    sc.etiqueter(cfg.cerveau / "01_CUISINE_RECETTES" / "f00.md", "Poulet")
    g = graphe.construire(cfg)
    assert next(n for n in g["neurones"] if n["id"].endswith("f00.md"))["sous_categorie"] == "Poulet"
    from reelcortex.telechargement import Video
    from reelcortex.transcription import Transcription
    texte = consigne.construire(Video(chemin=Path("x.mp4")), Transcription(), [], cfg.categories, "français", 4,
                                sous_categories=sc.existantes(cfg))
    assert "(sous-catégories : Poulet)" in texte and '"sous_categorie"' in texte


def test_api_sous_categories(cfg):
    from fastapi.testclient import TestClient
    from reelcortex.serveur import creer_app
    cfg.data["moteur"]["nom"] = "factice"
    app = creer_app(cfg)
    c = TestClient(app)
    H = {"X-S2B": "1"}
    cats = {x["nom"]: x for x in c.get("/api/sous_categories").json()["categories"]}
    assert cats["01_CUISINE_RECETTES"]["rangeable"] and not cats["02_CAMPING_PLEIN_AIR"]["rangeable"]
    assert c.post("/api/sous_categories/proposer", json={"categorie": "../../etc"}, headers=H).status_code == 404
    assert c.post("/api/sous_categories/proposer", json={"categorie": "01_CUISINE_RECETTES"}, headers=H).json()["lance"]
    app.state.rangeur.attendre(20)
    p = c.get("/api/sous_categories/proposition", params={"categorie": "01_CUISINE_RECETTES"}).json()
    assert p["groupes"] and "fiches" not in p
    assert c.post("/api/sous_categories/appliquer", json={"categorie": "01_CUISINE_RECETTES"}, headers=H).json()["etiquetees"] == 18
    r = c.post("/api/sous_categories/etiqueter", json={"chemin": "01_CUISINE_RECETTES/f01.md", "sous": "Grillades"}, headers=H)
    assert r.json()["nouvelle"] == "Grillades"
    assert c.post("/api/sous_categories/etiqueter", json={"chemin": "../x.md", "sous": "A"}, headers=H).status_code == 404
    assert c.post("/api/sous_categories/defaire", json={"categorie": "01_CUISINE_RECETTES"}, headers=H).json()["remises"] == 17
    assert sc.lire_entete(cfg.cerveau / "01_CUISINE_RECETTES" / "f01.md")[0]["sous_categorie"] == "Grillades"  # corrigée depuis : elle reste (TASK-151)


def test_retirer_une_categorie_deplace_fiches_et_images(cfg):
    from PIL import Image
    from reelcortex import categories as cat
    cfg.data["general"]["categories"]["08_HISTOIRE_POLITIQUE"] = "politique"
    cfg.sauver()
    fiche(cfg.cerveau, "08_HISTOIRE_POLITIQUE", "complot", "Récit complotiste", ["x"])
    p = fiche(cfg.cerveau, "08_HISTOIRE_POLITIQUE", "progres", "Pourquoi le progrès accélère", ["idées"])
    (cfg.cerveau / "08_HISTOIRE_POLITIQUE" / "img" / "progres").mkdir(parents=True)
    Image.new("RGB", (8, 8)).save(cfg.cerveau / "08_HISTOIRE_POLITIQUE" / "img" / "progres" / "01.webp")
    with open(p, "a", encoding="utf-8") as f:
        f.write("\n![](img/progres/01.webp)\n")
    r = cat.retirer(cfg, "08_HISTOIRE_POLITIQUE", {"08_HISTOIRE_POLITIQUE/progres.md": "01_CUISINE_RECETTES"})
    assert r["deplacees"]["08_HISTOIRE_POLITIQUE/progres.md"] == "01_CUISINE_RECETTES/progres.md"
    assert (cfg.cerveau / "01_CUISINE_RECETTES" / "img" / "progres" / "01.webp").exists()
    assert lire_entete(cfg.cerveau / "01_CUISINE_RECETTES" / "progres.md")[0]["categorie"] == "01_CUISINE_RECETTES"
    assert (cfg.cerveau / cat.ECARTEES / "08_HISTOIRE_POLITIQUE" / "complot.md").exists()
    assert "08_HISTOIRE_POLITIQUE" not in cfg.categories and not (cfg.cerveau / "08_HISTOIRE_POLITIQUE").exists()
    from reelcortex.config import Config
    assert "08_HISTOIRE_POLITIQUE" not in Config.charger(cfg.cerveau).categories  # ne revient pas au chargement
    with pytest.raises(KeyError):
        cat.retirer(cfg, "08_HISTOIRE_POLITIQUE")


def test_plus_de_categorie_autre_donne_hors_sujet(cfg):
    from reelcortex import categories as cat
    cfg.data["general"]["categories"].pop("99_AUTRE", None)
    cfg.data["general"]["creer_categories"] = False
    assert cat.resoudre({"categorie": "inexistante"}, cfg) == (None, False)


def test_evolution_du_camp_par_les_fiches(cfg):
    from reelcortex import scenarios
    assert scenarios.scenario_de("02_CAMPING_PLEIN_AIR") == "camping" and scenarios.scenario_de("01_CUISINE_RECETTES") is None
    fiche(cfg.cerveau, "02_CAMPING_PLEIN_AIR", "a", "Nœud de chaise : boucle fixe", ["corde"], date="2026-11-01")
    fiche(cfg.cerveau, "02_CAMPING_PLEIN_AIR", "b", "Allumer un feu sous la pluie", ["ferro"], date="2026-11-05")
    r = scenarios.evolution(cfg, "02_CAMPING_PLEIN_AIR")
    e = {x["id"]: x for x in r["etapes"]}
    assert e["noeud"]["debloque"] and e["noeud"]["date"] == "2026-11-01"
    assert e["feu"]["debloque"] and not e["abri"]["debloque"]
    assert r["faites"] >= 2 and r["fiches"] == 3 and r["debut"]
    assert scenarios.evolution(cfg, "01_CUISINE_RECETTES") is None
    fiche(cfg.cerveau, "02_CAMPING_PLEIN_AIR", "c", "Creuser un abri sous terre", ["abri"], date="2026-11-09")
    v = scenarios.evolution(cfg, "02_CAMPING_PLEIN_AIR")["variantes"]
    assert [x["id"] for x in v] == ["sous_terre"] and v[0]["etape"] == "abri"


def test_facons_d_une_etape(cfg):
    from reelcortex import scenarios
    fiche(cfg.cerveau, "02_CAMPING_PLEIN_AIR", "a", "Bâche en A sur une ridgeline", ["tarp"], date="2026-11-01")
    fiche(cfg.cerveau, "02_CAMPING_PLEIN_AIR", "b", "Bâche en appentis contre le vent", ["tarp"], date="2026-11-03")
    fiche(cfg.cerveau, "02_CAMPING_PLEIN_AIR", "c", "Feu en tipi sous la pluie", ["feu"], date="2026-11-04")
    e = {x["id"]: x for x in scenarios.evolution(cfg, "02_CAMPING_PLEIN_AIR")["etapes"]}
    assert [f["id"] for f in e["bache"]["facons"]] == ["a", "appentis"]
    assert e["bache"]["facons"][1]["nb"] == 1 and e["bache"]["facons"][1]["fiches"][0].endswith("b.md")
    assert [f["id"] for f in e["feu"]["facons"]] == ["tipi"] and e["orientation"]["facons"] == []
    assert not scenarios.evolution(cfg, "02_CAMPING_PLEIN_AIR")["variantes"]  # un feu en tipi n'ouvre pas un coin « tipi »
