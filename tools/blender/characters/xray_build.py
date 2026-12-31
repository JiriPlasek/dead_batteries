"""X-ray skeleton, step 3 (venv): python -I xray_build.py [textures]
Fits the reduced bones (xray_geo.py) into the library's body and into every player, hangs them on the shared rig and writes
game/assets/characters/humans/xray_skeleton.glb, .json and its tiling bone texture.
Bones: BodyParts3D, (c) The Database Center for Life Science, CC Attribution 4.0 International."""
import json
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scipy.spatial import cKDTree

from lib.common import *  # noqa
from lib import anim, atlas, bp3d as bp, glb, noise, skel
from lib.atlas import HighPart
from lib.bonefit import Fit

I, N, CR, CJ = anim.I, anim.N, anim.CR, anim.CJ
IDS = ("ron", "denise", "father_mike", "kev", "svetlana", "terry", "marcus", "pat", "dale")
X = WORK / "xray"
TILE = 0.085  # metres per repeat of the bone texture
SIDE = {"l": "Left", "r": "Right"}


# ---------------------------------------------------------------- the people
class Who:
    def __init__(self, cid, body, J, T, teeth, cloth=()):
        self.id, self.F = cid, Fit(body, J, T, teeth)
        self.J = np.stack([np.asarray(J[n], float) for n in N])
        inner = body.extra["inner"][body.lv[body.ls]] > 0.5
        # lips, eyelids and nostrils curl inwards: seen from there the teeth would be outside
        v = body.lv[body.ls]
        c, n = body.co[v], body.vnormals()[v]
        head = body.W[v][:, [I["Head"], I["Jaw"]]].sum(1) > 0.5
        mid = self.J[I["Head"]] + np.array([0, 0.035, 0.0]) + np.array([0, 0, 1.0]) * np.clip(c[:, 2:3] - self.J[I["Head"], 2], 0, 0.11)
        curl = head & (np.sum(n * norm(c - mid), -1) < 0.25)
        t = np.asarray(teeth.co if hasattr(teeth, "co") else teeth, float)
        m = t[t[:, 1] > t[:, 1].max() - 0.008].mean(0)  # between the front teeth
        curl |= head & (np.abs(c - m)[:, 0] < 0.048) & (np.abs(c - m)[:, 2] < 0.032) & (c[:, 1] > m[1] - 0.03) & (n[:, 1] < 0.45)
        self.skin = HighPart(body.keep_faces(~inner & ~curl))
        # where clothes and shoes lie over it, a bone may use that room: what counts is what can be seen
        self.over = None
        if len(cloth):
            t = cKDTree(np.concatenate([A.co for A in cloth] + [A.co[A.lv[A.tris()]].mean(1) for A in cloth]))
            nv, off = body.vnormals(), np.zeros(len(body.co))
            for h in np.arange(0, 0.0401, 0.004):
                off = np.where(t.query(body.co + nv * h)[0] < 0.007, h, off)
            self.over = cKDTree(body.co), off

    def depth(self, P):
        """Height over the skin (negative inside) and the way out."""
        i, b, _ = self.skin.lookup(P, np.zeros_like(P), 16, 0.0)
        m = self.skin.normal(i, b)
        c = np.einsum("nkc,nk->nc", np.stack([self.skin.A[i], self.skin.B[i], self.skin.C[i]], 1), b)
        h = np.sum((P - c) * m, -1)
        h = np.where(np.abs(h) < 0.7 * np.linalg.norm(P - c, axis=-1), -1.0, h)  # past an edge: says nothing
        if self.over is not None:
            d, j = self.over[0].query(P, 5)
            w = 1 / (d + 0.002) ** 2
            h = h - 0.7 * np.sum(w * self.over[1][j], 1) / w.sum(1)
        return h, m


def people():
    c = pickle.load(open(X / "canon.pkl", "rb"))
    out = []
    for i in IDS:
        d = pickle.load(open(WORK / ("hero_%s.pkl" % i), "rb"))
        if i == IDS[0]:  # the library's body: same vertices, so it knows its mouth lining from here
            at = {int(k): v for k, v in zip(d["body"].extra["mh_index"], d["body"].extra["inner"])}
            c["body"].extra["inner"] = np.array([at[int(k)] for k in c["body"].extra["mh_index"]])
            out.append(Who("library", c["body"], c["J"], c["T"], c["teeth"]))
        out.append(Who(i, d["body"], d["J"], d["T"], d["groups"]["teeth"]["high"]["teeth"][0], [g["atlas"] for m, g in d["groups"].items() if m.startswith("cloth")]))
    return out


# ---------------------------------------------------------------- where a bone goes and what it hangs on
CLAV = None


