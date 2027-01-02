"""TASK-154 : une IA branchée range le cerveau seulement avec l'accord de l'usager, geste par geste."""
import base64
import json

import pytest
from fastapi.testclient import TestClient

from reelcortex import categories, evolution, gestes_ia, mcp_local, mes_ia, partage_ia, versions
from reelcortex.config import Config
from reelcortex.recherche import Index
from reelcortex.serveur import creer_app

from .test_mes_ia import AUTRE, HOTE, SUJET, _brancher, _premiere, _portes_fermees, cfg, net, porte  # noqa: F401

CREER = ("cerveau_creer_categorie", {"nom": "Premiers soins", "description": "secourisme, trousse, gestes qui sauvent"})
V = "2026-07-28"
SAIT = {"elicitation": {"form": {}, "url": {}}}


@pytest.fixture(autouse=True)
def bac(tmp_path, monkeypatch):
    monkeypatch.setenv("S2B_CORBEILLE", str(tmp_path / "bac"))
    return tmp_path / "bac"


@pytest.fixture
def permis(cfg):  # noqa: F811
    partage_ia.regler(cfg, categories=[SUJET, AUTRE], ecriture=[SUJET, AUTRE], organiser=True)
    return cfg


@pytest.fixture
def jeton(net, porte, permis):  # noqa: F811
    return _brancher(net, porte)[2]["access_token"]


def _envoyer(net, jeton, methode, params=None, sait=SAIT, entetes=None, version=V):  # noqa: F811
    params = {**(params or {}), "_meta": {"io.modelcontextprotocol/protocolVersion": version, "io.modelcontextprotocol/clientCapabilities": sait,
                                          "io.modelcontextprotocol/clientInfo": {"name": "essai", "version": "1"}}}
    h = {"Authorization": f"Bearer {jeton}", "MCP-Protocol-Version": version, "Mcp-Method": methode, **({"Mcp-Name": params["name"]} if "name" in params else {}), **(entetes or {})}
    return net.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": methode, "params": params}, headers=h)


def _geste(net, jeton, outil, args, reponse=None, sceau=None, **k):  # noqa: F811
    p = {"name": outil, "arguments": args, **({"inputResponses": {"accord": reponse}} if reponse else {}), **({"requestState": sceau} if sceau else {})}
    return _envoyer(net, jeton, "tools/call", p, **k).json()["result"]


def _dit(r):
    return json.loads(r["content"][0]["text"])


def _demande(net, jeton, outil, args):  # noqa: F811
    r = _geste(net, jeton, outil, args)
    assert r["resultType"] == "input_required", r
    return r["inputRequests"]["accord"]["params"]["message"], r["requestState"]


OUI, NON, RIEN = {"action": "accept", "content": {}}, {"action": "decline"}, {"action": "cancel"}


# ------------------------------------------------------------------ la demande montrée par l'application de l'IA
def test_creer_une_categorie_avec_l_accord(net, jeton, permis):  # noqa: F811
    question, sceau = _demande(net, jeton, *CREER)
    assert question == "Claude veut créer la catégorie « Premiers soins » dans ton cerveau, et pourra y lire et y ajouter des fiches. Es-tu d'accord ?"
    assert not any("SOINS" in c for c in Config.charger(permis.cerveau).categories)  # rien avant le oui
    r = _geste(net, jeton, *CREER, reponse=OUI, sceau=sceau)
    sujet = _dit(r)["creee"]["sujet"]
    neuf = Config.charger(permis.cerveau)
    assert r["resultType"] == "complete" and sujet.endswith("_PREMIERS_SOINS") and sujet in neuf.categories and (permis.cerveau / sujet).is_dir()
    p = partage_ia.lire(neuf)
    assert sujet in p["ecriture"] and SUJET in p["ecriture"]
    e = evolution.lire(neuf)[-1]
    assert e["type"] == "ia_organise" and e["texte"] == "Claude a créé la catégorie « Premiers soins »" and e["categorie"] == sujet
    assert mes_ia.services()[0]["modifiee"]


