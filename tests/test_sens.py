"""TASK-121 : la recherche par le sens. Le vrai modèle (235 Mo) n'est pas téléchargé ici : un faux encodeur met les textes
d'un même thème au même endroit. Les mesures avec le vrai modèle sont dans docs/tasks/TASK-121.md."""
from __future__ import annotations

import hashlib
import io

import numpy as np
import pytest

from reelcortex import sens
from reelcortex.recherche import Index
from tests.aide_cerveau import cerveau_factice, fiche

THEMES = (("entrevue", "embauche", "employeur", "emploi"), ("truite", "poisson", "hameçon", "rivière"), ("pain", "gâteau", "four"))


class Faux:
    """Trois axes, un par thème, et un penchant commun à tous les textes, comme les vrais modèles."""

    def __init__(self):
        self.vus = []

    def encoder(self, textes):
        self.vus += textes
        v = np.array([[3.0] + [sum(m in x.lower() for m in theme) for theme in THEMES] + [0.01] for x in textes], np.float32)
        return v / np.linalg.norm(v, axis=1, keepdims=True)


@pytest.fixture
def cerveau(tmp_path):
    cfg = cerveau_factice(tmp_path / "c", n=6)
    fiche(cfg.cerveau, "05_EMPLOI", "cv", "Cinq questions d'entrevue d'embauche", ["embauche"])
    fiche(cfg.cerveau, "06_PECHE", "truite", "La truite en rivière", ["truite"])
    fiche(cfg.cerveau, "06_PECHE", "hamecon", "Choisir un hameçon", ["hameçon"])
    index = Index(cfg.interne / "index.sqlite")
    index.reconstruire(cfg.cerveau)
    index.db.close()
    faux = Faux()
    sens.synchroniser(cfg, faux)
    return cfg, faux


def chemins(r):
    return [x["chemin"] for x in r]


def test_trouve_sans_mot_en_commun_et_le_dit(cerveau):
    cfg, faux = cerveau
    r = sens.chercher(cfg, "rencontrer un employeur", encodeur=faux)
    assert r[0]["chemin"] == "05_EMPLOI/cv.md" and r[0]["sens"] is True and r[0]["resume"]
    assert "06_PECHE/truite.md" not in chemins(r)  # rien à voir : pas montrée


def test_les_mots_exacts_restent_en_tete(cerveau):
    cfg, faux = cerveau
    r = sens.chercher(cfg, "hameçon", encodeur=faux)
    assert r[0]["chemin"] == "06_PECHE/hamecon.md" and "sens" not in r[0]
    assert "06_PECHE/truite.md" in chemins(r)


def test_eteinte_ou_en_panne_la_recherche_par_mots_est_identique(cerveau, monkeypatch):
    cfg, _ = cerveau
    index = Index(cfg.interne / "index.sqlite")
    attendu = index.chercher("truite", n=30)
    index.db.close()
    assert attendu and sens.chercher(cfg, "truite") == attendu  # éteinte par défaut

    class Casse:
        def encoder(self, textes):
            raise RuntimeError("modèle abîmé")
    assert sens.chercher(cfg, "truite", encodeur=Casse()) == attendu


def test_un_acces_limite_ne_voit_ni_la_fiche_ni_un_trou(cerveau):
    cfg, faux = cerveau
    permis = lambda c: c.startswith("06_PECHE/")  # noqa: E731
    assert chemins(sens.chercher(cfg, "rencontrer un employeur", permis=permis, encodeur=faux)) == []
    assert chemins(sens.chercher(cfg, "un poisson", permis=permis, encodeur=faux))
    assert all(c.startswith("05_") for c in chemins(sens.chercher(cfg, "rencontrer un employeur", categorie="05_EMPLOI", encodeur=faux)))


