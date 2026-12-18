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
