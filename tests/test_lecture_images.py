"""TASK-111 : texte des photos, captures et PDF numérisés d'un lobe. Images fabriquées ici, rien de réel, aucun réseau."""
import socket
import threading

import pytest
from PIL import Image, ImageDraw, ImageFont

from reelcortex import lecture_images, lobes, partage_ia
from reelcortex.config import Config
from reelcortex.serveur import preparer_cerveau

LIGNES = ["Ordonnance du tribunal", "Audience du 3 mars 2031", "Garde partagée : une semaine sur deux"]


def dessiner(lignes, largeur=1100, taille=34, fond="white", encre="black"):
    im = Image.new("RGB", (largeur, 60 + int(len(lignes) * taille * 2.2)), fond)
    d, police = ImageDraw.Draw(im), ImageFont.load_default(taille)
    for i, l in enumerate(lignes):
        d.text((40, 30 + i * taille * 2.2), l, font=police, fill=encre)
    return im


@pytest.fixture
def lobe(tmp_path):
    racine = tmp_path / "cerveau"
    racine.mkdir()
    cfg = preparer_cerveau(racine)
    d = tmp_path / "papiers"
    (d / "Archive").mkdir(parents=True)
    im = dessiner(LIGNES)
    im.save(d / "photo_001.png")
    (d / "Archive" / "photo_001 (copie).png").write_bytes((d / "photo_001.png").read_bytes())
    im.save(d / "numerise.pdf", resolution=150)
    Image.new("RGB", (400, 300), (90, 140, 200)).save(d / "ciel.jpg")
    (d / "abimee.png").write_bytes(b"pas une image")
    (d / "note.md").write_text("# Note\nRien à voir.", encoding="utf-8")
    l = lobes.ajouter(cfg, str(d), "Papiers")
    lobes.indexer(cfg, l)
    return cfg, l, d


def faux_lecteur(monkeypatch, texte="texte lu ici"):
    appels = []

    def lire(f, arret=lambda: False, pages=None):
        appels.append(f.name)
        return texte
    monkeypatch.setattr(lecture_images, "lire_fichier", lire)
    return appels


def test_lecture_reelle_sans_reseau(lobe, monkeypatch):
    """Le vrai moteur, avec les modèles du paquet : image et PDF numérisé deviennent cherchables, sans connexion."""
    cfg, l, _ = lobe
    lecture_images.liberer()

    def interdit(*a, **k):
        raise AssertionError("aucune connexion permise")
    monkeypatch.setattr(socket.socket, "connect", interdit)
    monkeypatch.setattr(socket, "create_connection", interdit)
    assert lobes.chercher(cfg, "audience mars 2031") == []
    r = lecture_images.passe(cfg, l)
    assert r == {"lus": 5, "avec_texte": 3, "copies": 1, "illisibles": 1, "complet": True}
    trouves = {x["chemin"] for x in lobes.chercher(cfg, "ordonnance audience mars 2031 garde")}
    assert {"photo_001.png", "numerise.pdf"} <= trouves
    texte = lobes.document(cfg, l, "numerise.pdf")["texte"]
    assert "[Page 1, texte lu dans l'image]" in texte and "3 mars 2031" in texte
    assert lecture_images.avancement(cfg, l) == {"lus": 5, "avec_texte": 3, "reste": 0}
    assert lecture_images.passe(cfg, l)["lus"] == 0  # rien n'est relu


def test_ordre_copies_et_reprise(lobe, monkeypatch):
    cfg, l, _ = lobe
    appels = faux_lecteur(monkeypatch)
    n = [0]

    def arret():
        n[0] += 1
        return n[0] > 2
    r = lecture_images.passe(cfg, l, arret)
    assert r["complet"] is False and r["lus"] == 2 and appels[0] == "numerise.pdf"  # un PDF d'abord
    r = lecture_images.passe(cfg, l)
    assert r["complet"] and r["lus"] == 3 and len(appels) == len(set(appels)) == 4  # la copie n'est pas relue
    assert "photo_001 (copie).png" not in appels  # archive : après, et déjà connue


def test_document_modifie_ou_efface(lobe, monkeypatch):
    cfg, l, d = lobe
    faux_lecteur(monkeypatch, "ancien contenu zébulon")
    lecture_images.passe(cfg, l)
    assert lobes.chercher(cfg, "zébulon")
    dessiner(["autre"]).save(d / "photo_001.png")
    lobes.indexer(cfg, l)
    faux_lecteur(monkeypatch, "nouveau contenu")
    assert lecture_images.passe(cfg, l)["lus"] == 1
    assert "photo_001.png" not in {x["chemin"] for x in lobes.chercher(cfg, "zébulon")}
    for f in list(d.rglob("*.*")):
        if f.suffix != ".md":
            f.unlink()
    lobes.indexer(cfg, l)
    db = lobes._base(cfg, l["id"])
    assert db.execute("SELECT COUNT(*) FROM lus_images").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM textes_images").fetchone()[0] == 0  # aucun reste d'un document effacé
    db.close()


