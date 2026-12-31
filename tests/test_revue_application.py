"""TASK-135 : les constats de la revue de l'application qui touchent la file, les doublons, les contenus longs, la
recherche, le mode tout local et le contrôle avant publication. Données synthétiques seulement."""
from __future__ import annotations

import hashlib
import io
import subprocess
import zipfile

import pytest

from reelcortex import doublons, lobes, longs, moteurs, mutations, sens
from reelcortex.etat import Etat
from reelcortex.fiches import slug
from reelcortex.immunitaire import Rapport
from reelcortex.moteurs import ErreurMoteur
from reelcortex.recherche import Index
from reelcortex.reseau_local import dossier_copie
from reelcortex.serveur import preparer_cerveau
from reelcortex.synchro import chemin_sur
from scripts import publier


@pytest.fixture
def cfg(tmp_path):
    (tmp_path / "c").mkdir()
    return preparer_cerveau(tmp_path / "c")


def _fiche(cfg, sujet, nom, titre, mots=()):
    d = cfg.cerveau / sujet
    d.mkdir(exist_ok=True)
    (d / f"{nom}.md").write_text(f'---\ntitre: "{titre}"\nmots_cles: [{", ".join(mots)}]\n---\nTexte.\n', encoding="utf-8")


# ------------------------------------------------------------------ file d'attente (B24)
def test_la_file_ne_se_relit_pas_en_entier(tmp_path):
    e = Etat(tmp_path / "e.sqlite")
    e.db.executemany("INSERT INTO elements(source, ajoute_le) VALUES (?, ?)", [(f"s{i:05d}", f"2026-01-01T00:{i // 60 % 60:02d}:{i % 60:02d}") for i in range(3000)])
    e.db.commit()
    assert e.a_faire()[0] == e.prochain() == "s00000"
    assert e.prochain({"s00000", "s00001"}) == e.a_faire()[2 if e.a_faire()[1] == "s00001" else 1]
    assert e.restants({"s00000", "inconnu"}) == 2999
    pas = [0]
    e.db.set_progress_handler(lambda: pas.__setitem__(0, pas[0] + 1), 100)
    for _ in range(100):
        e.prochain({"s00000"})
    assert pas[0] < 100, "prochain() relit toute la file"
    plan = " ".join(str(tuple(r)) for r in e.db.execute("EXPLAIN QUERY PLAN SELECT source FROM elements WHERE statut='a_faire' ORDER BY ajoute_le, rowid"))
    assert "file_attente" in plan and "TEMP B-TREE" not in plan


# ------------------------------------------------------------------ doublons (B23)
def test_scan_des_doublons_garde_les_memes_resultats(cfg):
    a, b = list(cfg.categories)[:2]
    _fiche(cfg, a, "pain", "Pain maison croustillant", ["farine", "levure"])
    _fiche(cfg, a, "pain-2", "Pain maison croustillant rapide", ["farine", "levure"])
    _fiche(cfg, b, "tente", "Monter une tente", ["camping"])
    r = doublons.scanner(cfg)
    assert len(r) == 1 and {r[0]["a"]["titre"], r[0]["b"]["titre"]} == {"Pain maison croustillant", "Pain maison croustillant rapide"}
    assert r[0]["score"] == 1.0
    for i in range(30):
        _fiche(cfg, b, f"x{i}", "Allumer un feu mouillé", ["silex"])
    assert len(doublons.scanner(cfg, maximum=7)) == 7


# ------------------------------------------------------------------ contenus longs (B17)
def test_jamais_plus_de_parties_que_promis_et_rien_de_perdu():
    lignes = [f"[p. {i}] " + "mot " * 1625 for i in range(55)]
    p = longs.decouper(lignes)
    assert len(p) <= longs.MAX_PARTIES and sum(x.count("mot") for q in p for x in q) == 55 * 1625
    p = longs.decouper(["[12:30] " + "mot " * 18750])  # une seule ligne géante
    assert len(p) > 3 and all(sum(map(len, q)) <= longs.TAILLE * 1.2 for q in p)
    assert all(x.startswith("[12:30] ") for q in p for x in q) and sum(x.count("mot") for q in p for x in q) == 18750


def test_une_partie_vide_est_redemandee_puis_dite(tmp_path):
    class M:
        def __init__(self, vides):
            self.vides, self.n = vides, 0

        def analyser(self, *a):
            self.n += 1
            return {"titre_partie": "Sujet"} if self.n in self.vides else {"notes": f"note {self.n}"}
    lignes = ["mot " * 2500] * 2
    lire = lambda m: longs.lire_par_parties(m, tmp_path, lignes, genre="vidéo", titre="t", langue="fr", repere="")  # noqa: E731
    assert longs.NON_LUE not in lire(M({1}))
    assert lire(M({1, 2})).count(longs.NON_LUE) == 1
    with pytest.raises(ErreurMoteur):
        lire(M(range(99)))


# ------------------------------------------------------------------ noms (B19, B20)
def test_noms_gardes_par_windows():
    assert slug("Aux") == "aux-fiche" and slug("Nul !") == "nul-fiche" and slug("Auxiliaire") == "auxiliaire"
    assert chemin_sur("A/nul.md") is None and chemin_sur("A/lpt1.webp") is None and chemin_sur("A/nulle.md")


