"""Lancement discret (CERVEAU.cmd sans console) : `s2b-app --navigateur`."""
from __future__ import annotations

from pathlib import Path

from reelcortex import app

RACINE = Path(__file__).resolve().parents[1]


def test_deja_ouvert_ouvre_le_navigateur_et_sort(monkeypatch):
    ouverts = []
    monkeypatch.setattr(app, "_repond", lambda url, delai=1.5: {"version": "x"})
    monkeypatch.setattr("webbrowser.open", lambda url: ouverts.append(url))
    monkeypatch.setattr(app, "demarrer_serveur", lambda *a: (_ for _ in ()).throw(AssertionError("2e serveur")))
    monkeypatch.setattr(app, "repli_navigateur", lambda *a, **k: (_ for _ in ()).throw(AssertionError("fenêtre")))
    assert app.main(["--navigateur"]) == 0
    assert ouverts and ouverts[0].startswith("http://127.0.0.1:")


def test_nouveau_serveur_fenetre_reduite(monkeypatch):
    appels = {}

    class Faux:
        should_exit = False

    faux = Faux()
    monkeypatch.setattr(app, "_repond", lambda url, delai=1.5: None)
    monkeypatch.setattr(app, "demarrer_serveur", lambda cfg, port: (faux, f"http://127.0.0.1:{port}/"))
    monkeypatch.setattr(app, "repli_navigateur", lambda url, reduite=False: appels.update(url=url, reduite=reduite))
    monkeypatch.setattr(app, "ouvrir_fenetre", lambda url: (_ for _ in ()).throw(AssertionError("webview")))
    assert app.main(["--navigateur"]) == 0
    assert appels["reduite"] is True
    assert faux.should_exit is True  # fenêtre fermée : serveur arrêté


def test_cerveau_cmd_lance_sans_console():
    texte = (RACINE / "CERVEAU.cmd").read_text(encoding="utf-8")
    assert 'start "" "%~dp0.venv\\Scripts\\s2b-app.exe" --navigateur' in texte
    assert ":console" in texte and "s2b.exe\" ouvrir" in texte  # repli et mode console gardés
    assert "WindowStyle=7" in (RACINE / "RACCOURCI.cmd").read_text(encoding="utf-8")
