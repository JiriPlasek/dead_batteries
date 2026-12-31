"""Fits the original bones (lib/bp3d.py, build space of the originals) into a body of ours in its rest pose.
Everything is measured: joints from the rig, thickness of the flesh from the skin. The left arm and leg are fitted, the right
ones are their mirror images."""
from .common import np, norm, smoothstep
from . import anim, bp3d as bp

I, CR = anim.I, anim.CR
M = bp.marks()
EYE, TOP, BACK, BROW = np.array([0.032, 0.148, 1.591]), 1.7065, -0.018, (0.178, 1.625)
CHIN, OCCL, TEETH_Y, WIDE = np.array([0, 0.1738, 1.4921]), 1.5235, 0.1830, 0.0760


def frame(y, z):
    y = norm(np.asarray(y, float))
    z = norm(z - y * np.dot(y, z))
    return np.stack([np.cross(y, z), y, z], 1)


class Seg:
    """One long bone: joint to joint, turned so that the hinge fits."""

    def __init__(self, a, b, h, a1, b1, h1, width=None, thick=None):
        a, b, a1, b1 = [np.asarray(v, float) for v in (a, b, a1, b1)]
        k = np.linalg.norm(b1 - a1) / np.linalg.norm(b - a)
        w = np.clip(k ** 0.6, 0.86, 1.16) if width is None else width
        F0, F1 = frame(b - a, h), frame(b1 - a1, h1)
        self.A, self.a, self.a1, self.k = F1 @ np.diag([w if thick is None else thick, k, w]) @ F0.T, a, a1, k

    def __call__(self, P):
        return (np.asarray(P, float) - self.a) @ self.A.T + self.a1


def turn(axis, deg):
    t, a = np.radians(deg), norm(np.asarray(axis, float))
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def pchip(x, xs, ys):
    from scipy.interpolate import PchipInterpolator
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    f = PchipInterpolator(xs, ys)
    lo, hi = f.derivative()(xs[0]), f.derivative()(xs[-1])
    return np.where(x < xs[0], ys[0] + (x - xs[0]) * lo, np.where(x > xs[-1], ys[-1] + (x - xs[-1]) * hi, f(np.clip(x, xs[0], xs[-1]))))


def smooth1(v, s):
    from scipy.ndimage import gaussian_filter1d
    return gaussian_filter1d(v, s, mode="nearest")


