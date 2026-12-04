from shorts2brain import apparence, evolution, immunitaire, mutations
from shorts2brain.moteurs import Factice

from .aide_cerveau import cerveau_factice

ANALYSE = {"evolution_possible": {"genre": "graphique", "titre": "Effet aurore",
                                  "idee": "Une bibliothèque d'effets de lueur",
                                  "pour_le_cerveau": "Des neurones plus lumineux",
                                  "liens": ["https://github.com/x/aurore"]}}


def _lien_sain(lien):
    return immunitaire.Rapport(cible=lien, genre="github", verdict="Sain", resume="ok")


def test_apparence_bornee():
    a = apparence.valider({"lueur_force": 99, "particules": 2.6, "fond_sombre": "rouge", "forme_neurone": "cube",
                           "palette": {"01_X": "#ABCDEF", "02_Y": "javascript:alert(1)"}, "script": "x"})
    assert a["lueur_force"] == 2.5 and a["particules"] == 3 and a["fond_sombre"] == "#04060c"
    assert a["forme_neurone"] == "sphere" and a["palette"] == {"01_X": "#abcdef"} and "script" not in a


def test_mutation_graphique_proposee_appliquee_annulee(tmp_path):
    cfg = cerveau_factice(tmp_path, n=3)
    p = mutations.creer(cfg, ANALYSE, "01_CUISINE_RECETTES/fiche-0000.md", "https://facebook.com/reel/1",
                        moteur=Factice(), analyser_lien=_lien_sain)
    assert p["statut"] == "proposee" and p["sante"]["verdict"] == "Sain" and p["titre"] == "Lueur turquoise"
    assert p["changements"] == {"lueur_force": 1.8, "couleur_noyau": "#7be0d6", "forme_neurone": "cristal"}
    assert (tmp_path / ".s2b" / "mutations" / p["id"] / "rapport_sante.md").exists()
    assert mutations.lister(cfg)[0]["id"] == p["id"]

    mutations.decider(cfg, p["id"], approuver=True)
    assert apparence.lire(cfg)["forme_neurone"] == "cristal"
    assert mutations.lire(cfg, p["id"])["statut"] == "appliquee"

    mutations.annuler_derniere(cfg)
    assert apparence.lire(cfg)["forme_neurone"] == "sphere"
    assert mutations.lire(cfg, p["id"])["statut"] == "annulee"
    textes = [e["texte"] for e in evolution.lire(cfg) if e["type"] == "mutation"]
    assert len(textes) == 3 and textes[1].startswith("Mutation appliquée")


def test_mutation_outil_prepare_un_mandat_sans_rien_installer(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1)
    analyse = {"evolution_possible": {"genre": "outil", "idee": "Un skill de recherche", "liens": ["npm:paquet-x"]}}
    rejete = lambda l: immunitaire.Rapport(cible=l, genre="npm", verdict="Rejeté", resume="malveillant")
    p = mutations.creer(cfg, analyse, "f.md", "src", moteur=None, analyser_lien=rejete)
    assert p["sante"]["verdict"] == "Rejeté"
    import pytest
    with pytest.raises(ValueError):  # bloquée : seul un refus est possible
        mutations.decider(cfg, p["id"], approuver=True)
    douteux = lambda l: immunitaire.Rapport(cible=l, genre="npm", verdict="Douteux", resume="à vérifier")
    p2 = mutations.creer(cfg, analyse, "f.md", "src", moteur=None, analyser_lien=douteux)
    mutations.decider(cfg, p2["id"], approuver=True)
    mandat = (tmp_path / ".s2b" / "mutations" / p2["id"] / "MANDAT.md").read_text(encoding="utf-8")
    assert "Douteux" in mandat and "N'installer aucun composant" in mandat
    assert mutations.lire(cfg, p2["id"])["statut"] == "approuvee"


def test_rien_sans_idee_et_refus(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1)
    assert mutations.creer(cfg, {"evolution_possible": None}, "f.md", "s") is None
    p = mutations.creer(cfg, {"evolution_possible": {"genre": "raisonnement", "idee": "Relier par thèmes"}},
                        "f.md", "s", analyser_lien=_lien_sain)
    assert p["sante"]["verdict"] == "Aucun composant externe"
    assert mutations.decider(cfg, p["id"], approuver=False)["statut"] == "refusee"
    assert mutations.lire(cfg, "../../etc") is None


def test_pertinence_archive_le_stock_inutile_et_garde_les_references(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1)
    utile = mutations.creer(cfg, {"evolution_possible": {
        "genre": "outil", "titre": "Recherche sémantique", "idee": "Une bibliothèque d'index vectoriel",
        "partie": "Recherche", "pertinence": 5, "pour_le_cerveau": "Trouver une fiche par le sens, pas seulement les mots.",
        "liens": ["owner/depot-x"]}}, "f.md", "https://exemple.invalid/v1", analyser_lien=_lien_sain)
    assert utile["statut"] == "proposee" and utile["partie"] == "recherche" and utile["pertinence"] == 5
    faible = mutations.creer(cfg, {"evolution_possible": {"genre": "outil", "idee": "Une appli de musique", "pertinence": 2}},
                             "f.md", "s", analyser_lien=_lien_sain)
    assert faible["statut"] == "archivee"  # pas montrée comme proposition, jamais supprimée
    assert mutations.lien_web("owner/depot-x") == "https://github.com/owner/depot-x"
    assert mutations.lien_web("https://pypi.org/project/x/") == "https://pypi.org/project/x/"
    assert mutations.lien_web("rm -rf /") == ""
    assert mutations.archiver(cfg, faible["id"], False)["statut"] == "proposee"
    # réévaluation sans IA : estimation simple
    r = mutations.reevaluer(cfg, None)
    assert r["utiles"] + r["archivees"] == 2 and not r["par_ia"]


def test_reevaluer_avec_l_ia(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1)
    a = mutations.creer(cfg, {"evolution_possible": {"genre": "outil", "idee": "Idée A", "pertinence": 4}}, "f.md", "s",
                        analyser_lien=_lien_sain)

    class IA:
        def analyser(self, d, consigne, images):
            assert "DONNÉES" in consigne and "Idée A" in consigne
            return {"idees": [{"n": 1, "pertinence": 2, "partie": "interface", "pour_le_cerveau": "x"}]}
    r = mutations.reevaluer(cfg, IA())
    assert r == {"utiles": 0, "archivees": 1, "par_ia": True}
    p = mutations.lire(cfg, a["id"])
    assert p["statut"] == "archivee" and p["partie"] == "interface"
