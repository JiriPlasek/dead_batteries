#!/bin/sh
# Like run.sh, but plays a finished build instead of the project: finds files the export forgot.
#   tools/dev/run_pack.sh [-t seconds] [-r WxH] builds/<version> script.gd [--option=value ...]
# The debug engine is needed for the test script; it takes the package that carries its own name.
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata .cache/dbg; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"
T=180; R=1600x900
while :; do case "$1" in -t) T=$2; shift 2;; -r) R=$2; shift 2;; *) break;; esac; done
B="$1"; S="$2"; shift 2
cp -u .cache/templates/windows_debug_x86_64.exe .cache/dbg/DeadBatteries.exe
ln -f "$B/DeadBatteries.pck" .cache/dbg/DeadBatteries.pck
rm -f .cache/dbg/*-update.pck; for u in "$B"/*-update.pck; do [ ! -f "$u" ] || ln -f "$u" .cache/dbg/; done
.cache/bin/hidden_run.exe -t "$T" "$(cygpath -w "$PWD/.cache/dbg/DeadBatteries.exe")" --audio-driver Dummy --resolution "$R" -- --dev-script="$(cygpath -m "$PWD/$S")" "$@" 2>&1 | grep -v "^Godot Engine\|^$\|^main up\|^Vulkan\|^SHOT"
