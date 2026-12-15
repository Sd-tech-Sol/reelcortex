"""TASK-088 : l'accueil en cerveau 3D translucide (méduse), vérifications du code servi et des fichiers livrés."""
import json
import re
import struct
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
WEB = RACINE / "reelcortex" / "web"


def lire(nom):
    return (WEB / nom).read_text(encoding="utf-8")


def _glb(chemin):
    """En-tête et JSON d'un fichier glTF binaire."""
    b = chemin.read_bytes()
    magie, version, longueur = struct.unpack_from("<4sII", b, 0)
    taille, genre = struct.unpack_from("<II", b, 12)
    assert magie == b"glTF" and version == 2 and longueur == len(b) and genre == 0x4E4F534A
    return json.loads(b[20:20 + taille])


def test_modeles_du_cerveau_livres_et_legers():
    for nom, plafond in (("cerveau.glb", 3_500_000), ("cerveau-leger.glb", 1_600_000)):
        f = WEB / "cerveau3d" / nom
        assert f.is_file() and f.stat().st_size < plafond, nom
        g = _glb(f)
        noms = [m.get("name", "") for m in g["meshes"]]
        assert len(noms) >= 200 and all(n.startswith("Allen_") for n in noms[:10])
        assert any(n.endswith("_L") for n in noms) and any(n.endswith("_R") for n in noms)  # deux hémisphères
    pyproject = (RACINE / "pyproject.toml").read_text(encoding="utf-8")
    assert '"web/cerveau3d/*"' in pyproject  # installé avec le paquet


def test_bibliotheques_et_ordre_des_scripts():
    entree = (RACINE / "outils" / "vendor" / "entree.js").read_text(encoding="utf-8")
    for nom in ("GLTFLoader", "OrbitControls", "EffectComposer", "RenderPass", "UnrealBloomPass", "OutputPass"):
        assert nom in entree
    libs = lire("vendor/cerveau-libs.js")
    assert "GLTFLoader" in libs and "KHR_mesh_quantization" in libs  # le modèle allégé est quantifié
    html = lire("index.html")
    assert html.index("/web/tableau.js") < html.index("/web/cerveau3d.js")
    assert html.index("/web/tableau.css") < html.index("/web/cerveau3d.css")
    assert 'id="c3d-reglages"' in html and "braincraft.js" not in html


def test_reglages_et_api():
    js = lire("cerveau3d.js")
    assert "'s2b-cerveau3d'" in js
    d = re.search(r"const DEFAUT = \{(.*?)\};", js, re.S).group(1)
    for cle in ("couleur: 'meduse'", "noms: 'survol'", "musique: true", "rotation: true", "ouverture: 'session'"):
        assert cle in d, cle  # noms seulement au survol, musique suivie, ouverture une fois par session
    for c in ("meduse:", "abysse:", "corail:"):
        assert c in js
    assert "window.S2BCerveau3D = {" in js
    api = js.split("window.S2BCerveau3D = {\n", 1)[1]
    for f in ("ouvrir", "fermer", "reglages", "regler", "rejouerOuverture", "activite", "zoomer"):
        assert re.search(r"(^|[\s,])" + f + r"\b", api), f  # « activite(n) » : la future voix (Jarvis) fera bouger le cerveau
    assert "Human Reference Atlas" in js and "CC BY 4.0" in js  # crédit exigé par la licence


def test_garde_les_fonctions_d_avant():
    js = lire("cerveau3d.js")
    assert "s2b-travail" in js and "s2b-atlas-catalogue" in js  # activité en direct pendant l'apprentissage, vraies fiches
    assert "audio()" in js and "bandes" in js  # la musique fait vivre les régions
    assert "classList.contains('veille')" in js and "c3d-veille" in js  # la mise en veille
    assert "pauserRendu(true, 'cerveau3d')" in js  # le graphe ne se dessine pas dessous
    assert "document.getElementById('recherche')" in js  # la recherche allume les fiches
    assert "S().ouvrirFiche" in js  # clic sur une fiche
    t = lire("tableau.js")
    assert "VUES = ['cerveau', 'tableau', 'graphe']" in t and "s2b-accueil-v5" in t


def test_pas_de_boucle_d_observateur():
    """Le chargement bloquait : l'observateur du document entier se relançait sur nos propres changements."""
    js = lire("cerveau3d.js")
    assert "observe(document.body, { subtree: true" not in js
    assert "['#badge-file', '#badge-mutations'].forEach" in js
    assert "if (pastille.textContent !== src.textContent)" in js  # on n'écrit que ce qui change


def test_ouverture_et_atlas():
    js = lire("cerveau3d.js")
    assert "E.tempsIntro" in js and "Math.min(0.25, brut)" in js  # l'ouverture garde sa durée sur une machine lente
    assert "function plonger(ensuite)" in js and "prefers-reduced-motion" in js
    assert "if (document.body.classList.contains('atlas-ouvert')) return;" in js  # rien dessous l'Atlas
    css = lire("cerveau3d.css")
    assert ".c3d.c3d-plonge .c3d-scene" in css
    assert "opacity: doux ? 0.68 : 1" in lire("atlas.js")  # noms de l'Atlas en retrait, comme ceux du cerveau
