"""Apprentissage en parallèle, interruption, hors sujet et journal (synthétique)."""
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from reelcortex import journal, pipeline, travaux
from reelcortex.etat import Etat
from reelcortex.moteurs import LimiteAtteinte


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    from reelcortex.serveur import preparer_cerveau
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "_cfg"))
    racine = tmp_path / "cerveau"
    racine.mkdir()
    return preparer_cerveau(racine)


class Moteur:
    def __init__(self, nom, lent=0.15, epuise_apres=None):
        self.nom, self.lent, self.epuise_apres, self.n = nom, lent, epuise_apres, 0

    def verifier(self):
        return "ok"

    def analyser(self, dossier, consigne, images):
        self.n += 1
        if self.epuise_apres is not None and self.n > self.epuise_apres:
            raise LimiteAtteinte(self.nom, "You've hit your limit", datetime.now() + timedelta(hours=3))
        time.sleep(self.lent)
        return {}


def _remplir(cfg, n, prefixe="p"):
    etat = Etat(cfg.interne / "etat.sqlite")
    for i in range(n):
        etat.ajouter(f"https://www.youtube.com/shorts/{prefixe * 9}{i:02d}")
    return etat


def _ouvrier(cfg, faites, ecritures):
    o = travaux.Ouvrier(lambda: cfg)
    evts = []
    pub = o.publier
    o.publier = lambda genre, **d: (evts.append((genre, d)), pub(genre, **d))
    en_ecriture = {"n": 0}

    def faux(source, c, moteur, index, progres, prep_sem=None, ecriture=None):
        moteur.analyser(None, "", [])
        with (ecriture or threading.Lock()):
            en_ecriture["n"] += 1
            ecritures.append(en_ecriture["n"])
            time.sleep(0.02)
            en_ecriture["n"] -= 1
        f = cfg.cerveau / "04_IA_TECHNOLOGIE" / f"{source[-3:]}.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text('---\ntitre: "x"\n---\n', encoding="utf-8")
        faites.append((source, moteur.nom, prep_sem is not None))
        return f
    return o, evts, faux


def test_deux_moteurs_en_meme_temps_sans_doublon(cfg, monkeypatch):
    cfg.data["moteur"]["paralleles"] = "claude-code,codex"
    etat = _remplir(cfg, 8)
    moteurs = {"claude-code": Moteur("claude-code"), "codex": Moteur("codex")}
    monkeypatch.setattr(travaux, "creer_moteur", lambda nom, c: moteurs[nom])
    faites, ecritures = [], []
    o, evts, faux = _ouvrier(cfg, faites, ecritures)
    en_cours, ensemble, verrou = set(), [], threading.Lock()

    def compte(source, c, moteur, *a, **k):
        with verrou:
            en_cours.add(source)
            ensemble.append(len(en_cours))
        try:
            return faux(source, c, moteur, *a, **k)
        finally:
            with verrou:
                en_cours.discard(source)
    monkeypatch.setattr(pipeline, "traiter_un", compte)
    o.lancer()
    o.attendre(20)
    sources = [s for s, _, _ in faites]
    assert len(sources) == 8 and len(set(sources)) == 8  # chaque vidéo une seule fois
    assert {m for _, m, _ in faites} == {"claude-code", "codex"}  # les deux ont travaillé
    assert all(p for _, _, p in faites)  # préparations limitées en parallèle
    assert max(ecritures) == 1  # une écriture à la fois
    assert max(ensemble) == 2  # les deux moteurs ont vraiment travaillé en même temps (compté, pas chronométré)
    assert not etat.a_faire() and not etat.echecs() and o.statut["paralleles"]
    assert set(o.statut["voies"]) == {"claude-code", "codex"}
    # qui fait quoi : noté pour la séance et dans la base
    pm = o.statut["par_moteur"]
    assert pm["claude-code"]["ok"] + pm["codex"]["ok"] == 8 and pm["codex"]["ok"] >= 1
    base = Etat(cfg.interne / "etat.sqlite").par_moteur()
    assert base["claude-code"]["fait"] + base["codex"]["fait"] == 8
    assert {e["moteur"] for e in Etat(cfg.interne / "etat.sqlite").elements()} == {"claude-code", "codex"}


def test_ancienne_base_sans_colonne_moteur(tmp_path):
    import sqlite3
    f = tmp_path / "etat.sqlite"
    db = sqlite3.connect(f)
    db.execute("CREATE TABLE elements (source TEXT PRIMARY KEY, statut TEXT NOT NULL DEFAULT 'a_faire', origine TEXT, "
               "ajoute_le TEXT, traite_le TEXT, essais INTEGER NOT NULL DEFAULT 0, erreur TEXT, fiche TEXT)")
    db.execute("INSERT INTO elements(source, statut, fiche) VALUES ('a', 'fait', 'x.md')")
    db.commit(); db.close()
    e = Etat(f)
    assert e.par_moteur() == {"inconnu": {"fait": 1}}
    e.ajouter("b"); e.reussi("b", "y.md", "codex")
    assert e.par_moteur()["codex"] == {"fait": 1}


