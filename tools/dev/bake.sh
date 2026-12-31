#!/bin/sh
# Turns the characters in game/assets/characters/crowd/ into what the horde is drawn from. Nothing shows on the screen.
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
.cache/bin/hidden_run.exe -t 600 "$(cygpath -w "$G")" --headless --path "$(cygpath -m "$PWD/game")" -- --dev-script="$(cygpath -m "$PWD/tools/dev/bake.gd")" "$@" 2>&1 | grep -v "^Godot Engine\|^$"
