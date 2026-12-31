#!/bin/sh
# Imports new and changed assets, then applies our per-name import settings and imports again when needed.
cd "$(dirname "$0")/../.."
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
run() { .cache/bin/hidden_run.exe -t 1500 "$(cygpath -w "$G")" --headless --path game --import 2>&1 | grep -iE "error|warning|CRASHED" | grep -v "Blender\|FBX" | head -40; }
run
n=$(python3 tools/dev/fix_imports.py game | tr -d '\r')
echo "import settings changed on $n files"
[ "$n" != "0" ] && run
exit 0
