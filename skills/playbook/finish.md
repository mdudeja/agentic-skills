# Finish

1. **Update the docs.** Fix any Markdown this change made wrong. Add a lesson to `AGENTS.md` only when it affects more than one place and someone would repeat the mistake without it.
2. **Run every check** the project has: the full test suite, lint, type check and build. If a failure isn't explained by this change, run that check on the commit in `Started from`. If it fails there too, put it in the report and leave it.
3. **For a feature, try it for real.** Go through the acceptance criteria in the running app or command. For a bug, do this only if the user asked.
4. **Commit** what is left. (`Branch: here`: leave everything uncommitted.)
5. **Write the Report** in the issue file, replacing an older one:
   - what changed, and how it was checked
   - what couldn't be checked
   - assumptions, and lines added to `AGENTS.md`
6. **Tick Finish** and run the command it prints, which sets the issue to `implemented`.
7. **Tell the user** the report, the branch and its folder, and which issue files changed in the main checkout. Merging, pushing and removing the worktree are theirs. Once it is merged, they can ask to close the issue.
