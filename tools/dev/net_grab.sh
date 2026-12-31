#!/bin/sh
# Is a wave as hard for a guest as for the host? Three real copies of the game on this machine, everybody parks in the crowd.
#   tools/dev/net_grab.sh [act] [wave] [secs] [people]
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
A=${1:-0}; W=${2:-3}; S=${3:-40}; N=${4:-3}
P=$((27500 + $$ % 90))
D="$(cygpath -m "$PWD/tools/dev/net_grab.gd")"
rm -rf .cache/grab; mkdir -p .cache/grab
one() { .cache/bin/hidden_run.exe -t $((S + 120)) "$(cygpath -w "$G")" --headless --max-fps 60 --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --by-hand --port=$P --act=$A --wave=$W --secs=$S "$@" 2>&1 | grep -v "^Godot Engine\|^$"; }
one --role=host --name=host --humans=$N > .cache/grab/host.log &
i=1
while [ $i -lt $N ]; do one --role=client --name=c$i > .cache/grab/c$i.log & i=$((i + 1)); done
wait
grep -hE "GRAB|FLIP|HURT|shop|sums|done|FAILED|ENDED" .cache/grab/*.log
for f in .cache/grab/*.log; do echo "$f: $(grep -v "leaked\|still in use" $f | grep -c "ERROR") errors"; grep -A3 "ERROR" $f | grep -v "leaked\|still in use" | head -12; done
