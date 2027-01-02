"""Partage avec les IA (TASK-108) : ce qu'une autre IA (Claude, ChatGPT…) peut lire et écrire dans le cerveau.

Règles :
- **Rien n'est partagé par défaut.** L'usager coche, dans Réglages, les sujets du cerveau et les lobes (ou seulement
  certains de leurs dossiers) qu'une IA peut voir. Ce qui n'est pas coché n'existe pas pour elle : la recherche ne
  le trouve pas, la lecture le refuse, la liste ne le nomme pas.
- **L'écriture est à part** : sujet par sujet, et seulement des fiches NEUVES, au modèle de fiche de ReelCortex
  (TASK-153 : même guide d'écriture, même mise en page; l'auteur est noté dans l'entête et dans Évolution). Un lobe n'est jamais écrit (règle d'or des lobes).
- **Modifier est un deuxième oui** (TASK-145), pour les sujets ouverts à l'écriture : l'ancienne version est gardée et l'usager
  peut revenir en arrière. Une IA n'efface jamais une fiche.
- Le choix vit dans le cerveau : `.s2b/partage_ia.json`. Un fichier abîmé vaut « rien de partagé ».
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from datetime import date
from pathlib import Path

from . import consigne, ecriture, graphe, lecture_images, lobes, recherche_ia
from .config import Config, identite_cerveau
from .fiches import _yaml, decouper_entete, ecrire
from .langue import t
from .recherche import FICHIERS_SPECIAUX, Index, fiches_du_cerveau, normaliser, separer_transcription
from .sous_categories import nom_propre
from .telechargement import Video
from .transcription import Transcription

FICHIER = "partage_ia.json"
_verrou = threading.RLock()
VIDE = {"categories": [], "ecriture": [], "lobes": {}, "modifier": False, "organiser": False, "tout": False}
AVIS_IMAGE = ("Texte lu par reconnaissance dans une image : il peut contenir des erreurs. Vérifie l'original avant de citer "
              "une date, un montant ou un nom.")
TOUT = "*"   # dans « lobes » : le lobe entier

# Le modèle de fiche qu'une IA doit remplir (limites en caractères)
MODELE = {
    "titre": (3, 150), "resume": (10, 600), "contenu_markdown": (30, 60_000),
    "mots_cles": (1, 15), "questions": (0, 10), "synonymes": (0, 15),
}
TYPES = consigne.TYPES  # les mêmes que ReelCortex; une IA qui a gardé l'ancienne liste est encore comprise
ANCIENS_TYPES = {"tutoriel": "technique", "explication": "information", "liste": "information", "notes": "information", "autre": "information"}
MINIMUM_IA = {"mots_cles": 5, "questions": 3}  # demandé aux IA branchées : sans ça, leurs fiches se retrouvent moins bien que les autres


# Ce qu'on attend d'une IA qui ajoute (TASK-153). Elle les reçoit avec le modèle de fiche; le reste est imposé par le code.
REGLES = (
    "Ajoute ou modifie seulement quand l'usager le demande. Tu peux le proposer, puis attendre sa réponse.",
    "Cherche d'abord si une fiche en parle déjà. Si oui, dis-le-lui : mieux vaut compléter une fiche que d'en créer une deuxième.",
    "Une fiche, un seul sujet, écrite selon « guide_d_ecriture » : elle doit ressembler en tout point à celles de ReelCortex.",
    "Écris ce que l'usager t'a dit ou ce que tu as vérifié, sans rien inventer.",
    "Donne la source (« source ») quand il y en a une.",
    "Jamais de mot de passe, de clé, de numéro de carte ni de renseignement privé sur quelqu'un d'autre.",
    "Aucun sujet ne convient ? Propose à l'usager une catégorie neuve et large, puis crée-la s'il dit oui (« peut_organiser » doit être vrai).",
    "Ensuite, dis à l'usager le titre de la fiche et son sujet. Tu ne peux rien effacer pour de bon.",
)
RESSEMBLANCE = 0.75  # part des mots importants en commun à partir de laquelle l'IA doit d'abord lire l'autre fiche


class Refus(ValueError):
    """Demande hors du partage ou fiche qui ne suit pas le modèle : le message dit pourquoi."""


# ------------------------------------------------------------------ le choix de l'usager
def _fichier(cfg: Config) -> Path:
    return cfg.interne / FICHIER


def lire(cfg: Config) -> dict:
    try:
        return _choix(cfg)
    except OSError:  # illisible à l'instant : rien n'est partagé, plutôt que trop
        return json.loads(json.dumps(VIDE))


def _choix(cfg: Config) -> dict:
    try:
        d = json.loads(ecriture.lire_ou_rien(_fichier(cfg)) or b"{}")
    except ValueError:
        return json.loads(json.dumps(VIDE))
    if not isinstance(d, dict):
        return json.loads(json.dumps(VIDE))
    tout = d.get("tout") is True  # tous les sujets, même ceux qui n'existent pas encore (TASK-154)
    cats = list(cfg.categories) if tout else [c for c in d.get("categories", []) if isinstance(c, str) and c in cfg.categories]
    ecr = list(cats) if tout else [c for c in d.get("ecriture", []) if isinstance(c, str) and c in cats]
    connus = {l["id"] for l in lobes.lister(cfg) if l.get("ia_peut_lire", True)}  # « local seulement » : jamais partagé
    lb = {}
    for ident, dossiers in (d.get("lobes") or {}).items():
        if ident in connus and isinstance(dossiers, list):
            propres = sorted({str(x).strip("/") for x in dossiers if isinstance(x, str) and str(x).strip("/")})
            if propres:
                lb[ident] = [TOUT] if TOUT in propres else propres
    return {"categories": cats, "ecriture": ecr, "lobes": lb, "modifier": d.get("modifier") is True, "organiser": d.get("organiser") is True, "tout": tout}


class Depasse(Refus):
    """Le choix a changé depuis que cet écran l'a lu : rien n'est enregistré."""


def marque(cfg: Config) -> str:
    """Change avec le choix et avec le cerveau ouvert : un écran resté ouvert ne recoche pas ce qui a été décoché ailleurs."""
    try:
        contenu = _fichier(cfg).read_bytes()
    except OSError:
        contenu = b""
    return hashlib.sha256(identite_cerveau(cfg.cerveau).encode() + b"\0" + contenu).hexdigest()[:20]


def regler(cfg: Config, categories=None, ecriture=None, lobes_partages=None, modifier=None, organiser=None, tout=None, vu: str | None = None) -> dict:
    """Remplace le choix (seulement les champs donnés). Ce qui est inconnu est ignoré, jamais ajouté."""
    with _verrou:
        if vu is not None and vu != marque(cfg):
            raise Depasse(t("Ce choix a changé dans une autre fenêtre. Voici le vrai : recommence si tu veux le changer."))
        return _regler(cfg, categories, ecriture, lobes_partages, modifier, organiser, tout)


def ouvrir(cfg: Config, sujet: str) -> None:
    """Un sujet qu'une IA vient de créer avec l'accord de l'usager : elle y lit et y écrit."""
    with _verrou:
        d = _choix(cfg)
        _regler(cfg, [*d["categories"], sujet], [*d["ecriture"], sujet], None, None, None, None)


