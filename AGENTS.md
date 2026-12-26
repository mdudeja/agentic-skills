# agentic-skills

Agent skills for everyday development work. Each skill is a folder with a `SKILL.md`, in `skills/` or, for a set imported from one author, in `skills/<author>/`. There is no build step. Plans are in `docs/plans/`.

## Rules for skills

These apply in full to skills written here. For imported ones, see [Imported skills](#imported-skills).

1. **Self-contained.** A skill's files are all in its own folder. Don't link to files outside it: users install single folders, so those links would break. To reuse what another skill already says, call that skill by name instead of copying its text.
2. **The indexer is optional, and called from a step.** Agents skip it when it is mentioned anywhere else. Name the call in the step that needs it, with the fallback in brackets: "Call `search` with the error message. (No indexer: grep for it.)" How to use its tools, and when to trust them, belongs in the indexer's own repo.
3. **Installed one at a time.** Nobody gets a skill they didn't choose. If a skill needs another one, the README says so, so the user can install both.
4. **Data about the user lives in `~/.config/agentic-skills/`**, never in this repo or in the project being worked on. Creating it is opt-in. Data about a project, such as hallmark's `.hallmark/` design log, belongs in that project.
5. **User data stays small to read.** Split anything that grows, so a skill loads only the part it needs.
6. **Narrow descriptions.** The description decides when a skill loads. Say what it is for and what it is not for.
7. **Works in any agent.** Skills are shared between Claude Code, Codex, Gemini CLI and others. Don't depend on one agent's tools or settings.
8. **One default action per step.** Agents follow a chain of "if X do Y, else Z" unreliably. Where a skill has to branch, branch once, on something the agent can observe, and give each case its own bullet or file. Put setup that depends on the state of the repo in a command block that handles the cases itself.
9. **No raw course material.** It is often copyrighted and this repo is public, so never commit it, even temporarily. Write our own distilled checklists and trade-offs.

## Imported skills

Skills by other authors stay close to the originals, so later updates are easy to bring in. They don't have to follow every rule above. Change only what is broken or doesn't fit how skills are installed here, such as a reference to a skill we didn't import or an automatic install.

Keep the original licence in the imported folder, with a `CREDITS.md` that links the source and lists what was changed.
