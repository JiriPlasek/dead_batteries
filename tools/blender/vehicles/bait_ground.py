"""What BAIT does to the ground: the crust it lifts while it swims under it, and the hole it comes out of.

  .cache/venv/Scripts/python.exe tools/blender/vehicles/bait_ground.py [--out=FOLDER]

No Blender in here either. Axes of the engine: x right, y up, -z in front; metres of the map; y 0 is the ground.
Two materials. "bait_soil" is the sand of the desert (vertex colour as for all surfaces: r open and dry .. 0 damp and dark,
g worn edge, b by chance per piece); "bait_dark" is the depth of the hole, black without any light on it.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fleshkit import TAU, face_normals, fbm, mix, noise, smooth, strip, write_glb

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = next((os.path.abspath(a[6:]) for a in sys.argv if a.startswith("--out=")), os.path.join(ROOT, "game", "assets", "characters", "machines"))

UP = np.array([0.0, 1.0, 0.0])
MATERIALS = {"bait_soil": {"pbrMetallicRoughness": {"baseColorFactor": [.40, .29, .18, 1], "metallicFactor": 0.0, "roughnessFactor": .95}},
             "bait_dark": {"pbrMetallicRoughness": {"baseColorFactor": [0, 0, 0, 1], "metallicFactor": 0.0, "roughnessFactor": 1.0},
                           "extensions": {"KHR_materials_unlit": {}}}}


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Heap:
    def __init__(self):
        self.v, self.n, self.t, self.c, self.f, self.count, self.parts = [], [], [], [], {}, 0, {}

    def add(self, part, v, n, uv, col, f, material="bait_soil"):
        v = np.asarray(v, float).reshape(-1, 3)
        self.v.append(v)
        self.n.append(unit(np.broadcast_to(np.asarray(n, float), v.shape)))
        self.t.append(np.asarray(uv, float).reshape(-1, 2))
        self.c.append(np.broadcast_to(np.asarray(col, float), v.shape))
        f = np.asarray(f, int).reshape(-1, 3)
        self.f.setdefault(material, []).append(f + self.count)
        self.count += len(v)
        self.parts[part] = self.parts.get(part, 0) + len(f)

    def mesh(self, name):
        return {"name": name, "v": np.concatenate(self.v), "n": np.concatenate(self.n), "uv": np.concatenate(self.t), "col": np.concatenate(self.c),
                "f": {k: np.concatenate(x) for k, x in self.f.items()}}

    def triangles(self):
        return sum(self.parts.values())


# --- Pieces of crust ------------------------------------------------------------------------------------------------------------

def crack(seeds, border):
    """The border's area shared out among the seeds: a polygon each."""
    out = []
    for i, s in enumerate(seeds):
        p = border.copy()
        for j, o in enumerate(seeds):
            if i == j or len(p) < 3:
                continue
            n, m = o - s, (o + s) / 2
            d = (p - m) @ n
            q = []
            for k in range(len(p)):
                a, b = p[k], p[(k + 1) % len(p)]
                da, db = d[k], d[(k + 1) % len(p)]
                if da <= 0:
                    q.append(a)
                if da * db < 0:
                    q.append(a + (b - a) * da / (da - db))
            p = np.array(q).reshape(-1, 2)
        out.append(tidy(p))
    return out


def tidy(p, short=.16):
    """Leaves out corners that nobody would miss."""
    p = [np.asarray(x) for x in p]
    k = 0
    while len(p) > 4 and k < len(p):
        a, b, c = p[k - 1], p[k], p[(k + 1) % len(p)]
        area = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2
        if np.linalg.norm(b - a) < short or area < .012 or len(p) > 6 and area < .03:
            p.pop(k)
            k = 0
        else:
            k += 1
    return np.array(p)


