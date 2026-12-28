---
name: prototype
description: Build a throwaway prototype to answer a design question. Use when the user wants to sanity-check whether a state model or logic feels right, or explore what a UI should look like.
---

# Prototype

A prototype is **throwaway code that answers a question**. The question decides the shape.

## Worktree

When the caller names a worktree, that is the checkout the prototype builds on:

- work in that folder
- pass it as `worktree` on every indexer call.

## Process

### 1. Find the code

Call `search` for the page or module the question is about, then `outline` on it for its types and functions. (No indexer: grep for it and read the files.)

### 2. Pick logic or UI

The question decides it:

- **"Does this logic / state model feel right?"** → read [LOGIC.md](LOGIC.md).
- **"What should this look like?"** → read [UI.md](UI.md).
- **"What style should this have?"** (typeface, colour, mood) → stop here, and suggest the user starts a visual design skill such as `hallmark`.

The two produce very different artifacts, so getting this wrong wastes the whole prototype. A question that reads both ways follows the code from step 1: a backend module → logic; a page or component → UI.

### 3. Confirm the question, and wait

Run `git status --short`, then send the user one short message with:

- the question the prototype will answer
- what you will build: the scenarios for logic, or the variants and the page they go on for UI
- any uncommitted files the prototype would need, since it starts from the last commit

Then **stop and wait for the reply**, however long it takes. Skip the wait only when you were told not to ask, and state your assumption at the top of the prototype instead.

### 4. Create its branch and worktree

Run this from the checkout whose code the prototype builds on, with its name filled in:

```sh
name=<name>
main=$(git worktree list --porcelain | sed -n '1s/^worktree //p')
exclude=$(git rev-parse --path-format=absolute --git-common-dir)/info/exclude
mkdir -p "$(dirname "$exclude")"
grep -qxF '.worktrees/' "$exclude" 2>/dev/null || echo '.worktrees/' >> "$exclude"
git worktree add -b "prototype/$name" "$main/.worktrees/prototype-$name"
```

Do all the prototype's work in that folder. The real change gets a branch of its own, so the two never mix.

### 5. Build it

Follow the file you opened in step 2, within the rules below.

### 6. Capture it

When another skill called this one, do only the first step, then give it the question, the verdict, the branch name and the commit.

1. **Commit the prototype** to `prototype/<name>`. It is the **primary source** for the decision, and is never merged.
2. **Record the answer** in the implementation issue: the question, the verdict, the branch name and the commit. (No issue: in the commit message of the real change.)
3. **Build the validated decision** into the real code, on the real change's branch.
4. **Tell the user** that the worktree can go and the branch should stay. Commits belong to the repository, so the branch outlives this worktree and the real change's. It exists only on this machine until they ask you to push it. Removing the worktree is also theirs to ask for.

## Rules that apply to both

1. **Throwaway from day one, and clearly marked as such.** Locate the prototype code close to where it will actually be used (next to the module or page it's prototyping for) so context is obvious, but name it so a casual reader can see it's a prototype, not production. For throwaway UI routes, obey whatever routing convention the project already uses; don't invent a new top-level structure.
2. **Trivial to run.** A UI prototype starts from one command in the project's task runner: `pnpm <name>`, `python <path>`, `bun <path>`, etc. A logic demo is a single HTML file the user double-clicks. Either way, no thinking required to start it.
3. **No persistence by default.** State lives in memory. Persistence is the thing the prototype is _checking_, not something it should depend on. If the question explicitly involves a database, hit a scratch DB or a local file with a clear "PROTOTYPE, wipe me" name.
4. **Skip the polish.** No tests, no error handling beyond what makes the prototype _runnable_, no abstractions. The point is to learn something fast.
5. **Surface the state.** After every action (logic) or on every variant switch (UI), print or render the full relevant state so the user can see what changed.
