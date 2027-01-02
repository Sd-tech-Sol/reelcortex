"""TASK-108 : partage choisi avec les IA (connecteur MCP local). Rien n'est partagé par défaut."""
import io
import json
import time

import pytest
from fastapi.testclient import TestClient

from reelcortex import lobes, mcp_local, partage_ia
from reelcortex.config import Config
from reelcortex.serveur import creer_app, preparer_cerveau

H = {"X-S2B": "1"}


def _fiche(titre, mots, contenu="## Étapes\n1. Première étape assez longue.\n2. Deuxième étape."):
    return {"titre": titre, "resume": f"Une fiche d'essai sur {titre.lower()}.", "contenu_markdown": contenu,
            "mots_cles": mots}


BONNE = {"titre": "Gaspacho froid", "type": "recette", "resume": "Une soupe froide de légumes mixés.",
         "contenu_markdown": "## En bref\n\n- Portions : 4\n\n## Ingrédients\n\n- 1 kg de tomates\n- ≈ 30 ml d'huile\n\n## Étapes\n\n1. Mixer les légumes.\n2. Laisser au froid 2 h.",
         "mots_cles": ["gaspacho", "soupe", "froid", "légumes", "été"], "synonymes": ["cold soup"],
         "questions": ["comment faire un gaspacho", "quelle soupe servir froide", "que faire avec des tomates mûres"]}


@pytest.fixture
def cerveau(tmp_path):
    racine = tmp_path / "cerveau"
    racine.mkdir()
    cfg = preparer_cerveau(racine)
    cats = list(cfg.categories)
    assert len(cats) >= 2
    a, b = cats[0], cats[1]
    partage_ia.regler(cfg, categories=[a, b], ecriture=[a, b])
    partage_ia.ajouter_fiche(cfg, {"sujet": a, **_fiche("Sauce tomate rapide", ["tomate", "sauce"])}, "essai")
    partage_ia.ajouter_fiche(cfg, {"sujet": b, **_fiche("Noeud de tarp tomate", ["noeud", "tarp", "tomate"])}, "essai")
    partage_ia.regler(cfg, categories=[], ecriture=[])  # on repart de rien
    return Config.charger(racine), a, b


def test_rien_partage_par_defaut(tmp_path):
    racine = tmp_path / "c"
    racine.mkdir()
    cfg = preparer_cerveau(racine)
    assert partage_ia.lire(cfg) == partage_ia.VIDE
    assert partage_ia.chercher(cfg, "tomate") == []
    assert partage_ia.apercu(cfg)["sujets"] == []


def test_recherche_limitee_aux_sujets_partages(cerveau):
    cfg, a, b = cerveau
    assert partage_ia.chercher(cfg, "tomate") == []
    partage_ia.regler(cfg, categories=[a])
    res = partage_ia.chercher(cfg, "tomate")
    assert [r["sujet"] for r in res] == [a]
    with pytest.raises(partage_ia.Refus):
        partage_ia.lire_element(cfg, f"fiche:{b}/noeud-de-tarp-tomate.md")
    lu = partage_ia.lire_element(cfg, res[0]["id"])
    assert lu["titre"] == "Sauce tomate rapide" and "Première étape" in lu["contenu"]


def test_reglage_nettoye(cerveau):
    cfg, a, b = cerveau
    p = partage_ia.regler(cfg, categories=[a, "../secret", "inexistant"], ecriture=[a, b], lobes_partages={"zzz": ["*"]})
    assert p == {"categories": [a], "ecriture": [a], "lobes": {}, "modifier": False}  # écriture ⊆ lecture; lobe inconnu retiré


def test_chemins_hors_partage_refuses(cerveau):
    cfg, a, _ = cerveau
    partage_ia.regler(cfg, categories=[a])
    for ident in (f"fiche:{a}/../config.yaml", f"fiche:{a}/../../x.md", "fiche:/etc/passwd", f"fiche:{a}/inexistant.md",
                  "lobe:zzz:x.md", "rien"):
        with pytest.raises(partage_ia.Refus):
            partage_ia.lire_element(cfg, ident)


