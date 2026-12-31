"""Kit for Act 3, "The Floor": things from under a table, 64 times their size. Builds on the structures' kit and only adds to it.

Metres of the game, Z up, front +Y in Blender = -Z in Godot. Everything one drives up rises toward +Y.
A Piece has the visible Geo `v`, the collision Geo `c`, nodes that move, and joints. Env GREY=1 leaves the finish out: one plain
colour per kind of stuff, but the driving surface, the collision and the nodes are already the final ones.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.abspath(os.path.join(HERE, "..", "structures")))
import atlas          # noqa: E402
import kit          # noqa: E402
import lines        # noqa: E402
import mats         # noqa: E402
import ride         # noqa: E402
from kit import Vector, lerp, linspace, rad          # noqa: E402,F401
from lines import mm          # noqa: E402,F401
from ride import Fr          # noqa: E402,F401

OUT = os.environ.get("FLOOR_OUT") or os.path.join(kit.ROOT, "game", "assets", "structures", "floor")
SHOTS = os.path.join(kit.ROOT, "shots", "floor")
kit.OUT, kit.SHOTS = OUT, SHOTS
kit.MATERIALS.update(mats.STANDIN)
kit.MATERIALS.update(mats.FLOOR)
GREY = os.environ.get("GREY") == "1"
TAU = math.tau
UP = Vector((0, 0, 1))


def M(name):
    """Name of a material: floor_<name>, or its plain stand-in as long as the finish is missing."""
    if GREY:
        return mats.GREY.get(name.split(":")[0], "floor_grey")
    return "floor_" + name


class Piece(kit.Structure):
    def __init__(s, name, seed=7, **o):
        o = dict(dict(reach=4.0, rays=32, rise=0.7, grime=0.45), **o)
        super().__init__(name, seed, **o)
        s.joints = {}
        s.empties = []

    def mark(s, name, at, d=None):
        """A place the game can ask for: an empty node. "lamp_<n>_<kind>" is a lamp for maps/lamps.gd; d = where its -Z looks in the game."""
        s.empties.append((name, Vector(at), Vector(d) if d else None))

    def moving(s, name, origin, seed=3):
        """A part that moves about its own origin, with its own collision. Build both in world coordinates."""
        v = s.node(name, origin, seed)
        c = kit.Geo(name + "_col", seed, col=True)
        s.extra.append((c, origin))
        return v, c

    def joint(s, name, at, out):
        """Where the next piece of track begins: point on the running surface in the middle, direction out of this piece."""
        s.joints[name] = {"at": kit.godot(at), "out": kit.godot(out)}

    def finish(s):
        s.extra = [(g, o) for g, o in s.extra if g.F]
        seen = [s.v] + [g for g, _ in s.extra if not g.iscol]
        bv = daylight(seen)
        obs = [kit.mesh_object(s.v, blockers=bv, **s.opts)] if s.v.F else []
        for g, o in s.extra:
            obs.append(kit.mesh_object(g, origin=o) if g.iscol else kit.mesh_object(g, origin=o, blockers=bv, **s.opts))
        if s.c.F:
            obs.append(kit.mesh_object(s.c))
        path = kit.export(s.name, obs + [empty(*e) for e in s.empties])
        P = kit.np.array([q for g in seen for q in g.P])
        rep = {"id": s.name, "tris": {o.name: kit.tris(o) for o in obs}, "min": [round(float(q), 2) for q in P.min(0)], "max": [round(float(q), 2) for q in P.max(0)],
               "materials": sorted({m for g in seen for m in g.mats}), "col_open_edges": {o.name: kit.open_edges(o) for o in obs if o.name.endswith("_col")},
               "kb": os.path.getsize(path) // 1024}
        if s.empties:
            rep["marks"] = {n: kit.godot(q) for n, q, _ in s.empties}
        print("BUILT", json.dumps(rep))
        if os.environ.get("KIT_PROFILE"):
            from collections import Counter
            n = Counter()
            for g in seen:
                for f, m in zip(g.F, g.FM):
                    n[g.mats[m]] += len(f) - 2
            print("PROFILE", dict(n.most_common(14)))
        if s.joints:
            p = os.path.join(OUT, "joints.json")
            d = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
            d["_about"] = ("Where pieces of the toy track join: point in the middle of the running surface and direction out of the piece, Godot axes, metres. "
                           "Two joints fit when the points meet and the directions are opposite. Leads (cable_*, plug, dock, socket_strip) in the same way: "
                           "the point is the middle of the lead, 0.3 m above the floor.")
            d[s.name] = s.joints
            kit.write_json("joints", {k: d[k] for k in sorted(d)})
        return rep


def daylight(geos):
    """What keeps the light away for the dirt in the corners: everything but glass."""
    P, F = [], []
    for g in geos:
        k = len(P)
        P += g.P
        F += [tuple(i + k for i in f) for f, m in zip(g.F, g.FM) if "glass" not in g.mats[m]]
    return kit.BVHTree.FromPolygons([Vector(p) for p in P], F, epsilon=0.0) if F else kit._bvh(geos)


def empty(name, at, d=None):
    e = kit.bpy.data.objects.new(name, None)
    kit.bpy.context.scene.collection.objects.link(e)
    m = kit.Matrix.Translation(at)
    if d is not None:          # exported with Y up, a node's -Z in the game is its +Y here
        m = m @ d.to_track_quat("Y", "Z" if abs(d.normalized().z) < 0.99 else "X").to_matrix().to_4x4()
    e.matrix_world = m
    return e


# ---------------------------------------------------------------- frames and lofts

def frames(line, step=1.0, max_deg=3.0, x=0.0, y0=0.0, z0=0.0, rz=0.0, cut=None):
    """Frames along one of the profiles in lines.py, laid along +Y (or turned by rz degrees), closer together where it bends."""
    S = line.S
    s, out = 0.0, [0.0]
    lo, hi = cut or (0.0, S)
    s = lo
    out = [lo]
    while s < hi - 1e-6:
        k = abs(line.kap(min(S, s + step * 0.5)))
        d = min(step, rad(max_deg) / k if k > 1e-5 else step)
        s = min(hi, s + max(d, 0.12))
        if hi - s < 0.3 * step:
            s = hi
        out.append(s)
    c, d = math.cos(rad(rz)), math.sin(rad(rz))
    fr = []
    for s in out:
        y, z, a = line.at(s)
        y += y0
        t, n = (0.0, math.cos(a)), (0.0, -math.sin(a))
        fr.append(Fr((x - y * d, y * c, z + z0), (-t[1] * d, t[1] * c, math.sin(a)), (-n[1] * d, n[1] * c, math.cos(a)), s))
    return fr


def moved(fr, h):
    """The same way, h above it."""
    out = [Fr(f.at(0, h), f.t, f.n, f.s) for f in fr]
    return out


def nose(fr, r=0.25, n=5):
    """Frames that round off beyond the last edge: (frame, how far the surface has dropped)."""
    f = fr[-1]
    return [(Fr(f.p + f.t * r * math.sin(rad(90 * i / n)), f.t, f.n, f.s + r * math.sin(rad(90 * i / n))), r * (1 - math.cos(rad(90 * i / n)))) for i in range(1, n + 1)]


def loft(g, fr, sec, mat="floor_grey", caps=(True, True), smooth=True, wear=0.0, uv=None, dirt=1.0, capmat=None, b=None, skip=None, capuv=None):
    """A closed section pushed along frames. sec(i, frame) gives its points (to the right, up), counter-clockwise as seen by somebody
    who looks along the way, always the same number. mat, wear: a value or f(j) for the piece from point j to the next.
    uv(frame, point, piece of the section) replaces the way round / along in metres. skip(i, j) leaves faces out."""
    S = [sec(i, f) for i, f in enumerate(fr)]
    R = [[f.at(w, h) for w, h in q] for f, q in zip(fr, S)]
    K, m = len(S[0]), len(fr)
    per = []
    for q in S:
        a = [0.0]
        for j in range(K):
            p0, p1 = q[j], q[(j + 1) % K]
            a.append(a[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        per.append(a)
    # the same number at the same point all along: measure from the middle of the way round, so that a widening piece stays straight
    mid = [q[K // 2] for q in per]
    acc = [0.0]
    for i in range(1, m):
        acc.append(acc[-1] + (fr[i].p - fr[i - 1].p).length)
    fm = mat if callable(mat) else (lambda j: mat)
    fw = wear if callable(wear) else (lambda j: wear)

    def U(i, j, f):
        return uv(i, j, f) if uv else (per[i][j] - mid[i], acc[i])
    with (g.part(b=b) if b is not None else g._auto()):
        ox, oy = (0.0, 0.0) if uv else g._uvo
        for i in range(m - 1):
            for j in range(K):
                if skip and skip(i, j):
                    continue
                k = (j + 1) % K
                p = [R[i][k], R[i][j], R[i + 1][j], R[i + 1][k]]
                q = [U(i, j + 1, j), U(i, j, j), U(i + 1, j, j), U(i + 1, j + 1, j)]
                q = [(a + ox, c + oy) for a, c in q]
                w = fw(j)
                g.face([p[0], p[1], p[2]], fm(j), q[:3], wear=w, smooth=smooth, dirt=dirt)
                g.face([p[0], p[2], p[3]], fm(j), [q[0], q[2], q[3]], wear=w, smooth=smooth, dirt=dirt)
        for on, i, sg in ((caps[0], 0, 1), (caps[1], m - 1, -1)):
            if not on:
                continue
            P, T = kit.triangulate(kit.ccw(S[i]))
            f = fr[i]
            for t in T:
                q = [P[k] for k in t]
                if sg < 0:
                    q.reverse()
                g.face([f.at(*a) for a in q], capmat or fm(0), [capuv(*a) if capuv else (a[0], a[1]) for a in q], wear=0.4, dirt=dirt)
    return R


def solid(c, fr, sec, n=0.25, back=True):
    """Collision of a loft whose last edge hangs in the air: the edge is rounded, because a square one catches the belly of a car.
    sec(i, frame, drop) lowers the surface by drop."""
    ex = nose(fr, n) if n else []
    al = list(fr) + [f for f, _ in ex]
    dr = [0.0] * len(fr) + [d for _, d in ex]
    m = len(fr)
    return loft(c, al, lambda i, f: sec(min(i, m - 1), fr[min(i, m - 1)], dr[i]), caps=(back, True))


def band(half, t, ws=None, r=None, seg=2, under=1, drop=0.0, shape=None):
    """Section of a flat band: surface at 0 (or shape(w)), thickness t, rounded edges. ws = numbers across, or a list of offsets.
    The number of points depends only on ws, seg and under, never on the sizes."""
    r = min(t / 2, 0.12) if r is None else min(r, t / 2)
    h = shape or (lambda w: 0.0)
    if ws is None or isinstance(ws, int):
        ws = linspace(-half + r, half - r, (ws or 1) + 1)
    e = half - r
    out = [(w, h(w) - t) for w in linspace(-e, e, under + 1)]
    q = [(math.sin(rad(90 * i / seg)), 1 - math.cos(rad(90 * i / seg))) for i in range(1, seg + 1)] if seg else []
    lift = max(-t + 2 * r, -drop)          # the upper corner sinks with the surface
    edge = [(r * a, -t + r * b) for a, b in q] + [(r * a, lift - r * b) for a, b in reversed(q)]
    out += [(e + a, h(e) + b) for a, b in edge]
    out += [(w, h(w) - drop) for w in reversed(ws)]
    out += [(-e - a, h(-e) + b) for a, b in reversed(edge)]
    return out


def wedge(c, f, half, t, run=1.1, base=0.0):
    """Collision only: a gentle way up onto the edge of something t thick that lies on the floor, or on something `base` high.
    f = its first frame, looking inward."""
    p, d, b = Vector(f.p), Vector((f.t.x, f.t.y, 0)).normalized(), Vector((f.b.x, f.b.y, 0)).normalized()
    top = f.p.z
    p.z = 0.0
    z = base - 0.04
    prof = [(-run, z), (0.5, z), (0.5, top), (0.0, top)]
    A = [p + b * -half + d * y + UP * h for y, h in prof]
    B = [p + b * half + d * y + UP * h for y, h in prof]
    mid = (sum(A, Vector()) + sum(B, Vector())) / 8
    with c.part():
        k = len(prof)
        for i in range(k):
            j = (i + 1) % k
            q = [A[i], A[j], B[j], B[i]]
            c.face(q, smooth=True, out=sum(q, Vector()) / 4 - mid)
        c.face(A, out=-b)
        c.face(B, out=b)


def back(f):
    """The same frame, looking the other way."""
    return Fr(f.p, -f.t, f.n, f.s)


def tablet(g, outline, z0, z1, r=0.3, rb=None, seg=3, mat="floor_grey", top=None, bottom=None, holes=(), step=None, wear=1.0, z=None, dirt=1.0,
           sides=None, topuv=None, faces="tbs", edge=1.2, vstep=None, smooth=True, seed=1, suv=None):
    """Flat body with a rounded edge above (radius r) and below (rb). z(x, y) adds to the height of the top. Collision: one chamfer.
    suv(way round, way up) replaces the metres on the sides."""
    rb = r if rb is None else rb
    if g.iscol:
        seg, step, edge = min(seg, 2), (step if z else None), edge
    O = kit.dens(kit.ccw(outline), edge)
    q = [(1 - math.cos(rad(90 * i / seg)), 1 - math.sin(rad(90 * i / seg))) for i in range(seg + 1)] if r > 0 else [(0.0, 0.0)]
    rings = []                      # (inward, height, wear)
    if rb > 0:
        rings += [(rb * b, z0 + rb * a, 1.0) for a, b in reversed([(a, b) for b, a in q])][::1]
    else:
        rings += [(0.0, z0, 0.3)]
    zs = kit.cuts(z0 + max(rb, 0), z1 - max(r, 0), vstep)
    rings += [(0.0, h, 0.0) for h in zs[1:-1]]
    if r > 0:
        rings += [(r * a, z1 - r * b, 1.0) for a, b in q]
    else:
        rings += [(0.0, z1, 0.3)]
    rings = [k for i, k in enumerate(rings) if i == 0 or abs(k[0] - rings[i - 1][0]) + abs(k[1] - rings[i - 1][1]) > 1e-5]
    L = [kit.offset(O, d) if d > 1e-6 else list(O) for d, _, _ in rings]
    n = len(O)
    per = [0.0]
    for i in range(n):
        a, b = O[i], O[(i + 1) % n]
        per.append(per[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    zz = z or (lambda x, y: 0.0)
    sm = sides or mat

    def P(k, i):
        x, y = L[k][i % n]
        h = rings[k][1]
        f = (h - z0) / max(1e-6, z1 - z0)
        return (x, y, h + zz(x, y) * (f if z else 0))
    with g._auto():
        ox, oy = g._uvo
        if "s" in faces:
            acc = 0.0
            for k in range(len(rings) - 1):
                d = math.hypot(rings[k + 1][0] - rings[k][0], rings[k + 1][1] - rings[k][1])
                w0, w1 = rings[k][2] * wear, rings[k + 1][2] * wear
                edgy = w0 > 0 and w1 > 0
                for i in range(n):
                    q = [(per[i] + ox, acc + oy), (per[i + 1] + ox, acc + oy), (per[i + 1] + ox, acc + d + oy), (per[i] + ox, acc + d + oy)]
                    g.face([P(k, i), P(k, i + 1), P(k + 1, i + 1), P(k + 1, i)], sm, [suv(*e) for e in q] if suv else q,
                           smooth=smooth, wear=0.75 * wear if edgy else 0.0, dirt=dirt)
                acc += d
        if "t" in faces:
            H = [kit.dens(kit.ccw(h), edge) for h in holes]
            g.region(L[-1], H, top or mat, step, height=(lambda x, y: z1 + zz(x, y)), smooth=smooth, uv=topuv, dirt=dirt, seed=seed)
        if "b" in faces:
            g.region(L[0], [], bottom or mat, None, height=lambda x, y: z0, down=True, dirt=dirt)
    return O


def planar(g, i0, m=None, least=0.5):
    """Round things seen from the front: what looks along the axis from face i0 on gets its place on the surface in metres instead of being
    wound round the middle. m = where the axis is local Z, inside the space the faces were built in."""
    if g.iscol:
        return
    inv = (g.M @ m if m is not None else g.M).inverted()
    for f in range(i0, len(g.F)):
        q = [inv @ Vector(g.P[i]) for i in g.F[f]]
        n = kit.newell(q)
        if abs(n[2]) > least * Vector(n).length:
            a, b = g._uvo
            g.FU[f] = tuple((p.x + a, p.y + b) for p in q)


def disc(g, r, z0, z1, at=(0, 0), n=48, bev=0.1, mat="floor_grey", top=None, seg=2, bottom=True, rings=(), wear=0.8):
    """Round flat body: lathe with rounded edges."""
    q = [rad(90 * i / seg) for i in range(seg + 1)]
    pr = [(0.0, z0)] if bottom else []
    pr += [(r - bev + bev * math.sin(a), z0 + bev - bev * math.cos(a)) for a in q]
    pr += [(r - bev + bev * math.cos(a), z1 - bev + bev * math.sin(a)) for a in q]
    k = len(pr)
    pr += [(x, z1) for x in rings] + [(0.0, z1)]
    with g.at(at[0], at[1], 0):
        g.lathe(pr, n, mat, mats=[mat if i < k - 1 else (top or mat) for i in range(len(pr) - 1)], smooth=True,
                wear=[0.0 if i in (0, seg + 1) and bottom else wear if i < k - 1 else 0.0 for i in range(len(pr) - 1)])


def lump(g, fn, us, vs, mat="floor_grey", wear=0.0, z0=-0.05):
    """A hill: height field fn(u, v) -> point, closed below. For collision of things that rise out of the floor."""
    P = [[Vector(fn(u, v)) for v in vs] for u in us]
    n, m = len(us), len(vs)
    with g._auto():
        for i in range(n - 1):
            for j in range(m - 1):
                a, b, c, d = P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]
                g.face([a, b, c], mat, smooth=True, out=UP, wear=wear)
                g.face([a, c, d], mat, smooth=True, out=UP, wear=wear)
        rim = [P[i][0] for i in range(n)] + [P[n - 1][j] for j in range(1, m)] + [P[i][m - 1] for i in range(n - 2, -1, -1)] + [P[0][j] for j in range(m - 2, 0, -1)]
        lo = [Vector((p.x, p.y, z0)) for p in rim]
        k = len(rim)
        mid = sum(lo, Vector()) / k
        for i in range(k):
            a, b = rim[i], rim[(i + 1) % k]
            o = (a + b) / 2 - mid
            g.face([lo[i], lo[(i + 1) % k], b, a], mat, out=(o.x, o.y, 0))
        P2, T = kit.triangulate([(p.x, p.y) for p in lo])
        for t in T:
            g.face([(P2[i][0], P2[i][1], z0) for i in t], mat, out=(0, 0, -1))
    return P


def shade(g, points, amount=0.4, r=1.0):
    for p in points:
        g.stain(p, r, amount)


def check_foot(name, line):
    s, y, z, a = line.end
    print("LINE %s: %.1f long, up %.2f, leaves at %.1f deg, foot R %.1f, crest R %.1f" % (name, s, z, math.degrees(a), *line.tightest()))


# ---------------------------------------------------------------- finish

def wood(band, along, across, k=1.0):
    """Place on the wood sheet: metres along the grain, metres from the upper edge of the band. k squeezes a wide thing into its band."""
    y0, y1 = atlas.WOOD[band]
    return along / 16.0, 1.0 - (y0 + 10 + min(across * k * atlas.WOOD["px"], y1 - y0 - 20)) / 2048.0


def grained(g, i0, axis, lo, hi, top="face", side="side", low="raw", end="raw", off=0.0, k=1.0, m=None, rings=0.05):
    """Lays the sheet of the table's wood on all faces from number i0 on: grain along `axis` (0 or 1), varnish above, growth rings on the sawn
    ends. lo, hi = corners of the timber (in its own space when m turns the world into it)."""
    if g.iscol:
        return
    b = 1 - axis
    mid = (lo[b] + hi[b]) / 2
    for f in range(i0, len(g.F)):
        P = [Vector(g.P[v]) if m is None else m @ Vector(g.P[v]) for v in g.F[f]]
        n = kit.newell(P)
        if n.length < 1e-12:
            continue
        n.normalize()
        if abs(n[axis]) > 0.75:
            uv = [wood(end, (p[b] - mid) * 0.8 + off * 1.7, (hi[2] - p.z) * 1.6 + rings * (p[b] - mid) ** 2 + 0.3) for p in P]
        elif n.z > 0.6:
            uv = [wood(top, p[axis] + off, (p[b] - lo[b]) * k + 0.05) for p in P]
        elif n.z < -0.6:
            uv = [wood(low, p[axis] + off + 5.0, (p[b] - lo[b]) * k * 0.9 + 0.05) for p in P]
        else:
            uv = [wood(side, p[axis] + off + 3.0 * (n[b] > 0), hi[2] - p.z + 0.05) for p in P]
        g.FU[f] = tuple(uv)


def turned(g, i0, a, b, r, band="raw", off=0.0):
    """The same for something round between a and b: grain along it, the seam below."""
    if g.iscol:
        return
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    s = d.cross(UP).normalized()
    u = s.cross(d)
    for f in range(i0, len(g.F)):
        q = [Vector(g.P[v]) - a for v in g.F[f]]
        n = kit.newell([g.P[v] for v in g.F[f]]).normalized()
        if abs(n.dot(d)) > 0.8:
            g.FU[f] = tuple(wood(band, p.dot(s) * 0.4 + off, 1.0 + p.dot(u) * 1.7 + 0.1 * p.dot(s) ** 2) for p in q)
            continue
        w = [math.atan2(p.dot(s), p.dot(u)) + math.pi for p in q]
        if max(w) - min(w) > math.pi:
            w = [k + TAU if k < math.pi else k for k in w]
        g.FU[f] = tuple(wood(band, p.dot(d) + off, 0.05 + k * r) for p, k in zip(q, w))


def patch(g, mat, box, w, h, t=0.02, nx=1, ny=1, wear=0.5, W=2048, H=2048, bend=None, inset=1.0, dirt=1.0):
    """Printed plate or sticker in the local XY plane, middle in the origin, looking up +Z, its writing upright toward +Y.
    box = its place on the sheet in pixels. bend(x, y) lifts it."""
    if g.iscol:
        return
    x0, y0, x1, y1 = box
    x0, y0, x1, y1 = x0 + inset, y0 + inset, x1 - inset, y1 - inset
    f = bend or (lambda x, y: 0.0)

    def P(i, j, dz=0.0):
        a, b = i / nx, j / ny
        x, y = (a - 0.5) * w, (b - 0.5) * h
        return (x, y, t + f(x, y) - dz), atlas.uv(lerp(x0, x1, a), lerp(y1, y0, b), W, H)
    with g._auto():
        for i in range(nx):
            for j in range(ny):
                q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
                g.face([a for a, _ in q], mat, [b for _, b in q], smooth=bool(bend), dirt=dirt)
        if t > 0.004:
            rim = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
            for a, b in zip(rim, rim[1:] + rim[:1]):
                (pa, ua), (pb, ub) = P(*a), P(*b)
                g.face([(pa[0], pa[1], pa[2] - t), (pb[0], pb[1], pb[2] - t), pb, pa], mat, [ua, ub, ub, ua], wear=wear, dirt=dirt)


def screw(g, at, r=0.3, h=0.10, mat="floor_steel", turn=30.0, cross=False, d=(0, 0, 1), dark="floor_black", n=14):
    """Domed screw head with its slot."""
    if g.iscol:
        return
    with g.at(m=kit.Matrix.Translation(at) @ kit.frame(d) @ kit.mat_rot(0, 0, turn)), g.part():
        g.lathe([(r, 0), (r * 0.93, h * 0.55), (r * 0.62, h * 0.92), (0, h)], n, mat, wear=0.5)
        for a in ((0, 90) if cross else (0,)):
            with g.at(0, 0, 0, rz=a):
                g.box(r * (1.1 if cross else 1.7), r * 0.20, h * 0.30, (0, 0, h * 0.86), dark, faces="xXyYZ", wear=0.0)


def hole(g, at, d=(0, 0, 1), r=0.27, torn=False, dark="black"):
    """Where a screw has been, or something to hang things up by: a dark disc, round it a rim (of torn wood when asked for)."""
    if g.iscol:
        return
    n = 12
    with g.at(m=kit.Matrix.Translation(at) @ kit.frame(d)), g.part():
        c = lambda i, q, z: (q * math.cos(TAU * (i % n) / n), q * math.sin(TAU * (i % n) / n), z)          # noqa: E731
        g.face([c(i, r, 0.012) for i in range(n)], M(dark), out=UP)
        if torn:
            R = [r * g.rng.uniform(1.15, 1.9) for _ in range(n)]
            for i in range(n):
                q = [c(i, r, 0.05), c(i, R[i], 0.004), c(i + 1, R[(i + 1) % n], 0.004), c(i + 1, r, 0.05)]
                g.face(q, M("wood"), [wood("torn", p[1] + 3, 1.0 + p[0]) for p in q], out=UP, wear=0.5)


def ribbed(g, r, z0, z1, n=28, depth=0.05, mat="floor_black", top=None, bev=0.06, cap=True, foot=False):
    """Knob with a milled edge, upright round the local origin. foot = closed below as well."""
    ang = [TAU * i / (2 * n) for i in range(2 * n)]
    R = [r if i % 2 else r - depth for i in range(2 * n)]
    with g.part():
        for (za, ka), (zb, kb) in (((z0, 0.0), (z1 - bev, 0.0)), ((z1 - bev, 0.0), (z1, bev))):
            for i in range(2 * n):
                j = (i + 1) % (2 * n)
                q = [((R[k] - o) * math.cos(ang[k]), (R[k] - o) * math.sin(ang[k]), z) for k, o, z in ((i, ka, za), (j, ka, za), (j, kb, zb), (i, kb, zb))]
                g.face(q, mat, [(R[k] * ang[k], z) for k, z in ((i, za), (j if j else 2 * n, za), (j if j else 2 * n, zb), (i, zb))] if False else None,
                       wear=0.8 if ka == 0 and i % 2 else 0.25)
        if cap:
            g.face([((R[i] - bev) * math.cos(ang[i]), (R[i] - bev) * math.sin(ang[i]), z1) for i in range(2 * n)], top or mat)
        if foot:
            g.face([(R[i] * math.cos(ang[i]), R[i] * math.sin(ang[i]), z0) for i in reversed(range(2 * n))], mat)


def cable(g, pts, r=0.16, mat="floor_black", n=7, step=0.8):
    """A lead laid through the given points, softly."""
    P = [Vector(p) for p in pts]
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        k = max(2, int((c - b).length / step))
        for j in range(k):
            t = j / k
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-1])
    g.tube(out, r, n, mat)


def spin(g, prof, n, mat, uvf, wear=0.0, smooth=True, z=None, dirt=1.0, a0=0.0, a1=360.0):
    """Lathe with its own places on a sheet: uvf(share of the way round, number of the point in the profile). z(angle, r) lifts it."""
    full = a1 - a0 > 359.9
    lift = z or (lambda a, r: 0.0)

    def P(i, j):
        a = rad(a0 + (a1 - a0) * (0 if full and i == n else i) / n)
        r, h = prof[j]
        return (r * math.cos(a), r * math.sin(a), h + lift(a, r))
    fw = wear if callable(wear) else (lambda j: wear)
    with g._auto():
        for j in range(len(prof) - 1):
            for i in range(n):
                g.face([P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)], mat, [uvf(i / n, j), uvf((i + 1) / n, j), uvf((i + 1) / n, j + 1), uvf(i / n, j + 1)],
                       smooth=smooth, wear=fw(j), dirt=dirt)


def flat_disc(g, r, z, box, mat, n=64, rings=(1.0, 0.5), hole=0.0, W=2048, H=2048, lift=None):
    """Printed disc seen from above. box = (middle x, middle y, radius) on the sheet."""
    cx, cy, R = box
    pr = [r * k for k in rings] + [hole]
    f = lift or (lambda a, q: 0.0)

    def P(i, q):
        a = TAU * (i % n) / n
        return (q * math.cos(a), q * math.sin(a), z + f(a, q)), atlas.uv(cx + R * q / r * math.cos(a), cy - R * q / r * math.sin(a), W, H)
    with g._auto():
        for q0, q1 in zip(pr, pr[1:]):
            for i in range(n):
                c = [P(i, q0), P(i + 1, q0), P(i + 1, q1), P(i, q1)]
                g.face([a for a, _ in c], mat, [b for _, b in c], smooth=True)


# ---------------------------------------------------------------- things made of corrugated board

def strip(name, along, up, period):
    """Place on one of the strips that run across the sheet of bits: metres along it (repeating after `period`), share of its height."""
    y0, y1 = atlas.BITS[name]
    return along / period, 1.0 - lerp(y1 - 1.5, y0 + 1.5, max(0.0, min(1.0, up))) / 2048.0


def cardboard(g, fr, half, t, ws, top="card", box=None, W=2048, H=2048, wave="ends", under="card", b=None, shape=None, flip=False, skip=None, L=None, s0=0.0, back=None):
    """A sheet of corrugated board along frames, its cut edges showing the waves (at its ends, or at its sides when the ribs run across).
    box = place of a print on its sheet, upright for somebody who comes along the frames. back(w, s) = places for the lower side."""
    sec = band(half, t, ws, r=0.0, seg=0, shape=shape)
    K = len(sec)
    L = L or fr[-1].s

    def uv(i, j, f):
        w, h = sec[j % K]
        s = fr[i].s
        if f == 0:
            return back(w, s) if back else (w, s)
        if f in (1, K - 1):
            up = 1.0 if (f == 1 and j == 2) or (f == K - 1 and j == K - 1) else 0.0
            return strip("flute", s if wave == "sides" else 0.11 + s * 0.004, up, 6.4)
        if box is None:
            return w + s0 * 0.37, s + s0
        a, c = (w / (2 * half) + 0.5), min(1.0, max(0.0, (s - fr[0].s) / (L - fr[0].s)))
        if flip:
            a, c = 1 - a, 1 - c
        return atlas.uv(lerp(box[0] + 1, box[2] - 1, a), lerp(box[3] - 1, box[1] + 1, c), W, H)
    mt = [M(under), M("bits")] + [M(top)] * (K - 3) + [M("bits")]
    return loft(g, fr, lambda i, f: sec, lambda j: mt[j], wear=lambda j: 0.5 if j in (1, K - 1) else 0.0, uv=uv, capmat=M("bits"), b=b, skip=skip, smooth=True,
                capuv=lambda w, h: strip("flute", w if wave == "ends" else 0.11 + w * 0.004, 1 + h / t, 6.4))


def spot(g, i0, box, W=2048, H=2048):
    """Gives all faces from number i0 on one small place of a sheet: for thin parts that only need its colour."""
    x0, y0, x1, y1 = box
    q = [atlas.uv(x, y, W, H) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
    for f in range(i0, len(g.F)):
        g.FU[f] = tuple(q[k % 4] for k in range(len(g.FU[f])))


def staple(g, f, w, along=False, size=0.77):
    """Big copper staple across a sheet: f = frame of the surface."""
    if g.iscol:
        return
    a, b = (f.at(w - size / 2, 0.03), f.at(w + size / 2, 0.03)) if not along else (f.at(w, 0.03) - f.t * size / 2, f.at(w, 0.03) + f.t * size / 2)
    g.bar(a, b, 0.13, 0.06, M("steel"), up=f.n, c=0.02, wear=0.6)


# ---------------------------------------------------------------- printed paper

def sheet(g, fn, us, vs, mat, uv, t=0.04, under=None, underuv=None, wear=0.6, rim="uUvV", smooth=True, dirt=1.0, lower=True):
    """Printed sheet with a thickness: fn(u, v) is its upper side (looks to du x dv), uv(u, v) its place on a sheet of drawings.
    The cut edge takes the colours of the border. under = material of the lower side (the same print when not given); lower=False: it sticks
    to something and has none."""
    if g.iscol:
        return
    e = 1e-3
    u0, u1, v0, v1 = us[0], us[-1], vs[0], vs[-1]

    def nrm(u, v):
        a, b = Vector(fn(min(u1, u + e), v)) - Vector(fn(max(u0, u - e), v)), Vector(fn(u, min(v1, v + e))) - Vector(fn(u, max(v0, v - e)))
        return a.cross(b).normalized()
    top = {(u, v): Vector(fn(u, v)) for u in us for v in vs}
    low = {k: p - nrm(*k) * t for k, p in top.items()}
    uu = underuv or uv
    with g._auto():
        for a, b in zip(us, us[1:]):
            for c, d in zip(vs, vs[1:]):
                q = [(a, c), (b, c), (b, d), (a, d)]
                g.face([top[k] for k in q], mat, [uv(*k) for k in q], smooth=smooth, dirt=dirt)
                if lower:
                    q.reverse()
                    g.face([low[k] for k in q], under or mat, [uu(*k) for k in q], smooth=smooth, dirt=dirt)
        inn = lambda k: uv(lerp(k[0], (u0 + u1) / 2, 0.012), lerp(k[1], (v0 + v1) / 2, 0.012))          # noqa: E731
        for key, line in (("u", [(u0, v) for v in vs]), ("U", [(u1, v) for v in vs]), ("v", [(u, v0) for u in us]), ("V", [(u, v1) for u in us])):
            if key not in rim:
                continue
            for a, b in zip(line, line[1:]):
                q = [(top[a], uv(*a)), (low[a], inn(a)), (low[b], inn(b)), (top[b], uv(*b))]
                if key in "uV":
                    q.reverse()
                g.face([p for p, _ in q], mat, [c for _, c in q], wear=wear, dirt=dirt)


def laid(g, ln, at, turn, w, h, box, y0=0.0, z0=0.0, mat=None, n=(7, 5), lift=0.02, curl=0.12, t=0.025, W=2048, H=2048):
    """Something printed that lies on one of the profiles of lines.py: at = (sideways, along), turned by so many degrees, its corners up a little."""
    x0, y0_, x1, y1 = box
    c, d = math.cos(rad(turn)), math.sin(rad(turn))

    def fn(a, b):
        x, y = (a - 0.5) * w, (b - 0.5) * h
        q, s = at[0] + x * c - y * d, at[1] + x * d + y * c
        yy, z, an = ln.at(s)
        e = lift + t + curl * max(0.0, 1 - ((0.5 - abs(a - 0.5)) * w + (0.5 - abs(b - 0.5)) * h) / 1.6) ** 1.5
        return (q, yy + y0 - math.sin(an) * e, z + z0 + math.cos(an) * e)
    sheet(g, fn, linspace(0, 1, n[0]), linspace(0, 1, n[1]), mat or M("bits"), lambda a, b: atlas.uv(lerp(x0 + 1, x1 - 1, a), lerp(y1 - 1, y0_ + 1, b), W, H), t)


def border(outline, place, inset=0.03, up=0.25):
    """suv for a tablet whose top carries a print: the print goes on over its edge. place(x, y) gives the place on the sheet."""
    P = kit.ccw(outline)
    n = len(P)
    acc = [0.0]
    for i in range(n):
        acc.append(acc[-1] + math.dist(P[i], P[(i + 1) % n]))

    def f(q, h):
        q = q % acc[-1]
        i = max(k for k in range(n) if acc[k] <= q + 1e-9)
        a, b = P[i], P[(i + 1) % n]
        L = max(1e-9, acc[i + 1] - acc[i])
        k, e = (q - acc[i]) / L, inset + up * abs(h)
        return place(lerp(a[0], b[0], k) - (b[1] - a[1]) / L * e, lerp(a[1], b[1], k) + (b[0] - a[0]) / L * e)
    return f


def pages(g, x0, x1, y0, y1, z0, z1, name="pages", hollow=0.0, n=4, off=0.0, step=2.5, top=False, sides="fht", lift=None):
    """Block of leaves: fore edge at x0 (hollow by so much), head at y0, tail at y1. lift(x, y) raises its upper side."""
    if g.iscol:
        return
    m = M("bits")
    ts = linspace(0, 1, n + 1)
    xf = lambda t: x0 + hollow * (1 - (2 * t - 1) ** 2)          # noqa: E731
    up = lift or (lambda x, y: 0.0)
    Z = lambda x, y, t: lerp(z0, z1 + up(x, y), t)          # noqa: E731
    with g.part():
        for t0, t1 in zip(ts, ts[1:]):
            if "f" in sides:
                for a, b in zip(kit.cuts(y0, y1, step), kit.cuts(y0, y1, step)[1:]):
                    q = [(xf(t0), a, t0), (xf(t0), b, t0), (xf(t1), b, t1), (xf(t1), a, t1)]
                    g.face([(x, y, Z(x, y, t)) for x, y, t in q], m, [strip(name, y + off, t, 16.0) for _, y, t in q], smooth=bool(hollow), out=(-1, 0, 0))
            for key, y, sg in (("h", y0, -1), ("t", y1, 1)):
                if key not in sides:
                    continue
                xs = kit.cuts(x0 + hollow + 0.01, x1, step)
                for i, (a, b) in enumerate(zip(xs, xs[1:])):
                    a0, a1 = (xf(t0), xf(t1)) if i == 0 else (a, a)
                    q = [(a0, t0), (b, t0), (b, t1), (a1, t1)]
                    g.face([(x, y, Z(x, y, t)) for x, t in q], m, [strip(name, x + off + 7.3 * (sg > 0), t, 16.0) for x, t in q], out=(0, sg, 0))
        if top:
            i0 = len(g.F)
            g.grid(lambda x, y: (x, y, Z(x, y, 1.0)), kit.cuts(x0, x1, step), kit.cuts(y0, y1, step), m)
            spot(g, i0, (300, 240, 420, 330))
