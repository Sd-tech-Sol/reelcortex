"""Transcription locale de la voix avec faster-whisper (gratuit, hors ligne, CPU ou carte graphique)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from .langue import t as tl

_MODELE = None
_MODELE_NOM = None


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


def transcrire(video: Path, conf: dict) -> Transcription:
    global _MODELE, _MODELE_NOM
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print(tl("  (faster-whisper absent : pas de transcription, l'IA se fiera aux images et au texte)"))
        return Transcription()

    nom = conf.get("modele_whisper", "small")
    if _MODELE is None or _MODELE_NOM != nom:
        appareil, calcul = _choisir_appareil(conf.get("appareil", "auto"))
        try:
            try:
                _MODELE = WhisperModel(nom, device=appareil, compute_type=calcul)
            except Exception:
                if appareil == "cpu":
                    raise
                _MODELE = WhisperModel(nom, device="cpu", compute_type="int8")
        except Exception as e:
            print(tl("  (modèle Whisper « {0} » indisponible : {1}. On continue sans transcription.)", nom, e))
            return Transcription()
        _MODELE_NOM = nom

    try:
        audio = _audio_16k(video)
        if audio is None or len(audio) < 1600:
            return Transcription()
        langue = conf.get("langue") or None
        # 1er essai avec filtre de voix (évite les hallucinations sur la musique seule)
        segments, info = _MODELE.transcribe(audio, language=langue, vad_filter=True, beam_size=5)
        segs = [(s.start, s.end, s.text.strip()) for s in segments if s.text.strip()]
        if not segs:
            # voix par-dessus de la musique : le filtre peut tout couper -> 2e essai sans filtre,
            # en jetant les segments que Whisper lui-même juge improbables.
            segments, info = _MODELE.transcribe(audio, language=langue, vad_filter=False, beam_size=5,
                                                condition_on_previous_text=False)
            segs = [(s.start, s.end, s.text.strip()) for s in segments
                    if s.text.strip() and s.avg_logprob > -1.0
                    and not (s.no_speech_prob > 0.6 and s.avg_logprob < -0.8)
                    and not _repetitif(s.text)]
    except Exception as e:  # vidéo sans piste audio, etc.
        print(tl("  (transcription impossible : {0})", e))
        return Transcription()
    return Transcription(texte=" ".join(t for _, _, t in segs), langue=info.language, segments=segs)
