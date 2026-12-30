"""Helpers for guns and pickups on top of the vehicle kit (tools/blender/vehicles/kit.py).

Axes: +Y is where it shoots, +Z is up, +X its right-hand side.
A gun is two bodies: `base` (foot and fork, stays still, origin where it is bolted
on) and `barrel` (everything that turns and kicks, origin at the pivot), plus the
empty `muzzle`. The fork ends just above the pivot and the gun sits clear of it, so
the barrel can turn all the way round without running into its own mount.
"""
import math
import os
import random
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "vehicles"))
import kit as k  # noqa: E402
from kit import (Geo, R, S, T, PI, TAU, aim, area2, ball, bevel, bolt, boolean, box, cable, capscrew, catmull, ccw,  # noqa: E402,F401
                 circle, cyl, decimate, fillet, grid, helix, hexbolt, inset2, join, lathe, lerp, loft, pchip, place,
                 plate, rad, resample, rivet, rod, rrect, sag, simplify, smoothstep, spring, subd, sweep, text, thicken,
                 torus, tube, tubering, unit, weld_bead)

if os.environ.get("ASSETS_OUT"):         # trial build into another folder, see build.py
    k.OUT_GUNS, k.OUT_PICKUPS = (os.path.join(os.environ["ASSETS_OUT"], q) for q in ("guns", "pickups"))
    for q in (k.OUT_GUNS, k.OUT_PICKUPS):
        os.makedirs(q, exist_ok=True)

NO = (False, False)
FONTS = os.path.join(k.ROOT, ".cache", "dl", "fonts")


def hexlin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(q / 12.92 if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4 for q in c)


# name: (sRGB tint, metallic, roughness). The first block is what game/car/car_visual.gd puts on these names.
GAME = {
    "metal": ("6e6b66", 0.95, 0.42), "chrome": ("d6d6d8", 1.0, 0.08), "brass": ("b98e3a", 1.0, 0.28),
    "copper": ("b5653a", 1.0, 0.30), "plastic": ("202022", 0.0, 0.55), "rubber": ("131312", 0.0, 0.88),
    "glass": ("07090a", 0.6, 0.06), "wood": ("6b4a2c", 0.0, 0.70), "fabric": ("4d4436", 0.0, 0.95),
    "paper": ("ddd3b8", 0.0, 0.90), "bone": ("cbbf9f", 0.0, 0.70), "red": ("a8150e", 0.1, 0.35),
    "yellow": ("d79a12", 0.1, 0.40), "white": ("cfcabc", 0.0, 0.50), "accent": ("c9a24b", 0.5, 0.40),
    "glow": ("7dff3a", 0.0, 0.40), "trim": ("1a1a1b", 0.1, 0.50),
    # pickups only
    "skin": ("c08a6a", 0.0, 0.55), "gold": ("e0a832", 1.0, 0.24), "label_a": ("17181a", 0.0, 0.38),
    "label_b": ("9fcb2a", 0.1, 0.34),
    # the hands from the sky only
    "nail": ("cbbf9f", 0.0, 0.50), "cloth": ("c4c7c6", 0.0, 0.92),
}
GUN_MATS = {"metal", "chrome", "brass", "copper", "plastic", "rubber", "glass", "wood", "fabric", "paper", "bone", "red",
            "yellow", "white", "accent", "glow", "trim"}
PICKUP_MATS = GUN_MATS | {"skin", "gold", "copper", "label_a", "label_b"}
HAND_MATS = {"skin", "nail", "cloth"}
# The game has no material of its own for these names, and none at all is swapped in for these files (game/run/loot.gd).
OWN_MATS = {"skin", "gold", "label_a", "label_b"}
OWN_FILES = {"coin", "coin_big", "battery_aa", "battery_d", "battery_9v", "wrench_heal", "banknote", "blister_pack", "transmitter",
             "projectiles", "giant_hands"}
k.PREVIEW.update({n: (hexlin(c), m, r) for n, (c, m, r) in GAME.items()})


def font(*names):
    """First font file found; without the cache the lettering falls back to Blender's own font."""
    for n in names:
        p = os.path.join(FONTS, *n.split("/"))
        if os.path.exists(p):
            return p
    return None


ANTON = font("anton/Anton-Regular.ttf")
BEBAS = font("bebasneue/BebasNeue-Regular.ttf")
STENCIL = font("sairastencilone/SairaStencilOne-Regular.ttf", "stardosstencil/StardosStencil-Bold.ttf")
SCRIPT = font("lobster/Lobster-Regular.ttf")
SLAB = font("alfaslabone/AlfaSlabOne-Regular.ttf")
MARKER = font("caveatbrush/CaveatBrush-Regular.ttf")
OLDFACE = font("oldstandardtt/OldStandard-Bold.ttf")
CAPS = font("cinzel/Cinzel[wght].ttf")
BARLOW = font("barlowcondensed/BarlowCondensed-Bold.ttf")


# --------------------------------------------------------------------------
# extrusions and lathes in the directions guns need
# --------------------------------------------------------------------------
def ylathe(prof, n=16, mat="metal", **kw):
    """Spin an (r, y) profile about the Y axis. y must climb on the outside."""
    kw.setdefault("caps", NO)
    return lathe(prof, n, mat, **kw).rot("x", -90)


def ycyl(r, y0, y1, n=16, b=0.0, seg=1, mat="metal", r2=None, wear=1.0):
    return cyl(r, y1 - y0, n, b, seg, mat, r2, wear=wear).rot("x", -90).move(0, (y0 + y1) / 2, 0)


