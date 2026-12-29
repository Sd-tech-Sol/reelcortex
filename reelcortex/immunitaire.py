"""Système immunitaire : analyse STATIQUE d'un composant externe avant toute adoption.

Cibles : dépôt GitHub, paquet PyPI, paquet npm (autres liens : notés, non analysés).
Règles d'or :
- rien n'est jamais exécuté, importé ni installé ; l'archive d'un dépôt est lue en mémoire ;
- le contenu analysé est une DONNÉE : un README qui dit « c'est sûr » ne change rien ;
- le verdict (Sain / Douteux / Rejeté / Impossible à vérifier) n'est pas une garantie :
  c'est un filtre, la décision finale revient toujours à l'usager.
"""
from __future__ import annotations

import difflib
import io
import json
import re
import urllib.error
import urllib.request
import zipfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Callable
from .langue import marquer as _t, t as tl

AGENT = "reelcortex-immunitaire (analyse statique)"
TAILLE_MAX_ARCHIVE = 30 * 1024 * 1024
TAILLE_MAX_FICHIER = 1024 * 1024
TAILLE_MAX_DECOMPRESSEE = 200 * 1024 * 1024
FICHIERS_MAX = 6000
EXT_TEXTE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".sh", ".bash", ".ps1", ".psm1", ".bat",
             ".cmd", ".rb", ".go", ".rs", ".php", ".pl", ".json", ".toml", ".cfg", ".ini", ".yml", ".yaml",
             ".md", ".txt", ".html", ".vbs", ".lua", ".pth"}
EXT_BINAIRES = {".exe", ".dll", ".so", ".dylib", ".scr", ".msi", ".bin", ".com", ".jar"}

# Paquets très connus : un nom presque identique est un signe classique de typosquattage.
POPULAIRES_PYPI = ["requests", "numpy", "pandas", "flask", "django", "fastapi", "pillow", "urllib3", "boto3",
                   "setuptools", "pyyaml", "cryptography", "openai", "anthropic", "torch", "tensorflow",
                   "scikit-learn", "matplotlib", "beautifulsoup4", "selenium", "yt-dlp", "faster-whisper",
                   "transformers", "langchain", "uvicorn", "pydantic", "httpx", "aiohttp", "colorama", "rich"]
POPULAIRES_NPM = ["react", "vue", "express", "lodash", "axios", "three", "d3", "next", "vite", "webpack",
                  "typescript", "chalk", "commander", "dotenv", "moment", "jquery", "tailwindcss", "electron",
                  "socket.io", "marked", "dompurify", "3d-force-graph", "esbuild", "prettier", "eslint"]


@dataclass
class Signal:
    gravite: str  # critique | eleve | moyen | info
    quoi: str
    ou: str = ""


@dataclass
class Rapport:
    cible: str
    genre: str  # github | pypi | npm | lien
    verdict: str = "Impossible à vérifier"
    resume: str = ""
    infos: dict = field(default_factory=dict)
    signaux: list[Signal] = field(default_factory=list)
    date: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def vers_dict(self) -> dict:
        d = asdict(self)
        d["signaux"] = [asdict(s) for s in self.signaux]
        return d


