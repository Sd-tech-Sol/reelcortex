"""Mes projets de code au même endroit (TASK-019).

Le programme trouve tout seul les dépôts Git rangés dans les dossiers surveillés (Documents par défaut) et
montre pour chacun : branche, dernière activité, changements pas encore sauvegardés, méthode (AGENTS.md…),
prochaine action (docs/NEXT_ACTION.md). Il peut aussi lister les dépôts GitHub de l'usager qui ne sont pas encore
sur ce PC (avec `gh`, déjà connecté).

Règles : lecture seule. Jamais de commit, push, pull ou script d'un projet. Seuls gestes permis, sur clic de
l'usager : ouvrir le dossier, un agent ou VS Code, cloner un dépôt manquant, vérifier GitHub (`git fetch`).
Les réglages (dossiers surveillés, projets masqués, dernier agent) sont dans les réglages personnels, pas dans
le cerveau.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .ecriture import remplacer
from .config import dossier_config_utilisateur
from .langue import t

PROFONDEUR = 2
SOMMEIL_JOURS = 60
IGNORES = {"node_modules", ".venv", "venv", "__pycache__", ".git", "dist", "build", ".next", ".cache"}
_ENV_GIT = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}
_cache: dict = {"quand": 0.0, "projets": [], "github": None, "github_quand": 0.0}
_verrou = threading.Lock()


# ------------------------------------------------------------------ réglages personnels
def _fichier() -> Path:
    return dossier_config_utilisateur() / "projets.json"


def reglages() -> dict:
    try:
        d = json.loads(_fichier().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        d = {}
    docs = Path.home() / "Documents"
    racines = [r for r in d.get("racines") or [] if isinstance(r, str)] or ([str(docs)] if docs.is_dir() else [])
    return {"racines": racines, "masques": [m for m in d.get("masques") or [] if isinstance(m, str)],
            "derniers_agents": {k: v for k, v in (d.get("derniers_agents") or {}).items() if isinstance(v, str)}}


def enregistrer(r: dict) -> None:
    f = _fichier()
    f.parent.mkdir(parents=True, exist_ok=True)
    remplacer(f, json.dumps(r, ensure_ascii=False, indent=2))
    _cache["quand"] = 0.0


def ajouter_racine(chemin: str) -> dict:
    p = Path(chemin).expanduser()
    if not p.is_absolute() or not p.is_dir():
        raise ValueError(t("Choisis un dossier qui existe (chemin complet)."))
    r = reglages()
    if str(p.resolve()) not in [str(Path(x).resolve()) for x in r["racines"]]:
        r["racines"].append(str(p.resolve()))
        enregistrer(r)
    return r


def retirer_racine(chemin: str) -> dict:
    r = reglages()
    r["racines"] = [x for x in r["racines"] if x != chemin]
    enregistrer(r)
    return r


def masquer(chemin: str, masque: bool) -> None:
    r = reglages()
    r["masques"] = [m for m in r["masques"] if m != chemin] + ([chemin] if masque else [])
    enregistrer(r)


def retenir_agent(chemin: str, agent_id: str) -> None:
    r = reglages()
    r["derniers_agents"][chemin] = agent_id
    enregistrer(r)


# ------------------------------------------------------------------ découverte
def _est_depot(p: Path) -> bool:
    return (p / ".git").exists()


def trouver(racines: list[str]) -> list[Path]:
    """Dossiers contenant un dépôt Git, jusqu'à 2 niveaux sous chaque racine (la racine comprise)."""
    vus: dict[str, Path] = {}

    def explorer(d: Path, niveau: int) -> None:
        try:
            if _est_depot(d):
                vus.setdefault(str(d.resolve()), d)
                if niveau > 0:
                    return  # pas de dépôts dans les dépôts (sauf sous une racine qui serait elle-même un dépôt)
            if niveau >= PROFONDEUR:
                return
            for e in sorted(d.iterdir()):
                if e.is_dir() and not e.is_symlink() and e.name not in IGNORES and not e.name.startswith("."):
                    explorer(e, niveau + 1)
        except (OSError, PermissionError):
            pass

    for r in racines:
        p = Path(r)
        if p.is_dir():
            explorer(p, 0)
    return list(vus.values())


def _git(dossier: Path, *args: str, delai: int = 8) -> str:
    exe = shutil.which("git")
    if not exe:
        raise FileNotFoundError(t("git introuvable"))
    r = subprocess.run([exe, "-C", str(dossier), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=delai, env=_ENV_GIT, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:300])
    return r.stdout


