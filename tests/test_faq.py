"""La FAQ du README (en, fr) dit vrai : commandes, réglages, chiffres et dossiers cités existent dans le code."""
import re
from pathlib import Path

from reelcortex import config, doublons, structure

RACINE = Path(__file__).resolve().parents[1]


def faq(nom: str) -> str:
    t = (RACINE / nom).read_text(encoding="utf-8")
    debut = t.index("## FAQ\n")
    return t[debut:t.index("\n## ", debut + 5)]


def lire(rel: str) -> str:
    return (RACINE / rel).read_text(encoding="utf-8")


def test_commandes_citees_existent():
    aide = lire("reelcortex/cli.py")
    for nom in ("README.md", "README.fr.md"):
        cmds = re.findall(r"`s2b (?:--cerveau <[^>]+> )?([a-z-]+)", faq(nom))
        assert len(set(cmds)) >= 5, cmds
        for cmd in cmds:
            assert re.search(rf'"{cmd}"', aide), f"{nom} : « s2b {cmd} » n'existe pas"
        for opt in re.findall(r"`s2b config (--[a-z]+)`", faq(nom)):
            assert f'"{opt}"' in aide, opt


def test_reglages_et_chiffres_cites():
    d = config.DEFAUTS
    assert d["video"]["garder_video"] is False and d["video"]["supprimer_videos_deposees"] is False
    assert d["video"]["hauteur_max"] == 720
    assert d["images"]["max_analyse"] == 16 and d["images"]["max_fiche"] == 8 and d["images"]["largeur"] == 480
    assert d["transcription"]["modele_whisper"] == "small" and d["transcription"]["langue"] == ""
    assert d["general"]["creer_categories"] is True and d["general"]["verifier_mises_a_jour"] is True
    assert d["boite"]["reseau"] is False and "langue_fiches" in d["general"]
    for nom in ("README.md", "README.fr.md"):
        f = faq(nom)
        for cle in ("garder_video", "supprimer_videos_deposees", "langue_fiches"):
            assert cle in f
        assert "16" in f and "720p" in f and "480 px" in f and "`base`" in f and "`small`" in f


def test_dossiers_et_garde_fous_cites():
    assert structure.VIDEOS_TRAITEES == "00_BOITE_DEPOT/03_VIDEOS_TRAITEES"
    assert doublons.ARCHIVE.startswith("00_BOITE_DEPOT/")
    for nom in ("README.md", "README.fr.md"):
        assert structure.VIDEOS_TRAITEES in faq(nom) and ".s2b/videos" in faq(nom)
    moteurs = lire("reelcortex/moteurs.py")
    assert '"--tools", "Read", "--allowedTools", "Read"' in moteurs  # Claude Code : lecture seulement
    assert '"-s", "read-only"' in moteurs  # Codex : bac à sable en lecture seule
    assert '"--network", "none"' in lire("reelcortex/conteneur.py")  # tests des mutations sans réseau
    app = lire("reelcortex/web/app.js")
    assert "has('2d')" in app and "has('sanslueur')" in app
    assert 'pd.user_config_dir' in lire("reelcortex/config.py") and "%APPDATA%" in lire("reelcortex/coffre.py")
    assert "ajouter_source" in lire("reelcortex/pipeline.py")  # doublon identique : source ajoutée, pas de fiche


def test_interface_ne_charge_rien_d_internet():
    for f in (RACINE / "reelcortex/web").glob("*.html"):
        assert not re.search(r'(src|href)="https?://', f.read_text(encoding="utf-8")), f.name
