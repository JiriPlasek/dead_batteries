"""Big Earl, step 3 (venv): breaks the sculpt into plates along Voronoi cracks.
python earl_cut.py   reads .cache/work/earl_high.pkl, writes .cache/work/earl_pieces.pkl"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import earl_rig as rig
import earl_sculpt as S
from earl_rig import SIDES, SP, SR
from lib.common import *  # noqa
from lib import noise as nz
from lib import sdf
from lib.crowd import comp_ids, cut
from lib.sdf import Shape, smax
from scipy.spatial import cKDTree

GAP = .0024
# piece -> (mesh in the GLB, bone, wall thickness, whole inside?)
PIECES = {
    "chest": ("plate_chest", "chest", .0070, True), "belly": ("plate_belly", "spine", .0070, True), "back": ("plate_back", "chest", .0070, True),
    "shoulder_l": ("plate_shoulder_l", "clavicle_l", .0065, True), "shoulder_r": ("plate_shoulder_r", "clavicle_r", .0065, True),
    "thigh_l": ("plate_thigh_l", "thigh_l", .0065, True), "thigh_r": ("plate_thigh_r", "thigh_r", .0065, True),
    "shin_l": ("plate_shin_l", "shin_l", .0060, True), "shin_r": ("plate_shin_r", "shin_r", .0060, True),
    "forearm_l": ("plate_forearm_l", "forearm_l", .0060, True), "forearm_r": ("plate_forearm_r", "forearm_r", .0060, True),
    "face": ("plate_face", "head", .0060, True), "hat": ("plate_hat", "head", 0, False),
    "pelvis": ("shell_body", "hips", .0070, False), "holster": ("shell_body", "hips", 0, False),
    "upper_arm_l": ("shell_body", "upper_arm_l", .0065, False), "upper_arm_r": ("shell_body", "upper_arm_r", .0065, False),
    "foot_l": ("shell_body", "foot_l", .0065, False), "foot_r": ("shell_body", "foot_r", .0065, False),
    "headback": ("shell_body", "head", .0060, False), "chin": ("shell_body", "jaw", .0060, True), "neck": ("shell_body", "neck", .0055, False),
    "kerchief": ("shell_body", "chest", 0, False), "revolver": ("revolver", "gun", 0, False), "cigarette": ("cigarette", "cig", 0, False)}
FING = ["hand", "thumb", "thumb_2", "index", "index_2", "fingers", "fingers_2"]
for _x in "lr":
    for _f in FING:
        PIECES["%s_%s" % (_f, _x)] = ("shell_body", "%s_%s" % (_f, _x), 0, False)


# ---------------------------------------------------------------- what belongs where
def pick(n, *rules):
    """rules in order of priority: (mask, label)."""
    out = np.array([""] * n, dtype=object)
    for m, l in rules:
        m = np.asarray(m, bool) & (out == "")
        out[m] = l
    return out


def lab_trunk(P):
    x, y, z = P.T
    ax = np.abs(x)
    ys = -.006 + .010 * nz.fbm(P, 9, 2, .5, 201)
    sh = np.sqrt(((ax - .236) / .088) ** 2 + ((y + .004) / .105) ** 2 + ((z - 1.292) / .102) ** 2) < 1
    lo = np.where(ax < .066, .8775, .8965)
    fr = .752 + .055 * smoothstep(.02, .15, ax)
    bk = .744 + .048 * smoothstep(.02, .16, ax)
    th = z < np.where(y > 0, fr, bk)
    mid = 1.052 + .022 * smoothstep(.05, .17, ax)
    return pick(len(P), (sh & (x < 0), "shoulder_l"), (sh & (x > 0), "shoulder_r"), (th, "thighs"),
                ((y > ys) & (z > mid), "chest"), ((y > ys) & (z > lo), "belly"), ((y <= ys) & (z > .9405), "back"), (z > -9, "pelvis"))


def open_trunk(P):
    return np.maximum(.374 - P[:, 2], P[:, 2] - 1.384)


def lab_boot(x):
    F, o, up = S.C["bootframe_" + x]

    def f(P):
        p = (P - o) @ F
        return pick(len(P), (p[:, 2] < .119 + .20 * p[:, 1], "foot_" + x), (p[:, 2] > -9, "shin_" + x))

    def op(P):
        p = (P - o) @ F
        t = (p - (V(0, .002, .095) - up * .02)) @ up
        c = p - (V(0, .002, .095) - up * .02) - t[:, None] * up
        a = np.arctan2(c[:, 0], np.abs(c[:, 1]))
        return t - (.366 - .044 * np.exp(-(a / .42) ** 2))
    return f, op


V = S.V
PLATE_OF = {"thigh_l": "thighs", "thigh_r": "thighs"}  # one seed label for both legs


def lab_arm(x):
    s = "Left" if x == "l" else "Right"
    A, E = SP[s + "UpperArm"], SP[s + "LowerArm"]
    ax = norm(E - A)

    def op(P):
        t = (P - A) @ ax
        r = np.linalg.norm(P - A - t[:, None] * ax, axis=1)
        return np.maximum(np.minimum(t - .2175, .0750 - r), -.022 - t)
    return (lambda P: pick(len(P), (P[:, 2] > -9, "upper_arm_" + x))), op


def lab_fore(x):
    s = "Left" if x == "l" else "Right"
    A, E, W = SP[s + "UpperArm"], SP[s + "LowerArm"], SP[s + "Hand"]
    ax, axf = norm(E - A), SR[s + "LowerArm"][:, 1]
    l1 = np.linalg.norm(W - E)

    def op(P):
        return np.maximum(np.minimum(.224 - (P - A) @ ax, .068 - np.linalg.norm(P - E, axis=1)), (P - E) @ axf - l1 - .0035)
    return (lambda P: pick(len(P), (P[:, 2] > -9, "forearm_" + x))), op


def mouth_line(x):
    M = S.C["mouth"]
    return M["z"] + M["curve"] * x ** 2


def lab_head(P):
    x, y, z = P.T
    ax = np.abs(x)
    M = S.C["mouth"]
    EF, EB, ET, EL = S.C["ears"]
    jaw = (ax < M["hw"] + .0015 + .006 * smoothstep(M["z"], M["z"] - .05, z)) & (z < mouth_line(x)) & (y > .046)
    neck = (np.hypot(x, y + .010) < .082) & (z < 1.412)
    return pick(len(P), (z > 1.604, "lid"), (jaw, "chin"), (neck | (z < 1.366), "neck"), (y > EF + .012, "face"), (z > -9, "headback"))


def open_head(P):
    return 1.353 - P[:, 2]


# ---------------------------------------------------------------- Voronoi cracks
class Cracks:
    """Seeds on the surface, each belonging to one piece; pieces meet halfway between unlike seeds."""

    def __init__(self, P, spacing, label, seed=1, extra=None):
        rng = np.random.default_rng(seed)
        n = min(len(P), int(len(P)))
        Q = P[rng.permutation(n)][:60000]
        keep = []
        t = cKDTree(Q)
        dead = np.zeros(len(Q), bool)
        r = spacing * rng.uniform(.45, 1.15, len(Q))
        for i in range(len(Q)):
            if dead[i]:
                continue
            keep.append(i)
            dead[t.query_ball_point(Q[i], r[i])] = True
        K = Q[keep]
        L = label(K)
        if extra is not None:
            # hand-set pairs along a line that must break cleanly
            E, EL_ = extra
            d, _ = cKDTree(E).query(K)
            m = d > .012
            K, L = np.concatenate([K[m], E]), np.concatenate([L[m], EL_])
        self.set(K, L)

    def set(self, K, L):
        self.K, self.L = K, L
        self.names = sorted(set(L))
        self.t = {n_: cKDTree(K[L == n_]) for n_ in self.names}
        return self

    @staticmethod
    def load(d):
        return Cracks.__new__(Cracks).set(*d)

    def field(self, name, P):
        """< 0 inside the piece; about metres."""
        a = self.t[name].query(P, workers=-1)[0]
        b = np.min([self.t[n].query(P, workers=-1)[0] for n in self.names if n != name] + [np.full(len(P), 9.0)], 0)
        return .5 * (a - b)

    def seam(self, P):
        """Distance to the nearest crack, roughly."""
        d = np.sort(np.stack([self.t[n].query(P, workers=-1)[0] for n in self.names], 0), 0)
        return .5 * (d[1] - d[0]) if len(self.names) > 1 else np.full(len(P), 9.0)

    def cells(self, P):
        """Edge distance of the finer pattern of all seeds: the lines along which more would break."""
        d, i = cKDTree(self.K).query(P, k=2, workers=-1)
        return .5 * (d[:, 1] - d[:, 0]), i[:, 0]


def mouth_seeds():
    M = S.C["mouth"]
    E, L = [], []
    for x in np.arange(-M["hw"] - .002, M["hw"] + .0021, .0035):
        for y in np.arange(M["front"] - .055, M["front"] + .004, .008):
            zc = mouth_line(x)
            for s, l in ((1, "face"), (-1, "chin")):
                E.append((x, y - 6.4 * x * x, zc + s * .0035))
                L.append(l)
    return np.array(E), np.array(L, dtype=object)


CUTS = {"trunk": (.034, lambda: (lab_trunk, open_trunk), 5), "boot_l": (.030, lambda: lab_boot("l"), 6), "boot_r": (.030, lambda: lab_boot("r"), 7), "arm_l": (.03, lambda: lab_arm("l"), 8), "arm_r": (.03, lambda: lab_arm("r"), 9),
        "fore_l": (.03, lambda: lab_fore("l"), 10), "fore_r": (.03, lambda: lab_fore("r"), 11), "head": (.020, lambda: (lab_head, open_head), 12)}


def gullet(P):
    """The mouth's inside: something lies in front of it at the same height and angle."""
    M = S.C["mouth"]
    m = (np.abs(P[:, 0]) < M["hw"] + .008) & (P[:, 1] > -.02) & (P[:, 2] > 1.368) & (P[:, 2] < M["zt"] + .034)
    r = np.hypot(P[:, 0], P[:, 1])
    K = np.stack([np.arctan2(P[:, 0], P[:, 1]) * .13, P[:, 2]], -1)
    i = np.nonzero(m)[0]
    d, j = cKDTree(K).query(K[i], k=64, distance_upper_bound=.0050, workers=-1)
    top = np.where(np.isfinite(d), np.append(r, 0)[np.minimum(j, len(r))], 0).max(1)
    out = np.zeros(len(P), bool)
    out[i] = r[i] < top - .0260
    return out


