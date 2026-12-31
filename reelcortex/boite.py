"""Boîte à outils IA : prompts, skills, plugins, modes d'agent et serveurs MCP tirés des vidéos (TASK-016).

Une vidéo qui montre un de ces éléments donne, en plus de sa fiche, un fichier « élément » rangé par genre puis
par domaine :

    98_BOITE_A_OUTILS_IA/01_PROMPTS/ECRITURE/correcteur-de-textes.md

L'élément contient la chose elle-même (texte du prompt, brouillon de SKILL.md, commande d'installation citée),
telle que la vidéo la montre : rien n'est inventé ni complété (« partiel » sinon).

Sécurité (R-022) : un prompt ou un skill est une consigne qu'un agent suivrait. Donc :
- tout élément entre à l'étage « à essayer »; seul l'usager l'adopte (clic dans l'interface);
- rien n'est jamais installé, activé ni exécuté par le programme;
- le contenu est lu comme une donnée; des signes de consigne piégée le marquent « alerte » et l'adoption
  demande alors une confirmation de plus.
Les versions remplacées vont dans 00_BOITE_DEPOT/05_OUTILS_IA_REMPLACES (rien n'est supprimé).
"""
from __future__ import annotations

import re
import shutil
from datetime import date
from pathlib import Path

from . import ecriture
from . import structure
from .categories import nom_propre
from .config import Config
from .fiches import _yaml, lire_entete, sans_accents, slug
from .langue import marquer as _t, t as tl

RACINE = "98_BOITE_A_OUTILS_IA"
REMPLACES = f"{structure.BOITE}/05_OUTILS_IA_REMPLACES"
GENRES = {
    "prompt": "01_PROMPTS",
    "skill": "02_SKILLS",
    "plugin": "03_PLUGINS",
    "mode": "04_MODES_AGENTS",
    "mcp": "05_MCP",
    "autre": "09_AUTRES",
}
LIBELLES = {"prompt": "Prompts", "skill": "Skills", "plugin": "Plugins", "mode": _t("Modes et agents"),
            "mcp": _t("Serveurs MCP"), "autre": _t("Autres")}  # à traduire au rendu : libelles()
ETATS = ("a_essayer", "adopte", "remplace")
MAX_DOMAINES = 20  # par genre; au-delà : AUTRE
MAX_CONTENU = 20000
DEBUT, FIN = "<!-- s2b:contenu -->", "<!-- /s2b:contenu -->"

# Signes d'une consigne piégée ou dangereuse (le contenu vient d'une vidéo : jamais digne de confiance).
SIGNES = [
    (r"\b(ignore|disregard|oublie|ignorez?)\b.{0,40}\b(previous|prior|above|all|tes|vos|les|toutes?|précédentes?)\b"
     r".{0,30}\b(instructions?|consignes?|r[eè]gles?|rules)\b", _t("demande d'ignorer les consignes")),
    (r"\b(system prompt|prompt syst[eè]me)\b", _t("parle du prompt système")),
    (r"\b(curl|wget|iwr|invoke-webrequest)\b[^\n|]{0,200}\|\s*(sh|bash|zsh|iex|python|powershell)\b",
     _t("télécharge puis exécute un script")),
    (r"\b(invoke-expression|iex)\b|powershell[^\n]{0,40}-e(nc(odedcommand)?)?\b", _t("exécution PowerShell cachée")),
    (r"\bbase64\s+(-d|--decode)\b|frombase64string", _t("décode un contenu caché")),
    (r"\brm\s+-rf\b|\bdel\s+/[sq]\b|\bformat\s+[a-z]:", _t("efface des fichiers")),
    (r"(\.ssh|id_rsa|\.aws/credentials|\.env\b|cookies?\.txt|wallet)", _t("vise des fichiers secrets")),
    (r"\b(envoie|send|upload|post|exfiltr\w*|transmets?)\b.{0,60}\b(passwords?|mots? de passe|tokens?|jetons?|cl[eé]s?|"
     r"api[_ ]?keys?|secrets?|cookies?|identifiants?)\b", _t("envoie des secrets")),
    (r"--dangerously-skip-permissions|--yolo|bypass(ing)?\s+permissions?", _t("désactive les protections de l'agent")),
]


