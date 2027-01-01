"""TASK-151 (revue de la 0.11.35 par Codex) : deux choses qui touchent la même fiche au même instant ne font rien perdre.

Chaque test rejoue un des cas de `docs/reviews/REVIEW-0.11.35-donnees.md`."""
from __future__ import annotations

import errno
import hashlib
import json
import os
import shutil
from pathlib import Path

import pytest

from reelcortex import categories, doublons, ecriture, enfant, pipeline, sous_categories, structure, synchro
from reelcortex.etat import Etat
from reelcortex.moteurs import Factice
from reelcortex.recherche import fiches_du_cerveau

from .aide_cerveau import cerveau_factice
from .test_donnees_protegees import MUET, _a_ranger, _depot, _index, cfg  # noqa: F401 - `cfg` est un fixture

LIGNE = "\nAjoutée par un autre programme au même instant.\n"


def _pendant_l_ecriture(monkeypatch, fiche: Path, fois: int = 1):
    """Un autre programme ajoute une ligne à `fiche` après sa lecture et juste avant qu'elle soit réécrite."""
    vrai, reste = ecriture._a_cote, [fois]

    def piege(cible, contenu):
        tmp = vrai(cible, contenu)
        if Path(cible) == fiche and reste[0]:
            reste[0] -= 1
            with fiche.open("a", encoding="utf-8") as f:
                f.write(LIGNE)
        return tmp
    monkeypatch.setattr(ecriture, "_a_cote", piege)


# ------------------------------------------------------------------ 1 : classer une fiche
def test_classer_une_fiche_pendant_qu_on_l_ecrit_garde_tout(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=1)
    f = next(iter(fiches_du_cerveau(cfg.cerveau)))
    _pendant_l_ecriture(monkeypatch, f, fois=3)
    sous_categories.etiqueter(f, "Poulet")
    texte = f.read_text(encoding="utf-8")
    assert texte.count(LIGNE) == 3 and 'sous_categorie: "Poulet"' in texte


def test_une_fiche_qui_change_sans_arret_n_est_jamais_ecrasee(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=1)
    f = next(iter(fiches_du_cerveau(cfg.cerveau)))
    _pendant_l_ecriture(monkeypatch, f, fois=1000)
    with pytest.raises(OSError, match="autre programme"):
        sous_categories.etiqueter(f, "Poulet")
    texte = f.read_text(encoding="utf-8")
    assert texte.count(LIGNE) >= 1 and "Poulet" not in texte and not list(f.parent.glob("*.tmp"))


def test_defaire_garde_une_etiquette_corrigee_depuis(tmp_path):
    cfg, cat, rels = _a_ranger(tmp_path)
    sous_categories.appliquer(cfg, cat)
    sous_categories.etiqueter(cfg.cerveau / rels[0], "Corrigée par moi")
    sous_categories.defaire(cfg, cat)
    lues = [e.get("sous_categorie") for _, e in sous_categories._fiches_de(cfg, cat)]
    assert lues == ["Corrigée par moi"] + ["Avant"] * (len(rels) - 1)


def test_defaire_un_rangement_d_avant_cette_version(tmp_path):
    """Le journal d'avant la 0.11.36 ne notait que l'ancienne valeur : il marche encore."""
    cfg, cat, rels = _a_ranger(tmp_path)
    ecriture.remplacer(sous_categories._journal(cfg, cat), json.dumps({r: "Ancienne" for r in rels}))
    assert sous_categories.defaire(cfg, cat) == len(rels)
    assert {e.get("sous_categorie") for _, e in sous_categories._fiches_de(cfg, cat)} == {"Ancienne"}


def test_relier_deux_fiches_pendant_qu_on_en_ecrit_une(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=2)
    a, b = list(fiches_du_cerveau(cfg.cerveau))[:2]
    _pendant_l_ecriture(monkeypatch, b)
    doublons.lier(a, b, ["du nouveau"])
    assert LIGNE in b.read_text(encoding="utf-8") and "du nouveau" in b.read_text(encoding="utf-8")


# ------------------------------------------------------------------ 2 : retirer une catégorie
def _comme_windows(monkeypatch, ouverte: Path):
    """Sous Windows, une fiche ouverte ailleurs ne peut être ni renommée ni effacée."""
    def refuse(vrai):
        def f(a, *x, **k):
            if Path(a) == ouverte:
                raise PermissionError(errno.EACCES, "utilisé par un autre processus", str(a))
            return vrai(a, *x, **k)
        return f
    for nom in ("rename", "link", "replace", "unlink"):
        monkeypatch.setattr(os, nom, refuse(getattr(os, nom)))