def test_seules_les_fiches_changees_sont_relues(cerveau):
    cfg, faux = cerveau
    faux.vus.clear()
    assert sens.synchroniser(cfg, faux) == 0 and not faux.vus
    f = cfg.cerveau / "06_PECHE/truite.md"
    avant = f.read_text(encoding="utf-8")
    f.write_text(avant + "\nUne note au bas.\n", encoding="utf-8")
    assert sens.synchroniser(cfg, faux) == 0  # le titre, le résumé et les mots-clés n'ont pas changé
    f.write_text(avant.replace("La truite en rivière", "Le pain au four"), encoding="utf-8")
    (cfg.cerveau / "06_PECHE/hamecon.md").unlink()
    assert sens.synchroniser(cfg, faux) == 1
    assert "06_PECHE/hamecon.md" not in sens.proches(cfg, "un poisson", encodeur=faux)


def test_interrompue_elle_garde_ce_qui_est_fait(tmp_path):
    cfg, faux = cerveau_factice(tmp_path / "c", n=30), Faux()
    tours = iter([True, False])
    assert sens.synchroniser(cfg, faux, continuer=lambda: next(tours)) == 8
    assert sens.synchroniser(cfg, faux) == 22


def test_les_fiches_ne_sont_que_lues(cerveau):
    cfg, faux = cerveau
    photo = lambda: {f: (f.stat().st_mtime_ns, f.read_bytes()) for f in cfg.cerveau.rglob("*.md")}  # noqa: E731
    avant = photo()
    sens.synchroniser(cfg, faux)
    sens.chercher(cfg, "rencontrer un employeur", encodeur=faux)
    assert photo() == avant


def test_un_fichier_different_de_celui_attendu_n_est_jamais_garde(tmp_path, monkeypatch):
    monkeypatch.setenv("S2B_DOSSIER_CACHE", str(tmp_path / "cache"))
    bon = b"x" * 3000
    monkeypatch.setattr(sens, "FICHIERS", {"modele.onnx": ("https://exemple.test/m", 3000, hashlib.sha256(bon).hexdigest())})
    for mauvais in (b"y" * 3000, b"x" * 10, b"x" * 5000):
        with pytest.raises(ValueError):
            sens.recuperer(lambda p: None, ouvrir=lambda *a, m=mauvais, **k: io.BytesIO(m))
        assert not sens.modele_pret() and not list(sens.dossier_modele().iterdir())
    vus = []
    sens.recuperer(vus.append, ouvrir=lambda *a, **k: io.BytesIO(bon))
    assert sens.modele_pret() and vus[-1] == 100


def test_les_adresses_sont_figees():
    for adresse, octets, sha in sens.FICHIERS.values():
        assert adresse.startswith("https://huggingface.co/") and "/main/" not in adresse and len(sha) == 64 and octets > 0


def test_allumer_telecharge_sur_demande_seulement(cerveau, monkeypatch):
    from fastapi.testclient import TestClient

    from reelcortex.serveur import creer_app

    cfg, _ = cerveau
    appels = []
    monkeypatch.setattr(sens.TELECHARGEMENT, "demarrer", lambda ensuite=None: appels.append(1) or True)
    c = TestClient(creer_app(cfg), base_url="http://127.0.0.1")
    e = c.get("/api/sens").json()
    assert e["actif"] is False and e["modele_pret"] is False and c.get("/api/chercher?q=truite").json()["resultats"] and not appels
    assert c.post("/api/sens", json={"actif": True}).status_code == 403  # une autre page ne peut pas l'allumer
    r = c.post("/api/sens", json={"actif": True}, headers={"X-S2B": "1"})
    assert r.status_code == 200 and r.json()["actif"] is True and appels == [1]
    assert c.post("/api/sens", json={"actif": "oui"}, headers={"X-S2B": "1"}).status_code == 400


def test_le_seuil_suit_la_taille_du_cerveau():
    assert sens.seuil(10) == sens.seuil(100) == sens.SEUIL_PETIT < sens.seuil(400) < sens.seuil(1000) == sens.seuil(9000)


def test_des_mots_partiels_ne_noient_pas_les_fiches_de_meme_sens():
    r = sens._melanger([f"mot{i}" for i in range(30)], False, ["a", "b", "c"], False)
    assert r[:3] == ["a", "b", "c"] and len(r) == 3 + sens.MOTS_PARTIELS
