"""Passerelle vers les cerveaux reliés : déposer dans leur boîte de dépôt, ouvrir un agent IA dans leur dossier.

Seule exception à la lecture seule des lobes, et seulement si l'usager l'autorise pour ce cerveau :
le programme AJOUTE des copies dans la boîte de dépôt choisie. Il n'écrase jamais un fichier (un numéro est
ajouté au nom), ne déplace et ne supprime jamais rien, et refuse les fichiers exécutables. Chaque dépôt est
noté dans le journal du cerveau vidéo (`.s2b/depots.jsonl`). Le traitement reste fait par l'agent de l'usager
(Claude Code, Codex…) selon les règles du cerveau, dans une console visible.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from .ecriture import remplacer
from . import lobes
from .config import Config, dossier_config_utilisateur
from .fiches import sans_accents
from .langue import t as tl

EXT_INTERDITES = {".exe", ".msi", ".bat", ".cmd", ".com", ".scr", ".ps1", ".psm1", ".vbs", ".vbe", ".js", ".jse",
                  ".wsf", ".wsh", ".lnk", ".url", ".reg", ".dll", ".sys", ".jar", ".hta", ".cpl", ".msc", ".pif",
                  ".application", ".gadget", ".sh", ".appx", ".msix", ".iso", ".img", ".vhd", ".vhdx"}
MAX_DEPOT = 2 * 1024 ** 3
MOTIF_DEPOT = re.compile(r"bo[iî]te_?de?_?d[eé]p[oô]t|d[eé]pose|depot|inbox|a_classer|entrant", re.I)
MARQUEURS_CERVEAU = ("AGENTS.md", "CLAUDE.md", "START_CODEX.cmd", "00_A_LIRE_EN_PREMIER")
PHRASES_DEFAUT = [
    "Lis les règles du cerveau (AGENTS.md) et traite la boîte de dépôt.",
    "Va chercher mes nouveaux courriels Gmail et traite-les selon les règles du cerveau.",
    "Fais le point : qu'est-ce qui est nouveau depuis ta dernière session ?",
]


# ------------------------------------------------------------------ emplacements suggérés
def _sous_dossiers(cfg: Config, lobe: dict) -> list[str]:
    if not lobes._fichier_index(cfg, lobe["id"]).exists():
        return []
    db = lobes._base(cfg, lobe["id"])
    d = [r[0] for r in db.execute("SELECT chemin FROM dossiers")]
    db.close()
    return d


def emplacements(cfg: Config, lobe: dict) -> dict:
    """Boîtes de dépôt et dossiers de travail (cerveaux dans le cerveau) proposés pour ce lobe."""
    racine = Path(lobe["chemin"])
    tous = _sous_dossiers(cfg, lobe)

    def note_depot(d: str) -> tuple:
        nom = sans_accents(d.rsplit("/", 1)[-1]).lower()
        return (0 if "depose" in nom else 1 if "boite" in nom else 2, d.count("/"), d)

    depots = sorted((d for d in tous if MOTIF_DEPOT.search(sans_accents(d.rsplit("/", 1)[-1]))), key=note_depot)[:10]
    travail = [""] if any((racine / m).exists() for m in MARQUEURS_CERVEAU) else []
    for d in sorted(tous, key=lambda x: (x.count("/"), x)):
        if d.count("/") <= 2 and any((racine / d / m).exists() for m in MARQUEURS_CERVEAU):
            travail.append(d)
    if "" not in travail:
        travail.insert(0, "")
    return {"depots": depots, "travail": travail[:12],
            "choix": {"depot": lobe.get("depot"), "travail": lobe.get("travail"),
                      "depot_autorise": bool(lobe.get("depot_autorise")), "agent": lobe.get("agent_defaut"),
                      "phrases": lobe.get("phrases") or PHRASES_DEFAUT}}


# ------------------------------------------------------------------ dépôt
def _nom_sur(nom: str) -> str:
    nom = Path(nom or "fichier").name
    propre = re.sub(r"[^\w.\- ()]+", "_", nom, flags=re.UNICODE).strip(" .") or "fichier"
    return propre[:150]


def _dossier_depot(cfg: Config, lobe: dict) -> Path:
    if not lobe.get("depot_autorise"):
        raise PermissionError(tl("Le dépôt n'est pas autorisé pour ce cerveau (Réglages › Cerveaux ou fenêtre de dépôt)."))
    rel = lobe.get("depot")
    if rel is None:
        raise ValueError(tl("Choisis d'abord la boîte de dépôt de ce cerveau."))
    d = lobes.dossier_valide(cfg, lobe, rel)
    if d is None:
        raise ValueError(tl("La boîte de dépôt choisie est introuvable (déplacée ou renommée ?). Choisis-la de nouveau."))
    return d


def _creer_exclusif(dossier: Path, nom: str, octets_ou_source) -> Path:
    """Écrit un NOUVEAU fichier, jamais par-dessus un existant (nom, nom (2), nom (3)…)."""
    base, ext = Path(nom).stem, Path(nom).suffix
    for i in range(1, 1000):
        cible = dossier / (nom if i == 1 else f"{base} ({i}){ext}")
        try:
            with open(cible, "xb") as fh:
                if isinstance(octets_ou_source, (bytes, bytearray)):
                    fh.write(octets_ou_source)
                else:
                    with open(octets_ou_source, "rb") as src:
                        shutil.copyfileobj(src, fh, 1024 * 1024)
            return cible
        except FileExistsError:
            continue
    raise RuntimeError(tl("Trop de fichiers du même nom dans la boîte de dépôt."))


def _journal(cfg: Config, lobe: dict, cible: Path, origine: str) -> None:
    ligne = {"date": datetime.now().isoformat(timespec="seconds"), "lobe": lobe["id"], "lobe_nom": lobe["nom"],
             "fichier": cible.relative_to(Path(lobe["chemin"]).resolve()).as_posix(),
             "taille": cible.stat().st_size, "origine": origine}
    with open(cfg.interne / "depots.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def verifier_nom(nom: str) -> str:
    propre = _nom_sur(nom)
    if Path(propre).suffix.lower() in EXT_INTERDITES:
        raise ValueError(tl("Type de fichier refusé (programme ou script) : rien n'a été déposé."))
    return propre


def deposer_fichier(cfg: Config, lobe: dict, nom: str, source: Path, convertir_audio: bool = False) -> dict:
    propre = verifier_nom(nom)
    dossier = _dossier_depot(cfg, lobe)
    origine = "fichier"
    if convertir_audio and Path(propre).suffix.lower() in (".webm", ".ogg"):
        m4a = source.with_suffix(".m4a")
        try:
            from .telechargement import ffmpeg_exe

            subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(source), "-vn", "-c:a", "aac",
                            "-b:a", "96k", str(m4a)], check=True, timeout=600)
            source, propre, origine = m4a, str(Path(propre).with_suffix(".m4a")), "vocal"
        except Exception:
            origine = "vocal (non converti)"
    cible = _creer_exclusif(dossier, propre, source)
    _journal(cfg, lobe, cible, origine)
    return {"fichier": cible.name, "dossier": lobe.get("depot") or "(racine)", "chemin_complet": str(cible)}


def deposer_texte(cfg: Config, lobe: dict, texte: str, titre: str = "") -> dict:
    texte = (texte or "").strip()
    if not texte:
        raise ValueError(tl("Rien à déposer : colle du texte d'abord."))
    if len(texte) > 2_000_000:
        raise ValueError(tl("Texte trop long."))
    dossier = _dossier_depot(cfg, lobe)
    maintenant = datetime.now()
    mot = re.sub(r"[^a-z0-9]+", "_", sans_accents(titre or "note").lower()).strip("_")[:40] or "note"
    nom = f"{maintenant:%Y-%m-%d_%H%M}_{mot}.md"
    contenu = (f"# {titre.strip() or 'Note déposée'}\n\n"
               f"- Déposé le {maintenant:%Y-%m-%d à %H:%M} depuis le cerveau visuel (reelcortex)\n\n{texte}\n")
    cible = _creer_exclusif(dossier, nom, contenu.encode("utf-8"))
    _journal(cfg, lobe, cible, "texte collé")
    return {"fichier": cible.name, "dossier": lobe.get("depot") or "(racine)", "chemin_complet": str(cible)}


def derniers_depots(cfg: Config, lobe: dict, n: int = 15) -> list[dict]:
    f = cfg.interne / "depots.jsonl"
    if not f.exists():
        return []
    lignes = []
    for l in f.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(l)
        except json.JSONDecodeError:
            continue
        if e.get("lobe") == lobe["id"]:
            lignes.append(e)
    return lignes[-n:][::-1]


# ------------------------------------------------------------------ agents IA
AGENTS_DEFAUT = [
    {"id": "claude", "nom": "Claude Code", "genre": "terminal", "commande": "claude", "arguments": [], "consigne": "argument"},
    {"id": "codex", "nom": "Codex", "genre": "terminal", "commande": "codex", "arguments": [], "consigne": "argument"},
]


def _fichier_agents() -> Path:
    return dossier_config_utilisateur() / "agents.json"


def lister_agents() -> list[dict]:
    f = _fichier_agents()
    try:
        liste = json.loads(f.read_text(encoding="utf-8"))
        return [valider_agent(a) for a in liste] or AGENTS_DEFAUT
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        return [dict(a) for a in AGENTS_DEFAUT]


def valider_agent(a: dict) -> dict:
    if not isinstance(a, dict):
        raise ValueError(tl("agent invalide"))
    ident = str(a.get("id") or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9_-]{1,30}", ident):
        raise ValueError(tl("identifiant d'agent invalide (lettres, chiffres, - ou _)"))
    nom = str(a.get("nom") or "").strip()[:40]
    if not nom or any(c in nom for c in "\r\n\x00"):
        raise ValueError(tl("nom d'agent invalide"))
    genre = a.get("genre")
    if genre == "terminal":
        commande = str(a.get("commande") or "").strip()
        if not commande or len(commande) > 260 or re.search(r'[&|<>^%!;"`$\r\n]', commande):
            raise ValueError(tl("commande invalide : le nom d'un programme (ex. claude, codex, gemini) ou son chemin"))
        args = a.get("arguments") or []
        if not isinstance(args, list) or len(args) > 10 or any(
                not isinstance(x, str) or len(x) > 100 or re.search(r'[&|<>^%!;"`$\r\n]', x) for x in args):
            raise ValueError(tl("arguments invalides"))
        consigne = a.get("consigne", "argument")
        if consigne not in ("argument", "presse-papiers"):
            raise ValueError(tl("mode de consigne invalide"))
        return {"id": ident, "nom": nom, "genre": genre, "commande": commande, "arguments": args, "consigne": consigne}
    if genre == "web":
        url = str(a.get("url") or "").strip()
        if not re.fullmatch(r"https://[\w.\-]+(:\d+)?(/[^\s\"'<>]*)?", url) or len(url) > 300:
            raise ValueError(tl("adresse web invalide (https://…)"))
        return {"id": ident, "nom": nom, "genre": genre, "url": url, "consigne": "presse-papiers"}
    raise ValueError(tl("genre d'agent inconnu (terminal ou web)"))


def enregistrer_agents(liste: list) -> list[dict]:
    if not isinstance(liste, list) or not 1 <= len(liste) <= 20:
        raise ValueError(tl("liste d'agents invalide"))
    propres = [valider_agent(a) for a in liste]
    if len({a["id"] for a in propres}) != len(propres):
        raise ValueError(tl("deux agents ont le même identifiant"))
    f = _fichier_agents()
    f.parent.mkdir(parents=True, exist_ok=True)
    remplacer(f, json.dumps(propres, ensure_ascii=False, indent=1))
    return propres


def consigne_sure(texte: str, pour_script: bool) -> str:
    """Une seule ligne; pour un lanceur .cmd/.bat, on retire ce que l'interpréteur de Windows pourrait exécuter."""
    t = " ".join((texte or "").split())[:4000]
    if pour_script:
        t = re.sub(r'[&|<>^%!"`]', " ", t).strip()
    return t


