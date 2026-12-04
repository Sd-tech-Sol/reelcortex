"""Point d'entrée de Cerveau.exe (PyInstaller)."""
import multiprocessing

from shorts2brain.app import main

if __name__ == "__main__":
    multiprocessing.freeze_support()  # bibliothèques qui lancent des sous-processus Python
    raise SystemExit(main())
