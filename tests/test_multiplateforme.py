"""TASK-029 : dossiers par système, gestes système, son de l'ordi par OS, mises à jour (sans réseau réel)."""
from __future__ import annotations

import json
import urllib.error
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from reelcortex import cli, config, maj, son, systeme
from reelcortex.serveur import creer_app

from .aide_cerveau import cerveau_factice

ENTETES = {"X-S2B": "1"}


@pytest.fixture(autouse=True)
def isole(tmp_path, monkeypatch):
    """Aucun réglage de l'usager, aucun cache réel, et surtout aucun accès réseau."""
    for nom in ("S2B_DOSSIER_REGLAGES", "S2B_DOSSIER_CACHE", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "APPDATA",
                "LOCALAPPDATA"):
        monkeypatch.delenv(nom, raising=False)
    monkeypatch.setenv("S2B_DOSSIER_CACHE", str(tmp_path / "_cache"))
    monkeypatch.setenv("S2B_DOSSIER_REGLAGES", str(tmp_path / "_cfg"))
    monkeypatch.setenv("S2B_LANGUE", "fr")

    def interdit(url, delai):
        raise AssertionError(f"réseau interdit dans les tests : {url}")
    monkeypatch.setattr(maj, "_lire_url", interdit)
    maj.STATUT.update(etat="aucune", message="", sortie="")


# ---------- dossiers de l'usager
def test_dossiers_comme_avant_sous_windows_et_linux(tmp_path, monkeypatch):
    monkeypatch.delenv("S2B_DOSSIER_REGLAGES")
    monkeypatch.delenv("S2B_DOSSIER_CACHE")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    assert config.dossier_config_utilisateur("win32") == tmp_path / "Roaming" / "reelcortex"
    assert config.dossier_cache_utilisateur("win32") == tmp_path / "Local" / "reelcortex" / "Cache"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdgc"))
    assert config.dossier_config_utilisateur("linux") == tmp_path / "xdg" / "reelcortex"
    assert config.dossier_cache_utilisateur("linux") == tmp_path / "xdgc" / "reelcortex"
    monkeypatch.delenv("XDG_CONFIG_HOME")
    monkeypatch.setenv("HOME", str(tmp_path / "maison"))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "maison"))
    assert config.dossier_config_utilisateur("linux") == tmp_path / "maison" / ".config" / "reelcortex"


def test_macos_copie_l_ancien_dossier_sans_le_supprimer(tmp_path, monkeypatch):
    monkeypatch.delenv("S2B_DOSSIER_REGLAGES")
    maison = tmp_path / "maison"
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: maison))
    monkeypatch.setenv("HOME", str(maison))  # platformdirs lit HOME sous macOS
    ancien = maison / ".config" / "reelcortex"
    ancien.mkdir(parents=True)
    (ancien / "cerveau.txt").write_text("/chemin/synthetique", encoding="utf-8")
    nouveau = config.dossier_config_utilisateur("darwin")
    assert nouveau == maison / "Library" / "Application Support" / "reelcortex"
    assert (nouveau / "cerveau.txt").read_text(encoding="utf-8") == "/chemin/synthetique"
    assert (ancien / "cerveau.txt").exists()  # jamais supprimé
    # une seule fois : un changement dans le nouveau n'est pas écrasé par l'ancien
    (nouveau / "cerveau.txt").write_text("/nouveau", encoding="utf-8")
    config.dossier_config_utilisateur("darwin")
    assert (nouveau / "cerveau.txt").read_text(encoding="utf-8") == "/nouveau"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))  # un XDG explicite garde la priorité
    assert config.dossier_config_utilisateur("darwin") == tmp_path / "xdg" / "reelcortex"


def test_dossier_force_par_variable(tmp_path):
    assert config.dossier_config_utilisateur() == tmp_path / "_cfg"
    assert config.dossier_cache_utilisateur() == tmp_path / "_cache"


