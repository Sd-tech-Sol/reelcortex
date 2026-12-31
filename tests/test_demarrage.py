"""TASK-119 : démarrer avec Windows, en silence, sans prendre le port d'un autre programme ni ouvrir ReelCortex deux fois."""
from __future__ import annotations

import socket
import sys
import types
from pathlib import Path

import pytest

from reelcortex import app, demarrage

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture
def reglages(tmp_path, monkeypatch):
    monkeypatch.setenv("S2B_DOSSIER_REGLAGES", str(tmp_path / "reglages"))
    return tmp_path


@pytest.fixture
def registre(monkeypatch):
    """Un faux registre Windows : {clé: {nom: valeur}}."""
    base: dict = {}

    class Cle:
        def __init__(self, nom):
            self.nom = nom

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    def ouvrir(_racine, nom, *_):
        if nom not in base:
            raise FileNotFoundError(nom)
        return Cle(nom)

    def creer(_racine, nom, *_):
        base.setdefault(nom, {})
        return Cle(nom)

    def lire(k, nom):
        if nom not in base[k.nom]:
            raise FileNotFoundError(nom)
        return base[k.nom][nom], 1

    def effacer(k, nom):
        if nom not in base[k.nom]:
            raise FileNotFoundError(nom)
        del base[k.nom][nom]
    faux = types.SimpleNamespace(HKEY_CURRENT_USER=1, KEY_SET_VALUE=2, REG_SZ=1, OpenKey=ouvrir, CreateKeyEx=creer, QueryValueEx=lire,
                                 SetValueEx=lambda k, nom, _r, _t, v: base[k.nom].__setitem__(nom, v), DeleteValue=effacer)
    monkeypatch.setitem(sys.modules, "winreg", faux)
    monkeypatch.setattr(demarrage, "disponible", lambda: True)
    return base


# ------------------------------------------------------------------ l'inscription dans Windows
def test_eteint_tant_qu_on_ne_coche_pas_puis_allume_et_retire(registre):
    assert demarrage.etat() == {"disponible": True, "actif": False, "eteint_windows": False, "autre_copie": False}
    registre[demarrage.CLE] = {"AutreAppli": "intact"}
    assert demarrage.regler(True)["actif"] is True
    ligne = registre[demarrage.CLE]["ReelCortex"]
    assert ligne.startswith('"') and ligne.endswith("--silencieux")
    assert demarrage.regler(False)["actif"] is False and demarrage.regler(False)["actif"] is False  # deux fois : sans erreur
    assert registre[demarrage.CLE] == {"AutreAppli": "intact"}


def test_eteint_dans_windows_est_respecte_et_dit(registre):
    demarrage.regler(True)
    registre[demarrage.CLE_WINDOWS] = {"ReelCortex": bytes([3] + [0] * 11)}
    e = demarrage.regler(True)
    assert e["actif"] and e["eteint_windows"] and registre[demarrage.CLE_WINDOWS]["ReelCortex"][0] == 3  # jamais rallumé en cachette
    registre[demarrage.CLE_WINDOWS]["ReelCortex"] = bytes([2] + [0] * 11)
    assert demarrage.etat()["eteint_windows"] is False


def test_une_autre_copie_se_voit(registre):
    registre[demarrage.CLE] = {"ReelCortex": '"C:\\ailleurs\\ReelCortex.exe" --silencieux'}
    assert demarrage.etat()["autre_copie"] is True
    assert demarrage.regler(True)["autre_copie"] is False


def test_commande_de_cette_installation(tmp_path, monkeypatch):
    scripts = tmp_path / "Mes Documents" / "Scripts"
    scripts.mkdir(parents=True)
    (scripts / "s2b-app.exe").write_bytes(b"")
    monkeypatch.setattr(sys, "executable", str(scripts / "python.exe"))
    assert demarrage.commande() == f'"{scripts / "s2b-app.exe"}" --silencieux'  # espaces : entre guillemets
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert demarrage.commande() == f'"{scripts / "python.exe"}" --silencieux'


@pytest.mark.skipif(sys.platform != "win32", reason="vrai registre : Windows seulement")
def test_vrai_registre_windows(monkeypatch):
    import winreg

    monkeypatch.setattr(demarrage, "CLE", r"Software\ReelCortexEssai\Run")
    monkeypatch.setattr(demarrage, "CLE_WINDOWS", r"Software\ReelCortexEssai\Approuve")
    try:
        assert demarrage.etat()["actif"] is False
        assert demarrage.regler(True) == {"disponible": True, "actif": True, "eteint_windows": False, "autre_copie": False}
        assert demarrage.regler(False)["actif"] is False
    finally:
        for c in (r"Software\ReelCortexEssai\Run", r"Software\ReelCortexEssai"):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, c)
            except OSError:
                pass


# ------------------------------------------------------------------ la mémoire des ports
def test_ne_prend_pas_le_port_d_un_autre_programme(reglages):
    assert demarrage.port_a_prendre(8765) == 8765 and demarrage.ports_connus(8765) == [8765]
    demarrage.noter(8765, 8766)  # 8765 est à un autre programme (une caméra, par exemple)
    assert demarrage.memoire() == {"dernier": 8766, "pris": [8765]}
    assert demarrage.port_a_prendre(8765) == 8766  # au démarrage de Windows, même si 8765 est encore libre
    assert demarrage.ports_connus(8765) == [8766]  # et on ne va plus le déranger
    demarrage.noter(8765, 8767)
    assert demarrage.port_a_prendre(8765) == 8767
    assert demarrage.memoire()["pris"] == [8765]  # 8766 était le nôtre : il reste permis
    demarrage.noter(8765, 8765)  # la caméra était éteinte cette fois-là : son port reste à elle
    assert demarrage.port_a_prendre(8765) == 8766


