"""Tests for skills/commit-message/scripts/changes.sh. Run with:

    python3 -m unittest discover tests/commit-message
"""

import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[2] / "skills/commit-message/scripts/changes.sh"


class Changes(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "my shop"
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")

    def git(self, *args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd or self.root, check=True,
                              capture_output=True, text=True).stdout

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self, message="fix(api): start"):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def changes(self, cwd=None):
        """The script's output. It must leave the repository as it was."""
        def state():
            return (self.git("status", "--porcelain", "-uall"), self.git("diff", "--cached"),
                    self.git("count-objects", "-v"))
        before = state()
        result = subprocess.run(["sh", str(SCRIPT)], cwd=cwd or self.root,
                                capture_output=True, text=True)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(state(), before)
        return result.stdout

    def test_only_staged_changes_are_covered(self):
        self.write("a.txt", "one\n")
        self.write("b.txt", "one\n")
        self.commit("fix(api): start\n\nBecause of the audit.")
        self.write("a.txt", "staged\n")
        self.git("add", "a.txt")
        self.write("a.txt", "later\n")
        self.write("b.txt", "unstaged\n")
        self.write("new file.txt", "new\n")
        out = self.changes()
        self.assertIn("Covers: the staged changes\nBranch: main\n", out)
        self.assertIn("+staged", out)
        for text in ("+later", "+unstaged", "+new"):
            self.assertNotIn(text, out)
        self.assertIn('MM a.txt\n M b.txt\n?? "new file.txt"\n', out)
        self.assertIn("### fix(api): start\nBecause of the audit.\n", out)

    def test_everything_when_nothing_is_staged(self):
        self.write("a.txt", "one\n")
        self.write("gone.txt", "gone\n")
        self.write(".gitignore", "*.log\n")
        self.commit()
        self.write("sub/a new file.txt", "new\n")
        self.write("a.txt", "two\n")
        self.write("noise.log", "ignored\n")
        (self.root / "gone.txt").unlink()
        out = self.changes(cwd=self.root / "sub")
        self.assertIn("Covers: everything uncommitted", out)
        for text in ("+new", "+two", "-gone"):
            self.assertIn(text, out)
        self.assertNotIn("Not covered", out)
        self.assertNotIn("noise", out)

    def test_nothing_to_commit(self):
        self.assertEqual(self.changes(), "Nothing to commit.\n")
        self.write("a.txt", "one\n")
        self.commit()
        self.assertEqual(self.changes(), "Nothing to commit.\n")

    def test_first_commit(self):
        self.write("a.txt", "one\n")
        self.assertIn("+one", self.changes())
        self.git("add", "a.txt")
        out = self.changes()
        self.assertIn("Covers: the staged changes", out)
        self.assertNotIn("Recent messages", out)

    def test_env_files_are_named_but_not_shown(self):
        self.write("api/.env.local", "KEY=secret\n")
        self.write(".env", "KEY=secret\n")
        out = self.changes()
        self.assertIn("api/.env.local", out)
        self.assertNotIn("secret", out)

    def test_a_big_file_does_not_hide_the_others(self):
        self.write("a.lock", "x\n" * 5000)
        self.write("b.txt", "small\n")
        out = self.changes()
        self.assertRegex(out, r"\[\d+ more lines of this file\]")
        self.assertIn("+small", out)
        self.assertLess(len(out.splitlines()), 500)

    def test_issue_file_of_the_branch(self):
        self.write("docs/agents/issue-tracker.md", "## Settings\n\nFolder: log\n")
        self.write("log/L-001-a.md", "Status: in-progress\nBranch: bug/L-001-a\n")
        self.write("log/L-002-b.md", "Status: implemented\nBranch: here\n")
        self.write("log/L-003-c.md", "Status: done\nBranch: here\n")
        self.commit()
        self.write("a.txt", "one\n")
        self.assertIn(f"\n\n{self.root}/log/L-002-b.md\n\n", self.changes())
        worktree = self.root.parent / "worktree"
        self.git("worktree", "add", "-q", "-b", "bug/L-001-a", str(worktree))
        (worktree / "fix.txt").write_text("fixed\n")
        out = self.changes(cwd=worktree)
        self.assertIn("Branch: bug/L-001-a", out)
        self.assertIn(f"\n\n{self.root}/log/L-001-a.md\n\n", out)
        self.assertIn("+fixed", out)


if __name__ == "__main__":
    unittest.main()
