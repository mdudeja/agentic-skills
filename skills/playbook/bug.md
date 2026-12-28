# Bug

```
issues.py steps <id> "Failing test" "Cause and fix" "Apply the fix" "Same mistake elsewhere" "Finish"
```

## Failing test

Call `search` with the error message or the feature's name to find the code. (No indexer: grep for it.) Then write a test that fails with the reported symptom.

- **It fails with that symptom:** tick this step.
- **No test reproduces it:** go to [Diagnose](#diagnose).

## Cause and fix

Write all four in the issue file, under Cause and fix, with "none" where there is none:

- **Cause:** what is wrong, and where.
- **Fix:** what you will change.
- **Public interfaces changed:** functions, commands or formats that others use and that will behave differently, apart from the bug itself.
- **Other reasonable fixes:** ones that would leave the user with different behaviour.

If the last two both say "none", tick this step. Otherwise park, with the choice as the question.

If the user's answer shows that the test checks something other than the reported bug, remove that test, run `issues.py untick <id> "Failing test"`, and go back to that step.

## Apply the fix

Make the change and run the test.

- **It passes:** commit the fix with its test, and tick this step.
- **It still fails:** undo the fix and go to [Diagnose](#diagnose).

## Diagnose

This step is on the list only when the two above lead here:

```
issues.py steps <id> "Diagnose" "Same mistake elsewhere" "Review" "Finish"
```

Call the Skill tool with "diagnosing-bugs". Give it the symptom, what you tried, and the worktree's folder. When it is done, write the cause and the fix in the issue file, commit the fix with its test, and tick this step.

## Same mistake elsewhere

State the cause in one sentence. Call `references` on the function or field that was misused, and `search` for code shaped like the faulty lines. (No indexer: grep for both.)

- **Places that share the cause:** fix each with a failing test of its own, and a commit of its own.
- **A different problem you noticed:** log it with `issues.py add`, and name its ID in the report.

## Review

Call the Skill tool with "review-changes". Give it the commit in `Started from` as the fixed point, the issue file as the spec, and the worktree's folder. Fix what goes against the request or a documented standard, and list its judgement calls in the report. One round is enough.

## Finish

Follow [finish.md](./finish.md).
