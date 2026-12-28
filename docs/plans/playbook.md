# Playbook: one flow for day-to-day work

Status: **reviewed 2026-12-28. All five phases are built; 3 to 5 are first drafts.** Details: [phase 1](playbook-phase-1.md), [phase 2](playbook-phase-2.md), [phase 3](playbook-phase-3.md), [phases 4 and 5](playbook-phase-4-5.md). This plan replaces two earlier versions.

## Goal

Say what you need, and the agent takes it from request to a branch that is ready to merge:

```
/playbook new
/playbook bug: the invoice total ignores the discount
/playbook feature L-012 only plan
/playbook L-012: round half up instead
/playbook all planned
```

This repo already has skills for most of the single stages, such as `issues`, `tdd` and `diagnosing-bugs`. The playbook puts them in order, keeps each task in its own git worktree, and records where every task stands.

## Principles

1. **Predictable flow, free content.** Every branch in a flow is decided by a script or by the user, never by the agent's judgement. The agent does the work inside a step.
2. **The issue file holds everything.** Status, plan, questions, progress and report are in one local file per task. Running the same command on the same issue picks up where it stopped, in any session.
3. **Ask at decisions, then wait.** `jump in` turns this off.
4. **The user merges, pushes and removes worktrees.** The agent commits only in a worktree made for the task. Nothing is posted to a remote tracker unless the user asks.
5. **Every step earns its place.** It stays only if it catches something nothing else in the flow would.
6. **It starts only by name.** Work done without it follows no special rules.

Agents skip tools that a step doesn't name, and follow chains of "if X do Y, else Z" unreliably. So a step names its call, with the fallback in brackets, and branches at most once.

## What to build

```
skills/playbook/
  SKILL.md            choose the flow, options, shared rules
  new-project.md  bug.md  feature.md  refactor.md  docs.md
  several.md          a list of tasks
  plan.md             agree the plan
  worktree.md         isolate the work
  finish.md           docs, checks, commit, report
  documentation.md    what gets written down, and where
  scripts/            new project setup

skills/issues/
  scripts/            one script that finds, logs, updates and lists issue files,
                      and creates their worktrees
                      (later: the dashboard page)
```

The issue script belongs to `issues`, because that skill owns the files and works without the playbook. The playbook reaches it by calling `issues` by name.

## The issue file

```markdown
# L-007: Invoice total ignores the discount

Status: in-progress
Type: bug
Reported: 2026-12-26, WhatsApp, Priya (client)
Branch: bug/L-007-invoice-total
Started from: main at a1b2c3d

## Request
An invoice with a discount code shows the discounted total, on screen and in the PDF.

## Progress
- [x] Failing test
- [x] Cause and fix
- [ ] Apply the fix
- [ ] Same mistake elsewhere
- [ ] Finish

## Open question
Should the page match Save, or Save match the page?
```

- **Existing parts stay:** Client's words, Questions (for the client) and Notes work as they do now.
- **New fields:** `Mode` (`only plan` or `jump in`, so it still holds in a later session), `Branch` (or `here`), `Started from`, `Needs`, `Extends`, `Remote`, `Synced`, `Reopened` (date and reason).
- **An issue keeps its first ID for good.** Syncing `L-007` only adds `Remote: #123`, because branches, commits and other issues already use the old name. Either ID finds the file. Lists and reports show both, and later commits mention `#123`.
- **New sections:** Plan, Cause and fix, Progress, Open question, Report. Empty ones are left out.
- **New types:** `feature`, `refactor` and `docs`. `change` alters something that exists, and uses the feature flow.
- **The script writes every field and tick,** always in the main checkout, even when it is called from a worktree. Two agents logging at once must never get the same number.
- **Ticking a step prints the next one,** so ticking is how an agent moves on. The script adds a flow's steps when work starts.
- **When a flow stops for the user,** the question is written under Open question and the status becomes `parked`. That includes waiting for a plan to be approved.

### Where a task starts

The script decides by status:

