"""Application de bureau : le cerveau dans sa propre fenêtre (pywebview), sans terminal.

Lancée par l'installeur Windows (ReelCortex.exe) ou par `s2b-app`. Démarre le serveur local dans un fil, puis
ouvre une fenêtre Edge WebView2. Si la fenêtre est impossible (WebView2 absent), le cerveau s'ouvre dans le
navigateur et une petite fenêtre permet de l'arrêter. `--silencieux` (démarrage de Windows, `demarrage.py`) :
seulement le serveur, rien à l'écran. `--verifier` fait un auto-test (utilisé à la construction).
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import threading
import time
import urllib.request
from pathlib import Path
from .langue import t

TITRE = "Cerveau — reelcortex"


class JournalBorne(io.TextIOBase):
    """Le journal du programme sans console, avec une taille maximale : plein, il devient cerveau.1.log et on recommence."""

    def __init__(self, chemin: Path, maximum: int = 2_000_000):
        self.chemin, self.maximum, self._v = chemin, maximum, threading.RLock()
        self._ouvrir("a")

    def _ouvrir(self, mode: str) -> None:
        self._f = open(self.chemin, mode, encoding="utf-8", errors="replace", buffering=1)  # noqa: SIM115 (ouvert toute la vie du programme)
        self._taille = self.chemin.stat().st_size

    def write(self, texte: str) -> int:
        with self._v:
            if self._taille > self.maximum:
                self._f.close()
                try:
                    self.chemin.replace(self.chemin.with_suffix(".1.log"))
                    self._ouvrir("a")
                except OSError:  # ouvert dans un autre programme : on repart à zéro dans le même fichier
                    self._ouvrir("w")
            self._taille += len(texte.encode("utf-8", errors="replace"))
            return self._f.write(texte)

    def flush(self) -> None:
        with self._v:
            self._f.flush()

    def writable(self) -> bool:
        return True

    def fileno(self) -> int:
        return self._f.fileno()

    @property
    def encoding(self) -> str:
        return "utf-8"


def _journal() -> None:
    """Sans console (exe fenêtré), sys.stdout vaut None : on écrit dans un journal des réglages personnels."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    from .config import dossier_config_utilisateur

    d = dossier_config_utilisateur()
    d.mkdir(parents=True, exist_ok=True)
    f = JournalBorne(d / "cerveau.log")
    sys.stdout = sys.stdout or f
    sys.stderr = sys.stderr or f


def _repond(url: str, delai: float = 1.5) -> dict | None:
    try:
        with urllib.request.urlopen(url + "api/info", timeout=delai) as r:
            d = json.loads(r.read())
            return d if "version" in d else None
    except Exception:
        return None


def _ecoute(port: int) -> bool:
    import socket

    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def demarrer_serveur(cfg, port: int):
    import uvicorn

    from .serveur import creer_app, enregistrer_serveur, reserver_socket

    sock, port = reserver_socket("127.0.0.1", port)
    serveur = uvicorn.Server(uvicorn.Config(creer_app(cfg), log_level="warning", log_config=None))
    enregistrer_serveur(serveur)
    fil = threading.Thread(target=serveur.run, kwargs={"sockets": [sock]}, name="s2b-serveur", daemon=True)
    fil.start()
    for _ in range(200):  # jusqu'à 20 s
        if serveur.started:
            break
        time.sleep(0.1)
    return serveur, f"http://127.0.0.1:{port}/"


def ouvrir_fenetre(url: str) -> bool:
    try:
        import webview

        webview.create_window(TITRE, url, width=1440, height=920, min_size=(960, 620), background_color="#04060C",
                              text_select=True)
        webview.start(gui="edgechromium" if sys.platform == "win32" else None, private_mode=False)
        return True
    except Exception as e:
        print(t("Fenêtre dédiée impossible ({0}) : ouverture dans le navigateur.", e))
        return False


