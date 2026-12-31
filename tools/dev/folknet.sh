#!/bin/sh
# Act three with other people at the table: a host, a guest and one who comes in the middle, all on this machine, without a picture.
#   tools/dev/folknet.sh [--who=spider,squad,teeth,fly,rat,roach,late]
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
P=$((27700 + $$ % 90))
D="$(cygpath -m "$PWD/tools/dev/folknet.gd")"
L=.cache/folknet; rm -rf $L; mkdir -p $L
F="$(cygpath -m "$PWD/$L/come")"
one() { r=$1; shift; .cache/bin/hidden_run.exe -t 420 "$(cygpath -w "$G")" --headless --max-fps 60 --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --by-hand --role=$r --port=$P --flag="$F" "$@" 2>&1 | grep -v "^Godot Engine\|^$" > $L/$r.log; }
one host "$@" &
one guest "$@" &
case "$*" in *--who=*late*) one late "$@" & ;; *--who=*) ;; *) one late "$@" & ;; esac
wait
grep -hE "^GOOD|^BAD|FOLKNET|FAILED|ENDED" $L/*.log
for f in $L/*.log; do
	grep -v "leaked\|still in use\|at: cleanup\|at: clear\|user://vulkan" $f | grep -A4 "ERROR\|WARNING" | head -${ERRORS:-12}
done
