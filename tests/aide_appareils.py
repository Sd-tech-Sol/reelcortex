"""Serveur reelcortex de test pour les appareils reliés (lancé en sous-processus : un dossier de réglages par
appareil). Variables : RACINE (dossier de travail), PORT (serveur local), PORT_LAN (réseau local), N (fiches),
ACTIF (1 = réseau local activé au démarrage), NOM (nom affiché), DEMO (1 = cerveau de démonstration). Données synthétiques seulement."""
from __future__ import annotations

import os
import sys
from pathlib import Path

racine = Path(os.environ["RACINE"])
os.environ["XDG_CONFIG_HOME"] = str(racine / "config")
os.environ["APPDATA"] = str(racine / "config")
os.environ.setdefault("S2B_LAN_HOTE", "127.0.0.1")
os.environ.setdefault("S2B_AUTODIDACTE", "0")
os.environ.setdefault("S2B_SAUVEGARDE", "0")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reelcortex import appareils  # noqa: E402
from reelcortex.recherche import Index  # noqa: E402
from reelcortex.serveur import creer_app, preparer_cerveau  # noqa: E402
from tests.aide_cerveau import cerveau_factice  # noqa: E402

cerveau = racine / "cerveau"
if not (cerveau / ".s2b").exists():
    if os.environ.get("DEMO") == "1":  # cerveau de démonstration (sous-catégories, genres variés) : essais visuels
        from reelcortex import demo

        demo.creer(cerveau, images=os.environ.get("DEMO_IMAGES") == "1")
    else:
        cerveau_factice(cerveau, n=int(os.environ.get("N", "8")), graine=int(os.environ.get("GRAINE", "1")))
cfg = preparer_cerveau(cerveau)
cfg.data["moteur"]["nom"] = "factice"
cfg.sauver()
Index(cfg.interne / "index.sqlite").reconstruire(cfg.cerveau)
reglages = {"port": int(os.environ.get("PORT_LAN", "8766")), "actif": os.environ.get("ACTIF", "1") == "1"}
if os.environ.get("DECOUVERTE") == "1":
    reglages["decouverte"] = True
if os.environ.get("NOM"):
    reglages["nom"] = os.environ["NOM"]
appareils.regler(**reglages)
app = creer_app(cfg)
app.state.ouvrier.lancer = lambda *a, **k: None  # pas d'apprentissage réel pendant les tests

import uvicorn  # noqa: E402

uvicorn.run(app, host="127.0.0.1", port=int(os.environ["PORT"]), log_level="warning")
