"""TASK-110 : la recherche des IA est juste à travers le cerveau et ses lobes. Données synthétiques seulement."""
import json

import pytest

from reelcortex import lobes, mcp_local, partage_ia, recherche_ia
from reelcortex.config import Config
from reelcortex.serveur import preparer_cerveau


@pytest.fixture
def monde(tmp_path):
    """40 fiches de vidéos qui contiennent des mots de la question, et un lobe « Dossier Camille » qui a la réponse."""
    racine = tmp_path / "cerveau"
    racine.mkdir()
    cfg = preparer_cerveau(racine)
    a, b = list(cfg.categories)[:2]
    partage_ia.regler(cfg, categories=[a, b], ecriture=[a, b])
    for i in range(40):
        partage_ia.ajouter_fiche(cfg, {
            "sujet": a if i % 2 else b, "titre": f"Outil numéro {i} pour mesurer une audience",
            "resume": "Une vidéo sur la mesure d'audience d'un site.", "mots_cles": ["audience", "date", "courriel"],
            "contenu_markdown": f"## Points\nLa date de publication et l'audience numéro {i}. Le tribunal des internautes."}, "essai")
    partage_ia.ajouter_fiche(cfg, {
        "sujet": a, "titre": "Pain en cocotte", "resume": "Un pain à la levure cuit en cocotte.",
        "mots_cles": ["pain", "levure", "farine"], "contenu_markdown": "## Étapes\nFarine, levure, eau, sel. Cuire le pain."},
        "essai")
    d = tmp_path / "camille"

    def ecrire(rel, texte):
        f = d / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(texte, encoding="utf-8")
    notes = "# Notes d'audience\nAudience du 3 mars 2031 au tribunal. Date de la cour : 3 mars 2031."
    ecrire("Notes/notes_audience.md", notes)
    ecrire("ARCHIVE_2031/copie de notes_audience.md", notes)
    ecrire("Notes/outil.py", "# date audience tribunal cour\nprint('date audience tribunal cour')\n" * 5)
    ecrire("Jugement_et_ordonnances/540-99_2031.txt", "Le document signé par la juge Tremblay.")
    for i in range(30):
        ecrire(f"Courriels/message_{i}.md", f"# Courriel {i}\nUn courriel au sujet du parcours numéro {i}.")
    ecrire("Prive/secret.md", "# Secret\nDate, audience, tribunal, cour : rien à montrer.")
    lobe = lobes.ajouter(cfg, str(d), "Dossier Camille")
    lobes.indexer(cfg, lobes.trouver(cfg, lobe["id"]))
    partage_ia.regler(cfg, lobes_partages={lobe["id"]: ["*"]})
    return Config.charger(racine), a, b, lobe["id"]


def test_le_lobe_n_est_plus_noye_par_les_fiches(monde):
    cfg, a, b, lid = monde
    d = partage_ia.rechercher(cfg, "date audience tribunal cour", 10)
    assert d["resultats"][0]["id"] == f"lobe:{lid}:Notes/notes_audience.md"  # la seule qui couvre toute la question
    assert {t["cerveau"]: t["documents"] > 0 for t in d["trouves"]} == {"cerveau": True, "Dossier Camille": True}
    assert len(d["resultats"]) == 10


def test_une_question_en_phrase(monde):
    cfg, *_ , lid = monde
    r = partage_ia.chercher(cfg, "C'était quand la date que je suis passé en cour?", 5)
    assert f"lobe:{lid}:Notes/notes_audience.md" in [x["id"] for x in r[:2]]


def test_une_recette_reste_une_recette(monde):
    """Le lobe ne prend pas de place quand il n'a rien d'aussi bon : le compte suffit."""
    cfg, a, *_ = monde
    r = partage_ia.chercher(cfg, "pain levure farine", 5)
    assert r[0]["titre"] == "Pain en cocotte" and not any(x["id"].startswith("lobe:") for x in r)


def test_mot_court_en_entier_et_pluriel(monde):
    cfg, *_, lid = monde
    r = partage_ia.rechercher(cfg, "cour", 30, "Dossier Camille")
    assert not any("Courriels/" in x["id"] for x in r["resultats"])  # « cour » n'est pas « courriel »
    assert any("notes_audience" in x["id"] for x in partage_ia.chercher(cfg, "cours", 5, "Dossier Camille"))


def test_copies_archives_et_fichiers_techniques_apres(monde):
    cfg, *_, lid = monde
    r = partage_ia.chercher(cfg, "date audience tribunal cour", 10, "Dossier Camille")
    assert r[0]["id"].endswith("Notes/notes_audience.md") and r[0]["copies"] == 1
    assert not any("ARCHIVE" in x["id"] for x in r)  # la copie est comptée, pas répétée
    ordre = [x["id"].rsplit("/", 1)[1] for x in r]
    assert ordre.index("outil.py") > ordre.index("secret.md")
    assert partage_ia.chercher(cfg, "archive audience", 10, "Camille")[0]["titre"] == "Notes d'audience"


