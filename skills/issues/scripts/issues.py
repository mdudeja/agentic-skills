#!/usr/bin/env python3
"""Keep a project's local issue files: number them, move them through their
statuses, tick their steps, give each its own git worktree, and keep them in
step with GitHub.

Run it anywhere inside the project. It always works on the main checkout, so
every worktree sees the same issues. Python 3.9+, standard library only.
"""

import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TRACKER = "docs/agents/issue-tracker.md"
DEFAULT_FOLDER = "docs/issues"

TYPES = ["bug", "change", "question", "feature", "refactor", "docs"]
MODES = ["only plan", "jump in"]
# In the order `list` shows them: what needs the user comes first.
STATUSES = ["parked", "implemented", "in-progress", "reopened", "planned",
            "open", "waiting", "done", "declined"]
ACTIVE = ["in-progress", "reopened"]
UNFINISHED = ["open", "planned", "parked"] + ACTIVE
CLOSED = ["done", "declined"]
REMOTE_LIMIT = 100
# Ends with `approve` instead of `tick`, which is where `only plan` stops the work.
PLAN_STEP = "Agree the plan"
LAST_STEP = "Finish"
# The playbook skill explains each step under a heading with the same name, in bug.md or
# feature.md. Rename a step in both places.
FIRST_STEPS = {
    "bug": ["Failing test", "Cause and fix", "Apply the fix", "Same mistake elsewhere", LAST_STEP],
    "feature": ["Explore", "Settle open questions", PLAN_STEP],
}
FIRST_STEPS["change"] = FIRST_STEPS["feature"]
# What `steps --flow` switches to.
FLOWS = {
    "diagnose": ["Diagnose", "Same mistake elsewhere", "Review", LAST_STEP],
    "replan": [PLAN_STEP],
}

FIELDS = ["Status", "Type", "Reported", "Mode", "Branch", "Started from",
          "Needs", "Extends", "Remote", "Synced", "Reopened"]
SETTABLE = ["Status", "Type", "Reported", "Mode", "Branch", "Started from",
            "Needs", "Extends"]
SECTIONS = ["Request", "Client's words", "Questions", "Plan", "Cause and fix",
            "Progress", "Open question", "Report", "Notes"]

LOCAL_ID = re.compile(r"L-(\d+)", re.I)
REMOTE_ID = re.compile(r"#?(\d+)|([A-Z][A-Z0-9]+-\d+)", re.I)
FILE_ID = re.compile(r"(L-\d+|\d+|[A-Z][A-Z0-9]+-\d+)-.*\.md")
FIELD_LINE = re.compile(r"([A-Z][A-Za-z ]*):[ \t]*(.*)")
STEP_LINE = re.compile(r"- \[([ xX])\] (.+)")


class Problem(Exception):
    """Something the caller has to know about. Printed without a traceback."""


# ---------------------------------------------------------------- small helpers


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def one_line(text):
    return " ".join(text.split())


def shorten(text, limit=100):
    text = one_line(text)
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def quote(text):
    """As a Markdown quote, so no line in it can be read as a field or heading."""
    return "\n".join(("> " + line).rstrip() for line in text.strip().splitlines())


def safe(text):
    """Indent headings, which would otherwise start a new section."""
    return re.sub(r"^(#{1,2} )", r" \1", text.strip(), flags=re.M)


def from_argument(value):
    return sys.stdin.read().strip() if value == "-" else value


def slugify(title):
    words = re.sub(r"[\W_]+", " ", title.replace("'", "").lower()).split()
    slug = ""
    for word in words:
        if slug and len(slug) + len(word) > 50:
            break
        slug = f"{slug}-{word}" if slug else word[:50]
    return slug or "issue"


def normalize_id(text):
    """'l-7' -> 'L-007', '#123' -> '123', 'proj-12' -> 'PROJ-12'."""
    text = text.strip()
    if match := LOCAL_ID.fullmatch(text):
        return f"L-{int(match[1]):03d}"
    if match := REMOTE_ID.fullmatch(text):
        return match[1] or match[2].upper()
    raise Problem(f"'{text}' is not an issue ID. IDs look like L-007, 123 or PROJ-12.")


def shown_id(issue_id):
    return f"#{issue_id}" if issue_id.isdigit() else issue_id


def command(*parts):
    words = ["python3", str(Path(__file__).resolve()), *parts]
    return " ".join(shlex.quote(word) for word in words)


