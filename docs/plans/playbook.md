# Playbook: one flow for day-to-day work

Status: **draft, main decisions settled on 2026-12-26.** Phase 1 is built and merged in the indexer repo. The agentic.nvim changes below are built and committed. The two skills of phase 2 are imported (`572e592`), reviewed, credited and in the README. `diagnosing-bugs` has been tried on a real bug in a scratch copy; `prototype` hasn't been tried yet. All routes are settled and written up below: bugs, features, lists of tasks, docs, refactors and new projects. Next: an optimization pass over the whole plan, then building it.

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
  documentation.md  what gets written down and where, read by every route
  several.md        run a list of tasks, read when the request has more than one
  new-project.md
  feature.md
  bug.md
  docs.md
  refactor.md
```

It starts only by name, such as `/playbook bug L-007`. Work done without it follows no special rules.

**How it is written.** Agents skip tools that aren't named in a step, and follow nested conditions unreliably. So every choice is made once, at the top of `SKILL.md`: the route, and which [shortcuts](#shortcuts) the user gave. After that, a route file is a numbered list with one action per step, each naming the skill or tool to call and ending in something that can be checked.

| Route | Steps |
|---|---|
| **New project** | Settle what it is → choose the stack → **agree the plan** → a skeleton that runs → CI, if wanted → starting docs → record the first features → report. Steps [below](#the-new-project-route) |
| **Feature** | Fetch the issue → explore the code → settle open questions → **agree the plan** → record it → worktree → `tdd`, one slice at a time → run it for real → done. Steps [below](#the-feature-route) |
| **Bug** | Fetch or log the issue → worktree → find the code → a failing test → cause → fix → look for the same mistake elsewhere → done. Steps [below](#the-bug-route) |
| **Docs** | Fetch the issue → give each fact its place → **agree what goes where** → worktree → write from the code → run every command → done. Steps [below](#the-docs-route) |
| **Refactor** | Fetch the issue → find what depends on the code → **agree the plan** → worktree → tests that pin today's behaviour → small steps, tests passing after each → clear leftovers → done. Steps [below](#the-refactor-route) |

**Prototype.** While settling open questions, one that has to be seen or tried goes to `prototype`. Questions that can be answered in words don't.

#### Shortcuts

Phrases in the request, on any route. They combine, and the agent never picks them itself:

| Say | What changes |
|---|---|
| `here` | Work in the current checkout, on the current branch. No worktree, no new branch and no commits: the changes are left for the user to review and commit |
| `no issue` | Nothing is logged. The final report carries what the issue would have: the cause of a bug, or a feature's plan |
| `jump in` | No questions and no waiting before the result. The plan or ranked causes, and every assumption made, go in the final report. Skills that wait for an answer are told not to ask. It still stops when blocked, before copying `.env` files, and before changing a file that has the user's uncommitted edits |

`/playbook bug here, no issue, jump in: the total ignores the discount` is the quickest form. The failing test, the check for the same mistake elsewhere and the definition of done stay. A fix that needs none of those doesn't need the playbook.

**The agent has two fixed stops:**

1. **The plan**, for features, refactors, docs and new projects.
2. **The result**: the finished branch, ready to merge.

Settling a feature's open questions can add more, since `grilling` asks in rounds and `prototype` confirms its question. A bug has no plan to agree. Its first stop is a question about the cause or the fix, and only when there is one to ask.

After the plan it asks only when blocked, or when the work turns out to differ from the plan.

#### The bug route

1. **Get the issue.** Call `issues` to fetch it, or to log a new one.
2. **Isolate the work** with `worktree.md`.
3. **Find the code.** Call `search` with the error message or the feature's name. (No indexer: grep for it.)
4. **Make it fail.** Write a test that fails with the reported symptom.
5. **Find the cause.** The only branch in the route:
   - **The test fails, and you can point to the line that causes it:** go to step 6.
   - **Anything else, including a bug no test reproduces:** call `diagnosing-bugs`. It has other ways to reproduce a bug, shows its ranked causes and waits, then fixes it. Go to step 7 afterwards.
6. **Fix it**, then rerun the failing test. When there is more than one reasonable fix and the user would notice the difference, ask which one first.
7. **Look for the same mistake elsewhere.** State the cause in one sentence, then call `references` on the code that was fixed. Check each place for the same cause, and that it still works with the fix. (No indexer: grep for it.) The same cause is fixed in the same task, with its own failing test. A different cause is logged as a new issue, or only listed in the report with `no issue`.
8. **Update the docs** with `documentation.md`.
9. **Finish** with the definition of done.

The question in step 6 is there because the trial's real bug could be fixed on either side. Both sessions that stopped to show their ranked causes also asked which side was right, and the sessions that didn't stop chose for themselves. So `diagnosing-bugs` stays as it is for now.

#### The feature route

1. **Get the issue** with `issues`, when the request names one. A feature described in the request is recorded in step 5, once it is clear what it is.
2. **Explore.** Call `search` for the area, then read the most similar existing feature from its entry point to its tests. (No indexer: grep for it.)
3. **Settle open questions.** The only branch in the route:
   - **Something undecided would change what gets built:** call `grilling` and `domain-modeling`. A question that has to be seen or tried goes to `prototype`.
   - **Nothing like that:** go to step 4.
4. **Agree the plan, and wait.** One message with:
   - what will change, and what won't
   - the acceptance criteria
   - the slices in order, and where the tests go
   - which Markdown docs will change, or "none"
   - suggested splits, when parts could be merged separately and still be useful, and the question whether to record one issue or several
   - with a remote tracker, the question whether to post it there
5. **Record the plan** with `issues`, as the user answered:
   - **Post it remotely:** a new issue of type feature, or a comment when the feature came from a remote issue.
   - **Otherwise:** the local log, if the project has one. Without one, the plan goes in the final report.

   With several issues, only the first is built now. The user starts the others.
6. **Isolate the work** with `worktree.md`. Glossary and decision changes from step 3 are the branch's first commit, so the main checkout stays clean.
7. **Build.** Call `tdd`, one slice at a time, with a commit after each. The plan already agreed where the tests go.
8. **Check what else is affected.** Call `changes` with `since` set to the task's starting commit. (No indexer: `git diff <starting commit>`.) It marks each declaration as added `+`, changed `~` or removed `-`:
   - **Each `~`:** call `references` on it, and check that every use still works. (No indexer: grep for it.)
   - **Each `-`:** call `search` for its name, and check that nothing still uses it. (No indexer: grep for it.)
9. **Run it for real.** Go through each acceptance criterion in the running app or command.
10. **Update the docs** with `documentation.md`.
11. **Finish** with the definition of done.

With `jump in`, steps 3 and 4 don't ask or wait: open questions, including any for `prototype`, become stated assumptions. The feature stays one issue, and nothing is posted remotely.

#### Several tasks at once (`several.md`)

`/playbook bugs L-001 to L-004`, or a mix of bugs and features. Each task follows its own route. The main agent plans, asks, reviews and reports; sub-agents do the work in between.

1. **Fetch every issue** with `issues`, and give each its route.
2. **Explore each one.** Call `search` for its area, to see which tasks touch the same code. (No indexer: grep for it.) Draft the plan for each feature.
3. **Set the order** before any work is handed out. A task that needs another's code comes after it and starts from its branch. All others start from main, so each can be merged or rejected separately.
4. **Ask everything in one message, and wait:** the feature plans, the open questions, the order, and whether `.env` files may be copied into the worktrees. With no features and no questions, state the order and carry on. This is the last question before the report.
5. **Hand out the work:** one sub-agent, worktree and branch per task, in the order from step 3 and at most three at a time. Each prompt names the route file, the agreed plan, the branch to start from and the worktree's absolute path, and says not to ask but to park. (No sub-agents: do the tasks one after another.)
6. **Review each branch** with `review-changes`, then test-merge the finished branches to find conflicts between them.
7. **Report once:** each task's branch, status, assumptions and open question, and the order to merge in.

**Parking.** A task is parked when it needs a decision that testing can't settle: more than one reasonable fix, a change that would break something else, or missing access. Its sub-agent commits what it has, such as the failing test, and hands the question back. Independent tasks carry on. A task that builds on a parked one is parked too.

Ranked causes don't park a task, because they can be tested. `diagnosing-bugs` is told not to ask, so it works through its list and reports the ranking.

**With `jump in`**, step 4 is skipped, and a choice between reasonable options is made and reported as an assumption. A task is still parked when it is blocked.

**With `here`**, the list is strictly linear: the main agent does one task at a time, in the current checkout, and starts no sub-agent to work on one. The result is one uncommitted diff, so the report lists the changed files per issue. A parked task's edits are saved as a patch outside the project and taken out before the next one starts, without touching the user's own edits. Its question and the patch's path go in the report.

#### What gets written down (`documentation.md`)

Every fact is written once, in one place, and only if it needs writing. For each one:

1. **Can the code, a config file or the indexer tell you?** Leave it out.
2. **Is it already written somewhere?** Update it there, and link to it from anywhere else.
3. **Otherwise,** put it in the narrowest place that fits. Something about one symbol stays in the code. Only what is project-wide, affects several places, or would trip up someone doing similar work goes in a Markdown file.

| Place | Holds | Written when |
|---|---|---|
| **Doc comment** | What a public symbol is for, and what its caller needs to know | The symbol is added or changed |
| **Inline comment** | Why one particular line is odd | The line is written |
| **Commit message** | Why this change was made | Every commit |
| **Issue** | What was asked, the agreed plan, the cause of a bug | Every task, unless `no issue` |
| **`AGENTS.md`** (`CLAUDE.md` points to it) | A short overview of the project, its languages and tools, commands, conventions, port and database defaults, assumptions made in the plan, and traps | At setup, then when a task reveals something |
| **`README.md`** | What the project does, how to install and run it, what a user needs to know | At setup, then when any of that changes |
| **`GLOSSARY.md`** | What the project's own words mean | A term is settled (`domain-modeling`) |
| **`docs/adr/`** | Why a surprising, hard-to-reverse choice was made | Rarely (`domain-modeling`) |
| **`.env.example`** | Which settings exist, without real values | A setting is added |
| **`CONTRIBUTING.md`, `LICENSE`, changelog, user guides, deployment steps** | | The user asks. After that they are kept up to date |

**Doc comments.** Written as if a generator will publish them as API documentation, in the format the language's own generator reads: JSDoc or TSDoc, Python docstrings, rustdoc, Go doc comments, LuaCATS.

- Every public class, function, method and type that a task adds or changes gets one. Public means usable from outside its module.
- The first sentence says what it is for and makes sense alone: generators and the indexer's `outline --docs` show only that line.
- After it comes only what a caller can't see in the signature: units, limits, side effects, errors, what an empty result means, the order calls must be made in. Types already in the signature aren't repeated.
- An example is added when correct use isn't clear from the signature.
- Untouched code isn't documented along the way. The user can fill those gaps with the indexer's summaries (`write_to_source: true`), which write one line on what a declaration does, or ask for them through the docs route.

New projects get these rules as a short part of `AGENTS.md`, so they also hold for work done without the playbook.

**A line in `AGENTS.md`** has to earn its place, because every session loads it. A lesson goes there when it affects more than one place and someone would probably repeat the mistake without it. If a test or lint rule can prevent the mistake, add that instead. The agent adds lines on the task's branch and lists them in the report.

**The docs step in every route:**

1. Call `changes` with `since` set to the task's starting commit, and check that each public declaration marked `+` or `~` has a correct doc comment. (No indexer: `git diff <starting commit>`.)
2. List every name, command, setting and visible behaviour that changed, and grep the Markdown docs and `.env.example` for each. Done when every match is true.
3. Name what the task taught that isn't in the code, and give it its place from the table. "Nothing" is a normal answer.

Outdated docs that the task didn't cause are listed in the report and left alone. Docs change on the task's own branch, so they are never wrong after a merge.

#### The docs route

For work that is only documentation: setting up `AGENTS.md` or the README, a file such as `CONTRIBUTING.md`, removing duplicates, filling in missing doc comments.

1. **Get the issue** with `issues`, when the request names one.
2. **Give each fact its place** with the test in `documentation.md`. Read the existing docs first, to find what is already written.
3. **Agree what goes where, and wait.** One short message: what will be written and in which file, what will be removed as a duplicate, and what was left out and why.
4. **Isolate the work** with `worktree.md`.
5. **Write from the code.** Check each statement against it, not against memory or older docs. Call `writing-for-agents` for `AGENTS.md`.
6. **Try it.** Run every command and example as written, and check every link.
7. **Finish** with the definition of done. Lines about tests are marked as not applicable.

When the code looks wrong rather than the docs, the code isn't touched: it is logged as a bug, or listed in the report with `no issue`.

#### The refactor route

Only for tasks the user calls a refactor: changing how code is built without changing what it does. Restructuring that a bug fix or feature needs along the way is part of that task and stays in its route. A user without a target can start `improve-codebase-architecture`, and bring its result here.

1. **Get the issue** with `issues`, when the request names one. A refactor isn't logged as an issue of its own.
2. **Find what depends on it.** Call `graph` with mode `impact` for the affected files and tests, then `references` on each public symbol that will change. (No indexer: grep for them.)
3. **Agree the plan, and wait.** One message with:
   - what will be easier afterwards
   - what moves, and which public interfaces change
   - the behaviour that must stay the same, and which parts of it have no test yet
   - any change needed before the code can be tested at all
   - the steps in order, with suggested splits
   - when the issue is a remote one, the question whether to post the plan there as a comment

   The plan is added to the issue if there is one, and otherwise goes in the final report.
4. **Isolate the work** with `worktree.md`.
5. **Pin today's behaviour.** Write the missing tests against the old code, at a level the refactor won't change. Break the code briefly to see each one fail, then restore it. These tests are committed first. Code too tangled to test gets the smallest change that makes it testable, named in the plan and in a commit of its own before the tests.
6. **Change it in small steps.** Run the tests and commit after each. The pinned tests aren't edited: needing to edit one means behaviour changed.
7. **Clear leftovers.** Call `references` on every old name, then remove unused code and temporary wrappers. (No indexer: grep for them.)
8. **Update the docs** with `documentation.md`.
9. **Finish** with the definition of done.

A bug found along the way keeps its behaviour and is logged, or listed in the report with `no issue`. If it blocks the refactor, the agent asks.

#### The new project route

Runs in the current folder, which the user creates for the project. If it already has files in it, the agent asks before going on. If it isn't a git repository yet, the agent runs `git init`. There is no worktree and no commit: the user goes through the result and makes the first commit.

1. **Settle what it is.** Call `grilling` and `domain-modeling` on who it is for, what the first version does and doesn't do, and the constraints. The glossary and any decision records are written along the way. (This is what `grill-with-docs` does, but only a user can start that one.)
2. **Choose the stack.** Recommend one with reasons, and check current versions online, not from memory.
3. **Agree the plan, and wait.** One message with:
   - the purpose, and the first version's features in order
   - the stack
   - defaults such as ports and database, and every assumption
   - whether the issue log is kept in git or private, which `issues` needs to know before it logs anything (left out with `no issue`)
   - whether to set up CI, with a recommendation: which service, what it runs, and whether and how it deploys
4. **Settle the CI details,** if the user wants CI and the plan left something open, such as the registry or where it deploys to.
5. **Build a skeleton that runs:** the thinnest working version, with one real test, lint, a type check, and one command that runs all the checks.
6. **Set up CI,** if the user wants it. It runs that same command.
7. **Write the starting docs** with `documentation.md`: `AGENTS.md` with the defaults, the assumptions and the doc comment rules, `CLAUDE.md` pointing to it, the README, and `.env.example` if there are settings.
8. **Record the first version's features** with `issues`.
9. **Report, and stop.** Say how to install, run and check it, and that the first commit has to come before any other route, because worktrees start from a commit.

With `no issue`, step 8 is skipped and the features are listed in the report. With `jump in`, the agent assumes the purpose and stack, and sets up no CI.

#### Isolating the work (`worktree.md`)

A worktree by default, so several tasks can run in one repo. With `here`, only steps 4 and 5 apply, and before them, noting which files already have uncommitted changes, so the report can tell the user's edits from the task's. The starting commit is the current `HEAD`. If the task has to change one of those files, tell the user and wait.

1. **Run `scripts/worktree.sh <type>/<issue id>-<slug>`.** The script handles the cases, so the agent has nothing to decide: it uses the current linked worktree if there is one, otherwise ignores `.worktrees/` through `.git/info/exclude` and creates `.worktrees/<task>` on a new branch from the up-to-date main branch. It prints the folder to work in, the **starting commit**, and any uncommitted files in the main checkout. Later steps compare with that commit: the default, `HEAD`, misses everything the task has already committed, and main may have moved on.
2. **Tell the user about those uncommitted files** if the task touches them, and wait.
3. **Install dependencies**, and ask before copying `.env` files. A new worktree has only tracked files.
4. **Run the tests once** before changing anything, so earlier failures aren't blamed on the task.
5. **Check for clashes** before each command that starts a server, runs a migration or runs tests that need either: is its port taken, or its database used by another checkout? Use a free port or a separate database if the project lets you set one. Otherwise wait for the other task to finish with it, and ask if that task isn't yours.
6. **Work and commit freely** on the task's branch.
7. **Report the branch and path.** Merging, pushing and removing the worktree wait for the user to ask. One with uncommitted work is never removed.

Rules for sub-agents:

- One that writes gets its own worktree, and its prompt names the absolute path.
- One that only reads gets the read-only line the other skills already use, and the path if there is a worktree.
- Two writers never share a worktree.
- One that writes checks for port and database clashes itself (step 5). Its prompt says which other tasks are running.

### 2. `prototype` (import)

Throwaway code that answers one question: a clickable page for logic, or several variants for UI. It gets its own worktree, `.worktrees/prototype-<name>`, and a `prototype/<name>` branch that is never merged and stays when the worktree is removed. Only the answer goes into the plan, and the real version is built from scratch through `tdd`.

### 3. `diagnosing-bugs` (import)

The method for the bug route. Its main rule is to have a command that fails because of this bug before forming a theory. Before testing its ranked causes it shows them to the user and waits, unless told not to ask.

**When to use it:** for a bug that resists a first look. If one look at the code explains the bug and a failing test confirms it, go straight to the fix. In a trial on 2026-12-27, two sessions with the skill and two without all fixed the same planted bug, and the skill cost about 40% more. It hasn't been tried on a bug that reading can't explain.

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
- [ ] Each changed behaviour has a test that was seen failing first. For a refactor: the pinned tests pass unedited
- [ ] The full test suite, lint, type check and build pass, or the failures were there before the task
- [ ] It was run for real when there is something to run, not only tested
- [ ] `review-changes` has run against the starting commit, and its findings are fixed or listed
- [ ] Every public symbol added or changed has a correct doc comment, and the Markdown docs match the new behaviour
- [ ] No debug output, prototype code or unrelated edits in the diff
- [ ] The issue, if there is one, is noted with the branch, and closed only after the merge

The final report covers each line. A check that couldn't run is reported as not run.

**Coverage.** The rule is per change, not a percentage for the whole repo: a percentage can be met with tests that check nothing. If the project has a coverage tool, use it to find changed lines no test reaches, then test them or say why not. If the project sets a threshold, it must still pass. If it has no tests, the plan says so and proposes the smallest setup.

## Problems found while planning

Tested on 2026-12-26 in a scratch clone of the indexer repo.

| Problem | Plan |
|---|---|
| **The indexer's MCP tools can't see a worktree.** The server is tied to one folder and its tools have no option to change it, so an agent in a worktree gets answers about the main checkout, with no warning. | Fixed by worktree support in the indexer (part 4). |
| **`review-changes` has the same problem**, because it calls those tools. | Add a line to it: in a worktree, name that worktree in each call. |
| **A private issue log doesn't exist in worktrees**, since git ignores it. With a tracked log, two tasks could both create `L-008`. | `issues` always reads and writes the log in the main checkout. |
| **Parallel tasks can share ports and databases.** Worktrees separate files only. | Step 5 of `worktree.md`. Every agent and sub-agent does it, in a worktree or not. |
| **`review-changes` and `issues` aren't installed** on this machine. | Install them with the playbook. If a skill is missing, the playbook says so and does that step in its plain form. |

`.worktrees/` inside the repo was chosen over a folder beside it because agents are often limited to the project folder. The main checkout's index left it out, and `bun test` skipped a hidden folder like it. Other test runners may need it excluded.

## Changes to `issues`

- A `feature` type, for something new. `change` is for altering what exists.
- A Plan section in the local log's format, for an agreed plan.
- Creating a remote issue, or commenting on one, with a plan the user agreed to post. Today it only moves a logged issue there. It uses the tracker's own label or type for features if there is one.
- The log is always the one in the main checkout, as described above.

## Phases

Stop after each for review.

1. **Worktree support in the indexer** (done, merged as `f5822af`). Done when one server answers correctly for the main checkout and two worktrees that each define the same symbol differently, and a removed worktree's index is cleaned up.
2. **Imports:** `prototype` and `diagnosing-bugs`, with credits and README entries. Done when each has run once on a real case.
3. **`playbook` with `worktree.md`, `several.md` and the bug and feature routes**, plus the changes to `issues` and `review-changes`. Done when a real bug and a real feature run at the same time in one repo, each reaches a finished branch with no more than the planned stops, and the main checkout stays clean. Then a mixed list runs unattended, with one bug that has two reasonable fixes: that one is parked with its question, and the rest finish. This also tests whether sub-agents hand questions back reliably.
4. **The docs, refactor and new project routes.** Same test for each. Then the `commit-message` skill and its shortcut in agentic.nvim.
5. **After some weeks of use:** decide on running several slices in parallel, PR descriptions, and a retrospective that improves a project's `AGENTS.md`.

## For the optimization pass

Once every route is settled, look for steps that cost more than they catch.

- **Feature route, step 8** (check what else is affected). The full test suite and type check should already catch most of it. It earns its place only where those are weak, such as untested callers or languages without types.

## Decisions made

| Decision | Reason |
|---|---|
| The agent commits on its own task branch; merging and pushing stay with the user | Work is saved and reviewable without touching main |
| With `here` it leaves the changes uncommitted | The branch is the user's, so the commit is too |
| Every feature gets a plan, however small | The agent doesn't judge what counts as small. The user skips the wait with `jump in` |
| The plan suggests splits, and the user decides how many issues to record | Splitting is not the agent's call |
| In a list, questions come first and a stuck task is parked | The user can leave while the rest finishes |
| The refactor route is only for tasks the user calls a refactor | Restructuring inside a bug fix or feature belongs to that task, whose route already checks the other places it affects |
| Each fact is written once, in the narrowest place that fits | Copies drift apart, and a long `AGENTS.md` isn't followed |
| Public symbols get doc comments a generator can publish | API documentation comes from the code, and stays out of the Markdown files |
| Nothing is posted to a remote tracker without asking | The user may not want every feature they work on to be public |
| A new project is left uncommitted, and stops after the skeleton | The user checks it, makes the first commit and picks what comes next |
| The playbook starts only by name, for now | The user decides when a task needs it |
| No worktree rule outside the playbook, so `worktree` is a file in it and not a separate skill | Follows from the decision above |
| Worktrees by default, not plain branches | One checkout holds one branch at a time, so parallel tasks would change each other's files |
| Worktree support in the indexer comes before the playbook | The playbook would otherwise start on a command-line workaround that is removed later |

## Worktree support in agentic.nvim

Built on 2026-12-26 and committed in the plugin's repo.

- Every turn snapshots every checkout of the repo. Checkpoints name their checkout, are only restored there, and the limit of 200 applies per checkout.
- The review, `:AgenticChanges` and a turn's rollback go to the checkout that changed, and ask when there are several. `:AgenticCheckpoints` always asks.
- A worktree added during a turn is compared with the commit it was added at.

Known gap: the handoff notes for another agent (`:AgenticHandoff`) still list only the workspace's own changes.

## Commit messages (planned)

A small `commit-message` skill in this repo. It drafts a message from the staged changes, or from all uncommitted ones when nothing is staged, saying why the change was made and not only what changed. It doesn't commit. It matters most with `here`, which leaves the commit to the user.

agentic.nvim gets only a shortcut that starts the skill, added once the skill exists.