| Status | Meaning | What happens |
|---|---|---|
| `open` | Nothing done yet | Start the flow |
| `planned` | Plan approved, nothing built | Go to the build |
| `in-progress`, `reopened` | Being worked on | Resume at the first unticked step |
| `parked` | Waiting for the user | With an answer in the request: save it and resume. Otherwise show the question |
| `implemented` | Finished, not merged | With comments: `reopened`, same branch, do the work, then finish. Otherwise show the report and stop |
| `done` | Merged | With comments: `reopened`, new branch, the whole flow. Otherwise show the report and stop |
| `waiting`, `declined` | On the client, or turned down | Say so and stop |

- **A description instead of an ID** is logged as a new issue.
- **An ID that isn't found** is reported, and the flow stops.
- **A remote issue** gets a local copy named after it, such as `123-invoice-total.md`, when work starts or there is something to note in it. Newer remote comments are fetched each time. If its description was edited, or it was closed while work is unfinished, the issue is `parked` for the user to decide.
- **The user closes an issue** after merging it.
- **Times in the file are UTC.** The dashboard shows them in local time.

## Options

They count only before the colon, or after the ID when there is no colon. `--here` style works too. Only the user chooses them.

| Option | What changes |
|---|---|
| `here` | Work on the current branch. No worktree and no commits |
| `jump in` | No questions, and no waiting for approval. Choices are listed as assumptions |
| `only plan` | Stop once the plan is approved and saved. The status becomes `planned` |

Even with `jump in`, the agent stops when it is blocked, before editing a file that has the user's uncommitted changes, and when the request conflicts with a decision record or the project plan.

## Shared rules

Every flow reads these, and every sub-agent gets them:

- **Build what the plan or request names.** Handle a case only when the plan, the request or a failing test calls for it. If a likely case is missing, name it in one line in the report and leave it out of the code.
- **Write only what the reader needs, then stop.** The developer reads these files too:

  | Section | Limit |
  |---|---|
  | Cause and fix | One or two sentences each |
  | Open question | The question and its options, one line each |
  | Plan | One line per criterion and per slice |
  | Report | About ten lines. It doesn't repeat the plan or list changed files |

- **Stop after three different fixes for the same failure**, and park the task with what was tried.
- **If a skill named in a step isn't installed**, say so and do the step without it.

## The flows

Bug, feature, refactor and docs start the same way: the issue script finds or logs the issue and decides where to start, then `worktree.md` isolates the work.

### Bug

1. **Failing test.** Call `search` with the error message or the feature's name to find the code, then write a test that fails with the reported symptom. (No indexer: grep for it.)
   - **It fails with that symptom:** go to step 2.
   - **No test reproduces it:** call `diagnosing-bugs`, then go to step 4.
2. **Cause and fix.** Write in the issue: the cause, the fix, public interfaces the fix changes, and other reasonable fixes. If either of the last two is filled in, stop and ask.
3. **Apply the fix** and run the test. If it still fails, undo the fix and call `diagnosing-bugs`.
4. **Same mistake elsewhere.** State the cause in one sentence. Call `references` on the function or field that was misused, and `search` for code shaped like the faulty lines. (No indexer: grep for both.) Fix the places that share the cause, each with its own failing test. Log anything else as a new issue.
5. **Review**, only if `diagnosing-bugs` was called.
6. **Finish.**

### Feature

1. **Explore.** Call `search` for the area, then read the most similar feature from its entry point to its tests. (No indexer: grep for it.) Look for what can be reused, the seam where this belongs, the glossary terms that apply, and any conflict with a decision record or the project plan.
2. **Settle open questions.** Write them in the issue first, and record the answers after each round.
   - **Ordinary questions:** ask them together in one message, each with a recommended answer.
   - **Conflicts:** call `grilling` and `domain-modeling`.

   When the user asks for a prototype, call `prototype` and bring its answer back here. The agent may mention that one would help.
3. **Agree the plan** with `plan.md`. It covers:
   - what will change, and what won't
   - the acceptance criteria
   - the slices in order, and the seam each is tested at
   - which Markdown docs will change
   - whether this is a new feature or extends one, and whether it is one feature or several
4. **Record the plan.** Each slice becomes a Progress step. The user's answers on the last point decide the rest:
   - **It extends a feature:** add `Extends: L-003`. If that one isn't merged yet, ask whether to merge it first or build on its branch.
   - **It is several:** this issue becomes the first. Log the others with their part of the plan, and `Needs: L-012` where one depends on another.
