#!/bin/sh
# Prints the nodes of a scene or model.   tools/dev/tree.sh res://assets/...
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
.cache/bin/hidden_run.exe -t 180 "$(cygpath -w "$G")" --headless --path "$(cygpath -m "$PWD/game")" -- --dev-script="$(cygpath -m "$PWD/tools/dev/tree.gd")" --file="$1" 2>&1 | grep -v "^Godot Engine\|^$\|^main up"