@pytest.mark.parametrize("contenu", ["", "{", "[]", '{"dernier": "x", "pris": [true, -1, "a"]}', '{"pris": 3}'])
def test_memoire_abimee_sans_consequence(reglages, contenu):
    demarrage._fichier().parent.mkdir(parents=True)
    demarrage._fichier().write_text(contenu, encoding="utf-8")
    assert demarrage.memoire() == {"dernier": None, "pris": []} and demarrage.port_a_prendre(8765) == 8765


# ------------------------------------------------------------------ le lancement
@pytest.fixture
def lancement(reglages, monkeypatch):
    vu = {"serveurs": [], "fenetres": [], "pages": []}

    class Faux:
        should_exit = False
    cerveau = reglages / "cerveau"
    (cerveau / ".s2b").mkdir(parents=True)
    monkeypatch.setattr("reelcortex.config.cerveau_par_defaut", lambda: cerveau)
    monkeypatch.setattr("reelcortex.config.Config.charger", staticmethod(lambda c: types.SimpleNamespace(data={"visuel": {"port": 18765}})))
    monkeypatch.setattr(app, "_repond", lambda url, delai=1.5: None)
    monkeypatch.setattr(app, "demarrer_serveur", lambda cfg, port: (vu["serveurs"].append(port), (Faux(), f"http://127.0.0.1:{port}/"))[1])
    monkeypatch.setattr(app, "repli_navigateur", lambda url, **k: vu["fenetres"].append(k))
    monkeypatch.setattr("webbrowser.open", lambda u: vu["pages"].append(u))
    return vu


def test_silencieux_n_ouvre_aucune_page(lancement):
    demarrage.noter(18765, 18766)
    assert app.main(["--silencieux"]) == 0
    assert lancement == {"serveurs": [18766], "fenetres": [{"reduite": True, "ouvrir": False}], "pages": []}


def test_silencieux_sans_cerveau_ne_fait_rien(lancement, monkeypatch):
    monkeypatch.setattr("reelcortex.config.cerveau_par_defaut", lambda: None)
    assert app.main(["--silencieux"]) == 0 and lancement["serveurs"] == []


def test_l_icone_retrouve_celui_qui_roule_deja(lancement, monkeypatch):
    """Avant : quand 8765 était occupé, l'icône ne voyait pas ReelCortex sur 8766 et en démarrait un deuxième."""
    demarrage.noter(18765, 18766)
    essais = []
    monkeypatch.setattr(app, "_repond", lambda url, delai=1.5: essais.append(url) or ({"version": "x"} if ":18766/" in url else None))
    assert app.main(["--navigateur"]) == 0
    assert lancement["pages"] == ["http://127.0.0.1:18766/"] and lancement["serveurs"] == [] and essais == ["http://127.0.0.1:18766/"]
    assert app.main(["--silencieux"]) == 0 and lancement["serveurs"] == [] and len(lancement["pages"]) == 1


def test_un_lancement_en_cours_est_attendu(lancement, monkeypatch):
    """Clic sur l'icône pendant que Windows démarre ReelCortex : son port écoute déjà, on attend sa réponse."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        demarrage.noter(s.getsockname()[1], s.getsockname()[1])
        delais = []
        monkeypatch.setattr(app, "_repond", lambda url, delai=1.5: delais.append(delai) or {"version": "x"})
        assert app.main(["--navigateur"]) == 0
    assert delais == [15] and lancement["serveurs"] == []


# ------------------------------------------------------------------ l'appli
def test_reglage_dans_l_appli_et_desinstallation():
    js = (RACINE / "reelcortex" / "web" / "atelier.js").read_text(encoding="utf-8")
    assert "...(info.windows ? [sectionDemarrage()] : [])" in js and "_t('Démarrer ReelCortex avec Windows')" in js
    assert "const mot = elt('p', 'resultat-test')" in js  # un « petit-texte » serait rangé dans la bulle « i », donc invisible
    iss = RACINE / "outils" / "exe" / "installeur.iss"
    if iss.exists():
        texte = iss.read_text(encoding="utf-8-sig")
        assert "uninsdeletevalue" not in texte  # TASK-135 : effaçait aussi l'inscription d'une autre copie
        assert "Pos(Lowercase(ExpandConstant('{app}\\')), Lowercase(Valeur)) > 0" in texte and "RegDeleteValue(" in texte


def test_route_locale_protegee(tmp_path, monkeypatch, registre):
    from fastapi.testclient import TestClient

    from reelcortex.serveur import creer_app, preparer_cerveau

    cerveau = tmp_path / "c"
    cerveau.mkdir()
    c = TestClient(creer_app(preparer_cerveau(cerveau)), base_url="http://127.0.0.1")
    assert c.get("/api/demarrage").json()["actif"] is False
    assert c.post("/api/demarrage", json={"actif": True}).status_code == 403 and not registre  # sans l'en-tête : refusé
    assert c.post("/api/demarrage", json={"actif": "oui"}, headers={"X-S2B": "1"}).status_code == 400
    assert c.post("/api/demarrage", json={"actif": True}, headers={"X-S2B": "1"}).json()["actif"] is True
