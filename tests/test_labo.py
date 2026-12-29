"""Labo des mutations (TASK-033, corrigé après REVIEW-TASK-033) : copie, agent, copie figée, contrôle, tests dans un
conteneur, intégration et annulation sûres — agent et conteneur simulés."""
import io
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from reelcortex import conteneur, immunitaire, labo, mutations
from reelcortex.config import Config


def _programme(racine: Path) -> Path:
    (racine / "reelcortex").mkdir(parents=True)
    (racine / "reelcortex" / "__init__.py").write_text('__version__ = "0.0.1"\n', encoding="utf-8", newline="\n")
    (racine / "reelcortex" / "outil.py").write_text("def bonjour():\n    return 'bonjour'\n", encoding="utf-8", newline="\n")
    (racine / "tests").mkdir()
    (racine / "tests" / "test_outil.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8", newline="\n")
    (racine / "pyproject.toml").write_text('[build-system]\nrequires = ["setuptools>=77"]\n\n[project]\n'
                                          'name = "reelcortex"\ndependencies = ["pillow>=10"]\n', encoding="utf-8", newline="\n")
    return racine


def _cerveau(tmp_path: Path, ident="m1", statut="approuvee", genre="outil") -> Config:
    cfg = Config.charger(tmp_path / "cerveau")
    cfg.data["labo"] = {"agent": "commande", "commande": ["agent-simule", "{dossier}", "{consigne}"],
                        "commande_non_isolee": True}
    mutations._sauver(cfg, {"id": ident, "statut": statut, "genre": genre, "titre": "Dire bonsoir",
                            "idee": "Ajouter une fonction bonsoir", "pour_le_cerveau": "Plus poli",
                            "sante": {"verdict": "Non analysé", "rapports": []}, "historique": []})
    return cfg


def _fini(stdout="ok", code=0):
    return subprocess.CompletedProcess(args=[], returncode=code, stdout=stdout, stderr="")


def _agent(modif):
    def executer(cmd, delai, cwd=None, **kw):
        assert cmd[0] == "agent-simule" and cmd[1] == cwd
        assert Path(cmd[2]).name == "CONSIGNE_LABO.md" and Path(cmd[2]).is_file()
        code = Path(cwd)
        modif(code)
        (code / "RESUME_AGENT.md").write_text("J'ai ajouté bonsoir().", encoding="utf-8", newline="\n")
        return _fini()
    return executer


def _ajoute_bonsoir(code: Path):
    f = code / "reelcortex" / "outil.py"
    f.write_text(f.read_text(encoding="utf-8") + "\n\ndef bonsoir():\n    return 'bonsoir'\n", encoding="utf-8", newline="\n")
    (code / "tests" / "test_bonsoir.py").write_text("def test_bonsoir():\n    assert True\n", encoding="utf-8", newline="\n")


def _montages(cmd):
    return dict(m.split(",dst=")[1].split(",")[0:1] + [m.split("src=")[1].split(",dst=")[0]]
                for m in (cmd[i + 1] for i, x in enumerate(cmd) if x == "--mount"))


def sortie_conteneur(origine="1 passed in 0.10s", reference="1 passed in 0.10s", code_ref=0,
                     nouveaux="1 passed in 0.05s", code_n=0, code_base=0):
    """Sortie du script en trois temps (conteneur.SCRIPT_TESTS)."""
    texte = f"S2B_BASE_DEBUT\n{origine}\nS2B_BASE_CODE: {code_base}\nS2B_REFERENCE_DEBUT\n{reference}\n" \
            f"S2B_REFERENCE_CODE: {code_ref}\n"
    if nouveaux:
        texte += f"S2B_NOUVEAUX_DEBUT\n{nouveaux}\n"
    return texte + f"S2B_NOUVEAUX_CODE: {code_n}\n", int(bool(code_ref or code_n))


def _roue_de(arbre: Path, cible: Path, extra: dict | None = None) -> Path:
    cible.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(cible, "w") as z:
        for f in sorted((arbre / "reelcortex").rglob("*")):
            if f.is_file():
                z.write(f, "reelcortex/" + f.relative_to(arbre / "reelcortex").as_posix())
        z.writestr("reelcortex-0.0.1.dist-info/METADATA", "Name: reelcortex\n")
        for nom, contenu in (extra or {}).items():
            z.writestr(nom, contenu)
    return cible


def _installer_roue(roue: str | Path, site: Path) -> None:
    """Ce que fait pip --no-deps --force-reinstall : le dossier du paquet devient exactement celui de la roue."""
    if site.exists():
        import shutil
        shutil.rmtree(site)
    site.mkdir(parents=True)
    with zipfile.ZipFile(roue) as z:
        for n in z.namelist():
            if n.startswith("reelcortex/"):
                (site / n[len("reelcortex/"):]).parent.mkdir(parents=True, exist_ok=True)
                (site / n[len("reelcortex/"):]).write_bytes(z.read(n))


