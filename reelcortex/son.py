"""Son de l'ordi pour la veille : ce que l'ordi joue (Spotify, YouTube, un jeu…), capté sur place.

Windows permet d'« écouter » la sortie des haut-parleurs (capture en boucle WASAPI); Linux aussi, par la source
« monitor » de la sortie par défaut (PulseAudio ou PipeWire). macOS n'a pas d'équivalent sans un périphérique audio
virtuel (BlackHole, Loopback…) : la veille se rabat alors sur le micro ou le son d'un onglet. On n'en garde que des
niveaux : 12 bandes de notes, des graves aux aigus, de 0 à 1. Rien n'est enregistré, rien ne sort de l'ordi.
La capture démarre quand la veille la demande et s'arrête seule quand plus personne n'écoute.
"""

from __future__ import annotations

import math
import sys
import threading
import time
import warnings
from .langue import t


NB = 12          # bandes, espacées comme des notes (échelle log), de 35 Hz à 11 kHz
TAUX = 48000
BLOC = 2048      # ~43 ms d'audio par analyse, renouvelé deux fois plus souvent
F_MIN, F_MAX = 35.0, 11000.0


def bornes_bandes(taux: int = TAUX, bloc: int = BLOC) -> list[tuple[int, int]]:
    """Cases de la FFT couvertes par chaque bande (au moins une case par bande)."""
    pas = taux / bloc
    out = []
    for b in range(NB):
        f0 = F_MIN * (F_MAX / F_MIN) ** (b / NB)
        f1 = F_MIN * (F_MAX / F_MIN) ** ((b + 1) / NB)
        i0 = max(1, int(f0 / pas))
        out.append((i0, max(i0 + 1, math.ceil(f1 / pas))))
    return out


def niveaux(echantillons, taux: int = TAUX):
    """12 niveaux 0–1 pour un bloc d'audio (mono ou stéréo), -70 dB → 0, -10 dB → 1 (assez d'écart pour voir les battements)."""
    import numpy as np
    x = np.asarray(echantillons, dtype="float32")
    if x.ndim > 1:
        x = x.mean(axis=1)
    if len(x) < BLOC:
        x = np.pad(x, (0, BLOC - len(x)))
    x = x[-BLOC:]
    spectre = np.abs(np.fft.rfft(x * np.hanning(BLOC))) / (BLOC / 4)
    db = 20 * np.log10(spectre + 1e-9)
    v = np.clip((db + 70) / 60, 0, 1)
    return [round(float(v[i0:i1].mean()), 3) for i0, i1 in bornes_bandes(taux, BLOC)]


def _numpy_pour_soundcard():
    """soundcard appelle numpy.fromstring, retiré de numpy 2 : on lui prête une version qui marche."""
    import numpy as np

    class _Numpy:
        def __getattr__(self, nom):
            return getattr(np, nom)

        @staticmethod
        def fromstring(tampon, dtype=float, **_):
            return np.frombuffer(tampon, dtype=dtype).copy()

    return _Numpy()


def _enregistreur_windows():
    """Ouvre la capture en boucle des haut-parleurs par défaut (Windows seulement)."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.ole32.CoInitializeEx(None, 0)  # chaque fil d'exécution qui parle à l'audio doit s'annoncer
    import soundcard
    from soundcard import mediafoundation
    mediafoundation.numpy = _numpy_pour_soundcard()
    warnings.filterwarnings("ignore", category=mediafoundation.SoundcardRuntimeWarning)
    hp = soundcard.default_speaker()
    micro = soundcard.get_microphone(id=str(hp.name), include_loopback=True)
    return hp.name, micro.recorder(samplerate=TAUX, channels=2, blocksize=BLOC // 2)


def source_monitor(hp_id: str, hp_nom: str, sources: list[dict]) -> dict | None:
    """La source « monitor » (ce que joue la sortie) qui correspond à la sortie par défaut.

    PulseAudio et PipeWire la nomment « <sortie>.monitor »; sinon on prend « Monitor of <nom> », puis n'importe
    quelle source monitor."""
    monitors = [x for x in sources if str(x.get("id", "")).endswith(".monitor")]
    for x in monitors:
        if x["id"] == f"{hp_id}.monitor":
            return x
    for x in monitors:
        if hp_nom and hp_nom in str(x.get("name", "")):
            return x
    return monitors[0] if monitors else None


def _enregistreur_linux():
    """Capture la source « monitor » de la sortie par défaut (PulseAudio, ou PipeWire avec pipewire-pulse)."""
    import soundcard
    from soundcard import pulseaudio

    hp = soundcard.default_speaker()
    src = source_monitor(str(hp.id), str(hp.name), pulseaudio._pulse.source_list)
    if src is None:
        raise RuntimeError(t("aucune source « monitor » pour la sortie {0}", hp.name))
    micro = soundcard.get_microphone(id=src["id"], include_loopback=True)
    return hp.name, micro.recorder(samplerate=TAUX, channels=2, blocksize=BLOC // 2)


def _enregistreur_systeme():
    if sys.platform.startswith("linux"):
        return _enregistreur_linux()
    return _enregistreur_windows()


def raison_indisponible(plateforme: str | None = None) -> str:
    """Pourquoi le son de l'ordi ne peut pas être suivi sur ce système (vide = possible)."""
    plateforme = plateforme or sys.platform
    if plateforme == "darwin":
        return t("macOS ne laisse pas capter le son de l’ordinateur sans un périphérique audio virtuel (ex. "
                 "BlackHole) : utilise le micro ou le son d’un onglet")
    if plateforme != "win32" and not plateforme.startswith("linux"):
        return t("pas encore possible sur ce système : utilise le micro ou le son d’un onglet")
    return ""