# ---------- gestes système
@pytest.mark.parametrize("plateforme,attendu", [
    ("win32", ["explorer", "/select,{f}"]),
    ("darwin", ["open", "-R", "{f}"]),
    ("linux", ["xdg-open", "{d}"]),
])
def test_montrer_dans_explorateur_par_os(tmp_path, plateforme, attendu):
    f = tmp_path / "a.md"
    f.write_text("x", encoding="utf-8")
    vus = []
    systeme.montrer_dans_explorateur(f, plateforme, lancer=vus.append)
    assert vus == [[a.format(f=f, d=tmp_path) for a in attendu]]


@pytest.mark.parametrize("plateforme,premier", [("win32", "explorer"), ("darwin", "open"), ("linux", "xdg-open")])
def test_ouvrir_document_par_os(tmp_path, plateforme, premier):
    vus = []
    systeme.ouvrir_document(tmp_path / "doc.pdf", plateforme, lancer=vus.append)
    assert vus[0][0] == premier and vus[0][-1] == str(tmp_path / "doc.pdf")


def test_choisir_dossier_replis(tmp_path):
    def casse(*_):
        raise RuntimeError("pas d'écran")
    assert systeme.choisir_dossier("T", tmp_path, essais=[casse, lambda *_: str(tmp_path)]) == str(tmp_path)
    assert systeme.choisir_dossier("T", tmp_path, essais=[lambda *_: ""]) is None  # annulé
    with pytest.raises(systeme.ChoixImpossible):
        systeme.choisir_dossier("T", tmp_path, essais=[casse])


def test_parcourir_sans_fenetre_dit_quoi_faire(tmp_path, monkeypatch):
    def impossible(*a, **k):
        raise systeme.ChoixImpossible("Fenêtre de choix indisponible : tape le chemin du dossier.")
    monkeypatch.setattr(systeme, "choisir_dossier", impossible)
    cl = TestClient(creer_app(cerveau_factice(tmp_path / "c", n=1)))
    r = cl.post("/api/cerveau/parcourir", headers=ENTETES)
    assert r.status_code == 501 and "tape le chemin" in r.json()["detail"]
    monkeypatch.setattr(systeme, "choisir_dossier", lambda *a, **k: str(tmp_path))
    assert cl.post("/api/projets/parcourir", headers=ENTETES).json() == {"chemin": str(tmp_path)}


# ---------- son de l'ordi
def test_source_monitor_de_la_sortie_par_defaut():
    sources = [{"id": "alsa_input.micro", "name": "Micro"},
               {"id": "autre.monitor", "name": "Monitor of Autre"},
               {"id": "alsa_output.hp.monitor", "name": "Monitor of Haut-parleurs"}]
    assert son.source_monitor("alsa_output.hp", "Haut-parleurs", sources)["id"] == "alsa_output.hp.monitor"
    assert son.source_monitor("inconnu", "Haut-parleurs", sources)["id"] == "alsa_output.hp.monitor"
    assert son.source_monitor("inconnu", "", sources)["id"] == "autre.monitor"
    assert son.source_monitor("x", "y", sources[:1]) is None


def test_son_raison_par_os(monkeypatch):
    assert son.raison_indisponible("win32") == "" and son.raison_indisponible("linux") == ""
    assert "BlackHole" in son.raison_indisponible("darwin")
    monkeypatch.setattr(son.sys, "platform", "darwin")
    ok, raison = son.Capteur().disponible()
    assert not ok and "micro" in raison


# ---------- mises à jour
def test_comparer_les_versions():
    assert maj.plus_recente("v0.2.0", "0.1.0") and maj.plus_recente("0.10.0", "0.9.9")
    assert maj.plus_recente("1.0.0", "1.0.0rc1") and not maj.plus_recente("1.0.0rc1", "1.0.0")
    assert not maj.plus_recente("0.1.0", "0.1.0") and not maj.plus_recente(None, "0.1.0")


