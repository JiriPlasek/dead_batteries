"""Painters shared by all playable people: living skin, eyes, teeth, clothes, hair on the head."""
from .common import OUT_HUMANS, np, norm, pack, smoothstep
from . import atlas, face, hair as hr, hero, noise as nz, skel
from .crowd import cw
from .fabric import Fabric
from .face import both, near
from .paint import decal, lum

SIDES = (("Left", -1), ("Right", 1))
FINGERS = ("Index", "Middle", "Ring", "Little")


# ================================================================ skin
class Skin:
    """Living skin on the texels of the skin atlas."""

    def __init__(self, cid, photo, second=None, mix=0.0, tone=(1.0, 1.0, 1.0), sat=1.0, wrinkles=1.0, dark=1.0, smooth_scalp=0.8):
        d = hero.load(cid)
        self.c = c = hero.canvas(cid, "skin", d)
        self.b, self.J = d["body"], d["J"]
        self.M = M = face.marks(self.b, self.J)
        hp = atlas.HighPart(self.b)
        i, b, _ = hp.lookup(c.P, c.N0, 12, 0.02)
        uv = hp.uv0(i, b)
        img = atlas.image(photo, True)
        a = atlas.sample(img, uv)[:, :3].astype(float)
        if second:
            q = atlas.sample(atlas.image(second, True), uv)[:, :3].astype(float)
            a = a * (1 - mix) + q * mix
        l = lum(a)[:, None]
        a = np.clip(l + (a - l) * sat, 0.002, 0.95) * np.asarray(tone) * dark
        c.alb = a
        c.N = hp.normal(i, b)
        P = c.P
        self.P = P
        self.head = np.clip(cw(c, "Head", "Jaw") * 1.0, 0, 1)
        self.neck = cw(c, "Neck")
        self.hand = cw(c, *["%s%s" % (s, k) for s in ("Left", "Right") for k in ("Hand", "Thumb*", "Index*", "Middle*", "Ring*", "Little*")])
        self.lips = np.clip(c.x["g_lips"], 0, 1)
        self.nails = smoothstep(0.35, 0.65, c.x["g_fingernails"])
        self.ears = np.clip(c.x["g_ears"], 0, 1)
        self.scalp = np.clip(c.x["g_scalp"], 0, 1)
        e = c.J["LeftEye"], c.J["RightEye"]
        self.inside = self.head * smoothstep(0.35, 0.12, c.ao) * near(P, M["mouth"] - [0, 0.035, 0.004], 0.045, (1, 1, 0.8)) ** 0.3
        # wrinkles and folds out of the photo's own shading: only dark lines are creases, mottling stays colour
        ll = np.log(np.maximum(lum(a), 0.004))
        f = c.L.blur(ll, 1.0) - c.L.blur(ll, 5.0)
        g = c.L.blur(ll, 3.0) - c.L.blur(ll, 13.0)
        sm = smoothstep(0.0, 0.5, self.scalp)
        w = wrinkles * (0.30 + 0.70 * self.head * (1 - smooth_scalp * sm)) * (1 - self.lips) * (1 - smoothstep(0.8, 1.0, smooth_scalp) * sm)
        c.relief_map((-0.00055 * smoothstep(0.05, 0.22, -f) - 0.0010 * smoothstep(0.06, 0.30, -g) + 0.00025 * smoothstep(0.05, 0.25, g)) * w)
        # pores and fine grain
        fp, _, _ = nz.worley(P, 900, 5)
        pore = smoothstep(0.42, 0.12, fp)
        zone = np.clip(near(P, M["nose"], 0.030) + both(P, [0.034, M["ey"] + 0.004, M["ez"] - 0.040], 0.030) + 0.35 * near(P, [0, M["ey"] + 0.02, M["ez"] + 0.05], 0.05) + 0.35 * near(P, M["chin"], 0.02), 0, 1)
        self.pores = pore * zone * (1 - self.lips)
        c.relief_map(-0.00010 * self.pores + 0.00007 * nz.fbm(P, 620, 3, 0.6, 7) + 0.00006 * nz.fbm(P, 260, 2, 0.5, 8), 1.0)
        c.alb *= (1 - 0.20 * self.pores)[:, None]
        # roughness: oily middle of the face, dry hands
        t = np.clip(near(P, M["nose"], 0.026) + near(P, [0, M["ey"] + 0.015, M["ez"] + 0.048], 0.040, (1.5, 1, 0.8)) + 0.6 * near(P, M["chin"], 0.018) + 0.5 * both(P, [0.045, M["ey"] - 0.005, M["ez"] - 0.030], 0.02), 0, 1)
        self.oil = t * self.head
        c.rough = np.clip(0.56 - 0.17 * self.oil + 0.09 * nz.fbm(P, 90, 3, 0.6, 9) + 0.05 * nz.fbm(P, 520, 2, 0.6, 10) + 0.07 * self.hand, 0.26, 0.8)
        c.rough = c.rough * (1 - self.lips) + 0.40 * self.lips

    def mul(self, a, col, rough=None):
        self.c.over(a, np.asarray(col, float), rough=rough, mul=True)

    def ruddy(self, nose=0.6, cheeks=0.5, ears=0.4, blotch=0.4, neck=0.0, seed=21, col=(1.10, 0.70, 0.62)):
        P, M = self.P, self.M
        n = 1 - blotch + blotch * 1.6 * nz.fbm01(P, 60, 4, 0.6, seed)
        a = nose * near(P, M["nose"] - [0, 0.006, 0.002], 0.017) + cheeks * both(P, [0.040, M["ey"] + 0.002, M["ez"] - 0.036], 0.024, (1.1, 1.3, 0.8))
        a = np.maximum(a * self.head, ears * self.ears * smoothstep(-0.2, 0.6, nz.fbm(P, 40, 3, 0.5, seed + 1) + 0.3))
        a = np.maximum(a, neck * self.neck * smoothstep(0, 0.05, P[:, 1] - self.J["Neck"][1]))
        self.mul(np.clip(a * n, 0, 1), col)
        return self

    def knuckles(self, amount=0.5, bruise=0.0, sides=("Left", "Right"), seed=31):
        P = self.P
        H = np.zeros(len(P))  # all joint folds in one height map
        for s in sides:
            dorsal = smoothstep(-0.2, 0.5, self._dorsal(s))
            for f in FINGERS:
                for k, r in (("Proximal", 0.0125), ("Intermediate", 0.0085), ("Distal", 0.0065)):
                    p = self.J["%s%s%s" % (s, f, k)]
                    g = near(P, p, r) * self.hand
                    back = dorsal
                    self.mul(g * back * amount, (1.08, 0.72, 0.64))
                    # skin folds across the finger joints
                    if k != "Proximal":
                        ax = norm(self.J["%s%sDistal" % (s, f)] - self.J["%s%sProximal" % (s, f)])
                        t = (P - p) @ ax
                        w = g * back
                        H -= 0.00035 * w * (0.5 + 0.5 * np.cos(t / 0.0021 * 6.283))
                        self.mul(w * 0.25 * (0.5 + 0.5 * np.cos(t / 0.0021 * 6.283)), (0.72, 0.60, 0.55))
                if bruise:
                    p = self.J["%s%sProximal" % (s, f)]
                    self.mul(near(P, p, 0.014) * dorsal * bruise * (0.6 + 0.8 * nz.fbm01(P, 90, 3, 0.6, seed + 3)), (0.62, 0.36, 0.46))
        self.c.relief_map(H)
        return self

    def _dorsal(self, s):
        """1 on the back of the hand, -1 in the palm."""
        from . import anim
        H = anim.CR[skel.HERO_IDX[s + "Hand"]]
        return self.c.N0 @ (-H[:, 2])

    def hand_veins(self, amount=0.5, seed=41, colour=0.25):
        P = self.P
        for s in ("Left", "Right"):
            d = smoothstep(0.2, 0.75, self._dorsal(s)) * cw(self.c, s + "Hand", s + "LowerArm")
            ax = norm(self.J[s + "MiddleProximal"] - self.J[s + "Hand"])
            q = P - np.sum(P * ax, -1, keepdims=True) * ax * 0.62
            v = smoothstep(0.80, 0.97, nz.ridged(nz.warp(q, 40, 0.006, seed), 34, 2, 0.45, seed + 1)) * d
            self.c.relief_map(0.0011 * amount * self.c.L.blur(v, 2.0), 1.0)
            self.mul(v * colour * amount, (0.72, 0.80, 0.92))
        return self

    def nail_paint(self, dirt=0.4, col=None, length=0.0, gloss=0.30):
        n = self.nails
        l = lum(self.c.alb)
        k = np.asarray(col if col is not None else (0.46, 0.285, 0.225))
        self.c.over(n * (0.85 if col is not None else 0.6), k * (0.9 + 0.2 * nz.fbm01(self.P, 200, 2, 0.5, 3))[:, None], rough=gloss)
        rim = smoothstep(0.15, 0.4, n) * smoothstep(0.9, 0.6, n)
        self.mul(rim * dirt, (0.35, 0.28, 0.24))
        return self

    def tired(self, amount=0.5, bags=0.4, col=(0.70, 0.52, 0.58)):
        """Dark rings and a crease under the eyes, reddened lids."""
        P, M = self.P, self.M
        for s in ("L", "R"):
            e = M["eye"][s]
            q = (P - e) / np.array([0.0195, 0.03, 0.0125])
            r = np.hypot(q[:, 0], q[:, 2])
            under = smoothstep(1.35, 0.65, r) * smoothstep(0.25, -0.35, q[:, 2]) * (P[:, 1] > e[1] - 0.004) * self.head
            self.mul(under * amount, col)
            inner = near(P, e + np.array([-0.014 * np.sign(e[0]), 0.008, -0.001]), 0.009) * self.head
            self.mul(inner * amount * 0.7, (0.66, 0.50, 0.52))
            fold = np.exp(-((r - 1.12) / 0.10) ** 2) * smoothstep(-0.1, -0.6, q[:, 2]) * self.head * (P[:, 1] > e[1] - 0.004)
            self.c.relief_map(-0.0006 * bags * fold, 1.0)
            self.mul(fold * bags * 0.35, (0.66, 0.52, 0.50))
            lid = smoothstep(0.0160, 0.0125, np.linalg.norm(P - e, axis=1)) * self.head
            self.mul(lid * 0.55, (0.95, 0.60, 0.54), rough=0.36)
        return self

    def capillaries(self, amount=0.5, seed=51):
        P, M = self.P, self.M
        a = near(P, M["nose"] - [0, 0.008, 0.0], 0.016) + 0.9 * both(P, [0.040, M["ey"] + 0.002, M["ez"] - 0.038], 0.020)
        v = smoothstep(0.84, 0.96, nz.ridged(nz.warp(P, 130, 0.0022, seed), 170, 2, 0.5, seed + 1)) * smoothstep(-0.2, 0.4, nz.fbm(P, 55, 2, 0.5, seed + 2))
        self.c.over(np.clip(a, 0, 1) * v * amount * self.head, np.array([0.30, 0.055, 0.050]))
        return self

    def spots(self, amount=0.4, seed=61, density=0.30, where=None, col=(0.62, 0.45, 0.34), size=95):
        """Age spots on forehead, temples and the backs of the hands."""
        P, M = self.P, self.M
        w = where if where is not None else np.clip(self.head * smoothstep(M["ez"] + 0.010, M["ez"] + 0.045, P[:, 2]) + 0.6 * both(P, [0.066, M["ey"] - 0.03, M["ez"]], 0.03) + self.hand + 0.4 * self.neck, 0, 1)
        f1, _, cell = nz.worley(nz.warp(P, 120, 0.003, seed), size, seed + 1)
        a = smoothstep(0.55, 0.30, f1 / (0.35 + 0.65 * (cell / density))) * (cell < density)
        self.mul(a * w * amount, col)
        return self

    def freckles(self, amount=0.35, seed=71, where=1.0):
        f1, _, cell = nz.worley(self.P, 260, seed)
        a = smoothstep(0.42, 0.22, f1) * (cell < 0.32)
        self.mul(a * amount * where, (0.66, 0.47, 0.35))
        return self

    def moles(self, points, col=(0.10, 0.048, 0.030)):
        for p, r in points:
            d = np.linalg.norm(self.P - self.on_face(p), axis=1)
            self.c.over(smoothstep(r * 1.15, r * 0.75, d) * 0.85, np.asarray(col), rough=0.45)
            self.c.relief(lambda q, p=p, r=r: 0.0007 * smoothstep(r * 1.3, 0, np.linalg.norm(q - self.on_face(p), axis=1)))
        return self

    def on_face(self, p):
        """(x, z) relative to the eyes' middle -> point on the front of the face."""
        x, z = p[0], self.M["ez"] + p[1]
        q = self.P[(np.abs(self.P[:, 0] - x) < 0.003) & (np.abs(self.P[:, 2] - z) < 0.003)]
        return q[np.argmax(q[:, 1])] if len(q) else np.array([x, 0, z])

    def shadow(self, mask, amount=0.5, col=(0.030, 0.026, 0.024), dots=0.6, seed=81, density=0.45):
        """Beard shadow: hair under the skin plus stubble tips. mask per texel."""
        rng = np.random.default_rng(seed)
        n = 0.6 + 0.8 * nz.fbm01(self.P, 120, 3, 0.6, seed)
        self.mul(mask * amount * n, (0.62, 0.62, 0.66))
        f1, _, cell = nz.worley(self.P, 1150, seed + 1)
        d = smoothstep(0.46, 0.22, f1) * (cell < density)
        self.c.over(mask * dots * d, np.asarray(col), rough=0.7)
        return self

    def under_hair(self, mask, col, amount=0.75, seed=91, rough=0.7):
        """Skin below dense hair takes the hair's colour, with streaks."""
        s = nz.fbm(self.P, 340, 3, 0.6, seed, scale=(1, 0.5, 0.4))
        a = np.clip(mask * amount + mask * 0.35 * s, 0, 1)
        self.c.over(a, np.asarray(col) * (1 + 0.5 * s)[:, None], rough=rough)
        return self

    def arm_hair(self, col, amount=0.5, seed=101, back=True):
        P = self.P
        for s in ("Left", "Right"):
            w = cw(self.c, s + "LowerArm") + 0.45 * cw(self.c, s + "Hand") * smoothstep(0.1, 0.6, self._dorsal(s))
            ax = norm(self.J[s + "Hand"] - self.J[s + "LowerArm"])
            q = nz.warp(P, 60, 0.002, seed)
            q = q - np.sum(q * ax, -1, keepdims=True) * ax * 0.93
            h = smoothstep(0.30, 0.62, nz.fbm(q, 520, 2, 0.55, seed + 1)) * (0.5 + nz.fbm01(P, 40, 3, 0.5, seed + 2))
            self.c.over(np.clip(w * h * amount, 0, 1), np.asarray(col), rough=0.65)
        return self

    def strokes(self, S, w, col, shade, amount=1.0, old=None, greycol=(0.42, 0.40, 0.36), rough=0.55, relief=0.00012, tx=0.00036):
        """Draws thin hairs on the skin. S: (hairs, samples, 3) points on the surface, w: radius (hairs, samples), shade: brightness per hair, old: grey ones."""
        from scipy.spatial import cKDTree
        P = self.P
        n, m = S.shape[:2]
        Q, w = S.reshape(-1, 3), np.asarray(w, float).ravel()
        ix = np.nonzero(np.all((P > Q.min(0) - 0.002) & (P < Q.max(0) + 0.002), 1))[0]
        dd, k = cKDTree(Q).query(P[ix], k=10, distance_upper_bound=0.0012)
        hit = np.isfinite(dd[:, 0])
        ix, dd, k = ix[hit], dd[hit], k[hit]
        ok = np.isfinite(dd)
        k = np.where(ok, k, 0)
        cov = np.where(ok, np.clip((w[k] + 0.5 * tx - dd) / tx, 0, 1), 0)
        hair_ = np.where(ok, k // m, -1 - np.arange(10)[None])
        o = np.argsort(-cov, 1)  # the ten nearest samples belong to two or three hairs
        A, C, r = np.zeros(len(ix)), np.zeros((len(ix), 3)), np.arange(len(ix))
        seen = np.full((len(ix), 10), -99)
        col, greycol = np.asarray(col, float), np.asarray(greycol, float)
        for c_ in range(10):
            j = o[:, c_]
            h = hair_[r, j]
            al = cov[r, j] * ~(seen == h[:, None]).any(1) * (1 - A)
            cc = col * shade[np.maximum(h, 0)][:, None]
            if old is not None:
                cc = np.where(old[np.maximum(h, 0)][:, None], greycol * (0.75 + 0.25 * shade[np.maximum(h, 0)])[:, None], cc)
            C += cc * al[:, None]
            A += al
            seen[:, c_] = h
        a, tone = np.zeros(len(P)), np.zeros((len(P), 3))
        a[ix], tone[ix] = A, C / np.maximum(A, 1e-4)[:, None]
        self.c.over(np.clip(a * 1.15, 0, 1) * amount, tone, rough=rough)
        if relief:
            self.c.relief_map(relief * a)
        return a

    def front(self, X, Z, sg=0):
        """Points of the face's front for (x, z)."""
        from scipy.spatial import cKDTree
        if not hasattr(self, "_front"):
            k = np.nonzero((self.head > 0.5) & (self.P[:, 1] > self.M["ear_front"]) & (self.c.N0[:, 1] > -0.1))[0]
            self._front = self.P[k], cKDTree(self.P[k][:, [0, 2]])
        Q, t = self._front
        q = np.stack([X, Z], -1)
        _, i = t.query(q.reshape(-1, 2), k=3)
        return np.concatenate([q.reshape(-1, 2)[:, :1], Q[i, 1].max(1)[:, None], q.reshape(-1, 2)[:, 1:]], 1).reshape(q.shape[:-1] + (3,))

    def brows(self, line, col, amount=0.75, seed=111, n=250, length=0.0078, grey=0.0, greycol=(0.42, 0.40, 0.36)):
        """Eyebrows drawn hair by hair on the skin, over a soft shadow. The cards on top only give them an outline."""
        P, M = self.P, self.M
        w0, w1 = line.get("inner", 0.0115), line.get("outer", 0.052)
        t = (np.abs(P[:, 0]) - w0) / (w1 - w0)
        x, z, th = brow_line(np.clip(t, 0, 1), line)
        front = self.head * (P[:, 1] > M["ey"] - 0.02) * (self.c.N0[:, 1] > -0.2)
        d = (P[:, 2] - M["ez"] - z) / (th * 0.75)
        a = np.exp(-d * d) * smoothstep(-0.10, 0.10, t) * smoothstep(1.10, 0.80, t) * front
        self.c.over(np.clip(a * (0.80 + 0.35 * nz.fbm(P, 420, 2, 0.6, seed)), 0, 1) * amount * 0.42, np.asarray(col) * 1.35, rough=0.62)
        rng = np.random.default_rng(seed)
        S, W = [], []
        q = np.linspace(0, 1, 30)
        for sg in (-1, 1):
            u = np.clip(rng.beta(1.25, 1.45, n), 0.0, 1.0)
            x, z, th = brow_line(u, line)
            v = rng.uniform(-1, 1, n)  # below .. above the middle line
            r0 = np.stack([x * sg, M["ez"] + z + v * th * 0.50 - 0.12 * th], -1)
            up = np.interp(u, [0, 0.18, 0.5, 1.0], [1.7, 0.75, 0.12, -0.42]) - 0.42 * v * np.interp(u, [0, 0.25, 1], [0.2, 1, 0.8]) + rng.normal(0, 0.12, n)
            f = norm(np.stack([np.full(n, sg * 1.0), up], -1))
            L = length * np.interp(u, [0, 0.3, 1], [0.75, 1.05, 0.72]) * rng.uniform(0.65, 1.15, n)
            p = r0[:, None] + f[:, None] * (q[None, :, None] * L[:, None, None]) + np.stack([-f[:, 1], f[:, 0]], -1)[:, None] * (q ** 2)[None, :, None] * (rng.normal(-0.10, 0.12, n) * L * sg)[:, None, None]
            S.append(self.front(p[..., 0], p[..., 1]))
            W.append(0.00017 * (1 - 0.75 * q ** 1.5)[None] * rng.uniform(0.75, 1.25, n)[:, None])
        self.strokes(np.concatenate(S), np.concatenate(W), col, rng.uniform(0.65, 1.35, 2 * n), min(1.0, amount * 1.25), rng.random(2 * n) < grey, greycol)
        return self

    def soft_scalp(self, rounds=4):
        """The scalp mask with its edge smoothed over the mesh (the original follows the faces and looks torn)."""
        if not hasattr(self, "_soft"):
            b = self.b
            nxt = np.arange(len(b.lv)) + 1
            nxt[b.ls + b.lt - 1] = b.ls
            e0, e1 = b.lv, b.lv[nxt]
            v = np.asarray(b.extra["g_scalp"], float).copy()
            n = np.bincount(e0, minlength=len(v)) + np.bincount(e1, minlength=len(v))
            for _ in range(rounds):
                v = 0.4 * v + 0.6 * (np.bincount(e0, v[e1], len(v)) + np.bincount(e1, v[e0], len(v))) / np.maximum(n, 1)
            self._softv = v
            hp = atlas.HighPart(b)
            i, bb, _ = hp.lookup(self.P, self.c.N0, 12, 0.02)
            self._hp = hp
            self._soft = np.sum(v[hp.v[i]] * bb, -1)
        return self._soft

    def fur(self, w, flow, col, n=2000, length=0.010, seed=131, grey=0.0, greycol=(0.42, 0.40, 0.36), radius=0.00015, amount=0.95, spread=0.16, shade=(0.6, 1.4), relief=0.00008, taper=0.8):
        """Single hairs drawn on the skin. w: density per texel, flow(P, N): direction they lie in, length: number or fn(P)."""
        self.soft_scalp()
        w = np.where(np.asarray(w, float) > 0.02, w, 0.0)
        if w.sum() < 10:
            return self
        rng = np.random.default_rng(seed)
        i = rng.choice(len(w), n, p=w / w.sum())
        p, nn = self.P[i], self.c.N0[i]
        st = 9
        L = (length(p) if callable(length) else length) * rng.uniform(0.55, 1.2, n)
        jit = rng.normal(0, spread, (n, 3))
        S = [p]
        for _ in range(st):
            f = norm(np.broadcast_to(np.asarray(flow(p, nn) if callable(flow) else flow, float), p.shape))
            f = f + jit
            f = norm(f - np.sum(f * nn, -1, keepdims=True) * nn)
            i, bb, _ = self._hp.lookup(p + f * (L / st)[:, None], nn, 14, 0.0)
            p = np.einsum("nkc,nk->nc", np.stack([self._hp.A[i], self._hp.B[i], self._hp.C[i]], 1), bb)
            nn = self._hp.normal(i, bb)
            S.append(p)
        S = np.stack(S, 1)
        m = max(8, int(np.max(L) / 0.00055))
        q = np.linspace(0, st, m)
        k = np.minimum(q.astype(int), st - 1)
        S = S[:, k] * (1 - (q - k))[None, :, None] + S[:, k + 1] * (q - k)[None, :, None]
        W = radius * (1 - taper * (q / st) ** 1.5)[None] * rng.uniform(0.7, 1.3, n)[:, None]
        self.strokes(S, W, col, rng.uniform(*shade, n), amount, rng.random(n) < grey, greycol, relief=relief)
        return self

    def hairline(self, flow, col, n=9000, length=0.021, lo=0.20, hi=0.70, mask=None, where=None, **kw):
        """Hairs along the edge of the scalp, so that no painted outline shows between the skin and the cards."""
        m = self.soft_scalp() if mask is None else mask
        w = smoothstep(lo - 0.10, lo + 0.05, m) * (0.06 + 0.94 * smoothstep(1.0, 0.965, m)) * (0.12 + 0.88 * smoothstep(lo, hi, m)) * self.head
        if mask is not None:  # drawn masks have a narrow edge: go on behind it
            w = smoothstep(0.05, 0.6, m) * self.head
        if where is not None:
            w = w * where
        return self.fur(w, flow, col, n, length, **kw)

    def lines(self, forehead=0.0, crows=0.0, folds=0.0, mouth=0.0, frown=0.0, lips=0.0, seed=141):
        """Lines a face earns: on the forehead, beside the eyes, from the nose to the mouth, below its corners, between the brows, around the lips."""
        M, rng = self.M, np.random.default_rng(seed)
        ez, mz, hw = M["ez"], M["mouth"][2], M["half"]
        ex = 0.5 * (abs(M["eye"]["L"][0]) + abs(M["eye"]["R"][0]))
        C = []  # points (x, z), width, depth
        for sg in (-1, 1):
            j = lambda q: rng.normal(0, q)
            if folds:
                C.append(([(0.0225, M["nose"][2] + 0.0015), (0.0245, M["nose"][2] - 0.004), (hw + 0.0075, mz + 0.013), (hw + 0.0115 + j(0.0007), mz - 0.001), (hw + 0.010, mz - 0.010)], 0.0025, 1.05 * folds, sg))
            if mouth:
                C.append(([(hw + 0.0022, mz - 0.003), (hw + 0.0050 + j(0.0006), mz - 0.012), (hw + 0.0055, mz - 0.024)], 0.0016, 0.75 * mouth, sg))
            if crows:
                x0 = ex + 0.0185
                for a, l in ((0.62, 0.013), (0.20, 0.016), (-0.22, 0.016), (-0.62, 0.014)):
                    a, l = a + j(0.07), l * rng.uniform(0.8, 1.15)
                    C.append(([(x0 + 0.001, ez - 0.002 + 0.004 * a), (x0 + 0.5 * l * np.cos(a), ez - 0.002 + 0.004 * a + 0.5 * l * np.sin(a)), (x0 + l * np.cos(a), ez - 0.003 + 0.004 * a + l * np.sin(a) - 0.0015)], 0.00085, 0.50 * crows, sg))
            if frown:
                C.append(([(0.0050 + j(0.0006), ez + 0.012), (0.0062, ez + 0.021), (0.0058 + j(0.0008), ez + 0.031 + j(0.002))], 0.0013, 0.62 * frown * rng.uniform(0.7, 1.1), sg))
            if lips:
                for x in np.linspace(0.004, hw - 0.004, 5):
                    C.append(([(x + j(0.0007), M["lip_top"] + 0.0015), (x * 1.06, M["lip_top"] + 0.0075 + j(0.0012))], 0.0007, 0.33 * lips, sg))
        if forehead:
            for z, x1 in ((0.0335, 0.030), (0.0415, 0.040), (0.0495, 0.041), (0.0575, 0.034)):
                o = rng.normal(0, 0.0012, 5)
                x = np.linspace(-x1, x1, 5) + rng.normal(0, 0.003, 5)
                C.append(([(a, ez + z + 0.004 * (1 - (a / 0.045) ** 2) + b) for a, b in zip(x, o)], 0.00135, 0.60 * forehead * rng.uniform(0.7, 1.15), 1))
        from scipy.spatial import cKDTree
        from scipy.interpolate import make_interp_spline
        H, D = np.zeros(len(self.P)), np.zeros(len(self.P))
        for pts, w, dep, sg in C:
            pts = np.asarray(pts, float) * [sg, 1]
            u = np.linspace(0, 1, 70)
            k = min(2, len(pts) - 1)
            q = make_interp_spline(np.linspace(0, 1, len(pts)), pts, k=k)(u)
            S = self.front(q[:, 0], q[:, 1])
            dd, i = cKDTree(S).query(self.P, distance_upper_bound=w * 4)
            ok = np.isfinite(dd)
            i = np.where(ok, i, 0)
            amp = smoothstep(0, 0.16, u) * smoothstep(1.0, 0.70, u) * (0.75 + 0.5 * nz.fbm01(S, 120, 2, 0.6, seed))
            g = np.where(ok, np.exp(-(np.where(ok, dd, 9) / w) ** 2), 0) * amp[i] * dep
            H = np.maximum(H, g * (w / 0.0016))
            D = np.maximum(D, g)
        self.c.relief_map(-0.00075 * H * self.head)
        self.mul(np.clip(D * 0.42, 0, 1) * self.head, (0.62, 0.47, 0.43))
        return self

    def tee(self, col, front=-0.048, back=0.012, band=0.017, rough=0.94, seed=171):
        """A T-shirt that only shows in the neck of a jacket: painted, two millimetres of relief."""
        c, P = self.c, self.P
        q = P - self.J["Neck"]
        t = smoothstep(-0.060, 0.070, q[:, 1])
        line = q[:, 2] - (back + (front - back) * t)
        on = smoothstep(0.0007, -0.0007, line) * (self.head < 0.5) * (self.hand < 0.5)
        a = np.arctan2(q[:, 0], q[:, 1])
        rib = 0.5 + 0.5 * np.cos(a * 0.075 / 0.0021 * 2 * np.pi)
        bd = on * smoothstep(-band - 0.0006, -band + 0.0006, line)
        shade = (0.80 + 0.40 * nz.fbm01(P, 60, 4, 0.6, seed)) * (0.90 + 0.20 * nz.fbm01(P, 900, 2, 0.6, seed + 1))
        shade = shade * (1 - 0.30 * bd * (1 - rib)) * (1 - 0.55 * np.exp(-((line + band) / 0.0012) ** 2)) * (1 - 0.45 * np.exp(-((line + 0.0010) / 0.0010) ** 2))
        c.over(on, np.asarray(col, float) * shade[:, None], rough=rough)
        self.mul(np.exp(-np.maximum(line, 0) / 0.004) * (line > 0) * 0.45 * (self.head < 0.5), (0.45, 0.33, 0.30))  # its shadow on the neck
        c.relief_map(on * 0.0016 + bd * (0.0006 + 0.0004 * rib) + on * 0.00025 * nz.fbm(P, 420, 3, 0.65, seed + 2) + on * 0.0012 * nz.fbm(P, 26, 3, 0.55, seed + 3))
        return self

    def lipstick(self, col, amount=0.6, rough=0.34):
        self.c.over(self.lips * amount, np.asarray(col) * (0.8 + 0.4 * nz.fbm01(self.P, 260, 2, 0.6, 4, scale=(1, 1, 0.3)))[:, None], rough=rough)
        return self

    def lids(self, amount=1.0):
        """The skin that is folded away above an open eye: when the eye closes, creases and shadow painted there would lie on the lid."""
        c = self.c
        A = c.d["atlas"]
        D = np.stack([A.extra["m%s_blink" % a] for a in "xyz"], -1)
        t = np.linalg.norm(D, axis=1) * (D[:, 2] < 0)
        t = c.L.interp((t / t.max())[A.lv])
        w = smoothstep(0.10, 0.34, t) * self.head * amount
        for e in (c.J["LeftEye"], c.J["RightEye"]):
            side = np.sign(self.P[:, 0]) == np.sign(e[0])
            ring = side & (t > 0.01) & (t < 0.10) & (self.P[:, 2] > e[2]) & (c.ao > 0.45)
            if not ring.any() or not (w[side] > 0).any():
                continue
            col = np.median(c.alb[ring], 0) * [0.90, 0.85, 0.84]
            v = w * side
            c.over(0.88 * v, col * (0.88 + 0.24 * nz.fbm01(self.P, 420, 3, 0.6, 12))[:, None], rough=0.46)
            c.over(0.55 * v * smoothstep(0.86, 0.97, t), col * [0.55, 0.42, 0.40])  # the edge with the lashes
        c.dt, c.db = c.dt * (1 - 0.92 * w), c.db * (1 - 0.92 * w)
        c.ao = np.maximum(c.ao, 0.72 * w)
        return self

    def finish(self, sss=True):
        self.lids()
        c = self.c
        # the mouth's inside is wet and dark
        c.over(np.clip(self.inside * 1.4, 0, 1), np.array([0.11, 0.022, 0.020]), rough=0.3)
        return hero.write_maps(c, "skin", ao_strength=0.85, ao_colour=0.18)


# ================================================================ eyes and teeth
def eyes(cid, iris=(0.16, 0.24, 0.30), inner=(0.26, 0.20, 0.10), sclera=(0.62, 0.55, 0.48), veins=0.5, pupil=0.40, yellow=0.0, limbus=0.8, seed=1):
    c = hero.canvas(cid, "eyes")
    S = c.L.size
    u, v = (c.L.yx[1] + 0.5) / S - 0.5, 0.5 - (c.L.yx[0] + 0.5) / S
    r = np.hypot(u, v) * 2
    an = 104 * np.minimum(r, 1.0) ** (1 / 0.72)  # degrees from the pupil
    ph = np.arctan2(v, u)
    ca, sa = np.cos(ph), np.sin(ph)
    t = an / 27.5
    ring = lambda k, f: np.stack([ca * k, sa * k, f], -1)
    fib = nz.fbm(ring(16, t * 1.6), 1.0, 3, 0.6, seed)
    fib2 = nz.fbm(ring(5, t * 2.5), 1.0, 3, 0.55, seed + 1)
    collar = smoothstep(0.62, 0.50, t + 0.05 * fib2)
    col = np.asarray(iris) * (1 + 0.65 * fib + 0.35 * fib2)[:, None]
    col = col * (1 - 0.65 * collar[:, None]) + np.asarray(inner) * (1 + 0.7 * fib)[:, None] * 0.65 * collar[:, None]
    col = col * (1 - limbus * 0.85 * smoothstep(0.72, 1.0, t))[:, None]
    col = col * (1 - 0.97 * smoothstep(pupil + 0.03, pupil - 0.02, t + 0.008 * fib))[:, None]
    # white of the eye
    q = np.stack([ca * an / 30, sa * an / 30, 0 * an], -1)
    w = np.asarray(sclera) * np.array([1.0, 1 - 0.05 * yellow, 1 - 0.35 * yellow])
    white = w * (0.94 + 0.10 * nz.fbm(q, 4, 3, 0.6, seed + 2))[:, None]
    white = white * (1 - smoothstep(38, 80, an)[:, None] * np.array([0.10, 0.34, 0.36]))
    vn = smoothstep(0.86, 0.97, nz.ridged(nz.warp(q, 5, 0.05, seed + 3), 5.5, 3, 0.55, seed + 4)) * smoothstep(30, 52, an)
    white = white * (1 - veins * vn[:, None] * 0.8) + np.array([0.34, 0.035, 0.030]) * veins * vn[:, None] * 0.8
    k = smoothstep(0.94, 1.09, t)[:, None]
    a = np.maximum(col, 0.002) * (1 - k) + white * k
    a *= (1 - 0.35 * smoothstep(0.1, 0.9, sa) * smoothstep(8, 34, an))[:, None]  # shade of the upper lid
    c.alb = np.clip(a, 0.0015, 0.85)
    c.rough = np.where(t < 1.05, 0.06, 0.16)
    c.ao[:] = 1.0
    return hero.write_maps(c, "eye", ao_colour=0.0)


def teeth(cid, col=(0.52, 0.45, 0.32), stain=0.3, gum=(0.30, 0.075, 0.070), seed=3, gold=()):
    c = hero.canvas(cid, "teeth")
    m = c.mask("teeth")
    for n in c.names:
        c.transfer(c.mask(n), atlas.HighPart(c.d["high"][n][0]), 1024)
    a = c.alb[m]
    ratio = a[:, 0] / (a[:, 1] + 1e-3)
    g = smoothstep(1.45, 2.0, ratio)[:, None]
    l = lum(a)
    l = l / max(np.percentile(l[g[:, 0] < 0.5], 80), 1e-3)
    P = c.P[m]
    t = np.asarray(col) * (0.45 + 0.6 * np.clip(l, 0, 1.2))[:, None]
    s = nz.fbm01(P, 260, 3, 0.6, seed)
    t = t * (1 - stain * s[:, None] * np.array([0.35, 0.55, 0.75]))
    c.alb[m] = t * (1 - g) + np.asarray(gum) * (0.6 + 0.7 * np.clip(l, 0, 1.2))[:, None] * g
    c.rough[m] = 0.22
    q = c.mask("tongue")
    c.alb[q] = np.clip(c.alb[q] * [0.62, 0.42, 0.40], 0.01, 0.6)
    c.rough[q] = 0.32
    # deeper in the mouth it gets dark
    M = face.marks(c.hero["body"], c.J)
    fr = smoothstep(M["mouth"][1] - 0.055, M["mouth"][1] - 0.016, c.P[:, 1])
    c.alb *= (0.25 + 0.75 * fr)[:, None]
    c.ao = np.maximum(c.ao, 0.80 * fr)  # the baked occlusion is that of a closed mouth
    return hero.write_maps(c, "teeth", ao_strength=0.7, ao_colour=0.4)


# ================================================================ clothes
class Clothes:
    def __init__(self, cid, mat="cloth", img=2048, plain=()):
        """plain: garments whose normal map is not used (lettering, logos)."""
        self.c = c = hero.canvas(cid, mat)
        c.hp = {}
        for n in plain:
            for q in c.d["high"].get(n, ()):
                q.mat = {k: v for k, v in q.mat.items() if k != "normalmap"}
        for n in c.names:
            hs = c.d["high"].get(n)
            m = c.mask(n)
            if hs:
                c.hp[n] = atlas.HighPart(hs[0])
                c.transfer(m, c.hp[n], img)
                c.hit[n] = c.hit[hs[0].name]
        self.J = c.J

    def fab(self, n):
        return Fabric(self.c, n)

    def buttons(self, name, col=(0.45, 0.42, 0.36), rough=0.35, metal=0.0, holes=4, size=1.0, thread=(0.05, 0.05, 0.05)):
        """Buttons of the original garment, painted where they sat."""
        c = self.c
        for n, ce, no, r in c.hero["extra"].get("buttons", ()):
            if n != name:
                continue
            r = r * size
            d = c.P - ce
            k = np.nonzero((np.abs(d).max(1) < r * 2.2) & c.mask(name) & (c.N0 @ no > 0.2))[0]
            if not len(k):
                continue
            u = norm(np.cross([0, 0, 1.0], no) + [1e-6, 0, 0])
            v = np.cross(no, u)
            x, y = d[k] @ u / r, d[k] @ v / r
            q = np.hypot(x, y)
            a = np.zeros(len(c.P))
            a[k] = smoothstep(1.06, 0.94, q)
            sh = np.zeros(len(c.P))
            sh[k] = smoothstep(1.5, 1.0, q)
            c.over(sh * 0.5, np.array([0.4, 0.38, 0.36]), mul=True)
            c.over(a, np.asarray(col) * (0.85 + 0.3 * nz.fbm01(c.P, 300, 2, 0.5, 3))[:, None], rough=rough, metal=metal)
            h = np.zeros(len(c.P))
            h[k] = 0.0016 * smoothstep(1.05, 0.90, q) - 0.0007 * smoothstep(0.80, 0.62, q)
            c.relief_map(h)
            hl = np.zeros(len(c.P))
            for i in range(holes):
                an = np.pi / 4 + i * 2 * np.pi / holes
                hl[k] = np.maximum(hl[k], smoothstep(0.17, 0.10, np.hypot(x - 0.24 * np.cos(an), y - 0.24 * np.sin(an))))
            c.over(hl, np.asarray(thread), rough=0.9)

    def finish(self, double_sided=True, ao_colour=0.30):
        return hero.write_maps(self.c, "cloth", double_sided=double_sided, ao_colour=ao_colour)


def sleeve_uv(f, J, at=0.012):
    """Pattern coordinates that follow the arms beyond the armhole. Returns u, v, mask, distance to the armhole."""
    P = f.P
    u, v = f.uv[:, 0].copy(), f.uv[:, 1].copy()
    arm = np.zeros(len(P))
    hole = np.full(len(P), 9.0)
    for s, sg in SIDES:
        S, E, W = J[s + "UpperArm"], J[s + "LowerArm"], J[s + "Hand"]
        n = norm(np.array([sg * 0.93, 0.0, -0.36]))
        d = (P - (S + [sg * -at, 0, 0])) @ n
        k = (d > 0) & (P[:, 0] * sg > 0)
        a1, a2 = norm(E - S), norm(W - E)
        t1, t2 = (P - S) @ a1, (P - E) @ a2
        low = t2 > 0
        t = np.where(low, np.linalg.norm(E - S) + t2, np.minimum(t1, np.linalg.norm(E - S)))
        ax = np.where(low[:, None], a2, a1)
        c0 = np.where(low[:, None], E, S)
        q = P - c0 - np.sum((P - c0) * ax, -1, keepdims=True) * ax
        fr = norm(np.array([0, 1.0, 0]) - ax * ax[:, 1:2])
        sd = np.cross(ax, fr)
        an = np.arctan2(np.sum(q * sd, -1), np.sum(q * fr, -1))
        u = np.where(k, an * 0.062, u)
        v = np.where(k, -t, v)
        arm = np.where(k, 1.0, arm)
        near_ = P[:, 0] * sg > 0
        hole = np.where(near_, np.minimum(hole, np.abs(d)), hole)
    return u, v, arm, hole


def redye(c, m, col, lo=0.30, hi=0.55, power=0.85):
    """Gives the strongly coloured parts of a photographed thing (red trainers) another colour; light and shade stay."""
    a = c.alb[m]
    sat = (a.max(1) - a.min(1)) / np.maximum(a.max(1), 1e-4)
    w = smoothstep(lo, hi, sat)
    l = lum(a)
    ref = np.percentile(l[w > 0.5], 70)
    c.alb[m] = a * (1 - w[:, None]) + np.clip(np.asarray(col, float) * ((l / ref) ** power)[:, None], 0.004, 0.85) * w[:, None]


def dirty_cloth(c, m, amount=0.35, seed=11, col=(0.42, 0.36, 0.30), folds=0.5):
    """Everyday grime: folds, patches; multiplies so that the pattern stays."""
    f = np.clip(-c.cavity(3.0), 0, 1) * folds + np.clip(1 - c.ao, 0, 1) * 0.4
    n = smoothstep(-0.2, 0.8, nz.fbm(c.P, 9, 5, 0.65, seed)) * (0.5 + nz.fbm01(c.P, 40, 3, 0.6, seed + 1))
    c.over(np.clip((0.7 * n + f) * amount, 0, 1) * m, np.asarray(col), mul=True)


def pocket(f, centre, right, up, w, h, normal, flap=0.0, lift=0.0016, col=None, buttons=False, rounded=0.012):
    """Patch pocket: raised cloth with a stitched outline, optionally with a flap."""
    S = 0.0008
    nx, ny = int((w + 0.02) / S), int((h + 0.02) / S)
    X, Y = np.meshgrid((np.arange(nx) + 0.5) * S - 0.01 - w / 2, (np.arange(ny) + 0.5) * S - 0.01 - h / 2)
    q = np.stack([np.abs(X) - w / 2 + rounded, np.abs(Y) - h / 2 + rounded], -1)
    sd = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - rounded  # <0 inside
    H = lift * smoothstep(0.0012, -0.0012, sd) - 0.0009 * np.exp(-((sd + 0.005) / 0.0010) ** 2) * (np.sin(np.arctan2(Y, X) * 90) * 0.4 + 0.6)
    if flap:
        e = Y - (-h / 2 + flap) + 0.010 * (1 - (np.abs(X) / (w / 2)) ** 1.3)
        H = H + 0.0014 * smoothstep(0.0012, -0.0012, e) * (sd < 0.001) - 0.0009 * np.exp(-((e + 0.005) / 0.0010) ** 2) * (sd < 0)
    H = H - H.min()
    c = f.c
    im = decal(c, f.m, H[::1], centre, right, up, w + 0.02, normal)
    base = decal(c, f.m, np.full_like(H, 1.0), centre, right, up, w + 0.02, normal)
    k = -H.min()
    lvl = decal(c, f.m, np.full_like(H, H[0, 0]), centre, right, up, w + 0.02, normal)
    c.relief_map(np.where(base > 0.5, im - lvl, 0), 1.0)
    edge = decal(c, f.m, np.exp(-(sd / 0.0016) ** 2), centre, right, up, w + 0.02, normal)
    c.over(edge * 0.5, np.array([0.45, 0.42, 0.40]), mul=True)
    if flap:
        c.over(decal(c, f.m, np.exp(-(e / 0.0018) ** 2) * (sd < 0), centre, right, up, w + 0.02, normal) * 0.55, np.array([0.40, 0.38, 0.36]), mul=True)
    return base


def front_point(c, m, x, z):
    """The point of the outermost garment surface at (x, z), seen from the front (or the closest there is)."""
    P = c.P[m]
    P = P[P[:, 1] > np.median(P[:, 1])]
    d = np.linalg.norm(P[:, [0, 2]] - [x, z], axis=1)
    q = P[d < max(0.006, d.min() + 0.004)]
    return q[np.argmax(q[:, 1])]


# ================================================================ hair
def brow_line(t, line):
    """line: dict(inner, outer, z_in, z_mid, z_out, thick) in metres from the middle between the eyes. Returns x, z, thickness at 0..1."""
    x = line.get("inner", 0.0115) + (line.get("outer", 0.052) - line.get("inner", 0.0115)) * t
    z = np.interp(t, [0, 0.30, 0.62, 1.0], [line["z_in"], 0.45 * line["z_in"] + 0.55 * line["z_mid"] + 0.0008, line["z_mid"], line["z_out"]])
    return x, z, line.get("thick", 0.0050) * (1 - 0.55 * t)


class Head(hr.Hair):
    """Hair with the face's landmarks at hand."""

    def __init__(self, cid, seed=1, covers=True):
        d = hero.load(cid)
        super().__init__(d["body"], d["J"], d["cover"] if covers else (), seed)
        self.cid, self.d = cid, d
        self.M = face.marks(self.b, self.J)
        self.sc = self.b.extra["g_scalp"]
        self.outer = 1.0 - self.b.extra.get("inner", np.zeros(len(self.b.co)))
        self.hp = atlas.HighPart(self.b)
        from scipy.spatial import cKDTree
        self.bt = cKDTree(self.b.co)

    def roots(self, mask, n, seed=None, weight=None, jitter=0.0):
        return super().roots(np.asarray(mask, float) * self.outer, n, seed, weight, jitter)

    def under(self, name, drop=0.004):
        """1 for skin points below the lower edge of a hat."""
        g = self.d["groups"]["cloth"]
        A = g["atlas"]
        v = np.unique(A.lv[np.repeat(A.pid, A.lt) == g["names"].index(name)])
        Q = A.co[v]
        c = self.centre
        a, b = np.arctan2(Q[:, 0], Q[:, 1] - c[1]), np.arctan2(self.b.co[:, 0], self.b.co[:, 1] - c[1])
        bins = np.linspace(-np.pi, np.pi, 41)
        lo = np.array([Q[(a >= p) & (a < q), 2].min() if ((a >= p) & (a < q)).any() else np.nan for p, q in zip(bins[:-1], bins[1:])])
        mid = 0.5 * (bins[1:] + bins[:-1])
        ok = np.isfinite(lo)
        z = np.interp(b, mid[ok], lo[ok], period=2 * np.pi)
        return (self.b.co[:, 2] < z - drop).astype(float)

    def scalp_point(self, d):
        """Where a ray from the middle of the head leaves the skin, and the normal there."""
        d = norm(np.asarray(d, float))
        k = (self.sc > 0.3)
        q = self.b.co[k] - self.centre
        t = np.argmax(norm(q) @ d)
        p, n, _ = self.project((self.centre + d * np.linalg.norm(q[t]))[None], d[None])
        return p[0], n[0]

    def bun(self, T, N, radius=0.034, n=26, width=0.016, squash=0.8, cols=(0, 1, 2, 3), segs=6, turns=(0.55, 0.9), loose=0.12):
        """Hair wound around itself at T."""
        c = T + N * radius * squash * 0.75
        x = norm(np.cross(N, [0, 0, 1.0]))
        F = np.stack([x, np.cross(N, x), N], -1)
        P, O = [], []
        st = 14
        for i in range(n):
            ax = norm(self.rng.normal(0, 1, 3) * [0.55, 0.55, 1.0])
            u = norm(np.cross(ax, self.rng.normal(0, 1, 3)))
            v = np.cross(ax, u)
            a = np.linspace(0, 2 * np.pi * self.rng.uniform(*turns), st + 1)
            lat = self.rng.uniform(-0.55, 0.55)
            q = np.sqrt(1 - lat * lat) * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) + lat * ax
            r_ = radius * self.rng.uniform(0.90, 1.0 + loose) * (1 + loose * 0.5 * np.sin(a * 1.7 + i))[:, None]
            P.append(c + (q * r_ * [1, 1, squash]) @ F.T)
            O.append(norm((q * [1, 1, 1 / squash]) @ F.T))
        return self.cards(np.array(P), np.array(O), width * self.rng.uniform(0.8, 1.2, n), self.rng.choice(np.asarray(cols), n), None, segs, (0.7, 1, 1, 0.9, 0.6), bow=0.20, flat=0.0, round_=0.30, morph=False)

    def rolls(self, mask, n, crown=(0, -0.25, 1.0), radius=(0.0085, 0.0120), width=0.029, cols=(0, 1, 2, 3), segs=8, seed=1, turn=(-55, 255), lift=0.002, spread=0.28, layers=((1.0, 1.0), (0.62, 0.85)), flow=None, tuck=0.22):
        """Hair set on rollers: every lock is a ribbon wound once around, tumbling away from the crown."""
        ix, R, N = self.roots(mask, n, seed)
        n = len(R)
        T = self.centre + norm(np.asarray(crown, float)) * 0.10
        F = R - T if flow is None else flow(R, N)
        F = norm(F - np.sum(F * N, -1, keepdims=True) * N)
        A = np.cross(N, F)
        a = self.rng.normal(0, spread, n)[:, None]
        F = F * np.cos(a) + A * np.sin(a)
        r = self.rng.uniform(*radius, n)
        t = np.linspace(0, 1, 19)
        an = np.radians(turn[0] + (turn[1] - turn[0]) * t)
        for k, (q, w) in enumerate(layers):
            rr = (r[:, None] * q) * (1 - tuck * t[None] ** 2)
            C = R + N * (r + lift)[:, None] + F * (r * 0.35)[:, None]
            d = -F[:, None] * np.cos(an)[None, :, None] + N[:, None] * np.sin(an)[None, :, None]
            P = C[:, None] + d * rr[..., None]
            sag = self.rng.normal(0, 0.10, (n, 1, 3)) * (t[None, :, None] - 0.3) * r[:, None, None]
            self.cards(P + sag, d, width * w * self.rng.uniform(0.85, 1.15, n), self.rng.choice(np.asarray(cols), n), ix, segs, (0.90, 1.0, 1.0, 1.0, 0.85), bow=0.05, flat=0.22, round_=0.30)
        return ix, R, N

    def strands_from(self, R, D, length, width, col=4, segs=5, gravity=1.0, curl=0.08, gap=0.006, stick=0.0, lift=0.4, k=0.3, tile=None, bow=0.12, round_=0.25, flat=0.0, steps=14, slack=0.05, follow=None, profile=(0.8, 1.0, 1.0, 0.8, 0.5), bones=None):
        """Single locks from given points and directions."""
        R, D = np.atleast_2d(np.asarray(R, float)), np.atleast_2d(np.asarray(D, float))
        n = len(R)
        _, j = self.bt.query(R)
        Q, O = self.grow(R, norm(D), D, length, gap=gap, lift=lift, gravity=gravity, stick=stick, curl=curl, steps=steps, slack=slack, follow=follow, k=k, sink=0.0)
        self.cards(Q, O, width, np.broadcast_to(col, (n,)) if tile is None else None, j, segs, profile, bow=bow, bones=bones, flat=flat, round_=round_, tile=tile)
        return Q

    def project(self, P, N=None):
        """Points onto the body surface. Returns positions, normals, nearest vertices."""
        P = np.asarray(P, float)
        n = np.broadcast_to(np.array([0, 1.0, 0]) if N is None else np.asarray(N, float), P.shape)
        i, b, _ = self.hp.lookup(P, n, 16, 0.01)
        q = np.einsum("nkc,nk->nc", np.stack([self.hp.A[i], self.hp.B[i], self.hp.C[i]], 1), b)
        return q, self.hp.normal(i, b), self.bt.query(q)[1]

    def lashes(self, W=None):
        p = self.d["extra"]["lashes"]
        t = p.tris()
        key = np.concatenate([p.lv[:, None], np.round(p.uv * 1e5)], 1)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.ravel()
        x, y, w, h = hr.TILE["lash"]
        uv = p.uv[first] % 1.00001
        uv = np.stack([(x + uv[:, 0] * w) / hr.SIZE, 1 - (y + (1 - uv[:, 1]) * h) / hr.SIZE], -1)
        co = p.co[p.lv[first]]
        md = {}
        dd, j = self.bt.query(co, k=4)
        wt = 1 / (dd + 1e-4)
        wt /= wt.sum(1, keepdims=True)
        for m in self.morphs:
            md[m] = np.einsum("nk,nkc->nc", wt, self.D[m][j])
        self.raw(co, p.vnormals()[p.lv[first]], uv, inv[t], p.W[p.lv[first]], md)

    def brows(self, line, n=16, length=0.0115, width=0.0062, bushy=0.0, lift=0.18, segs=1, rows=2):
        M = self.M
        for sg, e in ((-1, M["eye"]["L"]), (1, M["eye"]["R"])):
            for r in range(rows):
                t = (np.arange(n) + self.rng.uniform(0.2, 0.8, n)) / n
                x, z, th = brow_line(t, line)
                z = z + (r - (rows - 1) / 2) * th * 0.9 - 0.15 * th + self.rng.normal(0, 0.0006, n)
                P = np.stack([x * sg, np.full(n, M["ey"] + 0.030), M["ez"] + z], -1)
                P, N, ix = self.project(P)
                up = np.interp(t, [0, 0.25, 0.6, 1.0], [1.5, 0.8, 0.28, -0.25]) + self.rng.normal(0, 0.10 + 0.25 * bushy, n) - 0.25 * (r > 0) * t
                F = hr.flat_on(N, np.stack([np.full(n, sg * 1.0), np.zeros(n), up], -1))
                L = length * np.interp(t, [0, 0.3, 1], [0.8, 1.05, 0.85]) * self.rng.uniform(0.9, 1.15 + bushy, n)
                Q, O = self.grow(P, N, F, L, gap=0.0010, lift=lift + 0.35 * bushy, gravity=0.03, stick=0.75, curl=0.03 + 0.08 * bushy, steps=6, slack=0.0010, sink=0.0010)
                self.cards(Q, O, width * self.rng.uniform(0.85, 1.15, n), None, ix, segs, (1.0, 0.85, 0.6), bow=0.06, bones="root", tile=["brow%d" % k for k in self.rng.integers(0, 3, n)], flat=0.0, round_=0.12)

    def comb(self, mask, n, flow, length, width, cols=(0, 1, 2, 3), segs=3, seed=1, gap=0.003, lift=0.2, gravity=0.2, stick=0.7, curl=0.05, slack=0.004, follow=None, k=0.55, steps=9, vary=0.2,
             profile=(0.9, 1.0, 0.75), bow=0.10, flat=0.45, round_=0.22, bones=None, weight=None, jitter=0.003, tile=None, sink=0.0015, helix=None, twist=0.0, spread=0.0, floor=None):
        """Roots spread over a mask, combed along flow(P, N). length/width: numbers or fn(P)."""
        ix, R, N = self.roots(mask, n, seed, weight, jitter)
        n = len(R)
        F = flow(R, N) if callable(flow) else np.broadcast_to(np.asarray(flow, float), R.shape)
        if spread:
            F = norm(F) + self.rng.normal(0, spread, F.shape)
        L = (length(R) if callable(length) else np.full(n, float(length))) * self.rng.uniform(1 - vary, 1 + vary, n)
        W = (width(R) if callable(width) else np.full(n, float(width))) * self.rng.uniform(1 - vary * 0.7, 1 + vary * 0.7, n)
        fl = follow if follow is not None else (lambda p, m, t: flow(p, m)) if callable(flow) else None
        Q, O = self.grow(R, N, hr.flat_on(N, F), L, gap=gap, lift=lift, gravity=gravity, stick=stick, curl=curl, steps=steps, slack=slack, follow=fl, k=k, sink=sink)
        if floor is not None:  # nothing hangs lower than this
            keep = Q[:, :, 2].min(1) > (floor(R) if callable(floor) else floor)
            Q, O, W, ix, R, N, n = Q[keep], O[keep], W[keep], ix[keep], R[keep], N[keep], int(keep.sum())
            tile = [t for t, q in zip(tile, keep) if q] if isinstance(tile, list) else tile
        if tile == "short":
            tile = [hr.SHORT[i] for i in self.rng.choice(np.asarray(cols), n)]
        self.cards(Q, O, W, self.rng.choice(np.asarray(cols), n) if tile is None else None, ix, segs, profile, bow=bow, bones=bones, flat=flat, round_=round_, tile=tile, helix=helix, twist=twist)
        return ix, R, N, Q, O

    def shell(self, mask, offsets=(0.002, 0.004), scale=0.030, seed=5, bones=None, thin=0.0):
        """Layers of skin lifted off the scalp that carry a picture of short hair: a soft outline for very short cuts."""
        b = self.b
        keep = np.minimum.reduceat(np.asarray(mask, float)[b.lv], b.ls) > 0.5
        q = b.copy()
        q.extra["_i"] = np.arange(len(b.co), dtype=float)
        q = q.keep_faces(keep)
        ix = q.extra["_i"].astype(int)
        t = q.tris()
        lv, ls, lt = q.lv, q.ls, q.lt
        face_of = np.repeat(np.arange(len(lt)), lt)
        c = np.add.reduceat(q.co[lv], ls, axis=0) / lt[:, None]
        n = norm(np.add.reduceat(self.vn[ix][lv], ls, axis=0))
        rng = np.random.default_rng(seed)
        x, y, w, h = hr.TILE["fuzz"]
        for o in offsets:
            dn = norm(np.array([0, -0.35, -1.0]) - np.sum(np.array([0, -0.35, -1.0]) * n, -1, keepdims=True) * n)
            sd = np.cross(n, dn)
            d = q.co[lv] - c[face_of]
            u = np.sum(d * sd[face_of], -1) / scale * 256
            v = np.sum(d * dn[face_of], -1) / scale * 256
            cu, cv = rng.uniform(x + 60, x + w - 60, len(lt)), rng.uniform(y + 60, y + h - 60, len(lt))
            u, v = np.clip(u + cu[face_of], x + 1, x + w - 1), np.clip(v + cv[face_of], y + 1, y + h - 1)
            uv = np.stack([u / hr.SIZE, 1 - v / hr.SIZE], -1)
            co = q.co[lv] + self.vn[ix][lv] * o
            W = np.zeros((len(co), self.b.W.shape[1]))
            W[:, skel.HERO_IDX["Head"]] = 1
            self.raw(co, self.vn[ix][lv], uv, t, W, {m: self.D[m][ix][lv] for m in self.morphs})
        return len(t) * len(offsets)

    def save(self, style, seed=1, lash_gain=1.0, out=OUT_HUMANS, **kw):
        lash = pack("makehuman_system_assets") / "eyelashes/eyelashes01/eyelashes01.png"
        A = hr.atlas(style, seed, lash, lash_gain)
        C, N, R = hr.maps(A, **kw)
        b = "%s_hair" % self.cid
        rgba = np.concatenate([atlas.to_srgb(C[..., :3]), C[..., 3:]], -1)
        atlas.save_png(out / (b + "_diff.png"), rgba, "RGBA")
        atlas.save_png(out / (b + "_nor.png"), atlas.encode_normal(N))
        atlas.save_jpg(out / (b + "_arm.jpg"), R, 90)
        return dict(diff=b + "_diff.png", nor=b + "_nor.png", arm=b + "_arm.jpg", alpha="cutout", double_sided=True, kind="hair")