5. **Build.** Call `tdd`, one slice at a time, and tell it the seams are confirmed. Commit after each slice. If the plan turns out wrong, stop, write down why, and go back to step 3. Finished slices stay ticked.
6. **Finish.** The report lists each acceptance criterion with the test or output that shows it is met.

### Refactor

Only for tasks the user calls a refactor. Restructuring needed by a bug fix or feature is part of that task.

1. **Find what depends on it.** Call `graph` with mode `impact`. (No indexer: grep for the names that will change.)
2. **Agree the plan** with `plan.md`. It covers what will be easier afterwards, what moves, which public names change, the behaviour that must stay the same, which parts of it have no test, and the steps in order.
3. **Pin today's behaviour.** Write the missing tests against the old code and commit them first. Code too tangled to test gets the smallest change that makes it testable, in a commit of its own.
4. **Change it in small steps.** Run the tests and commit after each. If a pinned test's expected result has to change, behaviour changed: stop and ask. A bug found on the way is logged, not fixed. Remove old names and temporary wrappers last.
5. **Review.**
6. **Finish.**

### Docs

For work that is only documentation.

1. **Give each fact its place.** Read the existing docs, then use the test in `documentation.md`.
2. **Agree the plan** with `plan.md`: what will be written and in which file, what will be removed, and what was left out and why.
3. **Write from the code**, not from memory or older docs, and run every command you write down. Call `writing-for-agents` for `AGENTS.md`.
4. **Finish**, without the test suite.

### New project

Runs in a folder the user made. There are no commits: the user makes the first one. Its state is kept in an issue with the type `project`, and the project plan is that issue's Plan section.

1. **Set up the folder** with a script. It reports `empty`, `documents`, `code` or `plan`, ignoring files like `.gitignore` and `LICENSE`. It runs `git init` if needed, except when it finds code: then nothing changes until the user has answered.
   - **`empty`:** go to step 2.
   - **`documents`:** read them, then go to step 2.
   - **`code`:** ask whether to build on it, use it as reference, or stop because it is the wrong folder.
   - **`plan`:** a playbook plan is already there. Resume at its first unticked step.
2. **Settle what it is.** Call `grilling` and `domain-modeling` on:
   - who it is for, and what the first version does and doesn't do
   - the stack, recommended with reasons and with versions checked online
   - CI: whether to have it, which service, what it runs, and whether and how it deploys
   - whether plans and issues are kept in git or private, and the folder if not the default
   - how a second copy of the app runs beside the first: its port and its database
3. **Agree the plan** with `plan.md`. Each feature of the first version gets its own heading. Approving the plan starts the build.
4. **Phase 1: a skeleton that runs.** The thinnest working version, with one real test, lint, a type check, and one command that runs all three. CI, if wanted, runs that command. On existing code, add only what is missing. Done when that command passes.
5. **Phase 2: starting docs** with `documentation.md`: `AGENTS.md`, a `CLAUDE.md` that points to it, the README, and `.env.example` if there are settings.
6. **Record the features.** `issues.py split` moves each feature from the plan into its own issue file and leaves a link. They stay rough until someone works on them.
7. **Report and stop.** Say how to install, run and check it, and that the first commit has to come before any other flow, because a worktree starts from a commit.

### Several tasks

`/playbook L-005 to L-008`, or `/playbook all planned`. Each task follows its own flow in its own sub-agent, usually while the user is away.

**What can join:** bugs, and anything `planned`. With `jump in`, features that are still `open` can join too.

1. **Check the list** with the issue script. It sets the order: the user's if they gave one, then `Needs`, then as listed. Say at once which tasks can't run and why, and start the rest without waiting.
2. **Hand out the work.** One sub-agent and worktree per task, up to three at a time. Run one at a time when `AGENTS.md` doesn't say how a second copy of the app runs. (No sub-agents: do the tasks one after another.) Each prompt has:
   - the issue file, the worktree's path and the flow's file
   - the shared rules and `finish.md`
   - "Don't ask. If you need the user, write the question in the issue, set it to `parked`, commit what you have and quit. Tell `diagnosing-bugs` not to ask, so it tests its causes in order."
   - "Skip the review, and say whether `diagnosing-bugs` was called."
