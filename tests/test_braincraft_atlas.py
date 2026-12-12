"""TASK-049 : BrainCraft au sol des planètes de l'Atlas, fluide; saut et intérieurs (vérifications du code servi)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "reelcortex" / "web"


def lire(nom):
    return (WEB / nom).read_text(encoding="utf-8")


def test_plus_de_bouton_braincraft_separe():
    assert 'id="btn-braincraft"' not in lire("index.html")
    assert "btn-braincraft" not in lire("app.js")


def test_atlas_descend_en_3d_et_attend_sans_se_dessiner():
    js = lire("atlas.js")
    assert "async function descendre3D(lieu, visite)" in js and "S2BBrainCraft.ouvrirSol" in js
    assert "if (etat.enBas || etat.galerie) { tPrec = t; requestAnimationFrame(boucle); return; }" in js
    tour = js.split("function voyager(t)", 1)[1].split("etat.partage =", 1)[0]
    assert "visiterDioramaEnVeille(tr)" in tour and "vueSol()" not in tour
    assert "allerA(lieu0)" in lire("braincraft.js")  # même trajet par la porte qu'au clic
    assert "pauserRendu(true, 'atlas')" in js and "pauserRendu(false, 'atlas')" in js


def test_fluidite():
    js = lire("braincraft.js")
    assert "powerPreference: 'high-performance'" in js and "powerPreference: 'high-performance'" in lire("atlas.js")
    assert "InstancedMesh(" not in js  # faces visibles seulement, plus de cubes entiers
    assert "[0, 1, 2].map(() => { const l = new T.PointLight" in js  # 3 lumières au plus
    assert "new T.PointLight(c.trouve" not in js  # les coffres : une lueur, pas une lumière
    assert "renderer.setPixelRatio(Math.max(0.6, r * 0.85))" in js
    assert "pauserRendu(true, 'braincraft')" in js and "pauserRendu(false, 'braincraft')" in js
    assert "etat.pauses.add(raison)" in lire("app.js")


def test_saut_interieur_et_livres():
    js = lire("braincraft.js")
    assert "k === ' '" in js and "etat.vy = monde.legere ? 5.5 : 9.5" in js
    assert "k === 'e'" in js and "ouvrirFiche(etat.livre.fiche)" in js
    assert "`livres|${face}|${style.mur}`" in js and "livres: (g, r) =>" in js
    assert "camera.fov = dedans ? 72 : 55" in js


def _node():
    n = shutil.which("node")
    if not n:
        pytest.skip("node absent")
    return n


def test_groupes_de_fiches(tmp_path):
    """Sous-catégories s'il y en a plusieurs, sinon genres; 16 bâtiments et 50 livres au plus chacun."""
    f = tmp_path / "essai.js"
    f.write_text(r"""
const fs = require('fs');
global.window = { CerveauLibs: { THREE: {} }, addEventListener() {}, dispatchEvent() {} };
global.addEventListener = () => {}; global._t = (s) => s; global._tp = (n, m) => `${n} ${m}`;
global.location = { search: '' }; global.document = { documentElement: { hasAttribute: () => false } };
eval(fs.readFileSync(process.argv[2], 'utf8'));
const G = window.S2BBrainCraft.groupesDe, out = {};
const f = (n, s, t) => Array.from({ length: n }, (_, i) => ({ id: `${s}${i}`, titre: `t${i}`, sous_categorie: s, type: t }));
out.sous = G([...f(5, 'Feu', 'astuce'), ...f(3, 'Abris', 'technique')]).map((g) => [g.libelle, g.fiches]);
out.genres = G([...f(4, 'Feu', 'astuce'), ...f(2, 'Feu', 'technique')]).map((g) => [g.libelle, g.fiches]);
const gros = G(f(900, 'X', 'astuce'));
out.gros = [gros.length, Math.max(...gros.map((g) => g.fiches))];
console.log(JSON.stringify(out));
""", encoding="utf-8")
    p = subprocess.run([_node(), str(f), str(WEB / "braincraft.js")], capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    r = json.loads(p.stdout)
    assert r["sous"] == [["Feu", 5], ["Abris", 3]]
    assert r["genres"] == [["Astuces", 4], ["Techniques", 2]]
    assert r["gros"][0] <= 16 and r["gros"][1] <= 50


def test_mondes_emboites():
    """Compatibilité BrainCraft et parcours optionnel depuis la galerie (TASK-080)."""
    bc, monde, atlas, app = lire("braincraft.js"), lire("monde.js"), lire("atlas.js"), lire("app.js")
    assert "function entrerMonde(b)" in bc and "window.S2BMonde.ouvrir(sol.categorie, null, { fiches:" in bc
    assert "if (!silence && e.o && e.o.retour) e.o.retour();" in monde
    assert "🧱 BrainCraft" not in monde and "s2b-braincraft" not in monde  # plus de saut de côté
    assert "_t('Ouvrir la galerie')" in atlas and "s2b-monde" not in atlas
    assert "_t('⬇ Descendre dans son monde')" not in atlas
    assert "s2b-monde" not in app and "S2BAtlas.aller(cat)" in app
    assert "construireDehors" in bc and "GENRE_DU_TYPE" in bc and "peche: 'quai'" in bc and "foret: 'camp'" in bc


def test_arbre_portails_et_bornes():
    bc = lire("braincraft.js")
    assert "function arbreSavoir(" in bc and "`fruit|${couleur}`" in bc and "function portail(f)" in bc
    assert "nx > monde.W - 1.5" in bc  # murs invisibles au bord
    css = lire("style.css")
    assert ".bc-tunnel {" in css and "\n.bc-portail {" not in css  # « bc-portail » = étiquette des véhicules (TASK-045)
    assert "'coeur', 'arbre'" in bc  # l'arbre lilas, comme avant
    assert "forceContextLoss" in bc and "forceContextLoss" in lire("monde.js") and "forceContextLoss" in lire("atlas.js")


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
    atlas, bc, monde, app, ouv = lire("atlas.js"), lire("braincraft.js"), lire("monde.js"), lire("app.js"), lire("ouverture.js")
    assert "if (!w || !h) return;" in atlas  # Atlas noir après une redimension pendant qu'il est caché
    assert "else if (ici) ouvrir(); else quitter();" in bc  # Échap aux fonds marins : retour sur l'île
    assert "cote.querySelector('.monde-perso')" in monde  # Échap dans Personnaliser : on reste dans le monde
    assert "'recherche-ouverte'" in app and "e.defaultPrevented" in app  # Échap dans la recherche : on reste dans le graphe
    assert "plein-ecran" in bc and "plein-ecran" in monde and "plein-ecran" in atlas  # Échap : d'abord le plein écran
    assert "history.replaceState" in ouv  # ?ouverture=1 ne rejoue pas à chaque rechargement (2D/3D, langue)
    assert "hautBandeau" in bc and "places.some(" in bc  # étiquettes sans chevauchement, jamais sous le bandeau
    assert "const haut = tete" not in bc  # (ne pas masquer le vecteur « haut » de la boucle)
    assert "fa.fiches || []).filter((c) => gardees.has(c))" in monde  # les façons comptées pour la planète
    assert "if (!deja) rejouer();" in monde and "etat.visite = true; bVisite" not in monde  # rien ne bouge tout seul
    assert "ev.pointerType === 'touch' ? 14 : 3" in atlas and "v.type === 'planete' && etat.niveau === 'systeme'" in atlas


def test_recherche_au_sol():
    """TASK-053 : chercher dans le monde à blocs; le personnage va au lieu, le monde s'ouvre sur le bon poste."""
    bc, monde = lire("braincraft.js"), lire("monde.js")
    assert "function allerVersFiche(f)" in bc and "choisir: cible" in bc and "etat.livreCherche" in bc
    assert "if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;  // on écrit" in bc  # Échap dans le champ ne quitte pas
    assert "if (o && o.choisir)" in monde and "classList.add('cherchee')" in monde


def test_carte_du_ciel_comme_la_presentation():
    """TASK-056 : la carte du ciel continue la page d'ouverture (pas de grille; étoile centrale; neurones et synapses)."""
    atlas = lire("atlas.js")
    assert "GridHelper" not in atlas and "LineDashedMaterial" not in atlas
    assert "_t('Ton cerveau')" in atlas and "synapses courtes entre voisins" in atlas
    assert "etat.dist = 1500" in atlas  # on arrive de loin, comme si on plongeait dans l'étoile de la présentation


def test_cinquante_styles_de_ciel():
    """TASK-057 : 50 styles de ciel pour l'Atlas (🎨 dans l'Atlas, Apparence); ciel profond calculé par la carte graphique."""
    import re
    st, atlas, atelier, index = lire("atlas_styles.js"), lire("atlas.js"), lire("atelier.js"), lire("index.html")
    palettes = re.findall(r"\{ id: '(\w+)', nom:", st.split("const PALETTES")[1].split("];")[0])
    familles = re.findall(r"\{ id: '(\w+)', nom:", st.split("const FAMILLES")[1].split("];")[0])
    assert len(set(palettes)) == len(palettes) and len(set(familles)) == len(familles)
    assert len(palettes) * len(familles) >= 50, (palettes, familles)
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
    ouv, bc, app = lire("ouverture.js"), lire("braincraft.js"), lire("app.js")
    assert "const directAtlas = params.get('braincraft') === '1'" in ouv and "if (directAtlas) setTimeout(plonger, 700)" in ouv
    assert "!(window.S2BOuverture && window.S2BOuverture.ouverte())) window.S2BAtlas.ouvrir()" in bc
    assert "es.addEventListener('droits'" in app and "location.reload()" in app  # revue 048-9
    assert "if (d.droits_v) etat.droitsV = d.droits_v" in app and "?droits_v=${encodeURIComponent(etat.droitsV)}" in app  # 048-10

def test_invitation_atlas_garde_le_sous_dossier_et_les_options():
    bc = lire("braincraft.js")
    bloc = bc.split("try {\n          // Garder le sous-dossier", 1)[1].split("} catch { /* */ }", 1)[0]
    code = bloc[bloc.index("const url ="):]
    js = r"""
const assert = require('node:assert/strict');
const location = {href: 'https://exemple.test/reelcortex/demo/?lang=fr&braincraft=1&pilote=atelier&monde=cuisine#carte'};
let nouvelle;
const history = {replaceState(_etat, _titre, url) { nouvelle = url; }};
""" + code + r"""
assert.equal(nouvelle, '/reelcortex/demo/?lang=fr&pilote=atelier&monde=cuisine#carte');
const logo = new URL('web/logo.svg', new URL(nouvelle, location.href));
assert.equal(logo.pathname, '/reelcortex/demo/web/logo.svg');
"""
    r = subprocess.run([_node(), "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=15)
    assert r.returncode == 0, r.stderr
