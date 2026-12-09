#!/bin/bash
# macOS: builds "dist/Student Organizer.app", a normal double-clickable Mac app
# that doesn't need Python to run. Run from Terminal:
#
#     bash build_mac.sh
#
# Then drag "dist/Student Organizer.app" into your Applications folder.
# PyInstaller is installed into a private .venv folder here, not system-wide.

set -euo pipefail
cd "$(dirname "$0")"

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

if [ ! -x ".venv/bin/python" ]; then
    "$PY" -m venv .venv
fi
.venv/bin/python -m pip install --upgrade pip pyinstaller

if [ ! -f "assets/app.icns" ] || [ ! -f "assets/app.png" ]; then
    .venv/bin/python tools/make_icon.py
fi

.venv/bin/python -m PyInstaller --noconfirm --clean --windowed \
    --name "Student Organizer" \
    --icon assets/app.icns \
    --add-data "assets:assets" \
    --osx-bundle-identifier local.studentorganizer.app \
    run.py

echo
echo "Built: dist/Student Organizer.app"
echo "Drag it into Applications, or run:  open \"dist/Student Organizer.app\""
