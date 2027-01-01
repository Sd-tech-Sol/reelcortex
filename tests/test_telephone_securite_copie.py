"""TASK-151 (revue de la 0.11.35 par Codex, cas 12 à 14) : la copie du téléphone ne recule pas et ne s'efface pas à tort."""
from __future__ import annotations

import os
import re
import shutil

import pytest

from reelcortex.recherche import Index, fiches_du_cerveau
from reelcortex.reseau_local import Reseau
from tests.aide_cerveau import cerveau_factice
from tests.test_telephone_sans_reseau import WEB, _attendre, _gardes, _images, _telephone, mere, navigateur, navigateur_requis  # noqa: F401


# ------------------------------------------------------------------------------- l'ordinateur : ce qui ne s'ouvre pas
def _refuse(monkeypatch, *dossiers):
    vrai = os.scandir

    def scandir(d="."):
        if str(d) in {str(x) for x in dossiers}:
            raise PermissionError(13, "refusé", str(d))
        return vrai(d)
    monkeypatch.setattr(os, "scandir", scandir)


def test_un_dossier_qui_ne_s_ouvre_pas_est_annonce_et_reste_trouvable(tmp_path, monkeypatch):
    cfg = cerveau_factice(tmp_path, n=8)
    _images(cfg.cerveau, 1)
    r, index = Reseau.__new__(Reseau), Index(cfg.interne / "index.sqlite")
    r._sha = {}
    avant = index.reconstruire(cfg.cerveau)
    cat = next(iter(fiches_du_cerveau(cfg.cerveau))).parent
    n = index.db.execute("SELECT COUNT(*) FROM fiches").fetchone()[0]
    with monkeypatch.context() as m:
        _refuse(m, cat)
        for faire in (r.manifeste, r.manifeste_leger):
            illisibles = []
            assert 0 < len(faire(cfg, illisibles=illisibles)) < 16 and illisibles == [cat.name]
        assert index.reconstruire(cfg.cerveau) < avant
        assert index.db.execute("SELECT COUNT(*) FROM fiches").fetchone()[0] == n
    with monkeypatch.context() as m:
        _refuse(m, cat / "img" / "fiche-0000")
        illisibles = []
        r.manifeste_leger(cfg, illisibles=illisibles)
        assert illisibles == [f"{cat.name}/img/fiche-0000"]
    with monkeypatch.context() as m:
        _refuse(m, cfg.cerveau)
        with pytest.raises(OSError):
            index.reconstruire(cfg.cerveau)
    assert index.db.execute("SELECT COUNT(*) FROM fiches").fetchone()[0] == n


def test_la_copie_d_un_autre_cerveau_garde_ce_qui_ne_s_ouvre_pas_la_bas(tmp_path):
    from reelcortex import synchro
    from tests.test_fiches_en_securite import _Distant

    class Refuse(_Distant):
        def json(self, *a, **k):
            return super().json() | {"illisibles": self.illisibles}
    tout = {"01_A/a.md": b"a", "02_B/b.md": b"b"}
    synchro.tirer(_Distant(tout), tmp_path, "PC", "miroir")
    d = Refuse({"02_B/b.md": b"b"})
    for d.illisibles in (["01_A"], ["."]):
        r = synchro.tirer(d, tmp_path, "PC", "miroir")
        assert (tmp_path / "01_A" / "a.md").is_file() and not r["supprimes_du_cache"]
    d.illisibles = []
    assert synchro.tirer(d, tmp_path, "PC", "miroir")["supprimes_du_cache"] == 1  # vraiment effacée


def test_meme_taille_et_meme_date_se_voit(tmp_path):
    cfg = cerveau_factice(tmp_path, n=1)
    r = Reseau.__new__(Reseau)
    r._sha = {}
    f = next(iter(fiches_du_cerveau(cfg.cerveau)))
    avant, s = (r.manifeste(cfg)[0]["sha256"], r.manifeste_leger(cfg)[0]), f.stat()
    texte = f.read_text(encoding="utf-8")
    f.write_text(texte[:-2] + ("X" if texte[-2] != "X" else "Y") + texte[-1], encoding="utf-8")
    os.utime(f, ns=(s.st_atime_ns, s.st_mtime_ns))
    apres = r.manifeste(cfg)[0]["sha256"], r.manifeste_leger(cfg)[0]
    assert apres[0] != avant[0] and apres[1]["version"] == avant[1]["version"] and apres[1]["empreinte"] != avant[1]["empreinte"]


