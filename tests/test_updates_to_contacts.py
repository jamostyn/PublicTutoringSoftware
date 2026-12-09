"""Session flags, the update email, and the session-notes PDF (sessions.py,
email_update.py, contacts.email_line, pdf.py, notes_pdf.py). All data is made up."""

import subprocess
import sys
import tempfile
import unittest
import zlib
from unittest import mock
from datetime import datetime
from pathlib import Path

from student_organizer import email_update, notes_pdf, pdf, richtext, sessions
from student_organizer.contacts import email_line
from tests.helpers import TempFolderCase

NOW = datetime(2026, 12, 9, 20, 0)


def session(at, minutes=60, summary="", sid=1, title="Made-up focus", rich=""):
    return {"id": sid, "meeting_at": at, "duration_min": minutes, "ai_summary": summary,
            "ai_summary_rich": rich, "title": title}


class Flags(unittest.TestCase):
    def test_future_session_is_upcoming(self):
        """Catches: a session later today or another day not being marked upcoming."""
        self.assertEqual(sessions.status(session("2026-12-09 20:30"), NOW), sessions.UPCOMING)
        self.assertEqual(sessions.status(session("2027-01-02 17:00"), NOW), sessions.UPCOMING)

    def test_summary_is_due_two_hours_after_the_session_ends(self):
        """Catches: the missing-summary flag counting from the start instead of the end,
        appearing before the two hours are up, or ignoring a blank-looking summary."""
        # 5:00 for 60 min ends 6:00; due at 8:00 (= NOW)
        self.assertEqual(sessions.status(session("2026-12-09 17:00"), NOW), sessions.NO_SUMMARY)
        # 5:30 for 60 min ends 6:30: not yet due at 8:00
        self.assertEqual(sessions.status(session("2026-12-09 17:30"), NOW), "")
        # 5:00 for 90 min ends 6:30: not yet due
        self.assertEqual(sessions.status(session("2026-12-09 17:00", 90), NOW), "")
        self.assertEqual(sessions.status(session("2026-12-09 17:00", summary="  \n"), NOW),
                         sessions.NO_SUMMARY)

    def test_a_session_with_its_summary_or_no_length_is_handled(self):
        """Catches: a session with its summary still flagged, a session logged with no
        length crashing, or a bad date crashing the Sessions tab."""
        self.assertEqual(sessions.status(session("2026-12-01 17:00", summary="Done"), NOW), "")
        self.assertEqual(sessions.status(session("2026-12-09 17:00", None), NOW),
                         sessions.NO_SUMMARY)
        self.assertEqual(sessions.status(session("not a date"), NOW), "")

    def test_sessions_since_the_last_update(self):
        """Catches: sessions from before the last update being ticked again, upcoming
        sessions (no notes yet) being ticked, or nothing ticked for a first update."""
        rows = [session("2026-11-20 17:00", sid=1), session("2026-12-02 17:00", sid=2),
                session("2026-12-09 17:00", sid=3), session("2026-12-12 17:00", sid=4)]
        self.assertEqual(sessions.since(rows, "2026-12-01 09:00", NOW), {2, 3})
        self.assertEqual(sessions.since(rows, None, NOW), {1, 2, 3})


class EmailText(unittest.TestCase):
    def test_name_and_update_go_where_the_template_says(self):
        """Catches: the name not filling every BLANK, a word containing BLANK being
        changed, or the update not landing at [UPDATE]."""
        template = "Hi,\n\nBLANK did well. BLANKET stays.\n\n[UPDATE]\n\nThanks for BLANK's time."
        text = email_update.fill(template, "Annie", "  My own words.  ")
        self.assertEqual(text, "Hi,\n\nAnnie did well. BLANKET stays.\n\nMy own words.\n\n"
                               "Thanks for Annie's time.")

    def test_without_a_marker_the_update_goes_in_the_middle(self):
        """Catches: an update added at the very start or end when the template has no
        [UPDATE] marker."""
        text = email_update.fill("Hello,\n\nIntro about BLANK.\n\nAttached notes.\n\nBye",
                                 "Annie", "News.")
        self.assertEqual(text, "Hello,\n\nIntro about Annie.\n\nNews.\n\nAttached notes.\n\nBye\n")

    def test_the_email_calls_the_student_by_their_preferred_name(self):
        """Catches: a full name ('Made-up Ana') in a friendly email, or a blank name."""
        self.assertEqual(email_update.first_name({"name": "Made-up Ana", "preferred_name": "Annie"}),
                         "Annie")
        self.assertEqual(email_update.first_name({"name": "Ana Example", "preferred_name": ""}),
                         "Ana")

    def test_addresses_are_one_line_for_outlook(self):
        """Catches: an address listed twice, blank addresses leaving stray separators, or
        a separator Outlook doesn't split on."""
        contacts = [{"email": "pat@example.com"}, {"email": ""}, {"email": " Lee@Example.com "},
                    {"email": "PAT@example.com"}]
        self.assertEqual(email_line(contacts), "pat@example.com; Lee@Example.com")

    def test_a_second_update_on_the_same_day_gets_its_own_pdf(self):
        """Catches: a later update overwriting the earlier PDF of the same day."""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            when = datetime(2026, 12, 9)
            self.assertEqual(email_update.pdf_name(folder, when), "2026-12-09 update.pdf")
            (folder / "2026-12-09 update.pdf").touch()
            self.assertEqual(email_update.pdf_name(folder, when), "2026-12-09 update (2).pdf")


