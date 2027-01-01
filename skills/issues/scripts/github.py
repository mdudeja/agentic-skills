"""Reading issues from GitHub, and copying what is new into the local file."""

import hashlib
import json
import subprocess

from common import Problem, command, quote, shorten
from flows import TYPES
from issue_files import TRACKER, shown_id

REMOTE_LIMIT = 100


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
                         "number,title,state,body,comments,createdAt,author,url,labels"))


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


def news(issue, remote):
    """What `take_in` would copy, in a few words. Changes nothing."""
    before, found = issue.get("Synced").split(), []
    if comments := newer_comments(issue, remote):
        found.append(f"{len(comments)} new comment{'s' if len(comments) > 1 else ''}")
    if len(before) > 1 and before[1] != fingerprint(remote):
        found.append("the description was edited")
    if remote["state"].upper() == "CLOSED" and "closed" not in before:
        found.append("it was closed")
    return ", ".join(found)


def open_on_github(log, fields, search=""):
    """The open issues, within the project's Filter setting if it has one."""
    query = " ".join(filter(None, [log.settings.get("Filter", ""), search]))
    return json.loads(gh("issue", "list", "--repo", log.github, "--state", "open",
                         "--limit", str(REMOTE_LIMIT), "--json", fields,
                         *(["--search", query] if query else [])))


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