# ------------------------------------------------------------------------------- les liens
def test_deux_liens_tres_eloignes_arrivent_tous_les_deux(tmp_path):
    from tests.test_appareils import Appareil, _jeton_navigateur

    a = Appareil(tmp_path / "mere", "PC", n=2)
    try:
        un, deux = "https://www.youtube.com/shorts/aaaaaaaaaaa", "https://www.youtube.com/shorts/bbbbbbbbbbb"
        r = a.lan("POST", "/api/apprendre", {"texte": un + " bla" * 7000 + " " + deux},
                  {"X-S2B": "1", "Cookie": f"s2b_jeton={_jeton_navigateur(a)}"})
        assert r[0] == 200 and r[1]["trouves"] == 2
    finally:
        a.fermer()


def test_un_long_texte_part_en_plusieurs_envois(tmp_path, monkeypatch):
    from reelcortex import client_appareil, enfant

    monkeypatch.setenv("S2B_DOSSIER_REGLAGES", str(tmp_path))
    liens = [f"https://exemple.test/{i:05d}" for i in range(2500)]
    enfant._ecrire_mere({"id": "x", "nom": "PC", "dossier": str(tmp_path)})
    monkeypatch.setattr(enfant, "_joindre", lambda m, delai=30: None)
    partis = []

    def envoyer(c, texte):
        if len(partis) == 1:
            raise client_appareil.ErreurAppareil("Appareil injoignable : coupé")
        partis.append(texte)
    monkeypatch.setattr(enfant, "_envoyer_un", envoyer)
    monkeypatch.setattr(client_appareil.ErreurAppareil, "passagere", True, raising=False)
    enfant.envoyer("\n".join(liens))
    attente = [x["texte"] for x in enfant._mere()["envois"]]
    assert "\n".join(partis + attente).split() == liens and all(len(x) <= 20_000 for x in partis + attente)


# ------------------------------------------------------------------------------- dans le navigateur
@pytest.fixture
def copie(navigateur, mere):  # noqa: F811
    g = _telephone(navigateur, mere)
    g.evaluate("S2BTelephone.choisir('leger')")
    _attendre(g, "S2BTelephone.complete()")
    assert _gardes(g)["fiches"] == 12
    return g


def _ronde(g):
    _attendre(g, "!S2BTelephone.etat().enCours")
    g.evaluate("S2BTelephone.synchroniser(false)")
    _attendre(g, "!S2BTelephone.etat().enCours")


GARDEE = "(async (c) => (await (await caches.open('s2b-copie-v1')).match(`/api/fiche?chemin=${encodeURIComponent(c)}`)).text())"
TROUVE = "(async (m) => Object.values(await (await (await caches.open('s2b-copie-v1')).match('/__s2b/textes')).json()).filter((t) => t.includes(m)).length)"


@navigateur_requis
def test_une_reponse_en_retard_ne_remplace_pas_une_fiche_plus_recente(copie):
    src = (WEB / "sw.js").read_text(encoding="utf-8")
    garde = copie.evaluate("""async (src) => {
      const { comparer } = new Function('self', `${src}; return { comparer };`)({ addEventListener() {}, clients: { matchAll: async () => [] } });
      const k = await caches.open('s2b-copie-v1'), u = '/api/fiche?chemin=x.md';
      await k.put(u, new Response('deuxième'));                       // la copie s'est mise à jour pendant la demande
      await comparer(u, new Response('première'), new Response('première et demie'));
      const tard = await (await k.match(u)).text();
      await comparer(u, new Response('deuxième'), new Response('troisième'));   // une vraie nouveauté passe
      const neuve = await (await k.match(u)).text();
      const avant = await (await k.match('/api/graphe')).text();
      await comparer('/api/graphe', new Response(avant), new Response('{"neurones": []}'));
      const graphe = await (await k.match('/api/graphe')).text() === avant;
      await k.delete(u); return [tard, neuve, graphe]; }""", src)
    assert garde == ["deuxième", "troisième", True]


@navigateur_requis
def test_changement_de_meme_taille_et_meme_date_arrive_sur_le_telephone(copie, mere):  # noqa: F811
    f = sorted(mere.cerveau.glob("01_*/fiche-*.md"))[0]
    chemin, s = f.relative_to(mere.cerveau).as_posix(), f.stat()
    f.write_text(f.read_text(encoding="utf-8").replace("Un point.", "Un zzzzz."), encoding="utf-8")
    os.utime(f, ns=(s.st_atime_ns, s.st_mtime_ns))
    assert f.stat().st_size == s.st_size
    _ronde(copie)
    assert "Un zzzzz." in copie.evaluate(f"{GARDEE}", chemin) and copie.evaluate(TROUVE, "zzzzz") == 1