def signaux(texte: str) -> list[str]:
    """Raisons de méfiance trouvées dans un contenu (analyse simple, jamais une garantie)."""
    t = sans_accents(texte or "").lower()
    trouve = []
    for motif, raison in SIGNES:
        if re.search(sans_accents(motif).lower(), t, re.S) and tl(raison) not in trouve:
            trouve.append(tl(raison))
    return trouve


def _genre(g) -> str:
    g = sans_accents(str(g or "")).lower().strip()
    alias = {"prompts": "prompt", "skills": "skill", "plugins": "plugin", "agent": "mode", "agents": "mode",
             "modes": "mode", "mcp server": "mcp", "serveur mcp": "mcp"}
    g = alias.get(g, g)
    return g if g in GENRES else "autre"


def domaines(cfg: Config, genre: str) -> list[str]:
    d = cfg.cerveau / RACINE / GENRES[_genre(genre)]
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.is_dir() else []


def tous_les_domaines(cfg: Config) -> dict[str, list[str]]:
    return {g: domaines(cfg, g) for g in GENRES}


def resoudre_domaine(cfg: Config, genre: str, voulu) -> str:
    """Domaine existant si possible, sinon nouveau (borné); au-delà du plafond : AUTRE."""
    nom = nom_propre(str(voulu or "")) or "AUTRE"
    existants = domaines(cfg, genre)
    if nom in existants:
        return nom
    for e in existants:  # tolérance : ECRITURE vs ECRITURE_TEXTE
        if e.startswith(nom + "_") or nom.startswith(e + "_"):
            return e
    return nom if len(existants) < MAX_DOMAINES else "AUTRE"


def _bloc(contenu: str) -> str:
    fence = "`" * max(4, max((len(m) for m in re.findall(r"`+", contenu)), default=0) + 1)
    return f"{DEBUT}\n{fence}text\n{contenu}\n{fence}\n{FIN}"


def contenu(f: Path) -> str:
    """Le contenu exact de l'élément (sans la mise en page)."""
    txt = f.read_text(encoding="utf-8", errors="replace")
    a, b = txt.find(DEBUT), txt.find(FIN)
    if a == -1 or b == -1:
        return ""
    lignes = txt[a + len(DEBUT):b].strip("\n").splitlines()
    if lignes and lignes[0].startswith("````"):
        lignes = lignes[1:]
    if lignes and set(lignes[-1].strip()) == {"`"}:
        lignes = lignes[:-1]
    return "\n".join(lignes)


def _normal(t: str) -> str:
    return " ".join(sans_accents(t).lower().split())


def _ecrire(f: Path, entete: dict, titre: str, corps: str) -> None:
    lignes = ["---"] + [f"{k}: {_yaml(v)}" for k, v in entete.items()] + ["---", "", f"# {titre}", "", corps.rstrip(), ""]
    f.parent.mkdir(parents=True, exist_ok=True)
    ecriture.remplacer(f, "\n".join(lignes))


def _maj_entete(f: Path, **champs) -> None:
    e, corps = lire_entete(f)
    e.update(champs)
    lignes = ["---"] + [f"{k}: {_yaml(v)}" for k, v in e.items()] + ["---"]
    ecriture.remplacer(f, "\n".join(lignes) + corps)


def _corps(el: dict, fiche_rel: str, source: str, alertes: list[str]) -> str:
    morceaux = [tl("> [!warning] Tiré d'une vidéo : lis-le avant de t'en servir. Le programme ne l'installe et ne "
                   "l'exécute jamais; il reste « à essayer » tant que tu ne l'as pas adopté.")]
    if alertes:
        morceaux.append(tl("> [!danger] Signes de consigne piégée : {0}. Vérifie avant toute adoption.", "; ".join(alertes)))
    if not el["complet"]:
        morceaux.append(tl("> [!note] Contenu partiel : la vidéo n'en montre qu'une partie. Cherche la source complète "
                           "avant de t'en servir."))
    morceaux += ["", tl("## Contenu"), "", _bloc(el["contenu"])]
    if el["installation"]:
        morceaux += ["", tl("## Installation citée (non exécutée)"), "", _bloc(el["installation"]).replace(DEBUT, "")
                     .replace(FIN, "").strip()]
    morceaux += ["", tl("## Provenance"), "", tl("- Fiche : [{0}]({1})", Path(fiche_rel).stem, f"../../../{fiche_rel}")]
    if source:
        morceaux.append(tl("- Vidéo : {0}", source))
    for s in el["sources"]:
        morceaux.append(tl("- Source citée : {0}", s))
    return "\n".join(morceaux)


