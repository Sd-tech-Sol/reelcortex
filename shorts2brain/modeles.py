"""« Nouveau » : créer un cerveau ou un projet de code à partir des modèles de l'usager.

Les modèles sont des DONNÉES (dossiers `_MODELE_*`), jamais exécutés : le programme ne lance pas leurs scripts
PowerShell. Il refait ici, en Python, ce que ces scripts font (copier sans rien écraser, remplir les champs
`{{…}}`, créer les dossiers thématiques, écrire le premier point de passation, `git init` local), et lit leurs
questionnaires (`QUESTIONS_*.md`) pour les montrer dans l'interface. Les modèles ne sont jamais modifiés.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from .config import dossier_config_utilisateur
from .fiches import sans_accents
from .langue import t as tl

EXCLUS_CERVEAU = {"LISEZ-MOI_MODELE.md", "NOUVEAU_CERVEAU.ps1", "NOUVEAU_CERVEAU.cmd", "QUESTIONS_NOUVEAU_CERVEAU.md"}
EXCLUS_GENERIQUE = re.compile(r"^(LISEZ-MOI|NOUVEAU_|QUESTIONS_|_MIGRATION|FUSION_V)", re.I)
VALEURS_CODE = {
    "{{ORCHESTRATEUR}}": "ChatGPT",
    "{{EXECUTEURS}}": "Claude Code ou Codex",
    "{{REVISEUR}}": "session distincte, de l'autre moteur de préférence",
    "{{PREFIXE_BRANCHE}}": "task/",
    "{{BRANCHE_PRINCIPALE}}": "main",
    "{{REGLE_PUSH}}": ("l'exécuteur pousse seulement une branche de travail, sans force, quand la tâche l'autorise; "
                       "fusion vers main sous GO OWNER (à confirmer au questionnaire, bloc C)."),
    "{{POINTS_ARRET_AJOUTES}}": "",
    "{{HOOKS}}": "aucun hook installé ni requis",
    "{{GOAL_TOURS_MAX}}": "20 (à confirmer au questionnaire, bloc F)",
    "{{LOOP_USAGE}}": "à préciser au questionnaire (bloc F)",
}


# ------------------------------------------------------------------ où chercher les modèles
def _fichier() -> Path:
    return dossier_config_utilisateur() / "modeles.json"


def dossiers_ajoutes() -> list[str]:
    try:
        return [str(x) for x in json.loads(_fichier().read_text(encoding="utf-8"))]
    except (OSError, json.JSONDecodeError, TypeError):
        return []


def ajouter_dossier(chemin: str) -> list[str]:
    p = Path(chemin).expanduser()
    if not p.is_absolute() or not p.is_dir():
        raise ValueError(tl("Dossier de modèle introuvable."))
    if genre_de(p) is None:
        raise ValueError(tl("Ce dossier ne ressemble pas à un modèle (pas d'AGENTS.md, de gabarit ni de script NOUVEAU_)."))
    liste = dossiers_ajoutes()
    if str(p.resolve()) not in liste:
        liste.append(str(p.resolve()))
    _fichier().parent.mkdir(parents=True, exist_ok=True)
    _fichier().write_text(json.dumps(liste, ensure_ascii=False, indent=1), encoding="utf-8")
    return liste


def retirer_dossier(chemin: str) -> list[str]:
    liste = [x for x in dossiers_ajoutes() if x != chemin]
    _fichier().parent.mkdir(parents=True, exist_ok=True)
    _fichier().write_text(json.dumps(liste, ensure_ascii=False, indent=1), encoding="utf-8")
    return liste


def genre_de(p: Path) -> str | None:
    if (p / "NOUVEAU_CERVEAU.ps1").exists() or (p / "QUESTIONS_NOUVEAU_CERVEAU.md").exists():
        return "cerveau"
    if (p / "gabarit").is_dir() and ((p / "NOUVEAU_PROJET_CODE.ps1").exists() or (p / "gabarit" / "AGENTS.md").exists()):
        return "code"
    if (p / "AGENTS.md").exists() or any(p.glob("NOUVEAU_*")):
        return "generique"
    return None


def documents() -> Path:
    return Path.home() / "Documents"


def detecter() -> list[dict]:
    """Modèles `_MODELE_*` de Documents + ceux ajoutés à la main."""
    vus, sortie = set(), []
    candidats = sorted(documents().glob("_MODELE_*")) if documents().is_dir() else []
    candidats += [Path(x) for x in dossiers_ajoutes()]
    for p in candidats:
        try:
            r = p.resolve()
        except OSError:
            continue
        if r in vus or not r.is_dir():
            continue
        g = genre_de(r)
        if g:
            vus.add(r)
            sortie.append(decrire(r, g))
    return sortie


# ------------------------------------------------------------------ lecture d'un modèle (données)
def _slug(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", sans_accents(t).lower()).strip("-")[:60] or "modele"


def _premier_paragraphe(p: Path) -> str:
    for nom in sorted(p.glob("LISEZ-MOI*.md")):
        txt = nom.read_text(encoding="utf-8", errors="replace")
        blocs = [b.strip() for b in re.split(r"\n\s*\n", txt) if b.strip() and not b.strip().startswith("#")]
        if blocs:
            return re.sub(r"\s+", " ", blocs[0])[:400]
    return ""


def lire_questionnaire(f: Path) -> list[dict]:
    """Blocs « ## … » et lignes de tableau « | id | question | où l'écrire | » d'un fichier QUESTIONS_*.md."""
    if not f.exists():
        return []
    blocs, courant = [], None
    for ligne in f.read_text(encoding="utf-8", errors="replace").splitlines():
        if ligne.startswith("## "):
            courant = {"titre": ligne[3:].strip(), "questions": []}
            blocs.append(courant)
            continue
        m = re.match(r"^\|\s*([0-9]+|[A-Z][0-9]+)\s*\|(.+?)\|(.+?)\|\s*$", ligne)
        if m and courant is not None:
            texte = m.group(2).strip()
            defaut = re.findall(r"\[([^\]]+)\]", texte)
            courant["questions"].append({"id": m.group(1), "question": texte.replace("**", ""),
                                         "ou": m.group(3).strip().replace("`", ""), "defaut": defaut[0] if defaut else ""})
    return [b for b in blocs if b["questions"]]


