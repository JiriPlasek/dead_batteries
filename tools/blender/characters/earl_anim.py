"""Big Earl, step 6 (venv): how a building learns to walk, and the finished files.
python earl_anim.py            ->  game/assets/characters/big_earl.glb, big_earl.json
python earl_anim.py --check    prints floors and joint angles of every clip"""
import json
import pickle
import sys

import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from earl_move import *  # noqa
from earl_cut import PIECES  # noqa
from lib import crowd, glb  # noqa

from lib.moves import hand_rot as moves_hand  # noqa
SPAN = .96          # metres per walking cycle at 1.8 m
CRAWL = .46
CLIPS = {}
ORDER = ["statue", "wake", "idle", "walk", "stomp", "death", "stagger", "laugh", "gun_draw", "gun_aim", "gun_shoot", "gun_holster", "lasso_spin", "lasso_low",
         "ground_punch", "sweep_kick", "flick", "throw", "kneel_fall", "crawl", "crawl_slam_l", "crawl_slam_r", "crawl_death"]
F0 = lambda k, f: (f,) + tuple(k)


def clip(fn):
    CLIPS[fn.__name__[2:]] = fn
    return fn


class Out:
    """A finished clip with what the game wants to know about it."""

    def __init__(self, c, loop=False, events=(), seconds=None, gun=None, cig=None, **info):
        c = Clip(untwist(c.q, IDLE.c.q[0]), c.p)
        self.c, self.loop, self.events, self.info = c, loop, list(events), info
        self.w = World(c, gun, cig)
        self.seconds = (len(c) - 1) / 30 if seconds is None else seconds
        self.fps = (len(c) - 1) / self.seconds if self.seconds else 30.0


# ---------------------------------------------------------------- layers with their own timing
def grip(c, side, keys):
    """[(frame, name of a hand[, "!"])]"""
    return grip_with(c, side, keys, fingers)


def drift(c, **bones):
    """Adds slow curves: bone=(f, 3) degrees."""
    for b, v in bones.items():
        c.rot(b, v)
    return c


IDLE = pose()
IDLE.boots(FOOT_L, FOOT_R)
STAT_L, STAT_R = (-.1338, .114, 0, 0, 5), (.1338, .114, 0, 0, -6)
HEAD0 = (8, 0, 0)


# ================================================================ 1
@clip
def c_statue():
    return Out(hold(EP(), 2), note="one pose, hand up")


@clip
def c_wake():
    n = 106
    s = EP()
    lean = lambda x, z, r, b, t, l: EP().hips(x, -.006, z, pitch=2, roll=r).spine(b, t, l)
    a1 = lean(.004, .845, 0, 2, 3, -1)
    # the raised arm comes down in jerks, the other one lets go of the belt
    a2 = lean(.012, .842, 1, 4, 6, 2).shrug(0, 3)
    a2.arm("Right", (.34, .10, .02), (.7, -.5, -.6), (.35, .8, .35), (-.2, .2, -1))
    a3 = lean(.030, .838, 3, 6, -2, 3)
    a3.arm("Right", (.27, .08, -.34), (.7, -.7, .0), (.25, .4, -1), (-1, .2, 0)).arm("Left", (-.12, .16, -.36), (-.9, -.6, .1), (.1, .3, -1), (.8, -.4, 0))
    a4 = lean(.066, .834, 6, 9, -6, 7)
    a4.arm("Right", (.30, .10, -.28), (.6, -.8, .1), (.3, .5, -1), (-1, .2, -.2)).arm("Left", (-.27, .12, -.30), (-.7, -.7, .1), (-.25, .5, -1), (1, .2, -.2))
    a5 = lean(.074, .826, 8, 14, -8, 8)
    a5.arm("Right", (.31, .13, -.26), (.6, -.8, .2), (.3, .6, -1), (-1, .2, -.2)).arm("Left", (-.25, .17, -.32), (-.7, -.7, .2), (-.2, .6, -1), (1, .2, -.2))
    # the left boot comes off
    b1 = lean(.070, .842, 4, -4, 8, 4)
    b1.arm("Right", (.36, -.02, -.16), (.4, -.9, .2), (.6, .2, -1), (-.8, .3, -.4)).arm("Left", (-.36, .06, -.10), (-.4, -.9, .1), (-.7, .3, -.7), (.6, .2, -.8))
    b2 = lean(.010, .806, -2, 10, 2, -2)
    b2.arm("Right", (.27, .06, -.34), (.6, -.8, .1), (.2, .4, -1), (-1, .2, 0)).arm("Left", (-.24, .10, -.34), (-.6, -.8, .1), (-.1, .4, -1), (1, .2, 0))
    # now the right one
    d1 = lean(-.070, .818, -7, 12, 7, -7)
    d1.arm("Right", (.26, .14, -.32), (.6, -.8, .2), (.2, .6, -1), (-1, .2, -.2)).arm("Left", (-.30, .10, -.28), (-.6, -.8, .1), (-.3, .5, -1), (1, .2, -.2))
    d2 = lean(-.078, .808, -9, 16, 9, -8)
    d2.arm("Right", (.24, .17, -.34), (.6, -.8, .2), (.2, .6, -1), (-1, .2, -.2)).arm("Left", (-.30, .13, -.27), (-.6, -.8, .2), (-.3, .6, -1), (1, .2, -.2))
    e1 = lean(-.072, .836, -4, -4, -8, -4)
    e1.arm("Right", (.35, .06, -.10), (.4, -.9, .1), (.7, .3, -.7), (-.6, .2, -.8)).arm("Left", (-.35, -.02, -.18), (-.4, -.9, .2), (-.6, .2, -1), (.8, .3, -.4))
    e2 = pose(hips=(.0, .0, .788), rot=(7, 0, 1), spine=(13, 0, 1))
    c = play([(0, s), (30, s), (33, a1), (39, a2, "!"), (42, a2), (48, a3, "!"), (52, a4), (60, a5), (64, b1, "!"), (72, b2, "!"), (76, b2), (82, d1), (88, d2), (91, e1, "!"), (99, e2, "!"), (106 - 1, IDLE)], n)
    shiver(c, [(0, 0), (6, .15), (28, .35), (32, .2), (50, .5), (61, 1.1), (64, .3), (78, .4), (87, 1.1), (91, .2), (105, 0)], .8, 4)
    look(c, [(0, 0, 0, 0), (20, 0, 0, 0), (23, 4, -24, 0, "!"), (29, 4, -25, 0), (32, 12, 20, 3, "!"), (41, 13, 21, 3), (45, 26, 6, 0, "!"), (60, 28, 10, -3), (65, -8, -4, 4), (73, 14, -4, 0), (87, 28, -12, 3), (92, -10, 4, -4), (99, 14, 0, 0), (105, *HEAD0)])
    grip(c, "Right", [(0, "statue"), (8, "statue"), (10, "half", "!"), (12, "statue"), (16, "open"), (21, "claw", "!"), (27, "claw"), (31, "fist"), (38, "open"), (52, "claw"), (62, "fist"), (68, "open"), (105, "half")])
    grip(c, "Left", [(0, "statue"), (13, "statue"), (15, "half", "!"), (18, "statue"), (44, "statue"), (50, "claw"), (61, "fist"), (67, "open"), (86, "fist"), (93, "open"), (105, "half")])
    bite(c, [(0, 0), (56, 0), (61, 4), (64, 20, "!"), (70, 6), (86, 5), (91, 22, "!"), (98, 6), (105, 0)])
    for f, a in ((23, .35), (32, .35), (39, .5), (48, .4), (72, 1.0), (99, 1.1)):
        thud(c, f, a)
    L = [F0(STAT_L, 0), F0(STAT_L, 50), (54, -.1338, .114, 0, 2, 5), (57, -.1338, .114, 0, -1.5, 5), (61, -.1338, .114, 0, 5, 5), (62, -.1338, .114, .004, 7, 5), (65, -.150, .150, .150, 16, 7), (68, -.156, .135, .130, 4, 9), (72, *FOOT_L, "!"), (105, *FOOT_L)]
    R = [F0(STAT_R, 0), F0(STAT_R, 77), (81, .1338, .114, 0, 2, -6), (84, .1338, .114, 0, -1.5, -6), (88, .1338, .114, 0, 5, -6), (89, .1338, .114, .004, 7, -6), (92, .150, .165, .160, 16, -8), (95, .160, .150, .135, 4, -10), (99, *FOOT_R, "!"), (105, *FOOT_R)]
    c = stand(c, L, R)
    return Out(c, events=[(62, "left boot tears loose", "foot_l"), (72, "left boot lands", "foot_l"), (89, "right boot tears loose", "foot_r"), (99, "right boot lands", "foot_r")], cracks_start=.2)


@clip
def c_idle():
    n = 120
    c = hold(IDLE, n + 1)
    w = 2 * np.pi * np.arange(n + 1) / n
    o = 0 * w
    c.p += np.stack([.017 * np.sin(w), .003 * np.sin(2 * w), -.005 * (1 - np.cos(2 * w)) * .5 - .004 * np.sin(w) ** 2], -1)
    drift(c, Hips=np.stack([.6 * np.sin(2 * w + 1), 1.2 * np.sin(w - .6), 1.4 * np.sin(w)], -1), Spine=np.stack([1.4 * np.sin(w + 2.2), 1.5 * np.sin(w - .9), -1.0 * np.sin(w - .2)], -1),
          Chest=np.stack([1.2 * np.sin(w + 1.8), 1.5 * np.sin(w - 1.2), -.8 * np.sin(w - .4)], -1),
          LeftUpperArm=np.stack([2.2 * np.sin(w - 1.0), o, 1.5 * np.sin(w + .4)], -1), RightUpperArm=np.stack([2.2 * np.sin(w - .7), o, 1.5 * np.sin(w + .8)], -1),
          LeftLowerArm=np.stack([o, o, 2.0 * np.sin(w - 1.6)], -1), RightLowerArm=np.stack([o, o, 2.0 * np.sin(w - 1.3)], -1))
    look(c, [(0, *HEAD0), (22, *HEAD0), (27, 12, 21, -2, "!"), (62, 13, 22, -2), (67, 11, -20, 2, "!"), (102, 11, -21, 2), (110, *HEAD0), (120, *HEAD0)])
    for f, a in ((27, .22), (67, .22)):
        e = np.where(np.arange(n + 1) > f, np.exp(-(np.arange(n + 1) - f) / 5.0) * np.sin(2 * np.pi * (np.arange(n + 1) - f) / 6), 0)
        c.rot("Head", np.array([0, 3.0, 0])[None] * e[:, None] * (1 if f == 27 else -1))
    grip(c, "Right", [(0, "half"), (40, "half"), (43, "claw", "!"), (47, "half"), (50, "claw"), (54, "half"), (90, "half"), (98, "fist"), (106, "half"), (120, "half")])
    grip(c, "Left", [(0, "half"), (74, "half"), (84, "fist"), (92, "half"), (120, "half")])
    return Out(loopfix(stand(c, FOOT_L, FOOT_R)), loop=True)


