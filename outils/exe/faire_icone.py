"""Fabrique l'icône Windows (.ico) à partir des rendus du logo ReelCortex (reelcortex/web/logo-*.png).

Les rendus PNG viennent de reelcortex/web/logo.svg (un cortex vu de face, translucide; logo-petit pour 16 et 32 px), une taille par fichier
pour garder un dessin net même en 16 px.
"""
import sys
from pathlib import Path

from PIL import Image

WEB = Path(__file__).resolve().parents[2] / "reelcortex" / "web"
TAILLES = (16, 32, 48, 64, 128, 256)


def icone(sortie: Path) -> Path:
    images = [Image.open(WEB / f"logo-{t}.png").convert("RGBA") for t in TAILLES]
    sortie.parent.mkdir(parents=True, exist_ok=True)
    images[-1].save(sortie, format="ICO", sizes=[(t, t) for t in TAILLES], append_images=images[:-1])
    return sortie


if __name__ == "__main__":
    sortie = Path(sys.argv[1] if len(sys.argv) > 1 else "icone.ico")
    print(icone(sortie))
    Image.open(WEB / "logo-512.png").save(sortie.with_suffix(".png"))
