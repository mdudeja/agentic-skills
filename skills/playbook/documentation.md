# What gets written down, and where

Every fact is written once, in one place, and only if it needs writing:

1. **Can the code, a config file or the indexer tell you?** Leave it out.
2. **Is it already written somewhere?** Update it there, and link to it from anywhere else.
3. **Otherwise,** use the narrowest place that fits. Something about one symbol stays in the code. Markdown is for what is project-wide, affects several places, or would trip up someone doing similar work.

| Place | Holds |
|---|---|
| Doc comment | What a public symbol is for, and what its caller needs to know |
| Inline comment | Why one particular line is odd |
| Commit message | Why this change was made |
| Issue | What was asked, the plan, the cause of a bug, the report |
| `AGENTS.md` (`CLAUDE.md` points to it) | A short overview, commands, conventions, defaults, how a second copy runs, assumptions and traps. Kept short, because every session loads it |
| `README.md` | What the project does, how to install and run it, what a user needs to know |
| `GLOSSARY.md`, `docs/adr/` | The project's own terms, and surprising choices that are hard to reverse. Both through the "domain-modeling" skill |
| `.env.example` | Which settings exist, without real values |
| `CONTRIBUTING.md`, `LICENSE`, changelog, user guides, deployment steps | Written only when the user asks |

## Doc comment rules

These go into the project's `AGENTS.md`, so they also hold for work done without this skill:

- Every public class, function, method and type you add or change gets a doc comment, in the format the language's documentation generator reads (JSDoc, docstrings, rustdoc and so on).
- The first sentence says what it is for and makes sense alone, because generators use it as the summary.
- After that, only what the signature doesn't show: units, side effects, errors, what an empty result means.
