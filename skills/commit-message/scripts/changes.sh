#!/bin/sh
# Prints what a commit message needs: the changes it covers, the recent
# messages, the issue files for this branch, and the diff. It covers the staged
# changes or, when nothing is staged, everything uncommitted, new files
# included. It changes nothing: new files are added to a temporary copy of the
# index.
set -eu

cd "$(git rev-parse --show-toplevel)"
branch=$(git symbolic-ref -q --short HEAD || echo "none (detached)")

left_out=
if ! git diff --cached --quiet; then
  scope="the staged changes"
  left_out=$(git status --porcelain | grep '^.[^ ]' || true)
elif [ -n "$(git status --porcelain)" ]; then
  scope="everything uncommitted (nothing is staged)"
  temporary=$(mktemp -d)
  trap 'rm -rf "$temporary"' EXIT
  objects=$(cd "$(git rev-parse --git-path objects)" && pwd)
  index=$(git rev-parse --git-path index)
  [ ! -f "$index" ] || cp "$index" "$temporary/index"
  mkdir "$temporary/objects"
  export GIT_INDEX_FILE="$temporary/index"
  export GIT_OBJECT_DIRECTORY="$temporary/objects" GIT_ALTERNATE_OBJECT_DIRECTORIES="$objects"
  git add -A 2>/dev/null
else
  echo "Nothing to commit."
  exit
fi

echo "Covers: $scope"
echo "Branch: $branch"
if [ -n "$left_out" ]; then
  printf '\n## Not covered: changes that are not staged\n\n%s\n' "$left_out"
fi

if git rev-parse -q --verify HEAD >/dev/null; then
  printf '\n## Recent messages\n\n'
  git log -8 --no-merges --format='### %s%n%b' | awk 'NF' | cut -c 1-200 | head -n 60
fi

# The "issues" skill keeps its files in the main checkout.
main=$(dirname "$(cd "$(git rev-parse --git-common-dir)" && pwd)")
folder=$(sed -n 's/^Folder:[[:space:]]*//p' "$main/docs/agents/issue-tracker.md" 2>/dev/null | head -n 1)
folder=$main/${folder:-docs/issues}
files=$(grep -lxF "Branch: $branch" "$folder"/*.md 2>/dev/null || true)
if [ -z "$files" ]; then  # Work done with "here" has no branch of its own.
  files=$(for file in "$folder"/*.md; do
    if grep -qx 'Branch: here' "$file" 2>/dev/null &&
      grep -qE '^Status: (in-progress|reopened|implemented)$' "$file"; then
      echo "$file"
    fi
  done)
fi
[ -z "$files" ] || printf '\n## Issue files for this branch\n\n%s\n' "$files"

printf '\n## Files\n\n'
git diff --cached -M --stat=120 --stat-count=100

# Each file gets a share of about 3000 lines, so one big file can't hide the rest.
count=$(git diff --cached -M --name-only | wc -l)
share=$((3000 / count))
[ "$share" -le 400 ] || share=400
[ "$share" -ge 20 ] || share=20
printf '\n## Diff\n\nContents of .env files are left out.\n\n'
git diff --cached -M --no-color --no-ext-diff -- . ':(exclude,glob)**/.env' ':(exclude,glob)**/.env.*' |
  awk -v share="$share" '
    function cut_off() { if (n > share) print "[" n - share " more lines of this file]" }
    /^diff --git / { cut_off(); n = 0 }
    { n++; if (n <= share) print substr($0, 1, 300) }
    END { cut_off() }'
