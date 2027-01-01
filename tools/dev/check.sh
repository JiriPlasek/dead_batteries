#!/bin/sh
# Does everything compile, the game and the tests in tools/dev? Has to say "0 bad". Not needed before a test: that one
# compiles the game as well and says what is wrong. It is for before a commit.
#   tools/dev/check.sh          finds out by itself whether a new class or a new file has to be made known to the engine first,
#                               and is done at once if nothing has changed since it last said "0 bad"
#   tools/dev/check.sh quick    in no case makes anything known first
#   tools/dev/check.sh full     in any case, and checks even if nothing has changed
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
MARK=.cache/checked
code() { find game -path game/assets -prune -o -path game/.godot -prune -o "$@" -print; }
if [ -f $MARK ] && [ "$1" != "full" ] && [ -z "$(code -newer $MARK; find tools/dev -newer $MARK; find game/assets -type d -newer $MARK)" ]; then
	echo "nothing has changed since $(date -r $MARK +%H:%M), when it was 0 bad"; exit 0
fi
: > .cache/checking
known() {          # The classes the engine knows and where, against those that are there.
	awk -F'"' '/^"class":/ {c=$4} /^"path":/ {print c, $4}' game/.godot/global_script_class_cache.cfg 2>/dev/null | sort > .cache/classes_known.txt
	code -name '*.gd' | xargs grep -H '^class_name ' | sed 's#^game/\([^:]*\):class_name *\([A-Za-z0-9_]*\).*#\2 res://\1#' | sort > .cache/classes_there.txt
	cmp -s .cache/classes_known.txt .cache/classes_there.txt
}
new_files() { [ -n "$(find game/assets -name '*.import' -prune -o -type f \( -name '*.glb' -o -name '*.png' -o -name '*.jpg' -o -name '*.ogg' -o -name '*.wav' -o -name '*.ttf' \) -newer .cache/classes_known.txt -print | head -1)" ]; }
if [ "$1" != "quick" ]; then
	N=0; [ -f .cache/classes_known.txt ] && new_files && N=1
	if [ "$1" = "full" ] || [ $N = 1 ] || ! known; then
		echo "making new classes and files known first"
		.cache/bin/hidden_run.exe -t 900 "$(cygpath -w "$G")" --headless --path game --import >/dev/null 2>&1; known
	fi
fi
.cache/bin/hidden_run.exe -t 180 "$(cygpath -w "$G")" --headless --path "$(cygpath -m "$PWD/game")" -- --dev-script="$(cygpath -m "$PWD/tools/dev/check.gd")" --tests="$(cygpath -m "$PWD/tools/dev")" 2>&1 | grep -v "^Godot Engine\|^$\|^main up\|backtrace\|\[[0-9]\] _" | tee .cache/checking_said.txt
grep -q '[, ]0 bad' .cache/checking_said.txt && mv .cache/checking $MARK || rm -f $MARK
