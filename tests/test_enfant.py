"""TASK-090 : cet appareil, enfant d'un ReelCortex « mère ». Deux vrais serveurs en sous-processus (un dossier de
réglages chacun), HTTPS du réseau local sur 127.0.0.1. Données synthétiques seulement."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.test_appareils import Appareil, _jumeler_b_vers_a

LIEN = "https://www.youtube.com/shorts/aBcDeFgHiJk"


@pytest.fixture
def mere_enfant(tmp_path):
    a = Appareil(tmp_path / "A", "PC-maison", n=8, graine=1)
    b = Appareil(tmp_path / "B", "Laptop", n=2, graine=2, actif=False)
    yield a, b, tmp_path
    a.fermer()
    b.fermer()


def _a_faire(a: Appareil) -> int:
    return a.local("GET", "/api/file")[1]["compte"].get("a_faire", 0)


def _reglages_b(tmp_path: Path) -> Path:
    return next((tmp_path / "B" / "config").rglob("appareils.json"))


def test_devenir_enfant_copie_et_envoie_a_la_mere(mere_enfant):
    a, b, tmp_path = mere_enfant
    ident = _jumeler_b_vers_a(a, b)
    copie = tmp_path / "copie_maison"
    st, e = b.local("POST", "/api/enfant/devenir", {"id": ident, "dossier": str(copie)})
    assert st == 200, e
    assert e["actif"] and e["en_ligne"] and e["nom"] == "PC-maison" and e["rapport"]["nouveaux"] >= 8
    assert "127.0.0.1" in e["adresses"]  # la mère a donné ses adresses (Wi-Fi, Tailscale) à son enfant
    # la copie est devenue le cerveau de l'enfant : il montre les fiches de la mère
    info = b.local("GET", "/api/info")[1]
    assert Path(info["chemin"]).resolve() == copie.resolve()
    assert len(b.local("GET", "/api/graphe")[1]["neurones"]) >= 8
    assert b.local("GET", "/api/chercher?q=fiche")[1]["resultats"]  # la copie est cherchable ici
    # une vidéo ajoutée sur l'enfant part à la mère (c'est elle qui apprend)
    avant = _a_faire(a)
    st, r = b.local("POST", "/api/apprendre", {"texte": LIEN})
    assert st == 200 and r["enfant"]["envoye"] and r["ajoutes"] == 1, r
    assert _a_faire(a) == avant + 1
    # les fichiers (vidéos, documents) s'ajoutent sur la mère, pas ici
    st, r = b.local("POST", "/api/apprendre/outil", {"texte": "x" * 60})
    assert st == 409 and "PC-maison" in r["detail"]


def test_hors_ligne_les_liens_attendent_puis_partent(mere_enfant):
    a, b, tmp_path = mere_enfant
    ident = _jumeler_b_vers_a(a, b)
    assert b.local("POST", "/api/enfant/devenir", {"id": ident, "dossier": str(tmp_path / "copie")})[0] == 200
    # la mère devient injoignable (PC éteint, pas d'Internet) : on vise un port fermé
    f = _reglages_b(tmp_path)
    d = json.loads(f.read_text(encoding="utf-8"))
    bon_port = d["mere"]["port"]
    from tests.test_appareils import _port
    mort = _port()
    d["mere"]["port"] = mort
    for x in d["distants"]:
        x["port"] = mort
    f.write_text(json.dumps(d), encoding="utf-8")
    avant = _a_faire(a)
    st, r = b.local("POST", "/api/apprendre", {"texte": LIEN})
    assert st == 200 and not r["enfant"]["envoye"] and r["enfant"]["en_attente"] == 1
    e = b.local("GET", "/api/enfant")[1]
    assert not e["en_ligne"] and e["en_attente"] == 1 and "injoignable" in e["erreur"]
    assert len(b.local("GET", "/api/graphe")[1]["neurones"]) >= 8  # la copie se lit toujours hors ligne
    assert _a_faire(a) == avant
    # la mère revient : la synchronisation envoie ce qui attendait
    d = json.loads(f.read_text(encoding="utf-8"))
    d["mere"]["port"] = bon_port
    for x in d["distants"]:
        x["port"] = bon_port
    f.write_text(json.dumps(d), encoding="utf-8")
    st, e = b.local("POST", "/api/enfant/synchroniser")
    assert st == 200 and e["en_ligne"] and e["en_attente"] == 0 and e["rapport"]["envoyes"] == 1
    assert _a_faire(a) == avant + 1


def test_nouvelle_fiche_de_la_mere_arrive_et_ne_plus_suivre(mere_enfant):
    a, b, tmp_path = mere_enfant
    ident = _jumeler_b_vers_a(a, b)
    copie = tmp_path / "copie"
    assert b.local("POST", "/api/enfant/devenir", {"id": ident, "dossier": str(copie)})[0] == 200
    une = next(p for p in a.cerveau.rglob("*.md") if not any(x.startswith(".") for x in p.relative_to(a.cerveau).parts))
    nouvelle = une.parent / "fiche-zebrure-nouvelle.md"
    nouvelle.write_text(une.read_text(encoding="utf-8").replace("# ", "# Zébrure ", 1) + "\nMot rare : zébrure.\n", encoding="utf-8")
    st, e = b.local("POST", "/api/enfant/synchroniser")
    assert st == 200 and e["rapport"]["nouveaux"] == 1
    assert (copie / nouvelle.relative_to(a.cerveau)).exists()
    assert b.local("GET", "/api/chercher?q=z%C3%A9brure")[1]["resultats"]  # réindexée ici aussitôt
    # ne plus suivre : la copie reste, les liens ne partent plus à la mère
    assert b.local("POST", "/api/enfant/quitter")[1] == {"actif": False}
    assert (copie / nouvelle.relative_to(a.cerveau)).exists()
    st, r = b.local("POST", "/api/apprendre", {"texte": LIEN})
    assert st == 200 and "enfant" not in r


def test_inconnu_refuse(mere_enfant):
    _, b, tmp_path = mere_enfant
    st, r = b.local("POST", "/api/enfant/devenir", {"id": "0123456789abcdef", "dossier": str(tmp_path / "x")})
    assert st == 400 and "jumelle" in r["detail"]
    assert b.local("POST", "/api/enfant/synchroniser")[0] == 409


def test_ecrans_de_l_enfant():
    """Premier lancement : « J'ai déjà un ReelCortex »; Réglages › Appareils : « Suivre comme mère »; pastille."""
    web = Path(__file__).resolve().parents[1] / "reelcortex" / "web"
    html = (web / "index.html").read_text(encoding="utf-8")
    assert html.index("/web/appareils.js") < html.index("/web/enfant.js")
    atelier = (web / "atelier.js").read_text(encoding="utf-8")
    assert "J’ai déjà un ReelCortex sur un autre appareil" in atelier and "window.S2BEnfant.assistant(c," in atelier
    assert "if (d.enfant) {" in atelier  # Apprendre dit que le lien est parti à la mère, ou qu'il attend
    js = (web / "enfant.js").read_text(encoding="utf-8")
    for route in ("/api/appareils/sonder", "/api/appareils/jumeler", "/api/enfant/devenir", "/api/enfant/synchroniser"):
        assert route in js
    assert "Relier mes appareils (réseau local)" in js  # le vrai nom de la case, côté mère
    assert "Tailscale" in js and "pastille-enfant" in js
    assert "window.S2BEnfant.blocDistant(d, etatEnfant, dessiner)" in (web / "appareils.js").read_text(encoding="utf-8")


