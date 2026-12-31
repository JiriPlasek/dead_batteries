"""The rat: what its sculpt, geometry, paint and clips have in common. It starts as the 'Street Rat' of Sean Buckley (Poly Haven,
CC0) and is stretched into something that has lived behind this skirting board for years. Pure numpy.
Everything here is in build space: X = its right, Y = front, Z = up, metres at the height of 3.4 m."""
import json

from lib.common import CACHE, np, norm, smoothstep

SRC = CACHE / "dl/ph_room/street_rat"
SCALE = 110.0
SEEN = {}


def street_rat():
    """co, t: welded; P, uv, T: as in the file (P already in build space). Parts: 0 body, 1 and 2 the eyeballs."""
    if SEEN:
        return SEEN
    g = json.load(open(SRC / "street_rat.gltf", encoding="utf8"))
    b = open(SRC / "street_rat.bin", "rb").read()

    def acc(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        t = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
        n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        return np.frombuffer(b, t, a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
    q = g["meshes"][0]["primitives"][0]
    P, uv, T = acc(q["attributes"]["POSITION"]).astype(float), acc(q["attributes"]["TEXCOORD_0"]).astype(float), acc(q["indices"]).reshape(-1, 3).astype(int)
    P = np.stack([-P[:, 0], P[:, 2], P[:, 1]], -1) * SCALE
    u, inv = np.unique(np.round(P * 1e5).astype(np.int64), axis=0, return_inverse=True)
    t = inv.ravel()[T]
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(u),) * 2))
    big = np.argsort(-np.bincount(lab))
    SEEN.update(co=u / 1e5, t=t, piece=np.argsort(big)[lab], P=P, uv=uv, T=T)
    return SEEN


def finer(co, t, times=2):
    """Each triangle becomes four, the new corners bulge the way the normals say: no more flat faces at this size."""
    for _ in range(times):
        fn = np.cross(co[t[:, 1]] - co[t[:, 0]], co[t[:, 2]] - co[t[:, 0]])
        n = np.stack([np.bincount(t.ravel(), np.repeat(fn[:, k], 3), len(co)) for k in range(3)], -1)
        n = norm(n)
        e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
        u, inv = np.unique(e, axis=0, return_inverse=True)
        a, b, na, nb = co[u[:, 0]], co[u[:, 1]], n[u[:, 0]], n[u[:, 1]]
        d = b - a
        m = .5 * (a + b) - (np.sum(d * na, 1, keepdims=True) * na - np.sum(d * nb, 1, keepdims=True) * nb) / 8
        i = inv.ravel().reshape(3, -1).T + len(co)
        co = np.concatenate([co, m])
        t = np.concatenate([np.stack([t[:, 0], i[:, 0], i[:, 2]], -1), np.stack([i[:, 0], t[:, 1], i[:, 1]], -1), np.stack([i[:, 2], i[:, 1], t[:, 2]], -1), i])
    return co, t


def up(x, a, b):
    return smoothstep(a, b, x)


def hump(x, a, b, c, d):
    """0 up to a, 1 from b to c, 0 from d on."""
    return smoothstep(a, b, x) * smoothstep(d, c, x)


def line(x, *pts):
    from scipy.interpolate import PchipInterpolator
    p = np.array(pts, float)
    return PchipInterpolator(p[:, 0], p[:, 1])(np.clip(x, p[0, 0], p[-1, 0]))


SIZE = .94
NECK = np.array([0, 2.05, 2.30])        # the head grows from here


def bend(y, z, y0, z0, deg):
    a = np.radians(deg)
    return y0 + (y - y0) * np.cos(a) - (z - z0) * np.sin(a), z0 + (y - y0) * np.sin(a) + (z - z0) * np.cos(a)


