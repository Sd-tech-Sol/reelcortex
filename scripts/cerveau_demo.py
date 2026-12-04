#!/usr/bin/env python3
"""Fabrique un cerveau de démonstration en anglais (60 fiches synthétiques, 5 régions, sources example.com).

    python scripts/cerveau_demo.py /tmp/cerveau-demo          puis :  s2b --cerveau /tmp/cerveau-demo ouvrir
    python scripts/cerveau_demo.py /tmp/cerveau-demo --date 2026-12-01 --sans-images

Sert aux captures de la page publique (docs/images/) : jamais le cerveau réel de quelqu'un. Même générateur que
`s2b demo` (shorts2brain/demo.py), dont le format de fiche est celui de tests/aide_cerveau.py et de fiches.ecrire.
"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shorts2brain import demo  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Synthetic English demo brain for screenshots and tests.")
    p.add_argument("dossier", type=Path, help="dossier du cerveau à créer")
    p.add_argument("--date", type=date.fromisoformat, help="« aujourd'hui » pour des dates reproductibles (AAAA-MM-JJ)")
    p.add_argument("--sans-images", action="store_true", help="ne pas dessiner les petites images d'étapes")
    a = p.parse_args(argv)
    cfg = demo.creer(a.dossier, aujourd_hui=a.date, images=not a.sans_images)
    print(f"{demo.nombre_de_fiches()} notes → {cfg.cerveau}")
    print(f"Open it:  s2b --cerveau \"{cfg.cerveau}\" ouvrir")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
