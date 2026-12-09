"""Everything that differs between Windows, macOS and Linux lives here.

The rest of the app should never check ``sys.platform`` or call an
OS-specific API directly -- add a helper here instead.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"

# Keyboard: Ctrl on Windows/Linux, Command on a Mac.
MOD_KEY = "Command" if IS_MAC else "Control"
MOD_LABEL = "Cmd" if IS_MAC else "Ctrl"

# Right-click: on a Mac the secondary button is Button-2, and Control-click
# is the one-button equivalent.
RIGHT_CLICK_EVENTS = ("<Button-2>", "<Control-Button-1>") if IS_MAC else ("<Button-3>",)

# Colours chosen to stay readable on both light and dark (macOS dark mode)
# window backgrounds.
MUTED = "#7a7a7a"
ACCENT = "#3b7dc4"
# Widgets that we give an explicit light background also need an explicit
# dark text colour, otherwise dark mode draws white-on-white.
TEXT_FG = "#111111"
TEXT_BG = "#ffffff"
TEXT_BG_READONLY = "#f7f7f7"


# For subprocess: stops Windows flashing a black console window.
NO_CONSOLE = {"creationflags": 0x08000000} if IS_WIN else {}  # CREATE_NO_WINDOW


def resource_path(name: str) -> Path:
    """Locate bundled files both when run from source and from a PyInstaller build."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / name


def refresh_timezone() -> None:
    """Make Python notice that the computer's time zone changed while the app is open."""
    if IS_WIN:
        try:
            import ctypes
            ctypes.cdll.ucrtbase._tzset()
        except (OSError, AttributeError):
            pass  # noticed at the next start instead
    else:
        time.tzset()


def config_dir(app_name: str) -> Path:
    """Per-user settings folder for this app (created if missing)."""
    if IS_WIN:
        base = Path(os.environ.get("APPDATA") or Path.home())
    elif IS_MAC:
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    folder = base / app_name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def open_path(path) -> None:
    """Open a file or folder with the system's default app (Explorer / Finder)."""
    path = str(path)
    if IS_WIN:
        os.startfile(path)  # noqa: S606
    elif IS_MAC:
        subprocess.Popen(["open", path])  # noqa: S603, S607
    else:
        subprocess.Popen(["xdg-open", path])  # noqa: S603, S607


FILE_MANAGER = "Explorer" if IS_WIN else ("Finder" if IS_MAC else "file manager")

_family: str | None = None


def _font_family() -> str:
    global _family
    if _family is None:
        if IS_WIN:
            _family = "Segoe UI"
        else:
            try:  # use whatever the system's own UI font is
                from tkinter import font as tkfont
                _family = tkfont.nametofont("TkDefaultFont").actual("family")
            except Exception:
                _family = "Helvetica"
    return _family


def ui_font(size: int = 10, *style: str) -> tuple:
    """A font tuple sized for the platform.

    Sizes are written as they look on Windows (10 = normal text). macOS draws
    the same point size noticeably smaller and its normal UI text is 13pt, so
    sizes are shifted up there.
    """
    if IS_MAC:
        size += 3
    return (_font_family(), size, *style)


def enable_dpi_awareness() -> None:
    """Crisp text on high-DPI Windows screens; taskbar grouping. No-op elsewhere."""
    if not IS_WIN:
        return
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "StudentOrganizer.App")
    except Exception:
        pass


def set_window_icon(root, assets_dir: Path) -> None:
    """Window/taskbar icon: .ico on Windows, .png elsewhere."""
    try:
        if IS_WIN:
            root.iconbitmap(default=str(assets_dir / "app.ico"))
        else:
            import tkinter as tk
            root._icon_image = tk.PhotoImage(file=str(assets_dir / "app.png"))
            root.iconphoto(True, root._icon_image)
    except Exception:
        pass  # a missing icon should never stop the app from opening
