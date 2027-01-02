"""Compares what every copy in net_board.sh had on its screen.  net_board.py logs..."""
import collections, os, re, sys

sums = collections.defaultdict(dict)       # sequence number -> who -> everything on the board
said = collections.defaultdict(lambda: collections.defaultdict(list))
bad = 0
for path in sys.argv[1:]:
    name = os.path.basename(path)[:-4]
    text = open(path, encoding="utf-8", errors="replace").read()
    errors = [l for l in text.splitlines() if re.search(r"ERROR|WARNING|Invalid|Failed", l)]
    shown = re.findall(r"SUMS (\d+)\|(.*)", text)
    for seq, what in shown:
        if sums[int(seq)].get(name, what) != what:
            bad += 1
            print("%s shows two different boards as number %s" % (name, seq))
        sums[int(seq)][name] = what
    print("%-6s %d errors, %d boards | phases %s" % (name, len(errors), len(shown), " ".join(re.findall(r"phase (\d+) wave", text))))
    for e in sorted(set(errors), key=errors.index)[:6]:
        print("      ", errors.count(e), e[:220])
    for l in text.splitlines():
        for kind in ("CROWN", "PAID", "BEST", "VERDICT", "END"):
            m = re.match(r"\S+ %s (.*)" % kind, l)
            if m:
                said[kind][name].append(m[1])
        if re.search(r"JOIN FAILED|SESSION|joined as| done|had enough|LINE CUT|CAME BACK", l):
            print("      ", l[:200])

if not sums:
    print("DIFFERENT: nothing to compare. One of the copies never got going, and the others waited for it. Once more, please.")
    sys.exit(1)
nameless = lambda board: re.sub(r"([| ]\d+):[^:]*:", r"\1::", board)
numbers = compared = 0
for seq in sorted(sums):
    at = sums[seq]
    if "host" not in at:
        bad += 1
        print("board %d was never at the host's: %s" % (seq, sorted(at)))
        continue
    for name, what in at.items():
        if name == "host":
            continue
        compared += 1
        numbers += len(re.findall(r"\d+", what))
        # Somebody who sits down just then does not know the names yet, for a moment.
        if what != at["host"] and not ("::" in what and nameless(what) == nameless(at["host"])):
            bad += 1
            if bad < 12:
                print("board %d at %s's:\n    %s\n  at the host's:\n    %s" % (seq, name, what, at["host"]))
print("%d boards went out, %d were compared with the host's, %d numbers in them" % (len(sums), compared, numbers))
for kind in ("CROWN", "PAID", "BEST", "VERDICT"):
    h = said[kind]["host"]
    print("%s: %d at the host's" % (kind, len(h)), {n: len(v) for n, v in said[kind].items() if n != "host"})
    for name, v in said[kind].items():
        # Whoever was not there all the time has seen fewer, but the same ones in the same order.
        i = 0
        for x in v:
            while i < len(h) and h[i] != x:
                i += 1
            if i == len(h):
                bad += 1
                print("%s was told something else: %s" % (name, x[:300]))
                break
            i += 1
# It only counts if the evening went all the way. One that is lost in its first wave has nothing different in it either.
flag = os.path.join(os.path.dirname(sys.argv[1]), "flag")
came = open(flag, encoding="utf-8").read().split(";") if os.path.exists(flag) else []
for word in "wave1 wave2 wave3 boss fight wave4 over left".split():
    if word not in came:
        bad += 1
        print("it never came to: " + word)
for name in ("late", "latest"):
    if not any(name in at for at in sums.values()):
        bad += 1
        print("%s never saw a board" % name)
print("when it is over, at the host's:")
for x in said["END"]["host"]:
    print("   ", x[:400])
for name, v in said["END"].items():
    if not said["END"]["host"] or v[-1] != said["END"]["host"][-1]:
        bad += 1
        print("%s ends differently: %s" % (name, (v or ["not at all"])[-1][:400]))
print("%d copies were there at the end" % len(said["END"]))
last = sums[max(sums)]
print("the last board:")
for r in last["host"].split("|", 1)[1].split(" "):
    print("   ", r)
for l in open(sys.argv[1].replace(os.path.basename(sys.argv[1]), "host.log"), encoding="utf-8", errors="replace"):
    if re.match(r"host    \S|host VERDICT|host BEST|host CROWN", l):
        print("  ", l.rstrip()[:230])
print("DIFFERENT: %d" % bad)
sys.exit(bad > 0)
