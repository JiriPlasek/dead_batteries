#!/bin/sh
# The Landlord between two computers: two real copies of the game on this machine, without windows or sound.
#   tools/dev/net_rent.sh [whole|late]      whole: the guest is there from the beginning. late: it sits down in the middle of everything.
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
W=${1:-whole}
P=$((27700 + $$ % 90))
D="$(cygpath -m "$PWD/tools/dev/net_rent.gd")"
mkdir -p .cache/rent; rm -f .cache/rent/cue.txt
one() { .cache/bin/hidden_run.exe -t 400 "$(cygpath -w "$G")" --headless --max-fps 60 --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --by-hand --port=$P --part=$W --cue="$(cygpath -m "$PWD/.cache/rent/cue.txt")" "$@" 2>&1 | grep --line-buffered -v "^Godot Engine\|^$"; }
one --role=host > .cache/rent/$W.host.log &
one --role=guest > .cache/rent/$W.guest.log &
wait
python -X utf8 tools/dev/net_rent.py .cache/rent/$W.host.log .cache/rent/$W.guest.log $W