def test_lobe_delie_pendant_la_lecture(lobe, monkeypatch):
    cfg, l, _ = lobe

    def lire(f, arret=lambda: False, pages=None):
        lobes.retirer(cfg, l["id"])
        return "x"
    monkeypatch.setattr(lecture_images, "lire_fichier", lire)
    assert lecture_images.passe(cfg, l)["complet"] is False
    assert not lobes._fichier_index(cfg, l["id"]).exists()  # l'index n'est pas recréé


def test_partage_et_avis(lobe, monkeypatch):
    cfg, l, _ = lobe
    faux_lecteur(monkeypatch, "montant de 1 250 dollars")
    lecture_images.passe(cfg, l)
    assert partage_ia.chercher(cfg, "montant dollars") == []  # rien de partagé : le texte lu non plus
    partage_ia.regler(cfg, lobes_partages={l["id"]: ["*"]})
    r = partage_ia.chercher(cfg, "montant dollars")
    assert r and "montant" in r[0]["extrait"]
    lu = partage_ia.lire_element(cfg, r[0]["id"])
    assert "erreurs" in lu["lu_dans_une_image"]
    assert "lu_dans_une_image" not in partage_ia.lire_element(cfg, f"lobe:{l['id']}:note.md")


def test_indexeur_cede_la_place_et_reglage(lobe, monkeypatch):
    cfg, l, _ = lobe
    evenements = []
    ix = lobes.Indexeur(lambda: cfg, lambda g, **k: evenements.append(k.get("etape")))
    commence, continuer = threading.Event(), threading.Event()

    def lire(f, arret=lambda: False, pages=None):
        commence.set()
        continuer.wait(10)
        return "y"
    monkeypatch.setattr(lecture_images, "lire_fichier", lire)
    ix.demander()
    assert commence.wait(20) and ix.lecture["id"] == l["id"] and ix.en_cours == {}
    ix.demander()  # du nouveau pendant la lecture : accepté tout de suite
    continuer.set()
    ix.attendre(30)
    assert evenements.count("fin") == 2 and ix.lecture == {}
    assert lecture_images.avancement(cfg, l)["reste"] == 0
    cfg.data["lobes"]["lire_images"] = False
    monkeypatch.setattr(lecture_images, "passe", lambda *a, **k: pytest.fail("réglage fermé"))
    ix.demander()
    ix.attendre(30)


def test_longue_capture_par_bandes():
    lignes = [f"Message numero {100 + i}" for i in range(60)]
    im = dessiner(lignes, largeur=700, taille=26)
    assert len(lecture_images._bandes(*im.size)) > 1
    lu = lecture_images.lire_image(im)
    trouves = sum(str(100 + i) in lu for i in range(60))
    assert trouves >= 58 and len(lu.splitlines()) <= 64  # presque tout, sans lignes en double


def test_pdf_avec_du_texte_n_est_pas_relu(tmp_path, monkeypatch):
    monkeypatch.setattr(lecture_images, "lire_image", lambda im: pytest.fail("page déjà lisible"))
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(400, 400)  # page blanche : ni texte ni image
    pdf.save(str(tmp_path / "vide.pdf"))
    assert lecture_images.lire_fichier(tmp_path / "vide.pdf") == ""


def test_config_par_defaut(tmp_path):
    (tmp_path / "c").mkdir()
    preparer_cerveau(tmp_path / "c")
    assert Config.charger(tmp_path / "c").data["lobes"]["lire_images"] is True


def test_gros_pdf_interrompu_sans_cesse_finit(tmp_path, monkeypatch):
    """L'indexeur demande la place toutes les deux minutes : un PDF plus long que ça doit avancer quand même."""
    racine = tmp_path / "cerveau"
    racine.mkdir()
    cfg = preparer_cerveau(racine)
    d = tmp_path / "gros"
    d.mkdir()
    feuilles = [Image.new("RGB", (200, 200), (i * 9, 90, 90)) for i in range(12)]
    feuilles[0].save(d / "gros.pdf", save_all=True, append_images=feuilles[1:])
    l = lobes.ajouter(cfg, str(d), "Gros")
    lobes.indexer(cfg, l)
    lues = []

    def lire(im):
        lues.append(1)
        return f"feuille{len(lues)}"
    monkeypatch.setattr(lecture_images, "lire_image", lire)
    for essai in range(40):
        presse = iter([False])  # la place est demandée dès que la lecture du document commence
        r = lecture_images.passe(cfg, l, lambda: next(presse, True))
        if r["lus"]:
            break
    assert r["lus"] == 1 and len(lues) == 12 and essai == 11  # une page au moins par essai, aucune relue
    texte = lobes.document(cfg, l, "gros.pdf")["texte"]
    assert [f"[Page {i}," in texte for i in range(1, 13)] == [True] * 12 and "feuille12" in texte
    db = lobes._base(cfg, l["id"])
    assert db.execute("SELECT COUNT(*) FROM textes_images").fetchone()[0] == 1  # les pages gardées sont rangées
    db.close()