def test_un_ordinateur_lent_a_le_temps_de_repondre(monkeypatch, tmp_path):
    """TASK-142 : la première liste d'un gros cerveau prend plus de temps que les 15 s accordées aux autres demandes."""
    import http.client
    import threading
    import time
    from http.server import BaseHTTPRequestHandler, HTTPServer

    from reelcortex import client_appareil as cli
    from reelcortex import synchro

    class Lent(BaseHTTPRequestHandler):
        def do_GET(self):
            time.sleep(1.2)
            try:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"fichiers": []}')
            except OSError:
                pass

        def log_message(self, *a):
            pass
    s = HTTPServer(("127.0.0.1", 0), Lent)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setattr(http.client, "HTTPSConnection", lambda h, p, timeout=None, context=None: http.client.HTTPConnection(h, p, timeout=timeout))
    c = cli.Client("127.0.0.1", s.server_port, delai=0.3)
    try:
        assert synchro.tirer(c, tmp_path / "copie", "PC")["fichiers"] == 0
        with pytest.raises(cli.ErreurAppareil):  # les autres demandes, elles, n'attendent pas
            c.json("GET", "/api/info")
    finally:
        s.shutdown()
        s.server_close()
    debut = time.time()
    with pytest.raises(cli.ErreurAppareil):  # éteint : on le sait tout de suite
        synchro.tirer(c, tmp_path / "copie", "PC")
    assert time.time() - debut < 3