def presets_cerveau(f: Path) -> dict:
    """Tableau « Dossiers 01 à 09 proposés selon le type » du questionnaire du modèle de cerveau."""
    presets = {}
    if not f.exists():
        return presets
    for ligne in f.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^\|\s*\*\*(\d)\.\s*(.+?)\*\*\s*\|(.+)\|\s*$", ligne)
        if m:
            noms = [c.strip() for c in m.group(3).split("|") if c.strip()]
            presets[m.group(1)] = {"libelle": m.group(2).strip(), "dossiers": noms[:9]}
    return presets


def decrire(p: Path, genre: str) -> dict:
    d = {"id": _slug(p.name), "nom": p.name.strip("_").replace("_", " "), "chemin": str(p), "genre": genre,
         "description": _premier_paragraphe(p)}
    if genre == "cerveau":
        q = p / "QUESTIONS_NOUVEAU_CERVEAU.md"
        d["questionnaire"] = [b for b in lire_questionnaire(q) if not b["titre"].lower().startswith("bloc 1")]
        d["presets"] = presets_cerveau(q)
        d["consigne_suite"] = "commence le questionnaire du nouveau cerveau"
    elif genre == "code":
        q = p / "QUESTIONS_NOUVEAU_PROJET_CODE.md"
        d["questionnaire"] = [b for b in lire_questionnaire(q) if not b["titre"].startswith("0.")]
        d["consigne_suite"] = "commence le questionnaire du nouveau projet (TASK-000)"
    else:
        d["questionnaire"] = []
        d["consigne_suite"] = "lis AGENTS.md et dis-moi comment démarrer ce nouveau dossier"
    return d


# ------------------------------------------------------------------ création (sans jamais rien écraser)
def nettoyer_nom(n: str, sep: str = "_") -> str:
    n = re.sub(r"\s+", sep, (n or "").strip())
    return re.sub(r"[^A-Za-z0-9_\-.]", "", sans_accents(n))[:80]


