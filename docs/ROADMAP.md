# Roadmap

Planned, promised or half-built work. Entries are removed in the same commit
that builds them.

## Table CSV loses the Topic column when there is a Section column
Status: idea (bug found during onboarding)
Origin: 2026-12-03 — found by running a made-up sheet through the importer.
Decided so far: nothing. `importers._ALIASES` maps the header `Section` to the
topic field, and the first header to claim a field wins, so a sheet with both
`Section` and `Topic` columns stores the section as the topic and drops the
real topic. The section field stays empty.
Blocked on: owner deciding whether table sheets should fill `section`.
Will touch: `importers.py` (`_ALIASES`, `parse_csv`), `tests/test_importers.py`,
`docs/DATA_FORMATS.md`.

## Deleting a logged completion puts its plan item back in Up next
Status: decided, waiting on a choice
Origin: 2026-12-03 — seen when probing; caused by
`plan_items.done_attempt_id ... ON DELETE SET NULL`.
Decided so far: nothing. It may be a useful undo, or a surprise.
Blocked on: owner saying which they want.
Will touch: `db.py` (table rule or `delete_attempt`), `tests/test_db.py`,
`docs/DATA_FORMATS.md`. Changing the table rule is a schema change.

## Editing an old-style attempt erases its right/wrong mark
Status: idea (bug found during onboarding, by reading; not reproduced in a window)
Origin: 2026-12-03 — `practice.CompletionDialog._ok` always returns
`"correct": None`, and `update_attempt` writes it.
Decided so far: nothing. Only affects attempts logged before question counts
existed.
Blocked on: whether any such rows exist in real data (not checked: real data
is off limits).
Will touch: `practice.py`, a test in `tests/test_practice_logic.py` or a
hidden-dialog test.

## Check the app on a real Mac with the window visible
Status: committed (promised in `CLAUDE.md`)
Origin: the first version — Mac code was written on Windows.
Decided so far: checked hidden on 2026-12-03 (macOS, Python 3.14.6, Tk 9.0):
the main window builds and fills in. Still to look at: text sizes, Cmd
shortcuts, right-click and Control-click, dark mode, dialogs, and
`bash build_mac.sh` producing a working app. The `.command` launcher was
confirmed by the owner on 2026-12-07 (its Terminal window closes itself).
Blocked on: the owner's screen for a few minutes, and an OK to let
`build_mac.sh` download PyInstaller.
Will touch: `CLAUDE.md` ("Status of macOS support"), possibly `compat.py`.

## Windows side not covered by the tests
Status: idea
Origin: 2026-12-03 — GitHub now runs the suite on Windows (`.github/workflows/tests.yml`), but
the `.ps1` scripts, the `.pyw` launcher, the exe build and a visible window on Windows are
still unchecked.
Decided so far: nothing.

## Real parsers for PDF / Word / Excel problem files
Status: idea (promised in `README.md`, "Practice-problem files (scaffold)")
Origin: original commit — "Once the real problem-file format is settled, add
a parser".
Decided so far: such files are uploaded and kept; problems are added by hand.
Blocked on: the real file format. Note the standard-library-only rule: PDF
and Word parsing would need an outside package or a different approach.
Will touch: see "Add a problem-file format" in `CHANGE_PROTOCOL.md`.

## Student notes, organised a different way
Status: decided, waiting on a choice
Origin: 2026-12-07 — owner: "there will be lots of notes organized in a
different way".
Decided so far: the single Notes box is gone from the student form. Notes
already typed stay in `students.notes` and show read-only on the Overview tab
as "Earlier notes" until the new system can take them over.
Blocked on: owner saying how notes should be organised.
Will touch: `db.py` (new table and upgrade), `app.py`, tests, docs.

## Packaged releases for other people
Status: idea
Origin: 2026-12-07 — owner: releases would be "full packages releases if going to other people".
Decided so far: packaged apps are replaced whole and have no update button. The owner's own
computers use development copies.
Blocked on: the owner wanting to give the app to someone.
Will touch: `build_mac.sh`, `build_exe.ps1`, the version number, `docs/CHANGE_PROTOCOL.md`.

## Small clean-ups
Status: idea
Origin: 2026-12-03 onboarding.
Decided so far: unused `_parse_num` / `_fmt_num` in `practice.py`; unused
attempt columns `score`, `time_spent_min`, `student_answer`; "Segoe UI"
named in `app._style` instead of `compat.py`; three read-only SQL statements
outside `db.py`; the 80% line written four times.
Will touch: those files; no behaviour change intended.

## Notes PDF: letters beyond Western European
Status: idea
Origin: 2026-12-09 — Write update's PDF uses the fonts every PDF reader has built in, which hold
only Western European letters.
Decided so far: common symbols are swapped for close stand-ins (`pdf._SWAPS`, e.g. ≥ → >=);
anything else (Greek beyond a few letters, Chinese, emoji, most maths signs) shows as '?'.
Blocked on: whether real summaries hit this. The fix is embedding a system font (Arial is on both
Windows and Mac), which means reading TrueType files with the standard library.
Will touch: `pdf.py`, `tests/test_updates_to_contacts.py`.
