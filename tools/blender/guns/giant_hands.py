"""The hand that comes down from the sky, in two poses: `point` (index finger straight down) and `flat` (a slap).

Everything is measured in millimetres on an ordinary right hand and sculpted as a distance field; the fingers use
the skin of finger.py. Hand space: +X little finger side, +Y towards the fingertips, +Z back of the hand, the palm
rests on z = 0. The two poses only differ in their joint angles, so they belong to the same person.

blender -b --factory-startup -P giant_hands.py -- [draft] [point|flat]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
import finger as fg  # noqa: E402
import sdf  # noqa: E402

BIG = 6.0 / fg.LEN                 # metres per millimetre: the scale of the finger in projectiles.glb
W0 = np.array((1.0, -74.0, 16.0))  # wrist
MID = np.array((0.0, -14.0, 0.0))  # middle of the palm on its underside
CUT = 246.0                        # the arm ends here, measured from the wrist, inside the sleeve
S1, S2 = 25.7, 49.0                # joints of finger.py, measured from the tip
UP, FWD, SIDE = np.array((0, 0, 1.0)), np.array((0, 1.0, 0)), np.array((1.0, 0, 0))

#            knuckle (x, y, z)     size  width  spread (degrees)
BONES = {"index": ((-28.0, 25.0, 13.0), 1.00, 1.00, -6.0), "middle": ((-5.5, 30.0, 14.0), 1.09, 1.02, -0.5),
         "ring": ((15.5, 25.0, 13.0), 1.02, 0.96, 5.0), "little": ((34.0, 11.0, 11.0), 0.82, 0.86, 13.0)}


# --------------------------------------------------------------------------------------------------------------
# building blocks
# --------------------------------------------------------------------------------------------------------------
def nail_edge(x, s, grow=0.0):
    """Outline of a broad, short nail with a round root; negative on the nail. Takes the place of finger.py's."""
    w = 5.7 + grow
    return sdf.smax(np.abs(x) - w, (s - (13.0 + grow - 3.4 * (x / w) ** 2)) * 0.82, 1.4)


def plate(p, bend=1.0, t=0.6):
    """Distance to the nail itself: like the one of finger.py with its corners cut rounder."""
    x, s = p[:, 0], p[:, 2]
    y = p[:, 1] - fg._curl(s, bend)
    yc = np.interp(s, [-1.0, fg.N0, 3.0, 8.0, fg.N1 + 1], [-3.3, -4.05, -4.85, -5.32, -5.35]) + x * x / 14.8
    free = (fg.N0 + 0.1 + 3.3 * (np.abs(x) / 5.7) ** 2.6) - s
    return sdf.smax(sdf.smax(np.abs(y - yc - t / 2) - t / 2, nail_edge(x, s, 0.8), 0.15), free, 0.3)


fg._nail_edge = nail_edge


def blend(a, b, r):
    """smin with a radius that changes from point to point."""
    r = np.maximum(r, 0.05)
    h = np.clip(0.5 + 0.5 * (b - a) / r, 0, 1)
    return b * (1 - h) + a * h - r * h * (1 - h)


class Digit:
    """A finger as straight pieces between joints. pts and nails (back directions) run from the tip to the knuckle."""

    def __init__(self, pts, backs, marks, u=1.0, w=1.0, bend=0.0, wrinkles=1.0, over=6.0, fist=False, end=None):
        self.pts = [np.asarray(p, float) for p in pts]
        self.marks = [m * u for m in marks]
        self.u, self.w, self.bend, self.wr, self.over, self.fist, self.end = u, w, bend, wrinkles, over, fist, end
        self.fr = []
        for i in range(len(pts) - 1):
            a = unit(self.pts[i] - self.pts[i + 1])
            b = np.asarray(backs[i], float)
            b = unit(b - a * float(b @ a))
            ln = np.linalg.norm(self.pts[i] - self.pts[i + 1])
            self.fr.append((a, b, np.cross(a, b), (self.marks[i + 1] - self.marks[i]) / ln))

    def local(self, p, i):
        """Coordinates of finger.py (x across, y palm side, s from the tip) for piece i."""
        a, b, l, k_ = self.fr[i]
        q = p - self.pts[i]
        u = self.u
        return np.stack([q @ l / (u * self.w), -(q @ b) / u, (self.marks[i] - (q @ a) * k_) / u], 1)

    def along(self, p):
        """0 at the tip, 1 at the knuckle."""
        best, t = np.full(len(p), 1e9), np.zeros(len(p))
        for i, (a, b) in enumerate(zip(self.pts, self.pts[1:])):
            q = np.clip(((p - a) @ (b - a)) / float((b - a) @ (b - a)), 0, 1)
            d = np.linalg.norm(p - a - q[:, None] * (b - a), axis=1)
            m = d < best
            best[m], t[m] = d[m], (self.marks[i] + q[m] * (self.marks[i + 1] - self.marks[i])) / self.marks[-1]
        return t

    def skin(self, p):
        """Distance to the finger; a cheap stand-in far away."""
        far = np.full(len(p), 1e9)
        for a, b in zip(self.pts, self.pts[1:]):
            far = np.minimum(far, sdf.capsule(p, a, b, 7.0 * self.u))
        d = far.copy()
        m = far < 9.0
        if not m.any():
            return d
        q = p[m]
        n = len(self.fr)
        out = None
        for i in range(n):
            c = self.local(q, i)
            e = fg.skin(c, self.bend, self.wr if n == 1 else self.wr * 0.55, i == 0) * self.u * min(1.0, self.w)
            s = c[:, 2] * self.u
            if i > 0:
                e = sdf.smax(e, self.marks[i] - self.over - s, 3.0)
            if i < n - 1:
                e = sdf.smax(e, s - self.marks[i + 1] - self.over, 3.0)
            elif self.end is not None:
                e = sdf.smax(e, s - self.marks[-1] - self.end, 8.0)
            out = e if out is None else sdf.smin(out, e, 1.6)
        # rounded outside of every bend
        for i in range(1, n):
            back = unit(self.fr[i - 1][1] + self.fr[i][1])
            out = sdf.smin(out, sdf.ball(q, self.pts[i] + back * 0.4 * self.u, (7.3 if i == 1 else 8.8) * self.u * self.w), 3.5)
        if self.fist:       # flesh squeezed together inside the bend
            o, l = self.pts[2], self.fr[1][2]
            ey = unit(self.pts[1] - o)
            ex = unit(np.cross(l, ey))
            flatp = lambda w: np.stack([(w - o) @ ex, (w - o) @ ey], -1)
            poly = [flatp(w) for w in (self.pts[2], self.pts[1], self.pts[0], lerp(self.pts[2], self.pts[3], 0.72))]
            m0, m1 = lerp(self.pts[1], self.pts[2], 0.15), lerp(self.pts[1], self.pts[2], 0.85)
            out = sdf.smin(out, sdf.capsule(q, m0, m1, 8.1 * self.u * self.w, 8.7 * self.u * self.w), 2.5)
            slab = sdf.smax(k.sd_poly(flatp(q), np.array(poly)) - 1.0, np.abs((q - o) @ l) - 6.9 * self.u * self.w, 5.0)
            out = sdf.smin(out, slab, 2.5)
        d[m] = out
        return d

    def nail(self, p):
        return plate(self.local(p, 0), self.bend) * self.u

    def nail_mesh(self, tris, vox=0.30):
        a, b, l, _ = self.fr[0]
        u = self.u
        fn = lambda q: plate(q / (u * self.w, u, u), self.bend) * u
        g = sdf.surface(fn, (-8 * u, -9 * u, -2 * u), (8 * u, 6 * u, 16 * u), vox * u, tris, "nail", 60.0, 0)
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = l, -b, -a, self.pts[0]
        n = [q @ m[:3, :3].T for q in g.n]
        g = g.xf(m)
        g.n = n
        if np.linalg.det(m[:3, :3]) < 0:
            fn_, _ = g.normals()
            bad = sum(float(f @ q[0]) < 0 for f, q in zip(fn_, g.n))
            if bad > len(g.f) / 2:
                g.f, g.n = [q[::-1] for q in g.f], [q[::-1] for q in g.n]
        return g