def place(F, key, Q, side=None):
    """Points of a bone, given in the pose of the originals, in the rest pose of a body."""
    global CLAV
    Q = np.asarray(Q, float)
    k, _, i = key.rpartition("_")
    if key in ("skull", "mandible") or k == "tooth":
        q = F.skull(Q)
    elif key == "sacrum" or k == "hip":
        q = F.torso(Q) + F.shift_pelvis
    elif k in ("vert", "disc"):
        q = F.torso(Q) + F.shift_pelvis * smoothstep(1.13, 0.99, Q[:, 2])[:, None]
    elif key == "hyoid" or k in ("sternum", "rib_l", "rib_r", "cart_l", "cart_r"):
        q = F.torso(Q)
    elif key == "clavicle":
        if CLAV is None:
            x = np.abs(bp.bone("clavicle").co[:, 0])
            CLAV = (x.min(), x.max())
        q = F.girdle(Q, np.clip((np.abs(Q[:, 0]) - CLAV[0]) / (CLAV[1] - CLAV[0]), 0, 1))
    elif key == "scapula":
        q = F.girdle(Q, np.ones(len(Q)))
    elif key in ("humerus", "radius", "ulna", "femur", "tibia", "patella"):
        q = getattr(F, key)(Q)
    elif key == "fibula":
        q = F.tibia(Q)
    elif k == "carpal":
        q = F.palm(Q)
    elif k == "mc":
        q = F.fing[int(i)][0](Q)
    elif k in ("ph0", "ph1", "ph2"):
        q = F.fing[int(i)][{"ph0": 1, "ph1": 2, "ph2": 3}[k] if i != "0" else {"ph0": 1, "ph2": 2}[k]](Q)
    else:
        q = F.foot(Q)
    return q * [-1, 1, 1] if side == "r" else q


CHAIN = ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head")
AT = (0.995, 1.108, 1.246, 1.466, 1.548)  # heights of the joints in the library's body; the head takes the atlas along
FRONT = 2.70  # the breastbone hangs between Chest and UpperChest


def level(z):
    return sum(smoothstep(a - 0.045, a + 0.045, z) for a in AT)


def chain(W, l):
    l = np.clip(l, 0, 5 - 1e-6)
    a = l.astype(int)
    r = np.arange(len(l))
    W[r, [I[CHAIN[i]] for i in a]] += 1 - (l - a)
    W[r, [I[CHAIN[i + 1]] for i in a]] += l - a
    return W


VERT = None


def weights(key, side, C, Y):
    """C: points in the pose of the originals, Y: the same in the rest pose of the library's body."""
    global VERT
    W = np.zeros((len(C), len(N)))
    k, _, i = key.rpartition("_")
    s = SIDE.get(side, "")
    one = lambda b: W.__setitem__((slice(None), I[b]), 1.0)
    if key == "skull":
        one("Head")
    elif key == "mandible":
        one("Jaw")
    elif k == "tooth":
        one("Head" if C[:, 2].mean() > 1.529 else "Jaw")
    elif key == "hyoid":
        one("Neck")
    elif k in ("vert", "disc"):
        chain(W, np.full(len(C), level(Y[:, 2].mean())))
    elif key == "sacrum" or k == "hip":
        one("Hips")
    elif k == "sternum" or k[:4] == "cart":
        chain(W, np.full(len(C), FRONT))
    elif k[:3] == "rib":
        lv = level(VERT[7 + int(i) - 1])
        t = (C[:, 1] - C[:, 1].min()) / max(np.ptp(C[:, 1]), 1e-6) if int(i) <= 10 else np.zeros(len(C))
        chain(W, lv + (FRONT - lv) * smoothstep(0.05, 0.95, t))
    elif key == "clavicle":
        t = np.clip((np.abs(C[:, 0]) - CLAV[0]) / (CLAV[1] - CLAV[0]), 0, 1)
        w = smoothstep(0.0, 0.45, t)
        W[:, I["UpperChest"]], W[:, I[s + "Shoulder"]] = 1 - w, w
    elif key == "scapula":
        one(s + "Shoulder")
    elif key == "humerus":
        one(s + "UpperArm")
    elif key in ("ulna", "radius"):  # no part of the hand in the radius: shared vertices leave their place when the player's bones are longer than the library's
        one(s + "LowerArm")
    elif k == "carpal":
        one(s + "Hand")
    elif k == "mc":
        one(s + ("ThumbMetacarpal" if i == "0" else "Hand"))
    elif k in ("ph0", "ph1", "ph2"):
        f = ("Thumb", "Index", "Middle", "Ring", "Little")[int(i)]
        one(s + f + {"ph0": "Proximal", "ph1": "Intermediate", "ph2": "Distal"}[k])
    elif key in ("femur", "patella"):  # the kneecap stays in its groove
        one(s + "UpperLeg")
    elif key in ("tibia", "fibula"):
        one(s + "LowerLeg")
    elif k in ("tarsal", "mt"):
        one(s + "Foot")
    else:
        one(s + "Toes")
    return W


