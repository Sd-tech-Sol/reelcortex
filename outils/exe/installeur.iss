; Installeur Windows de reelcortex (Inno Setup 6). Construit par le flux GitHub Actions.
; Installation pour l'usager seulement (pas besoin d'administrateur). Le cerveau (tes fiches) n'est jamais
; dans le dossier du programme : désinstaller ne touche à aucune de tes données.
#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{6E1F4C2A-8B3D-4C7E-9A51-2D9F0B7C3E14}
AppName=ReelCortex
AppVersion={#Version}
AppPublisher=Sd-tech-Sol
AppPublisherURL=https://github.com/Sd-tech-Sol/reelcortex
DefaultDirName={localappdata}\Programs\reelcortex
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=sortie
OutputBaseFilename=ReelCortex-{#Version}-setup
SetupIconFile=icone.ico
UninstallDisplayIcon={app}\ReelCortex.exe
UninstallDisplayName=ReelCortex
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
en.Bureau=Create a "ReelCortex" shortcut on the desktop
fr.Bureau=Créer un raccourci « ReelCortex » sur le Bureau
en.Ouvrir=Open the brain now
fr.Ouvrir=Ouvrir ReelCortex maintenant

[Tasks]
Name: "bureau"; Description: "{cm:Bureau}"; GroupDescription: "{cm:Raccourcis}"

[Files]
Source: "..\..\dist\ReelCortex\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\ReelCortex"; Filename: "{app}\ReelCortex.exe"
Name: "{autodesktop}\ReelCortex"; Filename: "{app}\ReelCortex.exe"; Tasks: bureau

[InstallDelete]
; Anciens noms (avant 0.3.1) : raccourcis et programme posés par les versions précédentes de cet installeur
Type: files; Name: "{autodesktop}\Cerveau.lnk"
Type: files; Name: "{autoprograms}\Cerveau reelcortex.lnk"
Type: files; Name: "{autoprograms}\Cerveau shorts2brain.lnk"
Type: files; Name: "{app}\Cerveau.exe"

[Run]
Filename: "{app}\ReelCortex.exe"; Description: "{cm:Ouvrir}"; Flags: nowait postinstall skipifsilent

[Code]
// « Démarrer avec Windows » se coche dans l'appli (jamais ici). La désinstallation retire l'inscription seulement si elle
// lance CE programme : une autre copie de ReelCortex garde la sienne.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Valeur: String;
begin
  if CurUninstallStep = usUninstall then
    if RegQueryStringValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'ReelCortex', Valeur) then
      if Pos(Lowercase(ExpandConstant('{app}\')), Lowercase(Valeur)) > 0 then
        RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'ReelCortex');
end;
