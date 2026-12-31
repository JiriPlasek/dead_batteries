"""Closes the right hand round a box: joint angles of the fingers are solved on the real skin of a person until thumb and fingers
touch the sides of the box and nothing sticks in it. Used for the car over the table (hero_anim.py)."""
import pickle

from scipy.optimize import least_squares

from .common import WORK, np, norm, mat_from_q, q_exp, q_from_mat, q_inv, q_mul
from . import anim, crowd
from .anim import CJ, CR, I, N, REST_Q

BOX = np.array([0.032, 0.070, 0.026])  # width, length, height of the car
FING = ("Index", "Middle", "Ring", "Little")
SEG = ("Proximal", "Intermediate", "Distal")
S = "Right"
ALONG = (-0.016, 0.004, 0.023)  # where index, middle and ring finger touch, from the middle of the car towards its nose
HAND = [S + "Hand"] + [S + f + k for f in FING for k in SEG] + [S + "Thumb" + k for k in ("Metacarpal", "Proximal", "Distal")]


def rot(deg):
    return mat_from_q(q_exp(np.radians(np.atleast_2d(deg))))


class Hand:
    """The skin of a right hand on its bones, wrist at the origin."""

    def __init__(self, cid):
        if cid == "library":
            d = pickle.load(open(WORK / "xray" / "canon.pkl", "rb"))
            A = d["body"]
        else:
            d = pickle.load(open(WORK / ("hero_%s.pkl" % cid), "rb"))
            A = d["groups"]["skin"]["atlas"]
        J, T = d["J"], d["T"]
        self.id, self.K = cid, float(J["Hips"][2] / CJ[I["Hips"]][2])
        self.sk = anim.Skeleton({n: np.asarray(J[n], float) for n in N})
        k = [I[b] for b in HAND]
        own = A.W[:, k].sum(1)
        v = np.nonzero(own > 0.97)[0]
        n = A.vnormals()
        j, w = crowd.limit_weights(A.W[v][:, k])
        P = np.stack([np.asarray(J[N[i]], float) for i in k])
        R = CR[k]
        self.off = [None] + [R[self._par(i)].T @ (P[i] - P[self._par(i)]) for i in range(1, len(k))]
        self.rest = [None] + [R[self._par(i)].T @ R[i] for i in range(1, len(k))]
        self.loc = np.einsum("nkji,nkj->nki", R[j], A.co[v][:, None] - P[j])
        self.ln = np.einsum("nkji,nj->nki", R[j], n[v])
        self.j, self.w = j, w
        self.tri = None
        m = np.full(len(A.co), -1)
        m[v] = np.arange(len(v))
        t = m[A.lv[A.tris()]]
        self.tri = t[(t >= 0).all(1)]
        # pads: palm side of the last phalanx, where the prints are taken
        dom = A.W[v][:, k].argmax(1)
        self.part = np.array([HAND[i].replace(S, "").replace("Metacarpal", "").replace("Proximal", "").replace("Intermediate", "").replace("Distal", "") for i in dom])
        self.pad = {}
        for f in ("Thumb",) + FING:
            i = HAND.index(S + f + "Distal")
            tip = R[i].T @ (np.asarray(T[S + f + "Distal"], float) - P[i])
            L = np.linalg.norm(tip)
            q, m_ = (A.co[v] - P[i]) @ R[i], n[v] @ R[i]
            on = A.W[v][:, I[S + f + "Distal"]] > 0.6
            c = on & (q[:, 1] > 0.22 * L) & (q[:, 1] < 0.86 * L) & (m_[:, 2] > 0.70)
            self.pad[f] = np.nonzero(c)[0]
            assert len(self.pad[f]) > 3, (cid, f, len(self.pad[f]))

    @staticmethod
    def _par(i):
        return 0 if (i - 1) % 3 == 0 else i - 1

    def pose(self, a, Rh=np.eye(3)):
        """a: {bone: degrees (3,)} -> skin points and normals, wrist at the origin, hand turned by Rh (its bone axes in the world)."""
        R, P = [Rh], [np.zeros(3)]
        for i in range(1, len(HAND)):
            p = self._par(i)
            R.append(R[p] @ self.rest[i] @ rot(a.get(HAND[i], (0, 0, 0)))[0])
            P.append(P[p] + R[p] @ self.off[i])
        R, P = np.stack(R), np.stack(P)
        X = np.einsum("nk,nkij,nkj->ni", self.w, R[self.j], self.loc) + np.einsum("nk,nki->ni", self.w, P[self.j])
        return X, norm(np.einsum("nk,nkij,nkj->ni", self.w, R[self.j], self.ln)), R, P