# --------------------------------------------------------------------- accès réseau (remplaçables en test)
def _get(url: str, limite: int, accept: str = "application/json") -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": accept})
    with urllib.request.urlopen(req, timeout=30) as r:
        donnees = r.read(limite + 1)
    if len(donnees) > limite:
        raise ValueError(tl("réponse trop volumineuse (> {0} Mo)", limite // (1024 * 1024)))
    return donnees


def get_json(url: str) -> dict:
    # 40 Mo : la fiche PyPI d'un paquet populaire dépasse vite 5 Mo (rapidfuzz : 9 Mo, toutes ses versions et roues);
    # à 5 Mo, un paquet sain et connu sortait « Impossible à vérifier ».
    return json.loads(_get(url, 40 * 1024 * 1024))


def get_octets(url: str) -> bytes:
    # « */* » : l'API GitHub refuse « application/octet-stream » pour les archives (erreur 415)
    # et répond par une redirection vers codeload.github.com, suivie automatiquement.
    return _get(url, TAILLE_MAX_ARCHIVE, accept="*/*")


# --------------------------------------------------------------------- motifs suspects dans le code
MOTIFS: list[tuple[str, str, re.Pattern]] = [
    ("critique", _t("Envoi vers un webhook Discord (exfiltration classique)"), re.compile(r"discord(?:app)?\.com/api/webhooks", re.I)),
    ("critique", _t("Envoi vers un bot Telegram (exfiltration classique)"), re.compile(r"api\.telegram\.org/bot", re.I)),
    ("critique", _t("Lecture des mots de passe ou cookies du navigateur"), re.compile(r"Login Data|Local State['\"]|\\Cookies\b|cookies\.sqlite|logins\.json|key4\.db", re.I)),
    ("critique", _t("Accès aux portefeuilles de cryptomonnaie"), re.compile(r"wallet\.dat|Exodus\\|Electrum\\|MetaMask|Phantom\\", re.I)),
    ("eleve", _t("Accès aux clés SSH ou aux identifiants système"), re.compile(r"\.ssh[/\\]id_|id_rsa\b|\.aws[/\\]credentials|\.git-credentials|keychain", re.I)),
    ("eleve", _t("Code caché exécuté après décodage"), re.compile(r"(exec|eval)\s*\(\s*(base64|codecs|zlib|marshal|bytes\.fromhex|atob|Buffer\.from)", re.I)),
    ("eleve", _t("PowerShell encodé ou téléchargement exécuté"), re.compile(r"powershell[^\n]{0,40}-(e|enc|encodedcommand)\b|Invoke-Expression|\biex\s*\(|DownloadString\(|curl[^\n|]{0,120}\|\s*(ba)?sh\b|wget[^\n|]{0,120}\|\s*(ba)?sh\b", re.I)),
    ("moyen", _t("Exécution dynamique de code (eval/exec/Function)"), re.compile(r"\beval\s*\(|\bexec\s*\(|new Function\s*\(", re.I)),
    ("moyen", _t("Lancement de commandes système"), re.compile(r"os\.system\(|subprocess\.(Popen|call|run)\(|child_process|ShellExecute|Runtime\.getRuntime", re.I)),
    ("moyen", _t("Modification du démarrage automatique de Windows"), re.compile(r"CurrentVersion\\Run|Startup\\|schtasks\s*/create", re.I)),
]
LIGNE_BASE64 = re.compile(r"[A-Za-z0-9+/=]{1200,}")


def _ext(nom: str) -> str:
    m = re.search(r"(\.[A-Za-z0-9]+)$", nom)
    return m.group(1).lower() if m else ""


def scanner_archive(octets: bytes) -> tuple[list[Signal], dict]:
    """Analyse une archive ZIP en mémoire. Ne l'extrait jamais sur le disque."""
    signaux: list[Signal] = []
    stats = {"fichiers": 0, "analyses": 0, "non_lus": 0}
    try:
        z = zipfile.ZipFile(io.BytesIO(octets))
    except zipfile.BadZipFile:
        return [Signal("moyen", tl("Archive illisible"))], stats
    infos = z.infolist()
    stats["fichiers"] = len(infos)
    if sum(i.file_size for i in infos) > TAILLE_MAX_DECOMPRESSEE:
        signaux.append(Signal("eleve", tl("Archive anormalement grosse une fois décompressée (bombe d'archive ?)")))
        return signaux, stats
    vus: dict[str, int] = {}
    for info in infos[:FICHIERS_MAX]:
        if info.is_dir():
            continue
        nom = info.filename.split("/", 1)[-1] or info.filename
        ext = _ext(nom)
        if ext in EXT_BINAIRES:
            signaux.append(Signal("eleve", tl("Programme binaire inclus dans le dépôt"), nom))
            continue
        base = nom.rsplit("/", 1)[-1]
        if ext not in EXT_TEXTE and base not in {"Makefile", "Dockerfile", "setup.py", "package.json"}:
            continue
        if info.file_size > TAILLE_MAX_FICHIER:
            stats["non_lus"] += 1
            continue
        texte = z.read(info).decode("utf-8", errors="replace")
        stats["analyses"] += 1
        if base == "package.json":
            try:
                scripts = json.loads(texte).get("scripts", {}) or {}
            except (json.JSONDecodeError, AttributeError):
                scripts = {}
            for crochet in ("preinstall", "install", "postinstall", "prepare"):
                if crochet in scripts:
                    signaux.append(Signal("eleve" if crochet != "prepare" else "info",
                                          tl("Script npm « {0} » exécuté à l'installation : {1}", crochet, str(scripts[crochet])[:120]), nom))
        if base == "setup.py" and re.search(r"cmdclass\s*=", texte):
            signaux.append(Signal("eleve", tl("setup.py remplace des commandes d'installation (code lancé à l'installation)"), nom))
        if ext == ".pth" and re.search(r"^\s*import\s", texte, re.M):
            signaux.append(Signal("critique", tl("Fichier .pth qui s'exécute à chaque démarrage de Python"), nom))
        if LIGNE_BASE64.search(texte):
            signaux.append(Signal("moyen", tl("Très long bloc encodé (code ou données cachés ?)"), nom))
        for gravite, quoi, motif in MOTIFS:
            if ext in {".md", ".txt", ".html"} and gravite in {"moyen"}:
                continue  # la documentation parle souvent d'eval/subprocess sans danger
            if motif.search(texte):
                cle = f"{quoi}|{gravite}"
                vus[cle] = vus.get(cle, 0) + 1
                if vus[cle] <= 3:
                    signaux.append(Signal(gravite, tl(quoi), nom))
    if len(infos) > FICHIERS_MAX:
        stats["non_lus"] += len(infos) - FICHIERS_MAX
        signaux.append(Signal("info", tl("Dépôt très gros : seuls les {0} premiers fichiers ont été lus", FICHIERS_MAX)))
    return signaux, stats


# --------------------------------------------------------------------- cibles
def _age_jours(iso: str | None) -> int | None:
    if not iso:
        return None
    try:
        d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - d).days


def _proche_de(nom: str, populaires: list[str]) -> str | None:
    n = nom.lower()
    if n in populaires:
        return None
    for p in populaires:
        if difflib.SequenceMatcher(None, n, p).ratio() >= 0.85:
            return p
    return None


def analyser_github(proprio: str, depot: str, get_json=get_json, get_octets=get_octets) -> Rapport:
    r = Rapport(cible=f"https://github.com/{proprio}/{depot}", genre="github")
    meta = get_json(f"https://api.github.com/repos/{proprio}/{depot}")
    r.infos = {
        "etoiles": meta.get("stargazers_count"), "fourches": meta.get("forks_count"),
        "cree": meta.get("created_at"), "derniere_activite": meta.get("pushed_at"),
        "licence": (meta.get("license") or {}).get("spdx_id"), "archive": meta.get("archived"),
        "proprietaire": (meta.get("owner") or {}).get("login"), "description": (meta.get("description") or "")[:300],
    }
    age = _age_jours(meta.get("created_at"))
    if age is not None and age < 30:
        r.signaux.append(Signal("moyen", tl("Dépôt très récent ({0} jours)", age)))
    if (meta.get("stargazers_count") or 0) < 20:
        r.signaux.append(Signal("moyen", tl("Peu connu ({0} étoiles)", meta.get('stargazers_count') or 0)))
    if meta.get("archived"):
        r.signaux.append(Signal("moyen", tl("Dépôt archivé (plus maintenu)")))
    inactif = _age_jours(meta.get("pushed_at"))
    if inactif is not None and inactif > 730:
        r.signaux.append(Signal("info", tl("Aucune activité depuis {0} ans", inactif // 365)))
    if not r.infos["licence"]:
        r.signaux.append(Signal("info", tl("Aucune licence déclarée (réutilisation juridiquement floue)")))
    signaux, stats = scanner_archive(get_octets(f"https://api.github.com/repos/{proprio}/{depot}/zipball"))
    r.signaux += signaux
    r.infos.update(stats)
    return r


def analyser_pypi(nom: str, get_json=get_json, get_octets=get_octets) -> Rapport:
    r = Rapport(cible=f"https://pypi.org/project/{nom}/", genre="pypi")
    proche = _proche_de(nom, POPULAIRES_PYPI)
    if proche:
        r.signaux.append(Signal("eleve", tl("Nom presque identique au paquet connu « {0} » (typosquattage ?)", proche)))
    meta = get_json(f"https://pypi.org/pypi/{nom}/json")
    info = meta.get("info", {})
    versions = meta.get("releases", {}) or {}
    dates = sorted(f.get("upload_time_iso_8601", "") for v in versions.values() for f in v if f.get("upload_time_iso_8601"))
    r.infos = {"version": info.get("version"), "auteur": info.get("author") or info.get("maintainer"),
               "licence": info.get("license") and str(info.get("license"))[:60], "versions": len(versions),
               "premiere_publication": dates[0] if dates else None, "site": info.get("home_page") or info.get("project_url")}
    age = _age_jours(dates[0] if dates else None)
    if age is not None and age < 30:
        r.signaux.append(Signal("moyen", tl("Paquet publié pour la première fois il y a {0} jours", age)))
    if len(versions) <= 1:
        r.signaux.append(Signal("info", tl("Une seule version publiée")))
    return r


def analyser_npm(nom: str, get_json=get_json, get_octets=get_octets) -> Rapport:
    r = Rapport(cible=f"https://www.npmjs.com/package/{nom}", genre="npm")
    proche = _proche_de(nom, POPULAIRES_NPM)
    if proche:
        r.signaux.append(Signal("eleve", tl("Nom presque identique au paquet connu « {0} » (typosquattage ?)", proche)))
    meta = get_json(f"https://registry.npmjs.org/{nom}")
    derniere = (meta.get("dist-tags") or {}).get("latest")
    v = (meta.get("versions") or {}).get(derniere, {})
    r.infos = {"version": derniere, "licence": v.get("license"), "versions": len(meta.get("versions") or {}),
               "cree": (meta.get("time") or {}).get("created"), "mainteneurs": len(meta.get("maintainers") or [])}
    for crochet in ("preinstall", "install", "postinstall"):
        if crochet in (v.get("scripts") or {}):
            r.signaux.append(Signal("eleve", tl("Script « {0} » exécuté à l'installation : {1}", crochet, str(v['scripts'][crochet])[:120])))
    age = _age_jours(r.infos["cree"])
    if age is not None and age < 30:
        r.signaux.append(Signal("moyen", tl("Paquet créé il y a {0} jours", age)))
    return r


def identifier(lien: str) -> tuple[str, tuple]:
    lien = lien.strip()
    m = re.match(r"^(?:https?://)?(?:www\.)?github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:[/#?].*)?$", lien, re.I)
    if m:
        return "github", (m.group(1), m.group(2))
    m = re.match(r"^(?:https?://)?pypi\.org/project/([\w.-]+)", lien, re.I) or re.match(r"^pip:\s*([\w.-]+)$", lien, re.I)
    if m:
        return "pypi", (m.group(1),)
    m = re.match(r"^(?:https?://)?(?:www\.)?npmjs\.com/package/((?:@[\w.-]+/)?[\w.-]+)", lien, re.I) or re.match(r"^npm:\s*((?:@[\w.-]+/)?[\w.-]+)$", lien, re.I)
    if m:
        return "npm", (m.group(1),)
    return "lien", (lien,)


NOMS_VERDICTS = {"Sain": _t("Aucun problème détecté"), "Douteux": _t("À vérifier"), "Rejeté": _t("Bloqué"),
                 "Impossible à vérifier": _t("Impossible à vérifier"), "Non analysé": _t("Non analysé"),
                 "Aucun composant externe": _t("Aucun composant externe")}


NOMS_GRAVITES = {"critique": _t("critique"), "eleve": _t("élevé"), "moyen": _t("moyen"), "info": _t("info")}


def nom_gravite(g: str) -> str:
    return tl(NOMS_GRAVITES[g]) if g in NOMS_GRAVITES else g


def nom_verdict(v: str) -> str:
    """Le verdict reste un code français dans les fichiers; on l'affiche dans la langue de l'usager."""
    return tl(NOMS_VERDICTS[v]) if v in NOMS_VERDICTS else v


def verdict(signaux: list[Signal]) -> tuple[str, str]:
    g = [s.gravite for s in signaux]
    if "critique" in g:
        return "Rejeté", tl("Comportement typique d'un logiciel malveillant détecté. Ne pas utiliser.")
    if g.count("eleve") >= 1 or g.count("moyen") >= 3:
        return "Douteux", tl("Plusieurs points à vérifier avant toute utilisation.")
    return "Sain", tl("Aucun signe inquiétant trouvé par l'analyse statique (ce n'est pas une garantie).")


def analyser(lien: str, get_json=get_json, get_octets=get_octets) -> Rapport:
    genre, args = identifier(lien)
    try:
        if genre == "github":
            r = analyser_github(*args, get_json=get_json, get_octets=get_octets)
        elif genre == "pypi":
            r = analyser_pypi(*args, get_json=get_json, get_octets=get_octets)
        elif genre == "npm":
            r = analyser_npm(*args, get_json=get_json, get_octets=get_octets)
        else:
            return Rapport(cible=lien, genre="lien", verdict="Non analysé",
                           resume=tl("Lien ordinaire : seul un dépôt GitHub ou un paquet PyPI/npm peut être analysé."))
    except urllib.error.HTTPError as e:
        if e.code != 404:
            return Rapport(cible=lien, genre=genre, verdict="Impossible à vérifier",
                           resume=tl("Analyse impossible : {0}. Ne pas utiliser sans vérification.", e))
        r = Rapport(cible=lien, genre=genre)
        r.signaux.append(Signal("eleve", tl("Dépôt introuvable ou privé (invisible pour une analyse anonyme)") if genre == "github"
                                else tl("Introuvable sur le registre : nom inventé, mal écrit ou retiré")))
        proche = _proche_de(args[-1], POPULAIRES_PYPI if genre == "pypi" else POPULAIRES_NPM) if genre in ("pypi", "npm") else None
        if proche:
            r.signaux.append(Signal("eleve", tl("Nom presque identique au paquet connu « {0} » (typosquattage ?)", proche)))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, json.JSONDecodeError) as e:
        return Rapport(cible=lien, genre=genre, verdict="Impossible à vérifier",
                       resume=tl("Analyse impossible : {0}. Ne pas utiliser sans vérification.", e))
    r.verdict, r.resume = verdict(r.signaux)
    r.infos["couverture"] = couverture(r)
    if r.verdict == "Sain" and r.infos["couverture"] != "complete":
        r.resume = tl("Aucun signe inquiétant dans ce qui a pu être lu, mais l'analyse est limitée ({0}) : "
                      "vérifie toi-même avant de l'utiliser.", tl(NOMS_COUVERTURE[r.infos["couverture"]]))
    return r


NOMS_COUVERTURE = {"complete": _t("tout le code lu"), "partielle": _t("une partie des fichiers n'a pas été lue"),
                   "metadonnees": _t("informations publiées seulement, code du paquet non lu")}


def couverture(r: Rapport) -> str:
    """Ce que l'analyse a réellement lu : à distinguer du verdict."""
    if r.genre in ("pypi", "npm"):
        return "metadonnees"
    if r.genre == "github":
        return "partielle" if r.infos.get("non_lus") else "complete"
    return "metadonnees"


def en_markdown(rapports: list[Rapport]) -> str:
    lignes = [tl("# Rapport du contrôle de sécurité"), "",
              tl("Analyse statique : rien n'a été exécuté ni installé. Ce rapport aide à décider, il ne garantit rien."), ""]
    for r in rapports:
        lignes += [f"## {nom_verdict(r.verdict)} — {r.cible}", "", r.resume, ""]
        for k, v in r.infos.items():
            if v not in (None, ""):
                lignes.append(f"- {k} : {v}")
        if r.signaux:
            lignes += ["", tl("Signaux :")]
            lignes += [f"- [{nom_gravite(s.gravite)}] {s.quoi}" + (f" (`{s.ou}`)" if s.ou else "") for s in r.signaux]
        lignes.append("")
    return "\n".join(lignes)
