"""Pieces that several buildings share: windows, doors, shutters, gutters, lamps, tyres, furniture, neon.

Unless said otherwise a piece is built in the current local frame with its back in the plane y = 0, facing +Y, x centred,
z up from its lower edge. g is a kit.Geo, c the collision Geo (or None).
"""
import math
import random

import kit
from kit import Matrix, Vector, blob, circle, cuts, frame, lerp, linspace, rad, rect, rrect


CH = 1.0        # chamfers on window and door frames; 0 saves two thirds of their triangles on big buildings


# ---------------------------------------------------------------- glass

def pane(g, x0, z0, x1, z1, y=0.0, state="ok", seed=1, mat="glass_dirty", both=True):
    """state: ok, broken (a hole with teeth), shards (only teeth left in the frame), gone."""
    if g.iscol or state == "gone":
        return
    w, h = x1 - x0, z1 - z0

    def put(P, T):
        for t in T:
            q = [(P[i][0], y, P[i][1]) for i in t]
            g.face(q, mat, out=(0, 1, 0), wear=0.0)
            if both:
                g.face([(a, y - 0.006, b) for a, _, b in q], mat, out=(0, -1, 0))
    with g.part():
        if state == "ok":
            put(rect(x0, z0, x1, z1), [(0, 1, 2), (0, 2, 3)])
            return
        # the hole: long uneven teeth pointing at where the stone went through
        rng = random.Random(seed)
        full = state == "shards"
        cx, cz = lerp(x0, x1, rng.uniform(0.3, 0.7)), lerp(z0, z1, rng.uniform(0.35, 0.7))
        n = rng.randint(12, 16)
        angs = sorted((i + rng.uniform(-0.38, 0.38)) * kit.TAU / n for i in range(n))
        size = min(w, h) * rng.uniform(0.34, 0.46)
        hole, deep = [], False
        for a in angs:
            deep = not deep if rng.random() < 0.72 else deep
            q = rng.uniform(0.34, 0.6) if deep else rng.uniform(0.8, 1.15)
            r = min((x1 - cx if math.cos(a) > 0 else cx - x0) / max(1e-6, abs(math.cos(a))),
                    (z1 - cz if math.sin(a) > 0 else cz - z0) / max(1e-6, abs(math.sin(a)))) * 0.985
            r = min(r, r * (rng.uniform(0.5, 0.8) if deep else rng.uniform(0.93, 1.1)) if full else size * q * (1.5 if abs(math.sin(a)) > 0.7 else 1.0))
            hole.append((cx + r * math.cos(a), cz + r * math.sin(a)))
        P, T = kit.triangulate(rect(x0, z0, x1, z1), [hole])
        put(P, T)


def frame_rect(g, x0, z0, x1, z1, w=0.07, d=0.09, mat="metal_white_rust", y=0.0, c=0.008, sill=True):
    """Four sides around an opening; the frame's front stands at y + d / 2."""
    c *= CH
    zc, xc = (z0 + z1) / 2, (x0 + x1) / 2
    g.box(w, d, z1 - z0, (x0 + w / 2, y, zc), mat, c=c, uvrand=True)
    g.box(w, d, z1 - z0, (x1 - w / 2, y, zc), mat, c=c, uvrand=True)
    g.box(x1 - x0 - 2 * w, d, w, (xc, y, z1 - w / 2), mat, c=c, uvrand=True)
    g.box(x1 - x0 - 2 * w, d, w, (xc, y, z0 + w / 2), mat, c=c, uvrand=True)


def window(g, w, h, nx=2, nz=1, mat="metal_white_rust", depth=0.12, states=None, seed=1, sill="concrete", bar=0.045, fw=0.06, boards=None,
           glass="glass_dirty"):
    """Window for a hole of w x h whose lower edge is z = 0 and whose wall face is y = 0; sits `depth` back in the wall."""
    if g.iscol:
        g.box(w, 0.08, h, (0, -depth, h / 2))
        return
    rng = random.Random(seed)
    y = -depth
    frame_rect(g, -w / 2, 0, w / 2, h, fw, 0.08, mat, y)
    xs, zs = linspace(-w / 2 + fw, w / 2 - fw, nx + 1), linspace(fw, h - fw, nz + 1)
    for x in xs[1:-1]:
        g.box(bar, 0.05, h - 2 * fw, (x, y, h / 2), mat, uvrand=True)
    for z in zs[1:-1]:
        g.box(w - 2 * fw, 0.045, bar, (0, y, z), mat, uvrand=True)
    k = 0
    for j in range(nz):
        for i in range(nx):
            st = states[k % len(states)] if states else rng.choice(("ok", "ok", "ok", "broken", "shards"))
            pane(g, xs[i], zs[j], xs[i + 1], zs[j + 1], y, st, seed * 31 + k, glass)
            k += 1
    if sill:
        g.box(w + 0.16, depth + 0.14, 0.07, (0, -depth / 2 + 0.04, -0.035), sill, c=0.012, uvrand=True)
    for b in boards or ():
        x0, z0, x1, z1 = b[:4]
        yy = 0.02 if max(abs(x0), abs(x1)) > w / 2 - 0.01 else y + 0.036
        g.board((x0, yy, z0), (x1, yy, z1), b[4] if len(b) > 4 else 0.2, 0.025, b[5] if len(b) > 5 else "planks_raw", up=(0, 1, 0))


def louvre_window(g, w, h, n=8, mat="metal_white_rust", depth=0.08, seed=1, gone=(), glass="glass_dirty"):
    """Jalousie: tilted glass slats."""
    if g.iscol:
        return
    frame_rect(g, -w / 2, 0, w / 2, h, 0.05, 0.08, mat, -depth)
    rng = random.Random(seed)
    for i in range(n):
        if i in gone:
            continue
        z = 0.05 + (h - 0.1) * (i + 0.5) / n
        a = rad(28 + rng.uniform(-6, 6))
        d = (h - 0.1) / n * 0.62
        with g.part():
            q = [(-w / 2 + 0.05, -depth - d * math.sin(a), z + d * math.cos(a)), (w / 2 - 0.05, -depth - d * math.sin(a), z + d * math.cos(a)),
                 (w / 2 - 0.05, -depth + d * math.sin(a), z - d * math.cos(a)), (-w / 2 + 0.05, -depth + d * math.sin(a), z - d * math.cos(a))]
            g.face(q, glass, out=(0, 1, 0.5))
            g.face([(x, y - 0.006, zz) for x, y, zz in q], glass, out=(0, -1, -0.5))


# ---------------------------------------------------------------- doors

