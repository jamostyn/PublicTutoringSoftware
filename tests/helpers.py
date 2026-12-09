"""Shared test helpers. Everything here uses made-up data in throwaway folders."""

from __future__ import annotations

import contextlib
import ctypes
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TempFolderCase(unittest.TestCase):
    """Gives each test its own empty folder at ``self.tmp``."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="so-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def open_db(self, folder: Path | None = None):
        from student_organizer.db import Database
        db = Database(folder or self.tmp / "data")
        self.addCleanup(db.close)
        return db


# Made-up computer locations, in the one spelling Windows and Macs both understand.
NEW_YORK, LOS_ANGELES, INDIA = "EST5EDT", "PST8PDT", "IST-5:30"


@contextlib.contextmanager
def computer_in(zone: str):
    """Pretend this computer's time zone is ``zone`` (affects this test run only)."""
    from student_organizer.compat import refresh_timezone
    before = os.environ.get("TZ")
    os.environ["TZ"] = zone
    refresh_timezone()
    if sys.platform == "win32":
        # Windows keeps the size of the summer shift from the computer's real zone, which
        # is 0 on a computer set to UTC (GitHub's). A faked zone needs the usual hour.
        shift = ctypes.cdll.ucrtbase.__getattr__("__dstbias")
        shift.restype = ctypes.POINTER(ctypes.c_long)
        shift()[0] = -3600
    try:
        yield
    finally:
        if before is None:
            del os.environ["TZ"]
        else:
            os.environ["TZ"] = before
        refresh_timezone()


def table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def all_tables(conn: sqlite3.Connection) -> set[str]:
    return {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")}


def write_outline(path: Path) -> Path:
    """A made-up SAT outline sheet with a score column that must never be imported."""
    path.write_text(
        "MATH,Score\n"
        "Linear Equations,\n"
        "Easy 1,91\n"
        "Medium 1,82\n"
        "Hard 1,\n"
        "READING,\n"
        "Main Idea,\n"
        "Easy 1,73\n"
        "Easy 2,\n",
        encoding="utf-8")
    return path
