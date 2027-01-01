#!/bin/sh
# Makes a fresh copy of the repository (one that Threadgarden or git made for somebody) ready to run the game and its tests.
#   sh tools/dev/adopt.sh [branch ...]   run it INSIDE that copy, once. Brings in what git does not carry (the imported files,
#                                        hidden_run.exe, Python, the export templates, the class reference) and merges the branches.
#   --audio                              also the takes and tables the sound tools need; big packs are read where they are
# Everything is copied and nothing is linked, so that the copy can be thrown away without harm. About 3 GB, one or two minutes.
set -e
cd "$(dirname "$0")/../.."
HERE="$PWD"
MAIN="${MAIN:-$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")}"
MAIN=$(cygpath -u "$MAIN")
[ -d "$MAIN/.cache/bin" ] || MAIN=/c/github/personal/dead_batteries
[ -d "$MAIN/.cache/bin" ] || { echo "ADOPT cannot find the main folder, say MAIN=<path>"; exit 1; }
[ "$HERE" != "$MAIN" ] || { echo "ADOPT this is the main folder, nothing to do"; exit 1; }
AUDIO=0; LIST=""
for a in "$@"; do case "$a" in --audio) AUDIO=1;; *) LIST="$LIST $a";; esac; done

copy() {                               # robocopy: 0 to 7 is fine
	[ -d "$MAIN/$1" ] || return 0
	mkdir -p "$1"; r=0
	MSYS_NO_PATHCONV=1 robocopy "$(cygpath -w "$MAIN/$1")" "$(cygpath -w "$HERE/$1")" /E /XJ /MT:8 /NFL /NDL /NJH /NJS /NP /R:1 /W:1 > /dev/null || r=$?
	[ $r -lt 8 ] || { echo "ADOPT could not copy $1 ($r)"; exit 1; }
}
for d in .cache/bin .cache/py .cache/godot_docs .cache/templates .cache/venv game/.godot/imported game/.godot/editor; do copy $d; done
cp "$MAIN"/game/.godot/*.cfg "$MAIN"/game/.godot/*.bin game/.godot/ 2>/dev/null || true
mkdir -p .cache/devdata .cache/work .cache/shots .cache/handoff shots/dev
cp "$MAIN/.cache/merge_notes.md" .cache/ 2>/dev/null || true
cp "$MAIN"/.cache/handoff/* .cache/handoff/ 2>/dev/null || true
cygpath -m "$MAIN" > .cache/main_folder.txt
if [ $AUDIO = 1 ]; then
	for d in .cache/audio_work/dustin_demos .cache/audio_work/voice .cache/audio_work/sheets; do copy $d; done
	cp "$MAIN"/.cache/audio_work/*.py "$MAIN"/.cache/audio_work/*.json .cache/audio_work/ 2>/dev/null || true
fi
for b in $LIST; do
	git rev-parse -q --verify "$b" > /dev/null || git fetch -q "$MAIN" "$b:$b"
	git merge --no-edit -q "$b" || { echo "ADOPT conflicts with $b, solve them and commit"; git diff --name-only --diff-filter=U; exit 2; }
	# The names of this branch's classes, so that the first check is as quick as the hundredth.
	cp "$MAIN/.cache/classes/$b/"* game/.godot/ 2>/dev/null || true
done
echo "ADOPT ready: $HERE, on $(git branch --show-current) at $(git log --oneline -1 | cut -c1-90)"
