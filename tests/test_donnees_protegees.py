"""TASK-133 (révision de Codex, passes B et D) : une panne, un doublon de nom ou deux programmes ne font rien perdre."""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

import pytest
from PIL import Image

from reelcortex import categories, doublons, ecriture, fiches, partage_ia, pipeline, serveur, sous_categories, structure, synchro
from reelcortex.config import Config
from reelcortex.etat import Etat
from reelcortex.images import ImageCle
from reelcortex.moteurs import ErreurMoteur, Factice
from reelcortex.recherche import Index, fiches_du_cerveau
from reelcortex.telechargement import Video
from reelcortex.transcription import Transcription

from .aide_cerveau import cerveau_factice

MUET = {"progres": lambda e, t: None}


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setenv("S2B_DOSSIER_REGLAGES", str(tmp_path / "_cfg"))
    racine = tmp_path / "cerveau"
    racine.mkdir()
    c = serveur.preparer_cerveau(racine)

    def fausses_images(video, dossier, duree, n):
        f = dossier / "img_00.jpg"
        Image.new("RGB", (64, 36), (40, 90, 160)).save(f)
        return [ImageCle(chemin=f, seconde=0.0)]
    monkeypatch.setattr(pipeline, "video_locale", lambda ch: Video(chemin=Path(ch), titre=Path(ch).stem, duree=6))
    monkeypatch.setattr(pipeline.images, "extraire", fausses_images)
    monkeypatch.setattr(pipeline.transcription, "transcrire", lambda v, c: Transcription(texte=f"voix de {Path(v).read_bytes()!r}"))
    return c


def _depot(cfg, nom, contenu):
    f = cfg.cerveau / structure.DEPOT_VIDEOS / nom
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(contenu)
    return f


def _index(cfg):
    return Index(cfg.interne / "index.sqlite")


def _panne(*a, **k):
    raise OSError(28, "disque plein")


# ------------------------------------------------------------------ écrire (B01, B02, B13, D02)
def test_remplacer_garde_l_ancien_si_le_disque_est_plein(tmp_path, monkeypatch):
    f = tmp_path / "a.md"
    f.write_text("original", encoding="utf-8")
    for nom in ("fsync", "replace"):
        with monkeypatch.context() as m:
            m.setattr(os, nom, _panne)
            with pytest.raises(OSError):
                ecriture.remplacer(f, "nouveau")
        assert f.read_text(encoding="utf-8") == "original" and [x.name for x in tmp_path.iterdir()] == ["a.md"]


@pytest.mark.parametrize("liens_physiques", [True, False])
def test_vingt_ajouts_du_meme_nom_donnent_vingt_fichiers(tmp_path, monkeypatch, liens_physiques):
    if not liens_physiques:  # clé USB : pas de liens physiques
        monkeypatch.setattr(os, "link", _panne)
    depart, pris = threading.Barrier(20), []

    def un(i):
        depart.wait()
        pris.append(next(n for n in ecriture.noms("pain", ".md") if ecriture.creer_si_libre(tmp_path / n, f"contenu {i}")))
    fils = [threading.Thread(target=un, args=(i,)) for i in range(20)]
    [x.start() for x in fils]
    [x.join() for x in fils]
    assert len(set(pris)) == 20 and {f.read_text(encoding="utf-8") for f in tmp_path.iterdir()} == {f"contenu {i}" for i in range(20)}


def _ecrire(cfg, tmp_path, corps, n):
    img = tmp_path / f"i{n}.jpg"
    Image.new("RGB", (64, 36), (n * 9 % 255, 90, 160)).save(img)
    return fiches.ecrire(cfg.cerveau, {"titre": "Pain de bananes", "categorie": list(cfg.categories)[0], "contenu_markdown": corps,
                                       "images": [{"fichier": "i.jpg"}]}, Video(chemin=img, titre="x"), Transcription(texte=""),
                         [type("I", (), {"nom": "i.jpg", "chemin": img})()], cfg.categories, cfg["images"], "https://exemple.test/v")


def test_deux_fiches_du_meme_titre_et_leurs_images(cfg, tmp_path):
    depart, faites = threading.Barrier(8), []

    def un(i):
        depart.wait()
        faites.append((i, _ecrire(cfg, tmp_path, f"recette numéro {i} {{{{i.jpg}}}}", i)))
    fils = [threading.Thread(target=un, args=(i,)) for i in range(8)]
    [x.start() for x in fils]
    [x.join() for x in fils]
    assert len({f for _, f in faites}) == 8
    for i, f in faites:
        texte = f.read_text(encoding="utf-8")
        assert f"recette numéro {i} " in texte and f"img/{f.stem}/01.webp" in texte and "\x00" not in texte
        assert (f.parent / "img" / f.stem / "01.webp").is_file()
    assert not [x for x in (faites[0][1].parent / "img").iterdir() if x.name.startswith(".")]


