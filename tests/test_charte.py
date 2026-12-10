"""Charte des mondes (TASK-047) : catalogue décrit, règles appliquées à nos mondes et aux propositions de l'IA."""
from reelcortex import charte, mondes
from reelcortex.config import Config


def test_catalogue_complet_et_guide_genere():
    assert set(mondes.OBJETS) == set(charte.OBJETS_INFO)
    assert all(g in mondes.GESTES for _, gestes, _ in charte.OBJETS_INFO.values() for g in gestes)
    g = charte.guide(mondes.OBJETS)
    assert all(o in g for o in mondes.OBJETS) and "RÈGLES" in g and "BrainCraft" in g


def test_nos_mondes_respectent_la_charte():
    for ident, t in mondes.TYPES.items():
        for p in t["postes"]:
            corrige, notes = charte.corriger_poste(p, bool(t.get("ext")))
            assert corrige is not None and not notes, (ident, p["id"], notes)


def test_proposition_de_l_ia_corrigee():
    rep = {"nom": "Camp", "base": "foret", "dehors": True,
           "batiment": {"genre": "camping", "mur": "rondin", "toit": "or_massif", "coin": "neon"},
           "postes": [
               {"nom": "Eau", "objet": "evier", "geste": "laver", "action": "x", "mots": ["eau", "filtre"]},
               {"nom": "Bureau", "objet": "bureau_ecrans", "geste": "taper", "action": "x", "mots": ["carte"]},
               {"nom": "Feu", "objet": "feu_camp", "geste": "courir", "action": "x", "mots": ["feu"]},
               {"nom": "Fantôme", "objet": "feu_camp", "geste": "remuer", "action": "x", "mots": ["licorne"]},
               {"nom": "Bois", "objet": "billot", "geste": "marteler", "action": "x", "mots": ["bois"]}]}
    r = mondes.valider_recette(rep, ["L'eau du ruisseau et le filtre", "Lire la carte", "Le feu de camp", "Fendre du bois"])
    objets = {p["nom"]: (p["objet"], p["geste"]) for p in r["postes"]}
    assert objets["Eau"] == ("ruisseau", "puiser") or objets["Eau"][0] == "ruisseau"  # jamais d'évier dehors
    assert objets["Bureau"][0] == "souche_carte"
    assert objets["Feu"] == ("feu_camp", "remuer")  # geste permis
    assert "Fantôme" not in objets  # mots-clés absents des fiches
    assert r["batiment"] == {"genre": "camping", "mur": "rondin", "coin": "neon"} and r["dehors"] is True
    assert r["corrections"]


def test_dedans_sans_objet_du_dehors():
    rep = {"nom": "Bureau", "base": "bureau", "postes": [
        {"nom": "Feu", "objet": "feu_camp", "geste": "remuer", "action": "x", "mots": ["a"]},
        {"nom": "A", "objet": "table", "geste": "ecrire", "action": "x", "mots": ["a"]},
        {"nom": "B", "objet": "tableau", "geste": "presenter", "action": "x", "mots": ["b"]},
        {"nom": "C", "objet": "coffre", "geste": "compter", "action": "x", "mots": ["c"]}]}
    r = mondes.valider_recette(rep)
    assert r["dehors"] is False and all(charte.OBJETS_INFO[p["objet"]][0] != "dehors" for p in r["postes"])


def _cerveau(tmp_path, categorie, n):
    from tests.aide_cerveau import cerveau_factice
    from reelcortex.serveur import preparer_cerveau
    cerveau_factice(tmp_path / "c", n=4)
    d = tmp_path / "c" / categorie
    d.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        (d / f"f{i}.md").write_text(f'---\ntitre: "Ruche {i} et miel"\ncategorie: "{categorie}"\n---\nTexte.\n', encoding="utf-8")
    return preparer_cerveau(tmp_path / "c")


def test_nouvelle_categorie_proposee_une_seule_fois(tmp_path):
    cfg = _cerveau(tmp_path, "09_APICULTURE", 3)
    assert mondes.a_proposer(cfg, ["09_APICULTURE", "01_CUISINE_RECETTES"]) == ["09_APICULTURE"]

    class Moteur:
        appels = 0

        def analyser(self, d, consigne, images):
            Moteur.appels += 1
            assert "CHARTE DES MONDES" in consigne and "ruisseau" in consigne
            return {"nom": "Rucher", "icone": "🐝", "base": "jardin", "dehors": True,
                    "postes": [{"nom": n, "objet": "plante", "geste": "arroser", "action": "x", "mots": ["ruche", "miel"]} for n in ("A", "B", "C", "D")]}
    faites = mondes.proposer_nouveaux(cfg, ["09_APICULTURE"], lambda: Moteur())
    assert faites == ["09_APICULTURE"] and mondes.proposition(cfg, "09_APICULTURE")["nom"] == "Rucher"
    assert mondes.proposer_nouveaux(cfg, ["09_APICULTURE"], lambda: Moteur()) == [] and Moteur.appels == 1


def test_document_de_la_charte_a_jour():
    from pathlib import Path
    doc = (Path(__file__).resolve().parent.parent / "docs" / "CHARTE_MONDES.md").read_text(encoding="utf-8")
    assert charte.guide(mondes.OBJETS) in doc, "régénérer : python -m reelcortex.charte"