# ---------------------------------------------------------------- the bones as they were before the reduction
def dense(key):
    k, _, i = key.rpartition("_")
    if key == "skull":
        return pickle.load(open(X / "skull.pkl", "rb"))
    if key.endswith("_broken"):
        return pickle.load(open(X / (key + ".pkl"), "rb"))
    if k == "tooth":
        T = bp.teeth()
        m = T.extra["el"] == int(i)
        return T.keep_faces(m[T.lv[T.ls]])
    if k in ("rib_l", "rib_r"):
        return bp.part(bp.L["ribs_" + k[-1]][int(i) - 1])
    if k in ("cart_l", "cart_r"):
        return bp.part(bp.L[k][int(i)])
    if k == "hip":
        return bp.part(bp.L[key])
    g = {"vert": "vertebrae", "disc": "discs", "sternum": "sternum", "carpal": "carpals", "mc": "metacarpals", "ph0": "prox", "ph1": "mid", "ph2": "dist", "tarsal": "tarsals", "mt": "metatarsals", "toe0": "toe1", "toe1": "toe2", "toe2": "toe3"}
    return bp.bone(g[k], k=int(i)) if k in g else bp.bone(key)


def group(key):
    k = key.rpartition("_")[0]
    for g, st in (("skull", ("skull",)), ("jaw", ("mandible",)), ("spine", ("vert", "disc", "hyoid")), ("pelvis", ("hip", "sacrum")), ("ribcage", ("rib", "cart", "sternum")), ("clavicles", ("clavicle", "scapula")),
                  ("humerus", ("humerus",)), ("forearm", ("radius", "ulna")), ("hand", ("carpal", "mc", "ph")), ("femur", ("femur",)), ("shin", ("tibia", "fibula", "patella")), ("foot", ("tarsal", "mt", "toe"))):
        if key.startswith(st):
            return g
    assert k == "tooth", key
    return "tooth"


PAIRED = ("clavicle", "scapula", "humerus", "radius", "ulna", "femur", "tibia", "fibula", "patella", "carpal", "mc", "ph", "tarsal", "mt", "toe")
DEEP = dict(skull=.0035, jaw=.0040, tooth=.0010, ribcage=.0050, clavicles=.0045, spine=.0050, pelvis=.0060, humerus=.0060, forearm=.0045, hand=.0026, femur=.0060, shin=.0040, foot=.0030)


class Bone:
    """One piece of one mesh: low geometry in the pose of the originals (P as it lies, C closed), and what it is made of."""

    def __init__(self, key, src, side=None, el=None, at=None):
        self.key, self.side, self.src = key, side, src
        m = np.ones(len(src.co), bool) if el is None else np.round(src.extra["el"]) == el
        f = src.lv.reshape(-1, 3)
        f = f[m[f].all(1)]
        u, j = np.unique(f, return_inverse=True)
        self.tri = j.reshape(-1, 3)
        self.P = src.co[u]
        x = lambda k, d=0.0: src.extra[k][u] if k in src.extra else np.full(len(u), d)
        self.C = np.stack([x("cx"), x("cy"), x("cz")], -1) if "cx" in src.extra else self.P
        self.cut, self.mar, self.ao, self.pc = x("cut"), x("mar"), x("ao", 1.0), x("pc").astype(int)
        self.broken = "cx" in src.extra
        self.fw = None  # weights taken over from somebody else (teeth in a broken jaw)
        self.mesh = None


