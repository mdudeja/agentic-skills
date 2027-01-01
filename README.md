# agentic-skills

**Human-in-the-loop software engineering workflows for AI coding agents.**

The agent does the work, and you make the decisions.

Take a bug, feature, refactor or documentation request from an idea to a merge-ready branch. Plan the work with your agent, run independent tasks in parallel Git worktrees, and see what needs your attention in a local dashboard.

Agentic Skills combines script-driven workflows, persistent issue files and reusable engineering skills in the [Agent Skills](https://agentskills.io/) (`SKILL.md`) format, used by Claude Code, Codex, Gemini CLI and other coding agents. Install only the skills you need.

<div align="center">

[Quick start](#quick-start) · [Workflow](#workflow) · [Skills](#skills) · [Install](#install) · [Playbook](#using-playbook) · [Issues](#using-issues) · [Dashboard](#the-dashboard) · [Commit messages](#using-commit-message) · [Learning](#using-explain-code)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/dashboard-dark.png">
  <img src="docs/images/dashboard-light.png" alt="The dashboard of an invoicing project: a question that needs an answer, two tasks running with their steps, two ready to build, and open GitHub issues">
</picture>
</div>

## Why agentic-skills?

- **Repeatable workflows.** Scripts track the next step in the playbook instead of leaving the sequence entirely to the model.
- **Human decisions.** Review plans, answer questions and decide when branches are ready to merge. There is also an explicit mode for proceeding without approval.
- **Resumable work.** Issue files record the plan, progress and unanswered questions across sessions.
- **Parallel development.** Independent tasks can be worked on in separate Git worktrees by multiple agents; dependent tasks wait for the branch they need.
- **One place to see progress.** The local dashboard brings together issues, work in progress, open questions and branches ready for review.
- **Portable skills.** Use the workflow with supported coding agents rather than tying your development process to one editor or model provider.

## Workflow

```mermaid
flowchart TD
    R[Bug, feature, refactor or docs request] --> I[Persistent issue and plan]
    I --> P{Human review}
    P -->|Revise| I
    P -->|Approve| W[Task branches and Git worktrees]
    W --> A[Independent task A]
    W --> B[Independent task B]
    W --> C[Independent task C]
    A --> Q{Questions or decisions?}
    B --> Q
    C --> Q
    Q -->|Needs input| H[Park task and ask developer]
    H --> Q
    Q -->|Ready| T[Build, test and review]
    T --> M[Merge-ready branches]
    M --> D[Developer reviews and merges]
    I -.-> S[Local issue dashboard]
    W -.-> S
    H -.-> S
    M -.-> S
```

Normal execution includes human decision points. The dashboard reports the state of the work; it does not merge branches. Tasks that depend on another task wait for the required branch. Parallel execution requires an agent with the necessary subagent capabilities.

## Quick start

For Claude Code, clone the repository and link the playbook and its supporting skills:

```bash
git clone https://github.com/mdudeja/agentic-skills.git
cd agentic-skills
mkdir -p ~/.claude/skills
ln -s "$PWD"/skills/{playbook,issues,commit-message} "$PWD"/skills/mattpocock/{tdd,codebase-design,review-changes,diagnosing-bugs,prototype,grilling,domain-modeling} ~/.claude/skills/
```

Then open an agent session in one of your projects:

```text
/playbook bug: the invoice total ignores the discount
/issues dashboard
/commit-message
```

For other agents or individual skills, see [Install](#install).

## Skills

| Skill | What it does |
|---|---|
| [playbook](skills/playbook/SKILL.md) | Takes a bug, feature, refactor or docs task, or a list of them, from request to branches that are ready to merge, each in its own git worktree. Starts new projects too. Asks you at every decision, and picks up where it stopped. |
| [issues](skills/issues/SKILL.md) | Logs client requests that arrive by email, WhatsApp or phone as files in the project, and fetches issues from that log or from GitHub, GitLab and other trackers. Has a [dashboard](#the-dashboard). |
| [commit-message](skills/commit-message/SKILL.md) | Drafts a commit message from your changes, in the style of the repo's recent ones. Leaves the commit to you. |
| [explain-code](skills/explain-code/SKILL.md) | Explains code you point at and teaches the language features, data structures and algorithms in it. Can keep a log, so later explanations skip what you already know. |

The playbook requires `issues` and works best with `tdd`, `diagnosing-bugs`, `review-changes`, `prototype`, `grilling` and `domain-modeling`.

### Imported skills

These are adapted from other authors' work. Each collection documents its changes and attribution in its credits file. Install any supporting skills listed below as well.

| Skill | What it does | Uses |
|---|---|---|
| [hallmark](skills/hallmark/SKILL.md) | Designs web pages that don't look generated. Needs Bun; its browser checks also need `puppeteer-core` and Brave, Chrome or Chromium. | |
| [review-changes](skills/mattpocock/review-changes/SKILL.md) | Reviews changes against the repo's standards and against the issue or spec. | `issues` (optional) |
| [codebase-design](skills/mattpocock/codebase-design/SKILL.md) | Vocabulary and principles for designing deep modules. | |
| [diagnosing-bugs](skills/mattpocock/diagnosing-bugs/SKILL.md) | Finds the cause of hard bugs and slowdowns, starting from a command that fails because of the bug. | |
| [domain-modeling](skills/mattpocock/domain-modeling/SKILL.md) | Builds a project's glossary and records decisions. | |
| [grill-me](skills/mattpocock/grill-me/SKILL.md) | Interviews you to sharpen a plan. | `grilling` |
| [grill-with-docs](skills/mattpocock/grill-with-docs/SKILL.md) | The same, writing the glossary and decisions as you go. | `grilling`, `domain-modeling` |
| [grilling](skills/mattpocock/grilling/SKILL.md) | The interview method the other two use. | |
| [improve-codebase-architecture](skills/mattpocock/improve-codebase-architecture/SKILL.md) | Finds modules worth restructuring and reports them as a web page. | `codebase-design`, `grilling`, `domain-modeling` |
| [prototype](skills/mattpocock/prototype/SKILL.md) | Builds a throwaway prototype to answer one question: a clickable page for logic, or rough variants for a UI. | |
| [tdd](skills/mattpocock/tdd/SKILL.md) | Test-driven development, one test at a time. | `codebase-design`, `review-changes` |
| [teach](skills/mattpocock/teach/SKILL.md) | Teaches a topic over several sessions, in its own folder. | |
| [writing-for-agents](skills/mattpocock/writing-for-agents/SKILL.md) | How to write skills and `AGENTS.md` files. | |

## Install

Each skill is installed independently. For the complete playbook workflow, install its required and recommended supporting skills as shown in [Quick start](#quick-start).

To link individual skills in Claude Code from the cloned repository:

```sh
mkdir -p ~/.claude/skills
ln -s "$PWD/skills/playbook" "$PWD/skills/issues" ~/.claude/skills/
```

For another compatible agent, use its own skill directory (for example, `~/.codex/skills` or `~/.gemini/skills`). Check your agent's documentation for invocation syntax and support for parallel subagents; not every agent exposes exactly the same capabilities.

The issue scripts require Python 3.9 or newer on Linux, macOS or WSL. GitHub issue fetching requires the authenticated `gh` CLI. Individual imported skills may have additional requirements.

### Using agentic.nvim

If you use [agentic.nvim](https://github.com/mdudeja/agentic.nvim), add the cloned collection to the plugin configuration:

```lua
skills = { sources = { "~/path/to/agentic-skills/skills" } }
```

Run `:AgenticSkills adopt` and select the skills to use. Agentic links them into its shared skill directory and the installed agents' respective skill directories.

To uninstall a manually linked skill, remove its symlink. For skills adopted through agentic.nvim, remove the link in `~/.config/agentic/skills`; the plugin removes its corresponding links on its next start.

## Using playbook

```mermaid
flowchart TD
    ask([You ask]) --> file[Issue file and worktree] --> plan[Plan, or cause and fix]
    plan --> yes{{You approve}} --> build[Build in steps, with tests] --> check[Checks and report] --> merge([You merge])
    yes -. changes .-> plan
    build -. a question for you .-> parked{{Parked until you answer}} -.-> build
```

A script holds the steps and prints the next one, so their order isn't up to the agent. The playbook runs only when you call it by name. Say what you need, or name an issue:

```text
/playbook bug: the invoice total ignores the discount
/playbook feature: export invoices as CSV
/playbook refactor: split the invoice module in two
/playbook docs: explain how discounts work
/playbook new: an invoicing app for freelancers
/playbook L-012
/playbook L-012: round half up instead
```

The last one answers a question it asked, or reopens finished work with a comment. 

An issue file holds the plan, progress and pending question. Referencing the same issue resumes the task in another session, answers its question or reopens it with new feedback.

### Execution Modes

Put these before the colon to change how it works:

| Option | What changes |
|---|---|
| `only plan` | It stops once you have approved the plan |
| `jump in` | It doesn't ask or wait for approval, and lists the choices it made |
| `here` | It works on the current branch, without a worktree or commits |

For a new project, `new` works in an empty directory or one containing your notes. It helps settle the idea and stack, creates a working skeleton and records first-version features as issues. You make the initial commit and can then start the features. If the directory has existing code, it asks you what to do about it before proceeding.

Every other task gets a branch and a folder in `.worktrees/`. It commits there and nowhere else. Merging, pushing and removing the folder are up to you.

### Work on several tasks

```text
/playbook L-005 to L-008
/playbook all planned
```

With a compatible agent, the playbook can run up to three tasks concurrently using separate subagents. Bugs and tasks with approved plans can join the queue; `jump in` also permits tasks without an approved plan. Tasks needing a decision are parked while the others continue. Use `Needs: L-005` in an issue to express a dependency: the dependent task waits and builds on the required branch.

At the end, review the remaining questions and the suggested branch merge order.

> [!WARNING]
> **The step names are in two places, and they have to match.** `skills/issues/scripts/flows.py` lists the steps that go in the issue (`FIRST_STEPS`, `BUILD_STEPS` and `FLOWS`), and the flow files in `skills/playbook/`, such as `bug.md`, explain each one under a heading with the same name. If you rename, add or remove a step in one, change the other too, and run `python3 -m unittest discover tests/issues`, which checks this. If you use both skills, update them together.

## Using issues

Capture a request from a client, inspect existing work or synchronise an issue:

```text
/issues log this, WhatsApp from Priya: "the total is wrong again..."
/issues what's open?
/issues sync L-007
/issues dashboard
```

Each local issue is a file in the project, `docs/issues/L-007-<title>.md`. It keeps that name when you sync it: the file gets a link to the remote issue, and either ID finds it. Nothing is posted before you have seen the draft. 

The first time you log an issue, the skill asks whether to keep the log in git or only on your machine, and records that, along with the project's remote tracker, in `docs/agents/issue-tracker.md`.

The skill numbers and updates the files with a script, which needs Python 3.9 or newer on Linux, macOS or WSL. Fetching from GitHub needs the [`gh`](https://cli.github.com) command, logged in.

### The dashboard

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/dashboard-running-dark.png">
  <img src="docs/images/dashboard-running-light.png" alt="The dashboard with a running bug chosen, showing its progress, the cause and fix, and the client's words">
</picture>

The dashboard is a read-only, locally served browser view showing tasks that need your input, active work and its current step, planned work and open GitHub issues. Select an issue to inspect its plan, question or report and see the command to continue.

The page refreshes local issue data periodically and reads GitHub issues on opening or manual refresh.

Launch it with `/issues dashboard`, or run the script from the project:

```bash
python3 <skills-folder>/issues/scripts/issues.py dashboard
```

In [agentic.nvim](https://github.com/mdudeja/agentic.nvim), run `:AgenticDashboard` or press `<leader>ai`. The dashboard binds locally, remains running until stopped, and assigns each project the next available port starting from 4747.

Filter the page by issue ID (`L-007`, `7` or `#123`), by label, or both. The type of a local issue counts as a label, and the filter also finds closed issues that are no longer under "Recently done".

To limit which GitHub issues the page reads, add a setting such as `Filter: label:accepted` in `docs/agents/issue-tracker.md`.

## Using commit-message

```text
/commit-message
/commit-message closes L-007
```

The skill drafts a message for staged changes, or all uncommitted changes if none are staged. It uses recent commit history to match the repository style and the issue or conversation to explain the motivation for a change. It comes in a code block, ready to copy

It points out potentially unrelated changes or files that may not belong in a commit, without staging or committing anything. The contents of .env files are excluded.

In [agentic.nvim](https://github.com/mdudeja/agentic.nvim), use `:AgenticCommitMessage` or `<leader>ag`.

## Using explain-code

The skill runs only when you call it by name, so it never starts in the middle of other work. Select code in your editor and type `/explain-code`, or add a target or a focus:

```
/explain-code src/parser.ts:40-90
/explain-code focus on the generics
```

`/explain-code` is how Claude Code calls a skill by name. In Codex it is `$explain-code`.

In [agentic.nvim](https://github.com/mdudeja/agentic.nvim), you can map a key that opens the prompt with the selection attached and `/explain-code` filled in:

```lua
keys = {
  {
    ["<leader>ae"] = {
      mode = "v",
      desc = "Agentic: Explain selection",
      action = function() require("agentic.context").global_visual_prompt("explain-code") end,
    },
  },
},
```

<details>
<summary><b>The learning log</b></summary>

The skill can keep an optional local learning log to avoid repeating concepts you've already learned. It asks before enabling the log, stored under `~/.config/agentic-skills/learning/`, with a profile and Markdown files organised by language or topic. You can edit the list of known concepts and ask what you've learned so far.

The log does not contain code but can contain project and file paths. Disable it via `Logging: off` in the profile, or delete the log directory.

| File | Contents |
|---|---|
| `profile.md` | Whether logging is on, and the languages you know |
| `general.md` | Data structures, algorithms and design patterns |
| `typescript.md`, `go.md`, ... | Features of one language |

The skill reads only the files relevant to the code in question. You can edit them by hand: for example, add a concept to the `Known:` line to stop having it explained. Ask "what have I learned so far?" for a summary.

</details>

<details>
<summary><b>Permissions</b></summary>

The learning log is outside your project, so your agent may ask before reading or writing it. To allow only that folder in Claude Code, add this to `~/.claude/settings.json`, merging it with any `permissions` you already have:

```json
{
  "permissions": {
    "allow": [
      "Read(~/.config/agentic-skills/learning/**)",
      "Edit(~/.config/agentic-skills/learning/**)"
    ]
  }
}
```

Follow the permissions guidelines for other agents to enable access to the learning log as needed.
</details>

## Related projects

Each project works independently; together, they cover different parts of AI-assisted engineering.

- [agentic-indexer](https://github.com/mdudeja/agentic-indexer) — Local-first, symbol-aware codebase intelligence over MCP and CLI.
- [agentic.nvim](https://github.com/mdudeja/agentic.nvim) — An ACP-based Neovim interface for coding agents, with shared skills, code review, checkpoints and handoffs.

## Working on this repo

The rules for skills are in [AGENTS.md](AGENTS.md). The scripts have tests, which need only Python and git:

```sh
python3 -m unittest discover tests/issues
python3 -m unittest discover tests/commit-message
```

## Thanks

The imported skills are other people's work, shared under the MIT licence. Thank you to:

- [Matt Pocock](https://github.com/mattpocock) and contributors — [mattpocock/skills](https://github.com/mattpocock/skills).
- Hallmark contributors — [Nutlope/hallmark](https://github.com/Nutlope/hallmark).

The adaptations are documented in [Matt Pocock credits](skills/mattpocock/CREDITS.md) and [Hallmark credits](skills/hallmark/CREDITS.md). Visit the original repositories for their complete, up-to-date collections.

## Licence

[MIT](LICENSE). Imported skills keep their own licence, in their folder.