@navigateur_requis
def test_recherche_jamais_plus_vieille_que_la_fiche(copie, mere):  # noqa: F811
    """La mise à jour s'arrête juste avant de ranger le texte de recherche : la fois d'après, il est refait."""
    f = sorted(mere.cerveau.glob("01_*/fiche-*.md"))[0]
    f.write_text(f.read_text(encoding="utf-8").replace("Un point.", "Un point toutneuf."), encoding="utf-8")
    copie.evaluate("""() => { window.__put = Cache.prototype.put; Cache.prototype.put = async function (u, r) {
      if (String(u).includes('/__s2b/textes') && (await r.clone().text()).includes('toutneuf')) throw new Error('coupé'); return window.__put.call(this, u, r); }; }""")
    _ronde(copie)
    copie.evaluate("() => { Cache.prototype.put = window.__put; }")
    _ronde(copie)
    assert copie.evaluate(TROUVE, "toutneuf") == 1


@navigateur_requis
def test_disque_debranche_puis_revenu(copie, mere, tmp_path):  # noqa: F811
    g, loin = copie, tmp_path / "loin"
    loin.mkdir()
    noms = [d.name for d in mere.cerveau.glob("0[1-9]_*")]
    for n in noms:
        shutil.move(mere.cerveau / n, loin / n)
    _ronde(g)
    assert _gardes(g)["fiches"] == 12 and "garde toutes les siennes" in g.evaluate("S2BTelephone.etat().erreur")
    g.evaluate("fetch('/api/graphe')")
    g.wait_for_timeout(1500)
    assert g.evaluate("(async () => (await (await (await caches.open('s2b-copie-v1')).match('/api/graphe')).json()).neurones.length)()") == 12
    for n in noms:
        shutil.move(loin / n, mere.cerveau / n)
    sorted(mere.cerveau.glob("01_*/fiche-*.md"))[0].unlink()  # celle-là est vraiment effacée
    _ronde(g)
    assert _gardes(g)["fiches"] == 11 and not g.evaluate("S2BTelephone.etat().erreur")


@navigateur_requis
@pytest.mark.parametrize("corps, statut, restent", [
    ("{ fichiers: liste.filter((f) => !f.chemin.startsWith('01_')), illisibles: [cat] }", 200, 12),  # un dossier ne s'ouvre pas
    ("{ detail: 'Accès par Internet fermé pour cet appareil.' }", 403, 12),  # le droit de copier, lui, est toujours là
])
def test_un_refus_passager_ne_retire_rien(copie, mere, corps, statut, restent):  # noqa: F811
    g = copie
    cat = sorted(mere.cerveau.glob("01_*/fiche-*.md"))[0].parent.name
    g.evaluate(f"""async (cat) => {{ const vrai = window.fetch, liste = (await (await vrai('/api/lan/manifeste?leger=1')).json()).fichiers;
      window.fetch = (u, o) => (String(u).includes('/api/lan/manifeste') ? Promise.resolve(new Response(JSON.stringify({corps}), {{ status: {statut} }})) : vrai(u, o)); }}""", cat)
    _ronde(g)
    assert _gardes(g) == {"fiches": restent, "images": restent} and re.search("garde ce qu|Internet", g.evaluate("S2BTelephone.etat().erreur"))


@navigateur_requis
def test_copie_retiree_par_l_ordinateur_s_efface_toujours(copie, mere):  # noqa: F811
    ident = mere.etat()["jumeles"][0]["id"]
    droits = mere.etat()["jumeles"][0]["droits"] | {"copie": False}
    assert mere.local("POST", "/api/appareils/droits", {"id": ident, "droits": droits})[0] == 200
    _ronde(copie)
    assert _gardes(copie)["fiches"] == 0


@navigateur_requis
def test_une_copie_d_avant_cette_version_n_est_pas_refaite(copie):
    """1200 fiches redemandées pour rien sur un réseau cellulaire : non. L'empreinte s'ajoute à ce qui est déjà gardé."""
    copie.evaluate("""() => { const v = JSON.parse(localStorage.getItem('s2b-copie-sha')); Object.keys(v).forEach((c) => { v[c] = v[c].split(' ')[0]; });
      localStorage.setItem('s2b-copie-sha', JSON.stringify(v)); const vrai = window.fetch; window.__n = 0;
      window.fetch = (u, o) => { if (/\\/api\\/(fiche|image)\\?/.test(String(u))) window.__n += 1; return vrai(u, o); }; }""")
    _ronde(copie)
    assert copie.evaluate("window.__n") == 0
    assert copie.evaluate("Object.entries(JSON.parse(localStorage.getItem('s2b-copie-sha'))).filter(([c, v]) => c.endsWith('.md') && v.includes(' ')).length") == 12
