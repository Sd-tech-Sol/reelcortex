@echo off
rem Double-clique ici pour ouvrir le cerveau visuel dans ton navigateur.
chcp 65001 >nul
rem Met a jour les composants au besoin (rapide si tout est deja installe).
"%~dp0.venv\Scripts\python.exe" -m pip install -q -e "%~dp0." >nul 2>&1
"%~dp0.venv\Scripts\s2b.exe" ouvrir
pause