def slab(H, poly, at, up, thick, r, below=False, tone=.86, roof=9.0):
    """A plate of dry crust: poly in metres round its middle (x, z), lying at `at`, its upper side facing `up`.
    Whatever would stick out above `roof` sinks into the soil until it does not."""
    up = unit(up)
    x = unit(np.cross([0, 0, 1.0], up) if abs(up[2]) < .9 else np.cross([1.0, 0, 0], up))
    x = unit(np.array([1.0, 0, 0]) - up * up[0])
    z = np.cross(x, up)
    P = np.asarray(poly, float)
    k = len(P)
    if sum(P[i][0] * P[(i + 1) % k][1] - P[(i + 1) % k][0] * P[i][1] for i in range(k)) > 0:
        P = P[::-1]                                                           # Clockwise in (x, z) is counter-clockwise from above.
    b = r.uniform(0, 1)
    shift = r.uniform(0, 4.2, 2)
    place = lambda q, h: at + q[:, :1] * x + q[:, 1:] * z + up * np.asarray(h).reshape(-1, 1)
    top = place(P, r.uniform(-.03, .03, k))
    at = at - UP * max(top[:, 1].max() - roof, 0)
    top = top - UP * max(top[:, 1].max() - roof, 0)
    low = place(P * r.uniform(.72, .95, (k, 1)) + r.uniform(-.02, .02, (k, 2)), -thick * r.uniform(.75, 1.25, k))
    mid = place(np.zeros((1, 2)), [thick * r.uniform(.05, .22)])
    # Upper side: worn along its edge, a little hollow or arched like dried mud.
    v = np.concatenate([mid, top])
    f = np.array([(0, 1 + i, 1 + (i + 1) % k) for i in range(k)])
    n = face_normals(v, f)
    if (n @ up).sum() < 0:
        f, n = f[:, ::-1], -n
    col = np.array([(min(tone + .10, 1), r.uniform(.55, .85), b)] + [(tone * r.uniform(.84, 1.0), r.uniform(.75, 1.0), b) for _ in range(k)])      # Dry, so lighter than the soil.
    H.add("slabs", v, n * .6 + up * .4, np.concatenate([np.zeros((1, 2)), P]) + shift, col, f)
    # Broken edges: damp and dark underneath.
    for i in range(k):
        j = (i + 1) % k
        v = np.array([top[i], top[j], low[j], low[i]])
        f = np.array([(0, 1, 2), (0, 2, 3)])
        n = np.cross(v[1] - v[0], v[2] - v[0])
        if np.dot(n, v.mean(0) - (at - up * thick / 2)) < 0:
            f, n = f[:, ::-1], -n
        w = np.linalg.norm(P[j] - P[i])
        u0 = r.uniform(0, 4)
        c = [(tone * .72, .85, b), (tone * .72, .85, b), (.16, 0, b), (.16, 0, b)]
        H.add("slabs", v, n, [(u0, 0), (u0 + w, 0), (u0 + w, thick), (u0, thick)], c, f)
    if below:
        f = np.array([(0, i, i + 1) for i in range(1, k - 1)])
        n = np.cross(low[1] - low[0], low[2] - low[0])
        if np.dot(n, up) > 0:
            f, n = f[:, ::-1], -n
        H.add("slabs", low, n, P + shift, (.13, 0, b), f)


def clod(H, at, size, r, tone):
    p = np.array([(1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, -1), (0, 1, 0), (0, -1, 0)], float) * r.uniform(.65, 1.15, (6, 1)) * [1, .75, .85] * size
    a = r.uniform(0, TAU)
    p = p @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]).T
    p += r.normal(size=(6, 3)) * size * .10
    f = np.array([(0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0), (1, 5, 0), (2, 5, 1), (3, 5, 2), (0, 5, 3)])
    v = p[f].reshape(-1, 3)
    n = np.repeat(np.cross(v[1::3] - v[0::3], v[2::3] - v[0::3]), 3, 0)
    flip = (n * v).sum(1) < 0
    n[flip] *= -1
    g = np.arange(24).reshape(-1, 3)
    bad = flip[::3]
    g[bad] = g[bad][:, ::-1]
    uv = np.stack([v[:, 0] + v[:, 1] * .6, v[:, 2] + v[:, 1] * .5], 1) + r.uniform(0, 4, 2)
    H.add("clods", v + at, unit(n) * .7 + unit(v) * .3, uv, np.stack([mix(tone * .5, tone, smooth(-size, size, v[:, 1])), np.full(24, .5), np.full(24, r.uniform())], 1), g)


