"""Lists of tasks: what to start, review or report now."""

from common import Problem, command
from flows import FIRST_STEPS, PLAN_STEP, REVIEW_STEP
from issue_files import ACTIVE, UNFINISHED, needs_of, normalize_id, shown_id, unmet
from repo import env_files, git, git_or_stop
from steps import park_issue, reopened_unmerged
from worktree import needed_branch

AT_MOST = 3  # Tasks of a list that run at the same time.


def do_batch(log, options):
    log.require_setup()
    if not options.here and not git(log.root, "rev-parse", "--verify", "--quiet", "HEAD"):
        raise Problem("There is no commit yet, and a worktree starts from one. "
                      "Ask the user to make the first commit.")
    running, ended = ([normalize_id(i) for i in ids] for ids in (options.running, options.ended))
    missing = []
    with log.locked():
        park_ended(log, ended)
        if options.planned:
            issues = [issue for issue in log.issues() if issue.status == "planned"]
        else:
            issues = []
            for issue_id in map(normalize_id, options.ids):
                issue = log.find(issue_id)
                if not issue:
                    missing.append(shown_id(issue_id))
                elif issue.id not in [i.id for i in issues]:
                    issues.append(issue)
        if options.env:
            git_or_stop(log.root, "config", "issues.copyEnv", options.env)
        running = [log.get(issue_id).id for issue_id in running]
        groups, reasons = sort_batch(log, issues, options, running)
    if not issues and not missing:
        print("There are no planned issues.")
        return

    again = ["batch", *(issue.id for issue in issues)]
    if options.mode:
        again += ["--mode", options.mode]
    if options.here:
        again += ["--here"]
    elif options.at_most != AT_MOST:
        again += ["--at-most", str(options.at_most)]
    if (groups["start"] and not options.here and not options.mode
            and git(log.root, "config", "--get", "issues.copyEnv") is None
            and (files := env_files(log.root))):
        print(f"Ask the user whether to copy {', '.join(files)} into this project's worktrees. "
              f"Start nothing yet. Then run: {command(*again, '--env')} yes (or no)")
        return

    def show(title, issues, detail=lambda issue: ""):
        if issues:
            print(title)
            for issue in issues:
                extra = detail(issue)
                print(f"  {issue.label}  {issue.title}" + (f"\n      {extra}" if extra else ""))
            print()

    if missing:
        print(f"No local file: {', '.join(missing)}. For a remote issue, make one with "
              f"{command('pull')} <id> --type …, and add it to the list.\n")
    mode = ["--mode", options.mode] if options.mode else []
    show("Can't run:", groups["blocked"], lambda issue: reasons[issue.id])
    show("Start now:", groups["start"], lambda issue: command("begin", issue.id, *mode))
    show("Review now:", groups["review"],
         lambda issue: f"{issue.get('Branch')}, {issue.get('Started from')}")
    show("Running:", groups["running"])
    show("Starts when there is room:", groups.get("later"))
    show("Waits for another task:", groups["waits"], lambda issue: "needs " + ", ".join(
        need.label for need in unmet(log, issue)))
    show("Held back, because a parked task left unfinished changes here:", groups.get("held"))
    show("Parked, waiting for the user:", groups["parked"],
         lambda issue: issue.section("Open question").replace("\n", "\n      "))
    show("Finished, in the order to merge them:" if not options.here else "Finished:",
         merge_order(log, groups["implemented"]),
         lambda issue: "" if issue.get("Branch") == "here" else issue.get("Branch"))
    show("Done:", groups["done"])

    if groups["start"] or groups["running"] or groups["review"]:
        print(f"After every change: {command(*again)} --running <ids> --ended <ids>")
    else:
        print("Nothing is left to start. Report this list to the user.")


def sort_batch(log, issues, options, running):
    """Puts every task of a list in one group. Returns the groups, and why some can't run."""
    groups = {name: [] for name in ("start", "running", "review", "waits", "parked",
                                    "implemented", "done", "blocked")}
    reasons, ready, waiting = {}, [], []
    for issue in issues:
        if issue.status in ("parked", "implemented", "done"):
            groups[issue.status].append(issue)
        elif issue.id in running:
            groups["running"].append(issue)
        elif issue.status in ACTIVE and at_review(issue):
            groups["review"].append(issue)
        elif reason := cannot_join(log, issue, options):
            reasons[issue.id] = reason
        elif unmet(log, issue):
            waiting.append(issue)
        else:
            ready.append(issue)

    # A task waits only for work that this list is going to finish.
    coming = {issue.id for issue in ready + groups["running"] + groups["review"]}
    while more := [issue for issue in waiting if issue.id not in coming
                   and all(need.id in coming for need in unmet(log, issue))]:
        coming.update(issue.id for issue in more)
    for issue in waiting:
        if issue.id in coming:
            groups["waits"].append(issue)
        else:
            reasons[issue.id] = "it needs " + ", ".join(
                f"{need.label} ({need.status})" for need in unmet(log, issue)
                if need.id not in coming)
    groups["blocked"] = [issue for issue in issues if issue.id in reasons]

    if options.here and any(issue.get("Branch") == "here" for issue in groups["parked"]):
        groups["held"] = ready  # Its unfinished changes would mix with the next task's.
    else:
        room = max(0, (1 if options.here else options.at_most) - len(running))
        groups["start"], groups["later"] = ready[:room], ready[room:]
    return groups, reasons


def cannot_join(log, issue, options):
    """Why a task can't run with nobody there to answer, or None."""
    kind, status, steps = issue.get("Type"), issue.status, issue.steps
    if status in ("waiting", "declined"):
        return f"it is {status}"
    if kind == "project":
        return "a new project is started on its own"
    if kind not in FIRST_STEPS:
        return f"the playbook has no flow for the type '{kind}' yet"
    if issue.get("Mode") == "only plan":
        return "the user asked for only its plan"
    if options.here and issue.get("Branch") not in ("", "here"):
        return f"it already has the branch {issue.get('Branch')}, so it can't be done here"
    planned = (True, PLAN_STEP) in steps and (False, PLAN_STEP) not in steps
    if (kind != "bug" and not planned and not reopened_unmerged(issue)
            and "jump in" not in (options.mode, issue.get("Mode"))):
        return "its plan isn't approved yet"
    for need in needs_of(log, issue):
        if options.here and need.status == "implemented" and need.get("Branch") != "here":
            return f"it needs {need.label}, which has to be merged first"
    try:
        if not options.here:
            needed_branch(log, issue)
    except Problem as problem:
        return str(problem)
    return None


def at_review(issue):
    """The current step, when that is the review."""
    step = issue.current_step
    return step if step and step[1] == REVIEW_STEP else None


def park_ended(log, ids):
    """A sub-agent that ended without finishing or asking leaves the choice to the user."""
    for issue in map(log.get, ids):
        step = issue.current_step
        if issue.status in UNFINISHED and issue.status != "parked" and step != at_review(issue):
            where = f"at the step '{step[1]}'" if step else "with no step open"
            park_issue(issue, f"The agent working on this stopped {where}, without a question. "
                              "Should another one carry on from there?")
            issue.save()


def merge_order(log, issues):
    """What other tasks build on comes first."""
    ordered, left = [], list(issues)
    while left:
        ids = {issue.id for issue in left}
        free = [issue for issue in left if not any(n.id in ids for n in needs_of(log, issue))]
        ordered += free or left
        left = [issue for issue in left if issue not in ordered]
    return ordered
