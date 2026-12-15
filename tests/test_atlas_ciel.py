"""L'Atlas (ciel, styles, noms, invités) — vérifications du code servi. BrainCraft, le monde à blocs, est retiré (TASK-088)."""
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "reelcortex" / "web"


def lire(nom):
    return (WEB / nom).read_text(encoding="utf-8")


def test_braincraft_retire():
    """TASK-088 : OWNER ne veut plus le monde à blocs; l'Atlas garde son sol simple (vueSol)."""
    assert not (WEB / "braincraft.js").exists()
    assert "braincraft.js" not in lire("index.html") and 'id="btn-braincraft"' not in lire("index.html")
    assert ".bc-" not in lire("style.css")
    assert "function vueSol()" in lire("atlas.js")


def test_atlas_descend_en_3d_et_attend_sans_se_dessiner():
    js = lire("atlas.js")
    assert "async function descendre3D(lieu, visite)" in js and "S2BBrainCraft.ouvrirSol" in js
    assert "if (etat.enBas || etat.galerie) { tPrec = t; requestAnimationFrame(boucle); return; }" in js
    tour = js.split("function voyager(t)", 1)[1].split("etat.partage =", 1)[0]
    assert "visiterDioramaEnVeille(tr)" in tour and "vueSol()" not in tour
    assert "pauserRendu(true, 'atlas')" in js and "pauserRendu(false, 'atlas')" in js


def test_camp_fondu_dans_le_monde_foret():
    """TASK-051 : plus d'écran « camp de bushcraft » à part; ses coins viennent dans la liste du monde Forêt."""
    m = lire("monde.js")
    assert "s2b-evolution" not in m and "🏕️ Le camp" not in m
    assert "/api/evolution_categorie" in m and "Coins de la forêt" in m
    assert "if (etat.rejeu) finRejeu();" in m  # choisir un poste arrête le « Rejouer » automatique
    from reelcortex import scenarios
    assert "peche" not in {v[0] for v in scenarios.VARIANTES["camping"]}


def test_retours_essai_usager():
    """TASK-052 : les problèmes relevés par l'essai usager (docs/reviews/ESSAI-USAGER-2026-12-09.md)."""
    atlas, monde, app, ouv = lire("atlas.js"), lire("monde.js"), lire("app.js"), lire("ouverture.js")
    assert "if (!w || !h) return;" in atlas  # Atlas noir après une redimension pendant qu'il est caché
    assert "cote.querySelector('.monde-perso')" in monde  # Échap dans Personnaliser : on reste dans le monde
    assert "'recherche-ouverte'" in app and "e.defaultPrevented" in app  # Échap dans la recherche : on reste dans le graphe
    assert "plein-ecran" in monde and "plein-ecran" in atlas  # Échap : d'abord le plein écran
    assert "history.replaceState" in ouv  # ?ouverture=1 ne rejoue pas à chaque rechargement (2D/3D, langue)
    assert "fa.fiches || []).filter((c) => gardees.has(c))" in monde  # les façons comptées pour la planète
    assert "if (!deja) rejouer();" in monde and "etat.visite = true; bVisite" not in monde  # rien ne bouge tout seul
    assert "ev.pointerType === 'touch' ? 14 : 3" in atlas and "v.type === 'planete' && etat.niveau === 'systeme'" in atlas


def test_carte_du_ciel_comme_la_presentation():
    """TASK-056 : la carte du ciel continue la page d'ouverture (pas de grille; étoile centrale; neurones et synapses)."""
    atlas = lire("atlas.js")
    assert "GridHelper" not in atlas and "LineDashedMaterial" not in atlas
    assert "_t('Ton cerveau')" in atlas and "synapses courtes entre voisins" in atlas
    assert "etat.dist = 1500" in atlas  # on arrive de loin, comme si on plongeait dans l'étoile de la présentation


def test_styles_de_ciel():
    """TASK-057 : 50 styles de ciel (60 depuis TASK-088, avec les teintes du cerveau 3D); ciel profond par la carte graphique."""
    import re
    st, atlas, atelier, index = lire("atlas_styles.js"), lire("atlas.js"), lire("atelier.js"), lire("index.html")
    palettes = re.findall(r"\{ id: '(\w+)', nom:", st.split("const PALETTES")[1].split("];")[0])
    familles = re.findall(r"\{ id: '(\w+)', nom:", st.split("const FAMILLES")[1].split("];")[0])
    assert len(set(palettes)) == len(palettes) and len(set(familles)) == len(familles)
    assert len(palettes) * len(familles) >= 60, (palettes, familles)
    assert {"meduse", "abysse", "corail"} <= set(palettes)  # les couleurs du cerveau 3D
    assert "SUIVI = { meduse: 'cerveau-meduse', abysse: 'cerveau-abysse', corail: 'cerveau-corail' }" in st  # l'Atlas suit le cerveau
    assert "'s2b-atlas-style'" in st and "function shaderCiel(st)" in st and "function peindreCiel(" in st  # repli sans carte graphique
    assert index.index("/web/atlas_styles.js") < index.index("/web/atlas.js")
    assert "WebGLCubeRenderTarget" in atlas and "CubeCamera" in atlas and "scene.background = rt.texture" in atlas
    assert "function montrerStyles()" in atlas and "atlas-style-bouton" in atlas and "e.cielRT.dispose()" in atlas
    assert "atlas-styles-grille" in atelier
    assert "rr = 52 + Math.sqrt(i) * 60" in atlas  # les noms des étoiles ne chevauchent plus celui du centre


def test_noms_de_l_atlas_sans_chevauchement():
    """Revue 057 : les noms sont posés à l'écran par priorité; sans place, ils glissent ou s'estompent."""
    atlas = lire("atlas.js")
    assert "function desencombrer()" in atlas and "if (etat.niveau !== 'sol') desencombrer();" in atlas
    assert "const PLACES = [[0.5, 1]" in atlas and "etat.nomsPoses = poses" in atlas
    assert "o.material.opacity + (op - o.material.opacity) * 0.25" in atlas  # s'estompe en douceur, sans clignoter
    assert "o.material.opacity = premiere ? op :" in atlas  # mais dès la première image s'il n'y a pas de place


def test_invite_arrive_dans_l_atlas_sans_choisir():
    """Revue 043 : avec « arriver directement dans l'Atlas », l'ouverture plonge seule; sinon elle attend le choix."""
    ouv, atlas, app = lire("ouverture.js"), lire("atlas.js"), lire("app.js")
    assert "const directAtlas = params.get('braincraft') === '1'" in ouv and "if (directAtlas) setTimeout(plonger, 700)" in ouv
    assert "!(window.S2BOuverture && window.S2BOuverture.ouverte())) window.S2BAtlas.ouvrir()" in atlas
    assert "url.searchParams.delete('braincraft')" in atlas  # le lien d'invitation garde le sous-dossier et les options
    assert "es.addEventListener('droits'" in app and "location.reload()" in app  # revue 048-9
    assert "if (d.droits_v) etat.droitsV = d.droits_v" in app and "?droits_v=${encodeURIComponent(etat.droitsV)}" in app  # 048-10
