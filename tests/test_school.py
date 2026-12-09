"""Graduation dates -> year in school (student_organizer/school.py)."""

import unittest
from datetime import date

from student_organizer import school

NOV_2026 = date(2026, 11, 15)   # school year 2026-27


class ParseGradDate(unittest.TestCase):
    def test_accepted_spellings(self):
        """Catches: a format the README promises ('2028', 'June 2028', '6/2028',
        '6/10/2028') stops being accepted or is stored in the wrong shape."""
        cases = {
            "2028": "2028",
            "June 2028": "2028-06",
            "6/2028": "2028-06",
            "6/10/2028": "2028-06-10",
            "'28": "2028",
            "Class of 2028": "2028",
            "  2028  ": "2028",
            "": "",
        }
        for typed, stored in cases.items():
            with self.subTest(typed=typed):
                self.assertEqual(school.parse_grad_date(typed), stored)

    def test_unreadable_date_is_refused(self):
        """Catches: junk being saved as a graduation date instead of an error message."""
        with self.assertRaises(ValueError):
            school.parse_grad_date("junk")


class YearInSchool(unittest.TestCase):
    def test_class_years(self):
        """Catches: an off-by-one in the grade calculation (e.g. Class of 2028
        shown as Senior in Nov 2026)."""
        cases = {
            "2027": "Senior (12th grade)",
            "2028": "Junior (11th grade)",
            "2029": "Sophomore (10th grade)",
            "2030": "Freshman (9th grade)",
            "2031": "8th grade",
            "2026": "Graduated",
        }
        for grad, label in cases.items():
            with self.subTest(grad=grad):
                self.assertEqual(school.year_label(grad, NOV_2026), label)

    def test_short_labels(self):
        """Catches: the student list's short Year column losing its wording."""
        self.assertEqual(school.year_label("2028", NOV_2026, short=True), "Junior")
        self.assertEqual(school.year_label("2031", NOV_2026, short=True), "8th grade")

    def test_school_year_rolls_over_on_july_1(self):
        """Catches: moving the school-year boundary off July 1 (seniors must stay
        seniors through June 30 and become Graduated on July 1)."""
        self.assertEqual(school.year_label("2027", date(2027, 6, 30)), "Senior (12th grade)")
        self.assertEqual(school.year_label("2027", date(2027, 7, 1)), "Graduated")
        self.assertEqual(school.year_label("2028", date(2027, 6, 30)), "Junior (11th grade)")
        self.assertEqual(school.year_label("2028", date(2027, 7, 1)), "Senior (12th grade)")

    def test_exact_and_month_dates_graduate_on_their_own_day(self):
        """Catches: month/day precision being ignored when deciding 'Graduated'."""
        self.assertEqual(school.grade_level("2027-05", date(2027, 5, 31)), 12)
        self.assertEqual(school.grade_level("2027-05", date(2027, 6, 1)), 13)
        self.assertEqual(school.grade_level("2027-05-20", date(2027, 5, 20)), 12)
        self.assertEqual(school.grade_level("2027-05-20", date(2027, 5, 21)), 13)

    def test_no_date_means_no_label(self):
        """Catches: a blank graduation date crashing the student list."""
        self.assertIsNone(school.grade_level("", NOV_2026))
        self.assertEqual(school.year_label("", NOV_2026), "")


class Display(unittest.TestCase):
    def test_format_grad(self):
        """Catches: the three stored precisions being shown the wrong way."""
        self.assertEqual(school.format_grad("2028"), "Class of 2028")
        self.assertEqual(school.format_grad("2028-06"), "June 2028")
        self.assertEqual(school.format_grad("2028-06-05"), "Jun 5, 2028")
        self.assertEqual(school.format_grad(""), "")

    def test_live_hint(self):
        """Catches: the hint beside the graduation box crashing on half-typed text."""
        self.assertEqual(school.describe("June 2028", NOV_2026),
                         "Junior (11th grade) · graduates June 2028")
        self.assertEqual(school.describe("2028", NOV_2026),
                         "Junior (11th grade) · Class of 2028")
        self.assertEqual(school.describe("jun", NOV_2026), "Not a date I can read yet")
        self.assertEqual(school.describe("", NOV_2026), "")


class OldGradeUpgrade(unittest.TestCase):
    def test_grade_number_becomes_class_year(self):
        """Catches: the one-time upgrade of the old 'grade' field giving the wrong
        class year (an 11th grader in Nov 2026 is Class of 2028)."""
        self.assertEqual(school.grad_from_grade("11", NOV_2026), "2028")
        self.assertEqual(school.grad_from_grade("12", NOV_2026), "2027")
        self.assertEqual(school.grad_from_grade(" 9 ", date(2027, 3, 1)), "2030")

    def test_non_numeric_grades_are_left_alone(self):
        """Catches: 'College' or 'Gap year' being turned into a made-up class year."""
        for text in ("College", "Gap year", "", "13", "0"):
            with self.subTest(text=text):
                self.assertIsNone(school.grad_from_grade(text, NOV_2026))


if __name__ == "__main__":
    unittest.main()
