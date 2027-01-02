"""TASK-153 : une fiche part à la corbeille de l'ordinateur, jamais pour de bon, et seulement de la main de l'usager."""
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from reelcortex import categories, corbeille, enfant, evolution, gestes_ia, mcp_local, structure, versions
from reelcortex.config import Config
from reelcortex.recherche import Index
from reelcortex.serveur import creer_app

from .aide_cerveau import cerveau_factice

H = {"X-S2B": "1"}
REL = "01_CUISINE_RECETTES/fiche-0000.md"


@pytest.fixture
def bac(tmp_path, monkeypatch):
    monkeypatch.setenv("S2B_CORBEILLE", str(tmp_path / "bac"))
    return tmp_path / "bac"


@pytest.fixture
def app(tmp_path, bac):
    a = creer_app(cerveau_factice(tmp_path / "cerveau", n=6))
    a.state.ouvrier.lancer = lambda *x, **k: None
    return a


def _cfg(tmp_path):
    return Config.charger(tmp_path / "cerveau")


def _images(cfg):
    d = cfg.cerveau / "01_CUISINE_RECETTES" / "img" / "fiche-0000"
    d.mkdir(parents=True, exist_ok=True)
    (d / "01.webp").write_bytes(b"image")
    return d


def test_la_fiche_et_ses_images_vont_a_la_corbeille(app, bac, tmp_path):
    c, cfg = TestClient(app), _cfg(tmp_path)
    images, contenu, titre = _images(cfg), (cfg.cerveau / REL).read_bytes(), c.get("/api/fiche", params={"chemin": REL}).json()["entete"]["titre"]
    c.post("/api/reindexer", headers=H)
    avant = len(c.get("/api/graphe").json()["neurones"])
    r = c.post("/api/fiche/corbeille", json={"chemin": REL}, headers=H)
    assert r.status_code == 200 and r.json() == {"titre": titre, "ou": "corbeille"}
    assert not (cfg.cerveau / REL).exists() and not images.exists()
    assert (bac / "fiche-0000.md").read_bytes() == contenu and (bac / "fiche-0000" / "01.webp").read_bytes() == b"image"
    g = c.get("/api/graphe").json()
    assert len(g["neurones"]) == avant - 1 and REL not in {n["id"] for n in g["neurones"]}
    idx = Index(cfg.interne / "index.sqlite")
    assert not idx.db.execute("SELECT 1 FROM fiches WHERE chemin=?", (REL,)).fetchone()
    idx.db.close()
    assert REL not in (cfg.cerveau / structure.INDEX).read_text(encoding="utf-8")
    e = evolution.lire(cfg)[-1]
    assert e["type"] == "corbeille" and e["chemin"] == REL and e["categorie"] == "01_CUISINE_RECETTES" and titre in e["texte"]
    assert c.post("/api/fiche/corbeille", json={"chemin": REL}, headers=H).status_code == 404  # une deuxième fois : rien à faire


def test_remise_a_sa_place_elle_revient_avec_ses_versions(app, bac, tmp_path):
    cfg = _cfg(tmp_path)
    avant = (cfg.cerveau / REL).read_bytes()
    assert versions.remplacer(cfg, REL, avant + b"\nAjout.\n", avant, "une IA")
    c = TestClient(app)
    assert c.post("/api/fiche/corbeille", json={"chemin": REL}, headers=H).status_code == 200
    os.rename(bac / "fiche-0000.md", cfg.cerveau / REL)  # « Restaurer » dans la corbeille de Windows
    assert c.get("/api/fiche", params={"chemin": REL}).json()["versions"] == 1


@pytest.mark.parametrize("chemin", ["../dehors.md", "01_CUISINE_RECETTES/inconnue.md", "", ".s2b/config.toml", None, 12, ["a"]])
def test_rien_d_autre_qu_une_fiche(app, bac, chemin):
    r = TestClient(app).post("/api/fiche/corbeille", json={"chemin": chemin}, headers=H)
    assert r.status_code == 404 and not bac.exists()


def test_un_outil_de_la_boite_ne_part_pas_d_ici(app, bac, tmp_path):
    f = _cfg(tmp_path).cerveau / REL
    f.write_text(f.read_text(encoding="utf-8").replace("type:", "type: \"element_ia\"\nancien_type:", 1), encoding="utf-8")
    assert TestClient(app).post("/api/fiche/corbeille", json={"chemin": REL}, headers=H).status_code == 409 and f.exists()


def test_ouverte_ailleurs_rien_ne_bouge(app, bac, tmp_path, monkeypatch):
    cfg = _cfg(tmp_path)
    images = _images(cfg)
    monkeypatch.setattr(corbeille, "_jeter", lambda f: (_ for _ in ()).throw(PermissionError(13, "occupé", str(f))))
    r = TestClient(app).post("/api/fiche/corbeille", json={"chemin": REL}, headers=H)
    assert r.status_code == 409 and "ouverte dans un autre programme" in r.json()["detail"]
    assert (cfg.cerveau / REL).exists() and images.is_dir()


