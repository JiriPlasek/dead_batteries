#!/bin/sh
# Does the finished game find everything the project finds? What the scripts look up by name can be missing from the download without
# any error: 0.3.0 went out without two of its enemies.   tools/release/compare.sh builds/<version>
# Prints every difference and leaves with 1 when there is one.
cd "$(dirname "$0")/../.."
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
B="$1"
D="$PWD/.cache/inside"; rm -rf "$D"; mkdir -p "$D/data" .cache/dbg
export APPDATA="$(cygpath -w "$D/data")"
grep -rhoE "\"res://[A-Za-z0-9_./%-]+\"" game --include=*.gd --include=*.gdshader | tr -d '"' | grep -vx "res://project.binary" | sort -u > "$D/paths.txt"
cp -u .cache/templates/windows_debug_x86_64.exe .cache/dbg/DeadBatteries.exe
ln -f "$B/DeadBatteries.pck" .cache/dbg/DeadBatteries.pck
rm -f .cache/dbg/*-update.pck; for u in "$B"/*-update.pck; do [ ! -f "$u" ] || ln -f "$u" .cache/dbg/; done
A="--dev-script=$(cygpath -m "$PWD/tools/dev/inside.gd") --paths=$(cygpath -m "$D/paths.txt")"
.cache/bin/hidden_run.exe -t 200 "$(cygpath -w "$G")" --headless --path "$(cygpath -m "$PWD/game")" -- $A --out="$(cygpath -m "$D/project.txt")" > "$D/project.log" 2>&1
.cache/bin/hidden_run.exe -t 200 "$(cygpath -w "$PWD/.cache/dbg/DeadBatteries.exe")" --headless -- $A --out="$(cygpath -m "$D/package.txt")" > "$D/package.log" 2>&1
[ -s "$D/project.txt" ] && [ -s "$D/package.txt" ] || { echo "COMPARE FAILED: no list, see $D/*.log"; exit 1; }
# What belongs to later acts is left out on purpose (tools/release/leave_out.txt); an enemy that is in the content of a later act too.
if diff "$D/project.txt" "$D/package.txt" > "$D/diff.txt"; then
	echo "COMPARE the finished game finds everything ($(wc -l < "$D/project.txt") things)"
else
	echo "COMPARE these differ (< project, > finished game):"
	grep "^[<>]" "$D/diff.txt"
	exit 1
fi
