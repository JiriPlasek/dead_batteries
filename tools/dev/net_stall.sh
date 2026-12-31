#!/bin/sh
# Does a table survive a computer that freezes for a while?
#   tools/dev/net_stall.sh [seconds]
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata .cache/net; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
P=$((27700 + $$ % 90))
D="$(cygpath -m "$PWD/tools/dev/net_stall.gd")"
one() { .cache/bin/hidden_run.exe -t 150 "$(cygpath -w "$G")" --headless --max-fps 60 --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --port=$P --secs=${S} "$@" 2>&1 | grep "^host\|^guest\|^client\|SCRIPT ERROR"; }
S=${1:-9}
one --role=host > .cache/net/stall_host.log &
one --role=client > .cache/net/stall_guest.log &
wait
cat .cache/net/stall_host.log .cache/net/stall_guest.log
