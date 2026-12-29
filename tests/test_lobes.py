"""TASK-008 : lobes = autres cerveaux reliés SANS être déplacés ni modifiés (données synthétiques)."""
import os
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from reelcortex import lobes, serveur
from reelcortex.serveur import creer_app

from .aide_cerveau import cerveau_factice

H = {"X-S2B": "1"}


def _pdf(texte: str) -> bytes:
    """Petit PDF valide d'une page contenant `texte` (offsets de la table xref calculés)."""
    flux = f"BT /F1 12 Tf 72 720 Td ({texte}) Tj ET".encode()
    objets = [b"<< /Type /Catalog /Pages 2 0 R >>",
              b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
              b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
              b"/Resources << /Font << /F1 5 0 R >> >> >>",
              b"<< /Length " + str(len(flux)).encode() + b" >>\nstream\n" + flux + b"\nendstream",
              b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    sortie = b"%PDF-1.4\n"
    positions = []
    for i, o in enumerate(objets, 1):
        positions.append(len(sortie))
        sortie += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(sortie)
    sortie += f"xref\n0 {len(objets) + 1}\n0000000000 65535 f \n".encode()
    sortie += b"".join(f"{p:010d} 00000 n \n".encode() for p in positions)
    sortie += f"trailer\n<< /Size {len(objets) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return sortie


def _lobe_synthetique(racine: Path) -> Path:
    l = racine / "Dossier_Juridique"
    (l / "notes").mkdir(parents=True)
    (l / "notes" / "procedure.md").write_text('---\ntitre: "Procédure de mise en demeure"\n---\n'
                                               "Envoyer la mise en demeure par courrier recommandé. Le nœud du dossier.\n",
                                               encoding="utf-8")
    (l / "courriels").mkdir()
    (l / "courriels" / "avis.eml").write_bytes(
        b"From: avocat@example.com\nTo: client@example.com\nSubject: Avis d'audience\n"
        b"Content-Type: text/plain; charset=utf-8\n\nL'audience est fixee au tribunal administratif.\n")
    (l / "contrats").mkdir()
    with zipfile.ZipFile(l / "contrats" / "bail.docx", "w") as z:
        z.writestr("word/document.xml", "<w:document><w:body><w:p><w:t>Bail commercial de cinq ans</w:t></w:p>"
                                        "</w:body></w:document>")
    (l / "pieces").mkdir()
    (l / "pieces" / "jugement.pdf").write_bytes(_pdf("Jugement favorable rendu par la cour"))
    (l / "photos").mkdir()
    (l / "photos" / "scan.jpg").write_bytes(b"\xff\xd8\xff")
    (l / ".git").mkdir()
    (l / ".git" / "config").write_text("[core]", encoding="utf-8")
    (l / "node_modules").mkdir()
    (l / "node_modules" / "lisezmoi.md").write_text("ignoré", encoding="utf-8")
    (l / "programme.exe").write_bytes(b"MZ")
    return l


def _empreinte(d: Path) -> dict:
    return {p.relative_to(d).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns)
            for p in sorted(d.rglob("*"))}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    cerveau = tmp_path / "cerveau"
    cerveau.mkdir()
    cfg = cerveau_factice(cerveau, n=3)
    lobe = _lobe_synthetique(tmp_path)
    c = TestClient(creer_app(cfg))
    return c, cfg, lobe


