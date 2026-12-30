"""Explosions, smoke and dust: 64-frame flipbooks, each one a real 3D gas simulation (fluid.py) seen by a volume renderer.

    python flipbooks_gas.py explosion_a [--n 256] [--quick] [--no-save]

--quick runs at 128 cells and only writes preview pages (name_wip_*) to shots/fx. Same seed, same pictures."""
import argparse
import time

import numpy as np

from fluid import Fluid
from fxlib import SHOTS, bleed, cell_fade, channels_view, check_margins, down, lerp, pack, save_png, sheet, smoothstep

CELL = 256
KEYS = [0, 1, 2, 3, 4, 6, 8, 11, 14, 18, 22, 26, 31, 38, 47, 57]


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def veil(a, depth=4.2):
    """Density factor for a cloud that should look `a` times as opaque as at full density (fading the density itself looks like a jump)."""
    return float(min(1.0, -np.log(1 - 0.985 * np.clip(a, 0, 1)) / depth))


class Effect:
    """One simulation. Lengths are parts of the cell, times are seconds, so every grid size gives the same event."""
    frames, seconds, best = 64, 1.2, 256
    t_first = 0.01                                           # simulation time of frame 0
    seed = 1
    centre = (0.5, 0.45, 0.5)
    ground = False
    cfl, dt_max = 3.0, 0.0065
    persp = 0.25
    view = (0.5, 0.5, 1.0)
    smoke_rgb = (0.10, 0.09, 0.08)                           # only for the previews

    def __init__(self, n):
        self.n = n
        self.u = n / 128.0                                   # how much finer than the reference grid
        self.rng = np.random.default_rng(self.seed)
        self.f = Fluid(self.shape(n), seed=self.seed, ground=self.ground)
        self.c0 = np.array(self.centre)
        self.setup()

    def shape(self, n): return (n, n, n)
    def setup(self): ...
    def settings(self, t, dt): return {}
    def after_step(self, t, dt): ...
    def before_light(self, lk, m): ...
    def look(self, t, x): raise NotImplementedError

    def time_of(self, i):
        return self.t_first + i * self.seconds / self.frames

    def advance(self, t, tend):
        f = self.f
        while t < tend - 1e-6:
            dt = min(self.cfl / max(f.max_vel(), 1.0), self.dt_max)
            left = tend - t
            dt = left if left <= dt else (left * 0.5 if left < 2 * dt else dt)
            f.step(dt, **self.settings(t, dt))
            self.after_step(t, dt)
            t += dt
            self.steps += 1
        return t

    def run(self, ss=2, log=True):
        t, out, t0 = 0.0, [], time.time()
        self.steps = 0
        for i in range(self.frames):
            t = self.advance(t, self.time_of(i))
            out.append(self.shoot(t, i / (self.frames - 1), ss))
        if log:
            print(f"{type(self).__name__}: {self.steps} steps, {time.time() - t0:.1f} s at {self.n}^3")
        self.f.close()
        return out

    def shoot(self, t, x, ss):
        """Render one frame. Returns straight (not premultiplied) R G B A."""
        lk = self.look(t, x)
        f = self.f
        k = 128.0 / self.n
        s, fl = lk["smoke"], lk.get("flame", (0, 0.1, 1, 1))

        def fill(m):
            f.prep(smoke=(s[0] * k * m, *s[1:]), flame=(fl[0] * k, *fl[1:]), emission=lk.get("emission", (4, 0, 0, 0)), tear=lk.get("tear", (0, 0, 1)))
            self.before_light(lk, m)
        fill(1.0)
        if "cover" in lk:                                    # look for the density that gives the planned opacity: an even fade, whatever the gas does
            see = lambda: float(f.render(128, 128, persp=self.persp, octaves=(0, 0.5, 1), view=self.view, spread=(0, 0))[..., 3].mean())
            if lk["cover"] >= 1:
                self.full = see()
            else:
                want, lo, hi = lk["cover"] * self.full, -5.0, 1.4
                for _ in range(8):
                    mid = 0.5 * (lo + hi)
                    fill(np.exp(mid))
                    lo, hi = (mid, hi) if see() < want else (lo, mid)
                fill(np.exp(0.5 * (lo + hi)))
        f.glow(lk.get("glow_radius", 0.08), 1.0 if lk.get("glow", 0) > 0 else 0.0)
        img = f.render(CELL * ss, CELL * ss, persp=self.persp, octaves=lk.get("octaves", (0.55, 0.45, 5)), glow_gain=lk.get("glow", 0.0), view=self.view, spread=lk.get("spread", (0.030, 1.4)))
        return self.finish(down(img, ss), lk)

    def finish(self, img, lk):
        a = img[..., 3] * cell_fade(CELL)
        q = img[..., :3] / np.maximum(img[..., 3:4], 1e-4)
        lit = bleed(np.stack([q[..., 0], q[..., 2]], -1), a)
        dark = lk.get("dark", (0.0, 0.0))                    # what counts as fully shaded, for the light from above and from the right
        r, b = [np.clip((lit[..., c] - dark[c]) / (1 - dark[c]), 0, 1) for c in (0, 1)]
        g = np.zeros_like(a)
        if "emission" in lk:
            # heat is bled a little way out and then dies, so it works for alpha blending as well as for adding
            g = np.clip(q[..., 1], 0, None) ** (1.0 / lk["emission"][0])
            g = np.clip(bleed(g[..., None], a, reach=6)[..., 0] * smoothstep(0.0, 0.03, a), 0, 1)
        return np.stack([r, g, b, a], -1).astype(np.float32)


