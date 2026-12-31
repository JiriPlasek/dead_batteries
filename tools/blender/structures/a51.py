"""What everything on the second map, Area 51½, has in common: lines made of arcs, closed bodies over grids of points, feet that
come out of the ground without a bump, places for lamps and nodes that turn.

GREY=1 in the environment builds only what is driven on, in concrete: for laying out the map before the models are finished.
"""
import json
import math
import os

import bpy

import kit
from kit import Matrix, Vector, clamp, lerp, rad

GREY = bool(os.environ.get("GREY"))
DEG = 4.0                       # no piece of a curve that is driven on bends more than this
UP, DOWN = 0.02, 0.08           # feet lie this much above the ground and end this much under it


# ------------------------------------------------------------------------------------------------- lines

def curve(segs, u=0.0, z=0.0, a=0.0, deg=DEG, step=2.0):
    """Line in a vertical plane. segs: ("a", radius, degrees) bends, plus = upwards; ("l", length) is straight. Returns
    [(u, z, angle in radians, distance)]; no piece bends more than deg or is longer than step."""
    out, s = [(u, z, a, 0.0)], 0.0
    for g in segs:
        if g[0] == "a":
            R, d = g[1], g[2]
            L = R * rad(abs(d))
            if L < 1e-6:
                continue
            n = max(1, math.ceil(abs(d) / deg - 1e-6), math.ceil(L / step - 1e-6))
            sg = 1.0 if d > 0 else -1.0
            for i in range(1, n + 1):
                b = a + rad(d) * i / n
                out.append((u + sg * R * (math.sin(b) - math.sin(a)), z - sg * R * (math.cos(b) - math.cos(a)), b, s + L * i / n))
        else:
            L = g[1]
            if L < 1e-6:
                continue
            n = max(1, math.ceil(L / step - 1e-6))
            for i in range(1, n + 1):
                out.append((u + math.cos(a) * L * i / n, z + math.sin(a) * L * i / n, a, s + L * i / n))
        u, z, a, _ = out[-1]
        s += L
    return out


def rise(H, ang, foot, crest=0.0, deg=DEG, step=2.0):
    """From flat ground up to H: concave foot, straight at `ang` degrees if there is room, rounded crest (0 = crisp lip).
    Returns the line; its length on the ground is line[-1][0]."""
    h = (foot + crest) * (1 - math.cos(rad(ang)))
    if h >= H:
        ang = math.degrees(math.acos(1 - H / (foot + crest)))
        mid = 0.0
    else:
        mid = (H - h) / math.sin(rad(ang))
    return curve([("a", foot, ang), ("l", mid)] + ([("a", crest, -ang)] if crest else []), deg=deg, step=step)


def rise_fixed(H, ang, foot, crest, na, nl, nc):
    """Like rise(), but always with the same number of points, for surfaces between ramps of different height."""
    h = (foot + crest) * (1 - math.cos(rad(ang)))
    a = math.degrees(math.acos(1 - H / (foot + crest))) if h >= H else ang
    mid = max(1e-4, (H - h) / math.sin(rad(a))) if h < H else 1e-4
    out, u, z = [(0.0, 0.0, 0.0)], 0.0, 0.0
    for i in range(1, na + 1):
        b = rad(a) * i / na
        out.append((foot * math.sin(b), foot * (1 - math.cos(b)), b))
    u, z, _ = out[-1]
    for i in range(1, nl + 1):
        out.append((u + mid * math.cos(rad(a)) * i / nl, z + mid * math.sin(rad(a)) * i / nl, rad(a)))
    u, z, _ = out[-1]
    for i in range(1, nc + 1):
        b = rad(a) * (1 - i / nc)
        out.append((u + crest * (math.sin(rad(a)) - math.sin(b)), z + crest * (math.cos(b) - math.cos(rad(a))), b))
    return out


def mirror(line):
    """Up on one side, down on the other: the line and its mirror image, joined at the last point."""
    U = line[-1][0]
    S = line[-1][3]
    return line + [(2 * U - u, z, -a, 2 * S - s) for u, z, a, s in reversed(line[:-1])]


def dip(d, L=1.5):
    """What a foot is lifted or lowered by at the distance d from its edge."""
    return UP - (UP + DOWN) * (1 - kit.smooth(0.0, L, d))


def dipped(line, start=True, end=False, L=1.5):
    U0, U1 = line[0][0], line[-1][0]
    out = []
    for u, z, a, s in line:
        d = 1e9
        if start:
            d = min(d, u - U0)
        if end:
            d = min(d, U1 - u)
        out.append((u, z + dip(d, L), a, s))
    return out


def height_at(line, u):
    for p, q in zip(line, line[1:]):
        if p[0] <= u <= q[0]:
            return lerp(p[1], q[1], (u - p[0]) / max(1e-9, q[0] - p[0]))
    return line[0][1] if u < line[0][0] else line[-1][1]


# ------------------------------------------------------------------------------------------------- closed bodies

def quad(g, p, mat, uv=None, out=None, **k):
    """Four corners; split along the first diagonal if they are not in one plane, so that eyes and wheels get the same fold."""
    a, b, c, d = (Vector(q) for q in p)
    n = (b - a).cross(c - a)
    if n.length > 1e-9 and abs(n.normalized().dot(d - a)) < 0.002:
        g.face(p, mat, uv, out=out, **k)
        return
    w = k.pop("wear", 0.0)
    if isinstance(w, (int, float)):
        w = [w] * 4
    for i in ((0, 1, 2), (0, 2, 3)):
        g.face([p[j] for j in i], mat, [uv[j] for j in i] if uv else None, out=out, wear=[w[j] for j in i], **k)


