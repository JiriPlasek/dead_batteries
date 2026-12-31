"""Turns the engine's own list of loaded files into game/core/first_load.json (see first_load.sh)."""
import json, os, re, sys

log, out = sys.argv[1:3]
files, sizes = {}, {}
for line in open(log, encoding="utf-8", errors="replace"):
    m = re.search(r"Loading resource: (res://assets/\S+)", line)
    if m:
        files[m[1]] = files.get(m[1], 0) + 1
for p in files:
    path = p.replace("res://", "game/")
    size = os.path.getsize(path) if os.path.exists(path) else 0
    if os.path.exists(path + ".import"):
        made = re.findall(r'"(res://\.godot/imported/[^"]+)"', open(path + ".import", encoding="utf-8").read())
        size = max([os.path.getsize(q.replace("res://", "game/")) for q in made if os.path.exists(q.replace("res://", "game/"))] or [size])
    sizes[p] = size
if len(files) < 100:
    sys.exit("only %d files in %s, something went wrong; nothing written" % (len(files), log))
json.dump(sorted(files, key=lambda p: -sizes[p]), open(out, "w", encoding="utf-8", newline="\n"), indent=0)
print("%d files, %.0f MB; fetched more than once: %d" % (len(files), sum(sizes.values()) / 1e6, sum(1 for n in files.values() if n > 1)))