class Explosion(Effect):
    """Fuel fireball. The expansion follows a schedule that is steered by the measured size of the cloud; everything else
    (billows, roll-up, cooling skin, soot) is left to the simulation."""
    centre = (0.5, 0.465, 0.5)
    nblob, brad, bspread = 22, (0.014, 0.034), 0.050         # pieces of the first flash
    lobes = ((0.9, 0.35, 0.2), (-0.7, 0.75, -0.1), (0.15, -0.8, 0.4))
    R0, R1, tau, Rg = 0.050, 0.212, 0.026, 0.020             # size: start, after the flash, how fast, slow growth later
    stir0, stir1, st_tau, swave, stw = 46.0, 1.6, 0.13, (0.05, 1.0), 0.15
    swn, vwave, ragw = 1.4, 0.6, 0.09
    conf, confl, dragl = 12.0, 7.0, 1.2
    dif, cool1, cool2, buoy, sbuoy = 14.0, 2.1, 1.0, 1.8, 0.35
    njet, jetv, jetr, jetT = 9, (3.0, 6.0), (0.012, 0.022), (0.05, 0.12)
    crisp = (20.0, 9.0)                                      # rate of the reaction that keeps soot fronts sharp, early and late
    hold = (0.250, 0.27, 1.2, 0.17, 0.40)                    # size the finished cloud keeps; threshold for that: middle, gain, limits
    shrink = (0.58, 1.0, 0.35)                               # share of the radius that is lost between these moments
    ks, slo, fade0 = 0.42, (0.05, 0.10), 0.60
    torn = (0.32, 0.58, 0.40, 1.38, 0.30)                    # wisps: starts, fully on, share gone from..to, softness

    def radius(self, t):
        return self.R0 + (self.R1 - self.R0) * (1 - np.exp(-t / self.tau)) + self.Rg * np.log1p(t / 0.10)

    def setup(self):
        rng, n = self.rng, self.n
        lobes = [unit(l) for l in self.lobes]
        blobs = []
        for i in range(self.nblob):
            d = unit(rng.standard_normal(3) + 1.2 * lobes[i % len(lobes)])
            p = self.c0 + d * rng.uniform(0.0, self.bspread) * np.array([1.0, 0.9, 1.0])
            blobs.append([*(p * n), rng.uniform(*self.brad) * n, *(d * rng.uniform(0.3, 2.0) * n), 0.35, 0.7, rng.uniform(0.80, 1.05), 1.0, 1.0])
        self.f.emit(blobs, 0.001, ragged=(0.5, 8 / (self.ragw * n), 0.0, 0.25))
        self.jets = []                                       # burning lumps thrown out of the ball
        for _ in range(self.njet):
            d = rng.standard_normal(3)
            d[1] = d[1] * 0.8 + 0.25
            d = unit(d)
            self.jets.append([self.c0 + d * 0.07, d * rng.uniform(*self.jetv), rng.uniform(*self.jetr), rng.uniform(*self.jetT)])

    def settings(self, t, dt):
        n, u, x = self.n, self.u, t / self.seconds
        em = []
        for j in self.jets:
            if t < j[3]:
                k = 1 - t / j[3]
                em.append([*(j[0] * n), max(j[2] * n * (0.45 + 0.55 * k), 1.1), *(j[1] * n), 0.7, 0.55, 0.95 * (0.35 + 0.65 * k), 0.25, 0.35])
                j[0] = j[0] + j[1] * dt
                j[1] = j[1] * np.exp(-dt * 13) + np.array([0, -3.0, 0]) * dt
        R = self.radius(t)
        early, late = np.exp(-t / self.st_tau), 1 - np.exp(-(t / 0.22) ** 2)
        size = self.f.size()[0] / n
        sw = np.clip(3 * np.log(self.radius(t + dt) / size) / max(dt, 0.004), -6.0, 3 * np.log(1.35) / dt)
        sw = lerp(sw, np.clip(sw, 0.0, 0.30), late)
        wave = self.swave[0] + self.swave[1] * R + self.stw * (1 - early)
        # the threshold of the sharpening decides whether smoke fronts creep outwards or are eaten away: it is steered so that the
        # cloud keeps the size it should have, and never presses against the container
        h = self.hold
        goal = h[0] * (1 - self.shrink[2] * smoothstep(self.shrink[0], self.shrink[1], x))
        thr = lerp(0.20, float(np.clip(h[1] + h[2] * (size / goal - 1), h[3], h[4])), float(smoothstep(0.12, 0.30, x)))
        k = smoothstep(0.2, 0.9, x)
        return dict(buoy=(self.buoy * n, -self.sbuoy * n * np.exp(-t / 0.8)), confine=(lerp(self.conf, self.confl, late), 90.0 * n),
                    stir=((self.stir0 * early + self.stir1 * (1 - 0.6 * x)) * n, 8 / (wave * n), early + 0.6 * (1 - early)), stir_speed=3.0,
                    burn=(14, 0.35, 0.5, 0.0), cool=(self.cool1, self.cool2, 0.2, 0.0), vary=(0.6, 8 / (self.vwave * R * n), t * 9.0, 0.1), swell=(sw, self.swn),
                    diffuse=(1.0 * u, self.dif * u * u, 0), border=(0.72, 40), mid=tuple(self.c0 * n), emit=em, ragged=(0.5, 8 / (self.ragw * n), t * 5, 0.3),
                    drag=lerp(0.35, self.dragl, late), crisp=(lerp(self.crisp[0], self.crisp[1], k), thr))

    def look(self, t, x):
        thin, w = 1 - smoothstep(self.fade0, 1.03, x), self.torn
        return dict(smoke=(self.ks * (0.015 + 0.985 * thin), lerp(*self.slo, 1 - thin), 1.0, 1.0), flame=(0.34, 0.10, 0.7, 1.0),
                    emission=(4.0, 1.0, 1.0, 0.0), glow=0.02, tear=(float(smoothstep(w[0], w[1], x)), float(smoothstep(w[2], w[3], x)), w[4]))


