@echo off
rem Double-clique ici pour traiter les videos en attente.
chcp 65001 >nul
"%~dp0.venv\Scripts\s2b.exe" traiter
echo.
pause
