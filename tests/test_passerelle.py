"""Dépôt dans un cerveau relié et ouverture d'un agent : seulement des AJOUTS, jamais d'écrasement (synthétique)."""
import json
import sys
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from shorts2brain import passerelle
from shorts2brain.serveur import creer_app

from .aide_cerveau import cerveau_factice

H = {"X-S2B": "1"}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "_cfg"))
    (tmp_path / "cerveau").mkdir()
    cfg = cerveau_factice(tmp_path / "cerveau", n=2)
    l = tmp_path / "Cerveau_projet_essai"
    apres = l / "Dossier_apres_cour"
    (apres / "00_BOITE_DEPOT_A_CLASSER" / "01_DEPOSE_TOUT_ICI").mkdir(parents=True)
    (apres / "AGENTS.md").write_text("# Règles du cerveau après-cour\n", encoding="utf-8")
    (l / "Cerveau_avant").mkdir()
    (l / "Cerveau_avant" / "CLAUDE.md").write_text("règles", encoding="utf-8")
    (l / "Cerveau_avant" / "00_BOITE_DEPOT").mkdir()
    (apres / "00_BOITE_DEPOT_A_CLASSER" / "01_DEPOSE_TOUT_ICI" / "capture.png").write_bytes(b"ANCIEN")
    c = TestClient(creer_app(cfg))
    lobe = c.post("/api/lobes", json={"chemin": str(l), "nom": "Projet (essai)"}, headers=H).json()
    c.app.state.indexeur.attendre(20)
    return c, cfg, l, lobe


def test_emplacements_suggeres(env):
    c, cfg, l, lobe = env
    e = c.get(f"/api/lobes/{lobe['id']}/emplacements").json()
    assert e["depots"][0] == "Dossier_apres_cour/00_BOITE_DEPOT_A_CLASSER/01_DEPOSE_TOUT_ICI"
    assert "Cerveau_avant/00_BOITE_DEPOT" in e["depots"]
    assert {"Dossier_apres_cour", "Cerveau_avant"} <= set(e["travail"])
    assert e["choix"]["depot_autorise"] is False and len(e["choix"]["phrases"]) == 3
    assert {a["id"] for a in e["agents"]} == {"claude", "codex"}


def test_depot_refuse_tant_que_pas_autorise_puis_ajoute_sans_ecraser(env):
    c, cfg, l, lobe = env
    url = f"/api/lobes/{lobe['id']}"
    boite = l / "Dossier_apres_cour" / "00_BOITE_DEPOT_A_CLASSER" / "01_DEPOSE_TOUT_ICI"
    assert c.post(f"{url}/deposer", params={"nom": "a.pdf"}, content=b"%PDF", headers=H).status_code == 403
    assert c.post(f"{url}/reglage", json={"depot": "../../etc"}, headers=H).status_code == 400
    r = c.post(f"{url}/reglage", json={"depot": "Dossier_apres_cour/00_BOITE_DEPOT_A_CLASSER/01_DEPOSE_TOUT_ICI",
                                       "depot_autorise": True}, headers=H)
    assert r.status_code == 200
    assert c.post(f"{url}/deposer", params={"nom": "a.pdf"}, content=b"%PDF").status_code == 403  # CSRF
    r = c.post(f"{url}/deposer", params={"nom": "capture.png"}, content=b"NOUVEAU", headers=H).json()
    assert r["fichier"] == "capture (2).png"
    assert (boite / "capture.png").read_bytes() == b"ANCIEN"  # l'existant n'est jamais écrasé
    assert (boite / "capture (2).png").read_bytes() == b"NOUVEAU"
    for mauvais in ("virus.exe", "script.ps1", "lien.lnk", "x.bat"):
        assert c.post(f"{url}/deposer", params={"nom": mauvais}, content=b"MZ", headers=H).status_code == 400
    assert c.post(f"{url}/deposer", params={"nom": "../../evade.pdf"}, content=b"%PDF", headers=H).json()["fichier"] == "evade.pdf"
    assert not (l / "evade.pdf").exists() and (boite / "evade.pdf").exists()
    t = c.post(f"{url}/deposer_texte", json={"texte": "Courriel de l'école : rencontre mardi.", "titre": "Courriel école"},
               headers=H).json()
    assert t["fichier"].endswith("_courriel_ecole.md")
    assert "rencontre mardi" in (boite / t["fichier"]).read_text(encoding="utf-8")
    journal = [json.loads(x) for x in (cfg.interne / "depots.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [j["origine"] for j in journal] == ["fichier", "fichier", "texte collé"]
    assert len(c.get(f"{url}/emplacements").json()["derniers"]) == 3
    assert not list((cfg.interne / "televersements").iterdir())


def test_vocal_converti_en_m4a(env):
    c, cfg, l, lobe = env
    import imageio_ffmpeg

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    webm = l.parent / "vocal.webm"
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                    "-c:a", "libopus", str(webm)], check=True)
    url = f"/api/lobes/{lobe['id']}"
    c.post(f"{url}/reglage", json={"depot": "Cerveau_avant/00_BOITE_DEPOT", "depot_autorise": True}, headers=H)
    r = c.post(f"{url}/deposer", params={"nom": "vocal_2026-11-27_1430.webm", "vocal": True},
               content=webm.read_bytes(), headers=H).json()
    assert r["fichier"] == "vocal_2026-11-27_1430.m4a"
    assert (l / "Cerveau_avant" / "00_BOITE_DEPOT" / r["fichier"]).stat().st_size > 1000


