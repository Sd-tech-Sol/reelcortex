"""Le traitement complet d'une vidéo, et de toute la file d'attente."""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import threading
import tempfile
import time
from contextlib import ExitStack, contextmanager, nullcontext
from pathlib import Path
from typing import Callable

from . import (boite, categories, consigne, doublons, evolution, fiches, images, immunitaire, mutations, sous_categories, structure,
               transcription)
from .config import Config
from .ecriture import copier_sans_ecraser, deplacer_sans_ecraser, remplacer
from .etat import Etat
from .fiches import lire_entete
from .langue import t
from .liens import liens_dans_texte
from .moteurs import ErreurMoteur, LimiteAtteinte, creer as creer_moteur, leger
from .recherche import Index
from . import documents, longs, outils_perso
from .telechargement import EXTENSIONS_VIDEO, Video, telecharger, video_locale
from .transcription import Transcription


VERROU = "traitement.lock"
BATTEMENT_S = 20          # le traitement en cours « bat » toutes les 20 s, même au milieu d'une longue vidéo
VERROU_PERIME_S = 3 * 60  # sans battement depuis 3 min : programme arrêté ou bloqué, le verrou ne compte plus
SANS_PROGRES_S = 45 * 60  # une vidéo ou une attente qui n'avance plus depuis 45 min : considérée comme bloquée


class DejaEnCours(RuntimeError):
    pass


def _lire_verrou(f: Path) -> dict:
    try:
        brut = f.read_text(encoding="utf-8").strip()
        d = json.loads(brut) if brut.startswith("{") else {"pid": int(brut or 0)}
    except (OSError, ValueError):
        d = {}
    try:
        d["age_s"] = time.time() - f.stat().st_mtime
    except OSError:
        d["age_s"] = 0
    return d


@contextmanager
def verrou_traitement(cfg: Config):
    """Empêche deux traitements en même temps sur le même cerveau (terminal + interface).

    Un fil « battement » rafraîchit le verrou toutes les 20 s tant que le traitement vit; un verrou sans battement
    depuis 3 min vient d'un programme arrêté brutalement ou bloqué : il est retiré au lancement suivant.
    """
    f = cfg.interne / VERROU
    f.parent.mkdir(parents=True, exist_ok=True)
    try:
        if time.time() - f.stat().st_mtime > VERROU_PERIME_S:  # écarté d'un seul coup : un seul remplaçant y arrive
            vieux = f.with_name(f"{VERROU}.{secrets.token_hex(4)}.tmp")
            os.replace(f, vieux)
            vieux.unlink(missing_ok=True)
    except OSError:
        pass
    jeton = secrets.token_hex(8)

    def a_moi() -> bool:  # un ordinateur sorti de veille ne touche pas au verrou de celui qui l'a remplacé
        return _lire_verrou(f).get("jeton") == jeton
    try:
        fd = os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as e:
        d = _lire_verrou(f)
        depuis = time.strftime("%H:%M", time.localtime(d["debut"])) if d.get("debut") else "?"
        raise DejaEnCours(t("Un traitement est déjà en cours sur ce cerveau depuis {0} (autre fenêtre ou "
                            "terminal; signe de vie il y a {1} s). S'il ne donne plus signe de vie "
                            "pendant 3 minutes, il sera remplacé au prochain lancement.", depuis, int(d['age_s']))) from e
    os.write(fd, json.dumps({"pid": os.getpid(), "debut": time.time(), "jeton": jeton}).encode())
    os.close(fd)
    fin = threading.Event()
    progres = {"t": time.time()}

    def battre():
        # bat tant que le travail avance; coincé sans progrès depuis 45 min : on cesse, le verrou périme
        while not fin.wait(BATTEMENT_S):
            if time.time() - progres["t"] < SANS_PROGRES_S and a_moi():
                try:
                    os.utime(f, None)
                except OSError:
                    pass

    def avance():
        progres["t"] = time.time()
        try:
            if a_moi():
                os.utime(f, None)
        except OSError:
            pass
    threading.Thread(target=battre, name="s2b-battement", daemon=True).start()
    try:
        yield avance
    finally:
        fin.set()
        if a_moi():
            f.unlink(missing_ok=True)


