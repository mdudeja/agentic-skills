# Playbook: one flow for day-to-day work

Status: **ready for review on 2026-12-27. Nothing in "What to build" exists yet.** The longer version this replaces is in git (`afc2ee0`).

## Goal

Say what you need, and the agent takes it from request to a branch that is ready to merge:

```
/playbook bug L-007
/playbook feature: export invoices to CSV
/playbook bugs L-001 to L-004
```

This repo already has skills for most of the single stages, such as `issues`, `tdd` and `review-changes`. What is missing is the skill that puts them in order, keeps each task in its own git worktree, and says when the work is finished.

## Background

- **The user** is one developer with several projects, often with more than one task open in the same repo. They review every change themselves before it is merged.
- **agentic-indexer** is an optional MCP server that answers questions about a codebase (`search`, `references`, `graph` and others). It can answer for a worktree when its `worktree` field is passed.
- **Agents follow some instructions unreliably.** Tests of these skills showed that a tool is often skipped unless a step names it, and the user has seen the same with chains of "if X do Y, else Z". So every step below names its call, puts the fallback in brackets, and branches at most once.
- **`diagnosing-bugs` and `prototype`** were imported for this plan. The first was tried on a real bug and a planted one. The second hasn't been tried on a real case.

## Principles

1. **Every step earns its place.** It stays only if it catches something that nothing else in the route would.
2. **The agent doesn't judge size.** "Small" and "simple" are the user's call. Branches depend on something the agent can observe.
3. **Ask at decisions, then wait.** The user can turn this off with `jump in`.
4. **The user merges, pushes and removes worktrees.** The agent commits only on a branch made for the task.
5. **It starts only by name.** Work done without it follows no special rules.

## What to build

```
skills/playbook/
  SKILL.md            choose the route, shortcuts, shared rules, the finish
  bug.md
  feature.md
  refactor.md
  docs.md
  new-project.md
  several.md          a list of bugs or features
  worktree.md         isolate the work
  documentation.md    what gets written down, and where
  scripts/worktree.sh
```

`SKILL.md` picks one route file, so an agent never loads the others.

### Shortcuts

Phrases in the request. They work on every route and combine. Only the user chooses them.

| Phrase | What changes |
|---|---|
| `here` | Work in the current checkout, on the current branch. No worktree and no commits: the changes are left for the user |
| `no issue` | Nothing is logged. The report carries the plan, or the cause of the bug, instead |
| `jump in` | No questions and no waiting. Choices are made, and reported as assumptions. Skills that would wait are told not to ask |

Even with `jump in`, the agent stops when it is blocked, before copying `.env` files, and before editing a file that has the user's uncommitted changes.

### Shared rules

- **Stop after three different fixes for the same failure**, and report what was tried.
- **After the plan is agreed, ask only when blocked**, or when the work turns out to differ from the plan.
- **If a skill named in a step isn't installed**, say so and do the step without it.

### Bug

1. **Get the issue.** Call `issues` to fetch it, or to log it if it is new.
2. **Isolate the work** with `worktree.md`.
3. **Make it fail.** Call `search` with the error message or the feature's name to find the code, then write a test that fails with the reported symptom. (No indexer: grep for it.)
4. **Find the cause.**
   - **The test fails, and you can point to the line that causes it:** go to step 5.
   - **Anything else, including a bug no test reproduces:** call `diagnosing-bugs`. It shows the user its ranked causes and waits, then fixes the bug. Go to step 6 afterwards.
5. **Fix it.** When there is more than one reasonable fix and the user would notice the difference, ask which one first.
6. **Look for the same mistake elsewhere.** State the cause in one sentence, then call `references` on the code that was fixed and check each place for that cause. (No indexer: grep for it.) Fix the ones that share it, each with its own failing test. Log anything else as a new issue.
7. **Finish.**

### Feature

