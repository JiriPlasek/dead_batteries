"""muzzle.png: 16 different muzzle flashes. Rows 1-2 from the side (barrel at the left middle, firing right), rows 3-4 from
the front.  Every flash is its own gas simulation: hot jets leave a bore and some side ports. The picture is a long
exposure, light is added up while the jets shoot out, which gives the streaky tongues of real flash photographs.

    python muzzle.py [--n 192] [--only 0,3 [--patch]] [--quick]

--patch puts the flashes named by --only into the finished file; without it they only go to preview pages (muzzle_wip_*)."""
import argparse
import time

import numpy as np
from scipy import ndimage as ndi

from fluid import Fluid
from fxlib import SHOTS, bleed, cell_fade, channels_view, check_margins, down, load_png, pack, save_png, sheet, smoothstep, unpack

CELL = 256
SS = 2
MUZZLE = 0.085                      # x of the barrel end in the side views


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


# side views. bore: reach of the main tongue. ports: (roll angle deg, tilt from the bore deg, reach, width).
# gap: distance at which the unburnt gas catches fire. t0..t1: part of the flash the shutter sees.
SIDE = [
    dict(seed=11, bore=(0.74, 0.032, 0.05), ports=[(82, 48, 0.32, .022), (264, 43, 0.27, .022), (170, 60, .24, .02)], shutter=(0.15, 1.0)),
    dict(seed=12, bore=(0.58, 0.032, 0.10), ports=[(95, 30, 0.44, .022), (275, 36, 0.38, .024)], shutter=(0.1, 0.9)),
    dict(seed=13, bore=(0.86, 0.027, 0.03), ports=[(78, 52, 0.30, .020), (282, 60, 0.32, .022)], shutter=(0.25, 1.0)),
    dict(seed=14, bore=(0.52, 0.038, 0.26), ports=[(100, 22, 0.32, .022), (250, 26, 0.30, .022), (330, 20, .3, .02)], shutter=(0.25, 0.85)),
    dict(seed=15, bore=(0.78, 0.030, 0.05), ports=[(86, 58, 0.36, .023), (268, 55, 0.24, .021), (290, 30, .40, .020)], shutter=(0.1, 1.0)),
    dict(seed=16, bore=(0.60, 0.031, 0.12), ports=[(262, 46, 0.42, .024), (80, 28, .32, .020)], shutter=(0.3, 1.0)),
    dict(seed=17, bore=(0.70, 0.028, 0.06), ports=[(88, 46, 0.42, .023), (274, 48, 0.40, .023)], shutter=(0.2, 1.0)),
    dict(seed=18, bore=(0.72, 0.030, 0.20), ports=[(75, 18, 0.44, .022), (280, 24, 0.40, .022), (270, 74, .20, .018)], shutter=(0.05, 0.8)),
]
# front views. ports: (angle on the picture deg, reach on the picture, width), haze: size of the ball round the bore
FRONT = [
    dict(seed=21, ports=[(18, .40, .030), (92, .33, .028), (158, .42, .030), (231, .37, .029), (301, .32, .028)], haze=0.16, shutter=(0.2, 1.0)),
    dict(seed=22, ports=[(45, .40, .030), (130, .34, .028), (222, .42, .030), (318, .34, .028)], haze=0.13, shutter=(0.1, 0.9)),
    dict(seed=23, ports=[(75, .38, .034), (200, .37, .032), (327, .36, .032), (262, .22, .024)], haze=0.17, shutter=(0.3, 1.0)),
    dict(seed=24, ports=[(10, .34, .027), (64, .41, .028), (121, .32, .026), (177, .39, .028), (240, .37, .027), (302, .42, .028)], haze=0.12, shutter=(0.2, 1.0)),
    dict(seed=25, ports=[(5, .41, .031), (187, .39, .031), (95, .26, .026), (276, .28, .026)], haze=0.15, shutter=(0.15, 0.95)),
    dict(seed=26, ports=[(100, .34, .038), (30, .33, .034), (215, .37, .038), (290, .28, .034), (160, .25, .028)], haze=0.24, shutter=(0.35, 1.0)),
    dict(seed=27, ports=[(38, .38, .025), (82, .33, .024), (141, .41, .026), (196, .30, .024), (228, .40, .025), (283, .35, .025), (340, .42, .026)], haze=0.12, shutter=(0.25, 1.0)),
    dict(seed=28, ports=[(60, .40, .034), (245, .37, .033), (150, .28, .028), (340, .31, .028), (195, .22, .022)], haze=0.19, shutter=(0.05, 0.85)),
]


