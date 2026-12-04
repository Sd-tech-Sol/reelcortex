import math
import time

import numpy as np
from fastapi.testclient import TestClient

from shorts2brain import son
from shorts2brain.serveur import creer_app

from .aide_cerveau import cerveau_factice


def _sinus(f, n=son.BLOC, taux=son.TAUX, amp=0.3):
    t = np.arange(n) / taux
    return (amp * np.sin(2 * math.pi * f * t)).astype("float32")


def test_niveaux_suivent_la_note():
    bandes = [son.bornes_bandes()[b] for b in range(son.NB)]
    assert len(bandes) == son.NB and all(i1 > i0 for i0, i1 in bandes)
    for f in (440, 3000, 8000):  # loin des graves, où les bandes se partagent les cases de la FFT
        v = son.niveaux(_sinus(f))
        pas = son.TAUX / son.BLOC
        attendue = next(b for b, (i0, i1) in enumerate(bandes) if i0 * pas <= f < i1 * pas)
        assert max(range(son.NB), key=lambda b: v[b]) == attendue, (f, v)
    assert max(son.niveaux(np.zeros(son.BLOC))) == 0  # silence : tout à zéro
    assert len(son.niveaux(np.stack([_sinus(440), _sinus(440)], axis=1))) == son.NB  # stéréo


class _Faux:
    """Faux enregistreur : joue une note de 440 Hz, comme le ferait la sortie des haut-parleurs."""
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def record(self, numframes):
        time.sleep(0.005)
        return np.stack([_sinus(440, numframes)] * 2, axis=1)


def test_capteur_demarre_et_sarrete_seul(monkeypatch):
    c = son.Capteur(ouvrir=lambda: ("faux", _Faux()))
    assert c.disponible() == (True, "")
    c.entrer()
    for _ in range(200):
        if c.n > 3:
            break
        time.sleep(0.01)
    assert c.n > 3 and max(c.bandes) > 0.5 and c.appareil == "faux"
    c.attente = 0  # plus personne n'écoute : on arrête tout de suite
    c.sortir()
    for _ in range(200):
        if c._fil is None:
            break
        time.sleep(0.01)
    assert c._fil is None and c.erreur is None


def test_capteur_rapporte_une_erreur():
    def ouvrir():
        raise RuntimeError("pas de carte son")
    c = son.Capteur(ouvrir=ouvrir)
    c.entrer()
    for _ in range(100):
        if c.erreur:
            break
        time.sleep(0.01)
    assert "pas de carte son" in c.erreur


def test_api_son(tmp_path, monkeypatch):
    cl = TestClient(creer_app(cerveau_factice(tmp_path, n=2)))
    e = cl.get("/api/son/etat").json()
    assert e["bandes"] == son.NB and isinstance(e["disponible"], bool)
    if not e["disponible"]:
        assert cl.get("/api/son").status_code == 503
    # avec une capture : le flux envoie des niveaux, puis s'arrête quand la fenêtre se ferme
    import asyncio
    import json
    c = son.Capteur(ouvrir=lambda: ("faux", _Faux()))
    c.attente = 0
    vus = []

    async def deconnecte():
        return len(vus) >= 25

    async def lire():
        async for m in son.flux(c, deconnecte):
            vus.append(m)
    asyncio.run(lire())
    dernier = json.loads(vus[-1][6:])
    assert len(dernier["b"]) == son.NB and max(dernier["b"]) > 0.5 and c._clients == 0


def test_battements_detectes():
    c = son.Capteur(ouvrir=lambda: ("faux", None))
    calme, fort = [0.3] * son.NB, [0.9] * son.NB
    for i in range(40):  # 40 analyses (~0,9 s) : un coup de grosse caisse toutes les 10
        c._battement(fort if i % 10 == 5 else calme)
        son.time.sleep(0.022)
    assert c.coups == 4


def test_numpy_pret_pour_soundcard():
    npx = son._numpy_pour_soundcard()
    v = npx.fromstring(np.array([0.5, -0.25], dtype="float32").tobytes(), dtype="float32")
    assert list(v) == [0.5, -0.25] and v.flags.writeable and npx.zeros(2).shape == (2,)
