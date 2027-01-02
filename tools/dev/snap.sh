#!/bin/sh
# Takes a copy of the scripts as they are now, so that a long test can run while work goes on. Prints where it is:
#   S=$(tools/dev/snap.sh a); $S/tools/dev/run.sh -t 600 tools/dev/flow.gd --full
# The big folders are not copied, only linked: game/assets and game/.godot are the real ones. So never delete such a
# copy with rm -rf; take the links away first (cmd /c rmdir <link>).
cd "$(dirname "$0")/../.."
S="$PWD/.cache/snap/${1:-a}"
mkdir -p "$S/game" "$S/tools" "$S/.cache" "$S/shots/dev"
for d in game/*; do
	case "$d" in game/assets) ;; *) cp -r "$d" "$S/game/";; esac
done
cp -r tools/dev "$S/tools/"
link() { [ -e "$S/$1" ] || cmd //c mklink //J "$(cygpath -w "$S/$1")" "$(cygpath -w "$PWD/$1")" > /dev/null; }
link game/assets
link game/.godot
link .cache/bin
cygpath -m "$PWD" > "$S/.cache/main_folder.txt"
echo "$S"
