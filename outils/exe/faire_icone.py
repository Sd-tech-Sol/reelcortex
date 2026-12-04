"""Fabrique l'icône de l'application (cellule lumineuse violette sur fond nuit), sans fichier binaire au dépôt."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


def icone(taille: int = 512) -> Image.Image:
    im = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    fond = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    ImageDraw.Draw(fond).rounded_rectangle([0, 0, taille - 1, taille - 1], radius=taille // 5, fill=(6, 9, 20, 255))
    im.alpha_composite(fond)
    lueur = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    d = ImageDraw.Draw(lueur)
    c = taille // 2
    d.ellipse([c - taille * 0.30, c - taille * 0.30, c + taille * 0.30, c + taille * 0.30], fill=(155, 123, 255, 150))
    lueur = lueur.filter(ImageFilter.GaussianBlur(taille * 0.08))
    im.alpha_composite(lueur)
    d = ImageDraw.Draw(im)
    e = max(2, taille // 40)
    d.ellipse([c - taille * 0.34, c - taille * 0.34, c + taille * 0.34, c + taille * 0.34], outline=(155, 123, 255, 140), width=e)
    for ang, (dx, dy) in enumerate([(-0.22, -0.2), (0.24, -0.12), (0.12, 0.25), (-0.2, 0.2)]):
        x, y = c + dx * taille, c + dy * taille
        d.line([c, c, x, y], fill=(201, 184, 255, 170), width=max(1, e // 2))
        r = taille * 0.035
        d.ellipse([x - r, y - r, x + r, y + r], fill=((93, 211, 158), (242, 153, 74), (79, 195, 247), (255, 126, 182))[ang] + (255,))
    r = taille * 0.11
    d.ellipse([c - r, c - r, c + r, c + r], fill=(232, 224, 255, 255))
    return im


if __name__ == "__main__":
    sortie = Path(sys.argv[1] if len(sys.argv) > 1 else "icone.ico")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    icone().save(sortie, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    icone(512).save(sortie.with_suffix(".png"))
    print(sortie)