def keep_big(p, share=.03):
    c = comp_ids(p)[p.lv[p.ls]]
    n = np.bincount(c)
    return p.keep_faces(n[c] >= max(share * n.max(), 12))


def finger_cells(x):
    """Bones as segments; every point of the hand goes to the nearest."""
    s = "Left" if x == "l" else "Right"
    P = lambda n: SP[s + n]
    e = lambda n, k: P(n) + SR[s + n][:, 1] * k
    seg = {"hand": [(P("Hand"), P("IndexProximal") - SR[s + "Hand"][:, 1] * .012), (P("Hand"), P("RingProximal") - SR[s + "Hand"][:, 1] * .012), (P("Hand"), P("LittleProximal") - SR[s + "Hand"][:, 1] * .012),
                    (P("Hand"), P("MiddleProximal") - SR[s + "Hand"][:, 1] * .012)],
           "thumb": [(P("ThumbMetacarpal") + SR[s + "ThumbMetacarpal"][:, 1] * .022, P("ThumbDistal"))], "thumb_2": [(P("ThumbDistal"), e("ThumbDistal", .05))],
           "index": [(P("IndexProximal") + SR[s + "IndexProximal"][:, 1] * .004, P("IndexIntermediate"))], "index_2": [(P("IndexIntermediate"), P("IndexDistal")), (P("IndexDistal"), e("IndexDistal", .04))]}
    seg["fingers"] = [(P(f + "Proximal") + SR[s + f + "Proximal"][:, 1] * .004, P(f + "Intermediate")) for f in ("Middle", "Ring", "Little")]
    seg["fingers_2"] = sum([[(P(f + "Intermediate"), P(f + "Distal")), (P(f + "Distal"), e(f + "Distal", .04))] for f in ("Middle", "Ring", "Little")], [])

    def lab(Q):
        D = []
        for k in FING:
            d = 9.0
            for a, b in seg[k]:
                u = b - a
                t = np.clip((Q - a) @ u / (u @ u), 0, 1)
                d = np.minimum(d, np.linalg.norm(Q - a - t[:, None] * u, axis=1))
            D.append(d)
        return np.array([k + "_" + x for k in FING], dtype=object)[np.argmin(D, 0)]
    return lab


