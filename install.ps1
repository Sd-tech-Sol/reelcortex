# reelcortex — installation en une commande (Windows), sans administrateur.
#
#   powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1 | iex"
#
# - Installe avec uv (installé au besoin dans %USERPROFILE%\.local\bin), sinon avec Python + venv + pip.
# - Crée les raccourcis « ReelCortex » (menu Démarrer et Bureau), avec le logo.
# - Peut être relancé sans risque (met à jour). Ne touche jamais à ton cerveau ni à tes réglages.
# Variables : S2B_VERSION (ex. 0.11.24 : installer cette version, même plus ancienne),
#             S2B_DESINSTALLER=1 (retirer le programme et ses raccourcis; jamais le cerveau ni les réglages),
#             S2B_SOURCE (dossier, roue .whl ou URL à installer à la place du dépôt public),
#             S2B_LANGUE (fr | en), S2B_SANS_RACCOURCI=1, S2B_SANS_UV=1 (forcer pip).
# L'installation depuis un dossier du dépôt (INSTALLER.cmd / installer.ps1, puis CERVEAU.cmd) marche toujours.
$ErrorActionPreference = "Stop"

$DepotUrl = "https://github.com/Sd-tech-Sol/reelcortex"
$ApiUrl = "https://api.github.com/repos/Sd-tech-Sol/reelcortex/releases/latest"
$Paquet = "reelcortex"
$Pythons = ">=3.11,<3.14"

# ---------- langue (français si Windows est en français)
# (PowerShell ne distingue pas $FR de $fr : le choix a son propre nom)
$EnFrancais = $false
if ($env:S2B_LANGUE) { $EnFrancais = $env:S2B_LANGUE -like "fr*" }
else { try { $EnFrancais = (Get-UICulture).TwoLetterISOLanguageName -eq "fr" } catch {} }
function Dire($fr, $en) { if ($EnFrancais) { $fr } else { $en } }
function Etape($fr, $en) { Write-Host "`n==> $(Dire $fr $en)" -ForegroundColor Cyan }
function Echec($fr, $en) { Write-Host "`n$(Dire "Erreur : $fr" "Error: $en")" -ForegroundColor Red; exit 1 }

