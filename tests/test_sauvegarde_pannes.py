"""TASK-133 (révision de Codex, A04 à A08, A20, A21) : une sauvegarde complète reste toujours récupérable."""
from __future__ import annotations

import json
import os
import sys

import pytest

from reelcortex import ecriture
from reelcortex import sauvegarde as s

MDP = "un bon mot de passe"


def _cerveau(racine, nom="Cerveau", texte="alpha"):
    c = racine / nom
    (c / "01_CUISINE").mkdir(parents=True)
    (c / ".s2b").mkdir()
    for n in ("a", "b", "c"):
        (c / "01_CUISINE" / f"{n}.md").write_text(f"{texte} {n}", encoding="utf-8")
    return c


def _nuage(racine):
    n = racine / "Nuage"
    n.mkdir(exist_ok=True)
    return n


def _fiches(dossier):
    return {f.relative_to(dossier).as_posix(): f.read_text(encoding="utf-8") for f in dossier.rglob("*.md")}


_tour = iter(range(10 ** 6))


def _restaurer(tmp_path, source, mdp="", **options):
    cible = tmp_path / f"restaure-{next(_tour)}"
    s.restaurer(source, cible, mdp, **options)
    return _fiches(cible)


def _regler(c, nuage, chiffre):
    s.modifier(c, {"dossier": str(nuage), **({"mot_de_passe": MDP, "chiffrer": True} if chiffre else {})})


@pytest.mark.parametrize("chiffre", [False, True])
def test_une_panne_a_chaque_etape_laisse_une_sauvegarde_complete(tmp_path, monkeypatch, chiffre):
    """Disque plein ou coupure à la n-ième écriture, pour tous les n : l'état récupéré est l'ancien ou le nouveau, entier."""
    vrais = {"replace": os.replace, "copier": s._copier, "chiffrer": s._chiffrer_fichier, "fsync": os.fsync}
    etapes, vus = 0, set()
    for panne in range(1, 200):
        base = tmp_path / f"essai{panne}"
        base.mkdir()
        c, nuage = _cerveau(base), _nuage(base)
        _regler(c, nuage, chiffre)
        s.sauvegarder(c)
        dest = s.destination(c)
        ancien = _fiches(c)
        (c / "01_CUISINE" / "a.md").write_text("bravo a, plus long", encoding="utf-8")
        (c / "01_CUISINE" / "b.md").unlink()
        (c / "01_CUISINE" / "d.md").write_text("bravo d", encoding="utf-8")
        nouveau, compte = _fiches(c), [0]

        def piege(vrai):
            def f(*a, **k):
                if any(str(dest) in str(x) for x in a) or vrai is vrais["fsync"]:
                    compte[0] += 1
                    if compte[0] == panne:
                        raise OSError(28, "disque plein")
                return vrai(*a, **k)
            return f
        with monkeypatch.context() as m:
            m.setattr(os, "replace", piege(vrais["replace"]))
            m.setattr(os, "fsync", piege(vrais["fsync"]))
            m.setattr(s, "_copier", piege(vrais["copier"]))
            m.setattr(s, "_chiffrer_fichier", piege(vrais["chiffrer"]))
            try:
                s.sauvegarder(c)
            except OSError:
                pass
        etat = _restaurer(base, dest, MDP if chiffre else "")
        assert etat in (ancien, nouveau), f"panne {panne} : ni l'ancien ni le nouveau"
        vus.add("ancien" if etat == ancien else "nouveau")
        s.sauvegarder(c)  # la fois d'après remet tout d'aplomb
        assert _restaurer(base, dest, MDP if chiffre else "") == nouveau
        if compte[0] < panne:  # plus aucune étape à faire échouer
            break
        etapes += 1
    assert etapes >= 12 and vus == {"ancien", "nouveau"}