def door(g, w, h, mat="planks_white", angle=0.0, hinge=-1, frame_mat="planks_raw", depth=0.1, panes=False, t=0.045, knob="chrome", kick=False,
         panels=True, sign=None, c=None):
    """Door leaf in a frame for a hole of w x h. angle opens it outward, hinge = -1 (x-) or 1."""
    y = -depth
    if g.iscol:
        with g.at(hinge * (w / 2 - 0.07), y, 0, rz=-hinge * angle):
            g.box(w - 0.14, t, h - 0.08, (-hinge * (w / 2 - 0.07), 0, h / 2))
        return
    for s in (-1, 1):
        g.box(0.07, 0.13, h, (s * (w / 2 - 0.035), y, h / 2), frame_mat, c=0.008 * CH, uvrand=True, grain=(0, 0, 1))
    g.box(w - 0.14, 0.13, 0.07, (0, y, h - 0.035), frame_mat, c=0.008 * CH, uvrand=True, grain=(1, 0, 0))
    lw, lh = w - 0.15, h - 0.09
    with g.at(hinge * (w / 2 - 0.075), y, 0.015, rz=-hinge * angle):
        cx = -hinge * lw / 2
        if panes:
            z0 = lh * 0.42
            g.box(lw, t, z0, (cx, 0, z0 / 2), mat, uvrand=True, grain=(0, 0, 1))
            for s in (-1, 1):
                g.box(0.1, t, lh - z0, (cx + s * (lw / 2 - 0.05), 0, (lh + z0) / 2), mat, uvrand=True, grain=(0, 0, 1))
            g.box(lw - 0.2, t, 0.1, (cx, 0, lh - 0.05), mat, uvrand=True, grain=(1, 0, 0))
            with g.at(cx, 0, 0):
                pane(g, -lw / 2 + 0.1, z0, lw / 2 - 0.1, lh - 0.1, 0, panes if isinstance(panes, str) else "ok", 5)
        else:
            g.box(lw, t, lh, (cx, 0, lh / 2), mat, c=0.006, uvrand=True, grain=(0, 0, 1), step=1.1)
            if panels:
                for z0, z1 in ((0.12, 0.44), (0.52, 0.93)):
                    for s in (-1, 1):
                        pw = lw / 2 - 0.16
                        for sy in (1, -1):
                            with g.part():
                                a, b = lh * z0, lh * z1
                                x = cx + s * (lw / 4)
                                q = [(x - pw / 2, a), (x + pw / 2, a), (x + pw / 2, b), (x - pw / 2, b)]
                                qi = kit.offset(q, 0.035)
                                for i in range(4):
                                    j = (i + 1) % 4
                                    lo, hi = sy * (t / 2 + 0.001), sy * (t / 2 + 0.014)
                                    g.face([_xz(q[i], lo), _xz(q[j], lo), _xz(qi[j], hi), _xz(qi[i], hi)], mat, out=(0, sy, 0), wear=0.7,
                                           grain=(0, 0, 1))
                                g.face([_xz(p, sy * (t / 2 + 0.014)) for p in qi], mat, out=(0, sy, 0), grain=(0, 0, 1))
        if kick:
            g.box(lw - 0.1, 0.004, 0.24, (cx, t / 2 + 0.003, 0.16), "steel_brushed")
        kx = cx - hinge * (lw / 2 - 0.07)
        g.ball(0.032, (kx, t / 2 + 0.045, lh * 0.47), 8, 5, knob)
        g.rod((kx, -t / 2, lh * 0.47), (kx, t / 2 + 0.04, lh * 0.47), 0.012, 5, knob)
        if sign:
            nm, sw, sh, sz, uv = sign
            with g.at(cx, 0, 0):
                g.box(sw + 0.015, 0.012, sh + 0.015, (0, t / 2 + 0.006, sz + sh / 2), "metal_dark_rust")
                g.sign(nm, sw, sh, t / 2 + 0.0135, sz, uv=uv, nx=1)


def _xz(p, y):
    return (p[0], y, p[1])


def shutter(g, w, h, z0=0.0, mat="metal_grey", pitch=0.11, dent=0.0, seed=1, y=0.0, rails=True, box=True, back=True):
    """Roller shutter hanging from h down to z0, slats as real folds."""
    if g.iscol:
        g.box(w, 0.06, h - z0, (0, y, (h + z0) / 2))
        return
    n = max(1, int(round((h - z0) / pitch)))
    xs = linspace(-w / 2, w / 2, 7 if dent else 3)

    def d(x, z):
        return -dent * math.exp(-((x - w * 0.12) / (w * 0.2)) ** 2 - ((z - h * 0.3) / (h * 0.22)) ** 2)
    with g._auto(True):
        for k in range(n):
            a, b = lerp(z0, h, k / n), lerp(z0, h, (k + 1) / n)
            for x0, x1 in zip(xs, xs[1:]):
                for za, zb, ya, yb in ((a, lerp(a, b, 0.22), 0.0, 0.026), (lerp(a, b, 0.22), b, 0.026, 0.0)):
                    q = [(x0, y + ya + d(x0, za), za), (x1, y + ya + d(x1, za), za), (x1, y + yb + d(x1, zb), zb), (x0, y + yb + d(x0, zb), zb)]
                    g.face(q, mat, out=(0, 1, 0), wear=0.25 if ya == 0 else 0.0)
                if back and k % 2 == 0:
                    b2 = lerp(z0, h, min(1, (k + 2) / n))
                    g.face([(x0, y - 0.012 + d(x0, a), a), (x1, y - 0.012 + d(x1, a), a), (x1, y - 0.012 + d(x1, b2), b2), (x0, y - 0.012 + d(x0, b2), b2)], mat, out=(0, -1, 0))
    g.box(w, 0.05, 0.08, (0, y, z0 + 0.03), "metal_dark_rust", c=0.008)
    if rails:
        for s in (-1, 1):
            g.box(0.07, 0.1, h, (s * (w / 2 + 0.01), y, h / 2), "metal_dark_rust", uvrand=True)
    if box:
        g.box(w + 0.1, 0.36, 0.36, (0, y - 0.12, h + 0.16), "metal_grey", c=0.03, uvrand=True)


# ---------------------------------------------------------------- roof edges, pipes, vents

