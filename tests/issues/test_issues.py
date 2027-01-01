"""Tests for skills/issues/scripts/issues.py. Run: python3 -m unittest discover tests/issues

Each test runs the real script in a temporary repo. A stand-in for `gh` answers
from a JSON file, so nothing touches the network.
"""

import json
import os
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/issues/scripts/issues.py"
GH = f"#!{sys.executable}" + """
import json, os, sys
path, arguments = os.environ["GH_DATA"], sys.argv[1:]
if not os.path.exists(path):
    sys.exit("no network")
issues, action = json.load(open(path)), arguments[:2]
if action == ["repo", "view"]:
    print('{"visibility": "PUBLIC"}')
elif action == ["issue", "list"]:
    open(path + ".asked", "w").write(" ".join(arguments))
    print(json.dumps([i for i in issues.values() if i["state"] == "OPEN"]))
elif action == ["issue", "view"]:
    if arguments[2] not in issues:
        sys.exit("no such issue")
    print(json.dumps(issues[arguments[2]]))
else:
    url = "https://github.com/someone/shop/issues/"
    if action == ["issue", "create"]:
        number, title = "124", arguments[arguments.index("--title") + 1]
        issues[number] = {"number": 124, "title": title, "state": "OPEN", "body": sys.stdin.read(),
                          "createdAt": "2026-12-03T08:00:00Z", "author": {"login": "me"},
                          "url": url + number, "comments": []}
        print(url + number)
    elif action == ["issue", "comment"]:
        posted = url + arguments[2] + "#issuecomment-9"
        issues[arguments[2]]["comments"].append(
            {"author": {"login": "me"}, "body": sys.stdin.read(), "url": posted,
             "createdAt": "2026-12-04T08:00:00Z"})
        print(posted)
    json.dump(issues, open(path, "w"))
"""


class Case(unittest.TestCase):
    remote = "github someone/shop"

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.repo = self.base / "shop"
        (self.repo / "docs/agents").mkdir(parents=True)
        (self.repo / "docs/agents/issue-tracker.md").write_text(
            f"# Issue tracker\n\n## Settings\n\nFolder: docs/issues\nRemote: {self.remote}\n\n"
            "## Local log\n\nFolder: elsewhere\n")
        (self.base / "bin").mkdir()
        (self.base / "bin/gh").write_text(GH)
        (self.base / "bin/gh").chmod(0o755)
        self.gh_data = self.base / "gh.json"
        self.env = {**os.environ, "PATH": f"{self.base / 'bin'}:{os.environ['PATH']}",
                    "GH_DATA": str(self.gh_data), "GIT_CONFIG_GLOBAL": "/dev/null",
                    **{f"GIT_{who}_{what}": "test@example.com"
                       for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}}
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "start")

    def git(self, *arguments):
        subprocess.run(["git", *arguments], cwd=self.repo, env=self.env, check=True,
                       capture_output=True)

    def run_script(self, *arguments, stdin="", cwd=None):
        return subprocess.run([sys.executable, SCRIPT, *arguments], input=stdin, text=True,
                              capture_output=True, cwd=cwd or self.repo, env=self.env)

    def ok(self, *arguments, **options):
        result = self.run_script(*arguments, **options)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def refused(self, *arguments, **options):
        result = self.run_script(*arguments, **options)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def add(self, title="Invoice total ignores the discount", kind="bug", **options):
        self.ok("add", "--type", kind, "--title", title, stdin="The total is right.", **options)

    def path(self, issue="L-001"):
        found = list((self.repo / "docs/issues").glob(f"{issue}-*.md"))
        self.assertEqual(len(found), 1, found)
        return found[0]

    def text(self, issue="L-001"):
        return self.path(issue).read_text()

    def status(self, issue="L-001"):
        return re.search(r"^Status: (.*)$", self.text(issue), re.M)[1]

    def github(self, body="It is wrong.", state="OPEN", comments=()):
        self.gh_data.write_text(json.dumps({"123": {
            "number": 123, "title": "Wrong total", "state": state, "body": body,
            "createdAt": "2026-12-01T08:00:00Z", "author": {"login": "sam"},
            "url": "https://github.com/someone/shop/issues/123", "labels": [{"name": "accepted"}],
            "comments": [{"author": {"login": "sam"}, "body": text, "url": f"comment-{number}",
                          "createdAt": f"2026-12-02T08:00:0{number}Z"}
                         for number, text in enumerate(comments)]}}))

    def on_github(self):
        return json.loads(self.gh_data.read_text())


class Logging(Case):
    def test_a_new_issue(self):
        output = self.ok("add", "--type", "bug", "--title", "Can't pay: café & co",
                         "--reported", "2026-12-26, phone", stdin="Paying works.\n\n## Not a section")
        path = self.path()
        self.assertEqual(path.name, "L-001-cant-pay-café-co.md")
        self.assertIn(str(path), output)
        self.assertEqual(path.read_text(), "# L-001: Can't pay: café & co\n\nStatus: open\nType: bug\n"
                         "Reported: 2026-12-26, phone\n\n## Request\n\nPaying works.\n\n ## Not a section\n")

    def test_adding_at_the_same_time_gives_different_numbers(self):
        with ThreadPoolExecutor(12) as pool:
            list(pool.map(lambda number: self.add(f"Task {number}"), range(12)))
        names = sorted(path.name[:5] for path in (self.repo / "docs/issues").glob("*.md"))
        self.assertEqual(names, [f"L-{number:03d}" for number in range(1, 13)])

    def test_nothing_is_logged_before_setup(self):
        (self.repo / "docs/agents/issue-tracker.md").unlink()
        error = self.refused("add", "--type", "bug", "--title", "x", stdin="y")
        self.assertIn("setup.md", error)
        self.assertFalse((self.repo / "docs/issues").exists())

    def test_two_files_with_one_id_are_reported(self):
        self.add()
        self.path().with_name("L-001-another.md").write_text("# L-001: Another\n\nStatus: open\n")
        self.assertIn("L-001-another.md", self.refused("begin", "L-001"))

    def test_needs_must_exist(self):
        self.add()
        self.add("Second")
        self.ok("set", "L-002", "needs=l-1")
        self.assertIn("Needs: L-001\n", self.text("L-002"))
        self.assertIn("L-009", self.refused("set", "L-002", "needs=L-009"))


