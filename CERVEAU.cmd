@echo off
rem Double-clique ici pour ouvrir le cerveau visuel dans ton navigateur.
chcp 65001 >nul
rem Met a jour les composants au besoin (rapide si tout est deja installe).
rem Ancien nom (avant 0.3.0) : retire le paquet "shorts2brain" s'il reste (rien d'autre n'est touche).
"%~dp0.venv\Scripts\python.exe" -m pip show -q shorts2brain >nul 2>&1 && "%~dp0.venv\Scripts\python.exe" -m pip uninstall -y -q shorts2brain >nul 2>&1
"%~dp0.venv\Scripts\python.exe" -m pip install -q -e "%~dp0." >nul 2>&1
"%~dp0.venv\Scripts\s2b.exe" ouvrir
pause
