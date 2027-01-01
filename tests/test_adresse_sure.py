"""TASK-147 : une adresse que le téléphone reconnaît (nom Tailscale, vrai certificat), sans rien installer dessus.

Le faux « tailscale » signe avec une autorité d'essai. Dans Chrome, cette autorité est installée comme le sont les autorités
publiques d'un vrai téléphone; celle de ReelCortex, elle, reste inconnue : c'est exactement ce qu'OWNER a vécu le 2026-12-31."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import socket
import ssl
import stat
import subprocess
import sys
from urllib.parse import parse_qs, urlsplit

import pytest

from tests.test_appareils import Appareil, _jeton_navigateur
from tests.test_telephone_sans_reseau import CHROME, _attendre, _gardes, _images, navigateur, navigateur_requis, sync_api  # noqa: F401

NOM = "mon-pc.reseau-demo.ts.net"
pytestmark = pytest.mark.skipif(os.name == "nt", reason="faux tailscale en script exécutable")

FAUX = r"""#!/usr/bin/env python3
import datetime as dt, json, os, sys
d = os.environ["FAUX_TS"]; a = sys.argv[1:]
open(os.path.join(d, "trace.log"), "a").write(" ".join(a) + "\n")
lu = lambda n, x: open(os.path.join(d, n)).read().strip() if os.path.exists(os.path.join(d, n)) else x
nom = lu("nom", "mon-pc.reseau-demo.ts.net")
if a[:2] == ["status", "--json"]:
    print(json.dumps({"BackendState": lu("etat", "Running"), "Self": {"DNSName": nom + "."}, "CertDomains": None if lu("sans_https", "") else [nom]}))
elif a[0] == "cert":
    if lu("echec", ""):
        print("500 Internal Server Error", file=sys.stderr); sys.exit(1)
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization as s
    from cryptography.hazmat.primitives.asymmetric import ec
    ca_cle = s.load_pem_private_key(open(os.path.join(d, "ca.key"), "rb").read(), None)
    ca = x509.load_pem_x509_certificate(open(os.path.join(d, "ca.pem"), "rb").read())
    cle = ec.generate_private_key(ec.SECP256R1()); m = dt.datetime.now(dt.timezone.utc)
    c = (x509.CertificateBuilder().subject_name(x509.Name([])).issuer_name(ca.subject).public_key(cle.public_key())
         .serial_number(x509.random_serial_number()).not_valid_before(m - dt.timedelta(days=1)).not_valid_after(m + dt.timedelta(days=int(lu("jours", "90"))))
         .add_extension(x509.SubjectAlternativeName([x509.DNSName(lu("signe", a[-1]))]), critical=True)
         .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_cle.public_key()), critical=False)
         .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False).sign(ca_cle, hashes.SHA256()))
    open(a[a.index("--cert-file") + 1], "wb").write(c.public_bytes(s.Encoding.PEM))
    open(a[a.index("--key-file") + 1], "wb").write(cle.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption()))
else:
    sys.exit(2)
