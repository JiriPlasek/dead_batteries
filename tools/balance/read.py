"""What the series say. Logs come from series.sh and bosses.sh, tags may be several.

  python read.py costs <tag> ...               every wave and boss: cost in cars, chance that it finishes everybody, seconds; and from
                                               that how many get through an act without a spare battery and with one
  python read.py wipes <tag> ...               the same, only counted: how often everybody was down
  python read.py law <tag> ...                 how cost and being finished go together. This is where chance() comes from
  python read.py causes <tag> <people> [wave]  what took the health, and the last blows before everybody was down
  python read.py bosses <snapshot>             the fights of bosses.sh, one in a line

Cost: the health lost per car, divided by what a car can have. Counting how often everybody went down says little after two or three
runs. The cost says the same after one, because what follows from it is the same for one car and for eight."""
import glob
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".cache")
ACTS = [["w1", "w2", "w3", "w4", "boss1"], ["w5", "w6", "w7", "w8", "boss2"], ["w9", "w10", "w11", "w12", "boss3"]]
PHASE = re.compile(r"^phase (\d+) wave (\d+): (\d+) s, kills \d+, money \d+, downs (\d+), spares (\d+)(.*?)$", re.M)


def chance(cost, boss):
    """How likely it is that a wave or a boss of this cost has everybody down at once. From `law`, 1 January 2027: 616 waves,
    121 bosses."""
    return 1 / (1 + math.exp(-(cost - (2.25 if boss else 1.55)) / (0.27 if boss else 0.24)))