def ytube(ro, ri, y0, y1, n=16, b=0.0, mat="metal"):
    return tubering(ro, ri, y1 - y0, n, b, mat).rot("x", -90).move(0, (y0 + y1) / 2, 0)


XP = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])


def xplate(outline, x0, x1, b=0.0, holes=(), seg=1, mat="metal", wear=1.0):
    """Extrude a (y, z) outline along X."""
    return plate(outline, x1 - x0, b, holes, seg, mat, wear).xf(T(x0, 0, 0), XP)


def yplate(outline, y0, y1, b=0.0, holes=(), seg=1, mat="metal", wear=1.0):
    """Extrude an (x, z) outline along Y."""
    return plate(outline, y1 - y0, b, holes, seg, mat, wear).rot("x", 90).move(0, y1, 0)


def zplate(outline, z0, z1, b=0.0, holes=(), seg=1, mat="metal", wear=1.0):
    return plate(outline, z1 - z0, b, holes, seg, mat, wear).move(0, 0, z0)


def shell(outline, w, b, seg=3, mat="plastic", wear=1.0, holes=()):
    """Moulded body: a (y, z) side view, w wide, with generously rounded edges."""
    return xplate(outline, -w / 2, w / 2, b, holes, seg, mat, wear)


def rounded(pts, r, seg=3):
    return fillet(np.asarray(pts, float), r, seg, closed=True)


def outward(g, cen=None, axis=None):
    """Turn a whole piece right side out: away from its middle, or from a line through cen along axis."""
    fn, ar = g.normals()
    c = np.array([g.v[list(q)].mean(0) for q in g.f])
    d = c - (g.v.mean(0) if cen is None else np.asarray(cen, float))
    if axis is not None:
        a = unit(axis)
        d = d - (d @ a)[:, None] * a
    if float(((d * fn).sum(1) * ar).sum()) < 0:
        g = g.copy()
        g.f = [q[::-1] for q in g.f]
    return g


def sup(w, h, e=2.6, n=16, start=0.0):
    """Superellipse outline, counter-clockwise."""
    a = start + np.arange(n) * TAU / n
    c, s = np.cos(a), np.sin(a)
    return np.stack([np.sign(c) * np.abs(c) ** (2 / e) * w / 2, np.sign(s) * np.abs(s) ** (2 / e) * h / 2], 1)


def limb(st, n=16, mat="plastic", up=(1, 0, 0), ang=60.0, wear=1.0, caps=True):
    """Body through stations (centre, width along `up`, depth, exponent)."""
    c = np.array([s[0] for s in st], float)
    _, N, B, _, _ = k.frames(c, up=up)
    secs = []
    for i, (p, w, d, e) in enumerate(st):
        q = sup(w, d, e, n, PI / n)
        secs.append(np.asarray(p) + q[:, :1] * N[i] + q[:, 1:2] * B[i])
    g = loft(secs, caps=(caps, caps), mat=mat, ang=ang, wear=wear)
    if not caps:
        fn, _ = g.normals()
        m = g.v[list(g.f[0])].mean(0)
        if float(fn[0] @ (m - c[0])) < 0:
            g.f = [q[::-1] for q in g.f]
    else:
        g.a[-1] = g.a[-2] = 30.0
    return g


def round_ends(st, r=0.4, seg=2):
    """Add shrinking stations so a limb closes with a rounded end. r is a share of the depth."""
    st = list(st)

    def cap(a, b):
        p, w, d, e = a
        p = np.asarray(p, float)
        o = unit(p - np.asarray(b[0], float))
        rr = min(w, d) * r
        out = []
        for i in range(1, seg + 1):
            t = i / seg * PI / 2
            s = rr * (1 - math.cos(t))
            out.append((p + o * rr * math.sin(t), max(w - 2 * s, w * 0.05), max(d - 2 * s, d * 0.05), e))
        return out

    return cap(st[0], st[1])[::-1] + st + cap(st[-1], st[-2])


# --------------------------------------------------------------------------
# decals and lettering
# --------------------------------------------------------------------------
def decal(s, size, mat="white", fnt=None, res=1, bold=0.0, align="CENTER", squeeze=1.0, lift=0.0015):
    """Flat lettering in XY facing +Z, front faces only; it neither wears nor shades what it lies on."""
    g = text(s, size, 0.001, mat, res, bold, align, fnt).filter(lambda c, n: n[2] > 0.5)
    g.v[:, 2] = lift
    if squeeze != 1.0:
        g.v[:, 0] *= squeeze
    return g.wear(-1).ang(30)


def span(g):
    a, b = g.bounds()
    return b - a


def fit(g, w=None, h=None):
    """Scale flat artwork to a width or height and centre it."""
    a, b = g.bounds()
    q = min([v for v in ((w / (b[0] - a[0])) if w else None, (h / (b[1] - a[1])) if h else None) if v])
    c = (a + b) / 2
    z = g.v[:, 2].copy()
    g = g.copy()
    g.v = np.stack([(g.v[:, 0] - c[0]) * q, (g.v[:, 1] - c[1]) * q, z], 1)
    return g


def flat(poly, mat, lift=0.0015, wear=-1):
    """Flat patch in XY facing +Z."""
    p = ccw(poly)
    return Geo(np.c_[p, np.full(len(p), lift)], [tuple(range(len(p)))], mat, 30.0, wear)