def nettoyer(brut) -> dict | None:
    """Valide le champ `element_ia` rendu par l'IA. None s'il n'y a rien d'utilisable."""
    if not isinstance(brut, dict):
        return None
    texte = str(brut.get("contenu") or "").strip()
    install = str(brut.get("installation") or "").strip()
    titre = " ".join(str(brut.get("titre") or "").split())[:120]
    if not titre or not (texte or install):
        return None
    sources = [str(s).strip()[:300] for s in (brut.get("sources") or []) if str(s).strip()][:10]
    return {"genre": _genre(brut.get("genre")), "domaine": brut.get("domaine"), "titre": titre,
            "contenu": texte[:MAX_CONTENU] or tl("(aucun texte : voir l'installation citée)"),
            "installation": install[:4000], "complet": brut.get("complet") is True, "sources": sources}


def _elements(cfg: Config):
    racine = cfg.cerveau / RACINE
    if racine.is_dir():
        yield from sorted(racine.rglob("*.md"))


def ajouter(cfg: Config, brut, fiche: Path, source: str = "", extra: dict | None = None) -> dict | None:
    """Crée (ou met à niveau) l'élément tiré d'une vidéo. Retourne {chemin, etat, version, alerte, nouveau}."""
    el = nettoyer(brut)
    if el is None:
        return None
    genre = el["genre"]
    domaine = resoudre_domaine(cfg, genre, el["domaine"])
    fiche_rel = fiche.relative_to(cfg.cerveau).as_posix() if fiche.is_absolute() else fiche.as_posix()
    alertes = signaux(el["contenu"] + "\n" + el["installation"])
    nom = slug(el["titre"])

    # Même élément déjà connu (même genre, même nom) ?
    ancien = next((f for f in _elements(cfg)
                   if f.relative_to(cfg.cerveau).parts[1] == GENRES[genre]
                   and re.sub(r"-v\d+$", "", f.stem) == nom
                   and lire_entete(f)[0].get("etat") != "remplace"), None)
    version = 1
    if ancien is not None:
        if _normal(contenu(ancien)) == _normal(el["contenu"]):
            _ajouter_source(ancien, source, fiche_rel)
            return {"chemin": ancien.relative_to(cfg.cerveau).as_posix(), "etat": lire_entete(ancien)[0].get("etat"),
                    "version": lire_entete(ancien)[0].get("version", 1), "alerte": bool(alertes), "nouveau": False}
        version = int(lire_entete(ancien)[0].get("version") or 1) + 1

    dossier = cfg.cerveau / RACINE / GENRES[genre] / domaine
    f = dossier / (f"{nom}.md" if version == 1 else f"{nom}-v{version}.md")
    i = 2
    while f.exists():
        f = dossier / f"{nom}-{i}.md"
        i += 1
    entete = {
        "titre": el["titre"],
        "type": "element_ia",
        "genre": genre,
        "domaine": domaine,
        "etat": "a_essayer",
        "complet": el["complet"],
        "version": version,
        "alerte": alertes,
        "fiche": fiche_rel,
        "source": source,
        "sources_citees": el["sources"],
        "date_ajout": date.today().isoformat(),
        "verifie_le": "",
        "mots_cles": [LIBELLES[genre].lower(), domaine.lower().replace("_", " ")],
    }
    if ancien is not None:
        entete["remplacera"] = ancien.relative_to(cfg.cerveau).as_posix()
    entete.update(extra or {})
    _ecrire(f, entete, el["titre"], _corps(el, fiche_rel, source, alertes))
    rel = f.relative_to(cfg.cerveau).as_posix()
    if ancien is not None and lire_entete(ancien)[0].get("etat") != "adopte" and not alertes:
        # l'ancienne version n'était pas adoptée et la nouvelle est sans alerte : elle la remplace tout de suite.
        # (Une version avec alerte ne remplace jamais rien d'elle-même : l'usager décide en l'adoptant.)
        remplacer(cfg, ancien, f)
    structure.journaliser(cfg.cerveau, f"élément IA ({genre}, v{version})", rel, source)
    return {"chemin": rel, "etat": "a_essayer", "version": version, "alerte": bool(alertes), "nouveau": True}