def test_derniere_version_en_cache_24_h(tmp_path):
    appels = []

    def lire(url, delai):
        appels.append((url, delai))
        return {"tag_name": "v9.9.9", "html_url": "https://exemple.invalid/r", "published_at": "2026-12-01T00:00:00Z",
                "body": "Notes."}
    d = maj.derniere_version(lire=lire, maintenant=1000.0)
    assert d["version"] == "9.9.9" and d["tag"] == "v9.9.9" and d["source"] == "reseau"
    assert appels == [(maj.URL_API, 5.0)]
    assert maj.derniere_version(lire=lire, maintenant=1000.0 + 23 * 3600)["source"] == "cache"
    assert len(appels) == 1
    maj.derniere_version(lire=lire, maintenant=1000.0 + 25 * 3600)
    assert len(appels) == 2
    maj.derniere_version(lire=lire, forcer=True, maintenant=1000.0 + 25 * 3600)
    assert len(appels) == 3


def test_derniere_version_hors_ligne_jamais_bloquant(tmp_path):
    def hors_ligne(url, delai):
        raise OSError("réseau absent")
    d = maj.derniere_version(lire=hors_ligne, maintenant=10.0)
    assert d["version"] is None and "OSError" in d["erreur"]

    def absent(url, delai):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
    d = maj.derniere_version(lire=absent, forcer=True, maintenant=20.0)
    assert "aucune version publiée" in d["erreur"]
    # ce qu'on savait reste connu malgré une panne
    maj.derniere_version(lire=lambda u, t: {"tag_name": "v0.5.0"}, forcer=True, maintenant=30.0)
    d = maj.derniere_version(lire=hors_ligne, forcer=True, maintenant=40.0)
    assert d["version"] == "0.5.0" and d["erreur"]


def test_mode_installation(tmp_path):
    site = tmp_path / "env" / "lib" / "site-packages" / "reelcortex"
    site.mkdir(parents=True)
    env = tmp_path / "env"
    base = tmp_path / "base"
    (env / "uv-receipt.toml").write_text("[tool]\n", encoding="utf-8")
    assert maj.mode_installation(env, site, {}, base) == "uv"
    (env / "uv-receipt.toml").unlink()
    (env / "pipx_metadata.json").write_text("{}", encoding="utf-8")
    assert maj.mode_installation(env, site, {}, base) == "pipx"
    (env / "pipx_metadata.json").unlink()
    assert maj.mode_installation(env, site, {}, base) == "pip"
    assert maj.mode_installation(env, site, {}, env) == "systeme"
    depot = tmp_path / "depot"
    (depot / "reelcortex").mkdir(parents=True)
    (depot / "pyproject.toml").write_text("", encoding="utf-8")
    assert maj.mode_installation(env, depot / "reelcortex", {}, base) == "source"
    (depot / ".git").mkdir()
    assert maj.mode_installation(env, depot / "reelcortex", {}, base) == "git"
    assert maj.mode_installation(env, site, {"dir_info": {"editable": True}}, base) == "source"


def test_commandes_de_mise_a_jour(monkeypatch):
    monkeypatch.setattr(maj, "_trouver", lambda nom: f"/outils/{nom}")
    assert maj.commande_maj("uv", "v1.2.3") is None  # fichier publié inconnu : rien à lancer, jamais « la dernière du dépôt »
    url = "https://github.com/Sd-tech-Sol/reelcortex/releases/download/v1.2.3/reelcortex-1.2.3-py3-none-any.whl"
    monkeypatch.setitem(maj._ROUES, "v1.2.3", {"url": url, "sha256": "a" * 64})
    src = f"reelcortex @ {url}#sha256={'a' * 64}"
    assert maj.commande_maj("uv", "v1.2.3") == ["/outils/uv", "tool", "install", "--force", src]
    assert maj.commande_maj("pipx", "v1.2.3") == ["/outils/pipx", "install", "--force", src]
    assert maj.commande_maj("pip", "v1.2.3")[1:] == ["-m", "pip", "install", "--upgrade", src]
    assert maj.commande_maj("git", "v1.2.3") is None and maj.commande_maj("source", None) is None
    assert "git pull" in maj.instructions("git")
    monkeypatch.setattr(maj, "_trouver", lambda nom: None)
    assert maj.commande_maj("uv", "v1") is None and "introuvable" in maj.instructions("uv")