class Working(Case):
    def test_every_status(self):
        self.add()
        self.assertIn("start from the beginning", self.ok("begin", "L-001"))
        self.assertEqual(self.status(), "in-progress")
        self.ok("steps", "L-001", "Failing test", "Finish")
        self.assertIn("step 2 of 2: Finish", self.ok("tick", "L-001", "failing test"))

        self.ok("park", "L-001", "Round up or down?")
        self.assertEqual(self.status(), "parked")
        self.assertIn("Round up or down?", self.ok("begin", "L-001"))
        self.assertEqual(self.status(), "parked")
        self.assertIn("parked", self.refused("tick", "L-001", "Finish"))
        self.assertIn("at step 2 of 2: Finish", self.ok("begin", "L-001", "--comment", "Up"))
        self.assertEqual(self.status(), "in-progress")
        self.assertNotIn("## Open question", self.text())
        self.assertRegex(self.text(), r"Earlier question, answered:\n  > Round up or down\?\n  >\s*\n  > Answer: Up\n")

        self.assertIn("Finish", self.refused("set", "L-001", "status=implemented"))
        self.assertIn("status=implemented", self.ok("tick", "L-001", "Finish"))
        self.ok("set", "L-001", "status=implemented", "branch=bug/L-001-invoice")
        self.assertIn("Stop here", self.ok("begin", "L-001"))

        output = self.ok("begin", "L-001", "--comment", "Also for refunds")
        self.assertEqual(self.status(), "reopened")
        self.assertIn("Reopened before it was merged", output)
        self.assertNotIn("## Progress", self.text())
        self.assertIn("Also for refunds", self.text())

        self.ok("set", "L-001", "status=done")
        self.assertIn("start from the beginning", self.ok("begin", "L-001", "--comment", "Wrong again"))
        self.assertEqual(self.status(), "reopened")
        self.assertNotIn("Branch:", self.text())
        self.assertIn("step 1 of 5: Failing test", self.ok("worktree", "L-001"))
        self.assertIn("at step 1 of 5", self.ok("begin", "L-001"))

        for status in ("waiting", "declined"):
            self.ok("set", "L-001", f"status={status}")
            self.assertIn("Stop here", self.ok("begin", "L-001"))
            self.assertEqual(self.status(), status)

    def test_only_plan_holds_in_a_later_session(self):
        self.add(kind="feature")
        self.ok("begin", "L-001", "--mode", "only plan")
        self.ok("steps", "L-001", "Explore", "Agree the plan")
        self.ok("tick", "L-001", "Explore")
        self.ok("park", "L-001", "Is this plan right?")
        self.ok("begin", "L-001", "--comment", "yes")
        self.assertIn("Stop here", self.ok("approve", "L-001", "Export button"))
        self.assertEqual(self.status(), "planned")
        self.assertIn("step 3 of 4: Export button", self.ok("begin", "L-001"))
        self.assertEqual(self.status(), "in-progress")

    def test_without_only_plan_approving_goes_on(self):
        self.add(kind="feature")
        self.ok("begin", "L-001")
        self.assertIn("approve L-001", self.ok("steps", "L-001", "Agree the plan"))
        self.assertIn("approve L-001", self.refused("tick", "L-001", "Agree the plan"))
        self.assertIn("step 2 of 3: Export button", self.ok("approve", "L-001", "Export button"))
        self.assertEqual(self.status(), "in-progress")
        self.assertIn("step 2 of 2: Agree the plan", self.ok("steps", "L-001", "--flow", "replan"))
        self.ok("approve", "L-001", "Export button", "Finish")
        self.assertEqual(self.text().count("Finish"), 1)

    def test_a_tick_out_of_order_is_refused(self):
        self.add()
        self.ok("begin", "L-001")
        self.ok("steps", "L-001", "One", "Two")
        before = self.text()
        self.assertIn("'One'", self.refused("tick", "L-001", "Two"))
        self.assertEqual(self.text(), before)

    def test_new_steps_keep_the_ticked_ones(self):
        self.add()
        self.ok("begin", "L-001")
        self.ok("steps", "L-001", "One", "Two", "Three")
        self.ok("tick", "L-001", "One")
        self.ok("steps", "L-001", "Four")
        self.assertIn("## Progress\n\n- [x] One\n- [ ] Four\n", self.text())

    def test_a_step_that_was_not_done_after_all(self):
        self.add()
        self.ok("begin", "L-001")
        self.ok("steps", "L-001", "Failing test", "Cause and fix")
        self.assertIn("no ticked step", self.refused("untick", "L-001", "Failing test"))
        self.ok("tick", "L-001", "Failing test")
        self.assertIn("step 1 of 2: Failing test", self.ok("untick", "L-001", "failing test"))
        self.ok("steps", "L-001", "--flow", "diagnose")
        self.assertIn("## Progress\n\n- [ ] Diagnose\n- [ ] Same", self.text())
        self.refused("steps", "L-001")
        self.refused("steps", "L-001", "One", "--flow", "diagnose")

    def test_everything_works_from_a_worktree(self):
        worktree = self.base / "shop-copy"
        self.git("worktree", "add", "-q", str(worktree))
        self.add(cwd=worktree)
        self.ok("begin", "L-001", cwd=worktree)
        self.ok("steps", "L-001", "One", cwd=worktree / "docs")
        self.ok("tick", "L-001", "One", cwd=worktree)
        self.assertIn("- [x] One", self.text())
        self.assertFalse((worktree / "docs/issues").exists())

    def test_text_the_script_does_not_change_stays_as_it_was(self):
        original = ("# L-001: Old issue\n\nStatus: open\nType: change\nReported: 2026-12-26\n"
                    "Priority: high\n\n## Request\n\nText.\n\n## Client's words\n\n> hi\n\n"
                    "## Own heading\nNo blank line above.\n\n## Notes\n\n- 2026-12-27: a note\n")
        (self.repo / "docs/issues").mkdir()
        path = self.repo / "docs/issues/L-001-old-issue.md"
        path.write_text(original)
        self.ok("begin", "L-001")
        self.assertEqual(path.read_text(), original.replace("Status: open", "Status: in-progress"))

    def test_an_unknown_status_is_named_and_the_rest_still_listed(self):
        self.add()
        self.add("Second")
        self.path().write_text(self.text().replace("Status: open", "Status: moved to #123"))
        output = self.ok("list")
        self.assertIn("unknown status 'moved to #123'", output)
        self.assertIn("L-002  bug  Second", output)
        self.assertIn("moved to #123", self.refused("begin", "L-001"))
        self.ok("set", "L-001", "status=open")
        self.assertEqual(self.status(), "open")

    def test_unknown_fields_and_values_are_refused(self):
        self.add()
        for change in ("status=finished", "colour=red", "mode=fast", "remote=#5", "status=parked"):
            self.refused("set", "L-001", change)
        self.assertEqual(self.status(), "open")


