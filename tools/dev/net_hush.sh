#!/bin/sh
# Does anybody lose their chair because every computer is slow? What for and how: net_hush.gd.
#   HOST_SLOW=0: only the guest's computer is slow.
#   LAG=0.05 CLIMB=0.06: the line gets worse by so many seconds every second.
#   FIGHT=10: a lot to say before it begins.
#   [LAG=0.1] tools/dev/net_hush.sh [lobby|change] [seconds a picture takes] [for how long] [--quits]
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata .cache/net; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
P=$((27300 + $$ % 90)); L=$P; RELAY=""
D="$(cygpath -m "$PWD/tools/dev/net_hush.gd")"
WHAT=${1:-lobby}; SLOW=${2:-0.35}; SECS=${3:-40}
if [ -n "$LAG" ]; then
	L=$((P + 100))
	.cache/venv/Scripts/python.exe tools/dev/slow_line.py $L $P "$LAG" 200 ${CLIMB:-0} > .cache/net/hush_line.txt 2>&1 & RELAY=$!
	sleep 1
fi
one() { .cache/bin/hidden_run.exe -t 180 "$(cygpath -w "$G")" --headless --max-fps 60 --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --by-hand --fight=${FIGHT:-0} --what=$WHAT --secs=$SECS "$@" 2>&1 | grep --line-buffered "^host\|^guest\|SCRIPT ERROR\|Parse Error\|BAD"; }
one --role=host --name=host --port=$P --slow=${HOST_SLOW:-$SLOW} $4 > .cache/net/hush_host.log & A=$!
one --role=client --name=guest --port=$L --slow=$SLOW $4 > .cache/net/hush_guest.log & B=$!
wait $A $B
[ -n "$RELAY" ] && kill $RELAY 2>/dev/null
cat .cache/net/hush_host.log .cache/net/hush_guest.log
