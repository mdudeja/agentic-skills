# agentic-skills

Skills for coding agents, for real development work. They follow the `SKILL.md` format used by Claude Code, Codex, Gemini CLI and other agents.

| Skill | What it does |
|---|---|
| [explain-code](skills/explain-code/SKILL.md) | Explains code you point at and teaches the language features, data structures and algorithms in it. Can keep a log, so later explanations skip what you already know. |
| [issues](skills/issues/SKILL.md) | Logs client requests that arrive by email, WhatsApp or phone as files in the project, and fetches issues from that log or from GitHub, GitLab and other trackers. |
| [playbook](skills/playbook/SKILL.md) | Takes a bug or a feature from request to a branch that is ready to merge, in its own git worktree. Asks you at every decision, and picks up where it stopped. Needs `issues`, and works best with `tdd`, `diagnosing-bugs`, `review-changes`, `prototype`, `grilling` and `domain-modeling`. |

### Imported skills

By other authors, with small changes listed in each folder's `CREDITS.md`. Some use other skills, so install those too.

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

Clone the repo, then link the skills you want. From the repo folder, for Claude Code:

```sh
mkdir -p ~/.claude/skills
ln -s "$PWD/skills/explain-code" ~/.claude/skills/explain-code
```

For another agent, link into its own skills folder instead, such as `~/.codex/skills` or `~/.gemini/skills`.

If you use [agentic.nvim](https://github.com/mdudeja/agentic.nvim), add this repo to its skill sources instead:

```lua
skills = { sources = { "~/path/to/agentic-skills/skills" } }
```

Then run `:AgenticSkills adopt` and pick the skills you want. Each one is linked into `~/.config/agentic/skills`, and from there into every agent you have installed.

To uninstall, delete the link: the one in `~/.config/agentic/skills` if you used agentic.nvim, which removes the agents' links the next time it starts.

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

### The learning log

The first time you use it, the skill offers to keep a log of the concepts it has explained. If you decline, it saves that choice and doesn't ask again.

The log is a folder of small Markdown files, `~/.config/agentic-skills/learning/`:

| File | Contents |
|---|---|
| `profile.md` | Whether logging is on, and the languages you know |
| `general.md` | Data structures, algorithms and design patterns |
| `typescript.md`, `go.md`, ... | Features of one language |

The skill reads only the files relevant to the code in question. You can edit them by hand: for example, add a concept to the `Known:` line to stop having it explained. Ask "what have I learned so far?" for a summary.

The log contains no code, but it does record file paths, which reveal project and file names. To turn it off, set `Logging: off` in `profile.md`. To erase it, delete the folder; the skill will then offer it again.

### Permissions

The log is outside your project, so your agent may ask before reading or writing it. To allow only that folder in Claude Code, add this to `~/.claude/settings.json`, merging it with any `permissions` you already have:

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

## Using issues

Paste a client's message and ask to log it, or refer to an issue by its ID:

```
/issues log this, WhatsApp from Priya: "the total is wrong again..."
/issues what's open?
/issues sync L-007
```

Each local issue is a file in the project, `docs/issues/L-007-<title>.md`. It keeps that name when you sync it: the file gets a link to the remote issue, and either ID finds it. Nothing is posted before you have seen the draft. The first time you log one, the skill asks whether to keep the log in git or only on your machine, and records that, along with the project's remote tracker, in `docs/agents/issue-tracker.md`.

The skill numbers and updates the files with a script, which needs Python 3.9 or newer on Linux, macOS or WSL. Fetching from GitHub needs the [`gh`](https://cli.github.com) command, logged in.

## Using playbook

It runs only when you call it by name. Say what you need, or name an issue:

```
/playbook bug: the invoice total ignores the discount
/playbook feature: export invoices as CSV
/playbook L-012
/playbook L-012: round half up instead
```

The last one answers a question it asked, or reopens finished work with a comment. Every task has an issue file that holds its plan, progress and open question, so the same command resumes it in any session.

Put these before the colon to change how it works:

| Option | What changes |
|---|---|
| `only plan` | It stops once you have approved the plan |
| `jump in` | It doesn't ask or wait for approval, and lists the choices it made |
| `here` | It works on the current branch, without a worktree or commits |

Each task gets a branch and a folder in `.worktrees/`. It commits there and nowhere else. Merging, pushing and removing the folder are up to you.

> [!WARNING]
> **The step names are in two places, and they have to match.** `skills/issues/scripts/issues.py` puts the steps in the issue (`FIRST_STEPS` and `FLOWS`), and `skills/playbook/bug.md` and `feature.md` explain each one under a heading with the same name. If you rename, add or remove a step in one, change the other too, and run `python3 -m unittest discover tests/issues`, which checks this. If you use both skills, update them together.

## Thanks

The imported skills are other people's work, shared under the MIT licence. Thank you to:

- **[Matt Pocock](https://github.com/mattpocock)**, for the engineering, writing and teaching skills from [mattpocock/skills](https://github.com/mattpocock/skills).
- **The Hallmark contributors**, for the design skill from [Nutlope/hallmark](https://github.com/Nutlope/hallmark).

The copies here are adapted to this repo, and each folder's credits list what changed: [mattpocock](skills/mattpocock/CREDITS.md), [hallmark](skills/hallmark/CREDITS.md). If you like these skills, visit the originals: they are the complete, up-to-date versions.

## Licence

[MIT](LICENSE). Imported skills keep their own licence, in their folder.