def depot_github(url: str) -> str | None:
    """« proprietaire/nom » d'une adresse GitHub (https ou ssh), sinon None."""
    m = re.search(r"github\.com[:/]+([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", (url or "").strip())
    return f"{m[1]}/{m[2]}".lower() if m else None


def _description(d: Path) -> str:
    for nom in ("README.md", "readme.md", "README.MD", "README.txt", "README"):
        f = d / nom
        if f.is_file():
            try:
                lignes = f.read_text(encoding="utf-8", errors="replace").splitlines()[:40]
            except OSError:
                return ""
            for l in lignes:
                l = l.strip()
                if not l or l.startswith(("#", "!", "[", "<", "---", "```", "|", ">", "=")):
                    continue
                texte = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", l)  # liens Markdown -> leur texte
                texte = re.sub(r"[*_`]", "", texte).strip()
                bas = texte.lower()
                if bas.startswith(("read this in", "lire en ", "lire ce", "english", "français", "version française")):
                    continue  # ligne de choix de langue, pas une description
                if len(re.sub(r"[^\w]", "", texte)) < 12:
                    continue  # badges, séparateurs, liens seuls
                return texte[:220]
    return ""


def _prochaine_action(d: Path) -> str:
    f = d / "docs" / "NEXT_ACTION.md"
    if not f.is_file():
        return ""
    try:
        lignes = [l.strip() for l in f.read_text(encoding="utf-8", errors="replace").splitlines()]
    except OSError:
        return ""
    utiles = [l for l in lignes if l and not l.startswith("# ")]
    texte = " ".join(l.lstrip("#").strip() for l in utiles[:3])
    return texte[:240]


def decrire(d: Path, masques: set[str], derniers: dict[str, str]) -> dict:
    p = {"chemin": str(d), "nom": d.name, "description": _description(d), "prochaine_action": _prochaine_action(d),
         "methode": (d / "AGENTS.md").is_file() or (d / "CLAUDE.md").is_file(),
         "debut_claude": (d / ".claude" / "commands" / "debut-session.md").is_file(),
         "debut_codex": (d / ".agents" / "skills" / "debut-session").is_dir(),
         "masque": str(d) in masques, "dernier_agent": derniers.get(str(d), ""),
         "branche": "", "changements": 0, "en_avance": 0, "en_retard": 0, "dernier_commit": None,
         "dernier_message": "", "github": None, "url": "", "erreur": ""}
    try:
        tete = _git(d, "status", "--porcelain=v1", "-b").splitlines()
        if tete and tete[0].startswith("## "):
            ligne = tete[0][3:].removeprefix("No commits yet on ")
            p["branche"] = re.split(r"\.\.\.| ", ligne)[0]
            m = re.search(r"ahead (\d+)", ligne)
            p["en_avance"] = int(m[1]) if m else 0
            m = re.search(r"behind (\d+)", ligne)
            p["en_retard"] = int(m[1]) if m else 0
        p["changements"] = len([l for l in tete[1:] if l.strip()])
        try:
            quand, _, msg = _git(d, "log", "-1", "--format=%ct%x09%s").strip().partition("\t")
            p["dernier_commit"], p["dernier_message"] = int(quand), msg[:120]
        except (RuntimeError, ValueError):
            pass
        try:
            p["url"] = _git(d, "remote", "get-url", "origin").strip()
            p["github"] = depot_github(p["url"])
        except RuntimeError:
            pass
    except (FileNotFoundError, RuntimeError, subprocess.TimeoutExpired) as e:
        p["erreur"] = str(e)[:200]
    jours = (time.time() - p["dernier_commit"]) / 86400 if p["dernier_commit"] else None
    p["etat"] = ("modifs" if p["changements"] else "a_pousser" if p["en_avance"] else
                 "sommeil" if jours is not None and jours > SOMMEIL_JOURS else "propre")
    return p


def lister(rafraichir: bool = False, ttl: int = 60) -> list[dict]:
    with _verrou:
        if not rafraichir and _cache["projets"] and time.time() - _cache["quand"] < ttl:
            return _cache["projets"]
    r = reglages()
    dossiers = trouver(r["racines"])
    masques, derniers = set(r["masques"]), r["derniers_agents"]
    with ThreadPoolExecutor(6) as pool:
        projets = list(pool.map(lambda d: decrire(d, masques, derniers), dossiers))
    projets.sort(key=lambda p: -(p["dernier_commit"] or 0))
    with _verrou:
        _cache.update(quand=time.time(), projets=projets)
    return projets


