#!/bin/sh
# A full table: by default eight people. One sits down late, one leaves early. Then the host goes home.
#   tools/dev/net_party.sh [secs] [wave] [people] [bots]
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
S=${1:-45}; W=${2:-2}; N=${3:-8}; B=${4:-0}
P=$((27700 + $$ % 200))
D="$(cygpath -m "$PWD/tools/dev/netplay.gd")"
rm -rf .cache/net; mkdir -p .cache/net
one() { .cache/bin/hidden_run.exe -t $((S + 90)) "$(cygpath -w "$G")" --headless --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --port=$P "$@" 2>&1 | grep -v "^Godot Engine\|^$"; }
one --role=host --name=Host --humans=$((N - 1)) --bots=$B --secs=$S --wave=$W > .cache/net/host.log &
i=1
while [ $i -le $((N - 3)) ]; do one --role=client --name=C$i --secs=$((S + 20)) > .cache/net/c$i.log & i=$((i + 1)); done
one --role=client --name=Quitter --quit=$((S / 2)) --secs=$S > .cache/net/quitter.log &
one --role=client --name=Late --late=${LATE:-22} --secs=$((S + 20)) > .cache/net/late.log &
wait
python3 tools/dev/net_compare.py .cache/net/*.log
