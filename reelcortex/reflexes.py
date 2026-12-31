"""Réflexes : la bibliothèque des consignes réutilisables de l'usager (pour ses agents IA).

Rangée dans les réglages personnels (`reflexes.json`), utilisable dans tous les cerveaux reliés. On peut en
importer depuis les modèles : chaque fichier `PROMPT_*.md` d'un modèle devient le réflexe « Lis et applique
<chemin du prompt> » (le prompt lui-même reste dans le cerveau, la consigne pointe vers lui).
"""
from __future__ import annotations

import json
import re
import uuid
from pathlib import Path

from .ecriture import remplacer
from .config import dossier_config_utilisateur
from .langue import marquer as _t, t

DEFAUT = [  # traduits au moment de les montrer (tant que l'usager ne les a pas modifiés)
    {"titre": _t("Traiter la boîte de dépôt"), "texte": _t("Lis les règles du cerveau (AGENTS.md) et traite la boîte de dépôt.")},
    {"titre": _t("Nouveaux courriels"), "texte": _t("Va chercher mes nouveaux courriels Gmail sur ce sujet et traite-les selon les règles du cerveau.")},
    {"titre": _t("Point de passation"), "texte": _t("Écris le point de passation de la session selon les règles du cerveau.")},
    {"titre": _t("Chronologie à jour"), "texte": _t("Mets à jour la chronologie avec ce qui est nouveau, en citant la source de chaque fait.")},
]


def _fichier() -> Path:
    return dossier_config_utilisateur() / "reflexes.json"


def _valider(r: dict) -> dict:
    titre = " ".join(str(r.get("titre", "")).split())[:80]
    texte = " ".join(str(r.get("texte", "")).split())[:2000]
    if not titre or not texte:
        raise ValueError(t("Une consigne enregistrée a besoin d'un titre et d'un texte."))
    ident = str(r.get("id") or uuid.uuid4().hex[:10])
    if not re.fullmatch(r"[a-z0-9]{1,20}", ident):
        ident = uuid.uuid4().hex[:10]
    return {"id": ident, "titre": titre, "texte": texte, "source": str(r.get("source", ""))[:200]}


def lister() -> list[dict]:
    try:
        return [_valider(r) for r in json.loads(_fichier().read_text(encoding="utf-8"))]
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        return [_valider({"titre": t(r["titre"]), "texte": t(r["texte"])}) for r in DEFAUT]


def enregistrer(liste: list) -> list[dict]:
    if not isinstance(liste, list) or len(liste) > 200:
        raise ValueError(t("Liste de consignes invalide."))
    propres = [_valider(r) for r in liste]
    _fichier().parent.mkdir(parents=True, exist_ok=True)
    remplacer(_fichier(), json.dumps(propres, ensure_ascii=False, indent=1))
    return propres


def importer_depuis_modeles(modeles: list[dict]) -> tuple[list[dict], int]:
    """Ajoute un réflexe par fichier PROMPT_*.md des modèles (sans doublon). Rien n'est lu au-delà du titre."""
    liste = lister()
    connus = {r["texte"] for r in liste}
    ajoutes = 0
    for m in modeles:
        racine = Path(m["chemin"]) / ("gabarit" if m.get("genre") == "code" else "")
        for f in sorted(racine.rglob("PROMPT_*.md")):
            rel = f.relative_to(racine).as_posix()
            if rel.startswith(("_MIGRATION", ".git")):
                continue
            titre = f.stem.replace("PROMPT_", "").replace("_", " ").capitalize()
            premiere = next((l[2:].strip() for l in f.read_text(encoding="utf-8", errors="replace").splitlines()
                             if l.startswith("# ")), "")
            texte = f"Lis et applique {rel} (selon les règles du cerveau)."
            if texte in connus:
                continue
            liste.append(_valider({"titre": premiere[:80] or titre, "texte": texte, "source": m["nom"]}))
            connus.add(texte)
            ajoutes += 1
    return enregistrer(liste), ajoutes