def warp(P):
    """Trunk and head of the street rat -> ours: carried higher, belly drawn in, shoulders up, head low, more of it, and more jaw."""
    x, y, z = np.array(P, float).T
    x = x * line(y, (-4.6, .80), (-3.6, .84), (-2.4, .88), (-1.2, .76), (-.2, .82), (.7, .92), (1.3, .92), (2.1, .88), (3.0, .98), (4.5, 1.0))
    on = up(z, .25, .75)
    dz = .52 * on - hump(y, -5.2, -3.4, 1.6, 2.6) * .30 * up(z, .9, 3.4) - .14 * hump(y, -4.6, -3.0, -2.2, -.9) * up(z, 1.4, 3.6)
    dz = dz + .10 * hump(y, -.5, .35, .8, 1.8) * up(z, 1.6, 3.1)                                 # shoulders
    dz = dz + .62 * hump(y, -2.0, -1.1, -.7, .7) * up(z, 2.5, .55) * up(z, .30, .50)              # belly
    dz = dz + .30 * hump(y, -9, -8, -4.4, -3.2)                                                   # root of the tail
    z = z + dz
    k = up(y, 1.9, 2.9) * up(z, .80, 1.15)
    q = 1 + .12 * k                                                                               # head: bigger, and longer in front of the eyes
    x, y, z = x * q, NECK[1] + (y - NECK[1]) * q, NECK[2] + (z - NECK[2]) * q
    y = y + .28 * up(y, 3.75, 4.60) * k * up(z, 1.00, 1.25)                                        # the nose is far ahead of the teeth
    low = up(z, 1.80, 1.40) * hump(y, 2.5, 3.5, 4.35, 4.80) * k
    z = z - .20 * low
    x = x * (1 - .13 * hump(y, 3.30, 3.70, 4.0, 4.6) * up(z, 1.3, 1.75) * k)                      # hollow cheeks
    x = x * (1 - .19 * up(y, 3.70, 4.40) * k)                                                     # and a thinner nose
    y, z = bend(y, z, 1.30, 2.45, -1.0 * up(y, 1.0, 2.5) * up(z, .80, 1.15))
    return np.stack([x, y, z], -1) * SIZE


# ---------------------------------------------------------------- the mouth: closed in the model, open in ours
W_ = lambda *a: warp(np.array([a], float))[0]
HINGE, LIP = W_(0, 2.95, 1.36), W_(0, 4.13, .985)
GAPE = 24.0                                                     # degrees between the jaws at rest
MD = norm((LIP - HINGE) * [0, 1, 1])                            # along the closed mouth
MN = np.array([0, -MD[2], MD[1]])                               # up from it
JAW_L = float(np.linalg.norm((LIP - HINGE)[1:]))
CORNER = .49 * JAW_L                                            # how far from the hinge the lips part


SHORT = .82                                                     # the lower jaw is that much shorter than in the closed model


def longer(r, s):
    """How much further out a point of the open lower jaw (s = 1) lies in the closed model."""
    return 1 + (1 / SHORT - 1) * s * smoothstep(.28 * JAW_L, SHORT * JAW_L, r)


def lower(P):
    """Points given in the closed model -> where they are on the open lower jaw."""
    P = np.atleast_2d(np.asarray(P, float))
    r = np.linspace(0, 1.4 * JAW_L, 400)
    a = (P - HINGE) @ MD
    P = P + MD * (np.interp(a, r * longer(r, 1.0), r) - a)[:, None] * (a > 0)[:, None]
    return swing(P, GAPE)


def polar(P):
    """Distance from the hinge and the angle below the closed mouth (degrees), seen from the side."""
    q = np.asarray(P, float) - HINGE
    a, b = q @ MD, q @ MN
    return np.hypot(a, b), np.degrees(np.arctan2(-b, a))


def swing(P, deg):
    """Turns points about the hinge, nose down."""
    a = np.radians(-np.broadcast_to(np.asarray(deg, float), len(P)))
    q = np.asarray(P, float) - HINGE
    return HINGE + np.stack([q[:, 0], q[:, 1] * np.cos(a) - q[:, 2] * np.sin(a), q[:, 1] * np.sin(a) + q[:, 2] * np.cos(a)], -1)


def jaw_share(P):
    """How much of the opening a point of the open head has gone along with: 0 upper jaw, 1 lower jaw, cheeks between."""
    r, a = polar(P)
    # behind the hinge the turn fades out: the throat is one piece
    back = np.clip((np.abs(a) - 90.0) / 65.0, 0, 1)
    chest = smoothstep(1.05, 1.85, r) * smoothstep(60.0, 105.0, np.abs(a))
    wide = 26.0 * np.exp(-(r / (.52 * JAW_L)) ** 2)              # round the hinge the cheek takes it up over a broad stretch
    return smoothstep(-wide, GAPE + wide, a) * (1 - smoothstep(0, 1, back)) * (1 - chest)


def shut(P):
    """Open head -> closed head. The lower jaw comes to a point, which that of the model does not."""
    s = jaw_share(P)
    r, _ = polar(P)
    Q = swing(P, -GAPE * s)
    Q = Q + MD * ((Q - HINGE) @ MD * (longer(r, s) - 1) * (r > .28 * JAW_L))[:, None]
    r = r * longer(r, s)
    Q[:, 0] /= 1 - .40 * smoothstep(.25, 1.0, s) * smoothstep(.55, 1.05, r / JAW_L)
    return Q


