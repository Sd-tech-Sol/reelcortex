"""Limite d'utilisation de l'IA : pas un échec, reprise toute seule, relève, travail déjà fait gardé (synthétique)."""
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from PIL import Image

from reelcortex import moteurs, pipeline, travaux
from reelcortex.etat import Etat
from reelcortex.images import ImageCle
from reelcortex.moteurs import Codex, ClaudeCode, Factice, LimiteAtteinte, _heure_reprise, detecter_limite, leger
from reelcortex.recherche import Index
from reelcortex.telechargement import Video
from reelcortex.transcription import Transcription

MSG_CODEX = ("ERROR: You’ve hit your usage limit. Upgrade to Pro (https://chatgpt.com/explore/pro), visit "
             "https://chatgpt.com/settings/usage to purchase more credits or try again at 5:17 AM.")
MSG_CLAUDE = "You've hit your 5-hour limit · resets 4:20am (Europe/Paris) · out of usage credits"


def test_messages_reels_reconnus_et_heure_lue():
    n = datetime(2026, 11, 28, 4, 10)
    assert _heure_reprise(MSG_CODEX, n) == datetime(2026, 11, 28, 5, 18)
    assert _heure_reprise(MSG_CLAUDE, n) == datetime(2026, 11, 28, 4, 21)
    assert _heure_reprise("You've hit your limit · resets 3pm", n) == datetime(2026, 11, 28, 15, 1)
    assert _heure_reprise("limit · resets 4am", n) == datetime(2026, 11, 29, 4, 1)  # déjà passé : demain
    assert _heure_reprise("rate limit, try again in 2 hours 5 minutes", n) == n + timedelta(hours=2, minutes=6)
    assert detecter_limite("Codex", MSG_CODEX).moteur == "Codex"
    assert detecter_limite("Claude Code", "Le JSON est invalide") is None
    sans_heure = detecter_limite("Claude Code", "Rate limit reached")
    assert sans_heure and sans_heure.reprise > datetime.now()  # heure estimée


def test_codex_ne_cherche_que_dans_ses_lignes_erreur(tmp_path, monkeypatch):
    """Codex réimprime la consigne (qui peut contenir « quota ») : seule une vraie ligne ERROR compte."""
    import subprocess

    class R:
        def __init__(self, code, err):
            self.returncode, self.stderr, self.stdout = code, err, ""
    c = Codex({})
    monkeypatch.setattr(c, "verifier", lambda: "codex")
    monkeypatch.setattr(moteurs, "executer", lambda *a, **k: R(1, '"contenu_markdown": "quota de pêche"\n' + MSG_CODEX))
    with pytest.raises(LimiteAtteinte) as e:
        c._executer(tmp_path, "x", [], 10)
    assert e.value.reprise.minute == 18
    monkeypatch.setattr(moteurs, "executer", lambda *a, **k: R(1, 'consigne : quota de pêche\nERROR: boom'))
    with pytest.raises(Exception) as e2:
        c._executer(tmp_path, "x", [], 10)
    assert not isinstance(e2.value, LimiteAtteinte)


def test_force_de_pensee_et_version_legere(monkeypatch, tmp_path):
    import subprocess
    vu = {}

    class R:
        returncode, stderr, stdout = 0, "", '{"result": "{\\"ok\\": 1}"}'

    def faux_run(cmd, delai=None, **k):
        vu["cmd"], vu["env"] = cmd, k.get("env")
        return R()
    monkeypatch.setattr(moteurs, "executer", faux_run)
    c = ClaudeCode({"modele": "opus", "effort": "high", "modele_leger": "haiku", "effort_leger": "low"})
    monkeypatch.setattr(c, "verifier", lambda: "claude")
    c.analyser(tmp_path, "consigne", [])
    assert vu["env"]["CLAUDE_CODE_EFFORT_LEVEL"] == "high" and "opus" in vu["cmd"]
    l = leger(c)
    monkeypatch.setattr(l, "verifier", lambda: "claude")
    l.analyser(tmp_path, "consigne", [])
    assert vu["env"]["CLAUDE_CODE_EFFORT_LEVEL"] == "low" and "haiku" in vu["cmd"]
    assert c.modele == "opus"  # l'original n'est pas touché
    assert leger(ClaudeCode({})) is not None and ClaudeCode({})._env() is None  # sans réglage : rien d'imposé
    x = Codex({"effort": "xhigh"})
    monkeypatch.setattr(x, "verifier", lambda: "codex")
    (tmp_path / "reponse_codex.txt").write_text("{}", encoding="utf-8")
    x._executer(tmp_path, "c", [], 10)
    assert 'model_reasoning_effort="xhigh"' in vu["cmd"]
    assert leger(Factice()).__class__ is Factice


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    from reelcortex.serveur import preparer_cerveau
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "_cfg"))
    racine = tmp_path / "cerveau"
    racine.mkdir()
    return preparer_cerveau(racine)


