"""Which tests does a change need, and have they passed with exactly these files already? See guard.sh."""
import concurrent.futures as cf, datetime, hashlib, json, os, re, subprocess, sys, time

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
os.chdir(HERE)
NOTE = ".cache/main_folder.txt"
MAIN = open(NOTE, encoding="utf-8").read().strip() if os.path.exists(NOTE) else HERE
BOOK = os.path.join(MAIN, ".cache", "guard")
LOGS = os.path.join(HERE, ".cache", "guard_logs")
FAULT = re.compile(r"^\s*BAD\b|SCRIPT ERROR|Parse Error|CRASHED|timed out, killing|FAILED|DIFFERENT: [1-9]|: [1-9]\d* errors|NOT STARTED|ENDED, |^Traceback|never came to|never saw a board", re.M)


def git(*a: str, text: str | None = None) -> str:
    return subprocess.run(["git", "-c", "core.quotepath=off", *a], input=text, capture_output=True, text=True, encoding="utf-8").stdout


def files() -> dict[str, str]:
    """Every file the game and its tests consist of, without the assets, and what is in it."""
    of = ["--", "game", "tools/dev", ":!game/assets"]
    out = {}
    for line in git("ls-files", "-s", *of).splitlines():
        head, path = line.split("\t", 1)
        out[path] = head.split()[1]
    touched = sorted(set(git("ls-files", "-m", "-o", "-d", "--exclude-standard", *of).splitlines()))
    there = [p for p in touched if os.path.isfile(p)]
    for p in touched:
        out.pop(p, None)
    out.update(zip(there, git("hash-object", "--stdin-paths", text="\n".join(there) + "\n").split()))
    return out


def tests() -> dict[str, dict]:
    out = {}
    for f in sorted(os.listdir("tools/dev")):
        if not f.endswith((".gd", ".sh")) or f == "guard.sh":
            continue
        with open("tools/dev/" + f, encoding="utf-8", errors="replace") as h:
            m = re.search(r"^#+ GUARDS (.+?) :: ?(.*)$", h.read(4000), re.M)
        if m:
            out[f.rsplit(".", 1)[0] if f.endswith(".gd") else f] = {"file": f, "watch": m[1].split(), "how": m[2].split()}
    return out


def digest(t: dict, have: dict[str, str]) -> str:
    paths = tuple("game/" + w for w in t["watch"])
    own = "tools/dev/" + t["file"]
    mine = [p + have[p] for p in sorted(have) if p.startswith(paths) or p.startswith(own)]
    return hashlib.sha1("\n".join(mine + t["how"]).encode()).hexdigest()


def book(name: str) -> dict:
    try:
        return json.load(open(os.path.join(BOOK, name + ".json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {"good": {}, "secs": 0}


def run(name: str, t: dict, key: str) -> tuple[bool, str]:
    how, env = list(t["how"]), dict(os.environ)
    if t["file"].endswith(".gd"):
        first = ["-t", how.pop(how.index("-t") + 1)] if "-t" in how else []
        how = [h for h in how if h != "-t"]
        if "window" in how:
            how.remove("window")
            first += ["-r", "1280x720"]
        else:
            env["GODOT_ARGS"] = "--headless --fixed-fps 120"
        cmd = ["sh", "tools/dev/run.sh", *first, "tools/dev/" + t["file"], *how]
    else:
        cmd = ["sh", "tools/dev/" + t["file"], *how]
    t0 = time.time()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    said = r.stdout.decode("utf-8", "replace")
    log = os.path.join(LOGS, name + ".txt")
    with open(log, "w", encoding="utf-8") as h:
        h.write(said)
    faults = [l.strip()[:200] for l in said.splitlines() if FAULT.search(l)]
    good = not faults and len(said) > 20
    secs = time.time() - t0
    b = book(name)
    if good:
        b["good"][key] = datetime.datetime.now().strftime("%d %b %H:%M")
        b["good"] = dict(list(b["good"].items())[-40:])
    b["secs"] = round(secs)
    json.dump(b, open(os.path.join(BOOK, name + ".json"), "w", encoding="utf-8"), indent=1)
    lines = "  %-5s %-16s %4.0f s" % ("good" if good else "BAD", name, secs)
    if not good:
        lines += "   " + os.path.relpath(log, HERE).replace("\\", "/") + "".join("\n          " + f for f in faults[:6] or ["said nothing"])
    print(lines, flush=True)
    return good, name


def main() -> int:
    os.makedirs(BOOK, exist_ok=True)
    os.makedirs(LOGS, exist_ok=True)
    asked = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = {a for a in sys.argv[1:] if a.startswith("--")}
    have, all_ = files(), tests()
    asked = [a + ".sh" if a not in all_ and a + ".sh" in all_ else a for a in asked]
    for a in asked:
        if a not in all_:
            print("no test called %s watches over anything. There are: %s" % (a, " ".join(all_)))
            return 2
    due, rest = [], []
    for name, t in all_.items():
        key = digest(t, have)
        b = book(name)
        if asked and name not in asked:
            continue
        if key in b["good"] and "--again" not in opts:
            rest.append("%s (%s)" % (name, b["good"][key]))
        else:
            due.append((name, t, key, b["secs"]))
    if rest:
        print("passed with exactly these files: " + ", ".join(rest))
    if not due:
        print("nothing to run")
        return 0
    due.sort(key=lambda d: -d[3])
    if "--run" not in opts and not asked:
        print("to run: " + ", ".join("%s%s" % (d[0], " %d s" % d[3] if d[3] else "") for d in due))
        return 0
    # Those with several copies of the game go one after the other, the rest stands in the waiting line of hidden_run.
    bad = []
    with cf.ThreadPoolExecutor(3) as some, cf.ThreadPoolExecutor(1) as one:
        for f in [(one if d[1]["file"].endswith(".sh") else some).submit(run, d[0], d[1], d[2]) for d in due]:
            good, name = f.result()
            if not good:
                bad.append(name)
    print("%d run, %d bad%s" % (len(due), len(bad), ": " + " ".join(bad) if bad else ""))
    return len(bad)


sys.exit(main())
