# agentic-skills

Agent skills for everyday development work. Each skill is a folder in `skills/` with a `SKILL.md`. There is no build step. Plans are in `docs/plans/`.

## Rules for every skill

1. **Self-contained.** Everything a skill needs is in `skills/<name>/`. Don't link to files outside it: users install single folders, so those links would break.
2. **The indexer is optional.** Write "if the agentic-indexer tools are available, use them for X; otherwise read the files". Mention few of its tools, so there is little to go stale.
3. **Installed one at a time.** Nobody gets a skill they didn't choose.
4. **User data lives in `~/.config/agentic-skills/`**, never in this repo or in the project being worked on. Creating it is opt-in.
5. **User data stays small to read.** Split anything that grows, so a skill loads only the part it needs.
6. **Narrow descriptions.** The description decides when a skill loads. Say what it is for and what it is not for.
7. **Works in any agent.** Skills are shared between Claude Code, Codex, Gemini CLI and others. Don't depend on one agent's tools or settings.
8. **No raw course material.** It is often copyrighted and this repo is public, so never commit it, even temporarily. Write our own distilled checklists and trade-offs.
