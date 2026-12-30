"""fire_loop.png: a licking flame that repeats without a seam. 64 frames, 1.6 s, base at the bottom centre of the cell.

A real gas simulation has no reason to repeat, so it is made to: everything that drives it (burner, stirring, cooling) has the period of the
loop. The state of the gas is recorded during the last frames before the loop starts; during the last frames of the loop the running
simulation is pulled towards that recording, first the wind, then the heat, until both are the same. No pictures are blended.

    python fire_loop.py [--quick] [--no-save]"""
import argparse
import time

import numpy as np

from flipbooks_gas import CELL, Effect, previews
from fxlib import bleed, cell_fade, check_margins, down, lerp, pack, save_png, smoothstep


class FireLoop(Effect):
    seed = 61
    seconds, best = 1.6, 272
    ground = True
    persp = 0.20
    cfl, dt_max = 3.0, 0.006
    smoke_rgb = (0.05, 0.045, 0.04)
    margin = 0.065                                           # empty strip below the fire, part of the cell
    pre, K = 1.5, 26                                         # seconds to get going, frames over which the loop is closed
    zoom = 1.27                                              # picture against simulation
    nsrc, spread, srad = 12, 0.098, (0.024, 0.044)           # burner: a bed of small jets
    jet, tsrc = 0.60, 1.0
    buoy, conf, stir, wave = 9.0, 7.0, 7.0, 0.26
    burn, cool = (4.2, 0.95), (0.50, 1.05)
    vwave, vamp = 0.20, 0.80
    kf, lo, hi, core, expo, bright = 0.050, 0.14, 0.46, 0.65, 2.5, 1.15
    aper = 0.80

    def shape(self, n):                                      # n = cells per cell height of the picture
        q = 32 if n >= 200 else 16
        return (int(round(n * 0.59 / q)) * q, int(round(n * 0.94 / q)) * q, int(round(n * 0.59 / q)) * q)

    def setup(self):
        rng = self.rng
        nx, ny, _ = self.f.shape
        n = self.n
        self.view = (0.5, (0.5 - self.margin) * n / nx / self.zoom, n / nx / self.zoom)
        self.src = []
        for i in range(self.nsrc):
            a, r = 2.399963 * i + rng.uniform(-0.3, 0.3), self.spread * np.sqrt((i + 0.4) / self.nsrc)
            self.src.append(dict(p=np.array([r * np.cos(a), 0.004, r * np.sin(a)]), r=rng.uniform(*self.srad) * (1.15 - 0.45 * r / self.spread),
                                 h=[(k, rng.uniform(0, 6.283), rng.uniform(0.5, 1.0) / np.sqrt(k)) for k in (2, 3, 5, 7)], w=[rng.uniform(0, 6.283) for _ in range(2)]))

    def cyc(self, t, k=1, ph=0.0):
        return np.sin(2 * np.pi * k * t / self.seconds + ph)

    def settings(self, t, dt):
        n, u = self.n, self.u
        nx, ny, nz = self.f.shape
        em = []
        for s in self.src:
            q = sum(a * self.cyc(t, k, ph) for k, ph, a in s["h"])
            g = np.clip(0.80 + 0.42 * q, 0.10, 1.5)
            x = (0.5 * nx / n + s["p"][0] + 0.012 * self.cyc(t, 2, s["w"][0])) * n
            z = (0.5 * nz / n + s["p"][2] + 0.012 * self.cyc(t, 3, s["w"][1])) * n
            em.append([x, s["p"][1] * n, z, s["r"] * n * (0.72 + 0.28 * g), 0, self.jet * n * (0.4 + 0.6 * g), 0, 0.6, 0.6, self.tsrc * (0.75 + 0.25 * min(g, 1)), 1.0, 0.5])
        self.f.t = 1.9 * self.cyc(t, 1) + 0.55 * self.cyc(t, 3, 1.0)                 # where the stirring pattern is: swings with the loop
        return dict(buoy=(self.buoy * n, 0.0), confine=(self.conf, 60 * n), stir=(self.stir * n, 8 / (self.wave * n), 0.7), stir_speed=1.0,
                    stir_mask=(0.0, 1.2), burn=(self.burn[0], self.burn[1], 0.25, 0.8), cool=(self.cool[0], self.cool[1], 1.6, 0.0),
                    vary=(self.vamp, 8 / (self.vwave * n), 6.0 * self.cyc(t, 1, 0.7) + 2.0 * self.cyc(t, 2), 0.1), swell=(0, 0), diffuse=(0.3 * u, 0.6 * u * u, 0.3 * u),
                    border=(0.80, 30, 0.35, 0.06), calm=3.0, mid=(0.5 * nx, 0, 0.5 * nz), emit=em,
                    ragged=(0.35, 8 / (0.07 * n), 5.0 * self.cyc(t, 1, 2.0) + 1.5 * self.cyc(t, 3), 0.25), drag=0.35)

    # ------------------------------------------------------------ closing the loop
    def fields(self):
        return [self.f.S] + self.f.vel

    def grab(self):
        return [self.f.cl.read(b).astype(np.float16) for b in self.fields()]

    def pull(self, rec, kv, ks):
        f = self.f
        for i, (b, r) in enumerate(zip(self.fields(), rec)):
            k = float(ks if i == 0 else kv)
            if k > 0:
                f.cl.upload(r.astype(np.float32), f.v1 if i else f.S1)
                f.run("nudge", r.size, b, f.v1 if i else f.S1, k)

    def run(self, ss=2, log=True):
        t0, dtf, F, K = time.time(), self.seconds / self.frames, self.frames, self.K
        self.steps = 0
        t = self.advance(-self.pre, -K * dtf)
        rec = []
        for j in range(K):
            rec.append(self.grab())                          # state at frame j - K, which is also frame F + j - K
            t = self.advance(t, (j + 1 - K) * dtf)
        out, gap = [], []
        for i in range(F + 1):
            if i == F:
                first = self.shoot(t, 1.0, ss)               # one frame more, only to measure the seam
                gap = [float(np.abs(first[..., 1] - out[0][..., 1]).mean()), float(np.abs(out[1][..., 1] - out[0][..., 1]).mean())]
                break
            j = i - (F - K)
            if j >= 0:
                x = (j + 1) / K
                self.pull(rec[j], 0.03 + 0.97 * smoothstep(0.0, 1.0, x) ** 2, float(smoothstep(0.35, 1.0, x)) ** 2)
            out.append(self.shoot(t, i / F, ss))
            t = self.advance(t, (i + 1) * dtf)
        if log:
            print(f"FireLoop: {self.steps} steps, {time.time() - t0:.1f} s, grid {self.f.shape}, mean change of G over the seam {gap[0]:.4f}, from frame 0 to 1 {gap[1]:.4f}")
        self.f.close()
        return out

    # ------------------------------------------------------------ picture
    def shoot(self, t, x, ss):
        f, k = self.f, 128.0 / self.n
        R = f._rbuf()
        f.run("prep_fire", f.n, f.S, R["sig"], R["emi"], (self.kf * k * 2, self.lo, self.hi, self.core), (self.expo, self.bright, 0.0, 0.0))
        for b in ("sig", "emi"):                              # no ruled line where the fire touches the ground
            f.run("ground_fade", f.shape, R[b], f.noise, 0.075 * self.n, 0.10 * self.n, 0.30)
        f.cl.fill(R["glow"], 0.0)
        img = down(f.render(CELL * ss, CELL * ss, persp=self.persp, octaves=(0.6, 0.4, 5), glow_gain=0.0, view=self.view), ss)
        fade = cell_fade(CELL, 0.04, 0.05)
        rad = np.clip(img[..., 1], 0, None) * fade           # light that reaches the eye, thinness included: made for adding
        g = np.clip(rad, 0, 1) ** 0.25
        g = g * smoothstep(0.10, 0.34, g)
        a = self.aper * img[..., 3] * fade * smoothstep(0.18, 0.62, g)      # cool tips glow but hide nothing
        lit = bleed(np.stack([img[..., 0], img[..., 2]], -1) / np.maximum(img[..., 3:4], 1e-4), a)
        return np.stack([np.clip(lit[..., 0], 0, 1), g, np.clip(lit[..., 1], 0, 1), a], -1).astype(np.float32)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=0)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args()
    e = FireLoop(136 if a.quick else a.n or FireLoop.best)
    fr = e.run()
    print("alpha at the cell border:", check_margins(fr), " highest G", max(float(f[..., 1].max()) for f in fr))
    previews("fire_loop" + ("_wip" if a.quick or a.no_save else ""), fr, e.smoke_rgb)
    if not (a.quick or a.no_save):
        print(save_png(pack(fr, 8, 8), "fire_loop.png"))
