#!/bin/sh
# Writes the lists of files that game/core/early.gd lets the other processor cores fetch, largest first:
#   game/core/first_load.json   everything between the double click and the menu
#   game/core/load_<map>.json   what an act needs on top of that when it follows another one
# Run it when many assets have come or gone. Starts the real game twice, on the hidden desktop.
cd "$(dirname "$0")/../.."
P=.cache/venv/Scripts/python.exe
if [ "$1" != "acts" ]; then
	GODOT_ARGS="--verbose" tools/dev/run.sh -t 180 -r 1600x900 tools/dev/start.gd --full --one-by-one > .cache/first_load.log 2>&1
	$P tools/dev/first_load.py .cache/first_load.log game/core/first_load.json
fi
GODOT_ARGS="--verbose" tools/dev/run.sh -t 240 -r 1600x900 tools/dev/act_load.gd --full --one-by-one > .cache/act_load.log 2>&1
$P tools/dev/first_load.py .cache/act_load.log "game/core/load_%s.json" acts
