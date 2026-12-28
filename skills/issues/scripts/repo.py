"""What the script asks git. Nothing here knows about issues."""

import re
import subprocess
from pathlib import Path

from common import Problem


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


def contains(root, branch, other):
    return git(root, "merge-base", "--is-ancestor", other, branch) is not None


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


def env_files(root):
    """The .env files that git ignores."""
    ignored = git(root, "-c", "core.quotePath=false", "ls-files", "--others", "--ignored",
                  "--exclude-standard", "--directory") or ""
    return [file for file in ignored.splitlines()
            if re.fullmatch(r"\.env(\..+)?", Path(file).name) and not file.endswith("/")]