def _regler(cfg: Config, categories, ecrire, lobes_partages, modifier, organiser, tout) -> dict:
    d = _choix(cfg)  # illisible : une erreur, jamais un choix vide réécrit par-dessus le vrai
    if categories is not None:
        d["categories"] = [c for c in categories if c in cfg.categories]
    if ecrire is not None:
        d["ecriture"] = list(ecrire)
    if lobes_partages is not None:
        prives = [l["nom"] for l in lobes.lister(cfg) if lobes_partages.get(l["id"]) and not l.get("ia_peut_lire", True)]
        if prives:
            raise Refus(t("« {0} » est réglé « local seulement ». Change d'abord ce choix dans Réglages › Cerveaux.", prives[0]))
        d["lobes"] = dict(lobes_partages)
    if modifier is not None:
        d["modifier"] = modifier is True
    if organiser is not None:
        d["organiser"] = organiser is True
    if tout is not None:
        d["tout"] = tout is True
    d["ecriture"] = [c for c in d["ecriture"] if c in d["categories"]]  # écrire suppose lire
    f = _fichier(cfg)
    f.parent.mkdir(parents=True, exist_ok=True)
    ecriture.remplacer(f, json.dumps(d, ensure_ascii=False, indent=1))
    return lire(cfg)


def rien_de_partage(p: dict) -> bool:
    return not p["categories"] and not p["lobes"]


def _lobe_permis(p: dict, ident: str, chemin: str) -> bool:
    dossiers = p["lobes"].get(ident)
    if not dossiers:
        return False
    if TOUT in dossiers:
        return True
    return any(chemin == d or chemin.startswith(d + "/") for d in dossiers)


