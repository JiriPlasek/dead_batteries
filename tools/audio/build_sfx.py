"""Builds every sound effect: game/assets/audio/sfx/<id>_<n>.wav (loops .ogg) and game/audio/sfx.json.
Run:  python -I tools/audio/build_sfx.py            everything
      python -I tools/audio/build_sfx.py jump zap   only these ids (the rest of sfx.json is kept)
      python -I tools/audio/build_sfx.py --mix      only recompute "db" after changing the mix column
"""
import concurrent.futures
import glob
import json
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
import sfxlib  # noqa: E402

OUT = os.path.join(dsp.ROOT, "game", "assets", "audio", "sfx")
JSON = os.path.join(dsp.ROOT, "game", "audio", "sfx.json")
USED = os.path.join(dsp.HERE, "sfx_used.json")
PARTS = ["sfx_car", "sfx_guns", "sfx_enemies", "sfx_rewards", "sfx_fight", "sfx_room", "sfx_brawl", "sfx_landlord", "sfx_fear", "sfx_dustin", "sfx_happy", "sfx_hard"]


PARTS.append("sfx_counter")
PARTS.append("sfx_till")
PARTS.append("sfx_pads")
PARTS.append("sfx_flyers")
PARTS.append("sfx_down")
PARTS.append("sfx_rats")
PARTS.append("sfx_duster")
PARTS.append("sfx_inspection")
PARTS.append("sfx_intern")
PARTS.append("sfx_small")
PARTS.append("sfx_tins")
PARTS.append("sfx_moth")


def recipes():
    for p in PARTS:
        if os.path.exists(os.path.join(dsp.HERE, p + ".py")):
            __import__(p)
    return sfxlib.REG


def one(id):
    m = recipes()[id]
    dsp.used.clear()
    try:
        vs = m["fn"]()
        done = []
        for i, x in enumerate(vs):
            y = x if id == "happy_tune" else sfxlib.finish(x, m)
            if id in ("inspect_charge", "mower_down"):
                import numpy as np
                y = np.pad(y, (0, len(x)-len(y)))
                if id == "inspect_charge":
                    y[-dsp.SR//10:] = 0
            if id in ("happy_bell", "neon_on", "neon_off"):
                # Restore the scheduled release after trimming inaudible tails.
                import numpy as np
                y = np.pad(y, (0, len(x)-len(y)))
            if id in ("inspect_shot", "mower_cut"):
                import numpy as np
                # Preserve the initial crack above the sustained impact.
                y[:220] *= np.linspace(1.8, 1, 220)
                y *= .89 / np.max(np.abs(y))
            if m["rel"]:
                y = y * dsp.g(m["rel"][i])
            vorbis = m["loop"] and id != "happy_tune"
            name = "%s_%d.%s" % (id, i + 1, "ogg" if vorbis else "wav")
            path = os.path.join(OUT, name)
            if vorbis:
                dsp.write_ogg(path, y, m["q"] or 5.0)
            else:
                dsp.write_wav(path, y)
            done.append((name, dsp.loud_mean(y) if m["loop"] else dsp.loud(y), dsp.peak_db(y), len(y) / dsp.SR))
        for f in glob.glob(os.path.join(OUT, id + "_*.*")):
            b = os.path.basename(f)
            stem = b.rsplit(".", 1)[0]
            if stem.rsplit("_", 1)[0] == id and stem.rsplit("_", 1)[1].isdigit() and b not in [d[0] for d in done]:
                os.remove(f)  # a variation that no longer exists
                if os.path.exists(f + ".import"):
                    os.remove(f + ".import")
        return id, done, sorted(dsp.used), None
    except Exception:  # noqa: BLE001
        return id, [], [], traceback.format_exc()


def load_json(path):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    reg = recipes()
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    ids = []
    for a in args or list(sfxlib.ORDER):
        hits = [i for i in sfxlib.ORDER if i == a or (a.endswith("*") and i.startswith(a[:-1]))]
        if not hits:
            print("no recipe:", a)
        ids += hits
    out = load_json(JSON)
    used = load_json(USED)
    info = load_json(os.path.join(dsp.WORK, "sfx_info.json"))
    if "--mix" not in sys.argv:
        with concurrent.futures.ProcessPoolExecutor(max_workers=min(10, max(1, len(ids)))) as pool:
            for id, done, src, err in pool.map(one, ids):
                if err:
                    print("FAILED", id, err)
                    continue
                info[id] = done
                used[id] = src
                print("%-22s %s" % (id, "  ".join("%.2fs %.0f/%.0f" % (d[3], d[1], d[2]) for d in done)))
    for id in sfxlib.ORDER:
        # A thread can inherit measurements from another revision. A targeted
        # build must leave every unrelated mix setting in the manifest alone.
        if id not in info or (args and id not in ids):
            continue
        m = reg[id]
        mean = sum(d[1] for d in info[id]) / len(info[id])
        out[id] = {"files": ["res://assets/audio/sfx/" + d[0] for d in info[id]], "db": round(m["mix"] - mean, 1), "pitch_var": m["pitch_var"],
                   "max_voices": m["voices"], "range_m": m["range_m"], "bus": m["bus"], "loop": m["loop"]}
    beds = {k: v for k, v in out.items() if k.startswith("amb_")}  # written by build_ambience.py
    order = list(out) if args else sfxlib.ORDER
    out = {k: out[k] for k in order if k in out and k not in beds}
    out.update(beds)
    json.dump(info, open(os.path.join(dsp.WORK, "sfx_info.json"), "w"))
    with open(USED, "w", encoding="utf-8", newline="\n") as f:
        json.dump(used if args else {k: used[k] for k in sfxlib.ORDER if k in used}, f, indent=0)
    os.makedirs(os.path.dirname(JSON), exist_ok=True)
    with open(JSON + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join("%s: %s" % (json.dumps(k), json.dumps(v)) for k, v in out.items()) + "\n}\n")
    os.replace(JSON + ".tmp", JSON)
    print(len(out), "ids in sfx.json,", sum(len(v["files"]) for v in out.values()), "files")


if __name__ == "__main__":
    main()
