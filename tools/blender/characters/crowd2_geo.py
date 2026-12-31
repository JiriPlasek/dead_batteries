"""Geometry of the crowd of acts 2 and 3. Blender: bash run_blender.sh crowd2_geo.py grey [...]
The visitors come out of alien_sculpt.py, the soldiers out of MakeHuman."""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crowd_geo import *  # noqa
from lib import charts, creature as cr  # noqa


def sculpt(cid):
    d = pickle.load(open(WORK / ("sculpt_%s.pkl" % cid), "rb"))
    P = dict(d["parts"])
    P["body"] = P.pop("skin")
    P["body"].name = "body"
    P["body"].hide[:] = False
    return d, P, d["J"], d["T"]


def out_of(b, o, d):
    """Where a ray from inside leaves the body."""
    r = props._ray([b], np.asarray(o, float), norm(np.asarray(d, float))[None])[0]
    return np.asarray(o, float) + norm(np.asarray(d, float)) * r


def low_parts(items):
    """[(name, shape, triangles, [high], uv scale, options)]: like crowd_geo.finish, for sculpts: tidies the mesh first,
    reduces it with a given importance and cuts it into charts. options: neat, imp, charts (limit, smallest), scale (per face fn)."""
    low, high, sc = [], {}, {}
    for name, shape, budget, hi, s, o in items:
        q = shape
        if o.get("neat"):
            q = lowpoly.neat(q)
            if callable(o.get("imp")):
                o["imp"] = o["imp"](q)
        p = lowpoly.decimate(q, budget, B, o.get("imp"))
        p.name = name
        if o.get("charts"):
            p.chart = charts.charts(p, *o["charts"])
        fc = p.fcenters()
        p.face_scale = (o["scale"](p, fc) if o.get("scale") else np.ones(len(p.lt))) * np.where(fc[:, 2] < 0.03, 0.75, 1.0)
        low.append(p)
        if hi:
            high[name] = hi
        sc[name] = s
    return low, high, sc


def finish2(cid, J, T, items, extra=None, ao_dist=0.35, smart=(), limit=5000):
    low, high, sc = low_parts(items)
    total = sum(p.ntris() for p in low)
    print("  budget:", " ".join("%s %d" % (p.name, p.ntris()) for p in low), "=", total)
    print("  charts:", " ".join("%s %d" % (p.name, p.chart.max() + 1) for p in low if getattr(p, "chart", None) is not None))
    assert total <= limit, "%s is over the triangle budget" % cid
    crowd.finish_geometry(cid, low, high, J, T, sc, smart=smart, ao_dist=ao_dist, extra=extra, tight=True)


