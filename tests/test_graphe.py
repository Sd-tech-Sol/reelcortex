import time

from shorts2brain import graphe
from shorts2brain.graphe import stade, synapses

from .aide_cerveau import cerveau_factice, fiche


def test_stades():
    seuils = [1, 10, 50, 200]
    assert stade(0, seuils)["nom"] == "Cellule"
    assert stade(1, seuils)["niveau"] == 1 and stade(1, seuils)["prochain_seuil"] == 10
    assert stade(50, seuils)["nom"] == "Cerveau"
    assert stade(5000, seuils) == {"niveau": 4, "nom": "Cerveau mature", "fiches": 5000, "prochain_seuil": None}


def test_synapses_seuil_et_plafond():
    termes = {"a": {"xxxx", "yyyy", "zzzz"}, "b": {"xxxx", "yyyy"}, "c": {"xxxx"}}
    s = synapses(termes)
    assert [(l["source"], l["target"]) for l in s] == [("a", "b")]  # a-c : 1 terme (+0,5) < 2
    recettes = {"r1": {"sauce soja", "wok"}, "r2": {"sauce soja", "sauce teriyaki"}}
    assert len(synapses(recettes)) == 1  # 1 terme + mots « sauce », « soja » = 2
    centre = {"centre": {f"terme{i}" for i in range(20)}}
    centre.update({f"f{i}": {f"terme{i}", f"terme{i + 1}"} for i in range(15)})
    s = synapses(centre, maximum=6)
    assert sum(1 for l in s if "centre" in (l["source"], l["target"])) == 6


def test_cerveau_vide_est_une_cellule(tmp_path):
    from shorts2brain.config import Config

    cfg = Config.charger(tmp_path)
    d = graphe.construire(cfg)
    assert d["neurones"] == [] and d["regions"] == [] and d["stade"]["nom"] == "Cellule"


def test_regions_et_liens_accents_ignores(tmp_path):
    cfg = cerveau_factice(tmp_path, n=0)
    fiche(tmp_path, "02_CAMPING_PLEIN_AIR", "a", "Nœud de bâche", ["nœud", "bâche", "corde"])
    fiche(tmp_path, "02_CAMPING_PLEIN_AIR", "b", "Tendre une bache", ["noeud", "Bache"])
    d = graphe.construire(cfg)
    assert [r["nom"] for r in d["regions"]] == ["02_CAMPING_PLEIN_AIR"]
    assert d["regions"][0]["couleur"].startswith("#")
    assert len(d["synapses"]) == 1 and d["synapses"][0]["poids"] >= 2


def test_mille_fiches_rapide(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1000)
    debut = time.time()
    d = graphe.construire(cfg)
    duree = time.time() - debut
    assert len(d["neurones"]) == 1000 and d["stade"]["nom"] == "Cerveau mature"
    assert all(sum(1 for l in d["synapses"] if n["id"] in (l["source"], l["target"])) <= 6 for n in d["neurones"][:50])
    assert duree < 10, duree