def projet_valide(chemin: str) -> Path | None:
    """Un chemin n'est accepté que s'il fait partie des projets trouvés (jamais un dossier quelconque)."""
    for p in lister():
        if p["chemin"] == chemin:
            return Path(chemin)
    return None


# ------------------------------------------------------------------ GitHub (gh déjà connecté)
def github(rafraichir: bool = False) -> dict:
    if not rafraichir and _cache["github"] is not None and time.time() - _cache["github_quand"] < 600:
        return _cache["github"]
    exe = shutil.which("gh")
    if not exe:
        return {"ok": False, "message": t("GitHub CLI (gh) introuvable : installe-le pour voir aussi tes dépôts GitHub."),
                "depots": []}
    try:
        r = subprocess.run([exe, "repo", "list", "--limit", "300", "--json",
                            "nameWithOwner,description,url,isPrivate,pushedAt,isArchived"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=40,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {"ok": False, "message": t("GitHub ne répond pas."), "depots": []}
    if r.returncode != 0:
        msg = r.stderr.strip()[:200]
        if "auth" in msg.lower() or "login" in msg.lower():
            msg = t("gh n'est pas connecté : lance « gh auth login » dans PowerShell.")
        return {"ok": False, "message": msg, "depots": []}
    try:
        depots = json.loads(r.stdout or "[]")
    except json.JSONDecodeError:
        depots = []
    sortie = {"ok": True, "message": "", "depots": [
        {"depot": d["nameWithOwner"].lower(), "nom": d["nameWithOwner"].split("/")[-1], "description": d.get("description") or "",
         "url": d.get("url") or "", "prive": bool(d.get("isPrivate")), "pousse_le": d.get("pushedAt") or "",
         "archive": bool(d.get("isArchived"))} for d in depots if isinstance(d, dict) and d.get("nameWithOwner")]}
    _cache.update(github=sortie, github_quand=time.time())
    return sortie


def absents_du_pc(locaux: list[dict], gh: dict) -> list[dict]:
    connus = {p["github"] for p in locaux if p.get("github")}
    return [d for d in gh.get("depots", []) if d["depot"] not in connus]


def cloner(depot: str, racine: str | None = None) -> Path:
    """Clone un dépôt GitHub de l'usager dans le premier dossier surveillé (jamais par-dessus un dossier existant)."""
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", depot or ""):
        raise ValueError(t("Dépôt invalide."))
    connus = {d["depot"] for d in github().get("depots", [])}
    if depot.lower() not in connus:
        raise ValueError(t("Ce dépôt n'est pas dans ta liste GitHub."))
    r = reglages()
    base = Path(racine or (r["racines"][0] if r["racines"] else Path.home() / "Documents"))
    dest = base / depot.split("/")[-1]
    if dest.exists():
        raise FileExistsError(t("Un dossier « {0} » existe déjà dans {1}.", dest.name, base))
    exe = shutil.which("gh")
    if not exe:
        raise FileNotFoundError(t("GitHub CLI (gh) introuvable."))
    res = subprocess.run([exe, "repo", "clone", depot, str(dest)], capture_output=True, text=True, encoding="utf-8",
                         errors="replace", timeout=600, stdin=subprocess.DEVNULL)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip()[:300] or t("Le clonage a échoué."))
    _cache["quand"] = 0.0
    return dest


def verifier_github(d: Path) -> dict:
    """Sur clic : met à jour ce que le projet sait de GitHub (git fetch), puis relit son état."""
    _git(d, "fetch", "--quiet", "--prune", delai=60)
    r = reglages()
    p = decrire(d, set(r["masques"]), r["derniers_agents"])
    with _verrou:
        _cache["projets"] = [p if x["chemin"] == p["chemin"] else x for x in _cache["projets"]]
    return p


def consigne_depart(p: dict, agent_id: str) -> str:
    """Première phrase pour l'agent : la commande de début de session de la méthode, si le projet l'a."""
    if agent_id == "claude" and p.get("debut_claude"):
        return "/debut-session"
    if agent_id == "codex" and p.get("debut_codex"):
        return "$debut-session"
    return ""


def ouvrir_vscode(d: Path) -> None:
    exe = shutil.which("code")
    if not exe:
        raise FileNotFoundError(t("VS Code (commande « code ») introuvable sur cet ordinateur."))
    subprocess.Popen([exe, str(d)], stdin=subprocess.DEVNULL)


def vscode_present() -> bool:
    return shutil.which("code") is not None