def test_le_fichier_de_la_version_est_verifie_avant_d_etre_installe(tmp_path, monkeypatch):
    """TASK-135 : uv n'avait rien vérifié avec une fausse empreinte. On la vérifie nous-mêmes, avant de fermer l'application."""
    import hashlib
    import io
    bon = b"une roue"
    nom = "reelcortex-9.9.9-py3-none-any.whl"
    piece = {"name": nom, "digest": "sha256:" + hashlib.sha256(bon).hexdigest(),
             "browser_download_url": f"https://github.com/Sd-tech-Sol/reelcortex/releases/download/v9.9.9/{nom}"}
    monkeypatch.setattr(maj, "_ROUES", {})
    d = maj.derniere_version(forcer=True, cache=tmp_path, lire=lambda u, t: {"tag_name": "v9.9.9", "assets": [piece]})
    assert d["roue"]["sha256"] in maj.source_de_version("v9.9.9")
    f = maj.telecharger_roue("v9.9.9", tmp_path / "maj", ouvrir=lambda *a, **k: io.BytesIO(bon))
    assert f.read_bytes() == bon and f.name == nom
    f.unlink()
    with pytest.raises(ValueError):
        maj.telecharger_roue("v9.9.9", tmp_path / "maj", ouvrir=lambda *a, **k: io.BytesIO(b"autre chose"))
    assert not list((tmp_path / "maj").iterdir())
    # empreinte absente, ou adresse d'ailleurs : version non identifiée
    for abime in ({**piece, "digest": None}, {**piece, "browser_download_url": "https://exemple.invalid/x.whl"}):
        assert maj._roue_publiee("v9.9.9", [abime]) is None
    monkeypatch.setattr(maj, "mode_installation", lambda: "pip")
    monkeypatch.setattr(maj, "_ROUES", {})
    r = maj.mettre_a_jour("v9.9.9", executer=lambda *a, **k: pytest.fail("rien ne doit être lancé"),
                          fermer=lambda: pytest.fail("l'application reste ouverte"))
    assert r["lance"] is False


def test_script_windows_attend_puis_relance():
    s = maj.script_windows(["C:\\uv.exe", "tool", "install", "--force", "x @ https://a/b.zip"], 4242,
                           ["C:\\py.exe", "-m", "reelcortex", "ouvrir"])
    assert 'PID eq 4242' in s and "goto attendre" in s
    assert '"x @ https://a/b.zip"' in s and 'start "" "C:\\py.exe" "-m" "reelcortex" "ouvrir"' in s
    assert s.endswith("\r\n")
    # caractères spéciaux de CMD dans un chemin : jamais interprétés
    s2 = maj.script_windows(["C:\\R&D\\100%\\uv.exe", "tool"], 1, None)
    assert '"C:\\R&D\\100%%\\uv.exe" "tool"' in s2


def test_mettre_a_jour_git_modifiee_ne_lance_rien(monkeypatch):
    monkeypatch.setattr(maj, "mode_installation", lambda: "git")
    monkeypatch.setattr(maj, "etat_git", lambda *a, **k: (False, "des fichiers ont été modifiés dans la copie git."))
    r = maj.mettre_a_jour("v9.9.9", executer=lambda *a, **k: pytest.fail("rien ne doit être lancé"))
    assert r["lance"] is False and "git pull" in r["instructions"] and "modifiés" in r["instructions"]


def _faux_git(sorties):
    """Faux git : chaque sous-commande répond (code, sortie) selon `sorties`."""
    import subprocess
    vus = []

    def executer(cmd, **kw):
        vus.append(cmd)
        code, sortie = sorties.get(cmd[3], (0, ""))
        return subprocess.CompletedProcess(cmd, code, sortie, "")
    return executer, vus