def objects_of(data: bytes) -> dict:
    """{object number: its bytes}, found by the xref table (how a reader finds them)."""
    xref = int(data.rsplit(b"startxref", 1)[1].split()[0])
    rows = data[xref:].split(b"trailer")[0].split(b"\n")[2:]
    found = {}
    for n, row in enumerate(rows):          # row 0 is the always-free object 0
        if row.endswith(b" n "):
            at = int(row[:10])
            found[n] = data[at:data.index(b"endobj", at)]
    return found


def page_text(doc: pdf.Document, index: int) -> str:
    return b"".join(doc.pages[index].ops).decode("cp1252")


class PdfFile(unittest.TestCase):
    def test_widths_match_the_font_metrics(self):
        """Catches: wrong width tables, which make lines run off the page or wrap early."""
        self.assertAlmostEqual(pdf.text_width("Hello", "Helvetica", 10), 22.78)
        self.assertAlmostEqual(pdf.text_width("Hello", "Helvetica-Bold", 10), 24.45)
        self.assertAlmostEqual(pdf.text_width("ab", "Courier", 10), 12.0)

    def test_text_the_fonts_lack_is_swapped_not_lost(self):
        """Catches: symbols common in AI summaries vanishing or breaking the file, or
        brackets and backslashes ending the PDF's text early."""
        self.assertEqual(pdf.plain_text("x ≥ 3 → done ◦ “ok” é"),
                         "x >= 3 -> done – “ok” é".encode("cp1252"))
        doc = pdf.Document("T")
        doc.new_page().text(10, 10, "a (b) \\ c")
        streams = [zlib.decompress(body.split(b"stream\n", 1)[1].rsplit(b"\nendstream", 1)[0])
                   for body in objects_of(doc.to_bytes()).values() if b"FlateDecode" in body]
        self.assertIn(rb"(a \(b\) \\ c) Tj", streams[0])

    def test_every_object_is_where_the_index_says(self):
        """Catches: wrong byte positions in the file's index, which make readers call the
        file damaged."""
        doc = pdf.Document("Made-up")
        doc.new_page().text(10, 10, "one")
        doc.new_page().link((0, 0, 10, 10), 0)
        doc.bookmark("first", 0)
        data = doc.to_bytes()
        found = objects_of(data)
        self.assertTrue(data.startswith(b"%PDF-1.4"))
        for n, body in found.items():
            self.assertTrue(body.startswith(f"{n} 0 obj".encode()), n)
        self.assertIn(b"/Outlines", data)
        self.assertIn(b"/Subtype /Link", data)


