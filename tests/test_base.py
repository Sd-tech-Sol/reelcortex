from pathlib import Path

from reelcortex.fiches import slug
from reelcortex.liens import est_video, liens_dans_texte, normaliser
from reelcortex.recherche import Index


def test_normaliser_facebook_et_redirections():
    assert normaliser("https://m.facebook.com/reel/123456/?mibextid=abc") == "https://www.facebook.com/reel/123456"
    lien = "https://l.facebook.com/l.php?u=https%3A%2F%2Fwww.instagram.com%2Freel%2FAbC%2F%3Figsh%3Dx&h=1"
    assert liens_dans_texte(lien) == ["https://www.instagram.com/reel/AbC/"]
    assert normaliser("https://youtu.be/xyz") == "https://www.youtube.com/watch?v=xyz"


def test_ignore_les_liens_qui_ne_sont_pas_des_videos():
    assert liens_dans_texte("https://www.facebook.com/marketplace/item/1 https://example.com") == []


def test_refuse_les_domaines_qui_imitent_les_plateformes():
    chemins = {
        "facebook.com": "/reel/123456/",
        "instagram.com": "/reel/AbC/",
        "youtube.com": "/watch?v=xyz",
        "tiktok.com": "/@exemple/video/123456",
    }
    for domaine, chemin in chemins.items():
        assert est_video(f"https://www.{domaine}{chemin}")
        for hote in (f"faux{domaine}", f"{domaine}.example.org"):
            url = f"https://{hote}{chemin}"
            assert not est_video(url)
            assert liens_dans_texte(url) == []
            assert normaliser(url) == url


def test_claude_limite_les_outils_et_ne_persiste_pas_la_session(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace
    from reelcortex.moteurs import ClaudeCode

    moteur = ClaudeCode({})
    monkeypatch.setattr(moteur, "verifier", lambda: "claude")
    appels = []

    def lancer(cmd, delai=None, **kwargs):
        appels.append((cmd, kwargs))
        return SimpleNamespace(returncode=0, stdout=json.dumps({"result": '{"titre":"Test"}'}))

    monkeypatch.setattr("reelcortex.moteurs.executer", lancer)
    assert moteur.analyser(tmp_path, "Consigne de test", []) == {"titre": "Test"}
    cmd, kwargs = appels[0]
    assert cmd[cmd.index("--tools") + 1] == "Read"
    assert "--bare" not in cmd  # --bare désactiverait la connexion d'abonnement
    assert "--restricted" in cmd
    assert "--no-session-persistence" in cmd
    assert "--strict-mcp-config" in cmd
    assert json.loads(cmd[cmd.index("--mcp-config") + 1]) == {"mcpServers": {}}
    assert kwargs["cwd"] == tmp_path


def test_slug_sans_accents_ni_ligatures():
    assert slug("Nœud de chaise : la boucle qui ne glisse pas") == "noeud-de-chaise-la-boucle-qui-ne-glisse-pas"


def test_recherche_insensible_aux_accents(tmp_path: Path):
    cat = tmp_path / "02_CAMPING_PLEIN_AIR"
    cat.mkdir()
    (cat / "noeud.md").write_text(
        '---\ntitre: "Nœud tendeur pour bâche"\nmots_cles: ["nœud", "bâche"]\n---\n# Nœud tendeur\n', encoding="utf-8"
    )
    idx = Index(tmp_path / ".s2b" / "index.sqlite")
    assert idx.reconstruire(tmp_path) == 1
    assert idx.chercher("noeuds pour mes baches")[0]["chemin"] == "02_CAMPING_PLEIN_AIR/noeud.md"


def test_slug_coupe_entre_deux_mots():
    titre = "Nouilles sautées au bœuf et à l'ail (spaghetti façon stir-fry) en 30 minutes"
    s = slug(titre)
    assert len(s) <= 60
    complet = slug(titre, 500).split("-")
    assert s.split("-") == complet[: len(s.split("-"))]  # que des mots entiers


def test_page_d_accueil_versionne_les_scripts(tmp_path, monkeypatch):
    """Après une mise à jour, F5 doit charger les nouveaux scripts (pas ceux du cache)."""
    from fastapi.testclient import TestClient
    from reelcortex.serveur import creer_app
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "_cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "_cfg"))
    html = TestClient(creer_app(None)).get("/").text
    assert '/web/app.js?v=' in html and '/web/style.css?v=' in html


def test_images_cles_gardent_un_ecran_de_texte_sur_le_meme_fond(tmp_path):
    """Une commande affichée dans un terminal, sur le même fond que l'écran d'avant, est une nouvelle image."""
    from PIL import Image, ImageDraw
    from reelcortex.images import _dhash, _distance

    def ecran(texte, terminal):
        im = Image.new("RGB", (576, 1024), (12, 24, 50))
        d = ImageDraw.Draw(im)
        if terminal:
            d.rounded_rectangle([30, 280, 546, 520], radius=18, fill=(12, 12, 18))
            for k in range(4):  # quatre lignes de commande
                for j, mot in enumerate(texte.split()):
                    d.rectangle([50 + j * 120, 320 + k * 48, 50 + j * 120 + 18 * len(mot), 340 + k * 48], fill=(230, 230, 230))
        else:
            d.rectangle([180, 300, 400, 330], fill=(120, 200, 255))
        return im
    a, b = ecran("Open PowerShell", False), ecran("Get-ChildItem C:\\ -Recurse", True)
    assert _distance(_dhash(a), _dhash(b)) > 32
    assert _distance(_dhash(a), _dhash(a.copy())) == 0


def test_images_cles_un_ecran_sombre_avec_du_texte_n_est_pas_un_ecran_noir(tmp_path):
    """Constaté sur une vidéo de design « néon » : fond presque noir + texte vif, toutes les images étaient écartées."""
    import subprocess
    from PIL import Image, ImageDraw
    from reelcortex.images import extraire
    from reelcortex.telechargement import ffmpeg_exe
    for i in range(3):
        im = Image.new("RGB", (360, 640), (4, 3, 12))
        d = ImageDraw.Draw(im)
        for k in range(3):  # fines lignes vives (moyenne < 12, mais beaucoup de contraste)
            d.rectangle([30 + i * 100 + k * 40, 80 + k * 160, 60 + i * 100 + k * 40, 120 + k * 160], fill=(0, 240, 255))
        im.save(tmp_path / f"d{i}.png")
    video = tmp_path / "neon.mp4"
    subprocess.run([ffmpeg_exe(), "-loglevel", "error", "-framerate", "0.5", "-i", str(tmp_path / "d%d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "10", str(video)], check=True)
    images = extraire(video, tmp_path / "sortie", 6.0)
    assert len(images) == 3
