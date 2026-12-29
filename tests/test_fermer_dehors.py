"""TASK-118 (OWNER) : toucher à côté d'une fenêtre la ferme, partout. Les 4 vues ont été essayées dans un vrai navigateur;
ici, ce qui ne doit pas revenir."""
from __future__ import annotations

import re
from pathlib import Path

WEB = Path(__file__).parent.parent / "reelcortex" / "web"


def lire(nom: str) -> str:
    return (WEB / nom).read_text(encoding="utf-8")


def test_une_seule_regle_pour_toutes_les_fenetres():
    js, html = lire("fermer_dehors.js"), lire("index.html")
    for f in (".panneau.ouvert", "#fenetre", "#envoi-lien", "#copie-telephone", "dialog[open]", ".atlas-console", "recherche-ouverte"):
        assert f in js, f
    assert "E().toutFermer()" in js and re.search(r"\btoutFermer,", lire("cerveau3d_ecrins.js"))
    # chargé avant les vues : son écouteur passe le premier
    assert html.index("/web/confirmer.js") < html.index("/web/fermer_dehors.js") < html.index("/web/app.js")


def test_rien_ne_se_ferme_par_erreur():
    js = lire("fermer_dehors.js")
    assert "> 8 ||" in js  # tourner le graphe n'est pas un clic
    assert "g.ouvertures === ouvertures" in js  # une autre fiche s'ouvre à la place
    assert "if (texteCommence(fen))" in js and "e.isTrusted" in js  # un texte tapé n'est jamais perdu
    assert "#assistant" in js.split("const NEUTRE", 1)[1].split("\n", 1)[0]  # le premier lancement garde son bouton
    assert "fermerFenetre(); });\n  addEventListener('keydown'" not in lire("atelier.js")  # pas un 2e écouteur qui ignorerait le texte
