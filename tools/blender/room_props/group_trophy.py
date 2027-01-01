"""What somebody has in the end who has won a whole run on a setting that counts: a battery, cast in metal by somebody who took
it very seriously, on a plinth. It has leaked, and the leak is cast as well.

  .cache/venv/Scripts/python.exe tools/blender/room_props/paint_trophy.py
  BLENDER_TIME=900 bash tools/blender/characters/run_blender.sh tools/blender/room_props/group_trophy.py --look       small pictures, to look at
  ...group_trophy.py                                                                     the .glb and its pictures, for both finishes
  ...group_trophy.py --pictures                                                          game/assets/ui/trophy_norm.png and _worse.png

Two finishes of one shape: brass (norm) and blackened steel with a red band (worse). They share the .glb and the normals;
the second one has a _diff and an _arm of its own. The plate is blank: the game writes on it (game/room/trophies.gd).
--coarse: a rough shape, quickly. --only=norm|worse. ROOM_OUT=<folder>: write there instead, for trying things.
Millimetres, z up, the front looks to +y; whoever looks at it from there has +x on their left.
"""
import hashlib
import math
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import roomkit as rk                                                            # noqa: E402
from roomkit import (ART, FRONT, MM, TAU, Geo, Part, Prop, R, Sh, T, argv, bake, bpy, dirty, fillet, lathe, lin, loft, mm, np, plate, reset, rrect, unit)     # noqa: E402
import sdf                                                                      # noqa: E402
from sdf import capsule, ellipsoid, noise, smax, smin                            # noqa: E402

# Millimetres of it.
R0 = 40.0                                           # of the battery
FOOT = 50.0                                         # where it stands: the height of the plinth
TALL = 150.0
BAND = (52.0, 96.0)                                 # a shallow ring cut all the way round, from and to, above the foot
DEEP = 1.1
TURN = math.radians(-6)                             # it is not screwed on quite straight
SEAM = math.radians(-64)                            # where the two halves of the mould met, to the left of the front
FACE = ((53.8, 8.2), (50.0, 43.6))                  # the slope of the plinth: half width and height, at its foot and at its top
TILT = math.degrees(math.atan2(FACE[0][0] - FACE[1][0], FACE[1][1] - FACE[0][1]))
PLATE = (86.0, 31.0)
PLUS = (112.5, 7.6, 2.3)                            # the sign over the word: its middle, half its size, half its stroke

_tab = {}


def kept(name, make):
    """Arrays that take minutes to work out. They are good for as long as nobody touches the part of this file about the shape."""
    src = open(__file__, encoding="utf-8").read()
    src = src[src.index("# Millimetres of it"):src.index("# The end of the shape")]
    key = hashlib.md5((src + name).encode() + open(ART + "/trophy_letters.npz", "rb").read()).hexdigest()[:12]
    f = rk.WORK + "/trophy_%s_%s.npz" % (name, key)
    if not os.path.exists(f):
        np.savez(f, **make())
    return np.load(f)


# ---------------------------------------------------------------- the shape

def outline():
    """The battery from its foot to its nub, as (r, z). Nothing of it is wider than its middle, or it looks like an oil drum."""
    b0, b1 = BAND
    p = [(0, -1.5, 0), (35.6, -1.5, 0), (35.6, 0, 0.8), (38.4, 0.6, 1.4), (39.2, 3.6, 1.6), (38.0, 5.6, 0.8), (38.0, 6.8, 0.8), (R0, 9.0, 1.2),
         (R0, b0, 0.35), (R0 - DEEP, b0 + 0.3, 0.3), (R0 - DEEP, b1 - 0.3, 0.3), (R0, b1, 0.35),
         (R0, 129.0, 2.0), (37.6, 131.6, 1.1), (37.6, 133.0, 1.1), (39.2, 135.0, 1.6), (39.0, 139.0, 2.6), (35.8, 142.2, 1.9), (32.6, 141.6, 1.4), (31.0, 137.0, 0.9),
         (21.0, 136.6, 1.0), (20.0, 138.6, 0.8), (15.2, 139.4, 1.8), (13.6, 148.4, 1.0), (11.8, TALL, 1.7), (0, TALL, 0)]
    return fillet([(r, z, 0.0) for r, z, _ in p], [q[2] for q in p], 5)[:, :2]


def table(step=0.125):
    """Distances from that outline, once, to be looked up."""
    if "body" not in _tab:
        p = outline()
        r, z = np.arange(0, 72, step), np.arange(-14, TALL + 14, step)
        G = np.stack(np.meshgrid(r, z, indexing="ij"), -1).reshape(-1, 2)
        best, inside = np.full(len(G), 1e9), np.zeros(len(G), bool)
        for a, b in zip(p[:-1], p[1:]):
            e = b - a
            t = np.clip(((G - a) @ e) / max(float(e @ e), 1e-12), 0, 1)
            best = np.minimum(best, np.hypot(*(G - a - t[:, None] * e).T))
            up = (a[1] <= G[:, 1]) != (b[1] <= G[:, 1])
            if abs(e[1]) > 1e-9:
                inside ^= up & (G[:, 0] < a[0] + (G[:, 1] - a[1]) / e[1] * e[0])
        _tab["body"] = (np.where(inside, -best, best).reshape(len(r), len(z)), step, 0.0, -14.0)
        q = np.load(ART + "/trophy_letters.npz")
        d, px = q["d"].astype(float), float(q["px"])
        edge = (d.shape[1] / px - float(q["wide"])) / 2
        mid = (BAND[0] + BAND[1]) / 2
        _tab["word"] = (d.T, 1 / px, -edge - float(q["wide"]) / 2, mid - float(q["cap"]) / 2 - edge)
    return _tab


