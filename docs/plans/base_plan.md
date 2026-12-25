# agentic-skills: base plan

Status: **phase 1 is built, installed and tested, awaiting review.** Nothing is committed yet.

This plan came out of a design conversation in the `agentic_indexer_v2` repo and is meant to be enough to continue from without it.

## Purpose

A home for agent skills used in real development work. Developers rarely have time for separate learning sessions, so the skills attach to work they are already doing.

- **First skill:** `explain-code`. Select code, ask for an explanation, and learn the language features, data structures and algorithms in it. A log of what has been covered lets the explanations adapt over time.
- **Next batch:** actionable system design skills, distilled from course notes.

## Decisions made

| Decision | Reason |
|---|---|
| Skills, not MCP tools or prompts | Teaching is judgement, which is instructions. The indexer reports facts about code; the model already knows languages and algorithms. |
| Separate repo, not `agentic_indexer_v2/skills/` | Many system design skills apply before any code exists, so they don't belong to the indexer. |
| The `agentic-indexer` skill stays in the indexer repo | It documents that repo's tools and must change with them. |
| The learning log is in the first version | It is what separates this from an ordinary "explain this code". |
| Log in `~/.config/agentic-skills/learning/` | It is about the person, not a project, and sits near the other agentic config folders. `~/.config/agentic/` was considered, but that folder belongs to `agentic.nvim`. |
| The log is split by language | A single file would be read in full on every question. This way a question loads only the profile, the general file and one language. A database was rejected because the log should stay readable and editable by hand. |
| A declined log is remembered as `Logging: off` in `profile.md` | The skill doesn't ask every time, it works in every agent, and editing the file turns logging back on. |
| The repo will be public, under the MIT licence | Same as `agentic-indexer` and `agentic.nvim`. Raw course material must never be committed, since it would stay in the git history. |

## Rules for every skill (to become `AGENTS.md`)

1. **Self-contained.** Everything a skill needs is in `skills/<name>/`. No links to files outside it.
2. **The indexer is optional.** "If the agentic-indexer tools are available, use them for X; otherwise read the files." Mention few of its tools, so there is little to go stale.
3. **Installed one at a time.** Nobody gets a skill they didn't choose.
4. **User data lives in `~/.config/agentic-skills/`**, never in this repo or in the project being worked on. Creating it is opt-in.
5. **User data stays small to read.** Split anything that grows, so a skill loads only the part it needs.
6. **Narrow descriptions.** The description decides when a skill loads. Say what it is for and what it is not for.
7. **Works in any agent.** `agentic.nvim` links skills into every installed agent, so don't depend on one agent's tools or settings.
8. **No raw course material in the repo.** It is often copyrighted, and this repo is public, so it must not enter the git history either. Skills contain our own distilled checklists and trade-offs.

## Layout after phase 1

```
README.md                       what this is, install, permissions for the log
AGENTS.md                       the rules above
CLAUDE.md                       @AGENTS.md
LICENSE                         MIT
docs/plans/base_plan.md         this file
skills/explain-code/SKILL.md
skills/explain-code/first-use.md   the log offer, read only on first use
```

## Skill: explain-code

### Triggering

- **Explicit, reliable:** `/explain-code`, optionally with a target or focus: `/explain-code src/a.ts:40-90`, `/explain-code focus on the generics`.
- **Plain words, convenient but not guaranteed:** "explain this", "teach me what's going on here".
- **Must not trigger on** debugging ("why does this test fail"), code review, or quick factual questions. If it still fires too often, make it slash-command only through Claude Code's skill settings. That covers only Claude Code, so tune the description first.

How the code reaches the agent:

| Where | How |
|---|---|
| VS Code extension | The selection is attached to the message |
| Neovim (`agentic.nvim`) | `<leader>ae` in visual mode opens the composer with the selection attached and `/explain-code` filled in |
| Terminal | `path:10-40`, a symbol, a file, or pasted code |

### Behaviour

1. **Find the code:** a target in the request, otherwise the selection. If there is neither, ask.
2. **Read the log**, if there is one: the profile, then only the files that apply.
3. **Get context:** the enclosing function, callers and callees, through the indexer if available, otherwise by reading files. Only as much as the explanation needs.
4. **Choose the concepts and log them**, if the user opted in. This comes before the explanation because logging afterwards was often forgotten.
5. **Explain in layers:**
   - what it does and why it exists here
   - a walk-through in logical chunks, not line by line
   - **the 2-4 concepts most worth knowing:** language features, data structures, algorithms or patterns. Each is named and tied to a line, with complexity where relevant and why it was chosen over the obvious alternative
   - optionally, one question to try or a next piece of code to read
6. **Adapt:** compare with languages the user knows ("like a Python generator, but ...").
7. **Offer the log**, on first use only. The offer is in its own file: when it was in `SKILL.md`, the skill kept repeating it to users who had already accepted.

