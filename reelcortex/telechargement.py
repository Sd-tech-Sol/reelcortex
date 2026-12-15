"""Téléchargement temporaire d'une vidéo avec yt-dlp (Facebook, Instagram, YouTube, TikTok...).

La vidéo est mise dans un dossier temporaire et effacée après l'analyse.
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path
from .langue import t

EXTENSIONS_VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi", ".3gp", ".wmv", ".flv", ".mpg", ".mpeg", ".ts", ".m2ts", ".ogv"}
LONGUE = 20 * 60  # secondes : au-delà, une vidéo est téléchargée en 480p au plus (TASK-086)


@dataclass
class Video:
    chemin: Path
    titre: str = ""
    description: str = ""
    auteur: str = ""
    duree: float = 0.0
    url: str = ""
    date_publication: str = ""
    extra: dict = field(default_factory=dict)


class _Silencieux:
    """Empêche yt-dlp d'imprimer ses erreurs en double (on les affiche nous-mêmes)."""

    def debug(self, msg): pass
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass


def ffmpeg_exe() -> str:
    trouve = shutil.which("ffmpeg")
    if trouve:
        return trouve
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:  # pragma: no cover
        raise RuntimeError(t("ffmpeg introuvable. Installe-le (winget install Gyan.FFmpeg) ou `pip install imageio-ffmpeg`.")) from e


def duree_video(chemin: Path) -> float:
    """Durée en secondes, lue avec ffmpeg (pas besoin de ffprobe)."""
    import re
    import subprocess

    r = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(chemin)], capture_output=True, text=True, errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr)
    if not m:
        return 0.0
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def video_locale(chemin: Path) -> Video:
    return Video(chemin=chemin, titre=chemin.stem, duree=duree_video(chemin), url=str(chemin))


def telecharger(url: str, dossier: Path, conf_video: dict) -> Video:
    try:
        import yt_dlp
    except ImportError as e:
        raise RuntimeError(t("yt-dlp n'est pas installé (pip install yt-dlp).")) from e

    dossier.mkdir(parents=True, exist_ok=True)
    h = int(conf_video.get("hauteur_max", 720))
    opts = {
        "outtmpl": str(dossier / "video.%(ext)s"),
        "format": f"best[height<={h}][ext=mp4]/best[height<={h}]/bv*[height<={h}]+ba/b",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "ffmpeg_location": ffmpeg_exe(),
        "retries": 3,
        "logger": _Silencieux(),
    }
    if conf_video.get("cookies_navigateur"):
        opts["cookiesfrombrowser"] = (conf_video["cookies_navigateur"],)
    if conf_video.get("cookies_fichier"):
        opts["cookiefile"] = str(Path(conf_video["cookies_fichier"]).expanduser())

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
            # vidéo longue (documentaire, cours) : la voix et quelques images suffisent, 480p garde le disque léger
            if float((info or {}).get("duration") or 0) > LONGUE and h > 480:
                ydl.params["format"] = "best[height<=480][ext=mp4]/best[height<=480]/bv*[height<=480]+ba/b"
                ydl.format_selector = ydl.build_format_selector(ydl.params["format"])
            info = ydl.process_ie_result(info, download=True)
    except Exception as e:
        msg = str(e)
        conseil = ""
        if any(m in msg.lower() for m in ("login", "private", "cookies", "log in", "not available")):
            conseil = t(
                " -> Vidéo privée ou connexion requise : mets cookies_navigateur = \"firefox\" dans la config "
                "(connecte-toi à Facebook dans Firefox), ou télécharge la vidéo à la main et dépose-la "
                "dans 00_BOITE_DEPOT/02_VIDEOS_DEPOSEES_ICI."
            )
        elif "unsupported url" in msg.lower():
            conseil = t(" -> Lien non reconnu. Mets à jour yt-dlp : s2b maj")
        raise RuntimeError(t("Téléchargement impossible : {0}", msg) + conseil) from e

    if info and info.get("_type") == "playlist" and info.get("entries"):
        info = next((x for x in info["entries"] if x), info)

    fichiers = [f for f in dossier.iterdir() if f.suffix.lower() in EXTENSIONS_VIDEO]
    if not fichiers:
        raise RuntimeError(t("Aucune vidéo dans ce lien (publication photo seulement ?)."))
    chemin = max(fichiers, key=lambda f: f.stat().st_size)

    return Video(
        chemin=chemin,
        titre=(info or {}).get("title") or "",
        description=(info or {}).get("description") or "",
        auteur=(info or {}).get("uploader") or (info or {}).get("channel") or "",
        duree=float((info or {}).get("duration") or 0) or duree_video(chemin),
        url=(info or {}).get("webpage_url") or url,
        date_publication=(info or {}).get("upload_date") or "",
    )