def straight(name, lift=0.0, bend=0.6, wrinkles=1.0):
    """Finger lying flat; lift raises its tip in degrees."""
    m, u, w, sp = BONES[name]
    m = np.array(m)
    c, s = math.cos(rad(sp)), math.sin(rad(sp))
    a = np.array((s, c, 0.0)) * math.cos(rad(lift)) + UP * math.sin(rad(lift))
    b = UP * math.cos(rad(lift)) - np.array((s, c, 0.0)) * math.sin(rad(lift))
    ln = 94.0 * u
    return Digit([m + a * ln, m], [b], [0.0, 94.0], u, w, bend, wrinkles)


def curled(name, f1, f2, f3, sp=None):
    """Finger folded by the angles of its three joints."""
    m, u, w, s0 = BONES[name]
    sp = s0 * 0.25 if sp is None else sp
    a0 = np.array((math.sin(rad(sp)), math.cos(rad(sp)), 0.0))
    ax = lambda f: a0 * math.cos(rad(f)) - UP * math.sin(rad(f))
    bk = lambda f: UP * math.cos(rad(f)) + a0 * math.sin(rad(f))
    j0 = np.array(m)
    j1 = j0 + ax(f1) * 45.0 * u
    j2 = j1 + ax(f1 + f2) * (S2 - S1) * u
    j3 = j2 + ax(f1 + f2 + f3) * S1 * u
    return Digit([j3, j2, j1, j0], [bk(f1 + f2 + f3), bk(f1 + f2), bk(f1)], [0.0, S1, S2, 94.0], u, w, 0.35, 0.8, 5.0, True)


def polydist(p, pts, dims=(0, 1)):
    """Distance in a plane (or in space) to a polyline."""
    d = np.full(len(p), 1e9)
    q = p[:, list(dims)]
    pts = np.asarray(pts, float)
    for a, b in zip(pts, pts[1:]):
        ab = b - a
        t = np.clip(((q - a) @ ab) / float(ab @ ab), 0, 1)
        d = np.minimum(d, np.linalg.norm(q - a - t[:, None] * ab, axis=1))
    return d


# main lines of the palm, seen from below: (x, y)
LINES = [(catmull([(45, 2), (32, 1), (14, 6), (-2, 14), (-13, 25)], 4), 1.35), (catmull([(-41, 8), (-27, 1), (-8, -7), (12, -17), (27, -30)], 4), 1.25),
         (catmull([(-41, 6), (-25, -4), (-11, -18), (-7, -36), (-10, -52), (-15, -65)], 4), 1.45), (catmull([(2, -60), (0, -39), (-1, -22), (-3, -3)], 4), 0.6)]
# veins on the back: (x, y)
VEINS = [catmull([(-15, 12), (-13, -4), (-6, -20), (-9, -42), (-15, -66), (-19, -90)], 4), catmull([(5, 14), (7, -6), (-6, -20)], 4), catmull([(25, 10), (23, -10), (13, -27), (12, -48), (18, -70), (21, -96)], 4),
         catmull([(7, -6), (15, -18), (13, -27)], 4)]


