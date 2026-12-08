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
    assert info["droits"] == {"envoyer": False, "toutes": False}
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


def test_internet_par_le_tunnel_seulement_avec_invitation(a):
    relai = {"Host": HOTE, "X-Forwarded-For": "203.0.113.7"}
    # fermé par défaut : une requête relayée (Funnel) est refusée, même avec Host local
    assert a.lan("GET", "/api/appareil", entetes={"X-Forwarded-For": "203.0.113.7"})[0] == 403
    assert a.lan("GET", "/api/appareil", entetes=relai)[0] == 403  # Internet fermé tant qu'il n'est pas ouvert
    assert a.local("POST", "/api/appareils/internet", {"actif": True})[0] == 400  # adresse d'abord
    assert a.local("POST", "/api/appareils/internet", {"hote": "pas un nom"})[0] == 400
    st, d = a.local("POST", "/api/appareils/internet", {"hote": f"https://{HOTE.upper()}/", "actif": True})
    assert st == 200 and d["etat"]["distance"] == {"actif": True, "hote": HOTE}
    assert a.lan("GET", "/api/appareil", entetes=relai)[0] == 200
    assert a.lan("GET", "/api/appareil", entetes={"Host": "autre.ts.net", "X-Forwarded-For": "203.0.113.7"})[0] == 403
    # par Internet : jamais le code à 6 chiffres
    code = a.local("POST", "/api/appareils/code")[1]["code"]
    st, d, _ = a.lan("POST", "/api/jumeler", {"code": code}, {"X-S2B": "1", **relai})
    assert st == 403
    assert a.lan("POST", "/api/jumeler", {"code": code}, {"X-S2B": "1", **relai, "Origin": "https://piege.exemple"})[0] == 403
    # l'invitation porte le lien public en premier
    rep = a.local("POST", "/api/appareils/inviter", {"nom": "Amie"})[1]
    assert rep["liens"][0]["genre"] == "internet" and rep["liens"][0]["lien"].startswith(f"https://{HOTE}/jumeler?invitation=")
    st, _, temoin = _accepter(a, _secret(rep, "internet"), "Amie", {**relai, "Origin": f"https://{HOTE}"})
    assert st == 200
    assert a.lan("GET", "/api/graphe", entetes={**temoin, **relai})[0] == 200
    journal = a.etat()["journal"]
    assert any(x["evenement"] == "invitation_acceptee" and x["adresse"] == "203.0.113.7" for x in journal)
    # l'hôte coupe Internet pour cette personne : seulement sur le Wi-Fi
    amie = next(j for j in a.etat()["jumeles"] if j["nom"].startswith("Amie"))
    a.local("POST", "/api/appareils/droits", {"id": amie["id"], "droits": {"internet": False}})
    assert a.lan("GET", "/api/graphe", entetes={**temoin, **relai})[0] == 403
    assert a.lan("GET", "/api/graphe", entetes=temoin)[0] == 200
    # tout fermer d'un coup
    a.local("POST", "/api/appareils/internet", {"actif": False})
    assert a.lan("GET", "/api/appareil", entetes=relai)[0] == 403


def test_droits_et_noms_valides():
    assert appareils.droits_valides({}) == appareils.DROITS_DEFAUT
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
              "Web": {f"{HOTE}:443": {"Handlers": {"/": {"Proxy": "https+insecure://localhost:8766"}}}},
              "AllowFunnel": {f"{HOTE}:443": True}}
    assert acces_distant.lire_funnel(json.dumps(statut), HOTE, 8766)
    assert not acces_distant.lire_funnel(json.dumps(statut), HOTE, 9000)
    statut["AllowFunnel"] = {}
    assert not acces_distant.lire_funnel(json.dumps(statut), HOTE, 8766)  # « serve » seul : pas public
    assert not acces_distant.lire_funnel("pas du json", HOTE, 8766)
    c = acces_distant.commandes(8766)
    assert c["activer"] == "tailscale funnel --bg https+insecure://localhost:8766"


def test_tailscale_absent(monkeypatch):
    monkeypatch.setattr(acces_distant, "executable", lambda: None)
    e = acces_distant.etat(8766)
    assert e["installe"] is False and e["funnel"] is False and "funnel" in e["commandes"]["activer"]
    assert acces_distant.activer(8766)["ok"] is False


def test_invitation_qui_arrive_dans_braincraft(a):
    rep = a.local("POST", "/api/appareils/inviter", {"nom": "Visiteur", "accueil": "braincraft",
                                                       "droits": {"categories": ["inconnue"]}})[1]
    assert rep["invitation"]["accueil"] == "braincraft"
    st, d, temoin = _accepter(a, _secret(rep))
    assert st == 200 and d["accueil"] == "braincraft"
    assert a.lan("GET", "/api/graphe", entetes=temoin)[1]["neurones"] == []  # catégorie absente : rien d'autre
    assert a.local("POST", "/api/appareils/inviter", {"nom": "x", "accueil": "ailleurs"})[0] == 400