@pytest.mark.skipif(sys.platform == "win32", reason="simule un terminal Linux; sous Windows, changer sys.platform casse la boucle asyncio")
def test_ouvrir_un_agent_dans_le_bon_dossier(env, monkeypatch):
    c, cfg, l, lobe = env
    lances = []
    monkeypatch.setattr(passerelle.shutil, "which", lambda cmd: f"/usr/bin/{cmd}" if cmd in ("claude", "codex") else None)
    monkeypatch.setattr(passerelle.sys, "platform", "linux")
    monkeypatch.setattr(passerelle.shutil, "which", lambda cmd: {"claude": "/usr/bin/claude", "codex": "/usr/bin/codex",
                                                                  "x-terminal-emulator": "/usr/bin/xterm"}.get(cmd))
    monkeypatch.setattr(passerelle.subprocess, "Popen", lambda args, cwd=None, **k: lances.append((args, cwd)))
    url = f"/api/lobes/{lobe['id']}"
    r = c.post(f"{url}/agent", json={"agent": "codex", "dossier": "Dossier_apres_cour",
                                     "consigne": "Traite la boîte de dépôt.", "memoriser": True}, headers=H)
    assert r.status_code == 200 and r.json()["ouvert"] == "Codex"
    args, cwd = lances[-1]
    assert args[-2:] == ["/usr/bin/codex", "Traite la boîte de dépôt."] and Path(cwd).name == "Dossier_apres_cour"
    e = c.get(f"{url}/emplacements").json()["choix"]
    assert e["travail"] == "Dossier_apres_cour" and e["agent"] == "codex"  # retenu pour les prochaines fois
    c.post(f"{url}/agent", json={"consigne": "Fais le point."}, headers=H)  # défauts retenus
    assert Path(lances[-1][1]).name == "Dossier_apres_cour" and lances[-1][0][-2] == "/usr/bin/codex"
    assert c.post(f"{url}/agent", json={"dossier": "../.."}, headers=H).status_code == 404
    assert c.post(f"{url}/agent", json={"agent": "inconnu"}, headers=H).status_code == 404
    assert c.post(f"{url}/agent", json={"agent": "claude"}).status_code == 403


def test_agents_configurables_et_consigne_sure(env):
    c, cfg, l, lobe = env
    nouveaux = passerelle.AGENTS_DEFAUT + [
        {"id": "gemini", "nom": "Gemini CLI", "genre": "terminal", "commande": "gemini", "arguments": ["-i"], "consigne": "argument"},
        {"id": "mammouth", "nom": "Mammouth AI", "genre": "web", "url": "https://mammouth.ai/app"}]
    assert len(c.post("/api/agents", json={"agents": nouveaux}, headers=H).json()["agents"]) == 4
    for mauvais in ({"id": "x", "nom": "X", "genre": "terminal", "commande": "claude & del *"},
                    {"id": "y", "nom": "Y", "genre": "web", "url": "javascript:alert(1)"},
                    {"id": "z", "nom": "Z", "genre": "shell", "commande": "sh"}):
        assert c.post("/api/agents", json={"agents": [mauvais]}, headers=H).status_code == 400
    assert passerelle.consigne_sure('Traite & "efface" | tout %PATH%', pour_script=True) == "Traite    efface    tout  PATH"
    assert passerelle.consigne_sure("ligne 1\nligne 2", pour_script=False) == "ligne 1 ligne 2"