def test_une_voie_en_limite_l_autre_continue(cfg, monkeypatch):
    cfg.data["moteur"]["paralleles"] = "claude-code,codex"
    etat = _remplir(cfg, 6, "q")
    moteurs = {"claude-code": Moteur("claude-code", epuise_apres=1), "codex": Moteur("codex", lent=0.05)}
    monkeypatch.setattr(travaux, "creer_moteur", lambda nom, c: moteurs[nom])
    faites, ecritures = [], []
    o, evts, faux = _ouvrier(cfg, faites, ecritures)
    monkeypatch.setattr(pipeline, "traiter_un", faux)
    o.lancer()
    for _ in range(200):
        if not etat.a_faire():
            break
        time.sleep(0.05)
    o.arreter()  # la voie Claude attend sa reprise : la pause la libère
    o.attendre(10)
    assert not etat.a_faire() and not etat.echecs(), [d.get("texte") for g, d in evts if g == "info"]  # une voie arrêtée dit pourquoi
    assert sum(1 for _, m, _ in faites if m == "codex") >= 4
    lim = next(d for g, d in evts if g == "limite")
    assert lim["voie"] == "claude-code" and lim["autres"]


def test_interruption_et_hors_sujet_ne_sont_pas_des_echecs(cfg, monkeypatch):
    etat = _remplir(cfg, 2, "r")
    sources = etat.a_faire()
    monkeypatch.setattr(travaux, "creer_moteur", lambda nom, c: Moteur(nom, lent=0))

    def faux(source, c, moteur, index, progres):
        if source == sources[0]:
            raise pipeline.Interrompu("Claude Code a échoué (code 3221225786) : ")
        raise pipeline.HorsSujet("opinion sans connaissance à garder")
    monkeypatch.setattr(pipeline, "traiter_un", faux)
    o = travaux.Ouvrier(lambda: cfg)
    o.lancer()
    o.attendre(10)
    assert etat.a_faire() == [sources[0]] and not etat.echecs()  # interrompue : reste à faire
    assert etat.statut_de(sources[1]) == "ignore"
    lignes = "\n".join(journal.lire(cfg.interne))
    assert "Interrompue" in lignes and "Hors sujet" in lignes


def test_anciens_echecs_d_interruption_remis(cfg):
    etat = _remplir(cfg, 1, "s")
    s = etat.a_faire()[0]
    etat.echoue(s, "Claude Code a échoué (code 3221225786) : ")
    assert travaux.Ouvrier.remettre_limites(etat) == 1 and etat.a_faire() == [s]


def test_ia_qui_dit_hors_sujet_ne_fait_pas_de_fiche(cfg, monkeypatch):
    from PIL import Image
    from reelcortex.images import ImageCle
    from reelcortex.recherche import Index
    from reelcortex.telechargement import Video
    from reelcortex.transcription import Transcription

    def imgs(v, d, du, n):
        f = d / "img_00.jpg"
        Image.new("RGB", (32, 18)).save(f)
        return [ImageCle(chemin=f, seconde=0.0)]
    monkeypatch.setattr(pipeline, "video_locale", lambda ch: Video(chemin=Path(ch), titre="Coup de gueule", duree=5))
    monkeypatch.setattr(pipeline.images, "extraire", imgs)
    monkeypatch.setattr(pipeline.transcription, "transcrire", lambda v, c: Transcription(texte="bla"))
    f = cfg.cerveau / "00_BOITE_DEPOT" / "02_VIDEOS_DEPOSEES_ICI" / "x.mp4"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"\0")

    class IA:
        def analyser(self, d, consigne, images):
            assert '"hors_sujet"' in consigne
            return {"hors_sujet": True, "raison_hors_sujet": "opinion"}
    with pytest.raises(pipeline.HorsSujet):
        pipeline.traiter_un(str(f), cfg, IA(), Index(cfg.interne / "index.sqlite"), progres=lambda e, t: None)
    assert not list((cfg.cerveau).rglob("*.md")) or all("Coup de gueule" not in p.read_text(encoding="utf-8")
                                                         for p in cfg.cerveau.rglob("*.md"))


def test_journal_masque_les_secrets_et_tourne(cfg, monkeypatch):
    journal.ecrire(cfg.interne, "ERREUR", "cookie=abc123 token: zz sk-abcdefghijklmnopqrstu fin")
    texte = "\n".join(journal.lire(cfg.interne))
    assert "abc123" not in texte and "sk-abcdefghij" not in texte and "[masqué]" in texte
    monkeypatch.setattr(journal, "TAILLE_MAX", 200)
    for i in range(20):
        journal.ecrire(cfg.interne, "INFO", f"ligne {i} " + "x" * 40)
    assert (cfg.interne / "journal.1.log").exists() and journal.lire(cfg.interne, 3)[-1].endswith("x" * 40)
    try:
        raise ValueError("boum")
    except ValueError as e:
        journal.exception(cfg.interne, "Essai", e)
    assert any("Traceback" in l or "ValueError" in l for l in journal.lire(cfg.interne, 20))


