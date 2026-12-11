"""Updating a development copy: a program folder made with ``git clone``.

Updates are whatever is on the main branch on GitHub. Only a plain move forward to it
is ever made, so work in progress in this folder is never overwritten. Packaged apps
update from published releases instead (``release_update.py``); ``current()`` picks which.
Both offer the same functions: check(), apply(), start_again(), describe().
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from .compat import IS_FROZEN, NO_CONSOLE

ROOT = Path(__file__).resolve().parent.parent
BRANCH = "main"
NEWEST = f"origin/{BRANCH}"
TIMEOUT_S = 60  # a small download on a slow connection; after that, say so


class UpdateError(Exception):
    """Updating isn't possible; the message says why and what to do."""


def is_dev_copy(root: Path = ROOT) -> bool:
    return (root / ".git").exists()


def _run(command: list[str], root: Path) -> subprocess.CompletedProcess:
    # Never wait for a typed password: nobody would see the question.
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
    return subprocess.run(command, cwd=root, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=TIMEOUT_S, **NO_CONSOLE)


def _git(root: Path, problem: str, *args: str) -> str:
    """Run git and return what it prints. ``problem``: what to tell the user if it fails."""
    try:
        done = _run(["git", *args], root)
    except FileNotFoundError:
        raise UpdateError("Git isn't installed on this computer. "
                          "The README says how to set it up.") from None
    except subprocess.TimeoutExpired:
        raise UpdateError(f"{problem}\n\nIt took too long.") from None
    if done.returncode:
        raise UpdateError(f"{problem}\n\nGit said: {done.stderr.strip()[-400:]}")
    return done.stdout.strip()


def describe_copy(root: Path = ROOT) -> str:
    """'Development copy a1b2c3d, 2026-12-07': for comparing two computers."""
    try:
        return "Development copy " + _git(root, "", "log", "-1", "--format=%h, %cs")
    except UpdateError:
        return "Development copy"


def check(root: Path = ROOT) -> list[str]:
    """Ask GitHub for updates. -> what's new, one line each, newest first ([] = none)."""
    unreadable = "Couldn't read this program folder."
    branch = _git(root, unreadable, "rev-parse", "--abbrev-ref", "HEAD")
    if branch != BRANCH:
        raise UpdateError(f"This folder is being worked on (it is on '{branch}', not "
                          f"'{BRANCH}'), so it can't update itself.")
    _git(root, "Couldn't get updates from GitHub. Check the internet connection, and that "
         "this computer is signed in to GitHub.", "fetch", "--quiet", "origin", BRANCH)
    if _git(root, unreadable, "rev-list", "--count", f"HEAD..{NEWEST}") == "0":
        return []
    if _git(root, unreadable, "rev-list", "--count", f"{NEWEST}..HEAD") != "0":
        raise UpdateError("This folder has changes of its own that aren't on GitHub, so it "
                          "can't update itself.")
    news = _git(root, unreadable, "log", "--no-merges", "--format=%s", f"HEAD..{NEWEST}")
    return news.splitlines() or ["Small changes"]


def apply(root: Path = ROOT) -> None:
    """Switch the program files to what check() found. If the new version can't start on
    this computer, go back to the old one."""
    old = _git(root, "Couldn't read this program folder.", "rev-parse", "HEAD")
    _git(root, "Couldn't apply the update. Nothing was changed.", "merge", "--ff-only",
         "--quiet", NEWEST)
    try:
        # -B: leave no compiled files behind, in case the old version is put back.
        trial = _run([sys.executable, "-B", "-c", "import student_organizer.app"], root)
        error = trial.stderr.strip()[-400:] if trial.returncode else None
    except (OSError, subprocess.TimeoutExpired) as exc:
        error = str(exc)
    if error is not None:
        _git(root, "The update doesn't work, and going back to the old version failed.",
             "reset", "--quiet", "--keep", old)
        raise UpdateError("The new version can't start on this computer, so the old one was "
                          f"put back.\n\n{error}")


def start_again(root: Path = ROOT) -> subprocess.Popen:
    """Start a second copy of the app, which outlives this one."""
    return subprocess.Popen([sys.executable, str(root / "run.py")], cwd=root,
                            stdin=subprocess.DEVNULL, start_new_session=True, **NO_CONSOLE)


describe = describe_copy


def current():
    """The updater that fits this copy of the program, or None (running from source with no
    ``.git``, which has nothing to follow)."""
    if is_dev_copy():
        return sys.modules[__name__]
    if IS_FROZEN:
        from . import release_update
        return release_update
    return None
