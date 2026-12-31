"""Accès à distance par invitation et droits par personne (TASK-048). Vrai serveur en sous-processus, données
synthétiques; « Internet » simulé comme le fait Tailscale Funnel : connexion depuis 127.0.0.1, en-tête
X-Forwarded-For et nom d'hôte public."""
from __future__ import annotations

import json
from urllib.parse import parse_qs, quote, urlsplit

import pytest

from reelcortex import acces_distant, appareils
from tests.test_appareils import Appareil, _jeton_navigateur

HOTE = "mon-pc.reseau-demo.ts.net"


@pytest.fixture
def a(tmp_path):
    x = Appareil(tmp_path / "A", "PC-A", n=12, graine=3)
    yield x
    x.fermer()


def _secret(rep: dict, genre: str = "local") -> str:
    lien = next(x["lien"] for x in rep["liens"] if x["genre"] == genre)
    return parse_qs(urlsplit(lien).query)["invitation"][0]


def _accepter(a: Appareil, secret: str, nom: str = "Visiteuse", entetes: dict | None = None):
    st, d, h = a.lan("POST", "/api/jumeler", {"invitation": secret, "nom": nom}, {"X-S2B": "1", **(entetes or {})})
    if st != 200:
        return st, d, None
    return st, d, {"Cookie": "s2b_jeton=" + h["set-cookie"].split(";", 1)[0].split("=", 1)[1]}


def test_invitation_limitee_a_une_categorie(a):
    jeton_hote = _jeton_navigateur(a)  # accès d'avant : il garde tout
    tout = a.lan("GET", "/api/graphe", entetes={"Cookie": f"s2b_jeton={jeton_hote}"})[1]
    cats = sorted({n["categorie"] for n in tout["neurones"]})
    assert len(cats) >= 2
    permise, cachee = cats[0], cats[1]
    e = a.etat()
    assert set(e["categories"]) >= set(cats) and e["jumeles"][0]["droits"]["categories"] == "toutes"

    rep = a.local("POST", "/api/appareils/inviter", {"nom": "Julie", "heures": 24,
                                                       "droits": {"categories": [permise], "envoyer": False}})[1]
    assert rep["invitation"]["nom"] == "Julie" and "empreinte" not in rep["invitation"] and rep["qrs"]
    assert not any(x["genre"] == "internet" for x in rep["liens"])  # Internet fermé : pas de lien public
    secret = _secret(rep)
    brut = (a.dossier / "config" / "reelcortex" / "appareils" / "appareils.json").read_text(encoding="utf-8")
    assert secret not in brut  # seulement l'empreinte
    st, page, _ = a.lan("GET", f"/jumeler?invitation={quote(secret)}", brut=True)
    assert st == 200 and "t’invite".encode() in page and b"jumeler.js" in page
    st, _, temoin = _accepter(a, secret, "Julie")
    assert st == 200
    # une seule fois
    assert _accepter(a, secret)[0] == 403

    g = a.lan("GET", "/api/graphe", entetes=temoin)[1]
    assert g["neurones"] and {n["categorie"] for n in g["neurones"]} == {permise}
    assert [r["nom"] for r in g["regions"]] == [permise]
    ids = {n["id"] for n in g["neurones"]}
    assert all(s["source"] in ids and s["target"] in ids for s in g["synapses"])
    assert g["stade"]["fiches"] == len(g["neurones"])
    autre = next(n for n in tout["neurones"] if n["categorie"] == cachee)
    assert a.lan("GET", f"/api/fiche?chemin={quote(autre['id'])}", entetes=temoin)[0] == 404
    assert a.lan("GET", f"/api/fiche?chemin={quote(g['neurones'][0]['id'])}", entetes=temoin)[0] == 200
    res = a.lan("GET", "/api/chercher?q=fiche&n=100", entetes=temoin)[1]["resultats"]
    assert all(r["chemin"].split("/")[0] == permise for r in res)
    mondes = a.lan("GET", "/api/mondes", entetes=temoin)[1]
    assert [c["categorie"] for c in mondes["categories"]] == [permise]
    assert a.lan("GET", f"/api/monde?categorie={quote(cachee)}", entetes=temoin)[0] == 404
    assert a.lan("GET", f"/api/monde?categorie={quote(permise)}", entetes=temoin)[0] == 200
    ev = a.lan("GET", "/api/evolution", entetes=temoin)[1]["evenements"]
    assert all(x.get("categorie") == permise for x in ev)
    info = a.lan("GET", "/api/info", entetes=temoin)[1]
    assert info["droits"] == {"envoyer": False, "copie": False, "toutes": False}
    lien = {"texte": "https://www.tiktok.com/@demo/video/7000000000000000002"}
    assert a.lan("POST", "/api/apprendre", lien, {**temoin, "X-S2B": "1"})[0] == 403
    assert a.lan("GET", "/api/lan/manifeste", entetes=temoin)[0] == 403
    # l'hôte ouvre tout en un clic
    julie = next(j for j in a.etat()["jumeles"] if j["nom"].startswith("Julie"))
    assert julie["genre"] == "invite" and julie["droits"]["categories"] == [permise]
    st, e2 = a.local("POST", "/api/appareils/droits", {"id": julie["id"], "droits": {"categories": "toutes", "envoyer": True}})
    assert st == 200
    assert len(a.lan("GET", "/api/graphe", entetes=temoin)[1]["neurones"]) == len(tout["neurones"])
    assert a.lan("POST", "/api/apprendre", lien, {**temoin, "X-S2B": "1"})[0] == 200
    assert a.local("POST", "/api/appareils/droits", {"id": julie["id"], "droits": {"categories": ["../x"]}})[0] == 400
    assert a.local("POST", "/api/appareils/droits", {"id": "inconnu", "droits": {}})[0] == 404
    journal = [x["evenement"] for x in a.etat()["journal"]]
    assert "invitation" in journal and "invitation_acceptee" in journal and "invitation_refusee" in journal