def test_etat_git_exige_branche_suivie_et_copie_propre(monkeypatch, tmp_path):
    monkeypatch.setattr(maj, "_trouver", lambda nom: "/outils/git")
    ex, vus = _faux_git({})
    assert maj.etat_git(tmp_path, ex) == (True, "")
    assert all(c[:3] == ["/outils/git", "-C", str(tmp_path)] for c in vus)  # lecture seulement
    assert {c[3] for c in vus} == {"symbolic-ref", "rev-parse", "status"}
    assert maj.etat_git(tmp_path, _faux_git({"symbolic-ref": (1, "")})[0])[0] is False      # tête détachée
    assert maj.etat_git(tmp_path, _faux_git({"rev-parse": (128, "")})[0])[0] is False       # pas de branche suivie
    pret, raison = maj.etat_git(tmp_path, _faux_git({"status": (0, " M reelcortex/maj.py")})[0])
    assert pret is False and "modifiés" in raison
    monkeypatch.setattr(maj, "_trouver", lambda nom: None)
    assert maj.etat_git(tmp_path, ex)[0] is False


def test_etapes_git_avance_seule_puis_reinstalle(monkeypatch, tmp_path):
    monkeypatch.setattr(maj, "_trouver", lambda nom: "/outils/git")
    etapes = maj.etapes_git(tmp_path, _faux_git({})[0])
    assert etapes[0] == ["/outils/git", "-C", str(tmp_path), "pull", "--ff-only"]
    assert etapes[1][1:4] == ["-m", "pip", "install"] and etapes[1][-2:] == ["-e", str(tmp_path)]
    assert maj.etapes_git(tmp_path, _faux_git({"status": (0, " M x")})[0]) is None


def test_mettre_a_jour_git_dans_un_fil(monkeypatch):
    import subprocess
    import time
    monkeypatch.setattr(maj, "mode_installation", lambda: "git")
    monkeypatch.setattr(maj, "etapes_git", lambda **k: [["git", "pull", "--ff-only"], ["py", "-m", "pip"]])
    vus = []

    def executer(cmd, **kw):
        vus.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")
    r = maj.mettre_a_jour("v9.9.9", executer=executer, plateforme="linux")
    assert r["lance"] and "git pull --ff-only" in r["commande"]
    for _ in range(200):
        if maj.STATUT["etat"] != "en_cours":
            break
        time.sleep(0.01)
    assert maj.STATUT["etat"] == "ok" and vus == [["git", "pull", "--ff-only"], ["py", "-m", "pip"]]


def test_mettre_a_jour_git_s_arrete_au_premier_echec(monkeypatch):
    import subprocess
    import time
    monkeypatch.setattr(maj, "mode_installation", lambda: "git")
    monkeypatch.setattr(maj, "etapes_git", lambda **k: [["git", "pull", "--ff-only"], ["py", "-m", "pip"]])
    vus = []

    def executer(cmd, **kw):
        vus.append(cmd)
        return subprocess.CompletedProcess(cmd, 1, "", "fatal: Not possible to fast-forward")
    maj.mettre_a_jour("v9.9.9", executer=executer, plateforme="linux")
    for _ in range(200):
        if maj.STATUT["etat"] != "en_cours":
            break
        time.sleep(0.01)
    assert maj.STATUT["etat"] == "echec" and vus == [["git", "pull", "--ff-only"]]
    assert "fast-forward" in maj.STATUT["sortie"]


def test_script_windows_plusieurs_etapes():
    s = maj.script_windows([["C:\\git.exe", "-C", "C:\\rc", "pull", "--ff-only"], ["C:\\py.exe", "-m", "pip"]], 7, None)
    assert s.count("if errorlevel 1 goto echec") == 2
    assert s.index('"pull" "--ff-only"') < s.index('"-m" "pip"')


def test_mettre_a_jour_pip_dans_un_fil(monkeypatch):
    import subprocess
    import time
    monkeypatch.setattr(maj, "mode_installation", lambda: "pip")
    monkeypatch.setattr(maj, "telecharger_roue", lambda tag: f"/cache/reelcortex-{tag[1:]}.whl")
    monkeypatch.setitem(maj._ROUES, "v9.9.9", {"url": "https://exemple.invalid/x.whl", "sha256": "a" * 64})
    vus = []

    def executer(cmd, **kw):
        vus.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "installé", "")
    r = maj.mettre_a_jour("v9.9.9", executer=executer, plateforme="linux")
    assert r["lance"] and not r["relance"]
    for _ in range(200):
        if maj.STATUT["etat"] != "en_cours":
            break
        time.sleep(0.01)
    assert maj.STATUT["etat"] == "ok" and vus[0][-1] == "/cache/reelcortex-9.9.9.whl"


