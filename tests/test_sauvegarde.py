"""TASK-103 : sauvegarde du cerveau dans un dossier de nuage (copie, chiffrement, restauration)."""
from __future__ import annotations

import json
import os
import sqlite3
import time

import pytest

from reelcortex import sauvegarde as s


def _cerveau(tmp_path):
    c = tmp_path / "Mon cerveau"
    (c / "01_CUISINE").mkdir(parents=True)
    (c / "01_CUISINE" / "pain.md").write_text("# Pain\n\nFarine, eau, sel.\n", encoding="utf-8")
    (c / "00_INDEX_GLOBAL.md").write_text("# Index\n", encoding="utf-8")
    (c / "01_CUISINE" / "photo.jpg").write_bytes(os.urandom(3000))
    (c / "01_CUISINE" / "clip.mp4").write_bytes(b"video" * 100)
    interne = c / ".s2b"
    (interne / "labo").mkdir(parents=True)
    (interne / "labo" / "gros.bin").write_bytes(b"x" * 100)
    (interne / "config.toml").write_text('[langue]\nfiches = "fr"\n', encoding="utf-8")
    db = sqlite3.connect(interne / "etat.sqlite")
    db.execute("CREATE TABLE elements (source TEXT)")
    db.execute("INSERT INTO elements VALUES ('https://exemple.test/v/1')")
    db.commit()
    db.close()
    (interne / "index.sqlite").write_bytes(b"index")
    return c


def _nuage(tmp_path):
    n = tmp_path / "OneDrive"
    n.mkdir()
    return n


def test_desactivee_par_defaut(tmp_path):
    c = _cerveau(tmp_path)
    d = s.reglages(c)
    assert d["actif"] is False and d["dossier"] == ""
    assert not s.a_faire(c)


def test_copie_claire_incrementale_sans_jamais_effacer(tmp_path):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    s.modifier(c, {"dossier": str(nuage), "actif": True})
    assert s.a_faire(c)
    b = s.sauvegarder(c)
    dest = s.destination(c)
    fiches = dest / "fiches"
    assert (fiches / "01_CUISINE" / "pain.md").read_text(encoding="utf-8").startswith("# Pain")
    assert (fiches / "01_CUISINE" / "photo.jpg").exists()
    assert not (fiches / "01_CUISINE" / "clip.mp4").exists()  # vidéos : seulement si demandé
    assert not (fiches / ".s2b" / "labo").exists() and not (fiches / ".s2b" / "index.sqlite").exists()
    assert (fiches / ".s2b" / "config.toml").exists()
    db = sqlite3.connect(fiches / ".s2b" / "etat.sqlite")  # copie cohérente de la base vivante
    assert db.execute("SELECT count(*) FROM elements").fetchone()[0] == 1
    db.close()
    assert (dest / "LISEZ-MOI.txt").exists() and b["copies"] >= 4
    assert not s.a_faire(c)

    b2 = s.sauvegarder(c)  # rien de changé : rien n'est recopié, même la base vivante (comparée par son contenu)
    assert b2["copies"] == 0 and b2["inchanges"] == b["copies"]

    (c / "01_CUISINE" / "pain.md").unlink()  # effacée du cerveau : rangée dans anciens/, jamais effacée
    b3 = s.sauvegarder(c)
    assert b3["retires"] == 1 and not (fiches / "01_CUISINE" / "pain.md").exists()
    assert list((dest / "anciens").rglob("pain.md"))


def test_videos_si_demande(tmp_path):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    s.modifier(c, {"dossier": str(nuage), "videos": True})
    s.sauvegarder(c)
    assert (s.destination(c) / "fiches" / "01_CUISINE" / "clip.mp4").exists()


