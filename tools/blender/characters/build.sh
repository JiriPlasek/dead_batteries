#!/usr/bin/env bash
# Builds characters from the downloads, every step in its order: bash build.sh fly terry terry_far big_earl ...
# The steps hand their results on through .cache/work; as long as that is there, each can be run again on its own
# (a colour: *_paint.py, then *_anim.py for the crowd). Without it everything starts here.
# Needed once before, in this order: fetch_sources.py, install_mpfb.sh, fetch_packs.sh, unpack_packs.py, fetch_cmu.sh.
# Pictures afterwards: sheets.sh, people_sheet.py, earl_shots.py, xray_plates.py and xray_shots.py.
cd "$(dirname "$0")" || exit 1
W=../../../.cache/work
P=../../../.cache/venv/Scripts/python.exe
PEOPLE="ron denise father_mike kev svetlana terry marcus pat dale"
py() { echo "- $*"; nice -n 10 "$P" -I -u "$@" || { echo "FAILED: $*"; exit 1; }; }
bl() { echo "- $*"; bash run_blender.sh "$@" || { echo "FAILED: $*"; exit 1; }; }
clips() { [ -s $W/ual2_raw.npz ] || bl import_ual2.py; }
bodies() { for i in "$@"; do [ -s "$W/hero_$i.pkl" ] || bl hero_geo.py "$i"; done; }
for id in "$@"; do
  echo "== $id"
  case $id in
    shambler_[abc]|sprinter|bloater|gunhand|dynamite_dan|sheriff)
      clips; bl crowd_geo.py "$id"; py crowd_paint.py "$id"; py crowd_anim.py "$id" ;;
    grey|tall_one|infected_soldier|infected_soldier_b|infected_scientist|plastic_soldier_rifle|plastic_soldier_bazooka)
      clips
      case $id in
        grey|tall_one) py alien_sculpt.py "$id" ;;
        plastic_*) [ -s $W/plastic_man.pkl ] || bl plastic_dress.py; py plastic_sculpt.py "${id#plastic_soldier_}" ;;
      esac
      bl crowd2_geo.py "$id"; py crowd2_paint.py "$id"; py crowd2_anim.py "$id" ;;
    skitterer|spitter|roach|spider|coyote|rat|fly)
      py beast_sculpt.py "$id"; bl beast_geo.py "$id"; py beast_paint.py "$id"; py beast_anim.py "$id" ;;
    big_earl)
      clips; bl earl_base.py; py earl_sculpt.py; py earl_cut.py; py earl_guts.py; bl earl_geo.py; py earl_paint.py; py earl_anim.py ;;
    anim_library)
      clips; bodies $PEOPLE; [ -s $W/xray/canon.pkl ] || bl xray_geo.py body; py hero_anim.py ;;
    xray_skeleton)
      bodies $PEOPLE; py xray_sdf.py; bl xray_geo.py; py xray_build.py textures; py xray_build.py ;;
    *_far)
      bodies "${id%_far}"; bl far_geo.py "${id%_far}"; py far_paint.py "${id%_far}" ;;
    ron|denise|father_mike|kev|svetlana|terry|marcus|pat|dale)
      bl hero_geo.py "$id"; py hero_paint.py "$id" ;;
    *) echo "nobody of that name: $id"; exit 1 ;;
  esac
done
echo "built: $*"