def test_invitation_annulee_ou_expiree(a):
    s1 = _secret(a.local("POST", "/api/appareils/inviter", {"nom": "Annulé"})[1])
    s2 = _secret(a.local("POST", "/api/appareils/inviter", {"nom": "Expiré", "heures": 1})[1])
    inv = {i["nom"]: i for i in a.etat()["invitations"]}
    assert set(inv) == {"Annulé", "Expiré"}
    assert a.local("POST", f"/api/appareils/invitations/{inv['Annulé']['id']}/annuler")[0] == 200
    assert _accepter(a, s1)[0] == 403
    f = a.dossier / "config" / "reelcortex" / "appareils" / "appareils.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    for i in d["invitations"]:
        i["expire_ts"] = 1.0
    f.write_text(json.dumps(d), encoding="utf-8")
    assert _accepter(a, s2)[0] == 403
    assert a.local("POST", "/api/appareils/inviter", {"nom": "x", "heures": 5})[0] == 400  # durée hors liste
    assert a.local("POST", "/api/appareils/inviter", {"nom": "<b>"})[0] == 400


def _tunnel(port, methode, chemin, corps=None, entetes=None, brut=False):
    """Comme Tailscale Funnel : HTTP vers 127.0.0.1:<port du tunnel>, Host public conservé, X-Forwarded-For ajouté."""
    import urllib.error
    import urllib.request
    h = {"Host": HOTE, "X-Forwarded-For": "203.0.113.7", "Tailscale-Funnel-Request": "?1", **(entetes or {})}
    data = None
    if corps is not None:
        data = json.dumps(corps).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(f"http://127.0.0.1:{port}{chemin}", data=data, method=methode, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, (r.read() if brut else json.loads(r.read() or b"{}")), r.headers
    except urllib.error.HTTPError as e:
        c = e.read()
        try:
            c = c if brut else json.loads(c or b"{}")
        except json.JSONDecodeError:
            pass
        return e.code, c, e.headers


@pytest.fixture
def at(tmp_path):
    from tests.test_appareils import _port
    pt = _port()
    x = Appareil(tmp_path / "A", "PC-A", n=12, graine=3, env={"S2B_PORT_TUNNEL": str(pt)})
    x.port_tunnel = pt
    yield x
    x.fermer()


def test_internet_par_le_tunnel_seulement_avec_invitation(at):
    a, pt = at, at.port_tunnel
    relai = {"Host": HOTE, "X-Forwarded-For": "203.0.113.7"}
    # l'écouteur du réseau local refuse le nom public et tout ce qui est relayé (même avec Host local)
    assert a.lan("GET", "/api/appareil", entetes={"X-Forwarded-For": "203.0.113.7"})[0] == 403
    assert a.lan("GET", "/api/appareil", entetes=relai)[0] == 403
    with pytest.raises(OSError):  # pas de point d'entrée Internet tant que l'accès est fermé
        _tunnel(pt, "GET", "/api/appareil")
    assert a.local("POST", "/api/appareils/internet", {"actif": True})[0] == 400  # adresse d'abord
    assert a.local("POST", "/api/appareils/internet", {"hote": "pas un nom"})[0] == 400
    st, d = a.local("POST", "/api/appareils/internet", {"hote": f"https://{HOTE.upper()}/", "actif": True})
    assert st == 200 and d["etat"]["distance"] == {"actif": True, "hote": HOTE, "funnel": 0, "alerte": ""}
    assert _tunnel(pt, "GET", "/api/appareil")[0] == 200
    assert _tunnel(pt, "GET", "/api/appareil", entetes={"Host": "127.0.0.1"})[0] == 403        # seulement le nom public
    assert _tunnel(pt, "GET", "/api/appareil", entetes={"Host": "autre.ts.net"})[0] == 403
    assert a.lan("GET", "/api/appareil", entetes=relai)[0] == 403                              # toujours pas par le LAN
    # par Internet : jamais le code à 6 chiffres
    code = a.local("POST", "/api/appareils/code")[1]["code"]
    assert _tunnel(pt, "POST", "/api/jumeler", {"code": code}, {"X-S2B": "1"})[0] == 403
    assert _tunnel(pt, "POST", "/api/jumeler", {"code": code}, {"X-S2B": "1", "Origin": "https://piege.exemple"})[0] == 403
    # un accès jumelé sur le Wi-Fi n'entre PAS par Internet tant que l'hôte ne l'a pas ouvert
    jeton = _jeton_navigateur(a)
    tel = {"Cookie": f"s2b_jeton={jeton}"}
    assert _tunnel(pt, "GET", "/api/graphe", entetes=tel)[0] == 403
    tel_id = next(j["id"] for j in a.etat()["jumeles"] if j["nom"] == "Téléphone test")
    a.local("POST", "/api/appareils/droits", {"id": tel_id, "droits": {"internet": True}})
    assert _tunnel(pt, "GET", "/api/graphe", entetes=tel)[0] == 200
    # une invitation sans Internet : pas de lien public, et refusée par le tunnel
    sans = a.local("POST", "/api/appareils/inviter", {"nom": "Voisin", "droits": {"internet": False}})[1]
    assert not any(x["genre"] == "internet" for x in sans["liens"])
    assert _tunnel(pt, "POST", "/api/jumeler", {"invitation": _secret(sans), "nom": "V"}, {"X-S2B": "1"})[0] == 403
    assert _accepter(a, _secret(sans), "Voisin")[0] == 200  # mais elle vaut sur le Wi-Fi
    # l'invitation porte le lien public en premier
    rep = a.local("POST", "/api/appareils/inviter", {"nom": "Amie"})[1]
    assert rep["liens"][0]["genre"] == "internet" and rep["liens"][0]["lien"].startswith(f"https://{HOTE}/jumeler?invitation=")
    st, _, h = _tunnel(pt, "POST", "/api/jumeler", {"invitation": _secret(rep, "internet"), "nom": "Amie"},
                       {"X-S2B": "1", "Origin": f"https://{HOTE}"})
    assert st == 200
    temoin = {"Cookie": "s2b_jeton=" + h["set-cookie"].split(";", 1)[0].split("=", 1)[1]}
    assert _tunnel(pt, "GET", "/api/graphe", entetes=temoin)[0] == 200
    journal = a.etat()["journal"]
    assert any(x["evenement"] == "invitation_acceptee" and x["adresse"] == "203.0.113.7" for x in journal)
    # l'hôte coupe Internet pour cette personne : seulement sur le Wi-Fi
    amie = next(j["id"] for j in a.etat()["jumeles"] if j["nom"].startswith("Amie"))
    a.local("POST", "/api/appareils/droits", {"id": amie, "droits": {"internet": False}})
    assert _tunnel(pt, "GET", "/api/graphe", entetes=temoin)[0] == 403
    assert a.lan("GET", "/api/graphe", entetes=temoin)[0] == 200
    # tout fermer d'un coup : le point d'entrée s'arrête
    a.local("POST", "/api/appareils/internet", {"actif": False})
    with pytest.raises(OSError):
        _tunnel(pt, "GET", "/api/appareil")


def test_copie_et_flux_respectent_les_droits(a):
    tout = a.lan("GET", "/api/graphe", entetes={"Cookie": f"s2b_jeton={_jeton_navigateur(a)}"})[1]
    cats = sorted({n["categorie"] for n in tout["neurones"]})
    rep = a.local("POST", "/api/appareils/inviter", {"nom": "Copieur", "droits": {"categories": [cats[0]], "copie": True}})[1]
    st, _, temoin = _accepter(a, _secret(rep), "Copieur")
    m = a.lan("GET", "/api/lan/manifeste", entetes=temoin)[1]["fichiers"]
    assert m and all(f["chemin"].split("/")[0] == cats[0] for f in m)
    cachee = next(n["id"] for n in tout["neurones"] if n["categorie"] == cats[1])
    assert a.lan("GET", f"/api/lan/fichier?chemin={quote(cachee)}", entetes=temoin, brut=True)[0] == 404
    assert a.lan("GET", f"/api/lan/fichier?chemin={quote(m[0]['chemin'])}", entetes=temoin, brut=True)[0] == 200
    assert a.lan("GET", "/api/file", entetes=temoin)[1]["compte"] == {}
    g = a.lan("GET", "/api/graphe", entetes=temoin)[1]
    assert sum(n["degre"] for n in g["neurones"]) == 2 * len(g["synapses"])
    # flux d'événements : coupé après le retrait de l'accès
    import ssl
    import time
    import urllib.request
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
    r = urllib.request.urlopen(urllib.request.Request(f"https://127.0.0.1:{a.port_lan}/api/evenements", headers=temoin), timeout=30, context=ctx)
    ident = next(j["id"] for j in a.etat()["jumeles"] if j["nom"].startswith("Copieur"))
    # revue 048-9 : l'hôte change ce que l'invité voit → la page ouverte de l'invité en est avertie en quelques secondes
    assert a.local("POST", "/api/appareils/droits", {"id": ident, "droits": {"categories": [cats[1]]}})[0] == 200
    debut, recu = time.monotonic(), b""
    while b"event: droits" not in recu:
        recu += r.read1(256) if hasattr(r, "read1") else r.read(16)
        assert time.monotonic() - debut < 10, recu[-200:]
    # revue 048-10 : un flux qui se connecte APRÈS le changement, avec l'empreinte d'un graphe plus ancien, avertit aussi
    g2 = a.lan("GET", "/api/graphe", entetes=temoin)[1]
    assert g2["droits_v"] and g2["droits_v"] != g["droits_v"] and {n["categorie"] for n in g2["neurones"]} == {cats[1]}
    vieux = urllib.request.urlopen(urllib.request.Request(f"https://127.0.0.1:{a.port_lan}/api/evenements?droits_v={g['droits_v']}",
                                                          headers=temoin), timeout=30, context=ctx)
    assert b"event: droits" in vieux.read1(256)
    vieux.close()
    a_jour = urllib.request.urlopen(urllib.request.Request(f"https://127.0.0.1:{a.port_lan}/api/evenements?droits_v={g2['droits_v']}",
                                                           headers=temoin), timeout=30, context=ctx)
    a_jour.close()  # à jour : rien d'envoyé d'emblée (la boucle ne parle qu'au changement ou au ping)
    assert a.local("POST", "/api/appareils/revoquer", {"id": ident})[0] == 200
    debut = time.monotonic()
    while r.read(64):
        assert time.monotonic() - debut < 15
    assert time.monotonic() - debut < 15
    # corps de jumelage trop gros : refusé
    assert a.lan("POST", "/api/jumeler", b"x" * 5000, {"X-S2B": "1"})[0] == 413


def test_droits_et_noms_valides():
    assert appareils.droits_valides({}) == appareils.DROITS_DEFAUT and appareils.DROITS_DEFAUT["internet"] is False
    d = appareils.droits_valides({"categories": ["a", "a", "b"], "envoyer": False})
    assert d["categories"] == ["a", "b"] and d["envoyer"] is False and d["copie"] is True
    for mauvais in ({"categories": "rien"}, {"categories": [".s2b"]}, {"categories": ["a/b"]}, {"envoyer": "oui"},
                    {"categories": ["x"] * 0 + ["y" * 121]}):
        with pytest.raises(ValueError):
            appareils.droits_valides(mauvais)
    assert appareils.droits_de({"droits": {"categories": 5}})["categories"] == []  # abîmé : le moins possible
    assert appareils.categorie_permise({"categories": "toutes"}, "x")
    assert not appareils.categorie_permise({"categories": ["a"]}, "x")
    assert appareils.hote_distance_valide(" HTTPS://Mon-PC.Demo.ts.net/chemin ") == "mon-pc.demo.ts.net"
    assert appareils.hote_distance_valide("") == ""
    for mauvais in ("localhost", "s2b.invalid", "pas un nom", "a..b.net", "-x.ts.net", "1.2.3.4"):
        with pytest.raises(ValueError):
            appareils.hote_distance_valide(mauvais)


def test_funnel_lu_et_commandes():
    statut = {"TCP": {"443": {"HTTPS": True}},
              "Web": {f"{HOTE}:443": {"Handlers": {"/": {"Proxy": "http://127.0.0.1:8768"}}}},
              "AllowFunnel": {f"{HOTE}:443": True}}
    assert acces_distant.lire_funnel(json.dumps(statut), HOTE, 8768)
    assert not acces_distant.lire_funnel(json.dumps(statut), HOTE, 9000)
    statut["AllowFunnel"] = {}
    assert acces_distant.lire_funnel(json.dumps(statut), HOTE, 8768) is False  # « serve » seul : pas public
    assert acces_distant.lire_funnel("pas du json", HOTE, 8768) is None          # illisible : état inconnu
    statut["AllowFunnel"] = {f"{HOTE}:443": True}
    statut["Web"][f"{HOTE}:443"]["Handlers"] = {"/autre": {"Proxy": "http://127.0.0.1:8768"}}
    assert acces_distant.lire_funnel(json.dumps(statut), HOTE, 8768) is False  # seulement la racine « / »
    # types inattendus : état inconnu (jamais « absent »)
    for mauvais in ({"AllowFunnel": []}, {"Web": []}, {"Web": {f"{HOTE}:443": {"Handlers": []}}}, {"TCP": {"443": []}}, []):
        assert acces_distant.port_443(json.dumps(mauvais), HOTE) is None
    assert acces_distant.port_443("", HOTE) is None
    # un service privé sur un autre chemin du 443 : vu comme occupant le port
    p = acces_distant.port_443(json.dumps({"Web": {f"{HOTE}:443": {"Handlers": {"/prive": {"Proxy": "http://127.0.0.1:9"}}}}}), HOTE)
    assert p == {"racine": "", "autres": ["/prive"], "tcp_etranger": False, "public": False}
    c = acces_distant.commandes(8768)
    assert c["activer"] == "tailscale funnel --bg http://127.0.0.1:8768"


def test_tailscale_absent(monkeypatch):
    monkeypatch.setattr(acces_distant, "executable", lambda: None)
    e = acces_distant.etat(8766)
    assert e["installe"] is False and e["funnel"] is None and "funnel" in e["commandes"]["activer"]
    assert acces_distant.activer(8766)["ok"] is False


def test_invitation_qui_arrive_dans_braincraft(a):
    rep = a.local("POST", "/api/appareils/inviter", {"nom": "Visiteur", "accueil": "braincraft",
                                                       "droits": {"categories": ["inconnue"]}})[1]
    assert rep["invitation"]["accueil"] == "braincraft"
    st, d, temoin = _accepter(a, _secret(rep))
    assert st == 200 and d["accueil"] == "braincraft"
    assert a.lan("GET", "/api/graphe", entetes=temoin)[1]["neurones"] == []  # catégorie absente : rien d'autre
    assert a.local("POST", "/api/appareils/inviter", {"nom": "x", "accueil": "ailleurs"})[0] == 400


FAUX_TAILSCALE = r"""#!/usr/bin/env python3
# Faux « tailscale » pour les essais : garde l'état du relais dans un fichier, peut échouer sur demande.
import json, os, sys
d = os.environ["FAUX_TS"]
etat = os.path.join(d, "relais"); trace = os.path.join(d, "trace.log")
a = sys.argv[1:]
open(trace, "a").write(" ".join(a) + "\n")
cible = open(etat).read() if os.path.exists(etat) else ""
if a[:2] == ["status", "--json"]:
    print(json.dumps({"BackendState": "Running", "Self": {"DNSName": "mon-pc.reseau-demo.ts.net."}}))
elif a[:3] == ["funnel", "status", "--json"]:
    if os.path.exists(os.path.join(d, "statut_ko")):
        sys.exit(1)
    if os.path.exists(os.path.join(d, "statut_vide")):
        sys.exit(0)  # code 0 mais aucune sortie : état inconnu
    h = "mon-pc.reseau-demo.ts.net:443"
    handlers = {}
    if cible:
        handlers["/"] = {"Text": "bonjour"} if cible == "texte" else {"Proxy": cible}
    if os.path.exists(os.path.join(d, "montage_prive")):  # un service PRIVÉ (tailscale serve) sur un autre chemin du 443
        handlers["/prive"] = {"Proxy": "http://127.0.0.1:9"}
    out = {}
    if handlers:
        out = {"TCP": {"443": {"HTTPS": True}}, "Web": {h: {"Handlers": handlers}}}
        if cible or os.path.exists(os.path.join(d, "reste_public")):  # Tailscale garde le port public s'il reste un montage
            out["AllowFunnel"] = {h: True}
    print(json.dumps(out))
elif a[:2] == ["funnel", "--bg"]:
    open(etat, "w").write(a[2])
    if os.path.exists(os.path.join(d, "course")):  # un service privé ajouté PENDANT l'ouverture (course)
        open(os.path.join(d, "montage_prive"), "w").write("1")
elif a[:2] == ["funnel", "--https=443"] and a[-1] == "off":
    if "--set-path=/" not in a:  # sans chemin, Tailscale toucherait TOUS les montages du port (revue 048-5)
        sys.exit(3)
    if os.path.exists(os.path.join(d, "echec")):
        sys.exit(1)
    if os.path.exists(etat):
        os.remove(etat)
"""


def test_cycle_de_vie_du_relais_funnel(tmp_path):
    """Revues 048-2 et 048-3 : le relais ne vise que notre porte en service, n'est oublié qu'après un retrait
    confirmé (réessayé sinon), les relais posés à la main sont gérés, et la fin du programme le retire."""
    import os
    import socket
    import stat
    from tests.test_appareils import _port
    if os.name == "nt":
        pytest.skip("faux tailscale en script exécutable")
    outils, d = tmp_path / "outils", tmp_path / "ts"
    outils.mkdir()
    d.mkdir()
    faux = outils / "tailscale"
    faux.write_text(FAUX_TAILSCALE, encoding="utf-8")
    faux.chmod(faux.stat().st_mode | stat.S_IEXEC)
    trace, relais = d / "trace.log", d / "relais"
    pt = _port()
    a = Appareil(tmp_path / "A", "PC-A", n=4, env={"S2B_PORT_TUNNEL": str(pt), "FAUX_TS": str(d),
                                                    "PATH": f"{outils}{os.pathsep}{os.environ['PATH']}"})
    ferme = False
    try:
        assert a.local("POST", "/api/appareils/internet", {"funnel": "activer"})[0] == 409   # porte fermée
        # port occupé par un autre service : la porte ne s'ouvre pas, aucun relais
        occupe = socket.socket()
        occupe.bind(("127.0.0.1", pt))
        occupe.listen(1)
        st, d1 = a.local("POST", "/api/appareils/internet", {"hote": HOTE, "actif": True})
        assert st == 200 and d1["etat"]["tunnel_en_ligne"] is False and d1["etat"]["erreur"]
        assert a.local("POST", "/api/appareils/internet", {"funnel": "activer"})[0] == 409
        assert not relais.exists()
        occupe.close()
        a.local("POST", "/api/appareils/internet", {"actif": False})
        assert a.local("POST", "/api/appareils/internet", {"actif": True})[1]["etat"]["tunnel_en_ligne"] is True
        st, d2 = a.local("POST", "/api/appareils/internet", {"funnel": "activer"})
        assert st == 200 and d2["funnel"]["ok"] and d2["etat"]["distance"]["funnel"] == pt
        assert relais.read_text() == f"http://127.0.0.1:{pt}"
        # le retrait échoue : la trace est GARDÉE; il réussit au prochain essai
        (d / "echec").write_text("1")
        assert a.local("POST", "/api/appareils/internet", {"actif": False})[1]["etat"]["distance"]["funnel"] == pt
        assert relais.exists()
        (d / "echec").unlink()
        a.local("POST", "/api/appareils/internet", {"actif": True})
        assert a.local("POST", "/api/appareils/internet", {"actif": False})[1]["etat"]["distance"]["funnel"] == 0
        assert not relais.exists()
        # état du relais INCONNU (statut illisible) : la trace reste, rien n'est effacé à l'aveugle
        a.local("POST", "/api/appareils/internet", {"actif": True})
        assert a.local("POST", "/api/appareils/internet", {"funnel": "activer"})[1]["funnel"]["ok"]
        (d / "statut_ko").write_text("1")
        assert a.local("POST", "/api/appareils/internet", {"actif": False})[1]["etat"]["distance"]["funnel"] == pt
        assert a.local("POST", "/api/appareils/internet", {"funnel": "desactiver"})[1]["funnel"]["verifie"] is False
        assert a.etat()["distance"]["funnel"] == pt
        (d / "statut_ko").unlink()
        assert a.local("POST", "/api/appareils/internet", {"reconcilier": True})[1]["relais"]["etat"] == "absent"
        assert a.etat()["distance"]["funnel"] == 0 and not relais.exists()
        # un relais posé à la main : la LECTURE ne change rien; l'action protégée le retire (porte fermée)
        relais.write_text(f"http://127.0.0.1:{pt}")
        lu = a.local("GET", "/api/appareils/internet")[1]
        assert lu["relais_manuel"] is True and relais.exists() and a.etat()["distance"]["funnel"] == 0
        assert a.local("POST", "/api/appareils/internet", {"reconcilier": True})[1]["relais"]["etat"] == "absent"
        assert not relais.exists()
        # sortie de statut VIDE (code 0) : état inconnu, la trace n'est pas effacée
        a.local("POST", "/api/appareils/internet", {"actif": True})
        assert a.local("POST", "/api/appareils/internet", {"funnel": "activer"})[1]["funnel"]["ok"]
        (d / "statut_vide").write_text("1")
        r = a.local("POST", "/api/appareils/internet", {"funnel": "desactiver"})[1]["funnel"]
        assert r["verifie"] is False and a.etat()["distance"]["funnel"] == pt
        assert a.local("POST", "/api/appareils/internet", {"funnel": "activer"})[0] == 409  # cible inconnue : rien
        (d / "statut_vide").unlink()
        assert a.local("POST", "/api/appareils/internet", {"actif": False})[1]["etat"]["distance"]["funnel"] == 0
        assert not relais.exists()
        # la racine sert du TEXTE (pas un relais) : occupée, jamais touchée
        relais.write_text("texte")
        a.local("POST", "/api/appareils/internet", {"actif": True})
        assert a.local("POST", "/api/appareils/internet", {"funnel": "activer"})[0] == 409
        assert relais.read_text() == "texte"
        a.local("POST", "/api/appareils/internet", {"actif": False})
        relais.unlink()
        # un service PRIVÉ sur un autre chemin du port 443 : Funnel le rendrait public → activation refusée
        (d / "montage_prive").write_text("1")
        a.local("POST", "/api/appareils/internet", {"actif": True})
        lu = a.local("GET", "/api/appareils/internet")[1]
        assert lu["port_occupe"] is True and lu["funnel"] is False
        assert a.local("POST", "/api/appareils/internet", {"funnel": "activer"})[0] == 409
        assert not relais.exists()
        a.local("POST", "/api/appareils/internet", {"actif": False})
        (d / "montage_prive").unlink()
        # course : un service privé apparaît pendant l'ouverture → notre relais est aussitôt retiré, refus expliqué
        (d / "course").write_text("1")
        (d / "reste_public").write_text("1")
        a.local("POST", "/api/appareils/internet", {"actif": True})
        st, r = a.local("POST", "/api/appareils/internet", {"funnel": "activer"})
        assert st == 409 and "port 443" in r["detail"] and not relais.exists()
        assert "vérifié" in r["detail"] and "reste public" in r["detail"]
        lu = a.local("GET", "/api/appareils/internet")[1]
        assert lu["public_autres"] is True and lu["funnel"] is False  # l'écran garde l'avertissement après la fermeture
        assert "PUBLIC" in lu["alerte"]                               # alerte gardée
        assert any("activation annulée" in x["detail"] for x in a.etat()["journal"])
        assert a.local("POST", "/api/appareils/internet", {"alerte_vue": True})[1]["alerte"] == "gardee"  # encore public
        a.local("POST", "/api/appareils/internet", {"actif": False})
        for f in ("course", "reste_public", "montage_prive"):
            (d / f).unlink()
        assert a.local("POST", "/api/appareils/internet", {"alerte_vue": True})[1]["alerte"] == "effacee"
        # course ET retrait refusé : la réponse ne prétend PAS avoir retiré le relais (revue 048-8)
        (d / "course").write_text("1")
        (d / "echec").write_text("1")
        a.local("POST", "/api/appareils/internet", {"actif": True})
        st, r = a.local("POST", "/api/appareils/internet", {"funnel": "activer"})
        assert st == 409 and "PAS confirmé" in r["detail"] and relais.exists()
        lu = a.local("GET", "/api/appareils/internet")[1]
        assert lu["relais_partage"] is True and "pas confirmé" in lu["alerte"] and a.etat()["distance"]["funnel"] == pt
        (d / "echec").unlink()
        (d / "course").unlink()
        assert a.local("POST", "/api/appareils/internet", {"reconcilier": True})[1]["relais"]["etat"] == "absent"
        assert not relais.exists() and a.etat()["distance"]["funnel"] == 0
        a.local("POST", "/api/appareils/internet", {"actif": False})
        (d / "montage_prive").unlink()
        # Funnel publie AUTRE CHOSE à la racine : jamais touché, activation refusée
        relais.write_text("http://127.0.0.1:3000")
        a.local("POST", "/api/appareils/internet", {"actif": True})
        assert a.local("POST", "/api/appareils/internet", {"funnel": "activer"})[0] == 409
        assert relais.read_text() == "http://127.0.0.1:3000"
        relais.unlink()
        # posé à la main avec la porte ouverte : pris en charge, donc retiré à la fin du programme
        relais.write_text(f"http://127.0.0.1:{pt}")
        assert a.local("POST", "/api/appareils/internet", {"reconcilier": True})[1]["relais"]["etat"] == "present"
        assert a.etat()["distance"]["funnel"] == pt
        a.fermer()
        ferme = True
        assert not relais.exists()  # fin normale du programme : relais retiré
    finally:
        if not ferme:
            a.fermer()


def test_migration_des_droits_internet_de_la_070(tmp_path, monkeypatch):
    monkeypatch.setattr(appareils, "dossier", lambda: tmp_path)
    ancien = {"id": "0123456789abcdef", "nom": "x", "actif": True, "port": 8766, "decouverte": False, "distants": [],
              "jumeles": [{"id": "a1", "nom": "Tel", "genre": "navigateur", "empreinte": "0" * 64,
                           "droits": {"categories": "toutes", "envoyer": True, "copie": True, "internet": True}},
                          {"id": "a2", "nom": "Amie", "genre": "invite", "empreinte": "1" * 64,
                           "droits": {"categories": "toutes", "envoyer": False, "copie": False, "internet": True}}]}
    (tmp_path / "appareils.json").write_text(json.dumps(ancien), encoding="utf-8")
    d = appareils.lire()
    assert d["version_droits"] == 2
    j = {e["id"]: e for e in d["jumeles"]}
    assert j["a1"]["droits"]["internet"] is False and j["a1"]["droits"]["envoyer"] is True  # le Wi-Fi ne change pas
    assert j["a2"]["droits"]["internet"] is True                                            # une invitation garde son choix
    appareils.regler_droits("a1", {"internet": True})                                        # choix explicite : gardé
    assert {e["id"]: e for e in appareils.lire()["jumeles"]}["a1"]["droits"]["internet"] is True
    monkeypatch.delenv("S2B_PORT_TUNNEL", raising=False)
    appareils.regler(port=65535)
    assert appareils.port_tunnel() == 65533


def test_recherche_sans_vieille_entree_d_index(a):
    """Revue 048-3 : une entrée d'index sous un chemin qui n'est pas une fiche réelle (alias, ancienne version) n'est
    jamais servie, quelle que soit la portée."""
    import sqlite3
    jeton = _jeton_navigateur(a)
    db = sqlite3.connect(a.cerveau / ".s2b" / "index.sqlite")
    db.execute("INSERT INTO fiches(chemin, titre, mots, questions, corps, categorie, resume) VALUES (?,?,?,?,?,?,?)",
               ("01_CUISINE_RECETTES/alias.md", "zzfantome", "", "", "zzfantome", "01_CUISINE_RECETTES", ""))
    db.commit()
    db.close()
    res = a.lan("GET", "/api/chercher?q=zzfantome", entetes={"Cookie": f"s2b_jeton={jeton}"})[1]["resultats"]
    assert res == []


def test_index_ancien_nettoye_a_la_mise_a_niveau(tmp_path):
    """Revue 048-3 : un index d'avant (version 2) perd ses entrées qui ne sont pas des fiches réelles."""
    import sqlite3
    from reelcortex.recherche import Index
    c = tmp_path / "cerveau"
    (c / "01_A").mkdir(parents=True)
    (c / "01_A" / "vraie.md").write_text("---\ntitre: v\n---\ncorps", encoding="utf-8")
    Index(c / ".s2b" / "index.sqlite").reconstruire(c)
    db = sqlite3.connect(c / ".s2b" / "index.sqlite")
    db.execute("INSERT INTO fiches(chemin, titre, mots, questions, corps, categorie, resume) VALUES ('01_A/alias.md','f','','','f','01_A','')")
    db.execute("PRAGMA user_version = 2")
    db.commit()
    db.close()
    idx = Index(c / ".s2b" / "index.sqlite")
    assert [r[0] for r in idx.db.execute("SELECT chemin FROM fiches")] == ["01_A/vraie.md"]


def test_index_contenu_reutilise_reconstruit(tmp_path):
    """Revue 048-4 : un chemin réutilisé ne garde pas l'ancien contenu indexé (la v3 reconstruit depuis les fiches)."""
    import sqlite3
    from reelcortex.recherche import Index
    c = tmp_path / "cerveau"
    (c / "01_A").mkdir(parents=True)
    (c / "01_A" / "vraie.md").write_text("---\ntitre: nouveau\n---\nnouveau contenu", encoding="utf-8")
    f = c / ".s2b" / "index.sqlite"
    Index(f)
    db = sqlite3.connect(f)
    db.execute("DELETE FROM fiches")
    db.execute("INSERT INTO fiches(chemin, titre, mots, questions, corps, categorie, resume) VALUES ('01_A/vraie.md','zzancien','','','zzancien','01_A','')")
    db.execute("PRAGMA user_version = 2")
    db.commit()
    db.close()
    idx = Index(f)
    assert idx.chercher("zzancien") == [] and idx.chercher("nouveau")


def test_index_reconstruction_interrompue_reprise(tmp_path, monkeypatch):
    """Revue 048-5 : une reconstruction qui échoue ne marque pas l'index comme migré; la suivante reprend."""
    import sqlite3
    from reelcortex import recherche
    from reelcortex.recherche import Index
    c = tmp_path / "cerveau"
    (c / "01_A").mkdir(parents=True)
    (c / "01_A" / "vraie.md").write_text("---\ntitre: nouveau\n---\nnouveau contenu", encoding="utf-8")
    f = c / ".s2b" / "index.sqlite"
    Index(f)
    db = sqlite3.connect(f)
    db.execute("INSERT INTO fiches(chemin, titre, mots, questions, corps, categorie, resume) VALUES ('01_A/vraie.md','zzancien','','','zzancien','01_A','')")
    db.execute("PRAGMA user_version = 3")
    db.commit()
    db.close()
    def panne(*a, **k):
        raise OSError("lecture impossible")
    monkeypatch.setattr(recherche, "lire_entete", panne)
    with pytest.raises(OSError):
        Index(f)
    db = sqlite3.connect(f)
    assert db.execute("PRAGMA user_version").fetchone()[0] == 3
    assert db.execute("SELECT titre FROM fiches").fetchall() == [("zzancien",)]  # rien de perdu, rien de marqué
    db.close()
    monkeypatch.undo()
    idx = Index(f)
    assert idx.chercher("zzancien") == [] and idx.chercher("nouveau")
    assert idx.db.execute("PRAGMA user_version").fetchone()[0] == Index.VERSION