class NotesPdf(unittest.TestCase):
    def test_lines_never_run_past_the_margin(self):
        """Catches: long paragraphs running off the right edge, or a word too long for a
        line (a web address) not being broken."""
        runs = [("word " * 200 + "x" * 300, ("font::14:b",))]
        lines = notes_pdf.lines_of(runs)
        self.assertGreater(len(lines), 10)
        for line in lines:
            self.assertLessEqual(line.indent + line.width, notes_pdf.WIDTH + 0.01)

    def test_lists_keep_their_indent_and_paragraphs_their_space(self):
        """Catches: a bullet list losing its indent, or space between paragraphs lost."""
        runs = richtext.from_html("<p>Intro</p><ul><li>Point</li></ul>")
        lines = notes_pdf.lines_of(runs)
        intro, point = lines[0], lines[1]
        self.assertGreater(intro.space_after, 0)
        self.assertEqual(point.indent, notes_pdf.INDENT_PT)
        self.assertEqual("".join(p.text for p in point.pieces), "• Point")

    def test_contents_lines_point_at_each_sessions_first_page(self):
        """Catches: the contents page listing wrong page numbers or links (e.g. off by
        one after a session that takes several pages), sessions out of date order, or
        two sessions sharing a page."""
        long = "\n".join(f"Line {i}" for i in range(150))
        rows = [session("2026-12-08 17:00", summary="Short", sid=2, title="Second"),
                session("2026-12-01 17:00", summary=long, sid=1, title="First"),
                session("2026-12-09 17:00", summary="", sid=3, title="Third")]
        doc = notes_pdf.build("Made-up Ana", rows, NOW)
        targets = [target for _, target in doc.pages[0].links]
        self.assertEqual(targets[0], 1)
        self.assertGreater(targets[1], targets[0] + 1)          # the long one took pages
        self.assertEqual(targets[2], targets[1] + 1)
        self.assertEqual(len(doc.pages), targets[2] + 1)
        contents = page_text(doc, 0)
        for n, target in enumerate(targets, start=1):
            self.assertIn(f"(page {target + 1})", contents)
        self.assertLess(contents.index("First"), contents.index("Second"))
        self.assertIn("Session 1 of 3", page_text(doc, targets[0]))
        self.assertIn("No AI summary saved", page_text(doc, targets[2]))
        self.assertIn("Page 2 of", page_text(doc, 1))

    def test_summary_formatting_reaches_the_pdf(self):
        """Catches: bold, sizes or colours from the formatted summary being dropped."""
        runs = [("Big bold", ("font::16:b",)), (" red", ("color:#c00000",))]
        doc = notes_pdf.build("Made-up Ana", [session("2026-12-01 17:00", summary="Big bold red",
                                                      rich=richtext.dump(runs))], NOW)
        body = page_text(doc, 1)
        self.assertRegex(body, r"/HelveticaBold 16\.00 Tf [\d. ]+Td \(Big\)")
        self.assertIn("0.753 0.000 0.000 rg", body)

    @unittest.skipUnless(sys.platform == "darwin", "uses macOS's own PDF reader")
    def test_macos_reads_the_pdf(self):
        """Catches: a PDF that a real reader can't open, or whose links and bookmarks
        don't work. Reads it with macOS's PDFKit (no window)."""
        rows = [session("2026-12-01 17:00", summary="Alpha notes", sid=1),
                session("2026-12-08 17:00", summary="Beta notes", sid=2)]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.pdf"
            notes_pdf.build("Made-up Ana", rows, NOW).save(path)
            script = """ObjC.import('PDFKit');
            function run(a) { var d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0]));
              var l = d.pageAtIndex(0).annotations;
              return [d.pageCount, d.outlineRoot.numberOfChildren, l.count,
                      d.indexForPage(l.objectAtIndex(1).destination.page),
                      d.pageAtIndex(2).string.js.indexOf('Beta notes') >= 0].join(','); }"""
            out = subprocess.run(["osascript", "-l", "JavaScript", "-e", script, str(path)],
                                 capture_output=True, text=True, timeout=30)
        self.assertEqual(out.stdout.strip(), "3,2,2,2,true", out.stderr)


class Stored(TempFolderCase):
    def test_updates_are_remembered_and_the_latest_found(self):
        """Catches: the last update not being found (so old sessions get ticked again)."""
        db = self.open_db()
        sid = db.add_student(name="Made-up Ana")
        self.assertIsNone(db.last_update_at(sid))
        with mock.patch("student_organizer.db.now_str", return_value="2026-12-01 10:00"):
            db.add_update(sid, "body", "a@example.com", [3, 4], "updates/x.pdf")
        with mock.patch("student_organizer.db.now_str", return_value="2026-12-08 10:00"):
            db.add_update(sid, "body2", "", [5], "updates/y.pdf")
        self.assertEqual(db.last_update_at(sid), "2026-12-08 10:00")
        self.assertEqual(db.list_updates(sid)[1]["meeting_ids"], "3,4")

    def test_each_student_gets_a_safe_updates_folder(self):
        """Catches: a name with a slash or colon making a folder in the wrong place (or
        none on Windows)."""
        db = self.open_db()
        folder = db.updates_folder("Ana / O:Neil?")
        self.assertEqual(folder, db.data_dir / "updates" / "Ana _ O_Neil_")
        self.assertTrue(folder.is_dir())

    def test_template_is_kept_in_the_data_folder(self):
        """Catches: the template being lost, or kept on one computer only."""
        db = self.open_db()
        self.assertIsNone(db.get_template())
        db.set_template("Hi BLANK\n[UPDATE]")
        self.assertEqual(self.open_db(db.data_dir).get_template(), "Hi BLANK\n[UPDATE]")
        self.assertTrue((db.data_dir / "update_template.txt").exists())

if __name__ == "__main__":
    unittest.main()