"""


def _autorite(d) -> None:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization as s
    from cryptography.hazmat.primitives.asymmetric import ec

    cle = ec.generate_private_key(ec.SECP256R1())
    nom = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Autorité publique d'essai")])
    m = dt.datetime.now(dt.timezone.utc)
    c = (x509.CertificateBuilder().subject_name(nom).issuer_name(nom).public_key(cle.public_key()).serial_number(1)
         .not_valid_before(m - dt.timedelta(days=2)).not_valid_after(m + dt.timedelta(days=400))
         .add_extension(x509.SubjectKeyIdentifier.from_public_key(cle.public_key()), critical=False)
         .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
         .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True).sign(cle, hashes.SHA256()))
    (d / "ca.pem").write_bytes(c.public_bytes(s.Encoding.PEM))
    (d / "ca.key").write_bytes(cle.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption()))


def _outils(tmp_path) -> tuple:
    outils, d = tmp_path / "outils", tmp_path / "ts"
    outils.mkdir()
    d.mkdir()
    _autorite(d)
    f = outils / "tailscale"
    f.write_text(FAUX.replace("/usr/bin/env python3", sys.executable, 1), encoding="utf-8")  # celui qui a « cryptography »
    f.chmod(f.stat().st_mode | stat.S_IEXEC)
    return d, {"FAUX_TS": str(d), "PATH": f"{outils}{os.pathsep}{os.environ['PATH']}"}


@pytest.fixture
def pc(tmp_path):
    d, env = _outils(tmp_path)
    a = Appareil(tmp_path / "pc", "PC-maison", n=12, env=env)
    a.ts = d
    yield a
    a.fermer()


def _par_nom(a, methode, chemin, corps=None, entetes=None, nom=NOM, hote=None, autorite=True):
    """Une requête comme celle d'un téléphone : le nom demandé (SNI), vérifié contre l'autorité publique seulement."""
    ctx = ssl.create_default_context(cafile=str(a.ts / "ca.pem")) if autorite else ssl._create_unverified_context()
    with socket.create_connection(("127.0.0.1", a.port_lan), timeout=20) as brut, ctx.wrap_socket(brut, server_hostname=nom) as s:
        donnees = b"" if corps is None else json.dumps(corps).encode()
        tetes = {"Host": f"{hote or nom}:{a.port_lan}", "Connection": "close", "Content-Length": str(len(donnees)),
                 **({"Content-Type": "application/json"} if corps is not None else {}), **(entetes or {})}
        s.sendall(f"{methode} {chemin} HTTP/1.1\r\n".encode() + "".join(f"{k}: {v}\r\n" for k, v in tetes.items()).encode() + b"\r\n" + donnees)
        recu = b""
        while m := s.recv(65536):
            recu += m
    tete, _, contenu = recu.partition(b"\r\n\r\n")
    lignes = tete.decode("latin-1").split("\r\n")
    return int(lignes[0].split()[1]), contenu, {k.lower(): v for k, v in (x.split(": ", 1) for x in lignes[1:])}


def _preparer(a):
    st, e = a.local("POST", "/api/appareils/adresse", {"actif": True, "nom": NOM})
    assert st == 200, e
    return e


# ------------------------------------------------------------------------------- l'ordinateur
def test_rien_ne_se_fait_sans_un_oui(pc):
    e = pc.etat()["adresse_sure"]
    assert e == {"voulue": False, "prete": False, "hote": "", "fin": None, "lien": ""}
    s = pc.local("GET", "/api/appareils/adresse")[1]
    assert s["connecte"] and s["https"] and s["nom"] == NOM and not s["prete"]
    assert "cert" not in (pc.ts / "trace.log").read_text()
    with pytest.raises(ssl.SSLCertVerificationError):  # le nom n'est pas encore servi
        _par_nom(pc, "GET", "/icone.svg")
    assert _par_nom(pc, "GET", "/icone.svg", autorite=False)[0] == 400


def test_le_nom_recoit_le_vrai_certificat_et_les_adresses_gardent_le_leur(pc):
    from reelcortex.certificats import empreinte_pem

    avant = pc.lan("GET", "/certificat.pem", brut=True)[1]
    e = _preparer(pc)["adresse_sure"]
    assert e["prete"] and e["lien"] == f"https://{NOM}:{pc.port_lan}"
    assert _par_nom(pc, "GET", "/icone.svg")[0] == 200  # vérifié contre l'autorité publique, sans passe-droit
    assert _par_nom(pc, "GET", "/")[0] == 401           # le certificat ne donne aucun accès
    assert _par_nom(pc, "GET", "/icone.svg", hote="ailleurs.exemple.com")[0] == 400
    # un autre ReelCortex, qui a épinglé l'autorité de la maison, n'y voit aucun changement
    ctx = ssl.create_default_context(cadata=avant.decode())
    ctx.check_hostname = False
    with socket.create_connection(("127.0.0.1", pc.port_lan)) as b, ctx.wrap_socket(b) as s:
        assert s.version()
    assert empreinte_pem(avant) == pc.etat()["empreinte"]
    cle = next((pc.dossier / "config").rglob("adresse.pem"))
    assert stat.S_IMODE(cle.stat().st_mode) == 0o600 and [x.name for x in cle.parent.iterdir() if x.is_dir()] == []
    # retiré : la clé disparaît et le nom n'est plus servi
    assert pc.local("POST", "/api/appareils/adresse", {"actif": False})[1]["adresse_sure"]["prete"] is False
    assert not cle.exists()
    assert _par_nom(pc, "GET", "/icone.svg", autorite=False)[0] == 400


@pytest.mark.parametrize("panne, statut", [("sans_https", 409), ("etat", 409), ("echec", 502), ("signe", 502)])
def test_une_panne_de_tailscale_ne_change_rien(pc, panne, statut):
    (pc.ts / panne).write_text({"etat": "Stopped", "signe": "autre-pc.reseau-demo.ts.net"}.get(panne, "1"))
    st, r = pc.local("POST", "/api/appareils/adresse", {"actif": True, "nom": NOM})
    assert st == statut and "Tailscale" in r["detail"]
    assert pc.etat()["adresse_sure"] == {"voulue": False, "prete": False, "hote": "", "fin": None, "lien": ""}
    assert pc.lan("GET", "/icone.svg", brut=True)[0] == 200


def test_seul_le_nom_montre_a_la_personne_est_publie(pc):
    (pc.ts / "nom").write_text("nom-de-famille.reseau-demo.ts.net")
    assert pc.local("POST", "/api/appareils/adresse", {"actif": True, "nom": NOM})[0] == 409
    assert "cert" not in (pc.ts / "trace.log").read_text()


def test_le_certificat_est_refait_avant_sa_date(tmp_path, monkeypatch):
    from reelcortex import appareils
    from reelcortex.adresse_sure import AdresseSure

    d, env = _outils(tmp_path)
    for k, v in {**env, "XDG_CONFIG_HOME": str(tmp_path / "c"), "APPDATA": str(tmp_path / "c")}.items():
        monkeypatch.setenv(k, v)
    a = AdresseSure(appareils.dossier())
    assert a.entretenir() is None and not (d / "trace.log").exists()
    (d / "jours").write_text("20")
    assert a.demander(NOM)["ok"]
    appareils.regler(adresse_sure={"actif": True, "hote": NOM})
    assert a.hote() == NOM
    (d / "echec").write_text("1")
    assert a.entretenir() is False and a.hote() == NOM  # raté : l'ancien sert encore
    (d / "echec").unlink()
    (d / "jours").write_text("90")
    assert a.entretenir() is True and (a.fin() - dt.datetime.now(dt.timezone.utc)).days > 80
    assert a.entretenir() is None
    a.pem.write_bytes(b"abime")
    assert a.hote() == ""  # un fichier abîmé ne fait tomber personne : l'adresse n'est plus annoncée
    assert AdresseSure(appareils.dossier()).demander("exemple.com") == {"ok": False, "raison": "nom"}


def test_ce_qui_vient_de_l_ordinateur_lui_meme_ou_d_un_relais_est_refuse(tmp_path, monkeypatch):
    """Un relais public posé à la main (Funnel en TCP) arriverait de 127.0.0.1 avec ce nom : jamais par cette porte.
    Sans ouvrir de vrai port sur toutes les adresses : chercher le nom de l'ordinateur bloque sur les Mac de GitHub."""
    from fastapi.testclient import TestClient
    from reelcortex.reseau_local import Reseau, creer_app_lan

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    r = Reseau(None, lambda: None)
    monkeypatch.setattr(r.adresse, "hote", lambda: NOM)
    lan = creer_app_lan(r)
    demande = lambda d_ou, **h: TestClient(lan, base_url=f"https://{NOM}:8766", client=(d_ou, 5000)).get("/icone.svg", headers=h).status_code  # noqa: E731
    assert r.hote == "0.0.0.0" and demande("100.64.0.7") == 200  # un appareil du réseau Tailscale
    assert demande("127.0.0.1") == 400 and demande("::1") == 400
    assert demande("203.0.113.9") == 403                         # jamais une adresse d'Internet
    assert demande("100.64.0.7", **{"X-Forwarded-For": "203.0.113.9"}) == 403
    r.hote = "127.0.0.1"                                         # écoute limitée à cet ordinateur (essais)
    assert demande("127.0.0.1") == 200