def gait(n, span, lift=.075, stance=.62, shift=0.0, wide=.118, toe=(-13, 27, 34)):
    """Boot tracks of a walk on the spot, left boot lands at frame 0."""
    out = {}
    for s, sg, ph0 in (("Left", -1, 0.0), ("Right", 1, .5)):
        u = (np.arange(n + 1) / n - ph0) % 1.0
        half = span * stance / 2
        y = half - span * u
        v = np.clip((u - stance) / (1 - stance), 0, 1)
        m = span * (1 - stance)
        # swing: leaves with the speed of the ground, arrives with it
        h = (2 * v ** 3 - 3 * v ** 2 + 1) * -half + (v ** 3 - 2 * v ** 2 + v) * -m + (-2 * v ** 3 + 3 * v ** 2) * half + (v ** 3 - v ** 2) * -m
        y = np.where(u < stance, y, h) + shift
        z = np.where(u < stance, 0, lift * np.sin(np.pi * v ** .85) ** 1.3)
        pitch = PchipInterpolator([0, .045, .10, stance * .70, stance, stance + .07, stance + .20, .93, 1.0], [toe[0], toe[0] * .35, 0, 0, toe[1], toe[2], 6, toe[0] - 2, toe[0]])(u)
        out[s] = np.stack([np.full(n + 1, sg * wide), y, z, pitch, np.full(n + 1, -sg * 7.0)], -1)
    return out


