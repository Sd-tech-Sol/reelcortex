"""Ranger le cerveau avec l'accord de l'usager (TASK-154) : une IA branchée crée une catégorie, déplace une fiche ou en met une à
la corbeille. Jamais sans que l'usager ait dit oui à CE geste.

L'accord se demande de deux façons :
- l'IA sait montrer une demande de ReelCortex (MCP 2026-07-28, « elicitation ») : l'application de l'IA affiche la question et
  deux boutons. La réponse revient avec un sceau (`Accords`) fait ici : lié à cette IA, à ce geste exact, bon cinq minutes et
  une seule fois. Le texte de l'IA n'y change rien;
- elle ne sait pas : l'IA doit poser la question dans la conversation, puis dire `accord_usager`. C'est sa parole, donc
  seulement pour ce qui se défait facilement. La corbeille, elle, est refusée : l'usager a son bouton au bas de la fiche.

Chaque geste est permis seulement si l'usager a coché « organiser » (Réglages › IA), et laisse sa trace dans Évolution."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time

from . import categories, corbeille, evolution, graphe, partage_ia, sous_categories, structure
from .config import Config
from .fiches import lire_entete
from .langue import t
from .partage_ia import Refus
from .recherche import Index

GESTES = {"cerveau_creer_categorie", "cerveau_deplacer_fiche", "cerveau_mettre_corbeille"}
SUR_PAROLE = {"cerveau_creer_categorie", "cerveau_deplacer_fiche"}  # se défont sans perte
DUREE_S = 300  # Claude laisse jusqu'à quatre minutes pour répondre
CLE = "accord"


def nom_lisible(categorie: str) -> str:
    """« 01_CUISINE_RECETTES » → « Cuisine recettes », comme à l'écran."""
    mots = categories._sans_numero(categorie).replace("_", " ").lower()
    return mots[:1].upper() + mots[1:]


# ------------------------------------------------------------------ préparer : tout vérifier, ne rien changer
def _fiche(cfg: Config, p: dict, ident) -> tuple[str, dict]:
    if not isinstance(ident, str) or not ident.startswith("fiche:") or len(ident) > 1100:
        raise Refus("seule une fiche du cerveau peut être rangée : donne l'id rendu par la recherche")
    f = partage_ia._fiche_partagee(cfg, p, ident)
    rel, e = f.relative_to(cfg.cerveau).as_posix(), lire_entete(f)[0]
    if rel.split("/")[0] not in p["ecriture"] or e.get("type") == "element_ia":
        raise Refus("l'usager n'a pas ouvert ce sujet à l'écriture (ReelCortex, Réglages › IA)")
    return rel, e


def _titre(rel: str, e: dict) -> str:
    return " ".join(str(e.get("titre") or rel.rsplit("/", 1)[-1][:-3]).split())[:150]


