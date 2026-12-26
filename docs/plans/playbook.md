# Playbook: one flow for day-to-day work

Status: **draft, main decisions settled on 2026-12-26.** Phase 1 is built and merged in the indexer repo. Next: decide on the agentic.nvim changes below, then phase 2.

## Goal

Say what you need ("fix L-007", "add export to CSV", "start a new project") and the agent follows the right route from request to reviewed branch, calling the skills that already exist. Several tasks can run in one repo at once without touching each other.

## What exists and what is missing

| Stage | Have | Missing |
|---|---|---|
| Take in a request | `issues` | |
| Settle what to build | `grilling`, `domain-modeling`, `codebase-design` | A quick prototype when talking can't settle it |
| Isolate the work | | Worktrees |
| Build | `tdd` | |
| Find a bug's cause | | A diagnosis method |
| Review | `review-changes` | |
| Finish | | A definition of done |
| Connect the stages | | The playbook |

Matt Pocock's repo has skills for two of the gaps, `prototype` and `diagnosing-bugs`. Neither depends on a skill we lack, so both can be imported nearly as they are. His own flow (`ask-matt`, `to-spec`, `implement`) relies on his setup skill, his tracker labels and skills that only a person can start, so we write our own.

## What we build

One new skill, two imports, and a change to the indexer.

### 1. `playbook` (new)

`SKILL.md` holds what every route shares: choosing the route, the stops and the definition of done. Each route is its own file, so only one is loaded.

```
skills/playbook/
  SKILL.md          choose a route, the stops, definition of done
  worktree.md       isolate the work, read before the first change
  new-project.md
  feature.md
  bug.md
  docs.md
  refactor.md
```

It starts only by name, such as `/playbook bug L-007`. Work done without it follows no special rules.

| Route | Steps |
|---|---|
| **New project** | Grill on purpose, users and constraints → glossary and first decisions → choose the stack → a skeleton that runs, with one real test, lint, type check and CI → `AGENTS.md` → indexer → first feature through the feature route |
| **Feature** | Fetch or log the issue → explore the code → settle open questions → prototype if needed → **agree the plan** → worktree → `tdd`, one slice at a time → done |
| **Bug** | Fetch or log the issue → worktree → a command that fails because of this bug → cause → failing regression test → fix → look for the same mistake elsewhere → done |
| **Docs** | Name the reader and what they need to do → worktree → write from the code, not from memory → run every command and example → done. Uses `writing-for-agents` when the reader is an agent |
| **Refactor** | Find what depends on the code → tests that pin today's behaviour → **agree the plan** → worktree → small steps, tests passing after each → done |

**Size.** A small, clear change skips the grilling, the prototype and the plan. It still gets its own branch, a test and the definition of done. A feature too big for one session is split into slices that each work on their own, logged as issues and run one at a time.

**The agent stops for you twice at most:**

1. **The plan**, for features, refactors and new projects: what will change, what won't, the acceptance criteria and where the tests go. This also gives `tdd` the test boundaries it must agree with you before writing a test.
2. **The result**: the finished branch, ready to merge.

Between the two it asks only when blocked, or when the work turns out to differ from the plan.

#### Isolating the work (`worktree.md`)

A worktree by default, so several tasks can run in one repo. With "here" (`/playbook bug L-007 here`), a branch in the main checkout instead: no setup, but only one task at a time, and only if the checkout is clean.

1. **Already in a linked worktree?** Use it. Some agents create their own.
2. **Otherwise create one** at `.worktrees/<task>` on a new branch, `<type>/<issue id>-<slug>`, from the up-to-date main branch. Ignore `.worktrees/` through `.git/info/exclude`, so the project's own files don't change.
3. **Make it usable.** A new worktree has only tracked files: install dependencies, and ask before copying `.env` files. Run the tests once before changing anything, so earlier failures aren't blamed on the task.
4. **Commit freely** on the task's branch.
5. **Finish.** Report the branch and path. Merge, push or remove the worktree only when the user asks, and never remove one with uncommitted work.

Rules for sub-agents:

- One that writes gets its own worktree, and its prompt names the absolute path.
- One that only reads gets the read-only line the other skills already use, and the path if there is a worktree.
- Two writers never share a worktree.

Uncommitted changes in the main checkout don't appear in a new worktree. If the task depends on them, the agent stops and asks.

### 2. `prototype` (import)

Throwaway code that answers one question: a clickable page for logic, or several variants for UI. It gets its own worktree and a `prototype/<name>` branch that is never merged. Only the answer goes into the plan, and the real version is built from scratch through `tdd`.

### 3. `diagnosing-bugs` (import)

The method for the bug route. Its main rule is to have a command that fails because of this bug before forming a theory. Obvious bugs skip to the regression test.

### 4. Worktree support in the indexer (its own repo)

An optional `worktree` field on every MCP tool, naming a linked worktree of the served repo.

- **Choosing it:** the server accepts only what `git worktree list` reports, so it can't be pointed at unrelated folders.
- **Opening it:** the server opens each worktree's index on first use and keeps it, instead of holding one for its whole life. The index starts as a copy of the main one with every file re-checked by content, so a large repo isn't parsed again. Queries already check files against disk, so a worktree needs no watcher at first.
- **No `init`:** a worktree without its own config uses the main checkout's. Its index is stored under the main data folder and deleted once the worktree is gone. This also fixes `IDXR_DATA_DIR`, which today would give every worktree the same database.
- **No silent mix-ups:** when the repo has linked worktrees, each answer names the checkout it came from. A path inside another worktree is answered from that worktree.
- **Watcher:** it reads `.gitignore` files but not `.git/info/exclude`, so it would watch everything in `.worktrees/`, `node_modules` included. It skips any folder that is a checkout of its own.

