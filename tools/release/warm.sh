#!/bin/sh
# Collects the shaders the game needs, for the export to take along (game/addons/ship): starts with an empty shader cache,
# goes through the whole start and then, unless --quick, through a whole act.   tools/release/warm.sh [--quick]
cd "$(dirname "$0")/../.."
rm -rf .cache/warm; mkdir -p .cache/warm
export DEV_DATA="$PWD/.cache/warm"
tools/dev/run.sh -t 150 -r 1920x1080 tools/dev/start.gd --full | grep "the menu is there\|ERROR" | grep -v "leaked\|still in use"
[ "$1" = "--quick" ] || tools/dev/run.sh -t 1500 -r 1920x1080 tools/dev/flow.gd --full > .cache/warm_flow.log 2>&1
echo "$(find .cache/warm -name "*.cache" -path "*shader_cache*" | wc -l) shaders, $(du -sm ".cache/warm/Dead Batteries/shader_cache" | cut -f1) MB"
