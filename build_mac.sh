#!/bin/bash
# macOS (Apple chip): builds "dist/Student Organizer.app", a normal double-clickable Mac app that
# doesn't need Python to run, plus the two files a release publishes:
#   dist/StudentOrganizer-mac-arm64.zip         the app, zipped
#   dist/StudentOrganizer-mac-arm64.zip.sha256  its checksum (the app's updater checks it)
# Run from Terminal:
#
#     bash build_mac.sh
#
# Then drag "dist/Student Organizer.app" into your Applications folder.
# The build tool is installed into a private .venv-build folder here, not system-wide, at the
# versions pinned in requirements-build.txt. The app is not signed (that costs money), so the
# first open needs right-click > Open.

set -euo pipefail
cd "$(dirname "$0")"

ZIP="StudentOrganizer-mac-arm64.zip"

PY="$(command -v python3 || true)"
if [ -z "$PY" ]; then
    echo "Python 3 isn't installed. Get it from https://www.python.org/downloads/"
    exit 1
fi
if ! "$PY" -c "import tkinter" 2>/dev/null; then
    echo "This Python doesn't include Tkinter (the window toolkit)."
    echo "Fix: install Python from https://www.python.org/downloads/"
    echo "     or, with Homebrew:  brew install python-tk"
    exit 1
fi

if [ ! -x ".venv-build/bin/python" ]; then
    "$PY" -m venv .venv-build
fi
.venv-build/bin/python -m pip install --quiet -r requirements-build.txt

if [ ! -f "assets/app.icns" ] || [ ! -f "assets/app.png" ]; then
    .venv-build/bin/python tools/make_icon.py
fi

# PyInstaller keeps its cache inside the project (build/ is ignored by git), not in the home folder.
export PYINSTALLER_CONFIG_DIR="$PWD/build/.pyinstaller-cache"
.venv-build/bin/python -m PyInstaller --noconfirm --clean --windowed \
    --target-architecture arm64 \
    --name "Student Organizer" \
    --icon assets/app.icns \
    --add-data "assets:assets" \
    --osx-bundle-identifier local.studentorganizer.app \
    run.py

APP="dist/Student Organizer.app"
# The built app must start and pass its own check (no window opens).
"$APP/Contents/MacOS/Student Organizer" --self-test

rm -f "dist/$ZIP" "dist/$ZIP.sha256"
ditto -c -k --keepParent "$APP" "dist/$ZIP"
(cd dist && shasum -a 256 "$ZIP" > "$ZIP.sha256")

echo
echo "Built: $APP"
echo "Release files: dist/$ZIP and dist/$ZIP.sha256"
echo "Drag the app into Applications, or run:  open \"$APP\""