def collect():
    P = pickle.load(open(X / "low_intact.pkl", "rb"))
    B, M = pickle.load(open(X / "low_broken.pkl", "rb"))
    out = {}

    def put(mesh, b):
        b.mesh = mesh
        out.setdefault(mesh, []).append(b)
        return b
    up = lambda k: P[k].co[:, 2].mean() > 1.529
    for key, p in P.items():
        g = group(key)
        if g == "tooth":
            put("skull" if up(key) else "jaw", Bone(key, p))
        elif key.startswith(PAIRED):
            for s in "lr":
                put(g if g == "clavicles" else g + "_" + s, Bone(key, p, s))
        else:
            put(g, Bone(key, p))
    # the broken ones
    for s in "lr":
        put("humerus_%s_broken" % s, Bone("humerus", B["humerus_broken"], s))
        put("femur_%s_broken" % s, Bone("femur", B["femur_broken"], s))
        for i, k in enumerate(("radius", "ulna")):
            put("forearm_%s_broken" % s, Bone(k, B["forearm_broken"], s, el=i))
        for i, k in enumerate(("tibia", "fibula")):
            put("shin_%s_broken" % s, Bone(k, B["shin_broken"], s, el=i))
        put("shin_%s_broken" % s, Bone("patella", P["patella"], s))
    for key, p in P.items():
        if group(key) == "ribcage" and key not in ("rib_l_05", "rib_l_06", "rib_l_07", "rib_l_08"):
            put("ribcage_broken", Bone(key, p))
    for i in range(4):
        put("ribcage_broken", Bone("rib_l_%02d" % (i + 5), B["ribs_broken"], el=i))
    put("skull_broken", Bone("skull", B["skull_broken"]))
    put("jaw_broken", Bone("mandible", B["jaw_broken"]))
    # teeth go with the piece of bone they sit in; two of the lower ones are on their way out
    for key, p in P.items():
        if group(key) != "tooth":
            continue
        nm = "skull_broken" if up(key) else "jaw_broken"
        src = B[nm]
        C = np.stack([src.extra[k] for k in ("cx", "cy", "cz")], -1)
        root = p.co[np.argsort(p.co[:, 2] * (-1 if up(key) else 1))[:12]]
        d, j = cKDTree(C).query(root, 5)
        pc = int(np.bincount(src.extra["pc"][j.ravel()].astype(int)).argmax())
        R, t = M[nm][pc]  # lying -> closed
        b = Bone(key, p)
        b.C = p.co
        b.P = (p.co - t) @ R
        b.broken = True
        put(nm, b)
    lost = sorted((b for b in out["jaw_broken"] if b.key.startswith("tooth")), key=lambda b: min(np.linalg.norm(b.P.mean(0) - q) for q in [FRACTURE_JAW(B, M)]))[:2]
    rng = np.random.default_rng(4)
    for i, b in enumerate(lost):
        c = b.P.mean(0)
        ax = norm(rng.normal(size=3))
        a = np.radians((48, -70)[i])
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        R = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
        b.P = (b.P - c) @ R.T + c + np.array([(-0.003, 0.0090, 0.0065), (-0.006, 0.0060, 0.0115)][i])
    return out


def FRACTURE_JAW(B, M):
    """Top of the fracture beside the chin; the other one runs through the branch at the back."""
    p = B["jaw_broken"]
    q = p.co[p.extra["cut"] > 0.5]
    q = q[q[:, 1] > 0.5 * (q[:, 1].min() + q[:, 1].max())]
    return q.mean(0) + [0, 0, 0.012]


# ---------------------------------------------------------------- keeps the bones under the skin
class Tuck:
    """Bones that would come out of somebody are pushed in, their surroundings go along."""

    def __init__(self, who, bones):
        self.G = {}
        for g in {(b.mesh.split("_")[0], b.side) for b in bones}:
            bs = [b for b in bones if (b.mesh.split("_")[0], b.side) == g]
            Y = [place(who.F, b.key, b.C, b.side) for b in bs]
            mar = np.concatenate([np.full(len(y), DEEP[group(b.key)]) for y, b in zip(Y, bs)])
            Y0 = np.concatenate(Y)
            Y1 = Y0.copy()
            t = cKDTree(Y0)
            cap = {"hand": 0.010, "foot": 0.016, "skull": 0.013, "jaw": 0.013}.get(g[0], 0.022)
            r = {"hand": 0.010, "foot": 0.013, "skull": 0.020, "jaw": 0.014}.get(g[0], 0.022)
            d, j = t.query(Y0, 40, distance_upper_bound=r * 2)
            j = np.minimum(j, len(Y0) - 1)
            k = np.where(np.isfinite(d), np.exp(-(np.minimum(d, 1) / r) ** 2), 0)
            worst = None
            still = np.concatenate([np.full(len(y), b.key.startswith("tooth")) for y, b in zip(Y, bs)])  # teeth are where the player's own teeth are
            for it in range(14):
                h, m = who.depth(Y1)
                h = np.where(still, -1.0, h)
                need = np.clip(h + mar, 0, 0.012)
                if worst is None:
                    worst = (h + mar).max()
                if need.max() < 0.0004:
                    break
                v = -m * need[:, None]
                w = need > 0
                s = np.einsum("nk,nkc->nc", k * w[j], v[j]) / np.maximum((k * w[j]).sum(1), 1e-9)[:, None]  # what the neighbours need
                f = (k * w[j]).max(1)
                D = Y1 + s * np.where(w, 1.0, 0.8 * f)[:, None] - Y0
                D = D * np.minimum(1, cap / np.maximum(np.linalg.norm(D, axis=1), 1e-9))[:, None]
                Y1 = Y0 + D
            h = np.where(still, -1.0, who.depth(Y1)[0])
            self.G[g] = (t, Y1 - Y0, worst, float((h + mar).max()), float(np.linalg.norm(Y1 - Y0, axis=1).max()))

    def __call__(self, b, Y):
        t, D = self.G[b.mesh.split("_")[0], b.side][:2]
        d, j = t.query(Y, 6)
        w = 1 / (d + 0.0008) ** 2
        return Y + np.einsum("nk,nkc->nc", w / w.sum(1, keepdims=True), D[j])


