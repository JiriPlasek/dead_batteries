"""What the host and the guest saw of the Landlord, side by side. Started by net_rent.sh."""
import json
import math
import sys

bad = 0


def ok(yes, what):
    global bad
    bad += not yes
    print("   ok  " if yes else "   BAD ", what)


def read(path):
    out = {"SEE": {}, "HURT": [], "FIRST": [], "say": []}
    for line in open(path, encoding="utf-8", errors="replace"):
        word, _, rest = line.strip().partition(" ")
        if word == "SEE":
            d = json.loads(rest)
            out["SEE"][d["t"]] = d
        elif word in ("HURT", "FIRST"):
            out[word].append(json.loads(rest))
        elif word in ("BAD", "CAME", "SEATED", "DONE") or "SCRIPT ERROR" in line or "JOIN" in line:
            out["say"].append(line.strip())
        elif word == "ERROR:" and "still in use" not in line and "leaked" not in line:
            out["say"].append(line.strip())
    return out


def far(a, b):
    return math.dist(a, b)


host, guest = read(sys.argv[1]), read(sys.argv[2])
part = sys.argv[3]
for who, log in (("host", host), ("guest", guest)):
    for s in log["say"]:
        print("     ", who + ":", s[:200])
        if s.startswith(("BAD", "SCRIPT", "ERROR")):
            bad += 1
ok(any(s.startswith("DONE") for s in host["say"]) and any(s.startswith("DONE") for s in guest["say"]), "both came to the end")

both = sorted(set(host["SEE"]) & set(guest["SEE"]))


def move(d):
    # While he only drifts about, when that began is nobody's business.
    return (d["k"], d["m"] if d["k"] != "cruise" else 0)


came = []
for line in open(sys.argv[2], encoding="utf-8", errors="replace"):
    if line.startswith("SEE ") and came and came[-1] is None:
        came[-1] = json.loads(line[4:])["t"]
    elif line.startswith("FIRST"):
        came.append(None)


def settled(t):
    """In the first second somebody has not seen yet what has just pushed him about."""
    return not any(c is not None and c <= t < c + 1.0 for c in came)


same = [t for t in both if move(host["SEE"][t]) == move(guest["SEE"][t])]
ok(len(both) > 40 and len(same) >= 0.95 * len(both), f"{len(both)} moments seen by both, the same move in {len(same)} of them")
kinds = {}
worst = {"place": (0, ""), "tilt": (0, ""), "carpet": (0, ""), "far end of it": (0, ""), "blades that are off": (0, ""), "runaway blades": (0, ""), "rings": (0, ""), "light": (0, ""), "stamps": (0, ""), "score": (0, ""), "strength": (0, "")}
seen = dict.fromkeys(worst, 0)
GRID = 0.25


def things(log, t, which):
    """What there is of something at a moment, by name."""
    d = log["SEE"].get(t)
    if d is None:
        return {}
    if which == "lost":
        return {i: [0.0] for i in d["lost"]}
    if which == "gone":
        return {g[0]: g[1:] for g in d["gone"]}
    return d[which]


def apart(t, which):
    """A message takes a moment. So what only one of them has has to be there for the other one a quarter of a second later or earlier."""
    most = 0.0
    for one, two in ((host, guest), (guest, host)):
        mine, its = things(one, t, which), things(two, t, which)
        for i, v in mine.items():
            if i in its:
                most = max(most, far(v, its[i]))
            elif i not in things(two, t + GRID, which) and i not in things(two, t - GRID, which) and t + GRID in two["SEE"] and t - GRID in two["SEE"]:
                most = 99.0
    return most


def note(what, much, t, kind):
    seen[what] += 1
    if much > worst[what][0]:
        worst[what] = (much, f"{kind} at {t}")


for t in same:
    a, b = host["SEE"][t], guest["SEE"][t]
    k = a["k"]
    kinds[k] = kinds.get(k, 0) + 1
    if settled(t):
        note("place", far(a["at"], b["at"]), t, k)
    note("tilt", far(a["up"], b["up"]), t, k)
    note("strength", abs(a["sting"] - b["sting"]), t, k)
    if "carpet" in a or "carpet" in b:
        one, two = a.get("carpet", []), b.get("carpet", [])
        gaps = [far(p, q) for p, q in zip(one, two)]
        # The far end of it may be a piece short for a moment when this computer is busy.
        note("carpet", max(gaps[:-1], default=99.0) if len(one) == len(two) else 99.0, t, k)
        note("far end of it", gaps[-1] if gaps else 99.0, t, k)
    if a["lost"] or b["lost"]:
        note("blades that are off", apart(t, "lost"), t, k)
    if a["gone"] or b["gone"]:
        note("runaway blades", apart(t, "gone"), t, k)
    if a["rings"] or b["rings"]:
        note("rings", apart(t, "rings"), t, k)
    if a["eyes"] or b["eyes"]:
        note("light", 0.0 if a["eyes"] == b["eyes"] else 99.0, t, k)
    if a["stamps"] or b["stamps"]:
        note("stamps", 0.0 if a["stamps"] == b["stamps"] else 99.0, t, k)
    if "score" in a or "score" in b:
        one, two = a.get("score"), b.get("score")
        note("score", max(abs(p - q) for p, q in zip(one, two)) if one and two else 99.0, t, k)
print("      moves:", kinds)
# He hangs in the wind, and a guest hears of things a moment later: that may move him by less than half a wheel.
limit = {"place": 0.6, "tilt": 0.05, "carpet": 0.05, "far end of it": 2.0, "blades that are off": 0, "runaway blades": 0.1, "rings": 0.1, "light": 0.1, "stamps": 0.1, "score": 0.01, "strength": 0.001}
for what, (much, where) in worst.items():
    ok(seen[what] > 0 and much <= limit[what], f"{what}: at most {much:.3f} apart in {seen[what]} moments {where}")
n = {}
for h in guest["HURT"]:
    n[h["why"]] = n.get(h["why"], 0) + 1
    if not h["fair"]:
        ok(False, f"hurt by something it did not see: {h}")
print("      the guest was hurt:", n)
if part == "whole":
    ok(all(n.get(k, 0) > 0 for k in ("gas", "inspection", "mower")), "everything he does to people reaches a guest")
else:
    print("      first looks:", *("\n        " + json.dumps(f) for f in guest["FIRST"]))
    # The first time everything still has to come from the disk, so that one may be over by then.
    ok(len(guest["FIRST"]) >= 7, f"sat down {len(guest['FIRST'])} times of 8")
    ok(all(f["waves"] == 0 for f in guest["FIRST"] if f["u"] > 1.0), "no ring from something that was over")
    ok(n.get("estate", 0) == 0, "nobody is hit by a fall that was over")
print("RENT ONLINE", f"{bad} PROBLEMS" if bad else "all good")
sys.exit(1 if bad else 0)
