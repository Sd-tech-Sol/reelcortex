"""Point d'entrée de ReelCortex.exe (PyInstaller)."""
import multiprocessing

from reelcortex.app import main

if __name__ == "__main__":
    multiprocessing.freeze_support()  # bibliothèques qui lancent des sous-processus Python
    raise SystemExit(main())
