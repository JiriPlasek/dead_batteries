#!/bin/sh
# The whole way round with several real copies of the game on this machine: wave, shop, boss, prizes, next round, lobby,
# and another evening with other cars.
# One more person sits down in the middle of the boss fight.
#   tools/dev/net_tour.sh [people] [bots]
cd "$(dirname "$0")/../.."
mkdir -p .cache/devdata; export APPDATA="$(cygpath -w "$PWD/.cache/devdata")"          # Never the real save folder.
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
N=${1:-3}; B=${2:-1}
P=$((27900 + $$ % 90))
D="$(cygpath -m "$PWD/tools/dev/net_tour.gd")"
rm -rf .cache/tour; mkdir -p .cache/tour
FLAG="$(cygpath -m "$PWD/.cache/tour")/boss.flag"
one() { timeout 420 "$G" --headless --max-fps 60 --path "$(cygpath -m "$PWD/game")" -- --dev-script="$D" --port=$P "$@" 2>&1 | grep -v "^Godot Engine\|^$"; }
one --role=host --name=host --humans=$N --bots=$B --flag="$FLAG" > .cache/tour/host.log &
i=1
while [ $i -lt $N ]; do one --role=client --name=c$i --car=$(echo widowmaker fat_tony mr_drippy last_ride low_life | cut -d' ' -f$i) > .cache/tour/c$i.log & i=$((i + 1)); done
one --role=client --name=late --car=mr_drippy --late="$FLAG" > .cache/tour/late.log &
wait
python3 tools/dev/net_tour.py .cache/tour/*.log
