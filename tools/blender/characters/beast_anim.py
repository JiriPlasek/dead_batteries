"""Clips of everything on more than two legs, and the export. venv: python beast_anim.py skitterer [...]   (after beast_paint.py)
A new set_<id>(R, skin) returns {clip: (Clip, {"event_s" | "speed_mps": ...})}."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import beast, crowd
from lib.beast import Clip, Legs, blend, hold, late, level, pendulum, rv, stand_on, track, wave

LOOPS = ("idle", "walk", "run", "aim", "fly")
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


# ================================================================ all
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
