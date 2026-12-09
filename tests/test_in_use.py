"""The in-use note (student_organizer/in_use.py)."""

import json
import unittest
from unittest import mock

from student_organizer import in_use
from tests.helpers import NEW_YORK, TempFolderCase, computer_in


class Note(TempFolderCase):
    def as_computer(self, name):
        return mock.patch.object(in_use, "this_computer", return_value=name)

    def test_only_another_computers_note_counts(self):
        """Catches: warning about our own leftover note (after a crash), or not warning
        about another computer's."""
        self.assertIsNone(in_use.other_computer(self.tmp))
        with self.as_computer("Mac"):
            in_use.claim(self.tmp)
            self.assertIsNone(in_use.other_computer(self.tmp))
        with self.as_computer("PC"):
            self.assertEqual(in_use.other_computer(self.tmp)["computer"], "Mac")

    def test_closing_removes_only_our_own_note(self):
        """Catches: the computer that closes last deleting the note of the one still open."""
        with self.as_computer("Mac"):
            mac = in_use.claim(self.tmp)
        with self.as_computer("PC"):
            pc = in_use.claim(self.tmp)
        self.assertFalse(in_use.still_ours(self.tmp, mac))
        self.assertTrue(in_use.still_ours(self.tmp, pc))
        in_use.release(self.tmp, mac)
        self.assertEqual(in_use.read(self.tmp)["computer"], "PC")
        in_use.release(self.tmp, pc)
        self.assertIsNone(in_use.read(self.tmp))

    def test_damaged_or_missing_notes_are_harmless(self):
        """Catches: a half-synced or damaged note crashing the app, or a folder that can't
        be written to stopping it from opening."""
        (self.tmp / in_use.NOTE).write_text("{not json", encoding="utf-8")
        self.assertIsNone(in_use.other_computer(self.tmp))
        (self.tmp / in_use.NOTE).write_text(json.dumps(["x"]), encoding="utf-8")
        self.assertIsNone(in_use.read(self.tmp))
        self.assertEqual(in_use.claim(self.tmp / "missing"), "")
        in_use.release(self.tmp / "missing", "")

    def test_the_time_is_shown_in_this_computers_zone(self):
        """Catches: the other computer's time (or UTC) being shown as if it were ours."""
        note = {"computer": "PC", "since": "2026-12-08T21:10:00+00:00"}
        with computer_in(NEW_YORK):
            self.assertEqual(in_use.describe(note), "PC since Tue Dec 8, 4:10 PM")
        self.assertEqual(in_use.describe({"computer": "PC"}), "PC")


if __name__ == "__main__":
    unittest.main()
