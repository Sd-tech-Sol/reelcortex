"""Mes projets de code (TASK-019) : dépôts Git synthétiques créés pour l'essai, gh et agents simulés."""
import json
import subprocess
import time
from pathlib import Path

import pytest

from reelcortex import passerelle, projets


def _git(d, *a):
    subprocess.run(["git", "-C", str(d), *a], check=True, capture_output=True,
                   env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x.invalid", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@x.invalid", "PATH": __import__("os").environ["PATH"],
                        "GIT_CONFIG_GLOBAL": "/dev/null", "HOME": str(d)})


def _depot(d: Path, readme="# Projet\n\nUn outil pour classer des fichiers.\n", remote=None, methode=False, vieux=False):
    d.mkdir(parents=True)
    _git(d, "init", "-q", "-b", "main")
    _git(d, "config", "core.autocrlf", "false")  # même résultat quels que soient les réglages Git du système
    (d / "README.md").write_text(readme, encoding="utf-8")
    if methode:
        (d / "AGENTS.md").write_text("règles", encoding="utf-8")
        (d / "docs").mkdir()
        (d / "docs" / "NEXT_ACTION.md").write_text("# Action suivante\n\n## Ajouter l'export CSV\n\nPuis tester.\n", encoding="utf-8")
        (d / ".claude" / "commands").mkdir(parents=True)
        (d / ".claude" / "commands" / "debut-session.md").write_text("x", encoding="utf-8")
    _git(d, "add", "-A")
    env_date = ["-c", "user.name=t"]
    _git(d, *env_date, "commit", "-q", "-m", "départ", *(["--date", "2020-01-01T00:00:00"] if vieux else []))
    if vieux:
        subprocess.run(["git", "-C", str(d), "commit", "-q", "--amend", "--no-edit", "--date", "2020-01-01T00:00:00"],
                       check=True, capture_output=True,
                       env={**__import__("os").environ, "GIT_COMMITTER_DATE": "2020-01-01T00:00:00",
                            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x.invalid", "GIT_COMMITTER_NAME": "t",
                            "GIT_COMMITTER_EMAIL": "t@x.invalid"})
    if remote:
        _git(d, "remote", "add", "origin", remote)
    return d


@pytest.fixture
def maison(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "_cfg"))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "maison"))
    docs = tmp_path / "maison" / "Documents"
    _depot(docs / "Classeur", remote="https://github.com/Auteur/Classeur.git", methode=True)
    _depot(docs / "Vieux", remote="git@github.com:Auteur/Vieux.git", vieux=True)
    _depot(docs / "Groupe" / "SousProjet")
    (docs / "CV_2026").mkdir()  # pas un dépôt : jamais listé
    (docs / "CV_2026" / "cv.txt").write_text("x", encoding="utf-8")
    sale = _depot(docs / "EnCours", remote="https://github.com/Auteur/EnCours")
    (sale / "nouveau.py").write_text("print(1)", encoding="utf-8")
    projets._cache.update(quand=0.0, projets=[], github=None, github_quand=0.0)
    return docs


def test_trouve_seulement_les_depots(maison):
    noms = sorted(p["nom"] for p in projets.lister(rafraichir=True))
    assert noms == ["Classeur", "EnCours", "SousProjet", "Vieux"]


def test_etat_methode_prochaine_action(maison):
    p = {x["nom"]: x for x in projets.lister(rafraichir=True)}
    c = p["Classeur"]
    assert c["branche"] == "main" and c["etat"] == "propre" and c["methode"] and c["github"] == "auteur/classeur"
    assert c["description"] == "Un outil pour classer des fichiers."
    assert c["prochaine_action"].startswith("Ajouter l'export CSV")
    assert p["EnCours"]["etat"] == "modifs" and p["EnCours"]["changements"] == 1
    assert p["Vieux"]["etat"] == "sommeil" and p["Vieux"]["github"] == "auteur/vieux"
    assert p["SousProjet"]["github"] is None
    # lecture seule : aucun verrou laissé par git status
    assert not (maison / "EnCours" / ".git" / "index.lock").exists()


def test_consigne_de_depart_selon_la_methode(maison):
    p = {x["nom"]: x for x in projets.lister(rafraichir=True)}
    assert projets.consigne_depart(p["Classeur"], "claude") == "/debut-session"
    assert projets.consigne_depart(p["Classeur"], "codex") == ""
    assert projets.consigne_depart(p["Vieux"], "claude") == ""