class ExplosionA(Explosion):
    """One big burst in the air that rolls over into a dark cloud."""
    seed, nblob = 7, 30
    centre = (0.49, 0.455, 0.5)
    R1, Rg = 0.190, 0.008
    crisp, hold, shrink = (28.0, 18.0), (0.240, 0.22, 1.0, 0.14, 0.32), (0.66, 1.05, 0.35)
    stir1, confl = 1.0, 5.0
    torn = (0.40, 0.70, 0.36, 1.36, 0.32)


class ExplosionB(Explosion):
    """A tank going up in three blows, low, then to the right, then the rest upwards: taller, uneven, with burning lumps that drag smoke."""
    seed = 23
    centre = (0.5, 0.425, 0.5)
    #          time   where                    radius  pieces  thrown towards
    blows = ((0.000, (-0.030, -0.080, 0.00), 0.155, 15, (-0.6, 0.0, 0.2)), (0.038, (0.075, 0.005, 0.03), 0.132, 12, (0.9, 0.3, 0.1)),
             (0.090, (-0.015, 0.125, -0.02), 0.145, 14, (-0.1, 1.0, 0.0)))
    brad, bspread = (0.014, 0.030), 0.034
    tau, Rg = 0.019, 0.008
    swn, vwave, ragw = 1.3, 0.55, 0.08
    buoy, dragl, stir1 = 3.0, 0.9, 2.2
    cool1, cool2 = 1.7, 0.95
    njet, jetv, jetr, jetT = 11, (3.4, 6.4), (0.010, 0.017), (0.09, 0.19)
    ks = 0.50
    fuel = (38.0, 0.30, 0.55, 2.4)

    def radius(self, t):
        v = sum((self.R0 * 0.6 + (R - self.R0 * 0.6) * (1 - np.exp(-(t - tb) / self.tau))) ** 3 for tb, _, R, _, _ in self.blows if t >= tb)
        return v ** (1 / 3) + self.Rg * np.log1p(t / 0.10)

    def charge(self, blow):
        rng, n = self.rng, self.n
        _, at, _, k, to = blow
        out = []
        for _ in range(k):
            d = unit(rng.standard_normal(3) + 1.3 * unit(to))
            p = self.c0 + np.array(at) + d * rng.uniform(0.0, self.bspread)
            out.append([*(p * n), rng.uniform(*self.brad) * n, *(d * rng.uniform(0.4, 2.2) * n), 0.35, 0.7, rng.uniform(0.85, 1.05), 1.0, 0.8])
        return out

    def setup(self):
        rng, n = self.rng, self.n
        self.left = list(self.blows[1:])
        self.f.emit(self.charge(self.blows[0]), 0.001, ragged=(0.5, 8 / (self.ragw * n), 0.0, 0.25))
        self.jets = []
        for i in range(self.njet):
            d = rng.standard_normal(3) * np.array([1.0, 0.75, 0.6])
            d[1] += 0.45
            d = unit(d)
            self.jets.append([self.c0 + d * np.array([0.10, 0.09, 0.09]), d * rng.uniform(*self.jetv), rng.uniform(*self.jetr), rng.uniform(*self.jetT)])

    def settings(self, t, dt):
        s = super().settings(t, dt)
        while self.left and t + dt >= self.left[0][0]:
            s["emit"] = s["emit"] + self.charge(self.left.pop(0))
        s["burn"] = self.fuel
        return s