def test_api_journal_et_diagnostic(cfg):
    from fastapi.testclient import TestClient
    from reelcortex.serveur import creer_app
    c = TestClient(creer_app(cfg))
    H = {"X-S2B": "1"}
    assert c.post("/api/journal/diagnostic", json={"moteur": "factice"}, headers=H).json()["resume"].startswith("Le journal est vide")
    journal.ecrire(cfg.interne, "ERREUR", "Échec https://exemple.invalid/v : Claude Code a échoué (code 1)")
    d = c.get("/api/journal").json()
    assert d["erreurs"] == 1 and d["lignes"]
    r = c.post("/api/journal/diagnostic", json={"moteur": "factice"}, headers=H).json()
    assert r["gravite"] == "a_surveiller" and r["a_faire"] and r["moteur"] == "factice"
    assert c.post("/api/journal/diagnostic", json={"moteur": "rm"}, headers=H).status_code == 400
    assert c.post("/api/reglages", json={"moteur.paralleles": "claude-code,codex", "moteur.preparations": 2}, headers=H).status_code == 200
    assert c.post("/api/reglages", json={"moteur.preparations": 9}, headers=H).status_code == 400


def test_le_journal_des_fiches_n_arrete_jamais_une_voie(tmp_path, monkeypatch):
    """Vu en intégration sous Windows : deux voies créaient le journal au même instant, et l'une s'arrêtait pour de bon."""
    import builtins

    from reelcortex import structure
    (tmp_path / structure.JOURNAL).parent.mkdir(parents=True, exist_ok=True)
    fils = [threading.Thread(target=lambda k=k: [structure.journaliser(tmp_path, "ok", "", f"s{k}-{i}") for i in range(20)]) for k in range(6)]
    for f in fils:
        f.start()
    for f in fils:
        f.join()
    texte = (tmp_path / structure.JOURNAL).read_text(encoding="utf-8")
    assert texte.count("# Journal de traitement") == 1 and all(f"s{k}-{i} |" in texte for k in range(6) for i in range(20))
    vrai, refus = builtins.open, {"n": 3}

    def capricieux(f, *a, **k):
        if str(f).endswith(Path(structure.JOURNAL).name) and refus["n"]:
            refus["n"] -= 1
            raise PermissionError(13, "occupé")
        return vrai(f, *a, **k)
    monkeypatch.setattr(builtins, "open", capricieux)
    structure.journaliser(tmp_path, "ok", "", "apres-refus")
    refus["n"] = 99  # refusé pour de bon : une ligne manque, rien ne s'arrête
    structure.journaliser(tmp_path, "ok", "", "jamais")
    refus["n"] = 0
    assert "apres-refus" in (tmp_path / structure.JOURNAL).read_text(encoding="utf-8")


def test_lire_ce_qui_est_pris_pendant_qu_une_autre_voie_le_change(cfg):
    """TASK-136, vu en intégration sous Windows après la 0.11.25 : une des deux IA s'arrêtait pour de bon."""
    etat = _remplir(cfg, 40, "v")
    o = travaux.Ouvrier(lambda: cfg)
    o._partage = {"pris": {f"x{i}" for i in range(50)}, "verrou": threading.Lock()}
    vrai = etat.statut_de

    def statut_de(s):  # change l'ensemble partagé au milieu de la lecture, comme l'autre voie
        o._partage["pris"].add(f"y{len(o._partage['pris'])}")
        return vrai(s)
    etat.statut_de = statut_de
    assert etat.restants(o._pris()) == 40
    source = Path(travaux.__file__).read_text(encoding="utf-8")
    dehors = [l for l in source.splitlines() if 'P["pris"]' in l]
    assert len(dehors) == 3, dehors  # seulement dans `_prendre`, sous le verrou


def test_une_petite_panne_ne_termine_pas_une_voie(cfg, monkeypatch):
    cfg.data["moteur"]["paralleles"] = "claude-code,codex"
    etat = _remplir(cfg, 8, "w")
    monkeypatch.setattr(travaux, "creer_moteur", lambda nom, c: Moteur(nom, lent=0.02))
    faites, ecritures = [], []
    o, evts, faux = _ouvrier(cfg, faites, ecritures)
    monkeypatch.setattr(pipeline, "traiter_un", faux)
    vrai, pannes = pipeline.terminer, {"n": 3}

    def terminer(c, source):  # trois de suite, même sur la même voie : elle reprend chaque fois
        if len(faites) > 3 and pannes["n"]:
            pannes["n"] -= 1
            raise OSError("disque occupé")
        return vrai(c, source)
    monkeypatch.setattr(pipeline, "terminer", terminer)
    o.lancer()
    o.attendre(20)
    assert not etat.a_faire() and len(faites) == 8, [d.get("texte") for g, d in evts if g == "info"]
    assert pannes["n"] == 0 and not any("arrêtée" in str(d.get("texte")) for g, d in evts)