def test_puis_y_ajouter_une_fiche(net, jeton, permis):  # noqa: F811
    from .test_partage_ia import BONNE
    sujet = _dit(_geste(net, jeton, *CREER, reponse=OUI, sceau=_demande(net, jeton, *CREER)[1]))["creee"]["sujet"]
    r = _dit(_geste(net, jeton, "cerveau_ajouter_fiche", {"sujet": sujet, **BONNE}))
    assert r["ajoutee"]["id"].startswith(f"fiche:{sujet}/")


@pytest.mark.parametrize("reponse, mot", [(NON, "a dit non"), (RIEN, "n'a pas répondu"), ({"action": "ACCEPT"}, "n'a pas répondu"), ({"action": None}, "n'a pas répondu"), ({"content": {"accept": True}}, "n'a pas répondu")])
def test_sans_oui_rien_ne_change(net, jeton, permis, reponse, mot):  # noqa: F811
    _, sceau = _demande(net, jeton, *CREER)
    r = _geste(net, jeton, *CREER, reponse=reponse, sceau=sceau)
    assert r["isError"] and mot in _dit(r)["refus"] and len(Config.charger(permis.cerveau).categories) == len(permis.categories)


def test_un_oui_ne_vaut_que_pour_ce_geste_cette_ia_et_une_fois(net, jeton, porte, permis):  # noqa: F811
    f = _premiere(permis)
    ident = f"fiche:{f.relative_to(permis.cerveau).as_posix()}"
    jeter = ("cerveau_mettre_corbeille", {"id": ident})
    _, sceau = _demande(net, jeton, *CREER)
    autre = _brancher(net, porte)[2]["access_token"]
    brut, signature = sceau.split(".")
    d = json.loads(base64.urlsafe_b64decode(brut))
    faux = base64.urlsafe_b64encode(json.dumps({**d, "f": d["f"] + 9e9}).encode()).decode() + "." + signature
    for jeton_, geste, s in [(jeton, jeter, sceau), (autre, CREER, sceau), (jeton, CREER, faux), (jeton, CREER, None), (jeton, CREER, "x.y"), (jeton, CREER, "é.é"),
                             (jeton, CREER, sceau[:-1] + ("1" if sceau[-1] == "0" else "0")), (jeton, (CREER[0], {**CREER[1], "nom": "Secourisme"}), sceau)]:
        r = _geste(net, jeton_, *geste, reponse=OUI, sceau=s)
        assert r["isError"] and "expiré ou ne correspond pas" in _dit(r)["refus"]
    assert f.exists() and len(Config.charger(permis.cerveau).categories) == len(permis.categories)
    _, sceau = _demande(net, jeton, *jeter)
    assert not _geste(net, jeton, *jeter, reponse=OUI, sceau=sceau)["isError"] and not f.exists()
    f.write_text("---\ntitre: \"" + "x" + "\"\n---\n", encoding="utf-8")
    assert _geste(net, jeton, *jeter, reponse=OUI, sceau=sceau)["isError"] and f.exists()  # pas deux fois


def test_un_accord_expire():
    heure = [1000.0]
    a = gestes_ia.Accords(horloge=lambda: heure[0])
    s, t = a.sceller("ia", "e"), a.sceller("ia", "e")
    heure[0] += gestes_ia.DUREE_S - 1
    assert a.valide(s, "ia", "e") and not a.valide(s, "ia", "e")
    heure[0] += 2
    assert not a.valide(t, "ia", "e") and not gestes_ia.Accords().valide(a.sceller("ia", "e"), "ia", "e")  # ni celui d'un autre lancement


