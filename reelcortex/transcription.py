"""Transcription locale de la voix avec faster-whisper (gratuit, hors ligne, CPU ou carte graphique)."""
from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from .langue import t as tl

_MODELE = None
_MODELE_NOM = None
_DERNIER = 0.0
_VERROU = threading.Lock()
REPOS = 600  # après une dictée : le modèle quitte la mémoire (et la carte graphique) au bout de dix minutes sans servir


@dataclass
class Transcription:
    texte: str = ""
    langue: str = ""
    segments: list[tuple[float, float, str]] = field(default_factory=list)

    def horodatee(self) -> str:
        return "\n".join(f"[{int(a)//60}:{int(a)%60:02d}] {t}" for a, _, t in self.segments)


def _repetitif(texte: str) -> bool:
    """« DEEP DEEP DEEP DEEP » : hallucination typique de Whisper sur un son sans voix."""
    mots = texte.lower().split()
    return len(mots) >= 3 and len(set(mots)) / len(mots) < 0.4


def _audio_16k(video: Path):
    """Décode la piste audio avec ffmpeg (mono, 16 kHz) en tableau numpy.

    On évite ainsi le décodeur interne de faster-whisper (PyAV), dont les
    versions récentes cassent régulièrement la compatibilité.
    """
    import subprocess

    import numpy as np

    from .telechargement import ffmpeg_exe

    r = subprocess.run(
        [ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
         "-f", "f32le", "-"],
        capture_output=True,
    )
    if r.returncode != 0 or not r.stdout:
        return None
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def _choisir_appareil(appareil: str) -> tuple[str, str]:
    if appareil == "cpu":
        return "cpu", "int8"
    if appareil == "cuda":
        return "cuda", "float16"
    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "float16"
    except Exception:
        pass
    return "cpu", "int8"


def _sur_disque(nom: str) -> bool:
    try:
        from faster_whisper.utils import download_model

        return (Path(download_model(nom, local_files_only=True)) / "model.bin").exists()
    except Exception:
        return False


def _charger(conf: dict):
    """Le modèle de voix, chargé une fois. Deux demandes en même temps (une vidéo et une dictée) n'en chargent qu'un."""
    global _MODELE, _MODELE_NOM, _DERNIER
    from faster_whisper import WhisperModel

    nom = conf.get("modele_whisper", "small")
    with _VERROU:
        _DERNIER = time.monotonic()
        if _MODELE is None or _MODELE_NOM != nom:
            appareil, calcul = _choisir_appareil(conf.get("appareil", "auto"))
            _MODELE = None
            if _sur_disque(nom):  # déjà là : on l'ouvre sans demander à Internet s'il a changé
                try:
                    _MODELE = WhisperModel(nom, device=appareil, compute_type=calcul, local_files_only=True)
                except Exception:
                    pass  # copie incomplète, ou carte graphique refusée : le chemin habituel
            if _MODELE is None:
                try:
                    _MODELE = WhisperModel(nom, device=appareil, compute_type=calcul)
                except Exception:
                    if appareil == "cpu":
                        raise
                    _MODELE = WhisperModel(nom, device="cpu", compute_type="int8")
            _MODELE_NOM = nom
        return _MODELE


def transcrire(video: Path, conf: dict) -> Transcription:
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        print(tl("  (faster-whisper absent : pas de transcription, l'IA se fiera aux images et au texte)"))
        return Transcription()

    nom = conf.get("modele_whisper", "small")
    try:
        modele = _charger(conf)
    except Exception as e:
        print(tl("  (modèle Whisper « {0} » indisponible : {1}. On continue sans transcription.)", nom, e))
        return Transcription()

    try:
        audio = _audio_16k(video)
        if audio is None or len(audio) < 1600:
            return Transcription()
        langue = conf.get("langue") or None
        # 1er essai avec filtre de voix (évite les hallucinations sur la musique seule)
        segments, info = modele.transcribe(audio, language=langue, vad_filter=True, beam_size=5)
        segs = [(s.start, s.end, s.text.strip()) for s in segments if s.text.strip()]
        if not segs:
            # voix par-dessus de la musique : le filtre peut tout couper -> 2e essai sans filtre,
            # en jetant les segments que Whisper lui-même juge improbables.
            segments, info = modele.transcribe(audio, language=langue, vad_filter=False, beam_size=5,
                                                condition_on_previous_text=False)
            segs = [(s.start, s.end, s.text.strip()) for s in segments
                    if s.text.strip() and s.avg_logprob > -1.0
                    and not (s.no_speech_prob > 0.6 and s.avg_logprob < -0.8)
                    and not _repetitif(s.text)]
    except Exception as e:  # vidéo sans piste audio, etc.
        print(tl("  (transcription impossible : {0})", e))
        return Transcription()
    return Transcription(texte=" ".join(t for _, _, t in segs), langue=info.language, segments=segs)