def simulate(spec, front, n):
    """Returns light and coverage added up over the exposure, (h, w) each, at SS times the cell size."""
    rng = np.random.default_rng(spec["seed"])
    f = Fluid((n, n, n), seed=spec["seed"])
    jets = []                                               # origin, direction, reach, radius, start of burning
    if front:
        o = np.array([0.5, 0.5, 0.35])
        for ang, reach, wid in spec["ports"]:
            a = np.radians(ang)
            tilt = rng.uniform(0.10, 0.35)
            jets.append((o, unit([np.cos(a), np.sin(a), tilt]), reach * rng.uniform(0.95, 1.05), wid, rng.uniform(0.0, 0.05)))
        jets.append((o, np.array([0, 0, 1.0]), 0.22, 0.02 + spec["haze"] * 0.22, 0.0))
    else:
        o = np.array([MUZZLE, 0.5, 0.5])
        reach, wid, gap = spec["bore"]
        jets.append((o, unit([1, rng.uniform(-.04, .04), rng.uniform(-.04, .04)]), reach, wid, gap))
        for roll, tilt, reach, wid in spec["ports"]:
            r, t = np.radians(roll + rng.uniform(-6, 6)), np.radians(tilt)
            jets.append((o + [0.008, 0, 0], unit([np.cos(t), np.sin(t) * np.sin(r), np.sin(t) * np.cos(r)]), reach, wid, rng.uniform(0, .04)))
    T = 0.10                                                # life of the flash in simulation seconds
    t, step = 0.0, 0
    light = np.zeros((CELL * SS, CELL * SS), np.float32)
    s0, s1 = spec["shutter"]
    while t < T:
        x = t / T
        blow = np.clip(1.25 * (1 - x) ** 0.8, 0, 1) * smoothstep(0, 0.04, x)
        em = []
        vmax = 0
        for (p, d, reach, wid, gap) in jets:
            v = reach * (46.0 if len(em) == 0 and not front else 62.0) * blow * (1 + 0.25 * np.sin(17 * x * 6.28 + reach * 40))
            vmax = max(vmax, v)
            for q in range(5):                              # a nozzle that opens like a cone: the gas leaves the bore narrow, straight and then spreads
                c = p + d * (wid * (0.10 + 0.62 * q))
                em.append([*(c * n), max(wid * n * (0.30 + 0.21 * q), 1.1), *(d * v * n), 0.6, 0.5, 1.0 if blow > 0.05 else 0, 1.0, 0.95])
        dt = min(3.2 / max(f.max_vel(), vmax * n, 1.0), 0.004)
        f.step(dt, buoy=(0, 0), confine=(22.0, 1500.0 * n), stir=(900.0 * n * (1 - 0.6 * x), 8 / (0.13 * n), 0.9), stir_speed=20.0,
               burn=(60, 0.55, 0.3, 1.1), cool=(13.0, 12.0, 0.0, 0.0), vary=(0.8, 8 / (0.10 * n), t * 40, 0.0), diffuse=(0, 30 * (n / 128) ** 2, 0),
               border=(0.62, 900), calm=1.0, emit=em if blow > 0.02 else None, ragged=(0.5, 8 / (0.05 * n), t * 90, 0.35), drag=3.0)
        t += dt
        step += 1
        x = t / T
        w = smoothstep(s0 - 0.1, s0 + 0.1, x) * (1 - smoothstep(s1 - 0.12, s1 + 0.02, x))
        if w > 0.01:
            f.prep(smoke=(0, 0, 1, 1), flame=(1.0, 0.10, 1.0, 1.0), emission=(3.2, 1.0, 0, 0))
            f.run("sum_light", (CELL * SS, CELL * SS), f.R["emi"], f.cl_img(CELL * SS), CELL * SS, CELL * SS, float(dt / T * w * 128.0 / n))
    light = f.cl.read(f.cl_img(CELL * SS), shape=(CELL * SS, CELL * SS)).copy()
    f.close()
    return light, jets, step