class Capteur:
    """Une seule capture partagée par toutes les fenêtres de veille."""

    def __init__(self, ouvrir=_enregistreur_systeme):
        self._ouvrir = ouvrir
        self._verrou = threading.Lock()
        self._fil: threading.Thread | None = None
        self._clients = 0
        self._quitte = 0.0
        self.bandes = [0.0] * NB
        self.n = 0                # numéro de la dernière analyse (sert à voir si le son arrive encore)
        self.erreur: str | None = None
        self.appareil: str | None = None
        self.coups = 0            # battements détectés (compteur : la page voit qu'il a changé)
        self._onset = {"prec": None, "moy": 0.0, "dernier": 0.0}
        self.attente = 10.0       # secondes sans auditeur avant d'arrêter la capture

    def disponible(self) -> tuple[bool, str]:
        if self._ouvrir is not _enregistreur_systeme:
            return True, ""
        raison = raison_indisponible()
        if raison:
            return False, raison
        try:
            import numpy  # noqa: F401
            import soundcard  # noqa: F401  (sous Linux, l'import parle déjà au serveur de son)
        except ImportError as e:
            return False, t("module manquant ({0}) : relance « ReelCortex » pour l'installer", e.__class__.__name__)
        except Exception as e:  # noqa: BLE001
            if sys.platform.startswith("linux"):
                return False, t("aucun serveur de son PulseAudio ou PipeWire joignable ({0})", e.__class__.__name__)
            return False, t("module manquant ({0}) : relance « ReelCortex » pour l'installer", e.__class__.__name__)
        return True, ""

    def entrer(self) -> None:
        with self._verrou:
            self._clients += 1
            if self._fil is None or not self._fil.is_alive():
                self.erreur = None
                self._fil = threading.Thread(target=self._boucle, daemon=True, name="s2b-son")
                self._fil.start()

    def sortir(self) -> None:
        with self._verrou:
            self._clients = max(0, self._clients - 1)
            self._quitte = time.monotonic()

    def _fini(self) -> bool:
        with self._verrou:
            if self._clients <= 0 and time.monotonic() - self._quitte > self.attente:
                self._fil = None
                return True
            return False

    def _battement(self, bandes) -> None:
        """Un battement : une montée brusque des graves, nettement plus forte que les montées habituelles."""
        o = self._onset
        e = sum(bandes[:3]) / 3
        montee = max(0.0, e - (e if o["prec"] is None else o["prec"]))
        o["prec"] = e
        o["moy"] = o["moy"] * 0.96 + montee * 0.04
        t = time.monotonic()
        if montee > o["moy"] * 2.2 + 0.015 and e > 0.2 and t - o["dernier"] > 0.2:
            o["dernier"] = t
            self.coups += 1

    def _boucle(self) -> None:
        try:
            import numpy as np
            self.appareil, enregistreur = self._ouvrir()
            tampon = np.zeros(BLOC, dtype="float32")
            with enregistreur as rec:
                while not self._fini():
                    x = np.asarray(rec.record(numframes=BLOC // 2), dtype="float32")
                    mono = x.mean(axis=1) if x.ndim > 1 else x
                    tampon = np.concatenate([tampon, mono])[-BLOC:]
                    self.bandes = niveaux(tampon)
                    self._battement(self.bandes)
                    self.n += 1
        except Exception as e:  # noqa: BLE001
            self.erreur = f"{e.__class__.__name__}: {e}"[:300]
            with self._verrou:
                self._fil = None


CAPTEUR = Capteur()


async def flux(capteur: Capteur, deconnecte):
    """Messages « text/event-stream » : 30 fois par seconde, les 12 niveaux (silence si plus rien n'arrive)."""
    import asyncio
    import json
    capteur.entrer()
    dernier, vu = -1, time.monotonic()
    try:
        while not await deconnecte():
            if capteur.erreur:
                yield f"event: erreur\ndata: {json.dumps(capteur.erreur, ensure_ascii=False)}\n\n"
                break
            if capteur.n != dernier:
                dernier, vu = capteur.n, time.monotonic()
            bandes = capteur.bandes if time.monotonic() - vu < 0.5 else [0.0] * NB
            yield f"data: {json.dumps({'b': bandes, 'c': capteur.coups})}\n\n"
            await asyncio.sleep(1 / 30)
    finally:
        capteur.sortir()
