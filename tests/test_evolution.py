from reelcortex import evolution

from .aide_cerveau import cerveau_factice, fiche


def test_registre_reconstitue_et_neurone_en_direct(tmp_path):
    cfg = cerveau_factice(tmp_path, n=9)
    evolution.assurer(cfg)
    ev = evolution.lire(cfg)
    assert ev[0]["type"] == "naissance"
    assert sum(1 for e in ev if e["type"] == "neurone") == 9
    assert sum(1 for e in ev if e["type"] == "region") == 4
    assert [e["nom"] for e in ev if e["type"] == "stade"] == ["Amas de neurones"]
    dernier = ev[-1]["n"]

    f = fiche(tmp_path, "06_SPORT_ENTRAINEMENT", "curl", "Curl aux haltères", ["haltères", "biceps"])
    nouveaux = evolution.neurone(cfg, f, creee_par_ia=True)
    types = [e["type"] for e in nouveaux]
    assert types == ["region", "neurone", "stade"]  # 10e fiche -> stade « Réseau »
    assert nouveaux[0]["creee_par_ia"] is True
    assert [e["n"] for e in evolution.lire(cfg, depuis=dernier)] == [dernier + 1, dernier + 2, dernier + 3]
    assert evolution.neurone(cfg, f) == []  # pas de doublon


# ------------------------------------------------------------------------------- niveaux et jalons (TASK-144)
def _jalon(cfg, cle):
    return next(j for j in evolution.jalons(cfg) if j["cle"] == cle)


def test_jalons_comptes_dans_le_vrai_contenu(tmp_path):
    cfg = cerveau_factice(tmp_path, n=24)  # quatre sujets de six fiches, toutes du même mois
    evolution.assurer(cfg)
    assert _jalon(cfg, "curiosite") == {"cle": "curiosite", "titre": "Curiosité", "quoi": "Sujets avec au moins 5 fiches", "valeur": 4, "atteints": 2,
                                        "paliers": [1, 3, 5, 10, 15, 20, 30, 50], "depuis": 3, "prochain": 5}
    assert _jalon(cfg, "profondeur")["valeur"] == 6 and _jalon(cfg, "temps")["valeur"] == 1
    for i, mois in enumerate(("2027-01", "2027-02", "2028-06")):  # un trou de seize mois ne fait rien perdre
        fiche(tmp_path, "01_CUISINE_RECETTES", f"plus-{i}", f"Plus {i}", ["sel"], date=f"{mois}-03")
    assert _jalon(cfg, "temps")["valeur"] == 4
    evolution.evenement(cfg, "mutation", identifiant="a", statut="appliquee", texte="x")
    evolution.evenement(cfg, "mutation", identifiant="b", statut="integree", texte="x")
    evolution.evenement(cfg, "mutation", identifiant="b", statut="annulee", texte="x")  # annulée ensuite : ne compte plus
    evolution.evenement(cfg, "mutation", identifiant="c", statut="refusee", texte="x")
    assert _jalon(cfg, "ameliore")["valeur"] == 1


def test_il_reste_toujours_un_jalon_devant(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=1)
    grand = {cle: 100000 for cle, *_ in evolution.JALONS}
    monkeypatch.setattr(evolution, "_valeurs", lambda c: grand)
    assert all(j["prochain"] and j["prochain"] > j["valeur"] for j in evolution.jalons(cfg) if j["cle"] != "sources")


def test_sortes_de_sources():
    s = evolution._sorte_de_source
    assert [s({"source": x}) for x in ("https://www.youtube.com/shorts/x", "https://youtu.be/x", "https://vm.tiktok.com/x", "https://www.instagram.com/reel/x",
                                       "https://fb.watch/x", "https://exemple.org/x", "guide.pdf", "film.mp4", "", None)] == [
        "youtube", "youtube", "tiktok", "instagram", "facebook", "web", "document", "fichier", None, None]
    assert s({"source": "https://youtu.be/x", "type": "element_ia"}) is None


