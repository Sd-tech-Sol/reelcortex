"""Labo, version installée, mutation qui ajoute une dépendance (TASK-036, DEC-032) : roues préparées pour
l'ordinateur dans un conteneur avec réseau mais sans code de la mutation, vérifiées sur l'hôte, installées hors
ligne avec la mutation. Conteneur, PyPI et installation simulés."""
import hashlib
import zipfile
from pathlib import Path

import pytest
from packaging.markers import default_environment

from reelcortex import conteneur, dependances, immunitaire, labo, maj, mutations
from tests.test_labo import (Conteneur, _ajoute_bonsoir, _archive_officielle, _cerveau, _fini, _agent, _installer_roue,
                             _roue_de)

CIBLE = {"python": "312", "implementation": "cp", "abis": ["cp312", "abi3", "none"],
         "plateformes": ["win_amd64", "any"],
         "etiquettes": ["cp312-cp312-win_amd64", "cp312-abi3-win_amd64", "cp312-none-win_amd64", "py3-none-win_amd64",
                        "cp312-none-any", "py312-none-any", "py3-none-any"],
         "marqueurs": {**default_environment(), "sys_platform": "win32", "platform_system": "Windows",
                       "os_name": "nt", "python_version": "3.12"}}


def roue_dep(d: Path, nom: str, version: str, requiert=(), etiquette="py3-none-any", extra=None) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{nom}-{version}-{etiquette}.whl"
    with zipfile.ZipFile(f, "w") as z:
        z.writestr(f"{nom}/__init__.py", f"VERSION = '{version}'\n")
        meta = f"Metadata-Version: 2.1\nName: {nom}\nVersion: {version}\n" + "".join(f"Requires-Dist: {r}\n" for r in requiert)
        z.writestr(f"{nom}-{version}.dist-info/METADATA", meta)
        z.writestr(f"{nom}-{version}.dist-info/RECORD", "")
        for n, c in (extra or {}).items():
            z.writestr(n, c)
    return f


def installer_dep(roue: Path, site: Path) -> None:
    """Ce que fait pip pour une roue de dépendance : tout son contenu dans le dossier des paquets."""
    with zipfile.ZipFile(roue) as z:
        z.extractall(site)


