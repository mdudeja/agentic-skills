# Playbook phase 1: issue files and their script

Status: **built 2026-12-28, and tried on a private GitHub repo.** Details for phase 1 of [playbook.md](playbook.md), which has the status table this relies on.

## What gets built

```
skills/issues/
  SKILL.md            changed: new format, sync, uses the script
  setup.md            changed: settings the script can read
  scripts/issues.py   new
tests/issues/         new: tests for the script, outside the skill so they aren't installed
README.md             changed
```

## The file

```markdown
# L-012: Export invoices as CSV

Status: parked
Type: feature
Reported: 2026-12-26, WhatsApp, Priya (client)
Mode: only plan
Branch: feature/L-012-export-invoices
Started from: a1b2c3d
Needs: L-009
Remote: #123
Synced: 2026-12-28T10:15:00Z 8f3a21

## Request
## Client's words
## Questions
## Plan
## Progress
## Open question
## Report
## Notes
```

Only `Status`, `Type`, `Reported` and Request are always there. A bug has `Cause and fix` instead of Plan.

- **The script writes** the fields, Progress and Open question. The agent edits the other sections directly.
- **`Mode`** keeps `only plan` or `jump in` until the work is done. Without it, approving a plan in a later session would start the build. `here` is kept as `Branch: here`.
- **`Synced`** is the time of the newest remote comment already copied, and a short fingerprint of the remote description, to notice when it is edited.
- **Times are in UTC,** wherever the script writes one, so a team in several time zones reads the same thing. The dashboard shows them in local time. `Reported` is a plain date: the day the client wrote.
- **`moved to #123` is no longer a status.** `Remote` replaces it.

## Names

An issue keeps its first ID for good. Syncing only adds `Remote`.

| Started | File | Branch |
|---|---|---|
| Locally | `L-012-export-invoices.md` | `feature/L-012-export-invoices` |
| GitHub, GitLab | `123-export-invoices.md` | `feature/123-export-invoices` |
| Jira | `PROJ-12-export-invoices.md` | `feature/PROJ-12-export-invoices` |

Every command takes either ID and finds the same file. If two files have the same ID, which can happen when two people log at once in a shared repo, the script names both and stops.

## Commands

| Command | Does |
|---|---|
| `add --type bug --title "…"` | Creates the file with the next number. The request comes from standard input |
| `show <id>` | Prints the issue. A remote one without a local copy is shown, not saved |
| `list` | Updates the linked local issues from the remote first. Then prints them by status, each with its step ("3 of 5") or open question, and the open remote issues without a local file. Those are shown, not saved |
| `begin <id> [--comment "…"] [--mode "…"]` | Decides where work starts, using the status table |
| `steps <id> "…" "…"` | Sets the steps still to do. Ticked ones stay |
| `tick <id> "<step>"` | Ticks the current step and prints the next. Refuses any other step |
| `approve <id> "…" "…"` | Records that the user approved the plan, with the steps that build it. With `only plan` it sets `planned` and says to stop |
| `park <id> "<question>"` | Saves the question and sets `parked` |
| `set <id> status=done [--note "…"]` | Changes fields. Refuses an unknown field or status |
| `pull <id>` | Copies newer remote comments into Notes, and makes the local file if there is none |
| `post <id> [--yes]` | Posts to GitHub: a new issue, or a comment if it is there already. Without `--yes` it only shows the draft, the repository and whether it is public |
| `link <id> <remote id>` | Records that the issue is also on the remote. For other trackers, after posting by hand |

`begin` and `tick` end by printing the next command in full, so the agent doesn't have to remember it:

```
$ issues.py tick L-007 "Failing test"
L-007  step 2 of 5: Cause and fix
File: /home/me/shop/docs/issues/L-007-invoice-total.md
When done: python3 /…/issues.py tick L-007 "Cause and fix"
```

- **Skipping steps:** when a bug goes to `diagnosing-bugs`, the flow calls `steps` with what is left. A feature adds its slices with `approve`.
- **`approve`** was added while building. Without it, the agent would have had to remember `only plan` itself.
- **Reopening** clears Progress, adds the comment to Notes and fills in `Reopened`. The flow then sets new steps.
- **Always the main checkout:** the script finds it through git, even from a worktree. It locks the log while writing, so two agents can't take the same number.

## Sync

**Coming in**, on every `begin`, `pull` and `list`:

- Newer comments are added to Notes, with date and author.
- If the remote description was edited, or the remote was closed while work is unfinished, the issue is `parked` with that as its question. The user's answer resumes it, and the script reminds the agent to update Request or Plan if the answer changes them. Nothing is overwritten.
- If the remote can't be reached, the script says so and uses the local copy.
- Text from the remote is stored as a quote, so a heading or a `Status:` line inside it can't be mistaken for the file's own.

**Going out**, only when the user asks (`/issues sync L-012`):

1. `pull`.
2. Draft it, run `post`, and show the user what it prints. Wait for a yes.
   - **Not on the remote yet:** a new issue from the title and Request.
   - **Already there:** a comment with the Report, or what the user asked to say.
3. `post --yes`. It posts, links the file, and doesn't copy its own comment back.

Client's words, Plan, Progress, Open question and Notes are never sent unless the user asks for that section. Closing the remote issue, or changing its description, is a separate request.

**Not noticed:** edits to an older remote comment, and changes to labels.

## Settings

`docs/agents/issue-tracker.md` gets lines the script can read. The rest of that file stays as it is, for agents:

```markdown
## Settings

Folder: docs/issues
Remote: github owner/repo
```

`Folder` is asked only if the user wants a different one. For trackers other than GitHub, the script says to do it the way this file describes, and the agent does it.

## Done when

The tests cover these, each in a temporary repo and with a stand-in for `gh`:

- An issue goes through every status in the table, from the main checkout and from a worktree.
- Several `add` commands at once get different numbers.
- A tick out of order is refused.
- `L-012` and `123` open the same file, and `begin 123` doesn't make a second one.
- An approved plan with `only plan` stops at `planned`.
- New comments arrive once, an edited description parks the issue, and quoted text can't change its status.

Then one real run: log an issue, sync it to a private test repo on GitHub, comment there, and begin it. Done on 2026-12-28, including an edited description and closing the issue there.

## Decided

- **GitHub first.** GitLab is added once there is a project to test it on. Until then it works like Jira.
- **Old files marked `moved to #123` get no special handling.** The script names the file and the unknown status, and it takes one line to fix by hand.