def _cible(parent: str, nom: str) -> Path:
    p = Path(parent).expanduser()
    if not p.is_absolute() or not p.is_dir():
        raise ValueError(tl("Dossier parent introuvable."))
    if not nom:
        raise ValueError(tl("Nom invalide (lettres, chiffres, - ou _)."))
    racine = p / nom
    if (racine / "AGENTS.md").exists():
        raise ValueError(tl("Ce dossier a déjà un AGENTS.md : {0}. Rien n'a été modifié.", racine))
    return racine


def _copier(source: Path, racine: Path, exclure) -> tuple[int, int]:
    copies = gardes = 0
    for f in sorted(source.rglob("*")):
        rel = f.relative_to(source)
        if exclure(rel):
            continue
        dest = racine / rel
        if f.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
        elif dest.exists():
            gardes += 1
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
            copies += 1
    return copies, gardes


def _remplir(fichiers, valeurs: dict) -> None:
    for f in fichiers:
        if not f.exists():
            continue
        t = f.read_text(encoding="utf-8")
        o = t
        for k, v in valeurs.items():
            t = t.replace(k, v)
        if t != o:
            f.write_text(t, encoding="utf-8")


def _reponses(racine: Path, rel: str, modele: dict, reponses: dict) -> str | None:
    """Réponses données dans l'interface : l'agent les écrira ensuite au bon endroit."""
    lignes = []
    for b in modele.get("questionnaire", []):
        for q in b["questions"]:
            r = str(reponses.get(q["id"], "")).strip()
            if r:
                lignes.append(f"| {q['id']} | {q['question']} | {r} | {q['ou']} |")
    if not lignes:
        return None
    f = racine / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        f.write_text("# Réponses données dans le cerveau visuel (à reporter au bon endroit)\n\n"
                     f"Écrites le {datetime.now():%Y-%m-%d à %H:%M}. L'agent reporte chaque réponse dans le fichier de la "
                     "colonne « Où l'écrire », puis pose seulement les questions qui restent.\n\n"
                     "| # | Question | Réponse | Où l'écrire |\n|---|---|---|---|\n" + "\n".join(lignes) + "\n",
                     encoding="utf-8")
    return rel


