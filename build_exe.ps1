# Builds a standalone Windows app (dist\StudentOrganizer\StudentOrganizer.exe)
# with PyInstaller, then refreshes the Start Menu/Desktop shortcuts to point at it.
# Optional: the app also runs fine straight from source via "Student Organizer.pyw".
#
# Run:  powershell -ExecutionPolicy Bypass -File build_exe.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

python -m pip install --upgrade pyinstaller
if (-not (Test-Path "assets\app.ico")) { python tools\make_icon.py }

python -m PyInstaller --noconfirm --clean --windowed `
    --name StudentOrganizer `
    --icon assets\app.ico `
    --add-data "assets;assets" `
    run.py

& (Join-Path $root "install_shortcuts.ps1")