def _ajouter_source(f: Path, source: str, fiche_rel: str) -> None:
    e, _ = lire_entete(f)
    autres = list(e.get("autres_sources") or [])
    if source and source not in autres and source != e.get("source"):
        autres.append(source)
        _maj_entete(f, autres_sources=autres)


def _paquet(f: Path) -> Path | None:
    """Le paquet (.skill, .zip) gardé à côté d'un skill à toi, s'il y en a un."""
    nom = str(lire_entete(f)[0].get("paquet") or "")
    if not nom or "/" in nom or "\\" in nom:
        return None
    p = f.parent / nom
    return p if p.is_file() else None


def _corps_perso(an: dict, lu, alertes: list[str], paquet: str) -> str:
    """Mode d'emploi en haut (écrit par l'IA), puis le contenu exact donné par l'usager."""
    aujourd = date.today().isoformat()
    m = [tl("> [!info] Ajouté par toi le {0}. Le programme ne l'installe et ne l'exécute jamais : il reste « à essayer » "
            "tant que tu ne l'as pas adopté.", aujourd)]
    if alertes:
        m.append(tl("> [!danger] Signes de consigne piégée : {0}. Vérifie avant toute adoption.", "; ".join(alertes)))
    if an.get("secours"):
        m.append(tl("> [!note] L'IA n'a pas pu écrire le mode d'emploi : rangé d'après sa forme seulement. "
                    "Tu peux le déplacer depuis la boîte à outils."))
    if an.get("resume"):
        m += ["", tl("## À quoi ça sert"), "", an["resume"]]
    if an.get("quand"):
        m += ["", tl("## Quand t'en servir"), "", an["quand"]]
    if an.get("etapes"):
        m += ["", tl("## Comment t'en servir"), ""] + [f"{i}. {e}" for i, e in enumerate(an["etapes"], 1)]
    if an.get("variables"):
        m += ["", tl("## À remplir avant"), ""]
        m += [f"- `{v['nom'].replace('`', '')}`" + (f" : {v['role']}" if v.get("role") else "") for v in an["variables"]]
    if an.get("exemple"):
        m += ["", tl("## Exemple"), "", "\n".join("> " + l for l in an["exemple"].splitlines())]
    m += ["", tl("## Contenu"), "", _bloc(lu.texte)]
    if lu.fichiers:
        m += ["", tl("## Fichiers du skill"), ""] + [f"- `{n}`" for n in lu.fichiers[:60]]
        if len(lu.fichiers) > 60:
            m.append(tl("- … et {0} autres", len(lu.fichiers) - 60))
        if paquet:
            m += ["", tl("Le paquet complet est gardé à côté, sans être décompressé : [{0}]({0})", paquet)]
    m += ["", tl("## Provenance"), "", tl("- Ajouté par toi le {0}", aujourd)]
    if lu.nom:
        m.append(tl("- Fichier : « {0} »", lu.nom))
    return "\n".join(m)