def preparer(cfg: Config, outil: str, args: dict, auteur: str, p: dict) -> dict:
    """{question, plan}. Lève Refus si le geste est impossible ou pas permis."""
    if not p.get("organiser"):
        raise Refus("l'usager n'a pas permis aux IA d'organiser son cerveau. Il peut le faire dans ReelCortex, Réglages › IA : "
                    "« Elle peut aussi organiser »")
    if outil == "cerveau_creer_categorie":
        nom, description = (" ".join(partage_ia._sans_html(str(args.get(k) or "")).split()) for k in ("nom", "description"))
        propre = categories.nom_propre(nom)
        if not 3 <= len(propre) or not 3 <= len(nom) <= 40:
            raise Refus("« nom » : de 3 à 40 caractères, des mots simples (ex. « Premiers soins »)")
        if not 10 <= len(description) <= 200:
            raise Refus("« description » : de 10 à 200 caractères, ce qui va dans cette catégorie")
        deja = categories.existante(nom, cfg.categories) or next((c for c in cfg.categories if categories._sans_numero(c) == propre), None)
        if deja:
            montree = f"« {deja} »" if deja in p["categories"] else "une catégorie de ce nom"
            raise Refus(f"{montree} existe déjà" + ("" if deja in p["categories"] else ", que l'usager ne partage pas avec toi"))
        if len(cfg.categories) >= categories.MAX_CATEGORIES:
            raise Refus(f"le cerveau a déjà {categories.MAX_CATEGORIES} catégories : l'usager doit d'abord en retirer une")
        return {"plan": {"nom": nom, "description": description},
                "question": t("{0} veut créer la catégorie « {1} » dans ton cerveau, et pourra y lire et y ajouter des fiches. Es-tu d'accord ?", auteur, nom)}
    rel, e = _fiche(cfg, p, args.get("id"))
    titre, ici = _titre(rel, e), rel.split("/")[0]
    if outil == "cerveau_mettre_corbeille":
        return {"plan": {"rel": rel},
                "question": t("{0} veut mettre la fiche « {1} » à la corbeille de ton ordinateur. Tu pourras l'y reprendre. Es-tu d'accord ?", auteur, titre)}
    sujet = str(args.get("sujet") or "").strip()
    if sujet not in cfg.categories or sujet not in p["ecriture"]:
        raise Refus(f"le sujet « {sujet[:60]} » n'est pas ouvert à l'écriture (sujets ouverts : {', '.join(p['ecriture']) or 'aucun'})")
    sous = sous_categories.nom_propre(partage_ia._sans_html(str(args.get("sous_categorie") or "")))
    avant = sous_categories.nom_propre(e.get("sous_categorie"))
    if sujet == ici and (not sous or sous == avant):
        raise Refus("cette fiche est déjà là")
    de, vers = nom_lisible(ici) + (f" › {avant}" if avant else ""), nom_lisible(sujet) + (f" › {sous}" if sous else "")
    return {"plan": {"rel": rel, "sujet": sujet, "sous": sous},
            "question": t("{0} veut déplacer la fiche « {1} » de « {2} » vers « {3} ». Es-tu d'accord ?", auteur, titre, de, vers)}


# ------------------------------------------------------------------ faire : l'usager a dit oui
def faire(cfg: Config, outil: str, plan: dict, auteur: str) -> dict:
    if outil == "cerveau_creer_categorie":
        dossier = categories.creer(cfg, plan["nom"], plan["description"])
        if not dossier:
            raise Refus("la catégorie n'a pas pu être créée")
        partage_ia.ouvrir(cfg, dossier)
        evolution.evenement(cfg, "ia_organise", texte=t("{0} a créé la catégorie « {1} »", auteur, plan["nom"]), categorie=dossier)
        return {"creee": {"sujet": dossier, "description": plan["description"]}}
    if outil == "cerveau_mettre_corbeille":
        d = corbeille.mettre(cfg, plan["rel"], par=auteur)
        return {"corbeille": {"titre": d["titre"], "ou": "la corbeille de l'ordinateur" if d["ou"] == "corbeille" else categories.ECARTEES}}
    rel, sujet = plan["rel"], plan["sujet"]
    titre = _titre(rel, lire_entete(cfg.cerveau / rel)[0])
    nouveau = rel if rel.split("/")[0] == sujet else categories.deplacer_fiche(cfg, rel, sujet, sujet)
    f = cfg.cerveau / nouveau
    if plan["sous"] or nouveau != rel:  # une sous-catégorie appartient à son sujet : ailleurs, elle ne veut plus rien dire
        sous_categories.etiqueter(f, plan["sous"])
    index = Index(cfg.interne / "index.sqlite")
    try:
        if nouveau != rel:
            index.retirer(rel)
        index.ajouter(cfg.cerveau, f)
    finally:
        index.db.close()
    structure.journaliser(cfg.cerveau, "déplacée", "", f"{rel} -> {nouveau}")
    structure.regenerer_index(cfg.cerveau, cfg.categories, graphe.entetes(cfg))
    ou = nom_lisible(sujet) + (f" › {plan['sous']}" if plan["sous"] else "")
    evolution.evenement(cfg, "ia_organise", texte=t("{0} a déplacé « {1} » vers « {2} »", auteur, titre, ou), chemin=nouveau, categorie=sujet)
    return {"deplacee": {"id": f"fiche:{nouveau}", "titre": titre, "sujet": sujet}}