def look(name, a, b):
    t, step, a0, b0 = table()[name]
    u, v = np.clip((a - a0) / step, 0, t.shape[0] - 1.001), np.clip((b - b0) / step, 0, t.shape[1] - 1.001)
    i, j = u.astype(int), v.astype(int)
    u, v = u - i, v - j
    return (t[i, j] * (1 - u) + t[i + 1, j] * u) * (1 - v) + (t[i, j + 1] * (1 - u) + t[i + 1, j + 1] * u) * v


def at(deg, r, z):
    """A point, by its angle to the right of the front as one looks at it."""
    a = math.radians(90 + deg)
    return np.array([r * math.cos(a), r * math.sin(a), z + FOOT])


# Where it ran down, on the right: (angle, height above the foot, how thick, how far out from the middle).
RUNS = [
    # From the cap over the rim: three places where the seal gave way.
    [(56, 138.0, 2.4, 25), (58, 140.4, 3.0, 31), (59, 143.0, 2.8, 35.5), (60, 138.0, 3.4, 39.4), (60, 130.0, 3.3, 39.0), (58, 117.0, 3.1, 39.8), (57, 101.0, 2.9, 40.0), (59, 74.0, 2.9, 39.4), (58, 48.0, 3.1, 40.2), (57, 24.0, 3.5, 39.9), (56, 8.0, 4.2, 39.4), (54, 1.5, 5.4, 41.5)],
    [(84, 138.0, 2.2, 26), (82, 143.0, 3.0, 35.5), (81, 138.0, 3.5, 39.4), (80, 130.0, 3.3, 39.0), (79, 112.0, 2.8, 39.8), (81, 88.0, 2.5, 39.4), (82, 60.0, 2.6, 39.4), (81, 37.0, 3.0, 40.0), (81, 29.0, 4.3, 40.2)],
    [(36, 138.2, 1.8, 25), (37, 142.6, 2.2, 35), (38, 138.0, 2.8, 39.2), (38, 130.0, 2.8, 38.8), (39, 118.0, 2.3, 39.6), (39, 110.5, 3.5, 39.9)],
    [(106, 142.6, 2.4, 35.5), (106, 137.0, 3.2, 39.2), (105, 129.0, 3.0, 38.9), (105, 104.0, 2.4, 39.7), (106, 82.0, 2.4, 39.2), (105, 70.0, 3.7, 39.5)],
    [(121, 137.0, 2.6, 39.0), (121, 129.0, 2.8, 38.4), (122, 116.0, 3.3, 39.9)],
    [(69, 130.0, 2.9, 39.0), (70, 108.0, 2.2, 39.8), (70, 98.0, 3.2, 40.2)],
]
# What holds them together under the rim, and the crust in the ring round the cap.
SHEET = [[(125, 137, 2.3, 38.6), (100, 137.6, 3.0, 39.0), (78, 138, 3.3, 39.3), (58, 138, 3.2, 39.3), (38, 137.4, 2.4, 39.0), (28, 137, 1.4, 38.4)],
         [(124, 132.6, 2.8, 37.8), (100, 132.4, 3.5, 38.0), (78, 132, 3.9, 38.2), (58, 132, 3.8, 38.2), (38, 132.6, 3.0, 37.8), (26, 132.4, 1.6, 37.2)],
         [(120, 127.5, 2.4, 38.4), (96, 126, 2.9, 38.6), (70, 125, 3.1, 38.9), (50, 126, 2.7, 38.7), (37, 127.4, 2.3, 38.4)],
         [(116, 136.0, 2.2, 24), (100, 137.4, 3.0, 24.5), (80, 138.4, 3.6, 25), (60, 138.6, 3.8, 25), (40, 137.6, 3.0, 24.5), (22, 136.0, 2.0, 24)],
         [(118, 137.0, 2.0, 30.5), (100, 139.0, 2.8, 31), (80, 140.0, 3.2, 31), (60, 140.0, 3.3, 31), (40, 139.0, 2.7, 31), (24, 137.0, 1.6, 30.5)]]


def leak(P):
    d = np.full(len(P), 1e3)
    for runs, k in ((SHEET, 3.0), (RUNS, 3.4)):
        for c in runs:
            one = np.full(len(P), 1e3)
            for p, q in zip(c[:-1], c[1:]):
                n = max(1, int(abs(q[0] - p[0]) / 9))                                   # round the curve, not through it
                for i in range(n):
                    a, b = [[u + (v - u) * t for u, v in zip(p, q)] for t in (i / n, (i + 1) / n)]
                    one = smin(one, capsule(P, at(a[0], a[3], a[1]), at(b[0], b[3], b[1]), a[2], b[2]), 0.5)
            d = smin(d, one, k)
    return d