class SmokeA(Effect):
    """One soft billow: rises a little, rolls over like a smoke ring, swirls and dissolves."""
    seed = 31
    seconds = 3.0
    centre = (0.5, 0.36, 0.5)
    t_first, dt_max = 0.05, 0.02
    smoke_rgb = (0.17, 0.165, 0.16)
    R0, R1, grow = 0.115, 0.262, 0.55
    kick, buoy, stir0, wave, conf = 0.85, 0.50, 1.1, 0.42, 9.0
    ks, cr = 0.20, (4.0, 2.0, 0.20, 0.42)

    def radius(self, t):
        return self.R0 + (self.R1 - self.R0) * (1 - np.exp(-t / self.grow))

    def setup(self):
        rng, n = self.rng, self.n
        blobs = []
        for _ in range(18):
            d = unit(rng.standard_normal(3))
            p = self.c0 + d * rng.uniform(0.0, 0.075) * np.array([1.1, 0.8, 1.1])
            blobs.append([*(p * n), rng.uniform(0.030, 0.060) * n, *((d * 0.25 + np.array([0, self.kick, 0])) * n), 0.5, rng.uniform(0.7, 1.0), rng.uniform(0.5, 1.0), 0, 1.0])
        self.f.emit(blobs, 0.001, ragged=(0.40, 8 / (0.11 * n), 0.0, 0.2))

    def settings(self, t, dt):
        n, u, x = self.n, self.u, t / self.seconds
        sw = np.clip(3 * np.log(self.radius(t + dt) / (self.f.size()[0] / n)) / 0.10, 0.0, 6.0)
        k = smoothstep(0.35, 1.0, x)
        return dict(buoy=(self.buoy * n, 0.0), confine=(self.conf, 8.0 * n), stir=(self.stir0 * n * np.exp(-t / 1.6), 8 / (self.wave * n), 0.75), stir_speed=0.5,
                    cool=(0.0, 0.9, 0.0, 0.0), vary=(0.4, 8 / (0.3 * n), t * 0.6, 0.1), swell=(sw, 0.7), diffuse=(0.3 * u, 2.0 * u * u, 0),
                    border=(0.70, 9), calm=2.0, mid=tuple(self.c0 * n), drag=0.25, crisp=(lerp(self.cr[0], self.cr[1], k), lerp(self.cr[2], self.cr[3], k)))

    def look(self, t, x):
        inn, out = smoothstep(-0.02, 0.07, x), 1 - smoothstep(0.40, 1.03, x)
        return dict(smoke=(self.ks * (0.25 + 0.75 * inn) * veil(out), 0.03 + 0.05 * (1 - out), 0.95, 1.15), octaves=(0.62, 0.42, 6),
                    tear=(float(smoothstep(0.25, 0.60, x)), float(smoothstep(0.20, 1.45, x)), 0.35))


