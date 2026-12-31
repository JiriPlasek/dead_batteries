"""The players: poses, hands and feet on the shared skeleton (canonical body, 30 fps, build space X right, Y front, Z up)."""
from lib import anim
from lib.anim import CJ, CQ, Clip, I, N, REST_Q, ik_limb
from lib.common import *  # noqa
from lib.keys import SG, bite, grip as grip_with, look, loopfix, play, ring, shiver, track, untwist  # noqa: F401
from lib.moves import Pose, death_front, hand_rot, hold, keyed, rv  # noqa: F401
from scipy.interpolate import PchipInterpolator  # noqa: F401
from scipy.ndimage import gaussian_filter1d  # noqa: F401

SK = anim.CANON
V = lambda *a: np.array(a, float)
# curls of index, middle, ring, little finger (knuckle, middle joint, tip), thumb, spread
H = {
    "relaxed": ((18, 25, 15), (24, 32, 20), (28, 36, 22), (30, 36, 22), (0, 5, 5), 1.0),
    "flat": ((2, 4, 3), (3, 4, 3), (4, 5, 3), (6, 6, 3), (-8, 4, 2), 1.0),
    "open": ((4, 10, 8), (8, 14, 8), (10, 16, 8), (12, 16, 8), (-14, 0, 0), 1.6),
    "loose": ((52, 62, 36), (58, 68, 38), (62, 70, 38), (64, 66, 36), (10, 18, 22), .6),
    "fist": ((86, 106, 62), (90, 108, 62), (92, 108, 62), (94, 104, 60), (13, 29, -12, 48, 58), .25),  # thumb: metacarpal x, y, z, then the two joints
    "claw": ((12, 50, 36), (10, 56, 38), (16, 54, 36), (22, 48, 32), (-6, 18, 26), 1.4),
    "point": ((0, 4, 3), (80, 98, 58), (84, 100, 58), (86, 96, 56), (18, 34, 42), .4),
    "grip": ((38, 52, 32), (44, 56, 34), (48, 58, 34), (50, 56, 32), (6, 16, 24), .35),
    "pad": ((34, 48, 30), (46, 60, 36), (50, 62, 36), (52, 58, 34), (-6, 14, 18), .4),
    "pinch": ((34, 40, 22), (38, 44, 24), (46, 52, 30), (50, 52, 30), (6, 10, 20), .35),
}


def fingers(name, side):
    k = H[name]
    t, m = k[4], 1 if side == "Left" else -1
    f = anim.finger_pose(per_finger=dict(zip(("Index", "Middle", "Ring", "Little"), k[:4])), thumb=t[-3:], spread=k[5])
    if len(t) == 5:
        i = side + "ThumbMetacarpal"
        f[i] = q_mul(REST_Q[I[i]], q_exp(np.radians(V(t[0], m * t[1], m * t[2]))))
    return {n: q for n, q in f.items() if n.startswith(side)}


def grip(c, side, keys):
    return grip_with(c, side, keys, fingers)


def share(q, s, k=.5):
    """Half of the wrist's twist goes into the forearm. q (f, bones, 4) with the forearm not twisted yet."""
    l, h = I[s + "LowerArm"], I[s + "Hand"]
    r = q_mul(q[:, h], q_inv(REST_Q[h]))
    a = (2 * np.arctan2(r[:, 1], r[:, 3]) + np.pi) % (2 * np.pi) - np.pi
    d = q_exp(np.stack([0 * a, a * k, 0 * a], -1))
    q[:, l], q[:, h] = q_mul(q[:, l], d), q_mul(q_inv(d), q[:, h])
    return q


def reach(c, side, pos, pole, rot=None, w=1.0):
    """Wrist on a track in the world; rot (f, 4): world rotation of the hand."""
    c = c.copy()
    n = len(c)
    w = np.broadcast_to(np.asarray(w, float), (n,))
    b = c.copy()
    b.q[:, I[side + "LowerArm"]] = REST_Q[I[side + "LowerArm"]]
    b.q = ik_limb(SK, b.q, b.p, side + "Arm", pos, pole, rot, 1.0)
    if rot is not None:
        share(b.q, side)
    return c.blend(b, w, [side + x for x in ("UpperArm", "LowerArm", "Hand")])


# ---------------------------------------------------------------- feet
def foot_at(side, k):
    """k (f, 5): ball of the foot x, y, height, heel up (+) or toes up (-) in degrees, turn to the left.
    Returns ankle positions, foot rotations, bend of the toes."""
    k = np.atleast_2d(np.asarray(k, float))
    J = SK.J
    ball = V(*J[I[side + "Toes"]][:2], 0)
    v = J[I[side + "Foot"]] - ball
    Y = q_exp(V(0, 0, 1)[None] * np.radians(k[:, 4:5]))
    R = q_mul(Y, q_exp(V(1, 0, 0)[None] * np.radians(-k[:, 3:4])))
    piv = np.where(k[:, 3:4] < 0, V(0, v[1] - .05, 0)[None], 0.0)
    r = lambda q, x: q_rot(q, np.broadcast_to(x, (len(k), 3)))
    A = k[:, :3] + r(Y, piv) + r(R, v - piv)
    return A, q_mul(R, CQ[I[side + "Foot"]]), np.maximum(k[:, 3], 0) * .9 * smoothstep(.09, .0, k[:, 2])


