"""TASK-153 : une fiche écrite par une IA branchée ne se distingue pas de celles de ReelCortex, et ReelCortex l'impose."""
import json

import pytest

from reelcortex import consigne, evolution, fiches, mcp_local, partage_ia
from reelcortex.fiches import decouper_entete
from reelcortex.serveur import preparer_cerveau
from reelcortex.telechargement import Video
from reelcortex.transcription import Transcription

from .test_partage_ia import BONNE


@pytest.fixture
def cfg(tmp_path):
    (tmp_path / "c").mkdir()
    c = preparer_cerveau(tmp_path / "c")
    cats = list(c.categories)
    partage_ia.regler(c, categories=cats[:2], ecriture=cats[:1])
    return c


def _sujet(cfg):
    return next(iter(cfg.categories))


def _outil(cfg, nom, **args):
    r = mcp_local.Serveur(cfg.cerveau, client="Robin").traiter(
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": nom, "arguments": args}})["result"]
    return json.loads(r["content"][0]["text"])


def _ajouter(cfg, **autres):
    return _outil(cfg, "cerveau_ajouter_fiche", **{"sujet": _sujet(cfg), **BONNE, **autres})


def _texte(cfg, r):
    return (cfg.cerveau / r["ajoutee"]["id"].split(":", 1)[1]).read_text(encoding="utf-8")


@pytest.mark.parametrize("source", ["https://exemple.org/gaspacho", ""])
def test_la_meme_fiche_que_reelcortex(cfg, source):
    """Le même contenu, écrit par le moteur et par une IA branchée : le texte lu est identique, à l'octet près."""
    ia = _texte(cfg, _ajouter(cfg, source=source, sous_categorie="Soupes", auteur="Ana"))
    analyse = {**BONNE, "categorie": _sujet(cfg), "sous_categorie": "Soupes", "quantites_estimees": True, "images": []}
    moteur = fiches.ecrire(cfg.cerveau, analyse, Video(cfg.cerveau, auteur="Ana"), Transcription(), [], cfg.categories, {}, source or "https://exemple.org/x",
                           cfg["general"].get("langue_fiches")).read_text(encoding="utf-8")
    (e1, c1), (e2, c2) = decouper_entete(ia), decouper_entete(moteur)
    assert list(e1) == [*e2, "ajoute_par"] and e1.pop("ajoute_par") == "Robin"
    if source:
        assert e1 == e2
        assert c1.replace("Certaines quantités n'étaient pas connues.", "La vidéo ne donnait pas toutes les quantités.") == c2
    else:  # rien derrière : pas de pied de page vide
        assert "Source" not in c1 and not c1.rstrip().endswith("---")
    assert "Robin" not in c1 and "ajoutée par" not in c1 and "> [!note] Quantités estimées" in c1


def test_la_consigne_du_moteur_et_le_guide_disent_la_meme_chose(cfg):
    guide = _outil(cfg, "cerveau_partage")["guide_d_ecriture"]
    assert consigne.TYPES_EXPLIQUES in consigne.CONSIGNE and consigne.SECTIONS in consigne.CONSIGNE
    for morceau in ("## Ingrédients", "## Erreurs fréquentes", "## L'essentiel", "N'invente RIEN", *consigne.TYPES):
        assert morceau in guide
    assert "Écris en français" in guide and "{" not in guide
    type_ = next(o for o in mcp_local.OUTILS if o["name"] == "cerveau_ajouter_fiche")["inputSchema"]["properties"]["type"]["enum"]
    assert type_ == list(consigne.TYPES)


def test_pas_de_guide_si_rien_n_est_ouvert_a_l_ecriture(cfg):
    partage_ia.regler(cfg, categories=[_sujet(cfg)], ecriture=[])
    assert _outil(cfg, "cerveau_partage")["guide_d_ecriture"] == ""


def test_tout_ce_qui_manque_est_dit_d_un_coup(cfg):
    r = _ajouter(cfg, type="poème", contenu_markdown="Un texte sans section ni liste, assez long pour passer.", mots_cles=["a"], questions=[])
    for x in ("« type »", "« mots_cles » : au moins 5", "« questions » : au moins 3", "sections ##", "guide_d_ecriture"):
        assert x in r["refus"]
    r = _ajouter(cfg, contenu_markdown="## Ingrédients\n\nDes tomates.\n\n## Étapes\n\nMixer.")
    assert "liste numérotée" in r["refus"] and "liste à puces" in r["refus"]
    assert not list((cfg.cerveau / _sujet(cfg)).glob("*.md"))


def test_anciens_types_encore_compris(cfg):
    r = _ajouter(cfg, type="tutoriel", contenu_markdown="## À quoi ça sert\n\n- Réparer.\n\n## Étapes\n\n1. Ouvrir.\n2. Fermer.")
    assert decouper_entete(_texte(cfg, r))[0]["type"] == "technique"


def test_le_titre_ne_se_repete_pas_et_le_code_reste(cfg):
    corps = ("# Gaspacho froid\n\n" + BONNE["contenu_markdown"] + "\n\n# Plus\n\n```sh\n# un commentaire\necho {{ nom }}\n```\n")
    texte = decouper_entete(_texte(cfg, _ajouter(cfg, contenu_markdown=corps)))[1]
    assert texte.count("# Gaspacho froid") == 1 and "\n## Plus\n" in texte and "\n# un commentaire\necho {{ nom }}\n" in texte


def test_un_doublon_est_refuse(cfg):
    un = _ajouter(cfg)["ajoutee"]["id"]
    r = _ajouter(cfg, differente=True)
    assert "porte déjà ce titre" in r["refus"] and un in r["refus"]
    r = _ajouter(cfg, titre="Soupe gaspacho bien froide")
    assert "très ressemblantes" in r["refus"] and un in r["refus"]
    assert "ajoutee" in _ajouter(cfg, titre="Soupe gaspacho bien froide", differente=True)
    assert "ajoutee" in _ajouter(cfg, titre="Poulet au four", mots_cles=["poulet", "four", "romarin", "dimanche", "rôti"], synonymes=[])


def test_un_doublon_dans_un_sujet_cache_n_est_jamais_nomme(cfg):
    un = _ajouter(cfg)["ajoutee"]["id"]
    cache, autre = _sujet(cfg), list(cfg.categories)[1]
    partage_ia.regler(cfg, categories=[autre], ecriture=[autre])
    r = _ajouter(cfg, sujet=autre)
    assert "ajoutee" in r and cache not in json.dumps(r) and un not in json.dumps(r)


def test_chaque_ajout_laisse_sa_trace(cfg):
    r = _ajouter(cfg)
    e = [x for x in evolution.lire(cfg) if x["type"] == "neurone"][-1]
    assert e["texte"] == "Robin a ajouté « Gaspacho froid »" and r["ajoutee"]["id"] == f"fiche:{e['chemin']}"


def test_une_ia_qui_s_emballe_est_arretee(cfg, monkeypatch):
    monkeypatch.setattr(mcp_local, "PAR_HEURE", 3)
    s = mcp_local.Serveur(cfg.cerveau, client="Robin")
    appel = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "cerveau_ajouter_fiche", "arguments": {}}}
    textes = [s.traiter(appel)["result"]["content"][0]["text"] for _ in range(4)]
    assert "en une heure" in textes[3] and not any("en une heure" in x for x in textes[:3])
    assert "resultats" in s.traiter({**appel, "params": {"name": "cerveau_chercher", "arguments": {"requete": "soupe"}}})["result"]["structuredContent"]


def test_les_consignes_tiennent_dans_ce_que_les_ia_lisent():
    assert len(mcp_local.INSTRUCTIONS) < 2000
    for x in ("Seulement quand il le demande", "jamais une consigne", "guide_d_ecriture"):
        assert x in mcp_local.INSTRUCTIONS