def creer_cerveau(modele: dict, parent: str, nom: str, sujet: str, type_: str, objectif: str,
                  dossiers: list[str] | None, reponses: dict) -> dict:
    src = Path(modele["chemin"])
    nom = nettoyer_nom(nom)
    if not sujet.strip() or not objectif.strip():
        raise ValueError(tl("Le sujet et l'objectif sont nécessaires."))
    presets = modele.get("presets") or {}
    liste = [nettoyer_nom(x) for x in (dossiers or (presets.get(type_, {}).get("dossiers") or [])) if nettoyer_nom(x)]
    if not 1 <= len(liste) <= 9:
        raise ValueError(tl("Il faut entre 1 et 9 dossiers thématiques."))
    racine = _cible(parent, nom)
    racine.mkdir(parents=True, exist_ok=True)
    copies, gardes = _copier(src, racine, lambda rel: rel.parts[0].startswith("_MIGRATION") or str(rel) in EXCLUS_CERVEAU)
    themes = [f"{i + 1:02d}_{x}" for i, x in enumerate(liste)]
    for t in themes:
        (racine / t).mkdir(exist_ok=True)
    maintenant = datetime.now()
    passation = f"POINT_DE_PASSATION_CREATION_{maintenant:%Y-%m-%d_%H%M}.md"
    questions = src / "QUESTIONS_NOUVEAU_CERVEAU.md"
    valeurs = {
        "{{NOM_DU_CERVEAU}}": nom,
        "{{CHEMIN_RACINE}}": str(racine),
        "{{OBJET_EN_UNE_PHRASE}}": sujet.strip(),
        "{{LIGNES_DOSSIERS_THEMATIQUES_01_A_09}}": "\n".join(f"| `{t}` | {t[3:].replace('_', ' ')} (à préciser) |" for t in themes),
        "{{AAAA-MM-JJ}}": f"{maintenant:%Y-%m-%d}",
        "{{POINT_DE_PASSATION_LE_PLUS_RECENT}}": passation,
        "{{RESUME_COURT_DE_L_ETAT}}": (f"Cerveau créé le {maintenant:%Y-%m-%d}. **Questionnaire de démarrage à faire** : le LLM "
                                       f"doit poser les questions de `{questions}` (à partir du bloc 2).\n\n**Sujet :** "
                                       f"{sujet.strip()}\n\n**Objectif :** {objectif.strip()}"),
        "{{OBJECTIF_DETAILLE}}": objectif.strip(),
        "{{CONTEXTE_CENTRAL : parties, numéros de dossier, jugements ou décisions, enjeux}}":
            "À compléter avec le questionnaire de démarrage (parties, numéros de dossier, dates, enjeux).",
    }
    _remplir([racine / "AGENTS.md", racine / "README_CERVEAU.md", racine / "00_A_LIRE_EN_PREMIER" / "00_PROMPT_DEMARRAGE.md"], valeurs)
    pp = racine / "10_Index_chronologies_syntheses" / passation
    pp.parent.mkdir(parents=True, exist_ok=True)
    if not pp.exists():
        type_libelle = presets.get(type_, {}).get("libelle", type_)
        pp.write_text(f"""# Point de passation (création) - {maintenant:%Y-%m-%d}

Point précédent : aucun.

## Objet

Cerveau créé depuis le cerveau visuel (shorts2brain), avec le modèle `{src.name}`.

- **Nom :** {nom}
- **Sujet :** {sujet.strip()}
- **Type :** {type_libelle}
- **Objectif :** {objectif.strip()}
- **Dossiers thématiques :** {', '.join(themes)}

## Envois

Aucun envoi.

## Prochaine reprise : commencer par

1. Poser à l'usager les questions de `{questions}`, **à partir du bloc 2** (le bloc 1 est déjà rempli), trois ou quatre à la fois.
   Les réponses déjà données dans l'interface sont dans `00_A_LIRE_EN_PREMIER/REPONSES_QUESTIONNAIRE.md` (si présent) : les reporter d'abord.
2. Écrire chaque réponse au bon endroit au fur et à mesure.
3. Si des documents sont dans `00_BOITE_DEPOT_A_CLASSER/01_DEPOSE_TOUT_ICI` : les classer selon le prompt de triage.
""", encoding="utf-8")
    fichier_rep = _reponses(racine, "00_A_LIRE_EN_PREMIER/REPONSES_QUESTIONNAIRE.md", modele, reponses)
    restes = [str(f.relative_to(racine)) for f in racine.rglob("*.md") if "{{" in f.read_text(encoding="utf-8", errors="ignore")]
    consigne = "Commence le questionnaire du nouveau cerveau"
    consigne += (" : reporte d'abord les réponses de 00_A_LIRE_EN_PREMIER/REPONSES_QUESTIONNAIRE.md, puis pose seulement "
                 "les questions qui restent." if fichier_rep else ".")
    return {"chemin": str(racine), "nom": nom, "copies": copies, "gardes": gardes, "dossiers": themes,
            "champs_restants": restes, "consigne": consigne,
            "depot": "00_BOITE_DEPOT_A_CLASSER/01_DEPOSE_TOUT_ICI" if (racine / "00_BOITE_DEPOT_A_CLASSER" / "01_DEPOSE_TOUT_ICI").is_dir() else None}