Two constraints matter most:

- **Restraint.** Don't explain every `const`. Trivial code gets a short answer, with no concepts section if nothing is worth teaching.
- **No false labels.** Name an algorithm or pattern only when the code really implements it.

### Learning log

```
~/.config/agentic-skills/learning/
  profile.md       logging on/off, known languages
  general.md       data structures, algorithms, design patterns
  typescript.md    one file per language: its features and standard library
  go.md
```

- **Opt-in once.** On first use, explain first, then offer the log and ask which languages the user knows. If declined, say that the choice will be saved and create `profile.md` with only `Logging: off`. While that line is there, don't ask again and log nothing. Changing the line to `Logging: on`, or asking for the log, turns it back on.
- **Reading:** `profile.md` first; stop there if logging is off. Then `general.md` and the file for the code's language. Past about 200 lines, pick the concepts first and search for their names and variants. Below that, read the whole file, because a search can miss a concept logged under another name.
- **Contents:** one line per `seen` concept with its name, date first seen and `path:line`. Known concepts shrink to a name on the `Known:` line. No code is stored, but the paths do reveal project and file names.
- **Status:**
  - not in the log: full explanation
  - `seen`: one-line reminder
  - known: only named
- **Becoming known:** the user says so, or answers a question about it correctly. Having had it explained is not enough.
- **Updating:** match existing entries before adding, so "closure" and "closures" don't both appear. Change only the affected lines, and never rewrite a file.
- **Recap:** "what have I learned?" reads every file. That is rare enough to be fine.

Format of a language file:

```markdown
# TypeScript

Known: closures, optional chaining

- discriminated unions | seen 2026-12-22 | my-app/src/tools/read.ts:44
```

The log is outside the project folder, so an agent may ask permission to read or write it. The README shows how to allow that one folder.

## Installing

Skills are installed with `:AgenticSkills adopt` in `agentic.nvim`, one at a time. This repo's `skills/` folder is listed in the plugin's `skills.sources` option, and adopting a skill from it creates a chain of links, so edits in this repo take effect without reinstalling:

```
~/.claude/skills/<name>  ->  ~/.config/agentic/skills/<name>  ->  <repo>/skills/<name>
```

The plugin creates both links, the first one for every installed agent (Claude, Codex, Gemini, Copilot, OpenCode), not just Claude. The README should also give the manual link for people without the plugin.

## Phases

Stop after each phase for review. Don't commit; the user reviews the files first.

### Phase 1: `explain-code` with the log

- [x] README, `AGENTS.md`, `CLAUDE.md`, `LICENSE`, `skills/explain-code/SKILL.md`
- [x] `skills.sources` option in `agentic.nvim`, and this repo added to it in the Neovim config
- [x] Install with `:AgenticSkills adopt`
- [x] Try it on real code in at least TypeScript, Go and Rust, including one trivial snippet and one with a real algorithm

Done when:
- the trivial snippet gets a short answer, and no algorithm is mislabelled
- a second run treats an already-logged concept as `seen`
- declining the log still gives a full explanation, and the next run doesn't ask again
- only the profile, the general file and the matching language file are read
- a debugging question does not trigger the skill
- it works with the indexer and without it

Tested on 2026-12-22 with Claude Code (Sonnet 5) in fresh sessions with a temporary log. All the conditions above held, with one gap: with the indexer connected the explanations were correct, but the skill read files and never called the indexer's tools. Other agents were not tested.

### Phase 2: convenience, after some real use

- [x] Find out why the skill doesn't use the indexer when it is available, and whether using it would improve the explanations. Tested on 2026-12-26 with Claude Code (Sonnet 5.6) on a larger repo: the old wording used it in 5 of 6 runs, and the new one, which makes the call part of step 3, in 6 of 6. The run that skipped it was given exact line numbers, as in the first test, and never named the caller. Otherwise the explanations were about equally good
- [x] Visual-mode mapping for `agentic.nvim` that attaches the selection, as `<leader>av` does, and fills in `/explain-code`. The mapping is in the Neovim config, not the plugin, which only provides the action. The plugin now also sends the file path and line numbers with attached code; before, the agent got only the code
- [ ] Tune the wording and description from real use
- [ ] A check that the indexer tools and flags mentioned in skills exist in the installed CLI
- [ ] Decide on a quiz mode. Spaced repetition needs review dates, so wait until the log has a few weeks of entries

### Phase 3: system design skills

Not designed yet. Starting points:

- Build each skill around a decision or task ("choose a data store", "review this design for failure modes"), not a course chapter.
- Some apply before code exists. Others inspect an existing service (missing idempotency, retry handling) and benefit from the indexer.
- First step: go through the notes and list candidate skills, before writing any.

## Open questions

None. The original four, and the structure of the log, were settled on 2026-12-22 and are recorded in the sections above.
