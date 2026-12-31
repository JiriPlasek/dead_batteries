#!/bin/sh
# Collects the shaders the game needs, for the export to take along (game/addons/ship): starts with an empty shader cache,
# goes through the whole start and then does everything there is once: every gun, enemy, boss move, the shop, the fight,
# the change of the table (tools/dev/firsts.gd), and plays an ordinary round with all its menus (flow.gd).
# What is missing here costs a player two to ten seconds in the middle of a game, once.
#   tools/release/warm.sh           everything, half an hour
#   tools/release/warm.sh --quick   only the start
#   tools/release/warm.sh --more    everything, on top of what is there already
cd "$(dirname "$0")/../.."
[ "$1" = "--more" ] || rm -rf .cache/warm
mkdir -p .cache/warm
export DEV_DATA="$PWD/.cache/warm"
n() { find .cache/warm -name "*.cache" -path "*shader_cache*" 2>/dev/null | wc -l; }
tools/dev/run.sh -t 150 -r 1920x1080 tools/dev/start.gd --full | grep "the menu is there\|ERROR" | grep -v "leaked\|still in use"
echo "after the start: $(n)"
if [ "$1" != "--quick" ]; then
	tools/dev/run.sh -t 2400 -r 1920x1080 tools/dev/firsts.gd --full > .cache/warm_firsts.log 2>&1
	grep "^FIRSTS\|SCRIPT ERROR" .cache/warm_firsts.log || echo "firsts.gd DID NOT GET TO THE END, see .cache/warm_firsts.log"
	echo "after everything once: $(n)"
	tools/dev/run.sh -t 1500 -r 1920x1080 tools/dev/flow.gd --full > .cache/warm_flow.log 2>&1
	echo "after an ordinary round: $(n)"
fi
echo "$(n) shaders, $(du -sm ".cache/warm/Dead Batteries/shader_cache" | cut -f1) MB"
