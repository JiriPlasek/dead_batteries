"""What the tests have cost: reads .cache/runs.tsv, which hidden_run.exe writes.
  .cache/venv/Scripts/python.exe -X utf8 tools/dev/runs.py [hours, 3 if nothing is said]"""
import collections, datetime, os, sys

here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
note = os.path.join(here, ".cache", "main_folder.txt")
main = open(note, encoding="utf-8").read().strip() if os.path.exists(note) else here
since = datetime.datetime.now() - datetime.timedelta(hours=float(sys.argv[1]) if len(sys.argv) > 1 else 3)
by = [collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0, 0]) for _ in range(2)]
for line in open(os.path.join(main, ".cache", "runs.tsv"), encoding="utf-8", errors="replace"):
    c = line.rstrip("\n").split("\t")
    if len(c) < 8 or datetime.datetime.fromisoformat(c[0]) < since:
        continue
    for table, key in ((by[0], c[1][:34]), (by[1], c[7].split(" ")[0][:34])):
        row = table[key]
        row[0] += 1
        for k in range(3):
            row[k + 1] += float(c[3 + k]) / 60
        row[4] += c[6] == "124"
for table, what in zip(by, ("copy", "test")):
    print("%-34s %5s %8s %8s %10s %9s   minutes" % (what, "runs", "waited", "took", "processor", "timed out"))
    for k, v in sorted(table.items(), key=lambda x: -x[1][3])[:25]:
        print("%-34s %5d %8.0f %8.0f %10.0f %9d" % (k, *v))
    print()
