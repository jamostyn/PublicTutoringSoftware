"""Write update: an email to a student's contacts, in the tutor's template, with the
chosen sessions' AI summaries in one PDF. The window collects the tutor's own words,
the sessions and the contacts; the email text and addresses are shown ready to copy
into Outlook (or any mail program), and the PDF is saved in the student's updates
folder inside the data folder.
"""

from __future__ import annotations

import re
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from . import notes_pdf, sessions
from .compat import FILE_MANAGER, open_path, ui_font
from .contacts import SELF, contact_name, describe_contact, email_line
from .widgets import ScrolledText, center_on

NAME_MARK = "BLANK"           # where the template puts the student's name
UPDATE_MARK = "[UPDATE]"      # where it puts the tutor's update
# Used until the tutor saves their own (File > Update email template).
DEFAULT_TEMPLATE = (f"Hi,\n\nHere is an update on {NAME_MARK}.\n\n{UPDATE_MARK}\n\n"
                    "The notes from our recent sessions are attached.\n\nBest,\n")


# -- the email text -------------------------------------------------------------
def first_name(student) -> str:
    """What the email calls the student: their preferred name, else their first name."""
    return (student["preferred_name"] or "").strip() or (student["name"] or "").split(" ")[0]


def fill(template: str, name: str, update: str) -> str:
    """The template with the name for every BLANK and the update at [UPDATE]. With no
    [UPDATE] in it, the update goes between the template's middle paragraphs."""
    text = re.sub(rf"\b{NAME_MARK}\b", lambda _m: name, template)
    update = update.strip()
    if UPDATE_MARK in text:
        return text.replace(UPDATE_MARK, update)
    paragraphs = re.split(r"\n\s*\n", text.strip("\n"))
    middle = (len(paragraphs) + 1) // 2
    return "\n\n".join([*paragraphs[:middle], update, *paragraphs[middle:]]) + "\n"


def pdf_name(folder, when: datetime) -> str:
    """'2026-12-09 update.pdf', or '... update (2).pdf' if that is taken."""
    base, n = f"{when:%Y-%m-%d} update", 1
    while (folder / (f"{base}.pdf" if n == 1 else f"{base} ({n}).pdf")).exists():
        n += 1
    return f"{base}.pdf" if n == 1 else f"{base} ({n}).pdf"


# -- windows ---------------------------------------------------------------------
class TemplateDialog(tk.Toplevel):
    """Edit the update email template (kept in the data folder)."""

    def __init__(self, parent, db):
        super().__init__(parent)
        self.title("Update email template")
        self.transient(parent)
        self.db = db
        ttk.Label(self, text=f"Write {NAME_MARK} where the student's name goes and "
                             f"{UPDATE_MARK} where your update goes.",
                  wraplength=520).pack(anchor="w", padx=12, pady=(12, 6))
        self.box = ScrolledText(self, height=16, width=70)
        self.box.pack(fill="both", expand=True, padx=12)
        self.box.set(db.get_template() or DEFAULT_TEMPLATE)
        bar = ttk.Frame(self, padding=12)
        bar.pack(anchor="e")
        ttk.Button(bar, text="Save", command=self.save).pack(side="left", padx=4)
        ttk.Button(bar, text="Cancel", command=self.destroy).pack(side="left")
        self.bind("<Escape>", lambda e: self.destroy())
        center_on(self, parent)

    def save(self):
        try:
            self.db.set_template(self.box.get())
        except OSError as exc:
            messagebox.showerror("Update email template", f"Couldn't save the template:\n\n{exc}",
                                 parent=self)
            return
        self.destroy()


