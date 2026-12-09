"""Updating a development copy, using throwaway git folders in place of GitHub."""

import os
import subprocess
import time
import tkinter as tk
import unittest
from unittest import mock

from student_organizer import update_button, updates
from tests.helpers import TempFolderCase


class DevCopy(TempFolderCase):
    """self.github stands in for GitHub; self.copy is a computer's clone of it."""

    def setUp(self):
        super().setUp()
        settings = self.tmp / "gitconfig"     # ignore this computer's own git settings
        settings.write_text("[user]\n name = Test\n email = test@example.com\n"
                            "[core]\n autocrlf = false\n", encoding="utf-8")
        env = mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(settings),
                                           "GIT_CONFIG_NOSYSTEM": "1"})
        env.start()
        self.addCleanup(env.stop)
        self.github, self.copy = self.tmp / "github", self.tmp / "copy"
        self.git(self.tmp, "init", "-q", "-b", "main", str(self.github))
        self.publish("First version", "VERSION = 1\n")
        self.git(self.tmp, "clone", "-q", str(self.github), str(self.copy))

    def git(self, folder, *args):
        return subprocess.run(["git", *args], cwd=folder, check=True, capture_output=True,
                              text=True).stdout.strip()

    def publish(self, message, app_code):
        package = self.github / "student_organizer"
        package.mkdir(exist_ok=True)
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "app.py").write_text(app_code, encoding="utf-8")
        self.git(self.github, "add", "-A")
        self.git(self.github, "commit", "-q", "-m", message)

    def code(self):
        return (self.copy / "student_organizer" / "app.py").read_text(encoding="utf-8")

    def test_check_then_apply(self):
        """Catches: updates not being found, files changing before the user agrees, or the
        update not arriving."""
        self.assertEqual(updates.check(self.copy), [])
        self.publish("Add a thing", "VERSION = 2\n")
        self.publish("Fix a thing", "VERSION = 3\n")
        self.assertEqual(updates.check(self.copy), ["Fix a thing", "Add a thing"])
        self.assertEqual(self.code(), "VERSION = 1\n")
        updates.apply(self.copy)
        self.assertEqual(self.code(), "VERSION = 3\n")
        self.assertEqual(updates.check(self.copy), [])

    def test_a_version_that_cannot_start_is_undone(self):
        """Catches: a broken update leaving an app that no longer opens (and so has no
        button to fetch the repair)."""
        self.publish("Break it", "import not_a_real_module\n")
        updates.check(self.copy)
        with self.assertRaisesRegex(updates.UpdateError, "old one was put back"):
            updates.apply(self.copy)
        self.assertEqual(self.code(), "VERSION = 1\n")
        self.publish("Repair it", "VERSION = 3\n")
        self.assertEqual(updates.check(self.copy), ["Repair it", "Break it"])
        updates.apply(self.copy)
        self.assertEqual(self.code(), "VERSION = 3\n")

    def test_work_in_progress_is_never_touched(self):
        """Catches: an update overwriting a folder where new features are being built."""
        self.publish("Add a thing", "VERSION = 2\n")
        app = self.copy / "student_organizer" / "app.py"
        with self.subTest("unsaved edits"):
            updates.check(self.copy)
            app.write_text("VERSION = 'mine'\n", encoding="utf-8")
            with self.assertRaisesRegex(updates.UpdateError, "Nothing was changed"):
                updates.apply(self.copy)
            self.assertEqual(self.code(), "VERSION = 'mine'\n")
        with self.subTest("commits of its own"):
            self.git(self.copy, "commit", "-qam", "Mine")
            with self.assertRaisesRegex(updates.UpdateError, "changes of its own"):
                updates.check(self.copy)
        with self.subTest("another branch"):
            self.git(self.copy, "switch", "-q", "-c", "new-feature")
            with self.assertRaisesRegex(updates.UpdateError, "new-feature"):
                updates.check(self.copy)

    def test_problems_are_explained(self):
        """Catches: no internet or no git crashing, or looking like 'no updates'."""
        self.git(self.copy, "remote", "set-url", "origin", str(self.tmp / "nowhere"))
        with self.assertRaisesRegex(updates.UpdateError, "internet connection"):
            updates.check(self.copy)
        with mock.patch.object(updates.subprocess, "run", side_effect=FileNotFoundError), \
                self.assertRaisesRegex(updates.UpdateError, "Git isn't installed"):
            updates.check(self.copy)

    def test_only_a_clone_is_a_development_copy(self):
        """Catches: packaged apps showing an update button that can't work."""
        self.assertTrue(updates.is_dev_copy(self.copy))
        self.assertFalse(updates.is_dev_copy(self.tmp))

    def test_about_names_the_exact_version(self):
        """Catches: two computers on different versions looking the same in About."""
        commit = self.git(self.copy, "rev-parse", "--short", "HEAD")
        self.assertIn(commit, updates.describe_copy(self.copy))

    def test_start_again_runs_the_start_file(self):
        """Catches: the app closing after an update and not coming back."""
        (self.copy / "run.py").write_text("open('started', 'w').close()\n", encoding="utf-8")
        updates.start_again(self.copy).wait(timeout=30)
        self.assertTrue((self.copy / "started").exists())