def gutter(g, p0, p1, n, r=0.07, mat="metal_white_rust", drop=0.03):
    """Half-round gutter from p0 to p1 hanging off a wall with outward normal n (2D)."""
    if g.iscol:
        return
    N = Vector((n[0], n[1], 0))
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    side = d.cross(Vector((0, 0, 1)))
    s = 1 if side.dot(N) > 0 else -1
    prof = [(s * (r + r * math.cos(a)), r * math.sin(a)) for a in linspace(math.pi, math.tau, 6)]
    L = (p1 - p0).length
    path = [p0.lerp(p1, t) - Vector((0, 0, drop * math.sin(math.pi * t))) for t in linspace(0, 1, max(2, int(L / 2.5) + 1))]
    g.sweep(prof, path, mat, open_prof=True, smooth=True, wear=0.2, flip=s < 0)
    g.sweep([(a, b + 0.006) for a, b in prof], path, mat, open_prof=True, smooth=True, wear=0.2, flip=s > 0)


def downpipe(g, p, z1, z0=0.1, n=(0, 1), r=0.045, mat="metal_white_rust", kick=0.22, off=0.09, top=0.0):
    """Rainwater pipe on a wall point p = (x, y), with brackets and a kicked out foot."""
    if g.iscol:
        return
    N = Vector((n[0], n[1], 0)).normalized()
    b = Vector((p[0], p[1], 0)) + N * off
    pts = [Vector((b.x, b.y, z1)) + N * top, Vector((b.x, b.y, z1 - 0.18 - top * 0.6)), Vector((b.x, b.y, z0 + 0.22)), Vector((b.x, b.y, z0 + 0.08)) + N * kick * 0.4,
           Vector((b.x, b.y, z0)) + N * kick]
    g.tube(pts, r, 8, mat)
    for z in cuts(z0 + 0.5, z1 - 0.4, 1.6):
        with g.facing((p[0], p[1], z), n):
            g.box(r * 2 + 0.05, off + r + 0.01, 0.035, (0, (off + r) / 2, 0), "metal_dark_rust")


def vent_pipe(g, x, y, z, h=0.7, r=0.06, mat="metal_dark_rust", cap=True, lean=0.0):
    if g.iscol:
        return
    with g.at(x, y, z, rx=lean):
        g.lathe([(r * 2.4, 0), (r * 1.5, 0.05), (r * 1.02, 0.07), (r, h)], 9, mat)
        if cap:
            g.lathe([(r * 0.7, h + 0.02), (r * 2.0, h + 0.05), (0.004, h + 0.14)], 9, mat)
            g.lathe([(0.004, h + 0.04), (r * 1.9, h + 0.045)], 9, mat)


def roof_vent(g, x, y, z, r=0.22, h=0.45, mat="metal_white_rust", n=12):
    """Spinning ventilator, long stopped."""
    if g.iscol:
        g.cyl(r, h + r, (x, y, z), 8)
        return
    with g.at(x, y, z, rx=4):
        g.lathe([(r * 1.15, 0), (r * 0.8, 0.06), (r * 0.72, h * 0.55), (r * 0.78, h * 0.6)], n, mat)
        with g._auto():
            for i in range(n):
                a, b = kit.TAU * i / n, kit.TAU * (i + 0.75) / n
                for z0, z1, r0, r1 in ((h * 0.6, h * 0.95, r * 0.78, r), (h * 0.95, h * 1.3, r, r * 0.55)):
                    q = [(r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * 0.8 * math.cos(b), r0 * 0.8 * math.sin(b), z0),
                         (r1 * 0.8 * math.cos(b), r1 * 0.8 * math.sin(b), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)]
                    g.face(q, mat, wear=0.4, out=(math.cos(a), math.sin(a), 0))
        g.lathe([(r * 0.66, h * 0.6), (r * 0.72, h * 0.95), (r * 0.5, h * 1.25)], 8, "iron_dark")
        g.lathe([(r * 0.6, h * 1.29), (0.005, h * 1.42)], n, mat)


def antenna(g, x, y, z, h=2.2, seed=1):
    if g.iscol:
        return
    rng = random.Random(seed)
    with g.at(x, y, z, rx=rng.uniform(-7, 7), ry=rng.uniform(-9, 9), rz=rng.uniform(0, 180)):
        g.rod((0, 0, 0), (0, 0, h), 0.018, 5, "metal_dark_rust")
        g.rod((-0.7, 0, h - 0.1), (0.75, 0, h - 0.06), 0.012, 4, "steel")
        for i, x_ in enumerate(linspace(-0.66, 0.7, 7)):
            L = lerp(0.62, 0.3, i / 6)
            if i == 4:
                continue
            zb, d = lerp(h - 0.1, h - 0.06, (x_ + 0.7) / 1.45) + 0.012, rng.uniform(-0.05, 0.05)
            g.rod((x_, -L, zb - d), (x_, L, zb + d), 0.007, 3, "steel")


def aircon(g, w=0.72, h=0.46, d=0.5, seed=1, c=None, mat="metal_white_rust", inset=0.12):
    """Window air conditioner hanging out of the wall."""
    if g.iscol:
        g.box(w, d, h, (0, d / 2 - 0.02, h / 2))
        return
    rng = random.Random(seed)
    with g.at(0, 0, 0, rx=-rng.uniform(1.5, 5), rz=rng.uniform(-1, 1)):
        g.box(w, d, h, (0, d / 2, h / 2), mat, c=0.018, uvrand=True)
        for i in range(6):
            z = lerp(0.07, h - 0.07, i / 5)
            with g.at(0.05, d + 0.004, z, rx=-32):
                g.box(w * 0.78, 0.004, 0.05, (0, 0, 0), "metal_dark_rust", wear=0.5, faces="Y")
        g.box(w * 0.8, 0.004, h - 0.09, (0.05, d + 0.001, h / 2), "iron_dark", faces="Y")
        for s in (-1, 1):
            for i in range(3):
                g.box(0.004, d * 0.5, 0.02, (s * (w / 2 + 0.002), d * 0.55, h * 0.4 + i * 0.07), "iron_dark", faces="X" if s > 0 else "x")
    for s in (-1, 1):
        g.bar((s * w * 0.38, 0, -0.28), (s * w * 0.38, d * 0.8, -0.02), 0.03, 0.03, "metal_dark_rust")


def meter(g, z=1.5, conduit=2.0, mat="metal_grey"):
    """Electricity meter with its pipe going up the wall."""
    if g.iscol:
        return
    g.box(0.36, 0.13, 0.5, (0, 0.065, z), mat, c=0.012)
    g.cyl(0.11, 0.07, (0, 0.13, z + 0.08), 12, "steel", axis=(0, 1, 0), c=0.01)
    g.cyl(0.095, 0.05, (0, 0.2, z + 0.08), 12, "glass_dark", axis=(0, 1, 0), c=0.02)
    g.tube([(0, 0.06, z + 0.25), (0, 0.06, z + conduit), (0, 0.2, z + conduit + 0.12), (0, 0.26, z + conduit + 0.02)], 0.022, 6, "metal_dark_rust")
    g.tube([(0.08, 0.06, z - 0.25), (0.08, 0.06, -0.2)], 0.022, 6, "metal_dark_rust")