def outlines(g):
    """Boundary loops of flat artwork, grouped by loose piece: [[loop, loop, ...], ...], each loop (n x 2)."""
    g = g.weld(1e-6)
    par = list(range(len(g.v)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    e = set()
    for q in g.f:
        for i, j in zip(q, q[1:] + q[:1]):
            e.add((i, j))
            par[find(i)] = find(j)
    nxt = {}
    for i, j in e:
        if (j, i) not in e:
            nxt.setdefault(i, []).append(j)
    out = {}
    while nxt:
        i = next(iter(nxt))
        l = [i]
        while True:
            j = nxt[l[-1]].pop()
            if not nxt[l[-1]]:
                del nxt[l[-1]]
            if j == l[0] or j not in nxt:
                break
            l.append(j)
        out.setdefault(find(i), []).append(g.v[l][:, :2])
    return list(out.values())


def lean(g, tol=0.012):
    """Re-draw flat artwork with fewer outline points; tol is the error allowed as a share of its height."""
    from mathutils.geometry import tessellate_polygon
    a, b = g.bounds()
    eps = tol * (b[1] - a[1])
    v, f = [], []
    for loops in outlines(g):
        q = []
        for l in loops:
            l = np.roll(l, -int(np.argmin(l[:, 0] + l[:, 1])), 0)       # start on a corner
            s = l[k.simplify(l, eps, closed=True)]
            if len(s) >= 3 and abs(area2(s)) > eps * eps:
                q.append(s)
        if not q:
            continue
        n = len(v)
        for t in tessellate_polygon([[(x, y, 0) for x, y in l] for l in q]):
            f.append(tuple(n + i for i in t))
        v += [(x, y, 0.0) for l in q for x, y in l]
    o = Geo(np.array(v), f, g.m[0], 30.0, -1)
    fn, _ = o.normals()
    o.f = [c[::-1] if fn[i][2] < 0 else c for i, c in enumerate(o.f)]
    return o.clean()


def words(t, mat, fnt, w=None, h=None, res=1, z=0.0012, thin=None):
    """Lettering fitted to a width or height, centred, flat in XY. thin: outline error allowed, as a share of the height."""
    g = text(t, 1.0, 0.001, mat, res, 0.0, "CENTER", fnt).filter(lambda c, n: n[2] > 0.5)
    if thin:
        g.v[:, 2] = 0
        g = lean(g, thin)
    g = fit(g, w=w, h=h).wear(-1)
    g.v[:, 2] = z
    return g


def side(s, x, y, z):
    """Matrix that puts XY artwork on a flank: s = 1 right (+X), -1 left. It reads correctly from outside."""
    return np.array([[0, 0, s, s * x], [s, 0, 0, y], [0, 1, 0, z], [0, 0, 0, 1.0]])


def back(x, y, z):
    """Matrix that puts XY artwork on a face looking to -Y."""
    return np.array([[1, 0, 0, x], [0, 0, -1, y], [0, 1, 0, z], [0, 0, 0, 1.0]])


def fore(x, y, z):
    """Matrix that puts XY artwork (or a part standing on z = 0) on a face looking to +Y, its top up."""
    return np.array([[-1, 0, 0, x], [0, 0, 1, y], [0, 1, 0, z], [0, 0, 0, 1.0]])


def project(art, on, m, lift=0.0015, step=0.02):
    """Lay flat XY artwork on a curved body: m places it in front of the body facing it, then it falls straight on."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    a, b = art.bounds()
    g = dice(art, np.arange(a[0], b[0], step)[1:], np.arange(a[1], b[1], step)[1:]) if step else art.copy()
    tree = BVHTree.FromPolygons([tuple(v) for v in on.v], [tuple(q) for q in on.f])
    g = g.xf(m)
    d = unit(-np.asarray(m, float)[:3, 2])
    v = []
    for p in g.v:
        hit, nrm, _, _ = tree.ray_cast(Vector(p), Vector(d))
        if hit is None:
            hit, nrm, _, _ = tree.find_nearest(Vector(p))
        nrm = np.array(nrm)
        v.append(np.array(hit) + nrm * lift * (1 if nrm @ d < 0 else -1))
    g.v = np.array(v)
    return g


def sign(size, kind="bolt", z=0.001):
    """Yellow warning triangle in XY. kind: bolt or bang."""
    tri = [np.array((math.cos(rad(q)), math.sin(rad(q)))) for q in (90, 210, 330)]
    g = [flat(rounded([q * size * 0.60 for q in tri], size * 0.05, 2), "trim", z), flat(rounded([q * size * 0.47 for q in tri], size * 0.03, 2), "yellow", z + 0.0006)]
    u = size / 100
    if kind == "bolt":
        g.append(flat(np.array([(3, 26), (-9, 3), (-1, 3), (-5, -15), (9, 9), (1, 9), (9, 26)]) * u, "trim", z + 0.0012))
    else:
        g.append(flat(np.array([(-5, 24), (5, 24), (3, -4), (-3, -4)]) * u, "trim", z + 0.0012))
        g.append(flat(circle(4.6 * u, 6) + (0, -12 * u), "trim", z + 0.0012))
    return join(g)


def ringwords(t, mat, fnt, r, h, w, z=0.001):
    """Lettering bent round a circle of radius r (its baseline), reading clockwise from outside."""
    g = slice_x(words(t, mat, fnt, w=w, h=h, z=z), w / 9)
    a = PI / 2 - g.v[:, 0] / (r + h / 2)
    q = r + h / 2 + g.v[:, 1]
    g.v = np.stack([q * np.cos(a), q * np.sin(a), g.v[:, 2]], 1)
    return g


def slice_x(g, step):
    """Cut a mesh into vertical strips so it can be bent."""
    import bmesh
    a, b = g.bounds()
    bm = k.to_bm(g)
    n = int(math.ceil((b[0] - a[0]) / step))
    for i in range(1, n):
        x = a[0] + (b[0] - a[0]) * i / n
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0), dist=1e-6)
    return k.from_bm(bm)


def dice(g, xs=(), ys=(), zs=()):
    """Cut extra edge loops into large flat pieces so their per-vertex dirt spreads evenly."""
    import bmesh
    bm = k.to_bm(g)
    for ax, cuts in enumerate((xs, ys, zs)):
        for c in cuts:
            co, no = [0, 0, 0], [0, 0, 0]
            co[ax], no[ax] = c, 1
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-6)
    return k.from_bm(bm)


def wrap_y(g, r, step=None, at=0.0):
    """Bend XY artwork facing +Z over a cylinder along Y of radius r; x runs round it, z is height above it."""
    if step:
        g = slice_x(g, step)
    v = g.v
    a = PI / 2 - v[:, 0] / r + rad(at)
    rr = r + v[:, 2]
    g = g.copy()
    g.v = np.stack([rr * np.cos(a), v[:, 1], rr * np.sin(a)], 1)
    return g


def wrap_z(g, r, step=None, at=0.0):
    """Bend XY artwork facing +Z over a cylinder along Z, facing +Y turned by `at` degrees; it reads right from outside, art y is up."""
    if step:
        g = slice_x(g, step)
    v = g.v
    a = PI / 2 + v[:, 0] / r + rad(at)
    rr = r + v[:, 2]
    g = g.copy()
    g.v = np.stack([rr * np.cos(a), rr * np.sin(a), v[:, 1]], 1)
    return outward(g, (0, 0, 0), (0, 0, 1))


# --------------------------------------------------------------------------
# hardware
# --------------------------------------------------------------------------
def nyloc(r=0.018, mat="metal"):
    return join(lathe([(r, 0), (r, r * 0.95), (r * 0.8, r * 1.1), (r * 0.8, r * 1.35), (r * 0.45, r * 1.45)], 6, mat, caps=(False, True), ang=35),
                lathe([(r * 0.42, r * 1.2), (r * 0.42, r * 1.75), (0, r * 1.8)], 6, "metal", caps=NO, ang=60))


def through_bolt(p0, p1, r=0.017, mat="metal", shank=None):
    """Bolt head at p0, nut at p1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = unit(p1 - p0)
    return join(place(hexbolt(r, None, mat), p0, -d), place(nyloc(r, mat), p1, d), rod(p0, p1, shank or r * 0.55, 8, mat))


def ubolt(r, wire=0.011, leg=0.06, mat="metal", n=6, seg=8):
    """U-bolt over a tube along Y: bow over the top, legs down with nuts, bridge plate below."""
    a = np.linspace(0, PI, seg + 1)
    p = [(r, 0, -leg)] + [(r * math.cos(t), 0, r * math.sin(t)) for t in a] + [(-r, 0, -leg)]
    g = [tube(p, wire, n, mat=mat, wear=0.3)]
    for x in (-r, r):
        g.append(nyloc(wire * 1.75, mat).rot("x", 180).move(x, 0, -leg * 0.72))
    return join(g)


def band(path, w, t=0.004, mat="metal", closed=True, wear=0.6, up=None):
    """Flat strap along a path in a plane; w is its width along the plane normal."""
    p = np.asarray(path, float)
    if up is None:
        c = p.mean(0)
        nn = np.zeros(3)
        for i in range(len(p)):
            nn += np.cross(p[i] - c, p[(i + 1) % len(p)] - c)
        up = unit(nn)
    N = np.tile(np.asarray(up, float), (len(p), 1))
    return sweep(p, [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)], closed=closed, normals=N, mat=mat, ang=40, wear=wear)


def hoseclamp(r, w=0.028, mat="chrome", at=90.0, n=22):
    """Worm-drive clip round a tube along Y; the screw box sits at angle `at` (0 = +X, 90 = up)."""
    ring = [(r * math.cos(t), 0, r * math.sin(t)) for t in np.linspace(0, TAU, n + 1)[:-1]]
    g = [band([(x * (1 + 0.003 / r), 0, z * (1 + 0.003 / r)) for x, _, z in ring], w, 0.005, mat)]
    b = [bevel(box(0.050, w * 1.05, 0.020, mat=mat), 0.004, 1).move(0, 0, 0.012),
         place(lathe([(0.0125, 0), (0.0125, 0.016), (0.010, 0.019), (0, 0.019)], 6, mat, caps=(True, False), ang=35), (0.026, 0, 0.012), (1, 0, 0), (0, 0, 1)),
         rod((-0.036, 0, 0.012), (-0.024, 0, 0.012), 0.008, 6, mat)]
    g.append(join(b).xf(R("y", -(at - 90)), T(0, 0, r + 0.002)))
    return join(g)


def ziptie(path, w=0.016, t=0.0045, mat="trim", tail=0.05, head=0, closed=True, up=None):
    """Cable tie along a closed path, with its lock and a cut tail at vertex `head`."""
    p = np.asarray(path, float)
    g = [band(p, w, t, mat, closed, 0.1, up)]
    n = len(p)
    a, b, c = p[head - 1], p[head], p[(head + 1) % n]
    cen = p.mean(0)
    tan = unit(c - a)
    out = unit(b - cen)
    out = unit(out - tan * float(out @ tan))
    side = np.cross(tan, out)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = tan, side, out, b
    if np.linalg.det(m[:3, :3]) < 0:
        m[:3, 1] *= -1
    g.append(box(w * 1.25, w * 1.35, w * 0.85, w * 0.2, 1, mat).move(0, 0, w * 0.32).xf(m))
    if tail:
        q = [(0, 0, w * 0.3), (0.002, 0, tail * 0.45), (tail * 0.16, 0, tail)]
        g.append(sweep(q, [(-t / 2, -w * 0.42), (t / 2, -w * 0.42), (t / 2, w * 0.42), (-t / 2, w * 0.42)],
                       normals=np.tile((0, 1.0, 0), (3, 1)), mat=mat, ang=30, wear=0.1).xf(m))
    return join(g)


def ring_y(r, y=0.0, n=16, x=0.0, z=0.0, squash=1.0, start=0.0):
    a = np.arange(n) * TAU / n + start
    return np.stack([x + r * np.cos(a), np.full(n, y), z + r * squash * np.sin(a)], 1)


def tape(secs, t=0.004, mat="fabric", turns=None, seed=1, flap=True, skew=0.012):
    """Wound tape. secs: closed outlines (n x 3) of what it is wound on, one per edge of a turn, in order.

    Each turn overlaps the next with a small step, and the last one ends in a lifted corner.
    """
    rnd = random.Random(seed)
    s = [np.asarray(q, float) for q in secs]
    k_ = len(s[0])
    rows = []
    axis = unit(s[-1].mean(0) - s[0].mean(0))
    for i in range(len(s) - 1):
        a, b = s[i], s[i + 1]
        ca, cb = a.mean(0), b.mean(0)
        ta, tb = t * rnd.uniform(1.2, 1.9), t * rnd.uniform(0.7, 1.1)
        w = np.array([math.sin(TAU * j / k_ + i * 1.7) for j in range(k_)])[:, None] * axis * skew
        w = w * (0.35 if i == 0 else 1)
        rows.append(a + unit(a - ca) * ta + w)
        w2 = np.array([math.sin(TAU * j / k_ + (i + 1) * 1.7) for j in range(k_)])[:, None] * axis * skew
        w2 = w2 * (0.35 if i == len(s) - 2 else 1)
        rows.append(b + unit(b - cb) * tb + w2)
    rows = [s[0] - axis * 0.0] + rows + [s[-1]]
    g = loft(rows, caps=NO, mat=mat, ang=24, wear=0.5)
    fn, ar = g.normals()
    c = np.array([g.v[list(q)].mean(0) for q in g.f])
    if float((((c - g.v.mean(0)) * fn).sum(1) * ar).sum()) < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def duct(p0, p1, w, nrm, t=0.003, mat="fabric", seed=0, bow=0.0, n=4):
    """Flat strip of tape between two points with torn ends."""
    rnd = random.Random(seed)
    p0, p1, nrm = np.asarray(p0, float), np.asarray(p1, float), unit(nrm)
    d = p1 - p0
    ln = np.linalg.norm(d)
    d = d / ln
    s = np.cross(nrm, d)
    top = []
    for e, x in ((0, 0.0), (1, ln)):
        row = []
        for i in range(5):
            j = rnd.uniform(-1, 1) * w * 0.10 * (1 if e else -1)
            row.append((x + j, (i / 4 - 0.5) * w))
        top.append(row)
    out = top[0][::-1] + top[1]
    g = plate(out, t, 0, mat=mat, wear=0.5)
    if bow:
        g.v[:, 2] += bow * (1 - (2 * g.v[:, 0] / ln - 1) ** 2)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = d, s, nrm, p0
    return g.xf(m)


def knob(r=0.03, h=0.03, n=20, mat="plastic", depth=0.12, dome=0.15):
    """Knurled knob standing on z = 0."""
    v, f = [], []
    rings = [(0.0, 0.92, 0), (h * 0.06, 1.0, 1), (h * 0.8, 1.0, 1), (h, 0.86, 0)]
    for z, q, tooth in rings:
        for i in range(n):
            rr = r * q * ((1 - depth) if tooth and i % 2 else 1.0)
            v.append((rr * math.cos(TAU * i / n), rr * math.sin(TAU * i / n), z))
    for j in range(len(rings) - 1):
        for i in range(n):
            i2 = (i + 1) % n
            f.append((j * n + i, j * n + i2, (j + 1) * n + i2, (j + 1) * n + i))
    v.append((0, 0, h * (1 + dome)))
    for i in range(n):
        f.append((3 * n + i, 3 * n + (i + 1) % n, len(v) - 1))
    return Geo(v, f, mat, 25.0, 0.5)


def wingnut(r=0.02, mat="metal"):
    w = xplate(rounded([(r * 0.5, 0.0), (r * 1.2, r * 0.5), (r * 2.3, r * 1.9), (r * 1.7, r * 2.2), (r * 0.7, r * 1.3)], r * 0.15, 1), -r * 0.17, r * 0.17, r * 0.05, mat=mat)
    return join(lathe([(r * 0.95, 0), (r * 0.7, r * 1.2), (r * 0.4, r * 1.2)], 10, mat, caps=(False, True), ang=40), w, w.rot("z", 180))


def insulator(h=0.10, r=0.030, n=12, sheds=3, mat="white", cap="brass"):
    """Ribbed high-voltage insulator standing on z = 0 with a terminal nut on top."""
    p = [(r * 0.95, 0), (r * 0.95, h * 0.08)]
    for i in range(sheds):
        z = h * (0.14 + 0.72 * i / sheds)
        d = h * 0.72 / sheds
        q = 1 - 0.14 * i
        p += [(r * 0.55 * q, z), (r * q, z + d * 0.35), (r * q, z + d * 0.55), (r * 0.55 * q, z + d * 0.82)]
    p += [(r * 0.42, h * 0.90), (r * 0.42, h * 0.92)]
    return join(lathe(p, n, mat, caps=(False, True), ang=50, wear=0.3), lathe([(r * 0.62, h * 0.92), (r * 0.62, h * 1.06), (r * 0.5, h * 1.10)], 6, cap, caps=(False, True), ang=30),
                lathe([(r * 0.26, h * 1.1), (r * 0.26, h * 1.26), (0, h * 1.28)], 7, cap, caps=NO, ang=50))


def dial(r=0.05, t=0.030, needle=35.0, rim="chrome", face="white", n=18):
    """Round panel meter lying on z = 0, face up; needle angle from 12 o'clock."""
    g = [lathe([(r, 0), (r, t * 0.8), (r * 0.95, t), (r * 0.86, t), (r * 0.84, t * 0.75)], n, rim, caps=NO, ang=35),
         lathe([(r * 0.86, t * 0.75), (0, t * 0.75)], n, face, caps=NO, wear=0)]
    z = t * 0.75 + 0.0008
    for i in range(7):
        a = rad(-60 + 20 * i)
        c, s = math.sin(a), math.cos(a)
        q = [(-0.018 * r, 0.62 * r), (0.018 * r, 0.62 * r), (0.018 * r, 0.76 * r), (-0.018 * r, 0.76 * r)]
        g.append(flat([(x * s + y * c, -x * c + y * s) for x, y in q], "red" if i > 4 else "trim", z))
    c, s = math.sin(rad(needle)), math.cos(rad(needle))
    g.append(flat([(x * s + y * c, -x * c + y * s) for x, y in ((-0.03 * r, -0.15 * r), (0.03 * r, -0.15 * r), (0.006 * r, 0.70 * r), (-0.006 * r, 0.70 * r))], "red", z + 0.0014))
    g.append(lathe([(r * 0.10, z), (r * 0.10, z + 0.003), (0, z + 0.004)], 8, "trim", caps=NO, ang=40))
    return join(g)


def capacitor(r=0.05, h=0.15, mat="accent", n=16, stripe="white", bands=True):
    """Electrolytic can standing on z = 0, two screw terminals on top."""
    g = [lathe([(r * 0.92, 0), (r, h * 0.03), (r, h * 0.90)], n, mat, caps=(True, False), ang=40, wear=0.5),
         lathe([(r, h * 0.90), (r * 0.94, h * 0.925), (r * 0.94, h * 0.945), (r, h * 0.965), (r * 0.97, h), (r * 0.88, h), (r * 0.86, h * 0.985)], n, "metal", caps=NO, ang=35),
         lathe([(r * 0.87, h * 0.985), (0, h * 0.985)], n, "trim", caps=NO, wear=0)]
    for s in (-1, 1):
        g.append(lathe([(r * 0.24, h * 0.985), (r * 0.24, h * 1.03), (r * 0.13, h * 1.03), (r * 0.13, h * 1.07), (0, h * 1.075)], 8, "brass", caps=NO, ang=40).move(s * r * 0.45, 0, 0))
    if bands:
        a = [rad(q) for q in (-14, 0, 14)]
        v = [((r + 0.0008) * math.cos(q), (r + 0.0008) * math.sin(q), z) for z in (h * 0.06, h * 0.88) for q in a]
        g.append(Geo(v, [(0, 1, 4, 3), (1, 2, 5, 4)], stripe, 60, 0.3))
    return join(g)


def servo(mat="plastic", horn=30.0, lite=False):
    """RC servo lying on its flanges: case centred on x, output shaft up at +Y end; horn turned by `horn` degrees.

    lite is for small ones that drive something directly: no horn, no screws, about 130 triangles.
    """
    if lite:
        return join(bevel(box(0.080, 0.165, 0.105, mat=mat), 0.006, 1), box(0.0815, 0.1665, 0.014, mat="accent").move(0, 0, 0.036), box(0.078, 0.225, 0.010, mat=mat).move(0, 0, 0.022),
                    lathe([(0.030, 0.052), (0.030, 0.062), (0.016, 0.066), (0.016, 0.078), (0, 0.078)], 8, mat, caps=NO).move(0, 0.045, 0))
    g = [bevel(box(0.080, 0.165, 0.105, mat=mat), 0.006, 1).move(0, 0, 0.0),
         bevel(box(0.080, 0.165, 0.016, mat="accent"), 0.003, 1).move(0, 0, 0.030),
         box(0.078, 0.225, 0.010, 0.002, 1, mat).move(0, 0, 0.022),
         lathe([(0.030, 0.052), (0.030, 0.062), (0.016, 0.066), (0.016, 0.078), (0, 0.078)], 12, mat, caps=NO).move(0, 0.045, 0)]
    arm = zplate(rounded([(-0.017, -0.018), (0.017, -0.018), (0.010, 0.095), (-0.010, 0.095)], 0.009, 2), 0.072, 0.082, 0.002, mat="white")
    g.append(join(arm, lathe([(0.009, 0.082), (0.009, 0.088), (0, 0.089)], 8, "chrome", caps=NO)).xf(T(0, 0.045, 0), R("z", horn)))
    for y in (-0.100, 0.100):
        for x in (-0.024, 0.024):
            g.append(rivet(0.008, "chrome", 6).move(x, y, 0.027))
    return join(g)


def lead(pts, r=0.010, mat="rubber", n=6, per=4):
    return cable(pts, r, n, per, mat)


def crimp(p, d, r=0.014, ln=0.05, mat="copper", n=7):
    """Cable lug: a crimped barrel with a flat eye."""
    eye = zplate(circle(r * 1.35, 10), -r * 0.18, r * 0.18, 0, [circle(r * 0.6, 8)], mat=mat)
    g = join(lathe([(r, 0), (r * 1.05, ln * 0.55), (r * 0.5, ln * 0.72)], n, mat, caps=(True, True), ang=50).scale(1, 0.92, 1),
             eye.xf(R("x", 90), T(0, 0, 0)).move(0, 0, ln + r * 0.55))
    return place(g, p, d)


def patina(g, amp=0.002, scale=9.0, seed=0):
    """Tiny low-frequency unevenness so flat hand-made things do not look machined."""
    rnd = np.random.RandomState(seed)
    ph = rnd.uniform(0, TAU, (4, 3))
    fr = rnd.uniform(0.6, 1.5, (4, 3)) * scale
    v = g.v
    o = sum(np.sin(v @ fr[i][:, None] + ph[i]) for i in range(4)) / 4
    g = g.copy()
    g.v = v + o * amp
    return g


# --------------------------------------------------------------------------
# mounts
# --------------------------------------------------------------------------
def foot(r=0.115, t=0.016, n=20, bolts=4, br=0.0145, start=45.0, mat="metal"):
    """Round steel flange with bolts, resting on z = 0."""
    g = [zplate(circle(r, n, PI / n), 0, t, 0.004, mat=mat)]
    for i in range(bolts):
        a = rad(start + 360 / bolts * i)
        g.append(hexbolt(br, None, mat).move(r * 0.74 * math.cos(a), r * 0.74 * math.sin(a), t))
    return join(g)


def square_foot(w=0.21, d=0.21, t=0.016, c=0.03, br=0.0145, mat="metal"):
    g = [zplate(rounded([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], c, 2), 0, t, 0.004, mat=mat)]
    for x in (-1, 1):
        for y in (-1, 1):
            g.append(hexbolt(br, None, mat).move(x * (w / 2 - c), y * (d / 2 - c), t))
    return join(g)


def post(z0, z1, r=0.034, mat="metal", collar=True, n=14, gussets=0):
    """Upright tube with a weld at the foot and a turned collar near the top."""
    g = [lathe([(r, z0), (r, z1)], n, mat, caps=NO, wear=0.3)]
    w = [(r * math.cos(a) * 1.05, r * math.sin(a) * 1.05, z0 + 0.004) for a in np.linspace(0, TAU, 13)[:-1]]
    g.append(weld_bead(np.array(w + w[:1]), 0.008, 3, mat, 3, 2.4))
    if collar:
        h = 0.030
        g.append(lathe([(r, z1 - h * 1.5), (r * 1.42, z1 - h * 1.4), (r * 1.5, z1 - h * 1.2), (r * 1.5, z1 - h * 0.2), (r * 1.42, z1), (r * 0.5, z1)],
                       n + 2, mat, caps=NO, ang=40))
    for i in range(gussets):
        q = xplate([(r * 0.9, z0), (r * 2.4, z0), (r * 0.9, z0 + r * 2.0)], -0.006, 0.006, 0.0015, mat=mat)
        g.append(q.rot("z", 360 / gussets * i))
    return join(g)


def fork(z0, zp, inner=0.076, w=0.062, t=0.013, r=0.034, mat="metal", bolt_r=0.018, seg=4):
    """Bent-strap clevis: floor on z0, eyes round the pivot at zp, with its cross bolt."""
    x = inner / 2 + t / 2
    p = fillet([(-x, 0, zp), (-x, 0, z0 + t / 2), (x, 0, z0 + t / 2), (x, 0, zp)], 0.022, 3)
    g = [sweep(p, [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)], normals=np.tile((0, 1.0, 0), (len(p), 1)), mat=mat, ang=40, wear=1)]
    # rounded eyes
    a = np.linspace(0, PI, 7)
    eye = [(w / 2 * math.cos(q), w / 2 * math.sin(q)) for q in a]
    for s in (-1, 1):
        g.append(xplate(eye, s * x - t / 2, s * x + t / 2, 0.002, mat=mat).move(0, 0, zp - 0.0005))
    g.append(through_bolt((x + t / 2, 0, zp), (-x - t / 2, 0, zp), bolt_r, mat))
    return join(g)


