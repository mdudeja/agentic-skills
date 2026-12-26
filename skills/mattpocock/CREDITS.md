# Credits

The skills in this folder are by Matt Pocock, from [mattpocock/skills](https://github.com/mattpocock/skills), under the [MIT licence](LICENSE).

This is a selection of that repo's skills, not all of them.

Changed in this copy:

- `code-review` is renamed `review-changes`, because Claude Code has a built-in `/code-review`.
- `review-changes` fetches issues with this repo's `issues` skill, instead of relying on `setup-matt-pocock-skills`, which isn't included.
- `review-changes` and `improve-codebase-architecture` have an `argument-hint`.
- `improve-codebase-architecture`, `review-changes` and `diagnosing-bugs` use the `agentic-indexer` tools when they are available.
- `diagnosing-bugs` stops at the first feedback loop that works, and asks the user after three methods have failed.
- `review-changes`, `improve-codebase-architecture`, `codebase-design` and `grilling` tell their sub-agents not to change the repo.
