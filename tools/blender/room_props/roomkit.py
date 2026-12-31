"""Kit for the small things in the Room.

A prop is made of parts (Geo from the vehicle kit, or scanned meshes). Every part carries Blender materials written with the
small shader language below. bake() lays all parts of a set out on one atlas, bakes colour, occlusion/roughness/metal, normals and
glow into it with Cycles, and writes one .glb per prop. The .glb files point at the atlas pictures next to them, so a hundred props
share a handful of textures.

Metres, Z up, front +Y. Standing things have their origin on the surface under their middle, hanging things on the wall (y = 0).
"""
import copy
import json
import math
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..")).replace("\\", "/")
sys.path.insert(0, os.path.join(ROOT, "tools", "blender", "guns"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender", "vehicles"))
sys.dont_write_bytecode = True

import bpy                                          # noqa: E402
import numpy as np                                  # noqa: E402
from mathutils import Matrix, Vector                # noqa: E402

import kit as k                                     # noqa: E402
from kit import (PI, TAU, Geo, R, S, T, aim, bevel, box, circle, fillet, grid, join, plate,        # noqa: E402,F401
                 rrect, smoothstep, text, unit, catmull, sag, decimate, thicken, inset2)

OUT = os.environ.get("ROOM_OUT") or ROOT + "/game/assets/room/props"
WORK = ROOT + "/.cache/room"
ART = WORK + "/art"                                 # what the painters leave for the baker
PH = [ROOT + "/.cache/dl/ph_room_2k", ROOT + "/.cache/dl/ph_room", ROOT + "/.cache/dl/ph_items"]
THREADS = 4


def lin(h):
    """'#b8f12b' or (r, g, b) in sRGB to linear."""
    if isinstance(h, str):
        h = h.lstrip("#")
        h = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in h[:3])


# ---------------------------------------------------------------- shader language

class Sh:
    """Builds a material from sums and mixes. Every method returns a socket (or a number) to go on with."""

    def __init__(self, name):
        old = bpy.data.materials.get(name)
        if old:
            bpy.data.materials.remove(old)
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self._geo = self._uv = None

    def n(self, kind, **kw):
        q = self.t.nodes.new(kind)
        for a, b in kw.items():
            setattr(q, a, b)
        return q

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif v is not None:
            if hasattr(sock.default_value, "__len__"):
                v = v if hasattr(v, "__len__") else (v,) * len(sock.default_value)
                v = tuple(v) + (1.0,) * (len(sock.default_value) - len(v))
            sock.default_value = v

    # numbers
    def math(self, op, a, b=0.0, c=None, clamp=False):
        q = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(q.inputs[0], a)
        self.put(q.inputs[1], b)
        if c is not None:
            self.put(q.inputs[2], c)
        return q.outputs[0]

    def add(self, *a):
        o = a[0]
        for b in a[1:]:
            o = self.math("ADD", o, b)
        return o

    def mul(self, *a):
        o = a[0]
        for b in a[1:]:
            o = self.math("MULTIPLY", o, b)
        return o

    def sub(self, a, b):
        return self.math("SUBTRACT", a, b)

    def inv(self, a):
        return self.math("SUBTRACT", 1.0, a, clamp=True)

    def max(self, a, b):
        return self.math("MAXIMUM", a, b)

    def sat(self, a):
        return self.math("ADD", a, 0.0, clamp=True)

    def ss(self, a, b, x):
        """Smooth step from 0 at a to 1 at b."""
        q = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        flip = a > b
        for i, v in enumerate((x, b if flip else a, a if flip else b, 1.0 if flip else 0.0, 0.0 if flip else 1.0)):
            self.put(q.inputs[i], v)
        return q.outputs[0]

    # colours
    def mix(self, a, b, f, blend="MIX"):
        q = self.n("ShaderNodeMix", data_type="RGBA", blend_type=blend, clamp_factor=True)
        s = {i.identifier: i for i in q.inputs}
        self.put(s["Factor_Float"], f)
        self.put(s["A_Color"], a)
        self.put(s["B_Color"], b)
        return next(o for o in q.outputs if o.identifier == "Result_Color")

    def mixf(self, a, b, f):
        return self.add(self.mul(a, self.inv(f)), self.mul(b, f))

    def shade(self, c, f):
        """Colour times a number."""
        return self.mix((0, 0, 0), c, 1.0) if f is None else self.mix(c, self._grey(f), 1.0, "MULTIPLY")

    def _grey(self, f):
        q = self.n("ShaderNodeCombineColor")
        for i in range(3):
            self.put(q.inputs[i], f)
        return q.outputs[0]

    def rgb(self, r, g, b):
        q = self.n("ShaderNodeCombineColor")
        for i, v in enumerate((r, g, b)):
            self.put(q.inputs[i], v)
        return q.outputs[0]

    def chan(self, c, i):
        q = self.n("ShaderNodeSeparateColor")
        self.put(q.inputs[0], c)
        return q.outputs[i]

    # places
    @property
    def geo(self):
        self._geo = self._geo or self.n("ShaderNodeNewGeometry")
        return self._geo

    def pos(self, scale=(1, 1, 1), at=(0, 0, 0)):
        if tuple(scale) == (1, 1, 1) and tuple(at) == (0, 0, 0):
            return self.geo.outputs["Position"]
        q = self.n("ShaderNodeMapping")
        self.put(q.inputs["Vector"], self.geo.outputs["Position"])
        q.inputs["Scale"].default_value = scale
        q.inputs["Location"].default_value = at
        return q.outputs[0]

    def xyz(self, i, normal=False):
        q = self.n("ShaderNodeSeparateXYZ")
        self.put(q.inputs[0], self.geo.outputs["Normal" if normal else "Position"])
        return q.outputs[i]

    def local(self, i):
        """Coordinate i in the part's own metres; pos() and xyz() are in the world, where the baker spreads the props out."""
        q = self.n("ShaderNodeSeparateXYZ")
        self.put(q.inputs[0], self.n("ShaderNodeTexCoord").outputs["Object"])
        return q.outputs[i]

    def uv(self, name="label"):
        return self.n("ShaderNodeUVMap", uv_map=name).outputs[0]

    # patterns
    def noise(self, scale, detail=3.0, rough=0.55, vec=None, dist=0.0, seed=0.0):
        q = self.n("ShaderNodeTexNoise", noise_dimensions="4D")
        self.put(q.inputs["Vector"], vec or self.pos())
        self.put(q.inputs["W"], seed)
        self.put(q.inputs["Scale"], scale)
        self.put(q.inputs["Detail"], detail)
        self.put(q.inputs["Roughness"], rough)
        self.put(q.inputs["Distortion"], dist)
        return q.outputs[0]

    def vor(self, scale, feature="F1", vec=None, rnd=1.0):
        q = self.n("ShaderNodeTexVoronoi", feature=feature)
        self.put(q.inputs["Vector"], vec or self.pos())
        self.put(q.inputs["Scale"], scale)
        self.put(q.inputs["Randomness"], rnd)
        return q

    def wave(self, scale, vec=None, dist=0.0, axis="X", kind="BANDS", detail=2.0):
        q = self.n("ShaderNodeTexWave", wave_type=kind, bands_direction=axis)
        self.put(q.inputs["Vector"], vec or self.pos())
        self.put(q.inputs["Scale"], scale)
        self.put(q.inputs["Distortion"], dist)
        self.put(q.inputs["Detail"], detail)
        return q.outputs[1]

    def rand(self):
        return self.geo.outputs["Random Per Island"]

    # what the shape itself knows
    def ao(self, dist=0.03, samples=12, local=False):
        q = self.n("ShaderNodeAmbientOcclusion", samples=samples, only_local=local)
        self.put(q.inputs["Distance"], dist)
        return q.outputs[1]

    def edge(self, r=0.0012, samples=8):
        """1 on edges, 0 on the flat."""
        q = self.n("ShaderNodeBevel", samples=samples)
        self.put(q.inputs["Radius"], r)
        d = self.n("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        self.put(d.inputs[0], q.outputs[0])
        self.put(d.inputs[1], self.geo.outputs["Normal"])
        return self.ss(0.995, 0.86, d.outputs["Value"])

    def up(self):
        return self.sat(self.xyz(2, True))

    # pictures
    def img(self, path, uv="label", data=False, extend="CLIP", interp="Cubic"):
        """Colour and alpha of a picture laid on by one of the uv maps."""
        path = path if os.path.isabs(path) else ART + "/" + path
        im = bpy.data.images.load(path, check_existing=True)
        if data:
            im.colorspace_settings.name = "Non-Color"
        q = self.n("ShaderNodeTexImage", extension=extend, interpolation=interp)
        q.image = im
        self.put(q.inputs[0], self.uv(uv))
        return q.outputs[0], q.outputs[1]

    # the end
    def out(self, col, rough=0.5, metal=0.0, height=None, bump=0.4, emit=None, round_=0.0, depth=0.001):
        p = self.n("ShaderNodeBsdfPrincipled")
        self.put(p.inputs["Base Color"], col)
        self.put(p.inputs["Roughness"], rough)
        self.put(p.inputs["Metallic"], metal)
        nrm = None
        if round_:
            b = self.n("ShaderNodeBevel", samples=8)
            self.put(b.inputs["Radius"], round_)
            nrm = b.outputs[0]
        if height is not None:
            q = self.n("ShaderNodeBump")
            self.put(q.inputs["Strength"], bump)
            self.put(q.inputs["Distance"], depth)
            self.put(q.inputs["Height"], height)
            if nrm is not None:
                self.put(q.inputs["Normal"], nrm)
            nrm = q.outputs[0]
        if nrm is not None:
            self.put(p.inputs["Normal"], nrm)
        if emit is not None:
            self.put(p.inputs["Emission Color"], emit)
            p.inputs["Emission Strength"].default_value = 1.0
            self.m["emits"] = True
        o = self.n("ShaderNodeOutputMaterial")
        self.t.links.new(p.outputs[0], o.inputs[0])
        return self.m


GLASS = {}          # name: dict(col=, alpha=, rough=, metal=, double=): kept apart from the atlas, drawn as see-through


def glass(name, col, alpha=0.2, rough=0.05, metal=0.0, double=True):
    GLASS[name] = dict(col=lin(col), alpha=alpha, rough=rough, metal=metal, double=double)
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    return m


def lit(name, col, glow=0.0, rough=0.3):
    """A surface with a material of its own, also outside the atlas: lamps and lights under the names the room has for them
    (glow_green, glow_amber, glow_red become room_glow_...; lamp_warm, screen keep their name)."""
    GLASS[name] = dict(col=lin(col), alpha=1.0, rough=rough, metal=0.0, double=False, glow=glow)
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def room_name(n):
    return n if n.startswith(("lamp_", "neon_", "screen")) else "room_" + n


# ---------------------------------------------------------------- round shapes that know how they unroll

# The vehicle kit keeps a number for edge wear per face; here that slot carries the uv corners of faces that were unrolled when
# they were made (metres or millimetres, the packer evens it out). Faces without are left to Blender's smart projection.
_isle = [0]


def _new_island():
    _isle[0] += 1
    return np.array([(_isle[0] % 97) * 10.0, (_isle[0] // 97) * 10.0]) * 1000


def unroll(g, rings, k_):
    """uv for faces between neighbouring rings of k_ points each (vertex number = ring * k_ + column); other faces lie flat."""
    P = np.asarray(rings, float).reshape(-1, k_, 3)
    closed = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2)                          # to the next column, last one closes the ring
    per = closed.sum(1)
    D = np.linalg.norm(P[1:] - P[:-1], axis=2).mean(1)
    f = np.maximum(per, 1e-9)
    kind, at, band = [], [], []
    isl = -1
    for i in range(len(P) - 1):
        dr = (per[i + 1] - per[i]) / TAU
        flat = abs(dr) > 0.72 * D[i] and D[i] > 1e-9
        new = not band or flat != kind[-1] or (not flat and (max(per[i + 1], lo_) / max(min(per[i + 1], hi_), 1e-9) > 1.35))
        if flat and band and kind[-1] and (dr > 0) != sign:
            new = True
        if new:
            isl += 1
            lo_ = hi_ = per[i]
            v = 0.0 if not flat else per[i] / TAU
        lo_, hi_ = max(lo_, per[i + 1]), min(hi_, per[i + 1])
        sign = dr > 0
        kind.append(flat)
        band.append(isl)
        w = v + (D[i] if not flat or dr > 0 else -D[i])
        at.append((v, max(w, 0.0) if flat else w))
        v = at[-1][1]
    off = [_new_island() for _ in range(isl + 1)]
    mean = [np.mean([per[i] for i in range(len(P)) if any(band[j] == b and i in (j, j + 1) for j in range(len(band)))]) for b in range(isl + 1)]
    cu = np.concatenate([np.zeros((len(P), 1)), np.cumsum(closed, 1)], 1) / f[:, None]
    for n, q in enumerate(g.f):
        ring = [i // k_ for i in q]
        if max(ring) - min(ring) != 1:
            p = g.v[list(q)]
            c = p - p.mean(0)
            _, _, vt = np.linalg.svd(c, full_matrices=False)
            g.w[n] = c @ vt[:2].T + _new_island()
            continue
        b0 = min(ring)
        col = [i % k_ for i in q]
        if max(col) - min(col) > 1 and k_ > 2:
            col = [c if c else k_ for c in col]
        uv = []
        for rr, c in zip(ring, col):
            t = cu[b0 if per[b0] > 1e-6 else b0 + 1][c] if per[rr] < 1e-6 else cu[rr][c]
            v = at[b0][rr - b0]
            uv.append((v * math.cos(t * TAU), v * math.sin(t * TAU)) if kind[b0] else (t * mean[band[b0]], v))
        g.w[n] = np.array(uv) + off[band[b0]]
    return g


def lathe(prof, n=16, mat="metal", caps=(True, True), ang=46.0, arc=TAU, start=0.0):
    """Spins an (r, z) profile about Z. Counter-clockwise in (r, z) faces out."""
    pr = [(max(1e-9, float(r)), float(z)) for r, z in prof]
    full = arc > TAU - 1e-6
    cols = n if full else n + 1
    a = start + arc * np.arange(cols) / n
    V = np.array([[(r * math.cos(t), r * math.sin(t), z) for t in a] for r, z in pr])
    F = []
    for j in range(len(pr) - 1):
        for i in range(n):
            q = (i + 1) % cols
            c = [j * cols + i, j * cols + q, (j + 1) * cols + q, (j + 1) * cols + i]
            if pr[j][0] < 1e-6:
                c = [c[0], c[2], c[3]]
            elif pr[j + 1][0] < 1e-6:
                c = c[:3]
            F.append(c)
    if full:
        if caps[0] and pr[0][0] > 1e-6:
            F.append(list(range(cols))[::-1])
        if caps[1] and pr[-1][0] > 1e-6:
            F.append([(len(pr) - 1) * cols + i for i in range(cols)])
    g = Geo(V.reshape(-1, 3), F, mat, ang)
    if full:
        unroll(g, V, cols)
        pole = {j for j, (r, _) in enumerate(pr) if r < 1e-6}                       # one point there, so that it shades round
        g.f = [tuple(i // cols * cols if i // cols in pole else i for i in q) for q in g.f]
        return g
    d = [0.0]                                                                       # an open strip, as labels are
    for (r0, z0), (r1, z1) in zip(pr, pr[1:]):
        d.append(d[-1] + math.hypot(r1 - r0, z1 - z0))
    R_, o = np.mean([r for r, _ in pr]), _new_island()
    for m, q in enumerate(g.f):
        g.w[m] = np.array([(R_ * arc * (i % cols) / n, d[i // cols]) for i in q]) + o
    return g


def cyl(r, h, n=16, b=0.0, seg=1, mat="metal", r2=None):
    """Cylinder or cone along Z, centred, with optional rounded rims."""
    r2 = r if r2 is None else r2
    t = [q / seg * PI / 2 for q in range(seg + 1)] if b > 0 else []
    pr = ([(r - b + b * math.sin(q), -h / 2 + b - b * math.cos(q)) for q in t] + [(r2 - b + b * math.cos(q), h / 2 - b + b * math.sin(q)) for q in t]) if b > 0 else [(r, -h / 2), (r2, h / 2)]
    return lathe(pr, n, mat)


def ball(r, n=12, m=7, mat="metal"):
    return lathe([(r * math.sin(PI * i / m), -r * math.cos(PI * i / m)) for i in range(m + 1)], n, mat, ang=180.0)


def torus(r, rr, n=20, m=8, mat="metal", arc=TAU, start=0.0):
    full = arc > TAU - 1e-6
    a = start + arc * np.arange(n if full else n + 1) / n
    return sweep([(r * math.cos(t), r * math.sin(t), 0) for t in a], circle(rr, m), closed=full, mat=mat, ang=180.0)


def sweep(path, prof, closed=False, up=(0, 0, 1), caps=True, mat="metal", ang=46.0, scale=None, normals=None, prof_closed=True):
    g = k.sweep(path, prof, closed=closed, up=up, caps=caps, mat=mat, ang=ang, scale=scale, normals=normals, prof_closed=prof_closed)
    m = len(prof)
    if not prof_closed:
        return g
    if closed:                                       # the last ring once more, so that the strip has an end
        V = np.concatenate([g.v, g.v[:m]])
        n = len(path)
        f = [[i + n * m if (max(q) // m == n - 1 and i // m == 0 and n > 2 and min(q) // m == 0) else i for i in q] for q in g.f]
        h = Geo(V, f, mat, ang)
        unroll(h, V, m)
        g.w = h.w
        return g
    return unroll(g, g.v, m)


def tube(path, r, n=8, closed=False, mat="metal", caps=True, ang=180.0, up=(0, 0, 1), scale=None):
    g = sweep(path, circle(r, n, PI / n), closed=closed, up=up, caps=caps, mat=mat, ang=ang, scale=scale)
    if caps and not closed:
        g.a[-1] = g.a[-2] = 30.0
    return g


def rod(p0, p1, r, n=8, mat="metal", r2=None, b=0.0):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    return cyl(r, float(np.linalg.norm(p1 - p0)), n, b=b, r2=r2, mat=mat).xf(aim(p1 - p0, at=(p0 + p1) / 2))


def loft(secs, caps=(True, True), mat="metal", ang=46.0, closed=True):
    g = k.loft(secs, closed=closed, caps=caps, mat=mat, ang=ang)
    return unroll(g, g.v, len(secs[0])) if closed else g


def mirrored(g, axis="x"):
    q = g.mirror(axis)
    q.w = [w[::-1] if isinstance(w, np.ndarray) else w for w in q.w]
    return q


# ---------------------------------------------------------------- everyday materials

def dirty(s, c, rough, ao=0.035, amount=0.8, dirt="#2a2018", dust=0.0, film=0.0):
    """Dirt in the corners and, if wanted, dust on what faces up."""
    n = s.noise(38, 5, 0.65)
    d = s.mul(s.ss(0.92, 0.35, s.ao(ao)), s.ss(0.25, 0.62, n), amount)
    c = s.mix(c, lin(dirt), d)
    rough = s.mixf(rough, 0.85, d)
    if dust:
        u = s.mul(s.ss(0.35, 0.95, s.up()), s.ss(0.30, 0.75, s.noise(16, 6, 0.7, seed=3.0)), dust)
        c = s.mix(c, lin("#8d7a62"), u)
        rough = s.mixf(rough, 0.9, u)
    if film:                                                                    # an even layer, wiped here and there
        w = s.ss(0.40, 0.52, s.noise(1.0, 3, 0.4, vec=s.pos((5, 26, 5)), seed=12.0))
        u = s.mul(s.ss(0.5, 0.95, s.up()), s.add(0.45, s.mul(w, 0.55)), s.add(0.75, s.mul(s.noise(220, 4), 0.5)), film)
        c = s.mix(c, lin("#7d6d58"), u)
        rough = s.mixf(rough, 0.92, u)
    return c, rough


def painted(name, col, under="#5b5650", rough=0.45, wear=0.7, r=0.0012, metal_under=0.9, var=0.10, dirt=0.7, dust=0.15, bump=0.12, rust=0.0, scale=60, over=None, hammer=0.0, film=0.0):
    """Paint over metal (or moulded plastic when metal_under is 0) with chipped edges. over: lettering printed on it (picture with
    holes). hammer: size of the dimples of hammered enamel in metres."""
    s = Sh(name)
    c = s.shade(lin(col), s.add(1.0, s.mul(s.sub(s.noise(9, 4), 0.5), var * 2)))
    dim = None
    if hammer:
        v = s.n("ShaderNodeTexVoronoi", feature="SMOOTH_F1")
        s.put(v.inputs["Vector"], s.pos((1 / hammer,) * 3))
        dim = v.outputs["Distance"]
        c = s.shade(c, s.add(0.86, s.mul(dim, 0.30)))
    if callable(over):                                                          # or a function that paints on the colour
        c = over(s, c)
    elif over:
        c2, a2 = s.img(over)
        c = s.mix(c, c2, s.mul(a2, s.ss(0.30, 0.46, s.noise(120, 5, 0.7, seed=6.0))))
    n = s.noise(scale, 6, 0.7, seed=1.0)
    e = s.mul(s.ss(0.42, 0.62, s.add(s.mul(s.edge(r), 0.62), s.mul(n, 0.45))), wear)
    u = lin(under)
    if rust:
        u = s.mix(u, lin("#5a2a12"), s.mul(s.ss(0.35, 0.6, s.noise(45, 5, seed=4.0)), rust))
    c = s.mix(c, u, e)
    ro = s.mixf(s.add(rough, s.mul(s.sub(s.noise(30, 5, 0.7, seed=2.0), 0.5), 0.25)), 0.5, e)
    c, ro = dirty(s, c, ro, amount=dirt, dust=dust, film=film)
    if dim is not None:
        return s.out(c, ro, s.mul(e, metal_under), s.add(s.mul(dim, 1.6), s.mul(e, -1.0)), 0.5, depth=0.0006)
    return s.out(c, ro, s.mul(e, metal_under), s.add(s.mul(s.noise(420, 2), 0.5), s.mul(e, -2.0)), bump)


def bare(name, col="#8f8a84", rough=0.35, rust=0.25, dirt=0.7, dust=0.1, brushed=None, metal=1.0, stain="#6b3414"):
    """Bare metal; brushed = scale of the noise along x, y, z."""
    s = Sh(name)
    n = s.noise(24, 6, 0.65)
    c = s.shade(lin(col), s.add(0.86, s.mul(n, 0.28)))
    f = s.noise(1.0, 3, 0.6, vec=s.pos(brushed)) if brushed else s.noise(260, 3, 0.7)
    ro = s.add(rough, s.mul(s.sub(f, 0.5), 0.35), s.mul(s.sub(n, 0.5), 0.2))
    t = s.mul(s.ss(0.50, 0.68, s.add(s.mul(s.noise(30, 7, 0.72, seed=5.0), 0.8), s.mul(s.inv(s.ao(0.02)), 0.35))), rust)
    c = s.mix(c, s.mix(lin(stain), lin("#2f1a10"), s.noise(70, 4)), t)
    ro = s.mixf(ro, 0.85, t)
    c, ro = dirty(s, c, ro, amount=dirt, dust=dust)
    return s.out(c, ro, s.mul(metal, s.inv(t)), s.add(s.mul(f, 0.3), s.mul(t, 0.8)), 0.15)


def plastic(name, col, rough=0.4, var=0.06, dirt=0.75, dust=0.15, wear=0.25, r=0.001, grain=500, bump=0.10, yellow=0.0):
    """Moulded plastic: scuffed on the edges, grime in the corners; yellow = how much the sun has had it."""
    s = Sh(name)
    c = s.shade(lin(col), s.add(1.0, s.mul(s.sub(s.noise(12, 4), 0.5), var * 2)))
    if yellow:
        c = s.mix(c, lin("#b08a4a"), s.mul(s.ss(0.25, 0.75, s.noise(6, 4, seed=7.0)), yellow))
    e = s.mul(s.edge(r), s.ss(0.35, 0.6, s.noise(80, 5, 0.7)), wear)
    c = s.mix(c, s.mix(c, (0.8, 0.8, 0.8), 0.35), e)
    ro = s.add(rough, s.mul(s.sub(s.noise(40, 6, 0.75, seed=2.0), 0.5), 0.3), s.mul(e, 0.2))
    c, ro = dirty(s, c, ro, amount=dirt, dust=dust)
    return s.out(c, ro, 0.0, s.noise(grain, 2), bump)


def printed(name, picture, rough=0.55, dirt=0.35, paper="#d8cfb8", wear=0.5, r=0.0008, metal=0.0, grease=0.0, uv="label", back=None, var=0.05, emboss=0.0,
            bump=0.05, dust=0.0, extend="EXTEND", tone=1.0):
    """A picture on paper, card or tin; white shows where the edges have rubbed through."""
    s = Sh(name)
    c, a = s.img(picture, uv, extend=extend)
    if back is not None:
        c = s.mix(lin(back), c, a)
    c = s.shade(c, s.add(tone, s.mul(s.sub(s.noise(14, 4), 0.5), var * 2)))
    e = s.mul(s.ss(0.42, 0.62, s.add(s.mul(s.edge(r), 0.6), s.mul(s.noise(160, 5, 0.7), 0.42))), wear)
    c = s.mix(c, lin(paper), e)
    ro = s.add(rough, s.mul(s.sub(s.noise(35, 5, 0.7), 0.5), 0.2))
    if grease:
        g = s.mul(s.ss(0.56, 0.66, s.noise(22, 4, 0.5, seed=9.0)), grease)
        c = s.mix(c, s.mix(c, lin("#5a3a14"), 0.55), g)
        ro = s.mixf(ro, 0.25, g)
    c, ro = dirty(s, c, ro, amount=dirt, dust=dust)
    return s.out(c, s.mixf(ro, 0.8, e), s.mul(metal, s.inv(e)) if metal else 0.0, s.noise(700, 2), bump)


def wood(name, dark="#3a2414", light="#7a5230", rough=0.55, axis=(1, 12, 12), scale=14, wear=0.5, dirt=0.8, varnish=0.0, dust=0.1):
    s = Sh(name)
    v = s.pos(axis)
    n = s.noise(scale, 6, 0.6, vec=v, dist=0.6)
    f = s.noise(scale * 7, 3, 0.6, vec=v)
    c = s.mix(lin(dark), lin(light), s.ss(0.25, 0.75, s.add(s.mul(n, 0.7), s.mul(f, 0.3))))
    e = s.mul(s.edge(0.0015), s.ss(0.3, 0.6, s.noise(60, 4)), wear)
    c = s.mix(c, lin(light), e)
    ro = s.add(rough - varnish * 0.3, s.mul(s.sub(f, 0.5), 0.3))
    c, ro = dirty(s, c, ro, amount=dirt, dust=dust)
    return s.out(c, ro, 0.0, f, 0.25)


def cloth(name, col, col2=None, weave=900, rough=0.95, dirt=0.6, var=0.15):
    s = Sh(name)
    w = s.mul(s.add(s.wave(weave, axis="X"), s.wave(weave, axis="Z")), 0.5)
    c = s.mix(lin(col2 or col), lin(col), s.add(s.mul(s.noise(20, 5), 0.7), s.mul(w, 0.3)))
    c = s.shade(c, s.add(1.0, s.mul(s.sub(s.noise(7, 4), 0.5), var * 2)))
    c, ro = dirty(s, c, rough, amount=dirt)
    return s.out(c, ro, 0.0, w, 0.4)


# ---------------------------------------------------------------- parts and props

class Part:
    """Something that is unwrapped and baked once and may stand in the prop several times.

    high: a detailed object in the same place whose look is baked onto this one; gap: how far the two surfaces are apart at most (metres)."""

    def __init__(self, what, at=None, maps=None, dens=1.0, uv="smart", high=None, gap=0.002):
        self.what, self.at = what, [np.eye(4)] if at is None else [np.asarray(m, float) for m in at]
        self.maps, self.dens, self.uv = maps or {}, dens, uv
        self.high, self.gap = high, gap
        self.ob = None


class Prop:
    def __init__(self, id_, parts, about, hang=False, size=None, **extra):
        self.id, self.about, self.hang, self.extra = id_, about, hang, extra
        self.parts = [p if isinstance(p, Part) else Part(p) for p in (parts if isinstance(parts, (list, tuple)) else [parts])]


class Combo(Prop):
    """Several finished props of one set in one file, sharing their texels: items = [(prop, matrix), ...]."""

    def __init__(self, id_, items, about, hang=False, **extra):
        super().__init__(id_, [], about, hang, **extra)
        self.items = items

    def gather(self):
        for p, m in self.items:
            for q in p.parts:
                c = copy.copy(q)
                c.at = [np.asarray(m, float) @ a for a in q.at]
                self.parts.append(c)


def cylmap(z0, z1, a0=-90.0, arc=360.0, mirror=False):
    """Label round a Z axis: middle of the picture at a0 + arc / 2 ... a0 is where its left edge starts, seen from outside."""
    def fn(p, c):
        a = np.degrees(np.arctan2(p[:, 1], p[:, 0]))
        ac = np.degrees(np.arctan2(c[:, 1], c[:, 0]))
        a = ac + (a - ac + 180.0) % 360.0 - 180.0
        base = (ac - a0) % 360.0
        u = (base + (a - ac)) / arc
        return np.stack([u, (p[:, 2] - z0) / (z1 - z0)], 1)
    return fn


def flatmap(o, u, v):
    """Picture on a plane: o its lower left corner, u and v its lower and left edge."""
    o, u, v = (np.asarray(q, float) for q in (o, u, v))

    def fn(p, c):
        d = p - o
        return np.stack([d @ u / (u @ u), d @ v / (v @ v)], 1)
    return fn


def after(m, fn):
    """The map fn for a part that was moved by the matrix m after its picture had been laid out."""
    q = np.linalg.inv(np.asarray(m, float))
    back = lambda p: p @ q[:3, :3].T + q[:3, 3]             # noqa: E731
    return lambda p, c: fn(back(p), back(c))


MM = 0.001


def mm(g):
    """Millimetres to metres."""
    return (join(*g) if isinstance(g, (list, tuple)) else g).scale(MM)


def M4(x=0.0, y=0.0, z=0.0, rz=0.0, rx=0.0, ry=0.0):
    """Placement for an instance: millimetres and degrees."""
    return T(x * MM, y * MM, z * MM) @ R("z", rz) @ R("x", rx) @ R("y", ry)


def CM(z0, z1, arc=360.0, mid=90.0):
    """Picture round a Z axis between two heights in mm, its middle at the angle mid (90: the front)."""
    return cylmap(z0 * MM, z1 * MM, mid - arc / 2, arc)


def FRONT(w, h, z0=0.0, x=0.0):
    """Picture on something that faces +Y, read from there."""
    return flatmap(((x + w / 2) * MM, 0, z0 * MM), (-w * MM, 0, 0), (0, 0, h * MM))


def BACKSIDE(w, h, z0=0.0, x=0.0):
    return flatmap(((x - w / 2) * MM, 0, z0 * MM), (w * MM, 0, 0), (0, 0, h * MM))


def TOP(w, d, x=0.0, y=0.0):
    """Picture on something lying flat, read by somebody standing in front of it."""
    return flatmap(((x + w / 2) * MM, (y + d / 2) * MM, 0), (-w * MM, 0, 0), (0, -d * MM, 0))


def on_floor(g):
    return g.move(z=-float(g.v[:, 2].min()))


def ccw(p):
    p = np.asarray(p, float)
    a = (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum()
    return p if a > 0 else p[::-1]


def corner_normals(geo, fn, ar):
    """Normals per face corner: neighbours within the smoothing angle of the face, weighted by area and angle."""
    out = []
    at = {}
    for i, q in enumerate(geo.f):
        for v in q:
            at.setdefault(v, []).append(i)
    cosa = np.cos(np.radians(np.minimum(geo.a, 180.0)))
    for i, q in enumerate(geo.f):
        if geo.n[i] is not None:
            out.extend(np.asarray(geo.n[i]))
            continue
        for v in q:
            ns = at[v]
            if len(ns) == 1:
                out.append(fn[i])
                continue
            ns = np.array(ns)
            ok = fn[ns] @ fn[i] >= np.maximum(cosa[ns], cosa[i]) - 1e-6
            s = (fn[ns[ok]] * ar[ns[ok], None]).sum(0)
            ln = np.linalg.norm(s)
            out.append(s / ln if ln > 1e-12 else fn[i])
    return np.array(out)


def to_object(name, geo, maps):
    geo = geo.clean(1e-13)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in geo.v], [], geo.f)
    names = list(dict.fromkeys(geo.m))
    for m in names:
        mt = bpy.data.materials.get(m)
        if mt is None:
            raise KeyError("no material '%s' for %s" % (m, name))
        me.materials.append(mt)
    ix = {m: i for i, m in enumerate(names)}
    me.polygons.foreach_set("material_index", [ix[m] for m in geo.m])
    me.polygons.foreach_set("use_smooth", [True] * len(geo.f))
    fn, ar = geo.normals()
    cn = corner_normals(geo, fn, ar)
    me.normals_split_custom_set([tuple(q) for q in unit(cn)])
    tot = np.array([len(q) for q in geo.f])
    lv = np.fromiter((i for q in geo.f for i in q), int, tot.sum())
    lf = np.repeat(np.arange(len(geo.f)), tot)
    cen = np.zeros((len(geo.f), 3))
    np.add.at(cen, lf, geo.v[lv])
    cen /= tot[:, None]
    uv = np.zeros((len(lv), 2))
    lm = np.array(geo.m, object)[lf]
    for m, f in maps.items():
        s = lm == m
        if s.any():
            uv[s] = f(geo.v[lv[s]], cen[lf[s]])
    ul = me.uv_layers.new(name="label")
    ul.data.foreach_set("uv", uv.reshape(-1))
    # what is known about unrolling: from the shape itself, else from the picture that lies on it
    flat, known = np.zeros((len(lv), 2)), np.zeros(len(geo.f), bool)
    st = np.r_[0, np.cumsum(tot)[:-1]]
    for i, w in enumerate(geo.w):
        if isinstance(w, np.ndarray):
            flat[st[i]:st[i] + tot[i]] = w
            known[i] = True
    for m in maps:
        s = lm == m
        fs = np.unique(lf[s])
        fs = fs[~known[fs]]
        if len(fs):
            su = sv = n_ = 0.0
            for i in fs:                                                           # millimetres per picture width and height
                p, q = geo.v[list(geo.f[i])], uv[st[i]:st[i] + 3]
                J = np.stack([q[1] - q[0], q[2] - q[0]])
                if abs(np.linalg.det(J)) > 1e-12:
                    d = np.linalg.solve(J, np.stack([p[1] - p[0], p[2] - p[0]]))
                    su, sv, n_ = su + np.linalg.norm(d[0]) * ar[i], sv + np.linalg.norm(d[1]) * ar[i], n_ + ar[i]
            o = _new_island()
            for i in fs:
                flat[st[i]:st[i] + tot[i]] = uv[st[i]:st[i] + tot[i]] * (su / max(n_, 1e-12), sv / max(n_, 1e-12)) + o / 1000
                known[i] = True
    ul = me.uv_layers.new(name="flat")
    ul.data.foreach_set("uv", flat.reshape(-1))
    me.attributes.new("known", "BOOLEAN", "FACE").data.foreach_set("value", known)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


_PH = {}


def scan(id_, tris=None, only=None, mat=None, m=None, weld=True):
    """A Poly Haven model as one mesh with its own pictures, cut down to about so many triangles. m: matrix to put on it first."""
    f = next(d + "/%s/%s.gltf" % (id_, id_) for d in PH if os.path.exists(d + "/%s/%s.gltf" % (id_, id_)))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    new = [o for o in bpy.data.objects if o not in before]
    obs = [o for o in new if o.type == "MESH" and (only is None or any(q in o.name for q in ([only] if isinstance(only, str) else only)))]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        w = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(w)
        o.matrix_world = Matrix.Identity(4)
        if w.determinant() < 0:
            o.data.flip_normals()
        o.data.uv_layers[0].name = "src"
        for q in list(o.data.uv_layers)[1:]:
            o.data.uv_layers.remove(q)
        for q in list(o.data.color_attributes):
            o.data.color_attributes.remove(q)
        o.select_set(True)
    for o in new:
        if o not in obs:
            bpy.data.objects.remove(o)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = id_
    if m is not None:
        ob.data.transform(Matrix([list(r) for r in np.asarray(m)]))
    for mt in ob.data.materials:
        for q in mt.node_tree.nodes:
            if q.type == "TEX_IMAGE":           # its pictures follow its own uv map
                u = mt.node_tree.nodes.new("ShaderNodeUVMap")
                u.uv_map = "src"
                mt.node_tree.links.new(u.outputs[0], q.inputs[0])
            if q.type == "NORMAL_MAP":
                q.uv_map = "src"
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tris and n > tris:
        md = ob.modifiers.new("d", "DECIMATE")
        md.ratio = tris / n
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier="d")
    return ob


def bounds(ob):
    v = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    return v.min(0), v.max(0)


# ---------------------------------------------------------------- unwrap, pack, bake

def _select(obs, active=None):
    bpy.ops.object.mode_set(mode="OBJECT") if bpy.context.object and bpy.context.object.mode != "OBJECT" else None
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or obs[0]


def _uv(ob, name):
    return ob.data.uv_layers.get(name)


def boxmap(ob, rounds=8, pull=0.75, crumb=0.004):
    """Unwraps a light copy into few big pieces: every face is seen along one of six directions, and neighbours are talked
    into the same one. Writes the map 'src' (use the part with uv='keep')."""
    me = ob.data
    n = len(me.polygons)
    nr = np.array([p.normal for p in me.polygons])
    ar = np.array([p.area for p in me.polygons])
    ax = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
    fit = nr @ ax.T
    by = {}
    for p in me.polygons:
        for e in p.edge_keys:
            by.setdefault(e, []).append(p.index)
    co = np.array([v.co for v in me.vertices])
    A, B, W = [], [], []
    for (i, j), f in by.items():
        if len(f) == 2:
            A.append(f[0])
            B.append(f[1])
            W.append(np.linalg.norm(co[i] - co[j]))
    A, B, W = np.array(A, int), np.array(B, int), np.array(W)
    tot = np.zeros(n)
    np.add.at(tot, A, W)
    np.add.at(tot, B, W)
    lab = fit.argmax(1)
    for _ in range(rounds):
        vote = np.zeros((n, 6))
        np.add.at(vote, (A, lab[B]), W)
        np.add.at(vote, (B, lab[A]), W)
        sc = pull * vote / np.maximum(tot, 1e-12)[:, None] + fit
        sc[fit < 0.30] = -9                                     # never seen at too flat an angle
        lab = np.where(sc.max(1) > -9, sc.argmax(1), fit.argmax(1))
    def pieces():
        par = list(range(n))

        def root(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i
        for a, b in zip(A, B):
            if lab[a] == lab[b]:
                ra, rb = root(int(a)), root(int(b))
                if ra != rb:
                    par[ra] = rb
        return np.array([root(i) for i in range(n)])
    isl = pieces()
    for _ in range(4):                                          # crumbs go to the piece they share most of their edge with
        size = np.zeros(n)
        np.add.at(size, isl, ar)
        small = size[isl] < crumb * ar.sum()
        want = {}
        for a, b, w in zip(A, B, W):
            for i, j in ((a, b), (b, a)):
                if small[i] and lab[i] != lab[j] and size[isl[j]] > size[isl[i]]:
                    q = want.setdefault(isl[i], np.zeros(6))
                    q[lab[j]] += w
        for r, q in want.items():
            f = isl == r
            q = np.where(fit[f].min(0) > 0.04, q, 0)
            if q.max() > 0:
                lab[f] = q.argmax()
        new = pieces()
        if (np.unique(new).size) == np.unique(isl).size:
            break
        isl = new
    num = {r: k for k, r in enumerate(np.unique(isl))}
    if _uv(ob, "src"):
        me.uv_layers.remove(_uv(ob, "src"))
    uv = np.empty((len(me.loops), 2))
    U = [(1, 1.0, 2), (1, -1.0, 2), (0, -1.0, 2), (0, 1.0, 2), (0, 1.0, 1), (0, -1.0, 1)]          # which coordinates a direction looks at
    for p in me.polygons:
        a, sg, b = U[lab[p.index]]
        q = co[list(p.vertices)]
        uv[list(p.loop_indices), 0] = q[:, a] * sg + 0.2 * num[isl[p.index]]
        uv[list(p.loop_indices), 1] = q[:, b]
    me.uv_layers.new(name="src").data.foreach_set("uv", uv.reshape(-1))
    if me.attributes.get("known"):
        me.attributes.remove(me.attributes["known"])
    print("ISLANDS", ob.name, len(num), "for", n, "faces", flush=True)
    return ob


def _area(ob):
    """Surface and uv area of every face."""
    me = ob.data
    n = len(me.polygons)
    a = np.empty(n)
    me.polygons.foreach_get("area", a)
    uv = np.empty(len(me.loops) * 2)
    _uv(ob, "atlas").data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    st, tot = np.empty(n, int), np.empty(n, int)
    me.polygons.foreach_get("loop_start", st)
    me.polygons.foreach_get("loop_total", tot)
    u = np.zeros(n)
    for i in range(n):
        q = uv[st[i]:st[i] + tot[i]]
        r = np.roll(q, -1, 0)
        u[i] = abs((q[:, 0] * r[:, 1] - r[:, 0] * q[:, 1]).sum()) / 2
    return a, u, uv, st, tot


def _islands(ob, uv, st, tot):
    """Island number of every face, by shared uv corners."""
    me = ob.data
    lv = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", lv)
    key = {}
    par = list(range(len(st)))

    def root(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for f in range(len(st)):
        for j in range(st[f], st[f] + tot[f]):
            q = (int(lv[j]), round(float(uv[j, 0]), 4), round(float(uv[j, 1]), 4))
            if q in key:
                a, b = root(f), root(key[q])
                if a != b:
                    par[a] = b
            else:
                key[q] = f
    return np.array([root(i) for i in range(len(st))])


def _maxrects(sizes, order):
    """Places upright rectangles into the unit square, each may be turned. Returns [(x, y, turned)] or None if they do not fit."""
    free, out = [(0.0, 0.0, 1.0, 1.0)], [None] * len(sizes)
    for i in order:
        w, h = sizes[i]
        best = None
        for x, y, a, b in free:
            for turned, (p, q) in enumerate(((w, h), (h, w))):
                if p <= a + 1e-9 and q <= b + 1e-9:
                    k = (min(a - p, b - q), max(a - p, b - q))
                    if best is None or k < best[0]:
                        best = (k, x, y, p, q, turned)
        if best is None:
            return None
        _, x, y, p, q, turned = best
        out[i] = (x, y, turned)
        new = []
        for r in free:
            fx, fy, a, b = r
            if x >= fx + a - 1e-9 or x + p <= fx + 1e-9 or y >= fy + b - 1e-9 or y + q <= fy + 1e-9:
                new.append(r)
                continue
            if x > fx + 1e-9:
                new.append((fx, fy, x - fx, b))
            if x + p < fx + a - 1e-9:
                new.append((x + p, fy, fx + a - x - p, b))
            if y > fy + 1e-9:
                new.append((fx, fy, a, y - fy))
            if y + q < fy + b - 1e-9:
                new.append((fx, y + q, a, fy + b - y - q))
        new = [r for r in new if r[2] > 0.004 and r[3] > 0.004]
        free = [r for j, r in enumerate(new) if not any(j != k and t[0] <= r[0] + 1e-9 and t[1] <= r[1] + 1e-9 and t[0] + t[2] >= r[0] + r[2] - 1e-9 and t[1] + t[3] >= r[1] + r[3] - 1e-9
                                                        and (t != r or k < j) for k, t in enumerate(new))]
    return out


def pack_rects(parts, size, margin):
    """For sets that consist of a few large sheets: Blender's packer leaves a third of the picture empty there."""
    isl_ = []
    for p in parts:
        _, _, uv, st, tot = _area(p.ob)
        isl = np.repeat(_islands(p.ob, uv, st, tot), tot)
        order = np.concatenate([np.arange(s, s + t) for s, t in zip(st, tot)])
        for k in np.unique(isl):
            ix = order[isl == k]
            lo, hi = uv[ix].min(0), uv[ix].max(0)
            isl_.append((p, ix, lo, hi - lo))
        p.uv_ = uv
    m = margin / size
    wh = np.array([q[3] for q in isl_])
    ids = range(len(isl_))
    orders = [sorted(ids, key=lambda i: -max(wh[i])), sorted(ids, key=lambda i: -wh[i][0] * wh[i][1]), sorted(ids, key=lambda i: -min(wh[i])), sorted(ids, key=lambda i: -(wh[i][0] + wh[i][1]))]
    top = 1.0 / math.sqrt((wh[:, 0] * wh[:, 1]).sum())
    best = (0.0, None)
    for o in orders:
        lo, hi = best[0], top
        for _ in range(9):
            k = (lo + hi) / 2
            r = _maxrects([(a * k + m, b * k + m) for a, b in wh], o)
            if r:
                lo, best = k, (k, r)
            else:
                hi = k
    k, r = best
    print("SHEETS %.2f px/mm at factor 1; largest: %s" % (k * size / 1000, ", ".join("%s %.0fx%.0f" % (isl_[i][0].ob.name, *(isl_[i][3] * k * size)) for i in orders[1][:14])), flush=True)
    for (p, ix, lo, d), (x, y, turned) in zip(isl_, r):
        q = p.uv_[ix] - lo
        if turned:
            q = np.stack([d[1] - q[:, 1], q[:, 0]], 1)
        p.uv_[ix] = q * k + (x + m / 2, y + m / 2)
    for p in parts:
        _uv(p.ob, "atlas").data.foreach_set("uv", p.uv_.reshape(-1))
        del p.uv_


def unwrap(parts, size, margin=3.0, rects=False):
    """Every part gets an 'atlas' map with even density (times its own factor), then all of it is packed."""
    todo = []
    for p in parts:
        me = p.ob.data
        if _uv(p.ob, "atlas"):
            me.uv_layers.remove(_uv(p.ob, "atlas"))
        me.uv_layers.new(name="atlas")
        me.uv_layers.active = _uv(p.ob, "atlas")
        _uv(p.ob, "atlas").active_render = True
        src = _uv(p.ob, "src" if p.uv == "keep" else "flat")
        kn = np.zeros(len(me.polygons), bool)
        if p.uv == "keep":
            kn[:] = True
        elif me.attributes.get("known"):
            me.attributes["known"].data.foreach_get("value", kn)
        if kn.any():
            b = np.empty(len(me.loops) * 2)
            src.data.foreach_get("uv", b)
            _uv(p.ob, "atlas").data.foreach_set("uv", b)
        me.polygons.foreach_set("select", ~kn)
        me.edges.foreach_set("select", np.zeros(len(me.edges), bool))
        me.vertices.foreach_set("select", np.zeros(len(me.vertices), bool))
        if not kn.all():
            todo.append(p.ob)
    if todo:
        _select(todo)
        bpy.context.tool_settings.mesh_select_mode = (False, False, True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), margin_method="FRACTION", island_margin=0.0, area_weight=0.0, correct_aspect=False, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    for p in parts:                                 # one uv unit per metre, times the wanted factor, island by island
        me = p.ob.data
        a, u, uv, st, tot = _area(p.ob)
        isl = _islands(p.ob, uv, st, tot)
        mats = [m.name for m in me.materials]
        mi = np.empty(len(st), int)
        me.polygons.foreach_get("material_index", mi)
        A, U = np.zeros(len(st)), np.zeros(len(st))
        np.add.at(A, isl, a)
        np.add.at(U, isl, u)
        d = p.dens if isinstance(p.dens, dict) else {None: p.dens}
        fac = np.array([d.get(m, d.get(None, 1.0)) for m in mats] or [1.0])[mi]
        k_ = np.sqrt(np.where(U > 1e-14, A / np.maximum(U, 1e-14), 1.0))[isl] * fac[isl]
        sc = np.repeat(k_, tot)
        order = np.concatenate([np.arange(s, s + t) for s, t in zip(st, tot)])
        uv[order] *= sc[:, None]
        _uv(p.ob, "atlas").data.foreach_set("uv", uv.reshape(-1))
    obs = [p.ob for p in parts]
    if rects:
        pack_rects(parts, size, margin)
    held = {} if rects else {o.data: list(o.data.materials) for o in obs}                        # the packer stretches islands it turns when a material shows a picture that is not square
    for me, mats in held.items():
        for i in range(len(mats)):
            me.materials[i] = None
    if not rects:
        _select(obs)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="AXIS_ALIGNED", scale=True, merge_overlap=False, margin_method="FRACTION",
                                margin=margin / size, shape_method="CONCAVE")
        bpy.ops.object.mode_set(mode="OBJECT")
    for me, mats in held.items():
        for i, mt in enumerate(mats):
            me.materials[i] = mt
    A = U = 0.0
    share = []
    for p in parts:
        a, u, *_ = _area(p.ob)
        A += a.sum()
        U += u.sum()
        share.append((float(u.sum()), math.sqrt(u.sum() / max(a.sum(), 1e-12)) * size / 1000, p.ob.name))
    share = sorted(share)[::-1][:12]
    print("SHARES " + ", ".join("%s %.0f%% at %.2f" % (n, q / U * 100, d) for q, d, n in share), flush=True)
    print("ATLAS used %.0f%%, mean density %.2f px/mm" % (U * 100, math.sqrt(U / max(A, 1e-9)) * size / 1000), flush=True)


def _sock(mt, what):
    p = next((n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if p is None:
        return (0.5, 0.5, 0.5, 1.0)
    s = p.inputs[what]
    return s.links[0].from_socket if s.links else (tuple(s.default_value) if hasattr(s.default_value, "__len__") else s.default_value)


def _pass(mt, kind, reach, local=False):
    """Rewires a material so that an EMIT bake gives colour, occlusion/roughness/metal or glow. Returns how to undo it."""
    t = mt.node_tree
    o = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    old = o.inputs[0].links[0].from_socket
    e = t.nodes.new("ShaderNodeEmission")
    e.name = "_e"
    made = [e]

    def put(sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            t.links.new(v, sock)
        else:
            sock.default_value = v if not hasattr(sock.default_value, "__len__") or hasattr(v, "__len__") else (v, v, v, 1.0)
    if kind == "col":
        put(e.inputs[0], _sock(mt, "Base Color"))
    elif kind == "emit":
        put(e.inputs[0], _sock(mt, "Emission Color") if mt.get("emits") else (0.0, 0.0, 0.0, 1.0))
    else:
        c = t.nodes.new("ShaderNodeCombineColor")
        a = t.nodes.new("ShaderNodeAmbientOcclusion")
        a.samples, a.only_local = 16, local                                     # a detailed model must not be shaded by the light one it lends its look to
        a.inputs["Distance"].default_value = reach
        made += [c, a]
        put(c.inputs[0], a.outputs[1])
        put(c.inputs[1], _sock(mt, "Roughness"))
        put(c.inputs[2], _sock(mt, "Metallic"))
        t.links.new(c.outputs[0], e.inputs[0])
    t.links.new(e.outputs[0], o.inputs[0])

    def undo():
        t.links.new(old, o.inputs[0])
        for n in made:
            t.nodes.remove(n)
    return undo


def gpu(sc):
    """Short jobs go to the graphics card when there is one, as in the other preview scripts here."""
    try:
        pf = bpy.context.preferences.addons["cycles"].preferences
        pf.compute_device_type = "OPTIX"
        pf.get_devices()
        ok = False
        for d in pf.devices:
            d.use = d.type == "OPTIX"
            ok = ok or d.use
        sc.cycles.device = "GPU" if ok else "CPU"
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_use_gpu = ok
    except Exception as e:                              # noqa: BLE001
        print("cpu only:", e)
        sc.cycles.device = "CPU"


_bakes = [0]


def bake(set_, props, size=2048, reach=0.12, samples=24, margin=3.0, quick=False, combos=(), rects=False):
    """Bakes a set. quick: a quarter of the size and few samples, for looking at shapes."""
    t0 = time.time()
    if quick:
        size, samples = size // 2, 8
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    gpu(sc)
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.render.threads_mode, sc.render.threads = "FIXED", THREADS
    parts, bystanders = [], []
    for i, p in enumerate(props):
        spot = Matrix.Translation(((i % 12) * 2.0, (i // 12) * 2.0 + 40.0 * _bakes[0], 0.0))
        for j, q in enumerate(p.parts):
            if isinstance(q.what, Geo):
                clear = any(m in GLASS for m in q.what.m)
                g = _without(q.what, GLASS) if clear else q.what
                q.glass = _only(q.what, GLASS) if clear else None
                q.ob = to_object("%s_%d" % (p.id, j), g, q.maps) if g is not None and g.f else None
            else:
                q.ob, q.glass = q.what, None
                if not _uv(q.ob, "label"):
                    q.ob.data.uv_layers.new(name="label")
                q.uv = "keep" if q.uv == "smart" else ("smart" if q.uv == "resmart" else q.uv)
            if q.ob is None:
                continue
            q.ob.matrix_world = spot @ Matrix([list(r) for r in q.at[0]])
            if q.high is not None:
                q.high.matrix_world = q.ob.matrix_world.copy()
                q.ob.data.materials.clear()
                q.ob.data.materials.append(bpy.data.materials.get("_low") or Sh("_low").out((0.5, 0.5, 0.5)))
                q.ob.data.polygons.foreach_set("material_index", [0] * len(q.ob.data.polygons))
            for m in q.at[1:]:
                d = bpy.data.objects.new(q.ob.name + "_twin", q.ob.data)
                d.matrix_world = spot @ Matrix([list(r) for r in m])
                sc.collection.objects.link(d)
                bystanders.append(d)
            parts.append(q)
    _bakes[0] += 1
    # one set of triangles for the baker and for the game
    for q in parts:
        md = q.ob.modifiers.new("t", "TRIANGULATE")
        md.quad_method, md.keep_custom_normals = "BEAUTY", True
        _select([q.ob])
        try:
            bpy.ops.object.modifier_apply(modifier="t")
        except RuntimeError:                        # shared mesh data
            q.ob.data = q.ob.data.copy()
            bpy.ops.object.modifier_apply(modifier="t")
    for d in bystanders:
        d.data = next(q.ob.data for q in parts if d.name.startswith(q.ob.name + "_twin"))
    unwrap(parts, size, margin, rects)
    if os.environ.get("ROOM_DRY"):
        return
    mats = {m for q in parts for o in (q.ob, q.high) if o is not None for m in o.data.materials}
    own = {m for q in parts if q.high is not None for m in q.high.data.materials}
    obs = [q.ob for q in parts if q.high is None]
    lows = [q for q in parts if q.high is not None]
    glow = any(m.get("emits") for m in mats)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    for kind in ["col", "arm", "nor"] + (["emit"] if glow else []):
        im = bpy.data.images.new("%s_%s" % (set_, kind), size, size, alpha=True, float_buffer=False)
        if kind in ("arm", "nor"):
            im.colorspace_settings.name = "Non-Color"
        im.generated_color = (0.0, 0.0, 0.0, 0.0)               # alpha tells afterwards what was baked
        undo, nodes = [], []
        for m in mats:
            n = m.node_tree.nodes.new("ShaderNodeTexImage")
            n.image = im
            for q in m.node_tree.nodes:
                q.select = False
            n.select = True
            m.node_tree.nodes.active = n
            nodes.append((m, n))
            if kind != "nor":
                undo.append(_pass(m, kind, reach, m in own))
        for q in parts:
            q.ob.data.uv_layers.active = _uv(q.ob, "atlas")
        sc.cycles.samples = {"col": samples, "arm": samples * 2, "nor": max(8, samples // 2), "emit": 8}[kind]
        kw = dict(type="NORMAL" if kind == "nor" else "EMIT", margin=0, use_clear=False, normal_space="TANGENT")
        if obs:
            _select(obs)
            bpy.ops.object.bake(**kw)
        for q in lows:
            _select([q.high, q.ob], q.ob)
            bpy.ops.object.bake(use_selected_to_active=True, cage_extrusion=q.gap, max_ray_distance=q.gap * 2.5, **kw)
        for u in undo:
            u()
        for m, n in nodes:
            m.node_tree.nodes.remove(n)
        im.filepath_raw = WORK + "/%s_%s.png" % (set_, kind)
        im.file_format = "PNG"
        im.save()
        print("BAKED", set_, kind, "%.0f s" % (time.time() - t0), flush=True)
    _pictures(set_, glow)
    for c in combos:
        c.gather()
    lst = [_write(set_, p, glow) for p in list(props) + list(combos)]
    note(lst)
    print("SET", set_, len(props), "props", "%.0f s" % (time.time() - t0), flush=True)


def _pictures(set_, glow):
    """From the baker to the JPEGs that ship: whatever lies between the islands takes the colour of the nearest one."""
    import subprocess
    a = []
    for kind, end, q in (("col", "diff", 92), ("arm", "arm", 90), ("nor", "nor", 95)) + ((("emit", "emit", 90),) if glow else ()):
        a += [WORK + "/%s_%s.png" % (set_, kind), OUT + "/%s_%s.jpg" % (set_, end), str(q)]
    subprocess.run([ROOT + "/.cache/venv/Scripts/python.exe", HERE + "/spread.py", WORK + "/%s_arm.png" % set_] + a, check=True)


def _keep(geo, want):
    g = Geo()
    g.v = geo.v
    for i, f in enumerate(geo.f):
        if want(geo.m[i]):
            g.f.append(f)
            g.m.append(geo.m[i])
            g.a.append(geo.a[i])
            g.w.append(geo.w[i])
            g.n.append(geo.n[i])
    return g.clean(0) if g.f else g


def _without(geo, names):
    return _keep(geo, lambda m: m not in names)


def _only(geo, names):
    return _keep(geo, lambda m: m in names)


# ---------------------------------------------------------------- files

def _merged(p):
    """All parts of a prop as one mesh in the prop's own space, with only the atlas map left."""
    out = []
    for q in p.parts:
        pieces = [q.ob] if q.ob else []
        if getattr(q, "glass", None) is not None and q.glass.f:
            g = to_object(p.id + "_glass", q.glass, {a: b for a, b in q.maps.items() if a in GLASS})
            g.data.uv_layers["label"].name = "atlas"
            pieces.append(g)
        for o in pieces:
            for m in q.at:
                d = o.copy()
                d.data = o.data.copy()
                bpy.context.scene.collection.objects.link(d)
                d.matrix_world = Matrix.Identity(4)
                M = Matrix([list(r) for r in m])
                nr = np.empty(len(d.data.loops) * 3)
                d.data.corner_normals.foreach_get("vector", nr)
                d.data.transform(M)
                R3 = np.linalg.inv(np.asarray(M)[:3, :3]).T
                nr = unit(nr.reshape(-1, 3) @ R3.T)
                if M.determinant() < 0:
                    raise ValueError("mirrored part in " + p.id)
                d.data.normals_split_custom_set([tuple(x) for x in nr])
                for l in [l.name for l in d.data.uv_layers if l.name != "atlas"]:
                    d.data.uv_layers.remove(d.data.uv_layers[l])
                out.append(d)
    _select(out)
    if len(out) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    return ob


def _write(set_, p, glow):
    ob = _merged(p)
    me = ob.data
    keep = [m.name.split(".")[0] if m.name.split(".")[0] in GLASS else None for m in me.materials]
    mi = np.empty(len(me.polygons), int)
    me.polygons.foreach_get("material_index", mi)
    names = [set_] + [g for g in dict.fromkeys(keep) if g]
    new = np.array([names.index(keep[i]) if keep[i] else 0 for i in range(len(keep))])[mi]
    used = sorted(set(new.tolist()))
    me.materials.clear()
    for i in used:
        n = room_name(names[i])
        me.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
    me.polygons.foreach_set("material_index", [used.index(i) for i in new])
    me.update()
    if me.validate():
        print("MENDED", p.id, flush=True)
    ob.name = me.name = p.id
    lo, hi = bounds(ob)
    path = "%s/%s.glb" % (OUT, p.id)
    _select([ob])
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_image_format="NONE", export_materials="EXPORT",
                              export_vertex_color="NONE", export_normals=True, export_tangents=False, export_animations=False, export_extras=False)
    textures(path, set_, glow)
    tris = sum(q.loop_total - 2 for q in me.polygons)               # see-through and glowing parts still have quads here
    size = [round(float(hi[0] - lo[0]), 3), round(float(hi[2] - lo[2]), 3), round(float(hi[1] - lo[1]), 3)]
    mid = [round(float(hi[0] + lo[0]) / 2, 3) + 0.0, round(float(hi[2] + lo[2]) / 2, 3) + 0.0, round(float(-(hi[1] + lo[1]) / 2), 3) + 0.0]
    print("PROP %-24s %5d tris  %s" % (p.id, tris, size), flush=True)
    bpy.data.objects.remove(ob)
    d = {"id": p.id, "mount": "hangs" if p.hang else "stands", "size": size, "middle": mid, "tris": tris, "set": set_, "about": p.about}
    d.update(p.extra)
    return d


def textures(path, set_, glow):
    """Points the materials of a .glb at the pictures next to it."""
    b = open(path, "rb").read()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    rest = b[20 + n:]
    kinds = ["diff", "arm", "nor"] + (["emit"] if glow else [])
    j["images"] = [{"uri": "%s_%s.jpg" % (set_, q), "name": "%s_%s" % (set_, q), "mimeType": "image/jpeg"} for q in kinds]
    j["samplers"] = [{"magFilter": 9729, "minFilter": 9987}]
    j["textures"] = [{"sampler": 0, "source": i} for i in range(len(kinds))]
    ext = set()
    has = False
    for m in j.get("materials", []):
        n_ = m["name"] if m["name"] in GLASS else m["name"][5:]
        for q in list(m):
            if q not in ("name",):
                del m[q]
        if n_ in GLASS:
            g = GLASS[n_]
            m["pbrMetallicRoughness"] = {"baseColorFactor": [round(c, 4) for c in g["col"]] + [g["alpha"]], "roughnessFactor": g["rough"], "metallicFactor": g["metal"]}
            if g["alpha"] < 1.0:
                m["alphaMode"] = "BLEND"
            m["doubleSided"] = g["double"]
            if g.get("glow"):
                m["emissiveFactor"] = [round(c, 4) for c in g["col"]]
                m["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": g["glow"]}}
                ext.add("KHR_materials_emissive_strength")
        else:
            has = True
            m["pbrMetallicRoughness"] = {"baseColorTexture": {"index": 0}, "metallicRoughnessTexture": {"index": 1}}
            m["occlusionTexture"] = {"index": 1}
            m["normalTexture"] = {"index": 2}
            if glow:
                m["emissiveTexture"] = {"index": 3}
                m["emissiveFactor"] = [1.0, 1.0, 1.0]
    if not has:
        for q in ("images", "samplers", "textures"):
            del j[q]
    if ext:
        j["extensionsUsed"] = sorted(ext)
    s = json.dumps(j, separators=(",", ":")).encode()
    s += b" " * (-len(s) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(s) + len(rest)) + struct.pack("<II", len(s), 0x4E4F534A) + s + rest
    with open(path + ".part", "wb") as f:
        f.write(out)
    os.replace(path + ".part", path)


ABOUT = ("The small things in the Room. One .glb each, metres, in the game's axes: x right, y up, the front looks to -z (Blender: +Y). "
         "mount 'stands': origin on the surface under its middle; 'hangs': origin on the wall it hangs on, at its middle. "
         "size: width, height, depth. middle: middle of its bounds seen from the origin. Things of one set share the pictures <set>_diff/_arm/_nor(.jpg). "
         "Points (tip, grip, ...) are in the prop's own space.")


def note(lst):
    """Merges props into props.json, in the order of the wish list."""
    f = OUT + "/props.json"
    d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {"props": []}
    d = {"about": ABOUT, "props": d["props"]}
    have = {q["id"]: i for i, q in enumerate(d["props"])}
    for q in lst:
        if q["id"] in have:
            d["props"][have[q["id"]]] = q
        else:
            d["props"].append(q)
    with open(f + ".part", "w", encoding="utf-8", newline="\n") as h:
        h.write('{\n "about": %s,\n "props": [\n' % json.dumps(ABOUT, ensure_ascii=False))
        h.write(",\n".join("  " + json.dumps(q, ensure_ascii=False) for q in d["props"]))
        h.write("\n ]\n}\n")
    os.replace(f + ".part", f)


def game(p):
    """A point in Blender's axes to the game's."""
    return [round(float(p[0]), 4) + 0.0, round(float(p[2]), 4) + 0.0, round(float(-p[1]), 4) + 0.0]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    GLASS.clear()


def argv():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return [q for q in a if not q.startswith("--")], {q for q in a if q.startswith("--")}