def puddle(P):
    """On the plinth, and over its corner: (so far out towards the corner, height, how thick)."""
    d = np.full(len(P), 1e3)
    for x, y, rx, ry, h in ((-35, 25, 14, 13, 3.3), (-36, 35, 11, 10, 3.0), (-41.5, 12, 6.5, 12, 2.5), (-23, 40.5, 10, 5.5, 2.3), (-40, 39, 7.5, 7.5, 2.8)):
        d = smin(d, ellipsoid(P, (x, y, FOOT + 0.1), (rx, ry, h)), 3.0)
    c = math.sqrt(0.5)
    drip = [(52, 50.6, 3.4), (60, 50.7, 3.4), (64.6, 49.0, 3.1), (67.6, 46.6, 2.7), (69.2, 43.4, 2.5), (69.0, 38.0, 2.2), (69.6, 30.0, 2.2), (70.4, 22.5, 3.3)]
    for a, b in zip(drip[:-1], drip[1:]):
        d = smin(d, capsule(P, (-a[0] * c, a[0] * c, a[1]), (-b[0] * c, b[0] * c, b[1]), a[2], b[2]), 1.2)
    return d


def parts(P):
    """The pieces it is cast of: battery, letters, what has leaked."""
    x, y, z = P.T
    r, h = np.hypot(x, y), z - FOOT
    phi = np.arctan2(y, x) - math.pi / 2
    phi = (phi + math.pi) % TAU - math.pi
    body = look("body", r, h) + noise(P, 0.07, 0.07, 4, 2)
    body += 0.30 * np.clip((h - 133.5) / 2, 0, 1) * np.clip((r - 34.5) / 2, 0, 1) * (1 - np.abs(np.cos(phi * 19 + 0.4)) ** 0.6)       # the marks of the crimping
    word = np.full(len(P), 1e3)
    s = (phi - TURN) * R0
    near = (np.abs(s) < 48) & (h > BAND[0] - 3) & (h < BAND[1] + 3) & (r > 30)
    top = R0 + 1.5
    if near.any():
        word[near] = smax(look("word", s[near], h[near]) + 0.24 * (r[near] - top) + 0.1, r[near] - top + noise(P[near], 0.06, 0.12, 9, 2), 0.8)
    near = (np.abs(s) < 12) & (np.abs(h - PLUS[0]) < 12) & (r > 30)
    if near.any():
        u, v = np.abs(s[near]), np.abs(h[near] - PLUS[0])
        bar = [np.hypot(np.maximum(p, 0), np.maximum(q, 0)) + np.minimum(np.maximum(p, q), 0) for p, q in ((u - PLUS[1], v - PLUS[2]), (u - PLUS[2], v - PLUS[1]))]
        word[near] = np.minimum(word[near], smax(smin(bar[0], bar[1], 0.5) + 0.24 * (r[near] - top) + 0.1, r[near] - top, 0.8))
    wet = np.full(len(P), 1e3)
    near = (x < 14) & (y > -38) & (r > 17) & (r < 50)
    if near.any():
        wet[near] = leak(P[near])
    near = (z < FOOT + 10) & (x < 6)
    if near.any():
        wet[near] = smin(wet[near], puddle(P[near]), 4.0)
    return body, word, wet


def whole(P):
    body, word, wet = parts(P)
    f = smin(body, word, 0.5)
    # Where the two halves of the mould met there is a fin, filed down here and there.
    a = SEAM + math.pi / 2
    side = np.abs(P @ np.array([-math.sin(a), math.cos(a), 0.0]))
    fin = 0.75 + noise(P, 0.55, 0.16, 21, 2)
    f = smin(f, smax(f - np.clip(fin, 0.15, 1.0), side - 0.55, 0.35), 0.45)
    return smin(f, wet, 1.5)


def cast(vox):
    """As a mesh, with what the materials want to know about every point of it."""
    def make():
        t0 = time.time()
        g = sdf.surface(whole, (-56, -44.5, 17.0), (44.5, 56, FOOT + TALL + 2.5), vox, mat="cast")
        c = np.array([g.v[list(q)].mean(0) for q in g.f])
        under = (c[:, 2] < FOOT - 0.15) & (np.abs(c[:, 0]) < 47.2) & (np.abs(c[:, 1]) < 47.2)
        keep = [i for i in range(len(g.f)) if not under[i]]
        for a in ("f", "m", "a", "w", "n"):
            setattr(g, a, [getattr(g, a)[i] for i in keep])
        g = g.clean(0)
        print("CAST %d points, %d triangles, %.0f s" % (len(g.v), g.tris(), time.time() - t0), flush=True)
        return dict(v=g.v, f=np.array(g.f), **knows(g))
    q = kept("cast_%02d" % round(vox * 10), make)
    return Geo(q["v"], q["f"], "cast_norm", 180.0), q["n"], {a: q[a] for a in ("what", "room")}


def slopes(v, e=0.3):
    """Which way the surface looks at these points, asked of the shape itself."""
    o = []
    for i in range(0, len(v), 200000):
        c = v[i:i + 200000]
        o.append(np.stack([whole(c + np.eye(3)[k] * e) - whole(c - np.eye(3)[k] * e) for k in range(3)], 1))
    return unit(np.concatenate(o))