# ---------------------------------------------------------------- surface
def normals(b, who, tri, cls, vid, base_place):
    """Smooth normals of the dense bone at each of the split vertices, turned into the rest pose."""
    global _DENSE
    key = b.key if not b.broken or b.key.startswith("tooth") else {"skull": "skull_broken", "mandible": "jaw_broken", "humerus": "humerus_broken", "femur": "femur_broken", "radius": "forearm_broken", "ulna": "forearm_broken",
                                                                     "tibia": "shin_broken", "fibula": "shin_broken"}.get(b.key, "ribs_broken")
    if key not in _DENSE:
        d = dense(key)
        d.uv = np.zeros((len(d.lv), 2))
        _DENSE[key] = HighPart(d)
    H = _DENSE[key]
    src = b.C if b.key.startswith("tooth") else b.P
    n = np.zeros((len(vid), 3))
    q = src[b.tri]
    fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    for k in range(3):
        np.add.at(n, tri[:, k], fn)
    n = norm(n)
    p = src[vid]
    i, w, _ = H.lookup(p, n, 24, 0.05)
    m = H.normal(i, w)
    m = np.where((np.sum(m * n, -1) < 0.3)[:, None], n, m)
    m = norm(m + 0.25 * n)
    e = 2e-4
    Jm = np.stack([(base_place(p + e * a) - base_place(p - e * a)) / (2 * e) for a in np.eye(3)], -1)
    return norm(np.einsum("nji,nj->ni", np.linalg.inv(Jm), m))


_DENSE = {}
BONE, ENAMEL, GRISTLE = np.array([0.88, 0.875, 0.86]), np.array([1.0, 1.0, 0.985]), np.array([0.70, 0.80, 0.86])


