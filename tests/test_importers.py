"""Reading uploaded assignment sheets (student_organizer/importers.py)."""

from student_organizer import importers
from tests.helpers import TempFolderCase, write_outline


class OutlineSheet(TempFolderCase):
    def test_sections_topics_and_assignments(self):
        """Catches: the outline sheet being read into the wrong section or topic."""
        rows, message = importers.parse_problem_file(write_outline(self.tmp / "outline.csv"))
        self.assertEqual(
            [(r["section"], r["topic"], r["number"], r["difficulty"]) for r in rows],
            [("Math", "Linear Equations", "Easy 1", "Easy"),
             ("Math", "Linear Equations", "Medium 1", "Medium"),
             ("Math", "Linear Equations", "Hard 1", "Hard"),
             ("Reading", "Main Idea", "Easy 1", "Easy"),
             ("Reading", "Main Idea", "Easy 2", "Easy")])
        self.assertIn("5", message)

    def test_score_columns_are_never_imported(self):
        """Catches: student results leaking out of the sheet into the library.
        Privacy rule: only the first column is read."""
        rows, _ = importers.parse_problem_file(write_outline(self.tmp / "outline.csv"))
        everything = " ".join(str(v) for r in rows for v in r.values())
        for score in ("91", "82", "73"):
            self.assertNotIn(score, everything)

    def test_excel_style_file_with_byte_order_mark(self):
        """Catches: a sheet saved by Excel ('UTF-8 with BOM') losing its first section."""
        path = self.tmp / "bom.csv"
        path.write_text("MATH\nAlgebra\nEasy 1\nEasy 2\nHard 1\n", encoding="utf-8-sig")
        rows, _ = importers.parse_problem_file(path)
        self.assertEqual({r["section"] for r in rows}, {"Math"})

    def test_a_sheet_with_few_assignment_rows_is_not_an_outline(self):
        """Catches: an ordinary table being mistaken for the outline format."""
        path = self.tmp / "table.csv"
        path.write_text("Number,Question\nEasy 1,What is 2+2?\nEasy 2,And 3+3?\n",
                        encoding="utf-8")
        self.assertIsNone(importers.parse_outline_csv(path))


class TableSheet(TempFolderCase):
    def test_header_names_are_recognised(self):
        """Catches: a header the README lists ('#', 'Question', 'Solution', 'Skill',
        'Level') no longer mapping to its field."""
        path = self.tmp / "t.csv"
        path.write_text("#,Question,Solution,Skill,Level\n"
                        "7,What is 2+2?,4,Arithmetic,Easy\n", encoding="utf-8")
        rows, _ = importers.parse_problem_file(path)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row["number"], row["prompt"], row["answer"], row["topic"],
                          row["difficulty"]),
                         ("7", "What is 2+2?", "4", "Arithmetic", "Easy"))

    def test_missing_numbers_are_filled_in(self):
        """Catches: problems without a number becoming unlabelled rows in the checklist."""
        path = self.tmp / "t.csv"
        path.write_text("Question,Answer\nFirst?,1\nSecond?,2\n", encoding="utf-8")
        rows, _ = importers.parse_problem_file(path)
        self.assertEqual([r["number"] for r in rows], ["1", "2"])


class OtherFiles(TempFolderCase):
    def test_text_file_is_one_problem_per_line(self):
        """Catches: blank lines becoming empty problems."""
        path = self.tmp / "p.txt"
        path.write_text("one\n\n  two  \n", encoding="utf-8")
        rows, _ = importers.parse_problem_file(path)
        self.assertEqual([(r["number"], r["prompt"]) for r in rows],
                         [("1", "one"), ("2", "two")])

    def test_unknown_file_type_is_kept_not_an_error(self):
        """Catches: uploading a PDF crashing instead of saving the file with a message."""
        rows, message = importers.parse_problem_file(self.tmp / "sheet.pdf")
        self.assertEqual(rows, [])
        self.assertIn(".pdf", message)

    def test_a_broken_file_gives_a_message_not_a_crash(self):
        """Catches: a parser error losing the upload (the file must still be kept)."""
        rows, message = importers.parse_problem_file(self.tmp / "does-not-exist.csv")
        self.assertEqual(rows, [])
        self.assertIn("failed", message)

    def test_every_parser_returns_only_known_fields(self):
        """Catches: a parser inventing a field name the database would silently drop."""
        outline, _ = importers.parse_problem_file(write_outline(self.tmp / "o.csv"))
        text = self.tmp / "p.txt"
        text.write_text("one\n", encoding="utf-8")
        plain, _ = importers.parse_problem_file(text)
        for row in outline + plain:
            self.assertLessEqual(set(row), set(importers.FIELDS))
