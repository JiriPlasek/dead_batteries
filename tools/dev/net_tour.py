"""Compares what the copies in net_tour.sh saw at the same moments.  net_tour.py logs..."""
import collections, os, re, sys

seen = collections.defaultdict(dict)
rules = collections.defaultdict(set)
fought = collections.defaultdict(list)
for path in sys.argv[1:]:
    name = os.path.basename(path)[:-4]
    text = open(path, encoding="utf-8", errors="replace").read()
    errors = [l for l in text.splitlines() if re.search(r"ERROR|WARNING|Invalid|Failed", l)]
    print("%-6s %d errors | %s" % (name, len(errors), " ".join("%s" % m for m in re.findall(r"phase (\d+) wave", text))))
    for e in sorted(set(errors), key=errors.index)[:6]:
        print("      ", errors.count(e), e[:220])
    for l in text.splitlines():
        m = re.match(r"\S+ FOUGHT (.*)", l)
        if m:
            fought[name].append(m[1])
        m = re.match(r"(\S+) RULES (.*), foes (\S+), bites (\S+), my car", l)
        if m:
            rules[name].add(m[2])
        if re.search(r"FALLS with|IS BACK|could not fall|OVER won|JOIN FAILED|SESSION|joined as| done$|LOBBY view|after a while|was asked|is ready|FOUGHT|had enough|LINE CUT|CAME BACK| back as |at the menu| eats ", l):
            print("      ", l[:300])
        m = re.match(r"\S+ TOUR (\d+)\|(.*)", l)
        if m:
            seen[int(m[1])][name] = dict(kv.split("=", 1) for kv in m[2].split("|"))
bad = collections.Counter()
sizes = collections.Counter()
off, soff, share = [], [], []
for t in sorted(seen):
    at = seen[t]
    if "host" not in at:
        continue
    h = at["host"]
    for name in sorted(at):
        if name == "host":
            continue
        o = at[name]
        sizes.update(o["sizes"].split(","))
        for k in ("level", "medals", "bell", "dents", "map", "phase", "wave", "stage", "spares", "rides", "chairs", "money", "kit", "sizes"):
            if o[k] != h[k]:
                bad[k, name] += 1
                if bad[k, name] <= 3:
                    print("t %d %s: %s is %s, host has %s" % (t, name, k, o[k][:150], h[k][:150]))
        if o["spoils"].split(":")[:2] != h["spoils"].split(":")[:2]:
            bad["spoils", name] += 1
            print("t %d %s: spoils %s, host %s" % (t, name, o["spoils"], h["spoils"]))
        if o["boss"] != "-" and h["boss"] != "-":
            a, b = o["boss"].split(","), h["boss"].split(",")
            soff.append(((float(a[2]) - float(b[2])) ** 2 + (float(a[3]) - float(b[3])) ** 2) ** 0.5)
            share.append(abs(float(a[0]) - float(b[0])))
            if a[1] != b[1] or a[5] != b[5]:
                bad["boss pieces", name] += 1
                print("t %d %s: boss %s, host %s" % (t, name, o["boss"], h["boss"]))
        elif (o["boss"] == "-") != (h["boss"] == "-"):
            bad["boss there", name] += 1
            if h["boss"] == "-" and o["phase"] == h["phase"] and o["phase"] in "1 2".split():
                print("BAD  t %d %s has a boss of its own: %s" % (t, name, o["boss"]))
        ca = {c.split(":")[0]: c.split(":")[1:] for c in o["cars"].split()}
        cb = {c.split(":")[0]: c.split(":")[1:] for c in h["cars"].split()}
        for k in ca:
            if k in cb:
                off.append(((float(ca[k][0]) - float(cb[k][0])) ** 2 + (float(ca[k][1]) - float(cb[k][1])) ** 2) ** 0.5)
                if off[-1] > 15:
                    print("t %d %s (phase %s): car %s is at %s, host has it at %s" % (t, name, o["phase"], k, ca[k], cb[k]))
for name in sorted(rules):
    if rules[name] != rules["host"]:
        print("%s plays by other rules: %s, host %s" % (name, rules[name], rules["host"]))
        bad["rules", name] += 1
print("house rules:", rules["host"])
print("car=size/wheel, as seen by the guests:", dict(sizes))
for name in sorted(fought):
    # Somebody who came late has seen fewer of them.
    if fought[name] != fought["host"][-len(fought[name]):]:
        bad["fight", name] += 1
        print("%s saw another fight: %s, host %s" % (name, fought[name], fought["host"]))
for what, v in (("cars", off), ("boss", soff)):
    v.sort()
    if v:
        print("%s apart: median %.2f m, 95%% %.2f m, worst %.2f m (%d)" % (what, v[len(v) // 2], v[int(len(v) * 0.95)], v[-1], len(v)))
if share:
    print("boss health apart: worst %.3f" % max(share))
print("different at the same moment:", dict(bad) or "nothing")
print("host saw phases:", " ".join("%d:%s" % (t, seen[t]["host"]["phase"]) for t in sorted(seen) if "host" in seen[t]))