@clip
def c_walk():
    n = 54
    t = np.arange(n + 1) / n
    w = 2 * np.pi * t
    ps = []
    for i in range(n + 1):
        a = w[i]
        armr, arml = np.cos(a - .30), -np.cos(a - .30)  # right arm with the left boot
        R = ((.200 - .02 * armr, .015 + .175 * armr, -.438 + .050 * armr ** 2 + .020 * max(armr, 0)), (.55, -.8, .05), (-.05, .18 + .42 * armr, -1), (-1, .10, 0))
        L = ((-.192 + .02 * arml, .020 + .165 * arml, -.436 + .050 * arml ** 2 + .020 * max(arml, 0)), (-.55, -.8, .05), (.05, .18 + .42 * arml, -1), (1, .10, 0))
        # rocks over the boot he stands on, like a wardrobe being walked across a room
        side = np.cos(a - 2 * np.pi * .29)
        ps.append(pose(hips=(-.050 * side, .012 * np.cos(2 * a - .6), .794 + .013 * np.cos(2 * (a - 2 * np.pi * .30))), rot=(3 + 1.5 * np.cos(2 * a - .4), -10 * np.cos(a), -5.8 * side),
                       spine=(5 + 2.0 * np.cos(2 * a - .9), 15 * np.cos(a - .25), -3.4 * side), head=(8 - 2.0 * np.cos(2 * a - 1.1), -6 * np.cos(a - .35), 7.2 * side), R=R, L=L, shrug=(2 * max(arml, 0), 2 * max(armr, 0))).c)
    c = Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps]))
    # every step shakes him: a damped ring after each landing, wrapped around the loop
    f = np.arange(n + 1)
    for k in (0, n // 2):
        for wrap in (0, n):
            g = f - k - 1.0 + wrap
            e = np.where(g > 0, np.exp(-np.maximum(g, 0) / 5.0) * np.sin(2 * np.pi * g / 8), 0)
            c.p[:, 2] -= .013 * e
            for b, v in dict(Spine=(1.6, 0, 0), Chest=(1.4, 0, 0), Head=(-2.6, 0, 0), LeftUpperArm=(1.6, 0, 0), RightUpperArm=(1.6, 0, 0), Jaw=(1.5, 0, 0)).items():
                c.rot(b, np.array(v, float)[None] * e[:, None])
    g = gait(n, SPAN, shift=.045, wide=.130)
    c = stand(c, g["Left"], g["Right"])
    return Out(loopfix(c), loop=True, events=[(1, "left boot lands", "foot_l"), (n // 2 + 1, "right boot lands", "foot_r")], metres_per_cycle=SPAN)


@clip
def c_stomp():
    n = 49
    k1 = pose(hips=(-.082, -.010, .802), rot=(3, 3, -5), spine=(7, 4, -3), R=((.30, .08, -.32), (.6, -.8, .1), (.35, .4, -1), (-1, .1, -.3)), L=((-.32, .04, -.24), (-.6, -.8, .1), (-.5, .3, -1), (.9, .1, -.4)))
    k2 = pose(hips=(-.100, -.030, .806), rot=(-9, 8, -5), spine=(-2, 5, -5), shrug=(4, 6), R=((.40, .04, .02), (.5, -.8, -.4), (.7, .4, .5), (.1, .5, -1)), L=((-.42, .08, -.04), (-.5, -.8, -.3), (-.9, .3, .1), (.1, .3, -1)))
    k3 = pose(hips=(-.102, -.038, .808), rot=(-12, 9, -5), spine=(-6, 6, -5), shrug=(6, 9), R=((.38, .02, .10), (.5, -.8, -.4), (.6, .3, .8), (.1, .6, -1)), L=((-.41, .07, .02), (-.5, -.8, -.3), (-.9, .3, .3), (.1, .4, -1)))
    k4 = pose(hips=(.005, .085, .735), rot=(15, -4, 3), spine=(20, -6, 2), R=((.29, -.13, -.33), (.4, -.9, .2), (.3, -.2, -1), (-1, .1, .1)), L=((-.34, -.05, -.28), (-.4, -.9, .2), (-.5, -.1, -1), (1, .1, -.1)))
    k5 = pose(hips=(.010, .090, .722), rot=(17, -4, 3), spine=(23, -6, 2), R=((.27, -.08, -.36), (.4, -.9, .2), (.2, .0, -1), (-1, .1, .1)), L=((-.31, .0, -.32), (-.4, -.9, .2), (-.4, .1, -1), (1, .1, -.1)))
    c = play([(0, IDLE), (9, k1), (18, k2), (26, k3), (31, k4, "!"), (35, k5), (39, k5), (48, IDLE)], n)
    look(c, [(0, *HEAD0), (8, 14, -4, 0), (18, 34, -8, 2), (26, 36, -8, 2), (31, 6, -2, 0, "!"), (38, 8, -2, 0), (48, *HEAD0)])
    bite(c, [(0, 0), (14, 6), (26, 18), (31, 5, "!"), (40, 2), (48, 0)])
    grip(c, "Right", [(0, "half"), (18, "claw"), (31, "fist", "!"), (40, "fist"), (48, "half")])
    grip(c, "Left", [(0, "half"), (18, "claw"), (31, "fist", "!"), (40, "fist"), (48, "half")])
    shiver(c, [(0, 0), (18, .2), (26, .5), (28, 0), (48, 0)], .8, 7)
    thud(c, 31, 1.5)
    R = [F0(FOOT_R, 0), F0(FOOT_R, 5), (12, .150, .150, .16, 18, -8), (19, .140, .235, .385, 10, -6), (26, .140, .255, .425, 3, -6), (31, .150, .400, 0, 0, -6, "!"), (39, .150, .400, 0, 0, -6), (44, .156, .240, .045, 6, -9), (48, *FOOT_R)]
    c = stand(c, FOOT_L, R)
    return Out(c, events=[(31, "right boot slams down", "foot_r")])


@clip
def c_stagger():
    n = 37
    k1 = pose(hips=(-.010, -.060, .800), rot=(-9, 9, -2), spine=(-18, 12, -5), shrug=(6, 8), R=((.40, .10, .06), (.5, -.8, -.4), (.7, .7, .3), (.2, .3, -1)), L=((-.42, .06, -.06), (-.5, -.8, -.3), (-.9, .5, .0), (0, .3, -1)))
    k2 = pose(hips=(-.020, -.120, .782), rot=(-8, 10, -3), spine=(-14, 13, -6), shrug=(8, 10), R=((.40, .16, .12), (.6, -.7, -.5), (.6, .7, .5), (.2, .4, -1)), L=((-.42, .02, .02), (-.5, -.8, -.4), (-1, .3, .3), (0, .3, -1)))
    k3 = pose(hips=(-.030, -.125, .752), rot=(7, 6, -2), spine=(10, 8, -3), R=((.33, .16, -.22), (.6, -.8, .0), (.4, .7, -.7), (-.6, .3, -.8)), L=((-.36, .08, -.20), (-.6, -.8, .0), (-.6, .5, -.8), (.6, .3, -.8)))
    k4 = pose(hips=(-.025, -.100, .738), rot=(11, 4, -1), spine=(17, 4, 0), R=((.27, .14, -.34), (.6, -.8, .1), (.2, .6, -1), (-1, .2, -.2)), L=((-.28, .12, -.33), (-.6, -.8, .1), (-.3, .6, -1), (1, .2, -.2)))
    c = play([(0, IDLE), (3, k1, "!"), (8, k2), (12, k3, "!"), (17, k4), (22, k4), (36, IDLE)], n)
    look(c, [(0, *HEAD0), (3, -26, -20, 12, "!"), (9, -18, -26, 14), (15, 16, 4, -8), (22, 18, 6, -6), (36, *HEAD0)])
    bite(c, [(0, 0), (3, 22, "!"), (10, 16), (16, 4), (36, 0)])
    grip(c, "Right", [(0, "half"), (3, "open", "!"), (10, "open"), (18, "fist"), (28, "fist"), (36, "half")])
    grip(c, "Left", [(0, "half"), (3, "open", "!"), (10, "open"), (18, "claw"), (36, "half")])
    thud(c, 3, .7, T=5, tau=4, z=0)
    thud(c, 12, .9)
    L = [F0(FOOT_L, 0), F0(FOOT_L, 2), (7, -.168, -.02, .055, -4, 11), (12, -.182, -.165, 0, 0, 14, "!"), (21, -.182, -.165, 0, 0, 14), (27, -.168, -.02, .045, 8, 11), (33, *FOOT_L, "!"), (36, *FOOT_L)]
    c = stand(c, L, FOOT_R)
    return Out(c, events=[(12, "left boot catches him", "foot_l"), (33, "left boot back in place", "foot_l")])


@clip
def c_laugh():
    n = 61
    a = pose(hips=(0, .020, .816), rot=(-6, 0, 0), spine=(-8, 0, 0), L=BELT_L, R=BELT_R, shrug=(2, 2), lh="statue", rh="half")
    b = pose(hips=(0, .034, .812), rot=(-9, 0, 0), spine=(-12, 0, 0), L=BELT_L, R=BELT_R, shrug=(4, 4), lh="statue", rh="half")
    w1 = pose(hips=(0, -.020, .800), rot=(8, 0, 0), spine=(14, 0, 0), L=((-.10, .20, -.36), (-1, -.5, .1), (.3, .3, -1), (.6, -.8, 0)), R=((.10, .20, -.36), (1, -.5, .1), (-.3, .3, -1), (-.6, -.8, 0)))
    c = play([(0, IDLE), (7, w1), (14, a), (48, b), (60, IDLE)], n)
    look(c, [(0, *HEAD0), (7, 16, 0, 0), (14, -20, 0, 0), (30, -24, 5, 5), (46, -20, -5, -4), (52, 0, 0, 0), (60, *HEAD0)])
    # ho, ho, ho
    f = np.arange(n, dtype=float)
    env = smoothstep(9, 15, f) * smoothstep(54, 45, f)
    beat = .5 - .5 * np.cos(2 * np.pi * (f - 12) / 6.0)
    sharp = beat ** 1.6
    c.q[:, I["Jaw"]] = q_mul(REST_Q[I["Jaw"]], rv(np.stack([(9 + 17 * sharp) * env, 0 * f, 0 * f], -1)))
    c.p[:, 2] -= .010 * sharp * env
    o = 0 * f
    drift(c, Spine=np.stack([3.2 * sharp * env, o, 1.5 * np.sin(2 * np.pi * f / 24) * env], -1), Chest=np.stack([3.0 * sharp * env, o, 1.5 * np.sin(2 * np.pi * f / 24) * env], -1), Head=np.stack([-4.5 * sharp * env, o, o], -1),
          LeftShoulder=np.stack([-5 * sharp * env, o, o], -1), RightShoulder=np.stack([-5 * sharp * env, o, o], -1))
    w = smoothstep(4, 13, f) * smoothstep(60, 49, f)
    c = stick(stick(c, w=w, **ON_BELT), w=w, **ON_BELLY)
    grip(c, "Right", [(0, "half"), (13, "open"), (49, "open"), (60, "half")])
    c = stand(c, FOOT_L, FOOT_R)
    return Out(c, beats=[round((12 + 3 + 6 * k) / 30, 3) for k in range(6)])


def kneeling(side, x, y, down=-70.0, z=.180):
    """Ankle and foot of a leg whose knee is on the floor at (x, y); down: how far the toes point down."""
    return (x, y - np.sqrt(.36 ** 2 - (z - .06) ** 2), z), (0, 1, -.30), q_mul(q_exp(np.radians(np.array([down, 0, 0]))), CQ[I[side + "Foot"]])


def legs(p, l, r):
    p.ankle("Left", *l).ankle("Right", *r)
    return p


def prone(y=.60, z=.150, pitch=90, bend=0.0, nod=-40, turn=0, roll=0, lift=0.0, wide=(4, -7), knees=(-3, -3), feet=(-54, -50)):
    """Flat on the floor, chin on the ground: the brim lets him go no lower."""
    p = pose(hips=(0, y, z), rot=(pitch, 0, roll), spine=(bend, 0, 0), head=(nod, turn, 0))
    p.set(LeftUpperLeg=(3, 0, wide[0]), RightUpperLeg=(3, 0, wide[1]), LeftLowerLeg=(knees[0], 0, 0), RightLowerLeg=(knees[1], 0, 0), LeftFoot=(feet[0], 0, 10), RightFoot=(feet[1], 0, -14))
    sl, sr = p.at("LeftUpperArm"), p.at("RightUpperArm")
    p.arm("Left", (sl[0] - .27, sl[1] + .30, .060 + lift), (-1, -.2, .25), (-.25, 1, 0), (0, 0, -1), "open", "world")
    p.arm("Right", (sr[0] + .17, sr[1] - .43, .062 + lift * .8), (1, 0, .3), (.1, -1, 0), (0, 0, 1), "half", "world")
    return p


@clip
def c_death():
    n = 121
    k1 = pose(hips=(.0, -.070, .806), rot=(-10, -8, 2), spine=(-20, -10, 4), shrug=(8, 8), R=((.42, .04, .04), (.5, -.8, -.4), (.8, .5, .3), (.1, .3, -1)), L=((-.40, .12, .06), (-.5, -.8, -.4), (-.7, .7, .3), (0, .3, -1)))
    k2 = pose(hips=(-.020, -.120, .780), rot=(-4, -4, -2), spine=(-6, -4, -5), shrug=(6, 6), R=((.40, .10, -.04), (.5, -.8, -.4), (.8, .6, .0), (.1, .3, -1)), L=((-.40, .02, -.12), (-.5, -.8, -.2), (-.9, .3, -.3), (.3, .3, -1)))
    k3 = pose(hips=(.020, .030, .796), rot=(8, 5, 5), spine=(12, 6, 7), R=((.30, .20, -.24), (.6, -.8, .0), (.3, .8, -.6), (-.7, .3, -.7)), L=((-.38, .06, -.16), (-.6, -.8, -.1), (-.8, .4, -.5), (.5, .3, -.9)))
    k4 = pose(hips=(.045, .150, .765), rot=(10, 6, 3), spine=(16, 2, 4), R=((.25, .10, -.38), (.6, -.8, .1), (.2, .5, -1), (-1, .2, -.1)), L=((-.32, .04, -.30), (-.6, -.8, .1), (-.5, .3, -1), (1, .2, -.2)))
    k5 = pose(hips=(-.010, .165, .775), rot=(2, 0, -5), spine=(2, -4, -9), R=((.20, .02, -.43), (.6, -.8, .1), (.2, .2, -1), (-1, .2, -.1)), L=((-.25, .0, -.40), (-.6, -.8, .1), (-.3, .2, -1), (1, .2, -.1)))
    k6 = pose(hips=(.000, .175, .690), rot=(4, -2, 3), spine=(4, 0, 5), R=((.22, .04, -.41), (.6, -.8, .1), (.2, .3, -1), (-1, .2, -.1)), L=((-.25, .04, -.39), (-.6, -.8, .1), (-.3, .3, -1), (1, .2, -.1)))
    kn = kneeling("Left", -.150, .235), kneeling("Right", .160, .265)
    k7 = legs(pose(hips=(.005, .225, .412), rot=(2, -2, 1), spine=(12, 0, 2), R=((.20, .06, -.42), (.6, -.8, .1), (.1, .3, -1), (-1, .2, -.1)), L=((-.21, .07, -.42), (-.6, -.8, .1), (-.1, .3, -1), (1, .2, -.1))), *kn)
    k8 = legs(pose(hips=(.000, .215, .416), rot=(-6, -4, -3), spine=(-6, -4, -5), R=((.18, .0, -.44), (.6, -.8, .1), (.1, .1, -1), (-1, .2, -.1)), L=((-.18, .0, -.44), (-.6, -.8, .1), (-.1, .1, -1), (1, .2, -.1))), *kn)
    k9 = legs(pose(hips=(.004, .262, .410), rot=(9, -3, 2), spine=(6, -2, 2), R=((.18, -.02, -.44), (.6, -.8, .1), (.1, -.1, -1), (-1, .2, -.1)), L=((-.18, -.02, -.44), (-.6, -.8, .1), (-.1, -.1, -1), (1, .2, -.1))), *kn)
    k10 = legs(pose(hips=(.004, .470, .320), rot=(52, -2, 1), spine=(2, 0, 1), R=((.20, -.26, -.28), (.8, -.4, .6), (.2, -.7, -.7), (-.7, .3, -.2)), L=((-.24, -.22, -.26), (-.8, -.4, .6), (-.3, -.6, -.7), (.7, .3, -.2))),
               kneeling("Left", -.150, .240, -100, .150), kneeling("Right", .160, .268, -100, .150))
    d1, d2, d3 = prone(z=.150, pitch=91, nod=-26, lift=.10), prone(z=.168, pitch=88, bend=-4, nod=-44, lift=.05), prone(z=.150, pitch=90, nod=-40)
    keys = [(0, IDLE), (4, k1, "!"), (13, k2, "!"), (24, k3), (33, k4, "!"), (42, k5), (50, k6), (60, k7, "!"), (72, k8), (82, k9), (94, k10), (101, d1, "!"), (105, d2), (110, d3, "!"), (120, d3)]
    L = [F0(FOOT_L, 0), F0(FOOT_L, 2), (7, -.168, -.02, .060, -4, 11), (13, -.180, -.150, 0, 0, 14, "!"), (30, -.180, -.150, 0, 0, 14), (40, -.176, -.120, 0, 22, 12), (56, -.165, -.100, 0, 30, 9)]
    R = [F0(FOOT_R, 0), F0(FOOT_R, 21), (27, .165, .180, .075, 4, -9), (33, .168, .290, 0, 0, -9, "!"), (48, .168, .290, 0, 0, -9), (56, .165, .240, 0, 20, -9)]
    planted(keys, L, R, 52)
    c = play(keys, n)
    look(c, [(0, *HEAD0), (4, -24, 16, -12, "!"), (12, -14, 20, -14), (24, 16, 6, 8), (33, 24, -4, 10), (42, -4, 8, -14), (52, 10, 0, 6), (60, 26, 0, 4, "!"), (72, -18, 0, -5), (82, -10, 0, 0), (94, -14, 0, 0), (101, -24, 0, 0, "!"), (105, -44, 0, 0), (110, -40, 0, 0, "!"), (120, -40, 0, 0)])
    bite(c, [(0, 0), (4, 24, "!"), (14, 10), (30, 14), (60, 22, "!"), (72, 12), (90, 18), (101, 3, "!"), (120, 3)])
    grip(c, "Right", [(0, "half"), (4, "open", "!"), (30, "claw"), (60, "open", "!"), (84, "half"), (101, "open", "!"), (110, "half"), (120, "half")])
    grip(c, "Left", [(0, "half"), (4, "open", "!"), (36, "claw"), (60, "half", "!"), (101, "open"), (120, "open")])
    f = np.arange(n)
    w = smoothstep(57, 49, f)
    c = stand(c, L, R, w, w)
    thud(c, 4, .7, T=5, tau=4, z=0)
    thud(c, 13, .8)
    thud(c, 33, .9)
    thud(c, 60, 1.2)
    c = above(c, SHELL, start=50)
    return Out(c, events=[(13, "left boot catches him", "foot_l"), (33, "right boot catches him", "foot_r"), (60, "knees hit the ground", ("shin_l", "shin_r")), (101, "face and chest hit the ground", ("chest", "head"))])


SHELL = Shell()
SHELL_FREE = SHELL
# ================================================================ 2: the revolver
def world_gun(p):
    """Hand frame that holds the holstered revolver, for a pose whose hips are set."""
    Q, P = p.c.world(SK)
    Rh, Ph = mat_from_q(Q[0, I["Hips"]]), P[0, I["Hips"]]
    i = NAMES.index("hips")
    Rg, Pg = Rh @ REST_R3[i].T @ GUN_R, Ph + Rh @ REST_R3[i].T @ (GUN_P - REST_P3[i])
    R = Rg @ HELD_R.T
    return R, Pg - R @ HELD_P


def grab(p, up=0.0, out=(0, 0, 0)):
    """Right hand on the grip; up: how far the gun is out of the holster."""
    R, W = world_gun(p)
    axis = R @ HELD_R[:, 1]
    p.hand("Right", W - axis * up + np.asarray(out, float), (.55, -1, .10), rel="world", rot=q_from_mat(R))
    return p


def aim_pose(kick=0.0):
    """Arm straight out, barrel level."""
    k = kick
    p = pose(hips=(-.012, -.016 - .030 * k, .824 - .004 * k), rot=(-1 - 5 * k, 14 - 5 * k, -1), spine=(-1 - 8 * k, 17 - 8 * k, 2), head=(6 + 4 * k, -25 + 10 * k, 3), L=((-.150, .000, -.440), (-.6, -.8, .05), (-.02, .16, -1), (1, .1, 0)), rh="gun")
    a = np.radians(9 + 40 * k)
    y = V(0, np.cos(a), np.sin(a))
    e = np.radians(26 * k)
    r = .474 - .085 * k
    p.arm("Right", (-.030 + .02 * k, r * np.cos(e), r * np.sin(e) + .012), (.75, -.25, -1), y, (-1, 0, 0), "gun")
    return p


def holding(a, b, c=None, d=None, twirl=None):
    """Takes the revolver between the frames a and b, gives it back between c and d."""
    def go(w, i):
        f = np.arange(len(w.R), dtype=float)
        k = smoothstep(a, b, f) if b > a else np.ones(len(f))
        if c is not None:
            k = k * (1 - smoothstep(c, d, f))
        R, P = in_hand(w)
        if twirl:
            an = -2 * np.pi * smoothstep(*twirl, f)
            q = mat_from_q(q_exp(V(1, 0, 0)[None] * an[:, None]))
            piv = V(0, -.022, -.024)  # trigger guard
            P = P + np.einsum("fij,fj->fi", R, piv - np.einsum("fij,j->fi", q, piv))
            R = R @ q
        mix(i, w, R, P, k)
    return go


FEET_GUN = (FOOT_L, FOOT_R)


@clip
def c_gun_draw():
    n = 22
    a = pose(hips=(-.018, -.012, .816), rot=(4, -5, -3), spine=(9, -7, -5), head=(8, 6, 3), shrug=(0, 5), L=((-.200, .100, -.395), (-.6, -.8, .05), (-.15, .40, -1), (1, .1, -.1)), rh="open")
    grab(a, -.045, (.028, -.020, .0))
    b = grab(pose(hips=(-.022, -.010, .812), rot=(4, -6, -3), spine=(10, -9, -5), head=(8, 9, 3), shrug=(0, 5), L=((-.220, .110, -.385), (-.6, -.8, .05), (-.2, .45, -1), (1, .1, -.1)), rh="gun"))
    d = grab(pose(hips=(-.022, -.014, .816), rot=(2, -5, -3), spine=(6, -10, -5), head=(7, 10, 3), shrug=(0, 9), L=((-.220, .080, -.395), (-.6, -.8, .05), (-.2, .35, -1), (1, .1, -.1)), rh="gun"), .150)
    e = pose(hips=(-.016, -.016, .822), rot=(0, 5, -2), spine=(1, 4, -1), head=(6, -8, 3), L=((-.180, .030, -.425), (-.6, -.8, .05), (-.05, .2, -1), (1, .1, 0)), rh="gun")
    e.arm("Right", (.085, .185, -.175), (.65, -.9, -.35), (.02, 1, .10), (-1, 0, 0), "gun")
    c = play([(0, IDLE), (6, a), (9, b), (13, d), (17, e), (21, aim_pose())], n)
    grip(c, "Right", [(0, "half"), (5, "open"), (9, "gun"), (21, "gun")])
    c = stand(c, *FEET_GUN)
    return Out(c, seconds=.7, gun=holding(8, 10), events=[(9, "hand on the grip", tuple(b.at("RightHand"))), (21, "on target", None)])


@clip
def c_gun_aim():
    c = stand(hold(aim_pose(), 2), *FEET_GUN)
    o = Out(c, gun=holding(0, 0), note="one pose, barrel level")
    o.info["muzzle"] = godot(o.w.point("gun", MUZZLE)[0])
    return o


@clip
def c_gun_shoot():
    n = 15
    c = play([(0, aim_pose()), (1, aim_pose(.02), "!"), (4, aim_pose(.92), "!"), (6, aim_pose(1.0)), (10, aim_pose(.35)), (14, aim_pose())], n)
    bite(c, [(0, 0), (3, 14, "!"), (9, 5), (14, 0)])
    c = stand(c, *FEET_GUN)
    return Out(c, seconds=.45, gun=holding(0, 0), events=[(1, "shot", "muzzle")])


@clip
def c_gun_holster():
    n = 22
    e = pose(hips=(-.016, -.016, .820), rot=(1, 4, -2), spine=(3, 2, -1), head=(9, -6, 3), L=((-.180, .030, -.425), (-.6, -.8, .05), (-.05, .2, -1), (1, .1, 0)), rh="gun")
    e.arm("Right", (.105, .200, -.150), (.65, -.9, -.35), (.02, 1, .16), (-1, 0, 0), "gun")
    d = grab(pose(hips=(-.022, -.014, .816), rot=(3, -5, -3), spine=(8, -9, -5), head=(16, -10, 3), shrug=(0, 9), L=((-.200, .060, -.410), (-.6, -.8, .05), (-.1, .3, -1), (1, .1, -.1)), rh="gun"), .150)
    b = grab(pose(hips=(-.020, -.010, .814), rot=(4, -5, -3), spine=(9, -8, -5), head=(16, -8, 3), shrug=(0, 4), L=((-.190, .070, -.410), (-.6, -.8, .05), (-.1, .3, -1), (1, .1, -.1)), rh="gun"))
    c = play([(0, aim_pose()), (6, e), (11, d), (15, b, "!"), (21, IDLE)], n)
    grip(c, "Right", [(0, "gun"), (15, "gun"), (18, "open"), (21, "half")])
    c = stand(c, *FEET_GUN)
    return Out(c, seconds=.7, gun=holding(-1, 0, 14.5, 15.5, twirl=(1, 9)), events=[(15, "gun back in the holster", None)])


# ================================================================ 3: the rope
def turning(n):
    """One turn, counter-clockwise seen from above, starting in front of him."""
    a = 2 * np.pi * np.arange(n + 1) / n
    return a, -np.sin(a), np.cos(a)


@clip
def c_lasso_spin():
    n = 30
    a, x, y = turning(n)
    ps = []
    for i in range(n + 1):
        p = pose(hips=(-.026 - .012 * x[i], -.004 - .012 * y[i], .822 + .004 * np.sin(2 * a[i])), rot=(0 + 2.0 * y[i], 3 * x[i], -3 + 1.6 * x[i]), spine=(-2 + 2.6 * y[i], 5 + 5 * x[i], -5 + 2.2 * x[i]), head=(11 - 2 * y[i], -4 - 4 * x[i], -5 - 2 * x[i]),
                 L=BELT_L, lh="statue", rh="rope", shrug=(0, 10), jaw=5 + 3 * y[i])
        s = p.at("RightUpperArm")
        w = s + V(.206 + .056 * x[i], .066 + .060 * y[i], .352 + .012 * np.sin(a[i] + .8))
        p.arm("Right", w, (.9, -.55, -.35), (.10 + .42 * np.sin(-a[i] + .5), .10 + .42 * np.cos(a[i] - .5), 1), (-.35, .9, .1), "rope", "world")
        ps.append(p.c)
    c = Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps]))
    c = loopfix(stand(stick(c, **ON_BELT), FOOT_L, FOOT_R))
    o = Out(c, loop=True)
    h = o.w.point("hand_r", REST_P3[BONES.index("hand_r")] + REST_R3[BONES.index("hand_r")] @ V(0, .13, .05))
    o.info["rope"] = dict(hand="hand_r", centre=godot(h[:-1].mean(0)), radius=round(float(np.hypot(*(h[:-1] - h[:-1].mean(0))[:, :2].T).mean()), 3), seconds_per_turn=1.0, direction="counter-clockwise seen from above, the hand is in front of him at 0.0 s and at his left at 0.25 s")
    return o


@clip
def c_lasso_low():
    n = 30
    a, x, y = turning(n)
    ps = []
    for i in range(n + 1):
        p = pose(hips=(-.045 - .014 * x[i], -.070 - .014 * y[i], .742 + .006 * np.sin(2 * a[i])), rot=(27 + 2.5 * y[i], 4 + 5 * x[i], -2 + 2.0 * x[i]), spine=(30 + 4.0 * y[i], 6 + 8 * x[i], -2 + 3.0 * x[i]), head=(-30 - 3 * y[i], -6 - 7 * x[i], 2), rh="rope", lh="open", jaw=8)
        p.arm("Right", (.285 + .118 * x[i], .420 + .105 * y[i], .560 + .020 * np.cos(a[i] + 2.6)), (.95, -.5, .35), (.10 + .55 * np.sin(-a[i] + .55), .25 + .55 * np.cos(a[i] - .55), -1), (-1, .2, -.1), "rope", "world")
        p.arm("Left", (-.262, .200, .610), (-1, -.55, .5), (.16, .55, -.82), (.62, -.45, -.62), "open", "world")
        ps.append(p.c)
    c = Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps]))
    c = loopfix(stand(c, (-.175, .150, 0, 0, 12), (.185, .080, 0, 0, -14)))
    o = Out(c, loop=True)
    h = o.w.point("hand_r", REST_P3[BONES.index("hand_r")] + REST_R3[BONES.index("hand_r")] @ V(0, .13, .05))
    o.info["rope"] = dict(hand="hand_r", centre=godot(h[:-1].mean(0)), radius=round(float(np.hypot(*(h[:-1] - h[:-1].mean(0))[:, :2].T).mean()), 3), seconds_per_turn=1.0, direction="counter-clockwise seen from above, the hand is in front of him at 0.0 s and at his left at 0.25 s")
    return o