# ------------------------------------------------------------------ dictée : quelques mots au micro, sur cet ordinateur (TASK-137)
class Muet(Exception):
    """Le micro n'a capté aucune parole."""


# « cherche-moi des recettes de pain » : on cherche « recettes de pain »
_VERBE = r"(?:re)?(?:cherche|trouve|montre|affiche)"
_POLITESSE = re.compile(
    r"^(?:(?:ok|okay|bon|alors|euh|s['’]il te pla[iî]t|please|hey|salut|bonjour)[\s,.!]+)*"
    r"(?:(?:est-ce que tu peux|peux-tu|tu peux|pourrais-tu|can you|could you)\s+(?:me\s+)?(?:" + _VERBE + r"r|find|search|show|look)(?:\s+(?:me|for))*\s+"
    r"|" + _VERBE + r"z?(?:[-\s]moi)?\s+|(?:find|search|show|look)(?:\s+(?:me|for))*\s+"
    r"|(?:je veux|j['’]aimerais|je cherche|i want|i['’]m looking for)\s+)?"
    r"(?:(?:des|les|mes|une?|la|le|du|the|my|some)\s+)?(?:(?:fiches|notes)\s+(?:sur|about|on)\s+(?:(?:des|les|une?|la|le|du|the)\s+)?)?", re.I)


def en_recherche(texte: str) -> str:
    """Les mots utiles d'une phrase dite tout haut, sans la politesse du début ni le point de la fin."""
    texte = " ".join(texte.split()).strip(" .!?…,;:«»\"")
    court = _POLITESSE.sub("", texte, count=1).strip()
    return court if len(court) > 1 else texte


def modele_present(conf: dict) -> bool:
    """Le modèle de voix est-il déjà sur l'ordinateur ? (rien n'est téléchargé pour le savoir)"""
    nom = conf.get("modele_whisper", "small")
    return (_MODELE is not None and _MODELE_NOM == nom) or _sur_disque(nom)


TAILLES_MO = {"tiny": 75, "base": 145, "small": 480, "medium": 1530, "large-v3": 3090, "turbo": 1620}


def _au_repos() -> None:
    """Rend la mémoire quand le modèle ne sert plus."""
    global _MODELE, _MODELE_NOM
    while True:
        time.sleep(30)
        with _VERROU:
            if _MODELE is None:
                return
            if time.monotonic() - _DERNIER > REPOS:
                _MODELE = _MODELE_NOM = None
                return


_veilleur: threading.Thread | None = None


def preparer(conf: dict) -> None:
    """Charge le modèle pendant que la personne parle encore : la réponse vient plus vite."""
    global _veilleur
    _charger(conf)
    if _veilleur is None or not _veilleur.is_alive():
        _veilleur = threading.Thread(target=_au_repos, daemon=True, name="voix-repos")
        _veilleur.start()


def dicter(fichier: Path, conf: dict, langue: str) -> str:
    """Ce qui a été dit. `Muet` si rien; une vraie panne lève l'erreur, elle n'est jamais prise pour un silence."""
    preparer(conf)
    audio = _audio_16k(fichier)
    if audio is None:
        raise RuntimeError(tl("L’enregistrement n’a pas pu être lu."))
    if len(audio) < 4800:  # moins d'un tiers de seconde
        raise Muet
    modele = _charger(conf)
    segments, _ = modele.transcribe(audio, language=conf.get("langue") or langue or None, vad_filter=True, beam_size=5,
                                    condition_on_previous_text=False)
    dits = [s.text.strip() for s in segments if s.text.strip() and not (s.no_speech_prob > 0.6 and s.avg_logprob < -0.8)]
    texte = " ".join(dits)
    if not texte or _repetitif(texte):
        raise Muet
    return texte