1. **Get the issue** with `issues`, when the request names one. Otherwise it is recorded in step 5, once it is clear what it is.
2. **Explore.** Call `search` for the area, then read the most similar existing feature, from its entry point to its tests. (No indexer: grep for it.)
3. **Settle open questions.**
   - **Something undecided would change what gets built:** call `grilling` and `domain-modeling`. A question that has to be seen or tried goes to `prototype`.
   - **Nothing like that:** go to step 4.
4. **Agree the plan, and wait.** One message with:
   - what will change, and what won't
   - the acceptance criteria
   - the slices in order, and where their tests go
   - which Markdown docs will change
   - suggested splits, if parts would be useful when merged separately, and whether to record one issue or several
   - if the project has a remote tracker, whether to post the plan there
5. **Record the plan** with `issues`: posted remotely if the user said so, otherwise in the local log. (No local log: put it in the report.) With several issues, build only the first.
6. **Isolate the work** with `worktree.md`. Commit any glossary or decision changes from step 3 on the new branch, not on main.
7. **Build.** Call `tdd`, one slice at a time, with a commit after each. The plan already settled where the tests go.
8. **Finish.**

### Refactor

Only for tasks the user calls a refactor. Restructuring needed by a bug fix or feature is part of that task.

1. **Get the issue** with `issues`, when the request names one. A refactor isn't logged on its own.
2. **Find what depends on it.** Call `graph` with mode `impact` for the affected files and tests. (No indexer: grep for the names that will change.)
3. **Agree the plan, and wait.** One message with:
   - what will be easier afterwards
   - what moves, and which public interfaces change
   - the behaviour that must stay the same, and which parts have no test
   - the steps in order, and suggested splits
4. **Isolate the work** with `worktree.md`.
5. **Pin today's behaviour.** Write the missing tests against the old code, at a level the refactor won't change, and commit them first. Code too tangled to test gets the smallest change that makes it testable, in a commit of its own.
6. **Change it in small steps.** Run the tests and commit after each. The pinned tests stay unedited: needing to edit one means behaviour changed. Finish by removing old names and temporary wrappers.
7. **Finish.**

A bug found on the way keeps its behaviour and is logged.

### Docs

For work that is only documentation, such as setting up `AGENTS.md`, writing `CONTRIBUTING.md` or removing duplicates.

1. **Get the issue** with `issues`, when the request names one.
2. **Give each fact its place.** Read the existing docs, then use the test in `documentation.md`.
3. **Agree what goes where, and wait.** One short message: what will be written and in which file, what will be removed, and what was left out and why.
4. **Isolate the work** with `worktree.md`.
5. **Write from the code**, not from memory or older docs, and run every command you write down. Call `writing-for-agents` for `AGENTS.md`.
6. **Finish**, without the review.

### New project

Runs in a folder the user made for the project. If it already has files in it, ask before going on. Run `git init` if it isn't a repository. There is no worktree and no commit.

1. **Settle what it is.** Call `grilling` and `domain-modeling` on:
   - who it is for, and what the first version does and doesn't do
   - the stack, recommended with reasons and with versions checked online
   - CI: whether to have it, which service, what it runs, and whether and how it deploys
   - whether the issue log is kept in git or private
2. **Agree the plan, and wait.** One message with the purpose, the first version's features in order, the stack, CI, defaults such as ports and database, and every assumption.
3. **Build a skeleton that runs:** the thinnest working version, with one real test, lint, a type check, and one command that runs all three. If the user wants CI, it runs that command.
4. **Write the starting docs** with `documentation.md`: `AGENTS.md`, a `CLAUDE.md` that points to it, the README, and `.env.example` if there are settings.
5. **Record the first version's features** with `issues`, then report and stop. Say how to install, run and check it, and that the first commit has to come before any other route, because a worktree starts from a commit.

### Several bugs or features

The main agent plans, asks, reviews and reports. Sub-agents do the work in between.

