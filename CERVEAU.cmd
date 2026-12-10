@echo off
rem Double-clique ici pour ouvrir le cerveau visuel dans ton navigateur.
chcp 65001 >nul
rem Met a jour les composants au besoin (rapide si tout est deja installe).
rem Ancien nom (avant 0.3.0) : retire le paquet "shorts2brain" s'il reste (rien d'autre n'est touche).
"%~dp0.venv\Scripts\python.exe" -m pip show -q shorts2brain >nul 2>&1 && "%~dp0.venv\Scripts\python.exe" -m pip uninstall -y -q shorts2brain >nul 2>&1
"%~dp0.venv\Scripts\python.exe" -m pip install -q -e "%~dp0." >nul 2>&1
rem Lancement discret : le cerveau s'ouvre dans le navigateur et cette fenetre noire se ferme. Pour l'arreter, ferme
rem la petite fenetre "Cerveau" reduite dans la barre des taches. Ancien lancement avec console : CERVEAU.cmd console
if /i "%~1"=="console" goto console
if not exist "%~dp0.venv\Scripts\s2b-app.exe" goto console
start "" "%~dp0.venv\Scripts\s2b-app.exe" --navigateur
exit /b 0
:console
"%~dp0.venv\Scripts\s2b.exe" ouvrir
pause