def lamp_gooseneck(g, reach=0.7, up=0.45, r=0.2, lit=True, mat="metal_green"):
    """Bent-arm sign lamp on a wall, bulb in lamp_warm."""
    if g.iscol:
        return
    pts = [(0, 0, 0)] + [(0, reach * t, up * math.sin(t * math.pi * 0.72)) for t in linspace(0.15, 1, 7)]
    g.tube(pts, 0.018, 6, "metal_dark_rust")
    g.cyl(0.05, 0.02, (0, 0, 0), 8, "metal_dark_rust", axis=(0, 1, 0))
    with g.at(0, reach, pts[-1][2] - 0.02, rx=-14):
        g.lathe([(r, -0.19), (r * 0.82, -0.09), (0.05, 0.0), (0.04, 0.05), (0.004, 0.06)], 12, mat, wear=[1, 0, 0, 0])
        g.lathe([(0.04, 0.0), (r * 0.8, -0.092), (r * 0.98, -0.19)], 12, "metal_white_rust")
        g.cyl(0.027, 0.07, (0, 0, -0.07), 6, "iron_dark", caps=False)
        g.ball(0.055, (0, 0, -0.1), 8, 5, "lamp_warm" if lit else "plastic_white")


def tube_light(g, L=1.5, lit=True, dangle=0.0):
    """Fluorescent batten under a ceiling: hangs at z = 0 downward, along x."""
    if g.iscol:
        return
    with g.at(0, 0, 0, ry=dangle):
        g.box(L, 0.14, 0.06, (0, 0, -0.03), "metal_white_rust", c=0.01)
        g.rod((-L / 2 + 0.05, 0, -0.085), (L / 2 - 0.05, 0, -0.085), 0.02, 6, "lamp_cold" if lit else "plastic_white")


# ---------------------------------------------------------------- loose things

def tyre(g, r=0.36, w=0.22, at=(0, 0, 0), axis=(0, 0, 1), n=16, mat="rubber", rim=False):
    """Tyre lying with its middle at `at`."""
    if g.iscol:
        g.cyl(r, w, Vector(at) - Vector(axis) * w / 2, 10, axis=axis)
        return
    a, b = r * 0.62, w / 2
    pr = [(a, -b * 0.55), (a * 1.08, -b * 0.95), (r * 0.9, -b), (r, -b * 0.72), (r, b * 0.72), (r * 0.9, b), (a * 1.08, b * 0.95), (a, b * 0.55), (a, -b * 0.55)]
    with g.at(m=Matrix.Translation(at) @ frame(axis, kit.Y if abs(axis[2]) > 0.9 else kit.Z)):
        g.lathe(pr, n, mat, wear=[0, 0, 0.5, 0, 0.5, 0, 0, 0])
        if rim:
            g.lathe([(0.004, 0.05), (0.1, 0.05), (a, 0.0), (a * 1.02, b * 0.6)][::-1], n, rim)
            g.lathe([(0.004, 0.03), (0.1, 0.03), (a, -0.02), (a * 1.02, -b * 0.6)], n, rim)


def can(g, x, y, z, r=0.05, h=0.12, mat="metal_white_rust", n=7, tip=False):
    if g.iscol:
        return
    if tip:
        g.cyl(r, h, (x, y, z + r), n, mat, axis=(math.cos(x * 9), math.sin(x * 9), 0))
    else:
        g.cyl(r, h, (x, y, z), n, mat)


def shelf_unit(g, w=1.6, h=1.6, d=0.4, n=4, mat="metal_grey", seed=1, stock=0.4, c=None):
    """Shop shelving, open front, some cans left."""
    if g.iscol:
        g.box(w, d, h, (0, d / 2, h / 2))
        return
    rng = random.Random(seed)
    for s in (-1, 1):
        g.box(0.03, d, h, (s * (w / 2 - 0.015), d / 2, h / 2), mat, uvrand=True)
    g.box(w - 0.06, 0.012, h, (0, 0.01, h / 2), mat, uvrand=True)
    for i in range(n):
        z = lerp(0.1, h - 0.05, i / (n - 1))
        with g.at(0, d / 2, z, rx=rng.uniform(-1, 1), ry=rng.uniform(-1.5, 1.5) if rng.random() < 0.4 else 0):
            g.box(w - 0.06, d - 0.02, 0.025, (0, 0, 0), mat, uvrand=True)
            if i < n - 1:
                x = -w / 2 + 0.12
                while x < w / 2 - 0.12:
                    if rng.random() < stock:
                        can(g, x, rng.uniform(-0.05, 0.1), 0.0125, rng.uniform(0.04, 0.06), rng.uniform(0.1, 0.2),
                            rng.choice(("metal_white_rust", "metal_red", "metal_blue", "metal_yellow_rust", "metal_green")), 6)
                    x += rng.uniform(0.12, 0.3)


def stool(g, x, y, z=0.0, h=0.75, tilt=(0, 0), seat="plastic_red"):
    if g.iscol:
        return
    with g.at(x, y, z, rx=tilt[0], ry=tilt[1]):
        g.lathe([(0.2, 0), (0.19, 0.03), (0.04, 0.06), (0.035, h - 0.08), (0.16, h - 0.06)], 10, "chrome")
        g.lathe([(0.17, h - 0.07), (0.19, h - 0.05), (0.19, h - 0.01), (0.15, h + 0.02), (0.004, h + 0.025)], 10, seat)


def rubble(g, pts, r=(0.08, 0.3), n=20, mat=("concrete_cracked",), seed=1, z=0.0, inside=None):
    """Broken bits scattered over boxes given as (x0, y0, x1, y1)."""
    if g.iscol:
        return
    rng = random.Random(seed)
    for _ in range(n):
        b = rng.choice(pts)
        q = r[0] + (r[1] - r[0]) * rng.random() ** 2.2
        x, y = rng.uniform(b[0], b[2]), rng.uniform(b[1], b[3])
        g.chunk(q, (x, y, z), rng.choice(mat), flat=0.6, rest=0.2)


