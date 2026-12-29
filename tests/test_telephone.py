"""TASK-116 : ReelCortex sur le téléphone. Rien d'éblouissant, rien de lent, aucun « Not Found », et on entre dans une
catégorie. Le comportement au doigt a été essayé dans un Android simulé; ici, ce qui ne doit pas revenir."""
from __future__ import annotations

import gzip
import json
import re
import ssl
import urllib.request
from pathlib import Path
from urllib.parse import quote

from reelcortex import graphe, recherche
from tests.test_appareils import Appareil, _jeton_navigateur

WEB = Path(__file__).parent.parent / "reelcortex" / "web"


def lire(nom: str) -> str:
    return (WEB / nom).read_text(encoding="utf-8")


def _fiche(cerveau: Path, cat: str, nom: str, titre: str, corps: str = "corps") -> Path:
    f = cerveau / cat / f"{nom}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f'---\ntitre: "{titre}"\ncategorie: {cat}\n---\n\n{corps}\n', encoding="utf-8")
    return f


# ------------------------------------------------------------------ chercher dans une catégorie
def test_chercher_dans_une_seule_categorie(tmp_path):
    _fiche(tmp_path, "01_CUISINE", "a", "Pain au levain")
    _fiche(tmp_path, "02_CAMPING", "b", "Pain sur le feu")
    _fiche(tmp_path, "02_CAMPING_HIVER", "c", "Pain gelé")
    ix = recherche.Index(tmp_path / ".s2b" / "index.sqlite")
    ix.reconstruire(tmp_path)
    assert len(ix.chercher("pain")) == 3
    assert [r["chemin"] for r in ix.chercher("pain", categorie="02_CAMPING")] == ["02_CAMPING/b.md"]  # pas CAMPING_HIVER
    assert ix.chercher("pain", categorie="%") == [] == ix.chercher("pain", categorie="' OR 1=1 --")


# ------------------------------------------------------------------ ouvrir une fiche ne relit plus tout le cerveau
def test_une_fiche_se_verifie_seule(tmp_path, monkeypatch):
    cerveau = tmp_path / "c"
    _fiche(cerveau, "01_A", "vraie", "Vraie")
    _fiche(cerveau, "00_ENTREE", "depot", "Dépôt")
    _fiche(cerveau, ".s2b", "cachee", "Cachée")
    (cerveau / "01_A" / "img").mkdir()
    (cerveau / "01_A" / "img" / "x.md").write_text("x", encoding="utf-8")
    dehors = tmp_path / "dehors.md"
    dehors.write_text("secret", encoding="utf-8")
    attendu = {f.relative_to(cerveau).as_posix() for f in recherche.fiches_du_cerveau(cerveau)}
    assert attendu == {"01_A/vraie.md"}

    def interdit(*_):
        raise AssertionError("tout le cerveau relu pour une seule fiche")
    monkeypatch.setattr(graphe, "fiches_du_cerveau", interdit)
    monkeypatch.setattr(recherche, "fiches_du_cerveau", interdit)
    assert graphe.fiche_valide(cerveau, "01_A/vraie.md") == (cerveau / "01_A" / "vraie.md").resolve()
    for mauvais in ("../dehors.md", "01_A/../../dehors.md", str(dehors), ".s2b/cachee.md", "00_ENTREE/depot.md", "01_A/img/x.md", "01_A", "", "01_A/rien.md"):
        assert graphe.fiche_valide(cerveau, mauvais) is None, mauvais
        assert recherche.est_fiche(cerveau, mauvais) is False, mauvais
    for alias in ("01_A/./vraie.md", "01_A//vraie.md", "/01_A/vraie.md", "01_A\\vraie.md"):
        assert recherche.est_fiche(cerveau, alias) is False, alias


def test_une_fiche_liee_reste_refusee(tmp_path):
    cerveau = tmp_path / "c"
    _fiche(cerveau, "01_A", "vraie", "Vraie")
    dehors = tmp_path / "dehors.md"
    dehors.write_text("secret", encoding="utf-8")
    try:
        (cerveau / "01_A" / "lien.md").symlink_to(dehors)
        (cerveau / "02_B").symlink_to(cerveau / "01_A", target_is_directory=True)
    except OSError:
        return  # Windows sans droit de créer un lien
    assert not recherche.est_fiche(cerveau, "01_A/lien.md") and not recherche.est_fiche(cerveau, "02_B/vraie.md")
    assert graphe.fiche_valide(cerveau, "01_A/lien.md") is None


# ------------------------------------------------------------------ le serveur du téléphone
def _brut(a: Appareil, jeton: str, chemin: str):
    q = urllib.request.Request(f"https://127.0.0.1:{a.port_lan}{chemin}", headers={"Cookie": f"s2b_jeton={jeton}", "Accept-Encoding": "gzip"})
    r = urllib.request.urlopen(q, context=ssl._create_unverified_context(), timeout=20)
    corps = r.read()
    return r.headers, gzip.decompress(corps) if r.headers.get("content-encoding") == "gzip" else corps