def main():
    t0 = time.time()
    S.build_fields()
    H = pickle.load(open(WORK / "earl_high.pkl", "rb"))
    out, cracks = {}, {}
    for body, p in H.items():
        if body in CUTS:
            sp, fn, seed = CUTS[body]
            lab, op = fn()
            if body == "head":  # hollow, like the rest of him
                g = gullet(p.co)
                p = p.keep_faces(~np.logical_or.reduceat(g[p.lv], p.ls))
                p = keep_big(p, .5)
            ck = Cracks(p.co, sp, lab, seed, mouth_seeds() if body == "head" else None)
            cracks[body] = ck
            o = op(p.co)
            for n in ck.names if body != "trunk" else ck.names + ["thigh_l", "thigh_r"]:
                if n in ("lid", "thighs"):
                    continue
                d = ck.field(PLATE_OF.get(n, n), p.co) + GAP * .5 if len(ck.names) > 1 else np.full(len(p.co), -1.0)
                if n in PLATE_OF:  # the legs part along the fold between them
                    d = np.maximum(d, p.co[:, 0] * (1 if n[-1] == "l" else -1) + GAP * .5 + .0022 * nz.fbm(p.co, 45, 2, .5, 7) * (1 if n[-1] == "l" else -1))
                near = np.minimum.reduceat(d[p.lv], p.ls) < .004
                p2 = p.copy()
                p2.extra["_d"], p2.extra["_o"] = d, o
                q = p2.keep_faces(near)
                if len(ck.names) > 1:
                    q = cut(q, q.extra["_d"])
                if (q.extra["_o"] > 0).any():
                    q = cut(q, q.extra["_o"])
                q = keep_big(q, .03 if body != "head" else .5)
                q.extra["clean"] = (np.abs(q.extra["_o"]) < 2e-4).astype(float)
                q.extra.pop("_d"), q.extra.pop("_o")
                q.name = n
                out[n] = q
                print("%-12s %7d faces  z %.3f..%.3f" % (n, len(q.lt), q.co[:, 2].min(), q.co[:, 2].max()))
        elif body.startswith("hand_"):
            x = body[-1]
            ck = Cracks(p.co, .0125, finger_cells(x), 13, None)
            # inner seeds: the cut goes all the way through the solid finger
            rng = np.random.default_rng(3)
            c = p.co[rng.integers(0, len(p.co), 4000)] - sdf.normals(p)[rng.integers(0, len(p.co), 4000)] * 0
            i = rng.integers(0, len(p.co), 2500)
            c = p.co[i] - sdf.normals(p)[i] * rng.uniform(.006, .016, len(i))[:, None]
            K = np.concatenate([ck.K, c[::3]])
            L = np.concatenate([ck.L, finger_cells(x)(c[::3])])
            ck.set(K, L)
            cracks[body] = ck
            f = S.B[body]
            for n in ck.names:
                v = p.co[ck.field(n, p.co) < 0]
                lo, hi = v.min(0) - .008, v.max(0) + .008
                g = Shape(lambda P, n=n: np.maximum(f(P), ck.field(n, P) + GAP * .4), lo, hi, .03)
                q = sdf.mesh(g, h=.0020, name=n, project=1)
                q = keep_big(q)
                q.extra["cap"] = smoothstep(-.0016, -.0006, f(q.co))  # 0 on the broken face
                q.extra["cap"] = (f(q.co) < -.0008).astype(float)
                out[n] = q
                print("%-12s %7d faces" % (n, len(q.lt)))
        else:
            q = p.copy()
            q.name = body
            out[body] = q
    pickle.dump(dict(pieces=out, cracks={k: (c.K, c.L) for k, c in cracks.items()}), open(WORK / "earl_pieces.pkl", "wb"), protocol=4)
    print("cut in %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