class Fit:
    def __init__(self, body, J, T, teeth, say=False):
        self.b, self.J, self.T = body, {k: np.asarray(v, float) for k, v in J.items()}, {k: np.asarray(v, float) for k, v in T.items()}
        self.W = body.W
        self.say = say
        self._head(teeth)
        self._trunk()
        self._arm()
        self._leg()

    # ------------------------------------------------------------ head
    def _head(self, teeth):
        b, J = self.b, self.J
        c, n = b.co, b.vnormals()
        inner = b.extra["inner"] > 0.5
        e = 0.5 * (J["LeftEye"] + J["RightEye"])
        ex = 0.5 * (J["RightEye"][0] - J["LeftEye"][0])
        h = (self.W[:, I["Head"]] + self.W[:, I["Jaw"]] > 0.5) & (b.extra["g_ears"] < 0.5) & ~inner
        cr = h & (c[:, 2] > e[2] + 0.020)
        mid = np.abs(c[:, 0]) < 0.010
        top, back, wide = c[h][:, 2].max(), c[cr][:, 1].min(), np.abs(c[cr][:, 0]).max()
        brow = c[mid & h & (np.abs(c[:, 2] - e[2] - 0.026) < 0.009)][:, 1].max()
        up = teeth.W[:, I["Head"]] > 0.5
        t = teeth.co
        front = t[:, 1] > t[up][:, 1].max() - 0.010
        edge = t[up & front][:, 2].min()
        ty = t[up][:, 1].max()
        # chin: foremost and lowest point of the profile below the lip
        q = mid & h & (c[:, 1] > e[1] - 0.035) & (c[:, 2] < edge - 0.012) & (c[:, 2] > edge - 0.080)
        pog = c[q][np.argmax(c[q][:, 1])]
        k = q & (c[:, 1] > pog[1] - 0.026) & (n[:, 2] < -0.35)
        men = c[k][:, 2].min() if k.any() else pog[2] - 0.018
        self.head = dict(eye=e, ex=ex, top=top, back=back, wide=wide, brow=brow, edge=edge, ty=ty, pog=pog, men=men)
        s = (e[2] + 0.034 - e[2]) / (BROW[1] - EYE[2])
        self.zs = ([CHIN[2], OCCL, EYE[2], BROW[1], TOP], [men + 0.0085, edge, e[2], e[2] + 0.034 * min(1.0, (top - e[2]) / (TOP - EYE[2])), top - 0.0065])
        y0, y1 = back + 0.0065, brow - 0.0060
        self.ys = (y0, (y1 - y0) / (BROW[0] - BACK))
        yl = lambda y: self.ys[0] + (y - BACK) * self.ys[1]
        self.dy = (pog[1] - 0.0095 - yl(CHIN[1]), ty - yl(TEETH_Y))
        self.sx = ((wide - 0.0065) / WIDE, ex / EYE[0])

    def skull(self, P):
        x, y, z = np.asarray(P, float).T
        zz = pchip(z, *self.zs)
        yy = self.ys[0] + (y - BACK) * self.ys[1]
        d = np.interp(z, [CHIN[2], OCCL, EYE[2] - 0.004, BROW[1]], [self.dy[0], self.dy[1], 0.25 * self.dy[1], 0.0])
        yy = yy + d * smoothstep(0.080, 0.165, y)
        f = smoothstep(0.095, 0.150, y) * smoothstep(1.650, 1.615, z)
        xx = x * (self.sx[0] * (1 - f) + self.sx[1] * f)
        return np.stack([xx, yy, zz], -1)

    # ------------------------------------------------------------ trunk
    def _trunk(self):
        b, J, W = self.b, self.J, self.W
        c = b.co
        arms = sum(W[:, i] for n, i in I.items() if any(k in n for k in ("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")))
        legs = sum(W[:, i] for n, i in I.items() if any(k in n for k in ("Leg", "Foot", "Toes")))
        tr = (arms < 0.25) & (legs < 0.5) & (b.extra["inner"] < 0.5) & (W[:, I["Head"]] + W[:, I["Jaw"]] < 0.6)
        hip, sho = J["LeftUpperLeg"], J["LeftShoulder"]
        self.kz = (sho[2] - hip[2]) / (M["sc"][2] - M["hip"][2])
        self.z1 = lambda z: hip[2] + (z - M["hip"][2]) * self.kz
        # profile of the skin in the middle: back and front
        g = np.arange(hip[2] - 0.02, J["Head"][2] + 0.01, 0.006)
        mid = tr & (np.abs(c[:, 0]) < 0.022)

        def prof(f, m):
            v = np.array([f(c[m & (np.abs(c[:, 2] - z) < 0.016)][:, 1]) if (m & (np.abs(c[:, 2] - z) < 0.016)).any() else np.nan for z in g])
            ok = np.isfinite(v)
            return np.interp(g, g[ok], v[ok])
        yb = smooth1(prof(np.min, mid & (c[:, 1] < 0.5 * (c[mid][:, 1].min() + c[mid][:, 1].max()) + 0.03)), 3)
        yf = smooth1(prof(np.max, mid), 2)
        hw = np.array([np.abs(c[tr & (np.abs(c[:, 2] - z) < 0.016)][:, 0]).max() if (tr & (np.abs(c[:, 2] - z) < 0.016)).any() else np.nan for z in g])
        ok = np.isfinite(hw)
        hw = np.interp(g, g[ok], hw[ok])
        # middle line of the original spine and the tips of its spines
        dz, dy = M["discs"][:, 2][::-1], M["discs"][:, 1][::-1]
        sp = M["spinous"][::-1]
        zz = np.concatenate([[0.80, 0.90], dz, [1.547]])
        self.yc = lambda z: np.interp(z, zz, np.concatenate([[0.030, 0.040], dy, [0.071]]))
        o = np.argsort(sp[:, 2])
        ysp = lambda z: np.interp(z, np.concatenate([[0.86, 0.93], sp[o][:, 2]]), np.concatenate([[0.0, 0.0], sp[o][:, 1]]))
        self.s0 = np.clip(self.kz, 0.90, 1.10)
        zs = np.arange(0.84, 1.56, 0.006)
        line = np.interp(self.z1(zs), g, yb) + 0.0115 + self.s0 * smooth1(self.yc(zs) - ysp(zs), 4)
        self.line = (zs, smooth1(line, 5))
        # depth of the chest: breastbone close below the skin
        st = np.concatenate([bp.bone("sternum", k=i).co for i in (0, 1)])
        lv = np.arange(st[:, 2].min() + 0.02, st[:, 2].max() - 0.01, 0.01)
        fr = np.array([st[np.abs(st[:, 2] - z) < 0.008][:, 1].max() for z in lv])
        yl = np.interp(lv, *self.line)
        want = np.interp(self.z1(lv), g, yf) - 0.013
        d = fr - self.yc(lv)
        self.s1 = float(np.clip(np.min((want - yl) / d), 0.82 * self.s0, 1.22 * self.s0))
        # width of the chest and of the hips
        ribs = np.concatenate([bp.part(bp.L["ribs_" + s]).co for s in "lr"])
        lv = np.arange(1.10, 1.30, 0.01)
        ra = [(np.interp(self.z1(z), g, hw) - 0.015) / np.abs(ribs[np.abs(ribs[:, 2] - z) < 0.008][:, 0]).max() for z in lv]
        self.rx = float(np.clip(np.min(ra), 0.84 * self.s0, 1.16 * self.s0))
        self.px = float(np.clip((abs(hip[0]) - 0.0125) / abs(M["hip"][0]), 0.92 * self.s0, 1.16 * self.s0))
        self.prof = (g, yb, yf, hw)

    def torso(self, P):
        x, y, z = np.asarray(P, float).T
        d = y - self.yc(z)
        f = np.maximum(d - 0.012, 0)
        yy = np.interp(z, *self.line) + self.s0 * d + (self.s1 - self.s0) * f * f / (f + 0.012) * smoothstep(1.02, 1.12, z)
        k = smoothstep(1.00, 1.12, z)
        xx = x * (self.px * (1 - k) + self.rx * k)
        q = np.stack([xx, yy, self.z1(z)], -1)
        n = smoothstep(1.478, 1.530, z)[:, None]  # the neck goes over into the skull
        return q * (1 - n) + self.skull(P) * n if n.max() > 0 else q

    # ------------------------------------------------------------ shoulder, arm and hand (left)
    def _arm(self):
        J, T = self.J, self.T
        L = lambda n: J["Left" + n]
        ax = lambda n, k: CR[I["Left" + n]][:, k]
        self.lift = L("UpperArm") - self.torso(M["shoulder"][None])[0]
        self.humerus = Seg(M["shoulder"], M["elbow"], M["elbow_axis"], L("UpperArm"), L("LowerArm"), ax("LowerArm", 2))
        # the hand lies palm down: the radius has to cross over the ulna
        r0, u0, w0 = M["radius_end"], M["ulna_head"], M["wrist"]
        d = norm(u0 - M["radial_head"])
        across = r0 - u0
        al = np.dot(w0 - u0, across) / np.dot(across, across)
        be = w0 - u0 - al * across
        side = L("IndexProximal") - L("LittleProximal")
        f1 = norm(L("Hand") - L("LowerArm"))
        side = norm(side - f1 * np.dot(side, f1))
        sg = 1.0 if (turn(d, 40) @ (r0 - M["radial_head"]))[1] > (turn(d, -40) @ (r0 - M["radial_head"]))[1] else -1.0
        best = (-9,)
        for a in np.arange(0, 171, 2.0):
            R = turn(d, sg * a)
            r1 = R @ (r0 - M["radial_head"]) + M["radial_head"]
            S = Seg(M["elbow"], u0 + al * (r1 - u0) + be, M["elbow_axis"], L("LowerArm"), L("Hand"), ax("LowerArm", 2))
            v = S(r1[None])[0] - S(u0[None])[0]
            v = norm(v - f1 * np.dot(v, f1))
            best = max(best, (float(v @ side), a, R, S), key=lambda t: t[0])
        _, self.pron, R, self.ulna = best
        self.radius = lambda P: self.ulna((np.asarray(P, float) - M["radial_head"]) @ R.T + M["radial_head"])
        # hand
        F0, F1 = M["Middle"][1] - w0, L("MiddleProximal") - L("Hand")
        l0, l1 = M["Index"][1] - M["Little"][1], L("IndexProximal") - L("LittleProximal")
        kw = float(np.clip(np.linalg.norm(l1 - norm(F1) * np.dot(l1, norm(F1))) / np.linalg.norm(l0 - norm(F0) * np.dot(l0, norm(F0))), 0.80, 1.15))
        kl = np.linalg.norm(F1) / np.linalg.norm(F0)
        self.palm = Seg(w0, M["Middle"][1], l0, L("Hand"), L("MiddleProximal"), l1, width=kw, thick=float(np.clip(np.sqrt(kw * kl), 0.8, 1.1)))
        lin = self.palm.A / np.linalg.norm(self.palm.A, axis=0).mean()
        self.fing = {}
        wd = float(np.clip(kw, 0.84, 1.06))
        for i, f in enumerate(("Thumb", "Index", "Middle", "Ring", "Little")):
            p = M[f]
            if f == "Thumb":
                j = [L("ThumbMetacarpal"), L("ThumbProximal"), L("ThumbDistal")]
                q = bp.bone("prox", k=0).co
                e, V = np.linalg.eigh(np.cov((q - q.mean(0)).T))
                h0 = V[:, 1]
                h1 = ax("ThumbProximal", 0)
                h1 = h1 if (lin @ h0) @ h1 > 0 else -h1
            else:
                j = [self.palm(p[0][None])[0], L(f + "Proximal"), L(f + "Intermediate"), L(f + "Distal")]
                h0, h1 = l0, l1
            tip = T["Left" + f + "Distal"]
            e = j[-1] - tip
            j.append(tip + norm(e) * 0.0035)
            self.fing[i] = [Seg(p[k], p[k + 1], h0, j[k], j[k + 1], h1, width=wd, thick=wd) for k in range(len(p) - 1)]

    def girdle(self, P, w):
        return self.torso(P) + np.asarray(w)[:, None] * self.lift

    # ------------------------------------------------------------ leg and foot (left)
    def _leg(self):
        J, c = self.J, self.b.co
        L = lambda n: J["Left" + n]
        h1 = CR[I["LeftLowerLeg"]][:, 0]
        h1 = h1 if h1[0] > 0 else -h1
        head = self.torso(M["hip"][None])[0]
        self.femur = Seg(M["hip"], M["knee"], M["knee_axis"], np.array([head[0], L("UpperLeg")[1], L("UpperLeg")[2]]), L("LowerLeg"), h1)
        self.shift_pelvis = np.array([0, L("UpperLeg")[1] - head[1], 0.0])  # how far the socket is off the head, front to back
        self.tibia = Seg(M["knee"], M["ankle"], M["knee_axis"], L("LowerLeg"), L("Foot"), h1)
        a0, b0, a1, b1 = M["ankle"], M["ball"], L("Foot"), L("Toes")
        f0, f1 = norm((b0 - a0) * [1, 1, 0]), norm((b1 - a1) * [1, 1, 0])
        s0, s1 = np.cross([0, 0, 1.0], f0), np.cross([0, 0, 1.0], f1)
        ft = (self.W[:, I["LeftFoot"]] + self.W[:, I["LeftToes"]] > 0.6)
        q = c[ft] - a1
        low = q[:, 2] + a1[2] < 0.045
        bones = np.concatenate([bp.part(bp.L[k]).co for k in ("tarsals", "metatarsals", "toe1", "toe2", "toe3")]) - a0
        fb, sb = bones @ f0, bones @ s0
        fs, ss = q @ f1, q @ s1
        l0, l1 = (b0 - a0) @ f0, (b1 - a1) @ f1
        ball0, ball1 = np.abs(fb - l0) < 0.012, low & (np.abs(fs - l1) < 0.016)
        m0, m1 = 0.5 * (sb[ball0].min() + sb[ball0].max()), 0.5 * (ss[ball1].min() + ss[ball1].max())
        ws = np.clip((np.ptp(ss[ball1]) - 0.012) / np.ptp(sb[ball0]), 0.85, 1.15)
        xs = [fb.min(), 0.0, l0, fb.max()]
        ys = [fs[low].min() + 0.0075, 0.0, l1, fs[low].max() - 0.0065]
        kz = a1[2] / a0[2]
        floor = c[ft][:, 2].min()

        def foot(P):
            p = np.asarray(P, float) - a0
            f, s, z = p @ f0, p @ s0, p[:, 2] + a0[2]
            f_ = np.interp(f, xs, ys)
            k = np.clip(f / l0, 0, 1)
            s_ = (s - m0 * k) * ws + m1 * k
            return np.stack([*(a1[:2, None] + f1[:2, None] * f_ + s1[:2, None] * s_), floor + (z - 0.0) * (a1[2] - floor) / a0[2]], -1)
        self.foot = foot
        self.footscale = (np.diff(ys) / np.diff(xs), ws, kz)

    def patella(self, P):
        return 0.5 * (self.femur(P) + self.tibia(P))