def soda_machine(v, c):
    c.box(0.9, 0.74, 1.9, (0, 0.37, 0), base=True)
    for x in (-0.36, 0.36):
        for y in (0.1, 0.62):
            v.box(0.07, 0.07, 0.09, (x, y, 0), "iron_dark", base=True)
    v.box(0.9, 0.72, 1.8, (0, 0.36, 0.09), "metal_red", base=True, c=0.05, step=0.7)
    v.sign("soda", 0.77, 1.7, 0.723, 0.14, nx=2, nz=3)
    v.box(0.3, 0.06, 0.14, (0.16, 0.745, 0.28), "iron_dark", c=0.01)
    v.box(0.14, 0.05, 0.2, (-0.33, 0.74, 1.02), "chrome", c=0.01)
    v.box(0.92, 0.03, 0.03, (0, 0.725, 1.86), "chrome")


# ---------------------------------------------------------------- neon letters

def _arc(cx, cy, rx, ry, a0, a1, n=8):
    return [(cx + rx * math.cos(rad(a)), cy + ry * math.sin(rad(a))) for a in linspace(a0, a1, n)]


# strokes on a grid one high; width in the first number
STROKES = {
    "A": (0.72, [[(0, 0), (0.36, 1), (0.72, 0)], [(0.13, 0.36), (0.59, 0.36)]]),
    "C": (0.72, [_arc(0.4, 0.5, 0.4, 0.5, 48, 312, 14)]),
    "E": (0.6, [[(0.6, 0), (0, 0), (0, 1), (0.6, 1)], [(0, 0.52), (0.48, 0.52)]]),
    "H": (0.68, [[(0, 0), (0, 1)], [(0.68, 0), (0.68, 1)], [(0, 0.5), (0.68, 0.5)]]),
    "L": (0.55, [[(0, 1), (0, 0), (0.55, 0)]]),
    "M": (0.86, [[(0, 0), (0, 1), (0.43, 0.3), (0.86, 1), (0.86, 0)]]),
    "N": (0.7, [[(0, 0), (0, 1), (0.7, 0), (0.7, 1)]]),
    "O": (0.8, [_arc(0.4, 0.5, 0.4, 0.5, 100, 455, 16)]),
    "R": (0.64, [[(0, 0), (0, 1)] + _arc(0.32, 0.74, 0.3, 0.26, 90, -90, 8) + [(0.05, 0.48)], [(0.3, 0.48), (0.64, 0)]]),
    "S": (0.6, [_arc(0.3, 0.74, 0.28, 0.26, 25, 235, 9) + _arc(0.3, 0.26, 0.3, 0.26, 70, -155, 10)]),
    "T": (0.66, [[(0, 1), (0.66, 1)], [(0.33, 1), (0.33, 0)]]),
    "V": (0.7, [[(0, 1), (0.35, 0), (0.7, 1)]]),
    "Y": (0.7, [[(0, 1), (0.35, 0.5), (0.7, 1)], [(0.35, 0.5), (0.35, 0)]]),
    "5": (0.62, [[(0.56, 1), (0.08, 1), (0.03, 0.55)] + _arc(0.28, 0.32, 0.33, 0.32, 125, -140, 12)]),
    "1": (0.3, [[(0, 0.8), (0.22, 1), (0.22, 0)]]),
    "2": (0.55, [_arc(0.27, 0.72, 0.27, 0.28, 160, -35, 9) + [(0, 0), (0.55, 0)]]),
    "/": (0.6, [[(0, 0), (0.6, 1)]]),
    "G": (0.76, [_arc(0.4, 0.5, 0.4, 0.5, 48, 330, 14) + [(0.76, 0.42), (0.45, 0.42)]]),
    "F": (0.56, [[(0, 0), (0, 1), (0.56, 1)], [(0, 0.52), (0.44, 0.52)]]),
    "I": (0.1, [[(0.05, 0), (0.05, 1)]]),
}


def neon_width(t, h, track=0.22):
    return sum((STROKES[c][0] if c in STROKES else 0.45) * h for c in t) + track * h * (len(t) - 1)


def neon_text(g, t, h, mat="neon_red", x=0.0, z=0.0, y=0.06, r=0.018, track=0.22, dead=(), n=5, off="plastic_white", posts=True, sx=1.0):
    """Letters bent from glass tube, centred on x, lower edge at z. dead = indices of letters that no longer light."""
    if g.iscol:
        return
    X = x + neon_width(t, h, track) * sx / 2         # seen from the front, x runs to the left
    for i, ch in enumerate(t):
        if ch not in STROKES:
            X -= (0.45 + track) * h * sx
            continue
        w, lines = STROKES[ch]
        for ln in lines:
            pts = [(X - a * h * sx, y, z + b * h) for a, b in ln]
            g.tube(pts, r, n, off if i in dead else mat, up=(0, 1, 0))
            if posts:
                for p in (pts[0], pts[-1]):
                    g.rod(p, (p[0], 0.0, p[2]), r * 0.8, 4, "iron_dark", caps=False)
        X -= (w + track) * h * sx


_marks = None


def neon_on(g, sign, mark, W, H, z0, y=0.1, mat="neon_red", dead=(), r=0.02, fill=0.72, n=5):
    """Tubes bent along the painted letters of a sign picture W x H metres whose lower edge is at z0."""
    global _marks
    if g.iscol:
        return
    if _marks is None:
        import json
        import os
        _marks = json.load(open(os.path.join(kit.HERE, "sign_marks.json")))
    d = _marks[sign]
    pw, ph = d["size"]
    for i, (ch, cx, cy, w, h) in enumerate(d[mark]):
        hh = h / ph * H * (0.86 if fill < 1 else 1.0)
        neon_text(g, ch, hh, mat, W / 2 - cx / pw * W, z0 + H * (1 - cy / ph) - hh / 2, y, r, dead=(0,) if i in dead else (), n=n,
                  sx=(w / pw * W) * fill / (STROKES[ch][0] * hh))


def bulbs(g, pts, r=0.045, n=6, lit=0.8, seed=1, mat="lamp_warm", normal=(0, 1, 0), socket=True):
    """Row of light bulbs, some dead, some missing."""
    if g.iscol:
        return
    rng = random.Random(seed)
    N = Vector(normal)
    for p in pts:
        q = rng.random()
        if socket:
            g.cyl(r * 0.7, r * 0.8, p, 5, "iron_dark", axis=normal, caps=False)
        if q > 0.94:
            continue
        with g.at(m=Matrix.Translation(Vector(p) + N * r * 0.7) @ frame(N, kit.Z if abs(N.z) < 0.9 else kit.Y)):
            g.lathe([(r * 0.55, 0), (r, r * 0.8), (r * 0.75, r * 1.6), (0.002, r * 2.0)], n, mat if q < lit else "plastic_white")


# ---------------------------------------------------------------- cracks, ladders, letters on poles