# ------------------------------------------------------------------ ce que l'IA peut faire
# `p` : le choix à respecter. Par défaut, celui de l'usager; une IA à distance en voit parfois moins (`mes_ia.partage`).
def apercu(cfg: Config, p: dict | None = None) -> dict:
    """Ce qui est partagé : sujets (avec le nombre de fiches) et lobes; rien d'autre n'est nommé."""
    p = p or lire(cfg)
    compte: dict[str, int] = {}
    sous: dict[str, dict[str, int]] = {}
    for rel, e in graphe.entetes(cfg) if p["categories"] else ():
        cat = rel.split("/")[0]
        if cat in p["categories"]:
            compte[cat] = compte.get(cat, 0) + 1
            if s := nom_propre(e.get("sous_categorie")):
                sous.setdefault(cat, {})[s] = sous.get(cat, {}).get(s, 0) + 1
    sujets = [{"sujet": c, "description": cfg.categories.get(c, ""), "fiches": compte.get(c, 0), "ecriture": c in p["ecriture"],
               **({"sous_categories": sorted(sous[c], key=lambda x: -sous[c][x])[:12]} if c in sous else {})} for c in p["categories"]]
    lb = []
    for l in lobes.lister(cfg):
        if l["id"] in p["lobes"]:
            lb.append({"lobe": l["id"], "nom": l["nom"],
                       "dossiers": "tout" if TOUT in p["lobes"][l["id"]] else p["lobes"][l["id"]]})
    return {"cerveau": cfg.cerveau.name if sujets else "", "sujets": sujets, "lobes": lb,
            "ecriture_possible": [c for c in p["ecriture"]],
            "modification_possible": [c for c in p["ecriture"] if p["modifier"]],
            "peut_organiser": bool(p.get("organiser")),
            "regles": list(REGLES), "modele_de_fiche": modele(),
            "guide_d_ecriture": consigne.guide_pour_une_ia(str(cfg["general"].get("langue_fiches") or "français"), str(cfg["general"].get("region") or ""))
            if p["ecriture"] else ""}


def modele() -> dict:
    return {"champs_obligatoires": ["sujet", "type", "titre", "resume", "contenu_markdown", "mots_cles", "questions"],
            "champs_facultatifs": ["sous_categorie", "synonymes", "source", "auteur", "quantites_estimees", "fiabilite"],
            "limites": {k: {"min": MINIMUM_IA.get(k, a), "max": b} for k, (a, b) in MODELE.items()},
            "types": list(TYPES)}


def _cible(cfg: Config, p: dict, dans: str) -> tuple[list[str], list[str]]:
    """(sujets, lobes) visés par « dans » : le cerveau, un sujet ou un lobe, par son nom ou son id. Partagés seulement."""
    def simple(x: str) -> str:
        return " ".join(m for m in re.findall(r"[^\W_]+", normaliser(x)) if not m.isdigit())
    voulu = simple(dans)
    lb = {l["id"]: simple(l["nom"]) for l in lobes.lister(cfg) if l["id"] in p["lobes"]}
    cats = {c: simple(c) for c in p["categories"]}
    if dans.strip() in lb:
        return [], [dans.strip()]
    exacts = ([c for c, x in cats.items() if voulu and x == voulu], [i for i, x in lb.items() if voulu and x == voulu])
    if any(exacts):
        return exacts
    if voulu and voulu in ("cerveau", "fiches", "mes fiches", "mon cerveau", simple(cfg.cerveau.name)) and cats:
        return list(cats), []
    mots = set(voulu.split()) - {"cerveau", "de", "du", "le", "la", "a", "mon", "dossier"}
    proches = ([c for c, x in cats.items() if mots and mots <= set(x.split())],
               [i for i, x in lb.items() if mots and mots <= set(x.split())])
    if any(proches):
        return proches
    noms = [cfg.cerveau.name] * bool(cats) + [l["nom"] for l in lobes.lister(cfg) if l["id"] in lb] + list(cats)
    raise Refus(f"« {dans[:80]} » n'est pas partagé ou n'existe pas. Possible : {', '.join(noms) or 'rien de partagé'}")


def rechercher(cfg: Config, requete: str, n: int = 10, dans: str = "", p: dict | None = None) -> dict:
    """Résultats et compte par cerveau, seulement dans ce qui est partagé (et dans « dans », s'il est donné)."""
    p = p or lire(cfg)
    if rien_de_partage(p):
        return {"resultats": [], "trouves": []}
    cats, ids = _cible(cfg, p, dans) if dans.strip() else (p["categories"], list(p["lobes"]))
    return recherche_ia.rechercher(cfg, requete, max(1, min(int(n or 10), 30)), cats, ids,
                                   lambda ident, chemin: _lobe_permis(p, ident, chemin))


