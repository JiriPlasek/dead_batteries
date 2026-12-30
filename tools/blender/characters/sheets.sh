#!/bin/bash
# Contact sheets of finished characters: bash sheets.sh [id ...]   (no arguments = all)
cd "$(dirname "$0")" || exit 1
s() { # id, frames...
  local id=$1; shift
  [ ${#want[@]} -gt 0 ] && [[ ! " ${want[*]} " =~ " $(basename "$id") " ]] && return
  bash run_blender.sh sheet.py "$id" "$@" --size 300 2>&1 | grep -E "CHECK|sheet |Error|Traceback" | cut -c1-420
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