PREPARATIONS = "preparations"  # dans .s2b : vidéo + voix + images gardées quand l'IA échoue (limite, etc.)
PREPARATION_GARDEE_JOURS = 14


def dossier_de_preparation(source: str) -> str:
    return hashlib.sha1(source.encode("utf-8")).hexdigest()[:16]


def dossier_preparation(cfg: Config, source: str) -> Path:
    return cfg.interne / PREPARATIONS / dossier_de_preparation(source)


def signature(source: str) -> str:
    """L'identité du contenu d'un fichier local (vide pour un lien) : un autre fichier du même nom n'est pas le même travail."""
    if source.startswith("http"):
        return ""
    h = hashlib.sha256()
    try:
        with open(source, "rb") as fh:
            while bloc := fh.read(1 << 20):
                h.update(bloc)
    except OSError:
        return ""
    return h.hexdigest()


def _repere(source: str) -> tuple:
    try:
        s = os.stat(source)
        return s.st_size, s.st_mtime_ns
    except OSError:
        return ()


SOURCE_LUE, FICHE_ECRITE = "source.sha256", "ecrite.json"


def _marquer(prep: Path, sig: str) -> None:
    prep.mkdir(parents=True, exist_ok=True)
    remplacer(prep / SOURCE_LUE, sig)


def _verifier_preparation(prep: Path, sig: str) -> None:
    """Une préparation faite à partir d'un autre contenu ne sert plus (le fichier a été remplacé entre-temps)."""
    if not sig or not prep.exists():
        return
    try:
        if (prep / SOURCE_LUE).read_text(encoding="utf-8") == sig:
            return
    except OSError:
        pass
    shutil.rmtree(prep, ignore_errors=True)


def _deja_ecrite(cfg: Config, prep: Path) -> Path | None:
    """La fiche écrite au dernier essai, si le programme s'est arrêté avant de le noter : on finit au lieu de la refaire."""
    try:
        d = json.loads((prep / FICHE_ECRITE).read_text(encoding="utf-8"))
        f = cfg.cerveau / str(d["fiche"])
        # le nom est noté juste avant la fiche (TASK-151) : on vérifie que c'est bien la nôtre qui le porte
        return f if f.is_file() and ("source" not in d or str(lire_entete(f)[0].get("source")) == d["source"]) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def terminer(cfg: Config, source: str) -> None:
    """La réussite est notée : ce qui servait à reprendre ce travail ne sert plus."""
    shutil.rmtree(dossier_preparation(cfg, source), ignore_errors=True)


def _garder_preparation(prep: Path, video: Video, trans: Transcription, imgs: list, est_local: bool, sig: str = "") -> None:
    """L'IA n'a pas pu lire cette vidéo : on garde ce qui est déjà fait pour ne pas le refaire au prochain essai."""
    try:
        lu = prep / "lecture.md"  # notes de lecture d'un long contenu : longues à refaire, on les garde
        lecture = lu.read_text(encoding="utf-8") if lu.exists() else ""
        shutil.rmtree(prep, ignore_errors=True)
        (prep / "travail").mkdir(parents=True)
        _marquer(prep, sig)
        if lecture:
            lu.write_text(lecture, encoding="utf-8")
        for im in imgs:
            shutil.copy2(im.chemin, prep / "travail" / im.chemin.name)
        if est_local:
            chemin_video = str(video.chemin)
        else:
            chemin_video = "video" + video.chemin.suffix
            shutil.copy2(video.chemin, prep / chemin_video)
        donnees = {"video": {**{k: getattr(video, k) for k in ("titre", "description", "auteur", "duree", "url",
                                                               "date_publication", "extra")}, "chemin": chemin_video},
                   "local": est_local,
                   "transcription": {"texte": trans.texte, "langue": trans.langue, "segments": trans.segments},
                   "images": [[im.chemin.name, im.seconde] for im in imgs]}
        (prep / "preparation.json").write_text(json.dumps(donnees, ensure_ascii=False, default=str), encoding="utf-8")
    except Exception:  # garder est un bonus : sans place sur le disque, on refera simplement le travail
        shutil.rmtree(prep, ignore_errors=True)