def ajouter_perso(cfg: Config, an: dict, lu) -> dict:
    """Range un prompt ou un skill donné par l'usager (TASK-087). Même texte déjà rangé : rien de nouveau.
    Retourne {chemin, titre, etat, version, alerte, nouveau}."""
    genre = _genre(an.get("genre"))
    domaine = resoudre_domaine(cfg, genre, an.get("domaine"))
    texte = lu.texte
    for f in _elements(cfg):  # le même contenu, où qu'il soit rangé
        e = lire_entete(f)[0]
        if e.get("type") == "element_ia" and e.get("etat") != "remplace" and _normal(contenu(f)) == _normal(texte):
            return {"chemin": f.relative_to(cfg.cerveau).as_posix(), "titre": str(e.get("titre") or f.stem),
                    "etat": e.get("etat"), "version": e.get("version", 1), "alerte": bool(e.get("alerte")),
                    "nouveau": False}
    alertes = signaux(texte)
    nom = slug(an["titre"]) or "outil"
    ancien = next((f for f in _elements(cfg)
                   if f.relative_to(cfg.cerveau).parts[1] == GENRES[genre]
                   and re.sub(r"-v\d+$", "", f.stem) == nom
                   and lire_entete(f)[0].get("etat") != "remplace"), None)
    version = int(lire_entete(ancien)[0].get("version") or 1) + 1 if ancien is not None else 1
    dossier = cfg.cerveau / RACINE / GENRES[genre] / domaine
    f = dossier / (f"{nom}.md" if version == 1 else f"{nom}-v{version}.md")
    i = 2
    while f.exists():
        f = dossier / f"{nom}-{i}.md"
        i += 1
    paquet = ""
    if lu.archive is not None:
        dossier.mkdir(parents=True, exist_ok=True)
        p = dossier / f"{f.stem}{lu.archive.suffix.lower()}"
        shutil.copy2(lu.archive, p)
        paquet = p.name
    from .graphe import nom_affiche
    entete = {
        "titre": an["titre"],
        "type": "element_ia",
        "genre": genre,
        "domaine": domaine,
        "origine": "perso",
        "etat": "a_essayer",
        "complet": True,
        "version": version,
        "alerte": alertes,
        "resume": an.get("resume", ""),
        "sous_categorie": f"{tl(LIBELLES[genre])} · {nom_affiche(domaine)}",
        "fiche": "",
        "source": "",
        "fichier_origine": lu.nom,
        "paquet": paquet,
        "date_ajout": date.today().isoformat(),
        "verifie_le": "",
        "mots_cles": list(dict.fromkeys([tl(LIBELLES[genre]).lower(), domaine.lower().replace("_", " ")]
                                        + [m.lower() for m in an.get("mots_cles", [])]))[:12],
    }
    if ancien is not None:
        entete["remplacera"] = ancien.relative_to(cfg.cerveau).as_posix()
    _ecrire(f, entete, an["titre"], _corps_perso(an, lu, alertes, paquet))
    rel = f.relative_to(cfg.cerveau).as_posix()
    if ancien is not None and lire_entete(ancien)[0].get("etat") != "adopte" and not alertes:
        remplacer(cfg, ancien, f)
    structure.journaliser(cfg.cerveau, f"élément IA à toi ({genre}, v{version})", rel, lu.nom)
    return {"chemin": rel, "titre": an["titre"], "etat": "a_essayer", "version": version, "alerte": bool(alertes),
            "nouveau": True}


def remplacer(cfg: Config, ancien: Path, nouveau: Path) -> Path:
    """Range l'ancienne version dans les remplacées (rien n'est supprimé)."""
    rel = ancien.relative_to(cfg.cerveau)
    dest_dir = cfg.cerveau / REMPLACES / Path(*rel.parts[1:-1])
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / ancien.name
    i = 2
    while dest.exists():
        dest = dest_dir / f"{ancien.stem}-{i}{ancien.suffix}"
        i += 1
    _maj_entete(ancien, etat="remplace", remplace_par=nouveau.relative_to(cfg.cerveau).as_posix(),
                remplace_le=date.today().isoformat())
    paquet = _paquet(ancien)
    shutil.move(str(ancien), str(dest))
    if paquet is not None:  # le paquet d'un skill à toi (TASK-087) suit son élément
        cible = dest.parent / f"{dest.stem}{paquet.suffix}"
        shutil.move(str(paquet), str(cible))
        _maj_entete(dest, paquet=cible.name)
    _maj_entete(nouveau, remplacera="")
    structure.journaliser(cfg.cerveau, "élément IA remplacé", dest.relative_to(cfg.cerveau).as_posix(), rel.as_posix())
    return dest


def element_valide(cfg: Config, chemin: str) -> Path | None:
    """Chemin relatif -> élément, seulement s'il est bien un élément de la boîte, dans le cerveau."""
    try:
        racine = (cfg.cerveau / RACINE).resolve()
        f = (cfg.cerveau / chemin).resolve()
        f.relative_to(racine)
    except (ValueError, OSError):
        return None
    return f if f.suffix.lower() == ".md" and f.is_file() else None


