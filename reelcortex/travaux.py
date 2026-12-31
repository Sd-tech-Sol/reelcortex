"""L'ouvrier : traite la file d'attente en arrière-plan pendant que l'interface est ouverte.

Un seul fil d'exécution, une vidéo à la fois, sous le même verrou que `s2b traiter`. Il publie ses
étapes (événements numérotés) que le serveur relaie à l'interface en direct.
"""
from __future__ import annotations

import threading
from datetime import datetime
import time
from collections import deque
from typing import Callable

from . import eveil, journal, pipeline, structure
from .config import Config
from .langue import marquer as _t, t
from .moteurs import LimiteAtteinte, MOTEURS_NOMS, creer as creer_moteur, detecter_limite

CONSEILS = [
    (("no video found",),
     _t("Vidéo introuvable sans être connecté. Si elle s'ouvre dans ton navigateur seulement une fois connecté, "
        "ajoute tes cookies dans Réglages › Vidéos privées, puis Réessayer. Sinon, elle a peut-être été retirée.")),
    (("confirm your age", "age-restricted", "inappropriate for some users", "login required", "log in",
      "cookies", "private", "not available to you", "registered users"),
     _t("Vidéo privée ou avec restriction d'âge : ajoute tes cookies dans Réglages › Vidéos privées, puis Réessayer.")),
    (("unsupported url", "no video formats", "is not a valid url"),
     _t("Ce lien ne mène pas à une vidéo reconnue. Ouvre-le dans ton navigateur pour vérifier.")),
    (("404", "not found", "removed", "no longer available", "does not exist", "deleted"),
     _t("La vidéo n'existe plus ou a été retirée par son auteur.")),
    (("timed out", "timeout", "getaddrinfo", "connection", "network", "temporary failure"),
     _t("Problème de connexion Internet. Vérifie ta connexion, puis Réessayer.")),
    (("limite d'utilisation atteinte", "usage limit reached on"),
     _t("Ton abonnement d'IA a atteint sa limite. Ce n'est pas un échec de la vidéo : elle reste dans la "
        "file et repartira automatiquement à l'heure de reprise (ou avec un moteur de secours, Réglages "
        "› Moteur IA).")),
    (("usage limit", "hour limit", "out of usage credits", "rate limit", "hit your limit"),
     _t("Limite d'utilisation de l'IA atteinte (ancien essai). Réessayer quand l'abonnement est rechargé.")),
    (("claude code", "`claude`"), _t("Le moteur Claude Code ne répond pas : ouvre Réglages › Moteur IA et clique sur Tester.")),
    (("codex",), _t("Le moteur Codex ne répond pas : ouvre Réglages › Moteur IA et clique sur Tester.")),
    (("ollama",), _t("Ollama ne répond pas : vérifie qu'il est lancé, puis Réglages › Moteur IA › Tester.")),
    (("clé api", "api key", "credit", "billing"), _t("Problème de clé API : vérifie-la dans Réglages › Moteur IA.")),
    (("ffmpeg",), _t("ffmpeg manque ou est abîmé : relance l'installation (INSTALLER.cmd).")),
    (("json",), _t("L'IA a mal répondu cette fois. Réessayer suffit souvent.")),
]


def conseil(erreur: str) -> str:
    e = (erreur or "").lower()
    for mots, texte in CONSEILS:
        if any(m in e for m in mots):
            return t(texte)
    return t("Réessaie. Si ça recommence, ouvre le lien dans ton navigateur pour vérifier qu'il marche.")


def marque_en_cours(cfg: Config):
    """Le fichier qui dit que la file travaillait (TASK-089, reprise à l'ouverture)."""
    return cfg.interne / "file_en_cours"


def a_reprendre(cfg: Config) -> bool:
    """Vrai si la file travaillait quand le programme s'est fermé (et que la reprise est voulue)."""
    return bool(cfg["moteur"].get("reprendre_au_demarrage", True)) and marque_en_cours(cfg).exists()


