#!/usr/bin/env bash
# Keeps the day's card images on the "cards" branch, so Instagram and Facebook can fetch them
# from public raw.githubusercontent.com links. The branch only ever holds one India day: the
# first run of a new day starts it again from empty and force-pushes, so it never grows.
#
# Usage: gurbanihome/cards.sh open <yyyy-MM-dd>   checks the branch out at cards-branch/
#        gurbanihome/cards.sh save <message>      commits, pushes, prints the commit SHA
set -euo pipefail
BRANCH=cards
DIR=cards-branch

case "$1" in
open)
  DAY="$2"
  git fetch -q --depth=1 origin "+refs/heads/$BRANCH:refs/remotes/origin/$BRANCH" 2>/dev/null || true
  if git cat-file -e "origin/$BRANCH:$DAY" 2>/dev/null; then
    git worktree add -q -B "$BRANCH" "$DIR" "origin/$BRANCH"
  else
    git worktree add -q --detach "$DIR"
    git -C "$DIR" checkout -q --orphan "$BRANCH"
    git -C "$DIR" rm -rqf --ignore-unmatch .
  fi
  mkdir -p "$DIR/$DAY"
  ;;
save)
  git -C "$DIR" add -A
  git -C "$DIR" -c user.name="github-actions[bot]" \
    -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
    commit -q --allow-empty -m "$2"
  git -C "$DIR" push -q --force origin "$BRANCH"
  git -C "$DIR" rev-parse HEAD
  ;;
*)
  echo "Usage: $0 open <day> | save <message>"; exit 2
  ;;
esac
