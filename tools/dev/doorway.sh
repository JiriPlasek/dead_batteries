#!/bin/sh
# Internet play between two copies on this computer. The friend only gets the code.
#   tools/dev/doorway.sh [secs]
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
S=${1:-25}
D="$(cygpath -m "$PWD/tools/dev/doorway.gd")"
F="$(cygpath -m "$PWD/.cache/doorway_code.txt")"
rm -f .cache/doorway_code.txt
one() { .cache/bin/hidden_run.exe -t $((S + 40)) "$(cygpath -w "$G")" --headless --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --file="$F" --internet "$@" 2>&1 | grep -v "^Godot Engine\|^$\|^ground\|^main up"; }
one --do=host --secs=$S --port=27333 &
one --do=join &
wait
rm -f .cache/doorway_code.txt