def test_refuse_destination_dans_le_cerveau_ou_relative(tmp_path):
    c = _cerveau(tmp_path)
    with pytest.raises(ValueError):
        s.modifier(c, {"dossier": str(c / "01_CUISINE")})
    with pytest.raises(ValueError):
        s.modifier(c, {"dossier": "relatif"})
    with pytest.raises(ValueError):
        s.modifier(c, {"actif": True})  # sans dossier
    with pytest.raises(ValueError):
        s.modifier(c, {"frequence_h": 5})


def test_chiffree_illisible_et_restauree(tmp_path):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    with pytest.raises(ValueError):
        s.modifier(c, {"dossier": str(nuage), "chiffrer": True})  # pas encore de mot de passe
    with pytest.raises(ValueError):
        s.modifier(c, {"mot_de_passe": "court"})
    s.modifier(c, {"dossier": str(nuage), "mot_de_passe": "un bon mot de passe", "chiffrer": True})
    s.sauvegarder(c)
    dest = s.destination(c)
    assert dest.name.endswith("(chiffre)")
    tout = b"".join(f.read_bytes() for f in dest.rglob("*") if f.is_file())
    for secret in (b"Farine", b"pain.md", b"01_CUISINE", b"exemple.test"):  # ni contenu ni noms en clair
        assert secret not in tout
    # la clé n'est pas dans le cerveau ni dans la sauvegarde
    assert "un bon mot de passe" not in json.dumps(s.reglages(c))
    assert not (dest / "manifeste.json").exists()

    assert s.est_chiffree(nuage)  # trouvée depuis le dossier du nuage
    with pytest.raises(ValueError, match="incorrect"):
        s.restaurer(nuage, tmp_path / "neuf", "mauvais mot de passe")
    with pytest.raises(ValueError):
        s.restaurer(nuage, tmp_path / "neuf")
    r = s.restaurer(nuage, tmp_path / "neuf", "un bon mot de passe")
    assert r["chiffre"] and (tmp_path / "neuf" / "01_CUISINE" / "pain.md").read_text(encoding="utf-8").startswith("# Pain")
    assert (tmp_path / "neuf" / "01_CUISINE" / "photo.jpg").read_bytes() == (c / "01_CUISINE" / "photo.jpg").read_bytes()
    assert (tmp_path / "neuf" / ".s2b" / "etat.sqlite").exists()


def test_chiffree_incrementale_et_morceaux_trafiques(tmp_path):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    s.modifier(c, {"dossier": str(nuage), "mot_de_passe": "un bon mot de passe", "chiffrer": True})
    s.sauvegarder(c)
    b2 = s.sauvegarder(c)
    assert b2["copies"] == 0  # contenu identique, même pour la base vivante
    f = next((s.destination(c) / "donnees").iterdir())
    brut = bytearray(f.read_bytes())
    brut[-1] ^= 1
    f.write_bytes(bytes(brut))
    with pytest.raises(Exception):
        s.restaurer(nuage, tmp_path / "neuf", "un bon mot de passe")


def test_restaurer_seulement_dans_un_dossier_vide(tmp_path):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    s.modifier(c, {"dossier": str(nuage)})
    s.sauvegarder(c)
    with pytest.raises(ValueError, match="vide"):
        s.restaurer(nuage, c)
    (c / "02_VIDE").mkdir()
    s.sauvegarder(c)
    r = s.restaurer(s.destination(c), tmp_path / "copie")
    assert r["fichiers"] >= 4 and not r["chiffre"]
    assert (tmp_path / "copie" / "02_VIDE").is_dir()  # les dossiers vides reviennent aussi


def test_manifeste_trafique_ne_sort_pas_de_la_cible(tmp_path):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    s.modifier(c, {"dossier": str(nuage)})
    s.sauvegarder(c)
    dest = s.destination(c)
    m = json.loads((dest / "manifeste.json").read_text(encoding="utf-8"))
    m["fichiers"]["../../evade.txt"] = {"taille": 1, "mtime": 0}
    (dest / "manifeste.json").write_text(json.dumps(m), encoding="utf-8")
    with pytest.raises(ValueError):
        s.restaurer(dest, tmp_path / "x" / "cible")
    assert not (tmp_path / "evade.txt").exists()


