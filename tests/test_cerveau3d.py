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


def test_ouverture_sans_flash():
    """OWNER : « ça flash » au début. Cause : un NaN (pow d'un négatif, normale nulle) que la lueur étalait à tout
    l'écran → une image noire. Et des smoothstep à bornes inversées (indéfinis en GLSL)."""
    js = lire("cerveau3d.js")
    assert "float f = clamp(1.0 - abs(dot(n, v)), 0.0, 1.0);" in js and "max(length(vN), 1e-5)" in js
    assert not re.search(r"smoothstep\(0\.\d+(?: \+ [^,]+)?, 0\.0, ", js)  # plus de bornes inversées
    assert "(t < 0.02 ? 0.25 : 1.0)" not in js and "smoothstep(0.0, 0.35, t)" in js  # les neurones apparaissent en fondu
    assert "Math.sin(t * 5)" not in js  # le point respire lentement


def test_lois_d_interface():
    """Les 9 lois données par OWNER : Jakob, Hick, Fitts, Von Restorff, Doherty, Miller, goal-gradient, esthétique, peak-end."""
    js, css = lire("cerveau3d.js"), lire("cerveau3d.css")
    options = js.split("const OPTIONS = [", 1)[1].split("];", 1)[0]
    cles = re.findall(r"\{ cle: '(\w+)'", options)
    assert len(cles) <= 7 and cles[0] == "apprendre" and "plus" in cles  # Miller, Hick
    assert "graphe" not in cles and "atlas" not in cles  # en retrait, dans « Plus »
    assert "principale: true" in options and ".c3d-principale .c3d-rond" in css  # Von Restorff
    assert "width: 66px; height: 66px" in css and "min-height: 52px" in css  # Fitts : grandes cibles
    assert ".c3d-attente" in css and ".c3d.c3d-pret .c3d-attente" in css  # Doherty : jamais d'écran vide
    assert "étape {0} sur 5" in js and ".c3d-progres" in css  # goal-gradient
    assert "function feter(" in js and "Séance finie" in js  # peak-end
    assert "if (!plusBoite.hidden) { e.preventDefault(); fermerPlus();" in js  # Jakob : Échap ferme le menu
    t = lire("tableau.js")
    assert "vue-autres" in t and "vGraphe.hidden = !(!etat.ouvert && !atlas && !c3d)" in t  # Graphe et Atlas derrière « ⋯ »


def test_icone_cortex():
    svg = lire("logo.svg")
    assert "hémisphères" in svg and "anneau" not in svg  # un cortex, plus la planète à anneau
    from PIL import Image
    for t in (16, 32, 48, 64, 128, 180, 192, 256, 512):
        assert Image.open(WEB / f"logo-{t}.png").size == (t, t)
    ico = Image.open(WEB / "logo.ico")
    assert (256, 256) in ico.info.get("sizes", {(256, 256)})
    assert (RACINE / "site" / "favicon.svg").read_text(encoding="utf-8") == svg
    # Windows garde l'image d'un raccourci en cache par chemin : le cortex a un nom de fichier neuf (OWNER : « t'as pas
    # changé l'icône de bureau »)
    assert (WEB / "logo-cortex.ico").read_bytes() == (WEB / "logo.ico").read_bytes()
    r = (RACINE / "RACCOURCI.cmd").read_text(encoding="utf-8")
    assert "logo-cortex.ico" in r and "ie4uinit.exe -show" in r
    assert 'else "logo-cortex.ico"' in (WEB.parent / "cli.py").read_text(encoding="utf-8")


def test_logo_jamais_en_cache():
    """OWNER : « dans l'application aussi » — le navigateur gardait l'ancien logo : la page date maintenant ses images."""
    from fastapi.testclient import TestClient
    from reelcortex import serveur
    html = TestClient(serveur.creer_app(None)).get("/").text if hasattr(serveur, "creer_app") else ""
    src = (WEB.parent / "serveur.py").read_text(encoding="utf-8")
    assert r"\.(?:js|css|svg|png|ico))" in src
    if html:
        assert re.search(r'src="/web/logo\.svg\?v=\d+"', html) and re.search(r'href="/web/logo-32\.png\?v=\d+"', html)


def test_musique_sans_eblouir():
    """OWNER : « quand il suit la musique, les effets sont trop éblouissants » : valeurs lissées, lueur plafonnée."""
    js = lire("cerveau3d.js")
    assert "+ battement * 0.12;" in js and "+ battement * 0.5;" not in js  # la lueur de la musique plafonnée
    assert "const lisser = (ancien, cible)" in js and "* 0.32 * force" in js  # pas d'éclairs d'une image à l'autre
    assert "t - (E.derniereEtincelle || 0) > 0.45" in js  # étincelles espacées (elles sont fines maintenant)


def test_electrons_fins_plutot_que_boules():
    """OWNER : plus de « boules de lumière » colorées qui se promènent, mais « de petites neurones d'électrons »,
    et des pulsations plus fines (neurone par neurone, pas une région entière)."""
    js = lire("cerveau3d.js")
    corps = js.split("function impulsion(")[1].split("function finir(")[0]
    assert "map: etincelle" in corps and "map: tache" not in corps  # un cœur net, plus de grosse tache floue
    assert "0.1 * E.U" not in corps and "0.02 * E.U" in corps  # 5 fois plus petit qu'avant
    assert "lerp(new T.Color('#ffffff'), 0.55)" in corps  # presque blanc, à peine teinté par le sujet
    assert "uniform float uBandes[12];" in js and "uBandes: { value: new Array(12).fill(0) }" in js
    assert "pow(0.5 + 0.5 * sin(uTemps * (9.0 + aPhase * 14.0)" in js  # chaque neurone a son scintillement rapide
    allumer = js.split("function allumer(")[1].split("\n  }")[0]
    assert "force * 0.35" in allumer and "force * 1.6" not in allumer  # plus de région qui s'allume en boule
