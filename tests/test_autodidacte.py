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


def test_decision_explicite_et_sujet_inactif(tmp_path, faux, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    from reelcortex.serveur import creer_app, preparer_cerveau
    from tests.aide_cerveau import cerveau_factice

    cerveau_factice(tmp_path / "cerveau", n=3, graine=1)
    app = creer_app(preparer_cerveau(tmp_path / "cerveau"))
    app.state.ouvrier.lancer = lambda *a, **k: None
    cl = TestClient(app, base_url="http://127.0.0.1")
    h = {"X-S2B": "1"}
    s = cl.post("/api/autodidacte", json={"sujet": "sujet inactif", "actif": False}, headers=h).json()
    import time
    time.sleep(0.3)
    assert faux == [] and cl.get("/api/autodidacte").json()["sujets"][0]["dernier"] == ""  # aucune recherche
    cl.post(f"/api/autodidacte/{s['id']}/chercher", headers=h)
    p = cl.get("/api/autodidacte").json()["sujets"][0]["propositions"][0]
    for mauvais in ("oui", 1, None):
        assert cl.post(f"/api/autodidacte/{s['id']}/decider", json={"video": p["id"], "garder": mauvais}, headers=h).status_code == 400
    assert cl.get("/api/autodidacte").json()["sujets"][0]["propositions"][0]["id"] == p["id"]  # toujours là


def test_cerveau_change_pendant_la_recherche(tmp_path, faux):
    c = tmp_path / "cerveau"
    s = A.creer(c, {"sujet": "fusées", "par_jour": 2})
    A.modifier(c, s["id"], {"mode": "direct"})

    def ajouter(urls, suj):
        raise RuntimeError("cerveau changé")
    assert A.passer(c, s["id"], ajouter=ajouter, forcer=True)["trouves"] == 2
    assert len(A.lire(c)[0]["propositions"]) == 2  # gardées à valider, rien dans une autre file


def test_changement_de_cerveau_reel_pendant_la_recherche(tmp_path, monkeypatch):
    """Revue 048-2 : avec la vraie application et deux cerveaux, rien n'entre dans la file du nouveau cerveau."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    from reelcortex.etat import Etat
    from reelcortex.serveur import creer_app, preparer_cerveau
    from tests.aide_cerveau import cerveau_factice

    cerveau_factice(tmp_path / "A", n=2, graine=1)
    cfg_a = preparer_cerveau(tmp_path / "A")
    app = creer_app(cfg_a)
    app.state.ouvrier.lancer = lambda *a, **k: None
    cl = TestClient(app, base_url="http://127.0.0.1")
    h = {"X-S2B": "1"}
    s = cl.post("/api/autodidacte", json={"sujet": "sujet test", "actif": False}, headers=h).json()
    cl.post(f"/api/autodidacte/{s['id']}", json={"mode": "direct"}, headers=h)

    def chercher(q, n):
        assert cl.post("/api/cerveau", json={"chemin": str(tmp_path / "B")}, headers=h).status_code == 200
        return list(RESULTATS)
    monkeypatch.setattr(A, "CHERCHER", chercher)
    r = cl.post(f"/api/autodidacte/{s['id']}/chercher", headers=h).json()
    assert r["trouves"] >= 1
    b = Etat(tmp_path / "B" / ".s2b" / "etat.sqlite")
    assert b.db.execute("SELECT COUNT(*) FROM elements").fetchone()[0] == 0            # rien dans B
    assert len(A.lire(tmp_path / "A")[0]["propositions"]) >= 1                             # gardées à valider dans A


def test_pas_de_changement_de_cerveau_pendant_un_traitement(tmp_path, monkeypatch):
    """Revue 048-3 : la vérification de l'ouvrier et le changement de cerveau sont une seule décision."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    from reelcortex.serveur import creer_app, preparer_cerveau
    from tests.aide_cerveau import cerveau_factice

    cerveau_factice(tmp_path / "A", n=2, graine=1)
    app = creer_app(preparer_cerveau(tmp_path / "A"))
    cl = TestClient(app, base_url="http://127.0.0.1")
    monkeypatch.setattr(app.state.ouvrier, "actif", lambda: True)
    from reelcortex.config import cerveau_par_defaut
    assert cl.post("/api/cerveau", json={"chemin": str(tmp_path / "B")}, headers={"X-S2B": "1"}).status_code == 409
    assert cerveau_par_defaut() == (tmp_path / "A").resolve()  # refusé : pas retenu pour le prochain démarrage


def test_choix_du_cerveau_ecrit_avant_le_changement(tmp_path, monkeypatch):
    """Revue 048-5 : si le choix ne peut pas être écrit, le cerveau courant ne change pas non plus."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    from reelcortex import serveur
    from reelcortex.config import cerveau_par_defaut
    from tests.aide_cerveau import cerveau_factice

    cerveau_factice(tmp_path / "A", n=2, graine=1)
    app = serveur.creer_app(serveur.preparer_cerveau(tmp_path / "A"))
    cl = TestClient(app, base_url="http://127.0.0.1")
    def panne(chemin):
        raise OSError("disque plein")
    monkeypatch.setattr(serveur, "memoriser_cerveau", panne)
    r = cl.post("/api/cerveau", json={"chemin": str(tmp_path / "B")}, headers={"X-S2B": "1"})
    assert r.status_code == 400
    assert cl.get("/api/info").json()["cerveau"] == "A" and cerveau_par_defaut() == (tmp_path / "A").resolve()