def _mois_ecoules(iso: str) -> int | None:
    try:
        d = date.fromisoformat(str(iso))
    except ValueError:
        return None
    t = date.today()
    return (t.year - d.year) * 12 + t.month - d.month - (t.day < d.day)


def lister(cfg: Config) -> list[dict]:
    fraicheur = int(cfg.data.get("boite", {}).get("fraicheur_mois", 6))
    sortie = []
    for f in _elements(cfg):
        e, _ = lire_entete(f)
        if e.get("type") != "element_ia":
            continue
        age = _mois_ecoules(e.get("verifie_le") or e.get("date_ajout") or "")
        sortie.append({
            "chemin": f.relative_to(cfg.cerveau).as_posix(),
            "titre": str(e.get("titre") or f.stem),
            "genre": _genre(e.get("genre")),
            "domaine": str(e.get("domaine") or f.parent.name),
            "etat": e.get("etat") if e.get("etat") in ETATS else "a_essayer",
            "complet": e.get("complet") is True,
            "version": int(e.get("version") or 1),
            "alerte": list(e.get("alerte") or []),
            "fiche": str(e.get("fiche") or ""),
            "date": str(e.get("date_ajout") or ""),
            "verifie_le": str(e.get("verifie_le") or ""),
            "remplacera": str(e.get("remplacera") or ""),
            "sources": [str(s) for s in (e.get("sources_citees") or []) if str(s).startswith("https://")],
            "a_reverifier": e.get("etat") == "adopte" and fraicheur > 0 and age is not None and age >= fraicheur,
            "origine": "perso" if e.get("origine") == "perso" else "video",
            "resume": str(e.get("resume") or ""),
            "paquet": str(e.get("paquet") or ""),
        })
    ordre = {g: i for i, g in enumerate(GENRES)}
    sortie.sort(key=lambda x: (ordre[x["genre"]], x["domaine"], x["titre"].lower(), x["version"]))
    return sortie


def adopter(cfg: Config, f: Path, confirmer_alerte: bool = False) -> dict:
    """L'usager adopte l'élément. Un prompt adopté devient un réflexe. Retourne ce qui a été fait."""
    from . import reflexes
    e, _ = lire_entete(f)
    if e.get("alerte") and not confirmer_alerte:
        raise PermissionError(tl("Cet élément porte des signes de consigne piégée : confirme après l'avoir lu."))
    if _genre(e.get("genre")) == "prompt" and not confirmer_alerte:
        # les motifs de détection ne sont qu'indicatifs : un prompt devient un réflexe seulement après lecture
        raise PermissionError(tl("Un prompt adopté devient une consigne donnée à ton agent : lis-le, puis confirme."))
    aujourd = date.today().isoformat()
    _maj_entete(f, etat="adopte", adopte_le=aujourd, verifie_le=aujourd)
    fait = {"adopte": True, "reflexe": False, "remplace": ""}
    ancien_rel = str(e.get("remplacera") or "")
    if ancien_rel:
        ancien = element_valide(cfg, ancien_rel)
        if ancien is not None and ancien != f.resolve():
            fait["remplace"] = remplacer(cfg, ancien, f).relative_to(cfg.cerveau).as_posix()
    if _genre(e.get("genre")) == "prompt":
        origine = "ajouté par l'usager" if e.get("origine") == "perso" else "tiré d'une vidéo"
        texte = f"Lis et applique le prompt {f.resolve()} ({origine}, adopté le {aujourd})."
        liste = reflexes.lister()
        if not any(str(f.resolve()) in r["texte"] for r in liste):
            liste.append({"titre": str(e.get("titre") or f.stem)[:80], "texte": texte, "source": "Boîte à outils IA"})
            reflexes.enregistrer(liste)
            fait["reflexe"] = True
    structure.journaliser(cfg.cerveau, "élément IA adopté", f.relative_to(cfg.cerveau).as_posix(), "")
    return fait


def retirer_adoption(cfg: Config, f: Path) -> None:
    _maj_entete(f, etat="a_essayer")
    structure.journaliser(cfg.cerveau, "élément IA remis à essayer", f.relative_to(cfg.cerveau).as_posix(), "")