class Ouvrier:
    def __init__(self, cfg_actuel: Callable[[], Config | None]):
        self._cfg = cfg_actuel
        self._fil: threading.Thread | None = None
        self._verrou = threading.Lock()
        self._arret = threading.Event()
        self._journal: deque[dict] = deque(maxlen=300)
        self._n = 0
        self.statut: dict = {"actif": False, "source": None, "etape": 0, "texte": "", "lot_fait": 0,
                             "lot_total": 0, "ok": 0, "echecs": 0, "moyenne_s": None, "restant_s": None,
                             "en_pause": False, "limite": None, "moteur": None, "paralleles": False, "voies": {},
                             "hors_sujet": 0}
        self.attente_max_s = 12 * 3600  # garde-fou : jamais plus de 12 h d'attente d'un coup
        self._durees: deque[float] = deque(maxlen=12)  # temps des dernières vidéos : base du temps restant

    # --- événements
    def publier(self, genre: str, **donnees) -> None:
        with self._verrou:
            self._n += 1
            self._journal.append({"n": self._n, "genre": genre, "quand": time.time(), **donnees})
        self._au_journal(genre, donnees)

    JOURNALISES = {"debut": "INFO", "fin": "INFO", "erreur": "ERREUR", "echec": "ERREUR", "limite": "ATTENTION",
                   "attente": "ATTENTION", "info": "INFO", "reussi": "INFO", "hors_sujet": "INFO"}

    def _au_journal(self, genre: str, d: dict) -> None:
        """Le journal sur disque garde ce qui aide à comprendre un problème (pas chaque étape)."""
        niveau = self.JOURNALISES.get(genre)
        if not niveau:
            return
        try:
            cfg = self._cfg()
        except Exception:
            cfg = None
        if cfg is None:
            return
        voie = f"[{d['voie']}] " if d.get("voie") else ""
        quoi = {
            "debut": "Traitement lancé",
            "fin": f"Traitement arrêté : {d.get('ok', 0)} fiche(s), {d.get('echecs', 0)} échec(s)"
                   + (" (pause)" if d.get("en_pause") else ""),
            "erreur": f"Erreur : {d.get('message', '')} — {d.get('conseil', '')}",
            "echec": f"Échec {d.get('source', '')} : {d.get('erreur', '')}",
            "limite": f"Limite d'IA sur {d.get('moteur', '')}, reprise {d.get('reprise', '')} : {d.get('message', '')}",
            "attente": f"En attente de la reprise à {d.get('reprise', '')} ({', '.join(d.get('moteurs') or [])})",
            "info": f"{d.get('source') or ''} {d.get('texte', '')}".strip(),
            "reussi": f"Fiche {d.get('fiche', '')} ({d.get('source', '')})",
            "hors_sujet": f"Hors sujet, mise de côté : {d.get('source', '')} — {d.get('raison', '')}",
        }[genre]
        journal.ecrire(cfg.interne, niveau, voie + quoi, d.get("trace", ""))

    def evenements(self, depuis: int) -> list[dict]:
        with self._verrou:
            return [e for e in self._journal if e["n"] > depuis]

    @property
    def dernier(self) -> int:
        return self._n

    # --- commande
    def actif(self) -> bool:
        return bool(self._fil and self._fil.is_alive())

    def lancer(self) -> bool:
        """Démarre l'ouvrier s'il dort. Renvoie False s'il travaillait déjà."""
        with self._verrou:
            if self._fil and self._fil.is_alive():
                return False
            self._arret.clear()
            self.statut["en_pause"] = False
            self._fil = threading.Thread(target=self._boucle, name="s2b-ouvrier", daemon=True)
            self._fil.start()
            return True

    def arreter(self) -> None:
        """Pause : arrêt propre après la vidéo en cours (la file reste sur le disque; « lancer » reprend)."""
        self._arret.set()
        self.statut["en_pause"] = True

    def attendre(self, delai: float = 30) -> None:
        if self._fil:
            self._fil.join(delai)

    # --- travail
    def _boucle(self) -> None:
        cfg = self._cfg()
        if cfg is None:
            return
        self.statut.update(actif=True, source=None, etape=0, texte="", lot_fait=0, lot_total=0, ok=0, echecs=0,
                           restant_s=None, limite=None, moteur=None, par_moteur={})
        # TASK-089 : marque « la file travaille ». Retirée à la fin normale, à la pause ou sur une erreur; si le
        # programme est fermé ou l'ordinateur redémarré en plein travail, elle reste, et la file reprend à l'ouverture.
        marque = marque_en_cours(cfg)
        try:
            marque.parent.mkdir(parents=True, exist_ok=True)
            marque.write_text(datetime.now().isoformat(timespec="seconds"), encoding="utf-8")
        except OSError:
            pass
        self.publier("debut")
        try:
            # toute la nuit s'il le faut : l'ordinateur ne s'endort pas tant que la file apprend (TASK-089)
            with eveil.garder_eveille(bool(cfg["moteur"].get("garder_eveille", True))), \
                    pipeline.verrou_traitement(cfg) as rafraichir:
                self._traiter(cfg, rafraichir)
        except pipeline.DejaEnCours as e:
            self.publier("erreur", message=str(e), conseil=t("Regarde s’il y a une autre fenêtre « ReelCortex » ouverte. Si rien n’avance nulle part, "
                                                             "réessaie dans 3 minutes : un traitement figé est remplacé automatiquement."))
        except Exception as e:  # le moteur ne démarre pas, etc. : rien n'est marqué en échec
            import traceback
            self.publier("erreur", message=str(e), conseil=conseil(str(e)),
                         trace="".join(traceback.format_exception(type(e), e, e.__traceback__)))
        finally:
            try:
                marque.unlink(missing_ok=True)
            except OSError:
                pass
            self.statut.update(actif=False, source=None, etape=0, texte="", restant_s=None)
            self.publier("fin", ok=self.statut["ok"], echecs=self.statut["echecs"], en_pause=self.statut["en_pause"])
        if self.statut["ok"]:
            threading.Thread(target=self._mondes_nouveaux, args=(cfg,), name="s2b-mondes-ia", daemon=True).start()

    def _mondes_nouveaux(self, cfg: Config) -> None:
        """TASK-047 : une nouvelle catégorie sans monde à elle → l'IA de l'usager en propose un, selon la charte.
        Jamais appliqué tout seul; désactivable (Réglages : mondes.ia_auto = false)."""
        try:
            nom = str(cfg["moteur"].get("nom") or "")
            if nom == "factice" or not (cfg.data.get("mondes") or {}).get("ia_auto", True):
                return
            from . import mondes
            from .graphe import fiches_du_cerveau
            from .moteurs import leger
            categories = sorted({f.relative_to(cfg.cerveau).parts[0] for f in fiches_du_cerveau(cfg.cerveau)})

            def fabrique():
                m = creer_moteur(nom, cfg)
                m.verifier()
                return leger(m)
            for c in mondes.proposer_nouveaux(cfg, categories, fabrique):
                self.publier("info", source=None, texte=t("Nouveau monde proposé pour « {0} » : ouvre son monde pour le voir.", c))
        except Exception:  # noqa: BLE001 — jamais bloquant
            return

    # --- moteurs : le principal, puis les relèves quand une limite d'utilisation est atteinte
    @staticmethod
    def moteurs_voulus(cfg: Config) -> list[str]:
        principal = str(cfg["moteur"].get("nom") or "claude-code")
        releve = [m.strip() for m in str(cfg["moteur"].get("releve") or "").split(",") if m.strip()]
        return list(dict.fromkeys([principal] + [m for m in releve if m in MOTEURS_NOMS]))

    @staticmethod
    def moteurs_paralleles(cfg: Config) -> list[str]:
        """Moteurs qui travaillent EN MÊME TEMPS (une voie chacun). Moins de deux : une seule voie, avec relèves."""
        noms = [m.strip() for m in str(cfg["moteur"].get("paralleles") or "").split(",") if m.strip()]
        return list(dict.fromkeys(m for m in noms if m in MOTEURS_NOMS))

    def _choisir_moteur(self, cfg: Config, epuises: dict, refuses: set, noms: list[str] | None = None, voie: str = ""):
        """Premier moteur disponible; None si tous sont en limite (on attendra la plus proche reprise)."""
        noms = noms or self.moteurs_voulus(cfg)
        maintenant = datetime.now()
        for nom in [n for n, r in epuises.items() if r <= maintenant]:
            del epuises[nom]
        for nom in noms:
            if nom in epuises or nom in refuses:
                continue
            try:
                m = creer_moteur(nom, cfg)
                m.verifier()
            except Exception as e:
                if nom == noms[0] and not epuises:
                    raise  # le moteur de cette voie ne démarre pas du tout : erreur claire, rien en échec
                refuses.add(nom)
                self.publier("info", source=None, voie=voie, texte=t("Moteur de secours {0} indisponible : {1}", nom, e))
                continue
            return nom, m
        return None, None

    def _attendre_reprise(self, epuises: dict, rafraichir=lambda: None, voie: str = "", encore=lambda: True) -> bool:
        """Attend la plus proche reprise. False si la pause a été demandée pendant l'attente."""
        reprise = min(epuises.values())
        secondes = max(5.0, min((reprise - datetime.now()).total_seconds(), self.attente_max_s))
        texte = t("en attente : limite d'IA, reprise à {0}", f"{reprise:%H:%M}")
        if voie:
            self._voie_maj(voie, source=None, etape=0, texte=texte)
        else:
            self.statut.update(source=None, etape=0, texte=texte)
        self.publier("attente", voie=voie, reprise=reprise.isoformat(timespec="minutes"), secondes=int(secondes),
                     moteurs=sorted(epuises))
        fin = time.time() + secondes
        while time.time() < fin:
            rafraichir()  # le verrou du cerveau reste « vivant » pendant l'attente
            if self._arret.wait(min(5.0 if voie else 30.0, max(0.1, fin - time.time()))):
                return False
            if not encore():  # les autres voies ont tout fini : plus rien à attendre
                return True
        return True

    @staticmethod
    def remettre_limites(etat) -> int:
        """Les vidéos en « échec » à cause d'une limite d'IA ou d'une fermeture du programme retournent dans la file."""
        n = 0
        for e in etat.echecs():
            err = e["erreur"] or ""
            if detecter_limite("", err) or "limite d'utilisation" in err.lower() or pipeline.est_interruption(err):
                n += etat.remettre(e["source"])
        return n

    # --- voies : une seule (moteur choisi + relèves) ou une par moteur en parallèle
    def _voie_maj(self, voie: str, **champs) -> None:
        with self._verrou:
            self.statut.setdefault("voies", {}).setdefault(voie, {}).update(champs)
            actives = [v for v in self.statut["voies"].values() if v.get("source")]
            principale = actives[0] if actives else {}
            self.statut.update(source=principale.get("source"), etape=principale.get("etape", 0),
                               texte=principale.get("texte", ""))

    def _compter(self, moteur: str | None, genre: str, secondes: float) -> None:
        """Qui fait quoi pendant cette séance (graphique du partage dans Apprendre)."""
        with self._verrou:
            c = self.statut.setdefault("par_moteur", {}).setdefault(moteur or "inconnu",
                                                                     {"ok": 0, "echecs": 0, "hors_sujet": 0, "secondes": 0})
            c[genre] = c.get(genre, 0) + 1
            c["secondes"] = int(c.get("secondes", 0) + secondes)

    def _traiter(self, cfg: Config, rafraichir) -> None:
        etat, _ = pipeline.ouvrir(cfg)
        pipeline.ramasser_entrees(cfg, etat)
        pipeline.nettoyer_preparations(cfg)
        remis = self.remettre_limites(etat)
        if remis:
            self.publier("info", source=None, texte=t("{0} vidéo(s) en échec à cause d'une limite d'IA ou d'une "
                                                       "fermeture du programme remise(s) dans la file.", remis))
        paralleles = self.moteurs_paralleles(cfg)
        self._partage = {"pris": set(), "verrou": threading.Lock(), "ecriture": threading.Lock(),
                         "prep": threading.Semaphore(max(1, int(cfg["moteur"].get("preparations") or 1)))}
        self.statut["voies"] = {}
        if len(paralleles) < 2:
            self.statut["paralleles"] = False
            self._voie(cfg, rafraichir, self.moteurs_voulus(cfg), "", seule=True)
        else:
            self.statut["paralleles"] = True
            self.publier("info", source=None, texte=t("Apprentissage en parallèle : {0}.", ', '.join(paralleles)))
            erreurs: list[Exception] = []
            self._faits_par_voie: dict[str, int] = {}  # vidéos terminées par chaque voie

            def lancer_voie(nom):
                try:
                    for essai in range(4):
                        faits = self._faits_par_voie.get(nom, 0)
                        try:
                            self._voie(cfg, rafraichir, [nom], nom, seule=False)
                            return
                        except Exception as e:  # elle travaillait bien : panne passagère (disque occupé…), elle reprend
                            if essai == 3 or self._faits_par_voie.get(nom, 0) == faits or self._arret.is_set():
                                raise
                            self.publier("info", source=None, voie=nom, texte=t("Voie {0} : petite panne, elle reprend ({1})", nom, e)[:300])
                except Exception as e:  # le moteur de cette voie ne démarre pas : les autres continuent
                    erreurs.append(e)
                    self._voie_maj(nom, source=None, texte=t("arrêtée : {0}", e)[:200])
                    self.publier("info", source=None, voie=nom, texte=t("Voie {0} arrêtée : {1}", nom, e)[:300])
            fils = [threading.Thread(target=lancer_voie, args=(nom,), name=f"s2b-voie-{nom}", daemon=True)
                    for nom in paralleles]
            for f in fils:
                f.start()
            for f in fils:
                f.join()
            if len(erreurs) == len(fils):
                raise erreurs[0]
        etat, _ = pipeline.ouvrir(cfg)
        structure.regenerer_index(cfg.cerveau, cfg.categories)
        structure.ecrire_echecs(cfg.cerveau, etat.echecs())

    def _prendre(self, etat) -> tuple[str | None, int]:
        P = self._partage
        with P["verrou"]:
            source = etat.prochain(P["pris"])
            if source is None:
                return None, 0
            reste = etat.restants(P["pris"])
            P["pris"].add(source)
            return source, reste

    def _pris(self) -> set[str]:
        """Copie de ce que les voies ont en main. Lire l'ensemble partagé pendant qu'une autre voie le change arrêtait cette
        voie pour de bon (« Set changed size during iteration », TASK-136)."""
        with self._partage["verrou"]:
            return set(self._partage["pris"])

    def _rendre(self, source: str) -> None:
        with self._partage["verrou"]:
            self._partage["pris"].discard(source)

    def _voie(self, cfg: Config, rafraichir, noms: list[str], voie: str, seule: bool) -> None:
        etat, index = pipeline.ouvrir(cfg)  # connexions propres à ce fil
        P = self._partage
        moteur, nom_moteur = None, None
        epuises: dict[str, datetime] = {}
        refuses: set[str] = set()
        maj = (lambda **c: self._voie_maj(voie, **c)) if voie else (lambda **c: self.statut.update(**c))
        while not self._arret.is_set():
            if etat.prochain(self._pris()) is None:
                break
            if moteur is None or (epuises and nom_moteur != noms[0] and min(epuises.values()) <= datetime.now()):
                nom_moteur, moteur = self._choisir_moteur(cfg, epuises, refuses, noms, voie)
                if moteur is None:
                    if not self._attendre_reprise(epuises, rafraichir, voie,
                                                  encore=lambda: etat.prochain(self._pris()) is not None):
                        break
                    continue
                if epuises or (seule and self.statut.get("moteur") not in (None, nom_moteur)):
                    self.publier("info", source=None, voie=voie, texte=t("On continue avec {0}.", nom_moteur))
                maj(moteur=nom_moteur, limite=None)
                if seule:
                    self.statut.update(moteur=nom_moteur, limite=None)
            source, reste = self._prendre(etat)
            if source is None:
                break
            self.statut["lot_total"] = self.statut["lot_fait"] + reste + sum(
                1 for v in self.statut.get("voies", {}).values() if v.get("source"))
            rafraichir()
            maj(source=source, etape=0, texte=t("préparation"))
            self.publier("element", source=source, voie=voie, lot_fait=self.statut["lot_fait"],
                         lot_total=self.statut["lot_total"], restant_s=self.statut["restant_s"])
            debut = time.time()

            def progres(etape: int, texte: str, source=source) -> None:
                rafraichir()  # chaque étape prouve que le travail avance (verrou du cerveau)
                if not etape and texte.startswith(("en attente", t("en attente"))):  # file d'attente interne : affichée, pas annoncée
                    maj(texte=texte)
                    return
                if etape:
                    maj(etape=etape, texte=texte)
                    self.publier("etape", source=source, voie=voie, etape=etape, texte=texte)
                else:
                    self.publier("info", source=source, voie=voie, texte=texte)

            compte = True
            try:
                extra = {} if seule else {"prep_sem": P["prep"], "ecriture": P["ecriture"]}
                fiche = pipeline.traiter_un(source, cfg, moteur, index, progres=progres, **extra)
            except LimiteAtteinte as e:  # la vidéo n'y est pour rien : elle reste à faire
                self._rendre(source)
                epuises[nom_moteur] = e.reprise
                suivant = next((n for n in noms if n not in epuises and n not in refuses), None)
                lim = {"moteur": e.moteur, "reprise": e.reprise.isoformat(timespec="minutes"), "message": e.message}
                maj(limite=lim, source=None)
                if seule:
                    self.statut["limite"] = lim
                self.publier("limite", source=source, voie=voie, moteur=e.moteur, message=e.message,
                             reprise=e.reprise.isoformat(timespec="minutes"), releve=suivant,
                             autres=not seule)
                moteur = None
                continue
            except pipeline.Interrompu as e:  # programme fermé pendant la vidéo : elle reste à faire
                compte = False
                self.publier("info", source=source, voie=voie,
                             texte=t("Interrompue (programme fermé ou IA arrêtée) : elle reste dans la file. {0}", e)[:300])
            except pipeline.HorsSujet as e:  # aucune connaissance à garder : mise de côté, pas d'échec
                etat.ignorer(source)
                etat.db.execute("UPDATE elements SET erreur=? WHERE source=?", (t("Hors de tes sujets : {0}", e), source))
                etat.db.commit()
                structure.journaliser(cfg.cerveau, "hors sujet", "", source)
                self.statut["hors_sujet"] = self.statut.get("hors_sujet", 0) + 1
                self._compter(nom_moteur, "hors_sujet", time.time() - debut)
                self.publier("hors_sujet", source=source, voie=voie, raison=str(e)[:300])
            except Exception as e:
                etat.echoue(source, str(e), nom_moteur)
                structure.journaliser(cfg.cerveau, "échec", "", source)
                self.statut["echecs"] += 1
                self._compter(nom_moteur, "echecs", time.time() - debut)
                self.publier("echec", source=source, voie=voie, erreur=str(e)[:500], conseil=conseil(str(e)))
            else:
                rel = fiche.relative_to(cfg.cerveau).as_posix()
                etat.reussi(source, rel, nom_moteur)
                if voie:  # noté dès la réussite : une panne juste après (rangement, journal) n'efface pas ce progrès
                    self._faits_par_voie[voie] = self._faits_par_voie.get(voie, 0) + 1
                pipeline.terminer(cfg, source)
                structure.journaliser(cfg.cerveau, "ok", rel, source)
                self.statut["ok"] += 1
                self._compter(nom_moteur, "ok", time.time() - debut)
                self.publier("reussi", source=source, voie=voie, fiche=rel, moteur=nom_moteur)
            maj(source=None, etape=0, texte="")
            if not compte:
                continue  # interrompue : elle reste « prise », on ne la recommence pas dans la même séance
            self._rendre(source)  # terminée et notée dans la base : inutile de la retenir ici
            self.statut["lot_fait"] += 1
            self._durees.append(time.time() - debut)
            nb_voies = max(1, sum(1 for v in self.statut.get("voies", {}).values() if not v.get("limite"))) if voie else 1
            moyenne = sum(self._durees) / len(self._durees) / nb_voies
            reste = etat.restants(self._pris())
            self.statut.update(moyenne_s=round(moyenne, 1), restant_s=int(moyenne * reste))
