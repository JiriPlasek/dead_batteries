#!/bin/sh
# The whole way round with several real copies of the game on this machine: wave, shop, boss, prizes, next round, lobby,
# and another evening with other cars.
# One more person sits down in the middle of the boss fight. With "leaver", somebody goes home in the middle of a fist
# fight and somebody else walks in on it.
# With "back", the one who goes was only cut off and comes back for their things.
# With "change" and "change_back" the same happens while the table changes from one act into the next.
# With "freeze" somebody's machine hangs right then, longer than the others wait.
# In every round the host has changed the rules of the house, and the first guest drives off the table once.
# The host plays the worst setting (LEVEL=norm before it for another), and the first guest has won on the hard one before.
#   tools/dev/net_tour.sh [people] [bots] [leaver|back|change|change_back|freeze]
# With LAG=0.1 before it, everything the guests hear and say takes that many seconds each way (slow_line.py).
# GUARDS net/ run/run.gd run/shop.gd run/spoils.gd room/scene_change.gd :: 3 1 change_back
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
N=${1:-3}; B=${2:-1}
P=$((27900 + $$ % 90))
D="$(cygpath -m "$PWD/tools/dev/net_tour.gd")"
rm -rf .cache/tour; mkdir -p .cache/tour
FLAG="$(cygpath -m "$PWD/.cache/tour")/boss.flag"
L=$P; RELAY=""
if [ -n "$LAG" ]; then
	L=$((P + 100))
	.cache/venv/Scripts/python.exe tools/dev/slow_line.py $L $P "$LAG" 430 > .cache/tour/line.txt 2>&1 & RELAY=$!
	sleep 1
fi
one() { .cache/bin/hidden_run.exe -t 420 "$(cygpath -w "$G")" --headless --max-fps 60 --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --by-hand --port=$P "$@" 2>&1 | grep -v "^Godot Engine\|^$"; }
one --role=host --name=host --humans=$N --bots=$B --rules=${RULES:-foe_hp:125,hp:150,dmg:125} --level=${LEVEL:-worse} --flag="$FLAG" > .cache/tour/host.log & ALL=$!
P=$L          # The guests take the slow line, if there is one.
i=1
when=fight; case "$3" in change*) when=change;; freeze) when=boss;; esac
while [ $i -lt $N ]; do
	more=""; [ -n "$3" ] && [ $i = 1 ] && more="--leaves=$when"
	[ "$3" = freeze ] && more="" && [ $i = 1 ] && more="--freeze=${FREEZE:-17}"
	case "$3" in *back) [ $i = 1 ] && more="$more --returns=${BACK_AFTER:-12}";; esac
	[ $i = 1 ] && more="$more --falls"
	one --role=client --name=c$i --car=$(echo widowmaker fat_tony mr_drippy last_ride low_life | cut -d' ' -f$i) $more > .cache/tour/c$i.log & ALL="$ALL $!"
	i=$((i + 1))
done
one --role=client --name=late --car=mr_drippy --late="$FLAG" --at=$([ -n "$3" ] && echo $when || echo boss) > .cache/tour/late.log & ALL="$ALL $!"
wait $ALL
[ -n "$RELAY" ] && kill $RELAY 2>/dev/null
python3 tools/dev/net_tour.py .cache/tour/*.log
