"""Scores and result wording for logged assignments (student_organizer/practice.py)."""

import unittest

from student_organizer import practice


def attempt(**values):
    base = {"num_questions": None, "num_missed": None, "correct": None, "context": "Homework"}
    base.update(values)
    return base


class Score(unittest.TestCase):
    def test_score_is_questions_right_over_questions_asked(self):
        """Catches: the score being computed from missed/total instead of right/total."""
        self.assertEqual(practice.score_of(attempt(num_questions=10, num_missed=2)), 0.8)
        self.assertEqual(practice.score_of(attempt(num_questions=6, num_missed=None)), 1.0)
        self.assertEqual(practice.score_of(attempt(num_questions=4, num_missed=4)), 0.0)

    def test_old_right_wrong_entries_still_score(self):
        """Catches: entries from before question counts existed losing their score."""
        self.assertEqual(practice.score_of(attempt(correct=1)), 1.0)
        self.assertEqual(practice.score_of(attempt(correct=0)), 0.0)

    def test_done_without_numbers_has_no_score(self):
        """Catches: an assignment logged without a question count shown as 0% or 100%."""
        self.assertIsNone(practice.score_of(attempt()))


class ResultWording(unittest.TestCase):
    def test_homework_says_missed_and_session_says_reviewed(self):
        """Catches: the two wordings being swapped."""
        self.assertEqual(practice.result_text(attempt(num_questions=6, num_missed=1)),
                         "5/6 · 1 missed")
        self.assertEqual(practice.result_text(
            attempt(num_questions=6, num_missed=2, context="Session")), "4/6 · 2 reviewed")

    def test_perfect_and_unnumbered_results(self):
        """Catches: '0 missed' wording regressions and crashes on entries with no count."""
        self.assertEqual(practice.result_text(attempt(num_questions=6, num_missed=0)),
                         "6/6 · none missed")
        self.assertEqual(practice.result_text(
            attempt(num_questions=6, num_missed=None, context="Session")),
            "6/6 · none reviewed")
        self.assertEqual(practice.result_text(attempt()), "Done")


class Labels(unittest.TestCase):
    def test_assignment_label_skips_blank_parts(self):
        """Catches: labels like ' ›  › Easy 1' for assignments without a section."""
        full = {"section": "Math", "topic": "Algebra", "number": "Easy 1"}
        bare = {"section": "", "topic": "", "number": "Easy 1"}
        self.assertEqual(practice.assignment_label(full), "Math › Algebra › Easy 1")
        self.assertEqual(practice.assignment_label(bare), "Easy 1")
