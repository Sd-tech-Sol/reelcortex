from fastapi.testclient import TestClient

from reelcortex.serveur import creer_app

from .aide_cerveau import cerveau_factice


def _client(tmp_path):
    cfg = cerveau_factice(tmp_path, n=6)
    (tmp_path / "01_CUISINE_RECETTES" / "img" / "fiche-0000").mkdir(parents=True)
    (tmp_path / "01_CUISINE_RECETTES" / "img" / "fiche-0000" / "01.webp").write_bytes(b"RIFF0000WEBP")
    (tmp_path / ".s2b" / "secret.txt").write_text("cookies", encoding="utf-8")
    return TestClient(creer_app(cfg))


def test_api_principale(tmp_path):
    c = _client(tmp_path)
    r = c.get("/")
    assert r.status_code == 200 and "Cerveau" in r.text
    assert "script-src 'self'" in r.headers["content-security-policy"]
    g = c.get("/api/graphe").json()
    assert len(g["neurones"]) == 6 and g["stade"]["niveau"] == 1
    f = c.get("/api/fiche", params={"chemin": "01_CUISINE_RECETTES/fiche-0000.md"}).json()
    assert f["entete"]["titre"].startswith("Fiche 0")
    assert c.get("/api/image", params={"chemin": "01_CUISINE_RECETTES/img/fiche-0000/01.webp"}).status_code == 200
    assert c.get("/api/evolution").json()["evenements"][0]["type"] == "naissance"
    assert c.get("/web/vendor/cerveau-libs.js").status_code == 200
    from reelcortex.recherche import Index
    Index(tmp_path / ".s2b" / "index.sqlite").reconstruire(tmp_path)
    r = c.get("/api/chercher", params={"q": "fiche"})
    assert r.status_code == 200 and r.json()["resultats"]


def test_refuse_tout_fichier_hors_fiches(tmp_path):
    c = _client(tmp_path)
    for chemin in ["../../etc/passwd", ".s2b/secret.txt", ".s2b/config.toml", "AGENTS.md",
                   "/etc/passwd", "01_CUISINE_RECETTES/../.s2b/secret.txt"]:
        assert c.get("/api/fiche", params={"chemin": chemin}).status_code == 404, chemin
        assert c.get("/api/image", params={"chemin": chemin}).status_code == 404, chemin


def test_refuse_hote_inconnu(tmp_path):
    c = _client(tmp_path)
    assert c.get("/api/graphe", headers={"Host": "attaquant.example"}).status_code == 400


def test_mutations_et_protection_csrf(tmp_path):
    from reelcortex import immunitaire, mutations
    from reelcortex.config import Config
    from reelcortex.moteurs import Factice

    c = _client(tmp_path)
    cfg = Config.charger(tmp_path)
    p = mutations.creer(cfg, {"evolution_possible": {"genre": "graphique", "idee": "Lueur", "liens": []}},
                        "f.md", "s", moteur=Factice(),
                        analyser_lien=lambda l: immunitaire.Rapport(cible=l, genre="lien"))
    assert c.get("/api/mutations").json()["en_attente"] == 1
    url = f"/api/mutations/{p['id']}/approuver"
    assert c.post(url).status_code == 403  # sans en-tête : refusé
    assert c.post(url, headers={"X-S2B": "1", "Origin": "https://attaquant.example"}).status_code == 403
    # origine d'un autre port local : refusée (l'origine doit être exactement l'interface servie)
    assert c.post(url, headers={"X-S2B": "1", "Origin": "http://127.0.0.1:9999",
                                "Host": "127.0.0.1:8765"}).status_code == 403
    r = c.post(url, headers={"X-S2B": "1", "Origin": "http://127.0.0.1:8765", "Host": "127.0.0.1:8765"})
    assert r.status_code == 200 and r.json()["statut"] == "appliquee"
    assert c.get("/api/apparence").json()["forme_neurone"] == "cristal"
    assert c.post(url, headers={"X-S2B": "1"}).status_code == 409  # déjà traitée
    assert c.post("/api/apparence/annuler", headers={"X-S2B": "1"}).json()["apparence"]["forme_neurone"] == "sphere"


def test_ecoute_reseau_refusee():
    # L'API locale n'a pas d'authentification : --host 0.0.0.0 est refusé (les appareils passent par le mode jumelé)
    import pytest
    from reelcortex import serveur
    for hote in ("0.0.0.0", "192.168.1.50", "::"):
        with pytest.raises(SystemExit):
            serveur.lancer(None, hote=hote, port=1, navigateur=False)
