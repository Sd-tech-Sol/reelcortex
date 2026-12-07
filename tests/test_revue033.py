"""Corrections demandées par la revue indépendante REVIEW-TASK-033 (hors labo) : vidéo externe jamais déplacée,
extraits de recherche en texte clair, port réservé et réutilisable, fermeture propre, historique Git contrôlé."""
import socket
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from reelcortex import pipeline, serveur, structure
from reelcortex.images import ImageCle
from reelcortex.moteurs import Factice
from reelcortex.recherche import Index, nettoyer_extrait
from reelcortex.telechargement import Video
from reelcortex.transcription import Transcription

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture
def cerveau(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "_cfg"))
    racine = tmp_path / "cerveau"
    racine.mkdir()
    cfg = serveur.preparer_cerveau(racine)

    def fausses_images(video, dossier, duree, n):
        f = dossier / "img_00.jpg"
        Image.new("RGB", (64, 36), (40, 90, 160)).save(f)
        return [ImageCle(chemin=f, seconde=0.0)]
    monkeypatch.setattr(pipeline, "video_locale",
                        lambda c: Video(chemin=Path(c), titre=Path(c).stem, auteur="Créateur", duree=6))
    monkeypatch.setattr(pipeline.images, "extraire", fausses_images)
    monkeypatch.setattr(pipeline.transcription, "transcrire", lambda v, c: Transcription(texte="Une astuce de cuisine."))
    return cfg


def test_video_ajoutee_depuis_ailleurs_reste_en_place(cerveau, tmp_path):
    externe = tmp_path / "Mes videos" / "recette.mp4"
    externe.parent.mkdir()
    externe.write_bytes(b"\x00video")
    pipeline.traiter_un(str(externe), cerveau, Factice(), Index(cerveau.interne / "index.sqlite"),
                        progres=lambda e, t: None)
    assert externe.read_bytes() == b"\x00video"  # l'original de l'usager n'a pas bougé
    assert not list((cerveau.cerveau / structure.VIDEOS_TRAITEES).glob("*.mp4"))


def test_video_d_un_autre_dossier_du_cerveau_reste_en_place(cerveau):
    archives = cerveau.cerveau / "MES_ARCHIVES"
    archives.mkdir()
    (archives / "vieille.mp4").write_bytes(b"\x00video")
    pipeline.traiter_un(str(archives / "vieille.mp4"), cerveau, Factice(), Index(cerveau.interne / "index.sqlite"),
                        progres=lambda e, t: None)
    assert (archives / "vieille.mp4").is_file()  # hors boîte de dépôt : jamais déplacée ni supprimée


def test_videos_deposees_rangees_sans_ecraser(cerveau):
    depot = cerveau.cerveau / structure.DEPOT_VIDEOS
    depot.mkdir(parents=True, exist_ok=True)
    ranges = cerveau.cerveau / structure.VIDEOS_TRAITEES
    ranges.mkdir(parents=True, exist_ok=True)
    (ranges / "astuce.mp4").write_bytes(b"ancienne")
    (depot / "astuce.mp4").write_bytes(b"\x00video")
    pipeline.traiter_un(str(depot / "astuce.mp4"), cerveau, Factice(), Index(cerveau.interne / "index.sqlite"),
                        progres=lambda e, t: None)
    assert (ranges / "astuce.mp4").read_bytes() == b"ancienne" and (ranges / "astuce-1.mp4").is_file()


def test_extrait_de_recherche_en_texte_clair():
    assert nettoyer_extrait("voir ![cerf-volant](img/synthetique.webp) et [la doc](https://x.invalid) puis "
                            "[[note|alias]]") == "voir et la doc puis note"
    assert "img/" not in nettoyer_extrait("… volant](img/synthetique.webp) suite") and \
        "]" not in nettoyer_extrait("… volant](img/synthetique.webp) suite")


def test_port_reserve_garde_et_reutilisable():
    s, p = serveur.reserver_socket("127.0.0.1", _libre())
    try:
        s2, p2 = serveur.reserver_socket("127.0.0.1", p)  # occupé : le suivant
        s2.close()
        assert p2 != p
    finally:
        s.close()
    # juste après la fermeture (connexions en TIME_WAIT possibles), le même port est repris
    s3, p3 = serveur.reserver_socket("127.0.0.1", p)
    s3.close()
    assert p3 == p