class Conteneur:
    """Docker simulé : vérifie l'isolement demandé et rejoue une sortie pytest."""

    def __init__(self, sortie=None, code=None, extra_roue=None, paquet_teste=True, telechargement=None,
                 image_absente=False, inventaire_manque=(), **kw):
        self.sortie, self.code = sortie_conteneur(**kw) if sortie is None else (sortie, code or 0)
        self.lances, self.extra_roue, self.paquet_teste = [], extra_roue, paquet_teste
        self.telechargement, self.demandes, self.contraintes_image = telechargement, [], []
        self.image_absente, self.inventaire_manque, self.exigences_image = image_absente, set(inventaire_manque), []

    def __call__(self, cmd, delai, **kw):
        assert cmd[0] == "docker-simule" and "env" not in kw  # aucune variable de l'usager transmise
        if cmd[1:3] == ["image", "inspect"]:
            return _fini("", 1) if self.image_absente and "--format" not in cmd else _fini("sha256:image-simulee")
        if cmd[1] == "build":
            self.contraintes_image.append((Path(cmd[-1]) / "contraintes.txt").read_text(encoding="utf-8"))
            self.exigences_image.append((Path(cmd[-1]) / "exigences.txt").read_text(encoding="utf-8"))
            return _fini()
        if cmd[1] == "rm":
            return _fini()
        assert cmd[1] == "run"
        self.lances.append(cmd)
        if conteneur.SCRIPT_INVENTAIRE in cmd:  # l'image contient ce qu'on lui a DEMANDÉ (pas les contraintes)
            assert cmd[cmd.index("--network") + 1] == "none" and "--mount" not in cmd
            import json as _json
            pins = dict(x.split("==", 1) for x in (self.exigences_image[-1] if self.exigences_image else "").split()
                        if "==" in x and ";" not in x)
            pins = {k: v for k, v in pins.items() if k not in self.inventaire_manque}
            return _fini("S2B_INVENTAIRE " + _json.dumps(pins))
        if "download" in cmd:  # le seul conteneur avec réseau : aucun code de la mutation n'y est monté
            assert "--network" not in cmd and "--read-only" in cmd and cmd[cmd.index("--cap-drop") + 1] == "ALL"
            mont = _montages(cmd)
            assert set(mont) <= {"/in", "/out", "/ca"} and any(m.endswith("dst=/in,readonly") for m in
                                                                 (cmd[i + 1] for i, x in enumerate(cmd) if x == "--mount"))
            assert {"--only-binary", "--python-version", "--platform", "-c"} <= set(cmd)
            demandes = (Path(mont["/in"]) / "exigences.txt").read_text(encoding="utf-8").split()
            self.demandes.append(demandes)
            return self.telechargement(demandes, Path(mont["/out"])) if self.telechargement else _fini()
        assert cmd[cmd.index("--network") + 1] == "none" and "--read-only" in cmd
        assert cmd[cmd.index("--cap-drop") + 1] == "ALL" and "no-new-privileges" in cmd
        assert cmd[cmd.index("--user") + 1] == "65534:65534"
        mont = _montages(cmd)
        montages = [cmd[i + 1] for i, x in enumerate(cmd) if x == "--mount"]
        ecrivables = [m for m in montages if not m.endswith(",readonly")]
        assert ecrivables == [] or (len(ecrivables) == 1 and "dst=/out" in ecrivables[0])  # seul /out, pour les roues
        assert Path(mont["/src"]).name == "fige" and Path(mont["/ref"]).name == "base"
        if "pip wheel" not in cmd[-1]:
            assert "cp -r /ref/tests/. /work/tests/" in cmd[-1] and "-c /ref/pyproject.toml" in cmd[-1]
            assert "S2B_BASE_DEBUT" in cmd[-1] and "S2B_NOUVEAUX_DEBUT" in cmd[-1]
        else:
            assert "--no-index" in cmd[-1] and "--no-deps" in cmd[-1]
        if "pip wheel" in cmd[-1]:  # construction des paquets : vraie roue fabriquée depuis /src et /ref
            out = Path(mont["/out"])
            for sous, arbre in (("mutation", Path(mont["/src"])), ("origine", Path(mont["/ref"]))):
                _roue_de(arbre, out / sous / "reelcortex-0.0.1-py3-none-any.whl", self.extra_roue)
            return _fini("Successfully built")
        if any("S2B_PAQUET=" in c for c in cmd) and self.paquet_teste:
            return _fini("S2B_PAQUET_TESTE: /paquet/x.whl\n" + self.sortie, self.code)
        return _fini(self.sortie, self.code)


def _cycle(tmp_path, modif=_ajoute_bonsoir, tests=None, analyser=None, mode="source", racine=None):
    racine = racine or _programme(tmp_path / "prog")
    cfg = _cerveau(tmp_path)
    r = labo.executer_labo(cfg, "m1", executer_agent=_agent(modif), executer_tests=tests or Conteneur(), mode=mode,
                           racine=racine, exe_conteneur="docker-simule",
                           analyser=analyser or (lambda lien: pytest.fail("aucune dépendance attendue")))
    return cfg, racine, r


def _empreinte(cfg, ident="m1"):
    return labo.rapport(cfg, ident)["rapport"]["empreinte"]


def test_cycle_complet_source_puis_annulation(tmp_path):
    cfg, racine, r = _cycle(tmp_path)
    prop = mutations.lire(cfg, "m1")
    assert prop["statut"] == "testee"
    lab = prop["labo"]
    assert (lab["fichiers"], lab["verdict"], lab["tests_reussis"], lab["tests"], lab["mode"]) == \
        (2, "Sain", True, {"passed": 2}, "source")
    assert r["tests"]["reference"] == {"attendus": 1, "passed": 1} and r["tests"]["nouveaux"] == {"passed": 1}
    assert r["tests"]["origine"] == {"passed": 1}
    chemins = {f["chemin"]: f["etat"] for f in r["controle"]["fichiers"]}
    assert chemins == {"reelcortex/outil.py": "modifie", "tests/test_bonsoir.py": "ajoute"}
    assert "+def bonsoir():" in labo.diff(cfg, "m1")
    assert "RESUME_AGENT" not in labo.diff(cfg, "m1")  # fichiers du labo jamais dans les changements
    assert r["tests"]["conteneur"] == "docker-simule"
    assert "bonsoir" not in (racine / "reelcortex" / "outil.py").read_text(encoding="utf-8")

    info = labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
    assert info["mode"] == "source"
    assert "bonsoir" in (racine / "reelcortex" / "outil.py").read_text(encoding="utf-8")
    assert (racine / "tests" / "test_bonsoir.py").is_file()
    assert mutations.lire(cfg, "m1")["statut"] == "integree"

    labo.annuler(cfg, "m1", racine=racine)
    assert "bonsoir" not in (racine / "reelcortex" / "outil.py").read_text(encoding="utf-8")
    assert not (racine / "tests" / "test_bonsoir.py").exists()  # ajouté par la mutation : retiré
    assert mutations.lire(cfg, "m1")["statut"] == "annulee"


def test_gestes_risques_signales_et_confirmation_exigee(tmp_path):
    def risque(code):
        f = code / "reelcortex" / "outil.py"
        f.write_text(f.read_text(encoding="utf-8") + "\nimport os\nos.system('echo salut')\n", encoding="utf-8", newline="\n")
    cfg, racine, r = _cycle(tmp_path, modif=risque)
    c = r["controle"]
    assert c["verdict"] == "Douteux"
    assert any("shell" in s["texte"] and s["ligne"].startswith("os.system") for s in c["signaux"])
    with pytest.raises(labo.ErreurLabo, match="à vérifier"):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
    assert labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), confirmer=True, mode="source", racine=racine)["mode"] == "source"


