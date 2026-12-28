# Playbook phase 3: a list of tasks

Status: **first draft, built 2026-12-29 and tried on a small app.** Not used on real work yet: the user first wants to trust the single flows. The design is under "Several tasks" in [playbook.md](playbook.md). This covers only what that leaves open.

## How it works

`several.md` is a loop around one new command, `issues.py batch`:

1. The main agent passes the list. The script sorts every task under a heading: can't run, start now, review now, running, waits, parked, finished.
2. The main agent does what the headings say. Each task gets a sub-agent that follows the normal flow, as if the user had run `/playbook <id>`.
3. When a sub-agent ends, the main agent runs the command again with `--running` and `--ended`. It goes on until the script says nothing is left to start.

So the script decides the order, what may join, what waits and when it is over. The agent only starts sub-agents, reviews and reports.

## What the script decides

| Situation | What it does |
|---|---|
| More tasks than room | Starts three at a time, or `--at-most N` |
| A feature or change without an approved plan | Can't run, unless `jump in` |
| It needs a task on the list | Waits, then starts from that task's branch |
| It needs a task that is parked or not on the list | Can't run |
| It needs two unmerged branches | Can't run until the user merges them |
| A sub-agent ended without finishing or asking | Parks the task and asks the user whether to carry on, so nothing restarts in a loop |
| The next step is Review | Hands it to the main agent, because a sub-agent may not be able to start the reviewers |
| `here` | One at a time. A parked task with unfinished changes stops the list |
| `.env` files and no saved answer | Asks before starting anything. Only the first time in a project |

Starting from the needed branch is part of `issues.py worktree`, so it also works for a single task.

## Left out

- **`only plan` for a list.** Planning needs the user's answers, so it is done one feature at a time.
- **Checking whether two tasks touch the same files.** Git shows it when merging.

## What the trial showed

Three lists on the small invoice app, each in a fresh session with nobody answering:

- **Worked:** tasks ran side by side, two bugs with two reasonable fixes were parked with the choice as the question, and the rest carried on. A task that needed a parked one was held back, and built on its branch once that was finished. The main agent did the one review there was. `jump in` reached the sub-agents.
- **Changed because of it:** the prompt now says that most tasks have no Review step. One sub-agent had stopped early to wait for a review that wasn't coming. It also says where the flow's files are.
- **Not tried by agents:** `here`, more than three tasks at once, the `.env` question, and an app that needs a port or a database. The script's part of the first three has tests.