class Flows(Case):
    def test_the_type_decides_the_first_steps(self):
        for number, (kind, first) in enumerate((("bug", "step 1 of 5: Failing test"),
                                                ("feature", "step 1 of 3: Explore"),
                                                ("change", "step 1 of 3: Explore"),
                                                ("refactor", "step 1 of 2: Find what"), ("docs", "step 1 of 2: Give"),
                                                ("question", '"<step>"')), 1):
            self.add(kind, kind=kind)
            self.ok("begin", f"L-00{number}")
            self.assertIn(first, self.ok("worktree", f"L-00{number}"))

    def test_a_refactor_is_pinned_once_and_reviewed(self):
        self.add(kind="refactor")
        self.ok("begin", "L-001")
        self.ok("worktree", "L-001")
        self.ok("tick", "L-001", "Find what depends on it")
        self.assertIn("what the plan builds", self.refused("approve", "L-001"))
        self.assertIn("step 3 of 7: Pin today's behaviour", self.ok("approve", "L-001", "Move", "Rename"))
        self.ok("tick", "L-001", "Pin today's behaviour")
        self.ok("steps", "L-001", "--flow", "replan")
        self.assertIn("step 5 of 8: Move", self.ok("approve", "L-001", "Move", "Rename"))
        self.assertIn("- [ ] Rename\n- [ ] Review\n- [ ] Finish\n", self.text())

    def test_a_new_project_from_no_commit_to_its_features(self):
        self.git("update-ref", "-d", "HEAD")
        self.add("Shop", kind="project")
        self.ok("begin", "L-001")
        self.assertIn("Settle what it is", self.ok("worktree", "L-001", "--here"))
        self.assertIn("from no commit yet", self.ok("worktree", "L-001"))
        self.ok("tick", "L-001", "Settle what it is")
        path = self.path()
        path.write_text(path.read_text().replace("## Progress", "## Plan\n\nA shop.\n\n"
                        "### Feature: Invoice list\n\nAll of them.\n\n### Feature: Export\n\n"
                        "As CSV.\n\n#### Columns\n\nThree.\n\n### Later\n\nLogin.\n\n## Progress"))
        self.assertIn("step 3 of 6: Skeleton that runs", self.ok("approve", "L-001"))
        self.assertIn("L-003: Export", self.ok("split", "L-001"))
        self.assertIn("## Plan\n\nA shop.\n\n- [L-002: Invoice list](L-002-invoice-list.md)\n"
                      "- [L-003: Export](L-003-export.md)\n\n### Later\n\nLogin.\n", self.text())
        self.assertIn("## Request\n\nAs CSV.\n\n#### Columns\n\nThree.\n", self.text("L-003"))
        self.assertIn("headings left", self.refused("split", "L-001"))
        self.assertIn("no commit yet", self.refused("batch", "L-002"))

    def test_what_a_new_projects_folder_holds(self):
        script = SCRIPT.parents[2] / "playbook/scripts/new-project.sh"

        def look(folder, **files):
            folder.mkdir(exist_ok=True)
            for name, text in files.items():
                path = folder / name.replace("__", ".")
                path.write_text(text)
            return subprocess.run([script], cwd=folder, env=self.env, text=True, check=True,
                                  capture_output=True).stdout.split("\n")[0]

        new = self.base / "new"
        self.assertEqual(look(new, LICENSE="MIT", __gitignore="x"), "empty")
        self.assertTrue((new / ".git").is_dir())
        self.assertEqual(look(new, brief__pdf="x"), "documents")
        self.assertEqual(look(new, main__py="x"), "code")
        old = self.base / "old"
        self.assertEqual(look(old, main__py="x"), "code")
        self.assertFalse((old / ".git").exists())
        self.assertEqual(look(new / "inner"), "nested")
        self.add("Shop", kind="project")
        self.assertEqual(look(self.repo), "plan")

    def test_steps_that_are_there_stay(self):
        self.add()
        self.ok("begin", "L-001")
        self.ok("worktree", "L-001")
        self.ok("tick", "L-001", "Failing test")
        self.assertIn("step 2 of 5: Cause and fix", self.ok("worktree", "L-001"))

    def test_reopened_before_merging_needs_steps_from_the_agent(self):
        self.add()
        self.ok("set", "L-001", "status=implemented")
        self.ok("begin", "L-001", "--comment", "Also for refunds")
        self.assertIn('"<what the user asked, in a few words>" "Finish"', self.ok("worktree", "L-001"))
        self.assertNotIn("## Progress", self.text())

    def test_every_step_has_a_heading_in_the_playbook(self):
        script = runpy.run_path(str(SCRIPT.with_name("flows.py")))
        first, flows = script["FIRST_STEPS"], script["FLOWS"]
        playbook = SCRIPT.parents[2] / "playbook"
        for file, steps, other in (
                ("bug.md", first["bug"] + flows["diagnose"], set()),
                ("feature.md", first["feature"] + flows["replan"] + [script["LAST_STEP"]],
                 {"Each slice"}),
                ("refactor.md", first["refactor"] + sum(script["BUILD_STEPS"]["refactor"], []),
                 {"Each step"}),
                ("docs.md", first["docs"] + [script["LAST_STEP"]], {"Each file"}),
                ("new-project.md", first["project"] + sum(script["BUILD_STEPS"]["project"], []),
                 {"Before the issue exists"})):
            headings = set(re.findall(r"^## (.+)$", (playbook / file).read_text(), re.M))
            self.assertEqual(headings - other, set(steps), f"{file} and flows.py don't match")