def _lire_preparation(prep: Path):
    f = prep / "preparation.json"
    if not f.exists():
        return None
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        v = d["video"]
        chemin = Path(v["chemin"]) if d.get("local") else prep / v["chemin"]
        doc = bool((v.get("extra") or {}).get("document"))
        imgs = [documents.ImagePage(prep / "travail" / nom, float(sec), page=int(sec)) if doc
                else images.ImageCle(prep / "travail" / nom, float(sec)) for nom, sec in d["images"]]
        if not chemin.exists() or not all(im.chemin.exists() for im in imgs):
            return None
        video = Video(chemin=chemin, **{k: v.get(k) or ("" if k != "duree" else 0.0) for k in
                                        ("titre", "description", "auteur", "duree", "url", "date_publication")},
                      extra=v.get("extra") or {})
        tr = d["transcription"]
        trans = (documents.TexteDocument if doc else Transcription)(texte=tr["texte"], langue=tr["langue"],
                                                                   segments=[tuple(x) for x in tr["segments"]])
        return video, trans, imgs
    except Exception:
        return None


def nettoyer_preparations(cfg: Config) -> int:
    """Retire les préparations de plus de 14 jours (cache interne de l'application, jamais tes fiches)."""
    racine, n = cfg.interne / PREPARATIONS, 0
    if not racine.exists():
        return 0
    limite = time.time() - PREPARATION_GARDEE_JOURS * 86400
    for d in racine.iterdir():
        try:
            if d.is_dir() and d.stat().st_mtime < limite:
                shutil.rmtree(d, ignore_errors=True)
                n += 1
        except OSError:
            pass
    return n


def _afficher(etape: int, texte: str) -> None:
    print(f"  {etape}/5 {texte}…" if etape else f"  {texte}")


def ouvrir(cfg: Config) -> tuple[Etat, Index]:
    return Etat(cfg.interne / "etat.sqlite"), Index(cfg.interne / "index.sqlite")


def ramasser_entrees(cfg: Config, etat: Etat) -> int:
    """Prend les liens collés dans la boîte de dépôt et les vidéos déposées."""
    nouveaux = 0
    with structure.liens_a_traiter(cfg.cerveau) as texte:  # seulement ce qui a été lu est retiré du fichier
        for u in liens_dans_texte(texte):
            nouveaux += etat.ajouter(u, "01_LIENS_A_TRAITER")
    depot = cfg.cerveau / structure.DEPOT_VIDEOS
    if depot.exists():
        for f in sorted(depot.iterdir()):
            if f.is_file() and (f.suffix.lower() in EXTENSIONS_VIDEO or documents.est_document(f)):
                nouveaux += etat.ajouter(str(f.resolve()), "02_VIDEOS_DEPOSEES_ICI", "{}:{}".format(*(_repere(str(f)) or (0, 0))))
    for f in outils_perso.deposes(cfg):  # prompts et skills déposés (TASK-087)
        nouveaux += etat.ajouter(str(f.resolve()), "06_PROMPTS_ET_SKILLS_ICI")
    return nouveaux


class HorsSujet(RuntimeError):
    """L'IA juge que la vidéo ne touche aucun des sujets de l'usager : pas de fiche, mise de côté (récupérable)."""


class Interrompu(RuntimeError):
    """Le programme a été fermé (ou l'IA tuée) pendant la vidéo : ce n'est pas un échec, elle reste à faire."""


CODES_INTERRUPTION = ("3221225786", "-1073741510", "interrompu")  # 0xC000013A : fermeture / Ctrl+C sous Windows