def test_relier_indexer_chercher_sans_rien_modifier(client):
    c, cfg, dossier = client
    avant = _empreinte(dossier)
    assert c.post("/api/lobes", json={"chemin": str(dossier)}).status_code == 403  # CSRF
    lobe = c.post("/api/lobes", json={"chemin": str(dossier), "nom": "Juridique"}, headers=H).json()
    c.app.state.indexeur.attendre(20)
    info = c.get("/api/lobes").json()["lobes"][0]
    assert info["nom"] == "Juridique" and info["docs"] == 5 and info["etat"] == "fini"

    r = c.get("/api/chercher", params={"q": "jugement favorable"}).json()["lobes"]
    assert r and r[0]["chemin"] == "pieces/jugement.pdf"
    assert c.get("/api/chercher", params={"q": "noeud"}).json()["lobes"][0]["titre"] == "Procédure de mise en demeure"
    assert c.get("/api/chercher", params={"q": "bail commercial"}).json()["lobes"][0]["chemin"] == "contrats/bail.docx"
    assert c.get("/api/chercher", params={"q": "audience tribunal"}).json()["lobes"][0]["titre"] == "Avis d'audience"
    assert not c.get("/api/chercher", params={"q": "ignoré"}).json()["lobes"]  # node_modules non lu

    d = c.get(f"/api/lobes/{lobe['id']}/document", params={"chemin": "notes/procedure.md"}).json()
    assert "recommandé" in d["texte"] and d["ouvrable"] is True
    for mauvais in ("../cerveau/.s2b/config.toml", "programme.exe", ".git/config", "/etc/passwd"):
        assert c.get(f"/api/lobes/{lobe['id']}/document", params={"chemin": mauvais}).status_code == 404

    g = c.get("/api/graphe").json()["lobes"][0]
    assert g["docs"] == 5 and {x["nom"] for x in g["dossiers"]} >= {"notes", "pieces", "contrats"}
    assert _empreinte(dossier) == avant  # RIEN n'a été écrit, déplacé ni modifié dans le lobe
    assert (cfg.interne / "lobes" / f"{lobe['id']}.sqlite").exists()


def test_un_mot_en_commun_ne_suffit_pas(client):
    """TASK-123 : « pour », « avec », « un » faisaient sortir 50 documents sans rapport, avant les fiches un peu moins proches."""
    c, cfg, dossier = client
    c.post("/api/lobes", json={"chemin": str(dossier)}, headers=H)
    c.app.state.indexeur.attendre(20)
    cherche = lambda q: c.get("/api/chercher", params={"q": q}).json()["lobes"]  # noqa: E731
    assert cherche("un jugement pour nous avec une girafe") == []  # un seul mot utile commun
    exact = cherche("le jugement est favorable")
    assert exact and exact[0]["chemin"] == "pieces/jugement.pdf"
    partiel = cherche("jugement favorable demain")  # deux mots sur trois : montré, mais à part
    assert [(x["chemin"], x["moins"]) for x in partiel] == [("pieces/jugement.pdf", True)]
    assert "moins" not in cherche("jugement favorable")[0]


def test_ouvrir_et_montrer_seulement_des_documents(client, monkeypatch):
    c, cfg, dossier = client
    lobe = c.post("/api/lobes", json={"chemin": str(dossier)}, headers=H).json()
    c.app.state.indexeur.attendre(20)
    vus = []
    monkeypatch.setattr(serveur, "montrer_dans_explorateur", lambda f: vus.append(("montrer", f.name)))
    monkeypatch.setattr(serveur, "ouvrir_document", lambda f: vus.append(("ouvrir", f.name)))
    url = f"/api/lobes/{lobe['id']}"
    assert c.post(f"{url}/ouvrir", json={"chemin": "pieces/jugement.pdf"}, headers=H).status_code == 200
    assert c.post(f"{url}/montrer", json={"chemin": "contrats/bail.docx"}, headers=H).status_code == 200
    assert c.post(f"{url}/ouvrir", json={"chemin": "programme.exe"}, headers=H).status_code == 404
    assert c.post(f"{url}/ouvrir", json={"chemin": "../../etc/passwd"}, headers=H).status_code == 404
    assert vus == [("ouvrir", "jugement.pdf"), ("montrer", "bail.docx")]


def test_indexation_incrementale(client):
    c, cfg, dossier = client
    lobe = lobes.ajouter(cfg, str(dossier))
    assert lobes.indexer(cfg, lobe)["lus"] == 5
    assert lobes.indexer(cfg, lobe)["lus"] == 0  # rien de changé : rien relu
    f = dossier / "notes" / "procedure.md"
    f.write_text(f.read_text(encoding="utf-8") + "Ajout : délai de dix jours.\n", encoding="utf-8")
    os.utime(f, (f.stat().st_atime, f.stat().st_mtime + 5))
    assert lobes.indexer(cfg, lobe)["lus"] == 1
    (dossier / "photos" / "scan.jpg").unlink()  # dossier d'essai : l'usager a supprimé un fichier
    r = lobes.indexer(cfg, lobe)
    assert r["retires"] == 1 and r["total"] == 4
    assert lobes.chercher(cfg, "délai dix jours")[0]["chemin"] == "notes/procedure.md"


