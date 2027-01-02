#!/bin/sh
# All of rent.gd, in three pieces: in one go it takes longer than a run may take.
#   [AT_ONCE=2] sh tools/dev/rent.sh [--seed=5] [--log]       Logs: .cache/rent/part_<n>.txt
## GUARDS enemies/landlord enemies/top_ enemies/mower enemies/gas_bill.gd enemies/inspection.gd enemies/rim.gd enemies/boss.gd vfx/shade.gd vfx/carpet.gd ::
cd "$(dirname "$0")/../.."
mkdir -p .cache/rent
rm -f .cache/rent/part_*.txt
MORE="$*"; export MORE
printf '%s\n' 1:stand,way,lure,out,loose,duck 2:gas,look,bots,several,green 3:twice,dizzy,sheds,down,reach,end | xargs -P "${AT_ONCE:-2}" -I{} sh -c '
	n=${1%%:*}
	GODOT_ARGS="--headless --fixed-fps 120" DEV_DATA="$PWD/.cache/devdata_rent$n" tools/dev/run.sh -t 595 tools/dev/rent.gd --only=${1#*:} $MORE > .cache/rent/part_$n.txt 2>&1
' _ {}
for n in 1 2 3; do
	grep -v "^WARNING\|^ERROR: [12] r\|^ERROR: 1 RID\|^   at:" .cache/rent/part_$n.txt
	grep -q "^RENT " .cache/rent/part_$n.txt || echo "   BAD part $n has not got to its end"
done
