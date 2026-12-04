"""Langues (TASK-028, côté Python) : langue du système, t(), /langue.js et /api/langue, nouveaux cerveaux en
anglais, alias anglais de la CLI, mondes et consignes. Données synthétiques; dossier de réglages temporaire."""
import json

import pytest
from fastapi.testclient import TestClient

from shorts2brain import cli, consigne, langue, mondes
from shorts2brain.config import CATEGORIES_EN, DEFAUTS, Config
from shorts2brain.serveur import creer_app

from .aide_cerveau import fiche

H = {"X-S2B": "1"}


@pytest.fixture
def reglages(tmp_path, monkeypatch):
    """Réglages de l'usager dans un dossier temporaire (jamais le vrai dossier personnel)."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "_cfg"))
    monkeypatch.delenv("S2B_CERVEAU", raising=False)
    langue._memo.clear()
    return tmp_path / "_cfg"


@pytest.fixture
def dico_en(monkeypatch):
    """Un petit dictionnaire anglais synthétique, indépendant du contenu de langues/en.json."""
    d = {"Bonjour {0}": "Hello {0}", "Cuisine": "Kitchen", "Le chef": "The chef", "La découpe": "Cutting",
         "Chef": "Chef", "Cellule": "Cell"}
    monkeypatch.setattr(langue, "dictionnaire", lambda code="en": d if code == "en" else {})
    return d


# ------------------------------------------------------------------ langue du système
@pytest.mark.parametrize("env,attendu", [
    ({"LANG": "fr_CA.UTF-8"}, "fr"),
    ({"LANG": "en_US.UTF-8"}, "en"),
    ({"LANGUAGE": "fr:en", "LANG": "en_US.UTF-8"}, "fr"),
    ({"LC_ALL": "de_DE.UTF-8"}, "en"),
    ({"LANG": "C.UTF-8"}, "en"),
    ({}, "en"),
])
def test_langue_systeme_linux(env, attendu):
    assert langue.langue_systeme(env=env, plateforme="linux") == attendu


def test_langue_systeme_macos(monkeypatch):
    monkeypatch.setattr(langue, "_mac", lambda: "fr-CA")
    assert langue.langue_systeme(env={}, plateforme="darwin") == "fr"
    monkeypatch.setattr(langue, "_mac", lambda: "en-GB")
    assert langue.langue_systeme(env={"LANG": "fr_FR.UTF-8"}, plateforme="darwin") == "en"
    monkeypatch.setattr(langue, "_mac", lambda: None)  # rien de lisible : on retombe sur les variables
    assert langue.langue_systeme(env={"LANG": "fr_FR.UTF-8"}, plateforme="darwin") == "fr"


def test_langue_systeme_windows(monkeypatch):
    monkeypatch.setattr(langue, "_windows", lambda: "fr_CA")
    assert langue.langue_systeme(env={}, plateforme="win32") == "fr"
    monkeypatch.setattr(langue, "_windows", lambda: "en_US")
    assert langue.langue_systeme(env={"LANG": "fr_FR"}, plateforme="win32") == "en"
    monkeypatch.setattr(langue, "_windows", lambda: None)
    assert langue.langue_systeme(env={}, plateforme="win32") == "en"


# ------------------------------------------------------------------ t()
def test_t_parametres_et_repli(monkeypatch, dico_en):
    monkeypatch.setenv("S2B_LANGUE", "en")
    assert langue.t("Bonjour {0}", "Léa") == "Hello Léa"
    assert langue.t("Texte sans traduction {0}", 3) == "Texte sans traduction 3"  # repli : le français
    assert langue.t("Cuisine") == "Kitchen"
    assert langue.t("Cuisine", _code="fr") == "Cuisine"  # langue forcée (ex. fiches en français)
    monkeypatch.setenv("S2B_LANGUE", "fr")
    assert langue.t("Bonjour {0}", "Léa") == "Bonjour Léa"
    assert langue.t("Bonjour {0}", "Léa", _code="en") == "Hello Léa"


def test_t_traduction_abimee_retombe_sur_le_francais(monkeypatch):
    monkeypatch.setattr(langue, "dictionnaire", lambda code="en": {"Il reste {0} fiches": "Only {1} notes"})
    monkeypatch.setenv("S2B_LANGUE", "en")
    assert langue.t("Il reste {0} fiches", 4) == "Il reste 4 fiches"


def test_marquer_et_codes():
    assert langue.marquer("Cuisine") == "Cuisine"
    assert langue.code_de("français") == "fr" and langue.code_de("French") == "fr"
    assert langue.code_de("English") == "en" and langue.code_de("") == "en"


# ------------------------------------------------------------------ points d'accès
def test_langue_js_et_api(reglages, monkeypatch):
    monkeypatch.delenv("S2B_LANGUE", raising=False)
    monkeypatch.setattr(langue, "langue_systeme", lambda env=None, plateforme=None: "fr")
    c = TestClient(creer_app(None))
    js = c.get("/langue.js")
    assert js.status_code == 200 and js.text.startswith("window.S2B_LANGUE = ")
    assert json.loads(js.text.split("=", 1)[1].rstrip(";"))["code"] == "fr"
    d = c.get("/api/langue").json()
    assert d["choix"] == "auto" and d["code"] == "fr" and d["systeme"] == "fr"

    assert c.post("/api/langue", json={"choix": "en"}).status_code == 403  # en-tête X-S2B exigé
    assert c.post("/api/langue", json={"choix": "en"},
                  headers={**H, "Origin": "https://attaquant.example"}).status_code == 403
    r = c.post("/api/langue", json={"choix": "en"}, headers=H)
    assert r.status_code == 200 and r.json() == {"code": "en", "choix": "en"}
    assert (reglages / "shorts2brain" / "langue.txt").read_text(encoding="utf-8") == "en"
    assert c.get("/api/langue").json()["code"] == "en"
    assert c.post("/api/langue", json={"choix": "klingon"}, headers=H).status_code == 422
    assert c.post("/api/langue", json={"choix": "auto"}, headers=H).json()["code"] == "fr"


def test_erreur_serveur_traduite(reglages, monkeypatch):
    monkeypatch.setattr(langue, "dictionnaire",
                        lambda code="en": {"Aucun cerveau choisi pour l'instant.": "No brain chosen yet."})
    monkeypatch.setenv("S2B_LANGUE", "en")
    c = TestClient(creer_app(None))
    r = c.get("/api/graphe")
    assert r.status_code == 409 and r.json()["detail"] == "No brain chosen yet."


# ------------------------------------------------------------------ nouveaux cerveaux
def test_nouveau_cerveau_en_anglais(tmp_path, monkeypatch):
    monkeypatch.setenv("S2B_LANGUE", "en")
    cfg = Config.charger(tmp_path / "neuf")
    assert cfg.categories == CATEGORIES_EN and "99_OTHER" in cfg.categories
    assert cfg["general"]["langue_fiches"] == "English" and cfg["general"]["region"] == ""
    assert DEFAUTS["general"]["langue_fiches"] == "français"  # les défauts communs ne changent pas


def test_nouveau_cerveau_en_francais_inchange(tmp_path):
    cfg = Config.charger(tmp_path / "neuf")
    assert "01_CUISINE_RECETTES" in cfg.categories
    assert cfg["general"]["langue_fiches"] == "français" and cfg["general"]["region"] == "Québec, Canada"


def test_cerveau_existant_garde_ses_reglages(tmp_path, monkeypatch):
    Config.charger(tmp_path / "ancien").sauver()  # créé en français
    monkeypatch.setenv("S2B_LANGUE", "en")
    cfg = Config.charger(tmp_path / "ancien")
    assert "01_CUISINE_RECETTES" in cfg.categories and cfg["general"]["langue_fiches"] == "français"


def test_categorie_autre_anglaise_sert_de_repli(tmp_path, monkeypatch):
    from shorts2brain import categories
    monkeypatch.setenv("S2B_LANGUE", "en")
    cfg = Config.charger(tmp_path / "neuf")
    cfg.data["general"]["creer_categories"] = False
    assert categories.resoudre({"categorie": "INCONNUE"}, cfg) == ("99_OTHER", False)


# ------------------------------------------------------------------ consignes
def test_consigne_region_vide_et_langue_des_categories():
    generique = consigne.consigne_region("")
    assert "métrique ET en impérial" in generique and "règle locale" in generique
    assert "Québec, Canada" in consigne.consigne_region("Québec, Canada")
    regle = consigne.REGLE_NOUVELLE.replace("{langue}", "English")
    assert "écrits en English" in regle


# ------------------------------------------------------------------ mondes
def test_monde_traduit_au_rendu_ids_stables(tmp_path, monkeypatch, dico_en):
    cfg = Config.charger(tmp_path / "c")
    fiche(tmp_path / "c", "01_CUISINE_RECETTES", "knife", "How to slice an onion", ["knife", "slice"])
    monkeypatch.setenv("S2B_LANGUE", "en")
    m = mondes.monde(cfg, "01_CUISINE_RECETTES")
    assert m["nom"] == "Kitchen" and m["nom_perso"] == "The chef" and m["type"] == "cuisine"
    decoupe = next(p for p in m["postes"] if p["id"] == "decoupe")
    assert decoupe["nom"] == "Cutting" and decoupe["debloque"]  # fiche anglaise classée par les mots anglais
    cat = mondes.catalogue(cfg, ["01_CUISINE_RECETTES"])
    assert {"id": "cuisine", "nom": "Kitchen", "icone": "🍳"} in cat["types"]
    assert cat["tenues"][0] == "chef" and cat["noms_tenues"]["chef"] == "Chef"
    assert mondes.TYPES["cuisine"]["nom"] == "Cuisine"  # le catalogue lui-même reste la source française


def test_mondes_categories_anglaises():
    assert mondes.type_auto("01_COOKING_RECIPES") == "cuisine"
    assert mondes.type_auto("02_CAMPING_OUTDOORS") == "foret"
    assert mondes.type_auto("03_CYBERSECURITY") == "serveurs"
    assert mondes.type_auto("04_AI_TECHNOLOGY") == "labo"
    assert mondes.type_auto("05_DIY_TIPS") == "atelier"
    assert mondes.type_auto("99_OTHER") == "bibliotheque"
    assert mondes.type_auto("06_AIDE_MENAGERE") == "bibliotheque"  # « ai » n'avale pas « aide »


# ------------------------------------------------------------------ CLI
def test_cli_alias_anglais(tmp_path, monkeypatch, capsys, reglages):
    appels = {}
    import shorts2brain.serveur as serveur
    monkeypatch.setattr(serveur, "lancer", lambda cfg, hote, port, navigateur: appels.update(
        cfg=cfg, hote=hote, port=port, navigateur=navigateur))
    cerveau = tmp_path / "brain"
    assert cli.main(["init", str(cerveau), "--engine", "factice"]) == 0
    assert cli.main(["--brain", str(cerveau), "open", "--no-browser", "--port", "9123", "--host", "127.0.0.1"]) == 0
    assert appels["port"] == 9123 and appels["navigateur"] is False and appels["cfg"].cerveau == cerveau
    capsys.readouterr()
    assert cli.main(["--brain", str(cerveau), "status"]) == 0
    assert "Fiches faites" in capsys.readouterr().out
    assert cli.main(["--brain", str(cerveau), "mutations", "list"]) == 0
    assert "Aucune mutation" in capsys.readouterr().out
    assert cli.main(["--brain", str(cerveau), "ouvrir", "--pas-de-navigateur"]) == 0  # le français marche encore


def test_cli_messages_traduits(tmp_path, monkeypatch, capsys, reglages):
    monkeypatch.setattr(langue, "dictionnaire", lambda code="en": {"Aucune fiche trouvée.": "No notes found."})
    monkeypatch.setenv("S2B_LANGUE", "en")
    cerveau = tmp_path / "brain"
    cli.main(["init", str(cerveau), "--engine", "factice"])
    capsys.readouterr()
    cli.main(["--brain", str(cerveau), "search", "rien du tout"])
    assert "No notes found." in capsys.readouterr().out
    assert (cerveau / "99_OTHER").is_dir()  # nouveau cerveau anglais : dossiers anglais
