"""TASK-007 : tout faire depuis l'interface (assistant, apprendre, file, réglages, tests)."""
import json
import os
import stat
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from shorts2brain import coffre, pipeline, travaux
from shorts2brain.config import Config
from shorts2brain.etat import Etat
from shorts2brain.serveur import creer_app

H = {"X-S2B": "1"}
LIEN = "https://www.facebook.com/reel/1234567890123456"


@pytest.fixture(autouse=True)
def reglages_isoles(tmp_path, monkeypatch):
    """Coffre et mémoire du cerveau dans un dossier jetable (jamais ceux de l'utilisateur)."""
    d = tmp_path / "_config_utilisateur"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(d))
    monkeypatch.setenv("APPDATA", str(d))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("S2B_CERVEAU", raising=False)
    return d


def _cerveau(tmp_path) -> TestClient:
    racine = tmp_path / "cerveau"
    racine.mkdir()
    from shorts2brain.serveur import preparer_cerveau

    cfg = preparer_cerveau(racine)
    cfg.data["moteur"]["nom"] = "factice"
    cfg.sauver()
    return TestClient(creer_app(Config.charger(racine)))


def test_assistant_sans_cerveau(tmp_path):
    c = TestClient(creer_app(None))
    info = c.get("/api/info").json()
    assert info["pret"] is False and info["defaut"].endswith("Cerveau_Videos")
    assert c.get("/api/graphe").status_code == 409
    assert c.post("/api/cerveau", json={"chemin": str(tmp_path / "neuf")}).status_code == 403  # sans en-tête
    assert c.post("/api/cerveau", json={"chemin": "relatif/dossier"}, headers=H).status_code == 400
    r = c.post("/api/cerveau", json={"chemin": str(tmp_path / "neuf")}, headers=H)
    assert r.status_code == 200
    assert (tmp_path / "neuf" / ".s2b" / "config.toml").exists()
    assert (tmp_path / "neuf" / "00_BOITE_DEPOT").is_dir()
    assert c.get("/api/info").json()["pret"] is True
    assert c.get("/api/graphe").status_code == 200


def test_dossier_deja_rempli_recoit_un_sous_dossier(tmp_path):
    rempli = tmp_path / "Documents"
    rempli.mkdir()
    (rempli / "facture.pdf").write_bytes(b"%PDF")
    c = TestClient(creer_app(None))
    r = c.post("/api/cerveau", json={"chemin": str(rempli)}, headers=H).json()
    assert Path(r["chemin"]) == (rempli / "Cerveau_Videos").resolve()
    assert sorted(p.name for p in rempli.iterdir()) == ["Cerveau_Videos", "facture.pdf"]


def test_apprendre_liens_et_fichiers(tmp_path):
    c = _cerveau(tmp_path)
    r = c.post("/api/apprendre", json={"texte": f"regarde ça {LIEN} et {LIEN}", "lancer": False}, headers=H)
    assert r.status_code == 200 and r.json()["ajoutes"] == 1
    assert c.post("/api/apprendre", json={"texte": "pas de lien", "lancer": False}, headers=H).status_code == 400
    assert c.post("/api/apprendre", json={"texte": LIEN}).status_code == 403

    r = c.post("/api/apprendre/fichier", params={"nom": "../../mon reel?.mp4", "lancer": False},
               content=b"\x00\x00\x00\x18ftypmp42", headers=H)
    assert r.status_code == 200 and r.json()["genre"] == "video"
    depot = tmp_path / "cerveau" / "00_BOITE_DEPOT" / "02_VIDEOS_DEPOSEES_ICI"
    assert [p.name for p in depot.iterdir()] == ["mon reel_.mp4"]  # nom nettoyé, rangé dans la boîte de dépôt

    export = json.dumps({"messages": [{"share": {"link": "https://www.instagram.com/reel/AbCdEf123/"}}]})
    r = c.post("/api/apprendre/fichier", params={"nom": "message_1.json", "lancer": False},
               content=export.encode(), headers=H)
    assert r.status_code == 200 and r.json()["ajoutes"] == 1
    assert c.post("/api/apprendre/fichier", params={"nom": "virus.exe"}, content=b"MZ", headers=H).status_code == 415
    assert not list((tmp_path / "cerveau" / ".s2b" / "televersements").iterdir())  # aucun reste

    file = c.get("/api/file").json()
    assert file["compte"]["a_faire"] == 3
    locaux = [e for e in file["elements"] if not e["source"].startswith("http")]
    assert locaux[0]["affiche"] == "mon reel_.mp4"


