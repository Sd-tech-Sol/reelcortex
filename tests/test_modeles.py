"""« Nouveau » depuis les modèles (synthétiques) et réflexes : modèles jamais modifiés, rien d'écrasé."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from shorts2brain import modeles, reflexes
from shorts2brain.serveur import creer_app

from .aide_cerveau import cerveau_factice

H = {"X-S2B": "1"}

QUESTIONS_CERVEAU = """# Questions
## Bloc 1 : l'essentiel
| # | Question | Où l'écrire |
|---|---|---|
| 1 | Nom court ? | `AGENTS.md` |
## Bloc 2 : les personnes
| # | Question | Où l'écrire |
|---|---|---|
| 5 | Contre qui, ou avec qui ? | `00_PROMPT_DEMARRAGE.md` |
| 8 | Quelles adresses courriel ? (Gmail, Proton) | `06_LECONS.md` |
## Dossiers 01 à 09 proposés selon le type
| Type | 01 | 02 | 03 |
|---|---|---|---|
| **1. Poursuite ou tribunal** | Procedures | Preuves | Audiences |
| **4. Autre** | Documents_de_base | Communications | Notes |
"""


def _empreinte(d: Path) -> dict:
    return {p.relative_to(d).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.rglob("*"))}


@pytest.fixture
def docs(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "_cfg"))
    d = tmp_path / "Documents"
    mc = d / "_MODELE_CERVEAU_STANDARD"
    (mc / "00_A_LIRE_EN_PREMIER").mkdir(parents=True)
    (mc / "00_BOITE_DEPOT_A_CLASSER" / "01_DEPOSE_TOUT_ICI").mkdir(parents=True)
    (mc / "_MIGRATION_2026").mkdir()
    (mc / "_MIGRATION_2026" / "ancien.json").write_text("{}", encoding="utf-8")
    (mc / "NOUVEAU_CERVEAU.ps1").write_text("# script du modèle : jamais exécuté par le programme", encoding="utf-8")
    (mc / "QUESTIONS_NOUVEAU_CERVEAU.md").write_text(QUESTIONS_CERVEAU, encoding="utf-8")
    (mc / "LISEZ-MOI_MODELE.md").write_text("# Modèle\n\nModèle standard de cerveau, synthétique.\n", encoding="utf-8")
    (mc / "AGENTS.md").write_text("- Nom : {{NOM_DU_CERVEAU}}\n- Racine : {{CHEMIN_RACINE}}\n- Objet : {{OBJET_EN_UNE_PHRASE}}\n"
                                  "{{LIGNES_DOSSIERS_THEMATIQUES_01_A_09}}\n", encoding="utf-8")
    (mc / "README_CERVEAU.md").write_text("{{RESUME_COURT_DE_L_ETAT}}\n{{POINT_DE_PASSATION_LE_PLUS_RECENT}}\n", encoding="utf-8")
    (mc / "00_A_LIRE_EN_PREMIER" / "00_PROMPT_DEMARRAGE.md").write_text("{{OBJECTIF_DETAILLE}} {{AAAA-MM-JJ}}\n", encoding="utf-8")
    (mc / "00_BOITE_DEPOT_A_CLASSER" / "PROMPT_TRIAGE_BOITE_DEPOT.md").write_text("# Trier la boîte de dépôt\n", encoding="utf-8")
    mp = d / "_MODELE_PROJET_CODE_v2"
    (mp / "gabarit" / "docs" / "tasks").mkdir(parents=True)
    (mp / "NOUVEAU_PROJET_CODE.ps1").write_text("# jamais exécuté", encoding="utf-8")
    (mp / "QUESTIONS_NOUVEAU_PROJET_CODE.md").write_text(
        "## A. Produit\n| # | Question | Où |\n|---|---|---|\n| A1 | Pour qui ? [toi] | `docs/VISION.md` |\n", encoding="utf-8")
    (mp / "gabarit" / "AGENTS.md").write_text("# {{NOM_PROJET}} — {{BUT}} ({{VISIBILITE}}, {{RIGUEUR}}) {{ORCHESTRATEUR}}\n", encoding="utf-8")
    (mp / "gabarit" / "docs" / "TASKS.md").write_text("| ID |\n|---|\n", encoding="utf-8")
    (mp / "gabarit" / "docs" / "tasks" / "_MODELE_TASK-001_AUDIT.md").write_text("audit {{DATE_CREATION}}", encoding="utf-8")
    monkeypatch.setattr(modeles, "documents", lambda: d)
    (tmp_path / "cerveau").mkdir()
    cfg = cerveau_factice(tmp_path / "cerveau", n=2)
    return TestClient(creer_app(cfg)), d, mc, mp


def test_modeles_detectes_et_questionnaires_lus(docs):
    c, d, mc, mp = docs
    m = {x["genre"]: x for x in c.get("/api/modeles").json()["modeles"]}
    assert set(m) == {"cerveau", "code"}
    assert m["cerveau"]["presets"]["1"]["dossiers"] == ["Procedures", "Preuves", "Audiences"]
    assert [q["id"] for b in m["cerveau"]["questionnaire"] for q in b["questions"]] == ["5", "8"]  # bloc 1 dans le formulaire
    assert m["code"]["questionnaire"][0]["questions"][0]["defaut"] == "toi"
    assert "synthétique" in m["cerveau"]["description"]


def test_nouveau_cerveau_relie_avec_sa_boite_de_depot(docs):
    c, d, mc, mp = docs
    avant = _empreinte(mc)
    corps = {"modele": modeles._slug(mc.name), "parent": str(d),
             "champs": {"nom": "Plainte essai 2026", "sujet": "Une plainte fictive", "type": "1", "objectif": "Une réponse"},
             "reponses": {"5": "Organisme fictif"}}
    assert c.post("/api/nouveau", json=corps).status_code == 403  # CSRF
    r = c.post("/api/nouveau", json=corps, headers=H).json()
    racine = Path(r["chemin"])
    assert racine == d / "Plainte_essai_2026" and r["champs_restants"] == []
    assert r["dossiers"] == ["01_Procedures", "02_Preuves", "03_Audiences"]
    agents = (racine / "AGENTS.md").read_text(encoding="utf-8")
    assert "Plainte_essai_2026" in agents and "| `02_Preuves` |" in agents and str(racine) in agents
    assert not (racine / "NOUVEAU_CERVEAU.ps1").exists() and not (racine / "_MIGRATION_2026").exists()
    assert "Organisme fictif" in (racine / "00_A_LIRE_EN_PREMIER" / "REPONSES_QUESTIONNAIRE.md").read_text(encoding="utf-8")
    assert list((racine / "10_Index_chronologies_syntheses").glob("POINT_DE_PASSATION_CREATION_*.md"))
    assert "REPONSES_QUESTIONNAIRE" in r["consigne"]
    e = c.get(f"/api/lobes/{r['lobe']}/emplacements").json()["choix"]
    assert e["depot"] == "00_BOITE_DEPOT_A_CLASSER/01_DEPOSE_TOUT_ICI" and e["depot_autorise"] and e["travail"] == ""
    assert _empreinte(mc) == avant  # le modèle n'est jamais modifié
    assert c.post("/api/nouveau", json=corps, headers=H).status_code == 400  # déjà un AGENTS.md : refusé


def test_dossier_existant_rien_n_est_ecrase(docs):
    c, d, mc, mp = docs
    cible = d / "Mon_dossier"
    cible.mkdir()
    (cible / "README_CERVEAU.md").write_text("MON CONTENU", encoding="utf-8")
    r = c.post("/api/nouveau", headers=H, json={"modele": modeles._slug(mc.name), "parent": str(d), "relier": False,
               "champs": {"nom": "Mon_dossier", "sujet": "s", "type": "4", "objectif": "o", "dossiers": ["A", "B"]}}).json()
    assert r["gardes"] == 1 and (cible / "README_CERVEAU.md").read_text(encoding="utf-8") == "MON CONTENU"
    assert (cible / "01_A").is_dir() and (cible / "02_B").is_dir() and "lobe" not in r


def test_nouveau_projet_de_code(docs):
    c, d, mc, mp = docs
    r = c.post("/api/nouveau", headers=H, json={"modele": modeles._slug(mp.name), "parent": str(d), "relier": False,
               "champs": {"nom": "Outil essai", "but": "Un outil fictif", "visibilite": "prive", "rigueur": "leger", "audit": False},
               "reponses": {"A1": "moi"}}).json()
    racine = Path(r["chemin"])
    assert racine.name == "Outil-essai" and (racine / ".git").is_dir()
    assert (racine / "AGENTS.md").read_text(encoding="utf-8") == "# Outil-essai — Un outil fictif (private, leger) ChatGPT\n"
    assert not (racine / "docs" / "tasks" / "_MODELE_TASK-001_AUDIT.md").exists()  # audit refusé
    assert (racine / "docs" / "REPONSES_QUESTIONNAIRE.md").exists() and "TASK-000" in r["consigne"]


def test_reflexes_et_import_depuis_les_modeles(docs):
    c, d, mc, mp = docs
    assert len(c.get("/api/reflexes").json()["reflexes"]) == 4
    r = c.post("/api/reflexes", json={"importer": True}, headers=H).json()
    assert r["importes"] == 1 and r["reflexes"][-1]["texte"].startswith("Lis et applique 00_BOITE_DEPOT_A_CLASSER/PROMPT_TRIAGE")
    assert c.post("/api/reflexes", json={"importer": True}, headers=H).json()["importes"] == 0  # sans doublon
    assert c.post("/api/reflexes", json={"reflexes": [{"titre": "", "texte": "x"}]}, headers=H).status_code == 400
    assert c.post("/api/modeles/ajouter", json={"chemin": str(d.parent / "cerveau" / "01_CUISINE_RECETTES")}, headers=H).status_code == 400