def test_un_jalon_s_annonce_une_seule_fois(tmp_path):
    cfg = cerveau_factice(tmp_path, n=9)
    evolution.assurer(cfg)
    assert evolution.annoncer(cfg) == []  # cerveau déjà commencé : on retient en silence, pas une pluie de messages
    f = None
    for i in range(7):
        f = fiche(tmp_path, "01_CUISINE_RECETTES", f"neuve-{i}", f"Neuve {i}", ["sel"])
    faits = evolution.annoncer(cfg)
    assert [(e["type"], e["jalon"], e["texte"]) for e in faits] == [("jalon", "curiosite", "Jalon « Curiosité » atteint : un premier sujet exploré"),
                                                                    ("jalon", "profondeur", "Jalon « Profondeur » atteint : 10 fiches dans un même sujet")]
    assert evolution.annoncer(cfg) == [] and [e["type"] for e in evolution.lire(cfg)][-2:] == ["jalon", "jalon"]
    f.unlink()
    assert evolution.annoncer(cfg) == []
    fiche(tmp_path, "01_CUISINE_RECETTES", "remise", "Remise", ["sel"])
    assert evolution.annoncer(cfg) == []  # retirée puis remise : pas annoncé deux fois
    (cfg.interne / "jalons.json").write_text("{abîmé", encoding="utf-8")
    assert evolution.annoncer(cfg) == []  # fichier abîmé : silence, et il se répare


def test_l_histoire_montre_les_niveaux_d_aujourd_hui(tmp_path):
    cfg = cerveau_factice(tmp_path, n=0)
    (cfg.interne).mkdir(parents=True, exist_ok=True)
    import json

    lignes = [{"n": 1, "type": "naissance", "texte": "naissance"}]
    for i in range(1, 521):
        lignes.append({"n": len(lignes) + 1, "date": "2026-11-27T10:00", "type": "neurone", "texte": f"n{i}"})
        if i in (1, 10, 50, 200):
            k = (1, 10, 50, 200).index(i) + 1
            lignes.append({"n": len(lignes) + 1, "type": "stade", "stade": k, "nom": "Cerveau mature" if k == 4 else "Ancien", "texte": "ancien texte"})
    avant = "\n".join(json.dumps(x, ensure_ascii=False) for x in lignes) + "\n"
    (cfg.interne / "evolution.jsonl").write_text(avant, encoding="utf-8")
    niveaux = [(e["stade"], e["texte"]) for e in evolution.histoire(cfg) if e["type"] == "stade"]
    assert niveaux == [(1, "Le cerveau grandit : Amas de neurones (1 fiches)"), (2, "Le cerveau grandit : Réseau (10 fiches)"),
                       (3, "Le cerveau grandit : Jeune cerveau (50 fiches)"), (4, "Le cerveau grandit : Cerveau éveillé (200 fiches)"),
                       (5, "Le cerveau grandit : Cerveau curieux (500 fiches)")]
    assert (cfg.interne / "evolution.jsonl").read_text(encoding="utf-8") == avant  # rien n'est réécrit


def test_un_invite_limite_ne_voit_ni_niveau_ni_jalons(tmp_path):
    from tests.test_appareils import Appareil, _jeton_navigateur

    a = Appareil(tmp_path / "mere", "PC")
    try:
        temoin = {"Cookie": f"s2b_jeton={_jeton_navigateur(a)}"}
        st, d, _ = a.lan("GET", "/api/evolution", entetes=temoin)
        assert st == 200 and d["stade"]["fiches"] == 8 and len(d["jalons"]) == len(evolution.JALONS)
        jum = a.etat()["jumeles"][0]
        assert a.local("POST", "/api/appareils/droits", {"id": jum["id"], "droits": dict(jum["droits"], categories=["01_CUISINE_RECETTES"])})[0] == 200
        st, d, _ = a.lan("GET", "/api/evolution", entetes=temoin)
        assert st == 200 and set(d) == {"evenements"} and not [e for e in d["evenements"] if e["type"] in ("jalon", "stade")]
    finally:
        a.fermer()
