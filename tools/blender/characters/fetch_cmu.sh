#!/usr/bin/env bash
# Downloads the CMU motion capture takes used by the animation scripts (free for commercial use).
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
D="$ROOT/.cache/dl/cmu/bvh"; mkdir -p "$D"
for t in 13_17 13_18 14_01 14_02 14_03 80_10 79_08 15_13 17_10 86_01 74_03 74_04 80_03 79_96 111_33 113_24 76_01 \
         80_40 79_40 104_41 104_42 104_03 104_13 91_09 91_16 91_24 91_26 77_19 77_22 20_08 21_08 90_16 90_18 85_15 \
         140_01 140_02 140_08 140_09 139_18 111_19 113_13 127_03 127_06 105_24 105_26 137_16 111_06 114_02 143_01; do
  s="${t%%_*}"; p="$(printf '%03d' "$((10#$s))")"
  [ -s "$D/$t.bvh" ] && continue
  curl -sfL -o "$D/$t.bvh" "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/$p/$t.bvh" || echo "missing $t"
done
ls "$D" | wc -l; du -sh "$D"