class Hand:
    def __init__(self, pose):
        self.pose = pose
        self.flat = pose == "flat"
        self.smooth = False
        if self.flat:
            self.dig = {"index": straight("index", -4.1, 0.35), "middle": straight("middle", -4.4, 0.30), "ring": straight("ring", -4.0, 0.40), "little": straight("little", -3.4, 0.45)}
            tip, ip, mcp = np.array((-82.0, 19.0, 9.5)), np.array((-66.0, -6.0, 12.0)), np.array((-47.0, -34.0, 13.5))
            back = [(-0.62, 0.0, 0.80), (-0.55, 0.0, 0.84)]
            self.arm = unit(np.array((0.03, -math.cos(rad(45)), math.sin(rad(45)))))
        else:
            self.dig = {"index": straight("index", 0.5, 0.45, 1.1), "middle": curled("middle", 84, 104, 66), "ring": curled("ring", 89, 104, 66), "little": curled("little", 91, 100, 64)}
            tip, ip, mcp = np.array((-5.0, 19.0, -51.5)), np.array((-32.0, 5.0, -39.0)), np.array((-35.0, -25.0, -17.0))
            back = [(-0.40, 0.15, -1.0), (-0.95, 0.1, -0.50)]
            self.arm = unit(np.array((0.05, -math.cos(rad(13)), math.sin(rad(13)))))
        self.cmc = np.array((-20.0, -62.0, 11.0))
        self.mcp = mcp
        self.dig["thumb"] = Digit([tip, ip, mcp], back, [0.0, 25.5, 56.0], 1.17, 1.14, 0.30, 0.9, 7.0, False, 4.0)
        # forearm frame: from the wrist outwards
        a = self.arm
        self.ax = unit(SIDE - a * float(SIDE @ a))
        self.az = np.cross(self.ax, -a)
        if self.az @ UP < 0 and not self.flat:
            self.az = -self.az
        if self.flat and self.az[1] < 0:
            self.az = -self.az
        self.w = pchip([(-40, 23.0), (-20, 27.0), (0, 28.8), (14, 29.8), (30, 28.8), (60, 29.0), (100, 32.5), (150, 38.5), (200, 43.0), (260, 46.0), (330, 47.0)])
        self.back = pchip([(-40, 7.0), (-20, 12.5), (0, 16.8), (14, 18.6), (30, 19.0), (60, 21.0), (100, 24.5), (150, 29.0), (200, 32.0), (260, 34.0), (330, 35.0)])
        self.palm = pchip([(-40, 12.0), (-20, 17.0), (0, 18.6), (14, 19.0), (30, 19.5), (60, 21.5), (100, 26.0), (150, 32.0), (200, 36.0), (260, 38.0), (330, 39.0)])
        self.start = -14.0 if self.flat else -34.0

    # ---- forearm ---------------------------------------------------------------------------------------------
    def arm_space(self, p):
        q = p - W0
        return q @ self.ax, q @ self.az, q @ self.arm        # across, back, distance from the wrist

    def forearm(self, p):
        x, z, s = self.arm_space(p)
        c = np.clip(s, -40, 330)
        w = self.w(c)
        h = lerp(self.palm(c), self.back(c), smoothstep(-7, 7, z))
        e = 2.25
        ov = np.clip(self.start - s, 0, None) / 12
        r = (np.abs(x / w) ** e + np.abs(z / h) ** e + ov ** e) ** (1 / e)
        d = (r - 1) * np.minimum(w, h) * 0.96
        d = sdf.smax(d, s - CUT, 4.0)
        # bump of the ulna, tendons on the inside of the wrist
        d = sdf.smin(d, np.linalg.norm(np.stack([x - 20.5, z - 11.5, (s - 14.0) * 0.75], 1), axis=1) - 8.6, 9.0)
        for tx, r_ in ((-4.0, 3.0), (3.5, 2.6)):
            t = np.hypot(x - tx, z + self.palm(c) - 1.2) - r_ * (1 - smoothstep(45, 80, s))
            d = sdf.smin(d, np.maximum(t, np.abs(s - 25) - 50), 4.0)
        if self.smooth:
            return d
        # skin folds where the wrist bends
        f = 0.9 * np.exp(-((s - 2.0 - 0.004 * x * x) / 1.1) ** 2) + 0.7 * np.exp(-((s - 9.0 - 0.003 * x * x) / 1.0) ** 2)
        d = d + f * smoothstep(0, -8, z)
        if self.flat:
            for s0, a in ((-6, 0.9), (0, 1.2), (6, 1.0)):
                d = d + a * np.exp(-((s - s0 + 0.006 * x * x) / 1.5) ** 2) * smoothstep(2, 10, z)
        return d

    # ---- palm ------------------------------------------------------------------------------------------------
    def body(self, p):
        d = None
        for name, wx, wz, r0, r1 in (("index", -14, 0, 15.0, 13.2), ("middle", -4, 1, 16.0, 13.8), ("ring", 7, 0, 15.5, 13.0), ("little", 16, -1, 14.0, 11.6)):
            m = np.array(BONES[name][0])
            c = sdf.capsule(p, W0 + (wx, 4, wz), m + (0, -4, 0), r0, r1)
            d = c if d is None else sdf.smin(d, c, 8.0)
        # ball of the thumb follows its bone, web between thumb and index finger
        cmc, mcp = self.cmc, self.mcp
        d = sdf.smin(d, sdf.capsule(p, cmc, mcp, 16.5, 12.6), 9.0)
        mid = lerp(cmc, mcp, 0.45) + np.array((7.0, 0.0, -3.0))
        d = sdf.smin(d, sdf.ellipsoid(p, mid, (15.5, 27.0, 14.5), aim_y(mcp - cmc)), 7.0)
        web = np.array(BONES["index"][0]) * 0.45 + mcp * 0.55 + np.array((4.0, -11.0, 0))
        d = sdf.smin(d, sdf.flatcapsule(p, web + (6, 9, 0), web + (8, -20, 0), 9.0, 12.0, UP if self.flat else unit(np.array((-0.6, 0, 0.8))), 0.62), 11.0)
        if not self.flat:       # the muscle that holds the thumb down fills the gap to the fist
            d = sdf.smin(d, sdf.capsule(p, (-26.0, 3.0, -10.0), (-25.0, -26.0, -11.0), 10.0, 13.0), 7.0)
        # heel of the hand
        d = sdf.smin(d, sdf.ellipsoid(p, (30.0, -34.0, 10.5), (13.5, 33.0, 13.0), R("z", -8)), 8.0)
        # pads under the knuckles
        for x, y, r in ((-17.0, 24.0, 8.6), (5.0, 27.0, 8.6), (25.0, 19.0, 8.2)):
            d = sdf.smin(d, sdf.ball(p, (x, y - 3, 8.8), r), 6.0)
        # hollow of the hand
        d = sdf.smax(d, -sdf.ellipsoid(p, (-1.0, -16.0, -11.0), (22.0, 28.0, 15.5), R("z", 14)), 9.0)
        # knuckles, tendons
        for name, r in (("index", 9.6), ("middle", 10.4), ("ring", 9.6), ("little", 8.2)):
            m = np.array(BONES[name][0])
            d = sdf.smin(d, sdf.ball(p, m + (0, 1.0, 4.6 if self.flat else 5.4), r), 5.0)
            b = np.array((lerp(m[0], W0[0], 0.66), -58.0, 28.6))
            d = sdf.smin(d, sdf.capsule(p, m + (0, -7, 11.6), b, 2.6, 1.2), 5.0)
        return d

    def creases(self, p):
        """How deep the lines of the palm cut in, in millimetres."""
        o = np.zeros(len(p))
        m = (p[:, 2] < 11) & (p[:, 1] > -72) & (p[:, 1] < 34)
        if m.any():
            q = p[m]
            v = np.zeros(len(q))
            wob = 0.5 * np.sin(q[:, 1] * 0.5) + 0.4 * np.sin(q[:, 0] * 0.37 + 1)
            for pts, dep in LINES:
                v = np.maximum(v, dep * np.exp(-((polydist(q, pts) + 0.15 * wob) / 1.15) ** 2))
            o[m] = v * smoothstep(8.0, 3.5, q[:, 2]) * smoothstep(-40, -34, q[:, 0]) * smoothstep(41, 35, q[:, 0])
        return o

    def veins(self, p):
        o = np.zeros(len(p))
        m = p[:, 2] > 20
        if m.any():
            q = p[m]
            v = np.zeros(len(q))
            for i, pts in enumerate(VEINS):
                v = np.maximum(v, np.exp(-(polydist(q, pts) / 2.0) ** 2) * (1.15 if i < 3 else 0.8))
            o[m] = v
        return o

    def groove(self, p):
        """Depth of folds and wrinkles in millimetres, negative on the skin that bulges beside them."""
        keep = {n: g.wr for n, g in self.dig.items()}
        a = self(p)
        for g in self.dig.values():
            g.wr = 0.0
        self.smooth = True
        b = self(p)
        self.smooth = False
        for n, g in self.dig.items():
            g.wr = keep[n]
        return a - b

    def __call__(self, p):
        d = self.body(p)
        far = d > 25
        if not self.smooth:
            d = d + self.creases(p) * ~far
        d = d - self.veins(p) * ~far
        d = sdf.smin(d, self.forearm(p), 16.0 if self.flat else 12.0)
        for name, g in self.dig.items():
            f = g.skin(p)
            t = g.along(p)
            if name == "thumb":
                d = blend(d, f, lerp(1.5, 11.0, smoothstep(0.62, 0.98, t)))
                continue
            root, up = g.pts[-1], unit(g.pts[-2] - g.pts[-1])
            f = sdf.smin(f, sdf.capsule(p, root, root + up * 14 * g.u, 10.8 * g.u * max(g.w, 0.95)), 2.5)
            d = blend(d, f, lerp(1.2, 6.0 if self.flat or name == "index" else 3.5, smoothstep(0.60, 0.95, t)))
        if self.flat:
            # it has just landed: whatever touches the table is pressed level with it
            d = sdf.smax(d, -p[:, 2], 2.2)
        return d


