# Docs

For work that is only documentation.

## Give each fact its place

Read the existing docs and the code they describe. Then sort what the request needs with [documentation.md](./documentation.md): what is missing, what is wrong, and what is written twice.

## Agree the plan

Follow [plan.md](./plan.md). The plan covers:

- **What will be written,** and in which file
- **What will be removed** or moved
- **What was left out,** and why

After the yes, record the approval with one entry per file:

```
issues.py approve <id> "<file>" "<file>"
```

If it says to stop, tell the user the plan is saved and how to start the writing.

## Each file

Write from the code, not from memory or older docs, and run every command you write down. For `AGENTS.md`, call the Skill tool with "writing-for-agents" first. Commit the file and tick it.

If the code is wrong and the docs were right, log it with `issues.py add` and name its ID in the report.

## Finish

Follow [finish.md](./finish.md). Skip its checks if only Markdown changed.
