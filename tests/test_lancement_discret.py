"""Lancement discret (CERVEAU.cmd sans console) : `s2b-app --navigateur`."""
from __future__ import annotations

import types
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


def test_nouveau_serveur_sans_fenetre(monkeypatch):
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
    assert faux.should_exit is True  # fini : serveur arrêté


def test_cerveau_cmd_lance_sans_console():
    texte = (RACINE / "CERVEAU.cmd").read_text(encoding="utf-8")
    assert 'start "" "%~dp0.venv\\Scripts\\s2b-app.exe" --navigateur' in texte
    assert ":console" in texte and "s2b.exe\" ouvrir" in texte  # repli et mode console gardés
    raccourci = (RACINE / "RACCOURCI.cmd").read_text(encoding="utf-8")
    assert "WindowStyle=7" in raccourci  # repli : la fenêtre de CERVEAU.cmd part réduite
    assert "s2b-app.exe'; if (Test-Path $a)" in raccourci and "$l.Arguments='--navigateur'" in raccourci
    assert "logo-cortex.ico,0" in raccourci  # l'image du raccourci ne change pas


def test_les_composants_ne_sont_revus_que_si_le_programme_a_change():
    texte = (RACINE / "CERVEAU.cmd").read_text(encoding="utf-8")
    assert texte.index("fc /b") < texte.index("pip show") < texte.index("pip install") < texte.index("\n:lancer")
    assert "&& goto lancer" in texte
    ligne = next(x for x in texte.splitlines() if "pip install -q -e" in x)
    assert "&& copy /y" in ligne and "composants-a-jour.toml" in ligne  # noté seulement si l'installation a réussi


def test_rien_a_l_ecran_et_fin_quand_le_serveur_s_arrete(monkeypatch):
    """OWNER : « qu'il n'y ait pas cette icône-là qui rouvre » : la fenêtre est cachée, jamais réduite dans la barre."""
    from reelcortex import serveur

    class Faux:
        should_exit = False
    faux, vus = Faux(), []

    class Tk:
        def __init__(self): self.suite = None
        def withdraw(self): vus.append("cachée")
        def title(self, x): pass
        def after(self, ms, f): self.suite = f
        def destroy(self): vus.append("finie"); self.suite = None
        def mainloop(self):
            for _ in range(5):
                if self.suite:
                    self.suite()
                faux.should_exit = True
    monkeypatch.setitem(__import__("sys").modules, "tkinter", types.SimpleNamespace(Tk=Tk))
    monkeypatch.setattr(serveur, "_SERVEURS", [faux])
    monkeypatch.setattr("webbrowser.open", lambda u: vus.append(u))
    app.repli_navigateur("http://x/", reduite=True)
    assert vus == ["http://x/", "cachée", "finie"]
    faux.should_exit = False
    monkeypatch.setitem(__import__("sys").modules, "tkinter", None)  # sans tkinter : même fin
    monkeypatch.setattr(app.time, "sleep", lambda s: setattr(faux, "should_exit", True))
    app.repli_navigateur("http://x/", reduite=True, ouvrir=False)
    assert vus[-1] == "finie"


def test_fermer_depuis_les_reglages(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from reelcortex import serveur

    from .aide_cerveau import cerveau_factice

    fermes = []
    monkeypatch.setattr(serveur, "fermer_programme", lambda *a, **k: fermes.append(a))
    c = TestClient(serveur.creer_app(cerveau_factice(tmp_path, n=1)), base_url="http://127.0.0.1")
    assert c.post("/api/quitter").status_code == 403 and not fermes  # une autre page ne peut pas le fermer
    assert c.post("/api/quitter", headers={"X-S2B": "1"}).json() == {"ferme": True} and len(fermes) == 1
    assert "/api/quitter" not in (RACINE / "reelcortex" / "reseau_local.py").read_text(encoding="utf-8")  # jamais depuis le téléphone
