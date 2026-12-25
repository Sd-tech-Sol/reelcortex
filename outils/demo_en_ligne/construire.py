"""Construit la démo en ligne de ReelCortex : la page du projet + `demo/`, le vrai interface sur le cerveau de démonstration.

    python outils/demo_en_ligne/construire.py --site site --sortie _site

1. Crée le cerveau de démonstration (`reelcortex.demo`, 60 fiches synthétiques en anglais) dans un dossier temporaire,
   avec des réglages d'usager temporaires (jamais ceux de la machine qui construit).
2. Interroge l'application en mémoire (TestClient) pour une LISTE FERMÉE de routes sans rien de la machine (pas de
   projets, d'ordinateur, de journal, de mises à jour, d'appareils) et pour chaque fiche, catégorie et image.
3. Écrit `demo/donnees.js` (les réponses), `demo/langue.js` (français et anglais, choisi selon le navigateur ou
   `?lang=fr|en`), copie l'interface (`reelcortex/web`) et `demo_statique.js`, et réécrit `index.html` en chemins relatifs.
4. Refuse de finir si une réponse contient un chemin de la machine, un courriel ou un jeton.
"""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlencode

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[1]

# routes sûres : rien sur la machine qui construit, seulement le cerveau de démonstration
ROUTES = ["/api/info", "/api/graphe", "/api/reglages", "/api/apparence", "/api/lobes", "/api/mondes",
          "/api/reflexes", "/api/mutations", "/api/evolution", "/api/file", "/api/doublons",
          "/api/sous_categories", "/api/tri", "/api/tri/elements", "/api/boite", "/api/boite/menage/propositions",
          "/api/boite/skill/etat", "/api/autodidacte"]
PAR_CATEGORIE = ["/api/monde", "/api/evolution_categorie", "/api/sous_categories/proposition", "/api/categories/fiches"]


