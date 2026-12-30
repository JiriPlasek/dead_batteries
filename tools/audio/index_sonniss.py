"""Build a flat, searchable index of every file in the Sonniss GDC bundles on archive.org.

Reads the metadata JSON files in .cache/dl/archive_meta (fetched from
https://archive.org/metadata/<identifier>) and writes sonniss_index.tsv next to them:
year, length in seconds, wav size, flac size, path.

Run:  python -I tools/audio/index_sonniss.py
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
META = os.path.join(ROOT, ".cache", "dl", "archive_meta")
YEARS = ["2015", "2016", "2017", "2018", "2019", "2020", "2023", "2024", "2026", "monthly"]


def seconds(text):
    if text is None:
        return -1.0
    text = str(text)
    if ":" in text:
        total = 0.0
        for part in text.split(":"):
            total = total * 60 + float(part)
        return total
    try:
        return float(text)
    except ValueError:
        return -1.0


def main():
    rows = []
    other = []
    for year in YEARS:
        path = os.path.join(META, "sonniss%s.json" % year)
        if not os.path.exists(path):
            continue
        data = json.load(open(path, encoding="utf-8"))
        files = data.get("files", [])
        flac = {}
        length = {}
        for f in files:
            if f.get("original") and f["name"].lower().endswith(".flac"):
                flac[f["original"]] = f
            if f.get("original") and f.get("length"):
                length[f["original"]] = seconds(f["length"])
        for f in files:
            name = f["name"]
            if f.get("source") != "original":
                continue
            low = name.lower()
            if low.endswith((".wav", ".aif", ".aiff", ".flac", ".mp3", ".ogg")):
                fl = flac.get(name)
                rows.append((year, length.get(name, seconds(f.get("length"))), int(f.get("size", 0)),
                             int(fl["size"]) if fl else 0, name))
            else:
                other.append((year, int(f.get("size", 0) or 0), name))
    with open(os.path.join(META, "sonniss_index.tsv"), "w", encoding="utf-8", newline="\n") as out:
        for r in rows:
            out.write("%s\t%.2f\t%d\t%d\t%s\n" % r)
    with open(os.path.join(META, "sonniss_other.tsv"), "w", encoding="utf-8", newline="\n") as out:
        for r in other:
            out.write("%s\t%d\t%s\n" % r)
    sys.stdout.reconfigure(encoding="utf-8")
    print(len(rows), "audio files,", len(other), "other files")
    count = {}
    for r in rows:
        count[r[0]] = count.get(r[0], 0) + 1
    print(count)


if __name__ == "__main__":
    main()
