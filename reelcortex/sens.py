"""Recherche par le sens (TASK-121) : « mon ordi parle » trouve la fiche sur la voix de synthèse, sans mot en commun.

Un petit modèle libre (Bekko v1 a25m, licence MIT, plusieurs langues dont le français) change chaque fiche en une liste de
nombres; deux textes qui parlent de la même chose ont des nombres voisins. Tout le calcul se fait sur cet ordinateur, avec
onnxruntime et tokenizers, déjà là pour la transcription. Aucune fiche, aucune question ne sort d'ici.

- Éteint tant que l'usager ne le demande pas : le modèle (environ 235 Mo) se télécharge UNE fois, sur clic, depuis une
  version figée, et n'est gardé que si son empreinte SHA-256 est la bonne.
- Les nombres vivent dans `.s2b/sens.sqlite`, refaits quand une fiche change; les fiches ne sont que lues.
- La recherche par mots reste la base (`Index.chercher`); `chercher` mélange les deux listes. Sans modèle, ou au moindre
  ennui, on retombe sur les mots seulement.

Réglages mesurés sur un vrai cerveau de 1200 fiches : voir docs/tasks/TASK-121.md.
"""
from __future__ import annotations

import hashlib
import logging
import math
import os
import re
import sqlite3
import threading
import time
import urllib.request
from pathlib import Path
from typing import Callable

from .config import Config, dossier_cache_utilisateur
from .fiches import lire_entete
from .langue import t
from .recherche import MOTS_VIDES, Index, est_fiche, fiches_du_cerveau, normaliser

MODELE = "bekko-embedding-v1-a25m"
_BASE = "https://huggingface.co/hotchpotch/bekko-embedding-v1-a25m/resolve/44f0b8af0f487acd0ccf1a7cb7ae7a29a6dfc09c/"
FICHIERS = {  # nom local : (adresse figée, octets, SHA-256)
    "modele.onnx": (_BASE + "onnx/model.onnx", 199_300_251,
                    "d676a3d4f769e63de4bf6778068761eced1721f29b1b6909e94b3f9544e2edd3"),
    "mots.json": (_BASE + "tokenizer.json", 34_363_442,
                  "8bd47075711f75a143d1b78e01a41cc65c1c591b00d3cfeffc23db07adce1392"),
}
VERSION = f"{MODELE}/1"  # changer ce numéro refait tous les nombres
MOTS_MAX = 256
SEUIL_PETIT, SEUIL_GROS, RELATIF = 0.20, 0.27, 0.7  # en dessous : rien à voir avec la question
MOTS_PARTIELS = 8
# deuxième groupe, « un peu moins proches » (TASK-122), en parts du seuil : cousines des meilleures fiches, avec un minimum
# de rapport avec la question elle-même
COUSINES, RAPPORT, MOINS_MAX = 1.3, 0.6, 12
SANS_FORTE, SANS_FORTE_MAX = 0.8, 5  # rien de proche : quelques pistes seulement
MAX_SENS = 30
REPOS_S = 600  # modèle retiré de la mémoire après 10 minutes sans question
RAFRAICHIR_S = 60

_log = logging.getLogger(__name__)

# Phrases ordinaires, mêlées aux fiches pour trouver le « milieu » du modèle : les nombres de tous les textes penchent du même
# côté; retirer ce penchant rend les écarts utiles, même dans un petit cerveau qui ne parle que d'un sujet.
REPERES = (
    "Une recette de soupe aux légumes", "Un gâteau au chocolat facile", "Faire cuire du riz", "Planter des tomates au jardin",
    "Tailler un arbre fruitier", "Monter une tente en forêt", "Faire un nœud solide", "Pêcher la truite en rivière",
    "Réparer une chaise en bois", "Peindre un mur", "Changer un pneu de voiture", "Entretenir une bicyclette",
    "Un exercice pour les jambes", "S'étirer le matin", "Courir plus longtemps", "Mieux dormir la nuit",
    "Écrire une lettre de motivation", "Préparer un budget", "Comprendre ses impôts", "Acheter une maison",
    "Choisir un mot de passe", "Installer un logiciel", "Programmer en Python", "Utiliser une intelligence artificielle",
    "Créer un site web", "Prendre une belle photo", "Monter une vidéo", "Apprendre la guitare", "Une chanson connue",
    "Un film à voir", "L'histoire d'un roi", "La philosophie antique", "Une loi et ses conséquences", "Les planètes",
    "Un animal sauvage", "Soigner un chat", "Éduquer un chien", "Un jeu pour les enfants", "Apprendre une langue",
    "Voyager à petit prix", "La météo de demain", "Une nouvelle politique", "Un match de hockey", "Tricoter un foulard",
    "How to cook a simple meal", "Fix a common problem at home", "A quick workout", "A tool for developers",
    "Travel tips", "Science news",
)


