"""TASK-092 : la galerie des tutoriels accepte l'archive v2 (22 guides, ancien accueil) ou v4 (18 guides filmés en mouvement).
Ceux de l'Atlas, retiré de l'application (TASK-155), restent dans l'archive sans être montrés.
Archives synthétiques : des octets au hasard à la place des vidéos."""
from __future__ import annotations

import hashlib
import json
import os
import re
import zipfile

import pytest

from outils.demo_en_ligne import tutoriels as tg

SRT = "1\n00:00:01,000 --> 00:00:03,000\nBonjour\n\n2\n00:00:03,500 --> 00:00:05,000\nSuite\n"


def _archive(chemin, ids):
    videos = {}
    with zipfile.ZipFile(chemin, "w") as z:
        for i in sorted(ids):
            octets = os.urandom(100_500)
            videos[i] = {"bytes": len(octets), "duration": 42.0, "sha256": hashlib.sha256(octets).hexdigest()}
            z.writestr(f"videos/{i}.mp4", octets)
            for lang in ("en", "fr"):
                z.writestr(f"subtitles/{i}.{lang}.srt", SRT)
        z.writestr("manifest.json", json.dumps({"schema": 1, "videos": videos}))
        for f in ("credits.txt", "poster.webp", "README.txt"):
            z.writestr(f, "x")
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


@pytest.mark.parametrize("ids, n", [(tg.BASE, 20), (tg.V4, 17)])
def test_v2_et_v3(tmp_path, ids, n):
    zipf = tmp_path / "t.zip"
    tg.build(zipf, tmp_path / "out", _archive(zipf, ids))
    fr = (tmp_path / "out" / "fr" / "index.html").read_text(encoding="utf-8")
    assert f"{n} guides pour" in fr and fr.count('class="guide-card"') == n
    assert ('Tes ordis, ton téléphone et tes fichiers' in fr) == (n == 17)
    assert ("ReelCortex-Tutoriels-v4.zip" in fr) == (n == 17)
    numeros = re.findall(r'class="guide-card".*?class="guide-number">(\d\d)<', fr)
    assert numeros == [f"{k:02d}" for k in range(1, n + 1)] and "Atlas" not in fr  # sans trou


def test_serie_incomplete_refusee(tmp_path):
    zipf = tmp_path / "t.zip"
    sha = _archive(zipf, tg.V4 - {"07"})
    with pytest.raises(ValueError):
        tg.build(zipf, tmp_path / "out", sha)
