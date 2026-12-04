"""File d'attente et historique : quoi traiter, ce qui est fait, ce qui a échoué.

Une petite base SQLite dans .s2b/etat.sqlite. Un lien déjà traité n'est
jamais retraité (pas de doublons), et on peut arrêter/reprendre n'importe quand.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS elements (
    source      TEXT PRIMARY KEY,   -- lien normalisé ou chemin d'un fichier vidéo local
    statut      TEXT NOT NULL DEFAULT 'a_faire',  -- a_faire | fait | echec | ignore
    origine     TEXT,               -- d'où vient l'élément (import messenger, ajout manuel...)
    ajoute_le   TEXT,
    traite_le   TEXT,
    essais      INTEGER NOT NULL DEFAULT 0,
    erreur      TEXT,
    fiche       TEXT,               -- chemin relatif de la fiche produite
    moteur      TEXT                -- moteur d'IA qui l'a apprise (claude-code, codex...)
);
"""


def maintenant() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Etat:
    def __init__(self, fichier: Path):
        fichier.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(fichier, timeout=30)  # le serveur et son ouvrier écrivent tous deux
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        colonnes = {r[1] for r in self.db.execute("PRAGMA table_info(elements)")}
        if "moteur" not in colonnes:  # base créée avant que l'on note qui apprend quoi
            try:
                self.db.execute("ALTER TABLE elements ADD COLUMN moteur TEXT")
                self.db.commit()
            except sqlite3.OperationalError:  # une autre connexion vient de l'ajouter
                pass

    def ajouter(self, source: str, origine: str = "") -> bool:
        cur = self.db.execute(
            "INSERT OR IGNORE INTO elements(source, origine, ajoute_le) VALUES (?,?,?)",
            (source, origine, maintenant()),
        )
        self.db.commit()
        return cur.rowcount > 0

    def a_faire(self, reessayer: bool = False, limite: int | None = None) -> list[str]:
        statuts = ("a_faire", "echec") if reessayer else ("a_faire",)
        q = f"SELECT source FROM elements WHERE statut IN ({','.join('?' * len(statuts))}) ORDER BY ajoute_le"
        lignes = [r["source"] for r in self.db.execute(q, statuts)]
        return lignes[:limite] if limite else lignes

    def reussi(self, source: str, fiche: str, moteur: str | None = None) -> None:
        self.db.execute(
            "UPDATE elements SET statut='fait', traite_le=?, fiche=?, erreur=NULL, essais=essais+1, moteur=? WHERE source=?",
            (maintenant(), fiche, moteur, source),
        )
        self.db.commit()

    def echoue(self, source: str, erreur: str, moteur: str | None = None) -> None:
        self.db.execute(
            "UPDATE elements SET statut='echec', traite_le=?, erreur=?, essais=essais+1, moteur=? WHERE source=?",
            (maintenant(), erreur[:2000], moteur, source),
        )
        self.db.commit()

    def compte(self) -> dict[str, int]:
        return {r["statut"]: r["n"] for r in self.db.execute("SELECT statut, COUNT(*) n FROM elements GROUP BY statut")}

    def par_moteur(self) -> dict[str, dict[str, int]]:
        """Qui a appris quoi : {moteur: {fait: n, echec: n}}. Les vidéos d'avant ce suivi sont sous « inconnu »."""
        r: dict[str, dict[str, int]] = {}
        for x in self.db.execute("SELECT COALESCE(moteur, 'inconnu') m, statut, COUNT(*) n FROM elements "
                                 "WHERE statut IN ('fait', 'echec') GROUP BY m, statut"):
            r.setdefault(x["m"], {})[x["statut"]] = x["n"]
        return r

    def echecs(self) -> list[sqlite3.Row]:
        return list(self.db.execute("SELECT * FROM elements WHERE statut='echec' ORDER BY traite_le DESC"))

    def elements(self, limite: int = 150) -> list[dict]:
        """Pour l'interface : à faire et échecs d'abord, puis les plus récents."""
        q = ("SELECT source, statut, origine, ajoute_le, traite_le, essais, erreur, fiche, moteur FROM elements "
             "WHERE statut != 'ignore' ORDER BY CASE statut WHEN 'a_faire' THEN 0 WHEN 'echec' THEN 1 ELSE 2 END, "
             "COALESCE(traite_le, ajoute_le) DESC LIMIT ?")
        return [dict(r) for r in self.db.execute(q, (limite,))]

    def remettre(self, source: str | None = None) -> int:
        """Remet un échec (ou tous) dans la file."""
        if source:
            cur = self.db.execute("UPDATE elements SET statut='a_faire' WHERE statut='echec' AND source=?", (source,))
        else:
            cur = self.db.execute("UPDATE elements SET statut='a_faire' WHERE statut='echec'")
        self.db.commit()
        return cur.rowcount

    def ignorer(self, source: str) -> bool:
        """Retire un élément pas encore fait (il reste dans l'historique avec le statut « ignore »)."""
        cur = self.db.execute("UPDATE elements SET statut='ignore' WHERE source=? AND statut IN ('a_faire','echec')",
                              (source,))
        self.db.commit()
        return cur.rowcount > 0

    def statut_de(self, source: str) -> str | None:
        r = self.db.execute("SELECT statut FROM elements WHERE source=?", (source,)).fetchone()
        return r["statut"] if r else None

    def fiche_de(self, source: str) -> str | None:
        r = self.db.execute("SELECT fiche FROM elements WHERE source=?", (source,)).fetchone()
        return r["fiche"] if r else None