def aim_y(d):
    """Rotation whose Y axis is d."""
    y = unit(np.asarray(d, float))
    x = unit(np.cross(y, UP))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = x, y, np.cross(x, y)
    return m


# --------------------------------------------------------------------------------------------------------------
# meshing
# --------------------------------------------------------------------------------------------------------------
def sparse(fn, lo, hi, vox, mat="skin", block=6, margin=1.3):
    """Mesh a big field: only blocks near the surface are worked out in full."""
    import openvdb
    lo = np.asarray(lo, float)
    nb = [int(math.ceil((hi[i] - lo[i]) / (vox * block))) for i in range(3)]
    c = [(np.arange(n) + 0.5) * vox * block + lo[i] for i, n in enumerate(nb)]
    P = np.stack(np.meshgrid(*c, indexing="ij"), -1).reshape(-1, 3)
    d = np.concatenate([fn(P[i:i + 200000]) for i in range(0, len(P), 200000)])
    reach = vox * block * 0.5 * 1.7320508 * margin + vox * 3
    hot = np.abs(d) < reach
    band = vox * 3
    sh = [n * block for n in nb]
    vol = np.repeat(np.repeat(np.repeat(np.clip(d, -band, band).reshape(nb), block, 0), block, 1), block, 2).astype(np.float32)
    ij = np.argwhere(hot.reshape(nb))
    o = np.stack(np.meshgrid(*[np.arange(block)] * 3, indexing="ij"), -1).reshape(-1, 3)
    print("  field %s blocks, %d near the skin, %.1f M points" % (nb, len(ij), len(ij) * block ** 3 / 1e6), flush=True)
    step = 1500
    for i in range(0, len(ij), step):
        cell = (ij[i:i + step, None, :] * block + o[None]).reshape(-1, 3)
        v = np.clip(fn(lo + (cell + 0.5) * vox), -band, band)
        vol[cell[:, 0], cell[:, 1], cell[:, 2]] = v
    g = openvdb.FloatGrid(background=band)
    g.copyFromArray(vol)
    pts, quads = g.convertToQuads(0.0)
    v = lo + (np.asarray(pts, float) + 0.5) * vox
    out = Geo(v, [tuple(int(j) for j in q) for q in quads], mat, 180.0, 0)
    n, a = out.normals()
    cen = np.array([v[list(q)].mean(0) for q in out.f[::17]])
    if float(((fn(cen + n[::17] * vox) - fn(cen - n[::17] * vox)) * a[::17]).sum()) < 0:
        out.f = [q[::-1] for q in out.f]
    return out