class Worktrees(Case):
    branch = "bug/L-001-invoice-total-ignores-the-discount"

    def setUp(self):
        super().setUp()
        self.add()
        self.ok("begin", "L-001")
        self.folder = self.repo / ".worktrees" / self.branch.replace("/", "-")

    def out(self, *arguments, cwd=None):
        return subprocess.run(["git", *arguments], cwd=cwd or self.repo, env=self.env, text=True,
                              check=True, capture_output=True).stdout.strip()

    def commit(self, name, cwd=None):
        folder = cwd or self.repo
        (folder / name).write_text(name)
        self.out("add", name, cwd=folder)
        self.out("commit", "-q", "-m", name, cwd=folder)

    def tick_all(self):
        for step in re.findall(r"^- \[ \] (.+)$", self.text(), re.M):
            self.ok("tick", "L-001", step)

    def test_a_new_branch_from_the_default_one(self):
        (self.repo / "draft.txt").write_text("mine")
        output = self.ok("worktree", "L-001")
        self.assertIn(f"Work in: {self.folder}\n", output)
        self.assertIn("not in this folder:\n  draft.txt\n\n", output)
        self.assertEqual(self.out("branch", "--show-current", cwd=self.folder), self.branch)
        self.assertRegex(self.text(), rf"Branch: {self.branch}\nStarted from: main at [0-9a-f]+\n")
        self.assertNotIn(".worktrees", self.out("status", "--porcelain"))
        self.assertIn(f"Work in: {self.folder}\n", self.ok("worktree", "L-001", cwd=self.folder))

    def test_a_removed_folder_is_added_again(self):
        self.ok("worktree", "L-001")
        self.commit("fix.txt", self.folder)
        self.out("worktree", "remove", str(self.folder))
        self.ok("worktree", "L-001")
        self.assertTrue((self.folder / "fix.txt").exists())

    def test_a_taken_name_gets_a_number(self):
        self.ok("worktree", "L-001")
        self.ok("set", "L-001", "status=done")
        self.ok("begin", "L-001", "--comment", "Wrong again")
        self.ok("worktree", "L-001")
        self.assertIn(f"Branch: {self.branch}-2\n", self.text())

    def test_a_branch_that_is_gone_stops_the_work(self):
        self.ok("worktree", "L-001")
        self.out("worktree", "remove", str(self.folder))
        self.out("branch", "-D", self.branch)
        self.assertIn("is gone", self.refused("worktree", "L-001"))

    def test_an_untouched_branch_follows_the_one_it_started_from(self):
        self.ok("worktree", "L-001")
        self.commit("new.txt")
        self.assertIn("newest commit of main", self.ok("worktree", "L-001"))
        self.assertTrue((self.folder / "new.txt").exists())
        self.assertIn(self.out("rev-parse", "--short", "HEAD"), self.text())

        (self.folder / "half-done.txt").write_text("x")
        self.commit("newer.txt")
        self.ok("worktree", "L-001")
        self.assertFalse((self.folder / "newer.txt").exists())
        self.assertTrue((self.folder / "half-done.txt").exists())

        self.commit("half-done.txt", self.folder)
        self.ok("worktree", "L-001")
        self.assertFalse((self.folder / "newer.txt").exists())

    def test_building_on_another_branch(self):
        self.ok("worktree", "L-001")
        self.out("switch", "-q", "-c", "feature/other")
        self.commit("other.txt")
        self.out("switch", "-q", "main")
        self.assertIn("no local branch", self.refused("worktree", "L-001", "--from", "nope"))
        self.ok("worktree", "L-001", "--from", "feature/other")
        self.assertIn("Started from: feature/other at", self.text())
        self.ok("worktree", "L-001")
        self.assertTrue((self.folder / "other.txt").exists())

        self.commit("work.txt", self.folder)
        self.assertIn("already has work", self.refused("worktree", "L-001", "--from", "main"))
        self.assertTrue((self.folder / "work.txt").exists())

    def test_here_creates_nothing(self):
        (self.repo / "draft.txt").write_text("mine")
        output = self.ok("worktree", "L-001", "--here")
        self.assertIn(f"Work in: {self.repo}\n", output)
        self.assertIn("Uncommitted files here:\n  draft.txt\n", output)
        self.assertIn("Branch: here\nStarted from: main at", self.text())
        self.assertFalse((self.repo / ".worktrees").exists())
        self.tick_all()
        self.ok("set", "L-001", "status=implemented")

    def test_env_files_are_copied_only_after_a_yes(self):
        (self.repo / ".git/info").mkdir(exist_ok=True)
        with open(self.repo / ".git/info/exclude", "a") as file:
            file.write(".env*\nnode_modules/\n")
        (self.repo / "api").mkdir()
        (self.repo / "api/keep.txt").write_text("x")
        self.out("add", "api/keep.txt")
        self.out("commit", "-q", "-m", "api")
        (self.repo / "node_modules/pkg").mkdir(parents=True)
        for name in (".env", "api/.env.local", "node_modules/pkg/.env"):
            (self.repo / name).write_text("KEY=1")
        output = self.ok("worktree", "L-001")
        self.assertIn("Ask the user whether to copy .env, api/.env.local into", output)
        self.assertFalse((self.folder / ".env").exists())

        self.ok("worktree", "L-001", "--env", "yes")
        self.assertTrue((self.folder / "api/.env.local").exists())
        self.assertFalse((self.folder / "node_modules").exists())
        (self.folder / ".env").write_text("KEY=2")
        self.ok("worktree", "L-001")
        self.assertEqual((self.folder / ".env").read_text(), "KEY=2")

        self.add("Second")
        self.ok("begin", "L-002")
        self.assertIn("Copied: .env, api/.env.local", self.ok("worktree", "L-002"))

    def test_jump_in_does_not_ask_about_env_files(self):
        (self.repo / ".gitignore").write_text(".env\n")
        (self.repo / ".env").write_text("KEY=1")
        self.ok("begin", "L-001", "--mode", "jump in")
        self.assertIn("Not copied: .env", self.ok("worktree", "L-001"))

    def test_implemented_needs_everything_committed(self):
        self.ok("worktree", "L-001")
        self.tick_all()
        (self.folder / "fix.txt").write_text("x")
        self.assertIn("fix.txt", self.refused("set", "L-001", "status=implemented"))
        self.commit("fix.txt", self.folder)
        self.ok("set", "L-001", "status=implemented")

    def test_a_repo_without_commits(self):
        self.out("update-ref", "-d", "HEAD")
        self.assertIn("no commits yet", self.refused("worktree", "L-001"))