def crack(g, pts, n=(0, 0, 1), w=0.018, lift=0.003, mat="iron_dark"):
    """Dark hairline lying on a surface; pts is the line, n the way the surface looks (one direction, or one per point)."""
    if g.iscol:
        return
    k = len(pts)
    NN = [Vector(q).normalized() for q in n] if isinstance(n[0], (tuple, list, Vector)) else [Vector(n).normalized()] * k
    P = [Vector(p) + q * lift for p, q in zip(pts, NN)]
    L, R = [], []
    for i in range(k):
        d = (P[min(i + 1, k - 1)] - P[max(i - 1, 0)]).normalized()
        s = NN[i].cross(d) * w * (0.15 + math.sin(math.pi * min(1.0, 0.12 + 0.95 * i / (k - 1)))) * 0.5
        L.append(P[i] + s)
        R.append(P[i] - s)
    with g.part(b=0.5):
        for i in range(k - 1):
            g.face([R[i], R[i + 1], L[i + 1], L[i]], mat, out=NN[i], dirt=0.4)


def crack_line(a, b, amp, n, seed, z=None):
    """Wandering line between two points in the plane z (or in 3D if z is None)."""
    rng = random.Random(seed)
    a, b = Vector(a), Vector(b)
    d = b - a
    s = Vector((-d.y, d.x, 0)).normalized() if abs(d.x) + abs(d.y) > 1e-6 else Vector((1, 0, 0))
    out, w = [], 0.0
    for i in range(n + 1):
        t = i / n
        w = w * 0.6 + rng.uniform(-1, 1) * amp
        out.append(a + d * t + s * (w if 0 < i < n else 0))
    return out


def ladder(g, p0, p1, w=0.4, n=(0, 1, 0), pitch=0.32, r=0.016, mat="metal_rust", rail=0.045, gone=(), fix=(0.0, 0.0), pole=False, every=2.4):
    """Two rails and rungs from p0 up to p1; n = direction to the climber. fix = distance to what is behind it, at the foot and at
    the top: a pair of brackets every few metres, or one on a cross bar when it hangs on a pole."""
    if g.iscol:
        return
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    s = d.cross(Vector(n)).normalized() * w / 2
    for q in (-1, 1):
        g.bar(p0 + s * q, p1 + s * q, rail, 0.012, mat, up=n)
    k = int((p1 - p0).length / pitch)
    for i in range(1, k):
        if i in gone:
            continue
        q = p0 + d * pitch * i
        g.rod(q - s, q + s, r, 5, mat, caps=False)
    m = max(2, round((p1 - p0).length / every)) if fix[0] else 0
    for i in range(m):
        t = (i + 0.35) / m
        q, b = p0.lerp(p1, t), Vector(n).normalized() * -lerp(fix[0], fix[1], t)
        if pole:
            g.bar(q - s, q + s, 0.045, 0.012, mat, up=n)
        for e in ((Vector(),) if pole else (-s, s)):
            g.bar(q + e, q + e + b, 0.012, 0.045, mat, up=d)


def chain(g, p0, p1, w=0.03, mat="metal_dark_rust"):
    """Thin hanging chain, drawn as a twisted strip pair."""
    if g.iscol:
        return
    p0, p1 = Vector(p0), Vector(p1)
    g.bar(p0, p1, w, 0.006, mat, up=(0, 1, 0), wear=0.6)
    g.bar(p0, p1, 0.006, w, mat, up=(0, 1, 0), wear=0.6)


def footing(vc, x, y, w=0.7, d=0.7, h=0.22, mat="concrete_dirty"):
    """Concrete block around a post, half in the ground."""
    vc.box(w, d, h + 0.4, (x, y, -0.4), mat, base=True, c=0.03, taper=(0.86, 0.86))


# ---------------------------------------------------------------- wood

def clapboard(g, p0, p1, z0, z1, holes=(), half=None, mat="planks_white", pitch=0.2, gone=0.03, seed=1, seg=1.8, ragged_at=(), lap=0.022, joints=True, loose=0.05,
              tear=0.45, inside=None):
    """Overlapping boards on a wall from p0 to p1 (outside on the right hand side). holes: (a0, a1, z0, z1) along the wall, half(z): half
    width of a gable around the middle, ragged_at: (hole index) whose board ends are splintered; inside = material of the back of
    those pieces, for siding that is torn off its wall."""
    if g.iscol:
        return
    rng = random.Random(seed)
    P0, P1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = P1 - P0
    L = d.length
    d.normalize()
    out = d.cross(Vector((0, 0, 1)))
    sm = kit.SEAMS.get(mat) if joints else None
    k = int(round((z1 - z0) / pitch))
    for r in range(k):
        za, zb = z0 + r * pitch, z0 + (r + 1) * pitch
        a, b = 0.0, L
        if half:
            h = half((za + zb) / 2)
            a, b = max(0, L / 2 - h), min(L, L / 2 + h)
        iv = [(a, b, 0, 0)]
        for hi, (h0, h1, y0, y1) in enumerate(holes):
            if zb > y0 + 0.02 and za < y1 - 0.02:
                new = []
                for (s, e, ja, jb) in iv:
                    if h1 <= s or h0 >= e:
                        new.append((s, e, ja, jb))
                        continue
                    j = 1 if hi in ragged_at else 0
                    if h0 > s:
                        new.append((s, h0 + (rng.uniform(-tear, tear * 0.8) if j else 0), ja, j))
                    if h1 < e:
                        new.append((h1 - (rng.uniform(-tear, tear * 0.8) if j else 0), e, j, jb))
                iv = new
        for (s, e, ja, jb) in iv:
            x = s
            while x < e - 0.02:         # boards of differing length
                w = min(e - x, rng.uniform(2.2, 4.2)) if joints else e - x
                if e - x - w < 0.5:
                    w = e - x
                if joints and rng.random() < gone and w < 3.6:
                    x += w
                    continue
                if sm:
                    q = rng.randrange(len(sm) - 1)
                    u0, u1, off = sm[q] + 0.008, sm[q + 1] - 0.008, rng.random() * 5
                else:
                    u0, u1, off = za, zb, seed * 1.37
                drop = rng.uniform(-0.09, -0.02) if rng.random() < loose else 0.0
                xs = cuts(x + 0.004, x + w - 0.004, seg)
                with g.part():
                    for m, (xa, xb) in enumerate(zip(xs, xs[1:])):
                        da = drop * (xa - x) / w
                        db = drop * (xb - x) / w
                        t = lap + 0.004
                        lo0, lo1 = P0 + d * xa + out * t, P0 + d * xb + out * t
                        hi0, hi1 = P0 + d * xa + out * 0.004, P0 + d * xb + out * 0.004
                        A, B = Vector((0, 0, za + da)), Vector((0, 0, za + db))
                        C, D = Vector((0, 0, zb + 0.015 + db)), Vector((0, 0, zb + 0.015 + da))
                        ex0 = rng.uniform(0.05, 0.3) if (ja and m == 0 and x == s) else 0
                        ex1 = rng.uniform(0.05, 0.3) if (jb and m == len(xs) - 2 and x + w >= e - 0.03) else 0
                        q4 = [lo0 + A - d * ex0, lo1 + B + d * ex1, hi1 + C, hi0 + D]
                        g.face(q4, mat, [(u0, xa + off), (u0, xb + off), (u1, xb + off), (u1, xa + off)], out=out, wear=[0.45, 0.45, 0.0, 0.0])
                        g.face([lo0 + A - d * ex0, lo1 + B + d * ex1, P0 + d * xb + B, P0 + d * xa + A], mat, [(u0, xa + off), (u0, xb + off), (u0 + 0.03, xb + off), (u0 + 0.03, xa + off)],
                               out=(0, 0, -1), dirt=0.6)
                        if inside and ((ja and m == 0) or (jb and m == len(xs) - 2)):
                            b4 = [lo0 + A - d * ex0 - out * 0.004, lo1 + B + d * ex1 - out * 0.004, hi1 + C - out * 0.004, hi0 + D - out * 0.004]
                            g.face(b4, inside, out=-out, dirt=0.7)
                            for on, i, j, o in ((ex0, 0, 3, -d), (ex1, 1, 2, d)):
                                if on:
                                    g.face([q4[i], q4[j], b4[j], b4[i]], mat, out=o, wear=1.0)
                x += w


