#!/usr/bin/env bash
# Runs a script in a private, windowless Blender: own settings folder (the
# user's Blender is never touched), below-normal priority.
# Usage: bash run_blender.sh script.py [script args...]
ROOT="$(cd "$(dirname "$0")/../../.." && pwd -W)"
export BLENDER_USER_RESOURCES="$ROOT/.cache/blender_user"
export PYTHONDONTWRITEBYTECODE=1
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
S="$1"; shift
exec nice -n 10 "$BLENDER" -b --factory-startup --python-exit-code 1 -P "$S" -- "$@"