## What completes a loop

Three loops, each with an exit and a limit:

| Loop | Ends when | Gives up when |
|---|---|---|
| **Slice:** one failing test, then the code | The test passes, and so do its neighbours | The same failure survives three different fixes |
| **Review:** review, then fix | No violation of a documented standard, and nothing missing or wrong against the request | Two rounds have run: report what is left |
| **Task** | Every line of the definition of done has evidence | Blocked on a decision or access: report what was tried and what is needed |

**Definition of done**

- [ ] Each acceptance criterion is met, with the test or command output that shows it
- [ ] Each changed behaviour has a test that was seen failing first
- [ ] The full test suite, lint, type check and build pass, or the failures were there before the task
- [ ] It was run for real when there is something to run, not only tested
- [ ] `review-changes` has run and its findings are fixed or listed
- [ ] Docs, glossary and decisions match the new behaviour
- [ ] No debug output, prototype code or unrelated edits in the diff
- [ ] The issue is noted with the branch, and closed only after the merge

The final report covers each line. A check that couldn't run is reported as not run.

**Coverage.** The rule is per change, not a percentage for the whole repo: a percentage can be met with tests that check nothing. If the project has a coverage tool, use it to find changed lines no test reaches, then test them or say why not. If the project sets a threshold, it must still pass. If it has no tests, the plan says so and proposes the smallest setup.

## Problems found while planning

Tested on 2026-12-26 in a scratch clone of the indexer repo.

| Problem | Plan |
|---|---|
| **The indexer's MCP tools can't see a worktree.** The server is tied to one folder and its tools have no option to change it, so an agent in a worktree gets answers about the main checkout, with no warning. | Fixed by worktree support in the indexer (part 4). |
| **`review-changes` has the same problem**, because it calls those tools. | Add a line to it: in a worktree, name that worktree in each call. |
| **A private issue log doesn't exist in worktrees**, since git ignores it. With a tracked log, two tasks could both create `L-008`. | `issues` always reads and writes the log in the main checkout. |
| **Parallel tasks can share ports and databases.** Worktrees separate files only. | `worktree.md` says to check for fixed ports and shared databases before starting a server or running a migration, and to ask if there is a clash. |
| **`review-changes` and `issues` aren't installed** on this machine. | Install them with the playbook. If a skill is missing, the playbook says so and does that step in its plain form. |

`.worktrees/` inside the repo was chosen over a folder beside it because agents are often limited to the project folder. The main checkout's index left it out, and `bun test` skipped a hidden folder like it. Other test runners may need it excluded.

## Phases

Stop after each for review.

1. **Worktree support in the indexer** (done, merged as `f5822af`). Done when one server answers correctly for the main checkout and two worktrees that each define the same symbol differently, and a removed worktree's index is cleaned up.
2. **Imports:** `prototype` and `diagnosing-bugs`, with credits and README entries. Done when each has run once on a real case.
3. **`playbook` with `worktree.md` and the bug and feature routes**, plus the changes to `issues` and `review-changes`. Done when a real bug and a real feature run at the same time in one repo, each reaches a finished branch with no more than the planned stops, and the main checkout stays clean.
4. **The docs, refactor and new project routes.** Same test for each.
5. **After some weeks of use:** decide on running several slices in parallel, PR descriptions, and a retrospective that improves a project's `AGENTS.md`.

## Decisions made

| Decision | Reason |
|---|---|
| The agent commits on its own task branch; merging and pushing stay with the user | Work is saved and reviewable without touching main |
| The playbook starts only by name, for now | The user decides when a task needs it |
| No worktree rule outside the playbook, so `worktree` is a file in it and not a separate skill | Follows from the decision above |
| Worktrees by default, not plain branches | One checkout holds one branch at a time, so parallel tasks would change each other's files |
| Worktree support in the indexer comes before the playbook | The playbook would otherwise start on a command-line workaround that is removed later |

## Proposed: worktree support in agentic.nvim

Not agreed yet. Found on 2026-12-26 by running the plugin's checkpoint code on scratch repos. The plugin works on one root folder, Neovim's working directory by default. With Neovim in the main checkout and an agent editing a worktree, `:AgenticChanges` and the review miss the edits, and a rollback restores 0 files. With Neovim opened in the worktree, all of them work.

All worktrees share one checkpoint list (`refs/agentic/checkpoints`). Without an active session the picker shows every checkout's, and main accepts a rollback to a worktree's checkpoint, which overwrites main's files.

1. **Label checkpoints with their checkout.** Show only the current checkout's, refuse a rollback to another's, and apply the limit of 200 per checkout. Worth doing regardless of the playbook.
2. **Snapshot every worktree before each turn.** Compare a worktree created during the turn with the commit it started from.
3. **Let `:AgenticChanges`, `:AgenticReview` and `:AgenticCheckpoints` pick a worktree:** the one the last turn changed, or ask if there were several. Rollback names the checkout it will change.

Recommended before phase 3. Phase 2 doesn't depend on it.
