"""Moteur de recherche local (SQLite FTS5), insensible aux accents et aux ligatures.

« noeud bache » trouve « Nœud pour tendre une bâche ». On cherche dans le
titre, les mots-clés, les synonymes, les questions et le texte de la fiche,
avec plus de poids pour le titre et les mots-clés.
"""
from __future__ import annotations

import os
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

    def chercher(self, requete: str, n: int = 10, categorie: str | None = None) -> list[dict]:
        """`categorie` (dossier) : seulement les fiches de cette catégorie."""
        return self.chercher_detail(requete, n, categorie)[0]

    @staticmethod
    def _termes(requete: str) -> list[str]:
        mots = [m for m in re.findall(r"\w+", normaliser(requete)) if m not in MOTS_VIDES and len(m) > 1]
        # pluriels simples : « baches » -> « bache* »
        return [f'"{m[:-1] if len(m) > 4 and m[-1] in "sx" else m}"*' for m in mots]

    def chercher_detail(self, requete: str, n: int = 10, categorie: str | None = None) -> tuple[list[dict], bool]:
        """(résultats, ces fiches ont-elles TOUS les mots?) Sinon elles n'en ont qu'une partie."""
        termes = self._termes(requete)
        if not termes:
            return [], False
        sql = (
            "SELECT chemin, categorie, resume, snippet(fiches, 4, '', '', ' … ', 12) extrait, "
            "bm25(fiches, 0, 10.0, 5.0, 4.0, 1.0) score FROM fiches WHERE fiches MATCH ? "
            + ("AND substr(chemin, 1, length(?)) = ? " if categorie else "") + "ORDER BY score LIMIT ?"
        )
        cat = (f"{categorie}/",) * 2 if categorie else ()  # le dossier fait foi, comme dans le graphe
        resultats = []
        for operateur in (" AND ", " OR "):
            resultats = self.db.execute(sql, (operateur.join(termes), *cat, n)).fetchall()
            if resultats:
                break
        return ([dict(chemin=r[0], categorie=r[1], resume=r[2], extrait=nettoyer_extrait(r[3])) for r in resultats],
                operateur == " AND ")

    def en_vue(self, requete: str) -> set[str]:
        """Fiches qui ont tous les mots de la question dans leur titre, leurs mots-clés ou leurs questions types."""
        termes = self._termes(requete)
        if not termes:
            return set()
        return {c for c, in self.db.execute("SELECT chemin FROM fiches WHERE fiches MATCH ?",
                                            ("{titre mots questions} : (" + " AND ".join(termes) + ")",))}

    def resumes(self, chemins: list[str]) -> dict[str, tuple[str, str]]:
        """{chemin: (catégorie, résumé)} pour des fiches trouvées autrement que par leurs mots."""
        return {c: (cat, res) for c, cat, res in self.db.execute(
            f"SELECT chemin, categorie, resume FROM fiches WHERE chemin IN ({','.join('?' * len(chemins))})", chemins)}


def fiches_du_cerveau(cerveau: Path):
    """Toutes les vraies fiches, triées. Mêmes règles que `_vraie_fiche`, vérifiées une fois par dossier et non par fiche :
    sous Windows, chaque chemin résolu rouvre le fichier (TASK-130). Les dossiers d'images ne sont pas parcourus."""
    trouvees = []
    for dossier, sous, noms in os.walk(cerveau):
        d = Path(dossier)
        haut = d == cerveau
        sous[:] = [s for s in sous if s != "img" and not (haut and s.startswith((".", "00_")))]
        noms = [n for n in noms if os.path.normcase(n).endswith(".md") and n not in FICHIERS_SPECIAUX
                and not (haut and n.startswith((".", "00_")))]
        if not noms:
            continue
        try:
            if d.resolve().relative_to(cerveau.resolve()) != d.relative_to(cerveau):
                continue
        except (ValueError, OSError):
            continue
        trouvees += [f for f in (d / n for n in noms) if not f.is_symlink()]
    yield from sorted(trouvees)


def _vraie_fiche(cerveau: Path, racine: Path, f: Path) -> bool:
    rel = f.relative_to(cerveau)
    if rel.parts[0].startswith((".", "00_")) or f.name in FICHIERS_SPECIAUX or "img" in rel.parts:
        return False
    # une fiche « liée » (lien symbolique, jonction) n'est prise que si elle est vraiment dans le cerveau, au même
    # endroit : jamais une fiche d'ailleurs attribuée à la catégorie de son lien (revue 048-2)
    try:
        return not f.is_symlink() and f.resolve().relative_to(racine) == rel
    except (ValueError, OSError):
        return False


def est_fiche(cerveau: Path, chemin: str) -> bool:
    """Ce chemin relatif est-il exactement celui d'une fiche réelle ? Mêmes règles que `fiches_du_cerveau`, sans relire
    tout le cerveau (la recherche du téléphone vérifie ses seuls résultats)."""
    parts = str(chemin or "").split("/")
    if not chemin or "\\" in chemin or any(p in ("", ".", "..") for p in parts) or not chemin.endswith(".md") or Path(chemin).is_absolute():
        return False
    f = cerveau.joinpath(*parts)
    return f.is_file() and _vraie_fiche(cerveau, cerveau.resolve(), f)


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
