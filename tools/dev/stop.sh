#!/bin/sh
# Everybody stops: every running test in every copy of the repository ends within four seconds, and none can be started.
#   sh tools/dev/stop.sh         stop
#   sh tools/dev/stop.sh go      go on
# A queue that somebody has left behind runs empty by itself this way. The coordinator uses it, nobody else.
cd "$(dirname "$0")/../.."
MAIN="$(cat .cache/main_folder.txt 2>/dev/null || pwd)"
case "$1" in
	go) rm -f "$MAIN/.cache/stop"; echo "STOP is off";;
	*) date > "$MAIN/.cache/stop"; echo "STOP is on";;
esac
