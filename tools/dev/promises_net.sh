#!/bin/sh
# Three real copies of the game on this machine: does a friend at another computer get what Mr Drippy and the sprinkler promise?
#   tools/dev/promises_net.sh
# GUARDS net/net.gd car/habits.gd arena/cars.gd ::
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
P=$((27600 + $$ % 90))
D="$(cygpath -m "$PWD/tools/dev/promises_net.gd")"
rm -rf .cache/promises; mkdir -p .cache/promises
one() { .cache/bin/hidden_run.exe -t 240 "$(cygpath -w "$G")" --headless --max-fps 60 --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --by-hand --port=$P "$@" 2>&1 | grep -v "^Godot Engine\|^$"; }
one --role=host --name=host > .cache/promises/host.log &
one --role=client --name=van > .cache/promises/van.log &
one --role=client --name=friend > .cache/promises/friend.log &
wait
grep -hE "ok  |BAD|PROMISES|FAILED|ENDED|SCRIPT" .cache/promises/*.log
grep -c "all good" .cache/promises/*.log
