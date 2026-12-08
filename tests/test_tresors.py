"""Chasse au trésor (TASK-046) : chaque visiteur ne voit que SES trésors, sans contenu avant de les ouvrir, dans
l'ordre choisi; les médias restent dans le cerveau (.s2b, jamais servis tels quels); l'hôte voit qui a trouvé quoi."""
from __future__ import annotations

from urllib.parse import quote

import pytest

from reelcortex import tresors
from tests.test_acces_distant import _accepter, _secret
from tests.test_appareils import Appareil


@pytest.fixture
def a(tmp_path):
    x = Appareil(tmp_path / "A", "PC-A", n=12, graine=3)
    yield x
    x.fermer()


def _invite(a, nom, droits=None):
    rep = a.local("POST", "/api/appareils/inviter", {"nom": nom, "droits": droits or {}})[1]
    st, _, temoin = _accepter(a, _secret(rep), nom)
    assert st == 200
    ident = next(j["id"] for j in a.etat()["jumeles"] if j["nom"].startswith(nom))
    return ident, temoin


def test_chasse_au_tresor_par_personne(a):
    julie, tj = _invite(a, "Julie")
    marc, tm = _invite(a, "Marc")
    cats = sorted({n["categorie"] for n in a.local("GET", "/api/graphe")[1]["neurones"]})
    # l'hôte cache trois trésors : deux pour Julie (dans l'ordre), un pour Marc
    st, t1 = a.local("POST", "/api/tresors", {"titre": "Premier souvenir", "indice": "Là où le feu ne s'éteint jamais",
                                              "texte": "Bravo !", "lieu": {"type": "batiment", "cle": cats[0]}, "pour": [julie], "ordre": 1})
    assert st == 200
    t2 = a.local("POST", "/api/tresors", {"titre": "Photo de vacances", "indice": "Sur la place", "pour": [julie], "ordre": 2})[1]
    t3 = a.local("POST", "/api/tresors", {"titre": "Pour Marc", "texte": "secret de Marc", "pour": [marc]})[1]
    assert a.local("POST", "/api/tresors", {"titre": "x", "pour": ["inconnu"]})[0] == 400
    assert a.local("POST", "/api/tresors", {"titre": "", "pour": "tous"})[0] == 400
    assert a.local("POST", "/api/tresors", {"titre": "x", "lieu": {"type": "batiment", "cle": "../x"}})[0] == 400
    # un média (octets synthétiques) pour le 2e
    st, _ = a.local("POST", f"/api/tresors/{t2['id']}/media?nom=photo.png", None)
    import json, urllib.request
    req = urllib.request.Request(f"http://127.0.0.1:{a.port}/api/tresors/{t2['id']}/media?nom=photo.png", data=b"\x89PNG-synthetique",
                                 method="POST", headers={"X-S2B": "1"})
    with urllib.request.urlopen(req) as r:
        assert json.loads(r.read())["media"] == f"{t2['id']}.png"
    assert (a.cerveau / ".s2b" / "tresors" / "media" / f"{t2['id']}.png").exists()
    assert a.lan("GET", f"/api/image?chemin={quote('.s2b/tresors/media/' + t2['id'] + '.png')}", entetes=tj)[0] == 404

    # Julie : ses deux trésors, sans contenu, le 2e bloqué
    carte = a.lan("GET", "/api/tresors/carte", entetes=tj)[1]["tresors"]
    assert [x["titre"] for x in carte] == ["Premier souvenir", "Photo de vacances"]
    assert all("contenu" not in x for x in carte) and carte[1]["bloque"] and not carte[0]["bloque"]
    assert "secret de Marc" not in str(carte)
    assert a.lan("POST", f"/api/tresors/{t3['id']}/ouvrir", {}, {**tj, "X-S2B": "1"})[0] == 404   # pas pour elle
    assert a.lan("POST", f"/api/tresors/{t2['id']}/ouvrir", {}, {**tj, "X-S2B": "1"})[0] == 409   # le 1er d'abord
    assert a.lan("GET", f"/api/tresors/{t2['id']}/media", entetes=tj, brut=True)[0] == 404        # pas encore trouvé
    st, r1, _ = a.lan("POST", f"/api/tresors/{t1['id']}/ouvrir", {}, {**tj, "X-S2B": "1"})
    assert st == 200 and r1["premier"] and r1["contenu"]["texte"] == "Bravo !"
    st, r2, _ = a.lan("POST", f"/api/tresors/{t2['id']}/ouvrir", {}, {**tj, "X-S2B": "1"})
    assert st == 200 and r2["contenu"]["genre"] == "image" and r2["contenu"]["media"]
    st, octets, h = a.lan("GET", f"/api/tresors/{t2['id']}/media", entetes=tj, brut=True)
    assert st == 200 and octets == b"\x89PNG-synthetique" and h["content-type"] == "image/png"
    assert a.lan("POST", f"/api/tresors/{t1['id']}/ouvrir", {}, {**tj, "X-S2B": "1"})[1]["premier"] is False
    # Marc : seulement le sien
    assert [x["titre"] for x in a.lan("GET", "/api/tresors/carte", entetes=tm)[1]["tresors"]] == ["Pour Marc"]
    assert a.lan("GET", f"/api/tresors/{t2['id']}/media", entetes=tm, brut=True)[0] == 404
    # l'hôte voit qui a trouvé quoi
    liste = {t["id"]: t for t in a.local("GET", "/api/tresors")[1]["tresors"]}
    assert [x["nom"] for x in liste[t1["id"]]["trouves"]] == ["Julie"] and liste[t3["id"]]["trouves"] == []
    assert any(x["evenement"] == "tresor_trouve" for x in a.etat()["journal"])
    # catégorie cachée à Julie : le trésor qui s'y trouve disparaît de sa carte
    a.local("POST", "/api/appareils/droits", {"id": julie, "droits": {"categories": [cats[1]]}})
    assert [x["titre"] for x in a.lan("GET", "/api/tresors/carte", entetes=tj)[1]["tresors"]] == ["Photo de vacances"]
    # retirer : le média est mis de côté, jamais effacé
    assert a.local("POST", f"/api/tresors/{t2['id']}/retirer")[0] == 200
    assert (a.cerveau / ".s2b" / "tresors" / "media" / "retires" / f"{t2['id']}.png").exists()


def test_validation(tmp_path):
    c = tmp_path / "cerveau"
    t = tresors.creer(c, {"titre": "  Un   coffre  ", "pour": "tous", "ordre": 3}, set())
    assert t["titre"] == "Un coffre" and t["ordre"] == 3 and t["lieu"] == {"type": "place", "cle": ""}
    for mauvais in ({"titre": "x", "ordre": 0.5}, {"titre": "x", "ordre": 100}, {"titre": "x", "fiche": "../a.md"},
                    {"titre": "x", "lieu": {"type": "ailleurs"}}, {"titre": "x", "pour": []}):
        with pytest.raises(ValueError):
            tresors.creer(c, mauvais, {"abc"})
    with pytest.raises(ValueError):
        tresors.poser_media(c, t["id"], "virus.exe", b"x")
    assert tresors.carte(c, "quelquun")[0]["titre"] == "Un coffre"  # « tous »
