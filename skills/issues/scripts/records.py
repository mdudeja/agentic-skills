"""Logging, reading and changing issues: add, show, list and set."""

import datetime
import sys

from common import Problem, command, from_argument, one_line, quote, safe, shorten
from flows import MODES, TYPES
from github import author, by_hand, fetch, fetch_for, newer_comments
from issue_files import ACTIVE, CLOSED, LOCAL_ID, STATUSES, known_ids, normalize_id, shown_id
from sync import refresh
from worktree import require_committed

SETTABLE = ["Status", "Type", "Reported", "Mode", "Branch", "Started from",
            "Needs", "Extends"]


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