def rester_en_vie() -> None:
    """Attend la fin du serveur sans rien montrer. Une fenêtre invisible reste là pour que Windows puisse prévenir le
    programme (fermeture de session, installateur); sans tkinter, on attend simplement."""
    from .serveur import en_marche

    try:
        import tkinter as tk

        racine = tk.Tk()
        racine.withdraw()  # jamais affichée : aucune icône dans la barre des tâches
        racine.title(TITRE)

        def veiller():
            if en_marche():
                racine.after(400, veiller)
            else:
                racine.destroy()
        veiller()
        racine.mainloop()
    except Exception:
        while en_marche():
            time.sleep(0.4)


def repli_navigateur(url: str, reduite: bool = False, ouvrir: bool = True) -> None:
    """Ouvre le cerveau dans le navigateur et garde une petite fenêtre pour l'arrêter. `reduite` (icône du Bureau,
    démarrage de Windows) : rien à l'écran ni dans la barre des tâches; on arrête ReelCortex dans ses réglages (TASK-132).
    `ouvrir` faux : aucune page."""
    import webbrowser

    if ouvrir:
        webbrowser.open(url)
    if reduite:
        rester_en_vie()
        return
    try:
        import tkinter as tk

        racine = tk.Tk()
        racine.title(TITRE)
        racine.geometry("420x150")
        icone = Path(__file__).parent / "web" / "logo-cortex.ico"
        if sys.platform == "win32" and icone.exists():
            try:
                racine.iconbitmap(str(icone))
            except Exception:
                pass
        tk.Label(racine, text=t("Le cerveau est ouvert dans ton navigateur.\nFerme cette fenêtre pour l'arrêter."),
                 font=("Segoe UI", 11), pady=18).pack()
        tk.Button(racine, text=t("Rouvrir le cerveau"), command=lambda: webbrowser.open(url)).pack()
        racine.mainloop()
    except Exception:
        while True:  # sans tkinter : on garde le serveur en vie
            time.sleep(3600)