def test_mettre_a_jour_windows_passe_par_un_script(monkeypatch, tmp_path):
    monkeypatch.setattr(maj, "mode_installation", lambda: "pip")
    monkeypatch.setattr(maj, "telecharger_roue", lambda tag: f"/cache/reelcortex-{tag[1:]}.whl")
    monkeypatch.setitem(maj._ROUES, "v9.9.9", {"url": "https://exemple.invalid/x.whl", "sha256": "a" * 64})
    monkeypatch.setattr(maj.tempfile, "gettempdir", lambda: str(tmp_path))
    lances, fermes = [], []
    r = maj.mettre_a_jour("v9.9.9", executer=lances.append, plateforme="win32", fermer=lambda: fermes.append(1))
    assert r["lance"] and r["relance"] and fermes == [1]
    assert lances[0].suffix == ".cmd" and "reelcortex-9.9.9.whl" in lances[0].read_text(encoding="utf-8")


# ---------- API et ligne de commande
def _faux_reseau(monkeypatch, tag="v99.0.0"):
    monkeypatch.setattr(maj, "_lire_url", lambda url, delai: {"tag_name": tag, "html_url": "https://exemple.invalid"})


def test_api_version(tmp_path, monkeypatch):
    _faux_reseau(monkeypatch)
    cfg = cerveau_factice(tmp_path / "c", n=1)
    cl = TestClient(creer_app(cfg))
    d = cl.get("/api/version").json()
    assert d["version"] == maj.__version__ and d["derniere"] == "99.0.0" and d["nouvelle"] and d["reglable"]
    assert d["mode"] in ("git", "source", "uv", "pipx", "pip", "systeme")
    # désactivé : aucune requête
    assert cl.post("/api/reglages", json={"general.verifier_mises_a_jour": False}, headers=ENTETES).status_code == 200
    monkeypatch.setattr(maj, "_lire_url", lambda u, t: pytest.fail("vérification désactivée"))
    (tmp_path / "_cache" / maj.FICHIER_CACHE).unlink()
    d = cl.get("/api/version").json()
    assert d["verifier"] is False and d["derniere"] is None and not d["nouvelle"]


def test_api_maj_protegee_et_sans_effet_sur_une_copie_git(tmp_path, monkeypatch):
    _faux_reseau(monkeypatch)
    monkeypatch.setattr(maj, "mode_installation", lambda: "git")
    monkeypatch.setattr(maj, "etat_git", lambda *a, **k: (False, "des fichiers ont été modifiés dans la copie git."))
    cl = TestClient(creer_app(cerveau_factice(tmp_path / "c", n=1)))
    assert cl.post("/api/maj").status_code == 403  # sans l'en-tête maison
    assert cl.post("/api/maj", headers={**ENTETES, "Origin": "https://exemple.invalid"}).status_code == 403
    r = cl.post("/api/maj", headers=ENTETES).json()
    assert r["lance"] is False and "git pull" in r["instructions"]
    assert cl.get("/api/maj").json()["etat"] == "aucune"


def test_api_maj_deja_a_jour(tmp_path, monkeypatch):
    _faux_reseau(monkeypatch, tag="v0.0.1")
    cl = TestClient(creer_app(cerveau_factice(tmp_path / "c", n=1)))
    r = cl.post("/api/maj", headers=ENTETES).json()
    assert r["lance"] is False and "Déjà à jour" in r["message"]


def test_cli_version(capsys, monkeypatch):
    _faux_reseau(monkeypatch)
    assert cli.main(["version"]) == 0
    sortie = capsys.readouterr().out
    assert f"ReelCortex {maj.__version__}" in sortie and "99.0.0" in sortie
    assert cli.main(["version", "--hors-ligne"]) == 0