def rows(tag):
    """One for every wave and boss: people, which, cost, seconds, how often everybody was down, downs a car."""
    for f in sorted(glob.glob(os.path.join(HERE, "bal_%s_a*_p*_s*.log" % tag))):
        t = open(f, encoding="utf-8", errors="replace").read()
        p = int(re.search(r"_p(\d+)_s", f)[1])
        was = 99
        for m in PHASE.finditer(t):
            ph, w, s, d, spares, rest = m.groups()
            if ph not in "25":
                continue
            h = re.search(r"everybody has: (.*)", t[m.end():m.end() + 3000])
            full = [int(x) for x in re.findall(r"(\d+) health", h[1])] if h else [130]
            hurt = sum(int(x) for x in re.findall(r" (\d+)(?:,|$)", rest.split("hurt by")[1])) if "hurt by" in rest else 0
            yield p, ("w" + w) if ph == "2" else "boss%d" % ((int(w) + 3) // 4), hurt / p / (sum(full) / len(full)), int(s), was - int(spares), int(d) / p
            was = int(spares)


def by_people(tags):
    per = defaultdict(lambda: defaultdict(list))
    for tag in tags:
        for p, key, *r in rows(tag):
            per[p][key].append(r)
    return per


def costs(tags):
    for p, per in sorted(by_people(tags).items()):
        line = []
        for a, keys in enumerate(ACTS):
            none = 1.0
            one = 0.0
            for k in keys:
                v = per.get(k)
                if not v:
                    continue
                q = sum(chance(x[0], "boss" in k) for x in v) / len(v)
                one = one * (1 - q) + none * q
                none *= 1 - q
                line.append("%s %.2f (%s) %d%% %ds" % (k, sum(x[0] for x in v) / len(v), " ".join("%.1f" % x[0] for x in v), round(100 * q), sum(x[1] for x in v) / len(v)))
            if all(k in per for k in keys):
                line.append("ACT %d: %d%%, with a spare %d%%" % (a + 1, 100 * none, 100 * (none + one)))
        print("%d people: %s" % (p, " | ".join(line)))


def wipes(tags):
    random.seed(1)
    for p, per in sorted(by_people(tags).items()):
        line = []
        for a, keys in enumerate(ACTS):
            for k in keys:
                v = per.get(k)
                if v:
                    line.append("%s %d%% (%.1f) %ds" % (k, 100 * sum(x[2] > 0 for x in v) / len(v), sum(x[2] for x in v) / len(v), sum(x[1] for x in v) / len(v)))
            if all(k in per for k in keys):
                for spare in (0, 1):
                    ok = sum(sum(random.choice(per[k])[2] for k in keys) <= spare for _ in range(20000))
                    line.append("ACT %d with %d spare: %d%%" % (a + 1, spare, ok / 200))
        print("%d people: %s" % (p, " | ".join(line)))


def law(tags):
    every = [(p, key, *r) for tag in tags for p, key, *r in rows(tag)]
    for name, lo, hi in [("alone", 1, 1), ("two", 2, 2), ("three, four", 3, 4), ("five to eight", 5, 8)]:
        for boss in (False, True):
            r = [x for x in every if lo <= x[0] <= hi and ("boss" in x[1]) == boss]
            if not r:
                continue
            print("%s, %s: %d" % (name, "bosses" if boss else "waves", len(r)))
            for a, b in [(0, .4), (.4, .7), (.7, 1), (1, 1.3), (1.3, 1.6), (1.6, 2), (2, 2.5), (2.5, 3.2), (3.2, 4.5), (4.5, 99)]:
                q = [x for x in r if a <= x[2] < b]
                if q:
                    print("    cost %.1f to %4.1f: %3d times, everybody down in %3d %%, %.2f times each, %3d s" % (a, b, len(q), 100 * sum(x[4] > 0 for x in q) / len(q), sum(x[4] for x in q) / len(q), sum(x[3] for x in q) / len(q)))


def causes(tag, people, only=0):
    took, n, last, downs = defaultdict(Counter), Counter(), defaultdict(Counter), Counter()
    for f in sorted(glob.glob(os.path.join(HERE, "bal_%s_a*_p%d_s*.log" % (tag, people)))):
        recent, blows = [], []
        for line in open(f, encoding="utf-8", errors="replace"):
            m = PHASE.match(line.rstrip("\n"))
            if m and m[1] in "25":
                k = (int(m[2]), m[1])
                n[k] += 1
                if "hurt by" in m[6]:
                    for a, b in re.findall(r"([\w ]+?) (\d+)(?:,|$)", m[6].split("hurt by")[1]):
                        took[k][a.strip()] += int(b)
                downs[k] += len(blows)
                for w in blows:
                    for a, b in w:
                        last[k][a] += b
                blows = []
            elif "everybody down" in line:
                blows.append([x for r in recent[-people:] for x in r])
            elif " down at (" in line:
                recent.append([(a, float(b)) for a, b in re.findall(r"([\w ]+?):(\d+)@-", line.split("crowd")[-1])])
    for k in sorted(took):
        if only and k[0] != only:
            continue
        every = sum(took[k].values()) or 1
        print("wave %d%s, %d runs, everybody down %d times, %.0f health a car: %s" % (k[0], ", BOSS" if k[1] == "5" else "", n[k], downs[k], every / n[k] / people, "  ".join("%s %.0f%%" % (a, 100 * b / every) for a, b in took[k].most_common(9))))
        if downs[k]:
            tt = sum(last[k].values()) or 1
            print("      just before: " + "  ".join("%s %.0f%%" % (a, 100 * b / tt) for a, b in last[k].most_common(7)))


def bosses(snap):
    T = defaultdict(list)
    for f in sorted(glob.glob(os.path.join(HERE, "boss_%s_a*_p*_s*.log" % snap))):
        a, p, s = map(int, re.search(r"_a(\d)_p(\d)_s(\d+)\.log", f).groups())
        t = open(f, encoding="utf-8", errors="replace").read()
        w = len(re.findall("everybody down", t))
        d = len(re.findall(r" down at \(", t))
        last = re.findall(r"(\d+) s: (\w+), (\d+) % left, he has cost (\d+): \{(.*?)\}", t)
        if not last:
            continue
        secs, _, left, cost, by = last[-1]
        h = re.search(r"everybody has: (.*)", t)
        full = [int(x) for x in re.findall(r"(\d+) health", h[1])] if h else [150]
        full = sum(full) / len(full)
        by = {k.strip(): float(v) for k, v in (x.split(":") for x in by.split(","))}
        top = " ".join("%s %.0f" % (k, v) for k, v in sorted(by.items(), key=lambda q: -q[1])[:7])
        done = re.search(r"^ACT .*$", t, re.M) is not None
        print("act %d, %d people, seed %d: %4s s%s, everybody down %d times, %d downs, cost %.1f cars: %s" % (a + 1, p, s, secs, "" if done else ", %s %% left" % left, w, d, int(cost) / p / full, top))
        T[(a, p)].append((int(secs), w, d, int(cost) / p / full))
    for k, v in sorted(T.items()):
        n = len(v)
        print("== act %d, %d people, %d fights: %.0f s, everybody down in %.0f %%, %.1f downs, cost %.2f cars, chance %d %%" % (k[0] + 1, k[1], n, sum(x[0] for x in v) / n, 100 * sum(x[1] > 0 for x in v) / n, sum(x[2] for x in v) / n, sum(x[3] for x in v) / n, 100 * sum(chance(x[3], True) for x in v) / n))


if __name__ == "__main__":
    what, args = sys.argv[1], sys.argv[2:]
    if what == "causes":
        causes(args[0], int(args[1]), int(args[2]) if len(args) > 2 else 0)
    elif what == "bosses":
        bosses(args[0])
    else:
        {"costs": costs, "wipes": wipes, "law": law}[what](args)
