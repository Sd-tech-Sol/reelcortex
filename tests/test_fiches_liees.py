"""TASK-120 : les fiches liées, au bas d'une fiche. Le parcours (ouvrir, passer à une fiche liée, revenir) a été essayé dans un
vrai navigateur, sur ordinateur et téléphone simulé; ici, ce qui ne doit pas revenir."""
from __future__ import annotations

import re
from pathlib import Path

from reelcortex import graphe

APP = (Path(__file__).parent.parent / "reelcortex" / "web" / "app.js").read_text(encoding="utf-8")
BLOC = APP.split("const LIEN_FORT", 1)[1].split("// d'où vient la fiche", 1)[0]


def test_les_liens_sont_symetriques_et_bornes():
    """Une fiche montrée ici montre aussi celle-ci : on peut toujours revenir. Jamais plus de MAX_SYNAPSES par fiche."""
    termes = {f"f{i}": {"noeud de peche", "tresse", f"mot{i % 3}"} for i in range(12)} | {"seule": {"philosophie"}}
    liens = graphe.synapses(termes)
    compte: dict[str, int] = {}
    for x in liens:
        assert x["source"] in termes and x["target"] in termes and x["communs"]
        for bout in (x["source"], x["target"]):
            compte[bout] = compte.get(bout, 0) + 1
    assert liens and max(compte.values()) <= graphe.MAX_SYNAPSES and "seule" not in compte
    assert ".slice(" not in BLOC.split("forEach", 1)[0]  # une coupe à l'affichage casserait le retour


def test_lien_faible_cache_et_texte_jamais_interprete():
    seuil = float(re.match(r" = ([\d.]+)", BLOC)[1])
    assert seuil > graphe.MIN_TERMES_COMMUNS  # « code, prompts » en commun ne suffit pas
    assert "innerHTML" not in BLOC  # titres et mots-clés viennent de vidéos


def test_un_document_de_lobe_ne_garde_pas_les_liens_de_la_fiche_precedente():
    document = APP.split("genre: 'document', lobe, chemin", 1)[1][:120]
    assert "afficherLiees(null)" in document


def test_un_long_titre_passe_a_la_ligne():
    """« #panneau-fiche button { nowrap } » gagnait : les vrais titres, longs, sortaient de la fiche."""
    css = (Path(__file__).parent.parent / "reelcortex" / "web" / "tableau.css").read_text(encoding="utf-8")
    assert "#panneau-fiche .fiche-liee { white-space: normal; }" in css
