#!/bin/sh
cd "$(dirname "$0")/../.."
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
timeout 180 "$G" --headless --path game -- --dev-script="$(cygpath -m "$PWD/tools/dev/tree.gd")" --file="$1" 2>&1 | grep -v "^Godot Engine\|^$\|^main up"
