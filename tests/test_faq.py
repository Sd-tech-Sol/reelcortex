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


def prompts(nom: str) -> str:
    t = (RACINE / nom).read_text(encoding="utf-8")
    debut = t.index("### Not technical?" if nom == "README.md" else "### Pas à l'aise")
    return t[debut:t.index("\n### ", debut + 5)]


def test_prompts_d_installation_disent_vrai():
    """Les prompts pour installer avec une IA : adresses officielles, commandes et boutons qui existent, 3 systèmes."""
    import json
    cli_src = lire("reelcortex/cli.py")
    en = json.loads(lire("reelcortex/langues/en.json"))
    for nom, cmds, bouton in (("README.md", ("check", "open", "update"), "Test the chosen engine"),
                              ("README.fr.md", ("verifier", "ouvrir", "maj"), "Tester le moteur choisi")):
        p = prompts(nom)
        for systeme in ("Windows", "macOS", "Linux"):
            assert systeme in p
        assert "https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1" in p
        assert "https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh" in p
        assert "https://github.com/Sd-tech-Sol/reelcortex/releases/latest" in p and "http://127.0.0.1:8765" in p
        for c in cmds:
            assert f"s2b {c}" in p and f'"{c}"' in cli_src, c
        assert bouton in p
        # les commandes collées sont exactement celles de la section Installation
        t = (RACINE / nom).read_text(encoding="utf-8")
        for ligne in ("irm https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1 | iex",
                      "curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | sh"):
            assert ligne in p and t.count(ligne) >= 2
    assert en.get("Tester le moteur choisi") == "Test the chosen engine" and "_t('Tester le moteur choisi')" in lire("reelcortex/web/atelier.js")
    assert "8765" in lire("reelcortex/config.py")  # port par défaut
    assert lire("install.ps1") and lire("install.sh")


def test_images_du_readme_existent():
    import re
    for nom in ("README.md", "README.fr.md"):
        for img in set(re.findall(r"docs/images/([\w.]+)", (RACINE / nom).read_text(encoding="utf-8"))):
            assert (RACINE / "docs/images" / img).is_file(), img


def test_corrections_de_la_revue_codex():
    """Revues 059 et 060 : macOS, provenance des vidéos locales, deux fins d'installation Windows."""
    son = lire("reelcortex/son.py")
    assert "BlackHole" in son and 'plateforme == "darwin"' in son
    assert 'Path(source).name' in lire("reelcortex/fiches.py")  # vidéo locale : le nom du fichier comme source
    app = lire("reelcortex/app.py")
    assert "def ouvrir_fenetre" in app and "repli_navigateur(url)" in app
    assert '{app}\\ReelCortex.exe' in lire("outils/exe/installeur.iss")
    for nom, mac, local, fenetre in (("README.md", "BlackHole", "keeps the file's name as its source", "in its own window"),
                                     ("README.fr.md", "BlackHole", "garde le nom du fichier comme source", "dans sa propre fenêtre")):
        f, p = faq(nom), prompts(nom)
        assert mac in f and local in f
        assert fenetre in p and "http://127.0.0.1:8765" in p


def test_page_de_projet_d_accord_avec_la_faq():
    """Revues 059-2 et 061 : la page de projet ne promet plus d'effacer les vidéos déposées."""
    for f in ("site/index.html", "site/fr.js"):
        t = lire(f)
        assert "Then the video is deleted" not in t and "Puis la vidéo est effacée" not in t
        assert "The video is deleted once" not in t and "La vidéo est effacée une fois" not in t
    assert "a video file you dropped in is moved" in lire("site/index.html")
    assert "un fichier vidéo déposé est rangé" in lire("site/fr.js")