def body(g, P, Q=None, t=0.3, mat="concrete", under=None, side=None, skip=None, mats=None, uv=None, swap=False, smooth=True, wear=0.1, panel=None,
         wrap=False, top=True, bottom=True, edges="uUvV", dirt=1.0, uvs=1.0, seed=3, flip=False, side_wear=0.6, uvo=(0.0, 0.0), rows=1, close=True):
    """Closed body between the points P[i][j] that are driven on and Q[i][j] behind them (or t metres behind, square to the surface).
    j runs round and closes on itself if wrap. skip(i, j) leaves cells out (and closes the hole if close), mats(i, j) picks a material.
    panel = (rows, columns): cells that share one shade. edges: which outer edges get a face. uv(point, i, j) gives texture metres."""
    m, n = len(P), len(P[0])
    P = [[Vector(p) for p in r] for r in P]
    if Q is None:
        N = normals(P, wrap, flip)
        Q = [[P[i][j] - N[i][j] * t for j in range(n)] for i in range(m)]
    else:
        Q = [[Vector(p) for p in r] for r in Q]
    nj = n if wrap else n - 1
    nx = lambda j: (j + 1) % n if wrap else j + 1
    au, av = [0.0], [0.0]
    for i in range(1, m):
        au.append(au[-1] + sum((P[i][k] - P[i - 1][k]).length for k in (0, n // 2, n - 1)) / 3)
    for j in range(1, n + (1 if wrap else 0)):
        av.append(av[-1] + sum((P[k][j % n] - P[k][j - 1]).length for k in (0, m // 2, m - 1)) / 3)

    def tex(i, j, p):
        if uv:
            return uv(p, i, j)
        a, b = au[i] * uvs + uvo[0], av[j] * uvs + uvo[1]
        return (b, a) if swap else (a, b)
    gone = lambda i, j: bool(skip and skip(i, j))
    shade = {}
    rng = kit.random.Random(seed)
    under, side = under or mat, side or mat
    wf = wear if callable(wear) else (lambda i, j: wear)
    with g.part():
        for i in range(m - 1):
            for j in range(nj):
                if gone(i, j):
                    continue
                k = nx(j)
                if panel:
                    g._b = shade.setdefault((i // panel[0], j // panel[1]), rng.random())
                a, b, c, d = P[i][j], P[i + 1][j], P[i + 1][k], P[i][k]
                A, B, C, D = Q[i][j], Q[i + 1][j], Q[i + 1][k], Q[i][k]
                o = (a + b + c + d) - (A + B + C + D)
                mt = mats(i, j) if mats else mat
                if top:
                    quad(g, [a, b, c, d], mt, [tex(i, j, a), tex(i + 1, j, b), tex(i + 1, j + 1, c), tex(i, j + 1, d)], out=o, smooth=smooth,
                         wear=[wf(i, j), wf(i + 1, j), wf(i + 1, j + 1), wf(i, j + 1)], dirt=dirt)
                if bottom:
                    quad(g, [A, B, C, D], under, [tex(i, j, A), tex(i + 1, j, B), tex(i + 1, j + 1, C), tex(i, j + 1, D)], out=-o, smooth=smooth, dirt=dirt * 0.9)
                mid = (a + b + c + d) / 4
                for key, (di, dj), (p, q, r, s) in (("u", (-1, 0), (a, d, D, A)), ("U", (1, 0), (b, c, C, B)), ("v", (0, -1), (a, b, B, A)), ("V", (0, 1), (d, c, C, D))):
                    ni, nk = i + di, j + dj
                    rim = ni < 0 or ni >= m - 1 or (not wrap and (nk < 0 or nk >= nj))
                    if rim and key not in edges:
                        continue
                    if not rim and not (close and gone(ni, nk % nj if wrap else nk)):
                        continue
                    ow = (p + q) / 2 - mid
                    for e in range(rows):
                        f = [p.lerp(s, e / rows), q.lerp(r, e / rows), q.lerp(r, (e + 1) / rows), p.lerp(s, (e + 1) / rows)]
                        quad(g, f, side, None, out=ow, wear=[side_wear * (1 - e / rows)] * 2 + [0.1] * 2, dirt=dirt)
    return P, Q


def normals(P, wrap=False, flip=False):
    """Average way each point of a grid looks: dP/di x dP/dj."""
    m, n = len(P), len(P[0])
    N = [[Vector((0, 0, 0)) for _ in range(n)] for _ in range(m)]
    for i in range(m - 1):
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n
            q = (P[i + 1][k] - P[i][j]).cross(P[i][k] - P[i + 1][j])
            for a, b in ((i, j), (i + 1, j), (i + 1, k), (i, k)):
                N[a][b] += q
    sg = -1.0 if flip else 1.0
    return [[(q.normalized() if q.length > 1e-12 else Vector((0, 0, 1))) * sg for q in r] for r in N]


def extruded(line, ys, x0=0.0):
    """Grid over a line in the X-Z plane, pushed along Y: P[i][j] with i along the line, j along Y."""
    return [[Vector((x0 + p[0], y, p[1])) for y in ys] for p in line]


def prism(g, poly, p0, p1, mat="concrete", smooth=False, ends=(True, True), steps=1, wear=0.3, dirt=1.0, uv=None, skip=()):
    """Outline (u, z) counter-clockwise seen from the far end, pushed from p0 to p1; both are functions (u, z) -> point."""
    n = len(poly)
    with g.part():
        run = [0.0]
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            run.append(run[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        for i in range(n):
            if i in skip:
                continue
            a, b = poly[i], poly[(i + 1) % n]
            for k in range(steps):
                t0, t1 = k / steps, (k + 1) / steps
                f = [Vector(p0(*a)).lerp(Vector(p1(*a)), t0), Vector(p0(*b)).lerp(Vector(p1(*b)), t0), Vector(p0(*b)).lerp(Vector(p1(*b)), t1), Vector(p0(*a)).lerp(Vector(p1(*a)), t1)]
                g.face(f, mat, smooth=smooth, wear=wear, dirt=dirt)
        if ends[0]:
            g.face([p0(*q) for q in reversed(poly)], mat, wear=wear, dirt=dirt)
        if ends[1]:
            g.face([p1(*q) for q in poly], mat, wear=wear, dirt=dirt)


def wallface(g, outline, holes, frame, mat="concrete", step=2.0, out=(0, 1, 0), dirt=1.0, seed=1, wear=0.0, uv=None, grain=None, smooth=False):
    """Flat piece with holes in any plane: outline and holes are (u, w), frame(u, w) gives the point."""
    step = None if g.iscol else step
    P, T = kit.triangulate(kit.dens(kit.ccw(outline), step), [kit.dens(kit.ccw(h), step) for h in holes], step, seed=seed)
    with g._auto():
        for t in T:
            g.face([frame(*P[i]) for i in t], mat, [uv(*P[i]) for i in t] if uv else None, out=out, dirt=dirt, wear=wear, grain=grain, smooth=smooth)


def nose(R=0.25, n=6):
    """Offsets (outwards, up) of a rounded lip: from the riding surface down a quarter of a circle."""
    return [(R * math.sin(rad(90 * i / n)), R * math.cos(rad(90 * i / n)) - R) for i in range(n + 1)]


# ------------------------------------------------------------------------------------------------- flat things on curved ones

def strip(g, pts, nor, w, mat, lift=0.004, smooth=True, wear=0.0, dirt=1.0, uvs=1.0, sides=None):
    """Line of width w lying on a surface: points, the way the surface looks at each of them. sides = the cross direction, given."""
    n = len(pts)
    P = [Vector(p) + Vector(q).normalized() * lift for p, q in zip(pts, nor)]
    L, R, run = [], [], [0.0]
    for i in range(n):
        d = (P[min(n - 1, i + 1)] - P[max(0, i - 1)]).normalized()
        s = (Vector(sides[i]).normalized() if sides else Vector(nor[i]).normalized().cross(d).normalized()) * (w / 2)
        L.append(P[i] + s)
        R.append(P[i] - s)
        if i:
            run.append(run[-1] + (P[i] - P[i - 1]).length)
    with g.part(b=0.5):
        for i in range(n - 1):
            g.face([R[i], R[i + 1], L[i + 1], L[i]], mat, [(0, run[i] * uvs), (0, run[i + 1] * uvs), (w * uvs, run[i + 1] * uvs), (w * uvs, run[i] * uvs)],
                   out=nor[i], smooth=smooth, wear=wear, dirt=dirt)


def decal(g, name, fn, nor, nu=8, nv=4, lift=0.006, smooth=True, uv=(0.0, 0.0, 1.0, 1.0)):
    """Sign picture on a curved surface: fn(s, t) gives the point for the place (s, t) in the picture, 0..1 from its lower left
    corner; nor(s, t) the way the surface looks there."""
    if g.iscol:
        return
    P = [[Vector(fn(i / nu, j / nv)) + Vector(nor(i / nu, j / nv)).normalized() * lift for j in range(nv + 1)] for i in range(nu + 1)]
    with g.part():
        for i in range(nu):
            for j in range(nv):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                g.face([P[a][b] for a, b in q], "sign_" + name, [(lerp(uv[0], uv[2], a / nu), lerp(uv[1], uv[3], b / nv)) for a, b in q],
                       out=nor((i + 0.5) / nu, (j + 0.5) / nv), smooth=smooth)


# ------------------------------------------------------------------------------------------------- structures with lamps and joints

class Thing(kit.Structure):
    """kit.Structure plus empties and nodes that hang on each other. Every material is of the same kind."""

    def __init__(s, name, seed=7, **opts):
        super().__init__(name, seed, **opts)
        s.empties = []
        s.under = {}            # node name: name of the node it hangs on
        s.turned = {}           # node name: degrees it is tipped back about its X axis at rest
        s.many = []             # (name, drawing, {number: matrix}): one mesh, many nodes
        s.n_lamp = 0

    def joint(s, name, origin, hide=(0.0, 0.0, -0.4), on=None, tip=0.0):
        """Node that turns about its origin and is hit by nobody. The game makes collision of everything that has no <name>_col,
        so it gets one the size of a fist, out of the way at `hide`."""
        g = s.node(name, origin)
        c = kit.Geo(name + "_col", col=True)
        c.box(0.1, 0.1, 0.1, hide)
        s.extra.append((c, origin))
        if on:
            s.under[name] = on
        if tip:
            s.turned[name] = tip
        return g

    def copies(s, name, geo, places):
        """Nodes name_<number> that share one mesh, places = {number: matrix}. geo is drawn in the axes of the node: its +Y is the
        node's -Z in the game. They have no <name>_col, so nobody is stopped by them."""
        s.many.append((name, geo, places))

    def lamp(s, p, d=(0, 0, -1), kind="warm"):
        """Where light comes from: an empty "lamp_<n>_<kind>". d = the way it shines (the node's -Z looks there in the game).
        flood: narrow, cold white, 45 m; spot: narrow, warm, 25 m; warm 22 m, cool 18 m, green 16 m, red 12 m (blinks): all round."""
        s.n_lamp += 1
        s.empties.append(("lamp_%d_%s" % (s.n_lamp, kind), Vector(p), Vector(d) if d else None))

    def mark(s, name, p, d=None):
        s.empties.append((name, Vector(p), Vector(d) if d else None))

    def finish(s):
        geos = [s.v] + [g for g, _ in s.extra]
        bv = kit._bvh([g for g in geos if not g.iscol])
        opts = dict(s.opts)
        if GREY:
            opts["rays"] = 12
        obs = [kit.mesh_object(s.v, blockers=bv, **opts)] if s.v.F else []
        for g, o in s.extra:
            obs.append(kit.mesh_object(g, origin=o) if g.iscol else kit.mesh_object(g, origin=o, blockers=bv, **opts))
        if s.c.F:
            obs.append(kit.mesh_object(s.c))
        by = {o.name: o for o in obs}
        extra = []
        for n, p, d in s.empties:
            e = bpy.data.objects.new(n, None)
            bpy.context.scene.collection.objects.link(e)
            m = Matrix.Translation(p)
            if d is not None:
                # exported with Y up, the node's -Z in the game is Blender's local +Y
                m = m @ d.to_track_quat("Y", "Z" if abs(d.normalized().z) < 0.99 else "X").to_matrix().to_4x4()
            e.matrix_world = m
            extra.append(e)
            by[n] = e
        bpy.context.view_layer.update()
        for a, b in s.under.items():
            w = by[a].matrix_world.copy()
            by[a].parent = by[b]
            by[a].matrix_parent_inverse = by[b].matrix_world.inverted()
            by[a].matrix_world = w
        for n, q in s.turned.items():
            by[n].matrix_basis = by[n].matrix_basis @ kit.mat_rot(rx=q)
        copies = {}
        for name, g, places in s.many:
            me = None
            for k, m in places.items():
                o = bpy.data.objects.new("%s_%d" % (name, k), me) if me else kit.mesh_object(g, name="%s_%d" % (name, k), ground=None, grime=0.0, rays=12)
                if me:
                    bpy.context.scene.collection.objects.link(o)
                me = o.data
                o.matrix_world = m
                extra.append(o)
            copies[me.name] = "%d x %d" % (len(places), len(me.loops) - 2 * len(me.polygons))
        bpy.context.view_layer.update()
        one_kind()
        path = kit.export(s.name, obs + extra)
        P = kit.np.array(s.v.P or [m @ Vector(q) for _, g, places in s.many for m in places.values() for q in g.P])
        rep = {"id": s.name, "tris": {**{o.name: kit.tris(o) for o in obs}, **copies}, "min": [round(float(q), 2) for q in P.min(0)], "max": [round(float(q), 2) for q in P.max(0)],
               "materials": sorted({m for g in geos for m in g.mats}), "lamps": s.n_lamp, "col_open_edges": sum(kit.open_edges(o) for o in obs if o.name.endswith("_col")),
               "kb": os.path.getsize(path) // 1024}
        print("BUILT", json.dumps(rep))
        if os.environ.get("KIT_PROFILE"):
            from collections import Counter
            n = Counter()
            for g in geos:
                for f, m in zip(g.F, g.FM):
                    n[g.mats[m]] += len(f) - 2
            print("PROFILE", dict(n.most_common(16)))
        return rep


def one_kind():
    """All materials alike but for their names and colours: both sides, opaque, nothing else, like every other model of the game."""
    for m in bpy.data.materials:
        m.use_backface_culling = False
        for n in m.node_tree.nodes if m.node_tree else ():
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Alpha"].default_value = 1.0
                n.inputs["Emission Strength"].default_value = 0.0


def box(vc, lo, hi, mat="concrete", **k):
    """Box from its lowest to its highest corner."""
    vc.box(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2), mat, **k)


def linspace(a, b, n):
    return kit.linspace(a, b, n)


def ring(n, a0=0.0, a1=360.0):
    """n directions round the Z axis in radians (n + 1 for an open arc)."""
    full = abs(a1 - a0) >= 359.9
    return [rad(a0 + (a1 - a0) * i / n) for i in range(n if full else n + 1)]


# ------------------------------------------------------------------------------------------------- stencils, boards, lamps

def _marks():
    f = os.path.join(kit.HERE, "signs_area.json")
    return json.load(open(f)) if os.path.exists(f) else {}


MARKS = _marks()


def shape(name):
    """Sheet, place in it and width : height of one of the pictures from signs_area.py."""
    m = MARKS[name]
    return m["sheet"], m["uv"], m["size"][0] / m["size"][1]


def wall_mark(g, name, w, p, n=(0, 1), tilt=0.0, nx=1, y=0.006, h=None):
    """Picture w metres wide on a wall that looks to n, its middle at p."""
    if g.iscol:
        return
    sheet, uv, k = shape(name)
    h = h or w / k
    with g.facing(p, n, tilt):
        g.sign(sheet, w, h, y=y, z0=-h / 2, uv=uv, nx=nx)


def floor_mark(g, name, w, p, yaw=0.0, z=0.006, h=None):
    """Picture lying on flat ground, readable for somebody who looks toward +Y turned by yaw."""
    if g.iscol:
        return
    sheet, uv, k = shape(name)
    h = h or w / k
    c, s = math.cos(rad(yaw)), math.sin(rad(yaw))
    q = lambda x, y: (p[0] + x * c - y * s, p[1] + x * s + y * c, p[2] + z)
    g.face([q(-w / 2, -h / 2), q(w / 2, -h / 2), q(w / 2, h / 2), q(-w / 2, h / 2)], "sign_" + sheet, [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])], out=(0, 0, 1))


def curved_mark(g, name, fn, nor, nu=6, nv=3, lift=0.006):
    """Picture on a curved surface: fn(s, t) and nor(s, t) for 0..1 from its lower left corner."""
    sheet, uv, _ = shape(name)
    decal(g, sheet, fn, nor, nu, nv, lift, uv=uv)


def disc_lamp(g, p, n, r=0.45, mat="lamp_warm", rim="iron_dark", seg=12, out=0.03):
    """Round lamp let into a surface: nothing to get caught on."""
    if g.iscol:
        return
    n = Vector(n).normalized()
    with g.at(m=Matrix.Translation(Vector(p)) @ kit.frame(n, (0, 0, 1) if abs(n.z) < 0.9 else (0, 1, 0))):
        with g.part():
            A = [rad(360 * i / seg) for i in range(seg)]
            R = lambda q, h: [(q * math.cos(a), q * math.sin(a), h) for a in A]
            a, b, c = R(r * 1.28, 0.0), R(r * 1.12, out), R(r, out * 0.8)
            for u, v in ((a, b), (b, c)):
                for i in range(seg):
                    k = (i + 1) % seg
                    g.face([u[i], u[k], v[k], v[i]], rim, out=(0, 0, 1), smooth=True)
            g.face(c, mat, out=(0, 0, 1))


def caged_lamp(g, p, n=(0, 1), mat="lamp_warm", r=0.13, body="iron_dark"):
    """Bulkhead lamp on a wall that looks to n."""
    if g.iscol:
        return
    with g.facing(p, n):
        g.box(r * 2.6, 0.05, r * 3.6, (0, 0.025, 0), body)
        g.box(r * 1.6, 0.13, r * 2.6, (0, 0.11, 0), mat, c=0.04)
        for x in (-r * 0.55, r * 0.55):
            g.box(0.018, 0.17, r * 3.0, (x, 0.115, 0), body)
        g.box(r * 2.0, 0.18, 0.018, (0, 0.115, 0), body)


def bulbs(g, pts, nor, r=0.09, mat="lamp_warm", seg=6):
    """Small round lamps in a row; each a flat dome."""
    if g.iscol:
        return
    for p, n in zip(pts, nor):
        n = Vector(n).normalized()
        with g.at(m=Matrix.Translation(Vector(p)) @ kit.frame(n, (0, 0, 1) if abs(n.z) < 0.9 else (0, 1, 0))):
            with g.part():
                A = [rad(360 * i / seg) for i in range(seg)]
                a = [(r * math.cos(q), r * math.sin(q), 0) for q in A]
                b = [(r * 0.62 * math.cos(q), r * 0.62 * math.sin(q), r * 0.62) for q in A]
                for i in range(seg):
                    k = (i + 1) % seg
                    g.face([a[i], a[k], b[k], b[i]], mat, out=(0, 0, 1), smooth=True)
                g.face(b, mat, out=(0, 0, 1))


def beacon(g, p, r=0.16, mat="beacon_red", base="metal_grey"):
    """Red obstacle light on a small foot; p is where it stands."""
    if g.iscol:
        return
    with g.at(*p):
        g.cyl(r * 0.8, r * 1.2, (0, 0, 0), 8, base)
        g.lathe([(r, r * 1.2), (r, r * 2.4), (r * 0.6, r * 3.0), (0.004, r * 3.15)], 10, mat)


def flood_head(g, p, d, w=0.9, h=0.6, mat="lamp_flood", body="metal_grey"):
    """Floodlight: a box that looks along d with a lit face."""
    if g.iscol:
        return
    d = Vector(d).normalized()
    with g.at(m=Matrix.Translation(Vector(p)) @ kit.frame(d, (0, 0, 1))):
        g.box(w, h, 0.3, (0, 0, -0.15), body, c=0.03)
        g.face([(-w * 0.44, -h * 0.42, 0.004), (w * 0.44, -h * 0.42, 0.004), (w * 0.44, h * 0.42, 0.004), (-w * 0.44, h * 0.42, 0.004)], mat, out=(0, 0, 1))


class Skin:
    """A grid of points that is driven on, and places on the flat pieces between them: paint that follows every fold of the body."""

    def __init__(s, P, wrap=False, flip=False):
        s.P = [[Vector(p) for p in r] for r in P]
        s.m, s.n, s.wrap = len(P), len(P[0]), wrap
        s.N = normals(s.P, wrap, flip)

    def _mix(s, G, fi, fj):
        i = max(0, min(s.m - 2, int(math.floor(fi + 1e-9))))
        j = int(math.floor(fj + 1e-9))
        if not s.wrap:
            j = max(0, min(s.n - 2, j))
        a, b = clamp(fi - i), clamp(fj - j)
        c = lambda q: q % s.n if s.wrap else q
        return G[i][c(j)].lerp(G[i][c(j + 1)], b).lerp(G[i + 1][c(j)].lerp(G[i + 1][c(j + 1)], b), a)

    def at(s, fi, fj, lift=0.0):
        p = s._mix(s.P, fi, fj)
        return p + s.nor(fi, fj) * lift if lift else p

    def nor(s, fi, fj):
        return s._mix(s.N, fi, fj).normalized()

    @staticmethod
    def steps(a, b):
        """From a to b with every whole number between them."""
        if a > b:
            return list(reversed(Skin.steps(b, a)))
        return [a] + [float(k) for k in range(math.floor(a) + 1, math.ceil(b)) if a + 1e-6 < k < b - 1e-6] + [b]

    def row(s, fi, j0=0, j1=None):
        """Points and normals along one row, for strip()."""
        J = s.steps(j0, (s.n if s.wrap else s.n - 1) if j1 is None else j1)
        return [s.at(fi, j) for j in J], [s.nor(fi, j) for j in J]

    def col(s, fj, i0=0, i1=None):
        J = s.steps(i0, s.m - 1 if i1 is None else i1)
        return [s.at(i, fj) for i in J], [s.nor(i, fj) for i in J]

    def patch(s, g, mat, i0, i1, j0, j1, lift=0.008, uv=None, wear=0.0, dirt=1.0, rows=None):
        """Paint between two rows and two columns. j0, j1 may be functions of the row."""
        if g.iscol:
            return
        I = rows or s.steps(i0, i1)
        a, b = (q if callable(q) else (lambda i, q=q: q) for q in (j0, j1))
        if uv is None:                                      # metres along the row and across it
            mi = I[len(I) // 2]
            mj = (a(mi) + b(mi)) / 2
            ku, kv = (s.at(mi, mj + 0.5) - s.at(mi, mj - 0.5)).length, [0.0]
            for p, q in zip(I, I[1:]):
                kv.append(kv[-1] + (s.at(q, mj) - s.at(p, mj)).length)
            K = dict(zip(I, kv))
            uv = lambda i, j: (j * ku, K[i])
        with g.part(b=0.5):
            for p, q in zip(I, I[1:]):
                if callable(j0) or callable(j1):
                    J = [((a(p), a(q)), (b(p), b(q)))]
                else:
                    k = s.steps(j0, j1)
                    J = [((x, x), (y, y)) for x, y in zip(k, k[1:])]
                for (x0, x1), (y0, y1) in J:
                    c = [(p, x0), (q, x1), (q, y1), (p, y0)]
                    P = [s.at(*e, lift) for e in c]
                    g.face(P, mat, [uv(*e) for e in c] if uv else None, out=s.nor((p + q) / 2, (x0 + y0) / 2), smooth=True, wear=wear, dirt=dirt)

    def mark(s, g, name, i0, i1, j0, j1, up="+i", lift=0.008):
        """Stencil between two rows and two columns; up says which way its top is."""
        if g.iscol:
            return
        sheet, (u0, v0, u1, v1), _ = shape(name)
        mi, mj = (i0 + i1) / 2, (j0 + j1) / 2
        di, dj = s.at(i1, mj) - s.at(i0, mj), s.at(mi, j1) - s.at(mi, j0)
        U = (di if "i" in up else dj) * (-1 if "-" in up else 1)
        R = U.cross(s.nor(mi, mj))
        fi, fj = (lambda i: (i - i0) / (i1 - i0)), (lambda j: (j - j0) / (j1 - j0))
        if "i" in up:
            x, y = (fj if dj.dot(R) > 0 else (lambda j: 1 - fj(j))), (fi if "+" in up else (lambda i: 1 - fi(i)))
            uv = lambda i, j: (lerp(u0, u1, x(j)), lerp(v0, v1, y(i)))
        else:
            x, y = (fi if di.dot(R) > 0 else (lambda i: 1 - fi(i))), (fj if "+" in up else (lambda j: 1 - fj(j)))
            uv = lambda i, j: (lerp(u0, u1, x(i)), lerp(v0, v1, y(j)))
        s.patch(g, "sign_" + sheet, i0, i1, j0, j1, lift, uv)

    def rowlen(s, fi, j0, j1):
        P, _ = s.row(fi, j0, j1)
        return sum((b - a).length for a, b in zip(P, P[1:]))


def floor_ring(g, mat, r0, r1, z, n=48, a0=0.0, a1=360.0, uv=None, c=(0.0, 0.0), up=1):
    """Flat ring (or a part of it) on the ground; angles from +Y toward +X. uv(angle fraction, radius fraction)."""
    A = [rad(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    p = lambda r, a: (c[0] + r * math.sin(a), c[1] + r * math.cos(a), z)
    with g._auto():
        for i in range(n):
            q = [(r0, i), (r1, i), (r1, i + 1), (r0, i + 1)]
            g.face([p(r, A[k]) for r, k in q], mat, [uv(k / n, (r - r0) / (r1 - r0)) for r, k in q] if uv else [(r - r0, k / n * (r0 + r1) / 2 * abs(A[-1] - A[0])) for r, k in q], out=(0, 0, up))


def ring_mark(g, name, r0, r1, z, a, n=16, c=(0.0, 0.0), inward=True, k=1.0):
    """Stencil bent round a circle on the ground, its middle at the angle a. inward: the tops of the letters point to the middle."""
    if g.iscol:
        return
    sheet, (u0, v0, u1, v1), w = shape(name)
    h = math.degrees((r1 - r0) * w * k / ((r0 + r1) / 2)) / 2
    if inward:
        uv = lambda s, t: (lerp(u1, u0, s), lerp(v1, v0, t))
    else:
        uv = lambda s, t: (lerp(u0, u1, s), lerp(v0, v1, t))
    floor_ring(g, "sign_" + sheet, r0, r1, z, n, a - h, a + h, uv, c)


# ------------------------------------------------------------------------------------------------- steelwork

def flat(g, a, b, w, mat="metal_grey", n=(0, 0, 1), wear=0.4, both=True):
    """Flat bar from a to b that looks to n (and to -n, the game does not draw the backs of faces): for lattices nobody studies."""
    if g.iscol:
        return
    a, b, n = Vector(a), Vector(b), Vector(n)
    s = (b - a).cross(n)
    if s.length < 1e-9:
        return
    s = s.normalized() * (w / 2)
    g.face([a - s, b - s, b + s, a + s], mat, out=n, wear=wear)
    if both:
        g.face([a - s, b - s, b + s, a + s], mat, out=-n, wear=wear)


def sheet2(g, pts, mat, n, **k):
    """Thin piece seen from both sides: the game does not draw the backs of faces."""
    if g.iscol:
        return
    for sg in (1, -1):
        with g.part():
            g.face(pts, mat, out=Vector(n) * sg, **k)


def lattice(g, a, b, w0, w1=None, sides=3, n=8, r=0.05, mat="metal_grey", up=None, web=1.1, turn=None, x=False, rungs=True, mats=None):
    """Lattice beam from a to b: `sides` square rods, flat bars zigzag between them. w0, w1 = distance of the rods at both ends,
    x = crossed bars. mats(bay) gives the colour of a bay (red and white masts)."""
    if g.iscol:
        return
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    d = (b - a) / L
    F = kit.frame(d, up or ((0, 0, 1) if abs(d.z) < 0.9 else (0, 1, 0)))
    w1 = w0 if w1 is None else w1
    k = 0.5 / math.sin(math.pi / sides)
    a0 = (45.0 if sides == 4 else 90.0) if turn is None else turn

    def c(i, t):
        q = rad(a0 + 360.0 * i / sides)
        R = lerp(w0, w1, t) * k
        return a + d * (L * t) + F @ Vector((R * math.cos(q), R * math.sin(q), 0))
    col = mats or (lambda m: mat)
    runs = []
    for m in range(n):
        if runs and runs[-1][2] == col(m):
            runs[-1][1] = m + 1
        else:
            runs.append([m, m + 1, col(m)])
    for i in range(sides):
        for m0, m1, mt in runs:
            g.tube([c(i, m0 / n), c(i, m1 / n)], r, 4, mt, smooth=False, caps=False, wear=0.4)
        j = (i + 1) % sides
        o = (c(i, 0.5) + c(j, 0.5)) / 2 - a.lerp(b, 0.5)
        for m in range(n):
            t0, t1 = m / n, (m + 1) / n
            if x or (m + i) % 2 == 0:
                flat(g, c(i, t0), c(j, t1), r * web, col(m), o)
            if x or (m + i) % 2:
                flat(g, c(j, t0), c(i, t1), r * web, col(m), o)
            if rungs:
                flat(g, c(i, t1), c(j, t1), r * web, col(m), o)


def figure(g, at, yaw=0.0, suit="plastic_orange", head="iron_dark", pose="stand", h=1.72, hat=None, skin="fabric", arms=None):
    """Somebody in the distance, from a dozen plain pieces. pose: stand, sit (seat 0.45 high) or work (bent forward, both hands in front).
    Looks toward its own +Y."""
    if g.iscol:
        return
    k = h / 1.75
    with g.at(at[0], at[1], at[2], rz=yaw):
        q = lambda x, y, z: (x * k, y * k, z * k)
        hip = {"sit": 0.52, "work": 0.84}.get(pose, 0.88)
        lean = {"work": 0.24, "sit": -0.03}.get(pose, 0.0)
        for x in (-0.1, 0.1):
            if pose == "sit":
                g.bar(q(x, 0.0, hip), q(x * 1.2, 0.42, hip), 0.15 * k, 0.15 * k, suit)
                g.bar(q(x * 1.2, 0.42, hip + 0.04), q(x * 1.2, 0.44, 0.0), 0.12 * k, 0.12 * k, suit)
                g.box(0.11 * k, 0.26 * k, 0.09 * k, q(x * 1.2, 0.5, 0.05), "iron_dark")
            else:
                g.bar(q(x, 0.0, hip + 0.04), q(x * 1.4, 0.0, 0.0), 0.15 * k, 0.15 * k, suit)
                g.box(0.11 * k, 0.27 * k, 0.09 * k, q(x * 1.4, 0.05, 0.05), "iron_dark")
        sh = Vector((0, lean, hip + 0.55))
        g.bar(q(0, 0, hip - 0.04), q(0, lean, hip + 0.6), 0.38 * k, 0.22 * k, suit, up=(0, 1, 0), c=0.03 * k)
        A = arms or {"work": ((0.1, 0.62, -0.12), (-0.02, 0.66, -0.1)), "sit": ((0.18, 0.36, -0.24), (-0.18, 0.36, -0.24))}.get(pose, ((0.27, 0.06, -0.58), (-0.27, 0.06, -0.58)))
        for sg, a in zip((1, -1), A):
            p = sh + Vector((sg * 0.23, 0, -0.02))
            e = p.lerp(sh + Vector(a), 0.52) + Vector((sg * 0.05, -0.03, -0.07))
            g.bar(q(*p), q(*e), 0.10 * k, 0.10 * k, suit)
            g.bar(q(*e), q(*(sh + Vector(a))), 0.085 * k, 0.085 * k, suit)
            g.box(0.09 * k, 0.09 * k, 0.09 * k, q(*(sh + Vector(a))), skin)
        with g.at(*q(0, lean * 1.25, hip + 0.80)):
            g.lathe([(0.004, -0.15 * k), (0.085 * k, -0.11 * k), (0.115 * k, 0.0), (0.085 * k, 0.1 * k), (0.004, 0.14 * k)], 7, head)
            if hat:
                g.lathe([(0.17 * k, 0.03 * k), (0.125 * k, 0.05 * k), (0.11 * k, 0.12 * k), (0.004, 0.17 * k)], 8, hat)


def grey(g, at, yaw=0.0, h=1.35, sit=True, skin="concrete", arms=None):
    """One of the visitors: thin, big head, two black eyes. Looks toward its own +Y."""
    if g.iscol:
        return
    figure(g, at, yaw, skin, skin, "sit" if sit else "stand", h, None, skin, arms)
    k = h / 1.75
    z = (0.52 if sit else 0.88) + 0.86
    with g.at(at[0], at[1], at[2], rz=yaw):
        with g.at(0, 0.0, z * k):
            g.lathe([(0.004, -0.2 * k), (0.09 * k, -0.13 * k), (0.2 * k, 0.05 * k), (0.2 * k, 0.16 * k), (0.12 * k, 0.27 * k), (0.004, 0.31 * k)], 9, skin)
            for sg in (-1, 1):
                with g.at(sg * 0.095 * k, 0.155 * k, 0.03 * k, ry=sg * 24, rx=-12):
                    g.box(0.11 * k, 0.05 * k, 0.17 * k, (0, 0, 0), "plastic_black", c=0.03 * k)


# ------------------------------------------------------------------------------------------------- feet of small things

def skirt(g, lo, hi, prof, mats, seg=4, r=0.0, bottom=None, top=None, wear=0.3, stripes=1.6):
    """Foot round a rectangle from lo to hi: prof = [(metres out from it, height)] from the toe upwards, the corners are round.
    mats: one name for every piece between two points of prof (or one for all). bottom, top: materials that close it."""
    if isinstance(mats, str):
        mats = [mats] * (len(prof) - 1)
    D = []
    for q, (cx, cy) in enumerate(((hi[0] - r, hi[1] - r), (lo[0] + r, hi[1] - r), (lo[0] + r, lo[1] + r), (hi[0] - r, lo[1] + r))):
        for i in range(seg + 1):
            a = rad(90.0 * q + 90.0 * i / seg)
            D.append((Vector((cx, cy, 0)), Vector((math.cos(a), math.sin(a), 0))))
    n = len(D)
    P = [[c + d * (r + o) + Vector((0, 0, z)) for c, d in D] for o, z in prof]
    along, up = [0.0], [0.0]
    mid = P[len(P) // 2]
    for j in range(n):
        along.append(along[-1] + (mid[(j + 1) % n] - mid[j]).length)
    for a, b in zip(prof, prof[1:]):
        up.append(up[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    with g.part():
        for i in range(len(prof) - 1):
            k = max(1, round(along[-1] / stripes)) * stripes / along[-1] if mats[i].startswith("hazard") else 1.0      # whole stripes only
            for j in range(n):
                q = (j + 1) % n
                f = [P[i][j], P[i][q], P[i + 1][q], P[i + 1][j]]
                m = D[j][1] + D[q][1]
                g.face(f, mats[i], [(along[j] * k, up[i]), (along[j + 1] * k, up[i]), (along[j + 1] * k, up[i + 1]), (along[j] * k, up[i + 1])], out=(m.x, m.y, 0.5), smooth=True, wear=wear)
        if bottom:
            g.face(P[0], bottom, out=(0, 0, -1))
        if top:
            g.face(P[-1], top, out=(0, 0, 1), wear=wear)
    return P


def concave(R, ang, deg=8.0, L=1.0, top=0.0):
    """Profile for skirt(): a foot of radius R that bends up to `ang` degrees, its last point `top` metres out."""
    A = curve([("a", R, ang)], deg=deg)
    U = A[-1][0]
    return [(top + U - u, z + dip(u, L)) for u, z, a, s in A]
