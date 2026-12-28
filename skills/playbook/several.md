# Several tasks

Each task goes through its own flow, in its own sub-agent and worktree, usually while the user is away. `issues.py batch` decides what runs and in what order. You start the agents, do the reviews and report.

## Check the list

Run `issues.py batch` with the IDs in the user's order, or with `--planned` for `all planned`. Add:

- `--mode "jump in"` or `--here`, if the user gave that option
- `--at-most 1`, if the app needs a port or a database and `AGENTS.md` doesn't say how to run a second copy of it

Tell the user at once what can't run and why. Then carry on with the rest without waiting for a reply.

## Run it

Do what each heading in the output says, then wait until a sub-agent ends:

- **Start now:** start one sub-agent per task, in the background, with the prompt below. (No sub-agents, or `--here`: do the tasks yourself, one at a time, by the same prompt.)
- **Review now:** do the Review and Finish steps of the task's flow ([bug.md](./bug.md) or [refactor.md](./refactor.md)) yourself, in that task's worktree. Tasks that never appear here don't need a review.

After each sub-agent that ends and each review, run the command the script printed last. Put the tasks that still have a sub-agent after `--running`, and the ones whose sub-agent ended since the last call after `--ended`. Leave out either one when it would be empty. Go on until it says that nothing is left to start.

The files and answers of a task stay with its sub-agent. If one is parked, leave its question for the user.

### The prompt

Fill in the two paths and the ID, and use the `begin` command the script printed:

```
Read <this skill's folder>/SKILL.md, then take L-005 through "Start or resume" from step 2, and through its flow to the end. The flow's files are in that same folder, not in the worktree. The project is in <main checkout>. Its begin command is: <command>

You are one of several agents, each on its own task, and nobody is there to answer you:
- Work only on this issue, and do all of it yourself, without sub-agents.
- When a step or a skill tells you to ask or wait, commit what you have, park the issue with the question, and end.
- Tell "diagnosing-bugs" not to ask. It then tests its hypotheses in order.
- Go on through Finish. Most tasks have no Review step. Only if the script prints "Review" as the next step, end there, because the main agent does that one.

End with one line: the ID, and whether it is finished, parked or ready for review.
```

With `--here`, add `--here` to its `worktree` command, commit nothing, and do the Review step too.

## Report

Give the user the script's last list, in this order:

1. **Parked:** each question, and `/playbook <id>: <answer>` to continue it.
2. **Finished:** the branches in the order to merge them, with one line each on what changed. The rest is in each issue's Report.
3. **Didn't run,** and why.