def _isoler(tmp: Path) -> None:
    for nom in ("APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        os.environ[nom] = str(tmp / "usager" / nom.lower())
    os.environ["S2B_DOSSIER_REGLAGES"] = str(tmp / "usager" / "reglages")
    os.environ["S2B_DOSSIER_CACHE"] = str(tmp / "usager" / "cache")
    os.environ["S2B_AUTODIDACTE"] = "0"
    os.environ["S2B_SAUVEGARDE"] = "0"
    os.environ.pop("S2B_CERVEAU", None)


def _cle(chemin: str, params: dict | None = None) -> str:
    return chemin + ("?" + urlencode(sorted(params.items())) if params else "")


def construire(site: Path, sortie: Path) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="s2b-demo-en-ligne-"))
    _isoler(tmp)
    sys.path.insert(0, str(RACINE))
    from fastapi.testclient import TestClient

    from reelcortex import demo, langue, serveur
    from reelcortex.config import Config

    cerveau = tmp / "ReelCortex-demo"
    os.environ["S2B_LANGUE"] = "en"
    demo.creer(cerveau)
    client = TestClient(serveur.creer_app(Config.charger(cerveau)), base_url="http://127.0.0.1:8765")

    def lire(chemin: str, params: dict | None = None):
        r = client.get(chemin, params=params)
        return r.json() if r.status_code == 200 else None

    # Ne jamais appeler /api/modeles : cette route lit les modèles dans Documents.
    reponses = {"/api/modeles": {"modeles": [], "parent": "", "ajoutes": []}}
    images, index = {}, []
    for chemin in ROUTES:
        corps = lire(chemin)
        if corps is not None:
            reponses[chemin] = corps
    graphe = reponses["/api/graphe"]
    graphe["atlas_graine"] = "demo-reelcortex-atlas-v1"  # démo stable, jamais de graine d’un cerveau réel
    for n in graphe["neurones"]:
        f = lire("/api/fiche", {"chemin": n["id"]})
        if not f:
            continue
        reponses[_cle("/api/fiche", {"chemin": n["id"]})] = f
        index.append({"chemin": n["id"], "categorie": n["categorie"], "titre": n.get("titre", ""),
                      "resume": n.get("resume", ""), "texte": _texte_brut(f["markdown"])})
        dossier = Path(n["id"]).parent
        for rel in re.findall(r"!\[[^\]]*\]\(([^)\s]+\.webp)\)", f["markdown"]):
            chemin_img = (dossier / rel).as_posix()
            src = cerveau / chemin_img
            if src.is_file():
                dest = sortie / "demo" / "img" / chemin_img
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dest)
                images[chemin_img] = f"img/{chemin_img}"
    for r in graphe["regions"]:
        for chemin in PAR_CATEGORIE:
            corps = lire(chemin, {"categorie": r["nom"]})
            if corps is not None:
                reponses[_cle(chemin, {"categorie": r["nom"]})] = corps

    texte = json.dumps({"reponses": reponses, "images": images, "index": index}, ensure_ascii=False)
    texte = texte.replace(json.dumps(str(cerveau))[1:-1], "ReelCortex-demo").replace(json.dumps(str(tmp))[1:-1], "")
    texte = texte.replace(json.dumps(str(Path.home()))[1:-1], "~")  # p. ex. le dossier proposé par défaut
    _verifier(texte)

    demo_dir = sortie / "demo"
    shutil.copytree(RACINE / "reelcortex" / "web", demo_dir / "web", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("index.html", "sw.js"))
    for js in (demo_dir / "web").glob("*.js"):  # chemins absolus du serveur local → relatifs à demo/
        js.write_text(js.read_text(encoding="utf-8").replace("'/web/", "'web/"), encoding="utf-8")
    _versionner_modules_atlas(demo_dir / "web")
    shutil.copyfile(ICI / "demo_statique.js", demo_dir / "demo_statique.js")
    (demo_dir / "donnees.js").write_text("window.S2B_DEMO = " + texte + ";\n", encoding="utf-8")

    dicos = {}
    for code in ("fr", "en"):
        os.environ["S2B_LANGUE"] = code
        langue._memo.clear()
        dicos[code] = langue.pour_interface()
    (demo_dir / "langue.js").write_text(
        "(() => { const D = " + json.dumps(dicos, ensure_ascii=False) + ";\n"
        "  const q = new URLSearchParams(location.search).get('lang');\n"
        "  const c = q === 'fr' || q === 'en' ? q : ((navigator.language || 'en').toLowerCase().startsWith('fr') ? 'fr' : 'en');\n"
        "  window.S2B_LANGUE = D[c]; })();\n", encoding="utf-8")

    html = (RACINE / "reelcortex" / "web" / "index.html").read_text(encoding="utf-8")
    html = html.replace('src="/web/', 'src="web/').replace('href="/web/', 'href="web/')
    html = html.replace('<script src="/langue.js"></script>',
                        '<script src="donnees.js"></script>\n<script src="langue.js"></script>\n'
                        '<script src="demo_statique.js"></script>')
    if 'src="demo_statique.js"' not in html:
        raise SystemExit("index.html : le script de langue a changé de forme, la démo ne peut pas s'insérer.")
    # Comme le serveur local, la démo évite qu'un onglet garde un mélange de versions en cache.
    def versionner(lien: re.Match) -> str:
        prefixe, rel = lien.groups()
        empreinte = sha256((demo_dir / rel).read_bytes()).hexdigest()[:12]
        return f'{prefixe}{rel}?v={empreinte}"'

    html = re.sub(r'((?:src|href)=")(web/[^"]+\.(?:js|css|svg|png|ico))"', versionner, html)
    html = html.replace("<title>", '<meta name="robots" content="noindex">\n<title>', 1)
    (demo_dir / "index.html").write_text(html, encoding="utf-8")

    if site.resolve() != sortie.resolve():
        shutil.copytree(site, sortie, dirs_exist_ok=True)
    # Dans l'atelier, les captures de la page vivent dans docs/images (l'export public les copie dans site/images).
    if not (sortie / "images").exists() and (RACINE / "docs" / "images").is_dir():
        shutil.copytree(RACINE / "docs" / "images", sortie / "images")
    _versionner_accueil_atlas(sortie)
    # Certains navigateurs demandent encore favicon.ico à la racine.
    shutil.copyfile(demo_dir / "web" / "logo.ico", sortie / "favicon.ico")
    shutil.rmtree(tmp, ignore_errors=True)
    return {"fiches": len(index), "images": len(images), "reponses": len(reponses), "octets": len(texte)}