FACTOR = 50.0       # how much the importance of a place counts when triangles are handed out


def thin(geo, tris, weight):
    """Collapse to a triangle budget; vertices with a high weight (0..1) keep more of theirs."""
    ob = k._to_object(geo, "thin")
    vg = ob.vertex_groups.new(name="keep")
    w = np.clip(weight(geo.v), 0, 1)
    for q in np.unique(np.round(w, 2)):
        ix = np.nonzero(np.round(w, 2) == q)[0]
        vg.add([int(i) for i in ix], float(q), "REPLACE")
    md = ob.modifiers.new("d", "DECIMATE")
    md.ratio = tris / geo.tris()
    md.use_collapse_triangulate = True
    md.vertex_group, md.vertex_group_factor, md.invert_vertex_group = "keep", FACTOR, True
    out = k._evaluated(ob)
    k._drop(ob)
    return Geo(out.v, out.f, geo.m[0], 180.0, 0)


def reach_of(geo):
    """Mean edge length at every vertex."""
    e = np.array([(q[i], q[i - 1]) for q in geo.f for i in range(len(q))])
    ln = np.linalg.norm(geo.v[e[:, 0]] - geo.v[e[:, 1]], axis=1)
    o, c = np.zeros(len(geo.v)), np.zeros(len(geo.v))
    for i in (0, 1):
        np.add.at(o, e[:, i], ln)
        np.add.at(c, e[:, i], 1)
    return o / np.maximum(c, 1)


def shaded(geo, fn):
    """Normals from the field, looked at as coarsely as the mesh is there."""
    e = np.clip(reach_of(geo) * 0.30, 0.35, 2.2)[:, None]
    gr = unit(np.stack([fn(geo.v + np.eye(3)[i] * e) - fn(geo.v - np.eye(3)[i] * e) for i in range(3)], 1))
    geo.n = [gr[list(q)] for q in geo.f]
    return geo


# --------------------------------------------------------------------------------------------------------------
# shirt and hair
# --------------------------------------------------------------------------------------------------------------
SLEEVE = [(232, -0.6), (213, 1.4), (207.5, 3.2), (208.2, 5.4), (216, 6.6), (213.6, 8.8), (215.2, 11.2), (223, 12.6), (246, 13.0), (261, 11.6), (263.6, 9.8), (260.4, 7.8),
          (271, 9.4), (285, 13.2), (303, 14.6), (320, 11.0), (331, -2.0), (336, -24.0)]


def sleeve(h, n=36, seed=0):
    """Rolled-up shirt sleeve round the forearm, tied off at the top. Every other column is a stripe."""
    r = np.random.RandomState(seed)
    ph = r.uniform(0, TAU, 12)
    wd = np.where(np.arange(n) % 2 == 0, 1.75, 0.95)
    th = np.r_[0, np.cumsum(wd)[:-1]] / wd.sum() * TAU
    c, sn = np.cos(th), np.sin(th)
    vs = []
    for i, (s, o) in enumerate(SLEEVE):
        roll, up = i < 5, i >= 12
        lay = 0 if roll else (2 if up else 1)
        # hem lines are never quite level
        ds = (2.6 * np.sin(th + ph[lay]) + 1.2 * np.sin(2 * th + ph[lay + 3])) * (0.35 if i == 0 else 1.0)
        amp = {0: 0.7, 1: 1.0, 2: 2.6}[lay]
        fold = amp * (np.sin(3 * th + ph[6 + lay] + s * 0.030) * 0.8 + np.sin(5 * th + ph[9 + lay] - s * 0.045) * 0.6)
        if up:
            fold = fold * smoothstep(262, 284, s) + 1.6 * np.sin(9 * th + ph[2]) * smoothstep(306, 326, s)
        if i == 0:
            fold = fold * 0
        sc = min(s, 330)
        w = h.w(np.full(n, min(sc, 262.0)))
        hh = lerp(h.palm(np.full(n, min(sc, 262.0))), h.back(np.full(n, min(sc, 262.0))), smoothstep(-0.2, 0.2, sn))
        rad_ = 1 / ((np.abs(c) / w) ** 2.25 + (np.abs(sn) / hh) ** 2.25) ** (1 / 2.25) + o + fold
        rad_ = np.maximum(rad_, 5.0)
        vs.append(W0 + h.arm * (s + ds)[:, None] + h.ax * (rad_ * c)[:, None] + h.az * (rad_ * sn)[:, None])
    m = len(vs)
    v = np.concatenate(vs + [np.array([W0 + h.arm * 335.0])])
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    f += [((m - 1) * n + j, (m - 1) * n + (j + 1) % n, m * n) for j in range(n)]
    g = Geo(v, f, "cloth", 62.0, 0.0)
    fn, ar = g.normals()
    cen = np.array([g.v[list(q)].mean(0) for q in g.f])
    q = cen[8 * n:9 * n] - W0
    q = q - (q @ h.arm)[:, None] * h.arm
    if (q * fn[8 * n:9 * n]).sum() < 0:
        g.f = [t[::-1] for t in g.f]
    stripe = np.array([j % 2 == 1 for i in range(m - 1) for j in range(n)] + [False] * n)
    # hem of the roll: a seam a little darker
    tint = np.where(stripe[:, None], (0.30, 0.42, 0.66), (0.93, 0.93, 0.92))
    return g, tint, (vs, th)


