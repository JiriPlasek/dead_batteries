#!/bin/sh
# Only the boss of an act, with the money and the crates people have by then, blow by blow. Takes a tenth of the time:
#   tools/balance/bosses.sh <snapshot> <at once> "<act:people:seed> ..." [more for act.gd]
# Logs: .cache/boss_<snapshot>_a<act>_p<people>_s<seed>.log
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
S=$1; N=$2; LIST=$3; shift 3
cd "$ROOT/.cache/snap/$S" || exit 1
export SLOW=1
export S ROOT
printf '%s\n' $LIST | xargs -P "$N" -I{} sh -c '
	x=$1; shift
	a=$(echo $x | cut -d: -f1); p=$(echo $x | cut -d: -f2); s=$(echo $x | cut -d: -f3)
	m=$(echo 1960 2120 2770 2740 3000 3280 3250 3190 | cut -d" " -f$p)
	[ $a = 1 ] && m=$(echo 5140 6120 6400 6500 7200 8000 7800 7550 | cut -d" " -f$p)
	GODOT_ARGS="--headless --fixed-fps 120" DEV_DATA="$ROOT/.cache/devdata_bo$S$a$p$s" tools/dev/run.sh -t 2000 tools/dev/act.gd --people=$p --seed=$s --act=$a --from=boss --money=$m --census --endless --rules=foe_dmg:50,dmg:150,wall:50 "$@" > "$ROOT/.cache/boss_${S}_a${a}_p${p}_s${s}.log" 2>&1
' _ {} "$@"
echo all done