def test_le_titre_change_pendant_la_question(net, jeton, permis):  # noqa: F811
    """Il a dit oui à une fiche; ce n'est plus la même qui est là."""
    f = _premiere(permis)
    geste = ("cerveau_mettre_corbeille", {"id": f"fiche:{f.relative_to(permis.cerveau).as_posix()}"})
    question, sceau = _demande(net, jeton, *geste)
    f.write_text("---\ntitre: \"Toute autre chose\"\n---\n\nTexte.\n", encoding="utf-8")
    assert "Toute autre chose" not in question
    assert _geste(net, jeton, *geste, reponse=OUI, sceau=sceau)["isError"] and f.exists()


# ------------------------------------------------------------------ déplacer, jeter
def test_deplacer_garde_tout(net, jeton, permis, bac):  # noqa: F811
    f = _premiere(permis)
    rel = f.relative_to(permis.cerveau).as_posix()
    images = f.parent / "img" / f.stem
    images.mkdir(parents=True)
    (images / "01.webp").write_bytes(b"i")
    versions.garder(permis, rel, f.read_bytes(), "une IA")
    geste = ("cerveau_deplacer_fiche", {"id": f"fiche:{rel}", "sujet": AUTRE, "sous_categorie": "Abris"})
    question, sceau = _demande(net, jeton, *geste)
    assert "de « Cuisine recettes » vers « Camping plein air › Abris »" in question
    d = _dit(_geste(net, jeton, *geste, reponse=OUI, sceau=sceau))["deplacee"]
    neuf = permis.cerveau / d["id"].split(":", 1)[1]
    e = partage_ia.lire_element(permis, d["id"])
    assert not f.exists() and neuf.parent.name == AUTRE and (neuf.parent / "img" / neuf.stem / "01.webp").is_file() and e["sujet"] == AUTRE
    texte = neuf.read_text(encoding="utf-8")
    assert f'categorie: "{AUTRE}"' in texte and 'sous_categorie: "Abris"' in texte and len(versions.lister(permis, neuf.relative_to(permis.cerveau).as_posix())) == 1
    i = Index(permis.interne / "index.sqlite")
    assert [r[0] for r in i.db.execute("SELECT chemin FROM fiches WHERE chemin IN (?, ?)", (rel, neuf.relative_to(permis.cerveau).as_posix()))] == [neuf.relative_to(permis.cerveau).as_posix()]
    i.db.close()


def test_la_corbeille_laisse_son_nom(net, jeton, permis, bac):  # noqa: F811
    f = _premiere(permis)
    geste = ("cerveau_mettre_corbeille", {"id": f"fiche:{f.relative_to(permis.cerveau).as_posix()}"})
    _geste(net, jeton, *geste, reponse=OUI, sceau=_demande(net, jeton, *geste)[1])
    assert not f.exists() and (bac / f.name).exists()
    e = evolution.lire(permis)[-1]
    assert e["type"] == "corbeille" and e["par"] == "Claude" and e["texte"].startswith("Claude a mis «")


# ------------------------------------------------------------------ une application qui ne sait pas montrer la demande
@pytest.mark.parametrize("sait", [{}, {"elicitation": {"url": {}}}, None, {"elicitation": "oui"}])
def test_sans_demande_possible_l_ia_doit_poser_la_question(net, jeton, permis, sait):  # noqa: F811
    r = _geste(net, jeton, *CREER, sait=sait)
    assert r["isError"] and "pose d'abord cette question" in _dit(r)["refus"] and "« Premiers soins »" in _dit(r)["refus"]
    for faux in (False, "true", 1, None):
        assert _geste(net, jeton, CREER[0], {**CREER[1], "accord_usager": faux}, sait=sait)["isError"]
    assert "creee" in _dit(_geste(net, jeton, CREER[0], {**CREER[1], "accord_usager": True}, sait=sait))


def test_la_corbeille_exige_une_vraie_demande(net, jeton, permis, bac):  # noqa: F811
    f = _premiere(permis)
    args = {"id": f"fiche:{f.relative_to(permis.cerveau).as_posix()}"}
    for a in (args, {**args, "accord_usager": True}):
        r = _geste(net, jeton, "cerveau_mettre_corbeille", a, sait={})
        assert r["isError"] and "Mettre à la corbeille" in _dit(r)["refus"]
    r = _geste(net, jeton, "cerveau_mettre_corbeille", args, sait={}, reponse=OUI, sceau="x")
    assert r["isError"] and f.exists()