def button(h, sl, ang=62.0):
    """A shirt button on the roll, with four holes and its thread."""
    vs, th = sl
    j = int(np.argmin(np.abs(th - rad(ang % 360))))
    a, b, c = vs[7][j], vs[8][j], vs[8][(j + 1) % len(th)]
    n = unit(np.cross(c - b, a - b))
    mid = lerp(a, b, 0.55)
    q = mid - W0
    if n @ (q - h.arm * (q @ h.arm)) < 0:
        n = -n
    g = lathe([(5.9, 0.0), (5.9, 1.3), (5.2, 2.1), (4.3, 1.9), (3.7, 1.2)], 12, "nail", caps=(False, True), ang=40, wear=0)
    holes = [cyl(0.62, 0.3, 5, mat="cloth", wear=0).move(x, y, 1.32) for x in (-1.2, 1.2) for y in (-1.2, 1.2)]
    g = join(g, *holes)
    return place(g, mid - n * 0.6, n, h.arm)


def hairs(h, count=210, seed=5):
    """Hair on the forearm and a little on the fingers: one long thin triangle each."""
    r = np.random.RandomState(seed)
    P, D, L, W = [], [], [], []
    while len(P) < count:
        s, a = r.uniform(26, 205), r.uniform(-35, 215)
        if r.rand() > (0.35 + 0.65 * smoothstep(25, 90, s)) * (1.0 if 5 < a < 175 else 0.45):
            continue
        c, sn = math.cos(rad(a)), math.sin(rad(a))
        P.append(W0 + h.arm * s + h.ax * c * 60 + h.az * sn * 60)
        # it sweeps round towards the little finger side and down to the hand
        D.append(unit((-h.ax * sn + h.az * c) * -r.uniform(0.35, 1.0) - h.arm * r.uniform(0.25, 1.0)))
        L.append(r.uniform(10, 21))
        W.append(0.30)
    P, D = np.array(P), np.array(D)
    # walk inwards to the skin
    axis = W0 + h.arm * ((P - W0) @ h.arm)[:, None]
    n = unit(P - axis)
    for _ in range(12):
        P = P - n * np.clip(h.forearm(P), -8, 30)[:, None] * 0.9
    for name, g in h.dig.items():
        if name == "thumb":
            continue
        for _ in range(7):
            t = r.uniform(0.66, 0.84)
            a, b, l, _k = g.fr[-1]
            q = lerp(g.pts[-1], g.pts[-1] + a * 45 * g.u, (1 - t) * 94 / 45) + l * r.uniform(-6, 6) * g.u + b * 14
            nn = b
            for _i in range(12):
                q = q - nn * float(np.clip(h(q[None])[0], -5, 20)) * 0.9
            P, n = np.vstack([P, q]), np.vstack([n, nn])
            D = np.vstack([D, unit(a * r.uniform(0.6, 1.0) + l * r.uniform(-0.2, 0.7))])
            L.append(r.uniform(4, 7))
            W.append(0.24)
    L, W = np.array(L)[:, None], np.array(W)[:, None]
    side_ = unit(np.cross(D, n))
    base = P - n * 0.5
    tip = P + D * L + n * L * r.uniform(0.12, 0.34, (len(P), 1))
    # keep the tips out of the skin
    v = np.stack([base - side_ * W, base + side_ * W, tip], 1).reshape(-1, 3)
    return Geo(v, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(P))], "skin", 180.0, -1)


# --------------------------------------------------------------------------------------------------------------
# colour
# --------------------------------------------------------------------------------------------------------------
def tone(rgb):
    return np.asarray(rgb, float)


