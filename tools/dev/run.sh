#!/bin/sh
# Runs the game with a dev script on a hidden desktop, without sound.
#   tools/dev/run.sh [-t seconds] [-r WxH] script.gd [--option=value ...]
cd "$(dirname "$0")/../.."
D="${DEV_DATA:-$PWD/.cache/devdata}"; mkdir -p "$D"; export APPDATA="$(cygpath -w "$D")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
T=180; R=1600x900
while :; do case "$1" in -t) T=$2; shift 2;; -r) R=$2; shift 2;; *) break;; esac; done
S="$1"; shift
.cache/bin/hidden_run.exe -t "$T" "$(cygpath -w "$G")" --audio-driver Dummy --resolution "$R" $GODOT_ARGS --path "$(cygpath -m "$PWD/game")" -- --dev-script="$(cygpath -m "$PWD/$S")" "$@" 2>&1 | grep --line-buffered -v "^Godot Engine\|^$\|^main up\|^Vulkan\|^SHOT"
