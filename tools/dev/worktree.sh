#!/bin/sh
# A working copy of its own for somebody who builds one part of the game while others build theirs.
#   tools/dev/worktree.sh <name> [branch]   makes .cache/wt/<name> on a new branch <name>, or tells where it already is.
#                                           With a branch it begins with what is on that one, otherwise with what is here
# Scripts, shaders, scenes, maps, docs and tools are its own and are merged by git. The big folders are only linked and belong
# to everybody: game/assets, the imported files, the tools in .cache. So in there never delete anything by hand, never run
# git clean, git stash, git checkout -- . or git worktree remove: git would walk through the links into the real folders.
# What is new in game/assets is committed from the main folder. Taking one down: tools/dev/worktree.sh -d <name>
set -e
cd "$(dirname "$0")/../.."
cd "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"     # Called from a copy it still means the main folder.
MAIN="$PWD"
unlink_all() {
	for l in game/assets game/.godot/imported .cache/bin .cache/venv .cache/templates .cache/godot_docs .cache/py; do
		[ -e "$1/$l" ] && cmd //c rmdir "$(cygpath -w "$1/$l")" || true
	done
}
if [ "$1" = "-d" ]; then
	W=".cache/wt/$2"
	unlink_all "$W"
	for l in game/assets game/.godot/imported .cache/bin .cache/venv; do [ -e "$W/$l" ] && { echo "still linked: $l, not touching it"; exit 1; }; done
	git worktree remove --force "$W"
	exit 0
fi
W=".cache/wt/$1"
if [ ! -d "$W" ]; then
	mkdir -p .cache/wt
	git worktree add -q --no-checkout "$W" -b "$1" ${2:-HEAD}
	printf '/*\n!/game/assets/\n' | git -C "$W" sparse-checkout set --no-cone --stdin          # Not as arguments: Git Bash would turn them into paths.
	git -C "$W" config --worktree sparse.expectFilesOutsideOfPatterns true
	git -C "$W" checkout -q "$1"
	mkdir -p "$W/game/.godot/editor" "$W/.cache/devdata" "$W/shots/dev"
	cp game/.godot/*.cfg game/.godot/*.bin "$W/game/.godot/" 2>/dev/null || true
	cp -r game/.godot/editor/. "$W/game/.godot/editor/"
	for l in game/assets game/.godot/imported .cache/bin .cache/venv .cache/templates .cache/godot_docs .cache/py; do
		[ -e "$l" ] && cmd //c mklink //J "$(cygpath -w "$MAIN/$W/$l")" "$(cygpath -w "$MAIN/$l")" > /dev/null
	done
fi
cygpath -m "$MAIN" > "$W/.cache/main_folder.txt"
echo "$MAIN/$W"