def skin_tint(h, v, n):
    """What the skin colour is multiplied by: blood, dirt, creases. 0.88 is the plain finger of projectiles.glb."""
    t = np.full((len(v), 3), 0.88)
    red = np.zeros(len(v))
    dirt = np.zeros(len(v))
    for name, g in h.dig.items():
        d = g.skin(v)
        on = smoothstep(4.0, 0.5, np.abs(d))
        al = g.along(v) * g.marks[-1] / g.u
        red = np.maximum(red, on * smoothstep(17, 3, al) * 0.75)
        back = np.zeros(len(v))
        for i, (a, b, l, _k) in enumerate(g.fr):
            m = (al >= g.marks[i] / g.u - 0.1)
            back[m] = (n[m] @ b)
        j = [25.5, 49.5, 94.0] if name != "thumb" else [26.0, 56.0]
        for q in j:
            red = np.maximum(red, on * np.exp(-((al - q) / (5.0 if q < 60 else 9.0)) ** 2) * smoothstep(-0.1, 0.7, back) * 0.85)
        c = g.local(v, 0)
        e = fg._nail_edge(c[:, 0], c[:, 2])
        nb = on * (c[:, 2] < 18) * smoothstep(-0.05, 0.35, -c[:, 1] / 6)
        dirt = np.maximum(dirt, nb * smoothstep(1.0, 0.1, np.abs(e - 0.2)) * (0.5 + 0.3 * np.sin(c[:, 0] * 1.3 + c[:, 2])))
        dirt = np.maximum(dirt, on * smoothstep(3.2, 1.2, c[:, 2]) * smoothstep(0.5, 3.0, -c[:, 1]) * (np.abs(c[:, 0]) < 6.5))
    x, z, s = h.arm_space(v)
    hand = smoothstep(22, -4, s)
    palm = smoothstep(0.1, 0.7, -n[:, 2]) * hand
    red = np.maximum(red, palm * 0.45)
    t = t * lerp(tone((1, 1, 1)), tone((1.05, 0.80, 0.76)), red[:, None])
    vein = np.clip(h.veins(v), 0, 1) * smoothstep(0.2, 0.7, n[:, 2])
    t = t * lerp(tone((1, 1, 1)), tone((0.80, 0.90, 0.97)), vein[:, None])
    # sun on the forearm, blotches
    t = t * lerp(tone((1, 1, 1)), tone((0.94, 0.88, 0.83)), (smoothstep(-0.2, 0.7, n @ h.az) * smoothstep(10, 60, s))[:, None])
    b = sdf.noise(v, 1.0, 0.085, 3, 3)
    t = t * (1 + 0.075 * b[:, None] * tone((0.6, 1.1, 1.2)))
    g = h.groove(v)
    t = t * lerp(tone((1, 1, 1)), tone((0.66, 0.50, 0.44)), smoothstep(0.08, 0.75, g)[:, None])
    t = t * (1 + 0.07 * smoothstep(0.03, 0.3, -g))[:, None]
    t = t * lerp(tone((1, 1, 1)), tone((0.40, 0.31, 0.25)), dirt[:, None])
    return np.clip(t, 0, 1)


def nail_tint(g, v, n):
    c = g.local(v, 0)
    x, s = c[:, 0], c[:, 2]
    bed = smoothstep(1.9, 3.0, s - 1.2 * (np.abs(x) / fg.NW) ** 2) * smoothstep(11.6, 9.8, s + 0.09 * x * x)
    t = lerp(tone((0.88, 0.79, 0.62)), tone((0.90, 0.62, 0.54)), bed[:, None])
    edge = smoothstep(4.9, 5.9, np.abs(x)) * 0.55
    edge = np.maximum(edge, smoothstep(12.0 - 0.105 * x * x, 13.6 - 0.105 * x * x, s) * 0.55)
    under = smoothstep(0.2, -0.4, n @ g.fr[0][1])
    edge = np.maximum(edge, under)
    t = t * lerp(tone((1, 1, 1)), tone((0.34, 0.26, 0.20)), edge[:, None])
    return np.clip(t, 0, 1)


# --------------------------------------------------------------------------------------------------------------
# putting it together
# --------------------------------------------------------------------------------------------------------------
BOX = {"flat": ((-98, -290, -4), (72, 142, 232)), "point": ((-64, -334, -72), (68, 126, 122))}
NAILS = {"point": {"index": (320, 0.24), "thumb": (130, 0.30)},
         "flat": {"index": (130, 0.28), "middle": (130, 0.28), "ring": (120, 0.28), "little": (100, 0.28), "thumb": (140, 0.30)}}
TRIS = {"point": 8950, "flat": 8950}
WORK = 0.005        # everything is shaded at this scale, metres per millimetre


def importance(h):
    """Triangles go where people look: roughly the inverse of the edge length wanted there."""
    def fn(v):
        w = np.full(len(v), 0.13)
        for name, g in h.dig.items():
            near = smoothstep(17, 12, np.min([sdf.capsule(v, a, b, 0.0) for a, b in zip(g.pts, g.pts[1:])], axis=0))
            al = g.along(v) * g.marks[-1] / g.u
            if h.flat:
                q = lerp(0.24, 0.62, smoothstep(24, 15, al)) + 0.10 * np.exp(-((al - 49) / 6) ** 2)
            elif name == "index":
                q = lerp(0.20, 0.40, smoothstep(74, 60, al)) + 0.45 * smoothstep(21, 14, al)
                q = q + 0.42 * np.exp(-((al - 49.5) / 6.5) ** 2) + 0.36 * np.exp(-((al - 24.8) / 4.0) ** 2) * smoothstep(12, 18, al)
            else:
                q = lerp(0.16, 0.34, smoothstep(22, 14, al)) if name == "thumb" else np.full(len(v), 0.15)
            w = np.maximum(w, near * q)
        _, _, s = h.arm_space(v)
        # at 1.0 a vertex would never go
        return np.where(s > 25, 0.03, w) * 0.95
    return fn


def turn(h):
    """From hand space to where the game wants it, still in millimetres and without the last shift."""
    m = np.eye(4)
    if h.flat:
        return m @ T(*(-MID))
    a, b, _l, _k = h.dig["index"].fr[0]
    z, y = -a, -unit(b)
    m[0, :3], m[1, :3], m[2, :3] = np.cross(y, z), y, z
    return m


