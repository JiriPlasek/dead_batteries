#!/bin/sh
# Compile check of the whole project and of the tests in tools/dev. Usage: tools/dev/check.sh   (add "quick" when no class_name was added)
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
[ "$1" = "quick" ] || .cache/bin/hidden_run.exe -t 900 "$(cygpath -w "$G")" --headless --path game --import >/dev/null 2>&1
.cache/bin/hidden_run.exe -t 180 "$(cygpath -w "$G")" --headless --path "$(cygpath -m "$PWD/game")" -- --dev-script="$(cygpath -m "$PWD/tools/dev/check.gd")" --tests="$(cygpath -m "$PWD/tools/dev")" 2>&1 | grep -v "^Godot Engine\|^$\|^main up\|backtrace\|\[[0-9]\] _"
