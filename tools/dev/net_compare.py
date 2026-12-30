"""Compares what the copies of a networked test game saw at the same moments, and lists errors.  net_compare.py logs..."""
import collections, os, re, sys

seen = collections.defaultdict(dict)
for path in sys.argv[1:]:
    name = os.path.basename(path)[:-4]
    text = open(path, encoding="utf-8", errors="replace").read()
    errors = [l for l in text.splitlines() if "ERROR" in l or "WARNING" in l]
    fps = [int(m) for m in re.findall(r"fps (\d+)", text)]
    print("%-8s %3d errors  fps %s  %s" % (name, len(errors), "%d..%d" % (min(fps), max(fps)) if fps else "-",
          "; ".join(l.split(" ", 1)[1] for l in text.splitlines() if re.search(r"joined as|SESSION|JOIN FAILED|quits|sees leave|done,", l))[:230]))
    for e in errors[:4]:
        print("      ", e[:200])
    for m in re.finditer(r"SYNC (\d+) ph (\d+) w (\d+) foes (\d+) coins (\d+) money (\S*) cars (.*)", text):
        cars = {}
        for c in m[7].split():
            k, x, y, z, hp, alive = c.split(":")
            cars[int(k)] = (float(x), float(y), float(z), int(hp), int(alive))
        seen[int(m[1])][name] = (m[2], m[3], int(m[4]), int(m[5]), dict(kv.split("=") for kv in m[6].split(",") if kv), cars)
worst = []
for t in sorted(seen):
    at = seen[t]
    if "host" not in at or len(at) < 2:
        continue
    h = at["host"]
    line = "t %4d  host: phase %s wave %s foes %d coins %d cars %d |" % (t, h[0], h[1], h[2], h[3], len(h[5]))
    for name in sorted(at):
        if name == "host":
            continue
        o = at[name]
        off = [((o[5][k][0] - h[5][k][0]) ** 2 + (o[5][k][2] - h[5][k][2]) ** 2) ** 0.5 for k in o[5] if k in h[5]]
        money = sum(1 for k in o[4] if h[4].get(k) != o[4][k])
        alive = sum(1 for k in o[5] if k in h[5] and o[5][k][4] != h[5][k][4])
        same = o[0] == h[0] and o[1] == h[1] and set(o[5]) == set(h[5])
        worst += off
        line += " %s%s foes%+d coins%+d pos %.1f/%.1f%s%s" % (name, "" if same else " DIFFERENT STATE", o[2] - h[2], o[3] - h[3], sorted(off)[len(off) // 2] if off else 0, max(off, default=0),
                " money?%d" % money if money else "", " alive?%d" % alive if alive else "")
    print(line)
worst.sort()
if worst:
    print("car position difference against the host at the same moment: median %.2f m, 95%% %.2f m, worst %.2f m" % (worst[len(worst) // 2], worst[int(len(worst) * 0.95)], worst[-1]))