class Button(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk is not usable here: {exc}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.restart = mock.Mock()
        self.button = update_button.UpdateButton(self.root, self.restart)
        self.later = []                        # what the button asked to be run later
        self.button.after = lambda ms, what: self.later.append(what)
        self.box = mock.Mock()
        for target, name, new in ((update_button, "messagebox", self.box),
                                  (updates, "check", mock.Mock(return_value=["Add a thing"])),
                                  (updates, "apply", mock.Mock(return_value=None))):
            patch = mock.patch.object(target, name, new)
            patch.start()
            self.addCleanup(patch.stop)

    def click(self):
        """Click, and run the background work to its end."""
        self.button.clicked()
        self.finish()

    def finish(self):
        deadline = time.monotonic() + 10
        while self.later and time.monotonic() < deadline:
            self.later.pop(0)()
            time.sleep(0.005)
        self.assertEqual(self.later, [])

    def test_up_to_date(self):
        """Catches: no answer, or an offer to restart, when there is nothing new."""
        updates.check.return_value = []
        self.click()
        self.assertIn("newest", self.box.showinfo.call_args.args[1])
        self.assertEqual(self.button.cget("text"), update_button.CHECK)
        self.box.askyesno.assert_not_called()

    def test_saying_later_then_restarting(self):
        """Catches: updating without a yes, or 'No' losing the offer."""
        self.box.askyesno.return_value = False
        self.click()
        self.assertIn("Add a thing", self.box.askyesno.call_args.args[1])
        updates.apply.assert_not_called()
        self.assertEqual(self.button.cget("text"), update_button.RESTART)
        self.box.askyesno.return_value = True
        self.click()
        updates.apply.assert_called_once_with()
        self.restart.assert_called_once_with()

    def test_a_failed_update_does_not_restart_and_looks_again(self):
        """Catches: restarting after a failure, or offering the same broken update forever."""
        self.box.askyesno.return_value = True
        updates.apply.side_effect = updates.UpdateError("put back")
        self.click()
        self.restart.assert_not_called()
        self.assertEqual(self.box.showwarning.call_args.args[1], "put back")
        self.click()
        self.assertEqual(updates.check.call_count, 2)

    def test_restart_waits_for_an_open_form(self):
        """Catches: a form opened during the update being thrown away by the restart."""
        self.box.askyesno.return_value = True
        self.button.clicked()
        with mock.patch.object(self.button, "tk") as held:
            held.call.return_value = ".form"
            for _ in range(5):
                self.later.pop(0)()
                time.sleep(0.01)
            self.box.askyesno.assert_not_called()
        self.finish()
        self.restart.assert_called_once_with()

    def test_clicking_twice_checks_once(self):
        """Catches: Help > Check for updates starting a second check while one is running."""
        self.box.askyesno.return_value = False
        self.button.clicked()
        self.button.clicked()
        self.finish()
        updates.check.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