def test_ajout_respecte_le_modele_et_les_droits(cerveau):
    cfg, a, b = cerveau
    partage_ia.regler(cfg, categories=[a, b], ecriture=[a])
    with pytest.raises(partage_ia.Refus):  # lecture seulement
        partage_ia.ajouter_fiche(cfg, {"sujet": b, **_fiche("Autre chose", ["x"])}, "ia")
    with pytest.raises(partage_ia.Refus):  # résumé trop court
        partage_ia.ajouter_fiche(cfg, {"sujet": a, **_fiche("Titre ok", ["x"]), "resume": "court"}, "ia")
    with pytest.raises(partage_ia.Refus):  # pas de mots-clés
        partage_ia.ajouter_fiche(cfg, {"sujet": a, **_fiche("Titre ok", [])}, "ia")
    r = partage_ia.ajouter_fiche(cfg, {"sujet": a, **_fiche("Pain <script>alert(1)</script> maison", ["pain"]),
                                       "source": "javascript:alert(1)"}, "Claude")
    f = cfg.cerveau / r["id"].split(":", 1)[1]
    texte = f.read_text(encoding="utf-8")
    assert "<script>" not in texte and "ajoute_par: \"Claude\"" in texte and "ajoutée par" not in texte  # noté dans l'entête, invisible dans la fiche
    assert "javascript:" not in texte  # seule une source http(s) est gardée
    # jamais d'écrasement : un deuxième ajout du même titre donne un autre fichier
    r2 = partage_ia.ajouter_fiche(cfg, {"sujet": a, **_fiche("Pain alert(1) maison", ["pain"])}, "Claude")
    assert r2["id"] != r["id"] and f.read_text(encoding="utf-8") == texte
    assert any(x["id"] == r["id"] for x in partage_ia.chercher(cfg, "pain maison"))


def test_lobe_partage_par_dossier(cerveau, tmp_path):
    cfg, *_ = cerveau
    dossier = tmp_path / "notes"
    (dossier / "Recettes").mkdir(parents=True)
    (dossier / "Prive").mkdir()
    (dossier / "Recettes" / "gateau.md").write_text("# Gâteau aux carottes\nUn gâteau moelleux aux carottes.", encoding="utf-8")
    (dossier / "Prive" / "journal.md").write_text("# Journal\nMes carottes secrètes.", encoding="utf-8")
    lobe = lobes.ajouter(cfg, str(dossier), "Notes")
    lobes.indexer(cfg, lobes.trouver(cfg, lobe["id"]))
    assert partage_ia.chercher(cfg, "carottes") == []
    partage_ia.regler(cfg, lobes_partages={lobe["id"]: ["Recettes"]})
    res = partage_ia.chercher(cfg, "carottes")
    assert [r["titre"] for r in res] == ["Gâteau aux carottes"]
    with pytest.raises(partage_ia.Refus):
        partage_ia.lire_element(cfg, f"lobe:{lobe['id']}:Prive/journal.md")
    assert "moelleux" in partage_ia.lire_element(cfg, res[0]["id"])["contenu"]
    choix = partage_ia.choix_possibles(cfg)
    assert {d["nom"] for d in choix["lobes"][0]["dossiers"]} == {"Recettes", "Prive"}


# ------------------------------------------------------------------ serveur MCP (stdio, lignes JSON)
def _dialogue(cerveau_dir, messages):
    entree = io.StringIO("".join(json.dumps(m) + "\n" for m in messages))
    sortie = io.StringIO()
    mcp_local.servir(cerveau_dir, entree, sortie)
    return [json.loads(l) for l in sortie.getvalue().splitlines() if l.strip()]