def knee(k):
    a = np.radians(np.atleast_2d(k)[:, 4] * .85)
    return np.stack([-np.sin(a), np.cos(a), 0 * a], -1)


def stand(c, L=None, R=None, wl=1.0, wr=1.0):
    """Keeps the feet on their tracks: [(frame, x, y, z, heel, yaw[, "!"])], an array (f, 5) or one stance."""
    c = c.copy()
    n = len(c)
    for s, k, w in (("Left", L, wl), ("Right", R, wr)):
        if k is None:
            continue
        k = track(k, n) if isinstance(k, list) else np.broadcast_to(np.asarray(k, float), (n, 5))
        a, q, t = foot_at(s, k)
        c.q = ik_limb(SK, c.q, c.p, s + "Leg", a, knee(k), q, w)
        i = I[s + "Toes"]
        c.q[:, i] = q_slerp(c.q[:, i], q_mul(REST_Q[i], rv(np.stack([t, 0 * t, 0 * t], -1))), np.broadcast_to(np.asarray(w, float), (n,)))
    return c


class HP(Pose):
    def __init__(self, base=None):
        super().__init__(base)

    def copy(self):
        return HP(self.c)

    def arm(self, side, pos, pole, fing, palm, hand=None, rel="world"):
        """pos: wrist. fing: direction of the fingers, or a number: straight on from the forearm, bent that much towards the palm."""
        pos = np.asarray(pos, float)
        if rel == "shoulder":
            pos = self.at(side + "UpperArm") + pos
        elif rel == "chest":
            pos = self.at("UpperChest") + self.chest_dir(pos)
        elif rel == "head":  # beside the face wherever it goes; the axes stay those of the room, he keeps looking at the other one
            pos = self.at("Head") + pos
        if np.ndim(fing) == 0:
            c = reach(self.c, side, pos, pole)
            _, P = c.world(SK)
            d = norm(P[0, I[side + "Hand"]] - P[0, I[side + "LowerArm"]])
            pl = np.asarray(palm, float)
            pl = norm(pl - np.dot(pl, d) * d)
            a = np.radians(fing)
            fing, palm = d * np.cos(a) + pl * np.sin(a), pl * np.cos(a) - d * np.sin(a)
        self.c = reach(self.c, side, pos, pole, hand_rot(fing, palm)[None])
        return self.fist(side, hand) if hand else self

    def in_head(self, v, direction=False):
        """A point given in the head (from its joint, X right, Y front, Z up) in the world."""
        Q, P = self.c.world(SK)
        h = I["Head"]
        r = q_rot(q_mul(Q[0, h], q_inv(CQ[h])), V(*v))
        return r if direction else P[0, h] + r

    def fist(self, side, name):
        f = fingers(name, side)
        self.c.q[0, [I[n] for n in f]] = np.stack(list(f.values()))
        return self

    def stand(self, L=None, R=None):
        self.c = stand(self.c, L, R)
        return self

    def shrug(self, l=0.0, r=0.0):
        return self.set(LeftShoulder=(-l, 0, 0), RightShoulder=(-r, 0, 0))


def held(grip_at, thumb, fing):
    """Right hand round a stick: middle of the fist, direction of the stick on the side of the thumb, direction of the back of the hand.
    Returns wrist, fingers, palm."""
    t = norm(V(*thumb))
    f = V(*fing)
    f = norm(f - np.dot(f, t) * t)
    p = np.cross(t, f)
    return V(*grip_at) - f * .085 - p * .035, f, p


def pose(hips=(0, 0, .905), rot=(0, 0, 0), spine=(0, 0, 0), head=(0, 0, 0), jaw=0, L=None, R=None, FL=None, FR=None, lh="relaxed", rh="relaxed", shrug=(0, 0)):
    """rot, spine: bend forward, turn left, lean right. head: nod, turn, tilt. L, R: (wrist, elbow direction, fingers, palm[, rel])
    with rel = shoulder, chest or head: the wrist is given from there."""
    p = HP()
    p.hips(*hips, pitch=rot[0], yaw=rot[1], roll=rot[2]).spine(*spine).head(*head).jaw(jaw).shrug(*shrug)
    p.stand(FL, FR)
    for s, a, h in (("Left", L, lh), ("Right", R, rh)):
        if a is not None:
            p.arm(s, *a[:4], h, *a[4:])
        else:
            p.fist(s, h)
    return p


