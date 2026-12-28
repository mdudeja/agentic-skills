---
name: playbook
description: Takes a bug or a feature from request to a branch that is ready to merge, in its own git worktree, with the plan, questions and progress kept in an issue file.
argument-hint: "bug|feature|<id> [here] [jump in] [only plan]: <description, answer or comment>"
disable-model-invocation: true
---

# Playbook

The issue file holds everything about a task: status, branch, plan, questions, progress and report. Its script decides where work starts, and printing the next step is how it moves you on. The user makes every other decision.

Call the Skill tool with "issues" now. `issues.py` below is the script in that skill's folder. It can be run from any location within the repository.

## Read the request

| Request                               | Meaning                                             |
| ------------------------------------- | --------------------------------------------------- |
| `bug: the total ignores the discount` | A new task, with its type and description           |
| `feature L-012 only plan`             | An issue, the type the user gives it, and an option |
| `L-012: round half up instead`        | An issue, with an answer or comment                 |

- **Before the colon:** the type (`bug`, `feature` or `change`), the ID and the options. Without a colon, options come right after the ID.
- **After the colon:** the user's own words. An option's name in there is only text.
- **Options:** `here`, `jump in` and `only plan`, with or without `--`.

Only bugs, features and changes have a flow so far. If the request is anything else, say so and stop. If a new task has no type, ask whether it is a bug or a feature.

## Start or resume

1. **For a new task,** log it with the `issues` skill, then come back here with its ID. If the message held several requests, ask which one to work on.
2. **Run `issues.py begin <id>`** with what the user gave: `--type`, `--mode "only plan"` or `--mode "jump in"`, and `--comment` for an answer or comment.
3. **If it says to stop,** show the user what it printed and end there.
4. **Read [worktree.md](./worktree.md)** and run `issues.py worktree <id>`, with `--here` for that option if the user gave it.
5. **Open the flow:** [bug.md](./bug.md) for a `bug`, [feature.md](./feature.md) for a `feature` or `change`. Go to the step the last command printed. If the issue has no steps yet:
   - **It was reopened before merging:** run `issues.py steps <id> "<what the user asked, in a few words>" "Finish"`, and do that work test-first.
   - **Otherwise:** run the `steps` command at the top of the flow.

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