# ================================================================ 4: fists, boots, tobacco
@clip
def c_ground_punch():
    n = 46
    a = pose(hips=(.045, -.040, .800), rot=(-2, -10, 3), spine=(-4, -14, 4), head=(14, 14, 0), shrug=(0, 8), R=((.355, -.050, -.020), (.3, -1, -.6), 8, (-.7, .7, .0)), L=((-.24, .26, -.24), (-.8, -.6, -.3), (-.2, .9, -.3), (.6, .1, -.8)), rh="fist", lh="claw")
    b = pose(hips=(.040, -.055, .806), rot=(-8, -14, 3), spine=(-15, -18, 5), head=(20, 18, 0), shrug=(0, 14), R=((.150, -.110, .335), (.9, -.7, -.1), (-.10, -.55, .8), (-.5, .7, .3)), L=((-.26, .36, -.06), (-.8, -.5, -.4), (-.1, 1, .1), (.3, 0, -1)), rh="fist", lh="claw")
    b2 = pose(hips=(.036, -.060, .802), rot=(-9, -15, 3), spine=(-18, -19, 5), head=(23, 19, 0), shrug=(0, 16), R=((.140, -.125, .325), (.9, -.7, -.1), (-.12, -.65, .75), (-.5, .7, .3)), L=((-.26, .37, -.04), (-.8, -.5, -.4), (-.1, 1, .1), (.3, 0, -1)), rh="fist", lh="claw")

    def low(z, dy, bend):
        p = pose(hips=(.010, .075 + dy, z), rot=(48, 6, 2), spine=(bend, 14, 4), head=(-34, -10, 0), shrug=(0, 0), L=((-.30, .02, -.20), (-.9, -.6, .4), (-.6, .2, -.8), (.7, .3, -.7)), rh="fist", lh="claw")
        p.arm("Right", (.070, .640 + dy, .230), (.9, -.7, .4), (-.03, .12, -1), (-.25, -1, -.1), "fist", "world")
        return EP(hands_up(p.c, SHELL, exact=dict(Right=1.0)))
    d, d2 = low(.455, 0, 38), low(.440, .004, 41)
    keys = [(0, IDLE), (7, a), (13, b), (17, b2), (24, d, "!"), (27, d2), (31, d2), (45, IDLE)]
    L = [F0(FOOT_L, 0), F0(FOOT_L, 15), (20, -.158, .235, .070, 8, 9), (24, -.160, .335, 0, 0, 9, "!"), (32, -.160, .335, 0, 0, 9), (38, -.158, .210, .045, 8, 9), (43, *FOOT_L, "!"), (45, *FOOT_L)]
    R = [F0(FOOT_R, 0), F0(FOOT_R, 14), (19, .165, .010, .020, 26, -9), (24, .165, -.120, 0, 60, -7, "!"), (31, .165, -.120, 0, 60, -7), (38, .162, .030, .012, 22, -9), (44, *FOOT_R), (45, *FOOT_R)]
    c = play(planted(keys, L, R, 45), n)
    look(c, [(0, *HEAD0), (7, 14, 12, 0), (17, 24, 18, 0), (24, -30, -8, 0, "!"), (31, -36, -6, 0), (45, *HEAD0)])
    bite(c, [(0, 0), (13, 10), (22, 26), (24, 6, "!"), (31, 12), (45, 0)])
    thud(c, 24, 1.3)
    c = stand(c, L, R)
    f = np.arange(n)
    c = hands_up(c, SHELL, exact=dict(Right=1.0 * ((f >= 24) & (f <= 31))))
    return Out(c, events=[(24, "right fist hits the ground", ("hand_r", "fingers_r"))])


