"""TASK-130 : ouvrir le cerveau et poser la première question sans attendre."""
import os
import sys

import pytest

from reelcortex import graphe, recherche, sens
from reelcortex.recherche import FICHIERS_SPECIAUX

from .aide_cerveau import cerveau_factice, fiche


def _ancienne_liste(cerveau):
    return [f for f in sorted(cerveau.rglob("*.md")) if f.is_file() and recherche._vraie_fiche(cerveau, cerveau.resolve(), f)]


def test_la_liste_des_fiches_n_a_pas_change(tmp_path):
    cerveau_factice(tmp_path, n=6)
    fiche(tmp_path, "02_CAMPING_PLEIN_AIR", "zèbre", "Zèbre", ["zèbre"])
    for chemin in ("img/x/a.md", "02_CAMPING_PLEIN_AIR/img/b/c.md", ".cache/d.md", "00_BOITE/e.md", "02_CAMPING_PLEIN_AIR/00_sous/f.md",
                   "02_CAMPING_PLEIN_AIR/.g/h.md", "racine.md", ".cachee.md", "02_CAMPING_PLEIN_AIR/.i.md",
                   f"02_CAMPING_PLEIN_AIR/{sorted(FICHIERS_SPECIAUX)[0]}"):
        f = tmp_path / chemin
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("---\ntitre: \"x\"\n---\n", encoding="utf-8")
    assert list(recherche.fiches_du_cerveau(tmp_path)) == _ancienne_liste(tmp_path)


@pytest.mark.skipif(sys.platform == "win32", reason="les liens symboliques demandent un droit sous Windows")
def test_les_liens_vers_ailleurs_restent_exclus(tmp_path):
    cerveau, ailleurs = tmp_path / "cerveau", tmp_path / "ailleurs"
    cerveau.mkdir()
    ailleurs.mkdir()
    cerveau_factice(cerveau, n=3)
    (ailleurs / "secret.md").write_text("---\ntitre: \"secret\"\n---\n", encoding="utf-8")
    os.symlink(ailleurs, cerveau / "99_LIEN", target_is_directory=True)
    os.symlink(ailleurs / "secret.md", cerveau / "lien.md")
    liste = list(recherche.fiches_du_cerveau(cerveau))
    assert liste == _ancienne_liste(cerveau) and not {"secret.md", "lien.md"} & {f.name for f in liste}


def test_une_fiche_inchangee_n_est_pas_relue_et_une_fiche_changee_l_est(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=5)
    avant = graphe.construire(cfg)
    lues, vraie = [], graphe.lire_entete
    monkeypatch.setattr(graphe, "lire_entete", lambda f: lues.append(f.name) or vraie(f))
    assert graphe.construire(cfg) == avant and lues == []
    f = tmp_path / avant["neurones"][0]["id"]
    f.write_text(f.read_text(encoding="utf-8").replace("titre: \"", "titre: \"Nouveau ", 1), encoding="utf-8")
    apres = graphe.construire(cfg)
    assert lues == [f.name] and apres["neurones"][0]["titre"].startswith("Nouveau ")
    f.unlink()
    assert len(graphe.construire(cfg)["neurones"]) == len(avant["neurones"]) - 1
    assert str(f) not in graphe._memoire._entetes  # rien ne s'accumule


def test_l_image_ajoutee_ou_retiree_se_voit(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1)
    n = graphe.construire(cfg)["neurones"][0]
    assert n["image"] == ""
    f = tmp_path / n["id"]
    d = f.parent / "img" / f.stem
    d.mkdir(parents=True)
    (d / "02.webp").write_bytes(b"x")
    os.utime(d, ns=(1, 1))
    assert graphe.construire(cfg)["neurones"][0]["image"].endswith("/02.webp")
    (d / "01.webp").write_bytes(b"x")
    assert graphe.construire(cfg)["neurones"][0]["image"].endswith("/01.webp")
    (d / "01.webp").unlink()
    (d / "02.webp").unlink()
    os.utime(d, ns=(5, 5))
    assert graphe.construire(cfg)["neurones"][0]["image"] == ""


def test_la_recherche_se_prepare_sans_bloquer(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=1)
    assert sens.preparer(cfg) is False  # recherche par le sens éteinte : aucun modèle chargé
    faits = []

    class Faux:
        pret = False

        def encoder(self, textes):
            faits.append(textes)
            raise RuntimeError("panne")  # même une panne ne remonte pas
    monkeypatch.setattr(sens, "actif", lambda c: True)
    monkeypatch.setattr(sens, "modele_pret", lambda: True)
    monkeypatch.setattr(sens, "ENCODEUR", Faux())
    assert sens.preparer(cfg) is True
    for _ in range(100):
        if sens._preparation.acquire(timeout=0.05):
            sens._preparation.release()
            break
    assert len(faits) == 1
    Faux.pret = True
    assert sens.preparer(cfg) is False  # déjà prêt