def test_frequence(tmp_path):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    s.modifier(c, {"dossier": str(nuage), "actif": True, "frequence_h": 6})
    s.sauvegarder(c)
    assert not s.a_faire(c)
    assert s.a_faire(c, time.time() + 6 * 3600)


H = {"X-S2B": "1"}


def test_api(tmp_path):
    from fastapi.testclient import TestClient

    from reelcortex.config import Config
    from reelcortex.serveur import creer_app, preparer_cerveau

    c = tmp_path / "cerveau"
    c.mkdir()
    preparer_cerveau(c)
    (c / "note.md").write_text("# Note\n", encoding="utf-8")
    client = TestClient(creer_app(Config.charger(c)), headers=H)
    r = client.get("/api/sauvegarde").json()
    assert r["actif"] is False and r["frequences"] == [1, 6, 24, 168] and r["mot_de_passe"] is False
    nuage = c.parent / "Nuage"
    nuage.mkdir()
    assert client.post("/api/sauvegarde", json={"dossier": "relatif"}).status_code == 400
    r = client.post("/api/sauvegarde", json={"dossier": str(nuage), "actif": True}).json()
    assert r["actif"] and r["destination"].startswith(str(nuage))
    r = client.post("/api/sauvegarde/maintenant").json()
    assert r["bilan"]["fichiers"] >= 1 and r["derniere"]
    r = client.post("/api/sauvegarde/examiner", json={"source": str(nuage)}).json()
    assert r["chiffree"] is False
    cible = c.parent / "Restaure"
    r = client.post("/api/sauvegarde/restaurer", json={"source": str(nuage), "cible": str(cible)})
    assert r.status_code == 200 and r.json()["fichiers"] >= 1
    assert client.post("/api/sauvegarde/restaurer", json={"source": str(nuage), "cible": str(cible)}).status_code == 400


def test_claire_puis_chiffree_signalee_et_au_choix(tmp_path):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    s.modifier(c, {"dossier": str(nuage)})
    s.sauvegarder(c)
    s.modifier(c, {"mot_de_passe": "un bon mot de passe", "chiffrer": True})
    assert s.copie_claire_restante(c).endswith("Mon cerveau")  # signalée, jamais effacée
    s.sauvegarder(c)
    choix = s.lister(nuage)
    assert sorted(x["chiffree"] for x in choix) == [False, True]
    with pytest.raises(ValueError, match="Plusieurs"):
        s.trouver(nuage)
    chiffree = next(x["chemin"] for x in choix if x["chiffree"])
    assert s.restaurer(chiffree, tmp_path / "neuf", "un bon mot de passe")["chiffre"]


def test_lisez_moi_nomme_les_vrais_menus():
    """Le LISEZ-MOI de la sauvegarde mène au vrai onglet et au vrai bouton, en FR et en EN (signalé par OWNER)."""
    from pathlib import Path

    racine = Path(s.__file__).parent
    js = (racine / "web" / "atelier.js").read_text(encoding="utf-8")
    en = json.loads((racine / "langues" / "en.json").read_text(encoding="utf-8"))
    onglet = next(l for l in js.splitlines() if "sectionSauvegarde()" in l and "ONGLETS" in l)
    assert "_t('Essentiel')" in onglet
    for fr, nom in (("Essentiel", "Essentiel"), ("Sauvegarde dans le nuage", "Sauvegarde dans le nuage"),
                    ("Restaurer une sauvegarde…", "Restaurer une sauvegarde…")):
        assert f"_t('{fr}')" in js and nom in s.LISEZ_MOI
        assert en[fr] in s.LISEZ_MOI
    assert "Cerveaux" not in s.LISEZ_MOI and "Brains" not in s.LISEZ_MOI
