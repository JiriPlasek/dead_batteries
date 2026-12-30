"""Download the individual files named in sonniss_list.txt from the Sonniss GDC bundles on archive.org.

Only single files are fetched (the lossless FLAC copy when there is one), never a whole bundle.
Files land in .cache/dl/sonniss_<year>/<key>.<ext>; what was taken is written to sonniss_sources.json.
Run:  python -I tools/audio/fetch_sonniss.py [--check]
"""
import concurrent.futures
import json
import os
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DL = os.path.join(ROOT, ".cache", "dl")
META = os.path.join(DL, "archive_meta")
UA = "Mozilla/5.0 (compatible; asset-fetch/1.0)"
ITEM = "sonniss-gdc-%s-game-audio-bundle-normalized"


def http(url, timeout=180):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def metadata(year):
    path = os.path.join(META, "sonniss%s.json" % year)
    if not os.path.exists(path):
        os.makedirs(META, exist_ok=True)
        data = http("https://archive.org/metadata/" + ITEM % year)
        with open(path, "wb") as f:
            f.write(data)
    return json.load(open(path, encoding="utf-8"))["files"]


def read_list():
    rows = []
    for line in open(os.path.join(HERE, "sonniss_list.txt"), encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.strip() or line.startswith("#"):
            continue
        key, year, needle = line.split("|", 2)
        rows.append((key, year, needle))
    return rows


def resolve(rows):
    files = {}
    problems = []
    out = {}
    for key, year, needle in rows:
        if year not in files:
            files[year] = metadata(year)
        hits = [f for f in files[year] if f.get("source") == "original" and needle in f["name"]
                and f["name"].lower().endswith((".wav", ".aif", ".aiff"))]
        if not hits:
            hits = [f for f in files[year] if f.get("source") == "original" and needle.lower() in f["name"].lower()
                    and f["name"].lower().endswith((".wav", ".aif", ".aiff"))]
        if len(hits) != 1:
            problems.append("%s (%s) '%s': %d hits %s" % (key, year, needle, len(hits), [h["name"] for h in hits[:4]]))
            if not hits:
                continue
        orig = hits[0]
        take = orig
        for f in files[year]:
            if f.get("original") == orig["name"] and f["name"].lower().endswith(".flac"):
                take = f
                break
        if key in out:
            problems.append("duplicate key " + key)
        out[key] = {"year": year, "name": orig["name"], "take": take["name"], "size": int(take["size"]), "md5": take.get("md5", "")}
    return out, problems


def local_path(key, info):
    return os.path.join(DL, "sonniss_" + info["year"], key + os.path.splitext(info["take"])[1].lower())


def fetch(key, info):
    path = local_path(key, info)
    if os.path.exists(path) and os.path.getsize(path) == info["size"]:
        return key, "have"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    url = "https://archive.org/download/" + ITEM % info["year"] + "/" + urllib.parse.quote(info["take"])
    last = None
    for attempt in range(5):
        try:
            data = http(url)
            if len(data) != info["size"]:
                raise IOError("size %d, expected %d" % (len(data), info["size"]))
            with open(path + ".part", "wb") as f:
                f.write(data)
            os.replace(path + ".part", path)
            time.sleep(0.3)
            return key, "ok"
        except Exception as e:  # noqa: BLE001 - report and retry
            last = e
            time.sleep(3 * (attempt + 1))
    return key, "FAILED %s" % last


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    info, problems = resolve(read_list())
    total = sum(i["size"] for i in info.values())
    print("%d files, %.0f MB" % (len(info), total / 1e6))
    for p in problems:
        print("CHECK", p)
    if "--check" in sys.argv:
        return
    done = 0
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(fetch, k, i) for k, i in sorted(info.items(), key=lambda kv: kv[1]["size"])]
        for j in concurrent.futures.as_completed(jobs):
            key, state = j.result()
            done += 1
            if state.startswith("FAILED"):
                bad += 1
                print(key, state, flush=True)
            if done % 50 == 0:
                print(done, "of", len(info), flush=True)
    sources = {}
    for k, i in sorted(info.items()):
        sources[k] = {"bundle": "GDC " + i["year"], "library": i["name"].split("/")[0].strip(), "file": i["name"],
                      "url": "https://archive.org/details/" + ITEM % i["year"]}
    with open(os.path.join(HERE, "sonniss_sources.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(sources, f, indent=1, ensure_ascii=False)
    print("done, failed:", bad)


if __name__ == "__main__":
    main()