def pintle(zp=0.24, r=0.115, inner=0.076, w=0.062, bolts=4, post_r=0.034, start=45.0, gussets=0, mat="metal"):
    """The usual mount: flange, post, collar and fork, pivot at height zp."""
    zf = zp - 0.085
    return join(foot(r, bolts=bolts, start=start, mat=mat), post(0.014, zf, post_r, mat, gussets=gussets), fork(zf, zp, inner, w, mat=mat))


def tongue(z_top, inner=0.076, w=0.058, mat="metal", r=None):
    """The part of the gun that sits in the fork: a lug from the pivot (origin) up to z_top."""
    r = w / 2 if r is None else r
    a = np.linspace(PI, TAU, 7)
    p = [(r * math.cos(q), r * math.sin(q)) for q in a] + [(w * 0.62, z_top), (-w * 0.62, z_top)]
    return xplate(p, -inner / 2 + 0.004, inner / 2 - 0.004, 0.004, mat=mat)


# --------------------------------------------------------------------------
# output
# --------------------------------------------------------------------------
def _names(geo, allowed, who):
    bad = {m for m in geo.m} - allowed
    if bad:
        raise SystemExit("Error: %s uses materials %s" % (who, sorted(bad)))


def write_gun(name, base, barrel, pivot, muzzle, rays=48, reach=0.32, folder=None):
    """Export base > barrel > muzzle. pivot and muzzle are given in the coordinates everything was modelled in."""
    _names(join(base, barrel), GUN_MATS, name)
    pivot, muzzle = np.asarray(pivot, float), np.asarray(muzzle, float)
    b = k.finish("base", base, rays, reach, blockers=barrel, ao_gain=0.85)
    q = k.finish("barrel", barrel, rays, reach, origin=pivot, blockers=base.move(*(-pivot)), ao_gain=0.78)
    q.parent = b
    q.location = pivot
    m = k.empty("muzzle", muzzle - pivot, q)
    path = os.path.join(folder or k.OUT_GUNS, name + ".glb")
    k.export(path, [b, q, m])
    a = join(base, barrel)
    lo, hi = a.bounds()
    print("GUN %-20s tris %5d (base %d, barrel %d)  size %.2f x %.2f x %.2f  y %.2f..%.2f  pivot z %.2f  muzzle %s" % (
        name, k.tri_count(b) + k.tri_count(q), k.tri_count(b), k.tri_count(q), *(hi - lo), lo[1], hi[1], pivot[2], np.round(muzzle, 3)))


