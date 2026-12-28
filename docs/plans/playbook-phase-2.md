# Playbook phase 2: bugs and features

Status: **built 2026-12-29 and tried on a small app. One real bug and one real feature are still to do.** The flows, options and shared rules are in [playbook.md](playbook.md). This covers only what that plan leaves open.

## What gets built

```
skills/playbook/
  SKILL.md      read the request, start or resume, shared rules
  bug.md  feature.md  plan.md  worktree.md  finish.md
skills/issues/scripts/issues.py    one new command: worktree
```

Plus small changes to `review-changes`, `diagnosing-bugs`, `prototype`, `tdd` and the README.

## How a task starts

`SKILL.md` does the same thing every time:

1. **Read the request.** Options and the type come before the colon, and everything after it is the description or comment.
2. **A description:** log it with `issues`. If the user didn't say `bug` or `feature`, ask.
3. **`issues.py begin <id>`**, with the mode and comment. If it says to stop, show what it printed and stop.
4. **`issues.py worktree <id>`** prints the folder to work in.
5. **Open the flow's file.** Go to the step `worktree` printed. The script adds the steps itself, from the issue's type.

The type decides the flow: `bug`, or `feature` and `change`. If the user names another type than the file has, theirs wins and the file is updated.

**Whenever a flow stops for the user, it runs `park` first.** Their reply goes through `begin --comment`, in the same session or a later one. So both work the same way, and the question is never only in the chat.

## Steps in the issue

| Flow | Steps |
|---|---|
| Bug | Failing test, Cause and fix, Apply the fix, Same mistake elsewhere, Finish |
| Bug, once `diagnosing-bugs` is needed | (ticked ones), Diagnose, Same mistake elsewhere, **Review**, Finish |
| Feature | Explore, Settle open questions, Agree the plan |
| Feature, once approved | (ticked ones), one per slice, Finish |
| Reopened before merging | What the user asked for, Finish |

- **Review needs no rule to remember.** It is on the list only when the flow switched to `diagnosing-bugs`.
- **"Agree the plan" can't be ticked.** Only `approve` ends it, so `only plan` always gets its chance to stop the work.
- **If the plan turns out wrong,** `steps <id> --flow replan` goes back to it. Finished slices stay ticked, and `approve` adds the new ones.
- **The script holds the lists,** so an agent can't drop or reword a step. It passes only the slices of a plan, or what the user asked for when reopening. The names must match the headings in `bug.md` and `feature.md`, and a test checks that.

For example, step 1 of `bug.md`:

> **1. Failing test.** Call `search` with the error message or the feature's name to find the code. (No indexer: grep for it.) Write a test that fails with the reported symptom.
>
> - **It fails with that symptom:** commit nothing yet, and tick `Failing test`.
> - **No test reproduces it:** run `issues.py steps <id> --flow diagnose`.

## The worktree command

`issues.py worktree <id> [--from <branch>] [--here] [--env yes|no]`

| Situation | What it does |
|---|---|
| No branch yet | Creates `bug/L-007-invoice-total` in `.worktrees/bug-L-007-invoice-total`, from the local default branch or `--from` |
| The name is taken, as after reopening merged work | Adds `-2` |
| The issue has a branch | Uses its worktree, or adds one. If the branch is gone, says so and stops |
| The branch has no commits or changes of its own | Moves it to the newest commit of the branch it started from. This is what brings a `planned` task up to date |
| `--here` | Creates nothing, and records `Branch: here` |

It writes `Branch` and `Started from: main at a1b2c3d` to the issue. Then it prints the folder and the uncommitted files in the main checkout, leaving out the issue files.

**`.env` files:** if git ignores some and the project has no saved answer, it tells the agent to ask the user and run it again with `--env`. The answer is kept in the repo's git config. With `jump in`, they aren't copied.

## Three fixes to the main plan

1. **The worktree script moves into `issues.py`.** The plan had a shell script in `playbook` that writes to the issue. But a skill can't rely on another skill's files, so the agent would have had to copy the branch over by hand. If it forgot, resuming would break.
2. **Building on an unmerged feature.** The plan asks this after planning, when the worktree already exists. `worktree <id> --from feature/L-003-…` moves the branch there. It refuses if the branch already has work on it.
3. **Forgotten commits.** `status=implemented` is refused while the worktree has uncommitted files, because removing the worktree would lose them. `here` is exempt.

## Commits

Follow the style of the project's recent commits, and end the subject with the ID: `fix: apply the discount to the invoice total (L-007)`. Once an issue is on the remote, use both: `(L-007, #123)`.

- **Bug:** one commit for the fix and its test, and one for each other place fixed.
- **Feature:** one per slice.
- **The finish** commits doc updates and anything left.

## Changes to other skills

| Skill | Change |
|---|---|
| `review-changes` | An issue file passed by the caller is the spec. If the code is in a worktree, git, the indexer calls and both sub-agents use that folder |
| `diagnosing-bugs` | If the caller gave a worktree, pass it on every indexer call |
| `prototype` | The same. When another skill called it, stop after the commit and hand back the question, verdict, branch and commit |
| `tdd` | Don't ask again about seams the caller says are confirmed |
| `issues` | The `worktree` command, and the new check on `implemented` |
| README, `CREDITS.md` | List `playbook` and what it needs, and the changes to the imported skills |

Each change to an imported skill is a sentence or two.

## Done when

1. **Script tests** cover each row of the worktree table, `.env` files, and the check on `implemented`.
2. **A trial on a small app** in the `issues-test` repo, in fresh agent sessions that see only the skills:
   - a bug that a test can reproduce, taken to a finished branch
   - a feature with `only plan`, then approved, then built, each in a new session
   - a session stopped halfway through a slice and resumed in a new one
   - a finished bug reopened with a comment
3. **One real bug and one real feature** in a project of the user's. They run these, because they are the one who has to like it.

For the trial I check whether steps were ticked when they were done, whether it stopped where it should, and whether the issue file alone was enough to resume.

## Decided

- The worktree command lives in `issues.py`.
- A description without a type is asked about.
- The trial app goes in `issues-test`.

## What the trial showed

Fresh sessions on a small invoice app, each seeing only the skills:

- **Worked:** a bug and a feature to finished branches, `only plan` over three sessions, a session killed halfway through a slice and resumed, reopening with a comment, choosing an option the agent hadn't recommended, `jump in`, `here`, the switch to `diagnosing-bugs`, and the Review step.
- **Changed because of it:** questions are passed on separate lines, a bug's Cause and fix always says whether other fixes exist (or "none"), and a different problem found on the way is logged with a named command.
- **Not settled:** the flows' own `search` calls were skipped, even with the indexer connected. The app is so small that the sessions read all of it. `diagnosing-bugs` was never reached with a bug it could reproduce.
- **Not guarded against:** two sessions working on the same issue at once.
