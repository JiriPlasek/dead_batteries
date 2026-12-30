"""Blister pack: a printed card that has hung on its peg too long, a clear bubble, room for one useless thing.

Nodes: card (print and staples), bubble (clear plastic and its sticker), slot (empty, middle of the bubble).
Stands on its lower edge, print to +Y. One "millimetre" of the artwork (blister_paint.py) is a centimetre here.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
import texkit as tk  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402
from blister_paint_layout import BACK, BOARD, CH, CW, FRONT, SIZE, STICK  # noqa: E402

TMP = tk.TMP + "/blister"
THICK = 0.014
BX, BY, BW, BH, DEEP = 55.0, 91.0, 80.0, 82.0, 0.340        # bubble on the card, in the units of the artwork; depth in metres
FOLDS = [((0.0, 0.875 * CH), (0.150 * CW, CH), 0.40), ((0.80 * CW, 0.0), (CW, 0.10 * CH), -0.55)]      # bent corners: line, slope


def lie(x, y):
    """How far the card stands off its plane at a point of the artwork, in metres."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    q, w = (x - CW / 2) / (CW / 2), (y - CH / 2) / (CH / 2)
    d = -0.050 * q ** 2 + 0.030 * w ** 2 - 0.016 * q * w + 0.007 * np.sin(q * 3.1 + 1) * np.cos(w * 2.7)
    for (a, b, s) in FOLDS:
        a, b = np.array(a), np.array(b)
        t = b - a
        n = np.array((-t[1], t[0])) / np.linalg.norm(t)
        c = np.array((0.0, CH)) if s > 0 else np.array((CW, 0.0))
        if (c - a) @ n < 0:
            n = -n
        d = d + np.clip((x - a[0]) * n[0] + (y - a[1]) * n[1], 0, None) * 0.01 * s
    return d


def world(x, y, h=0.0):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return np.stack([-(x - CW / 2) * 0.01, lie(x, y) + h, (CH - y) * 0.01], -1)


def outline():
    o = rrect(CW, CH, 5.8, 4) + (CW / 2, CH / 2)
    p = []
    for i in range(len(o)):
        a, b = o[i], o[(i + 1) % len(o)]
        n = max(1, int(np.linalg.norm(b - a) / 13))
        p += [a + (b - a) * j / n for j in range(n)]
    return np.array(p)


def peg():
    """The hole every shop card has: a slot with a round middle."""
    cx, cy, hl, hh, r = CW / 2, 7.6, 9.0, 1.7, 3.0
    p = []
    a0 = math.asin(hh / r)
    p += [(cx + hl - hh + hh * math.cos(t), cy + hh * math.sin(t)) for t in np.linspace(-PI / 2, PI / 2, 5)]
    p += [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(a0, PI - a0, 6)]
    p += [(cx - hl + hh + hh * math.cos(t), cy + hh * math.sin(t)) for t in np.linspace(PI / 2, 3 * PI / 2, 5)]
    p += [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(PI + a0, TAU - a0, 6)]
    return np.array(p)


class Mesh:
    """Loose triangles and quads with their own uv and normals."""

    def __init__(self):
        self.v, self.f, self.uv, self.n, self.m = [], [], [], [], []

    def face(self, p, uv, n, m):
        o = len(self.v)
        self.v += [tuple(q) for q in p]
        self.f.append(tuple(range(o, o + len(p))))
        self.uv += [tuple(q) for q in uv]
        self.n += [tuple(unit(np.asarray(q, float))) for q in n]
        self.m.append(m)

    def object(self, name, mats):
        me = bpy.data.meshes.new(name)
        key, idx, vs = {}, [], []
        for p in self.v:
            q = tuple(np.round(p, 5))
            if q not in key:
                key[q] = len(vs)
                vs.append(tuple(float(c) for c in p))
            idx.append(key[q])
        me.from_pydata(vs, [], [tuple(idx[i] for i in f) for f in self.f])
        me.polygons.foreach_set("use_smooth", [True] * len(self.f))
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.m)
        ul = me.uv_layers.new(name="UVMap")
        ul.data.foreach_set("uv", [float(c) for p in self.uv for c in p])
        me.normals_split_custom_set(self.n)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def place_uv(rect, u, v):
    """0..1 inside a part of the atlas (v down) to texture coordinates."""
    x, y, w, h = rect
    return (x + u * w) / SIZE, 1 - (y + v * h) / SIZE


