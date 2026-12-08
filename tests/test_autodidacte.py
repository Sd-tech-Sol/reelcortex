"""Mode autodidacte (TASK-042) : recherche filtrée, « À valider » par défaut, une fois par jour, mode direct, refus
qui apprennent; aucun appel réseau (recherche remplacée)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from reelcortex import autodidacte as A

RESULTATS = [
    {"id": "aaaaaaaaaa1", "titre": "Bœuf braisé en 60 secondes", "duree": 58, "chaine": "Chef Demo", "vues": 1000},
    {"id": "aaaaaaaaaa2", "titre": "Steak parfait", "duree": 45, "chaine": "Cuisine Synth", "vues": 500},
    {"id": "aaaaaaaaaa3", "titre": "Documentaire de 2 heures", "duree": 7200, "chaine": "Long", "vues": 9},
    {"id": "aaaaaaaaaa4", "titre": "Bœuf PUBLICITÉ", "duree": 30, "chaine": "Promo", "vues": 9},
    {"id": "aaaaaaaaaa5", "titre": "Côte de bœuf au BBQ", "duree": 90, "chaine": "Grill Demo", "vues": 70},
    {"id": "aaaaaaaaaa6", "titre": "Tartare", "duree": 40, "chaine": "Chef Demo", "vues": 70},
]


@pytest.fixture
def faux(monkeypatch):
    appels = []
    monkeypatch.setattr(A, "CHERCHER", lambda q, n: appels.append(q) or list(RESULTATS))
    return appels


def test_recherche_filtree_a_valider_par_defaut(tmp_path, faux):
    c = tmp_path / "cerveau"
    s = A.creer(c, {"sujet": "cuisine du bœuf", "sous_sujets": "marinade, fumage", "mots_exclus": "publicité"})
    assert s["mode"] == "a_valider" and s["par_jour"] == 5 and s["duree_max"] == 180
    connus = {"https://www.youtube.com/watch?v=aaaaaaaaaa2"}
    ajoutes = []
    r = A.passer(c, s["id"], lambda u: u in connus, lambda urls, suj: ajoutes.extend(urls))
    assert r["trouves"] == 3 and not ajoutes  # 1, 5, 6 : pas le connu, ni le long, ni la publicité
    s = A.lire(c)[0]
    assert [p["id"] for p in s["propositions"]] == ["aaaaaaaaaa1", "aaaaaaaaaa5", "aaaaaaaaaa6"]
    assert A.passer(c, s["id"])["saute"]  # déjà passé aujourd'hui
    assert A.a_passer(c) == []
    # ✓ et ✗ ; trois refus d'une chaîne la bloquent
    assert A.decider(c, s["id"], "aaaaaaaaaa1", True)["url"].endswith("aaaaaaaaaa1")
    assert A.decider(c, s["id"], "aaaaaaaaaa6", False) is None
    with pytest.raises(KeyError):
        A.decider(c, s["id"], "inconnu", True)


def test_mode_direct_et_validation(tmp_path, faux):
    c = tmp_path / "cerveau"
    s = A.creer(c, {"sujet": "fusées", "par_jour": 2})
    A.modifier(c, s["id"], {"mode": "direct"})
    ajoutes = []
    assert A.passer(c, s["id"], ajouter=lambda urls, suj: ajoutes.extend(urls), forcer=True)["trouves"] == 2
    assert len(ajoutes) == 2 and A.lire(c)[0]["propositions"] == []
    for mauvais in ({"sujet": "x"}, {"sujet": "ok ok", "par_jour": 0}, {"sujet": "ok ok", "mode": "auto"}, {"sujet": "ok ok", "duree_max": 5}):
        with pytest.raises(ValueError):
            v = A.creer(c, mauvais) if "par_jour" not in mauvais and "mode" not in mauvais and "duree_max" not in mauvais else A.modifier(c, s["id"], mauvais)
            assert v is None


def test_routes(tmp_path, faux, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    from reelcortex.serveur import creer_app, preparer_cerveau
    from tests.aide_cerveau import cerveau_factice

    cerveau_factice(tmp_path / "cerveau", n=3, graine=1)
    app = creer_app(preparer_cerveau(tmp_path / "cerveau"))
    app.state.ouvrier.lancer = lambda *a, **k: None
    cl = TestClient(app, base_url="http://127.0.0.1")
    h = {"X-S2B": "1"}
    s = cl.post("/api/autodidacte", json={"sujet": "cuisine du bœuf"}, headers=h).json()
    assert cl.post("/api/autodidacte", json={"sujet": "cuisine du bœuf"}).status_code == 403  # sans en-tête maison
    import time
    for _ in range(50):  # le premier passage part tout seul à la création
        props = cl.get("/api/autodidacte").json()["sujets"][0]["propositions"]
        if props:
            break
        time.sleep(0.05)
    assert props and cl.post(f"/api/autodidacte/{s['id']}/chercher", headers=h).status_code == 200
    d = cl.post(f"/api/autodidacte/{s['id']}/decider", json={"video": props[0]["id"], "garder": True}, headers=h).json()
    assert d["ajout"]["ajoutes"] == 1
    assert cl.post(f"/api/autodidacte/{s['id']}/retirer", headers=h).status_code == 200
