"""Clés de traduction du projet : tous les textes passés à _t / _tp (interface), à t (Python) et les textes
fixes de index.html. Sert au test de parité et à préparer langues/en.json.

    python outils/i18n/cles.py            → liste des clés manquantes dans en.json
    python outils/i18n/cles.py --toutes   → toutes les clés (JSON)
"""
from __future__ import annotations

import ast
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
PAQUET = RACINE / "reelcortex"
WEB = PAQUET / "web"
LIT_JS = re.compile(r"""\b_t\(\s*('(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*")""")
# Mots passés à _tp / pluriel : singulier et pluriel (ajout d'un « s »)
MOTS_PLURIEL = ["fiche", "document", "sous-catégorie", "nouveauté", "région", "étoile", "planète", "astéroïde",
                "nébuleuse", "façon", "élément", "catégorie", "vidéo", "lien", "dossier", "écran", "poste", "neurone",
                "synapse", "sous-dossier", "recette", "technique", "astuce", "outil", "information", "domaine"]
ESC = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"', "`": "`", "$": "$"}


def _js_litteral(lit: str) -> str:
    if lit.startswith('"'):
        try:
            return json.loads(lit)
        except ValueError:
            pass
    corps = lit[1:-1]
    corps = re.sub(r"\\u(?:\{([0-9a-fA-F]{1,6})\}|([0-9a-fA-F]{4}))", lambda m: chr(int(m.group(1) or m.group(2), 16)), corps)
    return re.sub(r"\\(.)", lambda m: ESC.get(m.group(1), m.group(1)), corps)


def cles_js() -> set[str]:
    cles: set[str] = set()
    for f in sorted(WEB.glob("*.js")):
        for m in LIT_JS.finditer(f.read_text(encoding="utf-8")):
            cles.add(_js_litteral(m.group(1)))
    return cles


def _nom_appel(n: ast.AST) -> str:
    if isinstance(n, ast.Name):
        return n.id
    if isinstance(n, ast.Attribute):
        return n.attr
    return ""


def cles_py() -> set[str]:
    cles: set[str] = set()
    for f in sorted(PAQUET.glob("*.py")):
        try:
            arbre = ast.parse(f.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for n in ast.walk(arbre):
            if (isinstance(n, ast.Call) and _nom_appel(n.func) in ("t", "_t", "tl") and n.args
                    and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
                cles.add(n.args[0].value)
    return cles


class _Html(HTMLParser):
    ATTRS = {"title", "placeholder", "aria-label", "data-aide", "alt"}

    def __init__(self):
        super().__init__()
        self.cles: set[str] = set()
        self.pile: list[str] = []

    def handle_starttag(self, tag, attrs):
        self.pile.append(tag)
        for k, v in attrs:
            if k in self.ATTRS and v and _texte(v):
                self.cles.add(v.strip())

    def handle_endtag(self, tag):
        if self.pile:
            self.pile.pop()

    def handle_data(self, data):
        if self.pile and self.pile[-1] in ("script", "style"):
            return
        t = data.strip()
        if t and _texte(t):
            self.cles.add(t)


def _texte(v: str) -> bool:
    return bool(re.search(r"[A-Za-zÀ-ÿ]{2,}", v))


def cles_html() -> set[str]:
    p = _Html()
    p.feed((WEB / "index.html").read_text(encoding="utf-8"))
    return p.cles


def cles_pluriel() -> set[str]:
    return {m for mot in MOTS_PLURIEL for m in (mot, mot + "s")}


def toutes() -> set[str]:
    return cles_js() | cles_py() | cles_html() | cles_pluriel()


def manquantes(code: str = "en") -> list[str]:
    dico = json.loads((PAQUET / "langues" / f"{code}.json").read_text(encoding="utf-8"))
    return sorted(k for k in toutes() if k not in dico)


if __name__ == "__main__":
    if "--toutes" in sys.argv:
        print(json.dumps(sorted(toutes()), ensure_ascii=False, indent=1))
    else:
        m = manquantes()
        print(json.dumps(m, ensure_ascii=False, indent=1))
        print(f"{len(m)} clé(s) manquante(s)", file=sys.stderr)
