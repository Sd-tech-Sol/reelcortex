@echo off
rem Cree (ou remplace) le raccourci "ReelCortex" sur le Bureau, avec le logo. Il lance directement le programme : aucune
rem fenetre ni icone de plus. Programme pas encore installe : il passe par CERVEAU.cmd, dont la fenetre part reduite.
rem Ne touche a rien d autre : un ancien raccourci (ex. "Mon cerveau") reste, supprime-le toi-meme si tu veux.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=New-Object -ComObject WScript.Shell; $l=$s.CreateShortcut([IO.Path]::Combine([Environment]::GetFolderPath('Desktop'),'ReelCortex.lnk')); $a='%~dp0.venv\Scripts\s2b-app.exe'; if (Test-Path $a) { $l.TargetPath=$a; $l.Arguments='--navigateur' } else { $l.TargetPath='%~dp0CERVEAU.cmd'; $l.Arguments='' }; $l.WorkingDirectory='%~dp0'; $l.IconLocation='%~dp0reelcortex\web\logo-cortex.ico,0'; $l.Description='ReelCortex'; $l.WindowStyle=7; $l.Save()"
rem Windows garde les icones en cache : on lui demande de les relire (sinon l ancienne image peut rester affichee).
ie4uinit.exe -show >nul 2>nul
echo Raccourci "ReelCortex" cree sur le Bureau, avec l icone du cortex.
pause