class DustA(Effect):
    """Dry dust kicked off the ground: a fast low crown of ejecta, then rolling dust that the flow tears into wisps while the
    grit rains out.  The ground is the bottom of the simulation, drawn at 17 % of the cell height."""
    seed = 41
    seconds, best = 1.5, 320
    ground = True
    centre = (0.5, 0.0, 0.5)
    view = (0.5, 0.33, 1.0)
    t_first, dt_max = 0.012, 0.010
    persp = 0.30
    smoke_rgb = (0.34, 0.235, 0.145)
    njet, jetT = 24, (0.05, 0.13)
    speed, angle, jetr = (3.4, 7.6), (8, 58), (0.013, 0.030)
    R0, R1, grow, swt = 0.050, 0.166, 0.13, 0.20            # size schedule, as a ball of the same volume
    stir0, stir1, wave = 22.0, 5.5, (0.10, 0.28)
    weight, conf, drag = 0.35, 11.0, (1.6, 0.8)
    crisp = (10.0, 1.0)                                      # late the fronts are left alone: the last lumps mix with the air
    hold, shrink = (0.166, 0.10, 0.4, 0.05, 0.16), (0.55, 1.05, 0.30)    # steers the size of the cloud, see Explosion
    ks = 0.36
    grains, grit, fall, gdrag = 420000, 0.022, 3.0, 70.0
    clods, clod = 420, 22.0                                  # a few lumps big enough to see, thrown in arcs
    ragw = 0.085

    def shape(self, n): return (n, n * 3 // 5 // 64 * 64 if n >= 320 else n // 2, n)

    def radius(self, t):
        return self.R0 + (self.R1 - self.R0) * (1 - np.exp(-t / self.grow))

    def setup(self):
        rng, n = self.rng, self.n
        self.jets, gp, gv = [], [], []
        for i in range(self.njet):
            a = 2 * np.pi * (i + rng.uniform(-0.45, 0.45)) / self.njet
            e = np.radians(rng.uniform(*self.angle))
            d = np.array([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)])
            v = rng.uniform(*self.speed) * (1.15 - 0.5 * np.sin(e))
            o = self.c0 + np.array([np.cos(a), 0, np.sin(a)]) * rng.uniform(0.01, 0.05) + np.array([0, 0.012, 0])
            self.jets.append([o, d * v, rng.uniform(*self.jetr), rng.uniform(*self.jetT)])
            m = self.grains // self.njet
            gp.append(o + rng.standard_normal((m, 3)) * np.array([0.012, 0.005, 0.012]))
            gv.append((d + rng.standard_normal((m, 3)) * 0.18) * v * rng.uniform(0.2, 1.15, (m, 1)))
        gp, gv = np.concatenate(gp), np.concatenate(gv)
        gp[:, 1], gv[:, 1] = np.maximum(gp[:, 1], 0.004), np.abs(gv[:, 1])
        size = np.exp(rng.standard_normal(len(gp)) * 0.8)    # few big, many small; big ones are slower to follow the air
        follow = 1.0 / (0.3 + size)
        pick = rng.integers(0, len(gp), self.clods)
        size[pick] = self.clod * rng.uniform(0.3, 1.0, self.clods)
        follow[pick] = 0.05
        gv[pick] *= rng.uniform(0.25, 0.60, (self.clods, 1))
        self.f.add_grains(gp * n, gv * n, size, follow)

    def settings(self, t, dt):
        n, u, x = self.n, self.u, t / self.seconds
        em = []
        for j in self.jets:
            if t < j[3]:
                k = 1 - t / j[3]
                em.append([*(j[0] * n), max(j[2] * n * (0.5 + 0.5 * k), 1.2), *(j[1] * n), 0.65, 0.55 + 0.45 * k, 0.0, 0.0, 0.55])
                j[0] = j[0] + j[1] * dt
                j[1] = j[1] * np.exp(-dt * 12) + np.array([0, -5.0, 0]) * dt
        early, k = np.exp(-t / 0.12), smoothstep(0.12, 0.85, x)
        size, h = max(self.f.size()[0] / n, 1e-3), self.hold
        sw = np.clip(3 * np.log(self.radius(t + dt) / size) / 0.02, 0.0, 40.0)
        goal = min(self.radius(t), h[0]) * (1 - self.shrink[2] * smoothstep(self.shrink[0], self.shrink[1], x))
        thr = lerp(0.13, float(np.clip(h[1] + h[2] * (size / goal - 1), h[3], h[4])), float(smoothstep(0.08, 0.20, x)))
        return dict(buoy=(0.0, self.weight * n * (1 - 0.6 * k)), confine=(self.conf, 60.0 * n), stir=((self.stir0 * early + self.stir1) * n, 8 / (lerp(*self.wave, 1 - early) * n), 0.85), stir_speed=2.0,
                    vary=(0.6, 8 / (0.10 * n), t * 3.0, 0.1), swell=(sw * (1 - k) * np.exp(-(t / self.swt) ** 2), 1.6), diffuse=(0.4 * u, 0, 0),
                    border=(0.74, 14, 0.0001), calm=2.5, mid=tuple(self.c0 * n), emit=em, ragged=(0.65, 8 / (self.ragw * n), t * 7, 0.0), drag=lerp(*self.drag, 1 - early),
                    crisp=(lerp(self.crisp[0], self.crisp[1], smoothstep(0.30, 0.65, x)), thr))

    def after_step(self, t, dt):
        self.f.move_grains(dt, drag=self.gdrag, fall=self.fall * self.n)

    def before_light(self, lk, m):
        self.f.splat_grains(self.grit * lk["grit"] * min(m, 1.0) * (self.n / 320) ** 2)     # same cover at every grid size
        f = self.f
        f.run("ground_fade", f.shape, f.R["sig"], f.noise, 0.050 * self.n, 0.10 * self.n, 0.30)
        f.thin_strays(*lk.get("strays", (0,)))

    def look(self, t, x):
        # the fade: opacity follows a planned curve (cover); within it threads of dust go one after the other (tear, by rank), what lies
        # far from the rest goes first (strays), and dense leftovers count no more than haze (the high end of smoke comes down)
        return dict(smoke=(self.ks, 0.05, lerp(0.95, 0.18, float(smoothstep(0.30, 0.80, x))), 1.0), cover=float(np.clip((1.0 - x) / 0.64, 0, 1) ** 1.6),
                    tear=(float(smoothstep(0.02, 0.28, x)), lerp(0.10, 0.92, float(np.clip((x - 0.05) / 0.80, 0, 1))), 0.13, True),
                    strays=(0.92 * float(smoothstep(0.35, 0.70, x)), 0.07, 0.08, 0.50), dark=(0.42, 0.18),     # a low cloud hardly shades itself
                    grit=(1 - 0.80 * smoothstep(0.22, 0.85, x)) * (1 - smoothstep(0.7, 1.0, x)), octaves=(0.50, 0.45, 5))


EFFECTS = dict(explosion_a=ExplosionA, explosion_b=ExplosionB, smoke_a=SmokeA, dust_a=DustA)


def previews(name, frames, smoke):
    sheet(frames, 8, f"{SHOTS}/{name}_sheet.jpg", smoke)
    sheet([frames[i] for i in KEYS], 4, f"{SHOTS}/{name}_keys.jpg", smoke)
    channels_view([frames[i] for i in KEYS], 4, f"{SHOTS}/{name}_channels.png", size=1600)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("effect", choices=EFFECTS)
    ap.add_argument("--n", type=int, default=0, help="cells per side, 0 = what the effect was tuned for")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args()
    e = EFFECTS[a.effect](128 if a.quick else a.n or EFFECTS[a.effect].best)
    fr = e.run(ss=2)
    print("alpha at the cell border:", check_margins(fr))
    previews(a.effect + ("_wip" if a.quick or a.no_save else ""), fr, e.smoke_rgb)
    if not (a.quick or a.no_save):
        print(save_png(pack(fr, 8, 8), a.effect + ".png"))