def test_changer_de_mot_de_passe_puis_arreter_garde_l_ancienne(tmp_path):
    import threading

    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    _regler(c, nuage, True)
    s.sauvegarder(c)
    dest, avant = s.destination(c), _fiches(c)
    s.modifier(c, {"mot_de_passe": "un autre mot de passe"})
    arret = threading.Event()
    arret.set()
    with pytest.raises(RuntimeError):
        s.sauvegarder(c, arret)
    assert _restaurer(tmp_path, dest, MDP) == avant
    (c / "01_CUISINE" / "a.md").write_text("bravo", encoding="utf-8")
    s.sauvegarder(c)
    assert s.destination(c) == dest  # même cerveau : même dossier
    assert _restaurer(tmp_path, dest, "un autre mot de passe") == _fiches(c)
    assert _restaurer(tmp_path, dest, MDP, precedente=True) == avant  # l'ancien mot de passe ouvre encore la sauvegarde d'avant
    with pytest.raises(ValueError, match="incorrect"):
        _restaurer(tmp_path, dest, "jamais choisi")


@pytest.mark.parametrize("chiffre", [False, True])
def test_meme_taille_meme_seconde_et_copie_abimee(tmp_path, chiffre):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    _regler(c, nuage, chiffre)
    f = c / "01_CUISINE" / "a.md"
    f.write_text("alpha", encoding="utf-8")
    os.utime(f, ns=(1_700_000_000_100_000_000,) * 2)
    s.sauvegarder(c)
    f.write_text("bravo", encoding="utf-8")
    os.utime(f, ns=(1_700_000_000_800_000_000,) * 2)
    assert s.sauvegarder(c)["copies"] == 1
    dest, mdp = s.destination(c), MDP if chiffre else ""
    assert _restaurer(tmp_path, dest, mdp)["01_CUISINE/a.md"] == "bravo"
    m = s._lire_manifeste(dest, s._cle_et_sel(c)[0] if chiffre else None)["fichiers"]["01_CUISINE/a.md"]
    copie = dest / "donnees" / m["id"] if chiffre else dest / "fiches" / "01_CUISINE" / "a.md"
    copie.write_bytes(b"")
    with pytest.raises(ValueError, match="incomplète"):  # jamais « réussie » avec une fiche vide
        _restaurer(tmp_path, dest, mdp)
    assert s.sauvegarder(c)["copies"] == 1  # réparée
    copie.unlink() if not chiffre else None
    s.sauvegarder(c)
    assert _restaurer(tmp_path, dest, mdp)["01_CUISINE/a.md"] == "bravo"


def test_deux_cerveaux_du_meme_nom_ne_se_melangent_pas(tmp_path):
    nuage = _nuage(tmp_path)
    a, b = _cerveau(tmp_path / "x", "Twin", "alpha"), _cerveau(tmp_path / "y", "Twin", "bravo")
    for c in (a, b):
        _regler(c, nuage, False)
        s.sauvegarder(c)
    assert s.destination(a) != s.destination(b)
    assert _restaurer(tmp_path, s.destination(a)) == _fiches(a) and _restaurer(tmp_path, s.destination(b)) == _fiches(b)


def test_un_cerveau_deplace_garde_sa_sauvegarde_et_une_copie_a_la_sienne(tmp_path):
    import shutil

    nuage, a = _nuage(tmp_path), _cerveau(tmp_path / "x")
    _regler(a, nuage, False)
    s.sauvegarder(a)
    dest = s.destination(a)
    copie = tmp_path / "y" / "Cerveau"
    shutil.copytree(a, copie)
    assert s.destination(copie) != dest and s.destination(a) == dest
    (tmp_path / "z").mkdir()
    a.rename(tmp_path / "z" / "Cerveau")
    assert s.destination(tmp_path / "z" / "Cerveau") == dest