def test_garde_fous_et_retrait(client, tmp_path):
    c, cfg, dossier = client
    for mauvais in (str(cfg.cerveau), str(cfg.cerveau / "01_CUISINE_RECETTES"), "relatif", str(tmp_path / "absent")):
        assert c.post("/api/lobes", json={"chemin": mauvais}, headers=H).status_code == 400, mauvais
    lobe = c.post("/api/lobes", json={"chemin": str(dossier)}, headers=H).json()
    assert c.post("/api/lobes", json={"chemin": str(dossier / "notes")}, headers=H).status_code == 400  # recoupe
    c.app.state.indexeur.attendre(20)
    r = c.post(f"/api/lobes/{lobe['id']}/reglage", json={"ia_peut_lire": False}, headers=H).json()
    assert r["ia_peut_lire"] is False
    assert c.post(f"/api/lobes/{lobe['id']}/retirer", headers=H).json()["retire"] is True
    assert not (cfg.interne / "lobes" / f"{lobe['id']}.sqlite").exists()
    assert (dossier / "pieces" / "jugement.pdf").exists()  # le dossier lui-même n'est jamais touché
    assert c.get("/api/lobes").json()["lobes"] == []
    assert c.get("/api/lobes/zzzz/document", params={"chemin": "x"}).status_code == 404


def test_vue_d_un_seul_lobe(client):
    c, cfg, dossier = client
    lobe = c.post("/api/lobes", json={"chemin": str(dossier), "nom": "Juridique"}, headers=H).json()
    c.app.state.indexeur.attendre(20)
    g = c.get(f"/api/lobes/{lobe['id']}/graphe").json()
    assert g["lobe"]["nom"] == "Juridique" and g["total"] == 5 and len(g["neurones"]) == 5
    assert {r["nom"] for r in g["regions"]} == {"notes", "courriels", "contrats", "pieces", "photos"}
    assert all(n["categorie"] in {r["nom"] for r in g["regions"]} for n in g["neurones"])


def test_personnalisation_bornee(client):
    c, cfg, dossier = client
    assert c.post("/api/apparence", json={"couleur_accent": "#ff0000"}).status_code == 403
    a = c.post("/api/apparence", json={"couleur_accent": "#FF0000", "lueur_force": 99, "taille_neurones": 1.5,
                                       "palette": {"01_CUISINE_RECETTES": "#00ff00"}, "script": "alert(1)"},
               headers=H).json()
    assert a["couleur_accent"] == "#ff0000" and a["lueur_force"] == 2.5 and a["taille_neurones"] == 1.5
    assert "script" not in a and a["palette"] == {"01_CUISINE_RECETTES": "#00ff00"}
    a = c.post("/api/apparence", json={"palette": {}}, headers=H).json()
    assert a["palette"] == {} and a["couleur_accent"] == "#ff0000"  # le reste est gardé
    assert c.post("/api/apparence/defaut", headers=H).json()["couleur_accent"] == "#9b7bff"
    lobe = c.post("/api/lobes", json={"chemin": str(dossier)}, headers=H).json()
    c.app.state.indexeur.attendre(20)
    assert c.post(f"/api/lobes/{lobe['id']}/reglage", json={"couleur": "#123ABC"}, headers=H).json()["couleur"] == "#123abc"
    assert c.post(f"/api/lobes/{lobe['id']}/reglage", json={"couleur": "rouge"}, headers=H).status_code == 400


