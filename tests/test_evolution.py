from shorts2brain import evolution

from .aide_cerveau import cerveau_factice, fiche


def test_registre_reconstitue_et_neurone_en_direct(tmp_path):
    cfg = cerveau_factice(tmp_path, n=9)
    evolution.assurer(cfg)
    ev = evolution.lire(cfg)
    assert ev[0]["type"] == "naissance"
    assert sum(1 for e in ev if e["type"] == "neurone") == 9
    assert sum(1 for e in ev if e["type"] == "region") == 4
    assert [e["nom"] for e in ev if e["type"] == "stade"] == ["Amas de neurones"]
    dernier = ev[-1]["n"]

    f = fiche(tmp_path, "06_SPORT_ENTRAINEMENT", "curl", "Curl aux haltères", ["haltères", "biceps"])
    nouveaux = evolution.neurone(cfg, f, creee_par_ia=True)
    types = [e["type"] for e in nouveaux]
    assert types == ["region", "neurone", "stade"]  # 10e fiche -> stade « Réseau »
    assert nouveaux[0]["creee_par_ia"] is True
    assert [e["n"] for e in evolution.lire(cfg, depuis=dernier)] == [dernier + 1, dernier + 2, dernier + 3]
    assert evolution.neurone(cfg, f) == []  # pas de doublon
