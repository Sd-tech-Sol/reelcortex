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
    assert next(x for x in r if x["chemin"] == "06_PECHE/truite.md")["moins"] is True  # TASK-141 : par le sens seulement, donc à part
    assert "moins" not in r[0]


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


class Regle:
    """Un faux modèle dont on choisit la note de chaque texte avec la question « pêcher une belle truite » (autres axes : sujets)."""

    def __init__(self, notes, question):
        self.notes, self.question = notes, question

    def encoder(self, textes):
        v = np.zeros((len(textes), 6), np.float32)
        for i, x in enumerate(textes):
            if x == self.question:
                v[i, 0] = 1
                continue
            a, cousin = next((n for debut, n in self.notes.items() if x.startswith(debut)), (0.0, 0.0))
            v[i, 0], v[i, 1] = a, cousin
            v[i, 2 + i % 4] = (1 if i % 8 < 4 else -1) * max(0.0, 1 - a * a - cousin * cousin) ** 0.5
        return v


def _regle(tmp_path, question="pêcher une belle truite"):
    cfg = cerveau_factice(tmp_path / "c", n=0)
    fiche(cfg.cerveau, "06_PECHE", "forte", "Forte en rivière", ["ligne"])
    fiche(cfg.cerveau, "06_PECHE", "cousine", "Cousine du même genre", ["ligne"])
    fiche(cfg.cerveau, "06_PECHE", "loin", "Loin de tout", ["autre"])
    f = fiche(cfg.cerveau, "07_CUISINE", "passage", "Passage en cuisine", ["four"])
    f.write_text(f.read_text(encoding="utf-8") + "\nOn peut aussi pêcher une belle truite puis la cuire.\n", encoding="utf-8")
    index = Index(cfg.interne / "index.sqlite")
    index.reconstruire(cfg.cerveau)
    index.db.close()
    faux = Regle({"Forte": (0.6, 0.6), "Cousine": (0.17, 0.8), "Loin": (0.02, 0.0), "Passage": (0.02, 0.0)}, question)
    sens.synchroniser(cfg, faux)
    return cfg, faux


def test_deux_groupes_les_moins_proches_toujours_apres(tmp_path):
    cfg, faux = _regle(tmp_path)
    r = sens.chercher(cfg, "pêcher une belle truite", encodeur=faux)
    noms = [(x["chemin"].split("/")[1][:-3], bool(x.get("moins"))) for x in r]
    assert noms[0] == ("forte", False)
    assert ("cousine", True) in noms  # ressemble à la meilleure, un peu à la question
    assert ("passage", True) in noms  # a les mots, mais au passage, dans une fiche qui parle d'autre chose
    assert "loin" not in dict(noms)
    assert [m for _, m in noms] == sorted(m for _, m in noms)


def test_deux_mots_absents_donnent_des_suggestions_pas_un_resultat(tmp_path):
    """TASK-140, OWNER : « Général Tao… il n'y a pas de mot Général Tao », et l'application annonçait « 1 trouvé »."""
    cfg, faux = _regle(tmp_path, "pêcher truite")
    r = sens.chercher(cfg, "pêcher truite", encodeur=faux)
    assert r[0]["chemin"] == "06_PECHE/forte.md" and "07_CUISINE/passage.md" in chemins(r)
    assert all(x["moins"] for x in r)
    r = sens.chercher(cfg, "passage", encodeur=Regle({"Forte": (0.6, 0.6)}, "passage"))
    assert "moins" not in r[0] and r[0]["chemin"] == "07_CUISINE/passage.md"  # le mot y est : un vrai résultat


def test_un_mot_du_titre_n_est_jamais_relegue(tmp_path):
    cfg, faux = _regle(tmp_path, "passage")
    r = sens.chercher(cfg, "passage", encodeur=faux)
    assert r[0]["chemin"] == "07_CUISINE/passage.md" and "moins" not in r[0]


def test_une_partie_des_mots_seulement_va_dans_le_second_groupe(cerveau):
    cfg, faux = cerveau
    r = sens.chercher(cfg, "choisir un employeur demain", encodeur=faux)
    assert r[0]["chemin"] == "05_EMPLOI/cv.md" and "moins" not in r[0]
    assert "06_PECHE/hamecon.md" not in chemins(r)  # « choisir » seulement, et un autre sujet : un intrus
    assert len([x for x in r if x.get("moins")]) <= sens.MOINS_MAX + sens.MOTS_PARTIELS


def test_rien_de_proche_quelques_pistes_plutot_que_rien(tmp_path):
    cfg = cerveau_factice(tmp_path / "c", n=0)
    fiche(cfg.cerveau, "06_PECHE", "loin", "Loin de tout", ["autre"])
    index = Index(cfg.interne / "index.sqlite")
    index.reconstruire(cfg.cerveau)
    index.db.close()
    faux = Regle({}, "loin demain matin")
    sens.synchroniser(cfg, faux)
    assert [(x["chemin"], x.get("moins")) for x in sens.chercher(cfg, "loin demain matin", encodeur=faux)] == [("06_PECHE/loin.md", True)]


def test_chaque_recherche_montre_le_second_groupe_a_part():
    from pathlib import Path
    web = Path(sens.__file__).parent / "web"
    for nom in ("app.js", "tableau.js", "cerveau3d_ecrins.js"):
        js = (web / nom).read_text(encoding="utf-8")
        assert "Autres résultats" in js and "filter((x) => x.moins)" in js, nom
    assert "!x.moins" in (web / "cerveau3d.js").read_text(encoding="utf-8")  # le cerveau n'allume que les bonnes
    assert "children[etat.liste.i]" not in (web / "app.js").read_text(encoding="utf-8")  # le titre du groupe n'est pas un résultat
