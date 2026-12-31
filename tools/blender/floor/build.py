"""Builds the things of Act 3.

  bash tools/blender/characters/run_blender.sh C:/.../tools/blender/floor/build.py track_curve board      these
  ... all          everything          ... track          a module stands for all it makes
Env GREY=1: plain colours, final driving surface. FLOOR_OUT: build somewhere else.
"""
import importlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fk          # noqa: E402
import kit          # noqa: E402

MODULES = ["track", "player", "fan", "books", "card", "ply", "wood", "pan", "shoe", "crock", "power", "tools", "media", "litter", "finds"]


def modules():
    for n in MODULES:
        if os.path.exists(os.path.join(fk.HERE, n + ".py")):
            yield importlib.import_module(n)


def module_for(sid):
    for m in modules():
        if sid in m.IDS:
            return m
    raise SystemExit("no builder for " + sid)


def main(argv):
    ids = [a for a in argv if not a.startswith("--")]
    if ids == ["all"]:
        ids = [i for m in modules() for i in m.IDS]
    else:
        ids = [j for i in ids for j in (next((m.IDS for m in modules() if m.__name__ == i), None) or [i])]
    log = os.path.join(kit.ROOT, ".cache", "floor", "report.json")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    for sid in ids:
        t = time.time()
        kit.reset()
        rep = module_for(sid).BUILD(sid).finish()
        rep["seconds"] = round(time.time() - t, 1)
        d = json.load(open(log)) if os.path.exists(log) else {}
        d[sid] = rep
        json.dump(d, open(log, "w"), indent=1)


if __name__ == "__main__" and "--" in sys.argv:
    main(sys.argv[sys.argv.index("--") + 1:])
