# Worklog

One entry per finished change, newest at the bottom.

## 2026-12-03 — Onboarded   [commit: the one that adds this file]
What: Added a test suite and project docs to the existing app. No app code
was changed.
Touched: `tests/` (8 files, 105 tests), `docs/ARCHITECTURE.md`,
`docs/DATA_FORMATS.md`, `docs/PARAMETERS.md`, `docs/CHANGE_PROTOCOL.md`,
`docs/ROADMAP.md`, `docs/WORKLOG.md`, `CLAUDE.md` (testing section, Mac
status), `README.md` (project layout).
New agreements: none created. Existing ones now guarded:
- form field lists vs database field lists → `tests/test_agreements.py::FieldLists`, `tests/test_app_hidden.py`
- `SCHEMA` vs `_migrate()` vs `SCHEMA_VERSION` → `tests/test_upgrades.py`
- "Session"/"Homework" spellings → `tests/test_agreements.py::HomeworkAndSession`
- the 80% line (two code copies) → `tests/test_app_hidden.py::test_eighty_percent_is_good_and_below_is_needs_work`
- tab order vs `tabs.select(n)` → `tests/test_app_hidden.py::test_tab_order`
- build script names, icons, start file → `tests/test_agreements.py::LaunchersAndBuilds`
- OS checks only in `compat.py`; standard library only; student data git-ignored → `tests/test_agreements.py::ProjectRules`
Proof: 30 realistic bugs planted one at a time; 29 made the tests fail. The
miss (storing a problem-file path with the system's own slashes) cannot fail
on a Mac, where both spellings are the same; it would need a Windows run.
Left for the sweep: everything under "Small clean-ups" and the four bugs in
`docs/ROADMAP.md`; `app.py` is 1,103 lines; SQL score rule (`db.py`) and
Python score rule (`practice.score_of`) are two copies with no test tying
them together directly.

## 2026-12-03 — Run the tests on GitHub   [commit: the one that adds tests.yml]
What: GitHub now runs the test suite on Windows and macOS, with Python 3.10 and the newest
Python, on every pull request and every push to main. Modelled on the EyeTracking repo's workflow, tests only.
Touched: `.github/workflows/tests.yml`, `CLAUDE.md`, `docs/ROADMAP.md`, `docs/ARCHITECTURE.md`.
New agreements: the workflow's test command must match the one in `CLAUDE.md`; not guarded by a
test.
Left for the sweep: none.

## 2026-12-07 — Simpler student form with associated contacts   [commit: the one that adds contacts.py]
What: The starting subject list changed (since removed, 2026-12-09). The student form
lost School, the three parent boxes and Notes, and gained an optional preferred name and a list of
associated contacts, each with a relationship (or the student themself). Existing parent details
are converted to contacts; no stored data is deleted except old starting subjects nobody takes.
Touched: `contacts.py` (new), `db.py` (version 6), `app.py`, `practice.py`, `widgets.py` (new
"records" form box; forms take the keyboard/mouse hold back after an inner window closes),
`tests/`, `README.md`, `CLAUDE.md`, all of `docs/`.
New agreements:
- contact form vs `Database.CONTACT_FIELDS`, and `db.PARENT` vs `contacts.RELATIONSHIPS` → `tests/test_agreements.py::FieldLists`
- problem-set subjects now read the subject list (a duplicate list removed) → same class
- version 6 tables frozen → `tests/test_upgrades.py`
Proof: 21 planted bugs, 21 caught.
Left for the sweep: the tab, menu and statistics still say "Parent messages" although a contact
can be the student; unused legacy columns in `students`; `db.py` is about 690 lines.

## 2026-12-07 — Mac launcher closes its own Terminal window   [commit: the one that adds test_mac_launcher.py]
What: Double-clicking `Student Organizer.command` now starts the app on its own and closes the
Terminal window it opened. If the app crashes on start, the window stays and shows the error.
Touched: `Student Organizer.command`, `tests/test_mac_launcher.py` (new), `README.md`, `CLAUDE.md`,
`docs/ARCHITECTURE.md`.
New agreements: none.
Proof: 5 planted bugs, 5 caught. Terminal itself is replaced by a stand-in in the tests, so the
real window closing was checked by the owner on 2026-12-07: it closes.
Left for the sweep: the launcher tests take about 8 seconds (they wait for real start and close
delays).

## 2026-12-07 — Calendar for meeting dates   [commit: the one that adds datepicker.py]
What: A meeting's date is chosen from a pop-up calendar and its time is typed. A time that can't be
read, is blank, or lacks AM/PM can't be saved, and the typed text is never changed.
Touched: `datepicker.py` (new), `db.py` (`normalize_time`, `format_time`), `widgets.py` (a "custom"
form box), `app.py`, `tests/test_datepicker.py` (new), `tests/test_app_hidden.py`, docs.
New agreements: `format_time` must produce what `normalize_time` accepts →
`tests/test_datepicker.py::TypedTime`.
Proof: 12 planted bugs, 12 caught.
Left for the sweep: two ways of entering a date now exist (see "Calendar for the other dates" in
`ROADMAP.md`).

## 2026-12-07 — Fix a test that hung on GitHub   [commit: the one that adds this entry]
What: On Mac with Python 3.10, opening a form in a test set off the app's start-up prompt, which
waited for a click. Tests now switch that prompt off, and any hung test stops after 2 minutes and
prints where. No app code changed.
Touched: `tests/__init__.py`, `tests/test_app_hidden.py`, `CLAUDE.md`.
New agreements: none.
Left for the sweep: none.

## 2026-12-07 — Calendar for every date   [commit: the one that adds this entry]
What: Parent messages and Log completion now use the same calendar and typed time as meetings, with
the same checks. The old typed-date reader is gone.
Touched: `app.py`, `practice.py`, `db.py` (`normalize_datetime` now takes a calendar date plus a
typed time), `datepicker.py`, `tests/`, `README.md`, `docs/`.
New agreements: none.
Proof: 6 planted bugs, 6 caught.
Left for the sweep: none.

## 2026-12-07 — AM/PM choice and time zones   [commit: the one that adds times.py]
What: Times have an AM/PM choice. Times on screen follow the computer's time zone, checked every
minute. Students can have a time zone, shown as their time now and beside each meeting.
Touched: `times.py` (new; time code moved out of `db.py`), `db.py` (version 7), `datepicker.py`,
`app.py`, `practice.py`, `compat.py`, `assets/timezones/` and `tools/update_timezones.py` (new),
`tests/`, `README.md`, `CLAUDE.md`, `docs/`.
New agreements:
- `db.TIMES` vs `utc_offset` columns; `times.ZONES` vs `assets/timezones/` → `tests/test_agreements.py::TimeZones`
- version 7 tables frozen → `tests/test_upgrades.py`
Proof: 33 planted bugs; 30 caught at first, the other 3 after two tests were added.
Left for the sweep: a time inside the repeated hour when clocks go back is read as the first of
the two; old entries saved at midnight show on the day before when viewed further west; lists show
24-hour times while forms use AM/PM; noticing a zone change while open is untried on real Windows.

## 2026-12-07 — Time zone tests on Windows   [commit: the one that adds this entry, and the one before]
What: Three time zone tests were an hour out in summer on GitHub's Windows machines. The likely cause
is the way the tests fake a zone on a computer set to UTC, so the fake now sets the summer hour.
A new test changes the real Windows zone (GitHub only) to check the app itself. No app code changed.
Touched: `tests/helpers.py`, `tests/test_times.py`, `CLAUDE.md`.
New agreements: none.
Left for the sweep: the result on Windows is in the pull request's checks, not known when written.

## 2026-12-07 — Development copies update themselves   [commit: the one that adds updates.py]
What: A program folder cloned from GitHub has a Check for updates button that lists what's new on
`main`, then restarts into it. A version that can't start is undone. The app now refuses data last
used by a newer version, since two computers may be updated at different times.
Touched: `updates.py`, `update_button.py`, `tests/test_updates.py` (new), `app.py`, `db.py`,
`compat.py`, `tests/`, `README.md`, `CLAUDE.md`, `docs/`.
New agreements: `updates.start_again` uses `run.py`; not guarded by a test against the real file.
Proof: 23 planted bugs, 23 caught. Checking and applying were also run against the real GitHub repo
in a throwaway clone.
Left for the sweep: the real restart (old window closes, new one opens) has not been seen on either
system; Windows also not tried with a real GitHub sign-in. `app.py` is about 1,180 lines.

## 2026-12-07 — Update button visible in small windows   [commit: the one that adds this entry]
What: The bottom bar (data folder, time zone, Check for updates) was pushed out of sight when the
window was shorter than its contents. It now keeps its place and the main area shrinks instead.
Touched: `app.py`, `tests/test_app_hidden.py`, `CLAUDE.md` (test count).
New agreements: none.
Proof: measured in a hidden window at 900×560, before and after; 2 planted bugs, 2 caught.
Left for the sweep: the tabs' own lower parts may still be cut off in a small window.

## 2026-12-09 — Settings window, and a warning when data is open on another computer   [commit: the one that adds in_use.py]
What: A Settings window (File → Settings…, and Settings… / Cmd+, in the Mac app menu) shows and
changes the data folder. While the app has a data folder open it leaves `in-use.json` there; another
computer opening the same synced folder is warned and asked first. If the other computer opens it
anyway, the first one says so once.
Also: tests no longer able to show a real message box. The new tests briefly did (a "Select a
student first" box bounced in the Dock) because opening another data folder cleared the selected
student for every later test.
Touched: `in_use.py`, `settings_dialog.py`, `tests/test_in_use.py` (new), `app.py`, `tests/__init__.py`,
`tests/test_app_hidden.py`, `README.md`, `CLAUDE.md`, `docs/`.
New agreements: none.
Proof: 16 planted bugs, 16 caught.
Left for the sweep: the warning relies on the sync service delivering the note in time; computers
are told apart by network name, so two with the same name would not warn each other.

## 2026-12-09 — Student tags   [commit: the one that adds the tags table]
What: an editable tag list (starts with "Before Software"), ticked on the student form, shown on
the Overview and header, with a tag filter under the search bar and Student → Edit tag list….
Schema version 8 adds `tags` and `student_tags`; upgraded folders get the starting tag once.
Subjects and tags now share one set of database methods (`db.LISTS`, `*_name(kind, …)`) and one
list window (`subjects.py` renamed `name_lists.py`), instead of a copy for each.
Touched: `db.py`, `app.py`, `name_lists.py`, `tests/test_db.py`, `tests/test_upgrades.py` (V8_TABLES),
`tests/test_app_hidden.py`, `README.md`, `CLAUDE.md`, `docs/`.
New agreements: none.
Proof: 17 planted bugs, 17 caught (3 missed at first; tests tightened).
Left for the sweep: no way to tag many students at once; the subject_* methods are now thin
wrappers kept so other code reads naturally.

## 2026-12-09 — Default start time for new meetings   [commit: the one that adds config.MEETING_TIME]
What: a new meeting starts at today's date and a chosen time (5:00 PM unless changed) instead of
the current minute. Settings has a "Start time" box with AM/PM; it is checked and saved on closing.
Touched: `config.py`, `times.py` (`today_at`), `settings_dialog.py`, `app.py`, `tests/test_config.py`,
`tests/test_app_hidden.py`, `README.md`, `CLAUDE.md`, `docs/`.
New agreements: none.
Proof: 9 planted bugs, 9 caught (2 missed at first; tests tightened).
Left for the sweep: the time is per computer (settings.json), not shared through the data folder.

## 2026-12-09 — App renamed "Student Organizer"   [commit: the one that renames APP_TITLE]
What: the company name is gone from every file: window title, README, shortcuts, the Mac bundle
ID (`local.studentorganizer.app`) and the Windows taskbar ID (`StudentOrganizer.App`). The
shortcut script removes shortcuts made under the old name. The settings folder name is
unchanged, so nothing has to move. Before the repository goes public, CLAUDE.md now says never to
commit student information, tutoring content or company names.
Touched: `app.py`, `compat.py`, `__init__.py`, `in_use.py` (example names), `README.md`,
`CLAUDE.md`, `build_mac.sh`, `install_shortcuts.ps1`.
New agreements: none.
Proof: the suite still passes; there is no test that the old name is gone, since one would have to
contain it.
Left for the sweep: none. The public repository starts from a clean copy (next entry).

## 2026-12-09 — Public repository   [commit: the first one in jamostyn/PublicTutoringSoftware]
What: the code moved to a new public repository, starting from one clean commit, so no earlier
version, commit message or email address comes with it. Entries above this one describe work done
before the move. `.gitignore` now also keeps out uploaded sheets and documents (CSV, Excel, PDF,
Word), `settings.json` and `in-use.json`; a test fails if any file other than program files is
tracked. On the owner's computer a local check (not in the repository) refuses to push old history,
a private email address, or listed private words.
Touched: `.gitignore`, `tests/test_agreements.py`, `README.md` (clone address), `CLAUDE.md`,
`docs/ROADMAP.md`.
New agreements: allowed file types in the repository → `tests/test_agreements.py::ProjectRules`.
Left for the sweep: none.

## 2026-12-09 — No built-in subjects   [commit: the one that removes DEFAULT_SUBJECTS]
What: a new data folder starts with an empty subject list; the tutor adds their own. The
upgrade step that swapped old built-in subjects for newer ones is gone, so an upgrade never
touches the subject list. Test names, the README and docs no longer name real subjects or tests;
tests use "Subject A", "Made-up Set" and the like. Existing data folders keep their subjects.
Touched: `db.py`, `importers.py` (docstring), `tests/`, `README.md`, `CLAUDE.md`, `docs/`.
New agreements: none.
Proof: 2 planted bugs (a subject added to new folders; an upgrade clearing the list), 2 caught.
Left for the sweep: a folder from before version 6 keeps the old built-in subjects nobody takes
(the owner's folders are past that).

## 2026-12-09 — Formatted text   [commit: the one that adds richtext.py]
What: the AI summary, meeting notes and message boxes keep formatting. Pasting (the Paste button,
Cmd/Ctrl+V) reads the formatted copy from the clipboard (HTML; on a Mac also RTF, turned into HTML
by macOS) and keeps font, size, bold, italic, underline, colour, lists, and space between
paragraphs; spacing is read the way a browser shows it. A button row adds B, I, U, A+, A−, • List
and Plain; Cmd/Ctrl+B, I, U work too. Typed text takes the format around it. The meeting, message
and Overview previews show the formatting. Copying out of the app gives plain text. Schema version
9 adds `ai_summary_rich`, `notes_rich`, `body_rich`; the plain text stays where it was, so lists,
other copies of the app and anything reading the plain column are unaffected.
Touched: `richtext.py`, `rich_box.py` (new), `compat.py` (clipboard readers), `widgets.py`,
`db.py`, `app.py`, tests (`test_richtext.py`, `test_rich_box.py`, `test_upgrades.py`,
`test_app_hidden.py`, `test_agreements.py`), `README.md`, `CLAUDE.md`, `docs/`.
New agreements: what a form gives back vs what the database saves now includes `_rich` keys →
`widgets.form_keys`, used by `tests/test_agreements.py::FieldLists`; plain column vs its formatting →
`richtext.load` (formatting ignored if they differ), tested in `tests/test_richtext.py`.
Proof: 14 planted bugs, 14 caught.
Left for the sweep: the Windows clipboard reader is only tried on GitHub's Windows machines (a test
there puts HTML on the clipboard); never looked at on screen. Problem prompts stay plain.
`app.py`'s preview code builds runs by hand in two places.

## 2026-12-09 — Meetings are called sessions   [commit: the one that renames the Meetings tab]
What: everywhere the app shows the word, a meeting is now a "session" (tab, buttons, menu, form
titles, Overview, Settings, the delete question), matching "Next session" and "In session" which
already meant the same thing. Only wording changed: the table, columns, settings key and code
names keep "meeting", so no data or upgrade is involved.
Touched: `app.py`, `settings_dialog.py`, `__init__.py`, `tests/test_app_hidden.py`, `README.md`,
`docs/`.
New agreements: none. Tab names → `tests/test_app_hidden.py::test_tab_order` (existing).
Left for the sweep: code names (`MEETING_FIELDS`, `_add_meeting`, `meeting_preview`) still say
meeting; renaming them would touch many lines for no visible gain.

## 2026-12-09 — Fix: app closed when saving after a paste   [commit: the one that makes the text box's stand-in a Tcl procedure]
What: clicking Save after pasting formatted text closed the app. The formatted box put a Python
function in place of the text box's own command; Tk's built-in handling sends it commands meant to
fail quietly (asking for a selection when there is none), and Python kept those failures and raised
them from the event loop, ending the app. The stand-in is now a Tcl procedure; Python is only asked
which format typed text gets, and that call never fails. Found from the Mac launcher's log.
Touched: `rich_box.py`, `tests/test_rich_box.py`, `docs/WORKLOG.md`.
New agreements: none.
Proof: the new test fails with the old box (TclError from the event loop) and passes now.
Left for the sweep: the hidden-window tests never run the event loop, which is how this got
through; only this one test does.

## 2026-12-09 — Session flags and Write update   [commit: the one that adds email_update.py]
What: the Sessions tab has a Status column: *Upcoming* for a session that hasn't started, *Needs
AI summary* once it ended (start + length, 60 minutes if none) over two hours ago with no AI
summary. New **Write update** (Sessions tab, Student menu): tick sessions (those after the last
update start ticked; upcoming ones never), tick contacts (those with an email, except the student,
start ticked), write the update; it fills the tutor's template (`BLANK` = preferred or first name,
`[UPDATE]` = the update; replaced by named templates with slots, next entry), shows the addresses
on one `; `-separated line and the email, each with Copy, saves a PDF of the sessions' AI summaries
(contents page with page numbers and links, bookmarks, one shaded heading per session, the
summary's formatting kept) to `updates/<student>/`, records the update (schema version 10, table
`updates`), and logs it under Parent messages unless unticked. The template lives in the data
folder (see next entry), so it never enters the
public repository; `.gitignore` blocks it and `updates/`.
Touched: `sessions.py`, `pdf.py`, `notes_pdf.py`, `email_update.py` (new), `contacts.py`
(`email_line`), `db.py`, `app.py`, `.gitignore`, tests (`test_updates_to_contacts.py`,
`test_app_hidden.py`, `test_upgrades.py`, `test_agreements.py`), `README.md`, `CLAUDE.md`, `docs/`.
New agreements: data-folder file names vs `.gitignore` → `tests/test_agreements.py::ProjectRules`
(reads `db.UPDATES_DIR`, `db.TEMPLATES_FILENAME`).
Proof: 22 planted bugs, 22 caught. The PDF was also opened with macOS's own PDF reader (a test
does this on Macs) and looked at as images.
Left for the sweep: the PDF uses the built-in fonts, so characters outside Western European
letters become a stand-in or '?' (a ROADMAP item). "My notes" are left out of the PDF on purpose
(they are the tutor's private notes). The Status column updates when the tab reloads, not on the
minute. The window itself has not been seen on screen.

## 2026-12-09 — Several update templates with slots   [commit: the one that adds email_templates.py]
What: replaces the single template (never released) with any number of named templates, kept in
the data folder as `update_templates.json`. Templates use slots in square brackets, inserted with
buttons in File → Update email templates…: `[Preferred name]` (first name if none), `[First
name]`, `[Last name]`, `[Full name]`, `[Sessions]` (dates oldest first, each session's focus in
brackets, year only if not this year, "and" before the last) and `[My update]` (or the middle
paragraph break if a template has none). Capitals don't matter; other bracketed text is left
alone. The Write update window has a Template choice. A damaged templates file is reported and
never overwritten by an empty list. The owner's own template is not in the repository; they paste
it into the app.
Touched: `email_templates.py` (new), `email_update.py`, `db.py` (`get_templates`/`set_templates`),
`app.py`, `.gitignore`, tests, `README.md`, `CLAUDE.md`, `docs/`.
New agreements: the starting template uses only slots in `SLOTS` →
`tests/test_updates_to_contacts.py::EmailText`.
Proof: 14 planted bugs, 14 caught.
Left for the sweep: renaming a slot in `SLOTS` would leave saved templates with the old name
(they would show it as typed); the templates window can't reorder templates.

## 2026-12-09 — A subject on every session   [commit: the one that adds meetings.subject]
What: sessions have a Subject (schema version 11, `meetings.subject`, the name as text). The
session form offers the student's ticked subjects: with one it is filled in; with several the form
refuses to save until one is chosen; editing a session also offers the subject it already has
(it may since have been unticked or deleted). Unticking or deleting a subject leaves past sessions
alone; renaming one renames it on sessions. On upgrade, sessions with no subject get the student's
subject if they have exactly one (once; others stay blank). The Sessions tab has a Subject
column; the Write update session list, the notes PDF (contents, headings, bookmarks) and the
`[Sessions]` slot show each session's subject (the slot used the focus before).
Touched: `db.py`, `app.py` (`subject_choices`, `_meeting_fields`), `email_templates.py`,
`email_update.py`, `notes_pdf.py`, tests (`test_upgrades.py` V11, `test_app_hidden.py`,
`test_updates_to_contacts.py`), `README.md`, `CLAUDE.md`, `docs/`.
New agreements: session subject names vs the subject list (renames) → `Database.rename_name`,
tested in `tests/test_updates_to_contacts.py::SessionSubjects`.
Proof: 11 planted bugs; 10 caught at first, the missed one (Sessions tab not showing the
subject) now caught by `test_sessions_tab_flags_upcoming_and_missing_summaries`.
Left for the sweep: renaming a subject to a spelling that differs only in capitals from an old
session's deleted subject would merge them; not worth guarding.

## 2026-12-10 — Missing-contact flag and a To-do tab   [commit: the one that adds todo_tab.py]
What: students without a reachable parent and counselor contact get ⚠ in the student list and
"⚠ Missing …" in their header (`contacts.missing_contacts`, matched by words in the typed
relationship). New To-do tab (`todo_tab.py`, fifth tab, `App.TODO_TAB`) lists, for all students,
hand-added to-dos (new `todos` table, schema version 12) and automatic ones worked out each time
(`todos.py`): update due (no parent message for 14 days, active students only), missing
contacts, overdue AI summaries. Double-click goes there: Parent Messages tab, the student form,
or the session. The tab title shows the count; it reloads after every change and when shown.
Touched: `contacts.py`, `db.py`, `app.py`, new `todos.py` / `todo_tab.py`, tests
(`test_todos.py`, `test_app_hidden.py`, `test_upgrades.py` V12), `README.md`, `CLAUDE.md`, `docs/`.
New agreements: the tab order vs `tabs.select(n)` / `TODO_TAB` → `test_tab_order`.
Proof: 16 planted bugs; 15 ran and all were caught (the 16th matched two places and was skipped).
Left for the sweep: automatic to-dos can't be snoozed or dismissed (they go only when done);
`todos.automatic` reads each student's sessions one query at a time (fine for a tutor's
student count); the 14 days counts any logged message, whatever its channel.
