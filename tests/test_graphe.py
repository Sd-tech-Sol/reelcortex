import time

from reelcortex import graphe
from reelcortex.graphe import NOMS_STADES, SEUILS, seuils_stades, stade, synapses

from .aide_cerveau import cerveau_factice, fiche


def test_stades():
    assert stade(0, SEUILS)["nom"] == "Cellule"
    assert stade(1, SEUILS)["niveau"] == 1 and stade(1, SEUILS)["prochain_seuil"] == 10
    assert stade(50, SEUILS)["nom"] == "Jeune cerveau"
    assert stade(1214, SEUILS) == {"niveau": 6, "nom": "Cerveau actif", "fiches": 1214, "depuis": 1000, "prochain_seuil": 2500, "prochain_nom": "Cerveau cultivé"}


def test_il_y_a_toujours_un_niveau_devant():
    """TASK-144 : « niveau maximal » après 200 fiches n'avait pas de sens pour un cerveau de plusieurs années."""
    avant = -1
    for n in [0, 1, 9, 10, 49, 50, 199, 200, 499, 500, 1214, 24999, 25000, 49999, 50000, 75000, 400000]:
        s = stade(n, SEUILS)
        assert s["depuis"] <= n < s["prochain_seuil"] and s["niveau"] >= avant and s["nom"], s
        avant = s["niveau"]
    assert stade(49999, SEUILS)["niveau"] == 10 and stade(50000, SEUILS)["niveau"] == 11
    assert len(NOMS_STADES) == len(SEUILS) + 1


def test_les_cerveaux_d_avant_suivent_la_nouvelle_echelle(tmp_path):
    from reelcortex.config import Config

    cfg = Config.charger(tmp_path)
    cfg.data["visuel"]["seuils_stades"] = [1, 10, 50, 200]  # écrit d'office par les versions d'avant
    assert seuils_stades(cfg) == SEUILS
    cfg.data["visuel"]["seuils_stades"] = [5, 20]  # choisi par la personne : respecté
    assert seuils_stades(cfg) == [5, 20] and stade(45, [5, 20])["niveau"] == 3
    for abime in ("oups", [], [0, -3], ["a"], None):
        cfg.data["visuel"]["seuils_stades"] = abime
        assert seuils_stades(cfg) == SEUILS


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
    from reelcortex.config import Config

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
    assert len(d["neurones"]) == 1000 and d["stade"]["nom"] == "Cerveau actif"
    assert all(sum(1 for l in d["synapses"] if n["id"] in (l["source"], l["target"])) <= 6 for n in d["neurones"][:50])
    assert duree < 10, duree


def test_synapses_pareilles_a_la_comparaison_de_toutes_les_paires():
    """TASK-113 : l'index inversé (10 fois plus rapide à 6000 fiches) rend exactement les mêmes liens, même ordre."""
    import random

    from reelcortex import graphe

    vocabulaire = ["sauce soja", "sauce teriyaki", "pain", "four à pain", "api rest", "api locale", "vélo route", "vélo",
                   "course", "docker", "docker compose", "photo", "photo argentique"]

    def paires(termes, maximum, minimum):
        ids, mots = sorted(termes), {i: graphe._mots(termes[i]) for i in termes}
        c = []
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                t, m = termes[a] & termes[b], mots[a] & mots[b]
                poids = len(t) + 0.5 * len(m)
                if poids >= minimum:
                    c.append((round(poids, 1), a, b, sorted(t | m)[:5]))
        c.sort(key=lambda x: (-x[0], x[1], x[2]))
        degre, gardes = {}, []
        for poids, a, b, communs in c:
            if degre.get(a, 0) < maximum and degre.get(b, 0) < maximum:
                degre[a], degre[b] = degre.get(a, 0) + 1, degre.get(b, 0) + 1
                gardes.append({"source": a, "target": b, "poids": poids, "communs": communs})
        return gardes

    for graine in range(60):
        r = random.Random(graine)
        termes = {f"{r.randint(1, 4)}/f{n:03d}.md": set(r.sample(vocabulaire, r.randint(0, 7))) for n in range(r.randint(0, 40))}
        for maximum, minimum in ((6, 2), (2, 1.5)):
            attendu = paires(termes, maximum, minimum)
            assert graphe.synapses(termes, maximum, minimum) == attendu
            assert graphe.synapses(termes, maximum, minimum) == attendu  # réponse gardée en mémoire : pareille
