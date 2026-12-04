# Installation de shorts2brain (s2b) sur Windows.
# Lance INSTALLER.cmd (double-clic) plutot que ce fichier directement.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Etape($t) { Write-Host "`n==> $t" -ForegroundColor Cyan }

Etape "Recherche de Python 3.11+"
$python = $null
foreach ($c in @("py -3", "python")) {
    try {
        $v = & cmd /c "$c -c ""import sys; print(sys.version_info >= (3,11))""" 2>$null
        if ($v -eq "True") { $python = $c; break }
    } catch {}
}
if (-not $python) {
    Write-Host "Python 3.11 ou plus récent est introuvable." -ForegroundColor Yellow
    $r = Read-Host "L'installer maintenant avec winget ? (o/n)"
    if ($r -match "^[oOyY]") {
        winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
        Write-Host "Python installé. Ferme cette fenêtre et relance INSTALLER.cmd." -ForegroundColor Green
    }
    exit 1
}
Write-Host "Python trouvé : $python"

Etape "Création de l'environnement (.venv)"
if (-not (Test-Path ".venv\Scripts\python.exe")) { & cmd /c "$python -m venv .venv" }
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

Etape "Installation des dépendances (quelques minutes)"
& $py -m pip install --upgrade pip --quiet
& $py -m pip install -e . --quiet
if ($LASTEXITCODE -ne 0) { throw "L'installation a échoué." }

$scripts = Join-Path $PSScriptRoot ".venv\Scripts"
$pathUser = [Environment]::GetEnvironmentVariable("Path", "User")
if (($pathUser -split ";") -notcontains $scripts) {
    Etape "Commande s2b partout"
    $r = Read-Host "Ajouter s2b au PATH de ton compte pour l'utiliser dans n'importe quel terminal ? (o/n)"
    if ($r -match "^[oOyY]") {
        [Environment]::SetEnvironmentVariable("Path", ($pathUser.TrimEnd(";") + ";" + $scripts), "User")
        Write-Host "Ajouté. Ouvre un NOUVEAU terminal pour que ça prenne effet."
    }
}

Etape "Création du cerveau"
$defaut = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Cerveau_Videos"
$chemin = Read-Host "Dossier du cerveau [Entrée = $defaut]"
if ([string]::IsNullOrWhiteSpace($chemin)) { $chemin = $defaut }
& "$scripts\s2b.exe" init "$chemin"

Etape "Vérification"
& "$scripts\s2b.exe" verifier

Write-Host "`nC'est prêt. Colle des liens dans 00_BOITE_DEPOT\01_LIENS_A_TRAITER.md, double-clique TRAITER.cmd, puis CERVEAU.cmd pour voir ton cerveau." -ForegroundColor Green