def test_arbre_complet_des_sous_dossiers(client):
    c, cfg, dossier = client
    profond = dossier / "Dossier_apres_cour" / "01_Jugement" / "annexes"
    profond.mkdir(parents=True)
    (profond / "annexe_a.md").write_text("# Annexe A\nPièce jointe.\n", encoding="utf-8")
    sons = dossier / "Dossier_apres_cour" / "audio_seulement"
    sons.mkdir()
    (sons / "appel.mp3").write_bytes(b"ID3")
    (dossier / "Dossier_apres_cour" / "vide").mkdir()
    (dossier / "Dossier_apres_cour" / "script.py").write_text("print('ne jamais ouvrir')", encoding="utf-8")
    lobe = c.post("/api/lobes", json={"chemin": str(dossier)}, headers=H).json()
    c.app.state.indexeur.attendre(20)
    g = c.get(f"/api/lobes/{lobe['id']}/graphe").json()
    par_chemin = {d["chemin"]: d for d in g["dossiers"]}
    assert {"Dossier_apres_cour", "Dossier_apres_cour/01_Jugement", "Dossier_apres_cour/01_Jugement/annexes",
            "Dossier_apres_cour/audio_seulement", "Dossier_apres_cour/vide"} <= set(par_chemin)
    assert par_chemin["Dossier_apres_cour/01_Jugement/annexes"]["parent"] == "d:Dossier_apres_cour/01_Jugement"
    assert par_chemin["Dossier_apres_cour"]["parent"] is None and par_chemin["Dossier_apres_cour"]["docs"] == 3
    annexe = next(n for n in g["neurones"] if n["id"].endswith("annexe_a.md"))
    assert annexe["parent"] == "d:Dossier_apres_cour/01_Jugement/annexes"
    assert annexe["categorie"] == "Dossier_apres_cour"
    docs = c.get(f"/api/lobes/{lobe['id']}/documents", params={"dossier": "Dossier_apres_cour"}).json()["documents"]
    assert {d["chemin"].rsplit("/", 1)[-1] for d in docs} == {"annexe_a.md", "appel.mp3", "script.py"}
    assert c.get("/api/chercher", params={"q": "jamais ouvrir"}).json()["lobes"]  # le code est cherchable…
    assert c.post(f"/api/lobes/{lobe['id']}/ouvrir", json={"chemin": "Dossier_apres_cour/script.py"},
                  headers=H).status_code == 403  # … mais ne s'ouvre jamais d'ici


def test_nouveautes_signalees_et_marquees_vues(client):
    c, cfg, dossier = client
    lobe = lobes.ajouter(cfg, str(dossier))
    r = lobes.indexer(cfg, lobe)  # première lecture = référence : aucune fausse nouveauté
    assert r["changements"]["ajoutes"] == 0 and not lobes.changements(cfg, lobe)
    (dossier / "notes" / "nouvelle.md").write_text("# Nouvelle note\n", encoding="utf-8")
    (dossier / "nouveau_dossier").mkdir()
    (dossier / "pieces" / "jugement.pdf").rename(dossier / "contrats" / "jugement.pdf")  # déplacé
    (dossier / "photos" / "scan.jpg").unlink()
    r = lobes.indexer(cfg, lobe)["changements"]
    assert r == {"ajoutes": 1, "modifies": 0, "supprimes": 1, "deplaces": 1, "dossiers": 1}
    genres = {(x["genre"], x["chemin"]) for x in lobes.changements(cfg, lobe)}
    assert ("ajoute", "notes/nouvelle.md") in genres and ("deplace", "contrats/jugement.pdf") in genres
    assert ("ajoute", "nouveau_dossier") in genres and ("supprime", "photos/scan.jpg") in genres
    g = c.get(f"/api/lobes/{lobe['id']}/graphe").json()
    assert g["nouveaux"] == 4
    assert next(d for d in g["dossiers"] if d["chemin"] == "notes")["nouveaux"] == 1
    assert next(n for n in g["neurones"] if n["id"] == "notes/nouvelle.md")["nouveaux"] == 1
    assert c.get("/api/graphe").json()["lobes"][0]["nouveaux"] == 4
    assert c.post(f"/api/lobes/{lobe['id']}/vu", json={"dossier": "notes"}, headers=H).json()["marques"] == 1
    assert len(c.get(f"/api/lobes/{lobe['id']}/changements", params={"non_vus": True}).json()["changements"]) == 3
    assert c.post(f"/api/lobes/{lobe['id']}/vu", headers=H).json()["marques"] == 3
    assert lobes.indexer(cfg, lobe)["changements"]["ajoutes"] == 0  # rien de neuf : rien signalé


def test_migration_sans_faux_badges(client):
    c, cfg, dossier = client
    lobe = lobes.ajouter(cfg, str(dossier))
    lobes.indexer(cfg, lobe)
    db = lobes._base(cfg, lobe["id"])
    db.execute("UPDATE meta SET valeur='1' WHERE cle='version'")  # index d'une ancienne version
    db.commit(); db.close()
    (dossier / "audio.mp3").write_bytes(b"ID3")  # type de fichier nouvellement lu
    assert lobes.indexer(cfg, lobe)["changements"]["ajoutes"] == 0
    (dossier / "vraiment_nouveau.md").write_text("x", encoding="utf-8")
    assert lobes.indexer(cfg, lobe)["changements"]["ajoutes"] == 1
