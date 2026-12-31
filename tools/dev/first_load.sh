#!/bin/sh
# Writes game/core/first_load.json: every file the game fetches between the double click and the menu, largest first.
# Run it when many assets have come or gone. Starts the real game once, on the hidden desktop.
cd "$(dirname "$0")/../.."
GODOT_ARGS="--verbose" tools/dev/run.sh -t 180 -r 1600x900 tools/dev/start.gd --full --one-by-one > .cache/first_load.log 2>&1
.cache/venv/Scripts/python.exe tools/dev/first_load.py .cache/first_load.log game/core/first_load.json
