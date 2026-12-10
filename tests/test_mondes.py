import json

import pytest
from fastapi.testclient import TestClient

from reelcortex import charte, mondes
from reelcortex.serveur import creer_app

from .aide_cerveau import cerveau_factice, fiche


def test_choix_automatique_du_monde():
    assert mondes.type_auto("01_CUISINE_RECETTES") == "cuisine"
    assert mondes.type_auto("05_SPORT_ENTRAINEMENT") == "gym"
    assert mondes.type_auto("03_SECURITE_INFORMATIQUE") == "serveurs"
    assert mondes.type_auto("08_BOITE_A_OUTILS_IA") == "serveurs"
    assert mondes.type_auto("04_IA_TECHNOLOGIE") == "labo"
    assert mondes.type_auto("02_CAMPING_PLEIN_AIR") == "foret"
    assert mondes.type_auto("07_FINANCES_FISCALITE") == "bureau"
    assert mondes.type_auto("99_AUTRE") == "bibliotheque"
    # le catalogue n'utilise que des objets, gestes et tenues que le moteur sait dessiner
    for t in mondes.TYPES.values():
        assert t["tenue"] in mondes.TENUES and len(t["postes"]) >= 4
        for p in t["postes"]:
            assert p["objet"] in mondes.OBJETS and p["geste"] in mondes.GESTES and p["mots"]


def test_monde_classe_les_fiches_dans_les_postes(tmp_path):
    cfg = cerveau_factice(tmp_path, n=0)
    fiche(tmp_path, "01_CUISINE_RECETTES", "a", "Couper un oignon sans pleurer", ["couteau", "oignon"], "2026-01-02")
    fiche(tmp_path, "01_CUISINE_RECETTES", "b", "Poulet au four croustillant", ["four", "poulet"], "2026-01-01")
    fiche(tmp_path, "01_CUISINE_RECETTES", "c", "Astuce pour la vaisselle", ["eponge"], "2026-01-03")
    m = mondes.monde(cfg, "01_CUISINE_RECETTES")
    assert m["type"] == "cuisine" and m["auto"] and m["fiches"] == 3
    postes = {p["id"]: p for p in m["postes"]}
    assert postes["decoupe"]["debloque"] and postes["decoupe"]["fiches"][0]["chemin"].endswith("a.md")
    assert postes["four"]["debloque"] and not postes["dressage"]["debloque"]
    assert [x["titre"] for x in m["autres"]] == ["Astuce pour la vaisselle"]
    assert m["classement"] == {"01_CUISINE_RECETTES/a.md": "decoupe", "01_CUISINE_RECETTES/b.md": "four"}
    assert m["faites"] == 2 and m["niveau"]


def test_personnaliser_valide_et_garde(tmp_path):
    cfg = cerveau_factice(tmp_path, n=8)
    r = mondes.personnaliser(cfg, "01_CUISINE_RECETTES", {
        "type": "gym", "decor": {"sol": "#112233", "murs": "pas une couleur", "accent": "#ABCDEF"},
        "perso": {"haut": "#ff0000", "bas": "javascript:alert(1)"}, "tenue": "pirate", "nom_perso": "  Gérard   le chef  "})
    assert r == {"type": "gym", "decor": {"sol": "#112233", "accent": "#ABCDEF"}, "perso": {"haut": "#ff0000"}, "nom_perso": "Gérard le chef"}
    m = mondes.monde(cfg, "01_CUISINE_RECETTES")
    assert m["type"] == "gym" and not m["auto"] and m["decor"]["sol"] == "#112233" and m["nom_perso"] == "Gérard le chef"
    mondes.personnaliser(cfg, "01_CUISINE_RECETTES", {"type": "inconnu"})  # ignoré
    assert mondes.monde(cfg, "01_CUISINE_RECETTES")["type"] == "gym"
    mondes.oublier(cfg, "01_CUISINE_RECETTES")
    assert mondes.monde(cfg, "01_CUISINE_RECETTES")["type"] == "cuisine"
    assert not any(p.suffix == ".tmp" for p in cfg.interne.iterdir())


class _FausseIA:
    def __init__(self, rep):
        self.rep, self.consignes = rep, []

    def analyser(self, dossier, consigne, images):
        self.consignes.append(consigne)
        return self.rep


