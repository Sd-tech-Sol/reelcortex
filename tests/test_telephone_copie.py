"""TASK-091 : copie hors ligne du téléphone compagnon. L'essai réel (navigateur) est tests/manuel_telephone_hors_ligne.py;
ici : ce que le serveur sert et les gardes du code (données synthétiques)."""
from __future__ import annotations

from pathlib import Path

from tests.test_appareils import Appareil, _jeton_navigateur

WEB = Path(__file__).resolve().parents[1] / "reelcortex" / "web"


def test_service_worker_garde_les_donnees_seulement_si_permis():
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    assert "const MARQUE = '/__s2b/copie-permise'" in sw and "if (!permise) return fetch(req);" in sw
    assert "evenements|lan\\/|appareils" in sw  # jamais : flux d'événements, manifeste, jumelage
    assert "chercherHorsLigne" in sw and "'/partager'" in sw
    js = (WEB / "telephone_copie.js").read_text(encoding="utf-8")
    assert "r.status === 401 || retiree" in js and "X-S2B-Copie" in js and "await effacerCopie()" in js
    assert "MAX_ATTENTE = 200" in js and "s2b-liens-attente" in (WEB / "appareils_partage.js").read_text(encoding="utf-8")
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert html.index("/web/enfant.js") < html.index("/web/telephone_copie.js")
    assert "S2BTelephone.envoyerLien" in (WEB / "appareils.js").read_text(encoding="utf-8")


def test_le_telephone_recoit_ce_que_la_copie_demande(tmp_path):
    a = Appareil(tmp_path / "mere", "PC-maison")
    try:
        temoin = {"Cookie": f"s2b_jeton={_jeton_navigateur(a)}"}
        st, man, _ = a.lan("GET", "/api/lan/manifeste", entetes=temoin)
        assert st == 200 and all(len(f["sha256"]) == 64 for f in man["fichiers"])
        fiches = [f["chemin"] for f in man["fichiers"] if f["chemin"].endswith(".md")]
        assert len(fiches) == 8
        st, f, _ = a.lan("GET", f"/api/fiche?chemin={fiches[0]}", entetes=temoin)
        assert st == 200 and f["markdown"]
        st, page, _ = a.lan("GET", "/partager", entetes=temoin, brut=True)  # mise en cache sans lien partagé
        assert st == 200 and "data-attente=".encode() in page
        assert a.lan("GET", "/sw.js", brut=True)[1].startswith(b"/* Service worker")
        # droit de copie retiré : le manifeste refuse (le téléphone efface alors sa copie)
        jum = a.etat()["jumeles"][0]
        d = dict(jum["droits"], copie=False)
        assert a.local("POST", "/api/appareils/droits", {"id": jum["id"], "droits": d})[0] == 200
        assert a.lan("GET", "/api/lan/manifeste", entetes=temoin)[0] == 403
    finally:
        a.p.kill()
