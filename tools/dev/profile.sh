#!/bin/sh
# Runs a dev script like run.sh does and says which functions took the time. See profile.py.
cd "$(dirname "$0")/../.."
.cache/venv/Scripts/python.exe tools/dev/profile.py 6127 & P=$!
sleep 1
GODOT_ARGS="--remote-debug tcp://127.0.0.1:6127" tools/dev/run.sh "$@" > .cache/profile_run.log 2>&1
wait $P
