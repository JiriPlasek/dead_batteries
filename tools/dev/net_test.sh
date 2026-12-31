#!/bin/sh
# A networked game between several copies on this machine, without windows.
#   tools/dev/net_test.sh <humans> <bots> <secs> [extra options for everybody]
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
H=$1; B=$2; S=$3; shift 3
P=$((27200 + $$ % 500))
D="$(cygpath -m "$PWD/tools/dev/netplay.gd")"
mkdir -p .cache/net
one() { .cache/bin/hidden_run.exe -t $((S + 60)) "$(cygpath -w "$G")" --headless --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --port=$P "$@" 2>&1 | grep -v "^Godot Engine\|^$"; }
one --role=host --name=Host --humans=$H --bots=$B --secs=$S "$@" > .cache/net/host.log &
i=1
while [ $i -lt $H ]; do one --role=client --name=C$i --secs=$S "$@" > .cache/net/c$i.log & i=$((i + 1)); done
wait
for f in .cache/net/host.log $(i=1; while [ $i -lt $H ]; do echo .cache/net/c$i.log; i=$((i + 1)); done); do echo "== $f"; head -${LINES_MAX:-60} $f; done
