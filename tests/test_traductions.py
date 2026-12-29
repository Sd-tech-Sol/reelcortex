"""Parité des langues : chaque texte de l'interface et du serveur a sa traduction anglaise."""
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "outils" / "i18n"))
import cles  # noqa: E402

EN = json.loads((RACINE / "reelcortex" / "langues" / "en.json").read_text(encoding="utf-8"))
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
    for f in (RACINE / "reelcortex" / "web").glob("*.js"):
        if f.name == "i18n.js":
            continue
        for n, ligne in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            assert not re.search(r"\b_t\(\s*[^'\"\s]", ligne), f"{f.name}:{n} : _t sans texte littéral"


def test_cles_sans_echappement_casse():
    for fr in EN:
        assert not re.search(r"[a-z]u20[0-9a-f]{2}", fr), f"échappement unicode cassé : {fr!r}"


def test_les_textes_restent_professionnels():
    """Choix d'OWNER (TASK-124) : pas de mots familiers ni d'emojis colorés dans les textes de l'application."""
    interdits = re.compile(r"\bordis?\b|\bapplis?\b|\bta mère\b|\bla mère\b|\btoute?s? seule?s?\b|réflexe|immunitaire|\bmutations?\b|"
                           "[\U0001F300-\U0001FAFF⚡⏳⏹✨⭐☁✅]", re.I)
    lobes = re.compile(r"\blobes?\b(?! (frontal|occipital|pariétal|temporal))", re.I)
    fautifs = [k for k in cles.toutes()
               if interdits.search(k.replace("s2b mutations", "")) or (lobes.search(k) and "hémisphères" not in k)]
    assert not fautifs, fautifs[:10]