def test_l_ancienne_norme_marche_toujours(net, jeton, permis):  # noqa: F811
    def ancien(methode, params):
        return net.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": methode, "params": params},
                        headers={"Authorization": f"Bearer {jeton}", "MCP-Protocol-Version": "2025-11-25"}).json()["result"]
    i = ancien("initialize", {"protocolVersion": "2025-11-25", "capabilities": {"elicitation": {}}, "clientInfo": {"name": "x", "version": "1"}})
    assert i["protocolVersion"] == "2025-11-25" and "resultType" not in ancien("tools/list", {})
    assert "pose d'abord cette question" in _dit(ancien("tools/call", {"name": CREER[0], "arguments": CREER[1]}))["refus"]


# ------------------------------------------------------------------ ce qui n'est pas permis
def test_ferme_au_depart(net, jeton, permis):  # noqa: F811
    partage_ia.regler(permis, organiser=False)
    for outil, args in (CREER, ("cerveau_mettre_corbeille", {"id": "fiche:x"}), ("cerveau_deplacer_fiche", {"id": "fiche:x", "sujet": AUTRE})):
        r = _geste(net, jeton, outil, args, reponse=OUI, sceau="x")
        assert r["isError"] and "n'a pas permis" in _dit(r)["refus"]
    assert partage_ia.VIDE["organiser"] is False and partage_ia.VIDE["tout"] is False


@pytest.mark.parametrize("args", [{"nom": "x", "description": "assez longue pour passer"}, {"nom": "../../..", "description": "assez longue pour passer"}, {"nom": "Premiers soins", "description": "court"},
                                  {"nom": "é" * 60, "description": "assez longue pour passer"}, {"nom": "cuisine récettes", "description": "assez longue pour passer"}, {"nom": None, "description": ["a"]}])
def test_categories_refusees(net, jeton, permis, args):  # noqa: F811
    r = _geste(net, jeton, "cerveau_creer_categorie", args)
    assert r.get("isError") and len(Config.charger(permis.cerveau).categories) == len(permis.categories)


def test_une_categorie_cachee_n_est_pas_nommee(net, jeton, permis):  # noqa: F811
    partage_ia.regler(permis, categories=[SUJET], ecriture=[SUJET])
    r = _dit(_geste(net, jeton, "cerveau_creer_categorie", {"nom": "Camping plein air", "description": "assez longue pour passer"}))
    assert "existe déjà" in r["refus"] and AUTRE not in r["refus"]


def test_une_fiche_hors_partage_ne_bouge_pas(net, jeton, permis):  # noqa: F811
    f = _premiere(permis, AUTRE)
    ident = f"fiche:{f.relative_to(permis.cerveau).as_posix()}"
    partage_ia.regler(permis, categories=[SUJET, AUTRE], ecriture=[SUJET])
    for outil, args in (("cerveau_mettre_corbeille", {"id": ident}), ("cerveau_deplacer_fiche", {"id": ident, "sujet": SUJET}), ("cerveau_mettre_corbeille", {"id": "lobe:x:y.md"}),
                        ("cerveau_mettre_corbeille", {"id": f"fiche:{SUJET}/../{AUTRE}/{f.name}"}), ("cerveau_mettre_corbeille", {"id": None})):
        assert _geste(net, jeton, outil, args)["isError"]
    dedans = f"fiche:{_premiere(permis).relative_to(permis.cerveau).as_posix()}"
    for sujet in (AUTRE, "inconnu", "../x", "00_BOITE_DEPOT", ""):
        assert _geste(net, jeton, "cerveau_deplacer_fiche", {"id": dedans, "sujet": sujet})["isError"]
    assert f.exists()