# ---------------------------------------------------------------- skeleton
def bones():
    """[(name, parent, head, tail, thickness)] with the right side only."""
    A = lambda *a: np.array(a, float)
    e0, e1 = W_(.62, 2.08, 2.72), W_(.98, 1.90, 3.36)
    n0, n1 = W_(0, 4.02, 1.38), W_(0, 4.50, 1.26)
    b = [("Hips", None, A(0, -2.55, 2.30), A(0, -3.35, 2.05), .95), ("Spine", "Hips", A(0, -1.75, 2.45), A(0, -.55, 2.40), .95), ("Chest", "Spine", A(0, -.45, 2.35), A(0, .95, 2.15), .95),
         ("Neck", "Chest", A(0, 1.15, 2.25), A(0, 1.90, 2.12), .72), ("Head", "Neck", A(0, 1.98, 2.10), HINGE + MD * JAW_L * .9 + MN * .30, .60)]
    b += [("HeadJaw", "Head", HINGE, lower(HINGE + MD * JAW_L * .96 - MN * .10)[0], .22), ("HeadNose", "Head", n0, n1, .20)]
    b += [("RightHeadEar", "Head", e0, e1, .14)]
    b += [("Belly", "Spine", A(0, -.75, 2.00), A(0, -.75, 1.50), .5)]
    t = TAIL_PATH
    b += [("Tail1", "Hips", t[0], t[1], .30), ("Tail2", "Tail1", t[1], t[2], .24), ("Tail3", "Tail2", t[2], t[3], .20), ("Tail4", "Tail3", t[3], t[4], .17), ("Tail5", "Tail4", t[4], t[6], .16), ("Trap", "Tail5", t[6], t[8], .20)]
    b += [("RightShoulder", "Chest", A(.42, .25, 2.90), A(.80, 1.05, 1.95), .40), ("RightUpperArm", "RightShoulder", A(.80, 1.05, 1.95), A(.95, .40, 1.24), .30), ("RightLowerArm", "RightUpperArm", A(.95, .40, 1.24), A(.73, 1.12, .29), .20), ("RightHand", "RightLowerArm", A(.73, 1.12, .29), A(.71, 1.96, .05), .16)]
    b += [("RightUpperLeg", "Hips", A(.62, -2.55, 2.22), A(1.04, -1.62, 1.40), .55), ("RightLowerLeg", "RightUpperLeg", A(1.04, -1.62, 1.40), A(.88, -2.66, .66), .26), ("RightFoot", "RightLowerLeg", A(.88, -2.66, .66), A(.88, -1.86, .13), .16), ("RightToes", "RightFoot", A(.88, -1.86, .13), A(.90, -1.16, .05), .16)]
    return b


# ---- the tail and what hangs on it
TRAP = np.array([0, -8.05, .40])        # here the wire lies across the tail
BOARD = (.95, .55, -1.75, .24)          # half width, front edge, broken end (from TRAP), thickness
BOARD_TOP = -.15
AXLE = -1.45                            # of the spring
TAIL_PATH = np.array([(0, -3.62, 1.86), (0, -4.55, 1.34), (0, -5.50, .88), (0, -6.40, .58), (0, -7.15, .46), (0, -7.72, .42), (0, -8.05, .315), (.05, -8.35, .355), (.20, -8.78, .345), (.48, -9.18, .325)])


def along_tail(path):
    """Radius and how flat, for points of the tail."""
    y = -np.asarray(path)[:, 1]
    r = np.interp(y, [3.6, 4.6, 5.5, 6.4, 7.2, 7.75, 7.97, 8.05, 8.15, 8.40, 8.78, 9.05, 9.18], [.300, .300, .245, .205, .175, .165, .140, .118, .135, .130, .092, .055, .022])
    q = np.interp(y, [7.75, 7.97, 8.05, 8.15, 8.35], [1.0, 1.35, 1.80, 1.30, 1.0])
    return np.stack([r, q], -1)