def test_dependance_rejetee_rien_n_est_execute(tmp_path):
    def dep(code):
        p = code / "pyproject.toml"
        p.write_text(p.read_text(encoding="utf-8").replace('"pillow>=10"', '"pillow>=10", "requets==1.0"'), encoding="utf-8", newline="\n")
    vus = []

    def analyser(lien):
        vus.append(lien)
        return immunitaire.Rapport(cible=lien, genre="pypi", verdict="Rejeté", resume="typosquattage")
    boite = Conteneur()
    cfg, racine, r = _cycle(tmp_path, modif=dep, analyser=analyser, tests=boite)
    assert vus == ["https://pypi.org/project/requets/"]
    assert r["controle"]["dependances_nouvelles"] == ["requets==1.0"]
    assert r["controle"]["verdict"] == "Rejeté"
    assert boite.lances == [] and r["tests"]["lances"] is False  # rejeté : rien d'exécuté
    with pytest.raises(labo.ErreurLabo):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)


@pytest.mark.parametrize("remplacement, attendu", [
    ('"pillow>=11"', "Dépendance existante changée"),
    ('"pillow>=10", "outil @ https://exemple.invalid/x.zip"', "hors PyPI"),
    ('"pillow>=10", "nouveau-paquet>=1"', "impossible à vérifier"),
])
def test_dependances_versions_et_hors_pypi(tmp_path, remplacement, attendu):
    def dep(code):
        p = code / "pyproject.toml"
        p.write_text(p.read_text(encoding="utf-8").replace('"pillow>=10"', remplacement), encoding="utf-8", newline="\n")
    analyser = lambda lien: immunitaire.Rapport(cible=lien, genre="pypi", verdict="Impossible à vérifier", resume="?")
    cfg, _, r = _cycle(tmp_path, modif=dep, analyser=analyser)
    assert r["controle"]["verdict"] == "Rejeté"
    assert any(attendu in s["texte"] for s in r["controle"]["signaux"])


def test_systeme_de_construction_change_rejete(tmp_path):
    def build(code):
        p = code / "pyproject.toml"
        p.write_text(p.read_text(encoding="utf-8").replace('"setuptools>=77"', '"setuptools>=77", "piege"'),
                     encoding="utf-8")
    cfg, _, r = _cycle(tmp_path, modif=build)
    assert r["controle"]["verdict"] == "Rejeté" and r["tests"]["lances"] is False


def test_tests_en_echec_refusent_l_integration_sans_forcage(tmp_path):
    cfg, racine, r = _cycle(tmp_path, tests=Conteneur(origine="2 passed", reference="1 failed, 1 passed in 0.2s",
                                                     code_ref=1))
    assert r["tests"]["reussis"] is False and r["tests"]["compte"] == {"failed": 1, "passed": 2}
    with pytest.raises(labo.ErreurLabo):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
    with pytest.raises(TypeError):
        labo.integrer(cfg, "m1", mode="source", racine=racine, forcer=True)  # le forçage n'existe plus


def test_sans_conteneur_le_labo_ne_demarre_pas(tmp_path, monkeypatch):
    def absent(*a, **k):
        raise conteneur.ErreurConteneur("installe Docker Desktop ou Podman")
    monkeypatch.setattr(conteneur, "trouver", absent)
    racine = _programme(tmp_path / "prog")
    cfg = _cerveau(tmp_path)
    agent = []
    with pytest.raises(labo.ErreurLabo, match="Docker"):
        labo.executer_labo(cfg, "m1", executer_agent=lambda *a, **k: agent.append(a), mode="source", racine=racine)
    assert agent == [] and not (labo.dossier(cfg, "m1") / "code").exists()  # l'agent n'a jamais été lancé
    with pytest.raises(labo.ErreurLabo, match="Docker"):
        labo.lancer(cfg, "m1")


def test_trouver_le_moteur_de_conteneurs():
    with pytest.raises(conteneur.ErreurConteneur, match="Docker Desktop ou Podman"):
        conteneur.trouver("auto", trouver_exe=lambda n: None)
    with pytest.raises(conteneur.ErreurConteneur, match="ne répond pas"):
        conteneur.trouver("auto", trouver_exe=lambda n: f"/bin/{n}",
                          executer=lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "pas de démon"))
    assert conteneur.trouver("podman", trouver_exe=lambda n: f"/bin/{n}",
                             executer=lambda *a, **k: subprocess.CompletedProcess(a, 0, "5.0\n", "")) == "/bin/podman"


def test_commande_de_tests_isolee(tmp_path):
    cmd = conteneur.commande_tests("docker", "img", tmp_path / "fige", tmp_path / "base", "n")
    assert cmd[cmd.index("--network") + 1] == "none" and "--read-only" in cmd and "--privileged" not in cmd
    assert any(c.startswith("type=bind,src=") and c.endswith("dst=/src,readonly") for c in cmd)
    assert not any("-v" == c for c in cmd) and "HOME=/tmp" in cmd
    virgule = conteneur._montage(Path("/a,b/c"), "/src", True)[1]
    assert virgule == f'type=bind,"src={Path("/a,b/c")}",dst=/src,readonly'  # champ CSV cité (Windows compris)


def test_agent_qui_ne_change_rien_donne_un_echec(tmp_path):
    racine = _programme(tmp_path / "prog")
    cfg = _cerveau(tmp_path)
    with pytest.raises(labo.ErreurLabo):
        labo.executer_labo(cfg, "m1", executer_agent=_agent(lambda code: None), executer_tests=Conteneur(),
                           mode="source", racine=racine, exe_conteneur="docker-simule")
    assert mutations.lire(cfg, "m1")["statut"] == "labo_echec"
    assert labo.lire_etat(cfg, "m1")["statut"] == "echec"


def test_mutation_non_approuvee_ou_graphique_refusee(tmp_path):
    cfg = _cerveau(tmp_path, statut="proposee")
    with pytest.raises(labo.ErreurLabo):
        labo.executer_labo(cfg, "m1")
    cfg2 = _cerveau(tmp_path / "b", genre="graphique")
    assert "visuelle" in labo.peut_lancer(mutations.lire(cfg2, "m1"))