def box_dist(p, half, r=0.0035):
    """Signed distance to a box with round edges, in its own axes."""
    q = np.abs(p) - (half - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def car_axes(yaw):
    """Columns: to its left hand side... x = right of the car, y = its nose, z = up. yaw: degrees the nose is turned to the left of straight ahead."""
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


GUESS = dict(Index=(12, 2, 20, 11), Middle=(14, 0, 22, 12), Ring=(16, -2, 24, 13), Little=(20, -5, 28, 15))  # curl, spread, second joint, last joint
THUMB = (12, 8, 12, 6, 12)
LOW = np.array([-12, -9, 4, 2] * 4 + [-15, -20, -20, -8, -6], float)
HIGH = np.array([60, 9, 85, 55] * 4 + [50, 35, 40, 45, 60], float)


def unpack(x):
    a = {}
    for i, f in enumerate(FING):
        c, s, p, d = x[4 + 4 * i:8 + 4 * i]
        a[S + f + "Proximal"], a[S + f + "Intermediate"], a[S + f + "Distal"] = (c, 0, s), (p, 0, 0), (d, 0, 0)
    t = x[20:25]
    a[S + "ThumbMetacarpal"], a[S + "ThumbProximal"], a[S + "ThumbDistal"] = tuple(t[:3]), (t[3], 0, 0), (t[4], 0, 0)
    return a


def solve(cid, Rh, yaw, along=ALONG, low=-0.002, thumb_at=0.001, width=None, start=None, say=True):
    """Rh: bone axes of the hand in the world. yaw: where the nose of the car points (degrees to the left of straight ahead). The thumb
    takes its right side, the fingers its left. width: of another car, which then stands where the one of `start` does.
    Returns the parameters (box middle from the wrist, yaw, angles) and the hand."""
    h = Hand(cid)
    half = BOX / 2 if width is None else np.array([width, BOX[1], BOX[2]]) / 2
    ang = np.concatenate([*[GUESS[f] for f in FING], THUMB]).astype(float)
    X, _, _, _ = h.pose(unpack(np.concatenate([[0] * 4, ang])), Rh)
    c0 = 0.5 * (X[h.pad["Thumb"]].mean(0) + (X[h.pad["Index"]].mean(0) + X[h.pad["Middle"]].mean(0) + X[h.pad["Ring"]].mean(0)) / 3)
    g = np.concatenate([c0, [yaw], ang])
    unit = np.concatenate([np.full(3, 0.01), np.full(22, 10.0)])
    lo = np.concatenate([c0 - 0.05, [yaw - 14], LOW])
    hi = np.concatenate([c0 + 0.05, [yaw + 14], HIGH])
    if start is not None:
        g = np.asarray(start, float).copy()
        lo[:4], hi[:4] = g[:4] - 1e-5, g[:4] + 1e-5

    def res(u, hard=1.0, full=False):
        x = u * unit
        X, Nn, R, P = h.pose(unpack(x), Rh)
        A = car_axes(x[3])
        q, m = (X - x[:3]) @ A, Nn @ A
        d = box_dist(q, half)
        r, rep = [], {}
        for f, sg, at in (("Index", -1, along[0]), ("Middle", -1, along[1]), ("Ring", -1, along[2]), ("Thumb", 1, thumb_at)):
            k = h.pad[f]
            side = sg * q[k, 0] - half[0]
            w = np.exp(-(side - side.min()) / 0.0008)
            w = w / w.sum()
            s = float((w * side).sum())
            c = w @ q[k]
            r += [(s + 0.0004) * 1800 * hard, (c[1] - at) * 110, (c[2] - low) * (150 if f != "Thumb" else 110), (1 + sg * (w @ m[k])[0]) * 1.5]  # the pads look at the car
            rep[f] = (s * 1000, c * 1000)
        F = x[4:20].reshape(4, 4)
        pri = np.concatenate([(F[:, 0] - g[4:20:4]) / 30, (F[:, 1] - g[5:20:4]) / 6, (F[:, 2] - g[6:20:4]) / 30, (F[:, 3] - 0.55 * F[:, 2]) / 9, np.diff(F[:, 2]) / 12, np.diff(F[:, 0]) / 14, (x[20:25] - g[20:25]) / np.array([22, 16, 16, 18, 18]),
                              [(x[3] - yaw) / 6]]) * 0.5
        r = np.concatenate([r, np.minimum(d + 0.0005, 0) * 700 * hard, pri])
        return (r, x, rep, d) if full else r
    u = g / unit
    for hard in (0.15, 0.5, 1.0):  # first about right, then exact
        o = least_squares(res, np.clip(u, lo / unit + 1e-6, hi / unit - 1e-6), bounds=(lo / unit, hi / unit), max_nfev=60, kwargs=dict(hard=hard))
        u = o.x
    r, x, rep, d = res(u, 1.0, True)
    if say:
        print("  %-12s hand x%.2f: gaps mm %s | deepest %.1f mm | yaw %.0f | %s | thumb %s" % (cid, h.K, " ".join("%s %.1f" % (k, v[0]) for k, v in rep.items()), -1000 * min(d.min(), 0), x[3],
              " ".join("%s %.0f/%.0f/%.0f/%.0f" % (f, *x[4 + 4 * i:8 + 4 * i]) for i, f in enumerate(FING)), " ".join("%.0f" % v for v in x[20:25])), flush=True)
    return x, h


def local(a):
    """Angles -> local rotations of the bones, as the clips have them."""
    return {b: q_mul(REST_Q[I[b]], q_exp(np.radians(np.asarray(v, float)))) for b, v in a.items()}
