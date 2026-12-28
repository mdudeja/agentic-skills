# New project

It runs in the folder the user made for it, with `Branch: here`. There are no commits: the user makes the first one.

## Before the issue exists

Run `scripts/new-project.sh` from this skill's folder, inside the project's folder. It prints one word:

- **`empty`:** go on.
- **`documents`:** read them, then go on.
- **`code`:** ask whether to build on it, use it only as a reference, or stop because this is the wrong folder. To build on a folder that isn't a repository yet, run `git init` after the answer.
- **`nested`:** the folder is inside another repository. Ask whether this is the wrong folder. If it is right, run `git init` in it.
- **`plan`:** the project was started before. Go to "Start or resume" in [SKILL.md](./SKILL.md) with the issue it names.

Then log the project with the `issues` skill, with the type `project` and what the user said as the request. Its setup asks whether issues are kept in git or private, which also decides it for the plan. After that, "Start or resume" from step 2, with `--here`.

## Settle what it is

Call the Skill tool with "grilling" and "domain-modeling". Park with each round of questions. Settle:

- who it is for, and what the first version does and doesn't do
- the stack, recommended with reasons, and with current versions checked online
- CI: whether to have it, which service, what it runs, and whether and how it deploys
- how a second copy of the app runs beside the first: its port and its database

Done when the user has answered or accepted all of them, and the answers are in the issue file.

## Agree the plan

Follow [plan.md](./plan.md). The plan covers:

- **What it is,** and what the first version leaves out
- **Stack,** with versions, and the reason for each choice
- **The one command** that runs the tests, lint and type check
- **CI and deployment,** or "none"
- **Features** of the first version, in the order to build them, each under a heading of its own:

  ```
  ### Feature: Export invoices as CSV

  What the user can do with it, in two or three lines. Needs: Invoice list.
  ```

After the yes, run `issues.py approve <id>`. If it says to stop, tell the user the plan is saved and how to start the build.

## Skeleton that runs

Build the thinnest version that runs, with one real test, lint, a type check, and the one command that runs all three. Add CI if the plan has it, running that same command. On existing code, add only what is missing. None of the features yet.

Done when that command passes and the app starts.

## Starting docs

Follow [documentation.md](./documentation.md). Write:

- `AGENTS.md`, with how a second copy of the app runs and the doc comment rules
- `CLAUDE.md`, with the single line `@AGENTS.md`
- `README.md`
- `.env.example`, if there are settings

## Record the features

Run `issues.py split <id>`. It moves each `### Feature:` from the plan to an issue of its own and leaves a link. Where one needs another, run `issues.py set <id> needs=<id>`.

They stay `open` and rough. Each gets its own questions and plan when the user starts it.

## Finish

Follow [finish.md](./finish.md). The report says how to install, run and check the project.

Tell the user that the first commit is theirs, and has to come before any other task, because a worktree starts from a commit. Then name the first feature to start with: `/playbook <id>`.