# ---------------------------------------------------------------- the guard: left foot in front, right hand behind
G_HIPS, G_ROT, G_SPINE, G_HEAD = V(0, -.025, .850), V(8, -34, 0), V(17, 13, 0), V(-13, 21, 0)
G_L = ((-.115, .425, 1.365), (-.16, -.10, -1), 6, (.85, .1, -.25))
G_R = ((.126, .345, 1.325), (.26, -.25, -1), 6, (-.90, .1, -.10))
F_L, F_R = V(-.105, .205, 0, 0, -16), V(.135, -.205, 0, 17, -50)


def guard(hips=(0, 0, 0), rot=(0, 0, 0), spine=(0, 0, 0), head=(0, 0, 0), jaw=0, L=G_L, R=G_R, FL=F_L, FR=F_R, lh="fist", rh="fist", shrug=(6, 6)):
    """The guard, changed: everything of the trunk is added to it, hands and feet replace it."""
    return pose(G_HIPS + hips, G_ROT + rot, G_SPINE + spine, G_HEAD + head, jaw, L, R, FL, FR, lh, rh, shrug)


# ---------------------------------------------------------------- a real body on the floor
class Body:
    """A dressed player as a cloud of points: what touches the floor in the falls."""
    PARTS = {"trunk": ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head", "Jaw", "LeftShoulder", "RightShoulder", "LeftUpperLeg", "RightUpperLeg", "LeftUpperArm", "RightUpperArm"),
             "LeftLeg": ("LeftLowerLeg", "LeftFoot", "LeftToes"), "RightLeg": ("RightLowerLeg", "RightFoot", "RightToes")}
    one = None

    def __init__(self, who="marcus", seed=1):
        import pickle
        from lib import crowd
        d = pickle.load(open(WORK / ("hero_%s.pkl" % who), "rb"))
        co, j, w = [], [], []
        for g in d["groups"].values():
            A = g["atlas"]
            a, b = crowd.limit_weights(A.W)
            co.append(A.co), j.append(a), w.append(b)
        co, j, w = (np.concatenate(x) for x in (co, j, w))
        J = d["J"]
        self.sk = anim.Skeleton({n: np.asarray(J[n], float) for n in N})
        self.K = float(J["Hips"][2] / CJ[I["Hips"]][2])
        i = np.random.default_rng(seed).permutation(len(co))[:9000]
        co, self.j, self.w = co[i], j[i], w[i]
        RP = np.stack([np.asarray(J[n], float) for n in N])
        self.loc = np.einsum("nkji,nkj->nki", anim.CR[self.j], co[:, None] - RP[self.j])
        dom = np.array([N[k] for k in self.j[np.arange(len(co)), self.w.argmax(1)]])
        self.part = {k: np.isin(dom, v) for k, v in self.PARTS.items()}
        for s in SG:
            self.part[s + "Arm"] = np.array([x.startswith(s) and not x.endswith(("Shoulder", "UpperArm", "UpperLeg", "LowerLeg", "Foot", "Toes")) for x in dom])

    def low(self, c):
        """Lowest point of the trunk and of each limb, per frame, in the size of the library's body."""
        Q, P = self.sk.fk(c.q, c.p * self.K)
        out = {k: np.empty(len(c)) for k in self.part}
        for f in range(len(c)):
            R = mat_from_q(Q[f])
            z = (np.einsum("nkj,nkj->nk", R[self.j][:, :, 2], self.loc) + P[f][self.j][:, :, 2]) * self.w
            z = z.sum(1) / self.K
            for k, m in self.part.items():
                out[k][f] = z[m].min()
        return out


def on_floor(c, w=1.0, trunk=True, soft=.004, smooth=.8):
    """Lifts whatever sinks into the floor: first the trunk, then hands and feet. w: per frame."""
    if Body.one is None:
        Body.one = Body()
    b, n = Body.one, len(c)
    c = c.copy()
    w = np.broadcast_to(np.asarray(w, float), (n,))
    fix = lambda z: gaussian_filter1d(np.maximum(-soft - z, 0) * w, smooth, mode="nearest") if n > 3 else np.maximum(-soft - z, 0) * w
    if trunk:
        for _ in range(2):
            c.p[:, 2] += fix(b.low(c)["trunk"])
    for _ in range(3):
        z = b.low(c)
        for k in ("LeftLeg", "RightLeg", "LeftArm", "RightArm"):
            up = fix(z[k])
            if up.max() > 5e-4:
                e = I[k.replace("Leg", "Foot").replace("Arm", "Hand")]
                P = c.world(SK)[1]
                c.q = ik_limb(SK, c.q, c.p, k, P[:, e] + np.stack([0 * up, 0 * up, up], -1))
    return c
