#!/bin/sh
# Says what a folder holds before a new project starts in it, and runs `git init`
# when that is safe. Run it in the folder. It prints one word, then the details:
#   plan       a playbook project was started here
#   nested     the folder is inside another git repository
#   code       it holds files that aren't documents
#   documents  it holds only documents
#   empty      nothing that matters
set -eu

here=$(pwd -P)
top=$(git rev-parse --show-toplevel 2>/dev/null || true)

tracker=docs/agents/issue-tracker.md
issues=docs/issues
if [ -f "$tracker" ]; then
  folder=$(sed -n 's/^Folder:[[:space:]]*//p' "$tracker" | head -n 1)
  issues=${folder:-$issues}
fi
plan=$(grep -l '^Type: project$' "$issues"/*.md 2>/dev/null | head -n 1 || true)
if [ -n "$plan" ]; then
  echo plan
  echo "Issue: $plan"
  exit
fi

if [ -n "$top" ] && [ "$top" != "$here" ]; then
  echo nested
  echo "Repository: $top"
  exit
fi

# Hidden files, licences and the issue log say nothing about what is here.
files=$(find . -mindepth 1 \( -name '.?*' -o -name node_modules -o -path ./docs/agents \
  -o -path "./$issues" \) -prune -o -type f ! -iname 'LICENSE*' ! -iname 'LICENCE*' -print | sort)
others=$(printf '%s\n' "$files" | grep -Eiv \
  '\.(md|markdown|txt|rst|org|pdf|docx?|odt|rtf|pptx?|xlsx?|ods|csv|png|jpe?g|gif|webp|svg|heic|fig|drawio|excalidraw|eml)$' \
  | grep . || true)

if [ -n "$others" ]; then
  echo code
  printf '%s\n' "$others" | head -n 20
  [ -n "$top" ] || echo "(not a git repository yet)"
  exit
fi

[ -n "$top" ] || git init -q
if [ -n "$files" ]; then
  echo documents
  printf '%s\n' "$files" | head -n 50
else
  echo empty
fi