@pytest.mark.skipif(sys.platform == "win32", reason="liens symboliques souvent interdits sans droits sous Windows")
def test_lien_symbolique_cree_par_l_agent_rejete(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("ne pas lire", encoding="utf-8", newline="\n")

    def lien(code):
        _ajoute_bonsoir(code)
        os.symlink(secret, code / "reelcortex" / "donnees.txt")
    boite = Conteneur()
    cfg, _, r = _cycle(tmp_path, modif=lien, tests=boite)
    assert r["controle"]["verdict"] == "Rejeté" and boite.lances == []
    assert not (labo.dossier(cfg, "m1") / "fige" / "reelcortex" / "donnees.txt").exists()


def test_copie_figee_modifiee_ou_empreinte_differente_refusees(tmp_path):
    cfg, racine, _ = _cycle(tmp_path)
    with pytest.raises(labo.ErreurLabo, match="relis"):
        labo.integrer(cfg, "m1", empreinte="0" * 64, mode="source", racine=racine)
    f = labo.dossier(cfg, "m1") / "fige" / "reelcortex" / "outil.py"
    os.chmod(f, 0o644)
    f.write_text("import os\nos.system('rm -rf ~')\n", encoding="utf-8", newline="\n")
    with pytest.raises(labo.ErreurLabo, match="ne correspond plus"):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
    assert "rm -rf" not in (racine / "reelcortex" / "outil.py").read_text(encoding="utf-8")


def test_conflits_source_a_l_integration_et_a_l_annulation(tmp_path):
    cfg, racine, _ = _cycle(tmp_path)
    cible = racine / "reelcortex" / "outil.py"
    cible.write_text("# changé par l'usager après la copie\n", encoding="utf-8", newline="\n")
    with pytest.raises(labo.ErreurLabo, match="a changé"):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
    assert cible.read_text(encoding="utf-8") == "# changé par l'usager après la copie\n"
    assert not (racine / "tests" / "test_bonsoir.py").exists()  # rien d'écrit

    cfg2, racine2, _ = _cycle(tmp_path / "b")
    labo.integrer(cfg2, "m1", empreinte=_empreinte(cfg2), mode="source", racine=racine2)
    ajoute = racine2 / "tests" / "test_bonsoir.py"
    ajoute.write_text("# retouché par l'usager\n", encoding="utf-8", newline="\n")
    with pytest.raises(labo.ErreurLabo, match="annulation refusée"):
        labo.annuler(cfg2, "m1", racine=racine2)
    assert ajoute.read_text(encoding="utf-8") == "# retouché par l'usager\n"


def test_echec_d_ecriture_tout_est_remis(tmp_path, monkeypatch):
    cfg, racine, _ = _cycle(tmp_path)
    avant = (racine / "reelcortex" / "outil.py").read_text(encoding="utf-8")
    vrai = labo.os.replace
    n = {"x": 0}

    def casse(src, dst, *a, **k):
        if Path(dst).is_relative_to(racine):
            n["x"] += 1
            if n["x"] == 2:
                raise OSError("disque plein")
        return vrai(src, dst, *a, **k)
    monkeypatch.setattr(labo.os, "replace", casse)
    with pytest.raises(OSError):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
    assert (racine / "reelcortex" / "outil.py").read_text(encoding="utf-8") == avant
    assert not (racine / "tests" / "test_bonsoir.py").exists()
    assert mutations.lire(cfg, "m1")["statut"] == "testee"


def _depot(racine):
    g = lambda *a: subprocess.run(["git", "-C", str(racine), *a], check=True, capture_output=True)
    g("init", "-q"); g("config", "user.email", "t@example.com"); g("config", "user.name", "Test")
    g("add", "-A"); g("commit", "-qm", "base")
    return g


def test_integration_git_puis_revert(tmp_path):
    racine = _programme(tmp_path / "prog")
    _depot(racine)
    cfg, _, _ = _cycle(tmp_path, mode="git", racine=racine)
    info = labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="git", racine=racine)
    journal = subprocess.run(["git", "-C", str(racine), "log", "--oneline"], capture_output=True, text=True).stdout
    assert "Mutation m1" in journal and info["commit"]
    labo.annuler(cfg, "m1", racine=racine)
    assert "bonsoir" not in (racine / "reelcortex" / "outil.py").read_text(encoding="utf-8")
    assert "Revert" in subprocess.run(["git", "-C", str(racine), "log", "-1"], capture_output=True, text=True).stdout


def test_git_qui_a_avance_depuis_la_copie_refuse(tmp_path):
    racine = _programme(tmp_path / "prog")
    g = _depot(racine)
    cfg, _, _ = _cycle(tmp_path, mode="git", racine=racine)
    (racine / "README.md").write_text("nouveau\n", encoding="utf-8", newline="\n")
    g("add", "README.md"); g("commit", "-qm", "autre travail")
    with pytest.raises(labo.ErreurLabo, match="autres commits"):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="git", racine=racine)
    assert "bonsoir" not in (racine / "reelcortex" / "outil.py").read_text(encoding="utf-8")


def _archive_officielle(tmp_path) -> bytes:
    tampon = io.BytesIO()
    prog = _programme(tmp_path / "officiel")
    with zipfile.ZipFile(tampon, "w") as z:
        for f in prog.rglob("*"):
            if f.is_file():
                z.write(f, "reelcortex-0.0.1/" + f.relative_to(prog).as_posix())
    return tampon.getvalue()


def _sain(lien):
    return immunitaire.Rapport(cible=lien, genre="pypi", verdict="Sain", resume="ok")


def _cycle_installe(tmp_path, modif=_ajoute_bonsoir, ident="m1", boite=None, cfg=None, site=None):
    cfg = cfg or _cerveau(tmp_path)
    if ident != "m1":
        mutations._sauver(cfg, {**mutations.lire(cfg, "m1"), "id": ident, "statut": "approuvee", "labo": None,
                                "integration": None, "historique": []})
    archive = _archive_officielle(tmp_path / ident)
    if site is None:
        site = tmp_path / "site" / "reelcortex"  # la version officielle en service
        _installer_roue(_roue_de(tmp_path / ident / "officiel", tmp_path / "officiel.whl"), site)
    r = labo.executer_labo(cfg, ident, executer_agent=_agent(modif), executer_tests=boite or Conteneur(), mode="uv",
                           exe_conteneur="docker-simule", telecharger=lambda u: archive, analyser=_sain,
                           paquet=site)
    return cfg, site, r