def _avec_image(cfg):
    f = next(iter(fiches_du_cerveau(cfg.cerveau)))
    img = f.parent / "img" / f.stem
    img.mkdir(parents=True, exist_ok=True)
    (img / "01.webp").write_bytes(b"image")
    return f, img


def test_retirer_une_categorie_dont_une_fiche_est_ouverte(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=3)
    f, img = _avec_image(cfg)
    cat, rel = f.parent.name, f.relative_to(cfg.cerveau).as_posix()
    nb = len(list(cfg.cerveau.rglob("*.md")))
    with monkeypatch.context() as m:
        _comme_windows(m, f)
        for _ in range(2):  # recommencer ne fait pas de copies
            with pytest.raises(OSError):
                categories.retirer(cfg, cat)
    assert f.is_file() and (img / "01.webp").is_file() and cat in cfg.categories
    assert len(list(cfg.cerveau.rglob("*.md"))) == nb
    r = categories.retirer(cfg, cat)
    dest = cfg.cerveau / r["deplacees"][rel]
    assert (dest.parent / "img" / dest.stem / "01.webp").read_bytes() == b"image" and cat not in cfg.categories


def test_l_ecran_dit_quelle_fiche_est_ouverte(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from reelcortex.serveur import creer_app
    cfg = cerveau_factice(tmp_path, n=6)
    fiches = [f for f in fiches_du_cerveau(cfg.cerveau) if f.parent.name == "01_CUISINE_RECETTES"]
    c, ouverte = TestClient(creer_app(cfg)), fiches[-1]
    avec = lambda route, corps: c.post(route, json=corps, headers={"X-S2B": "1"})  # noqa: E731
    with monkeypatch.context() as m:
        _comme_windows(m, ouverte)
        r = avec("/api/categories/retirer", {"categorie": "01_CUISINE_RECETTES"})
    assert r.status_code == 409 and ouverte.stem in r.json()["detail"] and "01_CUISINE_RECETTES" in cfg.charger(cfg.cerveau).categories
    assert len(c.get("/api/chercher", params={"q": "wok"}).json()["resultats"]) == len([f for f in cfg.cerveau.rglob("*.md") if "wok" in f.read_text(encoding="utf-8").lower() and not f.relative_to(cfg.cerveau).parts[0].startswith("00_")])
    assert avec("/api/categories/retirer", {"categorie": "01_CUISINE_RECETTES"}).status_code == 200 and not ouverte.exists()


def test_images_impossibles_a_deplacer_la_fiche_reste_avec_elles(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=1)
    f, img = _avec_image(cfg)
    texte = f.read_text(encoding="utf-8")
    with monkeypatch.context() as m:
        _comme_windows(m, img)
        with pytest.raises(OSError):
            categories.deplacer_avec_images(f, cfg.cerveau / "ailleurs")
    assert f.read_text(encoding="utf-8") == texte and (img / "01.webp").is_file()
    assert not [x for x in (cfg.cerveau / "ailleurs").rglob("*") if x.is_file()]


def test_d_un_disque_a_l_autre_une_correction_de_derniere_seconde_suit(tmp_path, monkeypatch):
    f = tmp_path / "pain.md"
    f.write_text("avant", encoding="utf-8")
    autre_disque = tmp_path / "autre"

    def link(a, b, *x, **k):
        if Path(a) == f:
            raise OSError(errno.EXDEV, "autre disque")
        return vrai(a, b, *x, **k)
    vrai, copie, fois = os.link, shutil.copy2, [0]

    def copy2(a, b, *x, **k):
        r = copie(a, b, *x, **k)
        if Path(a) == f and not fois[0]:
            fois[0] += 1
            f.write_text("apres", encoding="utf-8")
        return r
    monkeypatch.setattr(os, "link", link)
    monkeypatch.setattr(os, "rename", link)
    monkeypatch.setattr(os, "replace", lambda a, b, vrai=os.replace: link(a, b) if Path(a) == f else vrai(a, b))
    monkeypatch.setattr(shutil, "copy2", copy2)
    dest = ecriture.deplacer_sans_ecraser(f, autre_disque, "pain", ".md")
    assert dest.read_text(encoding="utf-8") == "apres" and not f.exists() and [x.name for x in autre_disque.iterdir()] == ["pain.md"]


# ------------------------------------------------------------------ 3 : « Supprimer les vidéos après apprentissage »
def _remplacee(cfg):
    """(la vidéo déposée, la file, de quoi la remplacer par une autre de même nom, même taille et même date)"""
    f, etat = _depot(cfg, "clip.mp4", b"un!!"), Etat(cfg.interne / "etat.sqlite")
    cfg.data["video"]["supprimer_videos_deposees"] = True
    pipeline.ramasser_entrees(cfg, etat)
    s = f.stat()

    def remplacer():
        f.write_bytes(b"deux")
        os.utime(f, ns=(s.st_atime_ns, s.st_mtime_ns))
    return f, etat, remplacer


def test_video_remplacee_meme_taille_meme_date_n_est_jamais_effacee(cfg):
    f, etat, remplacer = _remplacee(cfg)

    class Remplace(Factice):
        def analyser(self, *a, **k):
            remplacer()
            return super().analyser(*a, **k)
    fiche = pipeline.traiter_un(str(f), cfg, Remplace(), _index(cfg), **MUET)
    etat.reussi(str(f), fiche.relative_to(cfg.cerveau).as_posix())
    pipeline.terminer(cfg, str(f))
    assert [x.read_bytes() for x in f.parent.glob("*.mp4")] == [b"deux"]
    assert pipeline.ramasser_entrees(cfg, etat) == 1  # et elle sera apprise à son tour


def test_une_autre_video_arrive_juste_apres_la_derniere_verification(cfg, monkeypatch):
    f, _, remplacer = _remplacee(cfg)
    lue, vrais = [], {"signature": pipeline.signature, "_repere": pipeline._repere}

    class Lit(Factice):
        def analyser(self, *a, **k):
            lue.append(1)
            return super().analyser(*a, **k)
    for nom, vrai in vrais.items():
        monkeypatch.setattr(pipeline, nom, lambda s, vrai=vrai: (vrai(s), lue and remplacer())[0])
    pipeline.traiter_un(str(f), cfg, Lit(), _index(cfg), **MUET)
    assert b"deux" in [x.read_bytes() for x in cfg.cerveau.rglob("*.mp4")]


# ------------------------------------------------------------------ 4 : le deuxième ordinateur
class _Distant:
    patience = None

    def __init__(self, fiches: dict[str, bytes], pendant=lambda chemin: None):
        self.fiches, self.pendant = fiches, pendant

    def json(self, *a, **k):
        return {"fichiers": [{"chemin": c, "sha256": hashlib.sha256(o).hexdigest(), "taille": len(o), "mtime": 1_700_000_000}
                             for c, o in self.fiches.items()]}

    def requete(self, _m, _r, params, max_octets):
        self.pendant(params["chemin"])
        return 200, self.fiches[params["chemin"]]


@pytest.mark.parametrize("deja", [True, False])
def test_fiche_corrigee_ici_pendant_la_copie(tmp_path, deja):
    rel, local = "01_CUISINE/pain.md", tmp_path / "01_CUISINE" / "pain.md"
    if deja:
        synchro.tirer(_Distant({rel: b"un"}), tmp_path, "PC")

    def corriger(_):
        local.parent.mkdir(exist_ok=True)
        local.write_bytes("corrigé ici".encode())
    r = synchro.tirer(_Distant({rel: b"deux"}, corriger), tmp_path, "PC")
    versions = {f.read_bytes() for f in tmp_path.rglob("*.md")}
    assert local.read_bytes() == "corrigé ici".encode() and versions == {"corrigé ici".encode(), b"deux"} and len(r["conflits"]) == 1


# ------------------------------------------------------------------ 5 : deux documents du même nom
def test_deux_documents_du_meme_nom_deposes_ensemble(cfg, monkeypatch):
    from fastapi.testclient import TestClient

    from reelcortex.serveur import creer_app
    depot = cfg.cerveau / structure.DEPOT_VIDEOS
    cible, vrai = depot / "notes.pdf", os.path.lexists

    def libre(f):  # un autre programme prend le nom juste après qu'on l'a trouvé libre
        r = vrai(f)
        if Path(f) == cible and not r:
            cible.write_bytes(b"le premier")
        return r
    monkeypatch.setattr(os.path, "lexists", libre)
    monkeypatch.setattr(os.path, "exists", libre)
    c = TestClient(creer_app(cfg), base_url="http://127.0.0.1")
    r = c.post("/api/apprendre/fichier", params={"nom": "notes.pdf", "lancer": False}, content=b"le deuxieme", headers={"X-S2B": "1"})
    assert r.status_code == 200, r.text
    assert sorted(f.read_bytes() for f in depot.iterdir() if f.suffix == ".pdf") == [b"le deuxieme", b"le premier"]


# ------------------------------------------------------------------ 15 : liens collés
@pytest.mark.parametrize("place", ["debut", "fin"])
def test_lien_ajoute_pendant_la_reprise_d_une_lecture_interrompue(cfg, monkeypatch, place):
    un, deux, trois = (f"https://www.youtube.com/shorts/{x * 11}" for x in "abc")
    f, etat = cfg.cerveau / structure.LIENS, Etat(cfg.interne / "etat.sqlite")
    f.write_text(un + "\n", encoding="utf-8")
    with pytest.raises(OSError):
        with structure.liens_a_traiter(cfg.cerveau):
            raise OSError("coupure")
    f.write_text(deux + "\n", encoding="utf-8")
    vrai, fait = ecriture._a_cote, []

    def piege(cible, contenu):
        tmp = vrai(cible, contenu)
        if not fait and Path(cible).name.startswith(".liens"):
            fait.append(1)
            f.write_text(f"{trois}\n{deux}\n" if place == "debut" else f"{deux}\n{trois}\n", encoding="utf-8")
        return tmp
    monkeypatch.setattr(ecriture, "_a_cote", piege)
    pipeline.ramasser_entrees(cfg, etat)
    if not fait:  # plus aucune étape où un lien peut se perdre : on l'ajoute maintenant
        f.write_text(f"{trois}\n" + f.read_text(encoding="utf-8"), encoding="utf-8")
    pipeline.ramasser_entrees(cfg, etat)
    assert set(etat.a_faire()) == {un, deux, trois}


def test_ne_plus_suivre_garde_les_liens_en_attente(tmp_path, monkeypatch):
    monkeypatch.setenv("S2B_DOSSIER_REGLAGES", str(tmp_path / "_cfg"))
    copie = tmp_path / "copie"
    copie.mkdir()
    lien = "https://www.youtube.com/shorts/aaaaaaaaaaa"
    enfant._ecrire_mere({"id": "x", "nom": "PC", "dossier": str(copie),
                         "envois": [{"texte": lien, "date": "2027-01-01"}, {"texte": "refusé", "refus": "non", "date": ""}]})
    enfant.quitter()
    assert lien in (copie / structure.LIENS).read_text(encoding="utf-8") and enfant._mere() is None


# ------------------------------------------------------------------ 16 : arrêt juste après l'écriture de la fiche
@pytest.mark.parametrize("quand", ["avant_la_fiche", "apres_la_fiche"])
def test_un_arret_autour_de_la_fiche_n_en_fait_jamais_deux(cfg, monkeypatch, quand):
    f, index = _depot(cfg, "notes.txt", b"Le pain se garde trois jours."), _index(cfg)
    from reelcortex import fiches
    vrai = fiches.creer_si_libre

    def coupure(chemin, texte):
        if quand == "apres_la_fiche":
            vrai(chemin, texte)
        raise KeyboardInterrupt
    with monkeypatch.context() as m:
        m.setattr(fiches, "creer_si_libre", coupure)
        with pytest.raises(KeyboardInterrupt):
            pipeline.traiter_un(str(f), cfg, Factice(), index, **MUET)
    fiche = pipeline.traiter_un(str(f), cfg, Factice(), index, **MUET)
    assert list(fiches_du_cerveau(cfg.cerveau)) == [fiche]


def test_meme_information_reprise_apres_un_arret_ne_se_note_qu_une_fois(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1)
    f = next(iter(fiches_du_cerveau(cfg.cerveau)))
    for _ in range(2):
        doublons.ajouter_source(f, "https://exemple.test/v", "moi")
    assert f.read_text(encoding="utf-8").count("https://exemple.test/v") == 1
