"""Doublons : le cerveau vérifie s'il détient déjà l'information avant d'ajouter une fiche (synthétique)."""
from pathlib import Path

import pytest
from PIL import Image

from reelcortex import doublons, pipeline
from reelcortex.config import Config
from reelcortex.images import ImageCle
from reelcortex.moteurs import Factice
from reelcortex.recherche import Index
from reelcortex.telechargement import Video
from reelcortex.transcription import Transcription

from .aide_cerveau import fiche


@pytest.fixture
def cerveau(tmp_path, monkeypatch):
    from reelcortex.serveur import preparer_cerveau

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    racine = tmp_path / "cerveau"
    racine.mkdir()
    cfg = preparer_cerveau(racine)

    def fausse_video(chemin):
        return Video(chemin=Path(chemin), titre=Path(chemin).stem.replace("_", " "), auteur="Créateur", duree=6)

    def fausses_images(video, dossier, duree, n):
        sortie = []
        for i in range(2):
            f = dossier / f"img_{i:02d}.jpg"
            Image.new("RGB", (64, 36), (40 * i, 90, 160)).save(f)
            sortie.append(ImageCle(chemin=f, seconde=float(i)))
        return sortie

    monkeypatch.setattr(pipeline, "video_locale", fausse_video)
    monkeypatch.setattr(pipeline.images, "extraire", fausses_images)
    monkeypatch.setattr(pipeline.transcription, "transcrire", lambda v, c: Transcription(texte="Un nœud pour la bâche."))
    return cfg


def _video(cfg, nom: str) -> str:
    f = cfg.cerveau / "00_BOITE_DEPOT" / "02_VIDEOS_DEPOSEES_ICI" / nom
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"\x00video")
    return str(f)


def test_meme_video_deux_fois_pas_de_deuxieme_fiche(cerveau):
    cfg, index = cerveau, Index(cerveau.interne / "index.sqlite")
    premiere = pipeline.traiter_un(_video(cfg, "noeud_bache.mp4"), cfg, Factice(), index, progres=lambda e, t: None)
    pipeline.terminer(cfg, str(Path(_video(cfg, "noeud_bache.mp4"))))  # la file a noté la réussite
    messages = []
    seconde = pipeline.traiter_un(_video(cfg, "noeud_bache.mp4"), cfg, Factice(), index,
                                  progres=lambda e, t: messages.append(t))
    assert seconde == premiere  # aucune nouvelle fiche
    assert len(list((cfg.cerveau).glob("*/*.md"))) - len(list(cfg.cerveau.glob("00_*/*.md"))) == 1
    assert any("Déjà dans ton cerveau" in m for m in messages)
    assert "Aussi vue dans" in premiere.read_text(encoding="utf-8")


def test_meme_sujet_avec_du_nouveau_deux_fiches_reliees(cerveau):
    cfg, index = cerveau, Index(cerveau.interne / "index.sqlite")
    a = pipeline.traiter_un(_video(cfg, "noeud_bache.mp4"), cfg, Factice(), index, progres=lambda e, t: None)
    b = pipeline.traiter_un(_video(cfg, "noeud_bache_variante.mp4"), cfg, Factice(), index, progres=lambda e, t: None)
    assert a != b and a.exists() and b.exists()
    assert "Voir aussi" in a.read_text(encoding="utf-8") and "Voir aussi" in b.read_text(encoding="utf-8")


def test_desactive_ou_sujet_different(cerveau):
    cfg, index = cerveau, Index(cerveau.interne / "index.sqlite")
    fiche(cfg.cerveau, "01_CUISINE_RECETTES", "sauce-soja", "Sauce soja maison", ["sauce", "soja", "gingembre"])
    index.reconstruire(cfg.cerveau)
    analyse = {"titre": "Nœud de chaise", "mots_cles": ["nœud", "corde", "escalade"], "contenu_markdown": "x"}
    assert doublons.verifier(cfg, analyse, Factice(), index) is None  # rien de ressemblant : pas d'appel IA
    cfg.data["doublons"]["verifier"] = False
    assert doublons.verifier(cfg, {"titre": "Sauce soja maison", "mots_cles": ["sauce", "soja"]}, Factice(), index) is None


def test_scanner_et_archiver_sans_rien_supprimer(cerveau):
    cfg, index = cerveau, Index(cerveau.interne / "index.sqlite")
    a = fiche(cfg.cerveau, "01_CUISINE_RECETTES", "sauce-tare", "Sauce tare teriyaki maison",
              ["sauce", "teriyaki", "soja", "gingembre"])
    b = fiche(cfg.cerveau, "01_CUISINE_RECETTES", "sauce-teriyaki", "Sauce teriyaki maison rapide",
              ["sauce", "teriyaki", "soja", "sesame"])
    fiche(cfg.cerveau, "02_CAMPING_PLEIN_AIR", "noeud", "Nœud de bâche", ["noeud", "bache", "corde"])
    (cfg.cerveau / "01_CUISINE_RECETTES" / "img" / "sauce-tare").mkdir(parents=True)
    (cfg.cerveau / "01_CUISINE_RECETTES" / "img" / "sauce-tare" / "01.webp").write_bytes(b"RIFF")
    index.reconstruire(cfg.cerveau)
    paires = doublons.scanner(cfg)
    assert len(paires) == 1 and {paires[0]["a"]["chemin"], paires[0]["b"]["chemin"]} == {
        "01_CUISINE_RECETTES/sauce-tare.md", "01_CUISINE_RECETTES/sauce-teriyaki.md"}
    dest = doublons.archiver(cfg, a, b, index, "Doublon.")
    assert dest.exists() and not a.exists() and "Remplacée par" in dest.read_text(encoding="utf-8")
    assert (dest.parent / "img" / "sauce-tare" / "01.webp").exists()
    assert not index.chercher("tare")
    doublons.ignorer(cfg, "x.md", "y.md")
    assert doublons.scanner(cfg) == []


def test_api_doublons(cerveau):
    from fastapi.testclient import TestClient

    from reelcortex.serveur import creer_app

    cfg = cerveau
    fiche(cfg.cerveau, "01_CUISINE_RECETTES", "sauce-tare", "Sauce tare teriyaki maison", ["sauce", "teriyaki", "soja"])
    fiche(cfg.cerveau, "01_CUISINE_RECETTES", "sauce-teriyaki", "Sauce teriyaki maison", ["sauce", "teriyaki", "soja"])
    c = TestClient(creer_app(Config.charger(cfg.cerveau)))
    H = {"X-S2B": "1"}
    assert len(c.get("/api/doublons").json()["paires"]) == 1
    corps = {"archiver": "01_CUISINE_RECETTES/sauce-tare.md", "garder": "01_CUISINE_RECETTES/sauce-teriyaki.md"}
    assert c.post("/api/doublons/archiver", json=corps).status_code == 403
    assert c.post("/api/doublons/archiver", json={"archiver": "../x.md", "garder": corps["garder"]}, headers=H).status_code == 404
    r = c.post("/api/doublons/archiver", json=corps, headers=H).json()
    assert r["archivee"].startswith("00_BOITE_DEPOT/04_FICHES_REMPLACEES/")
    assert c.get("/api/doublons").json()["paires"] == []