class Epuise:
    """Moteur dont l'abonnement est épuisé."""
    def __init__(self, nom="Claude Code", dans_s=0.0):
        self.nom, self.dans_s, self.appels = nom, dans_s, 0

    def verifier(self):
        return "ok"

    def analyser(self, dossier, consigne, images):
        self.appels += 1
        raise LimiteAtteinte(self.nom, "You've hit your limit", datetime.now() + timedelta(seconds=self.dans_s))


class Pret:
    """Moteur qui répond."""
    def __init__(self, nom="claude-code"):
        self.nom = nom

    def verifier(self):
        return "ok"

    def analyser(self, dossier, consigne, images):
        return {}


def _ouvrier(cfg, moteurs: dict, faites: list):
    o = travaux.Ouvrier(lambda: cfg)
    evts = []
    publier = o.publier
    o.publier = lambda genre, **d: (evts.append((genre, d)), publier(genre, **d))

    def faux_traiter(source, c, moteur, index, progres):
        moteur.analyser(None, "", [])  # lève la limite si épuisé
        f = cfg.cerveau / "04_IA_TECHNOLOGIE" / f"{len(faites)}.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text('---\ntitre: "x"\n---\n', encoding="utf-8")
        faites.append((source, getattr(moteur, "nom", "factice")))
        return f
    return o, evts, faux_traiter


def test_limite_sans_releve_attend_puis_reprend_sans_echec(cfg, monkeypatch):
    etat = Etat(cfg.interne / "etat.sqlite")
    for i in range(2):
        etat.ajouter(f"https://www.youtube.com/shorts/aaaaaaaaaa{i}")
    faites = []
    principal = Epuise(dans_s=1.5)
    appels = {"n": 0}

    def creer(nom, c):  # épuisé au premier essai, rechargé ensuite
        appels["n"] += 1
        return principal if appels["n"] == 1 else Pret()
    monkeypatch.setattr(travaux, "creer_moteur", creer)
    o, evts, faux = _ouvrier(cfg, {}, faites)
    monkeypatch.setattr(pipeline, "traiter_un", faux)
    o.lancer()
    o.attendre(20)
    genres = [g for g, _ in evts]
    assert "limite" in genres and "attente" in genres
    assert len(faites) == 2 and not etat.echecs()  # rien en échec, tout fait après la reprise
    assert o.statut["echecs"] == 0


def test_limite_avec_releve_bascule_puis_revient_au_principal(cfg, monkeypatch):
    cfg.data["moteur"]["releve"] = "codex"
    etat = Etat(cfg.interne / "etat.sqlite")
    for i in range(3):
        etat.ajouter(f"https://www.youtube.com/shorts/bbbbbbbbbb{i}")
    faites = []
    principal = Epuise("Claude Code", dans_s=3600)

    monkeypatch.setattr(travaux, "creer_moteur", lambda nom, c: principal if nom == "claude-code" else Pret("codex"))
    o, evts, faux = _ouvrier(cfg, {}, faites)
    monkeypatch.setattr(pipeline, "traiter_un", faux)
    o.lancer()
    o.attendre(20)
    assert [m for _, m in faites] == ["codex"] * 3 and not etat.echecs()
    lim = next(d for g, d in evts if g == "limite")
    assert lim["releve"] == "codex"
    assert any(g == "info" and "codex" in d.get("texte", "") for g, d in evts)