def dossier_modele() -> Path:
    return dossier_cache_utilisateur() / "modeles" / MODELE


def modele_pret() -> bool:
    """Les fichiers sont là, à la bonne taille (l'empreinte a été vérifiée avant qu'ils prennent ce nom)."""
    d = dossier_modele()
    try:
        return all((d / nom).stat().st_size == octets for nom, (_, octets, _) in FICHIERS.items())
    except OSError:
        return False


def _sha(f: Path) -> str:
    h = hashlib.sha256()
    with f.open("rb") as x:
        while morceau := x.read(1 << 20):
            h.update(morceau)
    return h.hexdigest()


def verifier_modele() -> None:
    """Un fichier qui n'a pas l'empreinte attendue est mis de côté, jamais chargé : l'interface redit « modèle absent »."""
    d = dossier_modele()
    for nom, (_, _, sha) in FICHIERS.items():
        if _sha(d / nom) != sha:
            os.replace(d / nom, d / f"{nom}.abime")
            raise ValueError(t("Le modèle gardé sur l’ordinateur est abîmé : il a été mis de côté. Décoche, puis recoche pour le télécharger."))


def actif(cfg: Config) -> bool:
    return bool((cfg.data.get("recherche") or {}).get("par_le_sens"))


# ------------------------------------------------------------------ téléchargement, une seule fois, sur clic
class Telechargement:
    def __init__(self):
        self._verrou = threading.Lock()
        self._etat = {"actif": False, "pct": 0, "erreur": ""}

    def lire(self) -> dict:
        with self._verrou:
            return dict(self._etat)

    def demarrer(self, ensuite: Callable[[], None] = lambda: None) -> bool:
        with self._verrou:
            if self._etat["actif"]:
                return False
            self._etat = {"actif": True, "pct": 0, "erreur": ""}
        threading.Thread(target=self._tirer, args=(ensuite,), daemon=True, name="sens-modele").start()
        return True

    def _tirer(self, ensuite) -> None:
        erreur = ""
        try:
            recuperer(lambda pct: self._etat.update(pct=pct))
        except Exception as e:  # réseau coupé, disque plein, fichier abîmé : l'usager le voit et peut réessayer
            _log.warning("modèle de sens : %s", e)
            erreur = str(e)[:300] or type(e).__name__
        with self._verrou:
            self._etat.update(actif=False, erreur=erreur)
        if not erreur:
            ensuite()


def recuperer(progres: Callable[[int], None], ouvrir=urllib.request.urlopen) -> None:
    d = dossier_modele()
    d.mkdir(parents=True, exist_ok=True)
    total, fait = sum(o for _, o, _ in FICHIERS.values()), 0
    for nom, (adresse, octets, sha) in FICHIERS.items():
        cible = d / nom
        if cible.is_file() and cible.stat().st_size == octets and _sha(cible) == sha:
            fait += octets
            continue
        partiel, empreinte, recu = d / f"{nom}.{os.getpid()}.part", hashlib.sha256(), 0
        try:
            with ouvrir(urllib.request.Request(adresse, headers={"User-Agent": "reelcortex"}), timeout=60) as r, partiel.open("wb") as f:
                while morceau := r.read(1 << 20):
                    recu += len(morceau)
                    if recu > octets:
                        break
                    empreinte.update(morceau)
                    f.write(morceau)
                    progres(int((fait + recu) * 100 / total))
            if recu != octets or empreinte.hexdigest() != sha:
                raise ValueError(t("le fichier reçu n’est pas celui attendu; rien n’a été gardé"))
            os.replace(partiel, cible)
        finally:
            partiel.unlink(missing_ok=True)
        fait += octets