def test_mcp_protocole(cerveau):
    cfg, a, b = cerveau
    partage_ia.regler(cfg, categories=[a], ecriture=[a])
    rep = _dialogue(cfg.cerveau, [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "clientInfo": {"name": "Claude Desktop"}, "capabilities": {}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "cerveau_chercher", "arguments": {"requete": "tomate"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "cerveau_lire", "arguments": {"id": f"fiche:{b}/noeud-de-tarp-tomate.md"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
         "params": {"name": "cerveau_ajouter_fiche", "arguments": {"sujet": a, **BONNE}}},
        {"jsonrpc": "2.0", "id": 6, "method": "inconnue"},
        {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "effacer_tout", "arguments": {}}},
    ])
    par_id = {r.get("id"): r for r in rep}
    assert 1 in par_id and None not in par_id  # aucune réponse à une notification
    assert par_id[1]["result"]["protocolVersion"] == "2025-06-18"
    assert par_id[1]["result"]["serverInfo"]["name"] == "reelcortex"
    noms = [t["name"] for t in par_id[2]["result"]["tools"]]
    assert noms == ["cerveau_partage", "cerveau_chercher", "cerveau_lire", "cerveau_ajouter_fiche", "cerveau_modifier_fiche"]
    trouve = par_id[3]["result"]["structuredContent"]["resultats"]
    assert [x["sujet"] for x in trouve] == [a]
    assert par_id[4]["result"]["isError"] is True
    assert par_id[5]["result"].get("isError") is not True
    f = cfg.cerveau / a / "gaspacho-froid.md"
    assert "ajoute_par: \"Claude Desktop\"" in f.read_text(encoding="utf-8")
    assert par_id[6]["error"]["code"] == -32601
    assert par_id[7]["result"]["isError"] is True  # outil inconnu : refus lisible, rien de fait


def test_mcp_ligne_illisible(cerveau):
    cfg, *_ = cerveau
    sortie = io.StringIO()
    mcp_local.servir(cfg.cerveau, io.StringIO("pas du json\n"), sortie)
    assert json.loads(sortie.getvalue())["error"]["code"] == -32700


def test_mcp_relit_le_reglage_a_chaque_appel(cerveau):
    """Décocher un sujet dans l'appli coupe l'accès tout de suite, sans redémarrer l'IA."""
    cfg, a, _ = cerveau
    partage_ia.regler(cfg, categories=[a])
    s = mcp_local.Serveur(cfg.cerveau)
    appel = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "cerveau_chercher", "arguments": {"requete": "tomate"}}}
    assert s.traiter(appel)["result"]["structuredContent"]["resultats"]
    partage_ia.regler(cfg, categories=[])
    assert not s.traiter(appel)["result"]["structuredContent"]["resultats"]


# ------------------------------------------------------------------ API de l'appli et branchement Claude Desktop
def test_api_partage(cerveau):
    cfg, a, b = cerveau
    c = TestClient(creer_app(cfg))
    d = c.get("/api/partage_ia").json()
    assert d["choix"] == partage_ia.VIDE and {s["nom"] for s in d["sujets"]} >= {a, b}
    assert "mcp" in d["claude_code"]
    assert c.post("/api/partage_ia", json={"categories": [a]}).status_code == 403  # sans en-tête anti-CSRF
    r = c.post("/api/partage_ia", json={"categories": [a], "ecriture": [a, b]}, headers=H)
    assert r.json()["choix"] == {"categories": [a], "ecriture": [a], "lobes": {}, "modifier": False}
    assert c.post("/api/partage_ia", json={"categories": "tout"}, headers=H).status_code == 400


def test_brancher_claude_desktop_garde_le_reste(cerveau, tmp_path, monkeypatch):
    cfg, *_ = cerveau
    dossier = tmp_path / "Claude"
    dossier.mkdir()
    f = dossier / "claude_desktop_config.json"
    f.write_text(json.dumps({"mcpServers": {"autre": {"command": "x"}}, "preferences": {"a": 1}}), encoding="utf-8")
    monkeypatch.setattr(partage_ia, "configs_claude_desktop", lambda: [f])
    r = partage_ia.brancher_claude_desktop(cfg)
    d = json.loads(f.read_text(encoding="utf-8"))
    assert d["preferences"] == {"a": 1} and d["mcpServers"]["autre"] == {"command": "x"}
    assert d["mcpServers"]["reelcortex"]["args"][-1] == "mcp" and r["branche"] is True
    assert (dossier / "claude_desktop_config.avant-reelcortex.json").exists()
    partage_ia.brancher_claude_desktop(cfg, retirer=True)
    d = json.loads(f.read_text(encoding="utf-8"))
    assert "reelcortex" not in d["mcpServers"] and d["mcpServers"]["autre"] == {"command": "x"}
    f.write_text("{ cassé", encoding="utf-8")
    with pytest.raises(partage_ia.Refus):
        partage_ia.brancher_claude_desktop(cfg)
    assert f.read_text(encoding="utf-8") == "{ cassé"  # jamais d'écriture par-dessus un fichier illisible
