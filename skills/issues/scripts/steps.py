"""Moving one issue along: begin, steps, tick, untick, approve, split and park."""

import datetime
import re

from common import Problem, command, from_argument, now, one_line, safe, shorten
from flows import BUILD_STEPS, FLOWS, LAST_STEP, PLAN_STEP
from github import copy_remote, fetch_for, take_in
from issue_files import ACTIVE, LOCAL_ID, UNFINISHED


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


def approve_command(issue):
    slices = "" if issue.get("Type") == "project" else ' "<slice>" "<slice>" …'
    return command("approve", issue.id) + slices


def require_active(issue):
    if issue.status not in ACTIVE:
        raise Problem(f"{issue.label} is {issue.status}, so its steps can't change. "
                      f"Run this first: {command('begin', issue.id)}")


def reopened_unmerged(issue):
    """Its steps depend on what the user asked for, so the script can't choose them."""
    return "before merging" in issue.get("Reopened")


def print_step(issue):
    """Where the work stands, and the command that moves it on."""
    if step := issue.current_step:
        number, name = step
        print(f"{issue.label}  step {number} of {len(issue.steps)}: {name}")
        print(f"File: {issue.path}")
        if issue.get("Mode"):
            print(f"Mode: {issue.get('Mode')}")
        if name == PLAN_STEP:
            print(f"When the user approves: {approve_command(issue)}")
        else:
            print(f"When done: {command('tick', issue.id, name)}")
    else:
        print(f"{issue.label}  all {len(issue.steps)} steps are done.")
        print(f"File: {issue.path}")
        print(f"Next: {command('set', issue.id, 'status=implemented')}")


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
                          f"{approve_command(issue)}")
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
        before, after = BUILD_STEPS.get(issue.get("Type"), ([], [LAST_STEP]))
        fixed = [name.casefold() for name in before + after]
        slices = [s for s in options.steps if one_line(s).casefold() not in fixed]
        if not slices and issue.get("Type") != "project":
            raise Problem(f"Pass what the plan builds, in order: {approve_command(issue)}")
        # After a changed plan, what was done before the slices stays done.
        before = [name for name in before if (True, name) not in done]
        issue.steps = done + [(False, name) for name in before + slices + after]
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


def do_split(log, options):
    """Give each `### Feature: …` of a plan an issue of its own, with a link in its place."""
    created = []
    with log.locked():
        issue = log.get(options.id)

        def move(match):
            feature = log.create(match[1], "feature", f"{datetime.date.today()}, plan of {issue.label}",
                                 safe(match[2].strip() or match[1]))
            feature.save()
            created.append(feature)
            return f"- [{feature.label}: {feature.title}]({feature.path.name})\n"

        plan = re.sub(r"^### Feature:[ \t]*(\S.*)\n?((?:(?!#{1,3} ).*(?:\n|\Z))*)", move,
                      issue.section("Plan") + "\n", flags=re.M)
        if not created:
            raise Problem(f"The Plan of {issue.label} has no '### Feature: <title>' headings left.")
        plan = re.sub(r"^(- \[.*)\n(?=#)", r"\1\n\n", plan, flags=re.M)
        issue.set_section("Plan", plan.strip())
        issue.save()
    for feature in created:
        print(f"{feature.label}: {feature.title}")
    print(f"The Plan of {issue.label} links to them now.")


def do_park(log, options):
    question = from_argument(options.question)
    with log.locked():
        issue = log.get(options.id)
        if issue.status not in UNFINISHED:
            raise Problem(f"{issue.label} is {issue.status}, so there is nothing to park.")
        park_issue(issue, question)
        issue.save()
    print_stop(issue)