# ------------------------------------------------------------------ l'accord, scellé
class Accords:
    """Le sceau d'une question posée. Il passe par l'application de l'IA, donc par quelqu'un d'autre : il est signé, et rien de
    ce qu'il contient n'est cru sans vérifier la signature. Le plan n'y est pas : il est refait à partir de la demande."""

    def __init__(self, duree: float = DUREE_S, horloge=time.time):
        self._cle, self._duree, self._heure = secrets.token_bytes(32), duree, horloge
        self._servis: dict[str, float] = {}
        self._v = threading.Lock()

    @staticmethod
    def empreinte(outil: str, args: dict, question: str) -> str:
        """La question en fait partie : si la fiche a changé de titre ou de place entre-temps, l'accord ne vaut plus."""
        return hashlib.sha256(json.dumps([outil, args, question], sort_keys=True, ensure_ascii=False).encode("utf-8", "replace")).hexdigest()

    def _signer(self, corps: bytes) -> str:
        return hmac.new(self._cle, corps, hashlib.sha256).hexdigest()

    def sceller(self, qui: str, empreinte: str) -> str:
        corps = json.dumps({"n": secrets.token_urlsafe(16), "q": qui, "e": empreinte, "f": self._heure() + self._duree}).encode()
        return base64.urlsafe_b64encode(corps).decode() + "." + self._signer(corps)

    def valide(self, sceau, qui: str, empreinte: str) -> bool:
        """Vrai une seule fois."""
        if not isinstance(sceau, str) or len(sceau) > 2000 or sceau.count(".") != 1 or not sceau.isascii():
            return False
        brut, signature = sceau.split(".")
        try:
            corps = base64.urlsafe_b64decode(brut)
        except ValueError:
            return False
        if not hmac.compare_digest(self._signer(corps), signature):
            return False
        d, ici = json.loads(corps), self._heure()
        if d["q"] != qui or d["e"] != empreinte or d["f"] < ici:
            return False
        with self._v:
            self._servis = {n: f for n, f in self._servis.items() if f >= ici}
            if d["n"] in self._servis:
                return False
            self._servis[d["n"]] = d["f"]
            return True


ACCORDS = Accords()  # pour tout le programme : à distance, chaque message a son propre `mcp_local.Serveur`


def demander(question: str, sceau: str) -> dict:
    """Ce que l'application de l'IA montre : la question, et seulement accepter ou refuser."""
    return {"resultType": "input_required", "requestState": sceau,
            "inputRequests": {CLE: {"method": "elicitation/create", "params": {
                "mode": "form", "message": question, "requestedSchema": {"type": "object", "properties": {}}}}}}


def traiter(cfg: Config, outil: str, args: dict, auteur: str, p: dict, qui: str, peut_montrer: bool, reponses, sceau, accords: Accords = ACCORDS) -> dict:
    """Le résultat du geste, ou la demande à montrer (`resultType` : « input_required »)."""
    d = preparer(cfg, outil, args, auteur, p)
    if peut_montrer:
        e = Accords.empreinte(outil, args, d["question"])
        reponse = reponses.get(CLE) if isinstance(reponses, dict) else None
        if not isinstance(reponse, dict):
            return demander(d["question"], accords.sceller(qui, e))
        if reponse.get("action") == "decline":
            raise Refus("l'usager a dit non. Ne recommence pas et n'essaie pas autrement; demande-lui ce qu'il préfère")
        if reponse.get("action") != "accept":
            raise Refus("l'usager n'a pas répondu à la demande : rien n'a changé. Dis-le-lui, et recommence seulement s'il le veut")
        if not accords.valide(sceau, qui, e):
            raise Refus("cet accord est expiré ou ne correspond pas à ce geste : rien n'a changé. Recommence pour poser la question de nouveau")
        return faire(cfg, outil, d["plan"], auteur)
    if outil not in SUR_PAROLE:
        raise Refus("ton application ne sait pas montrer la demande d'accord de ReelCortex, et la corbeille l'exige. Dis à l'usager d'ouvrir "
                    "la fiche dans ReelCortex : le bouton « Mettre à la corbeille » est tout en bas")
    if args.get("accord_usager") is not True:
        raise Refus(f"pose d'abord cette question à l'usager, mot pour mot, et attends sa réponse : {d['question']} S'il dit oui, recommence "
                    "avec « accord_usager » à true")
    return faire(cfg, outil, d["plan"], auteur)