def git(folder, *arguments):
    result = subprocess.run(["git", "-C", str(folder), *arguments],
                            capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def git_or_stop(folder, *arguments):
    result = subprocess.run(["git", "-C", str(folder), *arguments],
                            capture_output=True, text=True)
    if result.returncode:
        raise Problem(f"git {arguments[0]} failed: {result.stderr.strip()}")
    return result.stdout.strip()


# ------------------------------------------------------------------ issue files


class Issue:
    """One issue file. Text the script doesn't change is written back as it was."""

    def __init__(self, path, text):
        self.path = path
        parts = re.split(r"^(## .*)$", text, flags=re.M)
        self.head = parts[0].rstrip("\n").split("\n")
        self.sections = [[parts[i][3:].strip(), parts[i + 1][1:].rstrip()]
                         for i in range(1, len(parts), 2)]

    @classmethod
    def read(cls, path):
        return cls(path, path.read_text(encoding="utf-8"))

    @property
    def id(self):
        return normalize_id(FILE_ID.fullmatch(self.path.name)[1])

    @property
    def title(self):
        return re.sub(r"^# (\S+: )?", "", self.head[0])

    @property
    def label(self):
        remote = self.get("Remote")
        shown = shown_id(self.id)
        return f"{shown} ({remote})" if remote and remote != shown else shown

    @property
    def status(self):
        status = self.get("Status")
        if status not in STATUSES:
            raise Problem(f"{self.path} has the unknown status '{status}'. "
                          f"Known: {', '.join(STATUSES)}.")
        return status

    def get(self, field):
        for line in self.head[1:]:
            match = FIELD_LINE.fullmatch(line)
            if match and match[1] == field:
                return match[2].strip()
        return ""

    def set(self, field, value):
        value = one_line(value)
        rows = [(i, FIELD_LINE.fullmatch(line)) for i, line in enumerate(self.head) if i]
        rows = [(i, match[1]) for i, match in rows if match]
        for i, name in rows:
            if name == field:
                if value:
                    self.head[i] = f"{field}: {value}"
                else:
                    del self.head[i]
                return
        if not value:
            return
        earlier = FIELDS[:FIELDS.index(field)]
        after = [i for i, name in rows if name in earlier]
        self.head.insert(after[-1] + 1 if after else len(self.head), f"{field}: {value}")

    def section(self, name):
        return next((body.strip() for title, body in self.sections if title == name), "")

    def set_section(self, name, body):
        """Replace a section, add it in its usual place, or remove it when empty."""
        existing = next((s for s in self.sections if s[0] == name), None)
        if existing and body:
            existing[1] = "\n" + body.strip("\n")
        elif existing:
            self.sections.remove(existing)
        elif body:
            later = SECTIONS[SECTIONS.index(name) + 1:]
            place = next((i for i, s in enumerate(self.sections) if s[0] in later),
                         len(self.sections))
            self.sections.insert(place, [name, "\n" + body.strip("\n")])

    def add_note(self, text, when=None):
        """One line stays on the note's line. More goes under it as a quote."""
        text = text.strip()
        if "\n" in text:
            first, rest = text.split("\n", 1)
            text = first + "\n" + re.sub("^", "  ", quote(rest), flags=re.M)
        notes = self.section("Notes")
        self.set_section("Notes", f"{notes}\n- {when or now()}: {text}".strip("\n"))

    @property
    def steps(self):
        matches = map(STEP_LINE.fullmatch, self.section("Progress").splitlines())
        return [(match[1] != " ", match[2].strip()) for match in matches if match]

    @steps.setter
    def steps(self, steps):
        self.set_section("Progress", "\n".join(
            f"- [{'x' if ticked else ' '}] {one_line(name)}" for ticked, name in steps))

    @property
    def current_step(self):
        """The first unticked step, as (number, name)."""
        for number, (ticked, name) in enumerate(self.steps, 1):
            if not ticked:
                return number, name
        return None

    def save(self):
        text = "\n".join(self.head).rstrip("\n") + "\n"
        for name, body in self.sections:
            text += f"\n## {name}\n{body.rstrip()}\n"
        if self.path.exists() and self.path.read_text(encoding="utf-8") == text:
            return
        # Replace the file in one go, so a reader never sees half of it.
        handle, temporary = tempfile.mkstemp(dir=self.path.parent, prefix=".issue-")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as file:
                file.write(text)
            os.chmod(temporary, self.path.stat().st_mode & 0o777 if self.path.exists() else 0o644)
            os.replace(temporary, self.path)
        except BaseException:
            os.unlink(temporary)
            raise


class Log:
    """The project's folder of issue files, and its settings."""

    def __init__(self):
        self.root = self.find_root()
        tracker = self.root / TRACKER
        text = tracker.read_text(encoding="utf-8") if tracker.exists() else ""
        settings = re.search(r"^## Settings[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
        self.settings = dict(FIELD_LINE.findall(settings[1])) if settings else {}
        self.folder = self.root / (self.settings.get("Folder") or DEFAULT_FOLDER)

    @staticmethod
    def find_root():
        here = Path.cwd()
        own, shared = (git(here, "rev-parse", "--path-format=absolute", kind)
                       for kind in ("--git-dir", "--git-common-dir"))
        if own and own == shared:
            return Path(git(here, "rev-parse", "--show-toplevel") or here)
        if own:  # In a linked worktree. The main checkout is listed first.
            first = git(here, "worktree", "list", "--porcelain").splitlines()[0]
            return Path(first.removeprefix("worktree "))
        return next((folder for folder in [here, *here.parents]
                     if (folder / TRACKER).exists()), here)

    @property
    def github(self):
        """'owner/repo' when the remote tracker is GitHub."""
        remote = self.settings.get("Remote", "")
        if remote:
            kind, _, name = remote.partition(" ")
            return name.strip() if kind.lower() == "github" else None
        url = git(self.root, "remote", "get-url", "origin") or ""
        match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", url)
        return match[1] if match else None

    def require_setup(self):
        if "Folder" not in self.settings and not self.folder.is_dir():
            raise Problem(f"This project has no issue log yet. Follow setup.md in the issues "
                          f"skill first ({Path(__file__).resolve().parent.parent / 'setup.md'}).")

    @contextlib.contextmanager
    def locked(self):
        """One writer at a time. Locks the folder itself, so no lock file is left."""
        self.require_setup()
        self.folder.mkdir(parents=True, exist_ok=True)
        handle = os.open(self.folder, os.O_RDONLY)
        try:
            fcntl.flock(handle, fcntl.LOCK_EX)
            yield
        finally:
            os.close(handle)

    def issues(self):
        if not self.folder.is_dir():
            return []
        return [Issue.read(path) for path in sorted(self.folder.glob("*.md"))
                if FILE_ID.fullmatch(path.name)]

    def find(self, issue_id):
        """The issue with this ID, or linked to it. None when there isn't one."""
        found = [issue for issue in self.issues()
                 if issue_id in (issue.id, issue.get("Remote").lstrip("#"))]
        if len(found) > 1:
            raise Problem(f"More than one file has the ID {shown_id(issue_id)}. "
                          "Ask the user which to renumber:\n"
                          + "\n".join(f"  {issue.path}" for issue in found))
        return found[0] if found else None

    def get(self, issue_id):
        issue = self.find(issue_id)
        if not issue:
            raise Problem(f"There is no local issue {shown_id(issue_id)} in {self.folder}.")
        return issue

    def create(self, title, kind, reported, request, issue_id=None):
        """Call it with the log locked, because it picks the next number."""
        if not issue_id:
            numbers = [int(match[1]) for issue in self.issues()
                       if (match := LOCAL_ID.fullmatch(issue.id))]
            issue_id = f"L-{max(numbers, default=0) + 1:03d}"
        title = one_line(title)
        issue = Issue(self.folder / f"{issue_id}-{slugify(title)}.md",
                      f"# {shown_id(issue_id)}: {title}\n")
        issue.head.append("")
        issue.set("Status", "open")
        issue.set("Type", kind)
        issue.set("Reported", reported)
        if not LOCAL_ID.fullmatch(issue_id):
            issue.set("Remote", shown_id(issue_id))
        issue.set_section("Request", request)
        return issue


# --------------------------------------------------------------- remote tracker


class Unreachable(Exception):
    pass


def gh(*arguments, stdin=None):
    try:
        result = subprocess.run(["gh", *arguments], input=stdin, capture_output=True,
                                text=True, timeout=30)
    except FileNotFoundError:
        raise Unreachable("the gh command isn't installed")
    except subprocess.TimeoutExpired:
        raise Unreachable("GitHub didn't answer within 30 seconds")
    if result.returncode:
        raise Unreachable(shorten(result.stderr, 200) or "gh failed")
    return result.stdout.strip()


def fetch(log, remote_id):
    """The issue as GitHub has it now."""
    return json.loads(gh("issue", "view", remote_id, "--repo", log.github, "--json",
                         "number,title,state,body,comments,createdAt,author,url"))


def by_hand(issue_id):
    return (f"{shown_id(issue_id)} is not on GitHub, so this script can't fetch it. "
            f"Fetch it the way {TRACKER} says")


def author(item):
    return "@" + ((item.get("author") or {}).get("login") or "unknown")


def fingerprint(remote):
    body = (remote["body"] or "").replace("\r\n", "\n").strip()
    return hashlib.sha256(body.encode()).hexdigest()[:6]


def newer_comments(issue, remote):
    last = (issue.get("Synced").split() or [""])[0]
    return [comment for comment in remote["comments"] if comment["createdAt"] > last]


def add_comments(issue, comments):
    for comment in comments:
        when = comment["createdAt"][:16] + "Z"
        issue.add_note(f"{author(comment)} on {issue.get('Remote')}:\n{comment['body'] or ''}", when)


def mark_synced(issue, remote):
    last = max([remote["createdAt"]] + [c["createdAt"] for c in remote["comments"]])
    closed = " closed" if remote["state"].upper() == "CLOSED" else ""
    issue.set("Synced", f"{last} {fingerprint(remote)}{closed}")


def take_in(issue, remote, posted=None):
    """Copy what is new into the issue, except the comment just posted from it.
    Returns what the user has to decide on."""
    before = issue.get("Synced").split()
    name = issue.get("Remote")
    comments = [c for c in newer_comments(issue, remote) if not posted or c["url"] != posted]
    add_comments(issue, comments)
    if comments:
        print(f"New on {name}: {len(comments)} comment(s), added to Notes.")

    decide = []
    if len(before) > 1 and before[1] != fingerprint(remote):
        issue.add_note(f"The description on {name} was edited. It now says:\n{remote['body'] or ''}")
        print(f"New on {name}: the description was edited. The new text is in Notes.")
        decide.append(f"The description on {name} was edited (new text in Notes). "
                      "What should change in the request?")
    if remote["state"].upper() == "CLOSED" and "closed" not in before:
        print(f"New on {name}: it was closed.")
        decide.append(f"{name} was closed on the remote. Carry on with the work, or stop?")
    mark_synced(issue, remote)
    return decide


def fetch_for(log, issue):
    """What the remote has for a local issue, or None after saying why not."""
    remote_id = issue.get("Remote").lstrip("#")
    if not remote_id:
        return None
    if not log.github or not remote_id.isdigit():
        print(f"{by_hand(remote_id)}, and add anything new to Notes.")
        return None
    try:
        return fetch(log, remote_id)
    except Unreachable as reason:
        print(f"Couldn't check {issue.get('Remote')} for news: {reason}. Using the local copy.")
        return None


# --------------------------------------------------------------------- commands


def park_issue(issue, question):
    asked = issue.section("Open question")
    issue.set("Status", "parked")
    issue.set_section("Open question", f"{asked}\n\n{safe(question)}".strip())


def park_for(issue, decide):
    """Park for news from the remote, unless the work is finished anyway."""
    if decide and issue.status in UNFINISHED:
        park_issue(issue, "\n".join(decide))
        return True
    return False


def print_step(issue):
    """Where the work stands, and the command that moves it on."""
    if step := issue.current_step:
        number, name = step
        print(f"{issue.label}  step {number} of {len(issue.steps)}: {name}")
        print(f"File: {issue.path}")
        if issue.get("Mode"):
            print(f"Mode: {issue.get('Mode')}")
        if name == PLAN_STEP:
            print(f"When the user approves: {command('approve', issue.id)} \"<slice>\" \"<slice>\" …")
        else:
            print(f"When done: {command('tick', issue.id, name)}")
    else:
        print(f"{issue.label}  all {len(issue.steps)} steps are done.")
        print(f"File: {issue.path}")
        print(f"Next: {command('set', issue.id, 'status=implemented')}")


def require_active(issue):
    if issue.status not in ACTIVE:
        raise Problem(f"{issue.label} is {issue.status}, so its steps can't change. "
                      f"Run this first: {command('begin', issue.id)}")


def do_add(log, options):
    request = "" if sys.stdin.isatty() else sys.stdin.read().strip()
    if not request:
        raise Problem("Pass the request on standard input.")
    remote_id = normalize_id(options.remote) if options.remote else None
    if remote_id and LOCAL_ID.fullmatch(remote_id):
        raise Problem("--remote takes the ID on the remote tracker, not a local one.")
    with log.locked():
        if remote_id and (existing := log.find(remote_id)):
            raise Problem(f"{shown_id(remote_id)} already has a local file: {existing.path}")
        issue = log.create(options.title, options.type,
                           options.reported or datetime.date.today().isoformat(),
                           safe(request), remote_id)
        for field in ("Needs", "Extends"):
            if value := getattr(options, field.lower()):
                issue.set(field, known_ids(log, value))
        issue.save()
    print(f"{issue.label}: {issue.title}\nFile: {issue.path}")


def do_show(log, options):
    issue = log.find(options.id)
    if issue:
        print(f"File: {issue.path}\n")
        print(issue.path.read_text(encoding="utf-8").rstrip())
        remote = fetch_for(log, issue)
        for comment in newer_comments(issue, remote) if remote else []:
            print(f"\nNot copied yet, {author(comment)} on {comment['createdAt']}:\n"
                  f"{quote(comment['body'] or '')}")
        return
    if LOCAL_ID.fullmatch(options.id):
        log.get(options.id)
    if not log.github or not options.id.isdigit():
        raise Problem(by_hand(options.id) + ".")
    remote = fetch(log, options.id)
    print(f"#{options.id}: {remote['title']}\n{remote['state'].lower()}, from {author(remote)}, "
          f"{remote['url']}\nNo local copy.\n\n{quote(remote['body'] or '(no description)')}")
    for comment in remote["comments"]:
        print(f"\n{author(comment)} on {comment['createdAt']}:\n{quote(comment['body'] or '')}")


def refresh(log):
    """Bring the linked local issues up to date. Returns the open remote ones
    without a local file, as (number, title)."""
    if not log.github:
        tracker = log.settings.get("Remote", "none")
        if tracker.lower() != "none":
            print(f"This script can't reach {tracker}. "
                  f"List its open issues too, the way {TRACKER} says.\n")
        return []
    issues = log.issues()
    linked = {issue.get("Remote").lstrip("#"): issue.id for issue in issues}
    follow = [issue.get("Remote").lstrip("#") for issue in issues
              if issue.get("Remote") and issue.get("Status") in STATUSES
              and issue.get("Status") not in CLOSED]
    try:
        with ThreadPoolExecutor(8) as pool:
            fetched = pool.map(lambda number: fetch(log, number), follow)
            listed = json.loads(gh("issue", "list", "--repo", log.github, "--state", "open",
                                   "--limit", str(REMOTE_LIMIT), "--json", "number,title"))
            fetched = list(fetched)
    except Unreachable as reason:
        print(f"Couldn't check GitHub: {reason}. These are the local issues only.\n")
        return []
    if fetched:
        with log.locked():
            for number, remote in zip(follow, fetched):
                issue = log.get(number)
                park_for(issue, take_in(issue, remote))
                issue.save()
    if len(listed) == REMOTE_LIMIT:
        print(f"GitHub has more open issues. Only the newest {REMOTE_LIMIT} were checked.")
    return [(i["number"], i["title"]) for i in listed if str(i["number"]) not in linked]


def do_list(log, options):
    remote_only = refresh(log)
    groups, unreadable = {status: [] for status in STATUSES}, []
    for issue in log.issues():
        try:
            groups[issue.status].append(issue)
        except Problem as problem:
            unreadable.append(str(problem))
    for status in [options.status] if options.status else STATUSES:
        issues = groups[status]
        if not issues:
            continue
        if status in CLOSED and not options.status:
            print(f"{status}: {len(issues)} (list them with --status {status})\n")
            continue
        print(f"{status}:")
        for issue in issues:
            line = f"  {issue.label}  {issue.get('Type')}  {issue.title}"
            if status in ACTIVE and (step := issue.current_step):
                line += f"  [{step[0]} of {len(issue.steps)}: {step[1]}]"
            if needs := issue.get("Needs"):
                line += f"  (needs {needs})"
            print(line)
            if status == "parked":
                print(f"      {shorten(issue.section('Open question'), 200)}")
        print()
    if remote_only and options.status in (None, "open"):
        print("open on GitHub, no local file yet:")
        for number, title in remote_only:
            print(f"  #{number}  {one_line(title)}")
        print()
    if not any(groups.values()) and not unreadable:
        print(f"No local issues in {log.folder}.")
    for problem in unreadable:
        print(f"Can't read: {problem}")


def copy_remote(log, options):
    """Make the local copy of a GitHub issue. Returns what the user has to decide on."""
    if not log.github or not options.id.isdigit():
        raise Problem(f"{by_hand(options.id)}, then make the local copy: "
                      f"{command('add', '--remote', options.id)} --type … --title …")
    if not options.type:
        raise Problem(f"{shown_id(options.id)} has no local copy yet. "
                      f"Add --type to say what it is: {', '.join(TYPES)}.")
    remote = fetch(log, options.id)
    with log.locked():
        if log.find(options.id):  # Another agent was faster.
            return []
        issue = log.create(remote["title"], options.type,
                           f"{remote['createdAt'][:10]}, GitHub, {author(remote)}",
                           quote(remote["body"] or "(no description)"), options.id)
        decide = take_in(issue, remote)
        issue.save()
    print(f"Made a local copy of {issue.label}.")
    return decide


def do_begin(log, options):
    comment = from_argument(options.comment) if options.comment else ""
    decide = []
    issue = log.find(options.id)
    if not issue and LOCAL_ID.fullmatch(options.id):
        log.get(options.id)
    remote = None
    if issue:
        issue.status  # Stops here if it is unknown.
        remote = fetch_for(log, issue)
    else:
        decide = copy_remote(log, options)

    with log.locked():
        issue = log.get(options.id)
        if remote:
            decide += take_in(issue, remote)
        if options.mode:
            issue.set("Mode", options.mode)
        if options.type:
            issue.set("Type", options.type)
        carries_on = decide_start(issue, comment)
        if park_for(issue, decide):
            carries_on = False
        issue.save()

    if carries_on:
        if comment:
            print("Saved in Notes. If it changes what was asked or planned, "
                  "update Request or Plan in the file before going on.")
        print_start(issue)
    else:
        print_stop(issue)


def decide_start(issue, comment):
    """The status table: move the issue on, and say whether work carries on."""
    status = issue.status
    if status in ("waiting", "declined"):
        if comment:
            issue.add_note(comment)
        return False
    if status in ("parked", "implemented", "done") and not comment:
        return False

    if status == "parked":
        question = issue.section("Open question")
        issue.add_note(f"Earlier question, answered:\n{question}\n\nAnswer: {comment}")
        issue.set_section("Open question", "")
        issue.set("Status", "in-progress")
    elif status in ("implemented", "done"):
        if status == "done":
            if branch := issue.get("Branch"):
                issue.add_note(f"Merged earlier from {branch}.")
            issue.set("Branch", "")
            issue.set("Started from", "")
        issue.add_note(f"Reopened: {comment}" if "\n" not in comment else f"Reopened:\n{comment}")
        when = "after" if status == "done" else "before"
        issue.set("Reopened", f"{now()}, {when} merging: {shorten(comment)}")
        issue.steps = []
        issue.set("Status", "reopened")
    else:
        if comment:
            issue.add_note(comment)
        if status in ("open", "planned"):
            issue.set("Status", "in-progress")
    return True


def reopened_unmerged(issue):
    """Its steps depend on what the user asked for, so the script can't choose them."""
    return "before merging" in issue.get("Reopened")


def print_start(issue):
    if step := issue.current_step:
        print(f"{issue.label}  {issue.status}, at step {step[0]} of {len(issue.steps)}: {step[1]}")
    elif issue.steps:
        print(f"{issue.label}  {issue.status}, all {len(issue.steps)} steps are done.")
    else:
        print(f"{issue.label}  {issue.status}, no steps yet.")
        if reopened_unmerged(issue):
            print("Reopened before it was merged: do what the user asked, then finish.")
        else:
            print("Nothing is done yet: start from the beginning.")
    print(f"File: {issue.path}\nType: {issue.get('Type')}")
    if issue.get("Mode"):
        print(f"Mode: {issue.get('Mode')}")
    print(f"Next: {command('worktree', issue.id)}")


def print_stop(issue):
    status = issue.status
    print(f"{issue.label}  {status}. Stop here.\nFile: {issue.path}")
    if status == "parked":
        print(f"\nWaiting for the user:\n{issue.section('Open question')}\n\n"
              f"With their answer: {command('begin', issue.id, '--comment')} \"<answer>\"")
    elif status in ("implemented", "done"):
        print(f"\n{issue.section('Report') or 'It has no report.'}\n\n"
              f"To reopen it: {command('begin', issue.id, '--comment')} \"<what to change>\"")
    else:
        print(f"To take it up again: {command('set', issue.id, 'status=open')}")


def default_branch(root):
    remote = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD") or ""
    for branch in (remote.removeprefix("origin/"), "main", "master"):
        if branch and git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"):
            return branch
    raise Problem("Can't tell which branch is the default one. Ask the user, then pass it as --from.")


def worktree_of(root, branch):
    """The folder where a branch is checked out, if any."""
    folder = None
    for line in git_or_stop(root, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            folder = Path(line.removeprefix("worktree "))
        elif line == f"branch refs/heads/{branch}":
            return folder
    return None


def changed_files(folder, leave_out=None):
    """Uncommitted files, new ones included."""
    lines = (git(folder, "-c", "core.quotePath=false", "status", "--porcelain",
                 "--untracked-files=all") or "").splitlines()
    files = [line.split(maxsplit=1)[1] for line in lines]
    return [f for f in files if not (leave_out and (folder / f).is_relative_to(leave_out))]


def print_files(files, limit=20):
    for file in files[:limit]:
        print(f"  {file}")
    if len(files) > limit:
        print(f"  and {len(files) - limit} more")


def require_committed(log, issue):
    branch = issue.get("Branch")
    folder = worktree_of(log.root, branch) if branch and branch != "here" else None
    if folder and (files := changed_files(folder, log.folder)):
        raise Problem(f"{issue.label} has uncommitted files in {folder}. Commit them first:\n"
                      + "\n".join(f"  {file}" for file in files))


def open_worktree(log, issue, base):
    """The issue's own worktree, on its own branch. Creates what is missing."""
    root, branch = log.root, issue.get("Branch")
    if base and not git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{base}"):
        raise Problem(f"There is no local branch {base}.")
    git_or_stop(root, "worktree", "prune")

    if branch:
        if not git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"):
            raise Problem(f"The branch {branch} of {issue.label} is gone. Ask the user what "
                          f"happened to it. To start over: {command('set', issue.id, 'branch=')}")
        folder = worktree_of(root, branch)
        if not folder:
            folder = root / ".worktrees" / branch.replace("/", "-")
            git_or_stop(root, "worktree", "add", str(folder), branch)
        move_to_newest(issue, folder, base)
        return folder

    base = base or default_branch(root)
    name = f"{issue.get('Type')}/{issue.path.stem}"
    number, branch = 1, name
    while (git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}")
           or (root / ".worktrees" / branch.replace("/", "-")).exists()):
        number += 1
        branch = f"{name}-{number}"
    folder = root / ".worktrees" / branch.replace("/", "-")

    exclude = Path(git_or_stop(root, "rev-parse", "--path-format=absolute",
                               "--git-common-dir")) / "info/exclude"
    hidden = exclude.read_text() if exclude.exists() else ""
    if ".worktrees/" not in hidden.splitlines():
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_text(hidden + ("" if hidden.endswith("\n") or not hidden else "\n")
                           + ".worktrees/\n")
    git_or_stop(root, "worktree", "add", "-b", branch, str(folder), base)
    issue.set("Branch", branch)
    issue.set("Started from", f"{base} at {git_or_stop(folder, 'rev-parse', '--short', 'HEAD')}")
    return folder


def move_to_newest(issue, folder, base):
    """While a branch has no work on it, keep it at the tip of what it started from."""
    old_base, _, start = issue.get("Started from").rpartition(" at ")
    head = git_or_stop(folder, "rev-parse", "HEAD")
    untouched = start and head.startswith(start) and not changed_files(folder)
    if base and base != old_base and not untouched:
        raise Problem(f"{issue.get('Branch')} already has work on it, so it can't move to {base}. "
                      "Ask the user.")
    base = base or old_base
    tip = git(folder, "rev-parse", "--verify", "--quiet", f"refs/heads/{base}")
    if untouched and tip:
        if tip != head:
            git_or_stop(folder, "reset", "--hard", "--quiet", tip)
            print(f"Moved {issue.get('Branch')} to the newest commit of {base}.")
        issue.set("Started from", f"{base} at {git_or_stop(folder, 'rev-parse', '--short', 'HEAD')}")


def copy_env_files(log, issue, folder, answer):
    """Copy ignored .env files into a worktree, if the user agreed to it."""
    if answer:
        git_or_stop(log.root, "config", "issues.copyEnv", answer)
    ignored = git(log.root, "-c", "core.quotePath=false", "ls-files", "--others", "--ignored",
                  "--exclude-standard", "--directory") or ""
    missing = [file for file in ignored.splitlines()
               if re.fullmatch(r"\.env(\..+)?", Path(file).name) and not file.endswith("/")
               and not (folder / file).exists()]
    if not missing:
        return
    answer = git(log.root, "config", "--get", "issues.copyEnv")
    if answer == "yes":
        for file in missing:
            (folder / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(log.root / file, folder / file)
        print(f"Copied: {', '.join(missing)}")
    elif answer or issue.get("Mode"):
        print(f"Not copied: {', '.join(missing)}")
    else:
        print(f"Ask the user whether to copy {', '.join(missing)} into this project's worktrees. "
              f"Then run: {command('worktree', issue.id, '--env')} yes (or no)")


def do_worktree(log, options):
    in_git = git(log.root, "rev-parse", "--git-dir")
    if in_git and not git(log.root, "rev-parse", "--verify", "--quiet", "HEAD"):
        raise Problem("This repo has no commits yet, and a worktree starts from one. "
                      "Ask the user to make the first commit.")
    if not in_git and not options.here:
        raise Problem("This project isn't a git repository, so it can't have worktrees. "
                      f"To work in it directly: {command('worktree', options.id, '--here')}")
    with log.locked():
        issue = log.get(options.id)
        require_active(issue)
        branch = issue.get("Branch")
        if options.here and branch not in ("", "here"):
            raise Problem(f"{issue.label} already has the branch {branch}. Ask the user.")
        here = options.here or branch == "here"
        if here:
            folder = Path(git(Path.cwd(), "rev-parse", "--show-toplevel") or log.root)
            issue.set("Branch", "here")
            if in_git and not issue.get("Started from"):
                current = git(folder, "branch", "--show-current") or "a detached commit"
                issue.set("Started from", f"{current} at {git(folder, 'rev-parse', '--short', 'HEAD')}")
        else:
            folder = open_worktree(log, issue, options.base)
        if not issue.steps and not reopened_unmerged(issue):
            issue.steps = [(False, name) for name in FIRST_STEPS.get(issue.get("Type"), [])]
        issue.save()

    print(f"Work in: {folder}")
    print(f"Branch: {issue.get('Branch')}, from {issue.get('Started from')}")
    if not here:
        copy_env_files(log, issue, folder, options.env)
    if in_git and (files := changed_files(folder if here else log.root, log.folder)):
        print("Uncommitted files here:" if here else
              "Uncommitted in the main checkout, so not in this folder:")
        print_files(files)
    print()
    if issue.steps:
        print_step(issue)
    elif reopened_unmerged(issue):
        print(f"Next: {command('steps', issue.id)} \"<what the user asked, in a few words>\" "
              f"\"{LAST_STEP}\"")
    else:
        print(f"Next: {command('steps', issue.id)} \"<step>\" \"<step>\" …")


def do_steps(log, options):
    if bool(options.flow) == bool(options.steps):
        raise Problem("Pass either the steps or --flow.")
    names = FLOWS[options.flow] if options.flow else options.steps
    with log.locked():
        issue = log.get(options.id)
        require_active(issue)
        issue.steps = [s for s in issue.steps if s[0]] + [(False, name) for name in names]
        issue.save()
    print_step(issue)


def do_tick(log, options):
    with log.locked():
        issue = log.get(options.id)
        require_active(issue)
        step = issue.current_step
        if not step:
            raise Problem(f"{issue.label} has no unticked step.")
        number, name = step
        if one_line(options.step).casefold() != name.casefold():
            raise Problem(f"'{options.step}' is not the current step of {issue.label}. "
                          f"Step {number} of {len(issue.steps)} is '{name}'.")
        if name == PLAN_STEP:
            raise Problem(f"This step ends when the user approves the plan: "
                          f"{command('approve', issue.id)} \"<slice>\" \"<slice>\" …")
        issue.steps = [(True, n) if i == number else (t, n)
                       for i, (t, n) in enumerate(issue.steps, 1)]
        issue.save()
    print_step(issue)


def do_untick(log, options):
    """A ticked step turned out not to be done."""
    with log.locked():
        issue = log.get(options.id)
        require_active(issue)
        name = one_line(options.step).casefold()
        if (True, name) not in [(t, n.casefold()) for t, n in issue.steps]:
            raise Problem(f"{issue.label} has no ticked step '{options.step}'.")
        issue.steps = [(t and n.casefold() != name, n) for t, n in issue.steps]
        issue.save()
    print_step(issue)


def do_approve(log, options):
    """The user approved the plan. `only plan` ends here, anything else goes on."""
    with log.locked():
        issue = log.get(options.id)
        require_active(issue)
        step = issue.current_step
        done = [s for s in issue.steps if s[0]] + ([(True, step[1])] if step else [])
        slices = [s for s in options.steps if one_line(s).casefold() != LAST_STEP.casefold()]
        issue.steps = done + [(False, name) for name in slices + [LAST_STEP]]
        only_plan = issue.get("Mode") == "only plan"
        if only_plan:
            issue.set("Status", "planned")
            issue.set("Mode", "")
        issue.save()
    if only_plan:
        print(f"{issue.label}  planned. Stop here: the user asked for only the plan.\n"
              f"File: {issue.path}\nTo build it later: {command('begin', issue.id)}")
    else:
        print_step(issue)


def do_park(log, options):
    question = from_argument(options.question)
    with log.locked():
        issue = log.get(options.id)
        if issue.status not in UNFINISHED:
            raise Problem(f"{issue.label} is {issue.status}, so there is nothing to park.")
        park_issue(issue, question)
        issue.save()
    print_stop(issue)


def known_ids(log, value):
    ids = [normalize_id(part) for part in value.split(",")]
    return ", ".join(shown_id(log.get(i).id) for i in ids)


def do_set(log, options):
    changes = {}
    for assignment in options.fields:
        name, equals, value = assignment.partition("=")
        field = name.strip().replace("-", " ").capitalize()
        if not equals or field not in SETTABLE:
            raise Problem(f"Can't set '{assignment}'. Write it as field=value, with one of: "
                          + ", ".join(f.lower().replace(" ", "-") for f in SETTABLE) + ".")
        changes[field] = value.strip()
    for field, allowed in (("Status", STATUSES), ("Type", TYPES), ("Mode", MODES + [""])):
        if field in changes and changes[field] not in allowed:
            raise Problem(f"Unknown {field.lower()} '{changes[field]}'. "
                          f"Known: {', '.join(filter(None, allowed))}.")
    status = changes.get("Status")
    if status == "parked":
        raise Problem(f"Parking needs a question: {command('park', options.id)} \"<question>\"")

    with log.locked():
        issue = log.get(options.id)
        if status == "implemented" and issue.current_step:
            raise Problem(f"{issue.label} still has unticked steps, first "
                          f"'{issue.current_step[1]}'.")
        if status == "implemented":
            require_committed(log, issue)
        for field in ("Needs", "Extends"):
            if changes.get(field):
                changes[field] = known_ids(log, changes[field])
        if status and (question := issue.section("Open question")):
            issue.add_note(f"Left unanswered:\n{question}")
            issue.set_section("Open question", "")
        if status in ("implemented", "done", "declined"):
            changes.setdefault("Mode", "")
        for field, value in changes.items():
            issue.set(field, value)
        if options.note:
            issue.add_note(from_argument(options.note))
        issue.save()
    print(f"{issue.label}  {issue.status}\nFile: {issue.path}")


def do_pull(log, options):
    issue = log.find(options.id)
    if not issue and not LOCAL_ID.fullmatch(options.id):
        decide = copy_remote(log, options)
        with log.locked():
            issue = log.get(options.id)
            park_for(issue, decide)
            issue.save()
        print(f"File: {issue.path}")
        return
    issue = log.get(options.id)
    if not issue.get("Remote"):
        print(f"{issue.label} isn't on a remote tracker, so there is nothing to pull.\n"
              f"File: {issue.path}")
        return
    remote = fetch_for(log, issue)
    if not remote:
        return
    with log.locked():
        issue = log.get(options.id)
        before = issue.get("Synced")
        parked = park_for(issue, take_in(issue, remote))
        issue.save()
    if parked:
        print_stop(issue)
        return
    if before == issue.get("Synced"):
        print(f"Nothing new on {issue.get('Remote')}.")
    print(f"File: {issue.path}")


def do_post(log, options):
    draft = "" if sys.stdin.isatty() else sys.stdin.read().strip()
    if not draft:
        raise Problem("Pass the text to post on standard input.")
    issue = log.get(options.id)
    linked = issue.get("Remote").lstrip("#")
    if not log.github or (linked and not linked.isdigit()):
        raise Problem(f"This script can only post to GitHub. Post it the way {TRACKER} says, "
                      f"then: {command('link', issue.id)} <remote id>")
    title = one_line(options.title or issue.title)
    if not options.yes:
        seen_by = json.loads(gh("repo", "view", log.github, "--json", "visibility"))["visibility"]
        what = f"a comment on #{linked}" if linked else f"a new issue: {title}"
        print(f"Nothing is posted yet. This would post to {log.github} ({seen_by.lower()}), "
              f"as {what}\n\n{quote(draft)}\n\n"
              "Show this to the user. Once they agree, run the same command with --yes.")
        return

    if linked:
        posted = gh("issue", "comment", linked, "--repo", log.github, "--body-file", "-", stdin=draft)
    else:
        posted = gh("issue", "create", "--repo", log.github, "--title", title,
                    "--body-file", "-", stdin=draft)
        linked = posted.rstrip("/").rsplit("/", 1)[-1]
        # Saved before anything else can fail, so it is never posted twice.
        with log.locked():
            issue = log.get(options.id)
            issue.set("Remote", f"#{linked}")
            issue.save()
    print(f"Posted: {posted}")
    remote = fetch(log, linked)
    with log.locked():
        issue = log.get(options.id)
        parked = park_for(issue, take_in(issue, remote, posted))
        issue.save()
    if parked:
        print_stop(issue)


def do_link(log, options):
    remote_id = normalize_id(options.remote)
    if LOCAL_ID.fullmatch(remote_id):
        raise Problem("Link to the ID on the remote tracker, not a local one.")
    remote = fetch(log, remote_id) if log.github and remote_id.isdigit() else None
    with log.locked():
        issue = log.get(options.id)
        other = log.find(remote_id)
        if other and other.path != issue.path:
            raise Problem(f"{shown_id(remote_id)} already belongs to {other.path}.")
        linked = issue.get("Remote")
        if linked and linked != shown_id(remote_id):
            raise Problem(f"{issue.label} is already linked to {linked}.")
        issue.set("Remote", shown_id(remote_id))
        if remote:
            park_for(issue, take_in(issue, remote))
        issue.save()
    print(f"{issue.label}  {issue.status}, linked.\nFile: {issue.path}")


# ------------------------------------------------------------------------- main


def parse(arguments):
    parser = argparse.ArgumentParser(prog="issues.py", description="Keep a project's local issues.")
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name, run, help_text, with_id=True):
        sub = commands.add_parser(name, help=help_text, description=help_text)
        sub.set_defaults(run=run)
        if with_id:
            sub.add_argument("id", help="L-007, 123 or PROJ-12")
        return sub

    sub = add("add", do_add, "Log an issue. The request comes from standard input.", False)
    sub.add_argument("--type", required=True, choices=TYPES)
    sub.add_argument("--title", required=True)
    sub.add_argument("--reported", help='such as "2026-12-26, WhatsApp, Priya (client)"')
    sub.add_argument("--needs", help="IDs this one has to wait for")
    sub.add_argument("--extends", help="ID of the feature this one adds to")
    sub.add_argument("--remote", help="make the local copy of this remote issue")

    add("show", do_show, "Print an issue, local or remote. Changes nothing.")

    sub = add("list", do_list, "List the local issues by status.", False)
    sub.add_argument("--status", choices=STATUSES)

    sub = add("begin", do_begin, "Decide where work on an issue starts or resumes.")
    sub.add_argument("--comment", help="the user's answer or new request (- for standard input)")
    sub.add_argument("--mode", choices=MODES)
    sub.add_argument("--type", choices=TYPES, help="needed for a remote issue without a local file")

    sub = add("worktree", do_worktree, "Print the folder to work in, and create it if needed.")
    sub.add_argument("--from", dest="base", metavar="BRANCH",
                     help="start from this branch instead of the default one")
    sub.add_argument("--here", action="store_true", help="work on the current branch instead")
    sub.add_argument("--env", choices=["yes", "no"],
                     help="the user's answer on copying .env files, kept for this project")

    sub = add("steps", do_steps, "Set the steps still to do. Ticked ones stay.")
    sub.add_argument("steps", nargs="*")
    sub.add_argument("--flow", choices=FLOWS, help="use the fixed steps for this instead")

    sub = add("tick", do_tick, "Tick the current step and print the next.")
    sub.add_argument("step")

    sub = add("untick", do_untick, "Open a ticked step again, because it wasn't done after all.")
    sub.add_argument("step")

    sub = add("approve", do_approve, "Record that the user approved the plan, and its slices.")
    sub.add_argument("steps", nargs="+", metavar="slice",
                     help=f"the slices that build the plan. {LAST_STEP} is added after them")

    sub = add("park", do_park, "Stop until the user answers a question.")
    sub.add_argument("question", help="- for standard input")

    sub = add("set", do_set, "Change fields, such as status=done.")
    sub.add_argument("fields", nargs="+", metavar="field=value")
    sub.add_argument("--note", help="add a dated note (- for standard input)")

    sub = add("pull", do_pull, "Copy in what is new on the remote. Makes the local file if needed.")
    sub.add_argument("--type", choices=TYPES, help="for a remote issue without a local file")

    sub = add("post", do_post, "Post standard input to GitHub: a new issue, or a comment when it "
                               "is there already. Only shows what it would do without --yes.")
    sub.add_argument("--title", help="for a new issue, instead of its local title")
    sub.add_argument("--yes", action="store_true", help="the user saw the draft and agreed")

    sub = add("link", do_link, "Record that an issue is also on the remote tracker.")
    sub.add_argument("remote", help="its ID there")

    return parser.parse_args(arguments)


def main():
    options = parse(sys.argv[1:])
    try:
        if "id" in options:
            options.id = normalize_id(options.id)
        options.run(Log(), options)
    except Unreachable as reason:
        sys.exit(f"Couldn't reach the remote tracker: {reason}.")
    except Problem as problem:
        sys.exit(str(problem))


if __name__ == "__main__":
    main()