def knows(g):
    """For every point what it is a part of, and how much room there is in front of it."""
    v, n = g.v, slopes(g.v)
    chunks = [slice(i, i + 200000) for i in range(0, len(v), 200000)]
    body, word, wet = (np.concatenate(q) for q in zip(*[parts(v[c]) for c in chunks]))
    ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))      # noqa: E731
    h, r = v[:, 2] - FOOT, np.hypot(v[:, 0], v[:, 1])
    wetness = ss(0.5, -0.3, wet - np.minimum(body, word))
    letter = ss(0.35, -0.15, word - body) * (1 - wetness)
    band = ss(BAND[0] - 0.5, BAND[0] + 0.3, h) * ss(BAND[1] + 0.5, BAND[1] - 0.3, h) * ss(R0 + 0.25, R0 - 0.35, r) * (1 - letter) * (1 - wetness)
    room = [np.concatenate([np.clip(whole(v[c] + n[c] * d) / d, 0, 1) for c in chunks]) for d in (1.5, 5.0)]
    return dict(n=n, what=np.stack([wetness, letter, band, np.ones(len(v))], 1).astype(np.float32), room=np.stack([room[0], room[1], r / R0, np.ones(len(v))], 1).astype(np.float32))


def high(vox):
    """The detailed shape as an object, in metres."""
    g, n, facts = cast(vox)
    g.n = [n[list(q)] for q in g.f]
    ob = rk.to_object("high", g.scale(MM), {})
    for name, q in facts.items():
        ob.data.attributes.new(name, "FLOAT_COLOR", "POINT").data.foreach_set("color", q.reshape(-1))
    return ob


