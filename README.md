# agentic-skills

Skills for coding agents, for real development work. They follow the `SKILL.md` format used by Claude Code, Codex, Gemini CLI and other agents.

| Skill | What it does |
|---|---|
| [explain-code](skills/explain-code/SKILL.md) | Explains code you point at and teaches the language features, data structures and algorithms in it. Can keep a log, so later explanations skip what you already know. |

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

Select code in your editor and ask "explain this", or name the target:

```
/explain-code src/parser.ts:40-90
/explain-code focus on the generics
```

`/explain-code` is how Claude Code calls a skill by name. In other agents, asking in plain words works too.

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

## Licence

[MIT](LICENSE)
