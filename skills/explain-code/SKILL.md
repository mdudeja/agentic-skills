---
name: explain-code
description: Explain a piece of code so the user learns from it, covering what it does and the language features, data structures, algorithms and patterns worth knowing, and adapting to what they have learned before. Use when the user selects or points at code and asks to have it explained or taught ("explain this", "teach me what's going on here", "walk me through this function"), or asks "what have I learned so far?" or "what do I know about Go?", which is answered from this skill's learning log, not from memory. Not for debugging, code review, making changes, or a quick factual question about code.
disable-model-invocation: true
argument-hint: "[path:10-40 | symbol | file] [focus on ...]"
---

# Explain code

Help the user understand real code they are working with, and learn something reusable from it. Do not change the code.

## Process

### 1. Find the code

Use the target in the request: a `path:10-40` range, a symbol, a file, pasted code, or the editor selection. An explicit target wins over a selection. If there is none, ask which code they mean.

If the request has a focus ("focus on the generics"), spend the explanation there and keep the rest brief.

For a whole file or a large range, explain the overall structure and the one or two parts that matter most, then offer to go deeper on the others.

### 2. Check the learning log

Read `~/.config/agentic-skills/learning/profile.md`. Use your file tools for the log, not shell commands, which may need extra permission. Writing a file creates its folder.

Only this file decides whether logging is on:

- **`profile.md` doesn't exist:** read [first-use.md](./first-use.md), and follow it after the explanation.
- **`Logging: off`:** explain normally. Don't read or write the log, and don't mention it.
- **`Logging: on`:** note the known languages, then look up concepts in `general.md` and the file for this code's language, in the same folder. Open no other language's file. A missing file is normal: you will create it in step 4 if you need it.

Read at most the first 200 lines of a log file (set the read limit). If there are more, don't read the rest: search the file for the name of each concept you plan to teach and its likely variants (singular and plural, British and American spelling, common synonyms).

If the log can't be read, for example because permission was denied, explain normally and say so in one line.

### 3. Get enough context

Find who uses the code, because its callers say why it exists:

- If the `agentic-indexer` tools are available, call `references` on the enclosing function or type. Then `read` the one or two callers that show its purpose best, and any callee the explanation depends on, by symbol rather than by whole file.
- Otherwise, search for its name, and read the same callers and callees in their files.

When the `references` answer has a "Language server" section, trust the callers it confirms. Otherwise, mention a caller only after reading the calling line, since a match by name can be something else. If you notice a caller the indexer missed or got wrong, tell the user in one line.

Stop when you can explain what the code does and why it exists.

### 4. Choose the concepts, and log them

Decide first whether the code is trivial: a few lines whose working is plain once you know what they are for, such as a getter, a simple condition or a small helper. A three-line scoring function is trivial. Trivial code has no concepts to teach, even when the user says "teach me", so log nothing and go to step 5. Don't borrow concepts from the code around it.

Otherwise choose up to four concepts worth knowing, usually two or three: language features, data structures, algorithms or patterns.

If `Logging: on`, record them now, before you write the explanation:

- **New concept:** append a `seen` line to the right file. Create the file if needed.
- **Already there, under any name:** leave the line as it is. Never add a second entry for the same concept.

Whenever the user says they know a concept, or correctly answers a question about it, delete its `seen` line and add the name to `Known:`. Having had it explained is not enough.

Change only the affected lines. Never rewrite, reorder or reformat a log file, because the user may have edited it by hand. Logging is silent: the explanation never mentions the log, what was saved, or whether a language is new.

If the user asks to turn the log on or off, change that line in `profile.md`. Turning it off keeps the existing entries.

### 5. Explain

For trivial code, write one short paragraph saying what it does and why it is there, then stop. No headings and no concepts.

Otherwise, match the length to the code and use this order:

1. **What it does, and why it is here.** Two or three sentences, including its role in the surrounding code.
2. **How it works.** Walk through it in logical chunks, not line by line. Skip the obvious parts. Point out edge cases and anything surprising.
3. **Worth knowing.** The concepts from step 4. For each one:
   - name it, and tie it to a line
   - explain the idea, not only its use here
   - say why it suits this code better than the obvious alternative, or say so if it doesn't
   - give time or space complexity only where it matters
4. **Try this** (optional). One question that tests a concept just explained, or one related piece of code to read next.

Leave out any section that has nothing useful to say.

When the user knows other languages, compare with them if it makes the idea clearer, and say where the comparison breaks down: "like a Python generator, but ...".

### 6. Use the log to set the depth

| Status of the concept | What to write                                     |
| --------------------- | ------------------------------------------------- |
| Not in the log        | Full explanation                                  |
| `seen`                | One-line reminder                                 |
| Known                 | Name it only, and use the space for something new |

If the user asks about a concept directly, explain it in full whatever its status.

## Accuracy

- Name an algorithm or pattern only when the code really implements it. A loop with two indexes is not automatically "two pointers", and a class with one instance is not automatically a singleton. If it only resembles one, say how it differs, including when that changes the cost, such as rescanning a list where the textbook version keeps a queue. If you would need "-ish" or "sort of", leave the name out.
- Separate what the code shows from what you infer about the author's intent.
- Settle doubts by checking the code before you write. The answer contains conclusions, never your working or a correction of something you said earlier in it. Leave out any claim you haven't checked, including what nearby code or the compiler does.
- If you notice a likely bug, mention it in one line. If not, say nothing about bugs. Don't turn the explanation into a review.

## Log format

```
~/.config/agentic-skills/learning/
  profile.md       settings and known languages
  general.md       data structures, algorithms and design patterns
  <language>.md    language features and standard library, e.g. go.md
```

Name language files in lowercase: `python.md`, `rust.md`, `cpp.md`, `csharp.md`. JavaScript and TypeScript, including JSX and TSX, share `typescript.md`.

`profile.md`:

```markdown
Logging: on
Known languages: Python, Lua
```

Every other file:

```markdown
# TypeScript

Known: closures, optional chaining

- discriminated unions | seen 2026-12-22 | my-app/src/tools/read.ts:44
```

Use the short, common name of the concept, without a description (`free list`, `named return values`), so that it is easy to find again. Add today's date and a path that starts with the project's folder name. Never copy code into the log.

## "What have I learned?"

Read all the log files and summarise by language: what is known, what has only been seen, and one or two `seen` concepts worth revisiting. If there is no log, or it is off, say so and offer to turn it on.