def pew(g, L=1.5, mat="planks_dark"):
    """Church bench along x, back at y = 0."""
    if g.iscol:
        g.box(L, 0.5, 0.9, (0, 0.25, 0), base=True)
        return
    for s in (-1, 1):
        g.box(0.05, 0.5, 0.62, (s * (L / 2 - 0.03), 0.26, 0), mat, base=True, uvrand=True)
        g.box(0.05, 0.09, 0.95, (s * (L / 2 - 0.03), 0.04, 0), mat, base=True, uvrand=True)
    g.box(L - 0.1, 0.4, 0.035, (0, 0.28, 0.44), mat, grain=(1, 0, 0), uvrand=True)
    g.box(L - 0.1, 0.03, 0.38, (0, 0.05, 0.72), mat, grain=(1, 0, 0), uvrand=True)


def parking_meter(g):
    if g.iscol:
        g.box(0.16, 0.16, 1.4, (0, 0, 0), base=True)
        return
    g.lathe([(0.09, 0), (0.09, 0.02), (0.035, 0.05), (0.032, 1.05), (0.05, 1.08)], 9, "metal_dark_rust")
    g.box(0.17, 0.12, 0.2, (0, 0, 1.08), "metal_grey", base=True, c=0.03)
    g.cyl(0.088, 0.11, (0, -0.055, 1.29), 16, "metal_grey", axis=(0, 1, 0), c=0.012)
    g.cyl(0.066, 0.006, (0, 0.056, 1.305), 14, "glass_dark", axis=(0, 1, 0))
    g.box(0.05, 0.02, 0.025, (0.02, 0.065, 1.17), "chrome")


# ---------------------------------------------------------------- roadside

W_PROFILE = [(0.0, -0.155), (0.02, -0.15), (0.075, -0.115), (0.075, -0.06), (0.02, -0.025), (0.02, 0.025), (0.075, 0.06), (0.075, 0.115), (0.02, 0.15), (0.0, 0.155)]


def wbeam(g, path, flip=False, mat="metal_white_rust", z=0.0):
    """Guard rail beam along a path of its middle line; the waves point to the right of travel (left if flip)."""
    if g.iscol:
        pr = [(-0.02, -0.17), (0.08, -0.17), (0.08, 0.17), (-0.02, 0.17)]
        g.sweep([(-a, b) for a, b in pr] if flip else pr, path)
        return
    k = -1 if flip else 1
    pr = [(a * k, b) for a, b in W_PROFILE]
    g.sweep(pr, path, mat, open_prof=True, flip=flip, wear=lambda i: 0.8 if i in (0, 1, 2, 6, 7, 8) else 0.15, smooth=False)
    bk = [(a - 0.006 * k, b) for a, b in pr]
    g.sweep(bk, path, mat, open_prof=True, flip=not flip, wear=0.2, smooth=False)
    for q in ((bk[0], pr[0]), (pr[-1], bk[-1])):            # thickness of the sheet along the edges and at the ends
        g.sweep(q, path, mat, open_prof=True, flip=flip, wear=0.8, smooth=False)
    P = [Vector(p) for p in path]
    for p, t in ((P[0], P[0] - P[1]), (P[-1], P[-1] - P[-2])):
        x = (t if p is P[-1] else -t).cross(kit.Z).normalized()
        y = x.cross(t if p is P[-1] else -t).normalized()
        for i in range(len(pr) - 1):
            g.face([p + x * a + y * b for a, b in (pr[i], pr[i + 1], bk[i + 1], bk[i])], mat, out=t, wear=0.8)


def rail_post(g, x, y, z, sx, h=0.72, mat="metal_rust", lean=(0, 0), below=0.6):
    """Steel post behind a guard rail; sx = side on which the road is."""
    with g.at(x, y, z, rx=lean[0], ry=lean[1]):
        if g.iscol:
            g.box(0.12, 0.12, h + below, (-sx * 0.1, 0, -below), base=True)
            return
        g.ibeam((-sx * 0.13, 0, -below), (-sx * 0.13, 0, h), 0.11, 0.15, 0.012, 0.014, mat, up=(sx, 0, 0))
        g.box(0.1, 0.13, 0.32, (-sx * 0.01, 0, h - 0.16), "planks_dark", grain=(0, 0, 1), uvrand=True)
        g.bolt((sx * 0.06, 0, h - 0.16), (sx, 0, 0), 0.022, 0.02, "metal_dark_rust")