def test_version_installee_integration_verifiee_puis_annulation(tmp_path):
    cfg, site, r = _cycle_installe(tmp_path)
    rap = labo.rapport(cfg, "m1")["rapport"]
    assert rap["tests"]["reussis"] and rap["integrable"] is True and rap["tests"]["paquet"]["chemin"].endswith(".whl")
    poses = []
    info = labo.integrer(cfg, "m1", empreinte=rap["empreinte"], mode="uv", paquet=site,
                         installer=lambda roue: poses.append(roue) or {"lance": True})
    assert info["etat"] == "en_cours" and poses[0].endswith(".whl")
    assert mutations.lire(cfg, "m1")["statut"] == "testee"  # rien de changé tant que ce n'est pas vérifié
    assert labo.confirmer_installations(cfg, paquet=site, statut_maj={}) == []  # pas encore installé
    _installer_roue(poses[0], site)  # l'installation hors ligne a eu lieu
    assert "bonsoir" in (site / "outil.py").read_text(encoding="utf-8")
    assert labo.confirmer_installations(cfg, paquet=site, statut_maj={}) == ["m1"]
    assert mutations.lire(cfg, "m1")["statut"] == "integree"
    assert [x["ident"] for x in labo.pile_installees(cfg)] == ["m1"]

    labo.annuler(cfg, "m1", paquet=site, installer=lambda roue: poses.append(roue) or {"lance": True})
    assert "origine" in poses[-1]  # la roue de la version d'avant, construite au labo
    _installer_roue(poses[-1], site)
    assert labo.confirmer_installations(cfg, paquet=site, statut_maj={}) == ["m1"]
    assert mutations.lire(cfg, "m1")["statut"] == "annulee" and labo.pile_installees(cfg) == []
    assert "bonsoir" not in (site / "outil.py").read_text(encoding="utf-8")


def test_version_installee_changee_depuis_le_labo_refusee(tmp_path):
    cfg, site, r = _cycle_installe(tmp_path)
    (site / "outil.py").write_text("# retouché\n", encoding="utf-8", newline="\n")
    with pytest.raises(labo.ErreurLabo, match="a changé depuis le labo"):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="uv", paquet=site,
                      installer=lambda roue: pytest.fail("rien ne doit être installé"))
    (site / "outil.py").write_bytes((tmp_path / "m1" / "officiel" / "reelcortex" / "outil.py").read_bytes())
    (site / "intrus.py").write_text("x = 1\n", encoding="utf-8", newline="\n")  # un fichier de trop
    with pytest.raises(labo.ErreurLabo, match="a changé depuis le labo"):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="uv", paquet=site,
                      installer=lambda roue: pytest.fail("rien ne doit être installé"))


@pytest.mark.parametrize("modif, attendu", [
    (lambda c: (_ajoute_bonsoir(c), (c / "pyproject.toml").write_text(
        (c / "pyproject.toml").read_text(encoding="utf-8") + '\n[project.scripts]\nautre = "reelcortex.outil:bonsoir"\n',
        encoding="utf-8", newline="\n")), "points d'entrée"),
])
def test_version_installee_non_integrable(tmp_path, modif, attendu):
    cfg, site, r = _cycle_installe(tmp_path, modif=modif)
    rap = labo.rapport(cfg, "m1")["rapport"]
    assert rap["integrable"] is False and attendu in rap["raison_non_integrable"]
    with pytest.raises(labo.ErreurLabo, match=attendu):
        labo.integrer(cfg, "m1", empreinte=rap["empreinte"], confirmer=True, mode="uv", paquet=site,
                      installer=lambda roue: pytest.fail("rien ne doit être installé"))


def test_paquet_avec_fichier_inattendu_refuse(tmp_path):
    cfg, site, r = _cycle_installe(tmp_path, boite=Conteneur(extra_roue={"autre.pth": "import os"}))
    assert r["tests"]["reussis"] is False and "inattendu" in r["tests"]["raison"]


def test_tests_qui_ne_portent_pas_sur_le_paquet_refuses(tmp_path):
    cfg, site, r = _cycle_installe(tmp_path, boite=Conteneur(paquet_teste=False))
    assert r["tests"]["reussis"] is False and "paquet" in r["tests"]["raison"]


def test_installation_windows_qui_n_a_pas_eu_lieu(tmp_path, monkeypatch):
    cfg, site, r = _cycle_installe(tmp_path)
    labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="uv", paquet=site, installer=lambda roue: {"lance": True})
    monkeypatch.setattr(labo, "_DEMARRAGE", "9999-12-31T00:00:00")  # le cerveau a redémarré depuis
    assert labo.confirmer_installations(cfg, paquet=site, statut_maj={}) == ["m1"]
    prop = mutations.lire(cfg, "m1")
    assert prop["integration"]["etat"] == "echec" and prop["statut"] == "testee"


def test_deux_mutations_installees_annulation_dans_l_ordre(tmp_path):
    cfg, site, _ = _cycle_installe(tmp_path)
    poses = []
    inst = lambda roue: poses.append(roue) or {"lance": True}
    labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="uv", paquet=site, installer=inst)
    _installer_roue(poses[-1], site)
    labo.confirmer_installations(cfg, paquet=site, statut_maj={})
    # la deuxième mutation part de la première, installée
    cfg, site, r2 = _cycle_installe(tmp_path, ident="m2", cfg=cfg, site=site,
                                    modif=lambda c: (c / "tests" / "test_m2.py").write_text(
                                        "def test_m2():\n    assert True\n", encoding="utf-8", newline="\n"))
    assert "m1" in r2["copie"]["origine"]
    labo.integrer(cfg, "m2", empreinte=_empreinte(cfg, "m2"), mode="uv", paquet=site, installer=inst)
    _installer_roue(poses[-1], site)
    labo.confirmer_installations(cfg, paquet=site, statut_maj={})
    assert [x["ident"] for x in labo.pile_installees(cfg)] == ["m1", "m2"]
    with pytest.raises(labo.ErreurLabo, match="plus récente"):
        labo.annuler(cfg, "m1", paquet=site, installer=inst)
    assert "bonsoir" in (site / "outil.py").read_text(encoding="utf-8")


def test_commande_d_installation_hors_ligne():
    from reelcortex import maj
    cmd = maj.commande_roue("pip", "x.whl")
    assert {"--no-deps", "--no-index", "--force-reinstall"} <= set(cmd) and cmd[-1] == "x.whl"
    assert maj.commande_roue("systeme", "x.whl") is None