def surface(b, who, Y):
    """Splits vertices where the texture or the fracture has an edge. Returns the arrays of the piece."""
    fresh = b.cut[b.tri].mean(1) > 0.5 if b.broken else np.zeros(len(b.tri), bool)
    q = b.C[b.tri]
    fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    axis = np.abs(fn).argmax(1)
    key = b.tri * 6 + (fresh * 3 + axis)[:, None]
    u, inv = np.unique(key, return_inverse=True)
    tri = inv.reshape(-1, 3)
    vid, cls, ax = u // 6, (u % 6) // 3, (u % 6) % 3
    c = b.C[vid]
    uv = np.stack([np.where(ax == 0, c[:, 1], c[:, 0]), np.where(ax == 2, c[:, 1], c[:, 2])], -1) / TILE
    pl = lambda Q: place(who.F, b.key, Q, b.side)
    base = (lambda Q: pl(Q)) if not b.key.startswith("tooth") else pl
    no = normals(b, who, tri, cls, vid, base)
    if b.side == "r":
        tri = tri[:, ::-1]
    y = Y[vid]
    # tangents
    p, t = y[tri], uv[tri]
    e1, e2, d1, d2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(np.abs(r) < 1e-12, 1e-12, r)[:, None]
    T, B = np.zeros_like(y), np.zeros_like(y)
    ar = np.linalg.norm(np.cross(e1, e2), axis=1)[:, None]
    for k in range(3):
        np.add.at(T, tri[:, k], norm((e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r) * ar)
        np.add.at(B, tri[:, k], norm((e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r) * ar)
    T = T - np.sum(T * no, -1, keepdims=True) * no
    bad = np.linalg.norm(T, axis=1) < 1e-9
    T[bad] = np.cross(no[bad], [0.3, 0.5, 0.8])
    T = norm(T)
    sg = np.where(np.sum(np.cross(no, T) * B, -1) < 0, -1.0, 1.0)
    ta = np.concatenate([T, sg[:, None]], 1)
    # colour
    ao = b.ao[vid].clip(0, 1)
    k = group(b.key)
    tone = ENAMEL if k == "tooth" else GRISTLE if b.key.startswith(("cart", "disc")) else BONE
    n1, n2 = noise.fbm(c, 38.0, 3, seed=5), noise.fbm(c, 9.0, 2, seed=9)
    col = tone * (1 + 0.10 * n1[:, None] + 0.07 * n2[:, None] * np.array([0.6, 1.0, 1.7]))
    if k == "tooth":  # root: yellower
        z = c[:, 2]
        t = (z - z.min()) / max(np.ptp(z), 1e-6)
        t = 1 - t if c[:, 2].mean() < 1.529 else t
        col = col * (1 - smoothstep(0.35, 0.7, t)[:, None] * np.array([0.10, 0.17, 0.32]))
    dark = (1 - ao) ** 1.3
    col = col * (1 - dark[:, None] * np.array([0.62, 0.76, 0.84]))
    red = np.zeros(len(vid))
    if b.broken and not b.key.startswith("tooth") and (b.cut > 0.5).any():
        d = cKDTree(b.C[b.cut > 0.5]).query(c)[0]
        red = np.where(cls == 1, 1.0, 0.0)
        smear = np.exp(-(d / 0.007) ** 2) * (0.55 + 0.45 * np.clip(1.5 * noise.fbm(c, 160.0, 3, seed=21) + 0.4, 0, 1)) * (cls == 0)
        col = col * (1 - smear[:, None] * np.array([0.35, 0.80, 0.84]))
        spongy = 0.5 + 0.5 * noise.fbm(c, 420.0, 2, seed=31)
        raw = np.array([0.52, 0.115, 0.080]) * (0.75 + 0.5 * spongy[:, None])
        m = b.mar[vid].clip(0, 1)[:, None]
        raw = raw * (1 - m) + np.array([0.24, 0.030, 0.024]) * m
        rim = smoothstep(0.55, 0.95, b.cut[vid])[:, None]  # the hard outer layer stays pale at the edge
        raw = raw * (0.35 + 0.65 * rim) + np.array([0.62, 0.42, 0.34]) * (1 - rim) * 0.65
        col = np.where((cls == 1)[:, None], raw, col)
        red = np.maximum(red, 0.6 * smear)
    return dict(co=y, no=no, uv=uv, ta=ta, tri=tri, col=col.clip(0, 1), uv2=np.stack([red, ao], -1), vid=vid)


# ---------------------------------------------------------------- tiling texture
def textures(size=1024, seed=3):
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(size)[:, None], np.fft.fftfreq(size)[None]

    def soft(su, sv=None, s=None):
        """Smooth noise that repeats, unit spread; su, sv: size of the blobs in pixels across and along the bone."""
        sv = su if sv is None else sv
        w = np.fft.fft2((r if s is None else np.random.default_rng(s)).normal(size=(size, size)))
        v = np.fft.ifft2(w * np.exp(-2 * np.pi ** 2 * ((fx * su) ** 2 + (fy * sv) ** 2))).real
        return (v - v.mean()) / v.std()
    big, mid, fine, grit = soft(70), soft(20), soft(5), soft(1.1)
    fibre = 0.6 * soft(1.5, 34) + 0.4 * soft(3.2, 60)
    # pores: small pits with a soft rim, wrapped round
    pits = np.zeros((size, size))
    n = 5200
    px, py, pr = r.random(n) * size, r.random(n) * size, 0.7 + 1.5 * r.random(n) ** 3
    herd = soft(34, 55)  # they come in crowds
    keep = r.random(n) < smoothstep(-0.2, 1.6, herd[py.astype(int), px.astype(int)]) + 0.06
    px, py, pr = px[keep], py[keep], pr[keep]
    for x, y, q in zip(px, py, pr):
        k = int(np.ceil(q * 3))
        a = np.arange(-k, k + 1)
        g = np.exp(-(((a[None] - (x % 1)) / q) ** 2 + ((a[:, None] - (y % 1)) / (q * 1.7)) ** 2))
        ix, iy = (int(x) + a) % size, (int(y) + a) % size
        pits[np.ix_(iy, ix)] = np.maximum(pits[np.ix_(iy, ix)], g)
    pits = pits * np.clip(0.75 + 0.35 * mid, 0.15, 1)
    crack = np.clip(1 - np.abs(soft(26, 60) + 0.18 * soft(6, 9)) / 0.030, 0, 1) * smoothstep(0.7, 1.5, soft(90))
    h = 0.030 * fibre + 0.050 * mid * 0.5 + 0.018 * fine + 0.008 * grit - 0.13 * pits - 0.10 * crack  # mm
    mm = TILE * 1000 / size
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * mm), (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * mm)  # rows run down, v runs up
    nor = norm(np.stack([-gx * 0.75, -gy * 0.75, np.ones_like(gx)], -1))
    stain = smoothstep(-0.9, 3.0, 0.8 * big + 0.55 * mid + 0.35 * fine + 0.35 * fibre)
    c = np.array([0.790, 0.728, 0.600]) * (1 + 0.026 * mid + 0.034 * fibre + 0.020 * fine)[..., None]
    c = c * (1 - 0.30 * stain[..., None] * np.array([0.50, 0.80, 1.20]))
    c = c * (1 - 0.55 * np.clip(pits, 0, 1)[..., None] * np.array([0.8, 1.0, 1.15])) * (1 - 0.5 * crack[..., None])
    rough = np.clip(0.50 + 0.05 * mid + 0.08 * stain + 0.04 * fibre + 0.20 * pits, 0.3, 0.9)
    occ = np.clip(1 - 0.5 * pits - 0.4 * crack, 0, 1)
    atlas.save_jpg(OUT_HUMANS / "xray_skeleton_bone_diff.jpg", atlas.to_srgb(c.clip(0, 1)))
    atlas.save_png(OUT_HUMANS / "xray_skeleton_bone_nor.png", atlas.encode_normal(nor))
    atlas.save_jpg(OUT_HUMANS / "xray_skeleton_bone_arm.jpg", np.stack([occ, rough, 0 * rough], -1))
    print("texture: %d px, albedo %s, repeats every %.1f cm" % (size, np.round(c.mean((0, 1)), 2), TILE * 100))


# ---------------------------------------------------------------- the file
FOCUS = {"skull": "Head", "jaw": "Jaw", "ribcage": "Chest", "humerus": "UpperArm", "forearm": "LowerArm", "femur": "UpperLeg", "shin": "LowerLeg"}
NOTES = ("A real human skeleton on the same 56 bones as every player, so any clip and any player's Skeleton3D can carry it: move the MeshInstance3D nodes under the player's Skeleton3D (the skins bind by bone name). "
         "Then set the blend shape fit_<player id> to 1 on every mesh: it brings the bones to that body's proportions and keeps them under his skin (without it they have the size of the library's body). "
         "Each mesh that can break has a twin <name>_broken with the same fit shapes; hide one and show the other. The twin also has the blend shape 'closed': 1 = all pieces back in place, 0 = displaced; "
         "tween it from 1 to 0 (0.05 to 0.15 s, or slowly in slow motion) and the bone breaks before your eyes. shin_*_broken includes the kneecap, ribcage_broken has ribs 5 to 8 of the left side broken, jaw_broken two teeth on their way out, skull_broken the left temple, cheekbone and nose. "
         "COLOR_0 (linear) is a tint to multiply with the albedo (hollows, gristle, teeth, blood round the fracture); set vertex_color_use_as_albedo, leave vertex_color_is_srgb off. TEXCOORD_1 = (fresh fracture 0..1, openness of the hollows 0..1), for a glow or a rim shader. "
         "The texture repeats, there is no baked atlas. break_point_of: per player the middle of the fracture in the axes of the named bone, in real metres (get_bone_global_pose(bone) * point, no scaling); break_point: the same for the library's body. look_from: direction from there to a good camera place, in the same axes.")


def limit(W, k=4):
    j = np.argsort(-W, 1, kind="stable")[:, :k]
    w = np.take_along_axis(W, j, 1)
    w = np.where(w < 0.01, 0, w)
    w = w / w.sum(1, keepdims=True)
    return np.where(w > 0, j, 0), w


def main(ids=()):
    global VERT
    t0 = time.time()
    G = collect()
    W_ = people()
    if ids:
        W_ = [w for w in W_ if w.id == "library" or w.id in ids]
    lib = W_[0]
    VERT = [place(lib.F, "vert_%02d" % i, bp.bone("vertebrae", k=i).co)[:, 2].mean() for i in range(24)]
    whole = [b for m, bs in G.items() if not m.endswith("_broken") for b in bs]
    print("%d meshes, %d pieces, %d people, %.0fs" % (len(G), sum(map(len, G.values())), len(W_), time.time() - t0), flush=True)
    tuck = {}
    for w in W_:
        tuck[w.id] = Tuck(w, whole)
        o = {("%s_%s" % g if g[1] else g[0]): v for g, v in tuck[w.id].G.items()}
        print("%-12s" % w.id, " ".join("%s %.0f>%.1f" % (k, v[2] * 1000, v[3] * 1000) for k, v in sorted(o.items()) if v[2] > 0.0005), "| moved most %.0f mm" % (1000 * max(v[4] for v in o.values())), flush=True)
    out = glb.Writer("rig")
    sid = out.skeleton(list(N), list(skel.HERO_PARENT), CR, anim.CJ)
    info, tris, dump = {}, 0, {}
    for mesh, bs in G.items():
        S, WT, FT, CL = [], [], {w.id: [] for w in W_[1:]}, []
        n = 0
        for b in bs:
            closed = tuck["library"](b, place(lib.F, b.key, b.C, b.side))
            Y = closed + (place(lib.F, b.key, b.P, b.side) - place(lib.F, b.key, b.C, b.side)) if b.broken else closed
            if b.broken and b.key.startswith("tooth"):
                Y = closed + (lib.F.skull(b.P) - lib.F.skull(b.C))
            s = surface(b, lib, Y)
            v = s["vid"]
            w = weights(b.key, b.side, b.C, closed)
            for h in W_[1:]:
                y = tuck[h.id](b, place(h.F, b.key, b.C, b.side))
                FT[h.id].append((y - closed - w @ (h.J - lib.J))[v])
            CL.append((closed - Y)[v])
            WT.append(w[v])
            s["tri"] = s["tri"] + n
            n += len(v)
            S.append(s)
        cat = lambda k: np.concatenate([s[k] for s in S])
        j, w = limit(np.concatenate(WT))
        morphs = [("fit_" + i, np.concatenate(d), None) for i, d in FT.items()]
        bk = mesh.endswith("_broken")
        if bk:
            morphs.append(("closed", np.concatenate(CL), None))
        out.mesh(mesh, [dict(co=cat("co"), no=cat("no"), uv=cat("uv"), uv2=cat("uv2"), col=cat("col"), ta=cat("ta"), tri=cat("tri"), joints=j, weights=w, material="bone", morphs=morphs)], sid)
        t = len(cat("tri"))
        tris += t
        d = dict(triangles=t, bones=[N[i] for i in np.unique(j[w > 0])])
        g = mesh.split("_")
        if bk:
            d["intact"] = mesh[:-7]
            bone = (SIDE.get(g[1], "") if g[1] in SIDE else "") + FOCUS[g[0]]
            f = cat("uv2")[:, 0] > 0.9
            mid = lambda X: 0.5 * (X[f].min(0) + X[f].max(0)) if mesh != "jaw_broken" else X[f].mean(0)
            i = I[bone]
            q = CR[i].T @ (mid(cat("co")) - CJ[i])
            WW = np.concatenate(WT)
            own = {h.id: CR[i].T @ (mid(cat("co") + np.concatenate(FT[h.id]) + WW @ (h.J - lib.J)) - h.J[i]) for h in W_[1:]}
            to = norm({"skull": (-0.8, 0.75, 0.15), "jaw": (-0.45, 1.0, 0.1), "ribcage": (-0.8, 0.8, 0.1)}.get(g[0], (0, 1.0, 0.15)))
            to = CR[i].T @ (to * ([-1, 1, 1] if g[1] == "r" else [1, 1, 1]))
            d.update(bone=bone, break_point=[round(float(x), 4) for x in q], break_point_of={k: [round(float(x), 4) for x in v] for k, v in own.items()}, look_from=[round(float(x), 3) for x in to], size_m=round(float(np.linalg.norm(np.ptp(cat("co")[f], axis=0))), 3))
        elif any(m.startswith(mesh + "_broken") for m in G):
            d["broken"] = mesh + "_broken"
        info[mesh] = d
        dump[mesh] = dict(co=cat("co"), tri=cat("tri"), col=cat("col"), no=cat("no"), W=np.concatenate(WT), morphs={k: v for k, v, _ in morphs})
    out.save(OUT_HUMANS / "xray_skeleton.glb")
    js = dict(materials={"bone": dict(diff="xray_skeleton_bone_diff.jpg", nor="xray_skeleton_bone_nor.png", arm="xray_skeleton_bone_arm.jpg", alpha="opaque", double_sided=False, kind="bone", vertex_color=True)},
              height_m=1.73, hips_height_m=round(float(CJ[I["Hips"]][2]), 4), bones=len(N), triangles=tris, credit="BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution 4.0 International", notes=NOTES, meshes=info)
    json.dump(js, open(OUT_HUMANS / "xray_skeleton.json", "w", encoding="utf-8"), indent=1)
    pickle.dump(dict(meshes=dump, J={w.id: w.J for w in W_}), open(X / "built.pkl", "wb"), protocol=4)
    print("%d meshes, %d triangles (whole %d), %.1f MB, %.0fs" % (len(G), tris, sum(v["triangles"] for k, v in info.items() if not k.endswith("_broken")), (OUT_HUMANS / "xray_skeleton.glb").stat().st_size / 1e6, time.time() - t0))


if __name__ == "__main__":
    if "textures" in sys.argv[1:] or not (OUT_HUMANS / "xray_skeleton_bone_diff.jpg").exists():
        textures()
    if sys.argv[1:] != ["textures"]:
        main()
