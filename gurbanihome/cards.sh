#!/usr/bin/env bash
# Keeps the day's card images on the "cards" branch, so Instagram and Facebook can fetch them
# from public raw.githubusercontent.com links. The first run of a new India day starts the
# branch again from empty and force-pushes, so it never grows.
#
# The Hukamnama and the daily quote can run at the same time, and both save here. A save only
# replaces the branch if nobody else has saved since this run last looked; otherwise this run's
# own files are put on top of what the other run saved, so neither loses its posted-*.json.
#
# Usage: gurbanihome/cards.sh open <yyyy-MM-dd>   checks the branch out at cards-branch/
#        gurbanihome/cards.sh save <message>      commits, pushes, prints the commit SHA
set -euo pipefail
BRANCH=cards
DIR=cards-branch
STATE=$(git rev-parse --absolute-git-dir)
SAVE_TRIES=10

# The commit the branch is at on GitHub right now (blank if there is no branch yet)
fetch_tip() {
  local tip
  tip=$(git ls-remote origin "refs/heads/$BRANCH" | cut -f1) || return 1
  if [ -n "$tip" ]; then
    git fetch -q --depth=1 origin "+refs/heads/$BRANCH:refs/remotes/origin/$BRANCH" || return 1
    tip=$(git rev-parse "origin/$BRANCH")
  fi
  echo "$tip"
}

case "$1" in
open)
  DAY="$2"
  tip=$(fetch_tip)
  newest=""
  [ -z "$tip" ] || newest=$(git ls-tree --name-only "$tip" | sort | tail -1)
  if [ -n "$newest" ] && [[ ! "$newest" < "$DAY" ]]; then
    git worktree add -q -B "$BRANCH" "$DIR" "$tip"
    start=$tip
  else
    git worktree add -q --detach "$DIR"
    git -C "$DIR" checkout -q --orphan "$BRANCH"
    git -C "$DIR" rm -rqf --ignore-unmatch .
    start=$(git hash-object -t tree /dev/null)  # empty
  fi
  echo "$tip" > "$STATE/cards-seen"     # where the branch was when this run last looked
  echo "$start" > "$STATE/cards-start"  # what this run's own changes are counted from
  mkdir -p "$DIR/$DAY"
  ;;
save)
  bot=(-c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com")
  git -C "$DIR" add -A
  git -C "$DIR" "${bot[@]}" commit -q --allow-empty -m "$2"
  mine=$(git -C "$DIR" rev-parse HEAD)
  seen=$(cat "$STATE/cards-seen")
  start=$(cat "$STATE/cards-start")
  for try in $(seq "$SAVE_TRIES"); do
    [ "$try" = 1 ] || sleep $((RANDOM % 4 + 2))
    tip=$(fetch_tip) || continue
    new=$mine
    if [ "$tip" != "$seen" ] && [ -n "$tip" ]; then
      # Another run saved in the meantime: this run's own files on top of theirs
      git -C "$DIR" read-tree "$tip"
      git -C "$DIR" diff-tree -r --no-renames "$start" "$mine" |
        while IFS=$' \t' read -r _ mode _ blob change path; do
          if [ "$change" = D ]; then
            git -C "$DIR" update-index --force-remove "$path"
          else
            git -C "$DIR" update-index --add --cacheinfo "$mode,$blob,$path"
          fi
        done
      new=$(git -C "$DIR" "${bot[@]}" commit-tree -p "$tip" -m "$2" "$(git -C "$DIR" write-tree)")
    fi
    # Refused if someone saved after the look just above; then it goes round again
    if git push -q --force-with-lease="refs/heads/$BRANCH:$tip" origin "$new:refs/heads/$BRANCH" 2>/dev/null; then
      git -C "$DIR" reset -q --hard "$new"
      echo "$new" > "$STATE/cards-seen"
      echo "$new" > "$STATE/cards-start"
      echo "$new"
      exit 0
    fi
  done
  echo "Couldn't save to the $BRANCH branch after $SAVE_TRIES tries" >&2
  exit 1
  ;;
*)
  echo "Usage: $0 open <day> | save <message>"; exit 2
  ;;
esac