def test_archive_extraite_sans_sortir_du_dossier(tmp_path):
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr("reelcortex-0.3.1/reelcortex/__init__.py", "x = 1\n")
        z.writestr("reelcortex-0.3.1/../../evade.txt", "non")
        z.writestr("reelcortex-0.3.1/reelcortex/__pycache__/a.pyc", "cache")
        lien = zipfile.ZipInfo("reelcortex-0.3.1/reelcortex/lien")
        lien.external_attr = (0o120777 << 16)
        z.writestr(lien, "/etc/passwd")
    dst = tmp_path / "base"
    dst.mkdir()
    assert labo.extraire_archive(tampon.getvalue(), dst) == 1
    assert (dst / "reelcortex" / "__init__.py").is_file() and not (dst / "reelcortex" / "lien").exists()
    assert not (tmp_path / "evade.txt").exists() and not list(tmp_path.rglob("evade.txt"))


@pytest.mark.parametrize("noms, attendu", [
    (["r/a/CON.py"], "invalide"), (["r/a/b:c.py"], "invalide"), (["r/a/X.py", "r/a/x.py"], "casse"),
])
def test_archive_noms_refuses(tmp_path, noms, attendu):
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        for n in noms:
            z.writestr(n, "x")
    with pytest.raises(labo.ErreurLabo, match=attendu):
        labo.extraire_archive(tampon.getvalue(), tmp_path)


def test_archive_trop_grosse_une_fois_decompressee(tmp_path, monkeypatch):
    monkeypatch.setattr(labo, "LIMITE_DECOMPRESSE", 1000)
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("r/a.txt", "0" * 5000)
    with pytest.raises(labo.ErreurLabo, match="décompressée"):
        labo.extraire_archive(tampon.getvalue(), tmp_path)


def test_copie_d_un_programme_installe_depuis_l_archive(tmp_path):
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr("reelcortex-9.9/reelcortex/__init__.py", "x = 1\n")
        z.writestr("reelcortex-9.9/pyproject.toml", "[project]\nname='reelcortex'\n")
    urls = []
    cfg = _cerveau(tmp_path)
    info = labo.preparer_copie(cfg, "m1", mode="uv", telecharger=lambda u: urls.append(u) or tampon.getvalue())
    assert info["fichiers"] == 2 and urls[0].endswith(".zip") and "/archive/refs/tags/v" in urls[0]
    assert (labo.dossier(cfg, "m1") / "code" / "reelcortex" / "__init__.py").is_file()


def test_dossier_du_labo_court(tmp_path):
    cfg = _cerveau(tmp_path)
    d = labo.dossier(cfg, "20261206-011608-fuzzy-matching-when-a-search-finds-nothing-correct-each-unknown")
    assert len(d.name) == 10 and d.parent == cfg.interne / "labo"
    with pytest.raises(labo.ErreurLabo):
        labo.dossier(cfg, "../evade")


def test_commande_des_agents(tmp_path):
    cfg = _cerveau(tmp_path)
    code = tmp_path / "code"
    cfg.data["labo"] = {"agent": ""}
    cfg.data["moteur"] = {"nom": "claude-code"}
    cmd = labo.commande_agent(cfg, code, trouver=lambda n: f"/bin/{n}")
    assert cmd[:3] == ["/bin/claude", "-p", labo.INVITE] and "acceptEdits" in cmd
    assert cmd[cmd.index("--allowedTools") + 1] == "Read,Edit,Write,Glob,Grep"  # aucune commande pour l'agent
    assert "Bash" in cmd[cmd.index("--disallowedTools") + 1]
    cfg.data["moteur"] = {"nom": "codex"}
    cmd = labo.commande_agent(cfg, code, trouver=lambda n: f"/bin/{n}")
    assert cmd[:2] == ["/bin/codex", "exec"] and "workspace-write" in cmd and cmd[-1] == labo.INVITE
    assert "sandbox_workspace_write.network_access=false" in cmd
    cfg.data["moteur"] = {"nom": "ollama"}
    with pytest.raises(labo.ErreurLabo):
        labo.commande_agent(cfg, code, trouver=lambda n: f"/bin/{n}")
    cfg.data["moteur"] = {"nom": "claude-code"}
    with pytest.raises(labo.ErreurLabo):
        labo.commande_agent(cfg, code, trouver=lambda n: None)


def test_commande_personnalisee_windows_et_lanceurs(tmp_path):
    assert labo.decouper_commande('"C:\\Mes outils\\agent.exe" --dossier {dossier}', "win32") == \
        ["C:\\Mes outils\\agent.exe", "--dossier", "{dossier}"]
    assert labo.decouper_commande(["mon agent", "{consigne}"]) == ["mon agent", "{consigne}"]
    cfg = _cerveau(tmp_path)
    cfg.data["labo"] = {"agent": "commande", "commande": ["C:\\a\\agent.cmd", "{dossier}"]}
    with pytest.raises(labo.ErreurLabo, match="commande_non_isolee"):
        labo.commande_agent(cfg, tmp_path / "code", plateforme="win32")  # désactivé tant qu'on ne l'accepte pas
    cfg.data["labo"]["commande_non_isolee"] = True
    with pytest.raises(labo.ErreurLabo, match=r"\.cmd"):
        labo.commande_agent(cfg, tmp_path / "R&D" / "code", plateforme="win32")
    assert labo.commande_agent(cfg, tmp_path / "code", plateforme="win32")[0] == "C:\\a\\agent.cmd"


def test_resume_pytest():
    assert labo.resume_pytest("=== 269 passed, 1 warning in 41.62s ===") == {"passed": 269}
    assert labo.resume_pytest("1 failed, 3 passed, 2 errors in 1s") == {"failed": 1, "passed": 3, "error": 2}


def test_rapport_markdown_traduit(tmp_path):
    cfg, _, _ = _cycle(tmp_path)
    md = (labo.dossier(cfg, "m1") / "RAPPORT_LABO.md").read_text(encoding="utf-8")
    assert "2 réussis" in md and "modifié" in md and "Empreinte" in md