def test_cli_maj_verifier_seulement(capsys, monkeypatch):
    _faux_reseau(monkeypatch)
    monkeypatch.setattr(maj, "etat_git", lambda *a, **k: (True, ""))  # lecture de l'état git : pas une mise à jour
    monkeypatch.setattr(cli.subprocess, "run", lambda *a, **k: pytest.fail("rien ne doit être lancé"))
    assert cli.main(["update", "--verifier"]) == 0
    assert "99.0.0" in capsys.readouterr().out


def test_politiques_chrome_identiques_au_reg():
    """Les politiques JSON (Linux) et le script macOS donnent les mêmes adresses que le .reg Windows."""
    racine = Path(__file__).resolve().parent.parent / "outils" / "chrome"
    reg = (racine / "VEILLE_PLEIN_ECRAN.reg").read_bytes().decode("utf-16")
    pol = json.loads((racine / "linux" / "reelcortex_veille.json").read_text(encoding="utf-8"))
    for cle in ("AutomaticFullscreenAllowedForUrls", "PopupsAllowedForUrls", "WindowManagementAllowedForUrls"):
        assert cle in reg
        for url in pol[cle]:
            assert f'"{url}"' in reg
    mac = (racine / "macos" / "veille_plein_ecran.sh").read_text(encoding="utf-8")
    assert all(cle in mac for cle in pol) and "http://127.0.0.1:8765" in mac


def test_etiquette_douteuse_ignoree():
    from reelcortex import maj
    assert maj.ETIQUETTE_SURE.fullmatch("v0.2.0")
    assert maj.ETIQUETTE_SURE.fullmatch("v1.2.3-beta.1")
    for mauvais in ("v1.0 & calc", "v1.0\"; rm -rf /", "main", "../x"):
        assert not maj.ETIQUETTE_SURE.fullmatch(mauvais)
        assert maj.source_de_version(mauvais) is None
        with pytest.raises(ValueError):
            maj.archive_de_version(mauvais)


def test_ancien_nom_shorts2brain_copie_une_fois(tmp_path, monkeypatch):
    # 0.3.0 : shorts2brain → ReelCortex. Les réglages de l'ancien dossier sont copiés une fois, jamais supprimés.
    monkeypatch.delenv("S2B_DOSSIER_REGLAGES")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    ancien = tmp_path / "Roaming" / "shorts2brain"
    ancien.mkdir(parents=True)
    (ancien / "cerveau.txt").write_text("C:/cerveau/synthetique", encoding="utf-8")
    nouveau = config.dossier_config_utilisateur("win32")
    assert nouveau == tmp_path / "Roaming" / "reelcortex"
    assert (nouveau / "cerveau.txt").read_text(encoding="utf-8") == "C:/cerveau/synthetique"
    assert (ancien / "cerveau.txt").exists()
    (nouveau / "cerveau.txt").write_text("autre", encoding="utf-8")
    config.dossier_config_utilisateur("win32")
    assert (nouveau / "cerveau.txt").read_text(encoding="utf-8") == "autre"


def test_les_tests_ne_touchent_jamais_les_vrais_reglages():
    """Incident 2026-12-10 : la suite lancée sur le PC de OWNER avait remplacé son cerveau mémorisé. Chaque test a ses
    propres réglages, dans un dossier temporaire, quel que soit le système."""
    import tempfile
    from pathlib import Path

    from reelcortex import config
    tmp = Path(tempfile.gettempdir()).resolve()
    for plateforme in ("win32", "linux", "darwin"):
        assert tmp in config.dossier_config_utilisateur(plateforme).resolve().parents, plateforme
    assert tmp in config.dossier_cache_utilisateur().resolve().parents


def test_le_code_se_lit_avec_python_3_11():
    """La plus vieille version promise (3.11) refuse les mêmes guillemets dans une f-string et dans son {…}."""
    import shutil
    import subprocess

    py = shutil.which("python3.11")
    if not py:
        pytest.skip("Python 3.11 absent de cet ordinateur (la CI le couvre)")
    racine = Path(cli.__file__).parent
    code = "import sys\nfor f in sys.argv[1:]: compile(open(f, encoding='utf-8').read(), f, 'exec')"
    r = subprocess.run([py, "-c", code, *map(str, sorted(racine.glob("*.py")))], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-600:]
