from pathlib import Path

from shorts2brain.categories import nom_propre, resoudre
from shorts2brain.config import Config


def _cfg(tmp_path: Path) -> Config:
    cfg = Config.charger(tmp_path)
    cfg.sauver()
    return cfg


def test_nom_propre():
    assert nom_propre("Sport & entraînement") == "SPORT_ENTRAINEMENT"
    assert nom_propre("07_Musique") == "MUSIQUE"


def test_categorie_existante_meme_approximative(tmp_path):
    cfg = _cfg(tmp_path)
    assert resoudre({"categorie": "CUISINE_RECETTES"}, cfg) == ("01_CUISINE_RECETTES", False)


def test_cree_une_categorie_numerotee_avant_autre_et_la_sauve(tmp_path):
    cfg = _cfg(tmp_path)
    analyse = {"categorie": "NOUVELLE",
               "nouvelle_categorie": {"nom": "Sport entraînement", "description": "musculation, haltères"}}
    assert resoudre(analyse, cfg) == ("06_SPORT_ENTRAINEMENT", True)
    assert (tmp_path / "06_SPORT_ENTRAINEMENT").is_dir()
    assert list(cfg.categories)[-2:] == ["06_SPORT_ENTRAINEMENT", "99_AUTRE"]
    relu = Config.charger(tmp_path)  # enregistrée dans .s2b/config.toml
    assert relu.categories["06_SPORT_ENTRAINEMENT"] == "musculation, haltères"
    # La vidéo suivante du même domaine réutilise la catégorie au lieu d'en créer une autre.
    assert resoudre(analyse, relu) == ("06_SPORT_ENTRAINEMENT", False)


def test_creation_desactivee_ou_proposition_vide(tmp_path):
    cfg = _cfg(tmp_path)
    assert resoudre({"categorie": "NOUVELLE", "nouvelle_categorie": None}, cfg) == ("99_AUTRE", False)
    cfg.data["general"]["creer_categories"] = False
    analyse = {"categorie": "NOUVELLE", "nouvelle_categorie": {"nom": "SPORT"}}
    assert resoudre(analyse, cfg) == ("99_AUTRE", False)