def own_colours(ob, every=False, dust=(0.30, 0.22, 0.15)):
    """Turn the vertex colour into a plain tint wherever the game keeps the colours of the file.

    Godot multiplies those by the vertex colour (every surface but the first one of a mesh), so there it must not
    carry what car_part.gdshader wants: openness, wear and a random number would dye the part red and blue.
    """
    me = ob.data
    hit = np.array([every or m.name.split(".")[0] in OWN_MATS for m in me.materials])
    if not hit.any():
        return
    nv, nl = len(me.vertices), len(me.loops)
    src = me.color_attributes["Color"]
    c = np.empty(nv * 4)
    src.data.foreach_get("color", c)
    c = c.reshape(-1, 4)
    o, w = c[:, :1], c[:, 1:2]
    t = np.c_[(np.asarray(dust) + (1 - np.asarray(dust)) * o) * (0.88 + 0.12 * w), np.ones(nv)]
    if hit.all():
        src.data.foreach_set("color", t.reshape(-1))
        return
    lv, tot, mi = np.empty(nl, int), np.empty(len(me.polygons), int), np.empty(len(me.polygons), int)
    me.loops.foreach_get("vertex_index", lv)
    me.polygons.foreach_get("loop_total", tot)
    me.polygons.foreach_get("material_index", mi)
    q = np.where(np.repeat(hit[mi], tot)[:, None], t[lv], c[lv])
    me.color_attributes.remove(src)
    dst = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    dst.data.foreach_set("color", q.reshape(-1))
    me.color_attributes.active_color = dst
    me.color_attributes.render_color_index = 0