def test_la_copie_d_un_appareil_ne_va_pas_dans_un_cerveau_en_lecture_seule(cfg, tmp_path):
    d = tmp_path / "relie"
    d.mkdir()
    lobes.ajouter(cfg, str(d))
    for p in (d, d / "sous", tmp_path):
        with pytest.raises(ValueError):
            dossier_copie(str(p), "PC", cfg)
    assert dossier_copie(str(tmp_path / "ailleurs"), "PC", cfg)


# ------------------------------------------------------------------ recherche (B25, B26)
def test_un_mot_repete_ne_compte_qu_une_fois(cfg, tmp_path):
    d = tmp_path / "relie"
    d.mkdir()
    (d / "a.md").write_text("grenat", encoding="utf-8")
    l = lobes.ajouter(cfg, str(d))
    lobes.indexer(cfg, lobes.trouver(cfg, l["id"]))
    assert lobes.chercher(cfg, "grenat quartz cobalt") == lobes.chercher(cfg, "grenat grenats grenat quartz cobalt") == []


def test_une_reponse_partielle_le_dit_meme_sans_le_modele(cfg):
    _fiche(cfg, list(cfg.categories)[0], "g", "Gingembre frais", ["gingembre"])
    Index(cfg.interne / "index.sqlite").reconstruire(cfg.cerveau)
    r = sens.chercher(cfg, "gingembre escargot")
    assert r and all(x["moins"] for x in r)
    assert "moins" not in sens.chercher(cfg, "gingembre")[0]


# ------------------------------------------------------------------ tout local (A14, A16)
def test_tout_local_ne_consulte_rien_avant_l_accord(cfg, monkeypatch):
    vus = []

    def faux(lien):
        vus.append(lien)
        return Rapport(cible=lien, genre="github", verdict="Rejeté", resume="malveillant")
    monkeypatch.setattr(mutations.immunitaire, "analyser", faux)
    monkeypatch.setattr(mutations.creer, "__defaults__", (None, faux))
    cfg.data["moteur"]["nom"] = "ollama"
    analyse = {"evolution_possible": {"genre": "outil", "idee": "Un outil", "pertinence": 5, "liens": ["https://github.com/a/b"]}}
    p = mutations.creer(cfg, analyse, "x.md", "s")
    assert not vus and p["sante"]["verdict"] == "Non analysé"
    with pytest.raises(ValueError):  # le contrôle se fait au moment d'approuver, et bloque pour vrai
        mutations.decider(cfg, p["id"], True, analyser_lien=faux)
    assert vus == ["https://github.com/a/b"] and mutations.lire(cfg, p["id"])["statut"] == "proposee"
    cfg.data["moteur"]["nom"] = "claude-code"
    mutations.creer(cfg, analyse, "x.md", "s")
    assert len(vus) == 2


def test_ollama_ailleurs_est_dit():
    assert moteurs.ollama_ici("http://localhost:11434") and moteurs.ollama_ici("http://127.0.0.1:1")
    assert not moteurs.ollama_ici("http://192.0.2.7:11434") and not moteurs.ollama_ici("https://exemple.invalid")


def test_modele_remplace_jamais_charge(tmp_path, monkeypatch):
    bon = b"poids du modele"
    monkeypatch.setattr(sens, "FICHIERS", {"m.onnx": ("https://exemple.invalid", len(bon), hashlib.sha256(bon).hexdigest())})
    monkeypatch.setattr(sens, "dossier_modele", lambda: tmp_path)
    (tmp_path / "m.onnx").write_bytes(bon)
    sens.verifier_modele()
    (tmp_path / "m.onnx").write_bytes(b"poids du mOdele")  # même longueur
    assert sens.modele_pret()
    with pytest.raises(ValueError):
        sens.verifier_modele()
    assert not sens.modele_pret() and (tmp_path / "m.onnx.abime").exists()


# ------------------------------------------------------------------ contrôle avant publication (A12, A22)
def test_controle_lit_utf16_archives_auteur_et_message(tmp_path, monkeypatch, capsys):
    regles = publier._regles_mots(["Motfictif"])
    voir = lambda d, n="a.bin": publier.scanner_fichier(n, d, regles_mots=regles)  # noqa: E731
    assert voir("voici motfictif".encode("utf-16")) and voir("voici motfictif".encode("utf-16-be"))
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as x:
        x.writestr("dans/doc.txt", "un motfictif caché")
    assert any("dans/doc.txt" in t.chemin for t in voir(z.getvalue(), "a.docx"))
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for k, v in (("user.name", "Motfictif"), ("user.email", "test@example.com")):
        subprocess.run(["git", "config", k, v], cwd=tmp_path, check=True)
    for k in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.delenv(k, raising=False)
    t = publier.verifier_index(["Motfictif"], tmp_path)
    assert t and all("motfictif" not in x.lower() for x in t)
    m = tmp_path / "msg"
    m.write_text("Un message sur motfictif", encoding="utf-8")
    monkeypatch.setattr(publier, "lire_interdits", lambda *a: ["Motfictif"])
    assert publier.main(["--message", str(m)]) == 1
    monkeypatch.setattr(publier, "lire_interdits", lambda *a: [])
    m.write_text("propre", encoding="utf-8")
    assert publier.main(["--message", str(m)]) == 1 and "REFUSÉ" in capsys.readouterr().err  # sans la liste, « 0 trace » ne prouve rien
