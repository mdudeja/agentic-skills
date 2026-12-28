---
name: commit-message
description: Draft a commit message from the staged changes, or from everything uncommitted when nothing is staged. Not for making the commit, and not for pull request descriptions.
argument-hint: "[what to mention]"
disable-model-invocation: true
---

# Commit message

Draft the message and stop there: the user commits.

1. **Read the changes.** Run `sh scripts/changes.sh`, a script in this skill's folder, from inside the project. It prints which changes the message covers, the recent messages, the issue files for this branch, and the diff.
2. **Find out why they were made.** Look in this conversation, in what the user asked you to mention, and in the issue files it lists.
3. **Write the message** the way the recent ones are written: the same prefixes, scope, case and tense. Rules for commit messages in `AGENTS.md` or `CONTRIBUTING.md` come first.
   - **Subject:** what the change does, in 72 characters or fewer.
   - **Body:** why, and anything a reader would get wrong from the diff alone. A few short lines, even if the recent ones are longer. Leave the body out when the subject says it all.
   - **Issue:** name it the way the recent messages do.
4. **Reply with the message in a code block of its own,** ready to copy. Below it, add a line for each of these that applies:
   - the reason isn't recorded anywhere, so the message leaves it out
   - the changes are unrelated and belong in separate commits: which files go in each, and a message for each
   - a file looks like it shouldn't be committed, such as one with a password in it
   - the script listed files that are not covered
