@echo off
rem Double-clique ici pour ouvrir le cerveau visuel dans ton navigateur.
chcp 65001 >nul
rem Composants : revus seulement quand le programme a change (nouvelle version). Avant, ils l'etaient a chaque ouverture.
if exist "%~dp0.venv\Scripts\s2b-app.exe" fc /b "%~dp0pyproject.toml" "%~dp0.venv\composants-a-jour.toml" >nul 2>&1 && goto lancer
rem Ancien nom (avant 0.3.0) : retire le paquet "shorts2brain" s'il reste (rien d'autre n'est touche).
"%~dp0.venv\Scripts\python.exe" -m pip show -q shorts2brain >nul 2>&1 && "%~dp0.venv\Scripts\python.exe" -m pip uninstall -y -q shorts2brain >nul 2>&1
"%~dp0.venv\Scripts\python.exe" -m pip install -q -e "%~dp0." >nul 2>&1 && copy /y "%~dp0pyproject.toml" "%~dp0.venv\composants-a-jour.toml" >nul 2>&1
fc /b "%~dp0pyproject.toml" "%~dp0.venv\composants-a-jour.toml" >nul 2>&1 || (
  echo.
  echo La mise a jour des composants a echoue ^(Internet coupe ?^). La version deja installee va s'ouvrir :
  "%~dp0.venv\Scripts\s2b.exe" version --hors-ligne
  timeout /t 12
)
:lancer
rem Lancement discret : le cerveau s'ouvre dans le navigateur, cette fenetre noire se ferme et rien ne reste a l'ecran.
rem Pour l'arreter : Reglages, Essentiel, Fermer ReelCortex. Ancien lancement avec console : CERVEAU.cmd console
if /i "%~1"=="console" goto console
if not exist "%~dp0.venv\Scripts\s2b-app.exe" goto console
start "" "%~dp0.venv\Scripts\s2b-app.exe" --navigateur
exit /b 0
:console
"%~dp0.venv\Scripts\s2b.exe" ouvrir
pause
