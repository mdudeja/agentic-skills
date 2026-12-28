"""Keeping local issues and GitHub in step: pull, post, link, and the check before `list`."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from common import Problem, command, one_line, quote
from github import (
    REMOTE_LIMIT, Unreachable, copy_remote, fetch, fetch_for, gh, open_on_github, take_in)
from issue_files import CLOSED, LOCAL_ID, STATUSES, TRACKER, normalize_id, shown_id
from steps import park_for, print_stop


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
            listed = open_on_github(log, "number,title")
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