def _versionner_accueil_atlas(sortie: Path) -> None:
    """Une visite repart du HTML compilé, même si le navigateur a gardé /demo/ en cache."""
    for nom in ("atlas-immersif.html", "atlas-immersive.html"):
        _versionner_page_atlas(sortie, sortie / nom)


def _versionner_page_atlas(sortie: Path, accueil: Path) -> None:
    if not accueil.is_file():
        return
    code = accueil.read_text(encoding="utf-8")
    for css in ("style.css", "atlas-immersif.css"):
        fichier = sortie / css
        if fichier.is_file():
            v = sha256(fichier.read_bytes()).hexdigest()[:12]
            code = re.sub(rf'href="{re.escape(css)}(?:\?v=[a-f0-9]+)?"', f'href="{css}?v={v}"', code)
    v = sha256((sortie / "demo" / "index.html").read_bytes()).hexdigest()[:12]
    code = re.sub(r'href="(demo/\?[^"]+)"',
                  lambda m: 'href="' + re.sub(r'&amp;v=[a-f0-9]+', '', m[1]) + f'&amp;v={v}"', code)
    accueil.write_text(code, encoding="utf-8")


def _versionner_modules_atlas(web: Path) -> None:
    """Versionner les dépendances avant le module et son chargeur : pas de mélange de versions en cache."""
    def version(nom: str) -> str:
        return nom + "?v=" + sha256((web / nom).read_bytes()).hexdigest()[:12]

    module = web / "atlas_diorama.js"
    source = module.read_text(encoding="utf-8")
    imports = re.compile(r'''(\bfrom\s+['"]\./)(atlas_[a-z_]+\.js)(['"])''')
    # La projection web préserve les spécificateurs ./ et ajoute seulement leur empreinte.
    code, nombre = imports.subn(lambda m: m[1] + version(m[2]) + m[3], source)
    if not nombre:
        raise SystemExit("Démo : les dépendances du diorama ne sont pas trouvées.")
    module.write_text(code, encoding="utf-8")
    atlas = web / "atlas.js"
    code = atlas.read_text(encoding="utf-8")
    ancien = "new URL('atlas_diorama.js',"
    if code.count(ancien) != 1:
        raise SystemExit("Démo : le point d’entrée du diorama doit être unique.")
    atlas.write_text(code.replace(ancien, "new URL('" + version(module.name) + "',"), encoding="utf-8")


def _texte_brut(md: str) -> str:
    """Le texte d'une fiche pour la recherche dans la page : sans images, liens ni symboles Markdown."""
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", md)
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)
    return re.sub(r"\s+", " ", re.sub(r"[#>*_`|~-]+", " ", md)).strip()[:4000]


def _verifier(texte: str) -> None:
    """Aucune trace de la machine qui construit : chemins, courriels, jetons."""
    motifs = [r"/tmp/", r"/home/", r"/root\b", r"/Users/", r"[A-Za-z]:\\\\", r"[\w.+-]+@[\w-]+\.[\w.-]+",
              r"\b(?:ghp|gho|github_pat|sk-ant|sk)-?_?[A-Za-z0-9]{20,}"]
    for m in motifs:
        x = re.search(m, texte)
        if x:
            raise SystemExit(f"Démo refusée : trace « {texte[max(0, x.start() - 40):x.end() + 40]} »")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--site", type=Path, default=RACINE / "site")
    p.add_argument("--sortie", type=Path, default=RACINE / "_site")
    a = p.parse_args()
    if a.sortie.exists() and a.sortie.resolve() != a.site.resolve():
        shutil.rmtree(a.sortie)
    a.sortie.mkdir(parents=True, exist_ok=True)
    print(json.dumps(construire(a.site, a.sortie)))


if __name__ == "__main__":
    main()
