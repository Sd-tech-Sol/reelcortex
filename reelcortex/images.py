"""Extraction des images clés d'une vidéo.

On prend environ une image par seconde, on enlève les images presque
identiques (empreinte visuelle « dHash ») et les écrans noirs, puis on garde
au maximum N images bien réparties. Ce sont elles que l'IA regarde, et
c'est parmi elles qu'elle choisit les étapes illustrées de la fiche.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageStat

from .telechargement import ffmpeg_exe

COTE_MAX_ANALYSE = 1024


@dataclass
class ImageCle:
    chemin: Path
    seconde: float

    @property
    def nom(self) -> str:
        return self.chemin.name


def _dhash(img: Image.Image, cote: int = 16) -> int:
    """Empreinte « dHash » sur une grille cote x cote. 16 (256 bits) plutôt que 8 : un écran de texte ou de code
    qui change sur le même fond (ex. une commande dans un terminal) n'était pas vu comme une nouvelle image."""
    petit = img.convert("L").resize((cote + 1, cote), Image.Resampling.LANCZOS)
    px = list(petit.tobytes())
    bits = 0
    for y in range(cote):
        for x in range(cote):
            bits = (bits << 1) | (px[y * (cote + 1) + x] > px[y * (cote + 1) + x + 1])
    return bits


def _distance(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def _repartir(elements: list, n: int) -> list:
    if len(elements) <= n:
        return elements
    if n <= 1:
        return elements[:1]
    pas = (len(elements) - 1) / (n - 1)
    return [elements[round(i * pas)] for i in range(n)]


def extraire(video: Path, dossier: Path, duree: float, max_images: int = 16, seuil: int = 32) -> list[ImageCle]:
    brut = dossier / "_brut"
    brut.mkdir(parents=True, exist_ok=True)
    fps = 1.0 if (duree or 0) <= 150 else max(0.05, 150.0 / duree)
    subprocess.run(
        [ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-i", str(video),
         "-vf", f"fps={fps:.4f}", "-q:v", "3", str(brut / "f_%04d.jpg")],
        check=True,
    )
    candidates = sorted(brut.glob("f_*.jpg"))
    gardees: list[tuple[Path, float]] = []
    dernier = None
    for i, f in enumerate(candidates):
        with Image.open(f) as im:
            stat = ImageStat.Stat(im.convert("L"))
            if stat.mean[0] < 12 and stat.stddev[0] < 10:  # écran noir (un fond sombre AVEC du texte est gardé)
                continue
            h = _dhash(im)
        if dernier is None or _distance(h, dernier) > seuil:
            gardees.append((f, i / fps))
            dernier = h
    if not gardees and candidates:
        gardees = [(candidates[len(candidates) // 2], (len(candidates) // 2) / fps)]

    resultat = []
    for n, (f, t) in enumerate(_repartir(gardees, max_images), start=1):
        dest = dossier / f"img_{n:02d}.jpg"
        with Image.open(f) as im:
            im = im.convert("RGB")
            im.thumbnail((COTE_MAX_ANALYSE, COTE_MAX_ANALYSE))
            im.save(dest, "JPEG", quality=85)
        resultat.append(ImageCle(dest, round(t, 1)))
    for f in candidates:
        f.unlink(missing_ok=True)
    brut.rmdir()
    return resultat
