"""Fetch the CC0 scans the surfaces of Act 3 are made from (raw data, never shipped), each into its own folder.

  python -I tools/blender/floor/fetch.py [name ...]

ambientCG (Lennart Demes), CC0 1.0: .cache/dl/acg_floor/<Name>/*.jpg out of its 2K archive
Poly Haven, CC0 1.0: .cache/dl/ph_floor/<id>/<id>_<kind>_4k.jpg
"""
import io
import json
import os
import re
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
ACG_DIR = os.path.join(ROOT, ".cache", "dl", "acg_floor")
PH_DIR = os.path.join(ROOT, ".cache", "dl", "ph_floor")
UA = {"User-Agent": "asset-fetch-script/1.0"}
ACG = """Cardboard001 Cardboard004 Cardboard005 Cardboard006 Paper001 Paper003 Paper004 Paper005 Plastic013B Plastic018B Rubber004 Tape004 Tape005 Tape006
Scratches002 Scratches003 Scratches005 Fingerprints005 Fingerprints008 SurfaceImperfections013 SurfaceImperfections014 SurfaceImperfections015 Smear004 Smear005
Smear006 Styrofoam004 Metal009 Metal011 Metal038 Metal021 Leather033C""".split()
PH = {"wood_table_worn": "4k", "sapele_veneer": "4k", "rough_wood": "4k", "plywood": "4k", "book_pattern": "4k", "fine_grained_wood": "4k", "brown_leather": "4k", "fabric_leather_02": "4k", "cotton_jersey": "4k", "jersey_melange": "4k"}
HOSTS = ("ambientcg.com", "acg-download.struffelproductions.com", "api.polyhaven.com", "dl.polyhaven.org")
MAPS = {"Diffuse": "diff", "nor_gl": "nor_gl", "Rough": "rough", "AO": "ao", "Displacement": "disp"}


class Same(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check(url):
    if not url.startswith("https://") or url.split("/")[2] not in HOSTS:
        raise ValueError("odd address " + url[:120])


def get(url):
    check(url)
    return urllib.request.build_opener(Same).open(urllib.request.Request(url, headers=UA), timeout=180).read()


def acg(name):
    out = os.path.join(ACG_DIR, name)
    if os.path.isdir(out) and os.listdir(out):
        return name
    z = zipfile.ZipFile(io.BytesIO(get("https://ambientcg.com/get?file=%s_2K-JPG.zip" % name)))
    os.makedirs(out, exist_ok=True)
    n = 0
    for i in z.infolist():
        m = re.fullmatch(re.escape(name) + r"_2K-JPG_([A-Za-z]+)\.jpg", i.filename)
        if m and i.file_size < 80e6:          # only pictures with the names they should have, nothing else gets out of the archive
            with open(os.path.join(out, m[1] + ".jpg"), "wb") as f:
                f.write(z.read(i))
            n += 1
    if not n:
        raise ValueError("no pictures in " + name)
    return name


def ph(name):
    out, res = os.path.join(PH_DIR, name), PH.get(name, "4k")
    if os.path.isdir(out) and any("_diff_" in f for f in os.listdir(out)):
        return name
    d = json.loads(get("https://api.polyhaven.com/files/" + name))
    if "Diffuse" not in d:          # cloths come in several colours
        d["Diffuse"] = next(d[k] for k in ("col1", "col_01", "col_1", "Color", "col2") if k in d)
    os.makedirs(out, exist_ok=True)
    for k, short in MAPS.items():
        if k in d and res in d[k] and "jpg" in d[k][res]:
            b = get(d[k][res]["jpg"]["url"])
            with open(os.path.join(out, "%s_%s_%s.jpg" % (name, short, res)), "wb") as f:
                f.write(b)
    return name


def run(job):
    fn, name = job
    err = None
    for _ in range(3):
        try:
            return fn(name)
        except Exception as e:      # noqa: BLE001
            err = e
    print("FAILED", name, err, flush=True)


if __name__ == "__main__":
    want = sys.argv[1:]
    jobs = [(acg, n) for n in ACG if not want or n in want] + [(ph, n) for n in PH if not want or n in want]
    for n in want:
        if n not in ACG and n not in PH:
            jobs.append((acg if n[0].isupper() else ph, n))
    with ThreadPoolExecutor(4) as ex:
        done = [x for x in ex.map(run, jobs) if x]
    print("ok", len(done), "of", len(jobs))
