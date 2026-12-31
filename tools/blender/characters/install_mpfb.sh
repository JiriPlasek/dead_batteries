#!/usr/bin/env bash
# Installs MPFB into the private Blender folder under .cache/blender_user.
set -e
ROOT="$(cd "$(dirname "$0")/../../.." && pwd -W)"
export BLENDER_USER_RESOURCES="$ROOT/.cache/blender_user"
mkdir -p "$BLENDER_USER_RESOURCES"
"$ROOT/.cache/bin/hidden_run.exe" -t 600 "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --command extension install-file -r user_default -e "$ROOT/.cache/dl/mpfb/mpfb.zip"