@pytest.mark.parametrize("chiffre", [False, True])
def test_toutes_les_versions_retirees_restent(tmp_path, monkeypatch, chiffre):
    """Deux retraits dans la même minute : « alpha » et « bravo » existent encore tous les deux."""
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    _regler(c, nuage, chiffre)
    f = c / "01_CUISINE" / "a.md"
    for texte in ("version alpha", "version bravo"):
        f.write_text(texte, encoding="utf-8")
        s.sauvegarder(c)
        f.unlink()
        s.sauvegarder(c)
    dest = s.destination(c)
    if chiffre:
        cle = s._cle_et_sel(c)[0]
        vues = []
        for e in s._lire_manifeste(dest, cle)["versions"]["01_CUISINE/a.md"]:
            s._dechiffrer_fichier(cle, dest / "donnees" / e["id"], tmp_path / "v", e["id"], e["morceaux"])
            vues.append((tmp_path / "v").read_text(encoding="utf-8"))
    else:
        vues = [x.read_text(encoding="utf-8") for x in (dest / "anciens").rglob("a.md")]
    assert sorted(vues) == ["version alpha", "version bravo"]


def test_une_fiche_modifiee_garde_sa_version_d_avant_et_les_fichiers_internes_trois(tmp_path):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    _regler(c, nuage, False)
    for i in range(7):
        (c / "01_CUISINE" / "a.md").write_text(f"version {i}", encoding="utf-8")
        (c / ".s2b" / "journal.log").write_text(f"ligne {i}", encoding="utf-8")
        s.sauvegarder(c)
    anciens = s.destination(c) / "anciens"
    assert len(list(anciens.rglob("a.md"))) == 6 and len(list(anciens.rglob("journal.log"))) == 3


@pytest.mark.parametrize("chiffre", [False, True])
def test_une_fiche_illisible_n_est_pas_une_fiche_effacee(tmp_path, monkeypatch, chiffre):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    _regler(c, nuage, chiffre)
    s.sauvegarder(c)
    avant, vraie = _fiches(c), s._empreinte
    monkeypatch.setattr(s, "_empreinte", lambda f: (_ for _ in ()).throw(PermissionError(13, "refus"))
                        if f == c / "01_CUISINE" / "a.md" else vraie(f))
    b = s.sauvegarder(c)
    assert b["retires"] == 0 and b["illisibles"] == 1 and "incomplète" in s.reglages(c)["erreur"]
    assert _restaurer(tmp_path, s.destination(c), MDP if chiffre else "") == avant
    monkeypatch.setattr(s, "_empreinte", vraie)
    s.sauvegarder(c)
    assert s.reglages(c)["erreur"] == ""


def test_un_dossier_ferme_ou_un_disque_debranche_ne_retire_rien(tmp_path, monkeypatch):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    _regler(c, nuage, False)
    s.sauvegarder(c)
    avant, vrai = _fiches(c), os.scandir

    def ferme(p):
        if str(p).endswith("01_CUISINE") and str(c) in str(p):
            raise PermissionError(13, "refus", str(p))
        return vrai(p)
    monkeypatch.setattr(os, "scandir", ferme)
    b = s.sauvegarder(c)
    monkeypatch.setattr(os, "scandir", vrai)
    assert b["retires"] == 0 and b["illisibles"] >= 1
    assert _restaurer(tmp_path, s.destination(c)) == avant
    monkeypatch.setattr(s, "_fichiers", lambda *a: iter(()))
    with pytest.raises(OSError):
        s.sauvegarder(c)
    assert _restaurer(tmp_path, s.destination(c)) == avant


def test_les_videos_desactivees_gardent_leur_copie(tmp_path):
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    (c / "clip.mp4").write_bytes(b"video")
    s.modifier(c, {"dossier": str(nuage), "videos": True})
    s.sauvegarder(c)
    s.modifier(c, {"videos": False})
    assert s.sauvegarder(c)["retires"] == 0
    assert (s.destination(c) / "fiches" / "clip.mp4").read_bytes() == b"video"