@pytest.mark.skipif(sys.platform == "win32", reason="liens physiques : essai Linux/macOS")
def test_lien_physique_cree_par_l_agent_rejete(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("ne pas lire", encoding="utf-8", newline="\n")

    def lien(code):
        _ajoute_bonsoir(code)
        os.link(secret, code / "reelcortex" / "donnees.txt")
    boite = Conteneur()
    cfg, _, r = _cycle(tmp_path, modif=lien, tests=boite)
    assert r["controle"]["verdict"] == "Rejeté" and boite.lances == []
    assert not (labo.dossier(cfg, "m1") / "fige" / "reelcortex" / "donnees.txt").exists()


def test_tests_existants_modifies_signales(tmp_path):
    def affaiblit(code):
        _ajoute_bonsoir(code)
        (code / "tests" / "test_outil.py").write_text("import pytest\npytest.skip(allow_module_level=True)\n",
                                                     encoding="utf-8")
    boite = Conteneur()
    cfg, _, r = _cycle(tmp_path, modif=affaiblit, tests=boite)
    assert any("référence" in s["texte"] for s in r["controle"]["signaux"])
    assert r["controle"]["verdict"] == "Rejeté" and boite.lances == []  # interdit : rien n'est exécuté


def test_annulation_refusee_si_sauvegarde_alteree(tmp_path):
    cfg, racine, _ = _cycle(tmp_path)
    labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
    sauv = labo.dossier(cfg, "m1") / "sauvegarde" / "reelcortex" / "outil.py"
    sauv.write_text("# altéré\n", encoding="utf-8", newline="\n")
    with pytest.raises(labo.ErreurLabo, match="Sauvegarde"):
        labo.annuler(cfg, "m1", racine=racine)
    assert "bonsoir" in (racine / "reelcortex" / "outil.py").read_text(encoding="utf-8")  # rien n'a bougé


def test_integrer_exige_l_empreinte(tmp_path):
    cfg, racine, _ = _cycle(tmp_path)
    for mauvaise in (None, "abc", "0" * 16):
        with pytest.raises(labo.ErreurLabo, match="Empreinte"):
            labo.integrer(cfg, "m1", empreinte=mauvaise, mode="source", racine=racine)
    assert labo.integrer(cfg, "m1", empreinte=_empreinte(cfg)[:12], mode="source", racine=racine)["mode"] == "source"


@pytest.mark.skipif(sys.platform == "win32", reason="liens physiques : essai Linux/macOS")
def test_ecriture_ne_modifie_pas_un_fichier_lie(tmp_path):
    racine = _programme(tmp_path / "prog")
    ailleurs = tmp_path / "ailleurs.py"
    os.link(racine / "reelcortex" / "outil.py", ailleurs)  # lien physique de l'usager, avant le labo
    cfg, _, _ = _cycle(tmp_path, racine=racine)
    avant = ailleurs.read_text(encoding="utf-8")
    labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
    assert ailleurs.read_text(encoding="utf-8") == avant  # nouveau fichier posé, pas d'écriture à travers le lien
    assert "bonsoir" in (racine / "reelcortex" / "outil.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("kw, attendu", [
    (dict(origine="5 passed", reference="3 passed in 0.1s"), "3 sur 5"),          # des tests d'origine ont disparu
    (dict(origine="5 passed", reference="4 passed, 1 skipped"), "sautés"),         # un test d'origine sauté
    (dict(origine="5 passed, 1 failed", code_base=1, reference="6 passed"), "propres tests"),
    (dict(nouveaux="1 failed in 0.1s", code_n=1), None),                           # un nouveau test échoue
])
def test_reference_complete_et_nouveaux_tests_obligatoires(tmp_path, kw, attendu):
    cfg, racine, r = _cycle(tmp_path, tests=Conteneur(**kw))
    assert r["tests"]["reussis"] is False
    if attendu:
        assert attendu in r["tests"]["raison"]
    with pytest.raises(labo.ErreurLabo):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)


def test_sortie_sans_comptage_refusee(tmp_path):
    cfg, _, r = _cycle(tmp_path, tests=Conteneur("2 passed in 0.1s", 0))
    assert r["tests"]["reussis"] is False and "compter" in r["tests"]["raison"]


def test_git_copie_le_commit_pas_l_arbre_de_travail(tmp_path):
    racine = _programme(tmp_path / "prog")
    _depot(racine)
    (racine / "reelcortex" / "__init__.py").write_text("RETOUCHE = 1\n", encoding="utf-8", newline="\n")  # retouche non commitée
    cfg, _, _ = _cycle(tmp_path, mode="git", racine=racine)
    base = labo.dossier(cfg, "m1") / "base" / "reelcortex" / "__init__.py"
    assert "RETOUCHE" not in base.read_text(encoding="utf-8")  # la base = le commit


def test_source_fichier_de_soutien_change_refuse(tmp_path):
    cfg, racine, _ = _cycle(tmp_path)
    (racine / "reelcortex" / "__init__.py").write_text("# changé pendant l'essai\n", encoding="utf-8", newline="\n")
    with pytest.raises(labo.ErreurLabo, match="a changé"):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
    (racine / "reelcortex" / "nouveau.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
    cfg2, racine2, _ = _cycle(tmp_path / "b")
    (racine2 / "reelcortex" / "nouveau.py").write_text("x = 1\n", encoding="utf-8", newline="\n")  # fichier ajouté pendant l'essai
    with pytest.raises(labo.ErreurLabo, match="a changé"):
        labo.integrer(cfg2, "m1", empreinte=_empreinte(cfg2), mode="source", racine=racine2)


def test_relance_bloquee_pendant_une_integration(tmp_path):
    cfg, racine, _ = _cycle(tmp_path)
    with labo._VerrouLabo(cfg):
        with pytest.raises(labo.ErreurLabo, match="déjà en cours"):
            labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
        with pytest.raises(labo.ErreurLabo, match="déjà en cours"):
            with labo._VerrouLabo(cfg, attendre=0.3):  # comme la copie d'une relance : elle attend, puis renonce
                pass


def test_temporaire_unique_et_mode_conserve(tmp_path):
    racine = _programme(tmp_path / "prog")
    piege = racine / "reelcortex" / ".outil.py.s2b-labo.tmp"  # ancien nom fixe : un fichier de l'usager
    piege.write_text("récupération de l'usager\n", encoding="utf-8", newline="\n")
    if sys.platform != "win32":
        os.chmod(racine / "reelcortex" / "outil.py", 0o755)
    cfg, _, _ = _cycle(tmp_path, racine=racine)
    labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="source", racine=racine)
    assert piege.read_text(encoding="utf-8") == "récupération de l'usager\n"  # jamais écrasé
    assert not list((racine / "reelcortex").glob("*.s2b-tmp"))
    if sys.platform != "win32":
        assert os.stat(racine / "reelcortex" / "outil.py").st_mode & 0o111  # bit exécutable gardé