def lancer_agent(agent: dict, dossier: Path, consigne: str) -> dict:
    """Ouvre l'agent dans une console VISIBLE, dans le dossier du cerveau. Rien n'est caché à l'usager."""
    if agent["genre"] == "web":
        import webbrowser

        webbrowser.open(agent["url"])
        return {"ouvert": agent["nom"], "copier": consigne}
    exe = shutil.which(agent["commande"])
    if not exe:
        raise FileNotFoundError(tl("« {0} » est introuvable sur cet ordinateur. Installe {1} ou corrige sa commande dans Réglages › "
                                   "Agents IA.", agent['commande'], agent['nom']))
    script = Path(exe).suffix.lower() in (".cmd", ".bat")
    args = [exe, *agent.get("arguments", [])]
    copier = None
    if consigne.strip():
        if agent.get("consigne") == "argument":
            args.append(consigne_sure(consigne, script))
        else:
            copier = consigne
    if sys.platform == "win32":
        subprocess.Popen(args, cwd=str(dossier), creationflags=subprocess.CREATE_NEW_CONSOLE)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        # La ligne de shell passe en argument (argv) au script AppleScript : aucun guillemet ne peut le casser.
        ligne = f"cd {_guillemets(str(dossier))} && " + " ".join(_guillemets(a) for a in args)
        subprocess.Popen(["osascript", "-e", "on run argv", "-e", 'tell application "Terminal" to do script (item 1 of argv)',
                          "-e", "end run", ligne])
    else:
        terminal = shutil.which("x-terminal-emulator") or shutil.which("gnome-terminal") or shutil.which("konsole")
        if not terminal:
            raise FileNotFoundError(tl("Aucun terminal trouvé sur cet ordinateur."))
        subprocess.Popen([terminal, "-e", *args], cwd=str(dossier))
    return {"ouvert": agent["nom"], "copier": copier}


def _guillemets(t: str) -> str:
    return "'" + t.replace("'", "'\\''") + "'"