def test_pause_pendant_l_attente(cfg, monkeypatch):
    etat = Etat(cfg.interne / "etat.sqlite")
    etat.ajouter("https://www.youtube.com/shorts/cccccccccc0")
    monkeypatch.setattr(travaux, "creer_moteur", lambda nom, c: Epuise(dans_s=3600))
    o, evts, faux = _ouvrier(cfg, {}, [])
    monkeypatch.setattr(pipeline, "traiter_un", faux)
    o.lancer()
    import time
    for _ in range(100):
        if any(g == "attente" for g, _ in evts):
            break
        time.sleep(0.05)
    assert "reprise" in o.statut["texte"]
    o.arreter()
    o.attendre(5)
    assert not o.actif() and etat.a_faire() == ["https://www.youtube.com/shorts/cccccccccc0"]


def test_anciens_echecs_de_limite_remis_dans_la_file(cfg):
    etat = Etat(cfg.interne / "etat.sqlite")
    etat.ajouter("https://www.youtube.com/shorts/dddddddddd0")
    etat.ajouter("https://www.youtube.com/shorts/dddddddddd1")
    etat.echoue("https://www.youtube.com/shorts/dddddddddd0", "Claude Code : " + MSG_CLAUDE)
    etat.echoue("https://www.youtube.com/shorts/dddddddddd1", "La vidéo n'existe plus.")
    assert travaux.Ouvrier.remettre_limites(etat) == 1
    assert [e["source"] for e in etat.echecs()] == ["https://www.youtube.com/shorts/dddddddddd1"]


def test_preparation_gardee_puis_reprise_sans_retelecharger(cfg, monkeypatch):
    compte = {"transcrire": 0, "images": 0}

    def fausses_images(video, dossier, duree, n):
        compte["images"] += 1
        f = dossier / "img_00.jpg"
        Image.new("RGB", (64, 36), (10, 90, 160)).save(f)
        return [ImageCle(chemin=f, seconde=1.0)]

    def transcrire(v, c):
        compte["transcrire"] += 1
        return Transcription(texte="Un nœud pour la bâche.", langue="fr", segments=[(0.0, 1.0, "Un nœud")])
    monkeypatch.setattr(pipeline, "video_locale", lambda ch: Video(chemin=Path(ch), titre="Noeud bache", duree=6))
    monkeypatch.setattr(pipeline.images, "extraire", fausses_images)
    monkeypatch.setattr(pipeline.transcription, "transcrire", transcrire)
    f = cfg.cerveau / "00_BOITE_DEPOT" / "02_VIDEOS_DEPOSEES_ICI" / "noeud.mp4"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"\x00video")
    index = Index(cfg.interne / "index.sqlite")
    with pytest.raises(LimiteAtteinte):
        pipeline.traiter_un(str(f), cfg, Epuise(), index, progres=lambda e, t: None)
    prep = pipeline.dossier_preparation(cfg, str(f))
    assert (prep / "preparation.json").exists()
    messages = []
    fiche = pipeline.traiter_un(str(f), cfg, Factice(), index, progres=lambda e, t: messages.append(t))
    assert fiche.exists() and compte == {"transcrire": 1, "images": 1}  # rien refait
    assert any("reprise" in m for m in messages)
    assert not (prep / "preparation.json").exists() and not (prep / "travail").exists()  # nettoyée après la fiche
    pipeline.terminer(cfg, str(f))
    assert not prep.exists()


