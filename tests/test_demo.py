"""Cerveau de démonstration (shorts2brain/demo.py, `s2b demo`) : synthétique, anglais, mondes et recherche."""
from __future__ import annotations

import re
from datetime import date

import pytest

from shorts2brain import demo, graphe, mondes
from shorts2brain.cli import main
from shorts2brain.fiches import lire_entete
from shorts2brain.recherche import Index


def test_cerveau_demo_complet(tmp_path):
    cfg = demo.creer(tmp_path / "demo", aujourd_hui=date(2026, 12, 1))
    fiches = sorted((tmp_path / "demo").glob("0[1-9]*/*.md"))
    assert len(fiches) == demo.nombre_de_fiches() >= 55
    textes = [f.read_text(encoding="utf-8") for f in fiches]
    for f, txt in zip(fiches, textes):
        e, corps = lire_entete(f)
        assert e["titre"] and e["resume"] and e["mots_cles"] and e["categorie"] == f.parent.name
        assert e["source"].startswith("https://example.com/") and e["date_ajout"] <= "2026-12-01"
        # aucun lien réel : seulement example.com
        assert all(u.startswith("https://example.com/") for u in re.findall(r"https?://[^\s)\"]+", txt)), f
        for img in re.findall(r"\((img/[^)]+)\)", corps):
            assert (f.parent / img).is_file()
    # cinq régions, chacune dans son monde (cuisine, forêt, salle de serveurs, labo, atelier)
    types = {c: mondes.type_auto(c) for c in demo.CATEGORIES if not c.startswith("99")}
    assert sorted(types.values()) == ["atelier", "cuisine", "foret", "labo", "serveurs"]
    m = mondes.monde(cfg, "01_COOKING_RECIPES")
    assert m["fiches"] == 12 and m["faites"] >= 5  # les postes de la cuisine se débloquent avec des fiches en anglais
    g = graphe.construire(cfg)
    assert len(g["neurones"]) == len(fiches) and len(g["synapses"]) >= 60
    trouves = Index(cfg.interne / "index.sqlite").chercher("tarp shelter")
    assert trouves and "tarp" in trouves[0]["chemin"]


def test_commande_s2b_demo(tmp_path, capsys):
    dossier = tmp_path / "d"
    assert main(["demo", str(dossier)]) == 0
    assert str(dossier) in capsys.readouterr().out
    with pytest.raises(SystemExit):  # ne complète pas un cerveau existant sans --forcer
        main(["demo", str(dossier)])
    assert main(["demo", str(dossier), "--forcer"]) == 0
    assert len(list(dossier.glob("0[1-9]*/*.md"))) == demo.nombre_de_fiches()