def hand(pose, vox=0.55, tris=None):
    h = Hand(pose)
    sl, stint, info = sleeve(h, seed=1 if h.flat else 2)
    bt = button(h, info, -118.0 if h.flat else 62.0)
    nails = {n: h.dig[n].nail_mesh(*a) for n, a in NAILS[pose].items()}
    hair = hairs(h)
    rest = sum(q.tris() for q in (sl, bt, hair, *nails.values()))
    big = sparse(h, *BOX[pose], vox)
    skin = thin(big, (tris or TRIS[pose]) - rest, importance(h))
    skin = shaded(skin, h)
    if "stats" in sys.argv:
        fn_, ar = skin.normals()
        cen = np.array([skin.v[list(q)].mean(0) for q in skin.f])
        w = importance(h)(cen)
        for lo, hi in ((0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 0.9), (0.9, 1.01)):
            m = (w >= lo) & (w < hi)
            if m.any():
                print("  skin weight %.1f..%.1f: %5d triangles, mean edge %.2f mm" % (lo, hi, m.sum(), math.sqrt(ar[m].mean() * 2.3)))
    print("  %s: skin %d of %d, sleeve %d, button %d, hair %d, nails %d" % (pose, skin.tris(), big.tris(), sl.tris(), bt.tris(), hair.tris(), sum(q.tris() for q in nails.values())), flush=True)
    order = [("cloth", sl), ("skin", skin), ("skin", hair), *[("nail", q) for q in nails.values()], ("nail", bt)]
    if h.flat:
        order = [order[1], order[2], order[0], *order[3:]]
    parts, tints = [], []
    for kind, g in order:
        g = g.copy()
        nr = np.zeros((len(g.v), 3))
        fn_, ar = g.normals()
        for i, q in enumerate(g.f):
            nr[list(q)] += fn_[i] * ar[i]
        nr = unit(nr)
        if g is None:
            continue
        if kind == "cloth":
            c = np.repeat(stint, [len(q) for q in g.f], axis=0)
        elif g.tris() == hair.tris() and g.m[0] == "skin":
            r = np.random.RandomState(4)
            q = tone((0.17, 0.12, 0.09)) * r.uniform(0.6, 2.0, (len(g.f), 1))
            c = np.repeat(q, 3, axis=0)
        elif kind == "skin":
            vt = skin_tint(h, g.v, nr)
            c = np.concatenate([vt[list(q)] for q in g.f])
        elif len(g.v) and g.tris() == bt.tris():
            c = np.concatenate([np.tile(tone((0.10, 0.12, 0.16)) if m == "cloth" else tone((0.97, 0.95, 0.90)), (len(q), 1)) for q, m in zip(g.f, g.m)])
        else:
            dg = next(h.dig[n] for n, q in nails.items() if len(q.v) == len(g.v) and np.allclose(q.v[0], g.v[0]))
            vt = nail_tint(dg, g.v, nr)
            c = np.concatenate([vt[list(q)] for q in g.f])
        parts.append(g)
        tints.append(c)
    return h, parts, tints


def build(pose, vox=0.55, tris=None):
    """The finished Blender object."""
    h, parts, tints = hand(pose, vox, tris)
    g = join(*parts)
    m = turn(h)
    ns = g.n
    g = g.xf(m)
    if h.flat:
        off = np.array((0, 0, g.v[:, 2].min()))
    else:
        skin = np.concatenate([q.xf(m).v for q in parts if q.m[0] != "cloth"])
        off = skin[np.argmin(skin[:, 2])]
    g = g.move(*(-off)).scale(WORK)
    ob = k.finish(pose, g, 64, 0.17, ao_gain=0.95)
    me = ob.data
    # corners come out in the order the faces went in
    nl = len(me.loops)
    want = np.concatenate(tints)
    if len(want) != nl:
        raise SystemExit("Error: %d corners, %d colours" % (nl, len(want)))
    lv, tot, mi = np.empty(nl, int), np.empty(len(me.polygons), int), np.empty(len(me.polygons), int)
    me.loops.foreach_get("vertex_index", lv)
    me.polygons.foreach_get("loop_total", tot)
    me.polygons.foreach_get("material_index", mi)
    src = me.color_attributes["Color"]
    c = np.empty(len(me.vertices) * 4)
    src.data.foreach_get("color", c)
    o = c.reshape(-1, 4)[lv, 0]
    names = np.array([q.name.split(".")[0] for q in me.materials])[np.repeat(mi, tot)]
    shade = np.where((names == "skin")[:, None], tone((0.34, 0.17, 0.13)), tone((0.20, 0.20, 0.22)))
    col = np.c_[want * lerp(shade, tone((1, 1, 1)), o[:, None]), np.ones(nl)]
    me.color_attributes.remove(src)
    dst = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    dst.data.foreach_set("color", col.reshape(-1))
    me.color_attributes.active_color = dst
    me.color_attributes.render_color_index = 0
    # to its real size
    q = BIG / WORK
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_set("co", co * q)
    uv = np.empty(nl * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    me.uv_layers.active.data.foreach_set("uv", uv * q)
    me.update()
    return ob


def draft(pose, vox=1.5, tris=36000):
    """The bare shape, quickly."""
    h = Hand(pose)
    g = shaded(thin(sparse(h, *BOX[pose], vox), tris, lambda v: np.full(len(v), 0.5)), h)
    return join(g, sleeve(h)[0].mat("skin"), *[h.dig[n].nail_mesh(160).mat("skin") for n in NAILS[pose]]).scale(WORK)


if __name__ == "__main__":
    want = [q for q in ids(["point", "flat"]) if q in BOX] or ["point", "flat"]
    gk.reset()
    vox_ = 1.1 if "draft" in sys.argv else 0.55
    obs = [build(q, vox_) for q in want]
    for ob in obs:
        co = np.array([v_.co for v_ in ob.data.vertices])
        lo, hi = co.min(0), co.max(0)
        print("HAND %-6s tris %5d  x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f" % (ob.name, k.tri_count(ob), lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    # drafts and single hands stay out of the game
    final = len(obs) == 2 and "draft" not in sys.argv
    k.export(os.path.join(k.OUT_GUNS if final else os.path.join(k.ROOT, ".cache", "guns", "t"), "giant_hands.glb"), obs)
