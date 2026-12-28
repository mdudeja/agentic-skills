"""The folder and branch an issue is worked on in: the worktree command."""

import shutil
from pathlib import Path

from common import Problem, command
from flows import FIRST_STEPS, LAST_STEP
from issue_files import needs_of
from repo import changed_files, contains, default_branch, env_files, git, git_or_stop, worktree_of
from steps import print_step, reopened_unmerged, require_active


def do_worktree(log, options):
    in_git = git(log.root, "rev-parse", "--git-dir")
    committed = in_git and git(log.root, "rev-parse", "--verify", "--quiet", "HEAD")
    if in_git and not committed and not options.here and log.get(options.id).get("Branch") != "here":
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
            if committed and not issue.get("Started from"):
                current = git(folder, "branch", "--show-current") or "a detached commit"
                issue.set("Started from", f"{current} at {git(folder, 'rev-parse', '--short', 'HEAD')}")
        else:
            folder = open_worktree(log, issue, options.base)
        if not issue.steps and not reopened_unmerged(issue):
            issue.steps = [(False, name) for name in FIRST_STEPS.get(issue.get("Type"), [])]
        issue.save()

    print(f"Work in: {folder}")
    print(f"Branch: {issue.get('Branch')}, from {issue.get('Started from') or 'no commit yet'}")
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


def open_worktree(log, issue, asked):
    """The issue's own worktree, on its own branch. Creates what is missing."""
    base = asked
    if not base and issue.get("Needs"):
        # Unless the user chose another base, start from the unmerged work it needs.
        started = issue.get("Started from").rpartition(" at ")[0]
        if started in ("", default_branch(log.root)):
            base = needed_branch(log, issue)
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
        move_to_newest(issue, folder, base, asked)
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


def move_to_newest(issue, folder, base, asked):
    """While a branch has no work on it, keep it at the tip of what it started from."""
    old_base, _, start = issue.get("Started from").rpartition(" at ")
    head = git_or_stop(folder, "rev-parse", "HEAD")
    untouched = start and head.startswith(start) and not changed_files(folder)
    if asked and asked != old_base and not untouched:
        raise Problem(f"{issue.get('Branch')} already has work on it, so it can't move to {base}. "
                      "Ask the user.")
    base = base or old_base
    tip = git(folder, "rev-parse", "--verify", "--quiet", f"refs/heads/{base}")
    if untouched and tip:
        if tip != head:
            git_or_stop(folder, "reset", "--hard", "--quiet", tip)
            print(f"Moved {issue.get('Branch')} to the newest commit of {base}.")
        issue.set("Started from", f"{base} at {git_or_stop(folder, 'rev-parse', '--short', 'HEAD')}")


def needed_branch(log, issue):
    """The branch with the finished, unmerged work this issue needs, if there is any."""
    root, branches = log.root, []
    for need in needs_of(log, issue):
        branch = need.get("Branch")
        if need.status != "implemented" or not branch:
            continue
        if branch == "here":
            raise Problem(f"{issue.label} needs {need.label}, which was done without a branch. "
                          f"Once the user has committed it: {command('set', need.id, 'status=done')}")
        if not git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"):
            continue  # Merged and removed.
        if not contains(root, default_branch(root), branch):
            branches.append(branch)
    for branch in branches:
        if all(contains(root, branch, other) for other in branches):
            return branch
    if branches:
        raise Problem(f"{issue.label} needs work from more than one unmerged branch: "
                      f"{', '.join(branches)}. The user has to merge them first.")
    return None


def copy_env_files(log, issue, folder, answer):
    """Copy ignored .env files into a worktree, if the user agreed to it."""
    if answer:
        git_or_stop(log.root, "config", "issues.copyEnv", answer)
    missing = [file for file in env_files(log.root) if not (folder / file).exists()]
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


def require_committed(log, issue):
    branch = issue.get("Branch")
    folder = worktree_of(log.root, branch) if branch and branch != "here" else None
    if folder and (files := changed_files(folder, log.folder)):
        raise Problem(f"{issue.label} has uncommitted files in {folder}. Commit them first:\n"
                      + "\n".join(f"  {file}" for file in files))


def print_files(files, limit=20):
    for file in files[:limit]:
        print(f"  {file}")
    if len(files) > limit:
        print(f"  and {len(files) - limit} more")