# --- The mound ------------------------------------------------------------------------------------------------------------------

LONG, WIDE, HIGH = 5.0, 3.4, .80
CREST = -.55                                                                  # It pushes: steeper in front than behind.


def dome(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    d = np.hypot(x / (WIDE / 2), np.where(z < CREST, (z - CREST) / (LONG / 2 + CREST), (z - CREST) / (LONG / 2 - CREST)))
    p = np.stack([x, z, x * 0], -1)
    return (1 - np.clip(d, 0, 1.2) ** 2.0) * .56 * (.82 + .36 * fbm(p, 1.1, 2, 5)) - .05, d


def outline(d, a):
    """The place at a share d of the way from the crest to the rim, in the direction a."""
    x, z = np.sin(a) * d * WIDE / 2, -np.cos(a)
    return x, CREST + np.where(z < 0, z * (LONG / 2 + CREST), z * (LONG / 2 - CREST)) * d


def mound():
    r = np.random.default_rng(14)
    H = Heap()
    # Damp soil underneath, seen in the cracks.
    n = 15
    a = np.arange(n + 1) * TAU / n
    rings = [.30, .62, .88, 1.06]
    v = [np.array([[0, dome(0, CREST)[0], CREST]])]
    for d in rings:
        x, z = outline(d * (1 + .05 * np.sin(3 * a + d * 5)), a)
        y = dome(x, z)[0]
        v.append(np.stack([x, np.where(d > 1, -.12, y), z], 1))
    v = np.concatenate(v)
    g = 1 + np.arange(len(rings) * (n + 1)).reshape(-1, n + 1)
    f = np.concatenate([np.stack([np.zeros(n, int), g[0][1:], g[0][:-1]], 1)] + [strip(g[i], g[i + 1], False) for i in range(len(rings) - 1)])
    nn = face_normals(v, f)
    if nn[:, 1].sum() < 0:
        f, nn = f[:, ::-1], -nn
    dry = smooth(.55, 1.0, dome(v[:, 0], v[:, 2])[1])
    H.add("soil", v, nn, v[:, [0, 2]], np.stack([mix(.22, .62, dry), dry * 0, v[:, 0] * 0 + .4], 1), f)
    # The crust on top, in pieces.
    ang = np.arange(14) * TAU / 14
    x, z = outline(1.02 * (1 + .05 * np.sin(2.3 * ang + 1)), ang)
    border = np.stack([x, z], 1)
    seeds = []
    tries = 0
    while len(seeds) < 27 and tries < 40000:
        tries += 1
        q = np.array([r.uniform(-1.7, 1.7), r.uniform(-2.5, 2.5)])
        d = dome(*q)[1]
        gap = (.34 + .34 * d) * r.uniform(.75, 1.6) - .000008 * tries
        if d < .95 and all(np.linalg.norm(q - s) > gap for s in seeds):
            seeds.append(q)
    for p in crack(np.array(seeds), border):
        if len(p) < 3:
            continue
        c = p.mean(0)
        size = np.sqrt(((p - c) ** 2).sum(1)).mean()
        h, d = dome(*c)
        e = .03
        slope = np.array([dome(c[0] + e, c[1])[0] - dome(c[0] - e, c[1])[0], dome(c[0], c[1] + e)[0] - dome(c[0], c[1] - e)[0]]) / (2 * e)
        out = -slope / max(np.linalg.norm(slope), 1e-6)
        # Every piece hinges on its outer edge; the ones over the worm stand up.
        lift = math.radians(mix(38, 4, smooth(.15, .95, d)) * r.uniform(.25, 1.45))
        lean = math.atan(np.linalg.norm(slope)) + lift
        side = np.array([-out[1], out[0]])
        way = out * math.cos(r.normal() * .35) + side * math.sin(r.normal() * .35)
        up = np.array([way[0] * math.sin(lean), math.cos(lean), way[1] * math.sin(lean)])
        at = np.array([c[0], h + size * math.sin(lift) * .75 + .035, c[1]])
        # Shoved about: nothing fits any more.
        yaw = r.normal() * .22 * (1.2 - d)
        turn = np.array([[math.cos(yaw), -math.sin(yaw)], [math.sin(yaw), math.cos(yaw)]])
        at = at + np.array([r.normal(), 0, r.normal()]) * .06 * (1.2 - d)
        slab(H, (p - c) @ turn * r.uniform(.78, .97), at, up, r.uniform(.07, .12), r, below=lift > math.radians(22), tone=r.uniform(.74, .95), roof=HIGH + .04)
    for k in range(7):
        a0, d = r.uniform(0, TAU), r.uniform(.80, 1.02)
        x, z = outline(d, np.array(a0))
        clod(H, np.array([float(x), max(float(dome(x, z)[0]), 0) + .03, float(z)]), r.uniform(.07, .13), r, r.uniform(.4, .8))
    return H


# --- The hole -------------------------------------------------------------------------------------------------------------------

INNER, OUTER = 1.30, 3.20


def hole():
    r = np.random.default_rng(23)
    H = Heap()
    n = 20
    a = np.arange(n + 1) * TAU / n
    wob = lambda f, k, s: k * np.sin(f * a + s)
    crest = .46 + .10 * (noise(np.stack([np.cos(a), np.sin(a), a * 0], -1), 1.5, 7) - .5) * 2 + wob(3, .04, 1)
    prof = [(3.22 + wob(3, .10, 2) + wob(5, .06, 0), a * 0 - .12), (2.72 + wob(4, .09, 1), a * 0 + .10 + wob(5, .03, 2)), (2.22 + wob(3, .06, 4), crest * .74),
            (1.86 + wob(5, .05, 3), crest), (1.55 + wob(4, .05, 0), crest * .70), (INNER + .02 + wob(6, .03, 1), a * 0 + .10), (INNER - .12 + wob(5, .04, 5), a * 0 - .03)]
    v = np.concatenate([np.stack([np.sin(a) * q, y, -np.cos(a) * q], 1) for q, y in prof])
    lump = (noise(v, 1.9, 11) - .5) * np.repeat([0, .12, .20, .20, .10, .0, .0], n + 1)
    v[:, 1] += lump
    v[:, [0, 2]] *= (1 + (noise(v, 1.3, 12) - .5) * np.repeat([.10, .14, .10, .06, .02, 0, 0], n + 1))[:, None]
    g = np.arange(len(v)).reshape(-1, n + 1)
    f = np.concatenate([strip(g[i], g[i + 1], False) for i in range(len(prof) - 1)])
    nn = face_normals(v, f)
    if nn[2 * (n + 1), 1] < 0:
        f, nn = f[:, ::-1], -nn
    dry = np.repeat([.80, .74, .60, .42, .12, .0, .0], n + 1) * (.8 + .4 * noise(v, 1.7, 3))
    uv = np.concatenate([np.stack([v[:, 0], v[:, 2]], 1)[:4 * (n + 1)], np.stack([np.tile(a, 3) * 1.45, np.repeat([.2, .7, .9], n + 1)], 1)])
    H.add("soil", v, nn, uv, np.stack([np.clip(dry, 0, 1), dry * 0, dry * 0 + .35], 1), f)
    # The depth.
    m = 20
    b = np.arange(m) * TAU / m
    q = INNER + .03
    v = np.concatenate([[[0, .035, 0]], np.stack([np.sin(b) * q, b * 0 + .035, -np.cos(b) * q], 1)])
    H.add("dark", v, UP, v[:, [0, 2]], (0, 0, 0), [(0, 1 + (k + 1) % m, 1 + k) for k in range(m)], "bait_dark")
    # Crust pushed up and folded back, like the lid of a tin.
    k = 9
    for i in range(k):
        a0 = (i + r.uniform(-.22, .22)) * TAU / k
        out = np.array([math.sin(a0), 0, -math.cos(a0)])
        side = np.array([math.cos(a0), 0, math.sin(a0)])
        w, l = r.uniform(.42, .66), r.uniform(.36, .56)
        c = r.integers(5, 7)
        ang = np.sort((np.arange(c) + r.uniform(-.28, .28, c)) * TAU / c)
        local = np.stack([np.cos(ang) * w * r.uniform(.8, 1.12, c), np.sin(ang) * l * r.uniform(.8, 1.12, c)], 1)      # across, outwards
        poly = local[:, :1] * side[[0, 2]] + local[:, 1:] * out[[0, 2]]
        lean = math.radians(r.uniform(24, 58))
        up = UP * math.cos(lean) + out * math.sin(lean)
        rad = r.uniform(1.88, 2.12)
        y = float(np.interp(a0 % TAU, a, crest)) * .80 + l * math.sin(lean) * .30
        slab(H, poly, out * rad + UP * min(y, .70 - l * math.sin(lean) * .92), up, r.uniform(.08, .13), r, below=True, tone=r.uniform(.74, .95))
    # Some of it was thrown further and lies on the slope.
    for i in range(5):
        a0, d = (i + r.uniform(-.3, .3)) * TAU / 5 + .5, r.uniform(2.55, 2.95)
        out = np.array([math.sin(a0), 0, -math.cos(a0)])
        c = r.integers(4, 6)
        ang = np.sort((np.arange(c) + r.uniform(-.28, .28, c)) * TAU / c) + r.uniform(0, 1)
        size = r.uniform(.24, .40)
        poly = np.stack([np.cos(ang) * size * r.uniform(.8, 1.2, c), np.sin(ang) * size * r.uniform(.7, 1.0, c)], 1)
        up = UP + out * r.uniform(.05, .55) + r.normal(size=3) * .16
        slab(H, poly, out * d + UP * (float(np.interp(d, (2.2, 2.7, 3.2), (.34, .10, .0))) + .07), up, r.uniform(.08, .12), r, tone=r.uniform(.70, .95))
    for i in range(9):
        a0, d = r.uniform(0, TAU), r.uniform(2.35, 3.15)
        y = float(np.interp(d, (2.2, 2.7, 3.2), (.34, .10, .0)))
        clod(H, np.array([math.sin(a0) * d, y + .02, -math.cos(a0) * d]), r.uniform(.08, .17), r, r.uniform(.4, .85))
    return H


def save(H, name, folder, more, limit):
    m = H.mesh(name)
    n = H.triangles()
    write_glb(os.path.join(folder, name + ".glb"), [m], None, {k: MATERIALS[k] for k in m["f"]}, name + "_root")
    lo, hi = m["v"].min(0), m["v"].max(0)
    out = {"id": name, "node": name, "materials": list(m["f"]), "triangles": n, "parts": H.parts,
           "aabb": {"min": [round(float(x), 3) for x in lo], "max": [round(float(x), 3) for x in hi]}, **more}
    json.dump(out, open(os.path.join(folder, name + ".json"), "w", encoding="utf-8", newline="\n"), indent=1)
    print("MACHINE %s: %d triangles (at most %d) %s, %s to %s" % (name, n, limit, H.parts, lo.round(2), hi.round(2)))
    assert n <= limit


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    save(mound(), "bait_mound", OUT, {"notes": "Long side along -z, steeper in front. Open underneath; the rim lies 0.12 below y 0."}, 700)
    save(hole(), "bait_hole", OUT, {"inner_radius": INNER, "outer_radius": OUTER,
                                    "notes": "Rim 0.12 below y 0. The black disc lies at y 0.035, since the ground would hide it any lower."}, 600)