def test_ouvrier_traite_la_file_avec_conseils(tmp_path, monkeypatch):
    c = _cerveau(tmp_path)
    racine = tmp_path / "cerveau"

    def faux_traiter(source, cfg, moteur, index, progres=None):
        progres(1, "téléchargement")
        if "9999" in source:
            raise RuntimeError("ERROR: Sign in to confirm your age. This video may be inappropriate")
        progres(5, "écriture de la fiche")
        f = racine / "99_AUTRE" / "fiche-test.md"
        f.parent.mkdir(exist_ok=True)
        f.write_text("---\ntitre: \"Test\"\n---\n", encoding="utf-8")
        return f

    monkeypatch.setattr(pipeline, "traiter_un", faux_traiter)
    texte = f"{LIEN} https://www.facebook.com/reel/9999999999999999"
    assert c.post("/api/apprendre", json={"texte": texte}, headers=H).json()["ajoutes"] == 2
    ouvrier = c.app.state.ouvrier
    ouvrier.attendre(10)
    assert not ouvrier.actif()
    genres = [e["genre"] for e in ouvrier.evenements(0)]
    assert genres[0] == "debut" and "reussi" in genres and "echec" in genres and genres[-1] == "fin"
    echec = next(e for e in ouvrier.evenements(0) if e["genre"] == "echec")
    assert "cookies" in echec["conseil"]
    file = c.get("/api/file").json()
    assert file["compte"] == {"fait": 1, "echec": 1}
    assert "Réglages" in next(e for e in file["elements"] if e["statut"] == "echec")["conseil"]
    assert not (racine / ".s2b" / pipeline.VERROU).exists()  # verrou rendu

    src = next(e["source"] for e in file["elements"] if e["statut"] == "echec")
    assert c.post("/api/file/retirer", json={"source": src}, headers=H).json()["retire"] is True
    assert c.get("/api/file").json()["compte"].get("echec", 0) == 0


def test_un_seul_traitement_a_la_fois(tmp_path):
    racine = tmp_path / "c"
    cfg = Config.charger(racine)
    with pipeline.verrou_traitement(cfg):
        with pytest.raises(pipeline.DejaEnCours):
            with pipeline.verrou_traitement(cfg):
                pass
    with pipeline.verrou_traitement(cfg):  # rendu après usage
        pass


def test_reglages_valides_et_secrets_hors_du_cerveau(tmp_path, reglages_isoles):
    c = _cerveau(tmp_path)
    g = c.get("/api/reglages").json()
    assert g["valeurs"]["moteur.nom"] == "factice" and g["cle_api"] is False and g["cookies"] is False
    assert c.post("/api/reglages", json={"moteur.nom": "codex", "transcription.modele_whisper": "base"},
                  headers=H).status_code == 200
    cfg = Config.charger(tmp_path / "cerveau")
    assert cfg["moteur"]["nom"] == "codex" and cfg["transcription"]["modele_whisper"] == "base"
    for mauvais in ({"moteur.nom": "rm -rf"}, {"claude_code.commande": "evil.exe"}, {"images.max_fiche": 99},
                    {"video.cookies_fichier": "C:/autre.txt"}, {"general.region": "a\nb"}, {"ollama.url": "file:///x"}):
        assert c.post("/api/reglages", json=mauvais, headers=H).status_code == 400, mauvais
    assert c.post("/api/reglages", json={"moteur.nom": "ollama"}).status_code == 403

    secret = "sk-ant-api03-FAUSSE-CLE-DE-TEST"
    assert c.post("/api/reglages/cle", json={"cle": secret}, headers=H).json()["cle_api"] is True
    assert coffre.cle_anthropic() == secret
    assert secret not in c.get("/api/reglages").text
    cerveau_entier = "".join(p.read_text(errors="ignore") for p in (tmp_path / "cerveau").rglob("*") if p.is_file())
    assert secret not in cerveau_entier

    assert c.post("/api/reglages/cookies", content=b"pas des cookies", headers=H).status_code == 400
    faux = b"# Netscape HTTP Cookie File\n.example.com\tTRUE\t/\tTRUE\t0\tnom\tvaleur-synthetique\n"
    assert c.post("/api/reglages/cookies", content=faux, headers=H).status_code == 200
    g = c.get("/api/reglages").json()
    assert g["cookies"] is True and g["valeurs"]["video.cookies_fichier"] == ""
    chemin_cookies = Path(Config.charger(tmp_path / "cerveau")["video"]["cookies_fichier"])
    assert reglages_isoles in chemin_cookies.parents  # rangé dans le coffre, pas dans le cerveau
    assert c.post("/api/reglages", json={"video.cookies_fichier": ""}, headers=H).status_code == 200