def test_une_requete_relayee_est_refusee_meme_avec_ce_nom(pc):
    _preparer(pc)
    assert _par_nom(pc, "GET", "/icone.svg", entetes={"X-Forwarded-For": "203.0.113.9"})[0] == 403


# ------------------------------------------------------------------------------- le passage d'un téléphone déjà jumelé
def test_le_passage_garde_le_meme_acces_une_seule_fois(pc):
    jeton = _jeton_navigateur(pc)
    temoin = {"Cookie": f"s2b_jeton={jeton}"}
    passer = lambda h=temoin: pc.lan("POST", "/api/passage", {}, {**h, "X-S2B": "1"})  # noqa: E731
    assert passer()[0] == 409 and "adresse_sure" not in pc.lan("GET", "/api/info", entetes=temoin)[1]
    _preparer(pc)
    assert pc.lan("GET", "/api/info", entetes=temoin)[1]["adresse_sure"] == f"https://{NOM}:{pc.port_lan}"
    assert passer({})[0] == 401 and passer({"Authorization": f"Bearer {jeton}"})[0] == 409
    u = urlsplit(passer()[1]["lien"])
    secret = parse_qs(u.fragment)["passage"][0]
    assert u.hostname == NOM and not u.query and jeton not in u.fragment  # le secret reste après le #
    corps, tetes = {"passage": secret}, {"X-S2B": "1"}
    assert pc.lan("POST", "/api/jumeler", corps, tetes)[0] == 403           # pas à l'ancienne adresse
    st, brut, h = _par_nom(pc, "POST", "/api/jumeler", corps, tetes)
    assert st == 200, brut
    assert f"s2b_jeton={jeton};" in h["set-cookie"] and "HttpOnly" in h["set-cookie"] and "Secure" in h["set-cookie"]
    assert _par_nom(pc, "POST", "/api/jumeler", corps, tetes)[0] == 403     # une seule fois
    assert len(pc.etat()["jumeles"]) == 1                                   # aucun appareil de plus
    st, brut, _ = _par_nom(pc, "GET", "/api/info", entetes=temoin)
    assert st == 200 and "adresse_sure" not in json.loads(brut)             # déjà à la bonne adresse
    assert _par_nom(pc, "POST", "/api/passage", {}, {**temoin, **tetes})[0] == 409
    # un téléphone retiré entre-temps n'entre pas avec son lien
    secret = parse_qs(urlsplit(passer()[1]["lien"]).fragment)["passage"][0]
    pc.local("POST", "/api/appareils/revoquer", {"id": pc.etat()["jumeles"][0]["id"]})
    assert _par_nom(pc, "POST", "/api/jumeler", {"passage": secret}, tetes)[0] == 403