def drum(g, x, y, z=0.0, mat="metal_rust", tip=False, rz=0.0, h=0.88, r=0.3, n=14):
    """Oil drum."""
    with g.at(x, y, z + (r if tip else 0), rx=90 if tip else 0, rz=rz):
        if g.iscol:
            g.cyl(r, h, (0, 0, 0), 10)
            return
        g.lathe([(r - 0.012, 0.0), (r, 0.02), (r - 0.01, 0.04), (r - 0.01, h * 0.32), (r, h * 0.34), (r - 0.01, h * 0.36), (r - 0.01, h * 0.64), (r, h * 0.66), (r - 0.01, h * 0.68), (r - 0.01, h - 0.04), (r, h - 0.02),
                 (r - 0.02, h), (r - 0.03, h - 0.015), (0.004, h - 0.015)], n, mat, wear=[0.6, 0.6, 0, 0.5, 0.5, 0, 0.5, 0.5, 0, 0.6, 0.8, 0.4, 0])
        g.lathe([(0.004, 0.012), (r - 0.02, 0.012), (r - 0.012, 0.0)], n, mat)


def closed_plate(g, outline, t, step=1.0, height=None, mat="concrete", side=None, bottom=None, rows=1, rough=0.0, seed=1, edge=None, grain=None, cap=None, lines=()):
    """Plate with any outline, its top at height(x, y) (default 0) and thickness t. Same triangles for the visible mesh and for the
    collision. cap = (thickness, material) of a surface layer seen on the broken edge. rough = depth of the breaks in the sides."""
    H = height or (lambda x, y: 0.0)
    O = kit.ccw(kit.dens(kit.ccw(outline), edge or step))
    with g._auto():
        g.region(O, (), mat, step, height=H, smooth=True, grain=grain, seed=seed, lines=lines)
        g.region(O, (), bottom or mat, step * (1 if g.iscol else 1.6), height=lambda x, y: H(x, y) - t, down=True, seed=seed)
        n = len(O)
        rng = random.Random(seed)
        nor = kit.offset(O, 1.0)
        zs = [0.0]
        if not g.iscol:
            if cap:
                zs.append(-cap[0])
            a = zs[-1]
            zs += [lerp(a, -t, (k + 1) / rows) for k in range(rows)]
        else:
            zs.append(-t)
        grid = []
        for k, dz in enumerate(zs):
            line = []
            for i in range(n):
                x, y = O[i]
                r = rough(x, y) if callable(rough) else rough
                h = H(x, y)
                if r and 0 < k < len(zs) - 1 and not g.iscol:
                    q = r * rng.uniform(-0.2, 1.0)
                    x, y = x + (nor[i][0] - x) * q, y + (nor[i][1] - y) * q
                line.append((x, y, h + dz))
            grid.append(line)
        for i in range(n):
            j = (i + 1) % n
            o = (O[j][1] - O[i][1], O[i][0] - O[j][0], 0)
            for k in range(len(zs) - 1):
                m = cap[1] if cap and k == 0 else (side or mat)
                g.face([grid[k][i], grid[k + 1][i], grid[k + 1][j], grid[k][j]], m, out=o, wear=0.35 if k == 0 else 0.15)
    return O


def mound(g, cx, cy, rx, ry, h, seed=1, mat="asphalt", n=24, m=6, rough=0.2, lump=0.08, foot=0.05, dirt=1.0, deep=0.0):
    """Heap of gravel or earth. The same call builds the visible heap and a closed collision with exactly the same surface. deep =
    how far its rim goes on down below the level ground, for places that slope."""
    O = [Vector((x, y, 0)) for x, y in kit.blob(cx, cy, rx, ry, seed, n, rough)]
    C = Vector((cx, cy, 0))

    def ring(j):
        f = j / m
        out = []
        for i, o in enumerate(O):
            p = C.lerp(o, 1 - f)
            z = -foot + (h + foot) * (1 - (1 - f) ** 1.25) * (1 - 0.1 * f)
            if 0 < j:
                z += lump * h * (kit.fbm((p.x * 1.5 / max(rx, 0.6), p.y * 1.5 / max(rx, 0.6), seed), 1.6, 3, seed) - 0.5) * min(1.0, 3 * f)
            out.append(Vector((p.x, p.y, z)))
        return out
    R = [ring(j) for j in range(m)]
    if deep:
        R.insert(0, [p + (p - C).normalized() * deep * 0.9 - Vector((0, 0, deep)) for p in R[0]])
    top = sum(R[-1], Vector()) / n
    top.z = max(top.z, (max(p.z for p in R[-1]) + top.z) / 2) + 0.02 * h
    with g.part():
        for a, b in zip(R, R[1:]):
            for i in range(n):
                k = (i + 1) % n
                g.face([a[i], a[k], b[k]], mat, out=(0, 0, 1), smooth=True, dirt=dirt)
                g.face([a[i], b[k], b[i]], mat, out=(0, 0, 1), smooth=True, dirt=dirt)
        for i in range(n):
            g.face([R[-1][i], R[-1][(i + 1) % n], top], mat, out=(0, 0, 1), smooth=True, dirt=dirt)
        if g.iscol:
            B = [Vector((p.x, p.y, -0.35 - deep)) for p in R[0]]
            for i in range(n):
                k = (i + 1) % n
                g.face([R[0][i], R[0][k], B[k], B[i]], out=(R[0][i] + R[0][k]) / 2 - C + Vector((0, 0, foot)))
            g.face(B, out=(0, 0, -1))


def plate_sign(v, name, W, H, outline=None, t=0.006, bend=None, step=0.28, back="metal_grey", side=None, holes=(), wear=0.0):
    """Picture on a plate that is cut to `outline` (picture coordinates 0..1, v up), facing +Y, lower edge at z = 0, centred on x = 0."""
    if v.iscol:
        return
    O = [(u * W, w * H) for u, w in (outline or [(0, 0), (1, 0), (1, 1), (0, 1)])]
    O = kit.ccw(kit.dens(O, step))
    P, T = kit.triangulate(O, [[(a * W, b * H) for a, b in h] for h in holes], step)
    f = bend or (lambda a, b: 0.0)
    pos = lambda p, d=0.0: Vector((W / 2 - p[0], f(p[0] / W, p[1] / H) - d, p[1]))
    with v.part():
        for tr in T:
            v.face([pos(P[i]) for i in tr], "sign_" + name, [(P[i][0] / W, P[i][1] / H) for i in tr], out=(0, 1, 0), smooth=bool(bend), wear=wear)
            v.face([pos(P[i], t) for i in tr], back, out=(0, -1, 0), smooth=bool(bend))
        cen = (sum(p[0] for p in O) / len(O), sum(p[1] for p in O) / len(O))
        for a, b in zip(O, O[1:] + O[:1]):
            d = pos(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) - pos(cen)
            v.face([pos(a), pos(b), pos(b, t), pos(a, t)], side or back, out=(d.x, 0, d.z), wear=0.9)