def card(ms):
    o, hole = outline(), peg()
    pts, edges = [], []
    for loop in (o, hole):
        k0 = len(pts)
        pts += [tuple(p) for p in loop]
        edges += [(k0 + i, k0 + (i + 1) % len(loop)) for i in range(len(loop))]
    far = lambda p, r: all(math.hypot(p[0] - q[0], p[1] - q[1]) > r for q in pts)      # noqa: E731
    for a, b, _ in FOLDS:
        for t in np.linspace(0.04, 0.96, 4):
            p = tuple(np.array(a) + (np.array(b) - np.array(a)) * t)
            if far(p, 1.5):
                pts.append(p)
    for y in np.linspace(14, CH - 12, 9):
        for x in np.linspace(12, CW - 12, 7):
            if far((x, y), 6):
                pts.append((x, y))
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 1, 1e-6)
    P = np.array([(q[0], q[1]) for q in v])
    c = P[[list(t) for t in f]].mean(1)
    hx, hy = CW / 2, 7.6

    def in_hole(q):
        x, y = abs(q[0] - hx), abs(q[1] - hy)
        return math.hypot(x, y) < 2.95 or (x < 7.3 and y < 1.69) or math.hypot(x - 7.3, y) < 1.66
    F = []
    for t, m in zip(f, c):
        if in_hole(m):
            continue
        A, B, C = P[list(t)]
        # seen from the front x runs right and y down, so clockwise there is what faces the viewer here
        F.append(tuple(t) if (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]) < 0 else tuple(t)[::-1])
    e = 0.05
    n0 = np.cross(world(P[:, 0] + e, P[:, 1]) - world(P[:, 0] - e, P[:, 1]), world(P[:, 0], P[:, 1] + e) - world(P[:, 0], P[:, 1] - e))
    n0 = n0 / np.linalg.norm(n0, axis=1)[:, None]
    if n0[:, 1].mean() < 0:
        n0 = -n0
    fr, bk = world(P[:, 0], P[:, 1], THICK / 2), world(P[:, 0], P[:, 1], -THICK / 2)
    for t in F:
        t = list(t)
        ms.face(fr[t], [place_uv(FRONT, P[i, 0] / CW, P[i, 1] / CH) for i in t], n0[t], 0)
        t = t[::-1]
        ms.face(bk[t], [place_uv(BACK, 1 - P[i, 0] / CW, P[i, 1] / CH) for i in t], -n0[t], 0)
    # the grey edge of the board
    for loop, s in ((o, 1), (hole, -1)):
        n = len(loop)
        run = 0.0
        for i in range(n):
            a, b = loop[i], loop[(i + 1) % n]
            d = b - a
            out = np.array((-(d[1]) * -0.01, 0, -d[0] * -0.01))
            # x is mirrored in the world, z climbs as y falls
            out = np.array((-(d[1]), 0.0, d[0])) * s
            L = np.linalg.norm(d)
            q = [world(*a, THICK / 2), world(*b, THICK / 2), world(*b, -THICK / 2), world(*a, -THICK / 2)]
            u0, u1 = (run % 40) / 40, (run % 40 + L) / 80
            fn = np.cross(np.array(q[1]) - q[0], np.array(q[3]) - q[0])
            if fn @ out < 0:
                q = q[::-1]
            ms.face(q, [place_uv(BOARD, u0 * 0.5, 0.1), place_uv(BOARD, u1, 0.1), place_uv(BOARD, u1, 0.2), place_uv(BOARD, u0 * 0.5, 0.2)], [out] * 4, 0)
            run += L


def staples(ms):
    for x, y, a in ((29, 47.9, 4), (81, 47.8, -7), (24, 134.2, -3), (86, 134.4, 8)):
        p = [(-1, -3.6, 0.0), (-1, -3.2, 0.013), (-1, 3.2, 0.013), (-1, 3.6, 0.0)]
        c, s = math.cos(rad(a)), math.sin(rad(a))
        q = [world(x + p_[1] * c, y + p_[1] * s, THICK / 2 + p_[2]) for p_ in p]
        g = tube([tuple(v) for v in q], 0.0062, 4, mat="chrome", ang=40, up=(0, 0, 1))
        fn, _ = g.normals()
        for f, n in zip(g.f, fn):
            ms.face(g.v[list(f)], [(0, 0)] * len(f), [n] * len(f), 1)


RINGS = [(3.6, 0.003), (0.8, 0.006), (0.0, 0.016), (-1.2, 0.10), (-2.6, 0.262), (-4.0, 0.306), (-6.6, 0.332), (-10.5, DEEP)]      # inset, height