def light(tris):
    """The same shape for the game. The way round is unrolled in one piece, with its seam at the back."""
    g, _, _ = cast(0.5)
    g = rk.decimate(g, tris / g.tris())
    g = Geo(g.v, g.f, "cast_norm", 180.0)
    n = slopes(g.v)
    g.n = [n[list(q)] for q in g.f]
    ob = rk.to_object("light", g.scale(MM), {})
    rk.boxmap(ob)
    me = ob.data
    fn = np.array([p.normal for p in me.polygons])
    c = np.array([p.center for p in me.polygons]) / MM
    h, r = c[:, 2] - FOOT, np.hypot(c[:, 0], c[:, 1])
    side = (r > 34) & (r < 47) & ((h > 8) & (h < 129) | (np.abs(fn[:, 2]) < 0.62) & (h > 2.5) & (h < 141))
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers["src"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    for p in me.polygons:
        if side[p.index]:
            mid = math.atan2(-c[p.index][0], c[p.index][1])                     # 0 at the front, the back is where it is cut
            for i, k in zip(p.loop_indices, p.vertices):
                x, y, z = me.vertices[k].co
                a = math.atan2(-x, y)
                a += TAU * round((mid - a) / TAU)
                uv[i] = (a * R0 * MM + 50, z)
    me.uv_layers["src"].data.foreach_set("uv", uv.reshape(-1))
    return ob


def foot(seg, steps):
    """The plinth: moulded, brown, older than the shop."""
    p = [(54.8, 1.4, 0), (57.0, 1.4, 0.9), (57.6, 5.0, 1.3), (55.0, 6.4, 0.7), (*FACE[0], 0.7), (*FACE[1], 0.6), (51.0, 44.5, 0.6), (51.0, 46.8, 0.8), (48.4, 47.8, 0.7), (47.6, FOOT, 1.0), (44.0, FOOT, 0)]
    q = fillet([(h, z, 0.0) for h, z, _ in p], [a[2] for a in p], steps)[:, :2]
    secs = [[(x, y, z) for x, y in rrect(2 * h, 2 * h, 7.0 - (57.6 - h) * 0.25, seg)] for h, z in q]
    felt = [[(x, y, z) for x, y in rrect(2 * h, 2 * h, 5.5, seg)] for h, z in ((54.8, 0.0), (55.4, 0.5), (55.2, 1.5))]
    return [loft(secs, mat="bakelite", ang=48), loft(felt, mat="felt", caps=(False, False), ang=30)]


def sign(seg):
    """The plate with its nails, and the map for what is cut into it."""
    w, h = PLATE
    g = [plate(rrect(w, h, 1.2, 3), 1.3, 0.45, seg=seg, mat="brass_plate", rim=0.6)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.append(lathe([(1.5, 0), (1.45, 0.45), (1.0, 0.85), (0, 1.0)], 10 if seg < 2 else 24, "brass_nail", caps=(False, False), ang=80).move(sx * (w / 2 - 3.1), sy * (h / 2 - 3.1), 1.25))
    up = R("z", 180) @ R("x", 90)
    mid = ((FACE[0][0] + FACE[1][0]) / 2 - 0.15, (FACE[0][1] + FACE[1][1]) / 2)
    M = T(0, mid[0], mid[1]) @ R("x", TILT)
    m = T(0, mid[0] * MM, mid[1] * MM) @ R("x", TILT)
    return [q.xf(up).xf(M) for q in g], {"brass_plate": rk.after(m, FRONT(w, h, -h / 2))}


# The end of the shape.
# ---------------------------------------------------------------- the two finishes

def knowing(s, name):
    c = s.n("ShaderNodeAttribute", attribute_name=name).outputs[0]
    return [s.chan(c, i) for i in range(3)]


def scratches(s, seed=0.0):
    """What a rag with too much paste in it leaves behind: hairs in all directions, and here and there a real one."""
    o = 0.0
    r = np.random.RandomState(int(seed) + 3)
    for i in range(7):
        q = s.n("ShaderNodeMapping")
        s.put(q.inputs["Vector"], s.geo.outputs["Position"])
        q.inputs["Scale"].default_value = (2600, 2600, 110) if i < 5 else (900, 900, 45)
        q.inputs["Rotation"].default_value = tuple(r.uniform(-math.pi, math.pi, 3))
        o = s.add(o, s.mul(s.ss(0.66, 0.76, s.noise(1.0, 1, 0.5, vec=q.outputs[0], dist=0.15, seed=seed + i)), 0.6 if i < 5 else 1.0))
    return s.sat(o)


def corners(s, near, far, c, ro, amount, dirt):
    """Dirt where no finger gets to. Not by looking round, as dirty() does: when this is baked the light shape is in the way."""
    d = s.mul(s.ss(0.15, 0.85, s.add(s.mul(s.inv(near), 0.8), s.mul(s.inv(far), 0.5))), s.ss(0.25, 0.62, s.noise(70, 5, 0.65, seed=17.0)), amount)
    return s.mix(c, lin(dirt), d), s.mixf(ro, 0.85, d)


def brass():
    """Polished every Sunday, except where the rag does not get to."""
    s = Sh("cast_norm")
    wet, letter, band = knowing(s, "what")
    near, far, _ = knowing(s, "room")
    shut = s.sat(s.add(s.mul(s.inv(near), 0.9), s.mul(s.inv(far), 0.75)))
    blot = s.noise(38, 6, 0.62, dist=0.4)
    fine = s.noise(260, 4, 0.7, seed=3.0)
    t = s.sat(s.add(s.mul(s.ss(0.46, 0.80, blot), 0.42), s.mul(s.ss(0.08, 0.70, shut), 1.0), s.mul(s.sub(fine, 0.5), 0.26), s.mul(letter, -0.30)))
    c = s.mix(lin("#e4c883"), s.mix(lin("#9a7237"), lin("#24160b"), s.ss(0.45, 0.95, t)), s.ss(0.10, 0.80, t))
    scr = scratches(s)
    ro = s.add(0.17, s.mul(t, 0.36), s.mul(s.sub(s.noise(70, 5, 0.7, seed=4.0), 0.5), 0.12), s.mul(scr, 0.06))
    ro = s.add(ro, s.mul(s.ss(0.60, 0.72, s.noise(34, 3, 0.5, seed=8.0)), 0.07))                                # thumbs
    # The bottom of the ring is as it came out of the sand, and has never been polished.
    sand = s.noise(1150, 3, 0.6, seed=2.0)
    c = s.mix(c, s.mix(lin("#120a05"), lin("#3d2612"), s.ss(0.35, 0.75, s.add(s.mul(sand, 0.6), s.mul(blot, 0.4)))), s.mul(band, 0.96))
    ro = s.mixf(ro, 0.68, band)
    # Green where the damp stays.
    g = s.mul(s.ss(0.45, 0.95, shut), s.ss(0.50, 0.66, s.noise(85, 6, 0.7, seed=11.0)), 0.55)
    c = s.mix(c, s.mix(lin("#4c7d6b"), lin("#8fb7a0"), fine), g)
    ro = s.mixf(ro, 0.85, g)
    c, ro = corners(s, near, far, c, ro, 0.75, "#1d120a")
    h = s.add(s.mul(s.noise(620, 3, 0.6), 0.10), s.mul(scr, -0.06), s.mul(sand, s.mul(band, 1.1)), s.mul(s.noise(75, 3, 0.5, seed=6.0), 0.5))
    return s.out(c, ro, s.mul(s.sub(0.98, s.mul(g, 0.8)), s.sub(1.0, s.mul(band, 0.25))), h, 0.5, depth=0.00035)


def steel():
    """Blackened in oil, and red enamel in the ring. The edges have been bare since somebody took it home on the bus."""
    s = Sh("cast_worse")
    wet, letter, band = knowing(s, "what")
    near, far, _ = knowing(s, "room")
    shut = s.sat(s.add(s.mul(s.inv(near), 0.9), s.mul(s.inv(far), 0.7)))
    blot = s.noise(34, 6, 0.62, dist=0.5)
    fine = s.noise(300, 4, 0.7, seed=3.0)
    c = s.mix(lin("#3c3e43"), lin("#55504b"), s.ss(0.35, 0.72, blot))
    c = s.mix(c, lin("#41434e"), s.mul(s.ss(0.55, 0.75, s.noise(24, 4, 0.5, seed=5.0)), 0.7))
    c = s.shade(c, s.sub(1.0, s.mul(s.ss(0.1, 0.8, shut), 0.75)))
    scr = scratches(s, 5.0)
    ro = s.add(0.27, s.mul(s.sub(s.noise(60, 5, 0.7, seed=4.0), 0.5), 0.16), s.mul(shut, 0.30), s.mul(scr, 0.07))
    worn = s.sat(s.add(s.mul(s.edge(0.0011), s.ss(0.30, 0.62, s.add(s.mul(fine, 0.5), s.mul(blot, 0.5)))), s.mul(letter, s.ss(0.12, 0.02, s.inv(near)), 1.0), s.mul(wet, s.ss(0.5, 0.9, far), 0.34)))
    c = s.mix(c, lin("#c9c5bd"), worn)
    ro = s.mixf(ro, 0.21, worn)
    chip = s.mul(band, s.ss(0.52, 0.60, s.add(s.mul(s.inv(near), 0.50), s.mul(s.noise(170, 6, 0.68, seed=9.0), 0.66))))
    red = s.mul(band, s.inv(chip))
    c = s.mix(c, s.shade(s.mix(lin("#8a0d09"), lin("#620706"), s.ss(0.3, 0.8, s.noise(50, 4, seed=13.0))), s.add(0.80, s.mul(far, 0.25))), red)
    c = s.mix(c, lin("#120d0b"), chip)
    ro = s.mixf(ro, s.add(0.15, s.mul(s.ss(0.5, 0.8, s.noise(120, 4, seed=14.0)), 0.14)), red)
    ro = s.mixf(ro, 0.6, chip)
    c, ro = corners(s, near, far, c, ro, 0.7, "#100b08")
    h = s.add(s.mul(s.noise(620, 3, 0.6), s.mul(s.inv(red), 0.16)), s.mul(scr, -0.05), s.mul(red, 1.2), s.mul(s.noise(75, 3, 0.5, seed=6.0), 0.5))
    return s.out(c, ro, s.mul(0.97, s.inv(s.sat(s.add(red, s.mul(chip, 0.6))))), h, 0.5, depth=0.00035)


def bakelite():
    s = Sh("bakelite")
    v = s.noise(14, 6, 0.62, dist=2.2)
    c = s.mix(lin("#150b07"), lin("#4a2413"), s.ss(0.42, 0.74, v))
    c = s.mix(c, lin("#6d3a1c"), s.mul(s.ss(0.62, 0.80, s.noise(30, 5, 0.6, dist=1.6, seed=2.0)), 0.45))
    e = s.mul(s.edge(0.0011), s.ss(0.42, 0.62, s.noise(90, 5, 0.7)))
    c = s.mix(c, lin("#7a5032"), s.mul(e, 0.75))
    ro = s.add(0.15, s.mul(s.noise(55, 5, 0.7), 0.16), s.mul(e, 0.35), s.mul(scratches(s, 9.0), 0.08))
    c, ro = dirty(s, c, ro, ao=0.010, amount=0.6, dust=0.26)
    # Nobody dusts it, and every lamp behind it would lie on the top as one white patch.
    ro = s.mixf(ro, 0.74, s.mul(s.ss(0.80, 0.97, s.up()), 0.85))
    return s.out(c, ro, 0.0, s.add(s.mul(s.noise(95, 3), 0.5), s.mul(e, -0.8)), 0.25, depth=0.0005)


def felt():
    s = Sh("felt")
    n = s.noise(900, 4, 0.8)
    c = s.shade(lin("#2f4a2a"), s.add(0.55, s.mul(n, 0.7)))
    c, ro = dirty(s, c, 0.97, amount=0.6)
    return s.out(c, ro, 0.0, n, 0.5)


def brass_plate(name, cut):
    """Rolled brass with the lines of the rolling in it."""
    s = Sh(name)
    lines = s.noise(1.0, 3, 0.6, vec=s.pos((22, 1900, 1900)))
    blot = s.noise(42, 5, 0.6, dist=0.5, seed=4.0)
    c = s.mix(lin("#e6c078"), lin("#c2924c"), s.add(s.mul(lines, 0.45), s.mul(s.ss(0.35, 0.85, blot), 0.55)))
    ro = s.add(0.25, s.mul(s.sub(lines, 0.5), 0.16), s.mul(blot, 0.10))
    h = s.mul(lines, 0.10)
    rim = s.mul(s.ss(0.95, 0.45, s.ao(0.004)), s.ss(0.25, 0.60, s.noise(120, 5, 0.7)))
    c = s.mix(c, lin("#3d2612"), s.mul(rim, 0.85))
    ro = s.mixf(ro, 0.6, rim)
    metal = 0.97
    if cut:
        a, _ = s.img("trophy_plate.png", "label", data=True)
        k = s.chan(a, 0)
        c = s.mix(c, lin("#1d1108"), s.mul(k, 0.92))
        ro = s.mixf(ro, 0.65, k)
        h = s.sub(h, s.mul(k, 1.4))
        metal = s.sub(0.97, s.mul(k, 0.6))
    return s.out(c, ro, metal, h, 0.4, depth=0.0004, round_=0.0003)


def materials():
    brass()
    steel()
    bakelite()
    felt()
    brass_plate("brass_plate", True)
    brass_plate("brass_nail", False)


def wear(obs, finish):
    for o in obs:
        for s in o.material_slots:
            if s.material and s.material.name.startswith("cast"):
                s.material = bpy.data.materials["cast_" + finish]


# ---------------------------------------------------------------- pictures

def stage(w, h, spp, room=3.0):
    """The room as it is where the trophy stands, and in front of it what a photographer would have brought: metal is only as
    good as what there is to be seen in it."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    rk.gpu(sc)
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = spp, True, 8
    sc.render.threads_mode, sc.render.threads = "FIXED", rk.THREADS
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.film_transparent = True
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    wd = bpy.data.worlds.new("w")
    sc.world = wd
    wd.use_nodes = True
    N, L = wd.node_tree.nodes, wd.node_tree.links
    co, mp, im, sep, com = (N.new("ShaderNode" + q) for q in ("TexCoord", "Mapping", "TexEnvironment", "SeparateColor", "CombineColor"))
    mp.inputs["Rotation"].default_value = (0, 0, math.pi / 2)
    im.image = bpy.data.images.load(rk.ROOT + "/game/assets/room/trophy_ball.jpg")
    im.image.colorspace_settings.name = "Non-Color"
    L.new(co.outputs["Generated"], mp.inputs[0])
    L.new(mp.outputs[0], im.inputs[0])
    L.new(im.outputs[0], sep.inputs[0])
    for i in range(3):                                                          # tools/board_pictures.py keeps the fourth root of a quarter
        q = N.new("ShaderNodeMath")
        q.operation = "POWER"
        q.inputs[1].default_value = 4.0
        L.new(sep.outputs[i], q.inputs[0])
        L.new(q.outputs[0], com.inputs[i])
    L.new(com.outputs[0], N["Background"].inputs[0])
    N["Background"].inputs[1].default_value = 4.0 * room

    def lamp(at_, to, size, glow, col, soft=0.25):
        """A lit card. soft: how much of it, from the edge inwards, fades out. Nothing has a hard edge in a good reflection."""
        m = bpy.data.materials.new("card")
        m.use_nodes = True
        q = Sh.__new__(Sh)
        q.m, q.t, q._geo, q._uv = m, m.node_tree, None, None
        q.t.nodes.clear()
        u = [q.math("ABSOLUTE", q.mul(q.local(i), 2.0 / size[i])) for i in range(2)]
        f = q.mul(q.ss(1.0, 1.0 - soft, u[0]), q.ss(1.0, 1.0 - soft, u[1]))
        e, o = q.n("ShaderNodeEmission"), q.n("ShaderNodeOutputMaterial")
        q.put(e.inputs[0], (*col, 1.0))
        q.put(e.inputs[1], q.mul(f, glow))
        q.t.links.new(e.outputs[0], o.inputs[0])
        me = bpy.data.meshes.new("card")
        w_, h_ = size[0] / 2, size[1] / 2
        me.from_pydata([(-w_, -h_, 0), (w_, -h_, 0), (w_, h_, 0), (-w_, h_, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(m)
        o = bpy.data.objects.new("card", me)
        o.location = at_
        o.rotation_euler = (rk.Vector(to) - rk.Vector(at_)).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = False
        sc.collection.objects.link(o)
        return o
    mid = (0, 0, 0.11)
    lamp((-0.60, 0.36, 0.30), mid, (0.20, 0.95), 24, (1.0, 0.82, 0.60), 0.7)        # a warm strip on the right...
    lamp((0.60, 0.44, 0.24), mid, (0.15, 0.95), 15, (0.84, 0.92, 1.0), 0.7)         # ...a cooler one on the left...
    lamp((0.05, 0.60, 0.95), mid, (0.80, 0.40), 9, (1.0, 0.88, 0.72), 0.7)          # ...one over the camera...
    lamp((0.10, 1.20, -0.20), mid, (2.6, 1.5), 0.55, (1.0, 0.93, 0.84), 1.0)        # ...a big dull card behind it...
    lamp((0.42, -0.50, 0.40), mid, (0.16, 0.70), 26, (1.0, 0.72, 0.42), 0.6)        # ...and light on the edges from behind.
    lamp((-0.42, -0.50, 0.36), mid, (0.12, 0.70), 22, (1.0, 0.78, 0.52), 0.6)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def aim(cam, az, el, far, look_at, lens):
    a, e = math.radians(az), math.radians(el)
    d = rk.Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    cam.data.lens, cam.data.clip_start = lens, 0.01
    cam.location = rk.Vector(look_at) + d * far
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def opt(flags, name, other=None):
    return next((f.split("=", 1)[1] for f in flags if f.startswith("--%s=" % name)), other)


def fine(coarse):
    """The detailed shape and everything that stands under it, as objects."""
    g, maps = sign(3)
    return high(0.9 if coarse else 0.5), rk.to_object("rest", mm(foot(10, 6) + g), maps)


def small_pictures(flags):
    hi, rest = fine("--coarse" in flags)
    sc, cam = stage(400, 500, 48)
    out = opt(flags, "to", rk.WORK + "/trophy")
    os.makedirs(out, exist_ok=True)
    views = {"front": (0, 5, 1.0, (0, 0, 0.100), 165), "left": (45, 13, 1.0, (0, 0, 0.100), 150), "right": (-45, 13, 1.0, (0, 0, 0.100), 150), "top": (28, 48, 1.0, (0, 0, 0.110), 150),
             "word": (14, 8, 0.8, (0, 0, 0.128), 240), "plate": (12, 10, 0.8, (0, 0, 0.040), 240)}
    for f in ([opt(flags, "only")] if opt(flags, "only") else ["norm", "worse"]):
        wear([hi], f)
        for v in opt(flags, "views", "front,left").split(","):
            aim(cam, *views[v])
            sc.render.filepath = "%s/%s_%s.png" % (out, f, v)
            bpy.ops.render.render(write_still=True)
            print("SEEN", f, v, flush=True)


def pictures(flags):
    """For the page with the results, and where on them the plate is."""
    from bpy_extras.object_utils import world_to_camera_view
    hi, rest = fine("--coarse" in flags)
    w, h = 640, 800
    sc, cam = stage(w, h, int(opt(flags, "spp", 256)))
    floor = bpy.data.meshes.new("floor")
    floor.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    floor = bpy.data.objects.new("floor", floor)
    floor.is_shadow_catcher = True
    sc.collection.objects.link(floor)
    aim(cam, 0, 6, 1.6, (0, 0, 0.0975), 262)
    bpy.context.view_layer.update()
    out = opt(flags, "to", rk.ROOT + "/game/assets/ui")
    os.makedirs(out, exist_ok=True)
    M = T(0, ((FACE[0][0] + FACE[1][0]) / 2 - 0.15 + 1.3) * MM, (FACE[0][1] + FACE[1][1]) / 2 * MM) @ R("x", TILT)
    for name, dx, dz in (("the plate", 0, 0), ("inside its line", 4.2, 3.4)):
        p = [world_to_camera_view(sc, cam, rk.Vector((M @ np.array([x * MM, 0, z * MM, 1]))[:3])) for x in (PLATE[0] / 2 - dx, dx - PLATE[0] / 2) for z in (PLATE[1] / 2 - dz, dz - PLATE[1] / 2)]
        xs, ys = [q.x * w for q in p], [(1 - q.y) * h for q in p]
        print("PLATE %s: x %.1f to %.1f, y %.1f to %.1f" % (name, min(xs), max(xs), min(ys), max(ys)), flush=True)
    for f in ([opt(flags, "only")] if opt(flags, "only") else ["norm", "worse"]):
        wear([hi], f)
        sc.render.filepath = "%s/trophy_%s.png" % (out, f)
        bpy.ops.render.render(write_still=True)
        subprocess.run([rk.ROOT + "/.cache/venv/Scripts/python.exe", rk.HERE + "/paint_trophy.py", sc.render.filepath], check=True)
        print("PICTURE", f, flush=True)


# ---------------------------------------------------------------- for the game

def again(set_, prop, name, size, samples):
    """The colours and the roughness once more, in the finish that the objects wear now, onto the same places."""
    sc = bpy.context.scene
    for kind in ("col", "arm"):
        im = bpy.data.images.new("%s_%s" % (name, kind), size, size, alpha=True)
        if kind == "arm":
            im.colorspace_settings.name = "Non-Color"
        im.generated_color = (0.0, 0.0, 0.0, 0.0)
        own = {m for q in prop.parts if q.high for m in q.high.data.materials}
        undo = []
        for m in {m for q in prop.parts for o in (q.ob, q.high) if o for m in o.data.materials}:
            n = m.node_tree.nodes.new("ShaderNodeTexImage")
            n.image = im
            for q in m.node_tree.nodes:
                q.select = q == n
            m.node_tree.nodes.active = n
            undo.append((rk._pass(m, kind, 0.12, m in own), m, n))
        sc.cycles.samples = samples * (2 if kind == "arm" else 1)
        kw = dict(type="EMIT", margin=0, use_clear=False)
        rk._select([q.ob for q in prop.parts if not q.high])
        bpy.ops.object.bake(**kw)
        for q in prop.parts:
            if q.high:
                rk._select([q.high, q.ob], q.ob)
                bpy.ops.object.bake(use_selected_to_active=True, cage_extrusion=q.gap, max_ray_distance=q.gap * 2.5, **kw)
        for u, m, n in undo:
            u()
            m.node_tree.nodes.remove(n)
        im.filepath_raw, im.file_format = rk.WORK + "/%s_%s.png" % (name, kind), "PNG"
        im.save()
        print("BAKED", name, kind, flush=True)
    a = []
    for kind, end, q in (("col", "diff", "90"), ("arm", "arm", "86")):
        a += [rk.WORK + "/%s_%s.png" % (name, kind), rk.OUT + "/%s_%s.jpg" % (name, end), q]
    subprocess.run([rk.ROOT + "/.cache/venv/Scripts/python.exe", rk.HERE + "/spread.py", rk.WORK + "/%s_arm.png" % name] + a, check=True)


def game(quick):
    hi, lo = high(0.5), light(6500)
    wear([hi], "norm")
    g, maps = sign(1)
    rest = Part(mm(foot(4, 2) + g), maps=maps, dens={None: 0.85, "brass_plate": 1.7, "felt": 0.3})
    p = Prop("trophy_battery", [rest, Part(lo, uv="keep", high=hi, gap=0.0012)], "")
    rk.note = lambda lst: None                                                  # nothing in the Room stands it anywhere, the game does
    size, samples = 1024, 24
    bake("trophy", [p], size, reach=0.05, samples=samples, quick=quick)
    wear([hi], "worse")
    again("trophy", p, "trophy_worse", size // 2 if quick else size, 8 if quick else samples)


def main():
    _, flags = argv()
    reset()
    materials()
    if "--look" in flags:
        small_pictures(flags)
    elif "--pictures" in flags:
        pictures(flags)
    else:
        game("--quick" in flags)


if __name__ == "__main__":
    main()
