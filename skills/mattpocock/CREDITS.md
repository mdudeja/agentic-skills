# Credits

The skills in this folder are by Matt Pocock, from [mattpocock/skills](https://github.com/mattpocock/skills), under the [MIT licence](LICENSE).

This is a selection of that repo's skills, not all of them.

Changed in this copy:

- `code-review` is renamed `review-changes`, because Claude Code has a built-in `/code-review`.
- `review-changes` fetches issues with this repo's `issues` skill, instead of relying on `setup-matt-pocock-skills`, which isn't included.
- `review-changes` and `improve-codebase-architecture` have an `argument-hint`.
- `improve-codebase-architecture`, `review-changes`, `diagnosing-bugs` and `prototype` use the `agentic-indexer` tools when they are available.
- `diagnosing-bugs` stops at the first feedback loop that works, asks the user after three methods have failed, and waits for them to confirm the ranked hypotheses before testing any.
- `prototype` is laid out as numbered steps. It confirms the question before building, gets its own branch and worktree, and keeps UI variants rough.
- `review-changes`, `diagnosing-bugs` and `prototype` can work in a worktree the caller names. `review-changes` takes the caller's issue file as the spec, `prototype` hands its answer back to a skill that called it, and `tdd` doesn't ask again about seams that are already confirmed.
- `review-changes`, `improve-codebase-architecture`, `codebase-design` and `grilling` tell their sub-agents not to change the repo.