def test_masquer_racines_et_projet_valide(maison, tmp_path):
    c = str(maison / "Vieux")
    projets.masquer(c, True)
    assert {x["nom"]: x["masque"] for x in projets.lister()}["Vieux"]
    projets.masquer(c, False)
    assert not {x["nom"]: x["masque"] for x in projets.lister()}["Vieux"]
    autre = tmp_path / "Ailleurs"
    _depot(autre / "Externe")
    projets.ajouter_racine(str(autre))
    assert "Externe" in {x["nom"] for x in projets.lister()}
    with pytest.raises(ValueError):
        projets.ajouter_racine("relatif/pas/bon")
    assert projets.projet_valide(str(maison / "CV_2026")) is None  # jamais un dossier quelconque
    assert projets.projet_valide(c) == Path(c)
    projets.retirer_racine(str(autre.resolve()))
    assert "Externe" not in {x["nom"] for x in projets.lister()}


def test_github_absents_et_clonage_refuse_hors_liste(maison, monkeypatch):
    sortie = json.dumps([{"nameWithOwner": "Auteur/Classeur", "description": "", "url": "u", "isPrivate": True,
                          "pushedAt": "", "isArchived": False},
                         {"nameWithOwner": "Auteur/Nouveau", "description": "Pas cloné", "url": "u2", "isPrivate": False,
                          "pushedAt": "", "isArchived": False}])
    vrai_which = projets.shutil.which
    monkeypatch.setattr(projets.shutil, "which", lambda n: (vrai_which(n) if n == "git" else "/usr/bin/" + n))
    reel = subprocess.run

    def faux_run(args, **k):
        if args[0].endswith("gh"):
            return subprocess.CompletedProcess(args, 0, stdout=sortie, stderr="")
        return reel(args, **k)
    monkeypatch.setattr(projets.subprocess, "run", faux_run)
    gh = projets.github(rafraichir=True)
    absents = projets.absents_du_pc(projets.lister(rafraichir=True), gh)
    assert [a["depot"] for a in absents] == ["auteur/nouveau"]
    with pytest.raises(ValueError):
        projets.cloner("Inconnu/Truc")
    with pytest.raises(FileExistsError):
        projets.cloner("Auteur/Classeur")  # dossier déjà là : jamais écrasé
    dest = projets.cloner("Auteur/Nouveau")
    assert dest == maison / "Nouveau"


def test_api_projets(maison, monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    from reelcortex.serveur import creer_app
    lances = []
    monkeypatch.setattr(passerelle, "lancer_agent", lambda agent, d, consigne: lances.append((agent["id"], str(d), consigne)) or {"ouvert": agent["nom"]})
    c = TestClient(creer_app(None))  # marche même sans cerveau choisi
    H = {"X-S2B": "1"}
    d = c.get("/api/projets", params={"rafraichir": True}).json()
    assert {p["nom"] for p in d["projets"]} == {"Classeur", "EnCours", "SousProjet", "Vieux"}
    chemin = next(p["chemin"] for p in d["projets"] if p["nom"] == "Classeur")
    assert c.post("/api/projets/agent", json={"chemin": chemin, "agent": "claude"}, headers=H).json()["ouvert"] == "Claude Code"
    assert lances == [("claude", chemin, "/debut-session")]
    assert next(p for p in c.get("/api/projets").json()["projets"] if p["nom"] == "Classeur")["dernier_agent"] == "claude"
    assert c.post("/api/projets/agent", json={"chemin": str(maison / "CV_2026"), "agent": "claude"}, headers=H).status_code == 404
    assert c.post("/api/projets/agent", json={"chemin": chemin, "agent": "inconnu"}, headers=H).status_code == 400
    assert c.post("/api/projets/agent", json={"chemin": chemin, "agent": "claude"}).status_code in (400, 403)  # CSRF
    assert c.post("/api/projets/masquer", json={"chemin": chemin, "masque": True}, headers=H).json()["ok"]
    assert c.post("/api/projets/lobe", json={"chemin": chemin}, headers=H).status_code == 409  # lobe : demande un cerveau
    assert c.post("/api/projets/inconnue", json={"chemin": chemin}, headers=H).status_code == 404


def test_description_saute_le_choix_de_langue_et_les_badges(tmp_path):
    d = tmp_path / "P"
    d.mkdir()
    (d / "README.md").write_text("# P\n\nRead this in [French](README.fr.md).\n\n[![ci](b.svg)](x)\n\n"
                                 "Un **outil** pour [classer](u) des fichiers.\n", encoding="utf-8")
    assert projets._description(d) == "Un outil pour classer des fichiers."


def test_branche_nouveau_projet_sans_commit(tmp_path):
    projet = tmp_path / "Trail-Journal"
    projet.mkdir()
    _git(projet, "init", "-q", "-b", "main")
    (projet / "README.md").write_text("Un nouveau projet.", encoding="utf-8")

    infos = projets.decrire(projet, set(), {})
    assert infos["branche"] == "main"
    assert infos["dernier_commit"] is None
    assert infos["changements"] == 1
