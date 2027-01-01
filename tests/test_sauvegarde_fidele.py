"""TASK-151 (revue de la 0.11.35 par Codex, cas 6 à 11 et 17) : la sauvegarde a tout, se répare et ne remplace rien."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from reelcortex import longs, pipeline, serveur
from reelcortex import sauvegarde as s
from reelcortex.etat import Etat
from reelcortex.moteurs import Factice

from .test_donnees_protegees import MUET, _depot, _index, _word, cfg  # noqa: F401 - `cfg` est un fixture
from .test_sauvegarde_pannes import MDP, _cerveau, _fiches, _nuage, _regler, _restaurer


# ------------------------------------------------------------------ 6 : un rangement pendant la sauvegarde
@pytest.mark.parametrize("chiffre", [False, True])
@pytest.mark.parametrize("vers", ["deja_lu", "pas_encore_lu"])
def test_une_fiche_deplacee_pendant_la_sauvegarde_y_est_une_seule_fois(tmp_path, monkeypatch, chiffre, vers):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    (c / "02_JARDIN").mkdir()
    (c / "02_JARDIN" / "tomate.md").write_text("tomate", encoding="utf-8")
    _regler(c, nuage, chiffre)
    s.sauvegarder(c)
    vrai, fait = s._empreinte, []

    def empreinte(f):  # juste après la première fiche lue : son dossier est déjà parcouru, l'autre pas encore
        r, f = vrai(f), Path(f)
        if not fait and f.suffix == ".md" and c in f.parents:
            fait.append(1)
            autre = c / ("02_JARDIN" if f.parent.name == "01_CUISINE" else "01_CUISINE")
            source = next(iter(sorted(autre.glob("*.md")))) if vers == "deja_lu" else f
            source.replace((f.parent if vers == "deja_lu" else autre) / f"deplacee-{source.name}")
        return r
    monkeypatch.setattr(s, "_empreinte", empreinte)
    s.sauvegarder(c)
    assert fait and _restaurer(tmp_path, s.destination(c), MDP if chiffre else "") == _fiches(c)


# ------------------------------------------------------------------ 7 : une fiche arrive dans le dossier qu'on restaure
def test_restaurer_ne_remplace_pas_une_fiche_arrivee_entre_temps(tmp_path, monkeypatch):
    c, cible = _cerveau(tmp_path), tmp_path / "neuf"
    _regler(c, _nuage(tmp_path), False)
    s.sauvegarder(c)
    vrai = shutil.copyfile

    def copyfile(a, b, *x, **k):
        if Path(a).name == "b.md":
            (cible / "01_CUISINE" / "b.md").write_text("écrite à l'instant", encoding="utf-8")
        return vrai(a, b, *x, **k)
    monkeypatch.setattr(shutil, "copyfile", copyfile)
    s.restaurer(s.destination(c), cible)
    textes = _fiches(cible)
    assert textes["01_CUISINE/b.md"] == "écrite à l'instant" and sorted(textes.values()) == ["alpha a", "alpha b", "alpha c", "écrite à l'instant"]
    assert not list(cible.rglob("*.tmp"))


# ------------------------------------------------------------------ 8 : une copie abîmée dans le nuage
@pytest.mark.parametrize("chiffre", [False, True])
def test_un_octet_change_dans_la_copie_est_repare(tmp_path, chiffre):
    c = _cerveau(tmp_path)
    _regler(c, _nuage(tmp_path), chiffre)
    s.sauvegarder(c)
    dest = s.destination(c)
    e = s._lire_manifeste(dest, s._cle_et_sel(c)[0] if chiffre else None)["fichiers"]["01_CUISINE/b.md"]
    f = dest / "donnees" / e["id"] if chiffre else dest / "fiches" / "01_CUISINE" / "b.md"
    brut = bytearray(f.read_bytes())
    brut[-1] ^= 1
    f.write_bytes(bytes(brut))
    bilan = s.sauvegarder(c)
    assert bilan["reparees"] == 1 and bilan["copies"] == 1
    assert _restaurer(tmp_path, dest, MDP if chiffre else "") == _fiches(c)
    assert s.sauvegarder(c)["reparees"] == 0


def test_les_copies_sont_relues_a_tour_de_role(tmp_path, monkeypatch):
    """Un gros cerveau n'est pas relu au complet chaque jour, mais aucune copie n'est oubliée."""
    c = _cerveau(tmp_path)
    _regler(c, _nuage(tmp_path), False)
    s.sauvegarder(c)
    monkeypatch.setattr(s, "RELECTURE", 1)
    monkeypatch.setattr(s.time, "time", lambda t=iter(range(2_000_000_000, 2_000_100_000)): next(t))
    dest, vrai, lues = s.destination(c), s._empreinte, []
    monkeypatch.setattr(s, "_empreinte", lambda f: lues.append(Path(f)) or vrai(f))
    for _ in range(4):
        s.sauvegarder(c)
    assert {f.name for f in lues if dest in f.parents} >= {"a.md", "b.md", "c.md"}


# ------------------------------------------------------------------ 9 : un document attendait son tour
def test_restaurer_ailleurs_rattache_la_file_au_nouveau_dossier(cfg, tmp_path):
    f = _depot(cfg, "notes.docx", _word("Le pain se garde trois jours."))
    dehors = tmp_path / "ailleurs.mp4"
    etat = Etat(cfg.interne / "etat.sqlite")
    pipeline.ramasser_entrees(cfg, etat)
    etat.ajouter(str(dehors))
    etat.ajouter("https://exemple.test/v")
    assert etat.a_faire()
    (tmp_path / "Nuage").mkdir()
    s.modifier(cfg.cerveau, {"dossier": str(tmp_path / "Nuage")})
    s.sauvegarder(cfg.cerveau)
    neuf = tmp_path / "neuf"
    s.restaurer(s.destination(cfg.cerveau), neuf)
    c2 = serveur.preparer_cerveau(neuf)
    etat2 = Etat(c2.interne / "etat.sqlite")
    pipeline.ramasser_entrees(c2, etat2)
    ici = str((neuf / f.relative_to(cfg.cerveau)).resolve())
    assert sorted(etat2.a_faire()) == sorted([ici, str(dehors), "https://exemple.test/v"])
    pipeline.traiter_un(ici, c2, Factice(), _index(c2), **MUET)
    assert f.exists()  # l'ancien cerveau n'est pas touché


# ------------------------------------------------------------------ 10 : l'ancien mot de passe
def test_la_sauvegarde_d_avant_est_annoncee_avant_d_etre_restauree(tmp_path):
    c = _cerveau(tmp_path)
    _regler(c, _nuage(tmp_path), True)
    s.sauvegarder(c)
    avant = _fiches(c)
    s.modifier(c, {"mot_de_passe": "un autre mot de passe"})
    (c / "01_CUISINE" / "a.md").write_text("bravo", encoding="utf-8")
    s.sauvegarder(c)
    cible = tmp_path / "neuf"
    r = s.restaurer(s.destination(c), cible, MDP)
    assert r["confirmer"][:4].isdigit() and not cible.exists()
    assert s.restaurer(s.destination(c), cible, MDP, precedente=True)["generation"] == "precedente" and _fiches(cible) == avant


# ------------------------------------------------------------------ 11 : un nom qui ressemble à un fichier temporaire
def test_toute_fiche_visible_est_sauvegardee(tmp_path):
    from reelcortex.recherche import fiches_du_cerveau

    c = _cerveau(tmp_path)
    for n in ("~$cuisine.md", "~$brouillon.docx"):
        (c / "01_CUISINE" / n).write_text("x", encoding="utf-8")
    _regler(c, _nuage(tmp_path), False)
    s.sauvegarder(c)
    copies = {f.name for f in (s.destination(c) / "fiches").rglob("*") if f.is_file()}
    assert {f.name for f in fiches_du_cerveau(c)} <= copies and "~$brouillon.docx" not in copies


# ------------------------------------------------------------------ 17 : un très long contenu
class Bavard(Factice):
    """Des notes de 8 400 caractères par partie, le plus important à la fin."""
    def __init__(self, obeit=True):
        super().__init__()
        self.obeit, self.n = obeit, 0

    def analyser(self, dossier, consigne, images=None):
        if "serre-les" in consigne:
            repere = next(m for m in consigne.split() if m.startswith("FIN"))
            return {"notes": f"- court {repere}" if self.obeit else "x" * 50_000}
        self.n += 1
        return {"titre_partie": f"p{self.n}", "notes": "- " + "détail " * 1200 + f"FIN{self.n}"}


LIGNES = [f"[{i:02d}:00] " + "mot " * 290 for i in range(80)]


def _lire(moteur):
    return longs.lire_par_parties(moteur, Path("."), LIGNES, genre="document", titre="t", langue="français", repere="[p. N]")


def test_des_notes_trop_longues_sont_resserrees_sans_rien_perdre():
    ia = Bavard()
    notes = _lire(ia)
    assert ia.n >= 6 and len(notes) <= longs.MAX_NOTES
    assert all(f"FIN{i}" in notes for i in range(1, ia.n + 1)) and longs.COUPEE not in notes


def test_des_notes_coupees_sont_dites_dans_la_fiche(cfg, tmp_path):
    notes = _lire(Bavard(obeit=False))
    n = notes.count(longs.COUPEE)
    assert n >= 6 and len(notes) <= longs.MAX_NOTES
    from reelcortex import fiches
    from reelcortex.telechargement import Video
    from reelcortex.transcription import Transcription

    f = tmp_path / "x.pdf"
    f.write_bytes(b"x")
    fiche = fiches.ecrire(cfg.cerveau, {"titre": "Long", "contenu_markdown": "…"},
                          Video(chemin=f, titre="x", extra={"document": True, "pages": 9, "parties_coupees": n}),
                          Transcription(texte=""), [], cfg.categories, cfg["images"], str(f))
    assert "Contenu lu en partie" in fiche.read_text(encoding="utf-8")