3. **Follow `Needs`.** A task that needs finished but unmerged work starts from that branch. One that needs a parked task waits, and stays `planned`.
4. **Review** the refactors, and the bugs where `diagnosing-bugs` was called. The main agent does this, because `review-changes` starts sub-agents and a sub-agent may not be able to. Rerun the checks after any fix.
5. **Report** from the issue script's list: what is parked and its question, what is finished and the order to merge it in, and what didn't run.

With `here`, the main agent does the tasks one at a time and starts no sub-agents for them. If one is parked, the list stops there.

## Shared parts

### Agree the plan (`plan.md`)

Save the plan in the issue, show it, and wait. Approving it starts the build, or ends the flow with `only plan`. Anything other than a yes goes round again:

> Update the plan with the user's changes and show what changed. If a change leaves a detail open, choose, and list it under Assumptions in the plan. Ask only when two readings of the change would build different things.

### Isolating the work (`worktree.md`)

One script does this, `issues.py worktree`, so the agent decides nothing. With `here` it creates nothing, and lists the files that already have uncommitted changes.

- **The issue names a branch:** use its worktree, or add one for it.
- **It doesn't:** create `.worktrees/<task>` on a new branch from the local default branch, or from the branch given. Hide `.worktrees/` through `.git/info/exclude`.
- **The branch has no work on it yet,** as with a `planned` task: move it to the newest commit of the branch it started from.

It prints the folder to work in, writes the branch and starting commit to the issue, and lists uncommitted files in the main checkout. Then:

1. **Work in that folder**, and pass it as `worktree` on every indexer call.
2. **If you need one of the uncommitted files, ask.** The worktree doesn't have those changes.
3. **Install dependencies before the first step that runs code**, so `only plan` skips it. `.env` files are copied if the user agreed to it for this project. Ask once, and keep the answer in the repo's git config. With `jump in`, no answer means no.

**Shared ports and databases.** Worktrees separate only files. Follow what `AGENTS.md` says about running a second copy. If it says nothing, use a port of your own, and ask before running a migration.

### Review

Not part of the finish. It runs in the refactor flow, in the bug flow when `diagnosing-bugs` was called, and whenever the user asks.

Call `review-changes` with the starting commit and the issue file. Fix what goes against the plan or a documented standard, and list its judgement calls in the report. One round.

### The finish (`finish.md`)

1. **Update the docs.** Fix any Markdown docs this change made wrong. Add a lesson to `AGENTS.md` only when it affects more than one place and someone would repeat the mistake without it.
2. **Run every check:** the full test suite, lint, type check and build. If a failure isn't explained by this change, run that check on the starting commit. If it fails there too, report it and leave it.
3. **Try it for real.** Features: go through the acceptance criteria in the running app or command. Other flows: only if the user asked.
4. **Commit**, except with `here`.
5. **Report** in the issue, and set it to `implemented`: what changed, how it was checked, anything that couldn't be checked, assumptions, and lines added to `AGENTS.md`. Tell the user the branch, and which issue files changed in the main checkout.

### What gets written down (`documentation.md`)

Read by the docs and new project flows. Every fact is written once, in one place, and only if it needs writing:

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
| `GLOSSARY.md`, `docs/adr/` | The project's own terms, and surprising choices that are hard to reverse. Both through `domain-modeling` |
| `.env.example` | Which settings exist, without real values |
| `CONTRIBUTING.md`, `LICENSE`, changelog, user guides, deployment steps | Written only when the user asks |

**Doc comment rules.** They go in each new project's `AGENTS.md`, and into an existing one through the docs flow, so they also hold for work done without the playbook:

- Every public class, function, method and type you add or change gets one, in the format the language's documentation generator reads (JSDoc, docstrings, rustdoc and so on).
- The first sentence says what it is for and makes sense alone, because generators use it as the summary.
- After that, only what the signature doesn't show: units, side effects, errors, what an empty result means.

## The dashboard

A read-only page on localhost that shows where a project stands. It keeps no data of its own: it shows what the issue script reads, so the page, the report of a list, and an agent asked "what should I do next?" always agree.

| Section | Shows |
|---|---|
| Needs you | Parked tasks with their question, and finished branches to merge |
| Running | Each task's step, such as "3 of 5", and when it last moved, so a dead agent stands out |
| Ready to build | `planned` issues, and what they need first |
| Not started | Open issues, and those waiting on the client |
| Recently done | The last few merged |