@pytest.mark.skipif(sys.platform == "win32", reason="les liens symboliques demandent un droit sous Windows")
def test_un_lien_vers_ailleurs_n_est_pas_copie(tmp_path):
    c, nuage, dehors = _cerveau(tmp_path), _nuage(tmp_path), tmp_path / "dehors"
    dehors.mkdir()
    (dehors / "prive.md").write_text("témoin", encoding="utf-8")
    os.symlink(dehors, c / "annexe", target_is_directory=True)
    os.symlink(dehors / "prive.md", c / "lien.md")
    _regler(c, nuage, False)
    assert s.sauvegarder(c)["liens"] == 2
    assert not list(s.destination(c).rglob("prive.md")) and not list(s.destination(c).rglob("lien.md"))


def test_jonction_windows_reconnue_mais_pas_les_fichiers_du_nuage(monkeypatch):
    import types

    for marque, attendu in ((0xA0000003, True), (0x9000001A, False), (0, False)):  # jonction, OneDrive, ordinaire
        monkeypatch.setattr(ecriture.os, "lstat", lambda p, m=marque: types.SimpleNamespace(st_mode=0o040755, st_reparse_tag=m))
        assert ecriture.est_un_lien("x") is attendu


def test_oublier_le_mot_de_passe_suspend_au_lieu_de_copier_en_clair(tmp_path):
    from fastapi.testclient import TestClient

    from reelcortex.serveur import creer_app

    from .aide_cerveau import cerveau_factice

    cfg = cerveau_factice(tmp_path / "cerveau", n=2)
    c, nuage = cfg.cerveau, _nuage(tmp_path)
    s.modifier(c, {"dossier": str(nuage), "mot_de_passe": MDP, "chiffrer": True, "actif": True})
    client = TestClient(creer_app(cfg), headers={"X-S2B": "1"})
    r = client.post("/api/sauvegarde/oublier-mot-de-passe").json()
    assert r["actif"] is False and r["chiffrer"] is True and r["mot_de_passe"] is False
    assert not s.a_faire(c) and client.post("/api/sauvegarde/maintenant").status_code == 400
    assert not list(nuage.rglob("*.md"))


@pytest.mark.parametrize("chiffre", [False, True])
def test_les_sauvegardes_d_avant_restent_lisibles_et_reprises(tmp_path, chiffre):
    """Format de la 0.11.24 : pas d'empreinte ni d'identité; chiffrée : la clé à part, dans `cle.json`."""
    c, nuage = _cerveau(tmp_path), _nuage(tmp_path)
    _regler(c, nuage, chiffre)
    s.sauvegarder(c)
    dest, avant = s.destination(c), _fiches(c)
    cle, sel = s._cle_et_sel(c) if chiffre else (None, None)
    m = s._lire_manifeste(dest, cle)
    for e in m["fichiers"].values():
        for k in ("sha", "poids", "mtime_ns"):
            e.pop(k)
    m.update(version=1, retires={})
    if chiffre:
        import secrets
        nonce = secrets.token_bytes(12)
        (dest / "manifeste.chiffre").write_bytes(nonce + s._aes(cle).encrypt(nonce, json.dumps(m).encode(), b"manifeste"))
        (dest / "cle.json").write_text(json.dumps(s._entete_cle(cle, sel)), encoding="utf-8")
    else:
        (dest / "manifeste.json").write_text(json.dumps(m), encoding="utf-8")
    (dest / "identite.json").unlink()
    d = s.reglages(c)
    for k in ("identite", "identite_chemin", "sous_dossiers"):
        d.pop(k)
    s._ecrire(c, d)
    mdp = MDP if chiffre else ""
    assert _restaurer(tmp_path, dest, mdp) == avant
    (c / "01_CUISINE" / "a.md").write_text("bravo", encoding="utf-8")
    b = s.sauvegarder(c)
    assert s.destination(c) == dest and b["retires"] == 0
    assert _restaurer(tmp_path, dest, mdp) == _fiches(c)