def _libre() -> int:
    with socket.socket() as so:
        so.bind(("127.0.0.1", 0))
        return so.getsockname()[1]


def test_hote_ipv6_refuse_proprement():
    with pytest.raises(SystemExit):
        serveur.lancer(None, hote="::1", navigateur=False)


def test_fermeture_propre_avant_mise_a_jour(monkeypatch):
    class Faux:
        should_exit = False
    f = Faux()
    monkeypatch.setattr(serveur, "_SERVEURS", [f])
    sorties = []
    monkeypatch.setattr(serveur.os, "_exit", lambda c: sorties.append(c))
    import threading
    minuteries = []
    monkeypatch.setattr(threading, "Timer", lambda d, fn: minuteries.append((d, fn)) or type("T", (), {"start": lambda s: None})())
    serveur.fermer_programme(delai=0.1, secours=5)
    minuteries[0][1]()  # l'arrêt normal d'abord
    assert f.should_exit is True and sorties == []
    minuteries[1][1]()  # sortie forcée seulement en dernier recours
    assert sorties == [0]


def test_relance_reconnait_les_deux_applis_et_ne_rejoue_pas_une_commande(monkeypatch):
    from reelcortex import maj
    for nom in ("s2b-app", "reelcortex-app"):
        monkeypatch.setattr(sys, "argv", [f"C:\\x\\{nom}.exe"])
        assert maj._commande_relance()[1:3] == ["-m", "reelcortex.app"]
    for nom in ("ouvrir", "open", "cerveau", "brain"):
        monkeypatch.setattr(sys, "argv", ["C:\\x\\s2b.exe", "--cerveau", "D", nom])
        assert maj._commande_relance()[-1] == nom
    for argv in (["s2b", "labo", "m1", "integrer"], ["s2b", "mettre-a-jour"]):
        monkeypatch.setattr(sys, "argv", argv)
        assert maj._commande_relance() is None  # jamais rejouer une action ponctuelle


@pytest.mark.skipif(not __import__("shutil").which("git"), reason="git absent")
def test_historique_git_controle(tmp_path):
    sys.path.insert(0, str(RACINE / "scripts"))
    import publier
    d = tmp_path / "depot"
    d.mkdir()
    g = lambda *a, **env: subprocess.run(["git", *a], cwd=d, check=True, capture_output=True)
    g("init", "-q")
    (d / "a.txt").write_text("x", encoding="utf-8")
    g("add", "-A")
    g("-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", "commit", "-qm",
      "ok\n\nCo-Authored-By: Claude <noreply@anthropic.com>")
    assert publier.verifier_historique("HEAD", [], racine=d) == []
    (d / "b.txt").write_text("y", encoding="utf-8")
    g("add", "-A")
    courriel = "quelquun" + "@" + "fai-perso.net"  # assemblé : le fichier de test ne contient pas de trace
    chemin = "C:" + "\\" + "Us" + "ers" + "\\" + "jean" + "\\x"
    g("-c", "user.name=X", "-c", f"user.email={courriel}", "commit", "-qm", f"voir {chemin}")
    traces = publier.verifier_historique("HEAD", ["motsecret"], racine=d)
    assert any("courriel hors liste" in t for t in traces) and any("chemin Windows" in t for t in traces)
    assert not any("fai-perso" in t for t in traces)  # valeurs masquées


def test_index_d_une_ancienne_version_migre(tmp_path):
    import sqlite3
    f = tmp_path / "index.sqlite"
    db = sqlite3.connect(f)
    db.execute("CREATE VIRTUAL TABLE fiches USING fts5(chemin UNINDEXED, titre, mots, questions, corps, "
               "categorie UNINDEXED, resume UNINDEXED, tokenize='unicode61 remove_diacritics 2')")
    db.execute("INSERT INTO fiches VALUES ('a.md', 'cerf-volant', '', '', "
               "'voir ![une longue legende](img/synthetique.webp) et le vent', 'x', '')")
    db.commit()
    db.close()
    idx = Index(f)  # format 0.3.1 : migré à l'ouverture
    corps = idx.db.execute("SELECT corps FROM fiches").fetchone()[0]
    assert "img/" not in corps and "legende" not in corps and "vent" in corps
    assert idx.db.execute("PRAGMA user_version").fetchone()[0] == Index.VERSION