def test_la_page_ne_peut_joindre_que_cette_adresse_en_plus(pc):
    temoin = {"Cookie": f"s2b_jeton={_jeton_navigateur(pc)}"}
    regle = lambda: pc.lan("GET", "/", entetes=temoin, brut=True)[2]["content-security-policy"]  # noqa: E731
    avant = regle()
    assert "connect-src 'self';" in avant
    _preparer(pc)
    assert regle() == avant.replace("connect-src 'self'", f"connect-src 'self' https://{NOM}:{pc.port_lan}")


# ------------------------------------------------------------------------------- dans un navigateur sévère
def _chrome(p, pc, dossier):
    maison = dossier / "maison"
    nss = maison / ".pki" / "nssdb"
    if not nss.exists():
        nss.mkdir(parents=True)
        subprocess.run(["certutil", "-d", f"sql:{nss}", "-N", "--empty-password"], check=True)
        subprocess.run(["certutil", "-d", f"sql:{nss}", "-A", "-t", "C,,", "-n", "publique", "-i", str(pc.ts / "ca.pem")], check=True)
    return p.launch_persistent_context(
        str(maison / "profil"), executable_path=CHROME, headless=True, viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True, locale="fr-CA",
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", "--no-proxy-server", f"--host-resolver-rules=MAP {NOM} 127.0.0.1"],
        env={**os.environ, "HOME": str(maison)}, ignore_default_args=["--ignore-certificate-errors"])


@navigateur_requis
@pytest.mark.skipif(not shutil.which("certutil"), reason="certutil absent (libnss3-tools)")
def test_du_bouton_au_mode_avion_sans_rien_installer(navigateur, pc, tmp_path):  # noqa: F811
    _images(pc.cerveau, 2)
    base, pret = f"https://127.0.0.1:{pc.port_lan}/", "!!(window.S2B && window.S2B.donnees && window.S2B.donnees() && window.S2BTelephone)"
    c = _chrome(navigateur.browser_type, pc, tmp_path)
    try:
        c.add_cookies([{"name": "s2b_jeton", "value": _jeton_navigateur(pc), "url": base, "secure": True, "httpOnly": True, "sameSite": "Strict"}])
        g = c.pages[0]
        with pytest.raises(sync_api.Error, match="ERR_CERT_AUTHORITY_INVALID"):
            g.goto(base, wait_until="domcontentloaded")
        g.wait_for_timeout(800)
        g.keyboard.type("thisisunsafe", delay=40)  # « Continuer quand même », comme OWNER
        g.wait_for_url(base)
        g.evaluate("localStorage.setItem('s2b-ecran-accueil', 'graphe'); localStorage.setItem('s2b-ouverture', 'non'); localStorage.setItem('s2b-theme', 'clair')")
        g.reload(wait_until="domcontentloaded")
        _attendre(g, pret)
        _attendre(g, "S2BTelephone.etat().confiance === false")
        g.evaluate("S2BTelephone.panneau()")
        texte = g.inner_text("#copie-telephone")
        assert "« Lire en mode avion »" in texte and not g.locator(".copie-etapes").is_visible()
        # l'ordinateur prépare l'adresse pendant que cette page est déjà ouverte
        _preparer(pc)
        g.locator("#copie-telephone button", has_text="Vérifier").click()
        bouton = g.locator("#copie-telephone button", has_text="Ouvrir la nouvelle adresse")
        bouton.click()
        sur = f"https://{NOM}:{pc.port_lan}/"
        g.wait_for_url(sur, timeout=20000)  # entré sans code ni avertissement
        _attendre(g, pret)
        _attendre(g, "S2BTelephone.etat().confiance === true")
        assert g.evaluate("localStorage.getItem('s2b-theme')") == "clair" and g.evaluate("localStorage.getItem('s2b-copie-choix')") is None
        g.locator("#copie-telephone button", has_text="Copier (").click(timeout=20000)
        _attendre(g, "S2BTelephone.complete()")
        assert _gardes(g)["fiches"] == 12 and "Tes fiches sont sur ce téléphone" in g.inner_text("#copie-telephone")
        pc.p.kill()
        pc.p.wait(10)
        c.set_offline(True)
        g.goto(sur, wait_until="domcontentloaded")  # rouvert en mode avion
        _attendre(g, pret)
        g.evaluate("S2B.ouvrirFiche(S2B.donnees().neurones[0].id)")
        _attendre(g, "document.querySelector('#panneau-fiche .contenu').textContent.includes('Un point.')")
    finally:
        c.close()


