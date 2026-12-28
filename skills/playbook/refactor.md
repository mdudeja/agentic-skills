# Refactor

Only for tasks the user calls a refactor. Restructuring that a bug fix or a feature needs is part of that task. Behaviour stays the same throughout.

## Find what depends on it

Call `graph` with mode `impact` on the code that will change. (No indexer: grep for the names that will change.) Note the callers, and which of today's behaviour has no test.

## Agree the plan

Follow [plan.md](./plan.md). The plan covers:

- **What will be easier** afterwards
- **What moves,** and which public names change
- **Behaviour that stays the same,** and which parts of it have no test yet
- **Steps,** in order, each leaving the code working

After the yes, record the approval with one entry per step of the change:

```
issues.py approve <id> "<step>" "<step>"
```

If it says to stop, tell the user the plan is saved and how to start the build.

## Pin today's behaviour

Write the missing tests against the old code, and commit them before anything changes. Code too tangled to test gets the smallest change that makes it testable, in a commit of its own. If nothing is missing, tick this step.

## Each step

Make this step's change only, run the tests, commit, and tick it. Remove old names and temporary wrappers in the last one.

- **A pinned test's expected result would have to change:** behaviour changed. Park with what differs.
- **You find a bug:** log it with `issues.py add`, name its ID in the report, and leave it as it is.
- **The plan turns out to be wrong:** write down why under Plan and run `issues.py steps <id> --flow replan`.

## Review

Call the Skill tool with "review-changes". Give it the commit in `Started from` as the fixed point, the issue file as the spec, and the worktree's folder. Fix what goes against the plan or a documented standard, and list its judgement calls in the report. One round is enough.

## Finish

Follow [finish.md](./finish.md).
