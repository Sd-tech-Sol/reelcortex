"""TASK-089 : l'ordinateur ne s'endort pas pendant que la file apprend."""
from __future__ import annotations

from reelcortex import eveil


class FauxNoyau:
    def __init__(self):
        self.appels = []

    def SetThreadExecutionState(self, drapeaux):  # noqa: N802 — nom de l'API Windows
        self.appels.append(drapeaux)
        return 1


def test_windows_demande_puis_retire(monkeypatch):
    k = FauxNoyau()
    monkeypatch.setattr(eveil, "_noyau", lambda: k)
    annuler = eveil.commencer("win32")
    assert k.appels == [eveil.ES_CONTINUOUS | eveil.ES_SYSTEM_REQUIRED]  # le système, pas l'écran
    annuler()
    assert k.appels[-1] == eveil.ES_CONTINUOUS  # demande retirée


def test_jamais_bloquant(monkeypatch):
    def casse():
        raise OSError("pas de noyau")
    monkeypatch.setattr(eveil, "commencer", lambda *a: casse())
    with eveil.garder_eveille(True):
        fait = True
    assert fait


def test_desactivable(monkeypatch):
    appele = []
    monkeypatch.setattr(eveil, "commencer", lambda *a: appele.append(1) or (lambda: None))
    with eveil.garder_eveille(False):
        pass
    assert not appele


def test_ouvrier_garde_eveille():
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "reelcortex" / "travaux.py").read_text(encoding="utf-8")
    assert 'eveil.garder_eveille(bool(cfg["moteur"].get("garder_eveille", True)))' in src


def test_bouton_plein_ecran_en_haut_a_droite():
    """OWNER : « un bouton en haut à droite pour mettre en plein écran » (barre d'adresse et barre des tâches cachées)."""
    from pathlib import Path
    web = Path(__file__).resolve().parents[1] / "reelcortex" / "web"
    html, js = (web / "index.html").read_text(encoding="utf-8"), (web / "app.js").read_text(encoding="utf-8")
    nav = html.split('<nav class="actions">')[1].split("</nav>")[0]
    assert 'id="btn-plein"' in nav  # dans la barre du haut, à droite
    assert "d.requestFullscreen({ navigationUI: 'hide' })" in js and "document.exitFullscreen()" in js
