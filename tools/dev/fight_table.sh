#!/bin/sh
# The whole fist fight in numbers: who beats whom, how long it takes, how often somebody is hit again and again without a
# chance to do anything. tools/dev/fight_table.sh [fights each, 100]
# Two at a time, a few minutes altogether. Everything goes to .cache/fight_table/, the rows to the screen.
cd "$(dirname "$0")/../.."
N="${1:-100}"; O=.cache/fight_table; mkdir -p "$O"
export GODOT_ARGS="--headless --fixed-fps 120"
go() { F="$O/$1.txt"; shift; sh tools/dev/run.sh -t 580 tools/dev/fight.gd --by-hand --runs="$N" "$@" > "$F" 2>&1; }
( go spam_person --n=2 --left=spam --right=person; go spam_beginner --n=2 --left=spam --right=beginner; go spam_spam --n=2 --left=spam --right=spam
  go hold_person --n=2 --left=hold --right=person; go bots_2 --n=2 --even; go alone --alone ) &
( go person_person --n=2 --left=person --right=person; go bots_4 --n=4; go person_dale --alone --left=person ; go bots_8 --n=8 ) &
wait
for f in spam_person hold_person spam_beginner spam_spam person_person bots_2 bots_4 bots_8 alone person_dale; do
	printf "%-14s " "$f"; grep -h "ROW" "$O/$f.txt" | sed 's/^ *ROW //' || echo "(nothing, see $O/$f.txt)"
done