def chercher(cfg: Config, requete: str, n: int = 10, dans: str = "") -> list[dict]:
    return rechercher(cfg, requete, n, dans)["resultats"]


def _fiche_valide(cerveau: Path, f: Path) -> bool:
    """Une vraie fiche du cerveau (mêmes règles que l'index) : pas une image, pas un fichier spécial, pas un lien."""
    try:
        rel = f.relative_to(cerveau)
        if (f.is_symlink() or not f.is_file() or f.suffix != ".md" or rel.parts[0].startswith((".", "00_"))
                or f.name in FICHIERS_SPECIAUX or "img" in rel.parts):
            return False
        return f.resolve().relative_to(cerveau.resolve()) == rel
    except (ValueError, OSError):
        return False


def _page(texte: str, debut: int, maximum: int) -> dict:
    """Un morceau du texte; « suite » est la valeur de « debut » à donner pour lire la suite."""
    fin = debut + maximum
    return {"contenu": texte[debut:fin], "tronque": len(texte) > fin, **({"suite": fin} if len(texte) > fin else {})}


def _fiche_partagee(cfg: Config, p: dict, ident: str) -> Path:
    rel = ident[len("fiche:"):]
    parties = Path(rel).parts
    if not parties or parties[0] not in p["categories"] or ".." in parties or Path(rel).is_absolute():
        raise Refus("cette fiche n'est pas partagée")
    f = cfg.cerveau / rel
    if not _fiche_valide(cfg.cerveau, f) or not _nom_exact(cfg.cerveau, rel):
        raise Refus("fiche introuvable : donne l'id exact rendu par la recherche")
    return f


def _nom_exact(cerveau: Path, rel: str) -> bool:
    """Windows et macOS ouvrent « Fiche.md » quand le fichier s'appelle « fiche.md » : la même fiche aurait deux noms, donc deux
    places dans la recherche et deux listes de versions."""
    ici = cerveau
    for partie in rel.split("/"):
        if partie not in os.listdir(ici):
            return False
        ici = ici / partie
    return True


def _modifiable(p: dict, sujet: str, entete: dict) -> bool:
    """Un outil ou un prompt de la boîte à outils est suivi par d'autres IA : il ne se change pas à distance."""
    return p["modifier"] and sujet in p["ecriture"] and entete.get("type") != "element_ia"


def _version(contenu: bytes) -> str:
    return hashlib.sha256(contenu).hexdigest()[:16]


def lire_element(cfg: Config, ident: str, max_caracteres: int = 40_000, debut: int = 0, p: dict | None = None) -> dict:
    p = p or lire(cfg)
    debut = max(0, int(debut or 0))
    if not isinstance(ident, str) or len(ident) > 1100:
        raise Refus("identifiant invalide")
    if ident.startswith("fiche:"):
        f = _fiche_partagee(cfg, p, ident)
        brut = f.read_bytes()
        e, corps = decouper_entete(brut.decode("utf-8", errors="replace").replace("\r\n", "\n"))
        sujet = f.relative_to(cfg.cerveau).parts[0]
        corps = separer_transcription(corps)[0]  # la transcription brute n'est jamais donnée
        return {"id": ident, "titre": e.get("titre", f.stem), "sujet": sujet, "resume": e.get("resume", ""),
                "mots_cles": e.get("mots_cles", []), "source": e.get("source", ""), "date_ajout": e.get("date_ajout", ""),
                "version": _version(brut), "modifiable": _modifiable(p, sujet, e),
                **_page(corps.strip(), debut, max_caracteres)}
    if ident.startswith("lobe:"):
        _, lid, chemin = (ident.split(":", 2) + ["", ""])[:3]
        if not _lobe_permis(p, lid, chemin):
            raise Refus("ce document n'est pas partagé")
        l = lobes.trouver(cfg, lid)
        doc = lobes.document(cfg, l, chemin, max_caracteres=lobes.MAX_CARACTERES) if l else None
        if not doc:
            raise Refus("document introuvable")
        return {"id": ident, "titre": doc["titre"], "sujet": doc["lobe_nom"],
                **({"lu_dans_une_image": AVIS_IMAGE} if lecture_images.est_lu(cfg, lid, chemin) else {}), **_page(doc["texte"], debut, max_caracteres)}
    raise Refus("identifiant inconnu : utilise un « id » rendu par la recherche")


def _sans_html(texte: str) -> str:
    """Ni HTML ni script dans une fiche écrite par une IA, peu importe la longueur de la balise. Ce qui reste d'une balise mal
    formée n'en est plus une : « <a » devient « < a »."""
    return re.sub(r"<(?=[A-Za-z/!?])", "< ", re.sub(r"<[A-Za-z/!?][^<>]*>", "", texte))