def auto_test(sortie: str | None) -> int:
    """Vérifie que tout ce qu'il faut est dans le paquet (construction de l'exe) sans toucher aux données."""
    import os
    import tempfile

    resultats: dict = {}

    def essai(nom, fn):
        try:
            v = fn()
            resultats[nom] = {"ok": True, "detail": str(v)[:200]}
        except Exception as e:
            resultats[nom] = {"ok": False, "detail": f"{type(e).__name__}: {e}"[:300]}

    tmp = tempfile.mkdtemp(prefix="s2b_verif_")
    os.environ["S2B_CERVEAU"] = ""
    os.environ["APPDATA"] = tmp  # aucun réglage de l'usager lu ni écrit
    os.environ["XDG_CONFIG_HOME"] = tmp
    os.environ["S2B_DOSSIER_REGLAGES"] = tmp  # vaut pour tous les systèmes (config.dossier_config_utilisateur)
    os.environ["S2B_DOSSIER_CACHE"] = tmp

    def whisper():
        import faster_whisper
        import faster_whisper.vad  # noqa: F401 (modèle VAD embarqué)

        assets = Path(faster_whisper.__file__).parent / "assets"
        return f"{faster_whisper.__version__} · VAD : {sorted(p.name for p in assets.glob('*'))}"

    def ffmpeg():
        from .telechargement import ffmpeg_exe

        f = ffmpeg_exe()
        assert Path(f).exists() or f == "ffmpeg", f
        return f

    essai("faster_whisper", whisper)
    essai("ctranslate2", lambda: __import__("ctranslate2").__version__)
    essai("yt_dlp", lambda: __import__("yt_dlp.version", fromlist=["__version__"]).__version__)
    essai("pypdf", lambda: __import__("pypdf").__version__)
    essai("Pillow", lambda: __import__("PIL").__version__)
    essai("ffmpeg", ffmpeg)
    essai("lecture_images", lambda: __import__("reelcortex.lecture_images", fromlist=["essai"]).essai())
    essai("tkinter", lambda: __import__("tkinter").TkVersion)
    essai("pywebview", lambda: __import__("webview").__name__)

    def serveur():
        cerveau = Path(tmp) / "Cerveau_essai"
        from .serveur import preparer_cerveau

        cerveau.mkdir()
        srv, url = demarrer_serveur(preparer_cerveau(cerveau), 8790)
        try:
            info = _repond(url, 5)
            assert info, "le serveur ne répond pas"
            with urllib.request.urlopen(url, timeout=5) as r:
                assert b"Cerveau" in r.read()
            with urllib.request.urlopen(url + "web/vendor/cerveau-libs.js", timeout=5) as r:
                assert len(r.read()) > 100_000
            with urllib.request.urlopen(url + "web/atelier.js", timeout=5) as r:
                assert r.status == 200
            return f"{url} · version {info['version']}"
        finally:
            srv.should_exit = True

    essai("serveur", serveur)
    ok = all(r["ok"] for k, r in resultats.items() if k != "pywebview")
    texte = json.dumps({"ok": ok, "resultats": resultats}, ensure_ascii=False, indent=1)
    if sortie:
        Path(sortie).write_text(texte, encoding="utf-8")
    else:
        print(texte)
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    _journal()
    p = argparse.ArgumentParser(prog="Cerveau", description=TITRE)
    p.add_argument("--verifier", action="store_true", help="auto-test du paquet")
    p.add_argument("--sortie", help="fichier du résultat de l'auto-test")
    p.add_argument("--navigateur", action="store_true", help="ouvrir dans le navigateur plutôt qu'une fenêtre")
    p.add_argument("--silencieux", action="store_true", help="démarrer sans ouvrir de page (démarrage de Windows)")
    p.add_argument("--port", type=int, help="port local, pour exécuter une autre copie")
    args, _ = p.parse_known_args(argv)
    if args.verifier:
        return auto_test(args.sortie)

    from . import demarrage
    from .config import Config, cerveau_par_defaut

    chemin = cerveau_par_defaut()
    cfg = Config.charger(chemin) if chemin and (chemin / ".s2b").exists() else None  # None : assistant
    port = args.port if args.port is not None else int((cfg.data if cfg else {}).get("visuel", {}).get("port", 8765))
    if args.silencieux and cfg is None:
        return 0  # pas encore de cerveau : rien à servir, et l'assistant ne s'ouvre pas tout seul
    serveur = None
    # déjà ouvert (autre fenêtre, CERVEAU.cmd, démarrage de Windows) : on s'y branche, sur le port où il roule VRAIMENT.
    # S'il est en train de démarrer, son port écoute déjà : on lui laisse le temps au lieu d'en ouvrir un deuxième.
    connus = [port] if args.port is not None else demarrage.ports_connus(port)
    deja = next((u for p_, u in ((x, f"http://127.0.0.1:{x}/") for x in connus)
                 if _repond(u, 15 if p_ == demarrage.memoire()["dernier"] and _ecoute(p_) else 1.5)), None)
    if deja:
        url = deja
        if args.silencieux:
            return 0
        if args.navigateur:  # rien à garder en vie ici : l'autre lancement tient déjà le serveur
            import webbrowser

            webbrowser.open(url)
            return 0
    else:
        serveur, url = demarrer_serveur(cfg, demarrage.port_a_prendre(port) if args.port is None else port)
        if args.port is None:
            demarrage.noter(port, int(url.rstrip("/").rsplit(":", 1)[1]))
    try:
        if args.silencieux:
            repli_navigateur(url, reduite=True, ouvrir=False)
        elif args.navigateur:
            repli_navigateur(url, reduite=True)
        elif not ouvrir_fenetre(url):
            repli_navigateur(url)
    finally:
        if serveur is not None:
            serveur.should_exit = True
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
