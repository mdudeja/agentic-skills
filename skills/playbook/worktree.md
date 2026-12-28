# Isolating the work

`issues.py worktree <id>` prints the folder to work in. It creates the branch and folder the first time, and finds them again later.

- **Work in that folder.** Run every command there, and pass it as `worktree` on every indexer call.
- **Leave the issue file where it is,** at the path the script prints. It stays in the main checkout.
- **Uncommitted files in the main checkout** are missing from the folder. If the task needs one, ask the user.
- **If it asks about `.env` files,** put that question to the user, then run the command it prints.
- **Install dependencies** before the first step that runs code.
- **A second copy of the app** needs its own port and database. Follow what `AGENTS.md` says about running one. If it says nothing, use a free port, and ask before running a migration.

With `Branch: here` there is no folder of its own, and `Started from` is empty until the project has a commit: work where you are, and ask before editing a file the script lists as uncommitted.