def _auteur(nom: str) -> str:
    return re.sub(r"[^\w .()-]", "", str(nom or "une IA"))[:60] or "une IA"


def _texte_du_modele(champs: dict, cle: str) -> str:
    v = champs.get(cle)
    v = "" if v is None else str(v).strip()
    a, b = MODELE[cle]
    if not a <= len(v) <= b:
        raise Refus(f"« {cle} » doit faire entre {a} et {b} caractères (il en a {len(v)})")
    return v


def _liste_du_modele(champs: dict, cle: str) -> list[str]:
    v = champs.get(cle) or []
    if isinstance(v, str):
        v = [x.strip() for x in v.split(",")]
    if not isinstance(v, list):
        raise Refus(f"« {cle} » doit être une liste")
    v = [str(x).strip()[:120] for x in v if str(x).strip()]
    a, b = MODELE[cle]
    if not a <= len(v) <= b:
        raise Refus(f"« {cle} » doit contenir entre {a} et {b} éléments (il en a {len(v)})")
    return v


def modifier_fiche(cfg: Config, champs: dict, auteur: str, p: dict | None = None) -> dict:
    """Change une partie d'une fiche, dans un sujet où l'usager le permet. L'ancienne version est gardée (`versions`).

    Le texte à remplacer est donné mot pour mot, et `version` est celle de la dernière lecture : une fiche changée entre-temps
    n'est pas touchée. La transcription brute n'est ni donnée ni changée."""
    from . import evolution, versions

    p = p or lire(cfg)
    ident = champs.get("id")
    if not isinstance(ident, str) or not ident.startswith("fiche:") or len(ident) > 1100:
        raise Refus("seule une fiche du cerveau peut être modifiée : donne l'id rendu par la recherche")
    f = _fiche_partagee(cfg, p, ident)
    rel = f.relative_to(cfg.cerveau).as_posix()
    avant = f.read_bytes()
    try:
        texte = avant.decode("utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError:
        raise Refus("cette fiche n'est pas lisible au complet : elle n'est pas modifiée")
    e, corps = decouper_entete(texte)
    if not _modifiable(p, rel.split("/")[0], e) or not e:
        raise Refus("l'usager n'a pas permis de modifier cette fiche (ReelCortex, Réglages › IA)")
    if str(champs.get("version") or "") != _version(avant):
        raise Refus("la fiche a changé depuis ta lecture, ou « version » manque : relis-la avec cerveau_lire, puis recommence")

    marque = "\0transcription\0"
    brute = separer_transcription(corps)[1]
    visible = corps.replace(brute, marque, 1) if brute else corps
    remplacements = champs.get("remplacements") or []
    if not isinstance(remplacements, list) or len(remplacements) > 30 or not all(isinstance(r, dict) for r in remplacements):
        raise Refus("« remplacements » doit être une liste d'au plus 30 paires {ancien, nouveau}")
    for r in remplacements:
        ancien, nouveau = str(r.get("ancien") or "").replace("\r\n", "\n"), _sans_html(str(r.get("nouveau") or ""))
        n = visible.count(ancien) if ancien.strip() and "\0" not in ancien else 0
        if n != 1:
            raise Refus(f"« ancien » doit se trouver une seule fois dans la fiche, mot pour mot (trouvé {n} fois) : {ancien[:80]}")
        visible = visible.replace(ancien, nouveau.replace("\0", ""))
    ajout = _sans_html(str(champs.get("ajouter") or "")).replace("\0", "").strip()
    if ajout:
        place = visible.rfind("\n---\n")  # avant la ligne de la source
        place = place if place >= 0 else visible.find(marque) if brute else len(visible)
        visible = f"{visible[:place].rstrip()}\n\n{ajout}\n{visible[place:]}"
    neufs = {}
    for cle in ("titre", "resume"):
        if champs.get(cle) is not None:
            neufs[cle] = " ".join(_sans_html(_texte_du_modele(champs, cle)).split())
            vieux, tete = str(e.get(cle) or ""), "# " if cle == "titre" else "> "
            if vieux and visible.count(f"\n{tete}{vieux}\n") == 1:
                visible = visible.replace(f"\n{tete}{vieux}\n", f"\n{tete}{neufs[cle]}\n")
    for cle, champ in (("mots_cles", "mots_cles"), ("questions", "questions"), ("synonymes", "aliases")):
        if champs.get(cle) is not None:
            neufs[champ] = _liste_du_modele(champs, cle)
    if len(visible) > 2 * MODELE["contenu_markdown"][1]:
        raise Refus("la fiche deviendrait trop longue")
    corps_neuf = visible.replace(marque, brute, 1) if brute else visible
    if corps_neuf == corps and all(e.get(k) == v for k, v in neufs.items()):
        raise Refus("rien ne change dans cette fiche")
    par = _auteur(auteur)
    entete = {**e, **neufs, "modifie_par": par, "modifie_le": date.today().isoformat()}
    neuf = "\n".join(["---"] + [f"{k}: {_yaml(v)}" for k, v in entete.items()] + ["---"]) + corps_neuf
    if not versions.remplacer(cfg, rel, neuf, avant, par):
        raise Refus("la fiche a changé à l'instant : relis-la avec cerveau_lire, puis recommence")
    idx = Index(cfg.interne / "index.sqlite")
    try:
        idx.ajouter(cfg.cerveau, f)
    finally:
        idx.db.close()
    evolution.evenement(cfg, "ia_modifie", texte=t("{0} a modifié « {1} »", par, entete.get("titre") or f.stem), chemin=rel)
    return {"id": ident, "titre": entete.get("titre") or f.stem, "version": _version(f.read_bytes()),
            "ancienne_version": "gardée : l'usager peut revenir en arrière depuis la fiche"}


def refuser_doublon(cfg: Config, champs: dict, p: dict | None = None) -> None:
    """Une IA n'ajoute pas ce qui est déjà là. Même titre : refusé. Fiche très ressemblante : refusé tant que l'IA n'a pas dit
    l'avoir lue (« differente »). Seules les fiches partagées sont comparées et nommées."""
    from . import doublons

    p = p or lire(cfg)
    titre = " ".join(str(champs.get("titre") or "").split())
    mots, synonymes = ([str(x) for x in v][:15] if isinstance(v := champs.get(k), list) else [] for k in ("mots_cles", "synonymes"))
    index = Index(cfg.interne / "index.sqlite")
    try:
        proches = doublons.candidats(cfg, {"titre": titre, "mots_cles": mots, "synonymes": synonymes}, index, RESSEMBLANCE, 10)
    finally:
        index.db.close()
    proches = [x for x in proches if x["chemin"].split("/")[0] in p["categories"]]
    nommer = lambda l: "; ".join(f"« {x['titre']} » (fiche:{x['chemin']})" for x in l[:3])  # noqa: E731
    memes = [x for x in proches if normaliser(x["titre"]) == normaliser(titre)]
    if memes:
        raise Refus(f"une fiche porte déjà ce titre : {nommer(memes)}. Lis-la avec cerveau_lire, puis dis à l'usager ce qui s'y trouve. "
                    "Si la tienne parle d'autre chose, donne-lui un titre qui le montre")
    if proches and champs.get("differente") is not True:
        raise Refus(f"des fiches très ressemblantes existent : {nommer(proches)}. Lis-les avec cerveau_lire. Si la tienne apporte vraiment "
                    "autre chose, recommence avec « differente » à true; sinon, dis à l'usager que c'est déjà dans son cerveau")


def _genre(champs: dict) -> str:
    g = str(champs.get("type") or "").strip().lower()
    g = ANCIENS_TYPES.get(g, g)
    return g if g in TYPES else ""


def _corps_seul(contenu: str, titre: str) -> str:
    """Le contenu sans titre de premier niveau : ReelCortex le met lui-même. Un # au milieu d'un bloc de code n'en est pas un."""
    sortie, code = [], False
    for l in contenu.strip().split("\n"):
        if l.lstrip().startswith(("```", "~~~")):
            code = not code
        elif not code and re.match(r"#\s+\S", l):
            if normaliser(l[1:]).strip() == normaliser(titre).strip():
                continue
            l = f"#{l}"
        sortie.append(l)
    return "\n".join(sortie).strip()


def refuser_mal_formee(champs: dict) -> None:
    """Ce qu'une IA branchée doit donner pour que sa fiche vaille celles de ReelCortex : tout est dit d'un coup, pour un seul nouvel essai."""
    genre, contenu = _genre(champs), str(champs.get("contenu_markdown") or "")
    manque = [] if genre else [f"« type » : un de {', '.join(TYPES)}"]
    for cle, n in MINIMUM_IA.items():
        v = champs.get(cle)
        if (len(v) if isinstance(v, list) else len(str(v or "").split(",")) if v else 0) < n:
            manque.append(f"« {cle} » : au moins {n}")
    if genre != "divertissement" and len(re.findall(r"(?m)^##\s+\S", contenu)) < 2:
        manque.append("« contenu_markdown » : les sections ## prévues pour ce type (au moins deux)")
    numerote, puces = re.search(r"(?m)^\s*1[.)]\s+\S", contenu), re.search(r"(?m)^\s*[-*]\s+\S", contenu)
    if genre in ("recette", "technique") and not numerote:
        manque.append("les étapes en liste numérotée")
    if genre == "recette" and not puces:
        manque.append("les ingrédients en liste à puces, avec leurs quantités")
    if manque:
        raise Refus(f"la fiche ne suit pas encore le guide de ReelCortex. Il manque : {'; '.join(manque)}. Le guide complet est rendu par "
                    "cerveau_partage (« guide_d_ecriture »)")


def ajouter_fiche(cfg: Config, champs: dict, auteur: str, p: dict | None = None) -> dict:
    """Écrit une fiche NEUVE au modèle de ReelCortex, dans un sujet ouvert à l'écriture. Rend son id."""
    from . import evolution

    p = p or lire(cfg)
    sujet = str(champs.get("sujet") or "").strip()
    if sujet not in p["ecriture"]:
        ouverts = ", ".join(p["ecriture"]) or "aucun"
        raise Refus(f"le sujet « {sujet} » n'est pas ouvert à l'écriture (sujets ouverts : {ouverts})" + (
            ". S'il en faut un neuf, propose-le à l'usager : cerveau_creer_categorie" if p.get("organiser") else ""))

    for cle in ("titre", "resume", "contenu_markdown"):  # pas de HTML (ni script) dans une fiche écrite par une IA
        if isinstance(champs.get(cle), str):
            champs = {**champs, cle: _sans_html(champs[cle])}
    titre, resume, contenu = (_texte_du_modele(champs, x) for x in ("titre", "resume", "contenu_markdown"))
    titre, resume = " ".join(titre.split()), " ".join(resume.split())  # une seule ligne
    mots, questions, synonymes = (_liste_du_modele(champs, x) for x in ("mots_cles", "questions", "synonymes"))
    source = str(champs.get("source") or "").strip()[:500]
    if source and not re.match(r"https?://", source):
        source = ""
    auteur = _auteur(auteur)
    ligne = lambda cle, n: " ".join(_sans_html(str(champs.get(cle) or "")).split())[:n]  # noqa: E731
    contenu = _corps_seul(contenu, titre)
    genre = _genre(champs) or "information"
    # mise en page par le même code que les fiches apprises : rien ne les distingue à la lecture (TASK-153)
    f = ecrire(cfg.cerveau, {"titre": titre, "type": genre, "categorie": sujet, "sous_categorie": ligne("sous_categorie", 40), "resume": resume,
                             "mots_cles": mots, "synonymes": synonymes, "questions": questions, "fiabilite": ligne("fiabilite", 600),
                             "quantites_estimees": champs.get("quantites_estimees") is True or (genre == "recette" and "≈" in contenu),
                             "contenu_markdown": contenu, "ajoute_par": auteur},
               Video(Path(), auteur=ligne("auteur", 120)), Transcription(), [], {sujet: ""}, {}, source, cfg["general"].get("langue_fiches"))
    idx = Index(cfg.interne / "index.sqlite")
    try:
        idx.ajouter(cfg.cerveau, f)
    finally:
        idx.db.close()
    evolution.neurone(cfg, f, par=auteur)  # sa trace dans Évolution, et le cerveau ouvert la voit naître
    return {"id": f"fiche:{f.relative_to(cfg.cerveau).as_posix()}", "titre": titre, "sujet": sujet}


# ------------------------------------------------------------------ brancher le connecteur dans les applis d'IA
NOM_CONNECTEUR = "reelcortex"


def commande_connecteur(cfg: Config) -> list[str]:
    """La commande que l'appli d'IA lance : le Python de CE programme (jamais pythonw : il faut l'entrée/sortie)."""
    import sys
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe" and (exe.parent / "python.exe").is_file():
        exe = exe.parent / "python.exe"
    return [str(exe), "-m", "reelcortex", "--cerveau", str(cfg.cerveau), "mcp"]


def configs_claude_desktop() -> list[Path]:
    """Fichiers de réglages de Claude Desktop sur cet ordi (version classique et version du Microsoft Store)."""
    import sys
    maison = Path.home()
    if sys.platform == "win32":
        appdata = Path(os.environ.get("APPDATA") or maison / "AppData" / "Roaming")
        locale = Path(os.environ.get("LOCALAPPDATA") or maison / "AppData" / "Local")
        trouves = [appdata / "Claude"]
        paquets = locale / "Packages"
        if paquets.is_dir():
            trouves += [p / "LocalCache" / "Roaming" / "Claude" for p in paquets.glob("Claude_*") if p.is_dir()]
    elif sys.platform == "darwin":
        trouves = [maison / "Library" / "Application Support" / "Claude"]
    else:
        trouves = [Path(os.environ.get("XDG_CONFIG_HOME") or maison / ".config") / "Claude"]
    return [d / "claude_desktop_config.json" for d in trouves if d.is_dir()]


def _lire_json(f: Path) -> dict | None:
    """None si le fichier existe mais est illisible : on n'écrit jamais par-dessus un fichier qu'on ne comprend pas."""
    if not f.exists():
        return {}
    try:
        d = json.loads(f.read_text(encoding="utf-8") or "{}")
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def etat_claude_desktop(cfg: Config) -> dict:
    fichiers = configs_claude_desktop()
    branche = False
    for f in fichiers:
        d = _lire_json(f) or {}
        if NOM_CONNECTEUR in (d.get("mcpServers") or {}):
            branche = True
    return {"installe": bool(fichiers), "branche": branche,
            "commande": " ".join(f'"{a}"' if " " in a else a for a in commande_connecteur(cfg))}


def brancher_claude_desktop(cfg: Config, retirer: bool = False) -> dict:
    """Ajoute (ou retire) SEULEMENT l'entrée « reelcortex » dans mcpServers; tout le reste du fichier est gardé.
    Une copie du fichier d'avant est laissée à côté (.avant-reelcortex.json), une fois."""
    fichiers = configs_claude_desktop()
    if not fichiers:
        raise Refus(t("Claude Desktop n’est pas trouvé sur cet ordinateur. Installe-le (claude.ai/download), ouvre-le une fois, puis reviens ici."))
    faits = []
    for f in fichiers:
        d = _lire_json(f)
        if d is None:
            raise Refus(t("Le fichier de réglages de Claude Desktop est illisible ({0}). Rien n’a été changé.", f.name))
        serveurs = d.get("mcpServers")
        if serveurs is not None and not isinstance(serveurs, dict):
            raise Refus(t("Les réglages de Claude Desktop ont une forme inattendue. Rien n’a été changé."))
        serveurs = dict(serveurs or {})
        if retirer:
            if NOM_CONNECTEUR not in serveurs:
                continue
            serveurs.pop(NOM_CONNECTEUR)
        else:
            cmd = commande_connecteur(cfg)
            serveurs[NOM_CONNECTEUR] = {"command": cmd[0], "args": cmd[1:]}
        copie = f.with_name("claude_desktop_config.avant-reelcortex.json")
        if f.exists() and not copie.exists():
            copie.write_bytes(f.read_bytes())
        d["mcpServers"] = serveurs
        tmp = f.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(f)
        faits.append(str(f))
    return {**etat_claude_desktop(cfg), "fichiers": faits}


def commande_claude_code(cfg: Config) -> str:
    cmd = commande_connecteur(cfg)
    return "claude mcp add --scope user " + NOM_CONNECTEUR + " -- " + " ".join(f'"{a}"' if " " in a else a for a in cmd)


def choix_possibles(cfg: Config) -> dict:
    """Pour l'écran de réglages : tous les sujets (avec le nombre de fiches) et les lobes avec leurs dossiers."""
    compte: dict[str, int] = {}
    for f in fiches_du_cerveau(cfg.cerveau):
        cat = f.relative_to(cfg.cerveau).parts[0]
        compte[cat] = compte.get(cat, 0) + 1
    sujets = [{"nom": c, "description": d, "fiches": compte.get(c, 0)} for c, d in cfg.categories.items()]
    lb = []
    for l in lobes.lister(cfg):
        if not l.get("chemin") or not Path(l["chemin"]).is_dir():
            continue  # lobe d'un autre appareil : pas partageable d'ici
        s = lobes.statistiques(cfg, l, max_dossiers=2000)
        hauts: dict[str, int] = {}
        for d in s["dossiers"]:
            if d["nom"] == "(racine)":
                continue
            h = d["nom"].split("/")[0]
            hauts[h] = hauts.get(h, 0) + d["docs"]
        lb.append({"id": l["id"], "nom": l["nom"], "docs": s["docs"],
                   "dossiers": [{"nom": k, "docs": v} for k, v in sorted(hauts.items())]})
    return {"sujets": sujets, "lobes": lb}
