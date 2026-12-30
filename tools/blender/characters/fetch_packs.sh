#!/usr/bin/env bash
# Downloads the MakeHuman asset packs used by the character pipeline, one at a
# time and only when they are not cached yet (the mirrors are run by volunteers).
# Usage: bash fetch_packs.sh [pack ...]
set -u
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
DL="$ROOT/.cache/dl"
BASE="https://files.makehumancommunity.org/asset_packs"
PACKS_DEFAULT="
makehuman_system_assets/makehuman_system_assets_cc0
skins02/skins02_cc0
skins01/skins01_cc0
skins03/skins03_cc0
bodyparts05/bodyparts05_cc0
bodyparts06/bodyparts06_cc-by
masks02/masks02_ccby
hats03/hats03_cc-by
hats02/hats02_cc0
hats01/hats01_cc0
shirts02/shirts02_ccby
shirts03/shirts03_ccby
shirts01/shirts01_cc0
pants02/pants02_ccby
pants01/pants01_cc0
suits03/suits03_cc-by
suits01/suits01_cc0
shoes02/shoes02_ccby
shoes03/shoes03_ccby
equipment02/equipment02_cc-by
equipment03/equipment03_cc-by
glasses01/glasses01_cc0
glasses02/glasses02_ccby
hair02/hair02_ccby
hair03/hair03_ccby
eyebrows01/eyebrows01_cc0
eyelashes01/eyelashes01_cc0
gloves01/gloves01_cc0
dress01/dress01_cc0
system_hair_materials01/system_hair_materials01_cc0
system_clothes_materials01/system_clothes_materials01_cc0
arms01/arms01_cc0
cheek01/cheek01_cc0
ears01/ears01_cc0
hands01/hands01_cc0
nose01/nose01_cc0
"
PACKS="${*:-$PACKS_DEFAULT}"
for p in $PACKS; do
  name="${p%%/*}"
  dir="$DL/mh_$name"
  zip="$dir/$name.zip"
  if [ -f "$dir/.done" ]; then echo "cached $name"; continue; fi
  mkdir -p "$dir"
  if curl -fL -sS --retry 3 --retry-delay 10 -C - -o "$zip" "$BASE/$p.zip"; then
    touch "$dir/.done"; echo "ok $name $(du -m "$zip" | cut -f1) MB"
  else
    echo "FAILED $name"
  fi
  sleep 2
done
echo ALLDONE
