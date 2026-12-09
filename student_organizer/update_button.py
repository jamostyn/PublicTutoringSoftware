"""The 'Check for updates' button of a development copy (the work is in updates.py)."""

from __future__ import annotations

import queue
import threading
from tkinter import messagebox, ttk

from . import updates

CHECK, RESTART = "Check for updates", "Restart and update"
POLL_MS = 200   # how often to look whether the background work is done; feels immediate
MAX_LINES = 10  # what's new: more would not fit in a message box


class UpdateButton(ttk.Button):
    """``restart``: called once the new files are in place."""

    def __init__(self, master, restart):
        super().__init__(master, text=CHECK, command=self.clicked)
        self._restart = restart
        self._news: list[str] = []

    def clicked(self) -> None:
        if self._news:
            self._offer()
        elif not self.instate(["disabled"]):  # the Help menu can ask while it's busy
            self._in_background("Checking…", updates.check, self._checked)

    def _checked(self, news: list[str]) -> None:
        self._news = news
        if news:
            self.configure(text=RESTART)
            self._offer()
        else:
            messagebox.showinfo(CHECK, "You have the newest version.", parent=self)

    def _offer(self) -> None:
        if self.instate(["disabled"]):
            return
        lines = [f"•  {line}" for line in self._news[:MAX_LINES]]
        if len(self._news) > MAX_LINES:
            lines.append(f"…and {len(self._news) - MAX_LINES} more")
        if messagebox.askyesno("Update found", "What's new:\n\n" + "\n".join(lines)
                               + "\n\nRestart now and apply the update?", parent=self):
            self._in_background("Updating…", updates.apply, lambda _: self._restart())

    def _in_background(self, label: str, work, done) -> None:
        """Run work() without freezing the window, then done(its result)."""
        self.configure(text=label, state="disabled")
        outcome: queue.Queue = queue.Queue()

        def job():
            try:
                outcome.put((work(), None))
            except Exception as exc:  # shown to the user below
                outcome.put((None, exc))

        def look():
            # A form opened meanwhile holds the grab: a restart would lose what's typed in it.
            if outcome.empty() or self.tk.call("grab", "current"):
                self.after(POLL_MS, look)
                return
            result, error = outcome.get()
            self._news = []  # after a failed update, look again: it may have been fixed since
            self.configure(text=CHECK, state="normal")
            if error:
                messagebox.showwarning(CHECK, str(error), parent=self)
            else:
                done(result)

        threading.Thread(target=job, daemon=True).start()
        self.after(POLL_MS, look)
