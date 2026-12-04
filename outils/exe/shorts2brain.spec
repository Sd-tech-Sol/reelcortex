# -*- mode: python ; coding: utf-8 -*-
# Construction de Cerveau.exe (dossier autonome : Python, ffmpeg, Whisper, interface). Lancé par le flux
# GitHub Actions `.github/workflows/installeur-windows.yml` :  pyinstaller --noconfirm outils/exe/shorts2brain.spec
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

ICI = Path(SPECPATH)
datas, binaries, hiddenimports = [], [], []
for paquet in ("faster_whisper", "ctranslate2", "imageio_ffmpeg", "av", "tokenizers", "onnxruntime",
               "huggingface_hub", "yt_dlp", "pypdf", "webview"):
    d, b, h = collect_all(paquet)
    datas += d
    binaries += b
    hiddenimports += h
datas += collect_data_files("shorts2brain")  # interface web (index.html, app.js, atelier.js, vendor/…)
hiddenimports += collect_submodules("shorts2brain") + [
    "tkinter", "tkinter.filedialog",
    "uvicorn.logging", "uvicorn.loops.auto", "uvicorn.protocols.http.auto", "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets.auto", "uvicorn.lifespan.on",
]

a = Analysis(
    [str(ICI / "lanceur.py")],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["matplotlib", "pytest", "IPython", "notebook", "torch", "tensorflow"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Cerveau",
    icon=str(ICI / "icone.ico"),
    console=False,
    version=str(ICI / "version.txt") if (ICI / "version.txt").exists() else None,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Cerveau")