1. **Fetch every issue** with `issues`, and give each its route.
2. **Explore them and set the order.** Call `search` for each one's area. (No indexer: grep for it.) Draft a plan for each feature. A task that needs another's code starts from that task's branch. All others start from main, so each can be merged or rejected separately.
3. **Ask everything in one message, and wait:** the plans, the open questions, the order, and whether `.env` files may be copied. If there is nothing to ask, state the order and carry on.
4. **Hand out the work:** one sub-agent, worktree and branch per task, at most three at a time. Each prompt has the route file, the agreed plan, the branch to start from, the worktree's absolute path, and these rules: don't ask, park instead; leave the review to the main agent. (No sub-agents: do the tasks one after another.)
5. **Review and report.** Do the finish's review for each branch that needs one, and rerun its checks after any fix. Then report every task in one table: branch, status, assumptions, open question, and the order to merge in.

**Parking.** A task is parked when it needs a decision that testing can't settle, such as two reasonable fixes, or lacks access to something. Its sub-agent commits what it has and hands the question back. Tasks built on it are parked too, and the rest carry on. Ranked causes don't park a task, because `diagnosing-bugs` can test them in order.

**With `here`**, the main agent does the tasks one at a time and starts no sub-agents to do them. If one has to be parked, the list stops there and is reported.

### Isolating the work (`worktree.md`)

With `here`, skip all of this and note which files already have uncommitted changes.

1. **Run `scripts/worktree.sh <type>/<issue id>-<slug> [branch to start from]`.** It uses the current linked worktree if there is one. Otherwise it creates `.worktrees/<task>` on a new branch from the local default branch, and hides `.worktrees/` from git through `.git/info/exclude`. It prints the folder to work in and any uncommitted files in the main checkout. Pass that folder as `worktree` on every indexer call.
2. **If the task needs one of those uncommitted files, ask.** The worktree doesn't have those changes.
3. **Install dependencies.** Ask before copying `.env` files.

**Shared ports and databases.** Worktrees separate only files. Use a port of your own, and never run tests or migrations against a database another checkout is using. If the project allows neither, wait or ask.

### The finish

Every route except "new project" ends here.

1. **Review.** Call `review-changes` with the branch the work started from (`HEAD` with `here`) and the agreed plan, then fix what it finds. One round. Features and refactors always get it. A bug gets it only when `diagnosing-bugs` was called.
2. **Update the docs.** Fix any Markdown docs this change made wrong. Add a lesson to `AGENTS.md` only when it affects more than one place and someone would repeat the mistake without it.
3. **Run every check:** the full test suite, lint, type check and build. If something fails, check whether it already failed on the branch the work started from.
4. **Try it for real.** Go through each acceptance criterion, or the bug's reported steps, in the running app or command.
5. **Commit and report:** the branch and its path, what was checked and how, anything that couldn't be checked, assumptions, and lines added to `AGENTS.md`. Note the branch in a local issue. Issues are closed after the merge.

### What gets written down (`documentation.md`)

Read by the docs and new project routes. Every fact is written once, in one place, and only if it needs writing:

1. **Can the code, a config file or the indexer tell you?** Leave it out.
2. **Is it already written somewhere?** Update it there, and link to it from anywhere else.
3. **Otherwise,** use the narrowest place that fits. Something about one symbol stays in the code. Markdown is for what is project-wide, affects several places, or would trip up someone doing similar work.

| Place | Holds |
|---|---|
| Doc comment | What a public symbol is for, and what its caller needs to know |
| Inline comment | Why one particular line is odd |
| Commit message | Why this change was made |
| Issue | What was asked, the agreed plan, the cause of a bug |
| `AGENTS.md` (`CLAUDE.md` points to it) | A short overview, commands, conventions, defaults such as ports and database, assumptions and traps. Kept short, because every session loads it |
| `README.md` | What the project does, how to install and run it, what a user needs to know |
| `GLOSSARY.md`, `docs/adr/` | The project's own terms, and surprising choices that are hard to reverse. Both through `domain-modeling` |
| `.env.example` | Which settings exist, without real values |
| `CONTRIBUTING.md`, `LICENSE`, changelog, user guides, deployment steps | Written only when the user asks |