def test_tester_moteur_et_ordi(tmp_path):
    c = _cerveau(tmp_path)
    r = c.post("/api/moteur/tester", json={"nom": "factice"}, headers=H).json()
    assert r["ok"] is True
    r = c.post("/api/moteur/tester", json={"nom": "anthropic"}, headers=H).json()
    assert r["ok"] is False and "clé" in r["detail"].lower()
    o = c.get("/api/ordi").json()
    assert {"memoire_go", "cartes", "outils", "conseils"} <= set(o)
    assert any(x["sujet"].startswith("Moteur 100 % local") for x in o["conseils"])


@pytest.mark.skipif(sys.platform == "win32", reason="faux exécutable en script shell")
def test_moteur_codex_lecture_seule(tmp_path, monkeypatch):
    from shorts2brain.images import ImageCle
    from shorts2brain.moteurs import Codex

    bac = tmp_path / "bin"
    bac.mkdir()
    trace = tmp_path / "args.txt"
    faux = bac / "codex"
    faux.write_text("#!/bin/sh\n"
                    f'echo "$@" > "{trace}"\n'
                    'while [ "$1" != "-o" ]; do shift; done\n'
                    "cat > /dev/null\n"
                    'printf \'{"titre": "ok", "categorie": "99_AUTRE"}\' > "$2"\n')
    faux.chmod(faux.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{bac}{os.pathsep}{os.environ['PATH']}")
    travail = tmp_path / "travail"
    travail.mkdir()
    img = travail / "01.jpg"
    img.write_bytes(b"\xff\xd8")
    res = Codex({}).analyser(travail, "consigne", [ImageCle(chemin=img, seconde=1.0)])
    assert res["titre"] == "ok"
    args = trace.read_text()
    assert "exec" in args and "-s read-only" in args and "--ephemeral" in args and "-i" in args


def test_conseils_clairs():
    assert "cookies" in travaux.conseil("ERROR: [facebook] This video is only available for registered users")
    assert "connexion" in travaux.conseil("urlopen error timed out")
    assert travaux.conseil("bizarre")


def test_apercu_image_et_ouvrir_le_dossier(tmp_path, monkeypatch):
    from shorts2brain import serveur
    from shorts2brain.serveur import creer_app

    from .aide_cerveau import cerveau_factice

    cfg = cerveau_factice(tmp_path, n=4)
    d = tmp_path / "01_CUISINE_RECETTES" / "img" / "fiche-0000"
    d.mkdir(parents=True)
    (d / "02.webp").write_bytes(b"RIFF")
    (d / "01.webp").write_bytes(b"RIFF")
    c = TestClient(creer_app(cfg))
    neurones = {n["id"]: n for n in c.get("/api/graphe").json()["neurones"]}
    assert neurones["01_CUISINE_RECETTES/fiche-0000.md"]["image"] == "01_CUISINE_RECETTES/img/fiche-0000/01.webp"
    assert neurones["02_CAMPING_PLEIN_AIR/fiche-0001.md"]["image"] == ""

    ouverts = []
    monkeypatch.setattr(serveur, "montrer_dans_explorateur", lambda f: ouverts.append(f))
    corps = {"chemin": "01_CUISINE_RECETTES/fiche-0000.md"}
    assert c.post("/api/fiche/montrer", json=corps).status_code == 403  # protection CSRF
    assert c.post("/api/fiche/montrer", json=corps, headers=H).status_code == 200
    assert ouverts == [tmp_path / "01_CUISINE_RECETTES" / "fiche-0000.md"]
    for mauvais in ("../../etc/passwd", ".s2b/config.toml", "C:/Windows/system32/calc.exe"):
        assert c.post("/api/fiche/montrer", json={"chemin": mauvais}, headers=H).status_code == 404
    assert len(ouverts) == 1