class PyPI:
    """PyPI simulé : publie les empreintes des roues qu'il « héberge »."""

    def __init__(self):
        self.publiees = {}

    def heberger(self, f: Path):
        self.publiees[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()

    def __call__(self, nom, version):
        return {"urls": [{"filename": n, "digests": {"sha256": h}} for n, h in self.publiees.items()
                         if n.startswith(f"{nom}-{version}-")]}


def depot(tmp_path, pypi, catalogue):
    """Le conteneur de téléchargement simulé : comme pip sous Linux, il évalue les marqueurs du conteneur (une
    dépendance réservée à Windows n'est pas suivie), mais télécharge ce qu'on lui demande explicitement."""
    source = tmp_path / "pypi"
    for nom, (version, requiert, kw) in catalogue.items():
        pypi.heberger(roue_dep(source, nom, version, requiert, **kw))

    def telecharger(demandes, out):
        from packaging.requirements import Requirement
        a_faire, faits = [Requirement(x) for x in demandes], set()
        while a_faire:
            r = a_faire.pop()
            if r.name in faits or r.name not in catalogue:
                continue
            faits.add(r.name)
            version, requiert, kw = catalogue[r.name]
            f = next(source.glob(f"{r.name}-{version}-*.whl"))
            (out / f.name).write_bytes(f.read_bytes())
            a_faire += [Requirement(x) for x in requiert if Requirement(x).marker is None or
                        Requirement(x).marker.evaluate({**default_environment(), "sys_platform": "linux", "extra": ""})]
        return _fini("Saved")
    return telecharger


def ajoute(exigence):
    def modif(c: Path):
        _ajoute_bonsoir(c)
        p = c / "pyproject.toml"
        p.write_text(p.read_text(encoding="utf-8").replace('"pillow>=10"', f'"pillow>=10", "{exigence}"'),
                     encoding="utf-8", newline="\n")
    return modif


def cycle(tmp_path, exigence="nouveau>=1", catalogue=None, analyser=None, pypi=None, deja=(), **boite_kw):
    cfg = _cerveau(tmp_path)
    archive = _archive_officielle(tmp_path / "m1")
    site = tmp_path / "site" / "reelcortex"
    _installer_roue(_roue_de(tmp_path / "m1" / "officiel", tmp_path / "officiel.whl"), site)
    for nom, version, *requiert in deja:  # paquets déjà en service à côté de ReelCortex
        installer_dep(roue_dep(tmp_path / "deja", nom, version, *requiert), site.parent)
    pypi = pypi or PyPI()
    catalogue = catalogue if catalogue is not None else {
        "nouveau": ("1.2", ["aide>=2", "fenetre>=1; sys_platform == 'win32'"], {}),
        "aide": ("2.0", [], {}),
        "fenetre": ("1.0", [], {"etiquette": "cp312-cp312-win_amd64"}),
        "inutile": ("1.0", [], {}),
    }
    boite = Conteneur(telechargement=depot(tmp_path, pypi, catalogue), image_absente=True, **boite_kw)
    r = labo.executer_labo(cfg, "m1", executer_agent=_agent(ajoute(exigence)), executer_tests=boite, mode="uv",
                           exe_conteneur="docker-simule", telecharger=lambda u: archive,
                           analyser=analyser or (lambda lien: immunitaire.Rapport(cible=lien, genre="pypi",
                                                                                   verdict="Sain", resume="ok")),
                           paquet=site, cible=CIBLE, lire_pypi=pypi)
    return cfg, site, r, boite


def test_dependance_ajoutee_preparee_testee_installee_puis_annulee(tmp_path, monkeypatch):
    monkeypatch.setattr(dependances, "cible_hote", lambda: CIBLE)
    cfg, site, r, boite = cycle(tmp_path)
    prep = r["tests"]["dependances"]
    assert r["tests"]["reussis"], r["tests"].get("raison")
    assert [x["nom"] for x in prep["roues"]] == ["aide", "fenetre", "nouveau"]  # fenetre : marqueur Windows suivi
    assert len(boite.demandes) == 2 and "fenetre>=1" in boite.demandes[1]  # deuxième tour pour la demander
    assert sorted(f.name for f in (labo.dossier(cfg, "m1") / "dependances" / "roues").iterdir()) == \
        sorted(x["fichier"] for x in prep["roues"])  # « inutile » n'est pas gardé
    assert "nouveau==1.2" in boite.contraintes_image[-1]  # les tests utilisent les mêmes versions
    assert "fenetre==1.0" in boite.exigences_image[-1].split()  # demandé, même si son marqueur est faux sous Linux
    rap = labo.rapport(cfg, "m1")["rapport"]
    assert rap["integrable"] is True
    assert "Paquets ajoutés" in (labo.dossier(cfg, "m1") / "RAPPORT_LABO.md").read_text(encoding="utf-8")

    poses = []
    labo.integrer(cfg, "m1", empreinte=rap["empreinte"], mode="uv", paquet=site,
                  installer=lambda roue, autres=(): poses.append((roue, list(autres))) or {"lance": True})
    roue, autres = poses[0]
    assert [Path(a).name.split("-")[0] for a in autres] == ["aide", "fenetre", "nouveau"]
    _installer_roue(roue, site)
    assert labo.confirmer_installations(cfg, paquet=site, statut_maj={}) == []  # dépendances pas encore là
    for a in autres:
        installer_dep(Path(a), site.parent)
    assert labo.confirmer_installations(cfg, paquet=site, statut_maj={}) == ["m1"]
    assert mutations.lire(cfg, "m1")["statut"] == "integree"

    res = labo.annuler(cfg, "m1", paquet=site, installer=lambda roue: poses.append((roue, [])) or {"lance": True})
    assert "restent installés" in res["message"]


def test_paquet_deja_installe_jamais_change(tmp_path):
    cfg, site, r, _ = cycle(tmp_path, deja=[("aide", "1.0")])
    assert r["tests"]["lances"] is False and "déjà installé" in r["tests"]["raison"]
    assert labo.rapport(cfg, "m1")["rapport"]["integrable"] is False


def test_paquet_deja_installe_qui_convient_garde(tmp_path, monkeypatch):
    monkeypatch.setattr(dependances, "cible_hote", lambda: CIBLE)
    cfg, site, r, _ = cycle(tmp_path, deja=[("aide", "2.5")])
    assert [x["nom"] for x in r["tests"]["dependances"]["roues"]] == ["fenetre", "nouveau"]


@pytest.mark.parametrize("kw, attendu", [
    ({"extra": {"cache.pth": "import os"}}, ".pth"),
    ({"etiquette": "cp312-cp312-manylinux_2_17_x86_64"}, "ne convient pas"),
    ({"extra": {"reelcortex/outil.py": "x = 1\n"}}, "ReelCortex"),
])
def test_roue_refusee(tmp_path, kw, attendu):
    cfg, site, r, _ = cycle(tmp_path, catalogue={"nouveau": ("1.2", [], kw)})
    assert r["tests"]["lances"] is False and attendu in r["tests"]["raison"]


def test_empreinte_differente_de_pypi_refusee(tmp_path):
    pypi = PyPI()
    cfg, site, r, _ = cycle(tmp_path, catalogue={"nouveau": ("1.2", [], {})},
                            pypi=type("Faux", (), {"heberger": lambda self, f: None,
                                                   "__call__": lambda self, n, v: {"urls": [
                                                       {"filename": f"{n}-{v}-py3-none-any.whl",
                                                        "digests": {"sha256": "0" * 64}}]}})())
    assert "PyPI" in r["tests"]["raison"]


@pytest.mark.parametrize("verdict, attendu", [("Rejeté", "Intégration impossible"),
                                              ("Impossible à vérifier", "Intégration impossible")])
def test_dependance_transitive_analysee(tmp_path, verdict, attendu):
    def analyser(lien):
        v = verdict if lien.rstrip("/").endswith("/aide") else "Sain"
        return immunitaire.Rapport(cible=lien, genre="pypi", verdict=v, resume="")
    cfg, site, r, _ = cycle(tmp_path, analyser=analyser)
    assert r["tests"]["lances"] is False and attendu in r["tests"]["raison"]


def test_dependance_transitive_douteuse_demande_confirmation(tmp_path, monkeypatch):
    monkeypatch.setattr(dependances, "cible_hote", lambda: CIBLE)

    def analyser(lien):
        v = "Douteux" if lien.rstrip("/").endswith("/aide") else "Sain"
        return immunitaire.Rapport(cible=lien, genre="pypi", verdict=v, resume="")
    cfg, site, r, _ = cycle(tmp_path, analyser=analyser)
    assert r["tests"]["reussis"] and r["controle"]["verdict"] == "Douteux"
    with pytest.raises(labo.ErreurLabo, match="à vérifier"):
        labo.integrer(cfg, "m1", empreinte=r["empreinte"], mode="uv", paquet=site,
                      installer=lambda *a: pytest.fail("rien ne doit être installé"))


def test_marqueur_faux_rien_a_telecharger(tmp_path, monkeypatch):
    monkeypatch.setattr(dependances, "cible_hote", lambda: CIBLE)  # la cible Windows simulée, même sous macOS (CI)
    cfg, site, r, boite = cycle(tmp_path, exigence="seulmac>=1; sys_platform == 'darwin'")
    assert boite.demandes == [] and r["tests"]["reussis"] and r["tests"]["dependances"]["roues"] == []
    poses = []
    labo.integrer(cfg, "m1", empreinte=r["empreinte"], mode="uv", paquet=site,
                  installer=lambda roue: poses.append(roue) or {"lance": True})
    assert len(poses) == 1


def test_paquets_en_service_changes_depuis_le_labo(tmp_path, monkeypatch):
    monkeypatch.setattr(dependances, "cible_hote", lambda: CIBLE)
    cfg, site, r, _ = cycle(tmp_path)
    installer_dep(roue_dep(tmp_path / "plus-tard", "aide", "2.1"), site.parent)  # installé entre-temps
    with pytest.raises(labo.ErreurLabo, match="ont changé depuis le labo"):
        labo.integrer(cfg, "m1", empreinte=r["empreinte"], mode="uv", paquet=site,
                      installer=lambda *a: pytest.fail("rien ne doit être installé"))


def test_roue_de_dependance_retouchee_refusee(tmp_path, monkeypatch):
    monkeypatch.setattr(dependances, "cible_hote", lambda: CIBLE)
    cfg, site, r, _ = cycle(tmp_path)
    f = next((labo.dossier(cfg, "m1") / "dependances" / "roues").glob("aide-*.whl"))
    f.write_bytes(f.read_bytes() + b"x")
    with pytest.raises(labo.ErreurLabo, match="absente ou modifiée"):
        labo.integrer(cfg, "m1", empreinte=r["empreinte"], mode="uv", paquet=site,
                      installer=lambda *a: pytest.fail("rien ne doit être installé"))


@pytest.mark.parametrize("texte", ["-i https://exemple.invalid/simple", "nouveau @ https://exemple.invalid/x.whl",
                                   "", "a\nb", "--extra-index-url=x"])
def test_exigence_invalide(texte):
    with pytest.raises(dependances.ErreurDependances):
        dependances.exigence(texte)


def test_fermeture_extras_et_versions():
    env = CIBLE["marqueurs"]
    roues = {"a": [{"nom": "a", "version": "1.0", "fichier": "a", "requises": ["b>=2; extra == 'x'", "c"]},
                   {"nom": "a", "version": "2.0", "fichier": "a2", "requises": []}],
             "b": [{"nom": "b", "version": "2.0", "fichier": "b", "requises": []}],
             "c": [{"nom": "c", "version": "1.0", "fichier": "c", "requises": []}]}
    from packaging.requirements import Requirement
    f = dependances.fermeture([Requirement("a[x]<2")], roues, {}, env)
    assert [r["nom"] for r in f["ajouts"]] == ["a", "b", "c"] and not f["manquants"] and not f["conflits"]
    f = dependances.fermeture([Requirement("a>=3")], roues, {}, env)
    assert f["manquants"] == ["a>=3"]


def test_commandes_telechargement_et_installation(tmp_path):
    cmd = conteneur.commande_telechargement("docker", tmp_path / "in", tmp_path / "out", "n", CIBLE)
    assert "--network" not in cmd and "--read-only" in cmd and "/src" not in " ".join(cmd)
    assert cmd[cmd.index("--platform") + 1] == "win_amd64" and cmd[cmd.index("--python-version") + 1] == "312"
    c = maj.commande_roue("pip", "r.whl", ["a.whl", "b.whl"])
    assert c[-3:] == ["r.whl", "a.whl", "b.whl"] and "--no-deps" in c and "--no-index" in c


def test_en_service_verifie_version_et_octets(tmp_path):
    site = tmp_path / "site"
    f = roue_dep(tmp_path / "r", "aide", "2.0")
    assert dependances.en_service([f], [str(site)]) is False
    installer_dep(f, site)
    assert dependances.en_service([f], [str(site)]) is True
    (site / "aide" / "__init__.py").write_text("autre\n", encoding="utf-8")
    assert dependances.en_service([f], [str(site)]) is False


NOUVEAU_REQUIERT = ["aide>=2", "fenetre>=1; sys_platform == 'win32'"]


def test_dependance_manquante_d_un_paquet_deja_installe(tmp_path, monkeypatch):
    """Revue 036 B1 : « nouveau » est déjà en service mais sans « aide » ni « fenetre » (installé --no-deps) : le
    plan les ajoute au lieu de déclarer la fermeture complète."""
    monkeypatch.setattr(dependances, "cible_hote", lambda: CIBLE)
    cfg, site, r, boite = cycle(tmp_path, deja=[("nouveau", "1.2", NOUVEAU_REQUIERT)])
    assert r["tests"]["reussis"], r["tests"].get("raison")
    assert [x["nom"] for x in r["tests"]["dependances"]["roues"]] == ["aide", "fenetre"]


def test_plan_vide_recalcule_a_l_integration(tmp_path, monkeypatch):
    """Revue 036 B1 : tout est en service au labo (plan vide); une dépendance disparaît ensuite : on refuse."""
    monkeypatch.setattr(dependances, "cible_hote", lambda: CIBLE)
    cfg, site, r, boite = cycle(tmp_path, deja=[("nouveau", "1.2", NOUVEAU_REQUIERT), ("aide", "2.0"),
                                                ("fenetre", "1.0")])
    assert r["tests"]["reussis"] and r["tests"]["dependances"]["roues"] == [] and boite.demandes == []
    import shutil
    shutil.rmtree(site.parent / "aide-2.0.dist-info")
    with pytest.raises(labo.ErreurLabo, match="ont changé depuis le labo"):
        labo.integrer(cfg, "m1", empreinte=r["empreinte"], mode="uv", paquet=site,
                      installer=lambda *a: pytest.fail("rien ne doit être installé"))


def test_paquet_prevu_absent_de_l_image_des_tests(tmp_path):
    """Revue 036 B2 : un paquet préparé pour l'ordinateur qui n'est pas dans l'image n'a pas été testé."""
    cfg, site, r, boite = cycle(tmp_path, inventaire_manque={"fenetre"})
    assert r["tests"]["lances"] is False and "fenetre 1.0" in r["tests"]["raison"]
    assert labo.rapport(cfg, "m1")["rapport"]["integrable"] is False