def sparks(spec, jets, front, n=CELL * SS):
    """Burning powder grains: thin tracks, bright at the start, breaking up towards the end."""
    rng = np.random.default_rng(spec["seed"] + 500)
    ss = 2
    m = n * ss
    img = np.zeros((m, m), np.float32)
    count = int(rng.integers(22, 54) if not front else rng.integers(12, 34))
    dirs = np.array([j[1] for j in jets])
    wt = np.array([j[2] for j in jets])
    for _ in range(count):
        j = rng.choice(len(jets), p=wt / wt.sum())
        d = unit(dirs[j] + rng.standard_normal(3) * (0.20 if not front else rng.choice([0.16, 0.5])))
        if not front and d[0] < 0:
            continue
        reach = min(jets[j][2] * rng.uniform(0.35, 1.30), 0.86 if not front else 0.43)
        a = rng.uniform(0.0, 0.55) * reach
        k = int(200 * reach) + 8
        s = np.linspace(a, reach, k * 4)
        wob = np.cumsum(rng.standard_normal((len(s), 2)), 0) * 0.00012
        o = jets[j][0]
        x = o[0] + d[0] * s + wob[:, 0]
        y = o[1] + d[1] * s + wob[:, 1] - 0.05 * s * s * rng.uniform(0, 1)
        u = (s - a) / max(reach - a, 1e-3)
        b = (1 - u) ** 1.2 * smoothstep(0, 0.12, u) * rng.uniform(0.15, 1.0) ** 1.5
        b *= 0.55 + 0.45 * np.sin(u * rng.uniform(20, 70) + rng.uniform(0, 6)) ** 2
        ix, iy = x * m, (1 - y) * m
        for dx in (0, 1):
            for dy in (0, 1):
                fx, fy = np.floor(ix - .5).astype(int), np.floor(iy - .5).astype(int)
                wx = np.where(dx, ix - .5 - fx, 1 - (ix - .5 - fx))
                wy = np.where(dy, iy - .5 - fy, 1 - (iy - .5 - fy))
                ok = (fx + dx >= 0) & (fx + dx < m) & (fy + dy >= 0) & (fy + dy < m)
                np.add.at(img, ((fy + dy)[ok], (fx + dx)[ok]), (b * wx * wy)[ok])
    fine = ndi.gaussian_filter(img, 0.9 * ss * 0.5) * 1.0
    return down(np.minimum(fine, 1.2), ss)


def develop(light, spk, spec, front):
    """Film response: light to heat (G) and opacity (A)."""
    if not front:                                           # nothing shines out of the back of the barrel
        light = light * smoothstep(MUZZLE - 0.004, MUZZLE + 0.024, (np.arange(light.shape[1]) + 0.5) / light.shape[1])[None]
    ref = np.percentile(light[light > light.max() * 0.02], 97.5)
    e = light / ref
    # local contrast: long exposures of thin gas are soft, real ones keep sharp filaments
    b = ndi.gaussian_filter(e, 5 * SS)
    e = np.clip(e * (e / np.maximum(b, 1e-4)) ** 0.55, 0, None)
    e = e + 0.9 * spk
    a = 1 - np.exp(-2.6 * e ** 0.85)
    g = (1 - np.exp(-1.9 * e)) ** 0.42
    a, g = a.astype(np.float32), g.astype(np.float32)
    ga = down(g * a, SS)
    a = down(a, SS)
    a = np.clip((a - 0.012) / 0.988, 0, 1)
    g = ga / np.maximum(down(1 - np.exp(-2.6 * e ** 0.85), SS), 1e-4)
    a = a * cell_fade(CELL, 0.03, 0.05) * smoothstep(0.08, 0.42, g)      # gas that does not glow is not there: no grey rim when alpha blended
    gb = bleed(g[..., None], a, reach=5)[..., 0] * smoothstep(0.0, 0.03, a)
    out = np.zeros((CELL, CELL, 4), np.float32)
    out[..., 1] = np.clip(gb, 0, 1)
    out[..., 3] = a
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=192)
    ap.add_argument("--only", default="")
    ap.add_argument("--patch", action="store_true")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    specs = [(s, False) for s in SIDE] + [(s, True) for s in FRONT]
    pick = [int(i) for i in a.only.split(",")] if a.only else range(16)
    out = []
    t0 = time.time()
    for i in pick:
        spec, front = specs[i]
        light, jets, steps = simulate(spec, front, 128 if a.quick else a.n)
        out.append(develop(light, sparks(spec, jets, front), spec, front))
    print(f"{len(out)} flashes, {time.time() - t0:.1f} s, alpha at the border {check_margins(out, 0.02):.3f}")
    if a.patch and not a.quick:
        old = [c.copy() for c in unpack(load_png("muzzle.png"), 4, 4)]
        for i, f in zip(pick, out):
            old[i] = f
        out = old
    tag = "" if len(out) == 16 and not a.quick else "_wip"
    sheet(out, 4, f"{SHOTS}/muzzle{tag}_sheet.jpg", (0.05, 0.05, 0.05), mode="premult")
    sheet(out, 4, f"{SHOTS}/muzzle{tag}_alpha.jpg", (0.05, 0.05, 0.05), mode="alpha")
    channels_view(out, 4, f"{SHOTS}/muzzle{tag}_channels.png")
    if not tag:
        save_png(pack(out, 4, 4), "muzzle.png")
