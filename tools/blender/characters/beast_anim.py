"""Clips of everything on more than two legs, and the export. venv: python beast_anim.py skitterer [...]   (after beast_paint.py)
A new set_<id>(R, skin) returns {clip: (Clip, {"event_s" | "speed_mps": ...})}."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import beast, crowd
from lib.beast import Clip, Legs, blend, hold, late, level, pendulum, rv, stand_on, track, wave
from beast_geo_shapes import FOLD

LOOPS = ("idle", "walk", "run", "aim", "fly", "cling")
V = lambda *a: np.array(a, float)
col = lambda *a: np.stack(np.broadcast_arrays(*a), -1)
SIDE = {"L": -1.0, "R": 1.0}


def ev(f):
    return {"event_s": round(f / 30, 3)}


def goes(stride, duty, n):
    return {"speed_mps": round(beast.ground_speed(stride, duty, n), 2)}


def chain(c, bones, pitch, yaw, lag=2.0, grow=0.25, loop=False, roll=None):
    """Tails and necks: the same swing in every link, each a little later and wider."""
    n = len(c)
    pitch, yaw = np.broadcast_to(np.asarray(pitch, float), n), np.broadcast_to(np.asarray(yaw, float), n)
    for i, b in enumerate(bones):
        k = 1 + grow * i
        c.turn(b, col(late(pitch, lag * i, loop) * k, 0 * pitch, late(yaw, lag * i, loop) * k))
    return c


# ================================================================ skitterer
SK = {s[0] + a: ("%s%s" % (s, u), "%s%s" % (s, l), "%s%s" % (s, f)) for s in ("Left", "Right") for a, u, l, f in (("F", "UpperArm", "LowerArm", "Hand"), ("M", "MidUpper", "MidLower", "MidTip"), ("H", "UpperLeg", "LowerLeg", "Foot"))}
TAIL = ("Tail1", "Tail2", "Tail3")


def jaws(c, a):
    """The two halves of the lower jaw swing out and down like a door: 0 shut, 1 wide open."""
    a = np.broadcast_to(np.asarray(a, float).reshape(-1, 1), (len(c), 1))
    c.turn("RightJaw", a * [-27, 0, -21])
    c.turn("LeftJaw", a * [-27, 0, 21])
    return c


def one(x):
    return np.asarray(x)[:, 0]


def set_skitterer(R, skin):
    lg = Legs(R, SK)
    out = {}
    lead = lambda c, loop, **k: pendulum(c, "Lead", 0.26, loop, 2.2, **{**dict(floor=0.012, most=95), **k})
    # ---- idle: listens, points its head about like a bird, chatters, tries the ground
    n = 97
    c = Clip(R, n)
    b = wave(n, 3)
    c.move(col(0.014 * wave(n, 1), 0.010 * wave(n, 1, 0.25), -0.035 + 0.005 * b))
    c.turn("Hips", col(1.2 * wave(n, 1, 0.1), 1.8 * wave(n, 1), 1.6 * wave(n, 1, 0.3)))
    c.turn("Chest", col(-2.0 + 1.3 * b, 0 * b, 2.2 * wave(n, 1, 0.6)))
    look = track(n, (0, [0, 0, 0]), (11, [0, 0, 0]), (16, [5, 0, 27]), (36, [7, -4, 25]), (41, [-6, 21, 5]), (57, [-4, 25, 3]), (62, [-13, -7, -17]), (80, [-12, -5, -19]), (87, [0, 0, 0]), (96, [0, 0, 0]))
    level(c, "Neck", look * 0.45, 0.9)
    level(c, "Head", look, 1.0)
    jaws(c, one(track(n, (0, .05), (39, .05), (43, .50), (45, .22), (48, .62), (50, .25), (53, .60), (56, .24), (59, .48), (64, .06), (96, .05))))
    chain(c, TAIL, 4 * wave(n, 2, 0.2), 9 * wave(n, 1, 0.1) + 3 * wave(n, 3), 5, 0.35, True)
    paw = track(n, (0, [0, 0, 0]), (63, [0, 0, 0]), (67, [0, .05, .075]), (70, [0, .06, 0]), (75, [0, -.10, 0]), (78, [0, .04, .07]), (81, [0, .05, 0]), (86, [0, -.09, 0]), (90, [0, -.02, .035]), (94, [0, 0, 0]), (96, [0, 0, 0]))
    for k in SK:
        lg.put(c, k, paw if k == "RF" else 0 * paw, one(track(n, (0, 0), (63, 0), (67, -22), (70, 12), (75, -14), (78, -24), (81, 12), (86, -12), (94, 0))) if k == "RF" else 0.0)
    out["idle"] = (lead(c, True).close(), {})
    # ---- walk: three legs down, three in the air
    n, duty = 13, 0.56
    st = 1.5 * (n - 1) / 30 * duty
    c = Clip(R, n)
    c.move(col(0.006 * wave(n, 1, 0.25), 0 * wave(n), -0.050 + 0.007 * wave(n, 2, 0.1)))
    c.turn("Hips", col(1.0 * wave(n, 2, 0.3), 2.2 * wave(n, 1, 0.2), 3.0 * wave(n, 1)))
    c.turn("Spine", col(0 * wave(n), 0 * wave(n), -3.0 * wave(n, 1)))
    c.turn("Chest", col(-3 + 0 * wave(n), -2.0 * wave(n, 1, 0.2), -3.0 * wave(n, 1)))
    level(c, "Neck", (-7, 0, 0), 0.7)
    level(c, "Head", (-3, 0, 0), 0.9)
    jaws(c, 0.10 + 0.05 * wave(n, 2))
    chain(c, TAIL, 2 * wave(n, 2, 0.1), 8 * wave(n, 1, 0.55), 1.5, 0.35, True)
    lg.gait(c, {"LF": 0.0, "RM": 0.02, "LH": 0.04, "RF": 0.5, "LM": 0.52, "RH": 0.54}, st, duty, {k: 0.070 if k[1] == "F" else 0.055 for k in SK}, 12, -26, {k: (-0.02 * SIDE[k[0]], 0.02, 0) for k in SK})
    out["walk"] = (lead(c, True).close(), goes(st, duty, n))
    # ---- run: a gallop with six legs, back to front, then a moment in the air
    n, duty = 17, 0.26
    st = 5.0 * (n - 1) / 30 * duty
    t = np.arange(n) / (n - 1)
    cosat = lambda a: np.cos(2 * np.pi * (t - a))
    c = Clip(R, n)
    E = cosat(0.42)     # +1 stretched, -1 gathered
    c.move(col(0 * t, 0.02 * cosat(0.2), -0.075 + 0.034 * cosat(0.95)))
    c.turn("Hips", col(1.0 + 7.0 * cosat(0.30) - 8.0 * E, 2.0 * cosat(0.1), 2.5 * cosat(0.2)))
    c.turn("Spine", col(8.0 * E, 0 * t, -2.0 * cosat(0.2)))
    c.turn("Chest", col(8.0 * E, -2.0 * cosat(0.1), -1.5 * cosat(0.3)))
    level(c, "Neck", (-10, 0, 0), 0.65)
    level(c, "Head", col(-5 + 3 * cosat(0.7), 0 * t, 0 * t), 0.88)
    jaws(c, 0.26 + 0.10 * cosat(0.8))
    c.turn("Tail1", (-6, 0, 0))
    chain(c, TAIL, 9 * cosat(0.55), 4 * cosat(0.1), 2.0, 0.30, True)
    lg.gait(c, {"RH": 0.0, "LH": 0.07, "RM": 0.26, "LM": 0.33, "RF": 0.52, "LF": 0.59}, st, duty, {k: {"F": 0.17, "M": 0.13, "H": 0.16}[k[1]] for k in SK}, 20, -46,
            {k: (-0.09 * SIDE[k[0]], {"F": 0.07, "M": 0.0, "H": 0.08}[k[1]], 0) for k in SK})
    out["run"] = (lead(c, True).close(), goes(st, duty, n))

    # ---- attack: down, open, gone. The game takes over with `jump` when the feet leave the ground
    def lunge(n):
        c = Clip(R, n)
        c.move(track(n, (0, [0, 0, -.035]), (7, [0, -.14, -.205]), (9, [0, -.13, -.20]), (12, [0, .15, .05]), (16, [0, .24, .16]), (21, [0, .20, -.03]), (24, [0, .17, -.13]), (31, [0, .04, -.05]), (36, [0, 0, -.035])))
        c.turn("Hips", track(n, (0, [0, 0, 0]), (7, [5, 0, 0]), (9, [8, 0, 0]), (12, [24, 0, 0]), (16, [8, 0, 0]), (21, [-12, 0, 0]), (25, [-5, 0, 0]), (33, [0, 0, 0])))
        c.turn("Spine", track(n, (0, [0, 0, 0]), (8, [-7, 0, 0]), (12, [6, 0, 0]), (17, [2, 0, 0]), (22, [-6, 0, 0]), (33, [0, 0, 0])))
        c.turn("Chest", track(n, (0, [-2, 0, 0]), (8, [-8, 0, 0]), (12, [8, 0, 0]), (17, [0, 0, 0]), (22, [-6, 0, 0]), (33, [-2, 0, 0])))
        aim = track(n, (0, [0, 0, 0]), (8, [6, 0, 0]), (12, [16, 0, 0]), (16, [2, 0, 0]), (18, [-14, 0, 0]), (23, [-6, 0, 0]), (33, [0, 0, 0]))
        level(c, "Neck", aim * 0.7 - [4, 0, 0], 0.8)
        level(c, "Head", aim, 0.95)
        jaws(c, one(track(n, (0, .05), (4, .32), (8, .60), (11, 1.15), (15, 1.2), (17, .02), (19, .02), (23, .30), (31, .05))))
        chain(c, TAIL, one(track(n, (0, 0), (7, -19), (12, 10), (17, -8), (24, 7), (33, 0))), 0, 2, 0.35)
        return c
    n = 37
    c = lunge(n)
    for k in SK:
        s = SIDE[k[0]]
        p = {"F": track(n, (0, [0, 0, 0]), (8, [0, 0, 0]), (10, [0, .10, .16]), (12, [-.10 * s, .36, .40]), (16, [-.12 * s, .44, .24]), (20, [-.03 * s, .22, 0]), (25, [0, .16, 0]), (29, [0, .08, .06]), (33, [0, 0, 0])),
             "M": track(n, (0, [0, 0, 0]), (10, [0, 0, 0]), (12, [0, -.05, .05]), (16, [0, .12, .20]), (21, [0, .16, 0]), (27, [0, .12, 0]), (31, [0, .05, .05]), (35, [0, 0, 0])),
             "H": track(n, (0, [0, 0, 0]), (11, [0, 0, 0]), (13, [0, -.10, .08]), (17, [0, -.05, .24]), (22, [0, .14, 0]), (29, [0, .12, 0]), (33, [0, .05, .05]), (36, [0, 0, 0]))}[k[1]]
        a = {"F": track(n, (0, 0), (8, 0), (12, 46), (16, 38), (20, 8), (30, -10), (34, 0)), "M": track(n, (0, 0), (10, 0), (14, -25), (20, 8), (31, -12), (35, 0)), "H": track(n, (0, 0), (9, 0), (12, -28), (15, -48), (21, 10), (32, -12), (36, 0))}[k[1]]
        lg.put(c, k, p, one(a))
    out["attack"] = (lead(c, False), ev(12))
    at12 = c.frames(np.full(49, 12))
    # ---- jump: airborne from any start; begins like the attack at the moment it leaves the ground
    n = 49
    c = Clip(R, n)
    f = np.arange(n)
    wob = lambda a, p, q=9.0: a * np.sin(2 * np.pi * (f / q + p))
    c.move(track(n, (0, [0, .15, .05]), (12, [0, .15, .05]), (20, [0, .10, .08]), (34, [0, .02, .05]), (48, [0, 0, .02])))
    c.turn("Hips", track(n, (0, [24, 0, 0]), (12, [24, 0, 0]), (18, [13, 0, 0]), (25, [2, 0, 0]), (34, [-6, 0, 0]), (44, [-9, 0, 0])))
    c.turn("Spine", track(n, (0, [6, 0, 0]), (12, [6, 0, 0]), (18, [9, 0, 0]), (30, [2, 0, 0]), (42, [-5, 0, 0])))
    c.turn("Chest", track(n, (0, [8, 0, 0]), (12, [8, 0, 0]), (18, [8, 0, 0]), (30, [2, 0, 0]), (42, [-4, 0, 0])))
    aim = track(n, (0, [16, 0, 0]), (12, [16, 0, 0]), (20, [9, 0, 0]), (34, [-2, 0, 0]), (46, [-8, 0, 0]))
    level(c, "Neck", aim * 0.7 - [4, 0, 0], 0.8)
    level(c, "Head", aim, 0.95)
    jaws(c, 1.15 + wob(0.07, 0.2, 5.0))
    chain(c, TAIL, one(track(n, (0, 10), (12, 10), (18, -4), (30, -9), (44, 3))) + wob(3, 0), wob(4, 0.3, 13), 2, 0.35)
    for k in SK:
        s = SIDE[k[0]]
        ph = {"LF": 0, "RF": .3, "LM": .55, "RM": .8, "LH": .2, "RH": .6}[k]
        w = col(wob(.012, ph), wob(.020, ph + .2), wob(.020, ph + .5))
        p = {"F": track(n, (0, [-.09, .25, .22]), (12, [-.09, .25, .22]), (18, [-.09, .44, .36]), (30, [-.08, .45, .36]), (42, [-.05, .36, .25]), (48, [-.03, .33, .22])),
             "M": track(n, (0, [0, -.06, .0]), (12, [0, -.06, .0]), (18, [.05, -.16, .17]), (30, [.03, .02, .22]), (42, [0, .14, .14])),
             "H": track(n, (0, [0, -.16, -.04]), (12, [0, -.16, -.04]), (17, [-.08, -.33, .10]), (27, [-.08, -.27, .20]), (37, [-.04, .02, .22]), (45, [0, .12, .08]))}[k[1]] * [s, 1, 1]
        a = {"F": track(n, (0, 46), (12, 46), (18, 58), (30, 48), (42, 22)), "M": track(n, (0, -20), (12, -20), (20, -34), (34, -8), (42, 10)), "H": track(n, (0, -30), (12, -30), (18, -66), (28, -56), (38, -24), (46, 8))}[k[1]]
        lg.tuck(c, k, lg.tip[k] + p + w * smoothstep(12, 18, f)[:, None], one(a))
    c = blend(at12, c, smoothstep(12, 17, f))
    out["jump"] = (lead(c, False, floor=None), {})
    # ---- hit
    n = 16
    c = Clip(R, n)
    c.move(track(n, (0, [0, 0, -.035]), (3, [-.05, -.11, -.10]), (8, [-.02, -.06, -.07]), (15, [0, 0, -.035])))
    c.turn("Hips", track(n, (0, [0, 0, 0]), (3, [8, -8, 8]), (8, [-2, 3, 3]), (15, [0, 0, 0])))
    c.turn("Chest", track(n, (0, [-2, 0, 0]), (3, [9, -6, 10]), (8, [-5, 2, 0]), (15, [-2, 0, 0])))
    c.turn("Neck", track(n, (0, [0, 0, 0]), (3, [14, 0, 14]), (7, [-8, 0, -5]), (15, [0, 0, 0])))
    c.turn("Head", track(n, (0, [2, 0, 0]), (3, [20, -16, 16]), (6, [-6, 8, -10]), (10, [2, -4, 2]), (15, [2, 0, 0])))
    jaws(c, one(track(n, (0, .05), (3, .85), (6, .30), (9, .42), (15, .05))))
    chain(c, TAIL, one(track(n, (0, 0), (4, 14), (9, -5), (15, 0))), one(track(n, (0, 0), (4, -14), (9, 6), (15, 0))), 1, 0.3)
    for k in SK:
        p = track(n, (0, [0, 0, 0]), (3, [-.06, -.08, .17]), (7, [-.05, -.05, 0]), (11, [-.02, -.02, .03]), (15, [0, 0, 0])) if k == "RF" else track(n, (0, [0, 0, 0]), (3, [-.02, -.05, 0]), (9, [-.02, -.05, 0]), (12, [-.01, -.02, .03]), (15, [0, 0, 0])) if k in ("RM", "LF") else np.zeros((n, 3))
        lg.put(c, k, p, one(track(n, (0, 0), (3, -30), (7, 0), (15, 0))) if k == "RF" else 0.0)
    out["hit"] = (lead(c, False), ev(3))
    # ---- death: thrown over its right side on its back, the legs close like a fist
    n = 58
    c = Clip(R, n)
    f = np.arange(n)
    c.move(track(n, (0, [0, 0, -.035]), (4, [-.03, -.08, .02]), (9, [.10, -.14, .13]), (15, [.26, -.18, -.08]), (19, [.33, -.19, -.32]), (57, [.34, -.19, -.38])))
    c.turn("Hips", track(n, (0, [0, 0, 0]), (4, [10, -12, 4]), (9, [12, 62, 10]), (15, [6, 146, 12]), (19, [0, 184, 10]), (24, [0, 177, 9]), (30, [0, 180, 9]), (57, [0, 180, 9])))
    c.turn("Spine", track(n, (0, [0, 0, 0]), (5, [9, 0, 6]), (14, [-8, 0, 4]), (20, [6, 0, 0]), (30, [-3, 0, 5]), (57, [-3, 0, 5])))
    c.turn("Chest", track(n, (0, [-2, 0, 0]), (5, [12, 0, 6]), (14, [-10, 0, 4]), (20, [8, 0, 0]), (30, [-3, 0, 6]), (57, [-3, 0, 6])))
    c.turn("Neck", track(n, (0, [0, 0, 0]), (5, [22, 0, 8]), (14, [-20, 0, 0]), (19, [16, 0, 6]), (25, [2, 0, 14]), (57, [-1, 0, 16])))
    c.turn("Head", track(n, (0, [2, 0, 0]), (5, [20, 10, 6]), (14, [-18, 0, 0]), (20, [14, 10, 8]), (27, [-2, 14, 14]), (57, [-4, 15, 16])))
    jaws(c, one(track(n, (0, .05), (4, .9), (12, .45), (20, 1.15), (26, .75), (40, .80), (57, .95))) + 0.10 * np.sin(f * 1.5) * smoothstep(24, 28, f) * smoothstep(46, 34, f))
    c.turn("Tail1", track(n, (0, [0, 0, 0]), (8, [-10, 0, 8]), (20, [12, 0, -10]), (28, [6, 0, -8]), (57, [6, 0, -8])))
    c.turn("Tail2", track(n, (0, [0, 0, 0]), (10, [-16, 0, 14]), (22, [18, 0, -16]), (31, [15, 0, -14]), (57, [15, 0, -14])))
    c.turn("Tail3", track(n, (0, [0, 0, 0]), (12, [-20, 0, 18]), (24, [28, 0, -24]), (34, [22, 0, -22]), (57, [22, 0, -22])))
    for k in SK:
        s = SIDE[k[0]]
        o = {"LF": 0, "RF": 2, "LM": 3, "RM": 1, "LH": 4, "RH": 2}[k]
        T0 = lg.tip[k]
        shut = V({"F": .15, "M": .19, "H": .16}[k[1]] * s, {"F": .33, "M": .07, "H": -.30}[k[1]], .25)
        wide = T0 + V(.10 * s, {"F": .12, "M": 0, "H": -.12}[k[1]], .20)
        tw = lambda a, b_, fr: a * np.sin(f * fr + o) * smoothstep(b_, b_ + 4, f) * smoothstep(b_ + 20, b_ + 8, f)
        p = track(n, (0, T0), (3, T0), (9 + o * .5, wide), (17 + o * .5, wide + [0, .05, -.10]), (23 + o, mid3(wide, shut, .55)), (30 + o, shut), (41 + o, shut + [0.02 * s, 0, -.035]), (46 + o, shut), (57, shut + [.012 * s, 0, -.02]))
        p = p + col(0 * f, tw(.03, 22, 1.3), tw(.03, 22, 1.7))
        a = track(n, (0, [0, 0, 0]), (3, [0, 0, 0]), (10, [20, -25 * s, 0]), (18, [0, 0, 0]), (30 + o, [0, 62 * s, 0]), (57, [0, 66 * s, 0]))
        lg.tuck(c, k, p, a, pole=track(n, (0, lg.pole[k]), (6, lg.pole[k]), (18, V(s, 0, .15)), (28, V(s, 0, -.55)), (57, V(s, 0, -.62))))
    stand_on(c, skin, smoothstep(14, 19, f))
    out["death_back"] = (lead(c, False, most=178, floor=0.010), {})
    out["death_front"] = (out["death_back"][0].copy(), {})
    print("   legs too short by", {k: round(v, 3) for k, v in lg.short.items() if v > 0.004})
    return out


def mid3(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


# ================================================================ spitter
SP = {s[0] + a: ("%s%s" % (s, u), "%s%s" % (s, l), "%s%s" % (s, f)) for s in ("Left", "Right") for a, u, l, f in (("F", "UpperArm", "LowerArm", "Hand"), ("H", "UpperLeg", "LowerLeg", "Foot"))}
SAC = ("SacTop", "SacLeft", "SacRight", "SacBack")


def set_spitter(R, skin):
    lg = Legs(R, SP)
    out = {}

    def wobble(c, loop, k=1.0):
        for b, f, m in (("Belly", 2.4, 10), ("Throat", 3.0, 16), ("SacTop", 3.3, 13), ("SacLeft", 3.9, 13), ("SacRight", 3.6, 13), ("SacBack", 3.4, 13)):
            beast.jelly(c, b, loop, f, 0.22, k, m)
        return c

    def off_floor(c, loop, k=1.0, gap=0.03):
        """Everything wobbles first, then the trunk is held clear of the floor; the feet come last."""
        return beast.lift(wobble(c, loop, k), skin, TRUNK, gap, loop)
    TRUNK = ("Hips", "Belly", "Chest", "Head*", "Throat", "Sac*")

    def sizes(c, belly=1.0, throat=1.0, lips=1.0, sacs=(1, 1, 1, 1)):
        n = len(c)
        f = lambda x: np.broadcast_to(np.asarray(x, float), n)
        b, t, l = f(belly), f(throat), f(lips)
        c.size("Belly", col(b, 0.5 + 0.5 * b, 0.4 + 0.6 * b))
        c.size("Throat", col(t, t, t))
        c.size("HeadLips", col(l, 1.0 + 0.25 * (l - 1), l))
        for k, s in zip(SAC, sacs):
            c.size(k, col(f(s), f(s), f(s)))
        return c
    feet = lambda c, off={}, turn={}: [lg.put(c, k, off.get(k, (0, 0, 0)), turn.get(k, 0.0)) for k in SP]
    # ---- idle: breathes, shifts its weight, swallows what comes up
    n = 101
    c = Clip(R, n)
    b = wave(n, 2)
    c.move(col(0.022 * wave(n, 1, 0.1), 0.008 * wave(n, 1, 0.4), -0.010 + 0.012 * wave(n, 2, -0.05)))
    c.turn("Hips", col(1.0 * wave(n, 1, 0.2), 2.6 * wave(n, 1, 0.1), 1.2 * wave(n, 1, 0.35)))
    c.turn("Chest", col(1.8 * b, -1.6 * wave(n, 1, 0.1), 0 * b))
    gulp = track(n, (0, 0), (52, 0), (58, 1), (63, .75), (69, 0), (100, 0))[:, 0]
    c.turn("Head", col(-2.0 * b - 9 * gulp + 3 * wave(n, 1, 0.6), 3 * wave(n, 1, 0.8), 7 * wave(n, 1, 0.55)))
    sizes(c, 1 + 0.035 * b, 1 + 0.05 * wave(n, 2, 0.1) + 0.34 * gulp, 1 + 0.05 * wave(n, 2, 0.2) - 0.18 * gulp + 0.05 * wave(n, 7) * smoothstep(0.3, 0.9, gulp), [1 + 0.045 * wave(n, 2, p) for p in (0.10, 0.22, 0.31, 0.45)])
    off_floor(c, True)
    feet(c)
    lg.clear(c, skin); lg.said("idle")
    out["idle"] = (c.close(), {})
    # ---- walk: a waddle, two feet at a time
    n, duty = 22, 0.60
    st = 1.5 * (n - 1) / 30 * duty
    c = Clip(R, n)
    c.move(col(0.030 * wave(n, 1, 0.02), 0.012 * wave(n, 2, 0.4), -0.005 + 0.022 * wave(n, 2, 0.15)))
    c.turn("Hips", col(1.5 * wave(n, 2, 0.3), 6.0 * wave(n, 1, 0.05), 6.0 * wave(n, 1, 0.27)))
    c.turn("Chest", col(-1.0 + 1.5 * wave(n, 2, 0.5), -3.0 * wave(n, 1, 0.05), -10.0 * wave(n, 1, 0.27)))
    c.turn("Head", col(1.5 * wave(n, 2, 0.1), -3.0 * wave(n, 1, 0.05), 4.0 * wave(n, 1, 0.27)))
    sizes(c, 1 + 0.03 * wave(n, 2, 0.45), 1 + 0.06 * wave(n, 2, 0.1), 1 + 0.05 * wave(n, 2, 0.6), [1 + 0.03 * wave(n, 2, p) for p in (0.3, 0.4, 0.5, 0.2)])
    off_floor(c, True)
    lg.gait(c, {"LF": 0.0, "RH": 0.06, "RF": 0.5, "LH": 0.56}, st, duty, {"LF": 0.12, "RF": 0.12, "LH": 0.09, "RH": 0.09}, 16, -34, {k: (0, 0.02 if k[1] == "F" else 0.0, 0) for k in SP})
    lg.clear(c, skin); lg.said("walk")
    out["walk"] = (c.close(), goes(st, duty, n))
    # ---- run: hops, all of it off the ground, none of it at the same time
    n, duty = 17, 0.26
    st = 5.0 * (n - 1) / 30 * duty
    t = np.arange(n) / (n - 1)
    at = lambda a: np.cos(2 * np.pi * (t - a))
    c = Clip(R, n)
    c.move(col(0 * t, 0.03 * at(0.2), 0.075 + 0.070 * at(0.42)))
    c.turn("Hips", col(1 + 11 * at(0.26), 1.5 * at(0.1), 0 * t))
    c.turn("Chest", col(4 * at(0.40), 0 * t, 0 * t))
    c.turn("Head", col(-10 * at(0.30), 0 * t, 0 * t))
    sizes(c, 1 + 0.06 * at(0.80), 1 + 0.10 * at(0.75), 1 + 0.08 * at(0.7), [1 + 0.05 * at(p) for p in (0.75, 0.8, 0.85, 0.1)])
    off_floor(c, True)
    lg.gait(c, {"LH": 0.0, "RH": 0.03, "LF": 0.52, "RF": 0.56}, st, duty, {"LF": 0.20, "RF": 0.20, "LH": 0.18, "RH": 0.18}, 24, -50, {k: (0, -0.12 if k[1] == "F" else 0.06, 0) for k in SP})
    lg.clear(c, skin); lg.said("run")
    out["run"] = (c.close(), goes(st, duty, n))
    # ---- throw: pumps it forward from blister to blister, swells, lets go at 0.8 s
    n = 61
    c = Clip(R, n)
    f = np.arange(n)
    e1 = lambda *k: track(n, *k)[:, 0]
    shake = np.sin(f * 2.7) * smoothstep(11, 17, f) * smoothstep(23, 22, f)
    c.move(track(n, (0, [0, 0, -.01]), (12, [0, -.11, .035]), (20, [0, -.15, .050]), (22, [0, -.14, .04]), (24, [0, .11, .015]), (27, [0, .05, -.04]), (33, [0, .02, .01]), (42, [0, 0, -.02]), (52, [0, 0, -.01])) + col(0.007 * shake, 0 * f, 0 * f))
    c.turn("Hips", track(n, (0, [0, 0, 0]), (12, [7, 0, 0]), (20, [11, 0, 0]), (22, [10, 0, 0]), (24, [3, 0, 0]), (27, [-5, 0, 0]), (33, [2, 0, 0]), (44, [0, 0, 0])))
    c.turn("Chest", track(n, (0, [0, 0, 0]), (12, [2, 0, 0]), (20, [3, 0, 0]), (22, [2, 0, 0]), (24, [9, 0, 0]), (28, [-6, 0, 0]), (36, [-3, 0, 0]), (50, [0, 0, 0])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (10, [-12, 0, 0]), (20, [-20, 0, 0]), (22, [-17, 0, 0]), (24, [27, 0, 0]), (26, [16, 0, 0]), (28, [20, 0, 0]), (31, [6, 0, 0]), (38, [-16, 0, 4]), (47, [-9, 0, -3]), (57, [0, 0, 0])) + col(2.2 * shake, 1.5 * shake, 0 * f))
    sizes(c, e1((0, 1), (10, 1.05), (20, .93), (24, .88), (28, 1.05), (34, .96), (44, 1)),
          e1((0, 1), (6, 1.10), (13, 1.42), (20, 1.74), (22, 1.80), (24, 1.10), (26, .86), (34, .92), (46, 1.06), (57, 1)) + 0.02 * shake,
          e1((0, 1), (12, .84), (20, .70), (22, .68), (24, 1.42), (27, 1.28), (29, 1.36), (33, 1.12), (40, 1.05), (52, 1)),
          [e1((0, 1), (a, 1.10), (a + 5, .82), (24, .80), (34, .86), (57, 1)) for a in (9, 12, 13, 4)])
    off_floor(c, False)
    feet(c, {"RF": track(n, (0, [0, 0, 0]), (22, [0, 0, 0]), (24, [0, 0, .035]), (27, [0, .03, 0]), (46, [0, .03, 0]), (49, [0, .01, .03]), (52, [0, 0, 0]))})
    lg.clear(c, skin); lg.said("throw")
    out["throw"] = (c, ev(24))
    # ---- attack: butts with the open mouth first
    n = 34
    c = Clip(R, n)
    f = np.arange(n)
    c.move(track(n, (0, [0, 0, -.01]), (9, [0, -.13, -.03]), (13, [0, .20, .03]), (18, [0, .16, -.02]), (33, [0, 0, -.01])))
    c.turn("Hips", track(n, (0, [0, 0, 0]), (9, [7, 0, 0]), (13, [-7, 0, 0]), (19, [-3, 0, 0]), (33, [0, 0, 0])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (9, [14, 0, 0]), (13, [-20, 0, 0]), (18, [-10, 0, 0]), (33, [0, 0, 0])))
    sizes(c, 1, track(n, (0, 1), (9, 1.2), (14, .9), (33, 1))[:, 0], track(n, (0, 1), (8, .9), (12, 1.40), (15, .72), (24, 1.05), (33, 1))[:, 0])
    off_floor(c, False)
    feet(c, {"RF": track(n, (0, [0, 0, 0]), (8, [0, 0, 0]), (11, [0, .10, .08]), (14, [0, .18, 0]), (24, [0, .18, 0]), (28, [0, .08, .05]), (32, [0, 0, 0]))})
    lg.clear(c, skin); lg.said("attack")
    out["attack"] = (c, ev(13))
    # ---- hit: it ripples
    n = 18
    c = Clip(R, n)
    c.move(track(n, (0, [0, 0, -.01]), (3, [-.05, -.09, -.035]), (8, [-.02, -.04, .01]), (17, [0, 0, -.01])))
    c.turn("Hips", track(n, (0, [0, 0, 0]), (3, [6, -8, 5]), (8, [-2, 3, 1]), (17, [0, 0, 0])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (3, [16, -9, 13]), (7, [-9, 5, -6]), (17, [0, 0, 0])))
    e1 = lambda *k: track(n, *k)[:, 0]
    sizes(c, e1((0, 1), (3, 1.10), (6, .93), (10, 1.04), (17, 1)), e1((0, 1), (4, 1.22), (9, .95), (17, 1)), e1((0, 1), (3, 1.32), (8, .90), (17, 1)), [e1((0, 1), (3 + k, 1.13), (7 + k, .93), (17, 1)) for k in (0, 1, 1, 2)])
    off_floor(c, False, 1.3)
    feet(c, {"LF": track(n, (0, [0, 0, 0]), (3, [-.03, -.05, .07]), (7, [-.02, -.04, 0]), (12, [-.01, -.02, .03]), (17, [0, 0, 0]))})
    lg.clear(c, skin); lg.said("hit")
    out["hit"] = (c, ev(3))
    # ---- death: over the side on its back, and there it runs dry
    n = 64
    c = Clip(R, n)
    f = np.arange(n)
    e1 = lambda *k: track(n, *k)[:, 0]
    c.move(track(n, (0, [0, 0, -.01]), (5, [-.03, -.07, .03]), (12, [.16, -.12, .22]), (20, [.46, -.16, .16]), (26, [.60, -.18, .10]), (63, [.62, -.18, 0])))
    c.turn("Hips", track(n, (0, [0, 0, 0]), (5, [9, -9, 0]), (12, [10, 48, 4]), (20, [4, 128, 6]), (25, [0, 172, 8]), (31, [0, 158, 8]), (38, [0, 166, 8]), (63, [0, 165, 8])))
    c.turn("Chest", track(n, (0, [0, 0, 0]), (6, [8, 0, 0]), (20, [-6, 0, 0]), (27, [7, 0, 0]), (36, [2, 0, 0]), (63, [2, 0, 0])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (5, [18, 0, 8]), (18, [-16, 0, 0]), (26, [22, 0, 0]), (34, [8, 6, 8]), (63, [6, 8, 10])))
    sizes(c, e1((0, 1), (5, 1.08), (24, 1.0), (27, 1.12), (31, .94), (36, 1.0), (63, .80)), e1((0, 1), (6, 1.35), (24, 1.15), (32, .85), (63, .70)), e1((0, 1), (5, 1.36), (16, 1.1), (27, 1.42), (36, 1.22), (63, 1.15)),
          [e1((0, 1), (22, 1.02), (26, .86), (30, .74), (63, z)) for z in (.52, .60, .58, .55)])
    for k in SP:
        s = SIDE[k[0]]
        o = {"LF": 0, "RF": 1.5, "LH": 3, "RH": 1}[k]
        T0 = lg.tip[k]
        wide = T0 + V(.10 * s, .10 if k[1] == "F" else -.05, .10)
        limp = V(.86 * s, .62, .62) if k[1] == "F" else V(.84 * s, -.62, .60)
        high = V(.60 * s, .56, .20) if k[1] == "F" else V(.62 * s, -.50, .16)
        p = track(n, (0, T0), (3, T0), (10 + o, wide), (20, high), (27 + o, mid3(high, limp, .4)), (34 + o, limp), (40 + o, limp - [0, 0, .05]), (45 + o, limp), (63, limp))
        p = p + col(0 * f, 0 * f, 0.03 * np.sin(1.6 * f + o) * smoothstep(38, 42, f) * smoothstep(56, 46, f))
        a = track(n, (0, [0, 0, 0]), (12, [15, 0, 0]), (24, [25, 0, 0]), (36 + o, [58, -30 * s, 0]), (63, [60, -34 * s, 0]))
        lg.tuck(c, k, p, a, pole=track(n, (0, lg.pole[k]), (10, lg.pole[k]), (30, V(s, 0, -.25)), (63, V(s, 0, -.15))))
    stand_on(c, skin, smoothstep(17, 25, f))
    out["death_back"] = (wobble(c, False), {})
    out["death_front"] = (out["death_back"][0].copy(), {})
    lg.said("death")
    return out


# ================================================================ roach
def feel(c, pitch=0.0, out=0.0, lag=2.0, whip=1.0, loop=False, curl=0.0):
    """Both feelers: the root is turned (pitch: up, out: away from each other, degrees), the rest of the whip comes after it.
    curl: extra bend towards the end (+ up). Each a value, a curve, or a pair (left, right)."""
    n = len(c)
    pick = lambda a, i: np.broadcast_to(np.asarray(a[i] if isinstance(a, (tuple, list)) else a, float), n)
    for i, (s, m) in enumerate((("Left", 1), ("Right", -1))):
        a, b, k = pick(pitch, i), m * pick(out, i), pick(curl, i)
        c.turn(s + "HeadFeeler1", col(a, 0 * a, b))
        for g in (1, 2):
            d = [whip * (late(x, lag * g, loop) - late(x, lag * (g - 1), loop)) for x in (a, b)]
            c.turn("%sHeadFeeler%d" % (s, g + 1), col(d[0] + late(k, lag * g, loop) * .5, 0 * a, d[1]))
    return c


def fly_open(c, w, beat=None, lift=34.0, yaw=64.0, both_=(1, 1)):
    """Fore wings swing up and out by w (0..1), the hind wings unfold under them and beat (0..1 per frame)."""
    n = len(c)
    w = np.broadcast_to(np.asarray(w, float), n)
    for (s, m), k in zip((("Left", -1), ("Right", 1)), both_):
        a = np.radians(yaw)
        c.turn(s + "Wing", col(0 * w, 0 * w, m * yaw * w * k))
        c.turn(s + "Wing", (lift * w * k)[:, None] * np.array([-np.cos(a), -m * np.sin(a), 0]))
    e = smoothstep(.45, 1.0, w)
    z = np.ones(n) if beat is None else np.asarray(beat, float)
    c.size("Fans", col(FOLD[0] + (1 - FOLD[0]) * e, FOLD[1] + (1 - FOLD[1]) * e, FOLD[2] + e * np.clip(z, .03, 1.4)))
    return c


def set_roach(R, skin):
    lg = Legs(R, SK)
    out = {}
    MOUTH_ = "HeadMouth"
    clear = lambda c, loop, gap=.012, *more: beast.lift(c, skin, ("Abdomen", "Hips", "Chest", "Head", MOUTH_, *more), gap, loop)
    # ---- idle: stands, tastes the air, washes one feeler
    n = 121
    c = Clip(R, n)
    f = np.arange(n)
    c.move(col(.006 * wave(n, 1), .010 * wave(n, 1, .3), -.004 + .006 * wave(n, 2, .1)))
    c.turn("Hips", col(1.2 * wave(n, 1, .2), 1.4 * wave(n, 1), 1.5 * wave(n, 1, .4)))
    c.turn("Chest", col(2.0 * wave(n, 2, .3), 0 * f, 3.0 * wave(n, 1, .7)))
    b = np.maximum(wave(n, 6), 0) ** .7
    c.turn("Abdomen", col(1.0 * wave(n, 3), 0 * f, 1.5 * wave(n, 1, .9)))
    c.size("Abdomen", col(1 + .018 * b, 1 + .012 * b, 1 - .045 * b))
    wash = one(track(n, (0, 0), (52, 0), (60, 1), (86, 1), (94, 0), (120, 0)))
    rub = np.sin((f - 60) / 26 * 2 * np.pi * 2.5) * wash
    c.turn("Head", col(3 * wave(n, 2, .5) - 7 * wash, 9 * wash + 0 * f, 5 * wave(n, 1, .15) - 10 * wash))
    c.turn(MOUTH_, col(5 * wave(n, 7) * (.5 + .5 * wave(n, 1)) + 8 * wash * np.sin(f * 1.6), 0 * f, 0 * f))
    feel(c, (4 + 15 * wave(n, 2, .1) + 8 * wave(n, 5, .3), (4 + 14 * wave(n, 3, .5) + 7 * wave(n, 4)) * (1 - wash) - 45 * wash - 8 * rub),
         (2 + 17 * wave(n, 1, .2) + 10 * wave(n, 3, .6), (2 + 18 * wave(n, 2, .7) + 8 * wave(n, 3)) * (1 - wash) - 6 * wash), 4, .9, True, (-6, -6 + 66 * wash))
    clear(c, True, .020)
    paw = track(n, (0, [0, 0, 0]), (51, [0, 0, 0]), (56, [-.10, .02, .16]), (61, [-.40, .03, .215]), (86, [-.40, .02, .200]), (91, [-.12, .05, .14]), (96, [0, 0, 0]), (120, [0, 0, 0])) + col(.02 * rub, .045 * rub, .035 * rub)
    for k in SK:
        lg.put(c, k, paw if k == "RF" else (0, 0, 0), one(track(n, (0, 0), (51, 0), (61, 38), (86, 38), (96, 0), (120, 0))) if k == "RF" else 0.0)
    out["idle"] = (fly_open(c, 0).close(), {})
    TRI = {"LF": 0.0, "RM": .03, "LH": .06, "RF": .5, "LM": .53, "RH": .56}
    # ---- walk: three down, three up, in no hurry
    n, duty = 13, .60
    st = 1.5 * (n - 1) / 30 * duty
    c = Clip(R, n)
    c.move(col(.007 * wave(n, 1, .25), 0 * wave(n), .004 + .004 * wave(n, 2, .1)))
    c.turn("Hips", col(1.0 + .8 * wave(n, 2, .3), 1.6 * wave(n, 1, .2), 2.6 * wave(n, 1)))
    c.turn("Chest", col(1.0 * wave(n, 2), 0 * wave(n), -3.2 * wave(n, 1)))
    c.turn("Abdomen", col(.8 * wave(n, 2, .4), 0 * wave(n), -1.6 * wave(n, 1)))
    c.turn("Head", col(1.5 * wave(n, 2, .3), 0 * wave(n), -1.0 * wave(n, 1)))
    feel(c, (9 * wave(n, 1, .1), 9 * wave(n, 1, .6)), (4 + 13 * wave(n, 1, .3), 4 + 13 * wave(n, 1, .8)), 1.6, .8, True)
    lg.gait(c, TRI, st, duty, {k: {"F": .070, "M": .060, "H": .055}[k[1]] for k in SK}, 10, -20)
    lg.clear(c, skin)
    lg.said("walk")
    out["walk"] = (fly_open(c, 0).close(), goes(st, duty, n))
    # ---- run: the same with the brakes off, nose up, feelers first
    n, duty = 13, .33
    st = 5.0 * (n - 1) / 30 * duty
    c = Clip(R, n)
    c.move(col(.012 * wave(n, 1, .25), 0 * wave(n), .045 + .014 * wave(n, 2, .15)))
    c.turn("Hips", col(5.0 + 1.8 * wave(n, 2, .35), 3.2 * wave(n, 1, .2), 4.0 * wave(n, 1)))
    c.turn("Chest", col(1.0 + 1.2 * wave(n, 2), 0 * wave(n), -5.0 * wave(n, 1)))
    c.turn("Abdomen", col(-1.5 + 2.0 * wave(n, 2, .5), 0 * wave(n), -3.5 * wave(n, 1)))
    c.turn("Head", col(3 + 1.5 * wave(n, 2, .2), 0 * wave(n), 0 * wave(n)))
    feel(c, (-17 + 10 * wave(n, 1, .1), -17 + 10 * wave(n, 1, .6)), (-3 + 9 * wave(n, 1, .3), -3 + 9 * wave(n, 1, .8)), 1.6, .8, True, 16)
    lg.gait(c, TRI, st, duty, {k: {"F": .13, "M": .12, "H": .11}[k[1]] for k in SK}, 16, -34, {k: (-.035 * SIDE[k[0]], {"F": -.10, "M": .05, "H": .15}[k[1]], 0) for k in SK})
    lg.clear(c, skin)
    lg.said("run")
    out["run"] = (fly_open(c, 0).close(), goes(st, duty, n))
    # ---- attack: tips up, the wings pop out, gone at frame 10
    beat = lambda f: .62 + .60 * np.sin(2 * np.pi * f * .41 + .4)
    n = 34
    c = Clip(R, n)
    f = np.arange(n)
    c.move(track(n, (0, [0, 0, 0]), (6, [0, -.10, -.045]), (8, [0, -.09, -.045]), (10, [0, .10, .10]), (14, [0, .20, .17]), (19, [0, .17, .04]), (22, [0, .15, -.005]), (28, [0, .04, .0]), (33, [0, 0, 0])))
    c.turn("Hips", track(n, (0, [0, 0, 0]), (6, [7, 0, 0]), (8, [12, 0, 0]), (10, [25, 0, 0]), (14, [14, 0, 0]), (19, [-4, 0, 0]), (23, [-3, 0, 0]), (33, [0, 0, 0])))
    c.turn("Chest", track(n, (0, [0, 0, 0]), (7, [-5, 0, 0]), (10, [9, 0, 0]), (15, [3, 0, 0]), (20, [-2, 0, 0]), (33, [0, 0, 0])))
    c.turn("Abdomen", track(n, (0, [0, 0, 0]), (7, [4, 0, 0]), (10, [-8, 0, 0]), (16, [4, 0, 0]), (21, [6, 0, 0]), (33, [0, 0, 0])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (7, [4, 0, 0]), (10, [20, 0, 0]), (15, [12, 0, 0]), (20, [2, 0, 0]), (33, [0, 0, 0])))
    c.turn(MOUTH_, track(n, (0, [0, 0, 0]), (10, [24, 0, 0]), (22, [22, 0, 0]), (30, [0, 0, 0])))
    a = one(track(n, (0, 0), (7, 34), (10, 22), (14, 4), (20, 30), (33, 0)))
    feel(c, a, one(track(n, (0, 0), (7, 30), (10, 34), (16, 44), (33, 0))), 1.5, 1.0, curl=one(track(n, (0, 0), (10, 0), (15, 26), (33, 0))))
    fly_open(c, one(track(n, (0, 0), (4, 0), (8, .55), (10, .95), (13, 1), (18, .9), (24, .2), (28, 0))), beat(f))
    clear(c, False)
    for k in SK:
        s = SIDE[k[0]]
        p = {"F": track(n, (0, [0, 0, 0]), (7, [0, 0, 0]), (10, [-.03 * s, .22, .33]), (14, [-.04 * s, .32, .30]), (19, [0, .22, 0]), (25, [0, .14, 0]), (28, [0, .06, .05]), (32, [0, 0, 0])),
             "M": track(n, (0, [0, 0, 0]), (8, [0, 0, 0]), (10, [0, -.04, .03]), (14, [0, .10, .21]), (20, [0, .16, 0]), (27, [0, .12, 0]), (30, [0, .05, .05]), (33, [0, 0, 0])),
             "H": track(n, (0, [0, 0, 0]), (9, [0, 0, 0]), (11, [0, -.05, .05]), (15, [0, .02, .23]), (21, [0, .16, 0]), (28, [0, .14, 0]), (31, [0, .06, .05]), (33, [0, 0, 0]))}[k[1]]
        a = {"F": track(n, (0, 0), (7, 0), (10, 40), (14, 32), (19, 6), (33, 0)), "M": track(n, (0, 0), (8, 0), (13, -22), (20, 6), (33, 0)), "H": track(n, (0, 0), (8, 0), (11, -26), (15, -40), (21, 8), (33, 0))}[k[1]]
        lg.put(c, k, p, one(a))
    lg.said("attack")
    out["attack"] = (c, ev(10))
    at10 = c.frames(np.full(49, 10))
    # ---- jump: all wings. Seven metres are over after a third of a second, so the feet are down again by frame 12 and wait there
    n = 49
    c = Clip(R, n)
    f = np.arange(n)
    wob = lambda a, p, q=9.0: a * np.sin(2 * np.pi * (f / q + p))
    up_ = smoothstep(12, 18, f)
    c.move(track(n, (0, [0, .10, .10]), (4, [0, .09, .10]), (8, [0, .06, .08]), (13, [0, .02, .05])) + col(0 * f, 0 * f, wob(.006, 0, 2.4)))
    c.turn("Hips", track(n, (0, [25, 0, 0]), (3, [20, 0, 0]), (7, [11, 0, 0]), (11, [4, 0, 0]), (15, [2, 0, 0])) + col(wob(.8, .2, 5), wob(2.2, 0, 11), wob(2, .3, 13)) * up_[:, None])
    c.turn("Chest", track(n, (0, [9, 0, 0]), (5, [6, 0, 0]), (12, [2, 0, 0])))
    c.turn("Abdomen", track(n, (0, [-8, 0, 0]), (5, [-2, 0, 0]), (12, [4, 0, 0])) + col(wob(1.5, .1, 7), 0 * f, wob(1.5, .4, 11)))
    c.turn("Head", track(n, (0, [20, 0, 0]), (5, [14, 0, 0]), (12, [3, 0, 0])))
    c.turn(MOUTH_, col(24 + wob(6, 0, 4), 0 * f, 0 * f))
    feel(c, one(track(n, (0, 22), (5, 14), (12, 26))) + wob(6, .3, 6) * up_, one(track(n, (0, 34), (6, 46), (14, 40))) + wob(5, .1, 7) * up_, 1.5, .9, curl=one(track(n, (0, 0), (7, 28), (14, 14))))
    fly_open(c, np.ones(n) * .97 + wob(.03, 0, 2.6), beat(f + 10))
    clear(c, False, .03)
    for k in SK:
        s = SIDE[k[0]]
        ph = {"LF": 0, "RF": .3, "LM": .55, "RM": .8, "LH": .2, "RH": .6}[k]
        w = col(wob(.012, ph), wob(.020, ph + .2), wob(.020, ph + .5))
        p = {"F": track(n, (0, [-.03, .14, .18]), (5, [-.03, .25, .22]), (9, [-.02, .20, .10]), (13, [0, .13, .02])),
             "M": track(n, (0, [.02, -.04, .10]), (5, [.05, -.02, .19]), (9, [.02, .04, .09]), (13, [0, .06, .02])),
             "H": track(n, (0, [-.04, -.03, .26]), (5, [-.10, .0, .27]), (9, [-.04, .06, .12]), (13, [0, .07, .03]))}[k[1]] * [s, 1, 1]
        a = {"F": track(n, (0, 40), (5, 38), (12, 8)), "M": track(n, (0, -16), (5, -24), (12, 0)), "H": track(n, (0, -40), (5, -40), (12, 0))}[k[1]]
        lg.tuck(c, k, lg.tip[k] + p + w * up_[:, None], one(a))
    lg.said("jump")
    out["jump"] = (blend(at10, c, smoothstep(0, 4, f)), {})
    b_ = out["jump"][0]
    b_.s = {k: v.copy() for k, v in c.s.items()}
    # ---- hit
    n = 16
    c = Clip(R, n)
    f = np.arange(n)
    c.move(track(n, (0, [0, 0, 0]), (3, [-.04, -.10, -.055]), (7, [-.02, -.05, .02]), (15, [0, 0, 0])))
    c.turn("Hips", track(n, (0, [0, 0, 0]), (3, [7, -9, 7]), (8, [-3, 3, 2]), (15, [0, 0, 0])))
    c.turn("Chest", track(n, (0, [0, 0, 0]), (3, [10, -5, 9]), (8, [-4, 2, 0]), (15, [0, 0, 0])))
    c.turn("Abdomen", track(n, (0, [0, 0, 0]), (3, [-9, 0, -7]), (8, [5, 0, 3]), (15, [0, 0, 0])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (3, [16, -10, 10]), (7, [-1, 5, -5]), (15, [0, 0, 0])))
    c.turn(MOUTH_, track(n, (0, [0, 0, 0]), (3, [26, 0, 0]), (15, [0, 0, 0])))
    feel(c, (one(track(n, (0, 0), (3, 40), (8, -14), (15, 0))), one(track(n, (0, 0), (4, 30), (9, -10), (15, 0)))), (one(track(n, (0, 0), (4, 42), (10, -8), (15, 0))), one(track(n, (0, 0), (3, 16), (9, 14), (15, 0)))), 1.2, 1.0)
    fly_open(c, one(track(n, (0, 0), (3, .30), (6, .16), (11, 0))), None, 26, 50, (1.0, .55))
    for k in SK:
        s = SIDE[k[0]]
        p = track(n, (0, [0, 0, 0]), (3, [-.05, -.05, .15]), (7, [-.04, -.03, 0]), (11, [-.02, -.01, .03]), (15, [0, 0, 0])) if k == "RF" else track(n, (0, [0, 0, 0]), (3, [.05 * s, -.03, 0]), (9, [.05 * s, -.03, 0]), (12, [.02 * s, -.01, .03]), (15, [0, 0, 0])) if k in ("LF", "RM", "LH") else np.zeros((n, 3))
        lg.put(c, k, p, one(track(n, (0, 0), (3, 26), (7, 0), (15, 0))) if k == "RF" else 0.0)
    lg.clear(c, skin)
    lg.said("hit")
    out["hit"] = (c, ev(3))
    # ---- death: on its back, where they all end up
    n = 64
    c = Clip(R, n)
    f = np.arange(n)
    c.move(track(n, (0, [0, 0, 0]), (4, [-.03, -.07, .04]), (9, [.12, -.12, .24]), (14, [.27, -.15, .30]), (19, [.33, -.16, .20]), (63, [.35, -.17, .20])))
    c.turn("Hips", track(n, (0, [0, 0, 0]), (4, [12, -10, 3]), (9, [12, 60, 12]), (14, [6, 138, 16]), (18, [0, 186, 16]), (23, [2, 172, 17]), (29, [0, 181, 17]), (36, [0, 178, 17]), (63, [0, 179, 17])))
    c.turn("Chest", track(n, (0, [0, 0, 0]), (5, [10, 0, 5]), (14, [-8, 0, 0]), (19, [7, 0, 0]), (27, [-2, 0, 3]), (63, [-4, 0, 4])))
    c.turn("Abdomen", track(n, (0, [0, 0, 0]), (5, [-9, 0, -4]), (14, [9, 0, 0]), (20, [-3, 0, 0]), (30, [5, 0, -3]), (63, [8, 0, -4])) + col(2.4 * np.sin(f * .9) * smoothstep(26, 32, f) * smoothstep(56, 40, f), 0 * f, 0 * f))
    c.turn("Head", track(n, (0, [0, 0, 0]), (5, [18, 8, 4]), (15, [-10, 0, 0]), (22, [-14, 0, 6]), (63, [-20, 3, 8])))
    c.turn(MOUTH_, track(n, (0, [0, 0, 0]), (4, [24, 0, 0]), (20, [10, 0, 0]), (63, [-10, 0, 0])) + col(9 * np.sin(f * 1.7) * smoothstep(20, 24, f) * smoothstep(50, 36, f), 0 * f, 0 * f))
    fl = lambda a, b_, o: one(track(n, (0, 0), (5, a), (11 + o, -8), (16 + o, -34), (63, b_))) + 7 * np.sin(f * .8 + o) * smoothstep(24, 28, f) * smoothstep(56, 36, f)
    feel(c, (fl(34, -33, 0), fl(28, -30, 2)), (one(track(n, (0, 0), (6, 24), (20, 58), (30, 36), (63, 52))), one(track(n, (0, 0), (6, 16), (20, 12), (32, 40), (63, 24)))), 1.5, .8)
    fly_open(c, one(track(n, (0, 0), (5, .25), (12, .55), (19, .34), (63, .30))), .05 * np.ones(n), 0, 46, (1.0, .45))
    for k in SK:
        s = SIDE[k[0]]
        o = {"LF": 0, "RF": 2, "LM": 3, "RM": 1, "LH": 4, "RH": 2}[k]
        T0 = lg.tip[k]
        shut = V({"F": .050, "M": .075, "H": .060}[k[1]] * s, {"F": .640, "M": .235, "H": -.330}[k[1]], {"F": -.045, "M": -.075, "H": -.060}[k[1]])
        wide = T0 + V(.05 * s, {"F": .08, "M": 0, "H": -.05}[k[1]], .06)
        tw = lambda a, b0, fr: a * np.sin(f * fr + o) * smoothstep(b0, b0 + 4, f) * smoothstep(b0 + 26, b0 + 10, f)
        p = track(n, (0, T0), (3, T0), (9 + o * .5, wide), (16 + o * .5, wide + [0, .04, -.06]), (22 + o, mid3(wide, shut, .5) - [0, 0, .10]), (29 + o, shut), (37 + o, mid3(wide, shut, .82) - [0, 0, .06]), (42 + o, shut), (63, shut + [.010 * s, 0, .012]))
        p = p + col(tw(.012, 22, 1.1), tw(.035, 22, 1.4), tw(.035, 22, 1.9))
        q = {"F": .25, "M": .05, "H": -.35}[k[1]]
        a = track(n, (0, [0, 0, 0]), (3, [0, 0, 0]), (10, [14, -20 * s, 0]), (18, [0, 10 * s, 0]), (30 + o, [0, 112 * s, 0]), (63, [0, 126 * s, {"F": 14, "M": 24, "H": -8}[k[1]] * s]))
        lg.tuck(c, k, p, a, pole=track(n, (0, lg.pole[k]), (6, lg.pole[k]), (18, V(s, 0, -.10)), (28, V(.8 * s, q, -.9)), (63, V(.62 * s, q, -1.0))))
    stand_on(c, skin, smoothstep(13, 18, f))
    lg.said("death")
    out["death_back"] = (c, {})
    out["death_front"] = (c.copy(), {})
    return out


# ================================================================ spider
S8 = {s[0] + a: ("%s%s" % (s, u), "%s%s" % (s, l), "%s%s" % (s, f)) for s in ("Left", "Right") for a, u, l, f in (("F", "UpperArm", "LowerArm", "Hand"), ("M", "MidUpper", "MidLower", "MidTip"), ("R", "RearUpper", "RearLower", "RearTip"), ("H", "UpperLeg", "LowerLeg", "Foot"))}


def bite(c, a, wide=1.0):
    """Jaws swing forward and apart: 0 folded, 1 as far as they go."""
    a = np.broadcast_to(np.asarray(a, float).reshape(-1, 1), (len(c), 1))
    c.turn("RightHeadJaw", a * [46, -17 * wide, 0])
    c.turn("LeftHeadJaw", a * [46, 17 * wide, 0])
    return c


def set_spider(R, skin):
    lg = Legs(R, S8)
    out = {}
    parcel = lambda c, loop, **k: pendulum(c, "Bundle", .50, loop, 2.6, **{**dict(floor=.15, most=70, stiff=20.0), **k})

    def palps(c, l, r, spread=0.0):
        n = len(c)
        f = lambda x: np.broadcast_to(np.asarray(x, float), n)
        c.turn("LeftHeadPalp", col(f(l), 0 * f(l), f(spread)))
        c.turn("RightHeadPalp", col(f(r), 0 * f(r), -f(spread)))
        return c
    # ---- idle: stands on seven, drums with the eighth
    n = 121
    f = np.arange(n)
    c = Clip(R, n)
    c.move(col(.010 * wave(n, 1), .014 * wave(n, 1, .25), -.015 + .012 * wave(n, 2, .1)))
    c.turn("Hips", col(1.6 + 1.3 * wave(n, 1, .2), 1.4 * wave(n, 1), 2.2 * wave(n, 1, .4)))
    c.turn("Abdomen", col(2.0 * wave(n, 2, .35) + .8 * wave(n, 6), 0 * f, 2.0 * wave(n, 1, .75)))
    on = lambda a, b, s=4: smoothstep(a, a + s, f) * smoothstep(b, b - s, f)
    d1, d2 = np.maximum(np.sin(f * 1.05), 0) * on(8, 40), np.maximum(np.sin(f * 1.05 + 1.6), 0) * on(14, 46)
    palps(c, 4 * wave(n, 2) + 24 * d1 + 20 * d2 * on(80, 104), 4 * wave(n, 2, .5) + 24 * d2 + 26 * np.maximum(np.sin(f * 1.2), 0) * on(78, 106), 3 * wave(n, 1))
    bite(c, .06 + .05 * wave(n, 3) + .30 * on(76, 108, 8))
    tap = track(n, (0, [0, 0, 0]), (44, [0, 0, 0]), (52, [-.02, .10, .42]), (58, [-.10, .20, .20]), (61, [-.10, .21, .02]), (65, [-.08, .20, .24]), (69, [-.03, .20, .02]), (74, [.02, .16, .30]), (82, [.05, .10, .34]), (92, [0, 0, 0]), (120, [0, 0, 0]))
    tw = one(track(n, (0, 0), (44, 0), (52, 34), (61, 14), (74, 28), (92, 0)))
    for k in S8:
        lg.put(c, k, tap if k == "RF" else (0, 0, 0), tw if k == "RF" else 0.0)
    lg.said("idle")
    out["idle"] = (parcel(c, True).close(), {})
    FOUR = {"LF": .0, "RM": .04, "LR": .08, "RH": .12, "RF": .5, "LM": .54, "RR": .58, "LH": .62}
    # ---- walk
    n, duty = 19, .60
    st = 1.5 * (n - 1) / 30 * duty
    c = Clip(R, n)
    c.move(col(.010 * wave(n, 1, .25), 0 * wave(n), -.010 + .010 * wave(n, 2, .1)))
    c.turn("Hips", col(1.0 + 1.0 * wave(n, 2, .3), 1.6 * wave(n, 1, .2), 2.4 * wave(n, 1)))
    c.turn("Abdomen", col(1.6 * wave(n, 2, .6), 0 * wave(n), -3.0 * wave(n, 1, .1)))
    palps(c, 10 * wave(n, 2, .1), 10 * wave(n, 2, .6), 2)
    bite(c, .06)
    lg.gait(c, FOUR, st, duty, {k: {"F": .24, "M": .18, "R": .15, "H": .17}[k[1]] for k in S8}, 9, -20)
    lg.said("walk")
    out["walk"] = (parcel(c, True).close(), goes(st, duty, n))
    # ---- run: flat and very fast
    n, duty = 13, .37
    st = 5.0 * (n - 1) / 30 * duty
    c = Clip(R, n)
    c.move(col(.018 * wave(n, 1, .25), 0 * wave(n), -.040 + .020 * wave(n, 2, .15)))
    c.turn("Hips", col(3.0 + 2.0 * wave(n, 2, .35), 2.6 * wave(n, 1, .2), 4.0 * wave(n, 1)))
    c.turn("Abdomen", col(-2 + 3.0 * wave(n, 2, .7), 0 * wave(n), -5.0 * wave(n, 1, .1)))
    c.turn("Head", col(2 + 0 * wave(n), 0 * wave(n), 0 * wave(n)))
    palps(c, 26 + 8 * wave(n, 1, .1), 26 + 8 * wave(n, 1, .6), 6)
    bite(c, .28 + .05 * wave(n, 2))
    lg.gait(c, FOUR, st, duty, {k: {"F": .30, "M": .24, "R": .20, "H": .22}[k[1]] for k in S8}, 14, -30, {k: (-.05 * SIDE[k[0]], {"F": -.02, "M": .02, "R": .03, "H": .10}[k[1]], 0) for k in S8})
    lg.said("run")
    out["run"] = (parcel(c, True).close(), goes(st, duty, n))
    # ---- attack: first it makes itself big, then it is gone (frame 15)
    n = 41
    c = Clip(R, n)
    f = np.arange(n)
    c.move(track(n, (0, [0, 0, -.015]), (7, [0, -.20, .04]), (10, [0, -.20, .02]), (13, [0, -.12, -.19]), (15, [0, .20, .10]), (19, [0, .30, .20]), (24, [0, .24, -.02]), (28, [0, .20, -.12]), (35, [0, .06, -.03]), (40, [0, 0, -.015])))
    c.turn("Hips", track(n, (0, [1.6, 0, 0]), (7, [27, 0, 0]), (10, [26, 0, 0]), (13, [7, 0, 0]), (15, [18, 0, 0]), (19, [9, 0, 0]), (24, [-7, 0, 0]), (30, [-2, 0, 0]), (40, [1.6, 0, 0])))
    c.turn("Abdomen", track(n, (0, [0, 0, 0]), (7, [-14, 0, 0]), (13, [9, 0, 0]), (16, [-9, 0, 0]), (24, [10, 0, 0]), (31, [-3, 0, 0]), (40, [0, 0, 0])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (7, [6, 0, 0]), (13, [3, 0, 0]), (16, [9, 0, 0]), (25, [-4, 0, 0]), (40, [0, 0, 0])))
    bite(c, one(track(n, (0, .06), (6, 1.0), (13, .85), (17, 1.15), (23, 1.0), (26, .15), (31, .35), (40, .06))))
    p_ = one(track(n, (0, 0), (7, 52), (12, 44), (17, 60), (26, 12), (40, 0)))
    palps(c, p_, p_, one(track(n, (0, 0), (7, 16), (17, 20), (28, 4), (40, 0))))
    for k in S8:
        s = SIDE[k[0]]
        p = {"F": track(n, (0, [0, 0, 0]), (3, [-.04 * s, .02, .45]), (7, [-.22 * s, -.10, 1.32]), (10, [-.20 * s, -.06, 1.36]), (13, [-.14 * s, .12, .78]), (15, [-.20 * s, .40, .62]), (19, [-.26 * s, .56, .58]), (24, [-.10 * s, .34, .04]), (26, [-.08 * s, .30, 0]), (32, [-.04 * s, .16, .10]), (37, [0, 0, 0])),
             "M": track(n, (0, [0, 0, 0]), (13, [0, 0, 0]), (15, [-.04 * s, .06, .16]), (19, [-.06 * s, .30, .40]), (24, [0, .24, .02]), (31, [0, .22, 0]), (35, [0, .10, .08]), (39, [0, 0, 0])),
             "R": track(n, (0, [0, 0, 0]), (14, [0, 0, 0]), (16, [-.04 * s, .02, .10]), (20, [-.05 * s, .20, .34]), (25, [0, .24, 0]), (32, [0, .20, 0]), (36, [0, .08, .07]), (40, [0, 0, 0])),
             "H": track(n, (0, [0, 0, 0]), (14, [0, 0, 0]), (16, [-.05 * s, -.02, .06]), (20, [-.08 * s, .16, .34]), (26, [0, .24, 0]), (33, [0, .20, 0]), (37, [0, .08, .07]), (40, [0, 0, 0]))}[k[1]]
        a = {"F": track(n, (0, 0), (7, 84), (10, 86), (13, 58), (15, 52), (19, 44), (25, 8), (37, 0)), "M": track(n, (0, 0), (13, 0), (19, -20), (25, 6), (38, 0)), "R": track(n, (0, 0), (14, 0), (19, -26), (26, 6), (39, 0)), "H": track(n, (0, 0), (13, 0), (16, -26), (20, -34), (27, 6), (40, 0))}[k[1]]
        lg.put(c, k, p, one(a))
    lg.said("attack")
    out["attack"] = (parcel(c, False), ev(15))
    at15 = c.frames(np.full(49, 15))
    # ---- jump: open like a hand; whatever moment it lands in, no foot is lower than the ground it left
    n = 49
    c = Clip(R, n)
    f = np.arange(n)
    wob = lambda a, p, q=9.0: a * np.sin(2 * np.pi * (f / q + p))
    c.move(track(n, (0, [0, .20, .10]), (6, [0, .16, .12]), (18, [0, .06, .10]), (30, [0, 0, .04]), (48, [0, 0, .02])))
    c.turn("Hips", track(n, (0, [18, 0, 0]), (5, [20, 0, 0]), (14, [12, 0, 0]), (24, [2, 0, 0]), (32, [-3, 0, 0]), (48, [-2, 0, 0])) + col(wob(.6, .2, 11), wob(1.6, 0, 17), 0 * f))
    c.turn("Abdomen", track(n, (0, [-9, 0, 0]), (8, [-3, 0, 0]), (18, [5, 0, 0]), (30, [9, 0, 0])) + col(wob(1.6, 0, 8), 0 * f, wob(1.6, .3, 13)))
    c.turn("Head", track(n, (0, [9, 0, 0]), (14, [7, 0, 0]), (30, [0, 0, 0])))
    bite(c, 1.15 + wob(.06, 0, 6))
    palps(c, 60 + wob(5, 0, 5), 60 + wob(5, .5, 5), 20)
    for k in S8:
        s = SIDE[k[0]]
        ph = {"LF": 0, "RF": .3, "LM": .55, "RM": .8, "LR": .15, "RR": .45, "LH": .2, "RH": .6}[k]
        w = col(wob(.016, ph), wob(.024, ph + .2), wob(.026, ph + .5))
        p = {"F": track(n, (0, [-.16, .20, .42]), (6, [-.16, .34, .62]), (14, [-.12, .34, .60]), (22, [-.06, .24, .26]), (29, [-.02, .14, .05]), (48, [-.02, .14, .05])),
             "M": track(n, (0, [-.02, -.10, .18]), (7, [.02, .04, .52]), (15, [.02, .12, .46]), (23, [0, .12, .18]), (30, [0, .08, .04]), (48, [0, .08, .04])),
             "R": track(n, (0, [-.02, -.14, .20]), (7, [.02, -.10, .48]), (15, [.02, .04, .42]), (23, [0, .12, .16]), (30, [0, .08, .04]), (48, [0, .08, .04])),
             "H": track(n, (0, [-.05, -.16, .30]), (7, [-.10, -.10, .50]), (15, [-.06, .06, .44]), (23, [0, .16, .18]), (30, [0, .10, .04]), (48, [0, .10, .04]))}[k[1]] * [s, 1, 1]
        a = {"F": track(n, (0, 50), (8, 48), (16, 38), (28, 4)), "M": track(n, (0, -8), (8, -22), (18, -6), (28, 0)), "R": track(n, (0, -16), (8, -30), (18, -10), (28, 0)), "H": track(n, (0, -28), (8, -42), (18, -14), (28, 0))}[k[1]]
        lg.tuck(c, k, lg.tip[k] + p + w, one(a))
    lg.said("jump")
    c = blend(at15, c, smoothstep(0, 5, f))
    out["jump"] = (parcel(c, False, floor=None), {})
    # ---- hit: pulls everything in
    n = 17
    c = Clip(R, n)
    c.move(track(n, (0, [0, 0, -.015]), (3, [-.06, -.16, -.13]), (8, [-.02, -.08, -.04]), (16, [0, 0, -.015])))
    c.turn("Hips", track(n, (0, [1.6, 0, 0]), (3, [12, -10, 8]), (8, [-2, 4, 3]), (16, [1.6, 0, 0])))
    c.turn("Abdomen", track(n, (0, [0, 0, 0]), (3, [-16, 0, -10]), (8, [8, 0, 4]), (16, [0, 0, 0])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (3, [8, -4, 5]), (9, [-3, 0, 0]), (16, [0, 0, 0])))
    bite(c, one(track(n, (0, .06), (3, .9), (8, .3), (16, .06))))
    q = one(track(n, (0, 0), (3, 46), (8, 10), (16, 0)))
    palps(c, q, q, one(track(n, (0, 0), (3, 14), (16, 0))))
    for k in S8:
        s = SIDE[k[0]]
        p = track(n, (0, [0, 0, 0]), (3, [-.20, -.16, .46]), (7, [-.10, -.08, .04]), (9, [-.08, -.06, 0]), (13, [-.02, -.02, .06]), (16, [0, 0, 0])) if k == "RF" else track(n, (0, [0, 0, 0]), (4, [-.12, -.02, .22]), (8, [-.06, 0, 0]), (12, [-.02, 0, .05]), (15, [0, 0, 0])) if k == "RM" else np.zeros((n, 3))
        lg.put(c, k, p, one(track(n, (0, 0), (3, 40), (8, 0), (16, 0))) if k == "RF" else 0.0)
    lg.said("hit")
    out["hit"] = (parcel(c, False), ev(3))
    # ---- death: over on its back, and the eight of them close like a hand
    n = 64
    c = Clip(R, n)
    f = np.arange(n)
    c.move(track(n, (0, [0, 0, -.015]), (4, [-.04, -.12, .10]), (9, [.16, -.18, .42]), (14, [.34, -.22, .46]), (19, [.42, -.24, .30]), (63, [.44, -.25, .30])))
    c.turn("Hips", track(n, (0, [1.6, 0, 0]), (4, [16, -12, 4]), (9, [14, 60, 12]), (14, [6, 140, 18]), (19, [0, 190, 18]), (24, [2, 170, 20]), (30, [0, 176, 20]), (63, [0, 174, 20])))
    c.turn("Abdomen", track(n, (0, [0, 0, 0]), (5, [-16, 0, -5]), (14, [10, 0, 4]), (20, [-10, 0, 0]), (28, [4, 0, 5]), (63, [2, 0, 6])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (5, [10, 0, 4]), (20, [-6, 0, 0]), (63, [2, 0, 0])))
    bite(c, one(track(n, (0, .06), (4, 1.0), (12, .6), (22, 1.1), (34, .5), (63, .35))) + .10 * np.sin(f * 1.4) * smoothstep(24, 28, f) * smoothstep(50, 38, f))
    q = one(track(n, (0, 0), (4, 50), (18, 20), (30, -6), (63, -16)))
    palps(c, q + 6 * np.sin(f * 1.1) * smoothstep(24, 28, f) * smoothstep(52, 38, f), q, one(track(n, (0, 0), (18, 14), (34, -6))))
    for k in S8:
        s = SIDE[k[0]]
        o = {"LF": 0, "RF": 2, "LM": 3, "RM": 1, "LR": 2, "RR": 4, "LH": 4, "RH": 1}[k]
        T0 = lg.tip[k]
        shut = V({"F": .075, "M": .110, "R": .105, "H": .075}[k[1]] * s, {"F": .40, "M": .30, "R": .14, "H": .02}[k[1]], {"F": .20, "M": .24, "R": .22, "H": .17}[k[1]])
        wide = T0 + V(-.05 * s, {"F": -.05, "M": 0, "R": 0, "H": .05}[k[1]], .30)
        tw = lambda a, b0, fr: a * np.sin(f * fr + o) * smoothstep(b0, b0 + 4, f) * smoothstep(b0 + 26, b0 + 10, f)
        p = track(n, (0, T0), (3, T0), (9 + o * .5, wide), (16 + o * .5, wide + [0, 0, -.10]), (23 + o, mid3(wide, shut, .55) - [0, 0, .45]), (31 + o, shut - [0, 0, .06]), (39 + o, mid3(wide, shut, .86) - [0, 0, .30]), (45 + o, shut), (63, shut + [.012 * s, 0, .02]))
        p = p + col(tw(.012, 24, 1.1), tw(.03, 24, 1.4), tw(.04, 24, 1.9))
        a = track(n, (0, [0, 0, 0]), (3, [0, 0, 0]), (10, [0, 24 * s, 0]), (18, [0, 60 * s, 0]), (31 + o, [0, 156 * s, 0]), (63, [0, 168 * s, 0]))
        q = {"F": .45, "M": .16, "R": -.18, "H": -.5}[k[1]]
        lg.tuck(c, k, p, a, pole=track(n, (0, lg.pole[k]), (6, lg.pole[k]), (17, V(s, .6 * q, .30)), (27, V(s, q, -.25)), (63, V(s, q, -.35))))
    stand_on(c, skin, smoothstep(13, 18, f))
    lg.said("death")
    c = parcel(c, False, most=178, floor=.12, stiff=0.0)
    out["death_back"] = (c, {})
    out["death_front"] = (c.copy(), {})
    return out


# ================================================================ rat
RT = {s[0] + a: ("%s%s" % (s, u), "%s%s" % (s, l), "%s%s" % (s, f)) for s in ("Left", "Right") for a, u, l, f in (("F", "UpperArm", "LowerArm", "Hand"), ("H", "UpperLeg", "LowerLeg", "Foot"))}
ROPE = ("Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Trap")


def about(yaw, pitch=0.0, roll=0.0):
    """How something lies in the world: rolled first, then nose up, then turned to its left (degrees per frame)."""
    f = lambda x, a: rv(np.asarray(x, float)[..., None] * np.array(a, float))
    yaw, pitch, roll = np.broadcast_arrays(yaw, pitch, roll)
    return q_mul(f(yaw, [0, 0, 1]), q_mul(f(pitch, [1, 0, 0]), f(roll, [0, 1, 0])))


def rope(c, at, lie, way=-90.0, snake=0.0, rounds=40, stiff=58.0):
    """The tail from the rump to `at` (n,3), the place where the wire lies across it. lie (n,4): how the trap is turned in the world.
    way: where spare length goes, in degrees round the line from the rump to the trap: -90 hangs down, 0 out to its right, 90 up.
    snake: a wave to both sides (m)."""
    import rat_shapes as rs
    r, n = c.rig, len(c)
    ix = [r.i[b] for b in ROPE]
    J = r.J[ix]
    L = np.linalg.norm(np.diff(J, axis=0), axis=1)
    s = np.r_[0, np.cumsum(L)] / L.sum()
    rad = rs.along_tail(J)[:, 0]
    Q, P = c.world()
    q0, root = Q[:, r.par[ix[0]]], P[:, ix[0]]
    at, lie = np.broadcast_to(np.asarray(at, float), (n, 3)).copy(), np.broadcast_to(np.asarray(lie, float), (n, 4))
    d = at - root
    far = np.linalg.norm(d, axis=1, keepdims=True)
    at = root + d * np.minimum(1, .992 * L.sum() / far)
    d = at - root
    far = np.linalg.norm(d, axis=1, keepdims=True)
    e = d / far
    side = norm(np.cross([0, 0, 1.0], e))
    up = np.cross(e, side)
    w = np.radians(np.broadcast_to(np.asarray(way, float), n))[:, None]
    A = 2 * far / np.pi * np.sqrt(np.maximum(L.sum() / far - 1, 0))
    X = root[:, None] + d[:, None] * s[None, :, None] + ((side * np.cos(w) + up * np.sin(w)) * A)[:, None] * np.sin(np.pi * s)[None, :, None]
    X = X + (side * np.broadcast_to(snake, n)[:, None])[:, None] * np.sin(2 * np.pi * s)[None, :, None]
    e0 = q_rot(q0, np.broadcast_to(norm(J[1] - J[0]), (n, 3)))
    lim = np.cos(np.radians(stiff))
    for _ in range(rounds):
        X[:, 1:-1, 2] = np.maximum(X[:, 1:-1, 2], rad[1:-1] + .01)
        X[:, -1] = at
        for i in range(len(L) - 1, -1, -1):
            X[:, i] = X[:, i + 1] + norm(X[:, i] - X[:, i + 1]) * L[i]
        X[:, 0] = root
        for i in range(len(L)):
            e = norm(X[:, i + 1] - X[:, i])
            if i == 0:          # it leaves the rump more or less where it has always done
                a = np.sum(e * e0, 1, keepdims=True)
                x = norm(e - a * e0)
                e = np.where(a < lim, e0 * lim + x * np.sqrt(1 - lim * lim), e)
            X[:, i + 1] = X[:, i] + e * L[i]
    prev = q0
    for k, b in enumerate(ix[:-1]):
        h = q_slerp(q0, lie, np.full(n, s[k]))
        W = q_mul(q_between(q_rot(h, np.broadcast_to(norm(J[k + 1] - J[k]), (n, 3))), norm(X[:, k + 1] - X[:, k])), h)
        c.q[:, b] = q_mul(q_inv(prev), W)
        prev = W
    c.q[:, ix[-1]] = q_mul(q_inv(prev), lie)
    return c


def ring(n, *keys):
    """(n, k) values of a loop through keys (0..1, value or vector), as smooth at the seam as anywhere."""
    from scipy.interpolate import CubicSpline
    t = [k[0] for k in keys]
    v = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in keys])
    return CubicSpline(np.r_[t, t[0] + 1], np.r_[v, v[:1]], bc_type="periodic")(np.arange(n) / (n - 1))


def heading(c, bone, yaw, pitch, roll, w):
    """The bone looks where it is told to in the world, by w."""
    r = c.rig
    i = r.i[bone]
    Q, _ = c.world()
    c.q[:, i] = q_mul(q_inv(Q[:, r.par[i]]), q_slerp(Q[:, i], about(yaw, pitch, roll), np.broadcast_to(np.asarray(w, float), len(c))))
    return c


def dragged(c, start, arm=.9, taut=.975):
    """The trap stays where it is until the tail is taut, then it scrapes along. Returns its place and how far it has turned."""
    r = c.rig
    ix = [r.i[b] for b in ROPE]
    L = np.linalg.norm(np.diff(r.J[ix], axis=0), axis=1).sum() * taut
    root = c.world()[1][:, ix[0]]
    a = np.array(start, float)
    b = a - [0, arm, 0]
    out, yaw = [], []
    for p in root:
        d = p - a
        h = np.sqrt(max(L * L - d[2] ** 2, .01))
        w = np.hypot(d[0], d[1])
        if w > h:
            a[:2] += d[:2] * (1 - h / w)
        b = a + norm(b - a) * arm
        out.append(a.copy())
        yaw.append(np.degrees(np.arctan2(-(a - b)[0], (a - b)[1])))
    return np.array(out), np.array(yaw)


SAG = (4.0, 2.0, 2.0, 4.0, 5.0)


def set_rat(R, skin):
    import rat_shapes as rs
    lg = Legs(R, RT)
    out = {}
    T0 = rs.TRAP
    PIV = R.j("Hips")
    bare = skin.without("coat", "whiskers", "claws")

    def flesh(c, loop, breath=None, k=1.0):
        """What hangs loose: belly, ears."""
        beast.jelly(c, "Belly", loop, 2.3, .22, k, 15)
        for b in ("LeftHeadEar", "RightHeadEar"):
            beast.jelly(c, b, loop, 4.6, .20, .7 * k, 9)
        if breath is not None:
            c.size("Belly", col(1 + .075 * breath, 1 + .03 * breath, 1 + .055 * breath))
        return c

    def toes(c, limp=0.0, turn=0.0):
        """Flat on the ground; in the air they hang, but never lower than the floor. limp (0..1): they simply go along with the foot.
        turn: heading of each foot (degrees to its left)."""
        P = c.world()[1]
        for s in ("Left", "Right"):
            i = R.i[s + "Toes"]
            z = P[:, i, 2]
            L = np.linalg.norm(R.T[i] - R.J[i])
            dip = np.degrees(np.arcsin(np.clip((z - R.J[i][2]) / L * .92, 0, .80)))
            t = turn[s[0] + "H"] if isinstance(turn, dict) else turn
            heading(c, s + "Toes", np.broadcast_to(np.asarray(t, float), len(c)), -dip, 0.0, 1 - np.broadcast_to(np.asarray(limp, float), len(c)))
        return c

    def steps(c, land, st, duty, lift, on, off, curl, base, soft=.6, peak=.42):
        """Gait with a heel: on = toe up when it lands, off = heel up when it leaves (degrees). Values per F and H."""
        for k, t in land.items():
            o, _ = beast.step_path(len(c), 1.0 - t, duty, st, lift[k[1]], soft, peak)
            y, z = o[:, 1] / (.5 * st), o[:, 2] / lift[k[1]]
            a = np.where(y > 0, on[k[1]] * y, -off[k[1]] * np.abs(np.minimum(y, 0)) ** 1.4) + curl[k[1]] * z * (.62 - .38 * y)
            lg.put(c, k, o + V(*base[k[1]]) * [SIDE[k[0]], 1, 1], a)
        return toes(c)
    lie0 = lambda n: about(np.zeros(n))
    # ---- idle: takes the scent of something, listens, thinks about it
    n = 121
    f = np.arange(n)
    on = lambda a, b, s=5: smoothstep(a, a + s, f) * smoothstep(b, b - s, f)
    c = Clip(R, n)
    br = wave(n, 4)
    c.move(col(.035 * wave(n, 1, .1), .040 * wave(n, 1, .3), -.045 + .016 * wave(n, 4, .1)))
    c.turn("Hips", col(.6 * wave(n, 2, .2), 1.3 * wave(n, 1, .1), 1.0 * wave(n, 1, .35)))
    c.turn("Spine", col(.8 * br, 0 * f, .8 * wave(n, 1, .6)))
    c.turn("Chest", col(1.0 * br, -.8 * wave(n, 1, .1), 1.2 * wave(n, 1, .7)))
    look = track(n, (0, [0, 0, 0]), (12, [0, 0, 0]), (20, [11, 0, 15]), (40, [13, 3, 17]), (47, [3, 0, 2]), (54, [-11, -4, -15]), (74, [-12, -5, -18]), (82, [-4, 5, -5]), (90, [2, 9, 3]), (106, [2, 8, 4]), (115, [0, 0, 0]), (120, [0, 0, 0]))
    level(c, "Neck", look * .55 - [3, 0, 0], .85)
    level(c, "Head", look, .95)
    sn = np.sin(f * 1.32) * (on(18, 44) + on(54, 78) + .5 * on(96, 112))
    c.turn("HeadNose", col(6.5 * sn + 3 * (on(18, 44) - on(54, 78)), 0 * f, 3.0 * np.sin(f * .66) * (on(18, 44) + on(54, 78))))
    c.turn("HeadJaw", col(9 * on(16, 48) + 11 * on(52, 84) + 1.4 * sn + 1.0 * br, 0 * f, 0 * f))
    flick = track(n, (0, 0), (29, 0), (31, 1), (34, -.2), (36, .8), (40, 0), (88, 0), (90, 1), (93, -.2), (97, 0))[:, 0]
    flick2 = track(n, (0, 0), (60, 0), (62, 1), (66, -.15), (70, 0), (91, 0), (93, .9), (98, 0))[:, 0]
    c.turn("RightHeadEar", col(-16 * flick, 0 * f, -26 * flick))
    c.turn("LeftHeadEar", col(-16 * flick2, 0 * f, 26 * flick2))
    paw = track(n, (0, [0, 0, 0]), (14, [0, 0, 0]), (20, [-.03, .10, .55]), (24, [-.05, .06, .62]), (44, [-.05, .08, .58]), (50, [-.02, .10, .20]), (54, [0, .0, 0]), (120, [0, 0, 0]))
    drop = one(track(n, (0, 0), (14, 0), (20, -44), (25, -58), (44, -54), (51, -12), (54, 0)))
    c.turn("RightShoulder", col(5 * on(14, 52, 7), 0 * f, 0 * f))
    for k in RT:
        lg.put(c, k, paw if k == "RF" else (0, 0, 0), drop if k == "RF" else 0.0)
    toes(c)
    flesh(c, True, br)
    tug = track(n, (0, 0), (80, 0), (84, 1), (92, 1), (96, 0))[:, 0]           # it is still there
    at = T0 + col(.10 * tug, .06 * tug, .0 * f)
    rope(c, at, about(5 * tug, 1.5 * np.sin(np.pi * tug)), -90 + 34 * wave(n, 1, .2) + 30 * tug, .10 * wave(n, 1, .5))
    lg.clear(c, bare, -.015)
    lg.said("idle")
    out["idle"] = (c.close(), {})
    # ---- walk: low, one foot after the other, the trap scrapes behind
    n, duty = 41, .62
    st = 1.5 * (n - 1) / 30 * duty
    t = np.arange(n) / (n - 1)
    cosat = lambda a, m=1: np.cos(2 * np.pi * m * (t - a))
    c = Clip(R, n)
    c.move(col(.050 * cosat(.80), .02 * cosat(.1, 2), -.150 + .030 * cosat(.02, 2)))
    c.turn("Hips", col(1.0 * cosat(.25, 2), 3.0 * cosat(.80), 4.5 * cosat(.55)))
    c.turn("Spine", col(-2.0 + .8 * cosat(.4, 2), 0 * t, -4.0 * cosat(.55)))
    c.turn("Chest", col(1.0 + 1.0 * cosat(.6, 2), -4.5 * cosat(.92), -4.0 * cosat(.60)))
    for s, a in (("Left", .25), ("Right", .75)):
        c.turn(s + "Shoulder", col(9 * cosat(a - .03), 0 * t, 0 * t))
    level(c, "Neck", col(-9 + 1.5 * cosat(.15, 2), 0 * t, 2.5 * cosat(.60)), .85)
    level(c, "Head", col(-6 + 1.5 * cosat(.05, 2), 1.5 * cosat(.3), 3.0 * cosat(.70)), .92)
    c.turn("HeadNose", col(3 * np.sin(2 * np.pi * 4 * t), 0 * t, 0 * t))
    c.turn("HeadJaw", col(9 + 2 * cosat(.3, 2), 0 * t, 0 * t))
    for s, m in (("Left", 1), ("Right", -1)):
        c.turn(s + "HeadEar", (-6, 0, 10 * m))
    steps(c, {"LH": 0.0, "LF": .25, "RH": .5, "RF": .75}, st, duty, {"F": .30, "H": .24}, {"F": 8, "H": 4}, {"F": 28, "H": 34}, {"F": -50, "H": -12}, {"F": (-.05, -.05, 0), "H": (-.05, .02, 0)})
    flesh(c, True, wave(n, 1))
    at = T0 + col(.28 * cosat(.95), .05 * cosat(.2, 2), .0 * t)
    rope(c, at, about(7 * cosat(.12), 1.2 * (1 + cosat(.2, 2)), 1.0 * cosat(.1)), -90 + 62 * cosat(.70), .16 * cosat(.45))
    lg.clear(c, bare, -.015)
    lg.said("walk")
    out["walk"] = (c.close(), goes(st, duty, n))
    # ---- run: bounds. Pushes with both hind legs, flies, catches itself with the front ones, folds up
    n, duty = 43, .33
    st = 5.0 * (n - 1) / 30 * duty
    t = np.arange(n) / (n - 1)
    c = Clip(R, n)
    # hind feet land | push | leave | stretched in the air | front feet land | carry | leave | folded in the air
    T8 = (0, .17, .33, .42, .50, .66, .83, .92)
    keys = lambda *v: ring(n, *zip(T8, v))[:, 0]
    hp, sp, ch = keys(18, 15, 2, -7, -12, -8, 4, 13), keys(-15, -8, 5, 8, 6, -4, -13, -16), keys(-9, -4, 5, 6, 3, 0, -6, -9)
    c.move(col(.03 * cosat(.2), .10 * cosat(.30), keys(-.10, -.17, .0, .11, .10, .14, .12, .04)))
    c.turn("Hips", col(hp, 2.0 * cosat(.1), 2.5 * cosat(.2)))
    c.turn("Spine", col(sp, 0 * t, -2.0 * cosat(.2)))
    c.turn("Chest", col(ch, -2.5 * cosat(.1), -2.0 * cosat(.3)))
    for s, a in (("Left", .56), ("Right", .50)):
        c.turn(s + "Shoulder", col(15 * cosat(a), 0 * t, 0 * t))
    level(c, "Neck", col(1 + 6 * cosat(.66), 0 * t, 0 * t), .78)
    level(c, "Head", col(-5 + 5 * cosat(.70), 1.5 * cosat(.2), 0 * t), .90)
    c.turn("HeadJaw", col(-3 - 5 * cosat(.8), 0 * t, 0 * t))
    for s, m in (("Left", 1), ("Right", -1)):
        c.turn(s + "HeadEar", col(-26 + 6 * cosat(.6), 0 * t, 24 * m + 0 * t))
    steps(c, {"RH": 0.0, "LH": .055, "RF": .50, "LF": .57}, st, duty, {"F": .80, "H": .62}, {"F": 16, "H": 8}, {"F": 48, "H": 62}, {"F": -86, "H": -40}, {"F": (-.12, -.45, 0), "H": (.02, .30, 0)}, .75, .45)
    flesh(c, True, cosat(.45))
    u = (t - .12) % 1.0
    hop = 4 * u * (1 - u)
    at = T0 + col(.40 * cosat(.35), .05 + .20 * cosat(.95), .62 * hop)
    rope(c, at, about(11 * cosat(.55), 17 * np.sin(2 * np.pi * u) * hop ** .3, 13 * hop * cosat(.2)), -20 + 75 * cosat(.55), .18 * cosat(.15))
    lg.clear(c, bare, -.015)
    lg.said("run")
    out["run"] = (c.close(), goes(st, duty, n))
    # ---- attack: back on its haunches, everything open, and then it is simply there (frame 21)
    n = 49
    f = np.arange(n)
    c = Clip(R, n)
    c.move(track(n, (0, [0, 0, -.045]), (9, [0, -.60, -.30]), (15, [0, -.68, -.34]), (18, [0, .10, -.10]), (21, [0, 1.40, .02]), (24, [0, 1.52, -.12]), (31, [0, 1.30, -.10]), (41, [0, .28, -.07]), (48, [0, 0, -.045])))
    c.turn("Hips", track(n, (0, [0, 0, 0]), (9, [7, 0, 0]), (15, [9, 0, 0]), (18, [11, 0, 0]), (21, [-1, 0, 0]), (24, [-4, 0, 0]), (32, [-2, 0, 0]), (48, [0, 0, 0])))
    c.turn("Spine", track(n, (0, [0, 0, 0]), (9, [-12, 0, 0]), (15, [-14, 0, 0]), (19, [4, 0, 0]), (22, [2, 0, 0]), (34, [-4, 0, 0]), (48, [0, 0, 0])))
    c.turn("Chest", track(n, (0, [0, 0, 0]), (9, [-8, 0, 0]), (15, [-9, 0, 0]), (18, [5, 0, 0]), (21, [0, 0, 0]), (24, [-1, 0, 0]), (34, [-2, 0, 0]), (48, [0, 0, 0])))
    sh = np.sin((f - 22) * 1.15) * smoothstep(22, 24, f) * smoothstep(36, 29, f)     # shakes it like a rag
    aim = track(n, (0, [0, 0, 0]), (9, [12, 0, 0]), (15, [15, 0, 0]), (18, [10, 0, 0]), (21, [-4, 0, 0]), (24, [0, 0, 0]), (34, [1, 0, 0]), (48, [0, 0, 0]))
    level(c, "Neck", track(n, (0, [-3, 0, 0]), (9, [30, 0, 0]), (15, [35, 0, 0]), (18, [18, 0, 0]), (21, [1, 0, 0]), (25, [0, 0, 0]), (35, [4, 0, 0]), (48, [-3, 0, 0])) + col(0 * f, 0 * f, 9 * late(sh, -.6)), .88)
    level(c, "Head", aim + col(0 * f, 16 * sh, 17 * sh), .95)
    shake = 1.5 * np.sin(f * 2.3) * smoothstep(8, 11, f) * smoothstep(18, 16, f)
    c.turn("HeadJaw", col(one(track(n, (0, 0), (8, -20), (17, -25), (19, -22), (21, 19), (31, 19), (37, 4), (41, 9), (48, 0))) + shake, 0 * f, 0 * f))
    c.turn("HeadNose", col(one(track(n, (0, 0), (8, 14), (18, 15), (21, -4), (30, 0))), 0 * f, 0 * f))
    back = one(track(n, (0, 0), (7, 1), (30, 1), (44, 0)))
    for s, m in (("Left", 1), ("Right", -1)):
        c.turn(s + "HeadEar", col(-26 * back, 0 * f, 26 * m * back))
        c.turn(s + "Shoulder", col(one(track(n, (0, 0), (9, 8), (15, 9), (20, 16), (24, 2), (36, 4), (48, 0))), 0 * f, 0 * f))
    p = {"RF": track(n, (0, [0, 0, 0]), (14, [0, 0, 0]), (18, [.02, .90, .62]), (21, [.04, 1.50, .02]), (22, [.04, 1.52, 0]), (31, [.04, 1.52, 0]), (35, [.02, .85, .28]), (39, [0, 0, 0])),
         "LF": track(n, (0, [0, 0, 0]), (15, [0, 0, 0]), (19, [-.02, 1.05, .55]), (22, [-.04, 1.40, 0]), (36, [-.04, 1.40, 0]), (40, [-.02, .75, .26]), (44, [0, 0, 0]))}
    a = {"RF": track(n, (0, 0), (13, -8), (16, -50), (18, -38), (20, 14), (22, 0), (30, 0), (34, -48), (39, 0)), "LF": track(n, (0, 0), (14, -8), (17, -50), (19, -36), (21, 14), (23, 0), (35, 0), (39, -46), (44, 0)),
         "LH": track(n, (0, 0), (13, 0), (18, -30), (22, -52), (26, -44), (34, -30), (42, -4), (46, 0))}
    a["RH"] = a["LH"]
    for k in RT:
        lg.put(c, k, p.get(k, (0, 0, 0)), one(a[k]))
    toes(c)
    flesh(c, False)
    at, yaw = dragged(c, T0)
    z = one(track(n, (0, 0), (20, 0), (24, .12), (28, 0), (33, .05), (39, .55), (45, .02), (48, 0)))
    w = smoothstep(33, 45, f)[:, None]          # a flick, and it lies where it lay
    at = at * (1 - w) + T0 * w + col(0 * f, 0 * f, z)
    rope(c, at, about(yaw * (1 - w[:, 0]), 14 * np.sin(np.pi * smoothstep(33, 45, f)), 9 * np.sin(np.pi * smoothstep(33, 45, f))), one(track(n, (0, -90), (10, -20), (20, -40), (30, -50), (38, 60), (48, -90))))
    lg.clear(c, bare, -.015)
    lg.said("attack")
    out["attack"] = (c, ev(21))
    # ---- attack2: goes round once, and what hangs on its tail comes past in front (frame 21)
    n = 53
    f = np.arange(n)
    c = Clip(R, n)
    yaw = one(track(n, (0, 0), (5, -13), (8, -6), (21, 197), (26, 268), (33, 340), (38, 361), (52, 360)))
    c.move(track(n, (0, [0, 0, -.045]), (6, [0, -.10, -.34]), (11, [0, 0, -.10]), (21, [0, 0, -.02]), (30, [0, 0, -.10]), (37, [0, 0, -.22]), (44, [0, 0, -.12]), (52, [0, 0, -.045])))
    up_ = track(n, (0, 0), (6, -2), (11, 15), (21, 19), (30, 10), (36, 0), (43, 1), (52, 0))[:, 0]
    c.turn("Hips", col(up_, 0 * f, 0 * f))
    c.turn("Hips", col(0 * f, 0 * f, yaw))
    lead = np.gradient(yaw) / 14 * smoothstep(0, 4, f) * smoothstep(52, 47, f)        # it looks where it is going, and leans into the turn
    c.turn("Spine", col(one(track(n, (0, 0), (7, -8), (16, 2), (36, -3), (52, 0))), -5 * lead, 9 * lead))
    c.turn("Chest", col(one(track(n, (0, 0), (7, -5), (16, 4), (36, -2), (52, 0))), -6 * lead, 11 * lead))
    c.turn("Neck", col(4 * lead, 0 * f, 14 * lead))
    heading(c, "Neck", yaw + 34 * lead, one(track(n, (0, -3), (6, 12), (16, 9), (30, 6), (38, 6), (52, -3))), -6 * lead, .85)
    heading(c, "Head", yaw + 50 * lead, one(track(n, (0, 0), (6, 9), (16, -4), (30, 0), (38, 5), (52, 0))), 5 * lead, .95)
    c.turn("HeadJaw", col(one(track(n, (0, 0), (8, -13), (26, -15), (40, 5), (52, 0))), 0 * f, 0 * f))
    for s, m in (("Left", 1), ("Right", -1)):
        c.turn(s + "HeadEar", col(-20 * np.abs(lead), 0 * f, 20 * m * np.abs(lead)))
    turned = lambda v, deg: np.stack([v[..., 0] * np.cos(np.radians(deg)) - v[..., 1] * np.sin(np.radians(deg)), v[..., 0] * np.sin(np.radians(deg)) + v[..., 1] * np.cos(np.radians(deg)), 0 * np.asarray(deg, float) + v[..., 2]], -1)
    hops = {"RH": [(0, 0), (4, 0), (8, 52), (11, 52), (15, 168), (18, 168), (22, 268), (27, 268), (32, 360), (52, 360)], "LH": [(0, 0), (7, 0), (11, 104), (15, 104), (19, 222), (23, 222), (28, 322), (33, 322), (37, 360), (52, 360)]}
    head = {}
    for k, h in hops.items():
        h_ = one(track(n, *h))
        z = sum(np.sin(np.pi * np.clip((f - a_[0]) / (b_[0] - a_[0]), 0, 1)) * (b_[1] > a_[1]) for a_, b_ in zip(h[:-1], h[1:])) * .30
        rel = lg.tip[k] - PIV
        rel = rel * [1, 1, 0] + [0, 0, lg.tip[k][2]]
        tip = PIV * [1, 1, 0] + turned(np.broadcast_to(rel, (n, 3)), h_) + col(0 * f, 0 * f, z)
        q = q_mul(rv(col(0 * f, 0 * f, h_)), rv(col(-34 * z / .30 - 9 * smoothstep(8, 12, f) * smoothstep(34, 30, f), 0 * f, 0 * f)))
        lg._go(c, k, tip, q_rot(q, np.broadcast_to(lg.aim[k], (n, 3))), q_rot(c.world()[0][:, R.i["Hips"]], np.broadcast_to(lg.pole[k], (n, 3))), None)
        head[k] = h_
    toes(c, turn=head)
    air = smoothstep(4, 9, f) * smoothstep(38, 33, f)
    for k in ("LF", "RF"):
        s = SIDE[k[0]]
        o = 0 if k == "RF" else 1.5
        b = R.par[R.i[RT[k][0]]]
        Q, P = c.world()
        up = q_rot(q_mul(Q[:, b], rv(col(one(track(n, (0, -40), (15, -64), (28, -46), (36, -5))), 0 * f, 0 * f))), np.broadcast_to(lg.aim[k], (n, 3)))
        high = P[:, b] + q_rot(Q[:, b], lg.tip[k] + track(n, (0, [-.05 * s, -.55, .45]), (15, [-.08 * s, -.62, .55]), (28, [-.05 * s, -.30, .40]), (36, [0, .05, .1])) - R.J[b])
        w_ = (smoothstep(4 + o, 9 + o, f) * smoothstep(36 + o, 28 + o, f))[:, None]
        lg._go(c, k, lg.tip[k] * (1 - w_) + high * w_, norm(lg.aim[k] * (1 - w_) + up * w_), q_rot(Q[:, b], np.broadcast_to(lg.pole[k], (n, 3))), None)
    flesh(c, False)
    phi = one(track(n, (0, 0), (8, 0), (12, 26), (21, 180), (27, 262), (34, 337), (40, 368), (45, 361), (52, 360)))
    rad = one(track(n, (0, 1), (8, .99), (13, 1.04), (30, 1.04), (40, 1.0), (52, 1.0)))
    z = one(track(n, (0, 0), (8, .02), (13, .55), (21, .62), (30, .64), (37, .56), (42, .06), (45, .06), (47, 0)))
    rel = np.broadcast_to((T0 - PIV) * [1, 1, 0], (n, 3)) * rad[:, None]
    at = PIV * [1, 1, 0] + turned(rel, phi) + col(0 * f, 0 * f, T0[2] + z)
    fl = smoothstep(8, 13, f) * smoothstep(41, 35, f)
    rope(c, at, about(phi - 26 * fl * np.clip(lead, -1, 1.2), 7 * fl, -38 * fl), one(track(n, (0, -90), (7, -40), (13, 150), (26, 150), (36, 40), (44, -50), (52, -90))))
    lg.clear(c, bare, -.015)
    lg.said("attack2")
    out["attack2"] = (c, ev(21))
    # ---- hit
    n = 19
    f = np.arange(n)
    c = Clip(R, n)
    c.move(track(n, (0, [0, 0, -.045]), (1, [-.03, -.06, -.07]), (4, [-.14, -.28, -.20]), (10, [-.05, -.13, -.11]), (18, [0, 0, -.045])))
    k_ = lambda a, b, e=0.0: track(n, (0, np.zeros(3)), (1, .22 * V(*a)), (4, V(*a)), (10, V(*b)), (14, e * V(*a)), (18, np.zeros(3)))
    c.turn("Hips", k_((1.5, -3, 3), (-1, 1.5, 1)))
    c.turn("Spine", k_((-6, -2, 4), (1, 1, 0)))
    c.turn("Chest", k_((3, -4, 5), (-2, 1, -1)))
    c.turn("Neck", k_((11, -3, 8), (.5, 1, -3)) - [3, 0, 0] * np.ones((n, 1)))
    c.turn("Head", k_((9, -10, 9), (.5, 5, -5), .12))
    c.turn("HeadJaw", track(n, (0, [0, 0, 0]), (1, [-6, 0, 0]), (4, [-23, 0, 0]), (10, [-6, 0, 0]), (18, [0, 0, 0])))
    e_ = one(track(n, (0, 0), (3, 1), (10, .6), (18, 0)))
    for s, m in (("Left", 1), ("Right", -1)):
        c.turn(s + "HeadEar", col(-26 * e_, 0 * f, 26 * m * e_))
    for k in RT:
        q = {"RF": track(n, (0, [0, 0, 0]), (3, [-.16, -.10, .55]), (8, [-.10, -.06, .02]), (12, [-.05, -.04, .06]), (16, [0, 0, 0]))}.get(k, np.zeros((n, 3)))
        lg.put(c, k, q, one(track(n, (0, 0), (3, -44), (8, 0), (18, 0))) if k == "RF" else one(track(n, (0, 0), (3, -10), (9, 0))) if k[1] == "H" else 0.0)
    toes(c)
    flesh(c, False)
    rope(c, T0 + track(n, (0, [0, 0, 0]), (4, [.10, 0, .24]), (8, [.12, 0, .02]), (14, [.02, 0, .03]), (18, [0, 0, 0])), about(one(track(n, (0, 0), (5, 9), (18, 0))), one(track(n, (0, 0), (4, 9), (8, 0)))), one(track(n, (0, -90), (4, 20), (10, -60), (18, -90))))
    lg.clear(c, bare, -.015)
    lg.said("hit")
    out["hit"] = (c, ev(3))
    # ---- death: rears, the legs go, over on its right side
    n = 79
    f = np.arange(n)
    c = Clip(R, n)
    c.move(track(n, (0, [0, 0, -.045]), (2, [-.01, -.05, -.05]), (7, [-.05, -.22, -.02]), (12, [.05, -.12, -.25]), (18, [.55, .0, -.72]), (23, [.95, .05, -1.12]), (78, [1.02, .05, -1.12])))
    roll = one(track(n, (0, 0), (7, -5), (12, 12), (18, 56), (23, 95), (28, 87), (34, 91), (78, 90)))
    c.turn("Hips", col(one(track(n, (0, 0), (2, 1), (7, 8), (13, 3), (20, -2), (30, 0))), 0 * f, 0 * f))
    c.turn("Hips", col(0 * f, roll, 0 * f))
    c.turn("Hips", col(0 * f, 0 * f, one(track(n, (0, 0), (8, 4), (23, 13), (78, 14)))))
    sag = smoothstep(17, 31, f)                  # it goes limp: chest, neck and head sink to the floor too
    c.turn("Hips", col(-SAG[0] * sag, 0 * f, 0 * f))
    c.turn("Spine", track(n, (0, [0, 0, 0]), (2, [.5, 0, .3]), (7, [4, 0, 3]), (13, [-11, 4, 0]), (23, [-4, 0, 0]), (30, [-9, 0, 0]), (78, [-10, 0, 0])))
    c.turn("Chest", track(n, (0, [0, 0, 0]), (2, [1, 0, .5]), (7, [6, 0, 4]), (13, [-8, 8, 0]), (23, [-3, -5, 0]), (30, [-8, 0, 0]), (78, [-9, 0, 0])))
    c.turn("Neck", track(n, (0, [-3, 0, 0]), (2, [-1, 0, .5]), (7, [13, -4, 6]), (14, [-12, 5, -4]), (23, [16, 0, -12]), (29, [3, 0, 5]), (36, [8, 0, 0]), (78, [6, 0, 1])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (2, [1, -1, 1]), (7, [15, -9, 7]), (14, [-10, 8, -6]), (23, [14, 0, -16]), (29, [2, 0, 7]), (36, [6, 0, 0]), (78, [3, 0, 2])))
    c.turn("HeadJaw", col(one(track(n, (0, 0), (5, -24), (12, -4), (20, -20), (25, 2), (34, -9), (50, -4), (78, -8))) + 2.5 * np.sin(f * 1.2) * smoothstep(32, 36, f) * smoothstep(60, 46, f), 0 * f, one(track(n, (0, 0), (20, 0), (26, -5), (78, -6)))))
    for b_, q in zip(("Spine", "Chest", "Neck", "Head"), SAG[1:]):
        c.turn(b_, col(0 * f, 0 * f, -q * sag))
    e_ = one(track(n, (0, 0), (5, 1), (24, .3), (30, .7), (78, .5)))
    for s, m in (("Left", 1), ("Right", -1)):
        c.turn(s + "HeadEar", col(-22 * e_, 0 * f, 22 * m * e_))
    kick = lambda o, a: a * np.sin((f - o) * 1.05) * smoothstep(o, o + 4, f) * smoothstep(o + 24, o + 8, f)
    for k in RT:
        s = SIDE[k[0]]
        T_ = lg.tip[k]
        o = {"LF": 0, "RF": 1.5, "LH": 2, "RH": .5}[k]
        if k[1] == "F":
            flail, limp = T_ + V(0, .35, .75), T_ + V(-.50 if s > 0 else 1.05, -.55, .62)
            limp = limp + (V(.16, .10, .18) if s > 0 else V(0, 0, 0))
        else:
            flail, limp = T_ + V(.10 * s, .55, .60), T_ + V(-.42 if s > 0 else 1.10, .10, .40)
            limp = limp + (V(.16, .55, .25) if s > 0 else V(0, 0, 0))
        q = track(n, (0, T_), (10 + o, T_ + [0, 0, .10]), (18 + o, flail), (25 + o, limp + [0, .10, -.12]), (32 + o, limp), (78, limp + [0, -.03, .03]))
        q = q + col(0 * f, kick(33 + o, .16 if k == "LH" else .06), kick(34 + o, .10 if k[1] == "H" else .04))
        a = track(n, (0, 0), (10 + o, -10), (18 + o, -40), (26 + o, -58 if k[1] == "F" else -34), (78, -62 if k[1] == "F" else -38))
        stands = lg.put(c, k, (0, 0, 0), 0.0)
        kept = c.copy()
        lg.tuck(c, k, q, one(a))
        w_ = smoothstep(7 + o, 14 + o, f)
        for b in (R.i[b] for b in RT[k]):
            c.q[:, b] = q_slerp(kept.q[:, b], c.q[:, b], w_)
    toes(c, limp=smoothstep(8, 14, f))
    flesh(c, False, k=1.3)
    stand_on(c, bare, smoothstep(17, 23, f))
    z = one(track(n, (0, 0), (12, 0), (17, .45), (23, 0), (26, .12), (29, 0)))
    x = one(track(n, (0, 0), (12, 0), (23, .55), (78, .55)))
    at = T0 + col(x, .15 * smoothstep(22, 32, f), z)
    rope(c, at, about(one(track(n, (0, 0), (12, 0), (23, -11), (78, -11))), 22 * z, 26 * z), one(track(n, (0, -90), (14, 60), (24, -10), (33, -66), (78, -66))), one(track(n, (0, 0), (22, 0), (30, .22), (78, .22))))
    lg.said("death")
    out["death_back"] = (c, {})
    out["death_front"] = (c.copy(), {})
    return out


# ================================================================ four legs with toes: shared by the coyote and the rat
def digits(c, bones, limp=0.0, turn=0.0):
    """Toes: flat on the ground; in the air they hang, but never lower than the floor. limp (0..1): they simply go along with the foot.
    turn: heading (degrees to its left), one for all or {bone: per frame}."""
    R, P = c.rig, c.world()[1]
    for b in bones:
        i = R.i[b]
        L = np.linalg.norm(R.T[i] - R.J[i])
        dip = np.degrees(np.arcsin(np.clip((P[:, i, 2] - R.J[i][2]) / L * .92, 0, .80)))
        w = limp.get(b, 0.0) if isinstance(limp, dict) else limp
        t = turn.get(b, 0.0) if isinstance(turn, dict) else turn
        heading(c, b, np.broadcast_to(np.asarray(t, float), len(c)), -dip, 0.0, 1 - np.broadcast_to(np.asarray(w, float), len(c)))
    return c


def steps(c, lg, land, st, duty, lift, on, off, curl, base, soft=.6, peak=.42):
    """Gait with a heel: on = toe up when it lands, off = heel up when it leaves (degrees), curl = how far the paw folds back on its way.
    Values per F and H, land per leg (0..1)."""
    for k, t in land.items():
        o, _ = beast.step_path(len(c), 1.0 - t, duty, st, lift[k[1]], soft, peak)
        y, z = o[:, 1] / (.5 * st), o[:, 2] / lift[k[1]]
        a = np.where(y > 0, on[k[1]] * y, -off[k[1]] * np.abs(np.minimum(y, 0)) ** 1.4) + curl[k[1]] * z * (.62 - .38 * y)
        lg.put(c, k, o + V(*base[k[1]]) * [SIDE[k[0]], 1, 1], a)
    return c


# ================================================================ coyote
CY = {s[0] + a: ("%s%s" % (s, u), "%s%s" % (s, l), "%s%s" % (s, f)) for s in ("Left", "Right") for a, u, l, f in (("F", "UpperArm", "LowerArm", "Hand"), ("H", "UpperLeg", "LowerLeg", "Foot"))}
CY_TOES = ("LeftFingers", "RightFingers", "LeftToes", "RightToes")


def mirrored(c):
    """Left for right. Only for rigs that are the same on both sides."""
    r, o = c.rig, c.copy()
    for i, nm in enumerate(r.names):
        other = nm.replace("Left", "#").replace("Right", "Left").replace("#", "Right")
        o.q[:, i] = c.q[:, r.i[other]] * [1, -1, -1, 1]
        if nm in c.s:
            o.s[other] = c.s[nm].copy()
    o.p = c.p * [-1, 1, 1]
    return o


def laid(c, bones, w, z=.035):
    """A tail drops until it lies on the floor, one bone after the other. w: 0..1 per frame."""
    r = c.rig
    for b in bones:
        i = r.i[b]
        Q, P = c.world()
        a = r.T[i] - r.J[i]
        d = q_rot(Q[:, i], np.broadcast_to(norm(a), (len(c), 3)))
        dz = np.clip((z - P[:, i, 2]) / np.linalg.norm(a), -.92, .92)
        e = np.column_stack([norm(d[:, :2] + 1e-9) * np.sqrt(1 - dz ** 2)[:, None], dz])
        q = q_mul(q_inv(Q[:, r.par[i]]), q_mul(q_between(d, e), Q[:, i]))
        c.q[:, i] = q_slerp(c.q[:, i], q, np.broadcast_to(np.asarray(w, float), len(c)))
    return c


def set_coyote(R, skin):
    import coyote_shapes as cs
    lg = Legs(R, CY)
    out = {}
    bare = skin.without("coat", "aerial")

    def neck(c, a, b, h, yaw=0.0, roll=0.0, w=.92):
        """Neck and head in the world: nose up in degrees from how they are at rest, for the lower neck, the upper neck and the head."""
        yaw, roll = np.asarray(yaw, float), np.asarray(roll, float)
        heading(c, "Neck", yaw * .30, a, roll * .15, w)
        heading(c, "Neck1", yaw * .62, b, roll * .45, w)
        heading(c, "Head", yaw, h, roll, .98)
        return c

    def ears(c, back, l=0.0, r=0.0):
        """back 0..1: laid flat; l, r: flicks of one of them."""
        n = len(c)
        b = np.broadcast_to(np.asarray(back, float), n)
        for s, m, x in (("Left", 1, l), ("Right", -1, r)):
            x = np.broadcast_to(np.asarray(x, float), n)
            c.turn(s + "HeadEar", col(52 * b + 10 * x, -14 * m * b, 34 * m * b - 40 * m * x))
        return c

    def tongue(c, out_=0.0, side=0.0, loll=0.0):
        """out_ 0..1: hangs out of the mouth, longer; side: degrees to its left."""
        n = len(c)
        o, s_, l = (np.broadcast_to(np.asarray(x, float), n) for x in (out_, side, loll))
        c.turn("HeadTongue", col(-30 * o + l, 0 * o, s_))
        return c.size("HeadTongue", col(1 + 0 * o, 1 + .75 * o, 1 - .12 * o))

    def tail(c, up, side, lag=2.0, loop=False, grow=.25):
        """up: degrees it is raised (0 hangs), side: to its left."""
        return chain(c, ("Tail1", "Tail2", "Tail3"), -np.asarray(up, float), side, lag, grow, loop)
    jaw = lambda c, a: c.turn("HeadJaw", col(np.broadcast_to(np.asarray(a, float), len(c)), np.zeros(len(c)), np.zeros(len(c))))      # + shuts (23 = teeth together)
    # ---- idle: head low, looks out from under its brows, and something in it twitches
    n = 109
    f = np.arange(n)
    c = Clip(R, n)
    br = wave(n, 5)
    c.move(col(.016 * wave(n, 1), .012 * wave(n, 1, .25), -.052 + .005 * wave(n, 5, .1)))
    c.turn("Hips", col(1.5 + .5 * br, 1.6 * wave(n, 1, .03), 1.4 * wave(n, 1, .3)))
    c.turn("Spine", col(-2.0 - .8 * br, 0 * f, .8 * wave(n, 1, .5)))
    c.turn("Chest", col(-1.5 + 1.3 * br, -1.0 * wave(n, 1, .03), -1.6 * wave(n, 1, .35)))
    tic = track(n, (0, 0), (43, 0), (45, 1), (47, -.7), (49, .8), (51, -.3), (54, 0), (81, 0), (83, .8), (85, -.4), (88, 0))[:, 0]
    yaw = track(n, (0, 0), (8, 0), (17, 21), (40, 23), (56, 6), (66, -19), (92, -21), (102, 0), (108, 0))[:, 0]
    neck(c, -30 + 1.5 * br + 3 * tic, -36 + 2 * br, track(n, (0, -9), (17, -5), (40, -4), (56, -15), (70, -8), (92, -6), (108, -9))[:, 0] + .8 * br, yaw + 7 * tic, .30 * yaw + 13 * tic)
    ears(c, .10 - .10 * np.abs(tic), l=track(n, (0, 0), (24, 0), (26, 1), (29, 0), (70, 0), (74, .8), (90, .8), (96, 0))[:, 0], r=track(n, (0, 0), (14, 0), (18, .7), (38, .7), (44, 0), (77, 0), (79, 1), (82, 0))[:, 0])
    jaw(c, 9 + 3.5 * wave(n, 10) - 7 * np.abs(tic))
    tongue(c, .28 + .16 * wave(n, 10, .1), 9)
    tail(c, 6 + 3 * wave(n, 2, .1), 7 * wave(n, 1, .2) + 2.5 * wave(n, 3), 4, True)
    for k in CY:
        paw_ = track(n, (0, [0, 0, 0]), (56, [0, 0, 0]), (61, [0, .05, .07]), (66, [0, .06, 0]), (92, [0, .06, 0]), (97, [0, .02, .05]), (102, [0, 0, 0]))
        a = one(track(n, (0, 0), (56, 0), (60, -42), (66, 0), (92, 0), (96, -30), (102, 0)))
        lg.put(c, k, paw_ if k == "LF" else (0, 0, 0), a if k == "LF" else 0.0)
    digits(c, CY_TOES)
    lg.said("idle")
    out["idle"] = (c.close(), {})
    # ---- walk
    n, duty = 28, .60
    st = 1.5 * (n - 1) / 30 * duty
    t = np.arange(n) / (n - 1)
    cosat = lambda a, m=1: np.cos(2 * np.pi * m * (t - a))
    c = Clip(R, n)
    c.move(col(.012 * cosat(.80), .008 * cosat(.1, 2), -.058 + .010 * cosat(.02, 2)))
    c.turn("Hips", col(1.5 + 1.0 * cosat(.25, 2), 3.0 * cosat(.80), 4.5 * cosat(.52)))
    c.turn("Spine", col(-2.0 + .8 * cosat(.4, 2), 0 * t, -4.0 * cosat(.52)))
    c.turn("Chest", col(-1.0 + 1.0 * cosat(.6, 2), -4.0 * cosat(.95), -3.0 * cosat(.60)))
    for s, a in (("Left", .27), ("Right", .77)):
        c.turn(s + "Shoulder", col(11 * cosat(a - .02), 0 * t, 0 * t))
    neck(c, -27 + 2.0 * cosat(.15, 2), -31 + 2.0 * cosat(.12, 2), -7 + 1.5 * cosat(.05, 2), 2.5 * cosat(.62), 1.5 * cosat(.3))
    ears(c, .30 + .06 * cosat(.2, 2))
    jaw(c, 8 + 2.5 * cosat(.3, 2))
    tongue(c, .35 + .12 * cosat(.1, 2), 10 + 5 * cosat(.4))
    tail(c, 5 + 3 * cosat(.1, 2), 8 * cosat(.35), 2.5, True)
    steps(c, lg, {"LH": 0.0, "LF": .27, "RH": .5, "RF": .77}, st, duty, {"F": .125, "H": .105}, {"F": 13, "H": 10}, {"F": 34, "H": 30}, {"F": -78, "H": -26}, {"F": (-.030, -.02, 0), "H": (-.020, .03, 0)})
    digits(c, CY_TOES)
    lg.clear(c, skin)
    digits(c, CY_TOES)
    lg.said("walk")
    out["walk"] = (c.close(), goes(st, duty, n))
    # ---- run: a gallop with both flights in it. In the game it plays about three times as fast
    n, duty = 31, .205
    st = 5.0 * (n - 1) / 30 * duty
    t = np.arange(n) / (n - 1)

    def gallop(n, t):
        c = Clip(R, n)
        # hind feet land | push | leave | stretched in the air | front feet land | carry | leave | folded in the air
        T8 = (0, .13, .27, .36, .46, .59, .73, .87)
        keys = lambda *v: ring(n, *zip(T8, v))[:, 0]
        cosat = lambda a, m=1: np.cos(2 * np.pi * m * (t - a))
        c.move(col(.010 * cosat(.2), .05 * cosat(.28), keys(-.115, -.160, -.090, .010, -.030, -.075, -.030, .015)))
        c.turn("Hips", col(keys(22, 17, 1, -10, -15, -10, 8, 22), 2.5 * cosat(.05), 3.0 * cosat(.12)))
        c.turn("Spine", col(keys(-19, -10, 6, 11, 8, -5, -18, -24), 0 * t, -3.0 * cosat(.15)))
        c.turn("Chest", col(keys(-13, -4, 8, 10, 4, 0, -9, -15), -3.0 * cosat(.05), -2.5 * cosat(.25)))
        for s, a in (("Left", .54), ("Right", .46)):
            c.turn(s + "Shoulder", col(17 * cosat(a), 0 * t, 0 * t))
        neck(c, -20 + 9 * cosat(.62), -20 + 6 * cosat(.66), -4 + 5 * cosat(.72), 0 * t, 2.5 * cosat(.2))
        ears(c, .88 + .08 * cosat(.6))
        jaw(c, 2 - 5 * cosat(.8))
        tongue(c, .85 + .12 * cosat(.75), 34 + 14 * cosat(.6), 9 * cosat(.85))
        tail(c, 38 + 15 * cosat(.62), 5 * cosat(.2), 1.6, True, .1)
        steps(c, lg, {"RH": 0.0, "LH": .07, "RF": .45, "LF": .53}, st, duty, {"F": .30, "H": .27}, {"F": 24, "H": 16}, {"F": 44, "H": 46}, {"F": -118, "H": -58}, {"F": (-.035, -.02, 0), "H": (-.015, .16, 0)}, .75, .45)
        return digits(c, CY_TOES)
    c = gallop(n, t)
    lg.clear(c, skin)
    digits(c, CY_TOES)
    lg.said("run")
    run = c.close()
    out["run"] = (run, {**goes(st, duty, n), "made_for_mps": 16.0})
    # ---- attack: a crouch, a snap that carries it off its front feet, and then it shakes (frame 15: the teeth meet)
    n = 43
    f = np.arange(n)
    c = Clip(R, n)
    c.move(track(n, (0, [0, 0, -.052]), (7, [0, -.17, -.155]), (10, [0, -.18, -.165]), (12, [0, -.02, -.06]), (15, [0, .34, .02]), (18, [0, .39, -.05]), (30, [0, .29, -.07]), (38, [0, .06, -.055]), (42, [0, 0, -.052])))
    c.turn("Hips", track(n, (0, [1.5, 0, 0]), (7, [5, 0, 0]), (10, [6, 0, 0]), (13, [17, 0, 0]), (15, [15, 0, 0]), (18, [2, 0, 0]), (24, [-4, 0, 0]), (32, [-2, 0, 0]), (42, [1.5, 0, 0])))
    c.turn("Spine", track(n, (0, [-2, 0, 0]), (7, [-15, 0, 0]), (10, [-16, 0, 0]), (14, [5, 0, 0]), (18, [2, 0, 0]), (26, [-7, 0, 0]), (42, [-2, 0, 0])))
    c.turn("Chest", track(n, (0, [-1.5, 0, 0]), (7, [-9, 0, 0]), (10, [-9, 0, 0]), (14, [9, 0, 0]), (18, [0, 0, 0]), (26, [-5, 0, 0]), (42, [-1.5, 0, 0])))
    env = smoothstep(16, 18, f) * smoothstep(34, 28, f)
    sh = np.sin((f - 16) * 1.42) * env
    neck(c, one(track(n, (0, -30), (7, -12), (10, -8), (13, 4), (15, 2), (19, -14), (30, -24), (42, -30))), one(track(n, (0, -36), (7, -2), (10, 4), (13, -4), (15, -8), (19, -20), (30, -28), (42, -36))),
         one(track(n, (0, -9), (7, 6), (10, 9), (13, 14), (15, -4), (18, -12), (30, -10), (42, -9))), 34 * sh, 38 * late(sh, .7))
    c.turn("Chest", col(0 * f, 5 * late(sh, 1), 5 * sh))
    ears(c, one(track(n, (0, .10), (6, .95), (32, .95), (42, .10))))
    jaw(c, one(track(n, (0, 9), (6, -4), (11, -17), (13, -19), (15, 19), (30, 19), (35, 6), (42, 9))) + 1.5 * np.sin(f * 2.1) * smoothstep(5, 7, f) * smoothstep(12, 10, f))
    tongue(c, one(track(n, (0, .28), (7, 0), (34, 0), (42, .28))), one(track(n, (0, 9), (7, 0), (34, 0), (42, 9))))
    tail(c, one(track(n, (0, 6), (9, -10), (15, 34), (22, 10), (42, 6))), 9 * late(sh, 2), 1.5)
    fp = track(n, (0, [0, 0, 0]), (10, [0, 0, 0]), (12, [0, .10, .12]), (15, [-.01, .47, .34]), (18, [-.01, .52, .06]), (19, [-.01, .52, 0]), (29, [-.01, .52, 0]), (33, [0, .26, .11]), (37, [0, 0, 0]))
    fa = one(track(n, (0, 0), (10, -10), (12, -70), (15, 28), (18, 18), (20, 0), (29, 0), (32, -64), (37, 0)))
    for k in CY:
        if k[1] == "F":
            d = 0 if k == "RF" else 1
            p, a = late(fp, d) * [SIDE[k[0]], 1, 1] + (col(0 * f, .05 * smoothstep(12, 15, f) * smoothstep(20, 30, f), 0 * f) if d else 0), late(fa, d)
        else:
            p, a = np.zeros((n, 3)), one(track(n, (0, 0), (10, 0), (15, -34), (19, -36), (30, -26), (40, 0)))
        lg.put(c, k, p, a)
    digits(c, CY_TOES)
    lg.said("attack")
    out["attack"] = (c, ev(15))
    at15 = c.frames(np.full(37, 15))
    # ---- jump: long, front paws and open jaws first. Right from any start, holds until it hits something
    n = 37
    f = np.arange(n)
    c = Clip(R, n)
    wob = lambda a, p, q=8.0: a * np.sin(2 * np.pi * (f / q + p))
    c.move(track(n, (0, [0, .34, .02]), (8, [0, .20, .04]), (20, [0, .06, .02]), (36, [0, 0, 0])))
    c.turn("Hips", track(n, (0, [19, 0, 0]), (6, [14, 0, 0]), (14, [3, 0, 0]), (24, [-9, 0, 0]), (36, [-14, 0, 0])) + col(wob(.8, 0, 11), wob(1.6, .2, 13), 0 * f))
    c.turn("Spine", track(n, (0, [5, 0, 0]), (6, [9, 0, 0]), (18, [5, 0, 0]), (36, [2, 0, 0])))
    c.turn("Chest", track(n, (0, [9, 0, 0]), (6, [10, 0, 0]), (18, [6, 0, 0]), (36, [6, 0, 0])))
    for s in ("Left", "Right"):
        c.turn(s + "Shoulder", col(track(n, (0, 6), (6, 24), (36, 22))[:, 0], 0 * f, 0 * f))
    neck(c, track(n, (0, 2), (6, -8), (18, -14), (36, -18))[:, 0], track(n, (0, -8), (6, -10), (18, -16), (36, -20))[:, 0], track(n, (0, 0), (5, 16), (14, 13), (36, 9))[:, 0] + wob(1, 0, 7), wob(2, .3, 9), wob(3, .1, 11))
    ears(c, .97)
    jaw(c, track(n, (0, 4), (3, -12), (7, -23), (36, -25))[:, 0] + wob(1.2, 0, 4))
    tongue(c, .15, wob(8, 0, 7))
    tail(c, track(n, (0, 34), (8, 46), (20, 58), (36, 62))[:, 0] + wob(5, 0, 7), wob(5, .2, 9), 1.2)
    for k in CY:
        s = SIDE[k[0]]
        ph = {"LF": 0, "RF": .35, "LH": .2, "RH": .6}[k]
        w = col(wob(.004, ph), wob(.012, ph + .2), wob(.014, ph + .5))
        if k[1] == "F":
            p = track(n, (0, [-.01, .22, .16]), (6, [.035, .52, .19]), (16, [.045, .55, .25]), (36, [.040, .55, .28]))
            a = track(n, (0, 34), (6, 50), (16, 56), (36, 50))
        else:
            p = track(n, (0, [0, -.34, .02]), (6, [.0, -.56, .22]), (16, [.01, -.58, .34]), (27, [.01, -.42, .36]), (36, [.0, -.24, .28]))
            a = track(n, (0, -36), (6, -78), (16, -88), (27, -66), (36, -40))
        lg.tuck(c, k, lg.tip[k] + p * [s, 1, 1] + w, one(a))
    for s in ("Left", "Right"):
        c.turn(s + "Fingers", col(track(n, (0, 0), (6, -26), (36, -30))[:, 0], 0 * f, 0 * f))          # claws forward
        c.turn(s + "Toes", col(track(n, (0, 0), (6, -34), (36, -20))[:, 0], 0 * f, 0 * f))
    lg.said("jump")
    c = blend(at15, c, smoothstep(0, 5, f))
    c.p[:, 2] += np.maximum(-bare.low(c), 0)
    out["jump"] = (c, {})
    # ---- cling: hangs by its teeth and front paws, the hind legs look for something to push against
    n = 19
    t = np.arange(n) / (n - 1)
    cosat = lambda a, m=1: np.cos(2 * np.pi * m * (t - a))
    c = Clip(R, n)
    c.turn("Hips", col(44 + 5 * cosat(.1, 2), 8 * cosat(.05), 13 * cosat(.0)))
    c.turn("Spine", col(-12 + 9 * cosat(.2, 2), 0 * t, -9 * cosat(.05)))
    c.turn("Chest", col(-2 + 5 * cosat(.3, 2), -5 * cosat(.05), -8 * cosat(.08)))
    for s in ("Left", "Right"):
        c.turn(s + "Shoulder", (20, 0, 0))
    neck(c, 26 + 5 * cosat(.35, 2), 12 + 5 * cosat(.4, 2), -4 + 6 * cosat(.45, 2), 9 * cosat(.55), 15 * cosat(.6))
    ears(c, .97)
    jaw(c, 15 + 1.5 * cosat(.2, 2))
    tongue(c, 0)
    tail(c, 24 + 15 * cosat(.3, 2), 22 * cosat(.2), 1.2, True, .1)
    TEETH = [cs.H(0, .372, -.052)]
    bite_ = lambda c: c.world()[1][:, R.i["Head"]] + q_rot(c.world()[0][:, R.i["Head"]], np.broadcast_to(TEETH[0] - R.j("Head"), (len(c), 3)))
    hold_ = V(0, .62, 1.26)
    c.move(hold_ - bite_(c))                # whatever the body does, the teeth stay where they are
    grips = {}
    for k in CY:
        s = SIDE[k[0]]
        if k[1] == "F":
            tip = hold_ + V(.150 * s, .015, -.045)
            grips[k] = tip
            lg.put(c, k, tip - lg.tip[k] + col(0 * t, 0 * t, .012 * cosat(.2 if s > 0 else .7)), 74.0)
        else:
            u = (t * 2 + (0 if s > 0 else .5)) % 1.0        # two strokes a loop: up, forward, and it slips down the paint
            up_ = np.where(u < .35, smoothstep(0, .35, u), 1 - smoothstep(.35, 1.0, u))
            lg.put(c, k, col(.03 * s + 0 * t, .62 - .10 * np.sin(np.pi * np.clip(u / .35, 0, 1)) * (u < .35), .22 + .40 * up_), 26 - 34 * up_ + 0 * t)
    heading(c, "LeftFingers", 0.0, 8.0, 0.0, 1.0)
    heading(c, "RightFingers", 0.0, 8.0, 0.0, 1.0)
    for s in ("Left", "Right"):
        c.turn(s + "Toes", col(24 + 14 * cosat(.2 if s == "Right" else .45, 2), 0 * t, 0 * t))
    lg.said("cling")
    gdv = lambda p: [round(float(x), 3) for x in (p[0], p[2], -p[1])]
    out["cling"] = (c.close(), {"loop": True, "teeth_at": gdv(hold_), "paws_at": [gdv(grips["LF"]), gdv(grips["RF"])]})
    # ---- hit
    n = 16
    f = np.arange(n)
    c = Clip(R, n)
    k_ = lambda z, a, b: track(n, (0, V(*z)), (1, V(*z) + .30 * V(*a)), (3, V(*z) + V(*a)), (8, V(*z) + V(*b)), (15, V(*z)))
    c.move(k_((0, 0, -.052), (-.050, -.090, -.055), (-.015, -.040, -.020)))
    c.turn("Hips", k_((1.5, 0, 0), (4, -9, 8), (-1, 3, 2)))
    c.turn("Spine", k_((-2, 0, 0), (-9, -4, 9), (1, 1, 0)))
    c.turn("Chest", k_((-1.5, 0, 0), (6, -9, 11), (-3, 2, -2)))
    q = lambda z, a, b: k_((z, 0, 0), (a, 0, 0), (b, 0, 0))[:, 0]
    neck(c, q(-30, 30, -4), q(-36, 36, -6), q(-9, 30, -8), q(0, 34, -10), q(0, -30, 12))
    ears(c, one(track(n, (0, .1), (3, 1), (9, .8), (15, .1))))
    jaw(c, one(track(n, (0, 9), (3, -20), (8, 0), (15, 9))))
    tongue(c, .28, 9)
    tail(c, one(track(n, (0, 6), (4, -24), (9, 12), (15, 6))), one(track(n, (0, 0), (4, -26), (9, 10), (15, 0))), 1)
    for k in CY:
        p = {"RF": track(n, (0, [0, 0, 0]), (3, [-.05, -.05, .20]), (7, [-.05, -.03, .02]), (10, [-.02, -.02, .04]), (14, [0, 0, 0])), "RH": track(n, (0, [0, 0, 0]), (3, [-.03, -.03, .06]), (6, [-.03, -.03, 0]), (10, [-.01, -.01, .03]), (14, [0, 0, 0]))}.get(k, np.zeros((n, 3)))
        lg.put(c, k, p, one(track(n, (0, 0), (3, -66 if k == "RF" else -20), (7, 0), (15, 0))) if k in ("RF", "RH") else 0.0)
    digits(c, CY_TOES)
    lg.said("hit")
    out["hit"] = (c, ev(3))

    def limp_legs(c, start, spec, twitch):
        """From standing (or whatever the legs do in c) to hanging as the body lies. spec: {leg: (place at rest + this, foot turned)}."""
        n = len(c)
        f = np.arange(n)
        for k in CY:
            kept = c.copy()
            d, a = spec[k]
            o = {"LF": 0, "RF": 1.0, "LH": 1.5, "RH": .5}[k]
            fl = smoothstep(start + o, start + 5 + o, f) * smoothstep(start + 17 + o, start + 8 + o, f)
            q = lg.tip[k] + np.asarray(d, float) + col(0 * f, (.12 if k[1] == "F" else -.10) * fl, .10 * fl)
            q = q + col(0 * f, twitch * np.sin(f * 1.9 + o) * smoothstep(start + 12, start + 15, f) * smoothstep(start + 30, start + 18, f), 0 * f)
            lg.tuck(c, k, q, a)
            w = smoothstep(start + o, start + 7 + o, f)
            for b in (R.i[b] for b in CY[k]):
                c.q[:, b] = q_slerp(kept.q[:, b], c.q[:, b], w)
        return c
    # ---- death_back: the legs go, over on its side, kicks, lies. Made for the left side, then mirrored: the aerial would prop it up there
    n = 55
    f = np.arange(n)
    c = Clip(R, n)
    c.move(track(n, (0, [0, 0, -.052]), (4, [.02, -.07, -.03]), (9, [-.03, -.05, -.22]), (14, [-.22, -.02, -.60]), (18, [-.34, 0, -.80]), (54, [-.36, 0, -.80])))
    c.turn("Hips", track(n, (0, [1.5, 0, 0]), (4, [6, 0, 0]), (10, [-3, 0, 0]), (18, [0, 0, 0])))
    c.turn("Hips", col(0 * f, -one(track(n, (0, 0), (4, -7), (9, 16), (14, 66), (18, 97), (22, 86), (27, 91), (54, 90))), 0 * f))
    c.turn("Hips", col(0 * f, 0 * f, one(track(n, (0, 0), (18, -9), (54, -10)))))
    c.turn("Spine", track(n, (0, [-2, 0, 0]), (4, [6, 0, -5]), (11, [-10, 0, 4]), (19, [5, 0, 3]), (25, [-3, 0, 0]), (54, [-4, 0, 0])))
    c.turn("Chest", track(n, (0, [-1.5, 0, 0]), (4, [9, 4, -7]), (11, [-8, -5, 3]), (19, [6, 0, 5]), (25, [-2, 0, 0]), (54, [-3, 0, 0])))
    c.turn("Neck", track(n, (0, [-27, 0, 0]), (4, [6, 0, -14]), (11, [-24, 0, 6]), (19, [8, 0, 14]), (24, [-4, 0, -2]), (30, [0, 0, 5]), (54, [-1, 0, 5])))
    c.turn("Neck1", track(n, (0, [-6, 0, 0]), (4, [14, 0, -10]), (11, [-12, 0, 6]), (19, [10, 0, 15]), (24, [0, 0, -3]), (30, [4, 0, 5]), (54, [3, 0, 5])))
    c.turn("Head", track(n, (0, [25, 0, 0]), (4, [30, 10, -12]), (11, [4, -8, 8]), (19, [8, 0, 16]), (24, [2, 0, -4]), (30, [5, 0, 2]), (54, [4, 0, 2])))
    ears(c, one(track(n, (0, .1), (4, .9), (20, .5), (30, .25), (54, .25))))
    jaw(c, one(track(n, (0, 9), (4, -20), (12, 4), (19, -12), (24, 6), (32, -4), (54, 1))))
    tongue(c, one(track(n, (0, .28), (18, .3), (26, .9), (54, 1))), one(track(n, (0, 9), (18, 0), (26, 26), (54, 30))))
    tail(c, one(track(n, (0, 6), (6, 20), (16, 30), (24, 14), (54, 14))), one(track(n, (0, 0), (10, 10), (20, 6), (54, 4))), 1.5)
    for k in CY:
        lg.put(c, k, (0, 0, 0), 0.0)
    lg.short.clear()
    digits(c, CY_TOES)
    limp_legs(c, 5, {"LF": ((.02, .16, .20), -18), "RF": ((-.13, .02, .24), -46), "LH": ((.02, -.10, .10), -8), "RH": ((-.12, .10, .16), -26)}, .035)
    c = mirrored(c)
    stand_on(c, bare, smoothstep(13, 18, f))
    laid(c, ("Tail1", "Tail2", "Tail3"), smoothstep(15, 23, f), .040)
    stand_on(c, bare, smoothstep(13, 18, f))
    lg.said("death_back")
    out["death_back"] = (c, {})
    # ---- death_front: shot at full speed. The front legs fold, the head stays behind, the rest goes over it
    n = 61
    f = np.arange(n)
    base = run.frames((13 + np.arange(n)) % 30)         # from the moment its front feet come down
    c = base.copy()
    w = smoothstep(0, 6, f)
    lie = Clip(R, n)
    c = blend(c, lie, w)
    pitch = one(track(n, (0, 0), (3, -14), (8, -74), (13, -158), (18, -248), (23, -322), (27, -352), (31, -360), (60, -360)))
    roll = one(track(n, (0, 0), (9, 6), (18, 22), (24, 52), (29, 84), (33, 97), (38, 87), (43, 91), (60, 90)))
    c.turn("Spine", track(n, (0, [0, 0, 0]), (6, [-10, 0, 0]), (13, [-27, 0, 0]), (20, [-22, 0, 4]), (28, [6, 0, 0]), (34, [-8, 0, 0]), (60, [-7, 0, 0])))
    c.turn("Chest", track(n, (0, [0, 0, 0]), (6, [-10, 0, 0]), (13, [-24, 0, 0]), (20, [-18, 0, 4]), (28, [7, 0, 0]), (34, [-6, 0, 0]), (60, [-6, 0, 0])))
    c.turn("Neck", track(n, (0, [0, 0, 0]), (5, [-22, 0, 6]), (9, [-52, 0, 8]), (14, [-44, 0, 6]), (21, [-12, 0, 0]), (28, [16, 0, 8]), (35, [-6, 0, 5]), (60, [-5, 0, 5])))
    c.turn("Neck1", track(n, (0, [0, 0, 0]), (5, [-16, 0, 6]), (9, [-40, 0, 8]), (14, [-36, 0, 6]), (21, [-10, 0, 0]), (28, [18, 0, 8]), (35, [-4, 0, 5]), (60, [-3, 0, 5])))
    c.turn("Head", track(n, (0, [0, 0, 0]), (4, [16, 0, 0]), (9, [-30, 6, 8]), (14, [-30, 0, 8]), (21, [4, 0, 0]), (28, [22, 0, 10]), (35, [2, 0, 2]), (60, [2, 0, 2])))
    ears(c, one(track(n, (0, 0), (6, .9), (24, .5), (40, .25))) * w)
    jaw(c, one(track(n, (0, 0), (5, 14), (10, 18), (18, -14), (28, -18), (34, 6), (44, -2), (60, 1))))
    tongue(c, one(track(n, (0, .8), (14, .5), (30, .8), (60, 1))), one(track(n, (0, 34), (14, 0), (30, 20), (60, 30))))
    tail(c, one(track(n, (0, 0), (8, 40), (18, -30), (26, 20), (34, 12), (60, 14))), one(track(n, (0, 0), (18, 0), (30, 6), (60, 4))), 1.5)
    c.turn("Hips", col(pitch, 0 * f, 0 * f))
    c.turn("Hips", col(0 * f, -roll, 0 * f))
    c.turn("Hips", col(0 * f, 0 * f, one(track(n, (0, 0), (12, 6), (30, 38), (44, 52), (60, 53)))))
    kept = c.copy()
    for k in CY:
        s = SIDE[k[0]]
        T_ = lg.tip[k]
        o = {"LF": 0, "RF": 1, "LH": 1.5, "RH": 0}[k]
        if k[1] == "F":
            p = track(n, (0, T_), (6, T_ + [0, -.42, .30]), (12, T_ + [0, -.30, .36]), (20 + o, T_ + [.02 * s, .40, .34]), (28 + o, T_ + [0, .20, .10]), (36, T_ + (V(.02, .14, .20) if s < 0 else V(-.13, .02, .24))), (60, T_ + (V(.02, .14, .20) if s < 0 else V(-.13, .00, .25))))
            a = track(n, (0, 0), (6, -70), (12, -60), (20 + o, 30), (28 + o, 0), (36, -18 if s < 0 else -44), (60, -18 if s < 0 else -46))
        else:
            p = track(n, (0, T_), (6, T_ + [0, -.34, .10]), (12 + o, T_ + [.02 * s, -.10, .34]), (19 + o, T_ + [.03 * s, .22, .30]), (27 + o, T_ + [.02 * s, -.26, .06]), (36, T_ + (V(.02, -.10, .10) if s < 0 else V(-.12, .08, .16))), (60, T_ + (V(.02, -.10, .10) if s < 0 else V(-.12, .10, .16))))
            a = track(n, (0, 0), (6, -50), (12 + o, -20), (19 + o, 20), (27 + o, -40), (36, -8 if s < 0 else -26))
        p = p + col(0 * f, .05 * np.sin(f * 1.7 + o) * smoothstep(33, 36, f) * smoothstep(52, 40, f), 0 * f)
        lg.tuck(c, k, p, one(a))
        w_ = smoothstep(0, 5, f)
        for b in (R.i[b] for b in CY[k]):
            c.q[:, b] = q_slerp(kept.q[:, b], c.q[:, b], w_)
    c = mirrored(c)
    base = mirrored(base)
    c.p[:, 2] = 0
    stand_on(c, bare)
    laid(c, ("Tail1", "Tail2", "Tail3"), smoothstep(29, 37, f), .040)
    stand_on(c, bare)
    hop = np.maximum(np.sin(np.pi * np.clip((f - 14) / 11, 0, 1)), 0) * .20 + np.maximum(np.sin(np.pi * np.clip((f - 27) / 6, 0, 1)), 0) * .035
    c.p[:, 2] += hop
    z0 = base.p[0, 2]
    c.p[:, 2] = c.p[:, 2] * smoothstep(0, 5, f) + (1 - smoothstep(0, 5, f)) * np.maximum(z0, c.p[:, 2])
    low = bare.low(c)
    c.p[:, 2] += np.maximum(-low, 0)
    c.p[:, 1] -= .20 * smoothstep(4, 30, f)
    lg.said("death_front")
    out["death_front"] = (c, {})
    # ---- howl: as long as the sounds are (2.5 s)
    n = 77
    f = np.arange(n)
    c = Clip(R, n)
    up_ = one(track(n, (0, 0), (4, -.12), (13, 1.04), (18, 1), (60, 1), (73, 0), (76, 0)))
    q = np.sin(f * 1.25) * smoothstep(13, 19, f) * smoothstep(63, 57, f)
    c.move(col(0 * f, -.05 * up_, -.052 - .035 * up_ + .004 * q))
    c.turn("Hips", col(1.5 + 6 * up_, 0 * f, 0 * f))
    c.turn("Spine", col(-2 - 1 * up_, 0 * f, 0 * f))
    c.turn("Chest", col(-1.5 + 5 * up_ + .6 * q, 0 * f, 0 * f))
    neck(c, -30 + 80 * up_, -36 + 111 * up_ + 1.0 * q, -9 + 97 * up_ + 1.6 * q, 5 * np.sin(np.pi * f / 76) * up_, 0 * f, .95)
    ears(c, .10 + .72 * np.clip(up_, 0, 1))
    jaw(c, 9 - 4 * np.clip(up_, 0, 1) + 2.2 * q)
    tongue(c, .28 * (1 - np.clip(up_, 0, 1)), 9 * (1 - np.clip(up_, 0, 1)))
    tail(c, 6 - 8 * up_ + 2 * q, 4 * np.sin(2 * np.pi * f / 76), 3)
    for k in CY:
        lg.put(c, k, (0, 0, 0), 0.0)
    digits(c, CY_TOES)
    lg.said("howl")
    out["howl"] = (c, {})
    return out


# ================================================================ all
# ================================================================ fly
def aimed(c, bone, d, w=1.0):
    """The bone points along d (n,3) in the world, by w; it does not twist."""
    r = c.rig
    i = r.i[bone]
    Q, _ = c.world()
    a = q_rot(Q[:, i], np.broadcast_to(norm(r.T[i] - r.J[i]), (len(c), 3)))
    q = q_mul(q_between(a, norm(np.broadcast_to(np.asarray(d, float), (len(c), 3)))), Q[:, i])
    c.q[:, i] = q_mul(q_inv(Q[:, r.par[i]]), q_slerp(Q[:, i], q, np.broadcast_to(np.asarray(w, float), len(c))))
    return c


def set_fly(R, skin):
    import fly_shapes as fs
    lg = Legs(R, SK)
    out = {}
    bare = skin.without("wings", "paper", "bristles", "arista", "claws")
    WINGS = [(s, sg, k) for s, sg in (("Left", -1), ("Right", 1)) for k in (1, 2, 3)]

    def buzz(c, turns, amp=25.0, on=1.0, rest=None, lean=0.0):
        """Six blades spread over the stroke, each somewhere else in every frame: that is all an eye gets of two hundred beats a second.
        turns: rounds of the flicker in the whole clip (whole numbers for loops). on (0..1): how much they beat; when they do not, the
        first blade of each side lies where `rest` says (degrees up, back) and the other two are folded away."""
        n = len(c)
        f = np.arange(n) / (n - 1)
        on = np.broadcast_to(np.asarray(on, float), n)
        lean = np.broadcast_to(np.asarray(lean, float), n)
        for s, sg, k in WINGS:
            ph = {1: 0, 2: .36, 3: .71}[k] + (0 if sg > 0 else .13)
            a = np.sin(2 * np.pi * (turns * f + ph))
            up = amp * a * np.where(k == 2, 1.0, .72)
            fwd = -.10 * up + lean
            tw = 13 * np.cos(2 * np.pi * (turns * f + ph))
            if rest is not None:
                r_up, r_back = (np.broadcast_to(np.asarray(x, float), n) for x in rest)
                off = 1 - on
                up, fwd, tw = up * on, fwd * on, tw * on - fs.TWIST[k - 1] * off * .7
                if k > 1:
                    c.size("%sWing%d" % (s, k), np.repeat(np.maximum(smoothstep(.0, .25, on), .004)[:, None], 3, 1))
                b_ = np.radians(r_back)
                flat = (col(0 * f, fs.RISE[k - 1] * off * sg, 0 * f), col(0 * f, 0 * f, -(r_back - fs.SWEEP[k - 1]) * off * sg),
                        col(-np.sin(b_), -np.cos(b_) * sg, 0 * f) * (r_up * off)[:, None])      # down into the plane of the body, back, up a little
            ax = fs.wing_frame(k)[:, 0] * [sg, 1, 1]
            c.turn("%sWing%d" % (s, k), ax * tw[:, None])
            for a_ in flat if rest is not None else ():
                c.turn("%sWing%d" % (s, k), a_)
            c.turn("%sWing%d" % (s, k), col(0 * f, 0 * f, fwd * sg))
            c.turn("%sWing%d" % (s, k), col(0 * f, -up * sg, 0 * f))
        return c

    def strip(c, loop, down=(0, 0, -1.0), stiff=26.0, damp=9.5, **k):
        for b, most in (("Paper1", 118 if down[1] < -1 else 82), ("Paper2", 52), ("Paper3", 52)):
            pendulum(c, b, .17, loop, damp, down=down, stiff=stiff, most=most, **k)
        return c

    def sponge(c, a, long_=1.0):
        """a: forward in degrees; long_: how far it is out."""
        n = len(c)
        long_ = np.broadcast_to(np.asarray(long_, float), n)
        c.turn("HeadProboscis", col(np.broadcast_to(np.asarray(a, float), n), 0 * long_, 0 * long_))
        c.size("HeadProboscis", col(1.04 - .04 * long_, 1.04 - .04 * long_, long_))
        return c
    HANG = {"F": V(-.055, -.105, .130), "M": V(-.095, -.030, .030), "H": V(-.070, .015, -.010)}
    TRAIL = {"F": V(-.185, -.165, .255), "M": V(-.215, -.215, .195), "H": V(-.170, -.075, .215)}
    BEND = {"F": -26.0, "M": 0.0, "H": 10.0}

    def dangle(c, base, sway, m=1, loop=True, more=None, turn=None, amp=1.0):
        """Legs that hang: base in the body, a little late with everything."""
        n = len(c)
        t = np.arange(n) / (n - 1)
        for k in SK:
            s, ph = SIDE[k[0]], {"LF": 0, "RF": .37, "LM": .62, "RM": .13, "LH": .81, "RH": .45}[k]
            w = lambda q, h: np.sin(2 * np.pi * (q * t + ph + h))
            p = lg.tip[k] + base[k[1]] * [s, 1, 1] + amp * col(.012 * w(m, .2), sway * w(m, 0) + .010 * w(3 * m, .1), .014 * w(2 * m, .4))
            a = BEND[k[1]] + amp * 7 * w(m, .3)
            if more and k in more:
                p, a = p + more[k][0], a + more[k][1]
            lg.tuck(c, k, p, a if turn is None else a + turn[k[1]])
        return c
    # ---- idle: hangs in the air, turns with a jerk, looks at you with eight thousand eyes
    n = 61
    f = np.arange(n)
    c = Clip(R, n)
    yaw = one(track(n, (0, 0), (9, 0), (12, 13), (15, 11), (28, 12), (31, -11), (34, -9), (47, -10), (50, 1.5), (53, 0), (60, 0)))
    bank = np.gradient(yaw) * 2.2
    c.move(col(.030 * wave(n, 1, .1), .025 * wave(n, 1, .35), .030 * wave(n, 2, .1) + .010 * wave(n, 5)))
    c.turn("Hips", col(13 + 2.5 * wave(n, 2, .3), 3.0 * wave(n, 1, .2) - bank, 0 * f))
    c.turn("Hips", col(0 * f, 0 * f, yaw))
    c.turn("Abdomen", col(5 + 3 * wave(n, 2, .55) + 1.0 * wave(n, 7), 0 * f, late(yaw, 2, True) * -.35 + yaw * .30))
    level(c, "Head", col(3 + 2 * wave(n, 1, .6), -.35 * bank, late(yaw, -2.5, True)), .82)
    sponge(c, -26 + 9 * wave(n, 3, .2), .80 + .10 * wave(n, 3, .1))
    dangle(c, HANG, .020)
    rub = smoothstep(16, 19, f) * smoothstep(28, 25, f)                                        # washes its hands of it
    for k in ("LF", "RF"):
        s = SIDE[k[0]]
        q = V(.022 * s, .455, .205) + col(0 * f, .030 * np.sin(f * 1.9 + (0 if s > 0 else np.pi)), .012 * np.cos(f * 1.9 + (0 if s > 0 else np.pi)))
        lg.tuck(c, k, (lg.tip[k] + HANG["F"] * [s, 1, 1]) * (1 - rub[:, None]) + q * rub[:, None], BEND["F"] - 18 * rub)
    buzz(c, 23)
    strip(c, True)
    lg.said("idle")
    out["idle"] = (c.close(), {})
    # ---- walk: slow, nose level
    n = 25
    c = Clip(R, n)
    f = np.arange(n)
    c.move(col(.018 * wave(n, 1, .1), 0 * f, .016 * wave(n, 2, .1)))
    c.turn("Hips", col(-3 + 1.5 * wave(n, 2, .3), 2.6 * wave(n, 1, .2), 1.6 * wave(n, 1)))
    c.turn("Abdomen", col(4 + 2.2 * wave(n, 2, .55), 0 * f, -2 * wave(n, 1, -.1)))
    level(c, "Head", col(1.5 * wave(n, 2, .6), 0 * f, 0 * f), .80)
    sponge(c, -30 + 4 * wave(n, 2), .78)
    dangle(c, {k: HANG[k] * .6 + TRAIL[k] * .4 for k in HANG}, .016)
    buzz(c, 9)
    strip(c, True, (0, -.55, -1.0))
    lg.said("walk")
    out["walk"] = (c.close(), {"speed_mps": 1.5})
    # ---- run: nose down, everything folded
    n = 16
    c = Clip(R, n)
    f = np.arange(n)
    c.move(col(.006 * wave(n, 1, .1), 0 * f, .006 * wave(n, 1, .3)))
    c.turn("Hips", col(-21 + .8 * wave(n, 1, .3), 1.4 * wave(n, 1, .2), .8 * wave(n, 1)))
    c.turn("Abdomen", col(9 + 1.6 * wave(n, 1, .55), 0 * f, -1.2 * wave(n, 1, -.1)))
    level(c, "Head", col(-2 + .8 * wave(n, 1, .6), 0 * f, 0 * f), .80)
    sponge(c, -40, .70)
    dangle(c, TRAIL, .008, amp=.6)
    buzz(c, 6, lean=4)
    strip(c, True, (.12, -1.7, -.42), stiff=9)
    for b, a, ph in (("Paper1", 7, 0), ("Paper2", 13, .22), ("Paper3", 20, .44)):
        c.turn(b, col(a * wave(n, 2, -ph), 0 * f, .5 * a * wave(n, 1, .3 - ph)))
    lg.said("run")
    out["run"] = (c.close(), {"speed_mps": 5.0})
    # ---- attack: comes down with all six and the sponge first (frame 6), and then it eats
    n = 28
    c = Clip(R, n)
    f = np.arange(n)
    c.move(track(n, (0, [0, 0, 0]), (3, [0, -.13, .10]), (6, [0, .34, -.10]), (9, [0, .30, .0]), (12, [0, .36, -.10]), (15, [0, .30, .01]), (18, [0, .34, -.08]), (22, [0, .12, .06]), (27, [0, 0, 0])))
    pit = one(track(n, (0, 13), (3, 34), (6, -27), (9, -17), (12, -29), (15, -18), (18, -26), (22, 6), (27, 13)))
    c.turn("Hips", col(pit, 0 * f, one(track(n, (0, 0), (6, 0), (12, 7), (18, -6), (27, 0)))))
    c.turn("Abdomen", col(one(track(n, (0, 5), (3, -14), (6, 24), (12, 18), (18, 20), (23, 0), (27, 5))), 0 * f, 0 * f))
    level(c, "Head", col(one(track(n, (0, 3), (3, 16), (6, -24), (9, -12), (12, -26), (15, -13), (18, -24), (22, 2), (27, 3))), 0 * f, 0 * f), .82)
    sponge(c, one(track(n, (0, -26), (3, -42), (6, 24), (9, 2), (12, 24), (15, 2), (18, 22), (22, -20), (27, -26))), one(track(n, (0, .80), (3, .70), (6, 1.36), (9, 1.05), (12, 1.36), (15, 1.05), (18, 1.32), (22, .85), (27, .80))))
    grab = one(track(n, (0, 0), (3, .55), (6, 1), (18, .92), (24, .1), (27, 0)))[:, None]
    wide = {"F": V(-.045, .040, .185), "M": V(-.030, .290, .110), "H": V(-.080, .250, .035)}
    back = one(track(n, (0, 0), (2, .7), (3, 1), (5, 0), (27, 0)))[:, None]
    for k in SK:
        s = SIDE[k[0]]
        o = {"LF": 0, "RF": 1.1, "LM": 2.2, "RM": .7, "LH": 1.6, "RH": 2.9}[k]
        p = lg.tip[k] + (HANG[k[1]] * (1 - grab) + wide[k[1]] * grab) * [s, 1, 1] + back * V(.05 * s, -.05, .07) + col(0 * f, .022 * np.sin(f * .95 + o), .026 * np.sin(f * 1.25 + o)) * grab
        lg.tuck(c, k, p, BEND[k[1]] + 24 * grab[:, 0])
    buzz(c, 10.4, lean=6 * grab[:, 0])
    strip(c, False, (0, -.2, -1.0))
    lg.said("attack")
    out["attack"] = (c, ev(6))
    # ---- hit
    n = 16
    c = Clip(R, n)
    f = np.arange(n)
    c.move(track(n, (0, [0, 0, 0]), (3, [-.10, -.17, -.06]), (6, [-.12, -.14, -.12]), (10, [-.04, -.05, .03]), (15, [0, 0, 0])))
    c.turn("Hips", track(n, (0, [13, 0, 0]), (3, [30, -34, 20]), (6, [4, 26, -12]), (10, [17, -8, 5]), (15, [13, 0, 0])))
    c.turn("Abdomen", track(n, (0, [5, 0, 0]), (3, [-15, 0, 12]), (6, [16, 0, -8]), (15, [5, 0, 0])))
    level(c, "Head", track(n, (0, [3, 0, 0]), (3, [18, -16, 9]), (6, [-9, 12, -7]), (15, [3, 0, 0])), .82)
    sponge(c, one(track(n, (0, -26), (3, 12), (7, -10), (15, -26))), one(track(n, (0, .80), (3, 1.2), (15, .80))))
    j_ = one(track(n, (0, 0), (3, 1), (7, .5), (15, 0)))[:, None]
    for k in SK:
        s, o = SIDE[k[0]], {"LF": 0, "RF": 2.1, "LM": 4.0, "RM": 1.2, "LH": 3.0, "RH": 5.2}[k]
        p = lg.tip[k] + HANG[k[1]] * [s, 1, 1] + j_ * (V(-.05 * s, {"F": -.10, "M": .02, "H": .12}[k[1]], .14) + .06 * col(np.sin(1.1 * f + o), np.cos(1.3 * f + o), np.sin(1.7 * f + o)))
        lg.tuck(c, k, p, BEND[k[1]] - 26 * j_[:, 0] * (1 if k[1] == "F" else -1))
    buzz(c, 5.7, amp=25 + 12 * j_[:, 0])
    strip(c, False)
    lg.said("hit")
    out["hit"] = (c, ev(3))
    # ---- death: on its back, round and round, stops, once more, and that was it
    n = 57
    c = Clip(R, n)
    f = np.arange(n)
    spin = one(track(n, (0, 0), (4, 15), (7, 60), (23, 640), (27, 676), (33, 680), (35, 690), (41, 826), (44, 838), (56, 839)))
    c.move(track(n, (0, [0, 0, 0]), (3, [-.04, -.05, .06]), (7, [.10, -.10, -.12]), (15, [.14, -.16, 0]), (23, [.04, -.20, 0]), (56, [.05, -.20, 0])))
    c.turn("Hips", col(one(track(n, (0, 13), (3, 24), (7, 6), (12, -7), (18, 5), (26, 0), (56, 0))) + 3.0 * np.sin(f * 1.7) * smoothstep(8, 10, f) * smoothstep(27, 23, f), 0 * f, 0 * f))
    c.turn("Hips", col(0 * f, one(track(n, (0, 0), (3, -24), (7, 128), (9, 186), (12, 174), (15, 183), (22, 178), (56, 180))) + 4.0 * np.sin(f * 1.3) * smoothstep(9, 12, f) * smoothstep(27, 22, f), 0 * f))
    c.turn("Hips", col(0 * f, 0 * f, spin))
    c.turn("Abdomen", col(one(track(n, (0, 5), (3, -12), (8, 12), (26, 8), (46, 15), (56, 15))) + 5 * np.sin(f * .9) * smoothstep(10, 12, f) * smoothstep(46, 30, f), 0 * f, 3 * np.sin(f * .7) * smoothstep(10, 12, f) * smoothstep(46, 30, f)))
    c.turn("Head", track(n, (0, [-10, 0, 0]), (4, [12, -10, 8]), (9, [-8, 5, -6]), (24, [-4, 0, 5]), (44, [-12, 6, 9]), (56, [-12, 6, 9])))
    sponge(c, one(track(n, (0, -26), (4, 8), (24, -4), (34, 14), (44, -12), (56, -14))), one(track(n, (0, .80), (4, 1.15), (24, .95), (34, 1.30), (46, 1.12), (56, 1.12))))
    for k in SK:
        s = SIDE[k[0]]
        o = {"LF": 0, "RF": 2, "LM": 3, "RM": 1, "LH": 2, "RH": 4}[k]
        T0 = lg.tip[k]
        shut = V({"F": .036, "M": .064, "H": .042}[k[1]] * s, {"F": .285, "M": .070, "H": -.150}[k[1]], {"F": .175, "M": .150, "H": .190}[k[1]])
        open_ = T0 + V(-.03 * s, {"F": -.02, "M": 0, "H": .06}[k[1]], .10)
        go = smoothstep(7, 10, f) * smoothstep(40 + o, 26 + o, f)
        p = track(n, (0, T0 + HANG[k[1]] * [s, 1, 1]), (6 + o * .5, open_), (20 + o, open_ * .6 + shut * .4 - V(0, 0, .05)), (31 + o, shut * .55 + open_ * .45 - V(0, 0, .06)), (42 + o, shut), (56, shut))
        p = p + go[:, None] * col(.055 * np.sin(1.5 * f + 2.1 * o), .070 * np.sin(1.2 * f + 1.3 * o), .045 * np.sin(1.9 * f + o))
        lg.tuck(c, k, p, one(track(n, (0, BEND[k[1]]), (20 + o, 6), (42 + o, {"F": -58, "M": -30, "H": 52}[k[1]]), (56, {"F": -58, "M": -30, "H": 52}[k[1]]))))
    on = np.clip(smoothstep(2.5, .5, f) + smoothstep(8.5, 10.5, f) * smoothstep(27, 23.5, f) + smoothstep(33.5, 35.5, f) * smoothstep(42.5, 40, f), 0, 1)      # shut while it falls
    buzz(c, 21.3, amp=25, on=on, rest=(3.4, one(track(n, (0, 58), (3, 85), (8, 85), (10, 58), (12, 14), (34, 12), (42, 21), (56, 21)))))
    land = smoothstep(6, 9, f)
    # on its back the blades may not beat through the floor
    for s, sg, k in WINGS:
        c.turn("%sWing%d" % (s, k), col(0 * f, sg * land * on * {1: 48.0, 2: 24.0, 3: 0.0}[k], 0 * f))
    stand_on(c, bare, land)
    for s, sg, k in WINGS:                       # and what still does is lifted until the tip lies on it
        i = R.i["%sWing%d" % (s, k)]
        L = np.linalg.norm(R.T[i] - R.J[i])
        J0, T0 = c.world()[1][:, i], c.ends()[:, i]
        d = (T0 - J0) / L
        dz = np.maximum(d[:, 2], np.clip((.035 - J0[:, 2]) / L, -1, .9))
        h = np.sqrt(1 - dz ** 2)
        aimed(c, "%sWing%d" % (s, k), np.c_[norm(d[:, :2]) * h[:, None], dz], land)
    # the strip: over its end and then along the floor behind it, round and round
    a = np.radians(spin)
    way = lambda x, y, z_: np.stack([x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a), np.broadcast_to(z_, n)], -1)
    air = c.copy()
    strip(air, False)
    slow = np.gradient(spin) / 40
    aimed(c, "Paper1", way(.10 - .25 * slow, -1, -.20))
    for b, tx, z1 in (("Paper2", .30, .060), ("Paper3", .75, .016)):
        i = R.i[b]
        zb = c.world()[1][:, i, 2]
        dz = np.clip((z1 - zb) / np.linalg.norm(R.T[i] - R.J[i]), -.95, .4)
        h = np.sqrt(1 - dz ** 2)
        g = way(tx - .8 * slow, -1, 0 * f)
        aimed(c, b, np.c_[norm(g[:, :2]) * h[:, None], dz])
    c = blend(air, c, land, ["Paper1", "Paper2", "Paper3"])
    lg.said("death")
    out["death_back"] = (c, {})
    # the lowest point of the hover is the origin, for all that fly
    up = .02 - bare.low(out["idle"][0]).min()
    print("   raised by %.3f" % up)
    for k in ("idle", "walk", "run", "attack", "hit"):
        out[k][0].move((0, 0, up))
    c.move(np.outer(1 - smoothstep(3, 8, f), V(0, 0, up)))
    out["death_front"] = (c.copy(), {})
    return out


def made(cid):
    d = crowd.load(cid)
    R = d["extra"]["rig"]
    S = globals()["set_" + cid](R, beast.Skin(d, R))
    clips = {k: v[0] for k, v in S.items()}
    meta = {k: {"length_s": round((len(v[0]) - 1) / 30, 3), "loop": k in LOOPS, **v[1]} for k, v in S.items()}
    return clips, meta


MOUTH = {"spitter": ("HeadLips", "throw")}
gd = lambda p: [round(float(x), 3) for x in (p[0], p[2], -p[1])]


def boxes(clips, skin, meta):
    """Room every clip needs, in Godot's axes: into meta, and all of them together: [[min], [max]]."""
    al = []
    for k, c in clips.items():
        V = skin.at(c)
        a, b = gd(V.min((0, 1))), gd(V.max((0, 1)))
        a[2], b[2] = b[2], a[2]
        meta[k]["box"] = [a, b]
        al.append((a, b))
    return [np.min([a for a, _ in al], 0).tolist(), np.max([b for _, b in al], 0).tolist()]


def build(cid):
    d = crowd.load(cid)
    R = d["extra"]["rig"]
    clips, meta = made(cid)
    skin = beast.Skin(d, R)
    beast.check(clips, skin, LOOPS)
    more = {"extra_bones": R.names, "box": boxes(clips, skin, meta), **d["extra"].get("json", {})}
    if cid in MOUTH:  # where the shot comes from, in the model at the moment of the event
        b, k = MOUTH[cid]
        f = int(round(meta[k]["event_s"] * 30))
        more["muzzle"] = {"bone": b, k: gd(clips[k].ends()[f, R.i[b]])}
    beast.export(cid, d, R, clips, meta, more=more)


if __name__ == "__main__":
    for i in sys.argv[1:]:
        t = time.time()
        build(i)
        print(i, "done in %.0fs" % (time.time() - t))
