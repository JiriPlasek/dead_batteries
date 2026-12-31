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
s crowd/infected_scientist idle@0.2:150 idle@0.55:20 walk@0.34:60 walk@0.84:20 attack@0.25:30 attack@0.35:30 death_back@0.42:60 death_back@1
s crowd/plastic_soldier_rifle idle@0.3:20 walk@0.02:60 walk@0.45:20 aim@0.3:20 shoot@0.35:90 attack@0.42:60 attack2@0.5:20 death_back@1:40
s crowd/plastic_soldier_bazooka idle@0.3:-25 walk@0.02:60 walk@0.45:-20 throw@0.46:90 throw@0.46:-30 attack@0.42:60 attack2@0.45:50 death_back@1:40
s crowd/skitterer idle@0.51:30 walk@0.2:60 run@0.3:70 run@0.75:70 attack@0.22:55 attack@0.36:55 jump@0.5:40 death_back@1:35 --size 420 --aspect 0.78 --centre 0.05,0.42 --dist 2.75 --head 0.62,0.57,0.95
s crowd/spitter idle@0.55:40 walk@0.2:60 walk@0.65:20 throw@0.35:60 throw@0.4:60 attack@0.4:60 hit@0.18:40 death_back@1:30 --size 420 --aspect 0.86 --centre 0.02,0.74 --dist 4.4 --head 0.62,1.05,1.5
s crowd/roach idle@0.6:30 walk@0.2:60 run@0.45:75 attack@0.3:55 jump@0.12:50 hit@0.2:40 death_back@0.32:35 death_back@1:35 --size 420 --aspect 0.72 --centre 0.1,0.36 --dist 4.0 --head 0.78,0.36,1.15 --still idle@0.35
s crowd/spider idle@0.6:30 walk@0.2:60 run@0.45:75 attack@0.25:55 jump@0.12:50 hit@0.2:40 death_back@0.25:35 death_back@1:35 --size 420 --aspect 0.72 --centre 0.0,0.52 --dist 6.0 --head 0.55,0.52,1.9 --still idle@0.35
s crowd/coyote idle@0.17:35 walk@0.33:65 run@0.42:80 run@0.8:80 attack@0.31:55 jump@0.35:50 cling@0.1:90 howl@0.5:70 hit@0.2:40 death_back@0.24:60 death_front@0.17:75 death_back@1:60 --size 420 --aspect 0.80 --centre 0.10,0.86 --dist 5.2 --head 1.04,0.96,1.45 --still idle@0
s crowd/rat idle@0.17:35 walk@0.3:65 run@0.1:80 run@0.5:80 attack@0.31:55 attack@0.46:70 attack2@0.4:35 hit@0.2:40 death_back@0.1:60 death_back@0.2:60 death_back@1:60 death_back@1:-130 --size 420 --aspect 0.62 --centre -2.0,1.75 --dist 21 --head 3.3,2.2,6.2 --still idle@0
s crowd/fly idle@0.17:35 idle@0.4:15 walk@0.3:65 run@0.2:75 run@0.7:30 attack@0.11:60 attack@0.22:75 hit@0.2:40 death_back@0.17:60 death_back@0.35:60 death_back@1:40 death_back@1:-130 --size 420 --aspect 0.80 --centre 0.0,0.74 --dist 4.2 --head 0.42,0.80,1.35 --still idle@0