Opening an issue shows its plan, question or report, and the command that continues it.

**Remote issues** are fetched when it starts and on refresh, so each member of a team gets a dashboard of their own:

- They are shown, not saved. A local copy is made only when work starts.
- By default it shows the ones assigned to you, with a switch for all.
- A project can set a filter by label, milestone or state, such as only issues labelled `accepted`. Public repos can have hundreds that nobody has triaged. The filter is kept in `docs/agents/issue-tracker.md`, and "all" stays within it.
- Local issues appear at once, and remote ones when they arrive. If the fetch fails, the page says so and still works.
- A local issue with newer remote comments is marked.
- GitHub first, through `gh` and the login it already has. GitLab follows once there is a project to test it on.

Teammates see only what the remote knows. Statuses such as `parked` stay local until the user syncs an issue, or the team keeps the log in git.

The page answers only on `127.0.0.1` and shows issue text as plain text, because issues hold client messages and text from strangers.

## Changes to other skills

- **`issues`:** the file format, statuses, types and script above; local copies of remote issues; sending updates to the remote only when asked, with the draft shown first because client details may be private. When another skill calls it, it returns to that skill instead of stopping after logging. Its setup question can be answered by the caller.
- **`review-changes`:** takes the issue file as its spec without searching for one, and passes `worktree` on indexer calls.
- **`diagnosing-bugs`:** passes `worktree` on indexer calls.
- **`prototype`:** passes `worktree`, and when another skill calls it, stops once the prototype is committed and hands back the answer.
- **`tdd`:** doesn't ask again about seams the caller says are confirmed.
- **README:** list `playbook` and the skills it calls.

## Phases

Stop after each for review.

| Phase | Build | Done when |
|---|---|---|
| 1 | The issue format and script, and the changes to `issues` | An issue can be logged, moved through every status, ticked and listed, from the main checkout and from a worktree. Existing issue files still work |
| 2 | `SKILL.md`, `worktree.md`, `plan.md`, `finish.md`, `bug.md`, `feature.md`, and the changes to the other skills | A real bug and a real feature each reach a finished branch. One is interrupted and resumed in a new session, and one is reopened with comments |
| 3 | `several.md` | A list finishes unattended, and a bug with two reasonable fixes is parked while the rest carry on |
| 4 | The dashboard | It shows a real project correctly, during and after a list |
| 5 | `new-project.md`, `refactor.md`, `docs.md`, `documentation.md` | Each has run once on a real task |

Lists come after the single flows because they run those with nobody watching: a flaw in one would be repeated for every task.

**Afterwards:** a small `commit-message` skill that drafts a message from the staged changes, or from all uncommitted ones, and doesn't commit. agentic.nvim, the user's Neovim plugin, gets a shortcut for it.

## What the scripts are written in

- **Issue script and dashboard:** Python 3 with only its standard library, so there is nothing to install. The dashboard is one more command of the same script: it serves a single HTML file with plain JavaScript, and the issue data as JSON.
- **New project setup:** plain shell, since it mostly runs git commands.

## Not tested yet

- Whether agents tick steps reliably, even when the tick gives them the next step.
- Whether sub-agents park a task instead of deciding for themselves.
- Whether `diagnosing-bugs` carries on well after the user answers, and whether it helps with a bug that reading the code can't explain.
- `prototype` on a real case.

## Left out on purpose

| Left out | Why |
|---|---|
| `review-changes` on features and quick bugs | Every feature comes with an agreed plan, tests and a report against its criteria, and the user reviews the branch. In an older project with few tests, the user can ask for it |
| Checking the users of every changed symbol | The test suite and type check cover it in a project built this way |
| A check for missing doc comments | The rule is in `AGENTS.md`. Add a check if comments go missing in practice |
| Running the tests before starting | It only matters if something fails at the end, and the finish covers that |
| Coverage rules | `tdd` writes a test for each behaviour, and a percentage can be met by tests that check nothing |
| Breaking the code to prove each refactor test can fail | Slow, and rarely finds anything |
| Test-merging finished branches | Dependent tasks are already ordered, and git shows any conflict when merging |
| Editing from the dashboard | There is one way to change an issue, and it isn't meant for that |
| A priority field | An agent can suggest an order from what blocks other tasks, what is oldest, and bugs before features |
