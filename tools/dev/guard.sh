#!/bin/sh
# The tests that a change needs, and no others. Every test that judges by itself says in a line of its own, near the top, which
# files of the game it watches over:   ## GUARDS car/habits.gd arena/cars.gd :: -t 300 [window] [--options for the script]
# One that has passed with exactly these files is not run again, in whatever copy of the repository that was.
#   tools/dev/guard.sh              says what would have to be run
#   tools/dev/guard.sh --run        compiles everything, then runs it (up to ten minutes and more: in the background)
#   tools/dev/guard.sh corner ends  only these   (--again: also if they have passed)
# It is for the end of a piece of work and for a merge, not for every small step. Logs: .cache/guard_logs
cd "$(dirname "$0")/../.."
case " $* " in *" --run "*) sh tools/dev/check.sh | grep -v 'resources still\|at: clear' | tail -4;; esac
PY=.cache/venv/Scripts/python.exe; [ -x $PY ] || PY=python
exec $PY -X utf8 tools/dev/guard.py "$@"