TELECHARGEMENT = Telechargement()


# ------------------------------------------------------------------ le modèle : texte -> nombres
class Encodeur:
    """Chargé à la première question, retiré de la mémoire après un moment sans servir."""

    def __init__(self):
        self._verrou = threading.Lock()
        self._session = self._mots = None
        self._dernier = 0.0

    @property
    def pret(self) -> bool:
        return self._session is not None

    def _charger(self) -> None:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        d, options = dossier_modele(), ort.SessionOptions()
        verifier_modele()  # le fichier gardé sur le disque a pu être abîmé ou remplacé depuis son téléchargement
        options.intra_op_num_threads = max(1, (os.cpu_count() or 2) // 2)  # la moitié des cœurs : l'ordi reste utilisable
        options.log_severity_level = 3
        mots = Tokenizer.from_file(str(d / "mots.json"))
        mots.enable_truncation(MOTS_MAX)
        mots.no_padding()
        self._session = ort.InferenceSession(str(d / "modele.onnx"), options, providers=["CPUExecutionProvider"])
        self._mots = mots

    def encoder(self, textes: list[str]):
        import numpy as np

        with self._verrou:
            if self._session is None:
                self._charger()
                self._veiller()
            codes = [self._mots.encode(x) for x in textes]
            large = max(1, max(len(c.ids) for c in codes))
            ids = np.zeros((len(codes), large), np.int64)
            masque = np.zeros_like(ids)
            for i, c in enumerate(codes):
                ids[i, :len(c.ids)], masque[i, :len(c.ids)] = c.ids, 1
            sortie = self._session.run(None, {"input_ids": ids, "attention_mask": masque})[0]
            self._dernier = time.monotonic()
        v = (sortie * masque[..., None]).sum(1) / np.maximum(1, masque.sum(1, keepdims=True))
        return _unitaire(v).astype(np.float32)

    def _veiller(self) -> None:
        def tour():
            while True:
                time.sleep(REPOS_S / 4)
                with self._verrou:
                    if self._session is None or time.monotonic() - self._dernier > REPOS_S:
                        self._session = self._mots = None
                        return
        threading.Thread(target=tour, daemon=True, name="sens-repos").start()


ENCODEUR = Encodeur()


def _unitaire(v):
    import numpy as np

    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ------------------------------------------------------------------ les nombres de chaque fiche
def texte_de(entete: dict, titre: str) -> str:
    mots = ", ".join(map(str, (entete.get("mots_cles") or []) + (entete.get("aliases") or [])))
    return f"{entete.get('titre') or titre}. {entete.get('resume') or ''} {mots}"[:1200]


def _ouvrir(cfg: Config) -> sqlite3.Connection:
    cfg.interne.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(cfg.interne / "sens.sqlite", timeout=20)
    db.execute("CREATE TABLE IF NOT EXISTS vecteurs (chemin TEXT PRIMARY KEY, version TEXT, vu TEXT, empreinte TEXT, v BLOB)")
    return db


def synchroniser(cfg: Config, encodeur=None, continuer: Callable[[], bool] = lambda: True, progres=lambda fait, total: None) -> int:
    """Met les nombres à jour (fiches nouvelles, changées, retirées). Rend le nombre de fiches relues par le modèle.
    Interrompu, il garde ce qui est fait et reprend au même endroit."""
    encodeur = encodeur or ENCODEUR
    db = _ouvrir(cfg)
    try:
        connus = {c: (vu, e) for c, version, vu, e in db.execute("SELECT chemin, version, vu, empreinte FROM vecteurs") if version == VERSION}
        presents, a_faire = set(), []
        for f in fiches_du_cerveau(cfg.cerveau):
            chemin = f.relative_to(cfg.cerveau).as_posix()
            presents.add(chemin)
            s = f.stat()
            vu = f"{s.st_mtime_ns}-{s.st_size}"
            if connus.get(chemin, ("",))[0] == vu:
                continue
            texte = texte_de(lire_entete(f)[0], f.stem)
            e = hashlib.sha256(texte.encode("utf-8", "replace")).hexdigest()
            if chemin in connus and connus[chemin][1] == e:  # le corps a changé, pas ce qu'on compare
                db.execute("UPDATE vecteurs SET vu = ? WHERE chemin = ?", (vu, chemin))
                continue
            a_faire.append((chemin, vu, e, texte))
        db.executemany("DELETE FROM vecteurs WHERE chemin = ?",
                       [(c,) for c, in db.execute("SELECT chemin FROM vecteurs").fetchall() if c not in presents])
        db.commit()
        a_faire.sort(key=lambda x: len(x[3]))  # textes de même longueur ensemble : plus rapide
        faits = 0
        for i in range(0, len(a_faire), 8):
            if not continuer():
                break
            lot = a_faire[i:i + 8]
            for (chemin, vu, e, _), v in zip(lot, encodeur.encoder([x[3] for x in lot])):
                db.execute("INSERT OR REPLACE INTO vecteurs VALUES (?,?,?,?,?)", (chemin, VERSION, vu, e, v.tobytes()))
            db.commit()
            faits += len(lot)
            progres(faits, len(a_faire))
        return faits
    finally:
        db.close()


class _Memoire:
    """La dernière table lue, gardée tant que le fichier ne change pas."""

    def __init__(self):
        self._verrou = threading.Lock()
        self._cle = None
        self._chemins, self._table, self._milieu = [], None, None
        self._reperes: tuple = (None, None)  # (modèle, ses repères) : le modèle lui-même, son id() peut resservir

    def lire(self, cfg: Config, encodeur):
        import numpy as np

        f = cfg.interne / "sens.sqlite"
        s = f.stat()
        cle = (str(f), s.st_mtime_ns, s.st_size)
        with self._verrou:
            if cle != self._cle:
                db = _ouvrir(cfg)
                try:
                    lignes = db.execute("SELECT chemin, v FROM vecteurs WHERE version = ? ORDER BY chemin", (VERSION,)).fetchall()
                finally:
                    db.close()
                if not lignes:
                    return [], None, None
                if self._reperes[0] is not encodeur:
                    self._reperes = (encodeur, encodeur.encoder(list(REPERES)))
                brut = np.stack([np.frombuffer(v, np.float32) for _, v in lignes])
                self._milieu = np.concatenate([brut, self._reperes[1]]).mean(0)
                self._chemins, self._table, self._cle = [c for c, _ in lignes], _unitaire(brut - self._milieu), cle
            return self._chemins, self._table, self._milieu


_MEMOIRE = _Memoire()


def seuil(n: int) -> float:
    """Plus il y a de fiches, plus l'une d'elles ressemble à la question par hasard : 0,20 jusqu'à 100, 0,27 dès 1000."""
    part = min(1.0, max(0.0, math.log10(max(n, 1)) - 2))
    return SEUIL_PETIT + (SEUIL_GROS - SEUIL_PETIT) * part


def comparer(cfg: Config, question: str, permis: Callable[[str], bool] = lambda c: True, encodeur=None) -> tuple[list[str], list[str], set[str]]:
    """(proches, un peu moins proches, sans rapport) parmi les fiches permises, chaque liste de la plus proche à la moins
    proche. Le deuxième groupe part des meilleures fiches : ce qui leur ressemble ET a un lien avec la question. Mesuré sur
    1200 fiches : une sur deux y est utile, contre une sur trois en baissant simplement le seuil."""
    encodeur = encodeur or ENCODEUR
    chemins, table, milieu = _MEMOIRE.lire(cfg, encodeur)
    if not chemins:
        return [], [], set()
    mini, vise = seuil(len(chemins)), _unitaire(encodeur.encoder([question])[0] - milieu)
    notes = table @ vise
    ordre = [int(i) for i in (-notes).argsort() if notes[i] >= mini and permis(chemins[i])]
    fortes = [i for i in ordre if notes[i] >= RELATIF * notes[ordre[0]]][:MAX_SENS]
    if fortes:
        cousines = table @ _unitaire(vise + table[fortes[:3]].mean(0))
        gardees = set(fortes)
        moins = [int(i) for i in (-cousines).argsort() if cousines[i] >= COUSINES * mini and notes[i] >= RAPPORT * mini
                 and i not in gardees and permis(chemins[i])][:MOINS_MAX]
    else:
        moins = [int(i) for i in (-notes).argsort()[:200] if notes[i] >= SANS_FORTE * mini and permis(chemins[i])][:SANS_FORTE_MAX]
    loin = {chemins[i] for i in (notes < RAPPORT * mini).nonzero()[0]}
    return [chemins[i] for i in fortes], [chemins[i] for i in moins], loin


def proches(cfg: Config, question: str, permis: Callable[[str], bool] = lambda c: True, encodeur=None) -> list[str]:
    """Les fiches permises qui parlent de la même chose. Souvent aucune : c'est voulu."""
    return comparer(cfg, question, permis, encodeur)[0]


# ------------------------------------------------------------------ mise à jour en arrière-plan
class Entretien:
    """Une seule mise à jour à la fois, relancée au plus une fois par minute quand on cherche."""

    def __init__(self):
        self._verrou = threading.Lock()
        self._etat = {"actif": False, "fait": 0, "total": 0, "erreur": ""}
        self._dernier: dict[str, float] = {}

    def lire(self) -> dict:
        with self._verrou:
            return dict(self._etat)

    def demander(self, cfg: Config, tout_de_suite: bool = False) -> bool:
        cle = str(cfg.cerveau)
        with self._verrou:
            if self._etat["actif"] or (not tout_de_suite and time.monotonic() - self._dernier.get(cle, -1e9) < RAFRAICHIR_S):
                return False
            self._etat = {"actif": True, "fait": 0, "total": 0, "erreur": ""}
        threading.Thread(target=self._passer, args=(cfg, cle), daemon=True, name="sens-fiches").start()
        return True

    def _passer(self, cfg: Config, cle: str) -> None:
        erreur = ""
        try:
            synchroniser(cfg, progres=lambda fait, total: self._etat.update(fait=fait, total=total))
        except Exception as e:
            _log.warning("recherche par le sens, mise à jour : %s", e)
            erreur = str(e)[:300] or type(e).__name__
        with self._verrou:
            self._dernier[cle] = time.monotonic()
            self._etat.update(actif=False, erreur=erreur)


ENTRETIEN = Entretien()


# ------------------------------------------------------------------ la recherche de l'application
def _melanger(mots: list[str], tous_les_mots: bool, sens: list[str], courte: bool) -> list[str]:
    """Fusion par rang (RRF). Un ou deux mots exacts : ils passent d'abord. Une phrase : le sens compte un peu plus."""
    poids = (1.5 if courte else 0.8) if tous_les_mots else 0.1
    notes: dict[str, float] = {}
    for liste, p in ((mots, poids), (sens, 1.0)):
        for rang, c in enumerate(liste):
            notes[c] = notes.get(c, 0.0) + p / (5 + rang)
    return sorted(notes, key=lambda c: -notes[c])


_preparation = threading.Lock()


def preparer(cfg: Config) -> bool:
    """Charge le modèle en arrière-plan quand on ouvre la recherche : la première question ne l'attend plus (TASK-130)."""
    if not (actif(cfg) and modele_pret()) or ENCODEUR.pret or not _preparation.acquire(blocking=False):
        return False

    def tour():
        try:
            ENCODEUR.encoder(["bonjour"])
        except Exception as e:
            _log.warning("recherche par le sens : %s", e)
        finally:
            _preparation.release()
    threading.Thread(target=tour, daemon=True, name="sens-preparation").start()
    return True


def chercher(cfg: Config, requete: str, n: int = 30, categorie: str | None = None,
             permis: Callable[[str], bool] = lambda c: True, encodeur=None) -> list[dict]:
    """Même forme que `Index.chercher`. Une fiche trouvée seulement par le sens porte `sens: True`. Les fiches un peu moins
    proches viennent APRÈS toutes les autres et portent `moins: True` : l'interface les montre à part, plus discrètes."""
    index = Index(cfg.interne / "index.sqlite")
    try:
        lignes, tous = index.chercher_detail(requete, n=max(n, 100), categorie=categorie, permis=permis)
        if not (actif(cfg) and modele_pret()) and encodeur is None:
            # sans le sens non plus, on ne laisse pas croire qu'une fiche qui n'a qu'un des mots répond à toute la question
            return lignes[:n] if tous else [r | {"moins": True} for r in lignes[:n]]
        utiles = [m for m in re.findall(r"\w+", normaliser(requete)) if m not in MOTS_VIDES and len(m) > 1]
        if len("".join(utiles)) < 4:
            return lignes[:n]
        try:
            if encodeur is None:
                ENTRETIEN.demander(cfg)
            dans = f"{categorie}/" if categorie else ""
            fortes, moins, loin = (
                x if isinstance(x, set) else [c for c in x if est_fiche(cfg.cerveau, c)]
                for x in comparer(cfg, requete, lambda c: c.startswith(dans) and permis(c), encodeur))
        except Exception as e:  # le modèle ne doit jamais empêcher de chercher
            _log.warning("recherche par le sens : %s", e)
            return lignes[:n]
        par_mots = {r["chemin"]: r for r in lignes}
        exactes = [r["chemin"] for r in lignes]
        # à part : les fiches qui n'ont qu'une partie des mots, ou qui les ont seulement au fil du texte en parlant d'autre chose
        if tous:
            en_vue = index.en_vue(requete)
            au_passage = [c for c in exactes if c in loin and c not in en_vue]
        else:
            au_passage = [c for c in exactes if not (fortes and c in loin)][:MOTS_PARTIELS]  # un seul mot commun, autre sujet : non
        au_passage = [c for c in au_passage if c not in fortes]
        a_part = set(au_passage) if tous else set(exactes) - set(fortes)
        ordre = _melanger([c for c in exactes if c not in a_part], tous, fortes, len(utiles) <= 2)[:n]
        suite = _melanger(au_passage, True, [c for c in moins if c not in ordre], False)[:max(0, min(n - len(ordre), MOINS_MAX + MOTS_PARTIELS))]
        # un ou deux mots : seules les fiches qui les ont sont des résultats (et brillent dans le cerveau). Celles trouvées par le
        # sens passent à part : « Général Tao » donnait une fiche sur l'armée, « poulet » un exercice à la poulie. Une phrase
        # entière, elle, se comprend par le sens : ses fiches restent en tête.
        if len(utiles) <= 2:
            exacts = [c for c in ordre if tous and c in par_mots]
            ordre, suite = exacts, [*[c for c in ordre if c not in exacts], *suite][:max(0, min(n - len(exacts), 2 * MOINS_MAX + MOTS_PARTIELS))]
        resumes = index.resumes([c for c in [*ordre, *suite] if c not in par_mots])

        def ligne(c: str) -> dict:
            return par_mots.get(c) or {"chemin": c, "categorie": resumes[c][0], "resume": resumes[c][1], "extrait": "", "sens": True}
        connues = par_mots.keys() | resumes.keys()
        return [ligne(c) for c in ordre if c in connues] + [{**ligne(c), "moins": True} for c in suite if c in connues]
    finally:
        index.db.close()


def etat(cfg: Config) -> dict:
    pret, faites = modele_pret(), 0
    if pret and (cfg.interne / "sens.sqlite").is_file():
        db = _ouvrir(cfg)
        try:
            faites = db.execute("SELECT COUNT(*) FROM vecteurs WHERE version = ?", (VERSION,)).fetchone()[0]
        finally:
            db.close()
    return {"actif": actif(cfg), "modele_pret": pret, "fiches": faites, "taille_mo": round(sum(o for _, o, _ in FICHIERS.values()) / 1e6),
            "telechargement": TELECHARGEMENT.lire(), "lecture": ENTRETIEN.lire()}


def regler(cfg: Config, allumer: bool) -> dict:
    """Allumer : télécharge le modèle s'il manque, puis lit les fiches. Éteindre : garde le modèle et les nombres."""
    cfg.data.setdefault("recherche", {})["par_le_sens"] = bool(allumer)
    cfg.sauver()
    if allumer:
        if modele_pret():
            ENTRETIEN.demander(cfg, tout_de_suite=True)
        else:
            TELECHARGEMENT.demarrer(lambda: ENTRETIEN.demander(cfg, tout_de_suite=True))
    return etat(cfg)