**Doc comment rules**, copied into each project's `AGENTS.md` so that every agent follows them and `review-changes` checks them:

- Every public class, function, method and type you add or change gets one, in the format the language's documentation generator reads (JSDoc, docstrings, rustdoc and so on).
- The first sentence says what it is for and makes sense alone, because generators use it as the summary.
- After that, only what the signature doesn't show: units, side effects, errors, what an empty result means.

## Changes to other skills

- **`issues`:** a `feature` type; a Plan section in the local log's format; posting an agreed plan as a new remote issue or a comment. In a worktree, always use the log in the main checkout, because a private log doesn't exist in a worktree and two tasks could create the same number.
- **`review-changes`:** in a worktree, pass `worktree` on every indexer call.
- **`commit-message` (new, small):** drafts a message from the staged changes, or from all uncommitted ones if nothing is staged, and says why the change was made. It doesn't commit. agentic.nvim, the user's Neovim plugin, then gets a shortcut that starts it.
- **README:** list `playbook` and the skills it calls.

## Phases

Stop after each for review.

| Phase | Build | Done when |
|---|---|---|
| 1 | `SKILL.md`, `worktree.md` and its script, `bug.md`, `feature.md`, and the changes to `issues` and `review-changes` | A real bug and a real feature each reach a finished branch with only the planned stops, and the main checkout stays clean |
| 2 | `several.md` | A mixed list finishes unattended, and a bug with two reasonable fixes is parked with its question while the rest carry on |
| 3 | `refactor.md`, `docs.md`, `new-project.md`, `documentation.md` | Each has run once on a real task |
| 4 | `commit-message`, and its shortcut in agentic.nvim | A message drafted from a real change needs little editing |

Lists come after the single routes because they run those routes with nobody watching: a flaw in one would be repeated for every task.

## Not tested yet

- Whether sub-agents reliably park and hand a question back instead of deciding for themselves.
- Whether `diagnosing-bugs` carries on well after the user answers, and whether it helps with a bug that reading the code can't explain.
- `prototype` on a real case.

## Left out on purpose

These were considered and cut, because they cost more than they catch.

| Left out | Why |
|---|---|
| Checking the users of every changed symbol after a feature | `review-changes` already does it |
| A separate check for missing doc comments | The rule is in `AGENTS.md`, and `review-changes` checks code against it |
| Running the tests before starting | It only matters if something fails at the end, and the finish covers that |
| Coverage rules | `tdd` writes a test for each behaviour, and a percentage can be met by tests that check nothing |
| `review-changes` on every bug | It starts two sub-agents. A quick fix has a failing test, and the user reviews it anyway |
| Breaking the code to prove each refactor test can fail | Slow, and rarely finds anything |
| Test-merging finished branches in a list | Dependent tasks are already ordered, and git shows any conflict when merging |
| Setting up the indexer or testing the install in a new project | The user does both |

## Decisions

| Decision | Reason |
|---|---|
| Worktrees by default, inside the repo in `.worktrees/` | Parallel tasks can't share a checkout, and agents are often limited to the project folder |
| Every feature gets a plan, however small | The agent doesn't judge size, and `tdd` needs the test locations agreed |
| The user decides whether a plan becomes one issue or several | Splitting is not the agent's call |
| Nothing goes to a remote tracker without asking | The user may not want every feature to be public |
| `diagnosing-bugs` only when the cause isn't clear | In a small trial on one planted bug, two sessions with it and two without all fixed the bug, and the skill cost about 40% more |
| Looking for the same mistake elsewhere stays in the bug route | Tests can't catch it, because the second copy has no test either. In a trial, one session found and fixed a real one this way |
| A new project stops after the skeleton | It is the cheapest point to change the stack |
