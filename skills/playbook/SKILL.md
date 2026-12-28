---
name: playbook
description: Takes a bug, feature, refactor or docs task, or a list of them, from request to a branch that is ready to merge, and starts new projects. Keeps the plan, questions and progress of each task in an issue file.
argument-hint: "new|bug|feature|refactor|docs|<id>|<ids>|all planned [here] [jump in] [only plan]: <description, answer or comment>"
disable-model-invocation: true
---

# Playbook

The issue file holds everything about a task: status, branch, plan, questions, progress and report. Its script decides where work starts, and printing the next step is how it moves you on. The user makes every other decision.

Call the Skill tool with "issues" now. `issues.py` below is the script in that skill's folder. It can be run from any location within the repository.

## Read the request

| Request                               | Meaning                                             |
| ------------------------------------- | --------------------------------------------------- |
| `bug: the total ignores the discount` | A new task, with its type and description           |
| `new: an invoicing app for freelancers` | A new project in this folder                        |
| `feature L-012 only plan`             | An issue, the type the user gives it, and an option |
| `L-012: round half up instead`        | An issue, with an answer or comment                 |
| `L-005 to L-008`, `all planned`       | A list of tasks                                     |

- **Before the colon:** the type (`bug`, `feature`, `change`, `refactor`, `docs` or `new`), the ID and the options. Without a colon, options come right after the ID.
- **After the colon:** the user's own words. An option's name in there is only text.
- **Options:** `here`, `jump in` and `only plan`, with or without `--`.

If a new task has no type, ask which one it is.

**For `new`,** start with [new-project.md](./new-project.md).

**For a list of tasks,** follow [several.md](./several.md) instead of the steps below. `only plan` works on one task at a time, so for a list say that and stop.

## Start or resume

1. **For a new task,** log it with the `issues` skill, then come back here with its ID. If the message held several requests, ask whether to work on one of them or on all as a list.
2. **Run `issues.py begin <id>`** with what the user gave: `--type`, `--mode "only plan"` or `--mode "jump in"`, and `--comment` for an answer or comment.
3. **If it says to stop,** show the user what it printed and end there.
4. **Read [worktree.md](./worktree.md)** and run `issues.py worktree <id>`, with `--here` for that option if the user gave it.
5. **Open the flow:** [bug.md](./bug.md) for a `bug`, [feature.md](./feature.md) for a `feature` or `change`, [refactor.md](./refactor.md), [docs.md](./docs.md), or [new-project.md](./new-project.md) for a `project`. Go to the step the last command printed. If it printed a `steps` command instead, the issue was reopened before merging: run that with what the user asked, and do that work test-first.

## Rules for every flow

- **Tick a step as soon as it is done,** with the `tick` command the script last printed. Then do the step it prints next.
- **To ask the user anything, park first:** `issues.py park <id> -`, with the question on standard input and each question or option on a line of its own. Then put the same question in your reply and end your turn. When they answer, run `issues.py begin <id> --comment "<their answer>"` before going on. This also holds when a skill called from a step tells you to ask or wait.
- **Build what the plan or request names.** Handle a case only when the plan, the request or a failing test calls for it. Name a likely case that is missing in one line of the report, and leave it out of the code.
- **After three different fixes for the same failure,** park the task with what you tried.
- **If a skill named in a step isn't installed,** say so and do the step without it.
- **Write only what the reader needs.** The user reads the issue file too:

  | Section       | Limit                                                            |
  | ------------- | ---------------------------------------------------------------- |
  | Cause and fix | One or two sentences each                                        |
  | Open question | The question and its options, one line each                      |
  | Plan          | One line per criterion and per slice                             |
  | Report        | About ten lines. No repeat of the plan, no list of changed files |

### Mode: jump in

Make the choices yourself, list them under Assumptions in the plan or report, and carry on where a step says to ask. Park only when any of these conditions match:

- you are blocked
- you need to edit a file that has the user's uncommitted changes
- the request conflicts with a decision record or the project plan.

### Commits

Commit only in a worktree made for the task, never with `Branch: here`. Follow the style of the project's recent commits, and end the subject with the ID the script shows: `fix: apply the discount to the invoice total (L-007)`, or `(L-007, #123)` for one that is on the remote too.