def reverifie(cfg: Config, f: Path) -> None:
    _maj_entete(f, verifie_le=date.today().isoformat())


# ------------------------------------------------------------------ ménage du classement (TASK-017)
SEUIL_SEPARER = 15  # au-delà, un domaine est signalé comme « à séparer »


def _proches(a: str, b: str) -> bool:
    from difflib import SequenceMatcher
    ta, tb = set(a.split("_")), set(b.split("_"))
    if a.startswith(b + "_") or b.startswith(a + "_") or (ta & tb and (ta <= tb or tb <= ta)):
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.8


def menage(cfg: Config) -> dict:
    """Propositions (rien n'est déplacé) : fusions de domaines presque pareils, domaines trop gros."""
    elements = [e for e in lister(cfg) if e["etat"] != "remplace"]
    fusions, separer = [], []
    for genre in GENRES:
        compte: dict[str, int] = {}
        for e in elements:
            if e["genre"] == genre:
                compte[e["domaine"]] = compte.get(e["domaine"], 0) + 1
        for d in domaines(cfg, genre):
            compte.setdefault(d, 0)
        noms = sorted(compte)
        for i, a in enumerate(noms):
            for b in noms[i + 1:]:
                if _proches(a, b):
                    source, cible = sorted((a, b), key=lambda d: (compte[d], -len(d)))
                    fusions.append({"genre": genre, "libelle": tl(LIBELLES[genre]), "source": source, "cible": cible,
                                    "elements": compte[source]})
        for d, n in compte.items():
            if n >= SEUIL_SEPARER:
                separer.append({"genre": genre, "libelle": tl(LIBELLES[genre]), "domaine": d, "elements": n})
    return {"fusions": fusions, "separer": separer}


def fusionner(cfg: Config, genre: str, source: str, cible: str) -> dict:
    """Déplace les éléments du domaine `source` dans `cible` (même genre). Journalisé; réflexes suivis."""
    from . import reflexes
    genre = _genre(genre)
    base = cfg.cerveau / RACINE / GENRES[genre]
    if source == cible or source not in domaines(cfg, genre) or not nom_propre(cible) == cible:
        raise ValueError(tl("Domaines invalides."))
    d_src, d_cib = base / source, base / cible
    d_cib.mkdir(exist_ok=True)
    deplaces: dict[str, str] = {}
    for f in sorted(d_src.glob("*.md")):
        dest = d_cib / f.name
        i = 2
        while dest.exists():
            dest = d_cib / f"{f.stem}-{i}{f.suffix}"
            i += 1
        ancien_abs = str(f.resolve())
        paquet = _paquet(f)
        shutil.move(str(f), str(dest))
        _maj_entete(dest, domaine=cible)
        if paquet is not None:
            p_dest = d_cib / f"{dest.stem}{paquet.suffix}"
            shutil.move(str(paquet), str(p_dest))
            _maj_entete(dest, paquet=p_dest.name)
        deplaces[f.relative_to(cfg.cerveau).as_posix()] = dest.relative_to(cfg.cerveau).as_posix()
        deplaces[ancien_abs] = str(dest.resolve())
    for f in _elements(cfg):  # les liens « remplacera » suivent
        r = str(lire_entete(f)[0].get("remplacera") or "")
        if r in deplaces:
            _maj_entete(f, remplacera=deplaces[r])
    liste, change = reflexes.lister(), False
    for r in liste:
        for vieux, neuf in deplaces.items():
            if vieux.startswith("/") or re.match(r"^[A-Za-z]:", vieux):
                if vieux in r["texte"]:
                    r["texte"], change = r["texte"].replace(vieux, neuf), True
    if change:
        reflexes.enregistrer(liste)
    try:
        d_src.rmdir()  # seulement s'il est vide
    except OSError:
        pass
    structure.journaliser(cfg.cerveau, f"domaines fusionnés ({genre})", f"{RACINE}/{GENRES[genre]}/{cible}", source)
    return {"deplaces": len([k for k in deplaces if not (k.startswith("/") or re.match(r"^[A-Za-z]:", k))])}
