"""The read-only page `issues.py dashboard` serves. It only reads: nothing here
writes to the issue files or to GitHub.
"""

import json
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import github
from batch import merge_order
from common import Problem
from flows import FIRST_STEPS
from issue_files import ACTIVE, CLOSED, FIELDS, Log, STATUSES, shown_id, unmet
from repo import contains, default_branch

PAGE = Path(__file__).with_name("dashboard.html")
HOST = "127.0.0.1"
RECENT = 5
DETAILS = ["Open question", "Report", "Plan", "Cause and fix", "Request", "Questions",
           "Client's words", "Notes"]
POLICY = ("default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
          "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def is_merged(log, issue):
    branch = issue.get("Branch")
    if issue.status != "implemented" or branch in ("", "here"):
        return False
    try:
        return contains(log.root, default_branch(log.root), branch)
    except Problem:  # No default branch to compare with.
        return False


def next_command(issue, merged):
    """What the user types to move an issue on: (explanation, command)."""
    name, status, branch = shown_id(issue.id), issue.status, issue.get("Branch")
    if status == "parked":
        return "Answer it", f"/playbook {name}: <your answer>"
    if merged:
        return "It is merged, so close it", f"/issues close {name}"
    if status == "implemented":
        if branch and branch != "here":
            return "Merge it", f"git merge {branch}"
        return "Its changes are uncommitted in your checkout. To change something", \
               f"/playbook {name}: <what to change>"
    if status == "waiting":
        return "Once the client has answered", f"/issues {name}: <their answer>"
    if status == "done":
        return "Reopen it", f"/playbook {name}: <what is wrong>"
    if status == "declined":
        return "", ""
    if issue.get("Type") not in FIRST_STEPS:
        return "The playbook has no flow for this type yet", ""
    return ("Start it" if status in ("open", "planned") else "Resume it"), f"/playbook {name}"


def label_names(remote):
    return [label["name"] for label in remote["labels"]]


def describe(log, issue):
    try:  # What a closed issue needed no longer matters.
        unmet_needs = [] if issue.status in CLOSED else unmet(log, issue)
        needs, problem = [f"{n.label} ({n.status})" for n in unmet_needs], ""
    except Problem as reason:
        needs, problem = [], str(reason)
    merged = is_merged(log, issue)
    why, command = next_command(issue, merged)
    fields = {name: issue.get(name) for name in FIELDS if issue.get(name)}
    return {"id": issue.id, "label": issue.label, "title": issue.title, "status": issue.status,
            "type": issue.get("Type"), "remote": issue.get("Remote").lstrip("#"),
            "moved": issue.path.stat().st_mtime, "needs": needs, "problem": problem,
            "merged": merged,
            "steps": issue.steps, "fields": fields, "path": str(issue.path),
            "why": why, "command": command,
            "details": [[name, issue.section(name)] for name in DETAILS if issue.section(name)]}


def local():
    """The project's own issues, in the sections of the page."""
    log = Log()
    groups, unreadable = {status: [] for status in STATUSES}, []
    for issue in log.issues():
        try:
            groups[issue.status].append(issue)
        except Problem as problem:
            unreadable.append(str(problem))
    try:
        finished = merge_order(log, groups["implemented"])
    except Problem:  # It needs an issue that doesn't exist. The issue itself says so.
        finished = groups["implemented"]
    closed = sorted((i for status in CLOSED for i in groups[status]),
                    key=lambda issue: issue.path.stat().st_mtime, reverse=True)
    sections = {"needs": groups["parked"] + finished,
                "running": [i for status in ACTIVE for i in groups[status]],
                "ready": groups["planned"], "new": groups["open"] + groups["waiting"],
                "done": closed}  # All of them, so that the filter finds them.
    return {"project": log.root.name, "folder": str(log.folder), "github": log.github,
            "filter": log.settings.get("Filter", ""), "unreadable": unreadable,
            "recent": RECENT,
            "sections": {name: [describe(log, issue) for issue in issues]
                         for name, issues in sections.items()}}


def remote(everyone):
    """Open GitHub issues without a local file, and news on the linked ones."""
    log = Log()
    if not log.github:
        tracker = log.settings.get("Remote", "none")
        return {"issues": [], "news": {}, "labels": {}, "more": False,
                "problem": "" if tracker.lower() == "none"
                else f"This page can't reach {tracker}, so it shows only the local issues."}
    issues = log.issues()
    linked = {issue.get("Remote").lstrip("#") for issue in issues if issue.get("Remote")}
    follow = [issue for issue in issues if issue.get("Remote").lstrip("#").isdigit()
              and issue.get("Status") not in CLOSED]
    try:
        with ThreadPoolExecutor(8) as pool:
            fetched = list(pool.map(
                lambda i: github.fetch(log, i.get("Remote").lstrip("#")), follow))
            listed = github.open_on_github(log, "number,title,labels,createdAt,url,body",
                                           "" if everyone else "assignee:@me")
            news = {issue.id: github.news(issue, there) for issue, there in zip(follow, fetched)}
    except github.Unreachable as reason:
        return {"issues": [], "news": {}, "labels": {}, "more": False,
                "problem": f"Couldn't reach GitHub: {reason}. Showing only the local issues."}
    return {"problem": "", "more": len(listed) == github.REMOTE_LIMIT,
            "news": {issue: text for issue, text in news.items() if text},
            "labels": {issue.id: label_names(there) for issue, there in zip(follow, fetched)},
            "issues": [{"number": i["number"], "title": i["title"], "url": i["url"],
                        "created": i["createdAt"], "body": i["body"] or "",
                        "labels": label_names(i)}
                       for i in listed if str(i["number"]) not in linked]}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Another website could point its own name at this address. Its name gives it away.
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"{HOST}:{port}", f"localhost:{port}"):
            return self.answer(403, "text/plain", "Open this page by its own address.")
        url = urlsplit(self.path)
        try:
            if url.path == "/":
                return self.answer(200, "text/html", PAGE.read_text(encoding="utf-8"))
            if url.path == "/local":
                data = local()
            elif url.path == "/remote":
                data = remote("all" in parse_qs(url.query, keep_blank_values=True))
            else:
                return self.answer(404, "text/plain", "There is nothing here.")
        except (Problem, OSError) as problem:
            return self.answer(500, "text/plain", str(problem))
        self.answer(200, "application/json", json.dumps(data))

    def answer(self, status, kind, text):
        body = text.encode()
        self.send_response(status)
        for name, value in (("Content-Type", f"{kind}; charset=utf-8"),
                            ("Content-Length", str(len(body))),
                            ("Cache-Control", "no-store"),
                            ("Content-Security-Policy", POLICY),
                            ("X-Content-Type-Options", "nosniff"),
                            ("Referrer-Policy", "no-referrer")):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve(port, open_browser):
    # The next ports are for the dashboards of other projects.
    for candidate in [port] if port == 0 else range(port, port + 20):
        try:
            server = Server((HOST, candidate), Handler)
            break
        except OSError:
            continue
    else:
        raise Problem(f"Ports {port} to {port + 19} are all taken. Pass another as --port.")
    address = f"http://{HOST}:{server.server_address[1]}/"
    print(f"Dashboard: {address}\nIt runs until you stop it (Ctrl-C).", flush=True)
    if open_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
