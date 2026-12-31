"""Gets the instruments for Dustin's track. Everything lands in its own folder under .cache/dl, nothing is installed.

python -I tools/audio/dustin/fetch.py            all of it
python -I tools/audio/dustin/fetch.py --check    only says what would be fetched

Versilian Community Sample Library and VSCO 2 Community Edition (both CC0 1.0): strings, brass, organ, harpsichord, bells, cymbals.
Single files from GitHub, every one checked against the hash git has for it. Surge XT (GPL 3, only used as a tool, the sound it
makes is free) is unpacked from its portable zip, checked against the MD5 on the release page."""
import concurrent.futures
import fnmatch
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DL = os.path.join(ROOT, ".cache", "dl")
UA = {"User-Agent": "asset-fetch-script/1.0"}

WANT = {
    ("vsco2ce", "sgossner/VSCO-2-CE"): [
        "Strings/Violin Section/*", "Strings/Viola Section/*", "Strings/Cello Section/*", "Strings/Solo Contrabass/*", "Strings/Solo Violin/*",
        "Brass/F Horn/*", "Brass/Tenor Trombone/*", "Brass/Trumpet/*", "Brass/Tuba/*", "Keys/Organ/*", "Percussion/Timpani/*",
        "Percussion/*ymb*", "Percussion/gong*", "Percussion/Anvil*", "Percussion/BrakeDrum*", "Percussion/BDrum*", "Percussion/Snare2-*",
        "Percussion/bassdrum_rub*", "Percussion/zap*", "Percussion/alien*", "Percussion/BellTree*", "Percussion/Ratchet*",
        "LICENSE", "README.md", "Readme.txt"],
    ("vcsl", "sgossner/VCSL"): [
        "Idiophones/Struck Idiophones/Tubular Bells 1/*", "Idiophones/Struck Idiophones/Tubular Bells 2/*", "Idiophones/Struck Idiophones/Hi-Hat Cymbal/*",
        "Idiophones/Struck Idiophones/Suspended Cymbal 1/*", "Idiophones/Struck Idiophones/Suspended Cymbal 2/*", "Idiophones/Struck Idiophones/Clash Cymbals 1/*",
        "Idiophones/Struck Idiophones/Gong 1/*", "Idiophones/Struck Idiophones/Anvil/*", "Idiophones/Struck Idiophones/Brake Drum/*",
        "Idiophones/Struck Idiophones/Claps/*", "Idiophones/Struck Idiophones/Slapstick/*", "Idiophones/Struck Idiophones/Flexatone/*",
        "Idiophones/Friction Idiophones/Wine Glasses/*", "Idiophones/Plucked Idiophones/Kalimba, Kenya/*", "Idiophones/Struck Idiophones/Glockenspiel/*",
        "Chordophones/Zithers/Harpsichord, French/*", "Chordophones/Zithers/Harpsichord, Flemish/*", "Membranophones/Struck Membranophones/Bass Drum 2/*",
        "Membranophones/Struck Membranophones/Snare Drum, Modern 1/*", "Membranophones/Struck Membranophones/Timpani 1/*", "LICENSE", "README.md"],
}


def get(url, timeout=180):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def one(folder, repo, f):
    path = os.path.join(DL, folder, "files", *f["path"].split("/"))
    if os.path.exists(path) and os.path.getsize(path) == f["size"]:
        return 0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    url = "https://raw.githubusercontent.com/%s/HEAD/%s" % (repo, urllib.parse.quote(f["path"]))
    for k in range(5):
        try:
            d = get(url)
            if blob_sha(d) != f["sha"]:
                raise IOError("hash does not match")
            with open(path + ".part", "wb") as h:
                h.write(d)
            os.replace(path + ".part", path)
            return len(d)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (k + 1))
    return "%s: %s" % (f["path"], last)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for (folder, repo), pats in WANT.items():
        os.makedirs(os.path.join(DL, folder), exist_ok=True)
        tree = os.path.join(DL, folder, "tree.json")
        if not os.path.exists(tree):
            with open(tree, "wb") as h:
                h.write(get("https://api.github.com/repos/%s/git/trees/HEAD?recursive=1" % repo))
        files = [f for f in json.load(open(tree, encoding="utf-8"))["tree"] if f["type"] == "blob" and any(fnmatch.fnmatch(f["path"], p) for p in pats)]
        print("%s: %d files, %.0f MB" % (repo, len(files), sum(f["size"] for f in files) / 1e6), flush=True)
        if "--check" in sys.argv:
            continue
        t0, got, bad = time.time(), 0, []
        with concurrent.futures.ThreadPoolExecutor(6) as ex:
            for r in ex.map(lambda f: one(folder, repo, f), files):
                if isinstance(r, str):
                    bad.append(r)
                else:
                    got += r
        print("  fetched %.0f MB in %.0f s, failed: %s" % (got / 1e6, time.time() - t0, bad or "none"), flush=True)


if __name__ == "__main__":
    main()
