"""Source complète d'un élément de la boîte à outils (TASK-017).

Quand la vidéo ne montre qu'un bout d'un prompt ou d'un skill mais cite d'où il vient, l'usager peut demander
d'aller chercher le vrai texte. Règles :
- réglage `boite.reseau` désactivé par défaut, et un clic de l'usager par élément;
- seulement des liens cités par la vidéo, en https, vers GitHub (dépôt, fichier, gist) ou un fichier .md/.txt;
- le texte récupéré est une DONNÉE : il devient une nouvelle version « à essayer » (avec ses signes d'alerte),
  jamais exécuté, jamais installé.
"""
from __future__ import annotations

import re
import urllib.request
from pathlib import Path

from . import boite
from .config import Config
from .fiches import lire_entete, sans_accents
from .langue import t

AGENT = "shorts2brain (source complète d'un élément)"
TAILLE_MAX = 1024 * 1024
EXT_TEXTE = (".md", ".markdown", ".txt", ".prompt", ".mdc")


def _get(url: str, accept: str = "*/*") -> bytes:
    if not url.startswith("https://"):
        raise ValueError(t("seuls les liens https sont permis"))
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": accept})
    with urllib.request.urlopen(req, timeout=30) as r:
        if not r.geturl().startswith("https://"):
            raise ValueError(t("redirection hors https refusée"))
        donnees = r.read(TAILLE_MAX + 1)
    if len(donnees) > TAILLE_MAX:
        raise ValueError(t("fichier trop gros (> 1 Mo)"))
    return donnees


def get_texte(url: str) -> str:
    return _get(url).decode("utf-8", errors="replace")


def get_json(url: str):
    import json
    return json.loads(_get(url, "application/vnd.github+json"))


def _mots(texte: str) -> set[str]:
    return {m for m in re.findall(r"[a-z0-9]+", sans_accents(texte).lower()) if len(m) > 2}


def _meilleur_fichier(chemins: list[str], genre: str, titre: str) -> str | None:
    mots = _mots(titre)

    def score(c: str) -> float:
        nom = c.rsplit("/", 1)[-1].lower()
        s = len(mots & _mots(c)) * 2.0
        if genre == "skill" and nom == "skill.md":
            s += 5
        if genre == "prompt" and "prompt" in c.lower():
            s += 2
        if nom in ("readme.md", "license.md", "changelog.md", "contributing.md"):
            s -= 3
        return s - c.count("/") * 0.1

    candidats = [c for c in chemins if c.lower().endswith(EXT_TEXTE)]
    if not candidats:
        return None
    meilleur = max(candidats, key=score)
    return meilleur if score(meilleur) > -1 else None


def recuperer(lien: str, genre: str, titre: str, get_texte=get_texte, get_json=get_json) -> tuple[str, str]:
    """Lien cité -> (texte, adresse exacte lue). ValueError si le lien n'est pas pris en charge."""
    lien = lien.strip()
    m = re.match(r"^https://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+?)/blob/([^/]+)/(.+)$", lien)
    if m:
        url = f"https://raw.githubusercontent.com/{m[1]}/{m[2]}/{m[3]}/{m[4]}"
        return get_texte(url), url
    m = re.match(r"^https://gist\.github\.com/(?:[\w.-]+/)?([0-9a-f]{8,})", lien)
    if m:
        g = get_json(f"https://api.github.com/gists/{m[1]}")
        fichiers = [f for f in (g.get("files") or {}).values() if str(f.get("filename", "")).lower().endswith(EXT_TEXTE)]
        if not fichiers:
            raise ValueError(t("ce gist ne contient aucun fichier texte"))
        return str(fichiers[0].get("content") or ""), lien
    m = re.match(r"^https://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?(?:tree/[^/]+/?(.*))?$", lien)
    if m:
        proprio, depot, sous = m[1], m[2], (m[3] or "").strip("/")
        arbre = get_json(f"https://api.github.com/repos/{proprio}/{depot}/git/trees/HEAD?recursive=1")
        chemins = [x["path"] for x in arbre.get("tree", []) if x.get("type") == "blob"
                   and (not sous or x["path"].startswith(sous + "/"))]
        choisi = _meilleur_fichier(chemins, genre, titre)
        if not choisi:
            raise ValueError(t("aucun fichier de prompt ou de skill trouvé dans ce dépôt"))
        url = f"https://raw.githubusercontent.com/{proprio}/{depot}/HEAD/{choisi}"
        return get_texte(url), url
    if re.match(r"^https://(raw\.githubusercontent\.com|gist\.githubusercontent\.com)/", lien) or \
            re.match(r"^https://[^?#]+\.(md|markdown|txt|prompt)(\?.*)?$", lien, re.I):
        return get_texte(lien), lien
    raise ValueError(t("lien non pris en charge (GitHub, gist ou fichier .md/.txt seulement) : ouvre-le toi-même"))


def source_complete(cfg: Config, f: Path, get_texte=get_texte, get_json=get_json) -> dict:
    """Va chercher le texte complet cité par l'élément; il devient une nouvelle version « à essayer »."""
    if not cfg.data.get("boite", {}).get("reseau", False):
        raise PermissionError(t("Active d'abord « Permettre d'aller chercher la source complète » dans Réglages › "
                                "Boîte à outils IA."))
    e, _ = lire_entete(f)
    liens = [str(s) for s in (e.get("sources_citees") or []) if str(s).startswith("https://")]
    if not liens:
        raise ValueError(t("Cet élément ne cite aucun lien https."))
    erreurs = []
    for lien in liens:
        try:
            texte, url = recuperer(lien, str(e.get("genre") or ""), str(e.get("titre") or ""), get_texte, get_json)
        except (ValueError, OSError, KeyError) as err:
            erreurs.append(f"{lien} : {err}")
            continue
        texte = texte.strip()
        if not texte:
            erreurs.append(t("{0} : fichier vide", lien))
            continue
        if " ".join(texte.split()) == " ".join(boite.contenu(f).split()):
            return {"chemin": f.relative_to(cfg.cerveau).as_posix(), "deja": True, "url": url}
        brut = {"genre": e.get("genre"), "domaine": e.get("domaine"), "titre": e.get("titre"), "contenu": texte,
                "complet": True, "installation": "", "sources": [url]}
        r = boite.ajouter(cfg, brut, Path(str(e.get("fiche") or f.relative_to(cfg.cerveau).as_posix())),
                          str(e.get("source") or ""), extra={"recuperee_de": url})
        if r:
            return {**r, "deja": False, "url": url}
    raise ValueError(t("Source introuvable. {0}", " | ".join(erreurs)))
