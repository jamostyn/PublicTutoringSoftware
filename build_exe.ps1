# Builds the standalone Windows app: dist\StudentOrganizer.exe (one file, no Python needed),
# plus the two files a release publishes:
#   dist\StudentOrganizer-windows-x64.exe          a copy under the release's name
#   dist\StudentOrganizer-windows-x64.exe.sha256   its checksum (the app's updater checks it)
# Then (unless -NoShortcuts) refreshes the Start Menu/Desktop shortcuts to point at it.
# The build tool goes into a private .venv-build folder here, at the versions pinned in
# requirements-build.txt. The app is not signed (that costs money): Windows SmartScreen may say
# "unknown publisher" the first time (More info > Run anyway).
# Optional: the app also runs fine straight from source via "Student Organizer.pyw".
#
# Run:  powershell -ExecutionPolicy Bypass -File build_exe.ps1

param([switch]$NoShortcuts)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$release = "StudentOrganizer-windows-x64.exe"

if (-not (Test-Path ".venv-build\Scripts\python.exe")) { python -m venv .venv-build }
$py = Join-Path $root ".venv-build\Scripts\python.exe"
& $py -m pip install --quiet -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw "Installing the build tools failed." }
if (-not (Test-Path "assets\app.ico")) { & $py tools\make_icon.py }

$env:PYINSTALLER_CONFIG_DIR = Join-Path $root "build\.pyinstaller-cache"
& $py -m PyInstaller --noconfirm --clean --windowed --onefile `
    --name StudentOrganizer `
    --icon assets\app.ico `
    --add-data "assets;assets" `
    run.py
if ($LASTEXITCODE -ne 0) { throw "The build failed." }

# The built app must start and pass its own check (no window opens). A windowed program has no
# console, so it writes its answer to a file.
$report = Join-Path $root "dist\self-test.txt"
Remove-Item $report -ErrorAction SilentlyContinue
$test = Start-Process -FilePath "dist\StudentOrganizer.exe" -ArgumentList "--self-test", "`"$report`"" -Wait -PassThru
if ($test.ExitCode -ne 0) { throw "The built app failed its self-test: $(Get-Content $report -Raw)" }

Copy-Item "dist\StudentOrganizer.exe" "dist\$release" -Force
$hash = (Get-FileHash "dist\$release" -Algorithm SHA256).Hash.ToLower()
Set-Content -Path "dist\$release.sha256" -Value "$hash  $release" -Encoding ascii

if (-not $NoShortcuts) { & (Join-Path $root "install_shortcuts.ps1") }
