"""Fetches the CC0 surfaces of the room from Poly Haven into game/assets/room/textures.
usage: python -I tools/blender/room/fetch.py"""
import json
import os
import shutil
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
UA = {"User-Agent": "asset-fetch-script/1.0"}
OUT = os.path.join(ROOT, "game", "assets", "room", "textures")
RAW = os.path.join(ROOT, ".cache", "dl", "room_tex")
WANT = {"worn_concrete_floor": "2k", "painted_brick": "2k", "white_plaster_02": "2k", "wood_table_001": "2k", "oriented_strand_board": "2k", "rusty_metal_sheet": "2k",
        "wood_table_worn": "1k", "coated_pine": "1k", "fabric_leather_02": "1k", "old_linoleum_flooring_01": "1k", "dirty_carpet": "1k", "wood_cabinet_worn_long": "1k"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()


def files(i):
    p = os.path.join(ROOT, ".cache", "recon", "files_" + i + ".json")
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(get("https://api.polyhaven.com/files/" + i))
    return json.load(open(p, encoding="utf-8"))


def one(job):
    i, key, short, res = job
    raw = os.path.join(RAW, i, "%s_%s_%s.jpg" % (i, short, res))
    if not os.path.exists(raw):
        os.makedirs(os.path.dirname(raw), exist_ok=True)
        b = get(files(i)[key][res]["jpg"]["url"])
        assert b[:3] == b"\xff\xd8\xff", "not a JPEG: " + i
        with open(raw + ".part", "wb") as f:
            f.write(b)
        os.replace(raw + ".part", raw)
    dst = os.path.join(OUT, i, "%s_%s.jpg" % (i, short))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(raw):
        shutil.copyfile(raw, dst)
    return "%s_%s %s %.1f MB" % (i, short, res, os.path.getsize(dst) / 1e6)


if __name__ == "__main__":
    for i in WANT:
        files(i)
    jobs = [(i, k, s, r) for i, r in WANT.items() for k, s in (("Diffuse", "diff"), ("nor_gl", "nor"), ("arm", "arm"))]
    with ThreadPoolExecutor(6) as ex:
        for line in ex.map(one, jobs):
            print(line)
    sys.exit(0)