def est_interruption(erreur) -> bool:
    return any(c in str(erreur).lower() for c in CODES_INTERRUPTION)


def traiter_un(source: str, cfg: Config, moteur, index: Index,
               progres: Callable[[int, str], None] = _afficher, prep_sem=None, ecriture=None) -> Path:
    """Une vidéo -> une fiche. En parallèle : `prep_sem` limite les préparations (téléchargement, voix, images)
    simultanées et `ecriture` fait passer la vérification des doublons et l'écriture une à la fois."""
    with ExitStack() as pile:
        return _traiter_un(source, cfg, moteur, index, progres, pile, prep_sem, ecriture)


def _lu(f: Path) -> str:
    try:
        return f.read_text(encoding="utf-8")
    except OSError:
        return ""


def _ranger_source(cfg: Config, source: str, avant: tuple | None, sig: str) -> None:
    """Range (ou supprime, si demandé, seulement une VIDÉO) l'original déposé dans la boîte. Un fichier ajouté depuis un
    autre dossier reste où il est; un fichier remplacé pendant la lecture aussi : il sera appris à son tour.

    Il est d'abord mis de côté, puis comparé à ce qui a été lu (`sig`) : ce qui est effacé est exactement ce qui a été appris,
    même si une autre vidéo du même nom arrive à cet instant (TASK-151)."""
    if source.startswith("http"):
        return
    f = Path(source)
    try:
        geree = f.resolve().is_relative_to((cfg.cerveau / structure.DEPOT_VIDEOS).resolve())
    except OSError:
        geree = False
    if not geree or not f.exists():
        return
    if avant is not None and _repere(source) != avant:
        return
    range_ = deplacer_sans_ecraser(f, cfg.cerveau / structure.VIDEOS_TRAITEES, f.stem, f.suffix)
    if sig and signature(str(range_)) != sig:  # une autre vidéo : elle revient dans la boîte
        meme = avant is not None and _repere(str(range_)) == avant  # même taille, même date : un autre nom, sinon jamais apprise
        deplacer_sans_ecraser(range_, f.parent, f"{f.stem}-2" if meme else f.stem, f.suffix)
    elif sig and avant is not None and cfg["video"].get("supprimer_videos_deposees") and f.suffix.lower() in EXTENSIONS_VIDEO:
        range_.unlink(missing_ok=True)


