$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $RootDir

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

.\.venv\Scripts\python.exe -m pip install -q --upgrade pip
.\.venv\Scripts\pip.exe install -q -r requirements.txt pyinstaller

if (-not (Test-Path "data\pokedex.db")) {
    .\.venv\Scripts\python.exe -m etl.build_database
}

if (-not (Test-Path "data\sprites")) {
    .\.venv\Scripts\python.exe -m etl.sync_sprites --full-offline
}

.\.venv\Scripts\pyinstaller.exe --noconfirm --clean packaging\kurodex.spec
.\.venv\Scripts\python.exe packaging\copy_runtime_data.py

$ZipPath = Join-Path $RootDir "dist\KuroDex-Windows-x64.zip"
if (Test-Path $ZipPath) {
    Remove-Item -Force $ZipPath
}
Compress-Archive -Path "dist\KuroDex" -DestinationPath $ZipPath

Write-Host "Build Windows completado en: $RootDir\dist\KuroDex\KuroDex.exe"
Write-Host "Paquete portable listo en:   $ZipPath"
