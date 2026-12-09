"""Moteur de recherche local (SQLite FTS5), insensible aux accents et aux ligatures.

« noeud bache » trouve « Nœud pour tendre une bâche ». On cherche dans le
titre, les mots-clés, les synonymes, les questions et le texte de la fiche,
avec plus de poids pour le titre et les mots-clés.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from .fiches import lire_entete, sans_accents

MOTS_VIDES = set(
    "a au aux avec ce ces comment dans de des du en et faire fait je j la le les leur ma mes mon ne ou par pas pour "
    "qu que quel quelle quels quelles qui sa se ses son sur ta tes ton un une vos votre the of to for how what".split()
)

FICHIERS_SPECIAUX = {"00_INDEX_GLOBAL.md", "AGENTS.md", "CLAUDE.md", "SKILL.md", "README.md"}


def normaliser(texte: str) -> str:
    return sans_accents(texte).lower()


class Index:
    def __init__(self, fichier: Path):
        fichier.parent.mkdir(parents=True, exist_ok=True)
        self.fichier = Path(fichier)
        self.db = sqlite3.connect(fichier)
        self.db.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS fiches USING fts5("
            "chemin UNINDEXED, titre, mots, questions, corps, categorie UNINDEXED, resume UNINDEXED, "
            "tokenize='unicode61 remove_diacritics 2')"
        )
        self._migrer()

    VERSION = 4  # 2 : corps en texte clair; 4 : reconstruit depuis les fiches réelles (une transaction, revue 048-5)

    def _migrer(self) -> None:
        """Un index d'une version précédente est mis au format actuel à l'ouverture, sans rien perdre."""
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version >= self.VERSION:
            return
        deja = self.db.execute("SELECT COUNT(*) FROM fiches").fetchone()[0]
        if deja and self.fichier.parent.name == ".s2b":  # <cerveau>/.s2b/index.sqlite
            # entrées d'avant : refaites depuis les fiches RÉELLES, et le numéro de version écrit dans la MÊME
            # transaction : une reconstruction interrompue ne laisse ni vieux contenu ni index « déjà migré »
            try:
                self.reconstruire(self.fichier.parent.parent, valider=False)
                self.db.execute(f"PRAGMA user_version = {self.VERSION}")
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise
            return
        lignes = self.db.execute("SELECT rowid, corps FROM fiches").fetchall()
        for rowid, corps in lignes:
            propre = nettoyer_extrait(corps)
            if propre != corps:
                self.db.execute("UPDATE fiches SET corps=? WHERE rowid=?", (propre, rowid))
        self.db.execute(f"PRAGMA user_version = {self.VERSION}")
        self.db.commit()

    def ajouter(self, cerveau: Path, fiche: Path, valider: bool = True) -> None:
        rel = fiche.relative_to(cerveau).as_posix()
        e, corps = lire_entete(fiche)
        mots = " ".join(map(str, (e.get("mots_cles") or []) + (e.get("aliases") or []) + (e.get("tags") or [])))
        questions = " ".join(map(str, e.get("questions") or []))
        self.db.execute("DELETE FROM fiches WHERE chemin=?", (rel,))
        self.db.execute(
            "INSERT INTO fiches(chemin, titre, mots, questions, corps, categorie, resume) VALUES (?,?,?,?,?,?,?)",
            (rel, normaliser(str(e.get("titre", fiche.stem))), normaliser(mots), normaliser(questions),
             normaliser(nettoyer_extrait(corps)), str(e.get("categorie", fiche.parent.name)), str(e.get("resume", ""))),
        )
        if valider:
            self.db.commit()

    def retirer(self, chemin: str) -> None:
        self.db.execute("DELETE FROM fiches WHERE chemin=?", (chemin,))
        self.db.commit()

    def reconstruire(self, cerveau: Path, valider: bool = True) -> int:
        self.db.execute("DELETE FROM fiches")
        n = 0
        for f in fiches_du_cerveau(cerveau):
            self.ajouter(cerveau, f, valider=False)
            n += 1
        if valider:
            self.db.commit()
        return n

    def chercher(self, requete: str, n: int = 10) -> list[dict]:
        mots = [m for m in re.findall(r"\w+", normaliser(requete)) if m not in MOTS_VIDES and len(m) > 1]
        if not mots:
            return []
        # pluriels simples : « baches » -> « bache* »
        racines = [(m[:-1] if len(m) > 4 and m[-1] in "sx" else m) for m in mots]
        termes = [f'"{r}"*' for r in racines]
        sql = (
            "SELECT chemin, categorie, resume, snippet(fiches, 4, '', '', ' … ', 12) extrait, "
            "bm25(fiches, 0, 10.0, 5.0, 4.0, 1.0) score FROM fiches WHERE fiches MATCH ? ORDER BY score LIMIT ?"
        )
        resultats = []
        for operateur in (" AND ", " OR "):
            resultats = self.db.execute(sql, (operateur.join(termes), n)).fetchall()
            if resultats:
                break
        return [dict(chemin=r[0], categorie=r[1], resume=r[2], extrait=nettoyer_extrait(r[3])) for r in resultats]


def fiches_du_cerveau(cerveau: Path):
    racine = None
    for f in sorted(cerveau.rglob("*.md")):
        rel = f.relative_to(cerveau)
        if rel.parts[0].startswith((".", "00_")) or f.name in FICHIERS_SPECIAUX or "img" in rel.parts:
            continue
        # une fiche « liée » (lien symbolique, jonction) n'est prise que si elle est vraiment dans le cerveau, au même
        # endroit : jamais une fiche d'ailleurs attribuée à la catégorie de son lien (revue 048-2)
        racine = racine or cerveau.resolve()
        try:
            if f.is_symlink() or f.resolve().relative_to(racine) != rel:
                continue
        except (ValueError, OSError):
            continue
        yield f


_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)?")
_LIEN = re.compile(r"\[([^\]]*)\]\([^)]*\)?")
_WIKI = re.compile(r"\[\[([^\]|]*)(?:\|[^\]]*)?\]\]")
_RESTE = re.compile(r"!?\]\([^)\s]*\)?|\(img/[^)\s]*\)?|!\[|[\[\]]")


def nettoyer_extrait(texte: str | None) -> str:
    """Extrait de recherche en texte clair : images retirées, liens réduits à leur texte, morceaux coupés effacés."""
    if not texte:
        return ""
    texte = _IMAGE.sub("", texte)
    texte = _WIKI.sub(r"\1", texte)
    texte = _LIEN.sub(r"\1", texte)
    texte = _RESTE.sub("", texte)
    texte = re.sub(r"(^|\s)[>#*_`]+(?=\s)", " ", texte)
    return re.sub(r"\s+", " ", texte).strip()
