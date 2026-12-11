"""``--self-test``: a headless check that a built app is whole. No window is opened.

Used by the release workflow on every build and by the updater before and after it swaps in a
new version (``release_install.self_test``). Exit code 0 = passed. With a file name, the
result is also written there (a windowed Windows program has no console to print to).
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from . import __version__
from .compat import resource_path


def checks() -> list[str]:
    """Run every check. -> what is wrong (empty when all pass)."""
    problems: list[str] = []

    def attempt(name, work):
        try:
            work()
        except Exception as exc:  # any failure is a finding, not a crash
            problems.append(f"{name}: {type(exc).__name__}: {exc}")

    def window_code():
        import tkinter  # noqa: F401  (the toolkit is bundled; a window is not created)
        from . import app, release_install, release_update  # noqa: F401

    def database():
        from .db import Database
        with tempfile.TemporaryDirectory(prefix="so-selftest-") as folder:
            db = Database(Path(folder) / "data")
            db.add_student(name="Self-test")
            if len(db.list_students(include_inactive=True)) != 1:
                raise RuntimeError("a new student was not stored")
            db.close()

    def assets():
        for name in ("app.png", "app.ico"):
            if not (resource_path("assets") / name).is_file():
                raise FileNotFoundError(name)

    def secure_connections():
        import ssl
        ssl.create_default_context()

    attempt("program code", window_code)
    attempt("database", database)
    attempt("bundled files", assets)
    attempt("secure connections", secure_connections)
    return problems


def run(argv: list[str] | None = None) -> int:
    problems = checks()
    text = (f"self-test OK, version {__version__}" if not problems
            else "self-test FAILED\n" + "\n".join(problems))
    if argv:
        try:
            Path(argv[0]).write_text(text + "\n", encoding="utf-8")
        except OSError:
            pass
    stream = sys.stdout if not problems else sys.stderr
    if stream:   # None in a windowed Windows build
        print(text, file=stream)
    return 1 if problems else 0