def bubble(ms):
    seg = 5
    secs, us = [], None
    for i, (o, h) in enumerate(RINGS):
        r = np.asarray(rrect(BW + 2 * o, BH + 2 * o, max(9.0 + o, 2.5), seg)) + (BX, BY)
        # longer sides get points of their own so that the foot follows the card
        q = []
        n = len(r)
        for j in range(n):
            a, b = r[j], r[(j + 1) % n]
            m = 4 if (j + 1) % (seg + 1) == 0 else 1
            q += [a + (b - a) * t / m for t in range(m)]
        q = np.array(q)
        base = lie(q[:, 0], q[:, 1])
        flat_ = -0.012
        k_ = smoothstep(0.02, 0.24, h)
        p = np.stack([-(q[:, 0] - CW / 2) * 0.01, base * (1 - k_) + flat_ * k_ + THICK / 2 + h, (CH - q[:, 1]) * 0.01], -1)
        secs.append(p)
        if i == 2:
            d = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1)
            us = np.r_[0, np.cumsum(d)] / d.sum()
    # somebody leaned on one corner
    hit = np.array((-0.335, DEEP - 0.01, 0.955))
    S = []
    for p in secs:
        w = np.exp(-(np.linalg.norm(p - hit, axis=1) / 0.105) ** 2)
        S.append(p + w[:, None] * np.array((0.040, -0.075, -0.045)))
    n = len(S[0])
    fn = {}
    V = np.array(S)
    acc = np.zeros_like(V)
    quads = []
    for i in range(len(S) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            q = [(i, j), (i, j2), (i + 1, j2), (i + 1, j)]
            a = np.cross(V[q[2]] - V[q[0]], V[q[3]] - V[q[1]])
            c = np.mean([V[t] for t in q], 0) - np.array((0, 0.10, 0.59))
            if a @ c < 0:
                q, a = q[::-1], -a
            quads.append((q, a))
            for t in q:
                acc[t] += a
    acc[-1] += np.array((0, 1.0, 0)) * np.linalg.norm(acc[-1], axis=1)[:, None] * 1.5
    N_ = acc / np.linalg.norm(acc, axis=2)[..., None]
    rows = len(S) - 1
    for q, a in quads:
        uv = []
        js = [t[1] for t in q]
        wrap = max(js) == n - 1 and min(js) == 0
        for i, j in q:
            u = us[n] if wrap and j == 0 else us[j]
            uv.append((u * 0.998 + 0.001, 0.004 + 0.492 * i / rows))
        ms.face([V[t] for t in q], uv, [N_[t] for t in q], 0)
    # front, a little domed
    top = V[-1]
    mid = top.mean(0) + (0, 0.010, 0)
    lo, hi = top.min(0), top.max(0)
    fuv = lambda p: ((hi[0] - p[0]) / (hi[0] - lo[0]) * 0.98 + 0.01, 0.51 + 0.48 * (p[2] - lo[2]) / (hi[2] - lo[2]))      # noqa: E731
    inner = mid + (top - mid) * 0.55 + (0, 0.004, 0)
    for j in range(n):
        j2 = (j + 1) % n
        for p, nn in (([top[j], top[j2], inner[j2], inner[j]], [N_[-1][j], N_[-1][j2], (0, 1, 0), (0, 1, 0)]), ([inner[j], inner[j2], mid], [(0, 1, 0)] * 3)):
            a = np.cross(np.array(p[1]) - p[0], np.array(p[2]) - p[0])
            if a[1] < 0:
                p, nn = p[::-1], nn[::-1]
            ms.face(p, [fuv(q) for q in p], nn, 0)
    # sticker on the front, not quite straight
    a = rad(-7)
    c = np.array((0.148, DEEP + THICK / 2 + 0.0035, 0.392))
    w, h = 0.128, 0.080
    pts = []
    for su, sv in ((0, 1), (1, 1), (1, 0), (0, 0)):
        x, z = -(su - 0.5) * 2 * w, (0.5 - sv) * 2 * h
        pts.append((c + (x * math.cos(a) - z * math.sin(a), 0, x * math.sin(a) + z * math.cos(a)), place_uv(STICK, 0.004 + su * 0.992, 0.006 + sv * 0.988)))
    p = [q[0] for q in pts]
    uv = [q[1] for q in pts]
    if np.cross(np.array(p[1]) - p[0], np.array(p[2]) - p[0])[1] < 0:
        p, uv = p[::-1], uv[::-1]
    ms.face(p, uv, [(0, 1, 0)] * 4, 1)


def clear():
    """Its own name on purpose: the game's `glass` is black."""
    m = bpy.data.materials.new("bubble")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    p = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    t = N.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(TMP + "/bubble.png")
    t.image.name = "bubble"
    L.new(t.outputs[0], p.inputs["Base Color"])
    L.new(t.outputs[1], p.inputs["Alpha"])
    p.inputs["Roughness"].default_value = 0.07
    p.inputs["Metallic"].default_value = 0.0
    m.surface_render_method = "BLENDED"
    return m


def plain(name):
    c, metal, r = k.PREVIEW[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*c[:3], 1)
    p.inputs["Metallic"].default_value, p.inputs["Roughness"].default_value = metal, r
    m.use_backface_culling = True
    return m


if __name__ == "__main__":
    gk.reset()
    os.makedirs(TMP, exist_ok=True)
    tk.paint("blister_paint.py", TMP)
    printed = tk.pbr("blister", TMP, emit=False)
    a, b = Mesh(), Mesh()
    card(a)
    staples(a)
    bubble(b)
    obs = [a.object("card", [printed, plain("chrome")]), b.object("bubble", [clear(), printed])]
    low = min(v[2] for v in a.v)
    slot = bpy.data.objects.new("slot", None)
    slot.empty_display_size = 0.1
    slot.location = (0, 0.160, (CH - BY) * 0.01)
    bpy.context.scene.collection.objects.link(slot)
    path = os.path.join(k.OUT_PICKUPS if "draft" not in sys.argv else TMP, "blister_pack.glb")
    tk.export(obs + [slot], path)
    for o in obs:
        v = np.array([p.co for p in o.data.vertices])
        print("PACK %-8s %5d tris  x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f" % (o.name, k.tri_count(o), *np.stack([v.min(0), v.max(0)], 1).ravel()))
    print("PACK low %.4f  %d KB" % (low, os.path.getsize(path) // 1024))
