# Setting up a project

Done once per project, before the first issue is logged.

## 1. Ask about git

Client messages can hold names and commercial details, and some clients can see the repository. Ask the user, in one message:

> Should the issue log be kept in git?
> 1. **In git:** backed up and shared with everyone who can see the repository. Best for a private repository the client can't see.
> 2. **Private:** only on this machine, ignored by git. Best if the repository is public or the client has access. It has no backup, and `git clean -x` would delete it.

Recommend one if you can tell whether the repository is public. Wait for the answer; write nothing before it. If the project isn't a git repository, skip the question and record the log as private.

## 2. Write `docs/agents/issue-tracker.md`

- **The file exists:** add the "Local log" section and keep the rest.
- **It doesn't:** write it from this template, with the remote tracker from `git remote -v`. Ask the user which tracker they use when the remote doesn't show it, as with Jira.

```markdown
# Issue tracker

## Remote tracker

GitHub, `owner/repo`, through the `gh` CLI.

- When a skill says "publish to the issue tracker": `gh issue create`
- When a skill says "fetch the relevant ticket": `gh issue view <number> --json number,title,state,body,comments`

## Local log

Issues that were never filed remotely: `docs/issues/L-<number>-<slug>.md`, kept in git.
```

- **GitLab:** `glab issue create` and `glab issue view <number> --comments`.
- **Another tracker:** the user's description of how to reach it, in a sentence or two.
- **No remote tracker:** say so, and point both "When a skill says" lines at the local log.
- **Private log:** end the last line with "private, ignored by git".

## 3. For a private log, ignore it

Use `.gitignore` files that also ignore themselves, so nothing committed reveals the log:

1. Create `docs/issues/.gitignore` containing `*`.
2. Run `git ls-files docs/agents/issue-tracker.md docs/agents/.gitignore`:
   - **It prints nothing:** create `docs/agents/.gitignore` containing `.gitignore` and `issue-tracker.md`, one per line.
   - **It prints a file:** leave `docs/agents/` as it is, and tell the user that the line about the log will be visible once committed.

Done when `git status --short --untracked-files=all docs` shows no log files. Then return to the logging steps.