@clip
def c_sweep_kick():
    n = 40
    a = pose(hips=(-.060, -.030, .770), rot=(4, -14, -5), spine=(10, -12, -6), head=(12, 14, 4), R=((.30, -.06, -.33), (.5, -.9, .1), (.4, .1, -1), (-1, .1, -.3)), L=((-.26, .24, -.28), (-.7, -.7, .1), (-.2, .8, -.6), (.8, 0, -.6)))
    b = pose(hips=(-.085, -.055, .690), rot=(-2, -24, -12), spine=(8, -14, -10), head=(14, 24, 8), shrug=(4, 6), R=((.37, .10, -.14), (.5, -.9, -.2), (.8, .5, -.3), (-.2, .3, -1)), L=((-.38, .16, -.10), (-.6, -.8, -.2), (-.8, .6, -.2), (.2, .2, -1)))
    d = pose(hips=(-.080, -.085, .672), rot=(-12, 4, -9), spine=(6, 8, -6), head=(18, -4, 4), shrug=(6, 6), R=((.39, -.06, .02), (.5, -.8, -.4), (.9, .0, .2), (0, .3, -1)), L=((-.40, -.04, -.04), (-.5, -.9, -.3), (-.9, .1, .1), (0, .3, -1)))
    e = pose(hips=(-.070, -.070, .700), rot=(-8, 26, -5), spine=(6, 18, -2), head=(16, -26, 0), shrug=(6, 6), R=((.33, .22, -.10), (.7, -.7, -.3), (.6, .8, -.1), (-.2, .2, -1)), L=((-.36, -.18, -.16), (-.4, -.9, -.1), (-.8, -.3, -.4), (.4, 0, -1)))
    g = pose(hips=(-.050, -.030, .765), rot=(2, 14, -3), spine=(10, 8, 0), head=(12, -10, 0), R=((.25, .16, -.32), (.6, -.8, .1), (.2, .6, -1), (-1, .1, -.1)), L=((-.24, -.02, -.40), (-.6, -.8, .05), (-.2, .1, -1), (1, .1, 0)))
    c = play([(0, IDLE), (7, a), (14, b), (20, d), (26, e), (32, g), (39, IDLE)], n)
    look(c, [(0, *HEAD0), (8, 16, -8, 2), (14, 22, 0, 6), (20, 24, 0, 4), (26, 18, -8, 0), (39, *HEAD0)])
    bite(c, [(0, 0), (12, 8), (18, 22), (28, 10), (39, 0)])
    # the boot on its arc: heel on the floor, toes up, leg nearly straight
    R = [F0(FOOT_R, 0), F0(FOOT_R, 3), (8, .280, .020, .060, 6, -34), (13, .545, .140, .022, -8, -72), (15.5, .505, .345, .012, -12, -54), (18, .335, .520, .010, -14, -31), (20, .120, .590, .010, -14, -9), (22, -.105, .570, .010, -14, 12), (24, -.285, .470, .016, -12, 32), (26, -.375, .375, .040, -8, 44),
         (30, -.170, .330, .090, 4, 20), (34, .080, .215, .060, 6, -4), (38, *FOOT_R, "!"), (39, *FOOT_R)]
    c = stand(c, FOOT_L, R)
    o = Out(c, events=[(13, "boot starts its sweep on his right", "foot_r"), (20, "boot passes in front", "foot_r", "main"), (26, "boot ends on his left", "foot_r")])
    return o


# where thumb and index finger meet, in the axes of the right hand
def _pinch():
    p = EP().fist("Right", "pinch")
    Q, P = p.c.world(SK)
    Rh, Ph = mat_from_q(Q[0, I["RightHand"]]), P[0, I["RightHand"]]
    t = lambda n, d: Rh.T @ (P[0, I[n]] + mat_from_q(Q[0, I[n]])[:, 1] * d - Ph)
    return .5 * (t("RightIndexDistal", .016) + t("RightThumbDistal", .018)) + V(0, .004, .0)


PINCH = _pinch()
_c0, _cd, _cl, _ = MARK["cig"]
CIG_GRIP = _c0 + _cd * _cl * .58


@clip
def c_flick():
    n = 37
    L = REST_L
    a = pose(hips=(.006, -.012, .824), rot=(1, 4, 0), spine=(4, 8, 2), head=(9, -4, 4), shrug=(0, 6), L=L, rh="pinch")

    def at_mouth(p, back=0.0):
        """Thumb and finger on the cigarette."""
        Q, P = p.c.world(SK)
        Rk, Pk = mat_from_q(Q[0, I["Head"]]), P[0, I["Head"]]
        i = NAMES.index("head")
        g = Pk + Rk @ REST_R3[i].T @ (CIG_GRIP - REST_P3[i])
        d = Rk @ REST_R3[i].T @ _cd
        R = mat_from_q(moves_hand((-.80, -.18, .42), (-.25, -.90, -.35)))
        W = g + d * back - R @ PINCH
        p.hand("Right", W, (.85, -.35, -.9), rel="world", rot=q_from_mat(R))
        return p
    at_mouth(a)
    b = at_mouth(pose(hips=(.004, -.018, .824), rot=(0, 3, 0), spine=(2, 6, 2), head=(2, -4, 5), shrug=(0, 6), L=L, rh="pinch"), .11)
    d = pose(hips=(.012, -.026, .822), rot=(-1, -5, 1), spine=(0, -8, 2), head=(6, 6, 2), shrug=(0, 7), L=L, rh="pinch")
    d.arm("Right", (.135, .150, .060), (.8, -.6, -.8), (-.10, .25, 1), (-.45, .85, .1), "pinch")
    e = pose(hips=(.000, .004, .820), rot=(4, 6, 0), spine=(9, 10, 0), head=(12, -8, 0), shrug=(0, 4), L=L, rh="flicked")
    e.arm("Right", (.070, .400, .020), (.8, -.5, -.8), (-.05, 1, .10), (-.35, .2, -1), "flicked")
    g = pose(hips=(.000, .006, .820), rot=(4, 6, 0), spine=(9, 9, 0), head=(14, -8, 0), shrug=(0, 3), L=L, rh="flicked")
    g.arm("Right", (.085, .400, -.060), (.8, -.5, -.8), (-.02, 1, -.35), (-.35, -.1, -1), "flicked")
    c = play([(0, IDLE), (8, a), (11, a), (15, b), (20, d), (25, e, "!"), (28, g), (36, IDLE)], n)
    look(c, [(0, *HEAD0), (8, 9, -4, 4), (15, 2, -4, 5), (20, 8, 4, 2), (25, 14, -6, 0), (30, 16, -6, 0), (36, *HEAD0)])
    grip(c, "Right", [(0, "half"), (7, "open"), (10, "pinch"), (23, "pinch"), (25, "flicked", "!"), (30, "flicked"), (36, "half")])
    c = stand(c, FOOT_L, FOOT_R)

    def cig(w, i):
        f = np.arange(n, dtype=float)
        Rh, Ph = w.bone("hand_r")
        # fixed to the hand as it was when he closed his fingers
        k = 10
        rr, rp = Rh[k].T @ w.R[k, i], Rh[k].T @ (w.P[k, i] - Ph[k])
        R1, P1 = Rh @ rr, Ph + Rh @ rp
        mix(i, w, R1, P1, smoothstep(9, 11, f))
        go = f > 25
        t = (f[go] - 25) / 30
        v = V(-.10, 3.0, .55)
        w.P[go, i] = P1[25] + v * t[:, None] + V(0, 0, -.52) * t[:, None] ** 2
        w.R[go, i] = mat_from_q(q_exp(V(1, .3, 0)[None] * (-14 * t)[:, None])) @ R1[25]
    o = Out(c, cig=cig, events=[(10, "takes the cigarette", None), (25, "cigarette leaves the fingers", None)])
    for k in (0, 1):
        o.events[k] = (o.events[k][0], o.events[k][1], tuple(o.w.P[o.events[k][0], CI]))
    o.info["note"] = "after the release the bone cig flies on in an arc; hide the mesh cigarette at the impact time if a projectile takes over, and keep it hidden: in every other clip it is back in his mouth"
    return o


