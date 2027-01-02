#!/bin/sh
# Does the board say the same at every table? Several real copies of the game play two waves, a boss, a fist fight and a
# lost third wave. One is cut off in the boss fight and comes back, one goes home for good, one more sits down in the
# middle. When all is over the best one is cut off once more, somebody new takes the empty chair, and then the best one is
# back. Everybody prints every sum they show and who has the cup; net_board.py compares them.
#   tools/dev/net_board.sh [people] [bots]
# GUARDS net/ run/board.gd run/run.gd :: 3 1
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
N=${1:-3}; B=${2:-1}
P=$((28100 + $$ % 90))
D="$(cygpath -m "$PWD/tools/dev/net_board.gd")"
O=.cache/board; rm -rf $O; mkdir -p $O
FLAG="$(cygpath -m "$PWD/$O")/flag"
one() { .cache/bin/hidden_run.exe -t 640 "$(cygpath -w "$G")" --headless --max-fps 60 --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --by-hand --port=$P --flag="$FLAG" "$@" 2>&1 | grep -v "^Godot Engine\|^$"; }
one --role=host --name=host --humans=$N --bots=$B --carry=c1 > $O/host.log &
i=1
while [ $i -lt $N ]; do
	more=""
	[ $i = 1 ] && more="--cut=boss,over"
	[ $i = 2 ] && more="--goes=wave4"
	sleep 1                                 # All in the same moment, and now and then one of them does not start.
	one --role=client --name=c$i --car=$(echo widowmaker fat_tony mr_drippy last_ride low_life repo | cut -d' ' -f$i) $more > $O/c$i.log &
	i=$((i + 1))
done
sleep 1
one --role=client --name=late --car=mr_drippy --late=wave3 > $O/late.log &
one --role=client --name=latest --car=repo --late=left > $O/latest.log &
wait
python3 tools/dev/net_board.py $O/*.log
