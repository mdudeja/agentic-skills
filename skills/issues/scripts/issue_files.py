"""The issue files: their IDs, fields and sections, and the folder that holds them."""

import contextlib
import fcntl
import os
import re
import tempfile
from pathlib import Path

from common import Problem, now, one_line, quote
from repo import git

TRACKER = "docs/agents/issue-tracker.md"
DEFAULT_FOLDER = "docs/issues"

# In the order `list` shows them: what needs the user comes first.
STATUSES = ["parked", "implemented", "in-progress", "reopened", "planned",
            "open", "waiting", "done", "declined"]
ACTIVE = ["in-progress", "reopened"]
UNFINISHED = ["open", "planned", "parked"] + ACTIVE
CLOSED = ["done", "declined"]

FIELDS = ["Status", "Type", "Reported", "Mode", "Branch", "Started from",
          "Needs", "Extends", "Remote", "Synced", "Reopened"]
SECTIONS = ["Request", "Client's words", "Questions", "Plan", "Cause and fix",
            "Progress", "Open question", "Report", "Notes"]

LOCAL_ID = re.compile(r"L-(\d+)", re.I)
REMOTE_ID = re.compile(r"#?(\d+)|([A-Z][A-Z0-9]+-\d+)", re.I)
FILE_ID = re.compile(r"(L-\d+|\d+|[A-Z][A-Z0-9]+-\d+)-.*\.md")
FIELD_LINE = re.compile(r"([A-Z][A-Za-z ]*):[ \t]*(.*)")
STEP_LINE = re.compile(r"- \[([ xX])\] (.+)")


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


def slugify(title):
    words = re.sub(r"[\W_]+", " ", title.replace("'", "").lower()).split()
    slug = ""
    for word in words:
        if slug and len(slug) + len(word) > 50:
            break
        slug = f"{slug}-{word}" if slug else word[:50]
    return slug or "issue"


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


def needs_of(log, issue):
    """The issues this one has to wait for."""
    return [log.get(normalize_id(part)) for part in issue.get("Needs").split(",") if part.strip()]


def unmet(log, issue):
    return [need for need in needs_of(log, issue) if need.status not in ("implemented", "done")]


def known_ids(log, value):
    ids = [normalize_id(part) for part in value.split(",")]
    return ", ".join(shown_id(log.get(i).id) for i in ids)