@clip
def c_throw():
    n = 43
    a = pose(hips=(.045, -.035, .796), rot=(3, -14, 3), spine=(6, -16, 4), head=(8, 22, 0), R=((.28, -.16, -.36), (.5, -1, .1), (.3, -.2, -1), (-1, .2, 0)), L=((-.18, .34, -.12), (-.8, -.6, -.4), (-.1, 1, -.1), (.4, 0, -1)), rh="claw", lh="open")
    b = pose(hips=(.055, -.060, .800), rot=(-7, -20, 5), spine=(-12, -20, 6), head=(6, 30, -4), shrug=(4, 12), R=((.200, -.170, .175), (.8, -.5, -.6), (-.05, -.75, .75), (-.1, .8, .7)), L=((-.17, .44, .04), (-.8, -.5, -.5), (0, 1, .15), (.3, 0, -1)), rh="claw", lh="open")
    d = pose(hips=(.020, .010, .770), rot=(-8, -10, 2), spine=(-17, -16, 4), head=(8, 20, -2), shrug=(4, 14), R=((.185, -.200, .190), (.8, -.3, -.7), (-.05, -.85, .55), (-.1, .6, .9)), L=((-.24, .38, -.04), (-.8, -.5, -.5), (-.1, 1, 0), (.3, 0, -1)), rh="claw", lh="open")
    e = pose(hips=(-.020, .095, .752), rot=(10, 10, -1), spine=(10, 14, -3), head=(2, -14, 0), shrug=(0, 12), R=((.070, .310, .315), (.8, -.4, -.5), (-.02, 1, .25), (-.1, .2, -1)), L=((-.32, .04, -.24), (-.7, -.9, .1), (-.5, .2, -.9), (.8, .2, -.4)), rh="open", lh="claw")
    g = pose(hips=(-.030, .125, .728), rot=(19, 20, -2), spine=(26, 20, -4), head=(-14, -26, 0), shrug=(0, 0), R=((-.150, .330, -.260), (.8, .1, .5), (-.5, .5, -.8), (-.6, -.6, -.4), "shoulder"), L=((-.30, -.16, -.32), (-.5, -1, .2), (-.4, -.3, -1), (1, .1, -.1)), rh="open", lh="claw")
    keys = [(0, IDLE), (8, a), (16, b), (21, d), (25, e, "!"), (29, g), (32, g), (42, IDLE)]
    L = [F0(FOOT_L, 0), F0(FOOT_L, 9), (16, -.150, .200, .110, 6, 6), (22, -.155, .350, 0, 0, 5, "!"), (33, -.155, .350, 0, 0, 5), (37, -.155, .215, .040, 8, 8), (41, *FOOT_L, "!"), (42, *FOOT_L)]
    R = [F0(FOOT_R, 0), F0(FOOT_R, 21), (25, .160, .125, 0, 16, -10), (30, .160, .135, 0, 34, -10), (34, .160, .132, 0, 26, -10), (41, *FOOT_R), (42, *FOOT_R)]
    c = play(planted(keys, L, R, 42), n)
    look(c, [(0, *HEAD0), (8, 8, 20, 0), (16, 6, 28, -4), (21, 8, 18, -2), (25, 0, -12, 0, "!"), (30, -12, -24, 0), (42, *HEAD0)])
    bite(c, [(0, 0), (16, 6), (23, 24), (27, 10), (42, 0)])
    grip(c, "Right", [(0, "half"), (8, "claw"), (23, "claw"), (25, "open", "!"), (32, "open"), (42, "half")])
    thud(c, 22, .6)
    c = stand(c, L, R)
    o = Out(c, events=[(22, "left boot steps forward", "foot_l"), (25, "leaves the right hand", None)])
    p = o.w.point("hand_r", REST_P3[BONES.index("hand_r")] + REST_R3[BONES.index("hand_r")] @ V(0, .12, .07))[25]
    o.events[1] = (25, "leaves the right hand", tuple(p))
    return o


# ================================================================ 5: without legs
STUMPS = ["thigh_l", "thigh_r"]
LEGS = [s + b for s in ("Left", "Right") for b in ("UpperLeg", "LowerLeg", "Foot")]
HEEL = -14.0        # the heel of a resting hand is a little off the floor, that spares his wrists
KNUCKLE = .112      # wrist to knuckles


def on_knees(c, K, back=(0, -1, .10), down=-128.0):
    """Legs whose knees (or stumps) are at K = {side: (f, 3)}; what is left of the shins trails behind."""
    c = c.copy()
    n = len(c)
    for s, k in K.items():
        _, P = c.world(SK)
        h = P[:, I[s + "UpperLeg"]]
        k = np.broadcast_to(np.asarray(k, float), (n, 3))
        k = h + norm(k - h) * .35
        d = np.broadcast_to(norm(np.asarray(back, float)), (n, 3))
        a = k + d * .355
        q = np.broadcast_to(q_mul(q_exp(np.radians(V(down, 0, 0))), CQ[I[s + "Foot"]]), (n, 4))
        c.q = ik_limb(SK, c.q, c.p, s + "Leg", a, k - .5 * (h + a), q)
    return c


def rest_on_stumps(c, kl, kr, w=1.0):
    """The stumps stay where they are and carry him: his height follows from the angle of the thighs."""
    for _ in range(3):
        c = settle(on_knees(c, {"Left": kl, "Right": kr}), SHELL, STUMPS, w)
    return on_knees(c, {"Left": kl, "Right": kr})


def wrists(W, tilt=HEEL, lift=0.0, n=1):
    """Where the wrists of hands on the floor are, about."""
    out = {}
    for s in W:
        t = np.radians(np.broadcast_to(np.asarray(tilt[s] if isinstance(tilt, dict) else tilt, float), (n,)))
        p = np.broadcast_to(np.asarray(W[s], float), (n, 3)).copy()
        p[:, 1] += KNUCKLE * (1 - np.cos(t))
        p[:, 2] = PALM + KNUCKLE * np.sin(-t) + (lift[s] if isinstance(lift, dict) else lift)
        out[s] = p
    return out


def carried(c, kl, kr, W, on=None, tilt=HEEL, lift=0.0, sm=0.0, wrap=False, w=1.0):
    """On his stumps and low enough for the arms that hold him up."""
    on = {s: 1.0 for s in W} if on is None else on
    for _ in range(3):
        c = lean_in(rest_on_stumps(c, kl, kr, w), wrists(W, tilt, lift, len(c)), on, sm=sm, wrap=wrap)
    return rest_on_stumps(c, kl, kr, w)


def palm_rot(s, tilt=0.0, yaw=None):
    """World rotation of a hand lying on the floor; tilt < 0: heel up, fingers down."""
    a = np.radians((12 if s == "Left" else -12) if yaw is None else yaw)
    y = V(-np.sin(a), np.cos(a), 0)
    q = q_from_mat(np.stack([np.cross(y, V(0, 0, -1)), y, V(0, 0, -1)], -1))
    t = np.radians(np.atleast_1d(np.asarray(tilt, float)))
    return q_mul(q_exp(V(np.cos(a), np.sin(a), 0)[None] * t[:, None]), np.broadcast_to(q, (len(t), 4)))


def palms(c, W, w=None, tilt=HEEL, lift=0.0, yaw=None):
    """Hands on the floor. W = {side: (f, 3) wrist of a hand lying flat}, w = {side: weight}, tilt = degrees or {side: (f,)}.
    The height comes from the outline of the hand; it turns over its knuckles, which stay in place."""
    n = len(c)
    ex = {}
    for s in W:
        t = np.broadcast_to(np.asarray(tilt[s] if isinstance(tilt, dict) else tilt, float), (n,))
        k = np.broadcast_to(1.0 if w is None else np.asarray(w[s], float), (n,))
        c = reach(c, s, wrists({s: W[s]}, tilt, lift, n)[s], palm_rot(s, t, yaw), k, V(-.85 if s == "Left" else .85, -.55, .55))
        ex[s] = (k > .999) * 1.0
    return hands_up(c, SHELL, exact=ex, lift=lift)


def lying(c, s, w=None, tilt=HEEL):
    """Fingers of a hand on the floor."""
    q = fingers("flat", s)
    f = press(Clip(np.repeat(c.q[:1], len(c), 0), c.p), s, 0)
    for b, v in q.items():
        f.q[:, I[b]] = v
    press(f, s, tilt)
    k = np.ones(len(c)) if w is None else np.asarray(w, float)
    for b in q:
        c.q[:, I[b]] = q_slerp(c.q[:, I[b]], f.q[:, I[b]], k)
    return c


CR_HIPS, CR_ROT, CR_SPINE = (0, -.085, .425), (78, 0, 0), (5, 0, 0)
CR_HEAD = (-62, 0, 0)
PALM = .055         # wrist above the floor when the hand lies flat, about
HAND_L, HAND_R = V(-.290, .465, 0), V(.300, .405, 0)
KNEE_L, KNEE_R = V(-.112, -.325, .11), V(.116, -.265, .11)


def crawling(hips=CR_HIPS, rot=CR_ROT, spine=CR_SPINE, head=CR_HEAD, jaw=6, L=HAND_L, R=HAND_R, kl=KNEE_L, kr=KNEE_R, lh="flat", rh="flat", shrug=(0, 0), free=()):
    W = {s: h for s, h in (("Left", L), ("Right", R)) if s not in free}
    c = carried(pose(hips=hips, rot=rot, spine=spine, head=head, jaw=jaw, lh=lh, rh=rh, shrug=shrug).c, kl, kr, W)
    for s in W:
        lying(c, s)
    return EP(palms(c, W))


BASE4 = crawling()


@clip
def c_kneel_fall():
    n = 61
    up_l, up_r = V(-.105, -.075, .10), V(.108, -.045, .10)  # upright on the stumps
    kneel = lambda **k: EP(rest_on_stumps(pose(**k).c, up_l, up_r))
    a = pose(hips=(-.020, -.020, .770), rot=(4, 3, -7), spine=(6, 4, -6), shrug=(6, 6), R=((.38, .10, -.16), (.5, -.8, -.2), (.8, .5, -.2), (-.1, .2, -1)), L=((-.36, .14, -.22), (-.5, -.8, -.1), (-.7, .6, -.4), (.2, .2, -1)))
    b = pose(hips=(.006, -.030, .640), rot=(-3, 2, 4), spine=(-4, 0, 6), shrug=(10, 10), R=((.37, .06, .14), (.5, -.8, -.5), (.6, .4, .7), (.1, .5, -1)), L=((-.38, .08, .08), (-.5, -.8, -.5), (-.7, .4, .6), (0, .5, -1)))
    k = kneel(hips=(.000, -.040, .47), rot=(8, 0, -2), spine=(16, 0, -3), head=(22, 0, 0), R=((.33, .14, -.24), (.6, -.8, .0), (.4, .6, -.8), (-.6, .2, -.8)), L=((-.33, .15, -.24), (-.6, -.8, .0), (-.4, .6, -.8), (.6, .2, -.8)))
    k2 = kneel(hips=(.004, -.065, .47), rot=(-3, 2, 3), spine=(-8, 2, 4), head=(-12, 0, 0), R=((.37, .16, -.04), (.6, -.8, -.3), (.6, .8, .1), (.0, .3, -1)), L=((-.36, .20, -.08), (-.6, -.8, -.3), (-.5, .9, .1), (.0, .3, -1)))
    m = kneel(hips=(.0, -.070, .47), rot=(40, 0, 0), spine=(8, 0, 0), head=(-26, 0, 0), R=((.14, .38, -.12), (.9, -.5, .2), (.1, 1, .1), (0, .1, -1)), L=((-.12, .40, -.10), (-.9, -.5, .2), (-.1, 1, .1), (0, .1, -1)))
    e = crawling(hips=(0, -.078, .41), rot=(80, 0, 0), spine=(14, 0, 0), head=(-20, 0, 0), jaw=14)
    g = crawling(hips=(0, -.080, .40), rot=(84, 0, 0), spine=(10, 0, 2), head=(-6, 6, 0), jaw=4)
    c = play([(0, IDLE), (6, a), (14, b), (20, k, "!"), (26, k2), (33, m), (37, e, "!"), (42, g), (47, g), (60, BASE4)], n)
    look(c, [(0, *HEAD0), (7, 24, -8, 8), (14, -14, 6, -8), (20, 26, 0, 4, "!"), (27, -14, 0, 0), (34, -30, 0, 0), (37, -14, 0, 0, "!"), (43, 8, 10, 4), (48, 2, 6, 2), (60, *CR_HEAD)])
    bite(c, [(0, 0), (8, 26), (20, 8, "!"), (28, 22), (37, 6, "!"), (46, 16), (60, 6)])
    f = np.arange(n)
    thud(c, 20, 1.3, z=0)
    thud(c, 37, 1.0, z=0, Spine=(3, 0, 0), Chest=(3, 0, 0), Head=(4, 0, 0), Jaw=(4, 0, 0))
    # the stumps slide back while he drops onto his hands
    s = smoothstep(30, 44, f)[:, None]
    on = smoothstep(35, 37, f)
    q = carried(c, up_l + (KNEE_L - up_l) * s, up_r + (KNEE_R - up_r) * s, {"Left": HAND_L, "Right": HAND_R}, {"Left": on, "Right": on}, w=1.0 * (f >= 20))
    u = 1.0 * (f >= 20)
    c = c.blend(q, u, LEGS + ["Hips"])
    c.p = np.where(f[:, None] >= 20, q.p, c.p)
    grip(c, "Left", [(0, "half"), (8, "open"), (33, "open"), (37, "flat", "!"), (60, "flat")])
    grip(c, "Right", [(0, "half"), (8, "open"), (33, "open"), (37, "flat", "!"), (60, "flat")])
    tl = smoothstep(33, 37, f)
    for side in SG:
        press(c, side, HEEL, tl)
    w = smoothstep(33, 37, f)
    c = palms(c, {"Left": HAND_L, "Right": HAND_R}, {"Left": w, "Right": w}, {"Left": HEEL * tl, "Right": HEEL * tl})
    return Out(c, events=[(20, "stumps hit the ground", ("thigh_l", "thigh_r")), (37, "hands hit the ground", ("hand_l", "hand_r"), "main")])