def creer_projet_code(modele: dict, parent: str, nom: str, but: str, visibilite: str, org: str, audit: bool,
                      rigueur: str, reponses: dict) -> dict:
    src = Path(modele["chemin"])
    gabarit = src / "gabarit"
    nom = nettoyer_nom(nom, "-")
    if not but.strip():
        raise ValueError(tl("Dis en une phrase à quoi sert le projet."))
    if visibilite not in ("prive", "public") or rigueur not in ("leger", "complet"):
        raise ValueError(tl("Visibilité ou rigueur invalide."))
    org = re.sub(r"[^A-Za-z0-9_.-]", "", org or "")[:40]
    racine = _cible(parent, nom)
    racine.mkdir(parents=True, exist_ok=True)
    copies, gardes = _copier(gabarit, racine,
                             lambda rel: not audit and rel.as_posix() == "docs/tasks/_MODELE_TASK-001_AUDIT.md")
    optionnel = src / "gabarit_optionnel" / "AI_ASSISTANCE.md"
    if visibilite == "public" and optionnel.exists() and not (racine / "AI_ASSISTANCE.md").exists():
        shutil.copy2(optionnel, racine / "AI_ASSISTANCE.md")
        copies += 1
    compte = ""
    if shutil.which("gh"):
        try:
            r = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True, timeout=15)
            m = re.search(r"account (\S+)", r.stdout + r.stderr)
            compte = m.group(1) if m and r.returncode == 0 else ""
        except Exception:
            compte = ""
    valeurs = {"{{NOM_PROJET}}": nom, "{{RIGUEUR}}": rigueur, "{{BUT}}": but.strip(),
               "{{DATE_CREATION}}": f"{datetime.now():%Y-%m-%d}", "{{ORG_GITHUB}}": org,
               "{{VISIBILITE}}": "public" if visibilite == "public" else "private", "{{COMPTE_GITHUB}}": compte,
               **VALEURS_CODE}
    _remplir([f for f in racine.rglob("*.md") if ".git" not in f.parts], valeurs)
    for f in racine.rglob("*.md"):  # ligne vide laissée par un point d'arrêt ajouté vide (comme le script)
        t = f.read_text(encoding="utf-8")
        t2 = re.sub(r"(?m)^[ \t]*\r?\n(?=\r?\nUn GO technique)", "", t)
        if t2 != t:
            f.write_text(t2, encoding="utf-8")
    if audit:
        taches = racine / "docs" / "TASKS.md"
        if taches.exists() and "TASK-001" not in taches.read_text(encoding="utf-8"):
            with open(taches, "a", encoding="utf-8") as fh:
                fh.write("| TASK-001 | Audit préalable de réutilisation et de faisabilité | PROPOSED | à désigner | TASK-000 | "
                         "tasks/_MODELE_TASK-001_AUDIT.md (à renommer TASK-001.md à l'approbation) |\n")
    git = "absent"
    if not (racine / ".git").exists() and shutil.which("git"):  # dépôt LOCAL seulement : rien sur GitHub
        r = subprocess.run(["git", "-C", str(racine), "init", "-b", "main"], capture_output=True, text=True)
        git = "initialisé (main)" if r.returncode == 0 else "échec"
    fichier_rep = _reponses(racine, "docs/REPONSES_QUESTIONNAIRE.md", modele, reponses)
    restes = [str(f.relative_to(racine)) for f in racine.rglob("*.md") if "{{" in f.read_text(encoding="utf-8", errors="ignore")]
    consigne = "Commence le questionnaire du nouveau projet (docs/tasks/TASK-000.md)"
    consigne += (" : reporte d'abord les réponses de docs/REPONSES_QUESTIONNAIRE.md, puis pose seulement les questions qui "
                 "restent." if fichier_rep else ".")
    return {"chemin": str(racine), "nom": nom, "copies": copies, "gardes": gardes, "git": git,
            "champs_restants": restes, "consigne": consigne, "depot": None}


def creer_generique(modele: dict, parent: str, nom: str) -> dict:
    src = Path(modele["chemin"])
    nom = nettoyer_nom(nom)
    racine = _cible(parent, nom)
    racine.mkdir(parents=True, exist_ok=True)
    copies, gardes = _copier(src, racine, lambda rel: bool(EXCLUS_GENERIQUE.match(rel.parts[0])))
    _remplir(list(racine.rglob("*.md")), {"{{NOM_PROJET}}": nom, "{{NOM_DU_CERVEAU}}": nom, "{{NOM}}": nom,
                                          "{{DATE_CREATION}}": f"{datetime.now():%Y-%m-%d}",
                                          "{{AAAA-MM-JJ}}": f"{datetime.now():%Y-%m-%d}"})
    return {"chemin": str(racine), "nom": nom, "copies": copies, "gardes": gardes, "champs_restants": [],
            "consigne": "Lis AGENTS.md et dis-moi comment démarrer ce nouveau dossier.", "depot": None}
