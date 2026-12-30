#!/bin/sh
cd "$(dirname "$0")/../.."
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
timeout 600 "$G" --headless --path game -- --dev-script="$(cygpath -m "$PWD/tools/dev/bake.gd")" "$@" 2>&1 | grep -v "^Godot Engine\|^$"
