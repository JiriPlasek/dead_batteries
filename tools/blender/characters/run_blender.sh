#!/usr/bin/env bash
# Runs a script in a private, windowless Blender: own settings folder (the
# user's Blender is never touched), below-normal priority, on a hidden desktop:
# if it crashes, that goes to the log and no error box appears on the screen.
# Usage: [BLENDER_TIME=seconds] bash run_blender.sh script.py [script args...]
HERE="$(cd "$(dirname "$0")/../../.." && pwd)"
ROOT="$(cd "$HERE" && pwd -W)"
export BLENDER_USER_RESOURCES="$ROOT/.cache/blender_user"
export PYTHONDONTWRITEBYTECODE=1
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
S="$1"; shift
exec nice -n 10 "$HERE/.cache/bin/hidden_run.exe" -t "${BLENDER_TIME:-3600}" "$(cygpath -w "$BLENDER")" -b --factory-startup --python-exit-code 1 -P "$S" -- "$@"