# ================================================================ grey
def geo_grey(cid="grey"):
    d, P, J, T = sculpt(cid)
    b = P["body"]
    # ---- on the body, while the hand is still open
    tors = [select(b, vmask=bw(b, *TORSO) > 0.55)]
    zh = 0.760
    belt, _ = props.strap("belt", tors, (0, 0, zh), (0, 0.10, 1), 0.030, 0.0035, 20, thickness=0.006)
    props.copy_weights(belt, b, only=["Hips", "Spine"])
    a, c = np.array([0.058, 0.0, 1.128]), np.array([-0.078, 0.0, zh + 0.012])  # over his right shoulder, down to the left hip
    band, _ = props.strap("belt", tors, 0.5 * (a + c), np.cross([0, 1, 0], c - a), 0.026, 0.0035, 24, thickness=0.006)
    props.copy_weights(band, b, only=list(TORSO))
    buckle = props.move(props.box("gun", (0.040, 0.010, 0.036), 0.006, "Hips"), None, out_of(b, (0, 0, zh), (0, 1, 0.05)) + [0, 0.010, 0])
    props.copy_weights(buckle, b, only=["Hips", "Spine"], rigid=True)
    pack_, cells = props.power_pack()
    back = out_of(b, (0, 0, 1.020), (0, -1, 0))
    R = np.array([[1, 0, 0], [0, np.cos(0.10), -np.sin(0.10)], [0, np.sin(0.10), np.cos(0.10)]])
    pack_, cells = (props.move(q, R, back + [0, 0.004, 0]) for q in (pack_, cells))
    # ---- tag on the toe of whoever was on the table
    toe = J["LeftToes"] + CR_("LeftToes") @ np.array([0.0195, 0.030, 0.0])
    f = CR_("LeftToes")
    ring = np.array([toe + 0.0125 * (np.cos(t) * f[:, 0] + np.sin(t) * np.array([0, 0, 1.0])) + f[:, 1] * 0.002 * np.sin(3 * t) for t in np.arange(7) / 6 * 2 * np.pi])
    string = props.tube("tag", ring, 0.0013, 3, "LeftToes", (0.5, 0.45, 0.35), False)
    tag = props.card("tag", 0.040, 0.066, "LeftToes", bend=0.010)
    F = frame(norm(f[:, 1] * 0.45 + f[:, 0] * 0.90), np.cross([0, 0, 1.0], -norm(f[:, 1] * 0.45 + f[:, 0] * 0.90)))
    if F[2, 2] < 0:
        F = F * [-1, 1, -1]
    tag = props.merge("tag", string, props.move(tag, F, toe + F[:, 1] * 0.012 + [0, 0, 0.004]))
    # ---- gun in the hand
    gun, cell = props.plasma_pistol()
    g = anim.finger_pose(per_finger={"Index": (34, 62, 34), "Middle": (54, 80, 46), "Ring": (58, 80, 46), "Little": (58, 80, 46)}, spread=0.3, thumb=(14, 26, 30))
    ex = holding(P, J, T, "Right", g, "Weapon", {"gun": gun, "cell_g": cell}, pitch=14, fwd=0.066, out=0.021)

    def imp(q):
        head = smoothstep(1.215, 1.27, q.co[:, 2])
        hand = bw(q, *["%s%s" % (s, k) for s in ("Left", "Right") for k in ("Hand", "Thumb*", "Index*", "Middle*", "Ring*")])
        return np.clip(0.30 + 0.10 * head + 0.45 * np.maximum(q.extra["lid"], q.extra["mouth"]) + 0.36 * hand + 0.18 * bw(q, "LeftToes", "RightToes"), 0, 0.92)
    scale = lambda p, fc: 1.0 + 0.75 * smoothstep(1.20, 1.28, fc[:, 2]) - 0.15 * smoothstep(0.70, 0.60, fc[:, 2])
    rig_ = {"gun": "Weapon", "cell_g": "Weapon"}
    finish2(cid, J, T, [("skin", b, 3900, [b], 1.0, dict(neat=True, imp=imp, charts=(74, 0.0008), scale=scale)), ("eyes", low_eyes(d), 130, None, 1.5, {}),
                        ("belt", props.merge("belt", belt, band), 180, None, 0.75, {}), ("pack", pack_, 130, None, 0.9, {}), ("cells", rename(cells, "cells"), 40, None, 0.8, {}),
                        ("tag", tag, 60, None, 1.5, {}), ("gun", P["gun"], 380, None, 1.0, {}), ("cell_g", P["cell_g"], 20, None, 0.9, {}), ("buckle", rename(buckle, "buckle"), 30, None, 0.9, {})],
            smart=("gun", "pack", "tag", "belt", "eyes", "buckle", "cells", "cell_g"), extra={"bones": [ex], "rigid": rig_, "locked": ["RightFingers", "RightThumb"], "sculpt": {k: d[k] for k in ("eyes", "dims", "mouth")}})


def CR_(n):
    return anim.CR[HI[n]]


def rename(p, name):
    q = p.copy()
    q.name = name
    return q


def low_eyes(d, rings=3, n=12):
    from alien_sculpt import almond
    ps = [almond(d["eyes"][s][0], d["eyes"][s][1], *d["dims"], rings=rings, n=n) for s in ("Left", "Right")]
    return cr.rigid(props.merge("eyes", *ps), "Head")


if __name__ == "__main__":
    mh.init()
    for i in sys.argv[sys.argv.index("--") + 1:]:
        t = time.time()
        print("==", i)
        globals()["geo_" + i]()
        print(i, "geometry done in %.1fs" % (time.time() - t), flush=True)
