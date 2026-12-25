"""Démo en ligne (TASK-066) : le vrai interface sur le cerveau de démonstration, sans serveur, sans trace de la machine."""
import json
from hashlib import sha256
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def test_construction_de_la_demo_en_ligne(tmp_path):
    sortie = tmp_path / "_site"
    r = subprocess.run([sys.executable, str(RACINE / "outils/demo_en_ligne/construire.py"), "--site", str(RACINE / "site"),
                        "--sortie", str(sortie)], capture_output=True, text=True, timeout=600, cwd=tmp_path)
    assert r.returncode == 0, r.stderr[-2000:]
    bilan = json.loads(r.stdout.strip().splitlines()[-1])
    assert bilan["fiches"] == 63 and bilan["images"] >= 16
    demo = sortie / "demo"
    assert (sortie / "favicon.ico").read_bytes() == (demo / "web" / "logo.ico").read_bytes()
    assert 'rel="icon" type="image/svg+xml" href="favicon.svg"' in (sortie / "atlas-immersif.html").read_text(encoding="utf-8")
    accueil = (sortie / "atlas-immersif.html").read_text(encoding="utf-8")
    cache_demo = sha256((demo / "index.html").read_bytes()).hexdigest()[:12]
    assert all(f'&amp;v={cache_demo}' in lien for lien in re.findall(r'href="(demo/\?[^"]+)"', accueil))
    assert f'parcours=express&amp;v={cache_demo}' in accueil
    en = (sortie / "atlas-immersive.html").read_text(encoding="utf-8")
    assert f'parcours=express&amp;v={cache_demo}' in en
    assert "Start the guided tour" in en and 'href="atlas-immersif.html"' in en
    assert 'href="atlas-immersive.html"' in accueil
    for css in ("style.css", "atlas-immersif.css"):
        v = sha256((sortie / css).read_bytes()).hexdigest()[:12]
        assert f'href="{css}?v={v}"' in accueil
    assert (sortie / "index.html").is_file() and (demo / "web" / "app.js").is_file() and (demo / "img").is_dir()
    html = (demo / "index.html").read_text(encoding="utf-8")
    ordre = [html.index(s) for s in ('src="donnees.js"', 'src="langue.js"', 'src="demo_statique.js"', 'src="web/app.js?v=')]
    assert ordre == sorted(ordre) and 'src="/web/' not in html and 'href="/web/' not in html and "noindex" in html
    # La démo et ses deux galeries doivent refléter les fichiers sources, pas un ancien export.
    atlas_src = (RACINE / "reelcortex/web/atlas.js").read_text(encoding="utf-8")
    for script in ("atlas.js", "cerveau3d.js", "atlas_objets.js", "style.css"):
        empreinte = sha256((demo / "web" / script).read_bytes()).hexdigest()[:12]
        assert f'web/{script}?v={empreinte}"' in html
    module_atlas = demo / "web/atlas_diorama.js"
    empreinte_atlas = sha256(module_atlas.read_bytes()).hexdigest()[:12]
    atlas_attendu = atlas_src.replace("'/web/", "'web/").replace(
        "new URL('atlas_diorama.js',", f"new URL('atlas_diorama.js?v={empreinte_atlas}',")
    assert (demo / "web/atlas.js").read_text(encoding="utf-8") == atlas_attendu
    module_code = module_atlas.read_text(encoding="utf-8")
    for dep in ("atlas_diorama_logiciel.js", "atlas_ingredients.js", "atlas_decors.js", "atlas_visite.js", "atlas_paysages.js"):
        v = sha256((demo / "web" / dep).read_bytes()).hexdigest()[:12]
        assert f"from './{dep}?v={v}'" in module_code
    assert (demo / "web/style.css").read_bytes() == (RACINE / "reelcortex/web/style.css").read_bytes()
    assert (demo / "web/cerveau3d/cerveau.glb").is_file() and "'web/cerveau3d/'" in (demo / "web/cerveau3d.js").read_text(encoding="utf-8")
    for image in ("atlas.webp", "atlas_system.webp", "brain_home.webp"):
        assert (sortie / "images" / image).read_bytes() == (RACINE / "docs/images" / image).read_bytes()
    donnees = (demo / "donnees.js").read_text(encoding="utf-8")
    d = json.loads(donnees[len("window.S2B_DEMO = "):].rstrip().rstrip(";"))
    assert "/api/graphe" in d["reponses"] and len(d["index"]) == bilan["fiches"]
    assert d["reponses"]["/api/graphe"]["atlas_graine"] == "demo-reelcortex-atlas-v1"
    assert d["reponses"]["/api/modeles"] == {"modeles": [], "parent": "", "ajoutes": []}
    assert all(k.startswith("/api/") for k in d["reponses"])
    # jamais de route qui parle de la machine qui construit
    for interdit in ("/api/ordi", "/api/projets", "/api/journal", "/api/maj", "/api/version", "/api/agents", "/api/appareils",
                     "/api/ollama", "/api/son", "/api/cerveau/parcourir"):
        assert not any(k.startswith(interdit) for k in d["reponses"]), interdit
    assert str(tmp_path) not in donnees and str(Path.home()) not in donnees
    assert not re.search(r"/tmp/|/home/|/root\b|[A-Za-z]:\\\\", donnees)
    for img in d["images"].values():
        assert (demo / img).is_file()
    langue = (demo / "langue.js").read_text(encoding="utf-8")
    assert '"fr"' in langue and '"en"' in langue and "navigator.language" in langue
    assert not any("'/web/" in f.read_text(encoding="utf-8") for f in (demo / "web").glob("*.js"))


def test_shim_et_publication():
    shim = (RACINE / "outils/demo_en_ligne/demo_statique.js").read_text(encoding="utf-8")
    assert "if (methode !== 'GET') { annoncer(); return json({ detail: MSG }, 403); }" in shim  # rien ne s'écrit
    assert "window.EventSource = class" in shim and "url.pathname === '/api/chercher'" in shim
    flux = [RACINE / "outils/publier/github/workflows/pages.yml", RACINE / ".github/workflows/pages.yml"]  # atelier, public
    pages = next(f for f in flux if f.is_file()).read_text(encoding="utf-8")
    assert "python outils/demo_en_ligne/construire.py --site site --sortie _site" in pages and "path: _site" in pages
    assert 'id="lien-demo"' in (RACINE / "site/index.html").read_text(encoding="utf-8")
    for nom in ("README.md", "README.fr.md"):
        assert "https://sd-tech-sol.github.io/reelcortex/demo/" in (RACINE / nom).read_text(encoding="utf-8")
