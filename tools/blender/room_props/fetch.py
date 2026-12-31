"""Fetch the Poly Haven (CC0) scans that some of the Room's things are made from, each into its own folder.

They stay in .cache/dl/ph_room (raw data, never shipped); the props made from them are baked into our own atlases.
usage: python -I tools/blender/room_props/fetch.py [id ...]          (id@2k: with larger pictures, into .cache/dl/ph_room_2k)
"""
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
RAW = os.path.join(ROOT, ".cache", "dl", "ph_room")
UA = {"User-Agent": "asset-fetch-script/1.0"}
IDS = """television_02 Television_01 desk_lamp_arm_01 CashRegister_01 magnifying_glass_01 stationery_supplies spray_paint_bottles_02 screwdrivers_02
flathead_screwdriver pliers tongue_groove_pliers hand_plane_no4 handsaw_wood cross_pein_hammer adjustable_wrench combination_wrench pipe_wrench
ratchet_wrench Drill_01 vintage_hand_drill plastic_broom wooden_broom dustpan trashbag WetFloorSign_01 cassette_player wall_clock
vintage_electric_kettle metal_toolbox cleaner_tin_01 can_rusted oil_tin small_oil_can_01 street_rat hanging_picture_frame_01
hanging_picture_frame_02 hanging_picture_frame_03 fancy_picture_frame_01 fancy_picture_frame_02 standing_picture_frame_01
standing_picture_frame_02 modular_electric_cables korean_fire_extinguisher_01 dartboard bench_vice_01 vintage_stapler garden_gloves_01
vintage_microwave multi_cleaner_bottle bleach_bottle vintage_radio_transceiver russian_food_cans_01 cardboard_box_01 brass_goblets
plastic_crate_02 lightbulb_01 Megaphone_01 cigarette_pack circuit_board boombox medical_box retro_multimeter alarm_clock_01""".split()


def get(url):
    if not url.startswith("https://") or not url.split("/")[2].endswith("polyhaven.org") and not url.split("/")[2].endswith("polyhaven.com"):
        raise ValueError("odd address " + url)
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def save(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = get(url)
    with open(path + ".part", "wb") as f:
        f.write(data)
    os.replace(path + ".part", path)


def model(i):
    i, res = (i.split("@") + ["1k"])[:2]
    base = os.path.join(RAW if res == "1k" else RAW + "_" + res, i)
    lst = os.path.join(RAW, "_lists", i + ".json")
    save("https://api.polyhaven.com/files/" + i, lst)
    f = json.load(open(lst, encoding="utf-8"))["gltf"][res]["gltf"]
    save(f["url"], os.path.join(base, i + ".gltf"))
    for rel, inc in f.get("include", {}).items():
        if ".." in rel or os.path.isabs(rel) or ":" in rel:
            raise ValueError("odd path " + rel)
        save(inc["url"], os.path.join(base, rel.replace("/", os.sep)))
    return i


def run(i):
    err = None
    for _ in range(3):
        try:
            return model(i)
        except Exception as e:      # noqa: BLE001
            err = e
    print("FAILED", i, err, flush=True)


if __name__ == "__main__":
    ids = sys.argv[1:] or IDS
    with ThreadPoolExecutor(6) as ex:
        done = [x for x in ex.map(run, ids) if x]
    print("ok", len(done), "of", len(ids))
