"""TASK-086 : documents (PDF, Word) et contenus longs (documentaires, cours) lus au complet, partie par partie.
Données synthétiques seulement; le moteur IA est le moteur factice ou un faux qui note ce qu'il reçoit."""
import io
import json
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from reelcortex import consigne, documents, fiches, longs, pipeline
from reelcortex.moteurs import Factice
from reelcortex.recherche import Index
from reelcortex.telechargement import Video
from reelcortex.transcription import Transcription


def _pdf(chemin: Path, pages: list[str], image_page: int | None = None) -> Path:
    """Un vrai petit PDF, écrit à la main : une police standard, une page par texte, une photo JPEG en option."""
    objets: list[bytes] = []

    def ajouter(contenu: bytes) -> int:
        objets.append(contenu); return len(objets)

    police = ajouter(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    photo = None
    if image_page is not None:
        tampon = io.BytesIO(); Image.new("RGB", (320, 200), (200, 120, 40)).save(tampon, "JPEG")
        jpg = tampon.getvalue()
        photo = ajouter(b"<< /Type /XObject /Subtype /Image /Width 320 /Height 200 /ColorSpace /DeviceRGB "
                        b"/BitsPerComponent 8 /Filter /DCTDecode /Length " + str(len(jpg)).encode() + b" >>\nstream\n"
                        + jpg + b"\nendstream")
    parent_index = len(objets) + 1 + 2 * len(pages)
    kids = []
    for n, texte in enumerate(pages, 1):
        lignes = b"BT /F1 11 Tf 40 780 Td 14 TL " + b" ".join(
            b"(" + l.encode("latin-1").replace(b"(", b"\\(").replace(b")", b"\\)") + b") '" for l in texte.split("\n")) + b" ET"
        if photo and n == image_page:
            lignes += b" q 320 0 0 200 40 300 cm /Im1 Do Q"
        flux = ajouter(b"<< /Length " + str(len(lignes)).encode() + b" >>\nstream\n" + lignes + b"\nendstream")
        res = b"/Font << /F1 %d 0 R >>" % police + (b" /XObject << /Im1 %d 0 R >>" % photo if photo and n == image_page else b"")
        kids.append(ajouter(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 595 842] /Resources << %s >> /Contents %d 0 R >>"
                            % (parent_index, res, flux)))
    assert ajouter(b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % k for k in kids) + b"] /Count %d >>" % len(kids)) == parent_index
    catalogue = ajouter(b"<< /Type /Catalog /Pages %d 0 R >>" % parent_index)
    info = ajouter(b"<< /Title (Guide du randonneur) /Author (Club fictif) >>")
    sortie = io.BytesIO(); sortie.write(b"%PDF-1.4\n")
    positions = []
    for i, o in enumerate(objets, 1):
        positions.append(sortie.tell()); sortie.write(b"%d 0 obj\n" % i + o + b"\nendobj\n")
    xref = sortie.tell()
    sortie.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objets) + 1))
    for p in positions:
        sortie.write(b"%010d 00000 n \n" % p)
    sortie.write(b"trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objets) + 1, catalogue, info, xref))
    chemin.write_bytes(sortie.getvalue())
    return chemin


def test_pdf_lu_page_par_page_avec_ses_images(tmp_path):
    f = _pdf(tmp_path / "guide.pdf", ["Chapitre un\nLe noeud de chaise tient bien.", "Chapitre deux\nFaire un feu sans fumee."], 2)
    video, texte, imgs = documents.lire(f, tmp_path / "travail")
    assert video.titre == "Guide du randonneur" and video.auteur == "Club fictif" and video.extra == {"document": True, "pages": 2}
    assert "[p. 1]" in texte.horodatee() and "[p. 2]" in texte.horodatee() and "feu" in texte.horodatee()
    assert len(imgs) == 1 and imgs[0].page == 2 and imgs[0].chemin.exists()


def test_word_lu_par_blocs(tmp_path):
    f = tmp_path / "notes.docx"
    corps = "".join(f"<w:p><w:r><w:t>Paragraphe {i} sur la taille des arbres fruitiers.</w:t></w:r></w:p>" for i in range(200))
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("word/document.xml", f'<w:document xmlns:w="w"><w:body>{corps}</w:body></w:document>')
    video, texte, imgs = documents.lire(f, tmp_path / "t")
    assert video.extra["pages"] >= 2 and "Paragraphe 199" in texte.texte and not imgs


def test_long_contenu_lu_au_complet_par_parties():
    lignes = [f"[{i // 60}:{i % 60:02d}] Phrase importante numéro {i} sur les volcans." for i in range(0, 7200, 4)]
    vus = []

    class Lecteur:
        def analyser(self, dossier, texte, images):
            vus.append(texte)
            return {"titre_partie": "Volcans", "notes": "- point"}

    notes = longs.lire_par_parties(Lecteur(), Path("."), lignes, genre="vidéo", titre="Documentaire", langue="français",
                                   repere="[mm:ss]")
    assert 2 <= len(vus) <= longs.MAX_PARTIES
    tout = "\n".join(vus)
    assert all(l in tout for l in (lignes[0], lignes[len(lignes) // 2], lignes[-1]))  # rien n'est laissé de côté
    assert notes.count("### ") == len(vus) and "0:00" in notes and "1:59:56" not in notes


def test_consigne_dit_d_ou_vient_la_fiche_et_lit_les_notes():
    v = Video(chemin=Path("x.mp4"), titre="Documentaire", duree=5400, url="https://www.youtube.com/watch?v=x")
    texte = consigne.construire(v, Transcription(segments=[(0, 1, "bonjour")]), [], {"01_A": "a"}, "français", 8,
                                lecture="### Partie 1 sur 3\n- les volcans")
    assert "vidéo longue" in texte and "1 h 30 min" in texte and "- les volcans" in texte and "partie par partie" in texte
    doc = Video(chemin=Path("g.pdf"), titre="Guide", url="/chemin/prive/g.pdf", extra={"document": True, "pages": 12})
    texte = consigne.construire(doc, documents.TexteDocument(segments=[(1, 1, "texte")]), [], {"01_A": "a"}, "français", 8)
    assert "un document (PDF)" in texte and "12 pages" in texte and "[p. 1] texte" in texte
    assert "/chemin/prive" not in texte  # seul le nom du fichier est donné à l'IA


@pytest.fixture
def cerveau(tmp_path, monkeypatch):
    from reelcortex.serveur import preparer_cerveau

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    racine = tmp_path / "cerveau"
    racine.mkdir()
    return preparer_cerveau(racine)


def test_un_pdf_devient_une_fiche_legere(cerveau):
    depot = cerveau.cerveau / "00_BOITE_DEPOT" / "02_VIDEOS_DEPOSEES_ICI"
    depot.mkdir(parents=True, exist_ok=True)
    pages = ["Page %d\n" % n + "\n".join(f"Conseil {n}.{i} pour bien marcher en montagne." for i in range(40)) for n in range(1, 13)]
    f = _pdf(depot / "guide-montagne.pdf", pages, 3)
    assert str(f.resolve()) in [str(x.resolve()) for x in depot.iterdir()]
    messages = []
    fiche = pipeline.traiter_un(str(f.resolve()), cerveau, Factice(), Index(cerveau.interne / "index.sqlite"),
                                progres=lambda e, m: messages.append(m))
    md = fiche.read_text(encoding="utf-8")
    entete = fiches.lire_entete(fiche)[0]
    assert entete["pages"] == 12 and entete["source"] == "guide-montagne.pdf"
    assert "guide-montagne.pdf" in md and "12 pages" in md and "Transcription" not in md  # le document n'est pas recopié
    assert any("partie" in m for m in messages)  # assez long pour être lu par parties
    assert not f.exists()  # rangé avec les vidéos traitées, rien n'est supprimé
    from reelcortex import structure
    assert (cerveau.cerveau / structure.VIDEOS_TRAITEES / "guide-montagne.pdf").exists()


def test_plus_d_images_pour_une_longue_video():
    assert longs.images_pour(60, 16) == 16 and longs.images_pour(3600, 16) == 20 and longs.images_pour(4 * 3600, 16) == 32


def test_les_chiffres_du_readme_sont_ceux_du_code():
    from reelcortex import config, telechargement
    racine = Path(__file__).resolve().parents[1]
    assert telechargement.LONGUE == 20 * 60 and longs.images_pour(10 ** 6, 16) == 32
    assert documents.EXTENSIONS_DOCUMENT == {".pdf", ".docx", ".odt"}
    assert config.DEFAUTS["images"]["max_fiche"] + 4 == 12 and "+ (4 if doc or (video.duree or 0) > 20 * 60 else 0)" in \
        (racine / "reelcortex" / "pipeline.py").read_text(encoding="utf-8")
    assert {".avi", ".mkv", ".mov", ".webm", ".wmv"} <= telechargement.EXTENSIONS_VIDEO
    for nom, mots in (("README.md", ("480p", "20 minutes", "up to 32", "12 for a long video", "PDF", "Obsidian")),
                      ("README.fr.md", ("480p", "20 minutes", "jusqu'à 32", "12 pour une vidéo", "PDF", "Obsidian"))):
        texte = (racine / nom).read_text(encoding="utf-8")
        assert all(m in texte for m in mots), nom
