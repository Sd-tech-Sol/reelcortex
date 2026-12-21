"""TASK-089 : pas de fenêtres de console pendant l'apprentissage; la file coupée reprend à l'ouverture."""
from __future__ import annotations

from pathlib import Path

from reelcortex import fenetres, travaux


def test_pas_de_fenetre_sauf_voulue():
    assert fenetres.drapeaux(0) & fenetres.CREATE_NO_WINDOW
    assert fenetres.drapeaux(0x200) == 0x200 | fenetres.CREATE_NO_WINDOW  # garde CREATE_NEW_PROCESS_GROUP
    assert fenetres.drapeaux(fenetres.CREATE_NEW_CONSOLE) == fenetres.CREATE_NEW_CONSOLE  # mise à jour, terminal
    assert fenetres.drapeaux(fenetres.DETACHED_PROCESS) == fenetres.DETACHED_PROCESS


def test_rien_hors_windows():
    assert fenetres.installer("linux") is False


def test_installe_au_chargement_du_paquet():
    src = (Path(__file__).resolve().parents[1] / "reelcortex" / "__init__.py").read_text(encoding="utf-8")
    assert "_fenetres.installer()" in src


class FausseConfig:
    def __init__(self, dossier: Path, reprendre=True):
        self.interne = dossier
        self.data = {"moteur": {"reprendre_au_demarrage": reprendre}}

    def __getitem__(self, cle):
        return self.data[cle]


def test_reprise_seulement_si_coupee(tmp_path):
    cfg = FausseConfig(tmp_path)
    assert not travaux.a_reprendre(cfg)  # rien ne travaillait
    travaux.marque_en_cours(cfg).write_text("x", encoding="utf-8")  # programme coupé en plein travail
    assert travaux.a_reprendre(cfg)
    assert not travaux.a_reprendre(FausseConfig(tmp_path, reprendre=False))  # réglage coupé


def test_marque_retiree_en_fin_normale():
    src = (Path(__file__).resolve().parents[1] / "reelcortex" / "travaux.py").read_text(encoding="utf-8")
    boucle = src.split("def _boucle(self)")[1].split("def _mondes_nouveaux")[0]
    assert "marque.write_text(" in boucle and "marque.unlink(missing_ok=True)" in boucle.split("finally:")[1]
    serveur = (Path(__file__).resolve().parents[1] / "reelcortex" / "serveur.py").read_text(encoding="utf-8")
    assert "if cfg is not None and travaux.a_reprendre(cfg):" in serveur


def test_limite_de_la_semaine_attend_le_bon_jour():
    """Vu dans le journal de OWNER : « You've hit your weekly limit · resets Dec 21, 12am » lu comme « dans 30 min »."""
    from datetime import datetime
    from reelcortex.moteurs import _heure_reprise, detecter_limite
    maintenant = datetime(2026, 12, 19, 1, 31)
    r = _heure_reprise("You've hit your weekly limit · resets Dec 21, 12am (America/Toronto)", maintenant)
    assert r == datetime(2026, 12, 21, 0, 1)
    assert _heure_reprise("resets Jan 2 at 4:30pm", maintenant) == datetime(2027, 1, 2, 16, 31)  # l'an prochain
    assert _heure_reprise("resets 2:10pm (America/Toronto)", datetime(2026, 12, 18, 9, 57)) == datetime(2026, 12, 18, 14, 11)
    lim = detecter_limite("claude-code", "You've hit your weekly limit · resets Dec 21, 12am (America/Toronto)")
    assert lim is not None and "weekly limit" in lim.message  # reconnue comme une limite (la date suit l horloge)
