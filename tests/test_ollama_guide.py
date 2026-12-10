"""Ollama sans terminal (TASK-065) : état, page officielle, téléchargement du modèle des réglages avec progression.
Un faux Ollama local répond comme le vrai (`/api/tags`, `/api/pull` en lignes JSON); aucun accès à Internet."""
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from reelcortex import ollama_guide
from tests.test_app_pour_tous import H, _cerveau


class _FauxOllama(BaseHTTPRequestHandler):
    modeles: list = []
    demandes: list = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/api/tags":
            corps = json.dumps({"models": [{"name": n} for n in self.modeles]}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(corps)
        else:
            self.send_response(404); self.end_headers()

    def do_POST(self):
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).demandes.append(corps)
        self.send_response(200); self.send_header("Content-Type", "application/x-ndjson"); self.end_headers()
        for ligne in ({"status": "pulling manifest"}, {"status": "downloading", "total": 100, "completed": 40},
                      {"status": "downloading", "total": 100, "completed": 100}, {"status": "success"}):
            self.wfile.write((json.dumps(ligne) + "\n").encode()); self.wfile.flush(); time.sleep(0.05)
        type(self).modeles.append(corps["model"])


@pytest.fixture
def faux_ollama():
    _FauxOllama.modeles, _FauxOllama.demandes = [], []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _FauxOllama)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _port_ferme():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    return f"http://127.0.0.1:{p}"


def test_ollama_absent_puis_telechargement_du_modele(tmp_path, faux_ollama, monkeypatch):
    c = _cerveau(tmp_path)
    assert c.post("/api/reglages", json={"ollama.url": _port_ferme()}, headers=H).status_code == 200
    monkeypatch.setattr(ollama_guide, "installe", lambda: False)
    e = c.get("/api/ollama/etat").json()
    assert e["en_marche"] is False and e["installe"] is False and e["lien"] == "https://ollama.com/download"
    assert c.post("/api/ollama/telecharger", headers=H).status_code == 409  # pas lancé : rien à télécharger
    assert c.post("/api/ollama/telecharger").status_code == 403  # protégé contre les autres sites (CSRF)

    assert c.post("/api/reglages", json={"ollama.url": faux_ollama}, headers=H).status_code == 200
    e = c.get("/api/ollama/etat").json()
    assert e["en_marche"] and e["installe"] and not e["modele_pret"] and e["modele"] == "qwen2.5vl:7b"
    r = c.post("/api/moteur/tester", json={"nom": "ollama"}, headers=H).json()
    assert r["ok"] is False and "Télécharger le modèle" in r["detail"]

    assert c.post("/api/ollama/telecharger", json={"modele": "autre-modele"}, headers=H).status_code == 200
    debut = time.monotonic()
    while c.get("/api/ollama/etat").json()["telechargement"]["actif"]:
        assert time.monotonic() - debut < 10
        time.sleep(0.05)
    e = c.get("/api/ollama/etat").json()
    assert e["telechargement"]["fini"] and e["telechargement"]["pct"] == 100 and not e["telechargement"]["erreur"]
    assert e["modele_pret"] is True
    assert _FauxOllama.demandes == [{"model": "qwen2.5vl:7b", "stream": True}]  # le modèle des réglages, jamais celui de la page
    assert c.post("/api/moteur/tester", json={"nom": "ollama"}, headers=H).json()["ok"] is True


def test_interface_du_guide_ollama():
    from pathlib import Path
    js = (Path(__file__).resolve().parents[1] / "reelcortex/web/atelier.js").read_text(encoding="utf-8")
    assert "elt('p', 'etat-ollama')" in js  # pas « petit-texte » : simplifierReglages le changerait en bulle
    assert "function blocOllama()" in js and "'https://ollama.com/download'" in js and "installer.rel = 'noopener'" in js
    assert "envoyer('/api/ollama/telecharger', {})" in js and "ollama.montrer(m.nom === 'ollama')" in js
