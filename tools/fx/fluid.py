"""Gas solver and volume renderer on the GPU, driven from Python. See fluid.cl and volrender.cl for the maths.

    f = Fluid((256, 256, 256), seed=1)
    f.step(dt, ...)            one time step; every setting is a keyword of the methods below
    img = f.render(512, ...)   float32 (h, w, 4): light from above, fire radiance, light from the right, opacity"""
import os

import numpy as np
from scipy.ndimage import gaussian_filter

from clgpu import Context

HERE = os.path.dirname(os.path.abspath(__file__))
NV = 64
_ctx = None


def context():
    global _ctx
    _ctx = _ctx or Context()
    return _ctx


def noise_volume(seed, n=NV, lo=5.0, hi=22.0, beta=1.9):
    """Periodic noise: xyz = divergence free vector noise, w = scalar noise. Unit variance each. Lumps are about 8 lattice cells wide."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(n) * n
    kz, ky, kx = np.meshgrid(f, f, f, indexing="ij")
    k = np.sqrt(kx * kx + ky * ky + kz * kz)
    amp = np.where((k >= lo) & (k <= hi), 1.0 / np.maximum(k, 1) ** beta, 0.0)
    pot = [np.fft.fftn(rng.standard_normal((n, n, n))) * amp for _ in range(4)]
    i = 1j
    vx = np.fft.ifftn(i * (ky * pot[2] - kz * pot[1])).real
    vy = np.fft.ifftn(i * (kz * pot[0] - kx * pot[2])).real
    vz = np.fft.ifftn(i * (kx * pot[1] - ky * pot[0])).real
    s = np.fft.ifftn(pot[3]).real
    v = np.stack([vx, vy, vz], -1)
    v /= v.std()
    s = (s - s.mean()) / s.std()
    return np.concatenate([v, s[..., None]], -1).astype(np.float32)


class Fluid:
    def __init__(self, shape, seed=1, ground=False, noise=None):
        self.nx, self.ny, self.nz = shape
        self.shape, self.ground = shape, int(ground)
        self.n = self.nx * self.ny * self.nz
        self.nf = (self.nx + 1) * (self.ny + 1) * (self.nz + 1)
        self.faces = (self.nx + 1, self.ny + 1, self.nz + 1)
        c = self.cl = context()
        src = open(os.path.join(HERE, "fluid.cl")).read() + open(os.path.join(HERE, "volrender.cl")).read()
        prog = c.build(src, f"-DNX={self.nx} -DNY={self.ny} -DNZ={self.nz} -DNV={NV}")
        self.k, self.prog = {}, prog
        self.S = c.floats(self.n * 4)
        self.S1 = c.floats(self.n * 4)
        self.S2 = c.floats(self.n * 4)
        self.vel = [c.floats(self.nf) for _ in range(3)]
        self.vtmp = [c.floats(self.nf) for _ in range(3)]
        self.v1 = c.floats(self.nf)
        self.p = c.floats(self.n)
        self.b = c.floats(self.n)
        self.div = c.floats(self.n)
        self.rows = c.floats(self.ny * self.nz)
        self.noise = c.upload(noise if noise is not None else noise_volume(seed))
        self.levels = []
        s = shape
        while min(s) % 2 == 0 and min(s) > 4:
            s = tuple(q // 2 for q in s)
            m = s[0] * s[1] * s[2]
            self.levels.append((s, c.floats(m), c.floats(m)))
        self.t = 0.0
        self.R = None

    def run(self, name, size, *a, **kw):
        k = self.k.get(name)
        if k is None:
            k = self.k[name] = self.cl.kernel(self.prog, name)
        k(size, *a, **kw)

    def close(self):
        """Give the graphics memory back right away (others use the card too)."""
        bufs = [self.S, self.S1, self.S2, self.v1, self.p, self.b, self.div, self.rows, self.noise] + [getattr(self, q, None) for q in ("E", "gp", "gv", "gg")]
        bufs += self.vel + self.vtmp + [b for l in self.levels for b in l[1:]] + [v for v in (self.R or {}).values()]
        for b in bufs:
            if hasattr(b, "release"):
                b.release()

    # -------------------------------------------------------------- pressure
    def _smooth(self, p, b, s, h2, n):
        for _ in range(n):
            for col in (0, 1):
                self.run("mg_smooth", (s[0] // 2, s[1], s[2]), p, b, *s, col, self.ground, h2)

    def _vcycle(self, lvl, p, b, s, h2, pre, post):
        if lvl == len(self.levels):
            self._smooth(p, b, s, h2, 24)
            return
        cs, cp, cb = self.levels[lvl]
        self._smooth(p, b, s, h2, pre)
        self.run("mg_restrict", cs, p, b, cb, *s, self.ground, h2)
        self.cl.fill(cp, 0.0)
        self._vcycle(lvl + 1, cp, cb, cs, h2 * 4, pre, post)
        self.run("mg_prolong", s, p, cp, *s, self.ground)
        self._smooth(p, b, s, h2, post)

    def project(self, cycles=2):
        self.run("rhs", self.shape, *self.vel, self.div, self.b)
        for _ in range(cycles):
            self._vcycle(0, self.p, self.b, self.shape, 1.0, 2, 2)
        self.run("project", self.faces, self.p, *self.vel, self.ground)

    # -------------------------------------------------------------- stepping
    def max_vel(self):
        self.run("row_max", (self.ny, self.nz), *self.vel, self.rows)
        return float(self.cl.read(self.rows).max())

    def size(self, cut=0.12):
        """Radius (in cells) of a ball with the volume of all the gas, and the height of its centre."""
        self.run("row_gas", (self.ny, self.nz), self.S, self.rows, float(cut))
        r = self.cl.read(self.rows, shape=(self.nz, self.ny))
        v = float(r.sum())
        return (3 * v / (4 * np.pi)) ** (1 / 3), float((r.sum(0) * (np.arange(self.ny) + 0.5)).sum() / max(v, 1))

    def emit(self, blobs, dt, ragged=(0.35, 0.1, 0.0)):
        """blobs: list of (x, y, z, radius, vx, vy, vz, softness, smoke, temperature, fuel, velocity weight) in cells."""
        if not len(blobs):
            return
        e = np.asarray(blobs, np.float32).reshape(-1, 12)
        self.E = self.cl.upload(e)
        self.run("emit", self.faces, self.S, *self.vel, self.noise, self.E, len(e), float(dt), tuple(float(q) for q in ragged) + (0.0,) * (4 - len(ragged)))

    def step(self, dt, buoy=(0, 0), confine=(0, 1e9), stir=(0, 0.1, 0.5), stir_speed=1.0, stir_mask=(1, 1), wind=0.0, drag=0.0,
             burn=(0, 0, 0, 0), cool=(0, 0, 0, 0), vary=(0, 0.1, 0.0, 0.0), border=(0.72, 30, 0), calm=6.0, sharp=1.0, vsharp=1.0, cycles=2, emit=None,
             ragged=(0.35, 0.1, 0.0), swell=(0, 0), diffuse=(0, 0, 0), mid=(0, 0, 0), crisp=(0, 0.5)):
        f3 = self.faces
        border = tuple(border) + (0.0, 0.10)[len(border) - 2:]
        d = float(dt)
        # 1. carry everything along
        self.run("adv_s1", self.shape, self.S, *self.vel, self.S1, d)
        self.run("adv_s2", self.shape, self.S, self.S1, *self.vel, self.S2, d, float(sharp))
        for c in range(3):
            self.run("adv_v1", f3, *self.vel, self.vel[c], self.v1, d, c)
            self.run("adv_v2", f3, *self.vel, self.vel[c], self.v1, self.vtmp[c], d, c, float(vsharp))
        self.S, self.S2 = self.S2, self.S
        self.vel, self.vtmp = self.vtmp, self.vel
        # 2. new gas
        if emit is not None:
            self.emit(emit, d, ragged)
        # 3. chemistry
        fl = lambda t, n=4: tuple(float(q) for q in t) + (0.0,) * (n - len(t))
        self.run("combust", self.shape, self.S, self.div, self.noise, d, fl(burn), fl(cool), fl(vary), fl(border), fl(swell), fl(mid), fl(crisp))
        if any(diffuse):                                                # cells^2 / s for smoke, temperature, fuel
            self.run("diffuse", self.shape, self.S, self.S1, tuple(min(float(q) * d, 0.16) for q in diffuse) + (0.0,))
            self.S, self.S1 = self.S1, self.S
        # 4. forces
        self.run("curl", self.shape, *self.vel, self.S1)
        self.run("forces", self.shape, self.S, self.S1, self.noise, self.S2,
                 fl((buoy[0], buoy[1], confine[0], confine[1])), fl((stir[0], stir[1], self.t * stir_speed, stir[2])),
                 fl((stir_mask[0], stir_mask[1], 0.0, wind)), fl(mid))
        self.run("apply_force", f3, self.S2, *self.vel, d, float(np.exp(-drag * d)), self.ground)
        if calm:
            self.run("calm_border", f3, *self.vel, float(border[0]), float(calm) * d * 60, float(border[2]))
        # 5. volume conservation
        self.project(cycles)
        self.t += d

    # -------------------------------------------------------------- grains
    def add_grains(self, pos, vel, weight, follow):
        """Specks of dust: positions and velocities in cells, weight = extinction they add, follow = how light they are."""
        c = self.cl
        self.ng = len(pos)
        self.gp = c.upload(np.concatenate([pos, np.reshape(weight, (-1, 1))], 1).astype(np.float32))
        self.gv = c.upload(np.concatenate([vel, np.reshape(follow, (-1, 1))], 1).astype(np.float32))
        self.gg = c.floats(self.n)

    def move_grains(self, dt, drag=30.0, fall=0.0, floor=0.5):
        self.run("grains_move", self.ng, self.gp, self.gv, *self.vel, float(dt), float(drag), float(fall), float(floor))

    def splat_grains(self, k):
        self.run("grains_clear", self.n, self.gg)
        self.run("grains_splat", self.ng, self.gp, self.gg)
        self.run("grains_add", self.n, self._rbuf()["sig"], self.gg, float(k))

    # -------------------------------------------------------------- rendering
    def _rbuf(self):
        if self.R is None:
            c = self.cl
            self.R = dict(sig=c.floats(self.n), emi=c.floats(self.n), L=c.floats(self.n * 2),
                          low=c.floats(self.n // 64), glow=c.floats(self.n // 64))
        return self.R

    def cl_img(self, w):
        """A square single channel picture on the card, starts black."""
        R = self._rbuf()
        if ("img1", w) not in R:
            R[("img1", w)] = self.cl.floats(w * w)
        return R[("img1", w)]

    def prep(self, smoke=(0.3, 0.0, 1.0, 1.0), flame=(0.0, 0.1, 1.0, 1.0), emission=(4.0, 1.0, 1.0, 0.0), tear=(0, 0, 1)):
        """tear = (how much 0..1, share of the smoke that is gone 0..1, softness[, by rank]): erosion along threads drawn out by the flow."""
        R = self._rbuf()
        fl = lambda t: tuple(float(q) for q in t) + (0.0,) * (4 - len(t))
        ranked, tear = (tear, (0, 0, 1)) if len(tear) > 3 and tear[3] else (None, tear[:3])
        if tear[0] > 0:
            H = R.setdefault("hist", self.cl.floats(256))
            self.cl.fill(H, 0.0)
            self.run("strength_hist", self.n, self.S, H, 0.15)
            h = self.cl.read(H, np.int32).astype(float)
            c = np.cumsum(h)
            if c[-1] > 0:
                q = lambda f: float(np.interp(f * c[-1], c, np.arange(1, 257) / 256.0))
                share, soft = tear[1], tear[2]
                lo = q(max(share - soft, 0)) if share > soft else q(0) - (soft - share) * 0.5
                hi = q(min(share + soft, 1)) + max(share + soft - 1, 0) * 0.5
                tear = (tear[0], lo, max(hi, lo + 0.02))
            else:
                tear = (0, 0, 1)
        self.run("prep", self.n, self.S, R["sig"], R["emi"], fl(smoke), fl(flame), fl(emission), fl(tear))
        if ranked and ranked[0] > 0:
            H = R.setdefault("ranks", self.cl.floats(1024))
            self.cl.fill(H, 0.0)
            self.run("rank_hist", self.n, self.S, R["sig"], H, 256.0 / max(smoke[0], 1e-9))
            c = np.concatenate([[0.0], np.cumsum(self.cl.read(H, np.int32).astype(float))])
            R["cdf"] = self.cl.upload((c / max(c[-1], 1.0)).astype(np.float32), R.get("cdf"))
            self.run("rank_tear", self.n, self.S, R["sig"], R["cdf"], float(ranked[0]), float(ranked[1] - ranked[2]), float(ranked[1] + ranked[2]))

    def thin_strays(self, much, radius=0.05, lo=0.05, hi=0.35):
        """Clouds dissolve from the outside in: smoke with little other smoke within `radius` (part of the width) fades first."""
        if much <= 0:
            return
        R = self._rbuf()
        self.run("down4", (self.nx // 4, self.ny // 4, self.nz // 4), R["sig"], R["low"])
        q = gaussian_filter(self.cl.read(R["low"], shape=(self.nz // 4, self.ny // 4, self.nx // 4)), radius * self.nx / 4, mode="nearest", truncate=3)
        self.cl.upload((q / max(float(q.max()), 1e-9)).astype(np.float32), R["low"])
        self.run("thin_strays", self.shape, R["sig"], R["low"], float(much), float(lo), float(hi))

    def max_sig(self):
        self.run("row_max_abs", (self.ny, self.nz), self.R["sig"], self.rows)
        return float(self.cl.read(self.rows).max())

    def glow(self, radius=0.10, amount=1.0):
        """Light of the fire spreading into the smoke around it: a wide falloff kernel, applied at a quarter of the resolution."""
        R = self._rbuf()
        s = (self.nz // 4, self.ny // 4, self.nx // 4)
        self.run("down4", (self.nx // 4, self.ny // 4, self.nz // 4), R["emi"], R["low"])
        e = self.cl.read(R["low"], shape=s)
        if amount <= 0 or e.max() <= 0:
            self.cl.fill(R["glow"], 0.0)
            return
        key = (s, radius)
        if getattr(self, "_gk", None) is None or self._gk[0] != key:
            pad = tuple(2 * q for q in s)
            ax = [np.minimum(np.arange(q), q - np.arange(q)).astype(np.float32) for q in pad]
            r = np.sqrt(ax[0][:, None, None] ** 2 + ax[1][None, :, None] ** 2 + ax[2][None, None, :] ** 2)
            lam = radius * s[2]
            k = np.exp(-r / lam) / (r * r + 0.6)
            self._gk = (key, pad, np.fft.rfftn(k))
        _, pad, kf = self._gk
        g = np.fft.irfftn(np.fft.rfftn(e, pad) * kf, pad)[:s[0], :s[1], :s[2]] * 4.0 / (4 * np.pi) * amount
        self.cl.upload(np.maximum(g, 0).astype(np.float32), R["glow"])

    def _soften(self, r, k, passes=3):
        """Sideways spread of the light: shadows deep inside get soft edges, sunlit surfaces keep their detail."""
        R = self._rbuf()
        if "L1" not in R:
            R["L1"], R["L2"] = self.cl.floats(self.n * 2), self.cl.floats(self.n * 2)
        a, b = R["L1"], R["L2"]
        self.cl.copy(R["L"], a)
        for axis, size, sel in ((2, (self.nx, self.ny), (1.0, 1.0)), (0, (self.ny, self.nz), (1.0, 0.0)), (1, (self.nx, self.nz), (0.0, 1.0))):
            for _ in range(passes):
                self.run("light_blur", size, a, b, axis, r, sel)
                a, b = b, a
        self.run("light_mix", self.n, R["L"], a, k)

    def render(self, width, height=None, persp=0.25, octaves=(0.55, 0.45, 5), glow_gain=1.0, paths=0, albedo=0.85, g=0.35, bounces=24, view=(0.5, 0.5, 1.0), spread=(0.022, 1.25)):
        """Returns premultiplied light / radiance and opacity. paths > 0 adds real multiple scattering (samples per pixel)."""
        R = self._rbuf()
        height = height or width * self.ny // self.nx
        if R.get("size") != (width, height):
            R["img"] = self.cl.floats(width * height * 4)
            R["acc"] = self.cl.floats(width * height * 4)
            R["size"] = (width, height)
        vw = tuple(float(q) for q in view) + (0.0,)
        if paths:
            octaves = (0.0, 1.0, 1)
        self.run("light_top", (self.nx, self.nz), R["sig"], R["L"], float(octaves[0]), float(octaves[1]), int(octaves[2]))
        self.run("light_right", (self.ny, self.nz), R["sig"], R["L"], float(octaves[0]), float(octaves[1]), int(octaves[2]))
        if spread[0] > 0 and not paths:
            self._soften(max(1, int(round(spread[0] * self.nx))), float(spread[1]))
        self.run("march", (width, height), R["sig"], R["emi"], R["L"], R["glow"], R["img"], width, height, float(persp), float(glow_gain), vw)
        img = self.cl.read(R["img"], shape=(height, width, 4)).copy()
        if not paths:
            return img
        smax = max(self.max_sig(), 1e-4)
        self.run("tau_top", (self.nx, self.nz), R["sig"], R["L"])
        self.run("tau_right", (self.ny, self.nz), R["sig"], R["L"])
        self.cl.fill(R["acc"], 0.0)
        chunk, done = 8, 0
        while done < paths:
            self.run("trace_paths", (width, height), R["sig"], R["emi"], R["L"], R["acc"], width, height, chunk, 1000 + done, float(persp), smax,
                     float(albedo), float(g), int(bounces), vw)
            self.cl.finish()
            done += chunk
        acc = self.cl.read(R["acc"], shape=(height, width, 4)) * (chunk / done)
        return img, acc
