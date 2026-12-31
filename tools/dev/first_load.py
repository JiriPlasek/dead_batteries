"""Turns the engine's own list of loaded files into the lists of game/core/early.gd (see first_load.sh).
   first_load.py log out.json          everything in the log
   first_load.py log out_%s.json acts  one list for every part of the log that begins with "== act <id>" """
import json, os, re, sys


def size_of(p):
    path = p.replace("res://", "game/")
    size = os.path.getsize(path) if os.path.exists(path) else 0
    if os.path.exists(path + ".import"):
        made = re.findall(r'"(res://\.godot/imported/[^"]+)"', open(path + ".import", encoding="utf-8").read())
        size = max([os.path.getsize(q.replace("res://", "game/")) for q in made if os.path.exists(q.replace("res://", "game/"))] or [size])
    return size


def write(files, out, least):
    if len(files) < least:
        sys.exit("only %d files for %s, something went wrong; nothing written" % (len(files), out))
    sizes = {p: size_of(p) for p in files}
    json.dump(sorted(files, key=lambda p: -sizes[p]), open(out, "w", encoding="utf-8", newline="\n"), indent=0)
    print("%s: %d files, %.0f MB; fetched more than once: %d" % (out, len(files), sum(sizes.values()) / 1e6, sum(1 for n in files.values() if n > 1)))


log, out = sys.argv[1:3]
by_act = len(sys.argv) > 3
parts, now = {"": {}}, ""
for line in open(log, encoding="utf-8", errors="replace"):
    m = re.search(r"^== (?:act )?(\w+)", line)
    if m:
        now = m[1]
        parts[now] = {}
    m = re.search(r"Loading resource: (res://\S+)", line)
    if m and (m[1].startswith("res://assets/") or (by_act and m[1].startswith("res://maps/"))) and not m[1].endswith((".gd", ".gdshader", ".gdshaderinc")):
        parts[now][m[1]] = parts[now].get(m[1], 0) + 1
if by_act:
    for act in parts:
        if act not in ("", "end"):
            write(parts[act], out % act, 5)
else:
    write(parts[""], out, 100)
