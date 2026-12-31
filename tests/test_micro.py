"""TASK-137 : parler au lieu d'écrire. Aucun modèle de voix n'est chargé ici : on remplace Whisper par un faux."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from reelcortex import reseau_local, transcription as T
from reelcortex.serveur import MAX_DICTEE, creer_app, preparer_cerveau
from tests.aide_cerveau import cerveau_factice

H = {"X-S2B": "1"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "config"))
    cerveau_factice(tmp_path / "cerveau", n=3, graine=1)
    cfg = preparer_cerveau(tmp_path / "cerveau")
    c = TestClient(creer_app(cfg), base_url="http://127.0.0.1:8765", raise_server_exceptions=False)
    c.interne = cfg.interne
    return c


@pytest.mark.parametrize("dit, attendu", [
    ("Cherche-moi des recettes de pain.", "recettes de pain"),
    ("Trouve-moi mes fiches sur la pêche à la truite", "pêche à la truite"),
    ("Peux-tu me montrer les nœuds pour une bâche ?", "nœuds pour une bâche"),
    ("OK, je cherche une recette de crêpes.", "recette de crêpes"),
    ("Show me my notes about bread", "bread"),
    ("Find bread recipes.", "bread recipes"),
    # ce qui n'est pas une politesse ne se coupe pas
    ("Chercheur d'or", "Chercheur d'or"),
    ("Trouver un emploi", "Trouver un emploi"),
    ("Notes de cours", "Notes de cours"),
    ("Bonjour.", "Bonjour"),
    ("Les", "Les"),
])
def test_les_mots_utiles_seulement(dit, attendu):
    assert T.en_recherche(dit) == attendu


def _faux(monkeypatch, segments, audio=None):
    vu = {}

    def transcribe(son, **options):
        vu.update(options)
        return iter(segments), SimpleNamespace(language="fr")

    monkeypatch.setattr(T, "_charger", lambda conf: SimpleNamespace(transcribe=transcribe))
    monkeypatch.setattr(T, "_au_repos", lambda: None)
    monkeypatch.setattr(T, "_audio_16k", lambda f: np.zeros(16000, dtype=np.float32) if audio is None else audio)
    return vu


def _seg(texte, silence=0.1, sur=-0.2):
    return SimpleNamespace(text=texte, no_speech_prob=silence, avg_logprob=sur, start=0, end=1)


def test_dicter_la_langue_de_l_application(monkeypatch, tmp_path):
    vu = _faux(monkeypatch, [_seg(" Des recettes "), _seg("de pain.")])
    assert T.dicter(tmp_path / "x.webm", {}, "fr") == "Des recettes de pain." and vu["language"] == "fr"
    T.dicter(tmp_path / "x.webm", {"langue": "es"}, "fr")
    assert vu["language"] == "es"  # le réglage de la personne passe avant


@pytest.mark.parametrize("segments", [[], [_seg("Sous-titrage", silence=0.9, sur=-1.2)]])
def test_un_silence_n_invente_pas_de_mots(monkeypatch, tmp_path, segments):
    _faux(monkeypatch, segments)
    with pytest.raises(T.Muet):
        T.dicter(tmp_path / "x.webm", {}, "fr")


def test_la_voix_est_effacee_que_ca_marche_ou_non(client, monkeypatch):
    attente = client.interne / "televersements"
    vus = []

    def bon(fichier, conf, langue):
        vus.append(fichier.read_bytes())
        return "Cherche des recettes de pain."

    def muet(*a):
        raise T.Muet

    def panne(*a):
        raise RuntimeError("modèle abîmé")

    for faux, statut, corps in ((bon, 200, {"texte": "Cherche des recettes de pain.", "recherche": "recettes de pain"}),
                                (muet, 200, {"texte": "", "recherche": ""}), (panne, 502, None)):
        monkeypatch.setattr(T, "dicter", faux)
        r = client.post("/api/dictee", content=b"voix", headers=H)
        assert r.status_code == statut
        if corps:
            assert r.json() == corps
        else:
            assert "modèle abîmé" in r.json()["detail"]  # une panne se dit, elle ne passe pas pour un silence
        assert not list(attente.iterdir())
    assert vus == [b"voix"]


def test_dictee_vide_ou_trop_longue(client, monkeypatch):
    monkeypatch.setattr(T, "dicter", lambda *a: pytest.fail("rien à transcrire"))
    assert client.post("/api/dictee", content=b"", headers=H).status_code == 400
    assert client.post("/api/dictee", content=b"x" * (MAX_DICTEE + 1), headers=H).status_code == 413
    assert not list((client.interne / "televersements").iterdir())


def test_rien_ne_se_telecharge_sans_le_dire(client, monkeypatch):
    monkeypatch.setattr(T, "_MODELE", None)
    monkeypatch.setattr(T, "_charger", lambda conf: pytest.fail("demander l'état ne charge rien"))
    monkeypatch.setattr("faster_whisper.utils.download_model", lambda nom, local_files_only=False: (_ for _ in ()).throw(FileNotFoundError(nom))
                        if local_files_only else pytest.fail("téléchargement caché"))
    r = client.get("/api/dictee").json()
    assert r["pret"] is False and r["taille_mo"]


def test_la_dictee_reste_sur_cet_ordinateur():
    """Ouvrir cette route au téléphone serait une décision du propriétaire (docs/CONTROLES.md, n° 20)."""
    texte = open(reseau_local.__file__, encoding="utf-8").read()
    assert "dictee" not in texte


def test_un_modele_deja_la_s_ouvre_sans_internet(monkeypatch):
    """Avant : chaque chargement demandait à Hugging Face si le modèle avait changé, même hors ligne."""
    essais = []

    class Faux:
        def __init__(self, nom, device, compute_type, local_files_only=False):
            essais.append((device, local_files_only))
            if casse and local_files_only:
                raise RuntimeError("copie incomplète")

    monkeypatch.setattr("faster_whisper.WhisperModel", Faux)
    monkeypatch.setattr(T, "_choisir_appareil", lambda a: ("cpu", "int8"))
    for present, casse, attendu in ((True, False, [("cpu", True)]), (True, True, [("cpu", True), ("cpu", False)]), (False, False, [("cpu", False)])):
        monkeypatch.setattr(T, "_MODELE", None)
        monkeypatch.setattr(T, "_MODELE_NOM", None)
        monkeypatch.setattr(T, "_sur_disque", lambda nom: present)
        essais.clear()
        assert isinstance(T._charger({}), Faux) and essais == attendu