def test_reglages_releve_et_force(cfg):
    from fastapi.testclient import TestClient
    from reelcortex.serveur import creer_app
    c = TestClient(creer_app(cfg))
    H = {"X-S2B": "1"}
    assert c.post("/api/reglages", json={"moteur.releve": "codex,ollama", "claude_code.effort": "medium",
                                         "codex.effort_leger": "low", "claude_code.modele_leger": "haiku"},
                  headers=H).status_code == 200
    assert c.post("/api/reglages", json={"moteur.releve": "rm -rf"}, headers=H).status_code == 400
    assert c.post("/api/reglages", json={"claude_code.effort": "ultra"}, headers=H).status_code == 400
    v = c.get("/api/reglages").json()["valeurs"]
    assert v["moteur.releve"] == "codex,ollama" and v["claude_code.effort"] == "medium"


def test_retour_au_principal_quand_il_est_recharge(cfg, monkeypatch):
    import time
    cfg.data["moteur"]["releve"] = "codex"
    etat = Etat(cfg.interne / "etat.sqlite")
    for i in range(6):
        etat.ajouter(f"https://www.youtube.com/shorts/eeeeeeeeee{i}")
    faites, appels = [], {"claude-code": 0}

    class Lent(Pret):
        def analyser(self, dossier, consigne, images):
            time.sleep(0.25)
            return {}

    def creer(nom, c):
        if nom == "claude-code":
            appels["claude-code"] += 1
            return Epuise("Claude Code", dans_s=0.6) if appels["claude-code"] == 1 else Pret("claude-code")
        return Lent("codex")
    monkeypatch.setattr(travaux, "creer_moteur", creer)
    o, evts, faux = _ouvrier(cfg, {}, faites)
    monkeypatch.setattr(pipeline, "traiter_un", faux)
    o.lancer()
    o.attendre(20)
    moteurs = [m for _, m in faites]
    assert len(moteurs) == 6 and moteurs[0] == "codex" and moteurs[-1] == "claude-code", moteurs


def test_executer_tue_tout_l_arbre_au_delai():
    """Un lanceur qui démarre un sous-processus gardant les tuyaux ouverts ne fige plus le traitement."""
    import subprocess
    import sys
    import time
    if sys.platform == "win32":
        pytest.skip("vérifié par le cas POSIX; Windows passe par taskkill /T")
    debut = time.time()
    with pytest.raises(subprocess.TimeoutExpired):
        moteurs.executer(["sh", "-c", "sleep 60 & sleep 60"], 1)
    assert time.time() - debut < 15
    r = moteurs.executer([sys.executable, "-c", "import sys; print(sys.stdin.read().upper())"], 10, input="allo")
    assert r.returncode == 0 and r.stdout.strip() == "ALLO"


def test_verrou_bat_et_perime_sans_battement(cfg, monkeypatch):
    import os
    import time
    monkeypatch.setattr(pipeline, "BATTEMENT_S", 0.05)
    f = cfg.interne / pipeline.VERROU
    with pipeline.verrou_traitement(cfg) as avance:
        os.utime(f, (time.time() - 120, time.time() - 120))
        time.sleep(0.3)
        assert time.time() - f.stat().st_mtime < 5  # le battement l'a rafraîchi
        with pytest.raises(pipeline.DejaEnCours) as e:
            with pipeline.verrou_traitement(cfg):
                pass
        assert "depuis" in str(e.value) and "signe de vie" in str(e.value)
        avance()
    assert not f.exists()
    # verrou orphelin (programme tué) sans battement depuis plus de 3 min : remplacé
    f.write_text("24828", encoding="utf-8")
    os.utime(f, (time.time() - 4 * 60, time.time() - 4 * 60))
    with pipeline.verrou_traitement(cfg):
        assert "pid" in f.read_text(encoding="utf-8")


def test_verrou_cesse_de_battre_si_plus_rien_n_avance(cfg, monkeypatch):
    import os
    import time
    monkeypatch.setattr(pipeline, "BATTEMENT_S", 0.05)
    monkeypatch.setattr(pipeline, "SANS_PROGRES_S", 0.2)
    f = cfg.interne / pipeline.VERROU
    with pipeline.verrou_traitement(cfg):
        time.sleep(0.4)
        os.utime(f, (time.time() - 100, time.time() - 100))
        time.sleep(0.3)
        assert time.time() - f.stat().st_mtime > 90  # coincé : plus de battement, le verrou va périmer