def test_images_prises_ailleurs_la_fiche_part_quand_meme(bac, app, tmp_path, monkeypatch):
    cfg, vrai = _cfg(tmp_path), corbeille._jeter
    images = _images(cfg)
    monkeypatch.setattr(corbeille, "_jeter", lambda f: vrai(f) if f.suffix else (_ for _ in ()).throw(PermissionError(13, "occupé", str(f))))
    assert corbeille.mettre(cfg, REL)["ou"] == "corbeille"
    assert not (cfg.cerveau / REL).exists() and images.is_dir()  # remise à sa place, la fiche les retrouvera


def test_sans_corbeille_la_fiche_est_rangee_jamais_effacee(app, tmp_path, monkeypatch):
    """Clé USB, disque réseau : Windows effacerait pour de bon."""
    monkeypatch.setenv("S2B_CORBEILLE", "0")
    cfg = _cfg(tmp_path)
    _images(cfg)
    contenu = (cfg.cerveau / REL).read_bytes()
    c = TestClient(app)
    assert c.post("/api/fiche/corbeille", json={"chemin": REL}, headers=H).json()["ou"] == "ecartees"
    d = cfg.cerveau / categories.ECARTEES / "01_CUISINE_RECETTES"
    assert (d / "fiche-0000.md").read_bytes() == contenu and (d / "img" / "fiche-0000" / "01.webp").is_file()
    assert REL not in {n["id"] for n in c.get("/api/graphe").json()["neurones"]}


G = "\\\\?\\Volume{1234}\\"


@pytest.mark.parametrize("volume, registre, attendu", [
    ((3, G), {}, True),
    ((4, G), {}, False),  # disque réseau
    ((2, G), {}, False),  # clé USB
    ((3, ""), {}, False),
    ((3, G), {"NukeOnDelete": 1}, False),  # « ne pas déplacer les fichiers vers la corbeille »
    ((3, G), {"NoRecycleFiles": 1}, False),
    ((3, G), {"MaxCapacity": 0}, False),
    ((3, G), {"MaxCapacity": 50000}, True),
])
def test_windows_ne_reprendrait_pas_tout(volume, registre, attendu):
    vues = []

    def lire(racine, cle, nom):
        vues.append((racine, cle))
        return registre.get(nom)
    assert corbeille.windows_reprendrait(Path("x.md"), 1000, lambda f: volume, lire) is attendu
    assert all("BitBucket\\Volume\\{1234}" in cle or "Policies" in cle for _, cle in vues)


def test_windows_dans_le_doute_non():
    def panne(f):
        raise OSError("?")
    assert corbeille.windows_reprendrait(Path("x.md"), 1, panne) is False


@pytest.mark.skipif(not os.environ.get("CI"), reason="toucherait la vraie corbeille de cet ordinateur")
def test_la_vraie_corbeille_du_systeme(tmp_path, monkeypatch):
    """Sur les machines d'essai de GitHub seulement (Windows, macOS, Linux)."""
    monkeypatch.delenv("S2B_CORBEILLE")
    f = tmp_path / "fiche accentuée.md"
    f.write_text("essai", encoding="utf-8")
    if sys.platform == "win32" and not corbeille.windows_reprendrait(f, 5):
        pytest.skip("pas de corbeille sur ce disque")
    try:
        corbeille._jeter(f)
    except corbeille.SansCorbeille:
        assert f.exists()  # refusé : rien n'a bougé
    else:
        assert not f.exists()


def test_un_appareil_qui_suit_la_mere_ne_jette_rien(app, bac, tmp_path, monkeypatch):
    monkeypatch.setattr(enfant, "actif", lambda: True)
    monkeypatch.setattr(enfant, "etat", lambda: {"dossier": str(tmp_path / "cerveau"), "nom": "Mère"})
    r = TestClient(app).post("/api/fiche/corbeille", json={"chemin": REL}, headers=H)
    assert r.status_code == 409 and (tmp_path / "cerveau" / REL).exists()


def test_les_outils_des_ia_sont_ecrits_ici_a_la_main():
    """Un outil de plus donné aux IA est une décision de l'usager. Ceux qui rangent passent par `gestes_ia` (TASK-154)."""
    assert {o["name"] for o in mcp_local.OUTILS} == {"cerveau_partage", "cerveau_chercher", "cerveau_lire", "cerveau_ajouter_fiche",
                                                     "cerveau_modifier_fiche"} | gestes_ia.GESTES
    assert gestes_ia.GESTES == {"cerveau_creer_categorie", "cerveau_deplacer_fiche", "cerveau_mettre_corbeille"}


def test_une_autre_fiche_du_meme_nom_renait(bac, app, tmp_path):
    """Jetée puis réapprise : elle a de nouveau sa ligne dans Évolution."""
    cfg = _cfg(tmp_path)
    contenu = (cfg.cerveau / REL).read_bytes()
    evolution.neurone(cfg, cfg.cerveau / REL)
    assert evolution.neurone(cfg, cfg.cerveau / REL) == []
    corbeille.mettre(cfg, REL)
    (cfg.cerveau / REL).write_bytes(contenu)
    assert [e["type"] for e in evolution.neurone(cfg, cfg.cerveau / REL)][:1] == ["neurone"]
