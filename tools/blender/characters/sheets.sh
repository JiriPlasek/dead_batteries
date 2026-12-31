#!/bin/bash
# Contact sheets of finished characters: bash sheets.sh [id ...]   (no arguments = all)
cd "$(dirname "$0")" || exit 1
s() { # id, frames...
  local id=$1; shift
  [ ${#want[@]} -gt 0 ] && [[ ! " ${want[*]} " =~ " $(basename "$id") " ]] && return
  [[ " $* " == *" --size "* ]] || set -- "$@" --size 300
  bash run_blender.sh sheet.py "$id" "$@" 2>&1 | grep -E "CHECK|sheet |Error|Traceback" | cut -c1-420
}
want=("$@")
s crowd/shambler_a idle@0.3 walk@0.15 walk@0.6 run@0.3 attack@0.35 attack2@0.4 death_back@1 death_front@1
s crowd/shambler_b idle@0.3 walk@0.15 walk@0.6 run@0.3 attack@0.39 attack2@0.43 death_back@1 death_front@1
s crowd/shambler_c idle@0.3 walk@0.15 walk@0.6 run@0.3 attack@0.4 attack2@0.41 death_back@1 death_front@1
s crowd/sprinter idle@0.3 walk@0.15 run@0.1 run@0.45 attack@0.28 attack2@0.56 death_back@1 death_front@1
s crowd/bloater idle@0.3 walk@0.15 walk@0.6 run@0.3 attack@0.44 attack2@0.38 death_back@1 death_front@1
s crowd/gunhand idle@0.3 walk@0.15 run@0.3 aim@0.3 aim@0.3:-20 attack@0.44 attack2@0.42 death_front@1
s crowd/dynamite_dan idle@0.3 walk@0.15 run@0.3 throw@0.18 throw@0.28 attack@0.38 death_back@1 death_front@1
s crowd/sheriff idle@0.3 walk@0.15:20 run@0.3 aim@0.3 aim@0.3:-20 bash@0.42 attack@0.41 death_front@1
s crowd/grey idle@0.3:30 walk@0.15 run@0.3 aim@0.3:30 shoot@0.12 attack@0.42 attack2@0.42 death_front@1
s crowd/tall_one idle@0.3:30 walk@0.3 run@0.45:35 attack@0.28 attack@0.42 attack2@0.5:20 bash@0.36 death_front@1
s crowd/infected_soldier idle@0.46:20 walk@0.34:60 run@0.33:60 attack@0.27:30 attack@0.42:30 attack2@0.45:40 death_back@1 death_front@1
s crowd/infected_soldier_b idle@0.39:30 idle@0.77:30 walk@0.34:60 run@0.33:60 attack@0.21:-30 attack@0.42:-30 death_back@1 death_front@1
s crowd/skitterer idle@0.51:30 walk@0.2:60 run@0.3:70 run@0.75:70 attack@0.22:55 attack@0.36:55 jump@0.5:40 death_back@1:35 --size 420 --aspect 0.78 --centre 0.05,0.42 --dist 2.75 --head 0.62,0.57,0.95
s crowd/spitter idle@0.55:40 walk@0.2:60 walk@0.65:20 throw@0.35:60 throw@0.4:60 attack@0.4:60 hit@0.18:40 death_back@1:30 --size 420 --aspect 0.86 --centre 0.02,0.74 --dist 4.4 --head 0.62,1.05,1.5