@clip
def c_crawl():
    n = 48
    t = np.arange(n + 1) / n
    a = 2 * np.pi * t
    STANCE = .62

    def hand(ph):
        """Track of a hand: y of the wrist, height of its lowest point, tilt, how much the fingers lie on the floor, how far they are curled."""
        u = (t - ph) % 1.0
        half, m = CRAWL * STANCE / 2, CRAWL * (1 - STANCE)
        v = np.clip((u - STANCE) / (1 - STANCE), 0, 1)
        h = (2 * v ** 3 - 3 * v ** 2 + 1) * -half + (v ** 3 - 2 * v ** 2 + v) * -m + (-2 * v ** 3 + 3 * v ** 2) * half + (v ** 3 - v ** 2) * -m
        cv = lambda *k: PchipInterpolator(*zip(*k))(u)
        return dict(on=cv((0, 1), (STANCE, 1), (.72, 0), (.90, 0), (.99, 1), (1.0, 1)), y=np.where(u < STANCE, half - CRAWL * u, h), up=np.where(u < STANCE, 0, .050 * np.sin(np.pi * v ** .8) ** 1.3),
                    tilt=cv((0, -8), (.05, HEEL), (.30, HEEL - 2), (STANCE, -40), (.71, -50), (.86, -22), (.95, 2), (1.0, -8)),
                    lie=cv((0, 1), (STANCE, 1), (.70, .2), (.90, .3), (.97, 1), (1.0, 1)), claw=cv((0, 0), (STANCE, 0), (.72, .75), (.86, .6), (.97, 0), (1.0, 0)))
    H_ = {"Left": hand(0), "Right": hand(.5)}
    # the stumps are dragged along and only push a little: left with the right hand
    drag = lambda ph: np.cos(a - 2 * np.pi * ph)
    dl, dr = drag(.56), drag(.06)
    ps = []
    for i in range(n + 1):
        s = np.cos(a[i] - 2 * np.pi * .30)  # weight on the left hand
        ps.append(pose(hips=(-.018 * s, -.085 + .012 * np.cos(2 * a[i]), .42), rot=(79 + 1.5 * np.cos(2 * a[i]), 5 * np.sin(a[i] + .3), -5 * s), spine=(5 + 2 * np.cos(2 * a[i] + .6), 7 * np.cos(a[i]), -7 * s), head=(-60 + 3 * np.cos(2 * a[i] - .8), -7 * np.cos(a[i] - .5), 6 * s), jaw=8 + 5 * np.cos(2 * a[i] - .5), lh="flat", rh="flat").c)
    c = Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps]))
    f = np.arange(n + 1)
    ring = np.zeros(n + 1)
    for k in (0, n // 2):
        for wrap in (0, n):
            g = f - k - 1 + wrap
            e = np.where(g > 0, np.exp(-np.maximum(g, 0) / 4.5) * np.sin(2 * np.pi * g / 7), 0)
            for b, v in dict(Spine=(1.8, 0, 0), Chest=(1.8, 0, 0), Head=(3.0, 0, 0), Jaw=(2.5, 0, 0)).items():
                c.rot(b, np.array(v, float)[None] * e[:, None])
    mk = lambda K, d: np.stack([np.full(n + 1, K[0]), -.295 + .095 * d, np.full(n + 1, K[2])], -1)
    yh = .5 * (HAND_L[1] + HAND_R[1]) - .005
    W = {s: np.stack([np.full(n + 1, W[0]), yh + H_[s]["y"], 0 * t], -1) for s, W in (("Left", HAND_L), ("Right", HAND_R))}
    ti, li = {s: h["tilt"] for s, h in H_.items()}, {s: h["up"] for s, h in H_.items()}
    c = carried(c, mk(KNEE_L, dl), mk(KNEE_R, dr), W, {s: h["on"] for s, h in H_.items()}, ti, li, 2.0, True)
    for s, h in H_.items():
        for b, q in fingers("claw", s).items():
            c.q[:, I[b]] = q_slerp(c.q[:, I[b]], np.broadcast_to(q, (n + 1, 4)), h["claw"])
        press(c, s, h["tilt"], h["lie"])
    c = palms(c, W, tilt=ti, lift=li)
    return Out(loopfix(c), loop=True, events=[(1, "left hand lands", ("hand_l",)), (n // 2 + 1, "right hand lands", ("hand_r",))], metres_per_cycle=CRAWL)


def crawl_slam(right=True):
    n = 40
    m = 1 if right else -1
    me, other = ("Right", "Left") if right else ("Left", "Right")
    mine, his = (HAND_R, HAND_L) if right else (HAND_L, HAND_R)
    fr = (me,)

    def up(p, pos, pole, fing, palm, h):
        p.arm(me, pos, pole, fing, palm, h, "world")
        return p
    a = up(crawling(hips=(-.030 * m, -.110, .43), rot=(72, 4 * m, -9 * m), spine=(0, 10 * -m, -12 * m), head=(-44, -4 * m, 4 * m), free=fr), (.310 * m, .430, .420), (.9 * m, -.6, .2), (.05 * m, .8, -.6), (0, -.6, -.8), "claw")
    b = up(crawling(hips=(-.040 * m, -.130, .43), rot=(66, 8 * -m, -15 * m), spine=(-10, 14 * -m, -17 * m), head=(-36, 4 * m, 6 * m), jaw=22, free=fr), (.330 * m, .370, .900), (.9 * m, -.7, -.2), (.0, .25, 1), (0, 1, -.2), "flat")
    b2 = up(crawling(hips=(-.040 * m, -.138, .43), rot=(65, 8 * -m, -16 * m), spine=(-13, 15 * -m, -18 * m), head=(-34, 5 * m, 6 * m), jaw=24, free=fr), (.325 * m, .345, .910), (.9 * m, -.7, -.2), (.0, .05, 1), (0, 1, .0), "flat")
    hit = V(.130 * m, .735, PALM)
    d = up(crawling(hips=(.010 * m, -.030, .40), rot=(86, 6 * m, 5 * m), spine=(15, 12 * m, 7 * m), head=(-56, -8 * m, 0), jaw=8, free=fr), hit, (.85 * m, -.5, .6), (-.05 * m, 1, 0), (0, 0, -1), "flat")
    d2 = up(crawling(hips=(.012 * m, -.026, .40), rot=(87, 6 * m, 5 * m), spine=(16, 12 * m, 7 * m), head=(-58, -8 * m, 0), jaw=5, free=fr), hit, (.85 * m, -.5, .6), (-.05 * m, 1, 0), (0, 0, -1), "flat")
    c = play([(0, BASE4), (8, a), (14, b), (18, b2), (23, d, "!"), (26, d2), (29, d2), (39, BASE4)], n)
    look(c, [(0, *CR_HEAD), (9, -58, -4 * m, 4 * m), (16, -46, -8 * m, 6 * m), (23, -66, -8 * m, 0, "!"), (29, -68, -8 * m, 0), (39, *CR_HEAD)])
    bite(c, [(0, 6), (14, 22), (20, 26), (23, 4, "!"), (30, 14), (39, 6)])
    f = np.arange(n)
    thud(c, 23, 1.0, z=0, Spine=(2.5, 0, 0), Chest=(2.5, 0, 0), Head=(4, 0, 0), Jaw=(3, 0, 0))
    e = np.maximum(smoothstep(3, 0, f), smoothstep(36, 39, f))
    c = carried(c, KNEE_L, KNEE_R, {other: his, me: mine}, {other: 1.0, me: e})
    lying(c, other)
    c = palms(c, {other: his})
    # the blow lies flat, then the hand is dragged back under him
    on = 1.0 * (f >= 23) * smoothstep(33, 29, f)
    c = reach(c, me, np.broadcast_to(hit, (n, 3)), np.broadcast_to(palm_rot(me, 0, 2 * m), (n, 4)), on, V(.85 * m, -.5, .6))
    lying(c, me, e)
    c = palms(c, {me: mine}, {me: e})
    c = hands_up(c, SHELL, exact={me: 1.0 * (on > .999)})
    return Out(c, events=[(23, "%s hand slams down" % ("right" if right else "left"), tuple(hit * [1, 1, 0] + V(0, .09, 0)))])


@clip
def c_crawl_slam_l():
    return crawl_slam(False)


@clip
def c_crawl_slam_r():
    return crawl_slam(True)


@clip
def c_crawl_death():
    n = 91
    lp = V(-.330, .470, PALM)

    def flat(z=.150, pitch=88, bend=0.0, nod=-36, turn=34, tilt=0, lift=0.0, roll=0):
        p = pose(hips=(0, -.030, z), rot=(pitch, 2, roll), spine=(bend, 0, 0), head=(nod, turn, tilt))
        p.set(LeftUpperLeg=(0, 0, 7), RightUpperLeg=(2, 0, -9), LeftLowerLeg=(-6, 0, 0), RightLowerLeg=(-4, 0, 0), LeftFoot=(-54, 0, 10), RightFoot=(-50, 0, -14))
        s = p.at("RightUpperArm")
        p.arm("Left", lp + V(-.02, .03, lift * .4), (-1, -.25, .30), (-.25, 1, 0), (0, 0, -1), "open", "world")
        p.arm("Right", V(s[0] + .150, s[1] + .330, PALM + lift), (1, -.2, .3), (.15, 1, 0), (0, 0, -1), "open", "world")
        return p
    a = crawling(hips=(.010, -.115, .43), rot=(64, 6, 4), spine=(-14, 8, 6), head=(-52, 10, -8), jaw=26)
    b = crawling(hips=(-.030, -.070, .40), rot=(82, 4, -9), spine=(14, 6, -10), head=(-18, 10, -12), jaw=10)
    d = crawling(hips=(-.010, -.080, .42), rot=(78, 2, -3), spine=(4, 2, -4), head=(-44, -6, -6), jaw=16)
    e = crawling(hips=(-.004, -.076, .42), rot=(76, 2, 2), spine=(2, 0, 2), head=(-56, -4, 0), jaw=20)
    g = crawling(hips=(.006, -.050, .37), rot=(84, 2, 3), spine=(10, 0, 4), head=(-30, 0, 6), jaw=14)
    h1, h2, h3 = flat(z=.150, pitch=90, nod=-30, turn=4, lift=.03), flat(z=.162, pitch=88, bend=-3, nod=-46, turn=4, lift=.015), flat()
    c = play([(0, BASE4), (5, a, "!"), (15, b, "!"), (20, b), (31, d), (40, e), (46, g), (52, h1, "!"), (56, h2), (60, h3, "!"), (90, h3)], n)
    look(c, [(0, *CR_HEAD), (5, -58, 12, -10, "!"), (15, -14, 12, -14, "!"), (24, -20, 8, -10), (34, -50, -8, -4), (42, -58, -4, 2), (47, -30, 0, 6), (52, -26, 4, 0, "!"), (57, -44, 2, 0), (62, -44, 6, 0), (70, -36, 34, 10, "!"), (90, -36, 34, 10)])
    bite(c, [(0, 6), (5, 28, "!"), (15, 6, "!"), (30, 16), (42, 22), (52, 4, "!"), (62, 10), (76, 5), (90, 5)])
    f = np.arange(n)
    shiver(c, [(0, 0), (18, .2), (26, 1.0), (41, 1.2), (47, .2), (52, 0), (90, 0)], .8, 21, dict(Spine=.6, Chest=.6, Head=1.0))
    thud(c, 5, .5, T=5, tau=4, z=0)
    thud(c, 15, .8, z=0, Spine=(2, 0, 0), Chest=(2, 0, 0), Head=(3, 0, 0))
    # up to 45 he is on his stumps, then they slide away behind him
    u = smoothstep(50, 45, f)
    on = 1.0 * (f <= 44)
    q = carried(c, KNEE_L, KNEE_R, {"Left": HAND_L, "Right": HAND_R}, {"Left": on, "Right": on}, sm=1.0)
    c.p = c.p * (1 - u[:, None]) + q.p * u[:, None]
    c = c.blend(q, u, LEGS + ["Hips"])
    grip(c, "Left", [(0, "flat"), (44, "flat"), (52, "open", "!"), (90, "open")])
    grip(c, "Right", [(0, "flat"), (44, "flat"), (52, "claw", "!"), (72, "claw"), (82, "open"), (90, "open")])
    w = 1.0 * (f <= 46) + smoothstep(51, 46, f) * (f > 46)
    for side in SG:
        press(c, side, HEEL, w)
    c = palms(c, {"Left": HAND_L, "Right": HAND_R}, {"Left": w, "Right": w}, HEEL)
    c = above(c, SHELL, [b for b in NAMES if not b.startswith(("shin", "foot", "forearm", "hand", "thumb", "index", "fingers"))], start=46)
    c = hands_up(c, SHELL, start=46)
    c = above(c, SHELL, ["forearm_l", "forearm_r", "upper_arm_l", "upper_arm_r"], start=46)
    return Out(c, events=[(15, "left arm gives way", ("hand_l",)), (52, "chest hits the ground", ("chest", "spine"), "main"), (70, "head drops to the side", ("head",))])


# ================================================================ export
MESHES = ["shell_body", "plate_hat", "plate_face", "plate_chest", "plate_belly", "plate_back", "plate_shoulder_l", "plate_shoulder_r", "plate_forearm_l", "plate_forearm_r",
          "plate_thigh_l", "plate_thigh_r", "plate_shin_l", "plate_shin_r", "cigarette", "revolver"]
MUZZLE = GUN_P + GUN_R @ V(0, .181, .0135)


def godot(p):
    """Build space -> Godot (x right, y up, -z front)."""
    return [round(float(x) + 0.0, 3) for x in (p[0], p[2], -p[1])]


def sub(d, m):
    """Some faces of an atlas with their shading."""
    k = np.repeat(m, 3)
    return d["F"].keep_faces(m), d["no"][k], d["ta"][k]


def meshes(w, skin):
    out = {}
    g = pickle.load(open(WORK / "earl_low_guts.pkl", "rb"))
    m = g["F"].kind != 3
    A, no, ta = sub(g, m)
    pr = crowd.primitive(A, no, ta, A.W, "guts")
    w.mesh("guts", [pr], skin)
    out["guts"] = dict(tris=len(pr["tri"]))
    d = pickle.load(open(WORK / "earl_low_shell.pkl", "rb"))
    F = d["F"]
    mesh_of = np.array([PIECES[n][0] if n in PIECES else "" for n in d["names"]], object)[F.pid]
    bone_of = np.array([BONES.index(PIECES[n][1]) if n in PIECES else -1 for n in d["names"]])[F.pid]
    for name in MESHES:
        m = (F.kind != 3) & (mesh_of == name)
        assert m.any(), name
        A, no, ta = sub(d, m)
        W = np.zeros((len(A.co), len(BONES)))
        W[A.lv, np.repeat(bone_of[m], 3)] = 1
        assert (W.sum(1) <= 1.0001).all() or name == "shell_body", name
        W /= np.maximum(W.sum(1, keepdims=True), 1)
        pr = crowd.primitive(A, no, ta, W, "shell", double_sided=True)
        w.mesh(name, [pr], skin)
        bones = sorted({BONES[i] for i in bone_of[m]})
        used = A.co[np.unique(A.lv)]
        lo, hi = used.min(0), used.max(0)
        out[name] = dict(tris=len(pr["tri"]))
        if name != "shell_body":
            assert len(bones) == 1, (name, bones)
            out[name].update(bone=bones[0], centre=godot(used.mean(0)), size=[round(float(x), 3) for x in (hi - lo)[[0, 2, 1]]])
        else:
            out[name].update(bones=bones)
    return out


def event(o, e):
    f, what, where = e[:3]
    if where is None:
        return dict(time=round(f / o.fps, 3), what=what)
    if where == "muzzle":
        p = o.w.point("gun", MUZZLE)[f]
    elif isinstance(where, str) and where.startswith("foot"):
        s = STAT_L if where.endswith("l") else STAT_R
        p = o.w.point(where, V(s[0], s[1] - .06, 0))[f] * [1, 1, 0]
        z = o.w.point(where, V(s[0], s[1] - .06, 0))[f][2]
        p[2] = z if z > .03 else 0
    elif isinstance(where, (tuple, list)) and isinstance(where[0], str):
        p = np.mean([SHELL.low(o.w, [b])[1][f] for b in where], 0) * [1, 1, 0]
    else:
        p = np.asarray(where, float)
    return dict(time=round(f / o.fps, 3), what=what, point=godot(p))


def export(names=None):
    names = [n for n in ORDER if n in CLIPS and (not names or n in names)]
    w = glb.Writer("big_earl")
    skin = w.skeleton(BONES, PAR, REST_R3, REST_P3)
    parts = meshes(w, skin)
    clips = {}
    for n in names:
        o = CLIPS[n]()
        R, P = o.w.R, o.w.P
        tr = {b: np.einsum("fji,fj->fi", R[:, PAR[i]], P[:, i] - P[:, PAR[i]]) for b, i in (("gun", G), ("cig", CI))}
        w.animation(n, o.fps, glb.world_to_local(BONES, PAR, R), to_gltf(P[:, 0]), "hips", tr)
        c = dict(length=round(o.seconds, 3), loop=o.loop)
        ev = [event(o, e) for e in o.events]
        if ev:
            main = next((i for i, e in enumerate(o.events) if len(e) > 3), len(ev) - 1)
            c.update(impact=ev[main]["time"], events=ev)
            if "point" in ev[main]:
                c.update(impact_point=ev[main]["point"])
        c.update(o.info)
        clips[n] = c
        print("%-14s %5.2f s %s %s" % (n, o.seconds, "loop" if o.loop else "    ", " | ".join("%.3f %s %s" % (e["time"], e["what"], e.get("point", "")) for e in ev)), flush=True)
    w.save(OUT_CHARS / "big_earl.glb")
    top = SHELL.co[:, 2].max()
    mat = lambda k, kind, two: dict(diff="big_earl_%s_diff.jpg" % k, nor="big_earl_%s_nor.png" % k, arm="big_earl_%s_arm.jpg" % k, alpha="opaque", double_sided=two, kind=kind)
    js = dict(materials=dict(shell=mat("shell", "plastic", True), guts=mat("guts", "skin", False)), height_m=round(float(top), 3), notes=NOTES, clips=clips, meshes=parts,
              points=dict(muzzle=dict(bone="gun", at_rest=godot(MUZZLE)), cigarette_tip=dict(bone="cig", at_rest=godot(CIG_P + MARK["cig"][1] * MARK["cig"][2]))))
    json.dump(js, open(OUT_CHARS / "big_earl.json", "w", encoding="utf-8"), indent=1)
    print("tris: guts %d, shell %d, total %d; height %.3f; %d bones, %d clips" % (parts["guts"]["tris"], sum(v["tris"] for k, v in parts.items() if k != "guts"), sum(v["tris"] for v in parts.values()), top, len(BONES), len(clips)))


NOTES = ("Rest pose = the statue, so the plates close without gaps until he moves. All points are in model metres (1.8 m tall), Godot axes: x to his right, y up, -z in front of him, origin between the boots. "
         "impact / impact_point: the main blow of a clip, events: all of them. Every plate_* mesh hangs on exactly one bone (meshes.<name>.bone); centre and size are those of the rest pose. "
         "Legs gone: hide plate_shin_l/r and scale the bones shin_l and shin_r to about 0.001 (boots and shins of shell_body and guts collapse into the knee, the stumps with bare steel stay on the thighs); no clip has scale tracks. "
         "The bones gun and cig have rotation and translation tracks in every clip. Extra bones beyond the list: thumb_2, index_2, fingers_2 (outer finger joints) and cig (cigarette, child of head).")

if __name__ == "__main__":
    export([a for a in sys.argv[1:] if not a.startswith("--")])