@navigateur_requis
@pytest.mark.skipif(not shutil.which("certutil"), reason="certutil absent (libnss3-tools)")
def test_tailscale_eteint_sur_le_telephone_est_dit_et_n_enferme_personne(navigateur, pc, tmp_path):  # noqa: F811
    _preparer(pc)
    base = f"https://127.0.0.1:{pc.port_lan}/"
    c = navigateur.new_context(ignore_https_errors=True, locale="fr-CA", viewport={"width": 390, "height": 800})
    try:
        c.add_cookies([{"name": "s2b_jeton", "value": _jeton_navigateur(pc), "url": base, "secure": True, "httpOnly": True, "sameSite": "Strict"}])
        c.add_init_script("try { localStorage.setItem('s2b-ecran-accueil', 'graphe'); localStorage.setItem('s2b-ouverture', 'non'); } catch {}\n"
                          "ServiceWorkerContainer.prototype.register = () => Promise.reject(new DOMException('certificat', 'SecurityError'));")
        g = c.new_page()
        g.goto(base, wait_until="domcontentloaded")
        _attendre(g, "!!window.S2BTelephone && S2BTelephone.etat().confiance === false && !!S2BTelephone.etat().adresse")
        g.evaluate("S2BTelephone.panneau()")
        g.locator("#copie-telephone button", has_text="Ouvrir la nouvelle adresse").click()
        _attendre(g, "document.querySelector('.copie-avis').textContent.includes('application Tailscale')")
        assert g.locator("#copie-telephone button", has_text="Ouvrir quand même").is_visible() and g.url.startswith(base)
    finally:
        c.close()


@navigateur_requis
def test_sur_l_ordinateur_un_pas_a_la_fois(navigateur, pc):  # noqa: F811
    c = navigateur.new_context(locale="fr-CA", viewport={"width": 1280, "height": 900})
    try:
        g = c.new_page()
        g.goto(f"http://127.0.0.1:{pc.port}/?ouverture=0", wait_until="domcontentloaded")
        _attendre(g, "!!(window.S2B && window.S2B.donnees && window.S2B.donnees())")
        g.evaluate("document.querySelector('#btn-appareils') ? document.querySelector('#btn-appareils').click() : null")
        b = g.locator("#appareils-avion")
        b.wait_for(state="visible", timeout=15000)
        (pc.ts / "sans_https").write_text("1")
        b.locator("button", has_text="Préparer").click()
        _attendre(g, "document.querySelector('#appareils-avion').innerText.includes('Enable HTTPS')")
        assert b.locator("a").get_attribute("href") == "https://login.tailscale.com/admin/dns"
        (pc.ts / "sans_https").unlink()
        b.locator("button", has_text="C’est fait, continuer").click()
        g.locator("dialog.question").filter(has_text=NOM).locator("button", has_text="Continuer").click()
        _attendre(g, "document.querySelector('#appareils-avion').innerText.includes('✓ Prêt')")
        assert pc.etat()["adresse_sure"]["prete"]
    finally:
        c.close()
