"""Downloads the music candidates, one folder per source, politely (one at a time, a pause in between).
python -I tools/audio/fetch_music.py            what music_sources.json lists
The list has: key, source page, file url, title, author, licence, licence url. Nothing is taken without those."""
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DL = os.path.join(ROOT, ".cache", "dl")
LIST = os.path.join(HERE, "music_sources.json")


def main():
    items = json.load(open(LIST, encoding="utf-8"))
    only = sys.argv[1:]
    for it in items:
        if only and it["key"] not in only:
            continue
        for need in ("key", "url", "page", "title", "author", "licence", "licence_url"):
            if not it.get(need):
                raise SystemExit("%s: no %s" % (it.get("key"), need))
        ext = it["url"].split("?")[0].rsplit(".", 1)[-1].lower()
        d = os.path.join(DL, "music_" + it["key"])
        p = os.path.join(d, it["key"] + "." + ext)
        if os.path.exists(p) and os.path.getsize(p) > 100000:
            continue
        os.makedirs(d, exist_ok=True)
        tmp = p + ".part"
        r = subprocess.run(["curl", "-sS", "-L", "--fail", "--retry", "3", "--max-time", "900", "-A", "Mozilla/5.0 (compatible; asset-fetch)", "-o", tmp, it["url"]], capture_output=True, text=True)
        if r.returncode:
            print("FAILED", it["key"], r.stderr.strip()[:200], flush=True)
            continue
        os.replace(tmp, p)
        print("%-28s %.1f MB  %s" % (it["key"], os.path.getsize(p) / 1e6, hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]), flush=True)
        time.sleep(1.5)
    print("done")


if __name__ == "__main__":
    main()
