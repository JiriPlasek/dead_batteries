"""Which models, pictures and sounds does nothing in the game mention? A hint for leave_out.txt, not the truth: names that
are put together while the game runs are only found if their pieces are.   python tools/release/unused.py [--folders]"""
import glob, os, re, sys

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
text = []
for ext in ("gd", "json", "tscn", "gdshader", "godot"):
    for f in glob.glob("game/**/*." + ext, recursive=True):
        f = f.replace(os.sep, "/")
        if "/assets/" in f and not f.startswith("game/assets/maps"):
            continue
        text.append(open(f, encoding="utf-8", errors="replace").read())
words = set(re.findall(r"[A-Za-z0-9_]+", "\n".join(text)))
rows = [l.split(None, 1)[0].rstrip("*") for l in open("tools/release/leave_out.txt", encoding="utf-8") if l.strip() and l[0] != "#"]
sums = {}
for f in glob.glob("game/assets/**/*", recursive=True):
    f = f.replace(os.sep, "/")
    if os.path.isdir(f) or f.endswith((".import", ".uid", ".json")):
        continue
    short = f[5:]
    left = any(short.startswith(r) for r in rows)
    stem = os.path.basename(f).split(".")[0]
    known = stem in words or any(stem.rsplit("_", k)[0] in words for k in range(1, min(4, stem.count("_") + 1))) if stem.count("_") else stem in words
    if left == (not known):
        continue
    if known and left:
        sums.setdefault("LEFT OUT, but mentioned somewhere", []).append((os.path.getsize(f), short))
    elif not known and not left:
        sums.setdefault("ships, but nothing mentions it", []).append((os.path.getsize(f), short))
for k in sums:
    print("%s: %d files, %.0f MB" % (k, len(sums[k]), sum(a for a, _ in sums[k]) / 1e6))
    if "--folders" in sys.argv:
        # Only what can go as a whole.
        by = {}
        for a, f in sums[k]:
            by.setdefault(os.path.dirname(f), []).append(a)
        for d in sorted(by):
            n = len([f for f in glob.glob("game/" + d + "/*") if not f.endswith((".import", ".uid", ".json")) and not os.path.isdir(f)])
            print("  %6.1f MB  %3d of %3d  %s" % (sum(by[d]) / 1e6, len(by[d]), n, d))
        continue
    for a, f in sorted(sums[k], reverse=True)[:70]:
        print("  %6.1f MB  %s" % (a / 1e6, f))