def test_tout_partager_vaut_pour_les_sujets_a_venir(permis):
    partage_ia.regler(permis, tout=True)
    neuf = categories.creer(permis, "Astronomie", "étoiles et planètes")
    p = partage_ia.lire(permis)
    assert neuf in p["ecriture"] and set(p["categories"]) == set(permis.categories) and p["lobes"] == {}
    partage_ia.regler(permis, tout=False, categories=[SUJET], ecriture=[])
    assert partage_ia.lire(permis)["categories"] == [SUJET]


# ------------------------------------------------------------------ la norme de 2026-07-28
def test_la_nouvelle_norme(net, jeton):  # noqa: F811
    d = _envoyer(net, jeton, "server/discover").json()["result"]
    assert d["supportedVersions"][0] == V and "2025-11-25" in d["supportedVersions"] and d["resultType"] == "complete" and d["ttlMs"] > 0 and d["cacheScope"] == "private"
    o = _envoyer(net, jeton, "tools/list").json()["result"]
    assert [x["name"] for x in o["tools"]] == [x["name"] for x in mcp_local.OUTILS] and o["resultType"] == "complete" and "ttlMs" in o
    for methode in ("initialize", "ping", "subscriptions/listen", "inconnue"):
        r = _envoyer(net, jeton, methode)
        assert r.status_code == 404 and r.json()["error"]["code"] == -32601
    r = _envoyer(net, jeton, "tools/list", version="2099-01-01")
    assert r.status_code == 400 and r.json()["error"]["code"] == -32022 and V in r.json()["error"]["data"]["supported"]
    assert _envoyer(net, "x" * 43, "server/discover").status_code == 401


@pytest.mark.parametrize("entetes", [{"MCP-Protocol-Version": "2025-11-25"}, {"Mcp-Method": "tools/list"}, {"Mcp-Name": "cerveau_mettre_corbeille"}, {"Mcp-Name": "=?base64?***?="}, {"Mcp-Name": ""}])
def test_un_entete_qui_ment_est_refuse(net, jeton, entetes):  # noqa: F811
    r = _envoyer(net, jeton, "tools/call", {"name": "cerveau_partage", "arguments": {}}, entetes=entetes)
    assert r.status_code == 400 and r.json()["error"]["code"] == -32020
    code = "=?base64?" + base64.b64encode(b"cerveau_partage").decode() + "?="
    assert _envoyer(net, jeton, "tools/call", {"name": "cerveau_partage", "arguments": {}}, entetes={"Mcp-Name": code}).status_code == 200
    sans = net.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, headers={"Authorization": f"Bearer {jeton}", "MCP-Protocol-Version": V})
    assert sans.status_code == 400 and sans.json()["error"]["code"] == -32020


# ------------------------------------------------------------------ l'application ouverte voit ce qu'une IA a fait ailleurs
def test_l_application_ouverte_voit_la_nouvelle_categorie(permis):
    c = TestClient(creer_app(permis))
    autre = Config.charger(permis.cerveau)  # Claude Desktop : un autre programme, sa propre copie des réglages
    permis.data["general"]["region"] = "Ici"  # changé à l'écran, pas encore enregistré
    neuf = categories.creer(autre, "Astronomie", "étoiles et planètes")
    assert neuf in {s["nom"] for s in c.get("/api/partage_ia").json()["sujets"]}
    permis.sauver()
    fin = Config.charger(permis.cerveau)
    assert neuf in fin.categories and fin["general"]["region"] == "Ici"


def test_reglage_par_l_ecran(permis):
    c = TestClient(creer_app(permis))
    r = c.post("/api/partage_ia", json={"organiser": False, "tout": True}, headers={"X-S2B": "1"}).json()["choix"]
    assert r["organiser"] is False and r["tout"] is True and len(r["ecriture"]) == len(permis.categories)
    assert c.post("/api/partage_ia", json={"organiser": "oui"}, headers={"X-S2B": "1"}).status_code == 400
