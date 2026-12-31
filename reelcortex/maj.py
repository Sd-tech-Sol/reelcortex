"""Mises à jour de reelcortex : version locale, dernière version publiée, commande qui met à jour.

- La vérification lit seulement la dernière « release » du dépôt public (API GitHub), au plus une fois par jour
  (réponse gardée 24 h dans le cache de l'usager), en 5 secondes au plus. Aucune télémétrie : rien n'est envoyé
  à part la requête elle-même. Réglage `general.verifier_mises_a_jour` (vrai par défaut) pour l'éteindre.
- La mise à jour lance la bonne commande selon la façon dont reelcortex a été installé (uv, pipx, pip dans un
  environnement virtuel, copie git). Une copie git n'avance que par « git pull --ff-only », et seulement si elle est
  propre et suit une branche distante (TASK-107) : rien de local n'est jamais écrasé ni fusionné. Un dossier source
  sans git n'est jamais modifié : on donne la marche à suivre.
- Une mise à jour ne touche jamais au cerveau ni aux réglages : elle remplace seulement le programme.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .langue import t

# Dépôt public (facile à changer au moment de la publication, TASK-031)
DEPOT = "Sd-tech-Sol/reelcortex"
URL_DEPOT = f"https://github.com/{DEPOT}"
URL_API = f"https://api.github.com/repos/{DEPOT}/releases/latest"
ETIQUETTE_SURE = re.compile(r"v?\d{1,4}(\.\d{1,4}){1,3}([-+.][0-9A-Za-z.]{1,20})?")
NOM_PAQUET = "reelcortex"
DELAI = 5.0
DUREE_CACHE = 24 * 3600
DUREE_CACHE_ERREUR = 3600     # hors ligne : on réessaie au plus une fois l'heure
FICHIER_CACHE = "derniere_version.json"
MODES_AUTO = ("uv", "pipx", "pip")          # installations que le programme remplace lui-même (aussi le labo)
MODES_MAJ = (*MODES_AUTO, "git")             # + copie git qui avance seule (TASK-107); le labo garde son propre chemin git
DELAI_GIT = 15


# ---------- versions
def cle_version(v: str | None) -> tuple:
    """« v0.10.2 » → (0, 10, 2, 1, 0); une préversion (rc, a, b, dev) passe avant la version finale."""
    s = str(v or "").strip().lstrip("vV")
    principal, _, suite = s.partition("-")
    nombres: list[int] = []
    pre = ""
    for morceau in principal.split("."):
        m = re.match(r"(\d*)(.*)", morceau)
        if m.group(1):
            nombres.append(int(m.group(1)))
        if m.group(2) or not m.group(1):
            pre = m.group(2) or morceau
            break
    pre = pre or suite
    while len(nombres) < 3:
        nombres.append(0)
    num_pre = int(re.sub(r"\D", "", pre) or 0) if pre else 0
    return (*nombres[:3], 0 if pre else 1, num_pre)


def plus_recente(a: str | None, b: str | None) -> bool:
    """Vrai si a est une version plus récente que b."""
    if not a:
        return False
    return cle_version(a) > cle_version(b)


# ---------- ce qu'on installe : le fichier publié de la version, avec son empreinte (TASK-135)
_ROUES: dict[str, dict] = {}  # étiquette → {"url", "sha256"}, tel que donné par la page des versions


def _roue_publiee(tag: str, pieces) -> dict | None:
    nom = f"{NOM_PAQUET}-{tag.lstrip('vV')}-py3-none-any.whl"
    for p in pieces if isinstance(pieces, list) else []:
        if isinstance(p, dict) and p.get("name") == nom:
            sha = str(p.get("digest") or "").removeprefix("sha256:").lower()
            url = f"{URL_DEPOT}/releases/download/{tag}/{nom}"
            if re.fullmatch(r"[0-9a-f]{64}", sha) and p.get("browser_download_url") in (None, url):
                return {"url": url, "sha256": sha}
    return None


def _retenir_roue(res: dict) -> None:
    if res.get("tag") and isinstance(res.get("roue"), dict):
        _ROUES[res["tag"]] = res["roue"]


def telecharger_roue(tag: str, dossier: Path | None = None, ouvrir=urllib.request.urlopen) -> Path:
    """Le fichier de la version, sur cet ordinateur, dont l'empreinte a été vérifiée. (uv ne vérifie pas celle d'une
    adresse, essayé le 2026-12-30 : on la vérifie nous-mêmes, puis on installe ce fichier-là.)"""
    roue = _ROUES.get(tag)
    if not roue:
        raise ValueError(t("la version à installer n’a pas pu être identifiée"))
    if dossier is None:
        from .config import dossier_cache_utilisateur
        dossier = dossier_cache_utilisateur() / "maj"
    dossier.mkdir(parents=True, exist_ok=True)
    cible = dossier / roue["url"].rsplit("/", 1)[-1]
    if cible.is_file() and hashlib.sha256(cible.read_bytes()).hexdigest() == roue["sha256"]:
        return cible
    with ouvrir(urllib.request.Request(roue["url"], headers={"User-Agent": f"reelcortex/{__version__}"}), timeout=60) as r:
        donnees = r.read(200_000_001)
    if hashlib.sha256(donnees).hexdigest() != roue["sha256"]:
        raise ValueError(t("le fichier reçu n’est pas celui attendu; rien n’a été gardé"))
    for vieux in dossier.glob(f"{NOM_PAQUET}-*.whl"):
        vieux.unlink(missing_ok=True)
    partiel = cible.with_suffix(".part")
    partiel.write_bytes(donnees)
    os.replace(partiel, cible)
    return cible


# ---------- dernière version publiée
def _cache(dossier: Path | None) -> Path:
    if dossier is None:
        from .config import dossier_cache_utilisateur
        dossier = dossier_cache_utilisateur()
    return dossier / FICHIER_CACHE


def _lire_url(url: str, delai: float) -> dict:
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"reelcortex/{__version__}",  # rien sur l'usager
    })
    with urllib.request.urlopen(req, timeout=delai) as r:  # noqa: S310 (adresse fixe, https)
        return json.loads(r.read(1_000_000).decode("utf-8"))


def derniere_version(forcer: bool = False, cache: Path | None = None, lire=None,
                     maintenant: float | None = None) -> dict:
    """{"version", "url", "publiee", "notes", "erreur", "verifie": horodatage, "source": cache|reseau}."""
    f = _cache(cache)
    maintenant = time.time() if maintenant is None else maintenant
    ancien: dict = {}
    try:
        ancien = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        ancien = {}
    if not forcer and ancien:
        age = maintenant - float(ancien.get("verifie", 0) or 0)
        if 0 <= age < (DUREE_CACHE_ERREUR if ancien.get("erreur") else DUREE_CACHE):
            _retenir_roue(ancien)
            return {**ancien, "source": "cache"}
    lire = lire or _lire_url
    res = {"version": None, "url": f"{URL_DEPOT}/releases", "publiee": None, "notes": "", "erreur": None,
           "verifie": maintenant}
    try:
        d = lire(URL_API, DELAI)
        tag = str(d.get("tag_name") or "").strip()
        if not ETIQUETTE_SURE.fullmatch(tag):  # l'étiquette finit dans une commande : forme stricte seulement
            tag = ""
        if not tag:
            raise ValueError(t("réponse sans numéro de version"))
        res.update(version=tag.lstrip("vV"), tag=tag, url=str(d.get("html_url") or res["url"]),
                   publiee=d.get("published_at"), notes=str(d.get("body") or "")[:2000], roue=_roue_publiee(tag, d.get("assets")))
    except urllib.error.HTTPError as e:
        res["erreur"] = (t("aucune version publiée pour l’instant") if e.code == 404
                         else t("le serveur de versions a répondu {0}", e.code))
    except Exception as e:  # noqa: BLE001 - hors ligne, délai, réponse illisible : jamais bloquant
        res["erreur"] = t("vérification impossible ({0})", e.__class__.__name__)
    if res["erreur"] and ancien.get("version"):
        # on garde ce qu'on savait déjà, mais on note l'erreur (et on réessaiera plus tard)
        res.update({k: ancien.get(k) for k in ("version", "tag", "url", "publiee", "notes", "roue")})
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    _retenir_roue(res)
    return {**res, "source": "reseau"}


# ---------- façon dont reelcortex est installé
def _direct_url() -> dict:
    try:
        from importlib.metadata import distribution
        txt = distribution(NOM_PAQUET).read_text("direct_url.json")
        return json.loads(txt) if txt else {}
    except Exception:  # noqa: BLE001
        return {}


def _trouver(nom: str) -> str | None:
    exe = shutil.which(nom)
    if exe:
        return exe
    suffixe = ".exe" if sys.platform == "win32" else ""
    for d in (Path.home() / ".local" / "bin", Path.home() / ".cargo" / "bin", Path(sys.prefix) / "bin",
              Path(sys.prefix) / "Scripts"):
        f = d / f"{nom}{suffixe}"
        if f.is_file():
            return str(f)
    return None


def source_de_version(tag: str | None) -> str | None:
    """Le fichier publié d'une version, avec son empreinte; None si la version n'est pas identifiée (jamais « la dernière
    du dépôt », dont personne ne peut dire ce qu'elle contient)."""
    roue = _ROUES.get(tag or "")
    return f"{NOM_PAQUET} @ {roue['url']}#sha256={roue['sha256']}" if roue else None


def archive_de_version(tag: str) -> str:
    """Les sources d'une version précise (labo)."""
    if not ETIQUETTE_SURE.fullmatch(tag or ""):
        raise ValueError(t("la version à installer n’a pas pu être identifiée"))
    return f"{URL_DEPOT}/archive/refs/tags/{tag}.zip"


def mode_installation(prefixe: Path | None = None, paquet: Path | None = None, direct: dict | None = None,
                      base_prefixe: Path | None = None) -> str:
    """git | source | uv | pipx | pip | systeme."""
    paquet = paquet or Path(__file__).resolve().parent
    prefixe = Path(prefixe or sys.prefix)
    base_prefixe = Path(base_prefixe or sys.base_prefix)
    direct = _direct_url() if direct is None else direct
    racine = paquet.parent
    editable = bool((direct.get("dir_info") or {}).get("editable"))
    hors_site = "site-packages" not in paquet.parts and "dist-packages" not in paquet.parts
    if editable or (hors_site and (racine / "pyproject.toml").is_file()):
        return "git" if (racine / ".git").exists() else "source"
    if (prefixe / "uv-receipt.toml").is_file():
        return "uv"
    if (prefixe / "pipx_metadata.json").is_file() or "pipx" in [p.lower() for p in prefixe.parts]:
        return "pipx"
    if prefixe != base_prefixe:
        return "pip"
    return "systeme"


def commande_roue(mode: str, roue: str, autres: list[str] = ()) -> list[str] | None:
    """Installe une roue du labo (TASK-034, DEC-031) dans l'environnement EN SERVICE : hors ligne, sans dépendances,
    sans construction. Rien n'est téléchargé ni résolu sur l'ordinateur. `autres` : roues des dépendances ajoutées,
    préparées et vérifiées au labo (DEC-032), installées dans la même commande."""
    if mode == "uv":
        uv = _trouver("uv")
        return [uv, "pip", "install", "--python", sys.executable, "--no-deps", "--reinstall", "--no-index",
                "--only-binary", ":all:", roue, *autres] if uv else None
    if mode in ("pipx", "pip"):
        return [sys.executable, "-m", "pip", "install", "--no-deps", "--force-reinstall", "--no-index",
                "--only-binary", ":all:", "--disable-pip-version-check", roue, *autres]
    return None


def commande_maj(mode: str, tag: str | None = None, source: str | None = None) -> list[str] | None:
    """La commande qui installe la version voulue, ou None si on ne doit pas (ou ne peut pas) la lancer."""
    source = source or source_de_version(tag)
    if not source:
        return None
    if mode == "uv":
        uv = _trouver("uv")
        return [uv, "tool", "install", "--force", source] if uv else None
    if mode == "pipx":
        pipx = _trouver("pipx")
        return [pipx, "install", "--force", source] if pipx else None
    if mode == "pip":
        return [sys.executable, "-m", "pip", "install", "--upgrade", source]
    return None


def racine_programme() -> Path:
    return Path(__file__).resolve().parent.parent


def etat_git(racine: Path | None = None, executer=None) -> tuple[bool, str]:
    """La copie git peut-elle avancer toute seule? (vrai, "") ou (faux, raison). Lecture seulement."""
    racine = Path(racine or racine_programme())
    git = _trouver("git")
    if not git:
        return False, t("git est introuvable sur cet ordinateur.")
    executer = executer or subprocess.run

    def lancer(*args):
        try:
            r = executer([git, "-C", str(racine), *args], capture_output=True, text=True, timeout=DELAI_GIT,
                         stdin=subprocess.DEVNULL)
            return r.returncode, (r.stdout or "").strip()
        except Exception:  # noqa: BLE001
            return 1, ""
    if lancer("symbolic-ref", "-q", "HEAD")[0] != 0:
        return False, t("la copie git n’est sur aucune branche.")
    if lancer("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")[0] != 0:
        return False, t("la branche ne suit aucune branche distante.")
    code, sortie = lancer("status", "--porcelain", "--untracked-files=no")
    if code != 0:
        return False, t("l’état de la copie git est illisible.")
    if sortie:
        return False, t("des fichiers ont été modifiés dans la copie git.")
    return True, ""


def etapes_git(racine: Path | None = None, executer=None) -> list[list[str]] | None:
    """Copie git propre : avance seule (jamais de fusion ni d'écrasement), puis réinstalle le programme comme le fait
    CERVEAU.cmd à chaque ouverture."""
    racine = Path(racine or racine_programme())
    pret, _ = etat_git(racine, executer)
    if not pret:
        return None
    return [[_trouver("git"), "-C", str(racine), "pull", "--ff-only"],
            [sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-e", str(racine)]]


def etapes_maj(mode: str, tag: str | None = None, source: str | None = None, executer=None) -> list[list[str]] | None:
    """Les commandes de la mise à jour, dans l'ordre, ou None si on ne doit pas (ou ne peut pas) la lancer."""
    if mode == "git":
        return etapes_git(executer=executer)
    cmd = commande_maj(mode, tag, source)
    return [cmd] if cmd else None


def commande_ytdlp(mode: str) -> list[str]:
    """Met à jour le téléchargeur (yt-dlp) dans l'environnement de reelcortex."""
    if mode == "uv":
        uv = _trouver("uv")
        if uv:
            return [uv, "pip", "install", "--python", sys.executable, "--upgrade", "yt-dlp"]
    if mode == "pipx":
        pipx = _trouver("pipx")
        if pipx:
            return [pipx, "runpip", NOM_PAQUET, "install", "--upgrade", "yt-dlp"]
    return [sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"]


def _texte_commande(cmd: list[str]) -> str:
    return subprocess.list2cmdline(cmd) if sys.platform == "win32" else " ".join(
        a if a and all(c.isalnum() or c in "-_./:=@" for c in a) else f'"{a}"' for a in cmd)


def instructions(mode: str, tag: str | None = None) -> str:
    """Marche à suivre quand le programme ne se met pas à jour lui-même."""
    racine = racine_programme()
    if mode == "git":
        pret, raison = etat_git(racine)
        if pret:
            return t("Copie de travail git ({0}) : « Mettre à jour » récupère la nouvelle version (git pull, sans "
                     "jamais rien fusionner ni écraser), puis relance le cerveau.", str(racine))
        return t("Copie de travail git ({0}) : mise à jour automatique impossible, car {1} Fais « git pull » dans ce "
                 "dossier, puis relance le cerveau.", str(racine), raison)
    if mode == "source":
        return t("Installé depuis un dossier source ({0}) : télécharge la nouvelle version sur {1}, puis relance "
                 "l’installation.", str(racine), f"{URL_DEPOT}/releases")
    if mode in ("uv", "pipx") and not _trouver(mode):
        return t("L’outil {0} est introuvable : installe-le ou relance le script d’installation.", mode)
    if tag and not source_de_version(tag):
        return t("Le fichier de cette version n’a pas pu être identifié. Réessaie plus tard, ou télécharge-le sur {0}.", f"{URL_DEPOT}/releases")
    cmd = commande_maj(mode, tag)
    if mode in ("uv", "pipx") and cmd is None:
        return t("L’outil {0} est introuvable : installe-le ou relance le script d’installation.", mode)
    if mode == "systeme":
        cmd = [Path(sys.executable).name, "-m", "pip", "install", "--user", "--upgrade", source_de_version(tag) or NOM_PAQUET]
        return t("Installé dans le Python du système : lance toi-même {0}", _texte_commande(cmd))
    return t("Commande : {0}", _texte_commande(cmd)) if cmd else ""


# ---------- l'état complet, pour l'interface et la ligne de commande
def etat(verifier: bool = True, forcer: bool = False, cache: Path | None = None, lire=None) -> dict:
    mode = mode_installation()
    d = derniere_version(forcer=forcer, cache=cache, lire=lire) if (verifier or forcer) else {}
    derniere = d.get("version")
    cmds = etapes_maj(mode, d.get("tag")) if plus_recente(derniere, __version__) else (
        None if mode == "git" else etapes_maj(mode, d.get("tag")))
    verifie = d.get("verifie")
    return {
        "version": __version__, "verifier": verifier, "derniere": derniere,
        "nouvelle": plus_recente(derniere, __version__), "url": d.get("url") or f"{URL_DEPOT}/releases",
        "notes": d.get("notes", ""), "erreur": d.get("erreur"),
        "verifie_le": datetime.fromtimestamp(verifie, timezone.utc).isoformat() if verifie else None,
        "mode": mode, "auto": mode in MODES_MAJ and cmds is not None,
        "commande": " && ".join(_texte_commande(c) for c in cmds) if cmds else "",
        "instructions": instructions(mode, d.get("tag")),
        "maj": dict(STATUT),
    }


# ---------- lancer la mise à jour
STATUT: dict = {"etat": "aucune", "message": "", "sortie": ""}
_verrou = threading.Lock()


RELANCABLES = ("ouvrir", "open", "cerveau", "brain")  # l'ouverture du cerveau (tous ses noms), rien d'autre


def _commande_relance() -> list[str] | None:
    """Ce qu'on rouvre après une mise à jour sous Windows : l'appli, ou le cerveau ouvert en ligne de commande.
    Une autre commande ponctuelle (mise à jour, labo…) n'est JAMAIS rejouée."""
    nom = re.split(r"[\\/]", sys.argv[0])[-1].lower() if sys.argv and sys.argv[0] else ""
    nom = re.sub(r"\.(exe|py|pyw|cmd)$", "", nom)
    if nom.startswith(("s2b-app", "reelcortex-app")) or nom == "app":
        return [sys.executable, "-m", "reelcortex.app", *sys.argv[1:]]
    positionnels, sauter = [], False
    for a in sys.argv[1:]:
        if sauter:
            sauter = False
        elif a in ("--cerveau", "--brain", "-c"):
            sauter = True  # sa valeur n'est pas une commande
        elif not a.startswith("-"):
            positionnels.append(a)
    commande = positionnels[0] if positionnels else None
    if commande is None or commande in RELANCABLES:
        return [sys.executable, "-m", NOM_PAQUET, *sys.argv[1:]]
    return None


def ligne_cmd(args: list[str]) -> str:
    """Ligne pour un script .cmd : chaque argument entre guillemets (& | < > ^ restent littéraux), % doublé
    (sinon CMD remplacerait %NOM% par une variable). Un guillemet dans un argument est refusé."""
    if any('"' in a for a in args):
        raise ValueError(t("Guillemet interdit dans un chemin de mise à jour."))
    return " ".join('"' + a.replace("%", "%%") + '"' for a in args)


def _liste_etapes(cmd) -> list[list[str]]:
    """Une commande (liste de mots) ou plusieurs (liste de listes) → liste de commandes."""
    return [cmd] if cmd and isinstance(cmd[0], str) else list(cmd or [])


def script_windows(cmd, pid: int, relance: list[str] | None) -> str:
    """Petit .cmd qui attend la fin du programme (Windows verrouille un .exe en marche), met à jour (une commande ou
    plusieurs, arrêt à la première qui échoue), puis relance."""
    lignes = ["@echo off", "chcp 65001 >nul", "echo reelcortex : mise a jour / update...",
              ":attendre", f'tasklist /FI "PID eq {pid}" 2>nul | find "{pid}" >nul',
              "if not errorlevel 1 (timeout /t 1 /nobreak >nul & goto attendre)"]
    for etape in _liste_etapes(cmd):
        lignes += [ligne_cmd(etape), "if errorlevel 1 goto echec"]
    if relance:
        lignes.append(f'start "" {ligne_cmd(relance)}')
    lignes += ["exit /b 0", ":echec", "echo.", "echo La mise a jour a echoue / The update failed.", "pause", "exit /b 1"]
    return "\r\n".join(lignes) + "\r\n"


def lancer_windows(cmd, relance: list[str] | None, lancer=None) -> Path:
    """Écrit le script, l'ouvre dans sa propre fenêtre; le programme doit ensuite se fermer."""
    f = Path(tempfile.gettempdir()) / f"s2b_maj_{os.getpid()}.cmd"
    f.write_text(script_windows(cmd, os.getpid(), relance), encoding="utf-8")
    if lancer:
        lancer(f)
    else:  # pragma: no cover - Windows seulement
        subprocess.Popen(["cmd", "/c", str(f)], creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
                         close_fds=True)
    return f


def mettre_a_jour(tag: str | None, executer=None, plateforme: str | None = None, relancer: bool = True,
                  fermer=None, source: str | None = None, commande: list[str] | None = None) -> dict:
    """Lance la mise à jour. Sous Windows : dans une fenêtre à part, après la fermeture du programme, qui le
    rouvre ensuite. Ailleurs : dans un fil d'exécution; l'interface suit STATUT."""
    plateforme = plateforme or sys.platform
    mode = mode_installation()
    cmd = [commande] if commande else etapes_maj(mode, tag, source)
    if mode not in MODES_MAJ or cmd is None:
        return {"lance": False, "mode": mode, "instructions": instructions(mode, tag)}
    with _verrou:
        if STATUT["etat"] == "en_cours":
            return {"lance": False, "mode": mode, "message": t("Une mise à jour est déjà en cours.")}
        STATUT.update(etat="en_cours", message=t("Mise à jour en cours…"), sortie="")
    if not commande and not source and mode in MODES_AUTO:  # le fichier d'abord, vérifié, pendant que le programme tourne encore
        try:
            cmd = etapes_maj(mode, tag, str(telecharger_roue(tag)))
        except Exception as e:  # noqa: BLE001 — réseau, empreinte : rien n'est installé, l'application reste ouverte
            STATUT.update(etat="echec", message=t("La mise à jour a échoué : {0}", str(e)[:300]))
            return {"lance": False, "mode": mode, "message": STATUT["message"]}
    if plateforme == "win32":
        relance = _commande_relance() if relancer else None
        lancer_windows(cmd, relance, lancer=executer)
        STATUT.update(etat="relance", message=t("La mise à jour se fait dans une fenêtre à part : le cerveau se ferme, puis se rouvre "
                                                "automatiquement.") if relance else
                      t("La mise à jour se fait dans une fenêtre à part, après la fin de cette commande. Rouvre "
                        "ensuite le cerveau toi-même."))
        if fermer:
            fermer()
        return {"lance": True, "mode": mode, "relance": True, "message": STATUT["message"]}

    def travail():
        try:
            sortie = ""
            for etape in cmd:
                r = (executer or subprocess.run)(etape, capture_output=True, text=True, timeout=1800,
                                                 stdin=subprocess.DEVNULL)
                sortie = (sortie + (r.stdout or "") + (r.stderr or ""))[-4000:]
                if r.returncode != 0:
                    break
            if r.returncode == 0:
                STATUT.update(etat="ok", sortie=sortie, message=t(
                    "Mise à jour installée. Ferme le cerveau et rouvre-le pour utiliser la nouvelle version."))
            else:
                STATUT.update(etat="echec", sortie=sortie, message=t("La mise à jour a échoué (code {0}).", r.returncode))
        except Exception as e:  # noqa: BLE001
            STATUT.update(etat="echec", message=t("La mise à jour a échoué : {0}", f"{e.__class__.__name__}: {e}"[:300]))

    threading.Thread(target=travail, daemon=True, name="s2b-maj").start()
    return {"lance": True, "mode": mode, "relance": False, "message": STATUT["message"],
            "commande": " && ".join(_texte_commande(c) for c in cmd)}