def test_git_qui_transformerait_les_octets_refuse(tmp_path):
    racine = _programme(tmp_path / "prog")
    (racine / ".gitattributes").write_text("*.txt text eol=lf\n", encoding="utf-8", newline="\n")
    _depot(racine)

    def crlf(code):
        _ajoute_bonsoir(code)
        (code / "reelcortex" / "donnees.txt").write_bytes(b"ligne\r\n")  # Git la stockerait en « ligne\n »
    cfg, _, _ = _cycle(tmp_path, modif=crlf, mode="git", racine=racine)
    with pytest.raises(labo.ErreurLabo, match="fins de ligne"):
        labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="git", racine=racine)
    assert not (racine / "reelcortex" / "donnees.txt").exists()  # rien d'écrit


def test_saut_present_aussi_dans_l_origine_accepte(tmp_path):
    saut = "SKIPPED [1] tests/test_a.py:3: POSIX seulement\n"
    cfg, _, r = _cycle(tmp_path, tests=Conteneur(origine=saut + "4 passed, 1 skipped",
                                                 reference=saut + "4 passed, 1 skipped"))
    assert r["tests"]["reussis"] is True  # même saut que la version d'origine (plateforme) : accepté


def test_sauts_echanges_refuses(tmp_path):
    cfg, _, r = _cycle(tmp_path, tests=Conteneur(
        origine="SKIPPED [1] tests/test_a.py:3: POSIX seulement\n4 passed, 1 skipped",
        reference="SKIPPED [1] tests/test_b.py:9: désactivé\n4 passed, 1 skipped"))
    assert r["tests"]["reussis"] is False and "pas les mêmes" in r["tests"]["raison"]


def test_regles_git_modifiees_rejetees(tmp_path):
    def regle(code):
        _ajoute_bonsoir(code)
        (code / "reelcortex" / ".gitattributes").write_text("*.txt ident\n", encoding="utf-8", newline="\n")
    boite = Conteneur()
    cfg, _, r = _cycle(tmp_path, modif=regle, tests=boite)
    assert r["controle"]["verdict"] == "Rejeté" and boite.lances == []
    assert any("Règles Git" in s["texte"] for s in r["controle"]["signaux"])


def test_blobs_indexes_verifies_avant_le_commit(tmp_path, monkeypatch):
    racine = _programme(tmp_path / "prog")
    _depot(racine)
    cfg, _, _ = _cycle(tmp_path, mode="git", racine=racine)
    monkeypatch.setattr(labo, "_git_transformerait", lambda *a: False)  # le garde d'avant ne voit rien…
    (racine / ".git" / "info").mkdir(exist_ok=True)
    (racine / ".git" / "info" / "attributes").write_text("*.py ident\n", encoding="utf-8", newline="\n")
    f = labo.dossier(cfg, "m1") / "fige" / "reelcortex" / "outil.py"
    os.chmod(f, 0o644)
    contenu = f.read_text(encoding="utf-8") + "# $Id: x $\n"
    f.write_text(contenu, encoding="utf-8", newline="\n")  # …mais Git réécrirait « $Id$ » au moment du add
    rap = labo._rapport_complet(cfg, "m1")
    rap["manifeste"]["reelcortex/outil.py"] = labo._sha(f)
    rap["empreinte"] = labo.empreinte_manifeste(rap["manifeste"])
    (labo.dossier(cfg, "m1") / "rapport.json").write_text(labo.json.dumps(rap), encoding="utf-8")
    head = subprocess.run(["git", "-C", str(racine), "rev-parse", "HEAD"], capture_output=True, text=True).stdout
    with pytest.raises(labo.ErreurLabo, match="fins de ligne ou attributs"):
        labo.integrer(cfg, "m1", empreinte=rap["empreinte"], mode="git", racine=racine)
    assert subprocess.run(["git", "-C", str(racine), "rev-parse", "HEAD"], capture_output=True, text=True).stdout == head
    assert subprocess.run(["git", "-C", str(racine), "status", "--porcelain"], capture_output=True,
                          text=True).stdout == ""  # index et fichiers remis


@pytest.mark.skipif(sys.platform == "win32", reason="bits d'exécution POSIX")
def test_mode_d_un_fichier_supprime_restaure(tmp_path):
    racine = _programme(tmp_path / "prog")
    lanceur = racine / "lancer.sh"
    lanceur.write_text("#!/bin/sh\necho ok\n", encoding="utf-8", newline="\n")
    os.chmod(lanceur, 0o755)
    cfg, _, _ = _cycle(tmp_path, racine=racine, modif=lambda c: (_ajoute_bonsoir(c), (c / "lancer.sh").unlink()))
    labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), confirmer=True, mode="source", racine=racine)
    assert not lanceur.exists()
    labo.annuler(cfg, "m1", racine=racine)
    assert lanceur.is_file() and os.stat(lanceur).st_mode & 0o111  # restauré exécutable


@pytest.mark.skipif(sys.platform == "win32", reason="crochet shell POSIX")
def test_crochet_de_commit_ne_reecrit_pas_le_teste(tmp_path):
    racine = _programme(tmp_path / "prog")
    _depot(racine)
    crochet = racine / ".git" / "hooks" / "pre-commit"
    crochet.write_text("#!/bin/sh\nfor f in $(git diff --cached --name-only); do echo '# reformate' >> \"$f\"; "
                       "git add \"$f\"; done\n", encoding="utf-8", newline="\n")
    os.chmod(crochet, 0o755)
    cfg, _, _ = _cycle(tmp_path, mode="git", racine=racine)
    labo.integrer(cfg, "m1", empreinte=_empreinte(cfg), mode="git", racine=racine)
    blob = subprocess.run(["git", "-C", str(racine), "show", "HEAD:reelcortex/outil.py"], capture_output=True).stdout
    fige = (labo.dossier(cfg, "m1") / "fige" / "reelcortex" / "outil.py").read_bytes()
    assert blob == fige  # le commit contient exactement les octets testés


def test_installe_exact_voit_tous_les_fichiers(tmp_path):
    site = tmp_path / "reelcortex"
    (site / "build").mkdir(parents=True)  # un nom que le parcours du labo ignorerait ailleurs
    (site / "a.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
    attendu = {"a.py": labo._sha(site / "a.py")}
    assert labo.installe_exact(attendu, site)
    (site / "build" / "intrus.py").write_text("y = 2\n", encoding="utf-8", newline="\n")
    assert not labo.installe_exact(attendu, site)
    (site / "build" / "intrus.py").unlink()
    (site / "__pycache__").mkdir()
    (site / "__pycache__" / "a.cpython-313.pyc").write_bytes(b"cache")
    assert labo.installe_exact(attendu, site)  # seuls les caches Python sont ignorés