class Lists(Case):
    def begin(self, number, **options):
        """Log a bug and take it to a worktree of its own."""
        self.add(f"Task {number}", **options)
        self.ok("begin", f"L-00{number}")
        self.ok("worktree", f"L-00{number}")

    def finish(self, issue):
        for step in re.findall(r"^- \[ \] (.+)$", self.text(issue), re.M):
            self.ok("tick", issue, step)
        folder = self.repo / ".worktrees" / self.branch(issue).replace("/", "-")
        (folder / f"{issue}.txt").write_text("x")
        for arguments in (["add", "."], ["commit", "-q", "-m", issue]):
            subprocess.run(["git", *arguments], cwd=folder, env=self.env, check=True)
        self.ok("set", issue, "status=implemented")

    def branch(self, issue):
        return re.search(r"^Branch: (.*)$", self.text(issue), re.M)[1]

    def groups(self, *arguments):
        """{heading: [ids]} of what `batch` prints."""
        groups = {}
        for line in self.ok("batch", *arguments).splitlines():
            if re.match(r"\S.*:$", line):
                heading = groups.setdefault(line[:-1], [])
            elif match := re.match(r"  (L-\d+)", line):
                heading.append(match[1])
        return groups

    def test_three_at_a_time_in_the_users_order(self):
        for number in range(1, 6):
            self.add(f"Task {number}")
        groups = self.groups("L-005", "L-001", "L-002", "L-003", "L-004", "L-001")
        self.assertEqual(groups, {"Start now": ["L-005", "L-001", "L-002"],
                                  "Starts when there is room": ["L-003", "L-004"]})
        groups = self.groups("L-005", "L-001", "L-002", "--at-most", "2", "--running", "L-001")
        self.assertEqual(groups["Start now"], ["L-005"])
        self.assertEqual(groups["Running"], ["L-001"])

    def test_what_can_join(self):
        self.add("Rough", kind="feature")
        self.add("Agreed", kind="feature")
        self.ok("begin", "L-002", "--mode", "only plan")
        self.ok("steps", "L-002", "--flow", "replan")
        self.ok("approve", "L-002", "One slice")
        self.add("Words", kind="question")
        self.add("On the client")
        self.ok("set", "L-004", "status=waiting")
        every = ["L-001", "L-002", "L-003", "L-004"]
        self.assertEqual(self.groups(*every),
                         {"Can't run": ["L-001", "L-003", "L-004"], "Start now": ["L-002"]})
        self.assertEqual(self.groups(*every, "--mode", "jump in")["Start now"], ["L-001", "L-002"])
        self.assertEqual(self.groups("--planned"), {"Start now": ["L-002"]})
        self.assertIn("No local file: L-009", self.ok("batch", "L-001", "L-009"))

    def test_a_task_waits_for_what_it_needs_and_builds_on_it(self):
        for number in range(1, 6):
            self.add(f"Task {number}")
        self.ok("set", "L-001", "needs=L-002")
        self.ok("set", "L-003", "needs=L-004")
        self.ok("set", "L-004", "needs=L-005")
        self.assertEqual(self.groups("L-001", "L-002", "L-003", "L-004"),
                         {"Can't run": ["L-003", "L-004"], "Start now": ["L-002"],
                          "Waits for another task": ["L-001"]})
        self.ok("begin", "L-002")
        self.ok("worktree", "L-002")
        self.finish("L-002")
        self.assertEqual(self.groups("L-001", "L-002")["Start now"], ["L-001"])
        self.ok("begin", "L-001")
        self.assertIn(f"from {self.branch('L-002')} at", self.ok("worktree", "L-001"))
        self.finish("L-001")
        self.assertEqual(self.groups("L-001", "L-002"),
                         {"Finished, in the order to merge them": ["L-002", "L-001"]})

    def test_needing_two_unmerged_branches_is_for_the_user(self):
        self.begin(1)
        self.finish("L-001")
        self.begin(2)
        self.finish("L-002")
        self.add("Task 3")
        self.ok("set", "L-003", "needs=L-001,L-002")
        self.assertIn("more than one unmerged branch", self.ok("batch", "L-003"))
        self.git("merge", "-q", self.branch("L-001"))
        self.assertEqual(self.groups("L-003"), {"Start now": ["L-003"]})

    def test_needing_each_other_ends(self):
        self.add("Task 1")
        self.add("Task 2")
        self.ok("set", "L-001", "needs=L-002")
        self.ok("set", "L-002", "needs=L-001")
        self.assertIn("Nothing is left to start", self.ok("batch", "L-001", "L-002"))

    def test_a_parked_task_holds_back_only_what_needs_it(self):
        self.begin(1)
        self.ok("park", "L-001", "Up or down?")
        self.add("Task 2")
        self.ok("set", "L-002", "needs=L-001")
        self.add("Task 3")
        self.assertEqual(self.groups("L-001", "L-002", "L-003"),
                         {"Can't run": ["L-002"], "Start now": ["L-003"],
                          "Parked, waiting for the user": ["L-001"]})

    def test_a_sub_agent_that_just_stops_parks_its_task(self):
        self.begin(1)
        self.assertEqual(self.groups("L-001"), {"Start now": ["L-001"]})
        output = self.ok("batch", "L-001", "--ended", "L-001")
        self.assertIn("stopped at the step 'Failing test'", output)
        self.assertEqual(self.status(), "parked")
        self.assertEqual(self.text().count("carry on from there"), 1)

    def test_the_main_agent_reviews(self):
        self.begin(1)
        self.ok("steps", "L-001", "--flow", "diagnose")
        self.ok("tick", "L-001", "Diagnose")
        self.ok("tick", "L-001", "Same mistake elsewhere")
        self.assertEqual(self.groups("L-001", "--ended", "L-001"), {"Review now": ["L-001"]})
        self.assertEqual(self.status(), "in-progress")

    def test_here_runs_one_and_stops_at_a_parked_one(self):
        for number in (1, 2, 3):
            self.add(f"Task {number}")
        every = ["L-001", "L-002", "L-003", "--here"]
        self.assertEqual(self.groups(*every)["Start now"], ["L-001"])
        self.ok("begin", "L-001")
        self.ok("worktree", "L-001", "--here")
        self.ok("park", "L-001", "Up or down?")
        output = self.ok("batch", *every)
        self.assertIn("Held back", output)
        self.assertIn("Nothing is left to start", output)

    def test_env_files_are_asked_about_before_anything_starts(self):
        (self.repo / ".gitignore").write_text(".env\n")
        (self.repo / ".env").write_text("KEY=1")
        self.add()
        output = self.ok("batch", "L-001")
        self.assertIn("Start nothing yet", output)
        self.assertNotIn("Start now", output)
        self.assertEqual(self.groups("L-001", "--env", "yes"), {"Start now": ["L-001"]})
        self.assertEqual(self.groups("L-001"), {"Start now": ["L-001"]})


