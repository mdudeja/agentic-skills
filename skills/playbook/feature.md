# Feature

```
issues.py steps <id> "Explore" "Settle open questions" "Agree the plan"
```

## Explore

Call `search` for the area, then read the most similar feature from its entry point to its tests. (No indexer: grep for it.) Look for:

- what can be reused, and the seam where this belongs
- the terms in `GLOSSARY.md` that apply
- anything in `docs/adr/` or the project plan that the request conflicts with

## Settle open questions

- **A conflict with a decision record or the project plan:** park with it. Once the user answers, call the Skill tool with "grilling" and "domain-modeling" to settle it.
- **Ordinary questions:** park with all of them together, numbered, each with the answer you recommend.
- **Nothing is open:** tick this step.

You may mention that a prototype would settle a question. Build one only when the user asks: call the Skill tool with "prototype", give it the worktree's folder, and bring its answer back here.

## Agree the plan

Follow [plan.md](./plan.md). The plan covers:

- **What changes,** and what won't
- **Acceptance criteria,** each something the user could check
- **Slices,** in order, each with the seam it is tested at
- **Docs** that will change, Markdown only
- **How it fits:** a new feature or an extension of one, and one feature or several

When one of these applies, it goes to the user as a question with the plan:

- **It extends a feature whose branch isn't merged:** will they merge that first, or should this build on its branch?
- **It is really several features:** which part is this issue, and is the split right?

After the yes:

1. **Record how it fits.**
   - **It extends a feature:** `issues.py set <id> extends=<id>`. Then `issues.py worktree <id>`, with `--from <its branch>` to build on that one.
   - **It is several:** keep this issue's part here. Log each of the others with `issues.py add`, with `--needs <id>` where one depends on another, and put its part of the plan in its file.
2. **Record the approval,** with one step per slice, named after what it delivers:

   ```
   issues.py approve <id> "<slice>" "<slice>" "Finish"
   ```

   If it says to stop, tell the user the plan is saved and how to start the build.

## Each slice

Call the Skill tool with "tdd". Tell it that the seams in the plan are confirmed. Build this slice only, commit it, and tick it.

If the plan turns out to be wrong, write down why under Plan and run `issues.py steps <id> "Agree the plan"`. Finished slices stay ticked.

## Finish

Follow [finish.md](./finish.md). The report lists each acceptance criterion with the test or output that shows it is met.