def test_serveur_du_telephone_leger_et_cherche_par_categorie(tmp_path):
    a = Appareil(tmp_path / "A", "PC-A")
    try:
        j = _jeton_navigateur(a)
        t, corps = _brut(a, j, "/web/app.js?v=1")
        assert t["content-encoding"] == "gzip" and "immutable" in t["cache-control"] and corps == (WEB / "app.js").read_bytes()
        assert t["content-security-policy"] and t["x-content-type-options"] == "nosniff"  # les protections restent
        t, _ = _brut(a, j, "/web/app.js")
        assert "immutable" not in (t["cache-control"] or "")  # sans version : jamais gardé pour toujours
        t, corps = _brut(a, j, "/api/graphe")
        assert t["content-encoding"] == "gzip" and "immutable" not in (t["cache-control"] or "")
        n = json.loads(corps)["neurones"][0]
        mot = max(re.findall(r"\w+", n["titre"]), key=len)
        _, corps = _brut(a, j, f"/api/chercher?q={quote(mot)}&categorie={quote(n['categorie'])}")
        r = json.loads(corps)["resultats"]
        assert n["id"] in {x["chemin"] for x in r} and all(x["chemin"].startswith(n["categorie"] + "/") for x in r)
        _, corps = _brut(a, j, f"/api/chercher?q={quote(mot)}&categorie=99_RIEN")
        assert json.loads(corps)["resultats"] == []
    finally:
        a.fermer()


# ------------------------------------------------------------------ l'écran
def test_fiches_sans_clavier_et_categories_qui_souvrent():
    js, css = lire("cerveau3d_ecrins.js"), lire("cerveau3d_ecrins.css")
    assert "(tactile || !c ? galerie : c).focus(" in js  # au doigt, le champ de recherche ne prend jamais la main
    assert "b.addEventListener('click', () => entrer(r.nom))" in js  # toucher une catégorie y entre
    assert "&categorie=${encodeURIComponent(dom)}" in js and "_t('Chercher dans {0}…', nomDom)" in js
    assert "'ecrin-remonter', _t('Toutes les catégories')" in js
    assert "galerie.classList.add('c3d-ecrin')" in js  # revient avec son cadre après un passage par le graphe
    assert "@media (pointer: coarse)" in css
    assert "matchMedia('(pointer: coarse)').matches ? f.querySelector('.bouton')" in lire("appareils.js")


def test_rien_ne_repond_not_found_sur_le_telephone():
    c3d = lire("cerveau3d.js")
    assert "action: distant ? () => E2().fiches('boite', BOITE)" in c3d  # la boîte à outils, en lecture
    assert "action: distant ? () => App().envoyerVideo()" in c3d
    sur_ordi = re.search(r"const SUR_ORDI = new Set\(\[(.*?)\]\)", c3d).group(1)
    for cle in ("mutations", "lobes", "appareils", "apparence", "nouveau", "projets", "journal"):
        assert f"'{cle}'" in sur_ordi, cle
    assert "window.S2BAppareils.distant) { window.S2BAppareils.reglagesTelephone(z); return; }" in lire("atelier.js")
    for f in ("enfant.js", "maj.js"):  # rien n'est demandé au démarrage que le réseau local refuse
        assert "hasAttribute('data-distant')" in lire(f), f


def test_cerveau_jamais_eblouissant_et_leger_au_doigt():
    js = lire("cerveau3d.js")
    assert "!(R.details === 'auto' && niveauDetails() === 'leger')" in js  # pas de lueur d'office sur un appareil léger
    assert "if (avecLueur()) E.composeur.render();" in js
    assert "uniform float uEclat;" in js and "function reglerLumiere()" in js  # la lumière suit la densité à l'écran
    assert "noterPeine(true)" in js  # un ordi lent s'en souvient : plus dix secondes éblouissantes à chaque ouverture
    assert "if (e.pointerType !== 'mouse') return;" in js  # tourner au doigt ne cherche plus la fiche survolée
    assert "document.body.classList.contains('ecrin-ouvert')) {" in js  # rien ne se dessine derrière une vitre
    assert "backdrop-filter: none !important" in lire("telephone.css")


def test_copie_du_telephone_reprend_ou_elle_en_etait():
    js = lire("telephone_copie.js")
    assert "faites % 25 === 0" in js and "await parLots(taches, () => ecrire(CLE_SHA, apres));" in js
    assert "await placeLibre();" in js


def test_bouton_retour_du_telephone():
    html, js = lire("index.html"), lire("retour.js")
    assert html.index("/web/cerveau3d_ecrins.js") < html.index("/web/retour.js")
    assert "if (!matchMedia('(pointer: coarse)').matches) return;" in js  # à la souris, rien ne change
    assert "history.pushState(" in js and "addEventListener('popstate'" in js
