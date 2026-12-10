$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $RootDir

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

.\.venv\Scripts\pip.exe install -q -r requirements.txt pyinstaller

if (-not (Test-Path "data\pokedex.db")) {
    .\.venv\Scripts\python.exe -m etl.build_database
}

.\.venv\Scripts\pyinstaller.exe --noconfirm --clean packaging\kurodex.spec

if (Test-Path "data\sprites") {
    New-Item -ItemType Directory -Force -Path "dist\KuroDex\data\sprites" | Out-Null
    Copy-Item -Recurse -Force "data\sprites\*" "dist\KuroDex\data\sprites\"
}

Write-Host "Build Windows completado en: $RootDir\dist\KuroDex\KuroDex.exe"
