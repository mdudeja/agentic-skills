#!/usr/bin/env python3
"""Keep a project's local issue files: number them, move them through their
statuses, tick their steps, give each its own git worktree, and keep them in
step with GitHub.

Run it anywhere inside the project. It always works on the main checkout, so
every worktree sees the same issues. Python 3.9+, standard library only.

This file only reads the command line. The commands are in:
  records.py      add, show, list, set
  steps.py        begin, steps, tick, untick, approve, split, park
  worktree.py     worktree
  batch.py        batch
  sync.py         pull, post, link
  dashboard.py    dashboard
They share:
  flows.py        the types of issue and the steps of each
  issue_files.py  the issue files and the folder they are in
  github.py       reading GitHub
  repo.py         asking git
  common.py       small helpers
"""

import argparse
import sys

sys.dont_write_bytecode = True  # Leave no __pycache__ in the skill's folder.

from batch import AT_MOST, do_batch
from common import Problem
from flows import FLOWS, LAST_STEP, MODES, TYPES
from github import Unreachable
from issue_files import Log, STATUSES, normalize_id
from records import do_add, do_list, do_set, do_show
from steps import do_approve, do_begin, do_park, do_split, do_steps, do_tick, do_untick
from sync import do_link, do_post, do_pull
from worktree import do_worktree


def do_dashboard(log, options):
    log.require_setup()
    import dashboard  # Only here, because it loads a web server.
    dashboard.serve(options.port, not options.no_open)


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
    sub.add_argument("steps", nargs="*", metavar="slice",
                     help=f"the slices that build the plan. {LAST_STEP} is added after them")

    add("split", do_split, "Move each '### Feature: …' of a plan to an issue of its own.")

    sub = add("park", do_park, "Stop until the user answers a question.")
    sub.add_argument("question", help="- for standard input")

    sub = add("batch", do_batch, "Sort a list of tasks: what to start, review or report now.", False)
    which = sub.add_mutually_exclusive_group(required=True)
    which.add_argument("ids", nargs="*", default=[], help="in the order the user wants them")
    which.add_argument("--planned", action="store_true", help="all planned issues")
    sub.add_argument("--mode", choices=["jump in"], help="lets features without a plan join")
    sub.add_argument("--here", action="store_true", help="one at a time, on the current branch")
    sub.add_argument("--at-most", type=int, default=AT_MOST, metavar="N",
                     help=f"how many run at the same time ({AT_MOST})")
    sub.add_argument("--running", nargs="*", default=[], metavar="ID",
                     help="tasks a sub-agent is working on now")
    sub.add_argument("--ended", nargs="*", default=[], metavar="ID",
                     help="tasks whose sub-agent has just ended")
    sub.add_argument("--env", choices=["yes", "no"],
                     help="the user's answer on copying .env files, kept for this project")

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

    sub = add("dashboard", do_dashboard, "Show the project's issues on a local, read-only page.",
              False)
    sub.add_argument("--port", type=int, default=4747, help="the first one to try (4747)")
    sub.add_argument("--no-open", action="store_true", help="don't open the browser")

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