# where the claws grow (model of the paws), which way, how long
TIPS = {"Hand": [((.475, 2.27, .085), (-.15, 1, 0), .23), ((.590, 2.34, .100), (-.03, 1, 0), .26), ((.700, 2.34, .100), (.04, 1, 0), .26), ((.795, 2.27, .085), (.14, 1, 0), .23)],
        "Toes": [((.680, -1.47, .090), (-.80, .60, 0), .19), ((.805, -1.24, .100), (0, 1, 0), .24), ((1.000, -1.19, .100), (0, 1, 0), .25), ((1.190, -1.23, .100), (.15, 1, 0), .24), ((1.300, -1.37, .090), (.60, .75, 0), .19)]}


def coat_places(rng):
    """Where tufts of hair stand off the body: (a point near the skin, direction, length, half width)."""
    out = []
    top = lambda y: float(np.interp(y, [-3.6, -3.0, -2.0, -1.0, 0, 1.0, 1.7, 2.2], [2.55, 3.05, 3.5, 3.6, 3.4, 3.2, 2.95, 2.9]))
    n = lambda a, b=0.0: float(rng.normal(b, a))
    for i in range(46):                 # hackles
        t = i / 45
        y = 1.62 - 4.5 * t ** 1.15 + n(.05)
        x = (-1) ** i * abs(n(.10, .09)) * (1.0 + .5 * t)
        up_ = np.exp(-((y - .75) / .95) ** 2)
        out.append(((x, y, top(y)), (x * 1.1 + n(.10), -1, .30 + .55 * up_ + n(.08)), (.24 + .26 * up_) * rng.uniform(.8, 1.2), .070 + .025 * up_))
    for m in (-1, 1):
        for i in range(8):              # ruff
            a = np.radians(35 + 15 * i + n(5))
            y = 1.45 + .22 * (i % 2)
            out.append(((m * 1.0 * np.sin(a), y, 2.15 + .9 * np.cos(a)), (m * .28 * np.sin(a), -1, .22 * np.cos(a) - .22), rng.uniform(.28, .42), .105))
        for i in range(5):              # cheeks
            out.append(((m * .85, 2.45 + .10 * (i % 2), 1.25 + .27 * i), (m * .24, -1, -.25 + .08 * i), rng.uniform(.24, .34), .092))
        for i in range(7):              # behind the thigh
            out.append(((m * (.95 + .10 * (i % 3)), -3.05 + .05 * (i % 2), 1.35 + .20 * i), (m * .10, -1, -.55), rng.uniform(.28, .42), .108))
        for i in range(6):              # belly: wet, sticks together
            out.append(((m * rng.uniform(.22, .74), .35 - .36 * i + n(.10), 1.25), (m * .10, -1, -.26 + n(.10)), rng.uniform(.34, .58), rng.uniform(.085, .125)))
        for i in range(4):              # back of the shin
            out.append(((m * .98, -2.45 + .20 * i, .82 + .18 * i), (m * .03, -1, -.55), rng.uniform(.20, .28), .072))
        for i in range(12):             # flanks and haunches
            y, a = rng.uniform(-2.9, .7), np.radians(rng.uniform(25, 95))
            out.append(((m * 1.5 * np.sin(a), y, 2.35 + 1.3 * np.cos(a)), (m * .14 * np.sin(a), -1, -.30 + n(.1)), rng.uniform(.28, .42), .112))
        for i in range(3):              # between the ears
            out.append(((m * (.12 + .10 * i), 1.95 - .08 * i, 2.95), (m * .2, -1, .45), rng.uniform(.18, .26), .055))
    for i in range(11):                 # where the coat ends and the tail begins
        a = 2 * np.pi * i / 11 + n(.1)
        out.append(((.36 * np.sin(a), -4.28 + .08 * (i % 2), 1.46 + .36 * np.cos(a)), (.10 * np.sin(a), -1, -.52 + .10 * np.cos(a)), rng.uniform(.34, .48), .085))
    return [(np.array(q, float), np.array(d_, float), L, r) for q, d_, L, r in out]


# paws of the model and where ours stand: (corner of the box, other corner, a point, where it goes, size)
PAWS = {"Hand": ((.30, 1.42, -.04), (1.02, 2.56, .46), (.70, 1.62, 0), (.73, 1.14, 0), 1.0), "Toes": ((.50, -1.98, -.04), (1.46, -.98, .44), (.975, -1.80, 0), (.88, -1.86, 0), 1.0)}


def rig():
    from lib import beast
    out = []
    for x in bones():
        out += beast.both([x]) if x[0].startswith("Right") else [x]
    # parents first
    done, todo = [], out
    while todo:
        ok = {b[0] for b in done} | {None}
        done += [b for b in todo if b[1] in ok]
        todo = [b for b in todo if b[1] not in ok]
    return beast.Rig(done)
