# Playbook phases 4 and 5: the dashboard, new projects, refactors and docs

Status: **first drafts, built 2026-12-29.** The design is in [playbook.md](playbook.md). This covers only what was added or changed while building.

## The dashboard

`issues.py dashboard` serves one page from `dashboard.py` and `dashboard.html`. It never writes.

- **Local issues** are read again every 3 seconds, and **GitHub** when the page opens or on Refresh.
- **A running task** whose file hasn't changed for 30 minutes stands out, because its agent may be dead.
- **A finished task whose branch is already in the default one** is shown as "merged, to close".
- **`Filter`** in `docs/agents/issue-tracker.md` limits the GitHub issues, on the page and in `issues.py list`.
- **Only this machine can read it.** It also refuses requests under another site's name, and shows issue text as plain text.

## New project, refactor, docs

- **A new project is an issue too,** with the type `project`. The plan had a separate document with a checklist of its own. As an issue, it gets parking, resuming, `only plan` and the dashboard without a second mechanism.
- **`new-project.sh`** says what the folder holds. It also reports `nested`, for a folder inside another repository.
- **`issues.py split`** gives each `### Feature: …` of the plan an issue of its own.
- **`approve` adds the fixed steps** around the slices: pinning today's behaviour and the review for a refactor, and all of them for a new project.
- **Refactors and docs can join a list** once their plan is approved. A new project can't.

## What the trial showed

- **Dashboard:** checked in a browser with every section filled, on a real GitHub repo, in light, dark and narrow windows. An answered question moved to Running by itself. Not yet watched during a list.
- **New project, `jump in`:** from an empty folder to a skeleton that runs, its docs and four feature issues that name what they need. The rounds of questions without `jump in` were not tried.
- **Refactor, `jump in`:** pinned the behaviour in a commit of its own, made the change, reviewed it and finished.
- **Docs:** parked with its plan, as it should. Writing after the approval was not tried.
