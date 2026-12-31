"""Appareils reliés (TASK-030) : jumelage, jetons, surface restreinte, épinglage. Deux vrais serveurs en
sous-processus (un dossier de réglages chacun), HTTPS du réseau local sur 127.0.0.1. Données synthétiques."""
from __future__ import annotations

import json
import os
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

RACINE_DEPOT = Path(__file__).resolve().parent.parent


def _port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Appareil:
    def __init__(self, dossier: Path, nom: str, actif: bool = True, n: int = 8, graine: int = 1, env: dict | None = None):
        self.dossier, self.nom = dossier, nom
        self.port, self.port_lan = _port(), _port()
        env = dict(os.environ, RACINE=str(dossier), PORT=str(self.port), PORT_LAN=str(self.port_lan), NOM=nom,
                   ACTIF="1" if actif else "0", N=str(n), GRAINE=str(graine), **{"S2B_LANGUE": "fr", **(env or {})})
        self.p = subprocess.Popen([sys.executable, str(RACINE_DEPOT / "tests" / "aide_appareils.py")], env=env,
                                  cwd=RACINE_DEPOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for _ in range(150):
            try:
                if self.local("GET", "/api/appareils")[0] == 200 and (not actif or self.etat()["en_ligne"]):
                    return
            except OSError:
                pass
            time.sleep(0.1)
        self.p.kill()
        raise RuntimeError(self.p.stdout.read().decode(errors="replace"))

    @property
    def cerveau(self) -> Path:
        return self.dossier / "cerveau"

    def local(self, methode, chemin, corps=None, entetes=None):
        h = {"X-S2B": "1"} if methode == "POST" else {}
        h.update(entetes or {})
        data = None
        if corps is not None:
            data = json.dumps(corps).encode()
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{chemin}", data=data, method=methode, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def etat(self):
        return self.local("GET", "/api/appareils")[1]

    def lan(self, methode, chemin, corps=None, entetes=None, brut=False):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        h = dict(entetes or {})
        data = None
        if corps is not None:
            data = corps if isinstance(corps, bytes) else json.dumps(corps).encode()
            h.setdefault("Content-Type", "application/json")
        req = urllib.request.Request(f"https://127.0.0.1:{self.port_lan}{chemin}", data=data, method=methode, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
                return r.status, (r.read() if brut else json.loads(r.read() or b"{}")), r.headers
        except urllib.error.HTTPError as e:
            contenu = e.read()
            try:
                contenu = contenu if brut else json.loads(contenu or b"{}")
            except json.JSONDecodeError:
                pass
            return e.code, contenu, e.headers

    def fermer(self):
        self.p.terminate()
        try:
            self.p.wait(5)
        except subprocess.TimeoutExpired:
            self.p.kill()


@pytest.fixture
def deux(tmp_path):
    a = Appareil(tmp_path / "A", "PC-A", n=8, graine=1)
    b = Appareil(tmp_path / "B", "PC-B", n=5, graine=2)
    yield a, b
    a.fermer()
    b.fermer()


def _jeton_navigateur(a: Appareil) -> str:
    rep = a.local("POST", "/api/appareils/code")[1]
    code = rep["code"]
    assert rep["qrs"] and rep["qrs"][0]["genre"] == "local" and rep["liens_genres"][0]["lien"] == rep["liens"][0]  # TASK-037
    st, d, h = a.lan("POST", "/api/jumeler", {"code": code, "nom": "Téléphone test"}, {"X-S2B": "1"})
    assert st == 200 and "jeton" not in d  # un navigateur ne voit jamais son jeton (témoin HttpOnly)
    temoin = h["set-cookie"]
    assert "HttpOnly" in temoin and "Secure" in temoin and "SameSite=strict" in temoin.replace("Strict", "strict")
    return temoin.split(";", 1)[0].split("=", 1)[1]


def test_desactive_par_defaut(tmp_path):
    a = Appareil(tmp_path / "A", "PC-A", actif=False)
    try:
        e = a.etat()
        assert e["actif"] is False and e["en_ligne"] is False
        with pytest.raises(OSError):  # rien n'écoute sur le réseau local
            socket.create_connection(("127.0.0.1", a.port_lan), timeout=1).close()
        assert a.local("POST", "/api/appareils/code")[0] == 409
        assert a.local("POST", "/api/appareils/reglage", {"actif": True})[1]["en_ligne"] is True
        assert a.lan("GET", "/api/appareil")[0] == 200
        assert a.local("POST", "/api/appareils/reglage", {"actif": False})[1]["en_ligne"] is False
        # réglage dans les réglages personnels, jamais dans le cerveau
        assert (tmp_path / "A" / "config" / "reelcortex" / "appareils" / "appareils.json").exists()
        assert not list((tmp_path / "A" / "cerveau").rglob("appareils*.json"))
        nom = a.etat()["moi"]["nom"]
        assert nom == "PC-A"
    finally:
        a.fermer()


def test_jumelage_navigateur_et_surface_restreinte(deux):
    a, _ = deux
    # non jumelé : tout est refusé sauf le jumelage et l'identité publique
    assert a.lan("GET", "/api/graphe")[0] == 401
    assert a.lan("GET", "/", brut=True)[0] == 401
    assert a.lan("GET", "/web/app.js", brut=True)[0] == 401
    assert a.lan("GET", "/api/graphe", entetes={"Authorization": "Bearer faux"})[0] == 401
    st, ident, _ = a.lan("GET", "/api/appareil")
    assert st == 200 and set(ident) == {"id", "nom", "port", "s2b", "version", "empreinte"}
    jeton = _jeton_navigateur(a)
    temoin = {"Cookie": f"s2b_jeton={jeton}"}
    g = a.lan("GET", "/api/graphe", entetes=temoin)[1]
    assert len(g["neurones"]) == 8 and g["lobes"] == []
    st, page, _ = a.lan("GET", "/", entetes=temoin, brut=True)
    assert st == 200 and b'data-distant="1"' in page and b"manifest.webmanifest" in page
    chemin = g["neurones"][0]["id"]
    assert a.lan("GET", f"/api/fiche?chemin={chemin}", entetes=temoin)[0] == 200
    assert a.lan("GET", "/api/chercher?q=fiche", entetes=temoin)[1]["lobes"] == []
    assert a.lan("GET", "/api/info", entetes=temoin)[1]["chemin"] is None
    # hors de la liste blanche : rien qui règle, lance ou ouvre quelque chose sur l'hôte
    for m, c in [("GET", "/api/reglages"), ("GET", "/api/journal"), ("GET", "/api/lobes"),
                 ("GET", "/api/appareils"), ("GET", "/api/projets"), ("GET", "/api/son/etat"),
                 ("POST", "/api/reglages"), ("POST", "/api/fiche/montrer"), ("POST", "/api/journal/agent"),
                 ("POST", "/api/cerveau"), ("POST", "/api/appareils/reglage"), ("POST", "/api/apprendre/fichier"),
                 ("POST", "/api/lobes"), ("GET", "/api/fiche?chemin=../.s2b/config.toml"),
                 ("GET", "/api/lan/fichier?chemin=.s2b/config.toml"), ("GET", "/api/image?chemin=.s2b/etat.sqlite")]:
        st = a.lan(m, c, {} if m == "POST" else None, {**temoin, "X-S2B": "1"}, brut=True)[0]
        assert st in (404, 405), (m, c, st)
    # la file et les mutations : seulement des nombres, aucune liste de l'hôte
    f = a.lan("GET", "/api/file", entetes=temoin)[1]
    assert f["elements"] == [] and isinstance(f["compte"], dict)
    assert a.lan("GET", "/api/mutations", entetes=temoin)[1]["mutations"] == []
    # PWA : manifeste avec cible de partage, service worker et icônes publics (aucune donnée)
    st, m, _ = a.lan("GET", "/manifest.webmanifest", brut=True)
    m = json.loads(m)
    assert st == 200 and m["share_target"]["action"] == "/partager" and m["start_url"] == "/"
    assert a.lan("GET", "/sw.js", brut=True)[0] == 200 and a.lan("GET", "/icone-192.png", brut=True)[0] == 200
    assert a.lan("GET", "/partager?url=x", brut=True)[0] == 401
    st, page, h = a.lan("GET", "/partager?url=https%3A%2F%2Fwww.tiktok.com%2F%40d%2Fvideo%2F1", entetes=temoin, brut=True)
    assert st == 200 and b"appareils_partage.js" in page and "script-src 'self'" in h["content-security-policy"]
    # écriture permise : un lien vers la file, avec l'en-tête maison et la bonne origine
    lien = {"texte": "https://www.tiktok.com/@demo/video/7000000000000000001"}
    assert a.lan("POST", "/api/apprendre", lien, temoin)[0] == 403
    assert a.lan("POST", "/api/apprendre", lien, {**temoin, "X-S2B": "1", "Origin": "https://exemple.invalid"})[0] == 403
    st, d, _ = a.lan("POST", "/api/apprendre", lien, {**temoin, "X-S2B": "1"})
    assert st == 200 and d["ajoutes"] == 1
    assert a.lan("POST", "/api/apprendre", {"texte": "pas de lien"}, {**temoin, "X-S2B": "1"})[0] == 400
    # hôte HTTP : seulement une adresse IP (anti « DNS rebinding »)
    assert a.lan("GET", "/api/graphe", entetes={**temoin, "Host": "piege.exemple.com"})[0] == 400
    # révocation : le jeton ne vaut plus rien
    ident_acces = next(j["id"] for j in a.etat()["jumeles"] if j["nom"] == "Téléphone test")
    assert a.local("POST", "/api/appareils/revoquer", {"id": ident_acces})[0] == 200
    assert a.lan("GET", "/api/graphe", entetes=temoin)[0] == 401
    # les jetons ne sont gardés que hachés, et jamais dans le cerveau
    brut = (a.dossier / "config" / "reelcortex" / "appareils" / "appareils.json").read_text(encoding="utf-8")
    assert jeton not in brut
    assert not any(jeton in f.read_text(encoding="utf-8", errors="ignore") for f in a.cerveau.rglob("*") if f.is_file()
                   and f.suffix in (".json", ".log", ".toml", ".md", ".jsonl"))
    journal = [l["evenement"] for l in a.etat()["journal"]]
    assert "jumelage_reussi" in journal and "acces_refuse" in journal and "revoque" in journal


def test_code_verrouille_et_limite(deux):
    a, _ = deux
    code = a.local("POST", "/api/appareils/code")[1]["code"]
    faux = "000000" if code != "000000" else "111111"
    for i in range(5):
        st, d, _ = a.lan("POST", "/api/jumeler", {"code": faux}, {"X-S2B": "1"})
        assert st == 403
    assert "verrouill" in d["detail"]
    assert a.lan("POST", "/api/jumeler", {"code": code}, {"X-S2B": "1"})[0] == 403  # même le bon : verrouillé
    assert a.etat()["code"]["verrouille"] is True
    # limite par adresse : au-delà de 10 essais en 5 minutes, refus net
    a.local("POST", "/api/appareils/code")
    codes = [a.lan("POST", "/api/jumeler", {"code": faux}, {"X-S2B": "1"})[0] for _ in range(6)]
    assert codes[-1] == 429
    # sans en-tête maison : refusé avant même de compter (protection contre un site web)
    assert a.lan("POST", "/api/jumeler", {"code": code})[0] == 403
    assert any(l["evenement"] == "jumelage_verrouille" for l in a.etat()["journal"])


def test_jumelage_entre_deux_ordis_epingle(deux):
    a, b = deux
    st, sonde = b.local("POST", "/api/appareils/sonder", {"adresse": "127.0.0.1", "port": a.port_lan})
    assert st == 200 and sonde["nom"] == "PC-A" and sonde["empreinte"] == a.etat()["empreinte"]
    code = a.local("POST", "/api/appareils/code")[1]
    # empreinte qui ne correspond pas : refus, aucun code envoyé
    st, d = b.local("POST", "/api/appareils/jumeler", {"adresse": "127.0.0.1", "port": a.port_lan,
                                                       "empreinte": "ab" * 32, "code": code["code"]})
    assert st == 502 and "empreinte" in d["detail"]
    st, e = b.local("POST", "/api/appareils/jumeler", {"lien": code["liens"][0].replace("127.0.0.1", "127.0.0.1")})
    assert st == 200 and e["distants"][0]["nom"] == "PC-A" and "jeton" not in e["distants"][0]
    assert any(j["genre"] == "appareil" and j["nom"] == "PC-B" for j in a.etat()["jumeles"])
    # adresse hors réseau local : refusée (pas de requête vers Internet)
    assert b.local("POST", "/api/appareils/sonder", {"adresse": "8.8.8.8", "port": 443})[0] == 502


def test_raccourci_ios(deux):
    a, _ = deux
    st, r = a.local("POST", "/api/appareils/raccourci", {"nom": "iPhone test"})
    assert st == 200 and r["urls"][0].endswith("/api/apprendre") and r["entetes"]["Authorization"].startswith("Bearer ")
    # le Raccourci envoie un JSON avec l'en-tête Authorization (sans témoin ni en-tête maison)
    st, d, _ = a.lan("POST", "/api/apprendre", {"url": "https://www.instagram.com/reel/DEMO123/"},
                     {"Authorization": r["entetes"]["Authorization"]})
    assert st == 200 and d["ajoutes"] == 1
    assert a.lan("POST", "/api/apprendre", {"url": "https://www.instagram.com/reel/DEMO124/"},
                 {"Authorization": "Bearer pas-le-bon"})[0] == 401


def test_certificat_limite_aux_adresses_privees(tmp_path):
    from cryptography import x509

    from reelcortex.certificats import Certificats

    c = Certificats(tmp_path, "abcdef0123456789")
    chaine, cle = c.assurer_serveur(["192.168.1.20"])
    ac = x509.load_pem_x509_certificate(c.ac_pem())
    nc = ac.extensions.get_extension_for_class(x509.NameConstraints)
    assert nc.critical and any(isinstance(s, x509.DNSName) for s in nc.value.permitted_subtrees)
    assert ac.extensions.get_extension_for_class(x509.BasicConstraints).value.path_length == 0
    if sys.platform != "win32":  # Windows : pas de droits POSIX (le dossier de l'usager protège)
        assert oct(cle.stat().st_mode & 0o777) == "0o600" and oct(c.ca_cle.stat().st_mode & 0o777) == "0o600"
    assert c.assurer_serveur(["192.168.1.20"]) == (chaine, cle)
    avant = c.pem.read_bytes()
    c.assurer_serveur(["10.0.0.5"])  # nouvelle adresse : certificat refait, même autorité
    assert c.pem.read_bytes() != avant and len(c.empreinte()) == 64
    c.assurer_serveur(["8.8.8.8"])  # une adresse publique n'entre jamais dans le certificat
    san = x509.load_pem_x509_certificate(c.pem.read_bytes()).extensions.get_extension_for_class(x509.SubjectAlternativeName)
    assert "8.8.8.8" not in {str(v) for v in san.value.get_values_for_type(x509.IPAddress)}


def test_decouverte_balise_sans_donnee_personnelle(tmp_path):
    pa, pb = _port(), _port()
    a = Appareil(tmp_path / "A", "PC-A", env={"DECOUVERTE": "1", "S2B_BALISE_PORT": str(pa), "S2B_BALISE_CIBLES": f"127.0.0.1:{pb}"})
    b = Appareil(tmp_path / "B", "PC-B", env={"DECOUVERTE": "1", "S2B_BALISE_PORT": str(pb), "S2B_BALISE_CIBLES": f"127.0.0.1:{pa}"})
    try:
        for _ in range(240):  # jusqu'à 60 s : sous une suite chargée, la première balise peut tarder
            v = b.etat()["voisins"]
            if v:
                break
            time.sleep(0.25)
        assert len(v) == 1 and v[0]["nom"] == "PC-A" and v[0]["port"] == a.port_lan and v[0]["jumele"] is False
        assert v[0]["empreinte"] == a.etat()["empreinte"]
        # jumelage depuis la liste des voisins : code de l'autre écran + empreinte annoncée (vérifiée, puis épinglée)
        code = a.local("POST", "/api/appareils/code")[1]["code"]
        st, e = b.local("POST", "/api/appareils/jumeler", {"adresse": v[0]["adresse"], "port": v[0]["port"],
                                                           "empreinte": v[0]["empreinte"], "code": code})
        assert st == 200 and e["distants"][0]["id"] == v[0]["id"]
        assert b.etat()["voisins"][0]["jumele"] is True
        # découverte coupée : plus de balise
        assert a.local("POST", "/api/appareils/reglage", {"decouverte": False})[0] == 200
    finally:
        a.fermer()
        b.fermer()


def test_paquet_de_balise_verifie():
    from reelcortex.decouverte import Balise, lire_paquet

    bon = {"s2b": 1, "id": "0123456789abcdef", "nom": "reelcortex-ABCD", "port": 8766, "empreinte": "a" * 64}
    assert lire_paquet(json.dumps(bon).encode(), "192.168.1.9")["nom"] == "reelcortex-ABCD"
    assert lire_paquet(json.dumps(bon).encode(), "8.8.8.8") is None  # hors réseau local
    for mauvais in [{**bon, "id": "../x"}, {**bon, "port": 22}, {**bon, "empreinte": "zz"}, {**bon, "s2b": 2}, [1, 2]]:
        assert lire_paquet(json.dumps(mauvais).encode(), "192.168.1.9") is None
    assert lire_paquet(b"x" * 2000, "192.168.1.9") is None
    assert lire_paquet(json.dumps({**bon, "nom": "<script>"}).encode(), "192.168.1.9")["nom"] == "reelcortex"
    b = Balise(lambda: {"id": "0123456789abcdef", "nom": "reelcortex-ABCD", "port": 8766, "empreinte": "b" * 64,
                        "chemin": "/secret", "cerveau": "x"})
    assert set(json.loads(b.paquet())) == {"s2b", "id", "nom", "port", "empreinte"}


def _jumeler_b_vers_a(a: Appareil, b: Appareil) -> str:
    code = a.local("POST", "/api/appareils/code")[1]
    st, e = b.local("POST", "/api/appareils/jumeler", {"lien": code["liens"][0]})
    assert st == 200, e
    return e["distants"][0]["id"]


def test_lobe_reseau_lecture_seule(deux):
    a, b = deux
    ident = _jumeler_b_vers_a(a, b)
    st, r = b.local("POST", f"/api/appareils/distants/{ident}/lobe")
    assert st == 200 and r["synchro"]["nouveaux"] >= 8 and r["lobe"]["genre"] == "reseau"
    lobe = r["lobe"]
    for _ in range(100):
        l = next(x for x in b.local("GET", "/api/lobes")[1]["lobes"] if x["id"] == lobe["id"])
        if l["etat"] == "fini" and l["docs"]:
            break
        time.sleep(0.1)
    assert l["docs"] >= 8 and l["nom"] == "PC-A"
    g = b.local("GET", "/api/graphe")[1]
    assert any(x["id"] == lobe["id"] and x["docs"] >= 8 for x in g["lobes"])  # montré comme les autres lobes
    assert b.local("GET", "/api/chercher?q=fiche")[1]["lobes"]  # recherche unifiée
    # lecture seule : pas de dépôt dans un lobe réseau
    assert b.local("POST", f"/api/lobes/{lobe['id']}/reglage", {"depot_autorise": True})[0] == 400
    # l'autre appareil change une fiche : le cache suit à la passe suivante
    fiche = a.cerveau / a.local("GET", "/api/graphe")[1]["neurones"][0]["id"]
    fiche.write_text(fiche.read_text(encoding="utf-8") + "\nNouveau paragraphe synthétique zébrure.\n", encoding="utf-8")
    assert b.local("POST", f"/api/lobes/{lobe['id']}/reindexer")[0] == 200
    for _ in range(100):
        if b.local("GET", "/api/chercher?q=z%C3%A9brure")[1]["lobes"]:
            break
        time.sleep(0.1)
    assert b.local("GET", "/api/chercher?q=z%C3%A9brure")[1]["lobes"]
    # le cache vit dans .s2b du cerveau de B, jamais ailleurs; délier efface le cache seulement
    cache = Path(lobe["chemin"])
    assert cache.is_relative_to((b.cerveau / ".s2b").resolve()) and cache.exists()
    assert b.local("POST", f"/api/lobes/{lobe['id']}/retirer")[0] == 200
    assert not cache.exists() and fiche.exists()


def test_synchronisation_conflit_et_suppression_proposee(deux, tmp_path):
    a, b = deux
    ident = _jumeler_b_vers_a(a, b)
    copie = tmp_path / "copie_de_A"
    st, r = b.local("POST", f"/api/appareils/distants/{ident}/synchroniser", {"dossier": str(copie)})
    assert st == 200 and r["nouveaux"] >= 8 and not r["conflits"]
    fiches = sorted(n["id"] for n in a.local("GET", "/api/graphe")[1]["neurones"])
    assert all((copie / f).read_bytes() == (a.cerveau / f).read_bytes() for f in fiches)
    assert not (copie / ".s2b").exists() and not list(copie.rglob("config.toml"))  # jamais les réglages de A
    f1, f2, f3 = fiches[0], fiches[1], fiches[2]
    # f1 : changée des DEUX côtés → conflit, les deux versions gardées
    (copie / f1).write_text("version locale de B\n", encoding="utf-8")
    (a.cerveau / f1).write_text((a.cerveau / f1).read_text(encoding="utf-8") + "\nmodif sur A\n", encoding="utf-8")
    # f2 : changée seulement sur A → mise à jour; f3 : supprimée sur A → seulement proposée
    (a.cerveau / f2).write_text((a.cerveau / f2).read_text(encoding="utf-8") + "\nmaj A\n", encoding="utf-8")
    (a.cerveau / f3).unlink()
    st, r = b.local("POST", f"/api/appareils/distants/{ident}/synchroniser", {})  # même dossier, retenu
    assert st == 200 and r["dossier"] == str(copie.resolve())
    assert [c["chemin"] for c in r["conflits"]] == [f1]
    assert (copie / f1).read_text(encoding="utf-8") == "version locale de B\n"
    conflit = copie / r["conflits"][0]["copie"]
    assert "(conflit PC-A" in conflit.name and conflit.read_bytes() == (a.cerveau / f1).read_bytes()
    assert (copie / f2).read_bytes() == (a.cerveau / f2).read_bytes() and r["mis_a_jour"] == 1
    assert r["suppressions_proposees"] == [f3] and (copie / f3).exists()
    # resynchroniser sans changement : pas de nouveau conflit, la suppression reste seulement proposée
    st, r2 = b.local("POST", f"/api/appareils/distants/{ident}/synchroniser", {})
    assert not r2["conflits"] and r2["suppressions_proposees"] == [f3] and (copie / f3).exists()
    # l'usager accepte : mise de côté (déplacée, pas effacée); un chemin non proposé est ignoré
    st, m = b.local("POST", f"/api/appareils/distants/{ident}/mettre_de_cote", {"chemins": [f3, f2, "../x.md"]})
    assert st == 200 and m["deplaces"] == 1 and not (copie / f3).exists() and (copie / f2).exists()
    assert list((copie / "00_SYNCHRO_MIS_DE_COTE").rglob(Path(f3).name))
    # dossier de copie refusé dans le cerveau lui-même
    assert b.local("POST", f"/api/appareils/distants/{ident}/synchroniser", {"dossier": str(b.cerveau / "x")})[0] == 400


def test_synchro_refuse_un_manifeste_piege(tmp_path):
    import hashlib

    from reelcortex import synchro

    bon = b"# fiche\n"
    sha = hashlib.sha256(bon).hexdigest()

    class Faux:
        def json(self, m, c, params=None, corps=None):
            noms = ["../../evil.md", "/etc/passwd.md", ".s2b/config.md", "A/.cache/x.md", "C:/x.md", "A/script.py",
                    "A\\..\\x.md", "A/ok.md", "A/menteur.md"]
            return {"fichiers": [{"chemin": n, "sha256": sha, "taille": len(bon), "mtime": 1.0} for n in noms]}

        def requete(self, m, c, params=None, max_octets=0):
            return 200, (b"autre contenu" if params["chemin"] == "A/menteur.md" else bon)

    d = tmp_path / "copie"
    r = synchro.tirer(Faux(), d, "X", "copie")
    assert r["nouveaux"] == 1 and (d / "A" / "ok.md").read_bytes() == bon
    assert not (d / "A" / "menteur.md").exists()  # contenu différent de l'empreinte annoncée
    assert not (tmp_path / "evil.md").exists() and len(r["refuses"]) == 8
    assert sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()) == [".s2b-synchro.json", "A/ok.md"]


def test_adresse_du_wifi_proposee_avant_tailscale_et_les_cartes_virtuelles():
    """TASK-037 : ordinateur avec Tailscale (100.x), Wi-Fi (192.168.x) et cartes de Docker/WSL (172.x) : avant, l'ordre
    alphabétique mettait Tailscale en premier (QR injoignable d'un téléphone sans Tailscale)."""
    from reelcortex import certificats
    adresses = ["100.101.102.103", "172.25.128.1", "192.168.1.20", "172.23.208.1"]
    assert sorted(adresses, key=lambda a: certificats._rang_adresse(a, {"192.168.1.20"}))[0] == "192.168.1.20"
    # même si la route par défaut passe par Tailscale (nœud de sortie), le Wi-Fi reste devant
    assert sorted(adresses, key=lambda a: certificats._rang_adresse(a, {"100.101.102.103"}))[0] == "192.168.1.20"
    assert sorted(adresses, key=lambda a: certificats._rang_adresse(a, set()))[-1] == "100.101.102.103"
    assert certificats.genre_adresse("100.101.102.103") == "tailscale" and certificats.genre_adresse("192.168.1.20") == "local"
