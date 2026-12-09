# Student Organizer: notes for Claude

A Tkinter + SQLite desktop app (standard library only) that a tutor uses to track students:
meetings with AI summaries, messages to parents, SAT practice assignments, planning, and subjects.
It runs on Windows and macOS. See README.md for features and how to run it.

## Rules from the owner

- **Never read real student data.** The app points at a data folder chosen by the user
  (`organizer.db`, `problem_files/`, `backups/`). Do not open, list, query or copy that folder,
  and do not read the app's `settings.json` to find it. Build and test only with made-up data in
  a throwaway folder.
- If the user shares a file that contains student results (for example an assignment sheet with
  score columns), use only its structure. Never copy scores or names into the repo or tests.
- **Test without interrupting the user.** Create the app window hidden (`app.withdraw()` straight
  after `App()`), never `-topmost`, `lift()` or focus grabs. Dialogs opened from a hidden parent
  stay hidden. Ask before any test that needs a window on screen.
- When testing, point the settings folder somewhere temporary so the user's real settings are not
  touched: set `APPDATA` (Windows) or `HOME` (macOS/Linux) before importing the package.
- The owner is a tutor, not a programmer. Explain changes in plain language.

- **The repository is public** (`jamostyn/PublicTutoringSoftware`). Never commit student
  information, tutoring content (uploaded sheets, questions, answers), the name of any company the
  owner works with, or a personal email address. Tests use made-up data. `.gitignore` and
  `test_only_program_files_are_in_the_repository` keep data files out; a local pre-push check on
  the owner's Mac also refuses private words and emails. Commit as the GitHub no-reply address.
- **Whatever is on `main` reaches the owner's computers** through Check for updates. Merge only when
  the tests are green, and write commit subjects the owner can read: the app shows them as "What's new".

## Testing

Run from the project folder (verified 2026-12-07 on macOS, Python 3.14.6: 184 tests pass and 1 is skipped in
about twelve seconds, mostly the Mac launcher tests; no window appears):

```
python3 -m unittest discover -s tests -t .
```

On Windows use `python` instead of `python3`.

GitHub runs the same suite on every pull request and push to main, on Windows and macOS with Python 3.10
and the newest Python (`.github/workflows/tests.yml`). It checks Tk works first, so the window
tests cannot silently skip there.
One test (`tests/test_times.py::RealWindowsZone`) changes the computer's real time zone, so it
runs only on GitHub's Windows machines.

- `tests/__init__.py` points the settings folder at a throwaway folder before anything else is
  imported. Keep it that way; never import `student_organizer` above those lines. It also makes any
  real message box or file picker fail the test instead of appearing (they show even when the main
  window is hidden). A test that expects one must patch `messagebox` / `filedialog` itself.
- Tests in `test_app_hidden.py` share one window and one selected student. A test that opens another
  data folder must put it back (`back_home`), or later tests run with no student selected.
- Every test uses made-up data in a temporary folder and names the mistake it catches.
- `tests/test_app_hidden.py` builds the main window hidden, switches off the start-up prompt
  (`App._startup`), and never calls `update()` or `mainloop()`. It fills in forms by script (`run_forms`)
  with `wait_window` replaced, so they stay hidden too.
- `V5_TABLES` to `V8_TABLES` in `tests/test_upgrades.py` are frozen copies of those versions'
  tables. Do not edit them when the schema changes; they stand in for data folders that already
  exist. Add a new frozen copy instead.

## Docs

- `docs/ARCHITECTURE.md`: each file's job and what it may depend on.
- `docs/DATA_FORMATS.md`: data folder, settings file, tables, stored formats, upload formats.
- `docs/PARAMETERS.md`: every fixed value and why.
- `docs/CHANGE_PROTOCOL.md`: for each kind of change, every place it must touch. Read this
  before changing a table, a form, or a build name.
- `docs/ROADMAP.md`: known bugs and planned work. `docs/WORKLOG.md`: one entry per change.

A change that makes a doc sentence false updates that sentence in the same commit.

## Code conventions

- **Standard library only** at runtime. PyInstaller is the single build-time dependency.
- **All OS differences go in `student_organizer/compat.py`** (fonts via `ui_font()`, `MOD_KEY`,
  `RIGHT_CLICK_EVENTS`, `open_path()`, `config_dir()`, colours). Do not check `sys.platform` or
  hard-code a font family, `Control-` binding or `os.startfile` anywhere else.
- Font sizes are written as they look on Windows (10 = body text); `ui_font()` scales for macOS.
- Any widget given an explicit light background must also get `TEXT_FG`, or macOS dark mode
  shows white text on white.
- New windows are placed with `widgets.center_on(win, parent)` so they open on the monitor the
  app is on.
- **Schema changes:** add columns to `SCHEMA` in `db.py` for new data folders *and* to
  `Database._migrate()` for existing ones, then bump `SCHEMA_VERSION`. Never drop or rewrite
  user data in a migration. The database is backed up automatically each time it opens.
- File paths stored in the database are relative to the data folder and use forward slashes
  (`Database.problem_file_path()` also accepts old backslash paths).
- Shell scripts (`*.sh`, `*.command`) need LF line endings; `.gitattributes` enforces this.

## Status of macOS support

The Mac code paths were written and exercised on Windows by faking `sys.platform = "darwin"`.
On 2026-12-03 the test suite ran on a real Mac (Python 3.14.6, Tk 9.0), which builds the main
window hidden and fills it with made-up data. Nothing has been looked at with the window visible
yet. First things to check there: the app opens with
`python3 run.py`, text sizes look right, Cmd shortcuts and right-click work, dark mode is
readable, and `bash build_mac.sh` produces a working `.app`.
