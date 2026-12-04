"""Fabrique de faux cerveaux pour les tests (aucune donnée réelle)."""
from __future__ import annotations

import json
import random
from pathlib import Path

from shorts2brain.config import Config

SUJETS = {
    "01_CUISINE_RECETTES": ["sauce soja", "ail", "wok", "poulet", "pâtes", "gingembre", "four", "pain"],
    "02_CAMPING_PLEIN_AIR": ["nœud", "bâche", "feu", "corde", "abri", "survie", "hache", "tente"],
    "03_SECURITE_INFORMATIQUE": ["mot de passe", "vpn", "hameçonnage", "wifi", "linux", "pare-feu"],
    "04_IA_TECHNOLOGIE": ["claude", "prompt", "agent", "python", "modèle", "automatisation"],
}


def fiche(cerveau: Path, cat: str, slug: str, titre: str, mots: list[str], date: str = "2026-11-27") -> Path:
    d = cerveau / cat
    d.mkdir(parents=True, exist_ok=True)
    entete = {"titre": titre, "type": "astuce", "categorie": cat, "resume": f"Résumé de {titre}.",
              "tags": [], "mots_cles": mots, "aliases": [], "questions": [], "date_ajout": date}
    lignes = ["---"] + [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in entete.items()]
    lignes += ["---", "", f"# {titre}", "", f"> Résumé de {titre}.", "", "## L'essentiel", "- Un point."]
    f = d / f"{slug}.md"
    f.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return f


def cerveau_factice(racine: Path, n: int = 30, graine: int = 1) -> Config:
    rnd = random.Random(graine)
    cfg = Config.charger(racine)
    cfg.sauver()
    cats = list(SUJETS)
    for i in range(n):
        cat = cats[i % len(cats)]
        mots = rnd.sample(SUJETS[cat], 3)
        fiche(racine, cat, f"fiche-{i:04d}", f"Fiche {i} : {' et '.join(mots)}", mots)
    return cfg
