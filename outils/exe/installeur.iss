; Installeur Windows de shorts2brain (Inno Setup 6). Construit par le flux GitHub Actions.
; Installation pour l'usager seulement (pas besoin d'administrateur). Le cerveau (tes fiches) n'est jamais
; dans le dossier du programme : désinstaller ne touche à aucune de tes données.
#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{6E1F4C2A-8B3D-4C7E-9A51-2D9F0B7C3E14}
AppName=Cerveau shorts2brain
AppVersion={#Version}
AppPublisher=Sd-tech-Sol
AppPublisherURL=https://github.com/Sd-tech-Sol/shorts2brain
DefaultDirName={localappdata}\Programs\shorts2brain
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=sortie
OutputBaseFilename=Cerveau-shorts2brain-{#Version}-installation
SetupIconFile=icone.ico
UninstallDisplayIcon={app}\Cerveau.exe
UninstallDisplayName=Cerveau shorts2brain
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

; Langue de l'assistant : celle de Windows (anglais par défaut, français si Windows est en français).
; Fichier en UTF-8 avec BOM : nécessaire pour que Inno Setup lise correctement les accents.
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[CustomMessages]
en.Raccourcis=Shortcuts:
fr.Raccourcis=Raccourcis :
en.Bureau=Create a "Cerveau" shortcut on the desktop
fr.Bureau=Créer un raccourci « Cerveau » sur le Bureau
en.Ouvrir=Open the brain now
fr.Ouvrir=Ouvrir le Cerveau maintenant

[Tasks]
Name: "bureau"; Description: "{cm:Bureau}"; GroupDescription: "{cm:Raccourcis}"

[Files]
Source: "..\..\dist\Cerveau\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Cerveau shorts2brain"; Filename: "{app}\Cerveau.exe"
Name: "{autodesktop}\Cerveau"; Filename: "{app}\Cerveau.exe"; Tasks: bureau

[Run]
Filename: "{app}\Cerveau.exe"; Description: "{cm:Ouvrir}"; Flags: nowait postinstall skipifsilent