class Dashboard(Case):
    def start(self):
        server = subprocess.Popen([sys.executable, SCRIPT, "dashboard", "--no-open", "--port", "0"],
                                  cwd=self.repo, env=self.env, text=True, stdout=subprocess.PIPE)
        self.addCleanup(server.stdout.close)
        self.addCleanup(server.wait)
        self.addCleanup(server.kill)
        self.address = server.stdout.readline().split()[-1]

    def get(self, path, **headers):
        request = urllib.request.Request(self.address + path, headers=headers)
        with urllib.request.urlopen(request, timeout=20) as answer:
            return answer.read().decode()

    def sections(self):
        found = json.loads(self.get("local"))["sections"]
        return {name: [issue["id"] for issue in issues] for name, issues in found.items() if issues}

    def test_every_status_has_its_place(self):
        for number in range(1, 9):
            self.add(f"Task {number}")
        self.ok("begin", "L-001")
        self.ok("worktree", "L-001")
        self.ok("begin", "L-002")
        self.ok("park", "L-002", "Up or <b>down</b>?")
        for issue, status in (("L-003", "implemented"), ("L-004", "planned"), ("L-005", "waiting"),
                              ("L-006", "done"), ("L-007", "declined")):
            self.ok("set", issue, f"status={status}")
        self.ok("set", "L-004", "needs=L-002")
        self.start()
        self.assertEqual({name: sorted(ids) for name, ids in self.sections().items()},
                         {"needs": ["L-002", "L-003"], "running": ["L-001"], "ready": ["L-004"],
                          "new": ["L-005", "L-008"], "done": ["L-006", "L-007"]})
        data = json.loads(self.get("local"))["sections"]
        self.assertEqual(data["running"][0]["steps"][0], [False, "Failing test"])
        self.assertEqual(data["ready"][0]["needs"], ["L-002 (parked)"])
        self.assertIn(["Open question", "Up or <b>down</b>?"], data["needs"][0]["details"])
        self.assertEqual(data["needs"][0]["command"], "/playbook L-002: <your answer>")

        self.ok("set", "L-008", "status=planned")
        self.assertIn("L-008", self.sections()["ready"])

    def test_every_closed_issue_is_sent_for_the_filter(self):
        for number in range(1, 8):
            self.add(f"Task {number}")
            self.ok("set", f"L-00{number}", "status=done")
        self.start()
        self.assertEqual(len(self.sections()["done"]), 7)

    def test_a_merged_branch_is_to_close(self):
        self.add()
        self.git("branch", "bug/fix")
        self.ok("set", "L-001", "status=implemented", "branch=bug/fix")
        self.start()
        self.assertEqual(json.loads(self.get("local"))["sections"]["needs"][0]["command"],
                         "/issues close L-001")

    def test_a_broken_file_does_not_hide_the_others(self):
        self.add()
        self.add("Second")
        self.path().write_text(self.text().replace("Status: open", "Status: odd"))
        self.path("L-002").write_text(self.text("L-002").replace("Type: bug", "Type: bug\nNeeds: L-009"))
        self.start()
        data = json.loads(self.get("local"))
        self.assertIn("unknown status 'odd'", data["unreadable"][0])
        self.assertIn("L-009", data["sections"]["new"][0]["problem"])

    def test_github_issues_are_shown_and_not_saved(self):
        tracker = self.repo / "docs/agents/issue-tracker.md"
        tracker.write_text(tracker.read_text().replace("\n\n## Local", "\nFilter: label:accepted\n\n## Local"))
        self.github()
        self.add()
        self.start()
        found = json.loads(self.get("remote"))
        self.assertEqual([issue["number"] for issue in found["issues"]], [123])
        asked = Path(f"{self.gh_data}.asked")
        self.assertIn("--search label:accepted assignee:@me", asked.read_text())
        self.get("remote?all")
        self.assertTrue(asked.read_text().endswith("--search label:accepted"))

        self.ok("link", "L-001", "123")
        self.github(comments=["Since Monday"], state="CLOSED")
        before = self.text()
        found = json.loads(self.get("remote"))
        self.assertEqual(found["news"], {"L-001": "1 new comment, it was closed"})
        self.assertEqual(found["labels"], {"L-001": ["accepted"]})
        self.assertEqual(self.text(), before)
        self.gh_data.unlink()
        self.assertIn("no network", json.loads(self.get("remote"))["problem"])

    def test_only_this_machine_can_read_it_and_nothing_can_write(self):
        self.add()
        self.start()
        self.assertIn("<!DOCTYPE html>", self.get(""))
        for path, options in (("local", {"headers": {"Host": "evil.example"}}),
                              ("local", {"method": "POST", "data": b"x"}),
                              ("dashboard.py", {}), ("../issues.py", {})):
            with self.assertRaises(urllib.error.HTTPError) as refused:
                urllib.request.urlopen(urllib.request.Request(self.address + path, **options), timeout=20)
            self.assertIn(refused.exception.code, (403, 404, 501))
            refused.exception.close()