def test_ia_propose_puis_on_applique(tmp_path):
    cfg = cerveau_factice(tmp_path, n=12)
    rep = {"nom": "Wok de quartier", "icone": "🥢", "base": "cuisine", "tenue": "chef", "nom_perso": "Mei",
           "decor": {"sol": "#202020", "murs": "#ff0000", "accent": "nope"}, "perso": {"haut": "#00ff00"},
           "postes": [{"nom": "Le wok", "objet": "cuisiniere", "geste": "remuer", "action": "Elle fait sauter.", "mots": ["wok", "sauce soja"]},
                      {"nom": "Ail et gingembre", "objet": "plan_travail", "geste": "couper", "mots": ["ail", "gingembre"]},
                      {"nom": "Le four", "objet": "fusee", "geste": "danser", "mots": ["four", "pain"]},
                      {"nom": "Poulet et pâtes", "objet": "plan_travail", "geste": "couper", "mots": ["poulet", "pâtes"]},
                      {"nom": "Sans mots", "objet": "table", "geste": "lire", "mots": []}]}
    ia = _FausseIA(rep)
    prop = mondes.proposer(cfg, "01_CUISINE_RECETTES", ia)
    assert "Cuisine Recettes" in ia.consignes[0] and "plan_travail" in ia.consignes[0]
    assert [p["nom"] for p in prop["postes"]] == ["Le wok", "Ail et gingembre", "Le four", "Poulet et pâtes"]  # sans mots : écarté
    assert prop["postes"][2]["objet"] == "table" and prop["postes"][2]["geste"] == "inspecter"  # hors liste : remplacés
    assert prop["decor"] == {"sol": "#202020", "murs": "#ff0000"}
    assert mondes.monde(cfg, "01_CUISINE_RECETTES")["type"] == "cuisine"  # rien ne change avant d'appliquer
    mondes.appliquer_proposition(cfg, "01_CUISINE_RECETTES")
    m = mondes.monde(cfg, "01_CUISINE_RECETTES")
    assert m["type"] == "ia" and m["nom"] == "Wok de quartier" and m["nom_perso"] == "Mei" and m["decor"]["murs"] == "#ff0000"
    assert {p["nom"] for p in m["postes"]} == {"Le wok", "Ail et gingembre", "Le four", "Poulet et pâtes"} and m["postes"][0]["debloque"]
    with pytest.raises(FileNotFoundError):
        mondes.appliquer_proposition(cfg, "01_CUISINE_RECETTES")
    with pytest.raises(ValueError):
        mondes.valider_recette({"postes": [{"nom": "x", "mots": ["y"]}]})
    with pytest.raises(ValueError):  # revue 047 : la charte exige au moins 4 postes; 3 ne suffisent pas
        mondes.valider_recette({"base": "cuisine", "postes": [{"nom": n, "objet": "plan_travail", "geste": "couper", "mots": [n]}
                                                              for n in ("ruche", "enfumoir", "miel")]})
    assert (mondes.MIN_POSTES, mondes.MAX_POSTES) == (4, 9) and "4 à 9 postes" in " ".join(charte.REGLES)


def test_souhait_de_l_usager_et_peche_a_part(tmp_path):
    """TASK-050 : le souhait écrit passe dans la consigne (borné, toujours validé par la charte); la pêche a son monde."""
    cfg = cerveau_factice(tmp_path, n=12)
    rep = {"nom": "Chalet", "base": "cuisine", "postes": [
        {"nom": "Le wok", "objet": "cuisiniere", "geste": "remuer", "mots": ["wok", "sauce soja"]},
        {"nom": "Ail et gingembre", "objet": "plan_travail", "geste": "couper", "mots": ["ail", "gingembre"]},
        {"nom": "Le four", "objet": "four", "geste": "enfourner", "mots": ["four", "pain"]},
        {"nom": "Poulet et pâtes", "objet": "plan_travail", "geste": "couper", "mots": ["poulet", "pâtes"]}]}
    ia = _FausseIA(rep)
    mondes.proposer(cfg, "01_CUISINE_RECETTES", ia, souhait="un chalet en montagne {avec} un poêle à bois " + "x" * 400)
    c = ia.consignes[0]
    assert "Souhait de l'usager" in c and "un chalet en montagne (avec) un poêle à bois" in c and "x" * 300 not in c
    ia2 = _FausseIA(rep)
    mondes.proposer(cfg, "01_CUISINE_RECETTES", ia2)
    assert "Souhait de l'usager" not in ia2.consignes[0]
    assert mondes.type_auto("07_PECHE") == "peche" and mondes.type_auto("02_CAMPING_PLEIN_AIR") == "foret"
    assert mondes.type_auto("Fishing") == "peche"
    assert "canne_peche" not in {p["objet"] for p in mondes.TYPES["foret"]["postes"]}  # on ne mélange pas
    assert mondes.TYPES["peche"]["ext"] and "corde_noeuds" in {p["objet"] for p in mondes.TYPES["peche"]["postes"]}