def _traiter_un(source: str, cfg: Config, moteur, index: Index, progres, pile: ExitStack, prep_sem, ecriture) -> Path:
    est_local = not source.startswith("http")
    if est_local and outils_perso.est_outil(cfg, source):  # un prompt ou un skill à toi (TASK-087)
        if ecriture is not None:
            progres(0, t("en attente de l'écriture (une fiche à la fois)"))
            pile.enter_context(ecriture)
        return outils_perso.ranger(cfg, moteur, Path(source), index, progres)
    prep = dossier_preparation(cfg, source)
    ecrite = _deja_ecrite(cfg, prep)
    if ecrite is not None and (not est_local or not Path(source).exists() or
                               _lu(prep / SOURCE_LUE) == signature(source)):
        progres(0, t("Cette fiche était déjà écrite : on termine seulement son rangement."))
        _ranger_source(cfg, source, None, _lu(prep / SOURCE_LUE))
        index.ajouter(cfg.cerveau, ecrite)
        return ecrite
    sig, avant = signature(source), _repere(source)
    _verifier_preparation(prep, sig)
    deja = _lire_preparation(prep)
    with tempfile.TemporaryDirectory(prefix="s2b_") as tmp:
        tmp = Path(tmp)
        travail = tmp / "travail"
        travail.mkdir()

        if deja:
            video, trans, imgs = deja
            travail = prep / "travail"
            progres(3, t("reprise : vidéo, voix et images déjà prêtes au dernier essai"))
        else:
            if prep_sem is not None:
                progres(0, t("en attente d'une place pour préparer (téléchargement, voix, images)"))
            with (prep_sem if prep_sem is not None else nullcontext()):
                progres(1, t("téléchargement") if not est_local else t("lecture du fichier"))
                if est_local and documents.est_document(source):  # PDF, Word, OpenDocument (TASK-086)
                    chemin = Path(source)
                    if not chemin.exists():
                        raise RuntimeError(t("Le fichier n'existe plus."))
                    progres(2, t("lecture du document (texte et images)"))
                    video, trans, imgs = documents.lire(chemin, travail, int(cfg["images"]["max_analyse"]))
                else:
                    if est_local:
                        chemin = Path(source)
                        if not chemin.exists():
                            raise RuntimeError(t("Le fichier vidéo n'existe plus."))
                        video = video_locale(chemin)
                    else:
                        video = telecharger(source, tmp / "dl", cfg["video"])

                    progres(2, t("transcription de la voix") + (t(" (vidéo longue : ça peut prendre un moment)")
                                                                if (video.duree or 0) > 20 * 60 else ""))
                    trans = transcription.transcrire(video.chemin, cfg["transcription"])

                    progres(3, t("images clés"))
                    imgs = images.extraire(video.chemin, travail, video.duree,
                                           longs.images_pour(video.duree, int(cfg["images"]["max_analyse"])))

        doc = bool((video.extra or {}).get("document"))
        max_fiche = int(cfg["images"]["max_fiche"]) + (4 if doc or (video.duree or 0) > 20 * 60 else 0)
        try:
            lecture = ""
            if longs.est_long(trans.horodatee()):  # documentaire, cours, long PDF : lu au complet, par parties
                deja_lu = prep / "lecture.md"
                if deja_lu.exists():
                    lecture = deja_lu.read_text(encoding="utf-8")
                else:
                    lecture = longs.lire_par_parties(
                        moteur, travail, trans.horodatee().splitlines(), genre=t("document") if doc else t("vidéo"),
                        titre=video.titre, langue=cfg["general"]["langue_fiches"],
                        repere="[p. N]" if doc else "[mm:ss]", progres=progres)
                    try:
                        _marquer(prep, sig)
                        remplacer(deja_lu, lecture)
                    except OSError:
                        pass
            progres(4, t("analyse par l'IA ({0} images, {1} mots)", len(imgs), len(trans.texte.split())))
            texte = consigne.construire(video, trans, imgs, cfg.categories, cfg["general"]["langue_fiches"],
                                        max_fiche, bool(cfg["general"].get("creer_categories", True)),
                                        str(cfg["general"].get("region", "")),
                                        boite.tous_les_domaines(cfg), sous_categories.existantes(cfg), lecture=lecture)
            analyse = moteur.analyser(travail, texte, imgs)
        except ErreurMoteur as e:
            if not deja:
                _garder_preparation(prep, video, trans, imgs, est_local, sig)
            if est_interruption(e):
                raise Interrompu(str(e)) from e
            raise
        for cle, marque in (("parties_non_lues", longs.NON_LUE), ("parties_coupees", longs.COUPEE)):  # dit dans la fiche, quoi que l'IA en ait fait
            if marque in lecture:
                video.extra = {**(video.extra or {}), cle: lecture.count(marque)}
        if analyse.get("hors_sujet") is True:  # aucun des sujets de l'usager : pas de fiche
            shutil.rmtree(prep, ignore_errors=True)
            raise HorsSujet(str(analyse.get("raison_hors_sujet") or analyse.get("titre") or t("hors de tes sujets"))[:300])

        # Double vérification avant d'ajouter : le cerveau détient-il déjà cette information ?
        if ecriture is not None:
            progres(0, t("en attente de l'écriture (une fiche à la fois)"))
            pile.enter_context(ecriture)
        verdict = None
        try:
            verdict = doublons.verifier(cfg, analyse, leger(moteur), index)
        except Exception as e:  # dans le doute, la fiche est créée
            progres(0, t("(vérification des doublons impossible : {0})", e))
        if verdict and verdict["decision"] == "identique":
            fiche = cfg.cerveau / verdict["fiche"]
            progres(0, t("Déjà dans ton cerveau : « {0} ». Rien de nouveau : pas de nouvelle fiche, "
                         "la vidéo est notée comme source de la fiche existante.", verdict['titre']))
            doublons.ajouter_source(fiche, source, video.auteur)
        else:
            cat, creee = categories.resoudre(analyse, cfg)
            if cat is None:  # aucune catégorie ne convient et plus de catégorie « autre »
                shutil.rmtree(prep, ignore_errors=True)
                raise HorsSujet(t("aucune de tes catégories ne convient ({0})", analyse.get('titre') or t("sans titre"))[:300])
            analyse["categorie"] = cat
            if creee:
                progres(0, t("Nouvelle catégorie créée : {0}", cat))
                structure.journaliser(cfg.cerveau, "nouvelle catégorie", "", cat)

            progres(5, t("écriture de la fiche"))

            def noter(chemin: Path, origine: str) -> None:
                try:  # si tout s'arrête pendant l'écriture, le prochain essai retrouve cette fiche au lieu d'en écrire une deuxième
                    _marquer(prep, sig)
                    remplacer(prep / FICHE_ECRITE, json.dumps({"fiche": chemin.relative_to(cfg.cerveau).as_posix(), "source": origine}))
                except OSError:
                    pass
            fiche = fiches.ecrire(cfg.cerveau, analyse, video, trans, imgs, cfg.categories,
                                 {**cfg["images"], "max_fiche": max_fiche}, source,
                                 langue=cfg["general"].get("langue_fiches"), noter=noter)
            if verdict and verdict["decision"] in ("complement", "meilleure"):
                ancienne = cfg.cerveau / verdict["fiche"]
                if verdict["decision"] == "complement":
                    doublons.lier(fiche, ancienne, verdict["nouveautes"])
                    progres(0, t("Même sujet que « {0} », mais avec du nouveau : les deux fiches sont "
                                 "gardées et reliées.", verdict['titre']))
                else:
                    doublons.archiver(cfg, ancienne, fiche, index, verdict["raison"])
                    progres(0, t("Plus complète que « {0} » : l'ancienne fiche est archivée "
                                 "dans {1} (rien n'est supprimé).", verdict['titre'], doublons.ARCHIVE))

        if verdict and verdict["decision"] == "identique":
            pass
        elif cfg["video"].get("garder_video") and not est_local:
            copier_sans_ecraser(video.chemin, cfg.interne / "videos", fiche.stem, video.chemin.suffix)

    if est_local:
        _ranger_source(cfg, source, avant, sig)

    for x in (prep / "travail", prep / "preparation.json", prep / "lecture.md"):  # le lourd ne sert plus; le repère de la
        shutil.rmtree(x, ignore_errors=True) if x.is_dir() else x.unlink(missing_ok=True)  # fiche écrite reste jusqu'à `terminer`
    for x in prep.glob("video.*") if prep.is_dir() else ():
        x.unlink(missing_ok=True)
    index.ajouter(cfg.cerveau, fiche)
    if verdict and verdict["decision"] == "identique":
        try:
            evolution.evenement(cfg, "doublon", texte=t("Déjà connu : {0}", verdict['titre']),
                                chemin=fiche.relative_to(cfg.cerveau).as_posix())
        except Exception:  # pragma: no cover
            pass
        return fiche
    try:  # le registre d'évolution ne doit jamais faire échouer une fiche
        evolution.neurone(cfg, fiche, creee_par_ia=creee)
    except Exception as e:  # pragma: no cover
        print(t("  (registre d'évolution non mis à jour : {0})", e))
    if analyse.get("element_ia") and cfg.data.get("boite", {}).get("active", True):
        try:  # un élément de la boîte à outils ne doit jamais faire échouer une fiche
            el = boite.ajouter(cfg, analyse["element_ia"], fiche, source)
            if el:
                index.ajouter(cfg.cerveau, cfg.cerveau / el["chemin"])
                progres(0, t("Boîte à outils IA : « {0} » rangé dans {1} (à essayer{2}).", fiche_titre(cfg, el),
                             el['chemin'].rsplit('/', 1)[0], t(", ALERTE : à lire avec méfiance") if el['alerte'] else ''))
                evolution.evenement(cfg, "outil_ia", texte=fiche_titre(cfg, el), chemin=el["chemin"])
        except Exception as e:
            print(t("  (élément de la boîte à outils non enregistré : {0})", e))
    if analyse.get("evolution_possible"):
        try:
            prop = mutations.creer(cfg, analyse, fiche.relative_to(cfg.cerveau).as_posix(), source, moteur)
            if prop:
                progres(0, t("Amélioration proposée ({0}) : {1} — contrôle de sécurité : {2}. À voir dans Auto-amélioration.",
                             prop['genre'], prop['titre'], immunitaire.nom_verdict(prop['sante']['verdict'])))
        except Exception as e:  # une idée d'évolution ne doit jamais faire échouer une fiche
            print(t("  (idée d'évolution non enregistrée : {0})", e))
    return fiche