class Remote(Case):
    def test_a_local_copy_is_made_once(self):
        self.github(comments=["Since Monday"])
        self.assertIn("--type", self.refused("begin", "123"))
        self.assertIn("Since Monday", self.ok("show", "#123"))
        self.assertFalse((self.repo / "docs/issues").exists())
        self.ok("begin", "#123", "--type", "bug")
        self.ok("begin", "123")
        self.assertEqual(self.path("123").name, "123-wrong-total.md")
        self.assertEqual(self.text("123").count("Since Monday"), 1)
        self.assertIn("- 2026-12-02T08:00Z: @sam on #123:\n  > Since Monday", self.text("123"))

    def test_both_ids_open_the_same_file(self):
        self.add()
        self.github()
        self.ok("link", "L-001", "123")
        self.assertIn("L-001 (#123)", self.ok("begin", "123"))
        self.assertEqual(len(list((self.repo / "docs/issues").glob("*.md"))), 1)
        self.add("Second")
        self.assertIn("L-001", self.refused("link", "L-002", "123"))

    def test_an_edited_description_parks_the_issue(self):
        self.github()
        self.ok("begin", "123", "--type", "bug")
        self.github(body="Something else.")
        self.assertIn("was edited", self.ok("begin", "123"))
        self.assertEqual(self.status("123"), "parked")
        self.assertIn("> It is wrong.", self.text("123"))
        self.assertIn("> Something else.", self.text("123"))
        self.assertIn("update Request or Plan", self.ok("begin", "123", "--comment", "Use the new one"))
        self.assertEqual(self.status("123"), "in-progress")

    def test_closing_it_remotely_asks_once(self):
        self.github()
        self.ok("begin", "123", "--type", "bug")
        self.github(state="CLOSED")
        self.ok("begin", "123")
        self.assertEqual(self.status("123"), "parked")
        self.ok("begin", "123", "--comment", "Carry on")
        self.ok("begin", "123")
        self.assertEqual(self.status("123"), "in-progress")

    def test_remote_text_cannot_change_the_file(self):
        self.github(body="x\n\nStatus: done\n## Progress\n- [x] All",
                    comments=["Hello\nStatus: done\n\n## Progress\n- [x] All"])
        output = self.ok("begin", "123", "--type", "bug")
        self.assertIn("no steps yet", output)
        self.assertEqual(self.status("123"), "in-progress")

    def test_posting_shows_the_draft_first(self):
        self.add()
        self.github()
        output = self.ok("post", "L-001", stdin="The total is right.")
        self.assertIn("someone/shop (public), as a new issue: Invoice total", output)
        self.assertNotIn("124", self.on_github())
        self.assertNotIn("Remote:", self.text())

    def test_posting_a_new_issue_and_then_a_comment(self):
        self.add()
        self.github()
        self.ok("post", "L-001", "--yes", stdin="The total is right.")
        self.assertEqual(self.on_github()["124"]["body"], "The total is right.")
        self.assertIn("Remote: #124\n", self.text())
        self.assertIn("a comment on #124", self.ok("post", "L-001", stdin="Fixed."))

        issues = self.on_github()
        issues["124"]["comments"].append({"author": {"login": "sam"}, "body": "From the client",
                                          "url": "x", "createdAt": "2026-12-03T09:00:00Z"})
        self.gh_data.write_text(json.dumps(issues))
        self.ok("post", "L-001", "--yes", stdin="Fixed.")
        self.assertEqual(self.on_github()["124"]["comments"][-1]["body"], "Fixed.")
        self.assertIn("From the client", self.text())
        self.assertNotIn("Fixed.", self.text())
        self.assertIn("Nothing new", self.ok("pull", "L-001"))

    def test_the_list_brings_linked_issues_up_to_date(self):
        self.github()
        self.ok("pull", "123", "--type", "bug")
        self.assertEqual(self.status("123"), "open")
        self.github(comments=["Also on refunds"])
        issues = self.on_github()
        issues["130"] = {**issues["123"], "number": 130, "title": "Dark mode"}
        self.gh_data.write_text(json.dumps(issues))
        output = self.ok("list")
        self.assertIn("Also on refunds", self.text("123"))
        self.assertIn("no local file yet:\n  #130  Dark mode\n", output)
        self.assertEqual(output.count("Wrong total"), 1)
        self.assertEqual(len(list((self.repo / "docs/issues").glob("*.md"))), 1)

        before = self.path("123").stat().st_mtime_ns
        self.ok("list")
        self.assertEqual(self.path("123").stat().st_mtime_ns, before)

    def test_the_list_notices_a_closed_issue(self):
        self.github()
        self.ok("pull", "123", "--type", "bug")
        self.github(state="CLOSED")
        self.assertIn("was closed on the remote", self.ok("list"))
        self.assertEqual(self.status("123"), "parked")

    def test_the_list_works_without_a_connection(self):
        self.add()
        output = self.ok("list")
        self.assertIn("local issues only", output)
        self.assertIn("L-001  bug", output)

    def test_without_a_connection(self):
        self.assertIn("no network", self.refused("begin", "123", "--type", "bug"))
        self.github()
        self.ok("begin", "123", "--type", "bug")
        self.gh_data.unlink()
        self.assertIn("Using the local copy", self.ok("begin", "123"))


class AnotherTracker(Case):
    remote = "jira"

    def test_the_agent_fetches_and_the_script_keeps_the_copy(self):
        self.assertIn("add --remote PROJ-12", self.refused("begin", "proj-12", "--type", "bug"))
        self.add(kind="bug")
        self.ok("add", "--remote", "PROJ-12", "--type", "bug", "--title", "Wrong total", stdin="Text")
        self.assertIn("Remote: PROJ-12", self.text("PROJ-12"))
        self.assertIn("PROJ-12  in-progress", self.ok("begin", "PROJ-12"))
        self.assertIn("can't reach jira", self.ok("list"))
        self.assertIn("link PROJ-12", self.refused("post", "PROJ-12", stdin="Fixed."))
        self.assertIn("already has a local file", self.refused(
            "add", "--remote", "PROJ-12", "--type", "bug", "--title", "x", stdin="y"))


if __name__ == "__main__":
    unittest.main()
