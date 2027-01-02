"""Garde-fous de sécurité valables pour TOUTES les routes, présentes et futures (TASK-113) : les routes sont énumérées
depuis l'application, donc une nouvelle action sans protection fait échouer ces tests. Données synthétiques seulement."""
import os
import re
import sys

import pytest
from fastapi.testclient import TestClient

from reelcortex import appareils, coffre, journal
from reelcortex.requetes import MAX_JSON
from reelcortex.reseau_local import PUBLICS, Reseau, creer_app_lan
from reelcortex.serveur import creer_app

from .aide_cerveau import cerveau_factice

H = {"X-S2B": "1", "Content-Type": "application/json"}
# Actions qui ouvrent une fenêtre, un programme ou le réseau, ou qui ferment ReelCortex : jamais appelées avec un corps, même brisé, dans un test.
SANS_ESSAI = ("parcourir", "/maj", "agent", "ollama", "montrer", "claude_desktop", "skill", "internet", "projets", "modeles", "quitter", "dictee", "mes_ia/ouvrir", "mes_ia/fermer")


def _routes(app, methode):
    vues = set()

    def suivre(routes):
        for r in routes:
            if methode in (getattr(r, "methods", None) or ()):
                vues.add(re.sub(r"\{[^}]+\}", "x", r.path))
            interne = getattr(r, "original_router", None) or getattr(r, "router", None)
            if interne is not None:  # routeur inclus (versions récentes de FastAPI)
                suivre(interne.routes)

    suivre(app.routes)
    return sorted(vues)


@pytest.fixture
def app(tmp_path):
    a = creer_app(cerveau_factice(tmp_path / "cerveau", n=6))
    a.state.ouvrier.lancer = lambda *x, **k: None
    return a


def test_aucune_action_sans_protection(app):
    c = TestClient(app)
    actions = _routes(app, "POST")
    assert len(actions) > 60 and any(x.startswith("/api/appareils") for x in actions)
    for chemin in actions:
        assert c.post(chemin, content=b"{}").status_code == 403, f"{chemin} : accepte sans en-tête maison"
        for origine in ("https://mechant.example", "null", "http://127.0.0.1:1"):
            assert c.post(chemin, content=b"{}", headers={**H, "Origin": origine}).status_code == 403, (chemin, origine)
    for chemin in _routes(app, "GET"):
        assert c.get(chemin, headers={"Host": "mechant.example"}).status_code == 400, chemin


@pytest.mark.parametrize("corps", [b"{", b"", b"[]", b"null", b"12", b'"a"', b"\xff\xfe\x00", b"[" * 100_000])
def test_demande_brisee_refusee_sans_planter(app, corps):
    c = TestClient(app, raise_server_exceptions=False)
    for chemin in _routes(app, "POST"):
        if not any(x in chemin for x in SANS_ESSAI):
            assert c.post(chemin, content=corps, headers=H).status_code != 500, chemin


def test_demande_trop_grosse(app):
    r = TestClient(app).post("/api/reglages", content=b"x" * (MAX_JSON + 1), headers=H)
    assert r.status_code == 413


def test_reseau_local_rien_sans_jeton_et_surface_connue(app):
    cfg = app.state.ouvrier.cfg() if callable(getattr(app.state.ouvrier, "cfg", None)) else None
    lan = creer_app_lan(Reseau(app, lambda: cfg))
    c = TestClient(lan, base_url="https://192.168.1.20", client=("192.168.1.21", 5000))
    reseau_surface = {(m, x) for m in ("GET", "POST") for x in _routes(lan, m)}
    # liste écrite à la main : ouvrir une route de plus au réseau est une décision, pas un oubli
    # /api/passage (TASK-147) : un téléphone déjà jumelé demande le lien vers l'adresse qu'il reconnaît; entre en service avec le GO d'OWNER
    assert {x for m, x in reseau_surface if m == "POST"} == {"/api/jumeler", "/api/apprendre", "/api/passage"}
    n = 0
    for methode, chemin in sorted(reseau_surface):
        if chemin in PUBLICS:
            continue
        r = c.request(methode, chemin, headers=H)
        assert r.status_code in (401, 429), (methode, chemin, r.status_code)
        n += 1
    assert n >= 15
    jeton, _ = appareils.creer_jeton("Essai")
    for chemin in ("/api/reglages", "/api/journal", "/api/lobes", "/api/partage_ia", "/api/sauvegarde", "/api/agents"):
        rep = TestClient(lan, base_url="https://192.168.1.20", client=("192.168.1.22", 5000)).get(
            chemin, headers={"Authorization": f"Bearer {jeton}"})
        assert rep.status_code == 404, chemin


@pytest.mark.parametrize("texte, secret", [
    ("Authorization: Bearer abcDEF123456789", "abcDEF"), ('{"token": "abc DEF123456"}', "DEF123"),
    ("Cookie: s2b_jeton=AAA; sessionid=BBBsecret", "BBB"), ("https://h/jumeler?invitation=ABCDEFsecret&a=1", "ABCDEF"),
    ("github_pat_" + "a1B2" * 8, "a1B2"), ("cle AIza" + "b3C4" * 9, "b3C4"), ("https://moi:motdepasse@h.example/x", "motdepasse"),
])
def test_journal_sans_secret(texte, secret):
    assert secret not in journal.masquer(texte) and "masqué" in journal.masquer(texte)


def test_journal_sans_nom_du_dossier_personnel(tmp_path, monkeypatch):
    monkeypatch.setattr(journal.Path, "home", classmethod(lambda c: journal.Path("/home/exemple")))
    journal.ecrire(tmp_path, "ERREUR", "échec sur /home/exemple/Documents/x.pdf", "File /home/exemple/a.py")
    lu = "\n".join(journal.lire(tmp_path))
    assert "exemple" not in lu and "~/Documents/x.pdf" in lu
    assert journal.masquer("Cookies refusés : réessaie") == "Cookies refusés : réessaie"  # une phrase reste lisible


@pytest.mark.skipif(sys.platform == "win32", reason="droits Unix")
def test_secrets_prives_des_la_creation(monkeypatch):
    vus = []
    vrai = os.open
    monkeypatch.setattr(coffre.os, "open", lambda f, d, m=0o777: vus.append(m) or vrai(f, d, m))
    coffre.enregistrer_cle_anthropic("sk-ant-FAUSSE-CLE-DE-TEST")
    f = coffre.enregistrer_cookies(b"# Netscape HTTP Cookie File\n")
    assert vus == [0o600, 0o600] and (f.stat().st_mode & 0o077) == 0


def test_aucune_boite_du_navigateur():
    """TASK-115 : une boîte bloquée par le navigateur annulait « Retirer l'accès » sans rien dire. Les questions sont
    posées dans la page (confirmer.js)."""
    from reelcortex.serveur import WEB

    fautes = [f"{f.name}:{n}" for f in sorted(WEB.glob("*.js")) for n, l in
              enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
              if re.search(r"(?<![\w.])(?:window\.)?(?:confirm|prompt|alert)\(", l) and not l.lstrip().startswith(("*", "/*", "//"))]
    assert not fautes, fautes
    page = (WEB / "index.html").read_text(encoding="utf-8")
    assert page.index("/web/confirmer.js") < page.index("/web/acces.js")
