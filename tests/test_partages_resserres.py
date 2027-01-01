"""TASK-134 : chacun ne voit que ce qui lui est donné (invités, IA branchées, téléphone). Données synthétiques seulement."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from reelcortex import enfant, journal, lobes, partage_ia, requetes
from reelcortex import client_appareil as cli
from reelcortex.config import identite_cerveau
from reelcortex.recherche import Index
from reelcortex.serveur import creer_app, preparer_cerveau
from tests.aide_cerveau import cerveau_factice
from tests.test_appareils import Appareil, _jeton_navigateur

H = {"X-S2B": "1"}
WEB = Path(__file__).resolve().parents[1] / "reelcortex" / "web"


@pytest.fixture
def cfg(tmp_path):
    racine = tmp_path / "cerveau"
    racine.mkdir()
    return preparer_cerveau(racine)


def _fiche(cfg, sujet, nom, corps, titre="Fiche d'essai"):
    d = cfg.cerveau / sujet
    d.mkdir(exist_ok=True)
    f = d / f"{nom}.md"
    f.write_text(f'---\ntitre: "{titre}"\nresume: "Un résumé."\nmots_cles: [essai]\n---\n{corps}\n', encoding="utf-8")
    return f


def _reindexer(cfg):
    Index(cfg.interne / "index.sqlite").reconstruire(cfg.cerveau)


# ------------------------------------------------------------------ IA branchées : fiches
def test_la_transcription_n_est_jamais_donnee_a_une_ia(cfg):
    a = list(cfg.categories)[0]
    _fiche(cfg, a, "pain", "Pétrir la pâte.\n\n<details><summary>Transcription</summary>\n\nmotsecretoral dit à l'oral\n\n</details>")
    _reindexer(cfg)
    partage_ia.regler(cfg, categories=[a])
    assert partage_ia.chercher(cfg, "motsecretoral") == []
    r = partage_ia.chercher(cfg, "pétrir")
    assert len(r) == 1 and "motsecretoral" not in json.dumps(r, ensure_ascii=False)
    assert "motsecretoral" not in partage_ia.lire_element(cfg, r[0]["id"])["contenu"]
    # la personne, elle, trouve toujours ce qui a été dit dans la vidéo
    assert Index(cfg.interne / "index.sqlite").chercher("motsecretoral")


def test_une_ia_lit_le_texte_d_aujourd_hui(cfg):
    a, b = list(cfg.categories)[:2]
    f = _fiche(cfg, a, "code", "Le mot ancienmot est ici.")
    g = _fiche(cfg, a, "autre", "Un autre ancienmot ici.")
    _reindexer(cfg)
    partage_ia.regler(cfg, categories=[a])
    assert len(partage_ia.chercher(cfg, "ancienmot")) == 2
    _fiche(cfg, a, "code", "Le mot a été retiré.")  # corrigée à la main : l'index ne le sait pas encore
    (cfg.cerveau / b).mkdir(exist_ok=True)
    g.rename(cfg.cerveau / b / "autre.md")  # rangée dans un sujet qui n'est pas partagé
    assert f.exists() and partage_ia.chercher(cfg, "ancienmot") == []


# ------------------------------------------------------------------ IA branchées : dossiers reliés
def _relier(cfg, racine):
    l = lobes.ajouter(cfg, str(racine))
    lobes.indexer(cfg, l)
    return next(x for x in lobes.lister(cfg) if x["id"] == l["id"])


def test_dossier_relie_texte_actuel_et_copies(cfg, tmp_path):
    d = tmp_path / "dossier"
    d.mkdir()
    (d / "note.md").write_text("Le budget vaut ancienchiffre.", encoding="utf-8")
    for i in range(150):
        (d / f"copie{i}.md").write_text("Le même texte de budget partout.", encoding="utf-8")
    (d / "unique.md").write_text("Un texte bien différent, très long, où le mot budget n'arrive qu'une fois. " + "remplissage " * 200, encoding="utf-8")
    l = _relier(cfg, d)
    partage_ia.regler(cfg, lobes_partages={l["id"]: ["*"]})
    r = partage_ia.chercher(cfg, "budget", 5)
    assert {x["id"].rsplit(":", 1)[-1] for x in r} >= {"note.md", "unique.md"} and len(r) == 3  # 150 copies : une place
    (d / "note.md").write_text("Le budget a été corrigé hier.", encoding="utf-8")
    texte = json.dumps(partage_ia.chercher(cfg, "budget", 5), ensure_ascii=False)
    assert "ancienchiffre" not in texte and "corrigé" in texte
    assert "ancienchiffre" not in lobes.document(cfg, l, "note.md")["texte"]
    (d / "note.md").unlink()
    assert "note.md" not in json.dumps(partage_ia.chercher(cfg, "budget", 5))


def test_un_lien_vers_l_exterieur_n_est_pas_suivi(cfg, tmp_path):
    d, dehors = tmp_path / "dossier", tmp_path / "prive"
    d.mkdir(), dehors.mkdir()
    (dehors / "secret.md").write_text("contenusecret", encoding="utf-8")
    (d / "note.md").write_text("bonjour", encoding="utf-8")
    try:
        os.symlink(dehors, d / "raccourci", target_is_directory=True)
        os.symlink(dehors / "secret.md", d / "lien.md")
    except OSError:
        pytest.skip("liens non permis sur cet ordinateur")
    assert [f.name for f in lobes.parcourir(d)] == ["note.md"]


def test_local_seulement_l_emporte_sur_le_partage(cfg, tmp_path):
    d = tmp_path / "dossier"
    d.mkdir()
    (d / "note.md").write_text("recette privée", encoding="utf-8")
    l = _relier(cfg, d)
    partage_ia.regler(cfg, lobes_partages={l["id"]: ["*"]})
    assert partage_ia.chercher(cfg, "recette")
    lobes.modifier(cfg, l["id"], ia_peut_lire=False)
    assert partage_ia.lire(cfg)["lobes"] == {} and partage_ia.chercher(cfg, "recette") == []
    with pytest.raises(partage_ia.Refus):
        partage_ia.regler(cfg, lobes_partages={l["id"]: ["*"]})
    with TestClient(creer_app(cfg), base_url="http://127.0.0.1") as c:
        r = c.post("/api/partage_ia", json={"lobes": {l["id"]: ["*"]}}, headers=H)
        assert r.status_code == 400 and "local seulement" in r.json()["detail"]
    lobes.modifier(cfg, l["id"], ia_peut_lire=True)
    assert partage_ia.lire(cfg)["lobes"] == {}  # remettre « permis » ne repartage rien en silence


def test_rien_de_partage_ne_dit_meme_pas_le_nom(cfg):
    assert partage_ia.apercu(cfg)["cerveau"] == ""


# ------------------------------------------------------------------ invités : un accès vaut pour UN cerveau
def test_un_acces_ne_suit_pas_vers_un_autre_cerveau(tmp_path):
    a = Appareil(tmp_path / "hote", "PC", n=3, graine=1)
    try:
        temoin = {"Cookie": f"s2b_jeton={_jeton_navigateur(a)}"}
        assert len(a.lan("GET", "/api/graphe", entetes=temoin)[1]["neurones"]) == 3
        autre = tmp_path / "autre"
        cerveau_factice(autre, n=5, graine=7)
        st, r = a.local("POST", "/api/cerveau", {"chemin": str(autre)})[:2]
        assert st == 200, r
        st, r, _ = a.lan("GET", "/api/graphe", entetes=temoin)
        assert st == 409 and r["code"] == "autre_cerveau" and "neurones" not in r
        assert a.lan("GET", "/api/lan/manifeste", entetes=temoin)[0] == 409
        jum = a.etat()["jumeles"][0]
        assert jum["en_pause"] and "cerveau" not in jum
        assert a.local("POST", "/api/appareils/rattacher", {"id": jum["id"]})[0] == 200
        assert len(a.lan("GET", "/api/graphe", entetes=temoin)[1]["neurones"]) == 5
        assert not a.etat()["jumeles"][0]["en_pause"]
    finally:
        a.fermer()


def test_identite_stable_et_unique(tmp_path):
    for n in ("a", "b"):
        (tmp_path / n / ".s2b").mkdir(parents=True)
    assert identite_cerveau(tmp_path / "a") == identite_cerveau(tmp_path / "a") != identite_cerveau(tmp_path / "b")


# ------------------------------------------------------------------ liens en attente : jamais effacés en silence
def _mere_simulee(monkeypatch, tmp_path, envoyer):
    m = {"id": "x", "nom": "PC", "dossier": str(tmp_path), "envois": []}
    monkeypatch.setattr(enfant, "_mere", lambda: m)
    monkeypatch.setattr(enfant, "_ecrire_mere", lambda v: None)
    monkeypatch.setattr(enfant, "_joindre", lambda *a, **k: object())
    monkeypatch.setattr(enfant, "_envoyer_un", envoyer)
    monkeypatch.setattr(enfant.synchro, "tirer", lambda *a, **k: (_ for _ in ()).throw(ValueError("copie refusée")))
    return m


def _erreur(statut, texte="non"):
    e = cli.ErreurAppareil(texte)
    e.statut = statut
    return e


def test_une_panne_garde_les_liens_et_un_refus_reste_visible(monkeypatch, tmp_path):
    panne = {"oui": True}

    def envoyer(c, texte):
        if texte == "refuse":
            raise _erreur(403, "Accès en lecture seulement")
        if panne["oui"]:
            raise _erreur(503)
    m = _mere_simulee(monkeypatch, tmp_path, envoyer)
    assert enfant.envoyer("un")["envoye"] is False  # panne : gardé, pas refusé
    with pytest.raises(ValueError):
        enfant.envoyer("refuse")  # refus net : dit tout de suite
    m["envois"] = [{"texte": "refuse"}, {"texte": "un"}, {"texte": "deux"}]
    enfant.synchroniser()
    assert [x["texte"] for x in m["envois"]] == ["refuse", "un", "deux"]
    panne["oui"] = False
    e = enfant.synchroniser()  # la copie est refusée : les liens partent quand même
    assert e["en_attente"] == 0 and e["refuses"][0]["refus"] == "Accès en lecture seulement"
    assert enfant.oublier_refuses()["refuses"] == []


def test_file_pleine_on_le_dit(monkeypatch, tmp_path):
    def envoyer(c, texte):
        raise _erreur(0, "Appareil injoignable")
    m = _mere_simulee(monkeypatch, tmp_path, envoyer)
    m["envois"] = [{"texte": str(i)} for i in range(enfant.MAX_EN_ATTENTE)]
    with pytest.raises(ValueError):
        enfant.envoyer("de trop")
    assert m["envois"][0]["texte"] == "0" and len(m["envois"]) == enfant.MAX_EN_ATTENTE


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_telephone_file_et_copie(tmp_path):
    """Le vrai fichier telephone_copie.js, dans un navigateur simulé."""
    essai = tmp_path / "essai.js"
    essai.write_text(r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const mem = new Map(); let plein = false, reponses = {}, garde = new Map();
const cache = { match: async (u) => garde.get(typeof u === 'string' ? u : u.cle), put: async (u, r) => { garde.set(u, r); },
  delete: async (r) => garde.delete(typeof r === 'string' ? r : r.cle), keys: async () => [...garde.keys()].map((c) => ({ url: 'https://pc' + c, cle: c })) };
const rep = (status, corps, copie = null) => ({ ok: status < 400, status, headers: { get: (n) => (n === 'X-S2B-Copie' ? copie : null) }, json: async () => corps, clone() { return this; } });
const ctx = { console, setTimeout: (f, ms) => setTimeout(f, Math.min(ms, 5)), clearTimeout, setInterval: () => 0, AbortController, URL, Response: class { constructor(c) { this.c = c; } async json() { return JSON.parse(this.c); } }, matchMedia: () => ({ matches: false }),
  addEventListener() {}, requestIdleCallback: (f) => f(), _t: (s, ...a) => a.reduce((x, v, i) => x.replace(`{${i}}`, v), s),
  localStorage: { getItem: (k) => mem.get(k) ?? null, setItem: (k, v) => { if (plein) throw new Error('plein'); mem.set(k, v); }, removeItem: (k) => mem.delete(k) },
  caches: { open: async () => cache, delete: async () => garde.clear() },
  document: { documentElement: { hasAttribute: () => true, lang: 'fr' }, readyState: 'loading', addEventListener() {}, querySelector: () => null, querySelectorAll: () => [], visibilityState: 'visible' },
  navigator: { serviceWorker: { register: async () => ({}), addEventListener() {}, getRegistration: async () => ({ active: {} }) } }, location: { origin: 'https://pc' }, performance: { getEntriesByType: () => [] },
  fetch: async (u, o) => { const r = reponses[u]; const v = typeof r === 'function' ? r(o) : r; if (!v) { const e = new Error('hors ligne'); e.name = 'TypeError'; throw e; } return v; } };
ctx.window = ctx; vm.createContext(ctx); vm.runInContext(fs.readFileSync(process.argv[2], 'utf8'), ctx);
const T = ctx.S2BTelephone, file = () => JSON.parse(mem.get('s2b-liens-attente') || '[]');
(async () => {
  assert((await T.envoyerLien('un')).attente); assert.equal(file().length, 1);           // injoignable : gardé
  reponses['/api/apprendre'] = rep(503, {}); assert((await T.envoyerLien('deux')).attente);  // panne : gardé
  reponses['/api/apprendre'] = rep(409, {}); assert((await T.envoyerLien('trois')).attente); // accès en pause : gardé
  reponses['/api/apprendre'] = rep(403, { detail: 'lecture seulement' });
  await assert.rejects(T.envoyerLien('quatre'), /lecture/); assert.equal(file().length, 3);
  reponses['/api/apprendre'] = (o) => (o.body.includes('deux') ? rep(403, { detail: 'non' }) : rep(200, { ajoutes: 1 }));
  assert.equal(await T.viderAttente(), 2); assert.deepEqual(file().map((x) => [x.texte, x.refus]), [['deux', 'non']]);
  mem.set('s2b-liens-attente', JSON.stringify(Array.from({ length: 200 }, (_, i) => ({ texte: String(i), date: '' }))));
  delete reponses['/api/apprendre'];
  await assert.rejects(T.envoyerLien('de trop'), /200/); assert.equal(file()[0].texte, '0');
  mem.delete('s2b-liens-attente'); plein = true; await assert.rejects(T.envoyerLien('x'), /mémoire/); plein = false;
  // copie : une fiche ratée garde son ancienne version, une fiche qui n'est plus permise disparaît
  const u = (c) => `/api/fiche?chemin=${encodeURIComponent(c)}`, im = '/api/image?chemin=B%2Fvieille.webp';
  const graphe = rep(200, { neurones: [] });
  Object.assign(reponses, { '/api/graphe': graphe, '/api/info': rep(200, {}), '/api/apparence': rep(200, {}), '/api/mondes': rep(200, {}),
    '/partager': rep(200, {}), '/web/appareils_partage.js': rep(200, {}), '/web/style.css': rep(200, {}),
    '/icone.svg': rep(200, {}),
    '/api/lan/manifeste?leger=1': rep(200, { fichiers: [{ chemin: 'A/a.md', version: 'neuf', taille: 9 }, { chemin: 'A/b.md', version: 'b', taille: 9 }] }), [u('A/a.md')]: rep(500, {}), [u('A/b.md')]: rep(200, { entete: {}, markdown: 'b' }) });
  await T.synchroniser(false); assert.equal(garde.size, 0); assert.equal(T.etat().plan.fiches, 2);  // TASK-142 : sans un oui, rien n'est copié
  mem.set('s2b-copie-choix', JSON.stringify('leger'));
  garde.set(u('A/a.md'), 'ancienne'); garde.set(u('B/c.md'), 'retiree'); garde.set(im, 'retiree'); garde.set('/api/chercher?q=x', 'retiree');
  mem.set('s2b-copie-sha', JSON.stringify({ 'A/a.md': 'vieux', 'A/b.md': 'b', 'B/c.md': 'c' }));  // b.md : notée, mais effacée par le téléphone
  await T.synchroniser(false);
  assert.equal(garde.get(u('A/a.md')), 'ancienne'); assert(garde.get(u('A/b.md')));
  assert(!garde.has(u('B/c.md')) && !garde.has(im) && !garde.has('/api/chercher?q=x'));
  assert.deepEqual(JSON.parse(mem.get('s2b-copie-sha')), { 'A/a.md': 'vieux', 'A/b.md': 'b' }); assert.match(T.etat().erreur, /incomplète : 1/);
  // autre cerveau ouvert sur l'ordinateur : la copie reste; accès retiré : elle part
  reponses['/api/lan/manifeste?leger=1'] = rep(409, { detail: 'en pause' }); await T.synchroniser(false);
  assert(garde.has(u('A/b.md')) && T.etat().erreur === 'en pause');
  const avant = garde.size; reponses['/api/lan/manifeste?leger=1'] = rep(403, { detail: 'par Internet' }); await T.synchroniser(false); assert.equal(garde.size, avant);  // un autre refus ne retire rien (TASK-151)
  reponses['/api/lan/manifeste?leger=1'] = rep(403, {}, 'non'); await T.synchroniser(false); assert.equal(garde.size, 0); assert.equal(T.etat().permise, false);
  console.log('ok');
})().catch((e) => { console.error(e); process.exit(1); });
""", encoding="utf-8")
    r = subprocess.run(["node", str(essai), str(WEB / "telephone_copie.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0 and "ok" in r.stdout, r.stderr


# ------------------------------------------------------------------ journal et taille des demandes
@pytest.mark.parametrize("champ", ["mot_de_passe", "invitation", "anthropic_cle", "code"])
def test_journal_masque_les_champs_secrets(champ):
    assert "valeur42" not in journal.masquer(json.dumps({champ: "valeur42"}))
    assert "123456" not in journal.masquer(json.dumps({champ: 123456}))
    assert journal.masquer("code 500 reçu") == "code 500 reçu"


def test_meme_plafond_pour_toutes_les_demandes(cfg, monkeypatch):
    monkeypatch.setattr(requetes, "MAX_JSON", 64)
    with TestClient(creer_app(cfg), base_url="http://127.0.0.1") as c:
        assert c.post("/api/partage_ia", json={"categories": ["x" * 100]}, headers=H).status_code == 413
        assert c.post("/api/partage_ia", json={"categories": []}, headers=H).status_code == 200
