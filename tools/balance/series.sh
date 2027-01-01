#!/bin/sh
# Lets the computer play whole acts, many at a time, and writes down what every wave has cost:
#   S=$(tools/dev/snap.sh a)            first, so that work can go on while it runs
#   tools/balance/series.sh <snapshot> <tag> <at once> "<act:people:seed> ..." [--level=easy|worse] [more for act.gd]
#   tools/balance/series.sh a monday 9 "0:1:1 0:4:1 1:4:1"
# Act two begins with the money act one has paid by then. Logs: .cache/bal_<tag>_a<act>_p<people>_s<seed>.log, and how to read
# them is in read.py. Nothing is shown. Nine at once are enough for eight cores; with twenty everything takes twice as long.
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
SNAP=$1; TAG=$2; N=$3; LIST=$4; shift 4
cd "$ROOT/.cache/snap/$SNAP" || exit 1
export SLOW=1          # Four at once in all copies together, and only with the processor time nobody else wants.
export TAG ROOT
printf '%s\n' $LIST | xargs -P "$N" -I{} sh -c '
	x=$1; shift
	a=$(echo $x | cut -d: -f1); p=$(echo $x | cut -d: -f2); s=$(echo $x | cut -d: -f3)
	m=""
	[ $a = 1 ] && m="--money=$(echo 2400 2600 2900 3200 3300 3400 3450 3500 | cut -d" " -f$p)"
	GODOT_ARGS="--headless --fixed-fps 120" DEV_DATA="$ROOT/.cache/devdata_${TAG}$a$p$s" tools/dev/run.sh -t 3000 tools/dev/act.gd --people=$p --seed=$s --act=$a $m --endless --rules=foe_dmg:50,dmg:150,wall:50 "$@" > "$ROOT/.cache/bal_${TAG}_a${a}_p${p}_s${s}.log" 2>&1
' _ {} "$@"
echo all done