def test_nom_de_dossier_cherche(monde):
    cfg, *_ = monde
    r = partage_ia.chercher(cfg, "jugement ordonnances", 5)
    assert r[0]["id"].endswith("540-99_2031.txt") and r[0]["dossier"] == "Jugement_et_ordonnances"


@pytest.mark.parametrize("nom", ["Dossier Camille", "camille", "le dossier de Camille", "LOBE"])
def test_dans_un_seul_cerveau(monde, nom):
    cfg, *_, lid = monde
    d = partage_ia.rechercher(cfg, "date audience", 10, lid if nom == "LOBE" else nom)
    assert d["resultats"] and all(x["id"].startswith("lobe:") for x in d["resultats"])
    assert [t["cerveau"] for t in d["trouves"]] == ["Dossier Camille"]


def test_dans_un_sujet_ou_le_cerveau(monde):
    cfg, a, b, _ = monde
    assert {x["sujet"] for x in partage_ia.chercher(cfg, "audience", 30, a)} == {a}
    assert {x["sujet"] for x in partage_ia.chercher(cfg, "audience", 30, "mon cerveau")} == {a, b}


def test_dans_ne_contourne_pas_le_partage(monde):
    cfg, a, b, lid = monde
    partage_ia.regler(cfg, categories=[a], lobes_partages={lid: ["Notes"]})
    with pytest.raises(partage_ia.Refus) as e:
        partage_ia.rechercher(cfg, "audience", 10, b)
    assert b not in str(e.value).split("Possible")[1]
    d = partage_ia.rechercher(cfg, "secret courriel jugement", 10, "Camille")
    assert d["resultats"] == [] and d["trouves"] == [{"cerveau": "Dossier Camille", "documents": 0}]  # ni résultat ni compte
    partage_ia.regler(cfg, lobes_partages={})
    for x in ("Dossier Camille", lid):
        with pytest.raises(partage_ia.Refus) as e:
            partage_ia.rechercher(cfg, "audience", 10, x)
        assert "Camille" not in str(e.value).split("Possible")[1]


def test_requetes_bizarres(monde):
    cfg, *_ = monde
    for q in ("", "   ", "?!", '"', "AND OR NOT", "a* NEAR(b)", "___", "date\"; DROP TABLE textes", "é" * 200, "2031-03-03"):
        partage_ia.rechercher(cfg, q, 5)


def test_suite_d_un_long_document(monde, tmp_path):
    cfg, *_, lid = monde
    texte = "# Long\n" + " ".join(f"mot{i}" for i in range(20_000))
    (tmp_path / "camille" / "Notes" / "long.md").write_text(texte, encoding="utf-8")
    lobes.indexer(cfg, lobes.trouver(cfg, lid))
    ident, lu, debut = f"lobe:{lid}:Notes/long.md", "", 0
    for _ in range(20):
        d = partage_ia.lire_element(cfg, ident, debut=debut)
        lu += d["contenu"]
        if not d["tronque"]:
            break
        debut = d["suite"]
    assert "suite" not in d and lu.split()[-1] == "mot19999" and lu.count("mot10000 ") == 1


def test_mcp_dans_et_trouves(monde):
    cfg, *_, lid = monde
    s = mcp_local.Serveur(cfg.cerveau)

    def appel(nom, **args):
        return s.traiter({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": nom, "arguments": args}})["result"]
    r = appel("cerveau_chercher", requete="audience cour", dans="Camille")
    d = r["structuredContent"]
    assert d["trouves"][0]["cerveau"] == "Dossier Camille" and json.loads(r["content"][0]["text"]) == d
    assert appel("cerveau_chercher", requete="audience", dans="Inconnu")["isError"] is True
    assert appel("cerveau_lire", id=d["resultats"][0]["id"], debut=5)["structuredContent"]["contenu"]


def test_mots_de():
    assert recherche_ia.mots_de("C'était quand la date que je suis passé en cour?") == ["date", "passe", "cour"]
    assert recherche_ia.mots_de("quand est-ce") == ["quand", "est", "ce"]  # que des mots vides : on les garde


def test_mots_proches_avant_mots_eparpilles(monde, tmp_path):
    """Un gros export qui contient tous les mots par hasard passe après la note qui les réunit."""
    cfg, *_, lid = monde
    rempli = " ".join(f"remplissage{i}" for i in range(400))
    (tmp_path / "camille" / "Notes" / "gros.md").write_text(
        "# Gros rapport\n" + " ".join(f"date {rempli} audience {rempli} tribunal {rempli} cour {rempli}" for _ in range(12)),
        encoding="utf-8")
    lobes.indexer(cfg, lobes.trouver(cfg, lid))
    ids = [x["id"].rsplit("/", 1)[1] for x in partage_ia.chercher(cfg, "date audience tribunal cour", 10, "Camille")]
    assert ids[0] == "notes_audience.md" and ids.index("gros.md") > ids.index("notes_audience.md")