def test_une_creation_ratee_ne_laisse_aucune_fiche_tronquee(cfg, tmp_path, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(os, "fsync", _panne)
        with pytest.raises(OSError):
            _ecrire(cfg, tmp_path, "x", 1)
    assert list(fiches_du_cerveau(cfg.cerveau)) == []
    assert _ecrire(cfg, tmp_path, "x", 2).name == "pain-de-bananes.md"


def test_deux_ajouts_de_l_ia_du_meme_titre(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1)
    sujet = "02_CAMPING_PLEIN_AIR"
    partage_ia.regler(cfg, categories=[sujet], ecriture=[sujet])
    champs = {"titre": "Pain de bananes", "sujet": sujet, "resume": "Une recette simple et moelleuse, prête en une heure environ.",
              "mots_cles": ["pain", "banane", "recette", "four", "dessert"], "questions": ["Comment faire ?", "Combien de temps ?", "Quel four ?"]}
    a = partage_ia.ajouter_fiche(cfg, {**champs, "contenu_markdown": "Première version. " * 20}, "IA")
    b = partage_ia.ajouter_fiche(cfg, {**champs, "contenu_markdown": "Deuxième version. " * 20}, "IA")
    assert a["id"] != b["id"]


# ------------------------------------------------------------------ rangement en sous-catégories (B02)
def _a_ranger(tmp_path):
    cfg = cerveau_factice(tmp_path, n=6)
    cat = next(iter(fiches_du_cerveau(cfg.cerveau))).parent.name
    rels = [f.relative_to(cfg.cerveau).as_posix() for f in fiches_du_cerveau(cfg.cerveau) if f.parent.name == cat]
    for r in rels:
        sous_categories.etiqueter(cfg.cerveau / r, "Avant")
    ecriture.remplacer(sous_categories._fichier_prop(cfg, cat), json.dumps({"noms": ["Après"], "fiches": {r: "Après" for r in rels}}))
    return cfg, cat, rels


def test_rangement_interrompu_a_chaque_ecriture_puis_defait(tmp_path, monkeypatch):
    vrai, essais = os.replace, 0
    for panne in range(1, 40):
        cfg, cat, rels = _a_ranger(tmp_path / str(panne))
        avant, compte = {r: (cfg.cerveau / r).read_text(encoding="utf-8") for r in rels}, [0]

        def piege(a, b):
            compte[0] += 1
            if compte[0] == panne:
                raise OSError(28, "disque plein")
            vrai(a, b)
        with monkeypatch.context() as m:
            m.setattr(os, "replace", piege)
            try:
                sous_categories.appliquer(cfg, cat)
            except OSError:
                pass
        if compte[0] < panne:
            break
        essais += 1
        for r in rels:  # chaque fiche est entière, ancienne ou nouvelle étiquette
            assert (cfg.cerveau / r).read_text(encoding="utf-8").endswith(avant[r].split("\n---", 1)[1])
        if panne % 2:
            sous_categories.appliquer(cfg, cat)  # repris, puis défait
        sous_categories.defaire(cfg, cat)
        assert {r: (cfg.cerveau / r).read_text(encoding="utf-8") for r in rels} == avant, panne
    assert essais >= 4


# ------------------------------------------------------------------ originaux déposés (B03, B04, B05, B12)
def _word(texte):
    import io
    import zipfile
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml", f"<w:document><w:p>{texte}</w:p></w:document>")
    return b.getvalue()


def test_supprimer_les_videos_n_efface_jamais_un_document(cfg):
    cfg.data["video"]["supprimer_videos_deposees"] = True
    octets = _word("Le pain se garde trois jours.")
    doc, vid = _depot(cfg, "notes.docx", octets), _depot(cfg, "clip.mp4", b"video")
    for f in (doc, vid):
        pipeline.traiter_un(str(f), cfg, Factice(), _index(cfg), **MUET)
    ranges = cfg.cerveau / structure.VIDEOS_TRAITEES
    assert (ranges / "notes.docx").read_bytes() == octets and not vid.exists() and not (ranges / "clip.mp4").exists()



def test_document_trop_long_le_dit_dans_la_fiche(cfg, tmp_path):
    f = tmp_path / "x.pdf"
    f.write_bytes(b"x")
    fiche = fiches.ecrire(cfg.cerveau, {"titre": "Gros PDF", "contenu_markdown": "…"},
                          Video(chemin=f, titre="x", extra={"document": True, "pages": 601, "lu_jusqua": 600}),
                          Transcription(texte=""), [], cfg.categories, cfg["images"], str(f))
    assert "pages 1 à 600 sur 601" in fiche.read_text(encoding="utf-8")


class Echoue(Factice):
    def analyser(self, *a, **k):
        raise ErreurMoteur("panne")


class Espion(Factice):
    def __init__(self):
        super().__init__()
        self.vus = []

    def analyser(self, dossier, consigne, images=None):
        self.vus.append(consigne)
        return super().analyser(dossier, consigne, images)


def test_un_document_remplace_apres_un_echec_est_bien_relu(cfg):
    f, index = _depot(cfg, "notes.docx", _word("première édition")), _index(cfg)
    with pytest.raises(ErreurMoteur):
        pipeline.traiter_un(str(f), cfg, Echoue(), index, **MUET)
    f.write_bytes(_word("deuxième édition"))
    ia = Espion()
    pipeline.traiter_un(str(f), cfg, ia, index, **MUET)
    assert any("deuxième édition" in c for c in ia.vus) and not any("première édition" in c for c in ia.vus)


def test_un_fichier_remplace_pendant_la_lecture_reste_et_sera_appris(cfg):
    f, etat = _depot(cfg, "clip.mp4", b"un"), Etat(cfg.interne / "etat.sqlite")
    cfg.data["video"]["supprimer_videos_deposees"] = True
    pipeline.ramasser_entrees(cfg, etat)

    class Remplace(Factice):
        def analyser(self, *a, **k):
            f.write_bytes(b"deux, plus long")
            return super().analyser(*a, **k)
    fiche = pipeline.traiter_un(str(f), cfg, Remplace(), _index(cfg), **MUET)
    etat.reussi(str(f), fiche.relative_to(cfg.cerveau).as_posix())
    pipeline.terminer(cfg, str(f))
    assert f.read_bytes() == b"deux, plus long"  # jamais effacé
    assert pipeline.ramasser_entrees(cfg, etat) == 1 and etat.a_faire() == [str(f)]


def test_une_nouvelle_edition_du_meme_nom_revient_dans_la_file(cfg):
    etat = Etat(cfg.interne / "etat.sqlite")
    f = _depot(cfg, "notes.docx", _word("un"))
    assert pipeline.ramasser_entrees(cfg, etat) == 1
    etat.reussi(str(f), "x.md")
    f.unlink()
    assert pipeline.ramasser_entrees(cfg, etat) == 0
    _depot(cfg, "notes.docx", _word("deux, autre taille"))
    assert pipeline.ramasser_entrees(cfg, etat) == 1 and pipeline.ramasser_entrees(cfg, etat) == 0


def test_deux_videos_gardees_du_meme_titre(cfg, tmp_path):
    for contenu in (b"alpha", b"bravo"):
        src = tmp_path / "v.mp4"
        src.write_bytes(contenu)
        ecriture.copier_sans_ecraser(src, cfg.interne / "videos", "pain", ".mp4")
    assert {f.read_bytes() for f in (cfg.interne / "videos").iterdir()} == {b"alpha", b"bravo"}


# ------------------------------------------------------------------ liens collés (B06)
def test_un_lien_colle_pendant_la_lecture_n_est_pas_perdu(cfg):
    f, etat = cfg.cerveau / structure.LIENS, Etat(cfg.interne / "etat.sqlite")
    un, deux = "https://www.youtube.com/shorts/aaaaaaaaaaa", "https://www.youtube.com/shorts/bbbbbbbbbbb"
    f.write_text(f.read_text(encoding="utf-8") + f"\n{un}\nma note à moi\n", encoding="utf-8")
    vrai = etat.ajouter

    def ajouter(u, *a):
        r = vrai(u, *a)
        if u == un:
            f.write_text(deux + "\n", encoding="utf-8")
        return r
    etat.ajouter = ajouter
    assert pipeline.ramasser_entrees(cfg, etat) == 1
    texte = f.read_text(encoding="utf-8")
    assert deux in texte and "ma note à moi" in texte and un not in texte
    assert pipeline.ramasser_entrees(cfg, etat) == 1 and set(etat.a_faire()) == {un, deux}
    assert "ma note à moi" in f.read_text(encoding="utf-8")


def test_une_lecture_des_liens_interrompue_est_reprise(cfg):
    f, etat = cfg.cerveau / structure.LIENS, Etat(cfg.interne / "etat.sqlite")
    un, deux = "https://www.youtube.com/shorts/aaaaaaaaaaa", "https://www.youtube.com/shorts/bbbbbbbbbbb"
    f.write_text(un + "\n", encoding="utf-8")
    with pytest.raises(OSError):
        with structure.liens_a_traiter(cfg.cerveau):
            _panne()
    f.write_text(deux + "\n", encoding="utf-8")
    assert pipeline.ramasser_entrees(cfg, etat) == 2 and pipeline.ramasser_entrees(cfg, etat) == 0


# ------------------------------------------------------------------ reprises et verrou (B10, B11, B15)
@pytest.mark.parametrize("ou", ["avant_la_note", "index"])
def test_un_arret_apres_la_fiche_n_en_fait_pas_deux(cfg, monkeypatch, ou):
    f, index = _depot(cfg, "notes.docx", _word("Le pain se garde.")), _index(cfg)
    if ou == "index":
        with monkeypatch.context() as m:
            m.setattr(index, "ajouter", _panne)
            with pytest.raises(OSError):
                pipeline.traiter_un(str(f), cfg, Factice(), index, **MUET)
    else:
        pipeline.traiter_un(str(f), cfg, Factice(), index, **MUET)  # puis coupure : `etat.reussi` n'est jamais appelé
    fiche = pipeline.traiter_un(str(f), cfg, Factice(), index, **MUET)
    assert list(fiches_du_cerveau(cfg.cerveau)) == [fiche] and index.chercher("test")
    pipeline.terminer(cfg, str(f))
    assert not pipeline.dossier_preparation(cfg, str(f)).exists()


def test_le_verrou_n_appartient_qu_a_un_seul(cfg):
    f = cfg.interne / pipeline.VERROU
    a = pipeline.verrou_traitement(cfg)
    a.__enter__()
    vieux = f.stat().st_mtime - 600
    os.utime(f, (vieux, vieux))  # l'ordinateur de A était en veille
    with pipeline.verrou_traitement(cfg):
        a.__exit__(None, None, None)  # A se réveille et finit : le verrou de B reste
        assert f.exists()
        with pytest.raises(pipeline.DejaEnCours):
            pipeline.verrou_traitement(cfg).__enter__()
    assert not f.exists()


def test_une_decision_qui_vise_une_fiche_inconnue_ne_touche_a_rien(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=2)
    cands = [{"chemin": c, "titre": "t", "score": 1, "corps": ""} for c in ("a.md", "b.md")]
    monkeypatch.setattr(doublons, "candidats", lambda *a, **k: cands)

    class IA:
        def __init__(self, cible): self.cible = cible
        def analyser(self, *a): return {"decision": "meilleure", "fiche": self.cible}
    assert doublons.verifier(cfg, {}, IA("invente.md"), None) is None
    assert doublons.verifier(cfg, {}, IA("b.md"), None)["fiche"] == "b.md"


def test_archiver_deux_fiches_du_meme_nom_garde_les_bons_liens(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1)
    d = cfg.cerveau / "02_CAMPING_PLEIN_AIR"
    for n in ("un", "deux"):
        (d / "img" / "tarte").mkdir(parents=True)
        (d / "img" / "tarte" / "01.webp").write_text(n, encoding="utf-8")
        (d / "tarte.md").write_text("---\ntitre: \"Tarte\"\n---\n![x](img/tarte/01.webp)\n", encoding="utf-8")
        a = doublons.archiver(cfg, d / "tarte.md", None, None, "")
    assert a.stem == "tarte-2" and "img/tarte-2/01.webp" in a.read_text(encoding="utf-8")
    assert (a.parent / "img" / "tarte-2" / "01.webp").read_text(encoding="utf-8") == "deux"
    assert (a.parent / "img" / "tarte" / "01.webp").read_text(encoding="utf-8") == "un"


# ------------------------------------------------------------------ copie d'un autre appareil (B09, B16)
def test_mettre_de_cote_deux_fois_dans_la_meme_seconde(tmp_path, monkeypatch):
    for texte in ("alpha", "bravo"):
        (tmp_path / "a.md").write_text(texte, encoding="utf-8")
        synchro._sauver_etat(tmp_path, {"fichiers": {"a.md": "x"}, "proposees": ["a.md"]})
        assert synchro.mettre_de_cote(tmp_path, ["a.md"])["deplaces"] == 1
    assert sorted(f.read_text(encoding="utf-8") for f in (tmp_path / synchro.DE_COTE).rglob("a.md")) == ["alpha", "bravo"]


def test_une_fiche_refusee_cette_fois_n_est_pas_retiree_du_cache(tmp_path):
    import hashlib

    class Client:
        def __init__(self): self.taille = 5
        def json(self, *a): return {"fichiers": [{"chemin": "a.md", "sha256": hashlib.sha256(b"alpha").hexdigest(), "taille": self.taille}]}
        def requete(self, *a, **k): return 200, b"alpha"
    c = Client()
    synchro.tirer(c, tmp_path, "x", mode="miroir")
    c.taille = synchro.MAX_FICHIER + 1
    r = synchro.tirer(c, tmp_path, "x", mode="miroir")
    assert r["refuses"] and (tmp_path / "a.md").read_bytes() == b"alpha" and r["supprimes_du_cache"] == 0


# ------------------------------------------------------------------ réglages et emplacement (D01, D02, D03)
def test_reglages_intacts_si_le_disque_est_plein(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=1)
    cfg.sauver()
    avant = cfg.fichier.read_bytes()
    c = Config.charger(cfg.cerveau)
    c.data["video"]["garder_video"] = True
    monkeypatch.setattr(os, "fsync", _panne)
    with pytest.raises(OSError):
        c.sauver()
    assert cfg.fichier.read_bytes() == avant


def test_deux_enregistrements_en_meme_temps_restent_tous_les_deux(tmp_path):
    base = cerveau_factice(tmp_path, n=1)
    base.sauver()
    a, b = Config.charger(base.cerveau), Config.charger(base.cerveau)
    a.data["video"]["garder_video"] = True
    b.data["doublons"]["verifier"] = False
    derniere = list(b.data["general"]["categories"])[-1]
    cats = dict(b.data["general"]["categories"])
    b.data["general"]["categories"] = {**{k: v for k, v in cats.items() if k != derniere}, "50_NEUVE": "neuve", derniere: cats[derniere]}
    b.sauver()
    a.sauver()
    c = Config.charger(base.cerveau)
    assert c["video"]["garder_video"] is True and c["doublons"]["verifier"] is False
    assert "50_NEUVE" in c.categories and list(c.categories)[-1] == derniere  # « autre » reste la dernière
    assert a.data["doublons"]["verifier"] is False


def test_un_cerveau_ne_va_jamais_dans_le_dossier_du_programme(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    (tmp_path / "reelcortex" / "venv").mkdir(parents=True)
    for d in (tmp_path / "reelcortex", tmp_path / "reelcortex" / "venv", tmp_path / "reelcortex" / "Mes fiches"):
        with pytest.raises(ValueError, match="programme"):
            serveur.choisir_emplacement(str(d))
    assert serveur.choisir_emplacement(str(tmp_path / "Mes fiches"))
    guide = (Path(serveur.__file__).parents[1] / "README.fr.md").read_text(encoding="utf-8")
    assert "S2B_DESINSTALLER=1" in guide
    racine = Path(serveur.__file__).parents[1]  # le script retire l'environnement seulement, jamais le dossier au-dessus
    ps, sh = (racine / "install.ps1").read_text(encoding="utf-8-sig"), (racine / "install.sh").read_text(encoding="utf-8")
    assert ps.count("-Recurse -Force") == 1 and "Remove-Item $Venv -Recurse -Force" in ps
    assert 'rm -rf "$DONNEES/venv"' in sh and 'rm -rf "$DONNEES"' not in sh


def test_deplacer_une_fiche_vers_un_nom_pris(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1)
    for cat, texte in (("02_CAMPING_PLEIN_AIR", "un"), ("50_AUTRE", "deux")):
        (cfg.cerveau / cat).mkdir(exist_ok=True)
        (cfg.cerveau / cat / "a.md").write_text(f"---\ntitre: \"{texte}\"\n---\n", encoding="utf-8")
    rel = categories.deplacer_fiche(cfg, "50_AUTRE/a.md", "02_CAMPING_PLEIN_AIR", None)
    assert rel.endswith("a-2.md") and "un" in (cfg.cerveau / "02_CAMPING_PLEIN_AIR" / "a.md").read_text(encoding="utf-8")


def test_une_entete_retouchee_ou_un_disque_absent_ne_vide_pas_l_index(tmp_path):
    cfg = cerveau_factice(tmp_path / "c", n=3)
    f = next(iter(fiches_du_cerveau(cfg.cerveau)))
    f.write_text('---\ntitre: "Zébulon"\nmots_cles: "ressort"\n---\ncorps\n', encoding="utf-8")
    index = _index(cfg)
    assert index.reconstruire(cfg.cerveau) == 3 and index.chercher("ressort")
    with pytest.raises(OSError):
        index.reconstruire(tmp_path / "debranche")
    assert index.chercher("ressort")