def test_api_mondes(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=8)
    cl = TestClient(creer_app(cfg))
    cat = cl.get("/api/mondes").json()
    assert {c["categorie"]: c["type"] for c in cat["categories"]}["01_CUISINE_RECETTES"] == "cuisine"
    assert "cuisine" in {t["id"] for t in cat["types"]} and "chef" in cat["tenues"]
    m = cl.get("/api/monde", params={"categorie": "02_CAMPING_PLEIN_AIR"}).json()
    assert m["type"] == "foret" and m["ext"] and m["proposition"] is None
    assert cl.get("/api/monde", params={"categorie": "../../etc"}).status_code == 404
    h = {"X-S2B": "1"}
    assert cl.post("/api/mondes/personnaliser", json={"categorie": "01_CUISINE_RECETTES", "choix": {"type": "serveurs"}}).status_code == 403
    r = cl.post("/api/mondes/personnaliser", json={"categorie": "01_CUISINE_RECETTES", "choix": {"type": "serveurs"}}, headers=h)
    assert r.status_code == 200 and r.json()["type"] == "serveurs"
    assert cl.post("/api/mondes/personnaliser", json={"categorie": "INCONNUE", "choix": {}}, headers=h).status_code == 404
    assert cl.post("/api/mondes/appliquer", json={"categorie": "01_CUISINE_RECETTES"}, headers=h).status_code == 404
    assert cl.post("/api/mondes/oublier", json={"categorie": "01_CUISINE_RECETTES"}, headers=h).json() == {"oublie": True}
    assert json.loads((cfg.interne / "mondes.json").read_text(encoding="utf-8")) == {}


def test_facons_et_debut(tmp_path):
    cfg = cerveau_factice(tmp_path, n=0)
    fiche(tmp_path, "01_CUISINE_RECETTES", "a", "Émincer un oignon", ["couteau"], "2026-01-02")
    fiche(tmp_path, "01_CUISINE_RECETTES", "b", "Hacher le persil finement", ["hacher"], "2026-01-01")
    fiche(tmp_path, "01_CUISINE_RECETTES", "c", "Émincer du poulet", ["poulet"], "2026-01-05")
    m = mondes.monde(cfg, "01_CUISINE_RECETTES")
    dec = next(p for p in m["postes"] if p["id"] == "decoupe")
    noms = {f["nom"]: f["nb"] for f in dec["facons"]}
    assert noms["Émincer"] == 2 and noms["Hacher"] == 1 and "Couteau" in noms  # le mot tel qu'écrit, avec ses accents
    assert dec["facons"][0]["nom"] == "Émincer" and m["debut"] == "2026-01-01"
    four = next(p for p in m["postes"] if p["id"] == "four")
    assert four["facons"] == []  # rien d'appris : pas de façons


def test_ancienne_proposition_a_trois_postes_ni_offerte_ni_appliquee(tmp_path):
    """Revue 047-2 : une proposition gardée par une version précédente, à 3 postes, n'est plus offerte ni applicable."""
    cfg = cerveau_factice(tmp_path, n=6)
    vieux = {"nom": "Rucher", "base": "jardin", "postes": [{"id": n, "nom": n, "objet": "plante", "geste": "arroser", "mots": [n]}
                                                         for n in ("a", "b", "c")]}
    tout = mondes.lire_reglages(cfg); tout["01_CUISINE_RECETTES"] = {"proposition": vieux}; mondes._ecrire(cfg, tout)
    assert mondes.proposition(cfg, "01_CUISINE_RECETTES") is None
    assert not next(c for c in mondes.catalogue(cfg, ["01_CUISINE_RECETTES"])["categories"])["proposition"]
    with pytest.raises(FileNotFoundError):
        mondes.appliquer_proposition(cfg, "01_CUISINE_RECETTES")
    assert mondes.monde(cfg, "01_CUISINE_RECETTES")["type"] == "cuisine"  # rien n'a été appliqué
    vieux["postes"].append({"id": "d", "nom": "d", "objet": "plante", "geste": "arroser", "mots": ["d"]})
    tout = mondes.lire_reglages(cfg); tout["01_CUISINE_RECETTES"] = {"proposition": vieux}; mondes._ecrire(cfg, tout)
    assert mondes.proposition(cfg, "01_CUISINE_RECETTES") and mondes.appliquer_proposition(cfg, "01_CUISINE_RECETTES")["type"] == "ia"