def fiche_titre(cfg: Config, el: dict) -> str:
    from .fiches import lire_entete
    return str(lire_entete(cfg.cerveau / el["chemin"])[0].get("titre") or el["chemin"])


def traiter_file(cfg: Config, limite: int | None = None, reessayer: bool = False) -> tuple[int, int]:
    try:
        with verrou_traitement(cfg) as rafraichir:
            return _traiter_file(cfg, limite, reessayer, rafraichir)
    except DejaEnCours as e:
        print(str(e))
        return 0, 0


def _traiter_file(cfg: Config, limite, reessayer, rafraichir) -> tuple[int, int]:
    etat, index = ouvrir(cfg)
    ajoutes = ramasser_entrees(cfg, etat)
    if ajoutes:
        print(t("{0} nouvel(s) élément(s) ajouté(s) à la file.", ajoutes))
    a_faire = etat.a_faire(reessayer=reessayer, limite=limite)
    if not a_faire:
        print(t("Rien à traiter. Colle des liens dans 00_BOITE_DEPOT/01_LIENS_A_TRAITER.md ou utilise `s2b importer`."))
        return 0, 0

    moteur = creer_moteur(cfg["moteur"]["nom"], cfg)
    moteur.verifier()
    ok = ko = 0
    for i, source in enumerate(a_faire, 1):
        print(f"\n[{i}/{len(a_faire)}] {source}")
        rafraichir()
        debut = time.time()
        try:
            fiche = traiter_un(source, cfg, moteur, index)
        except KeyboardInterrupt:
            print(t("\nArrêt demandé. Tu peux relancer `s2b traiter` : on reprend où on était."))
            break
        except LimiteAtteinte as e:  # pas un échec de la vidéo : elle reste dans la file
            print(t("  {0}\nArrêt : relance `s2b traiter` après {1}. Rien n'est perdu.", e, f"{e.reprise:%H:%M}"))
            break
        except Exception as e:
            ko += 1
            etat.echoue(source, str(e), cfg["moteur"]["nom"])
            structure.journaliser(cfg.cerveau, "échec", "", source)
            print(t("  ÉCHEC : {0}", e))
            continue
        rel = fiche.relative_to(cfg.cerveau).as_posix()
        etat.reussi(source, rel, cfg["moteur"]["nom"])
        terminer(cfg, source)
        structure.journaliser(cfg.cerveau, "ok", rel, source)
        ok += 1
        print(f"  OK -> {rel}  ({time.time() - debut:.0f} s)")

    structure.regenerer_index(cfg.cerveau, cfg.categories)
    structure.ecrire_echecs(cfg.cerveau, etat.echecs())
    print(t("\nTerminé : {0} fiche(s) créée(s), {1} échec(s).", ok, ko))
    return ok, ko
