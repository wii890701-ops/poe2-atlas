#!/usr/bin/env bash
set -euo pipefail
branch=refs/heads/poe2-data
file=site/data/snapshot.json
case "$1" in
 restore)
  if git ls-remote --exit-code origin "$branch" >/dev/null; then
    git fetch --no-tags origin "$branch"
    mkdir -p "$(dirname "$file")"
    git show FETCH_HEAD:snapshot.json > "$file.tmp"
    mv "$file.tmp" "$file"
  else
    code=$?; [ "$code" -eq 2 ] || exit "$code"
  fi
  ;;
 save)
  test -s "$file"
  parent=()
  if git ls-remote --exit-code origin "$branch" >/dev/null; then
    git fetch --no-tags origin "$branch"
    parent=(-p "$(git rev-parse FETCH_HEAD)")
  else
    code=$?; [ "$code" -eq 2 ] || exit "$code"
  fi
  blob=$(git hash-object -w "$file")
  tree=$(printf '100644 blob %s\tsnapshot.json\n' "$blob" | git mktree)
  commit=$(git -c user.name='poe2-data-bot' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' commit-tree "$tree" "${parent[@]}" -m 'Refresh POE2 snapshot')
  git push origin "$commit:$branch"
  ;;
 *) exit 2;;
esac
