"""Parité des langues : chaque texte de l'interface et du serveur a sa traduction anglaise."""
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "outils" / "i18n"))
import cles  # noqa: E402

EN = json.loads((RACINE / "shorts2brain" / "langues" / "en.json").read_text(encoding="utf-8"))
PARAM = re.compile(r"\{(\d+)\}")


def test_toutes_les_cles_ont_une_traduction():
    manque = cles.manquantes()
    assert not manque, f"{len(manque)} texte(s) sans traduction anglaise : {manque[:15]}"


def test_parametres_coherents():
    for fr, en in EN.items():
        assert en.strip(), f"traduction vide : {fr!r}"
        assert set(PARAM.findall(en)) <= set(PARAM.findall(fr)), f"paramètre inventé : {fr!r} → {en!r}"


def test_premier_argument_toujours_litteral():
    # _t(variable) échappe au contrôle de parité : interdit (sauf dans i18n.js)
    for f in (RACINE / "shorts2brain" / "web").glob("*.js"):
        if f.name == "i18n.js":
            continue
        for n, ligne in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            assert not re.search(r"\b_t\(\s*[^'\"\s]", ligne), f"{f.name}:{n} : _t sans texte littéral"


def test_cles_sans_echappement_casse():
    for fr in EN:
        assert not re.search(r"[a-z]u20[0-9a-f]{2}", fr), f"échappement unicode cassé : {fr!r}"
