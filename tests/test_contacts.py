"""Associated contacts: wording and checks (student_organizer/contacts.py)."""

import unittest

from student_organizer import contacts
from student_organizer.contacts import SELF


def contact(**values):
    return {"relationship": "", "name": "", "email": "", "phone": "", **values}


class Checks(unittest.TestCase):
    def test_incomplete_contacts_are_refused(self):
        """Catches: contacts saved with nobody's name, no relationship, or a
        'student themself' entry with no way to reach them."""
        for bad in (contact(name="Pat"), contact(relationship="Mother", email="p@example.com"),
                    contact(relationship=SELF)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                contacts.validate_contact(bad)

    def test_good_contacts_are_accepted(self):
        """Catches: the student themself needing a name typed again, or a
        relationship that isn't on the suggestion list being refused."""
        for good in (contact(relationship=SELF, phone="555-0100"),
                     contact(relationship="Aunt", name="Kim")):
            with self.subTest(good=good):
                self.assertEqual(contacts.validate_contact(dict(good)), good)


class Wording(unittest.TestCase):
    def test_one_line_description(self):
        """Catches: blank brackets or stray dots when a detail is missing."""
        describe = contacts.describe_contact
        self.assertEqual(describe(contact(relationship="Mother", name="Pat", phone="555-0100")),
                         "Pat (Mother)  ·  555-0100")
        self.assertEqual(describe(contact(relationship="Parent", email="p@example.com"), "Ana"),
                         "Parent  ·  p@example.com")
        self.assertEqual(describe(contact(relationship=SELF, phone="1"), "Ana"),
                         f"Ana ({SELF})  ·  1")

    def test_no_contacts_means_no_suggestions(self):
        """Catches: logging a message crashing for a student without contacts."""
        self.assertEqual(contacts.recipients([], "Ana"), [])


if __name__ == "__main__":
    unittest.main()