# ---------- désinstaller : seulement ce que ce script a posé
if ($env:S2B_DESINSTALLER) {
    $Venv = Join-Path $env:LOCALAPPDATA "reelcortex\venv"
    $Bin = "$Venv\Scripts"
    $Bins = @($Bin)
    $u = Get-Command uv -ErrorAction SilentlyContinue
    $Uv = if ($u) { $u.Source } else { @("$env:USERPROFILE\.local\bin\uv.exe", "$env:USERPROFILE\.cargo\bin\uv.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1 }
    if ($Uv) {
        try { $Bins += (& $Uv tool dir --bin).Trim() } catch {}
        & $Uv tool uninstall $Paquet 2>$null
    }
    if (Test-Path $Venv) { Remove-Item $Venv -Recurse -Force }  # l'environnement seulement, jamais le dossier au-dessus
    $pathUser = [string][Environment]::GetEnvironmentVariable("Path", "User")
    if (($pathUser -split ";") -contains $Bin) {
        [Environment]::SetEnvironmentVariable("Path", (($pathUser -split ";" | Where-Object { $_ -and $_ -ne $Bin }) -join ";"), "User")
    }
    function DIci($cible) { foreach ($x in $Bins) { if ($cible -and ([string]$cible).ToLower().Contains(("$x\").ToLower())) { return $true } }; return $false }
    $Shell = New-Object -ComObject WScript.Shell
    foreach ($dossier in @([Environment]::GetFolderPath("Programs"), [Environment]::GetFolderPath("Desktop"))) {
        $f = if ($dossier) { Join-Path $dossier "ReelCortex.lnk" } else { $null }
        if ($f -and (Test-Path $f) -and (DIci $Shell.CreateShortcut($f).TargetPath)) { Remove-Item $f }  # une autre copie garde le sien
    }
    $run = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
    if (DIci (Get-ItemProperty $run -Name "ReelCortex" -ErrorAction SilentlyContinue).ReelCortex) { Remove-ItemProperty $run -Name "ReelCortex" }
    Write-Host (Dire "ReelCortex est désinstallé. Ton cerveau et tes réglages sont toujours là." "ReelCortex is uninstalled. Your brain and settings are still there.") -ForegroundColor Green
    return
}

# ---------- quoi installer
if ($env:S2B_SOURCE) {
    $Source = $env:S2B_SOURCE
    if ($Source -match "^(https?://|git\+)") { $Spec = "$Paquet @ $Source" }
    else {
        if (-not (Test-Path $Source)) { Echec "S2B_SOURCE introuvable : $Source" "S2B_SOURCE not found: $Source" }
        $Spec = (Resolve-Path $Source).Path
    }
} else {
    # une version précise, et le fichier publié de cette version, vérifié : jamais « l'état du dépôt en ce moment »
    if ($env:S2B_VERSION) { $Tag = "v" + $env:S2B_VERSION.TrimStart("v", "V") }
    else {
        $Tag = $null
        try { $Tag = [string](Invoke-RestMethod -Uri $ApiUrl -TimeoutSec 15 -Headers @{ "User-Agent" = "reelcortex-install" }).tag_name } catch {}
    }
    if ($Tag -notmatch "^v\d{1,4}(\.\d{1,4}){1,3}([-+.][0-9A-Za-z.]{1,20})?$") {
        Echec "la dernière version n'a pas pu être identifiée (Internet ou GitHub indisponible). Réessaie dans quelques minutes." "the latest version could not be identified (no Internet, or GitHub unavailable). Try again in a few minutes."
    }
    $Fichier = "$Paquet-$($Tag.Substring(1))-py3-none-any.whl"
    $Base = "$DepotUrl/releases/download/$Tag"
    $Temp = Join-Path ([IO.Path]::GetTempPath()) ("reelcortex-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
    New-Item -ItemType Directory $Temp | Out-Null
    $Spec = Join-Path $Temp $Fichier
    try {
        $ProgressPreference = "SilentlyContinue"
        Invoke-WebRequest -UseBasicParsing "$Base/$Fichier" -OutFile $Spec
        Invoke-WebRequest -UseBasicParsing "$Base/SHA256SUMS.txt" -OutFile "$Temp\SHA256SUMS.txt"
    } catch { Echec "téléchargement de la version $Tag impossible." "could not download version $Tag." }
    $Attendu = (Get-Content "$Temp\SHA256SUMS.txt" | Where-Object { $_ -match [regex]::Escape($Fichier) } | Select-Object -First 1) -split "\s+" | Select-Object -First 1
    $Recu = (Get-FileHash $Spec -Algorithm SHA256).Hash
    if (-not $Attendu -or $Attendu -ne $Recu) { Echec "le fichier reçu n'est pas celui attendu : rien n'a été installé." "the file received is not the expected one: nothing was installed." }
}
Write-Host (Dire "reelcortex : installation depuis $Spec" "reelcortex: installing from $Spec")

# ---------- uv (ou repli pip)
function Trouver-Uv {
    $c = Get-Command uv -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
    foreach ($f in @("$env:USERPROFILE\.local\bin\uv.exe", "$env:USERPROFILE\.cargo\bin\uv.exe")) { if (Test-Path $f) { return $f } }
    return $null
}
$Uv = $null
if (-not $env:S2B_SANS_UV) {
    $Uv = Trouver-Uv
    if (-not $Uv) {
        Etape "Installation de uv (gestionnaire Python, dans ton dossier personnel)" "Installing uv (Python manager, in your home folder)"
        try {
            $env:UV_NO_MODIFY_PATH = "1"
            Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression | Out-Null
        } catch {}
        $Uv = Trouver-Uv
        if (-not $Uv) { Write-Host (Dire "uv n'a pas pu être installé : repli sur Python + pip." "Could not install uv: falling back to Python + pip.") }
    }
}

if ($Uv) {
    Etape "Installation de reelcortex avec uv (quelques minutes la première fois)" "Installing reelcortex with uv (a few minutes the first time)"
    & $Uv tool install --force --python $Pythons $Spec
    if ($LASTEXITCODE -ne 0) { Echec "uv n'a pas pu installer reelcortex." "uv could not install reelcortex." }
    $Bin = (& $Uv tool dir --bin).Trim()
} else {
    Etape "Recherche de Python 3.11 ou plus récent" "Looking for Python 3.11 or newer"
    $Py = $null
    foreach ($c in @(@("py", "-3"), @("python"))) {
        try {
            $v = & $c[0] @($c[1..9] | Where-Object { $_ }) -c "import sys; print(sys.version_info >= (3,11))" 2>$null
            if ($v -eq "True") { $Py = $c; break }
        } catch {}
    }
    if (-not $Py) { Echec "Python 3.11+ introuvable. Installe-le (winget install Python.Python.3.12), puis relance." "Python 3.11+ not found. Install it (winget install Python.Python.3.12), then run again." }
    $Venv = Join-Path $env:LOCALAPPDATA "reelcortex\venv"
    Etape "Installation dans $Venv" "Installing into $Venv"
    if (-not (Test-Path "$Venv\Scripts\python.exe")) { & $Py[0] @($Py[1..9] | Where-Object { $_ }) -m venv $Venv }
    & "$Venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
    & "$Venv\Scripts\python.exe" -m pip install --upgrade $Spec
    if ($LASTEXITCODE -ne 0) { Echec "pip n'a pas pu installer reelcortex." "pip could not install reelcortex." }
    $Bin = "$Venv\Scripts"
    $pathUser = [string][Environment]::GetEnvironmentVariable("Path", "User")  # vide sur un profil neuf
    if (($pathUser -split ";") -notcontains $Bin) {
        [Environment]::SetEnvironmentVariable("Path", (@($pathUser.TrimEnd(";"), $Bin) | Where-Object { $_ }) -join ";", "User")
    }
}
$S2b = Join-Path $Bin "s2b.exe"
if (-not (Test-Path $S2b)) { Echec "la commande s2b est introuvable dans $Bin" "the s2b command was not found in $Bin" }

# ---------- raccourcis (menu Démarrer et Bureau)
if (-not $env:S2B_SANS_RACCOURCI) {
    Etape "Raccourcis « ReelCortex » (menu Démarrer et Bureau)" '"ReelCortex" shortcuts (Start menu and Desktop)'
    $Nom = "ReelCortex"
    $Icone = (& $S2b chemin-icone 2>$null | Select-Object -Last 1)
    $Shell = New-Object -ComObject WScript.Shell
    foreach ($dossier in @([Environment]::GetFolderPath("Programs"), [Environment]::GetFolderPath("Desktop"))) {
        if (-not $dossier) { continue }
        # Raccourcis posés par les versions précédentes de ce script (anciens noms) : remplacés
        foreach ($ancien in @("Cerveau (reelcortex)", "Brain (reelcortex)", "Cerveau (shorts2brain)", "Brain (shorts2brain)")) {
            $vieux = Join-Path $dossier "$ancien.lnk"
            if ((Test-Path $vieux) -and ($Shell.CreateShortcut($vieux).TargetPath -match "s2b|reelcortex|shorts2brain")) {
                Remove-Item $vieux -ErrorAction SilentlyContinue  # seulement s'il lance bien ce programme
            }
        }
        $lnk = $Shell.CreateShortcut((Join-Path $dossier "$Nom.lnk"))
        $Appli = Join-Path $Bin "s2b-app.exe"  # sans fenêtre noire; sinon la commande habituelle
        if (Test-Path $Appli) { $lnk.TargetPath = $Appli; $lnk.Arguments = "--navigateur" }
        else { $lnk.TargetPath = $S2b; $lnk.Arguments = "ouvrir" }
        $lnk.WorkingDirectory = $env:USERPROFILE
        if ($Icone -and (Test-Path $Icone)) { $lnk.IconLocation = "$Icone,0" }
        $lnk.Description = Dire "Ouvre ReelCortex : tes vidéos courtes devenues fiches" "Opens ReelCortex: your short videos turned into notes"
        $lnk.Save()
    }
}

# ---------- fin
Etape "Vérification" "Check"
& $S2b version --hors-ligne
if ($LASTEXITCODE -ne 0) { Echec "s2b ne démarre pas." "s2b does not start." }
if ($Uv -and (($env:Path -split ";") -notcontains $Bin)) { & $Uv tool update-shell 2>$null | Out-Null }
Write-Host ""
Write-Host (Dire "C'est prêt. Ouvre ReelCortex avec le raccourci « ReelCortex » (ou « reelcortex ouvrir » dans un nouveau terminal). Mise à jour plus tard : « reelcortex maj »." `
                 'All set. Open ReelCortex with the "ReelCortex" shortcut (or "reelcortex open" in a new terminal). To update later: "reelcortex update".') -ForegroundColor Green