class UpdateWindow(tk.Toplevel):
    """Choose sessions and contacts, write the update, then copy the result.
    ``on_done()`` runs after an update is saved (to refresh the main window)."""

    def __init__(self, parent, db, student_id: int, on_done=lambda: None):
        super().__init__(parent)
        self.db, self.sid, self.on_done = db, student_id, on_done
        self.student = db.get_student(student_id)
        self.title(f"Write update — {self.student['name']}")
        self.transient(parent)
        self.body = ttk.Frame(self, padding=12)
        self.body.pack(fill="both", expand=True)
        self._choose()
        self.bind("<Escape>", lambda e: self.destroy())
        center_on(self, parent)

    # -- step 1: choose --------------------------------------------------------
    def _choose(self):
        b = self.body
        all_sessions = self.db.list_meetings(self.sid)
        last = self.db.last_update_at(self.sid)
        new = sessions.since(all_sessions, last)
        ttk.Label(b, text="Sessions to include", font=ui_font(10, "bold")).pack(anchor="w")
        ttk.Label(b, text=(f"Ticked: sessions since the last update ({last})." if last else
                           "No update written yet: every past session is ticked."),
                  foreground="#555555").pack(anchor="w")
        self.session_vars = {}
        listing = self._scroll_list(b, height=170)
        for s in sorted(all_sessions, key=lambda s: s["meeting_at"] or "", reverse=True):
            flags = [w for w in ("new since last update" if s["id"] in new else "",
                                 sessions.status(s).lower()) if w]
            label = notes_pdf.session_label(s) + (f" — {s['title']}" if s["title"] else "")
            var = tk.BooleanVar(value=s["id"] in new)
            ttk.Checkbutton(listing, variable=var, text=label + (
                f"   [{', '.join(flags)}]" if flags else "")).pack(anchor="w")
            self.session_vars[s["id"]] = var
        if not all_sessions:
            ttk.Label(listing, text="No sessions logged yet.").pack(anchor="w")

        ttk.Label(b, text="Send to", font=ui_font(10, "bold")).pack(anchor="w", pady=(10, 0))
        self.contact_vars = []
        for c in self.db.list_contacts(self.sid):
            var = tk.BooleanVar(value=bool(c["email"]) and c["relationship"] != SELF)
            box = ttk.Checkbutton(b, variable=var, text=describe_contact(c, self.student["name"])
                                  + ("" if c["email"] else "  (no email)"))
            if not c["email"]:
                box.state(["disabled"])
            box.pack(anchor="w")
            self.contact_vars.append((c, var))
        if not self.contact_vars:
            ttk.Label(b, text="No contacts yet: add them with Edit student.").pack(anchor="w")

        ttk.Label(b, text="Your update (in your own words)", font=ui_font(10, "bold")).pack(
            anchor="w", pady=(10, 2))
        self.update_box = ScrolledText(b, height=8, width=70)
        self.update_box.pack(fill="both", expand=True)
        self.log_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(b, variable=self.log_var,
                        text="Also log it under Parent messages").pack(anchor="w", pady=(6, 0))
        bar = ttk.Frame(b)
        bar.pack(fill="x", pady=(10, 0))
        ttk.Button(bar, text="Edit template…",
                   command=lambda: TemplateDialog(self, self.db)).pack(side="left")
        ttk.Button(bar, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(bar, text="Write update", command=self.write).pack(side="right", padx=4)

    def _scroll_list(self, master, height):
        """A scrolling area for a long list of tick boxes."""
        outer = ttk.Frame(master)
        outer.pack(fill="x", pady=(4, 0))
        canvas = tk.Canvas(outer, height=height, highlightthickness=0)
        bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=bar.set)
        canvas.pack(side="left", fill="x", expand=True)
        bar.pack(side="right", fill="y")
        return inner

    def chosen_sessions(self):
        ids = {i for i, v in self.session_vars.items() if v.get()}
        return [s for s in self.db.list_meetings(self.sid) if s["id"] in ids]

    def chosen_contacts(self):
        return [c for c, v in self.contact_vars if v.get() and c["email"]]

    # -- step 2: write ---------------------------------------------------------
    def write(self):
        update = self.update_box.get().strip()
        chosen = self.chosen_sessions()
        if not update:
            messagebox.showwarning("Write update", "Write your update first.", parent=self)
            return
        if not chosen:
            messagebox.showwarning("Write update", "Tick at least one session.", parent=self)
            return
        now = datetime.now()
        body = fill(self.db.get_template() or DEFAULT_TEMPLATE, first_name(self.student), update)
        to = email_line(self.chosen_contacts())
        try:
            folder = self.db.updates_folder(self.student["name"])
            path = folder / pdf_name(folder, now)
            notes_pdf.build(self.student["name"], chosen, now).save(path)
        except OSError as exc:
            messagebox.showerror("Write update", f"Couldn't save the notes PDF:\n\n{exc}",
                                 parent=self)
            return
        self.db.add_update(self.sid, body, to, [s["id"] for s in chosen], self.db.relative(path))
        if self.log_var.get():
            names = ", ".join(contact_name(c, self.student["name"]) or c["email"]
                              for c in self.chosen_contacts())
            self.db.add_message(self.sid, sent_at=now.strftime("%Y-%m-%d %H:%M"),
                                recipient=names, channel="Email", subject="Update",
                                body=body)
        self.pdf_path = path
        self.on_done()
        for w in self.body.winfo_children():
            w.destroy()
        self._result(to, body, path)

    # -- step 3: copy ----------------------------------------------------------
    def _result(self, to: str, body: str, path):
        b = self.body
        ttk.Label(b, text="To", font=ui_font(10, "bold")).pack(anchor="w")
        row = ttk.Frame(b)
        row.pack(fill="x")
        self.to_var = tk.StringVar(value=to)
        entry = ttk.Entry(row, textvariable=self.to_var, width=70)
        entry.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Copy", command=lambda: self.copy(self.to_var.get())).pack(
            side="left", padx=(4, 0))
        if not to:
            ttk.Label(b, text="No addresses: no contact with an email was ticked.",
                      foreground="#b00020").pack(anchor="w")

        ttk.Label(b, text="Email", font=ui_font(10, "bold")).pack(anchor="w", pady=(10, 2))
        self.email_box = ScrolledText(b, height=14, width=70)
        self.email_box.pack(fill="both", expand=True)
        self.email_box.set(body)
        ttk.Button(b, text="Copy email", command=lambda: self.copy(self.email_box.get())).pack(
            anchor="w", pady=(4, 0))

        ttk.Label(b, text="Notes PDF (attach it)", font=ui_font(10, "bold")).pack(
            anchor="w", pady=(10, 2))
        ttk.Label(b, text=str(path), wraplength=520).pack(anchor="w")
        bar = ttk.Frame(b)
        bar.pack(fill="x", pady=(6, 0))
        ttk.Button(bar, text="Open PDF", command=lambda: open_path(path)).pack(side="left")
        ttk.Button(bar, text=f"Show in {FILE_MANAGER}",
                   command=lambda: open_path(path.parent)).pack(side="left", padx=4)
        ttk.Button(bar, text="Done", command=self.destroy).pack(side="right")

    def copy(self, text: str):
        self.clipboard_clear()
        self.clipboard_append(text)