def write_nodes(name, nodes, folder=None, empties=(), rays=48, reach=0.3, uv=None, grime=None, ao_gain=1.0, size=1.0):
    """Export loose nodes. nodes: {name: (geo, origin, parent)}; geo is in shared coordinates. grime(v, n) -> 0..1 adds dirt.

    size shrinks everything on the way out, for small things modelled big.
    """
    obs, total = {}, 0
    for n, (g, org, par) in nodes.items():
        _names(g, PICKUP_MATS | HAND_MATS, name)
        others = [q.move(*(-np.asarray(org, float))) for m, (q, o, p) in nodes.items() if m != n and (p == n or par == m)]
        ob = k.finish(n, g, rays, reach, origin=org, blockers=join(others) if others else None, grime=grime, ao_gain=ao_gain)
        own_colours(ob, name in OWN_FILES)
        if uv and n in uv:
            uv[n](ob)
        if size != 1.0:
            from mathutils import Matrix
            ob.data.transform(Matrix.Scale(size, 4))
        obs[n] = (ob, np.asarray(org, float) * size, par)
        c = k.tri_count(ob)
        total += c
        lo, hi = (q * size for q in g.bounds())
        print("PICKUP %s/%-14s tris %5d  size %.3f x %.3f x %.3f" % (name, n, c, *(hi - lo)))
    for n, (ob, org, par) in obs.items():
        if par:
            ob.parent = obs[par][0]
            ob.location = org - obs[par][1]
        else:
            ob.location = org
    out = [o for o, _, _ in obs.values()]
    for n, at, par in empties:
        p = obs[par] if par else None
        out.append(k.empty(n, np.asarray(at, float) * size - (p[1] if p else 0), p[0] if p else None))
    k.export(os.path.join(folder or k.OUT_PICKUPS, name + ".glb"), out)
    print("PICKUP %s total %d" % (name, total))
    return obs


def cylinder_uv(mats, z0, z1):
    """Give the named materials a wrap-round uv: u round the axis (Z), v from z0 to z1."""
    def fn(ob):
        me = ob.data
        idx = {i for i, m in enumerate(me.materials) if m.name.split(".")[0] in mats}
        ul = me.uv_layers.active.data
        for p in me.polygons:
            if p.material_index not in idx:
                continue
            c = p.center
            ac = math.atan2(c.y, c.x)
            for li in p.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                a = math.atan2(v.y, v.x)
                while a - ac > PI:
                    a -= TAU
                while a - ac < -PI:
                    a += TAU
                ul[li].uv = (a / TAU + 0.5, (v.z - z0) / (z1 - z0))

    return fn


def ids(default):
    """Model names after `--`, or all of them."""
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    a = [q for q in a if not q.startswith("-")]
    return a or default


def reset():
    k.reset()
