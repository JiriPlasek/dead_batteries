"""Tools shared by the builders of the room: places on walls, pipes, labels, boxes of kits, everyday fittings.

Pieces are built facing +Y like everywhere else. stand() puts them on the floor of the room, on_back() and friends on its walls; in both
the numbers are the game's (x right, z toward the front, y up)."""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "structures")]
import bpy  # noqa: E402
import kit  # noqa: E402
import parts  # noqa: E402
import plan as L  # noqa: E402
from kit import Matrix, Vector, circle, frame, lerp, rad, rect, rrect  # noqa: E402,F401

kit.OUT = os.environ.get("ROOM_OUT") or os.path.join(kit.ROOT, ".cache", "room_env", "stage")            # only shots/room/deliver.sh writes into the game
WORK = os.path.join(kit.ROOT, ".cache", "room_env")
ATLAS = json.load(open(os.path.join(HERE, "atlas.json"), encoding="utf-8"))
KITS = json.load(open(os.path.join(HERE, "kits.json"), encoding="utf-8"))
kit.GRAIN.update({"room_boards": "v", "room_mahogany": "v", "room_wood": "u", "room_pine": "u"})
_a = parts._arc
NEON = dict(parts.STROKES)                                            # the letters of the structures, bent finer: these are read from two metres
NEON.update({
    "O": (0.80, [_a(0.40, 0.50, 0.40, 0.50, 100, 455, 38)]),
    "S": (0.60, [_a(0.30, 0.74, 0.28, 0.26, 25, 235, 20)[:-1] + _a(0.30, 0.26, 0.30, 0.26, 70, -155, 22)]),
    "D": (0.64, [[(0.18, 0), (0, 0), (0, 1), (0.18, 1)] + _a(0.20, 0.50, 0.44, 0.50, 90, -84, 24)]),
    "B": (0.60, [[(0.04, 0.53), (0, 0.53), (0, 1), (0.26, 1)] + _a(0.28, 0.765, 0.27, 0.235, 90, -90, 16) + [(0.10, 0.53)], [(0, 0.47), (0, 0), (0.28, 0)] + _a(0.30, 0.235, 0.30, 0.235, -90, 90, 16) + [(0.10, 0.47)]]),
    "U": (0.64, [[(0, 1), (0, 0.34)] + _a(0.32, 0.32, 0.32, 0.32, 180, 360, 20) + [(0.64, 1)]]),
    "R": (0.64, [[(0, 0), (0, 1), (0.30, 1)] + _a(0.32, 0.74, 0.30, 0.26, 90, -90, 16) + [(0.05, 0.48)], [(0.30, 0.48), (0.64, 0)]]),
    "'": (0.10, [[(0.05, 1.02), (0.02, 0.80)]]),
})
SEAMS = [0.030, 0.133, 0.236, 0.332, 0.427, 0.530, 0.630, 0.726, 0.832, 0.934]      # gaps between the boards in room_boards


class Geo(kit.Geo):
    """The kit's collector; room_boards is a picture twice as wide as high."""

    def face(s, pts, mat="concrete", uv=None, *a, **k):
        n = len(s.F)
        super().face(pts, mat, uv, *a, **k)
        if mat == "room_boards" and len(s.F) > n:
            s.FU[-1] = tuple((u, v * 2.0) for u, v in s.FU[-1])


FACE = {"back": 0.0, "front": 180.0, "right": -90.0, "left": 90.0}


def one_kind():
    """All materials alike but for their names and colours: both sides, opaque, nothing else, like every other model of the game made
    here. The game puts its own surfaces on by name, and each different kind that a file asks for costs time when the game starts."""
    for m in bpy.data.materials:
        m.use_backface_culling = False
        for n in m.node_tree.nodes if m.node_tree else ():
            if n.type != "BSDF_PRINCIPLED":
                continue
            for i in n.inputs:
                for l in list(i.links):
                    m.node_tree.links.remove(l)
            n.inputs["Alpha"].default_value = 1.0
            n.inputs["Emission Strength"].default_value = 0.0


def stand(g, x, z, face="front", y=0.0, turn=0.0):
    """Local frame on the floor at (x, z) of the game; +Y looks toward the back, front, left or right of the room."""
    return g.at(x, -z, y, rz=FACE[face] + turn)


def on_back(g, x, y):
    return stand(g, x, L.ZB, "front", y)


def on_front(g, x, y):
    return stand(g, x, L.ZF, "back", y)


def on_left(g, z, y):
    return stand(g, -L.X, z, "right", y)


def on_right(g, z, y):
    return stand(g, L.X, z, "left", y)


def picture(g, y=0.0):
    """Flat frame on whatever faces +Y: x to the viewer's right, y up, height toward the viewer."""
    return g.at(0, y, 0, rx=90, rz=180)


def pic(g, name, x=0.0, z=0.0, y=0.0015, w=None, tilt=0.0, bend=None, nx=1, nz=1):
    """A picture of the sheet, facing +Y, centred on x and z."""
    a = ATLAS[name]
    w = w or a["w"]
    h = w * a["h"] / a["w"]
    with g.at(x, y, z, ry=tilt):
        g.sign(a["sheet"], w, h, 0.0, -h / 2, 0.0, nx, nz, bend, uv=a["uv"])
    return w, h


def card_pic(g, name, x=0.0, z=0.0, y=0.0, w=None, tilt=0.0, t=0.004, mat="room_paper", curl=0.0):
    """A picture on something with a thickness: enamel plate, paper with curling corners."""
    a = ATLAS[name]
    w = w or a["w"]
    h = w * a["h"] / a["w"]
    with g.at(x, y, z, ry=tilt):
        if curl:
            f = lambda u, v: curl * (abs(u * 2 - 1) ** 3 * abs(v * 2 - 1) ** 2 + .25 * (1 - v) ** 2)      # noqa: E731
            g.sign(a["sheet"], w, h, t, -h / 2, 0.0, 6, 6, f, uv=a["uv"], smooth=True)
        else:
            g.box(w, t, h, (0, t / 2, 0), mat, faces="xXyzZ")
            g.sign(a["sheet"], w, h, t + 0.0006, -h / 2, 0.0, 1, 1, uv=a["uv"])
    return w, h


def bend_path(pts, R=0.05, n=4, soft=0.02):
    """Polyline with round corners; turns of less than `soft` stay as they are."""
    P = [Vector(p) for p in pts]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u, v = (a - b), (c - b)
        lu, lv = u.length, v.length
        if lu < 1e-6 or lv < 1e-6:
            continue
        u, v = u / lu, v / lv
        ang = math.acos(max(-1, min(1, u.dot(v))))
        if ang > math.pi - soft:
            out.append(b)
            continue
        t = min(R / math.tan(ang / 2), lu * 0.49, lv * 0.49)
        r = t * math.tan(ang / 2)
        ctr = b + (u + v).normalized() * (r / math.sin(ang / 2))
        p0, p1 = b + u * t - ctr, b + v * t - ctr
        q = p0.rotation_difference(p1)
        for k in range(n + 1):
            qq = q.copy()
            m = kit.Quaternion().slerp(q, k / n)
            out.append(ctr + m @ p0)
    out.append(P[-1])
    return out


def pipe(g, pts, r=0.011, mat="room_metal", R=None, n=8, clips=0.0, normal=(0, 1, 0), clip_mat=None, joints=False, wear=0.2):
    """Pipe or conduit with bends; clips every so many metres hold it to the wall behind it (normal points away from the wall)."""
    P = bend_path(pts, R or r * 3.2, 4 if r > 0.008 else 3)
    g.tube(P, r, n, mat, wear=wear)
    N = Vector(normal)
    if joints:
        for a, b in zip(pts, pts[1:]):
            a, b = Vector(a), Vector(b)
            d = (b - a)
            if d.length > 0.3:
                d.normalize()
                for q in (a + d * r * 5, b - d * r * 5):
                    g.cyl(r * 1.32, r * 2.4, tuple(q - d * r * 1.2), n, mat, axis=tuple(d), c=r * 0.2)
    if clips:
        for a, b in zip(pts, pts[1:]):
            a, b = Vector(a), Vector(b)
            d = b - a
            m = int(d.length / clips)
            if d.length < 0.35:
                continue
            d.normalize()
            for k in range(m + 1):
                q = a + d * ((b - a).length * (k + 0.5) / (m + 1))
                s = d.cross(N).normalized()
                with g.at(m=Matrix(((s.x, N.x, d.x, q.x), (s.y, N.y, d.y, q.y), (s.z, N.z, d.z, q.z), (0, 0, 0, 1)))):
                    g.box(r * 4.6, 0.003, 0.02, (0, -r - 0.0005, 0), clip_mat or mat, wear=0.6)
                    g.box(r * 2.5, r * 2.3, 0.02, (0, 0, 0), clip_mat or mat, c=r * 0.6, wear=0.6)


def wire(g, pts, r=0.004, mat="rubber", n=5, R=0.03):
    g.tube(bend_path(pts, R, 3), r, n, mat, wear=0.0)


def neon(g, t, h, mat="neon_red", x=0.0, z=0.0, y=0.045, r=0.009, track=0.22, dead=(), off="room_ivory", sx=1.0):
    """Letters of glass tube with proper bends, centred on x, lower edge at z; black paint and a stand-off at both ends of every tube."""
    W = sum((NEON[c][0] if c in NEON else 0.45) * h for c in t) + track * h * (len(t) - 1)
    X = x + W * sx / 2                                               # seen from the front, x runs to the left
    for i, ch in enumerate(t):
        if ch not in NEON:
            X -= (0.45 + track) * h * sx
            continue
        w, lines = NEON[ch]
        for ln in lines:
            pts = bend_path([(X - a * h * sx, y, z + b * h) for a, b in ln], r * 2.6, 4, 0.5)
            g.tube(pts, r, 8, off if i in dead else mat, up=(0, 1, 0), wear=0.0)
            for p, q in ((pts[0], pts[1]), (pts[-1], pts[-2])):
                d = (Vector(q) - Vector(p)).normalized()
                g.rod(tuple(Vector(p) - d * 0.001), tuple(Vector(p) + d * min(0.022, 0.12 * h)), r * 1.12, 8, "room_black")
                g.rod(tuple(Vector(p) + d * 0.012), (p[0] + d.x * 0.012, 0.0, p[2] + d.z * 0.012), r * 0.55, 6, "room_ivory", caps=False)
        X -= (w + track) * h * sx


def crust(g, at, n, r, rng, mat="room_crust", k=9):
    """Salts that grew out of something: a flat, frayed lump with its foot on a surface that looks to n."""
    n = Vector(n).normalized()
    F = frame(n, kit.Y if abs(n.z) > 0.9 else kit.Z)
    a0 = rng.uniform(0, 6.28)
    R = [r * rng.uniform(0.55, 1.2) for _ in range(k)]
    h = r * rng.uniform(0.25, 0.5)
    with g.at(m=Matrix.Translation(Vector(at)) @ F), g.part(uvrand=True):
        o = [(R[i] * math.cos(a0 + math.tau * i / k), R[i] * math.sin(a0 + math.tau * i / k), -0.0006) for i in range(k)]
        q = [(p[0] * 0.62, p[1] * 0.62, h * rng.uniform(0.6, 1.0)) for p in o]
        for i in range(k):
            j = (i + 1) % k
            g.face([o[i], o[j], q[j], q[i]], mat, out=(o[i][0] + o[j][0], o[i][1] + o[j][1], r), smooth=True, wear=0.2)
            g.face([q[i], q[j], (0, 0, h * 1.1)], mat, out=(0, 0, 1), smooth=True, wear=0.2)


def droop(p0, p1, sag, seg=8, side=(0, 0, 0)):
    p0, p1, s = Vector(p0), Vector(p1), Vector(side)
    return [p0.lerp(p1, i / seg) + (Vector((0, 0, -sag)) + s) * 4 * (i / seg) * (1 - i / seg) for i in range(seg + 1)]


def screw(g, x, z, y, r=0.005, mat="steel"):
    with g.at(x, y, z, rx=-90):
        g.cyl(r, 0.0022, (0, 0, 0), 7, mat, c=0.0007)


def jbox(g, x, z, w=0.09, h=0.09, d=0.045, mat="room_ivory", y=0.0, c=0.006, screws=True):
    g.box(w, d, h, (x, y + d / 2, z), mat, c=c, faces="xXYzZ")
    if screws:
        for a in (-1, 1):
            screw(g, x + a * w * 0.34, z, y + d, 0.004)


def socket(g, x, z, y=0.0, gang=2, on=(1, 0), mat="room_ivory"):
    """British wall socket."""
    w = 0.147 if gang == 2 else 0.086
    g.box(w, 0.032, 0.086, (x, y + 0.016, z), mat, c=0.004, faces="xXYzZ")
    for k in range(gang):
        cx = x + ((-0.036 + 0.072 * k) if gang == 2 else 0)
        for dx, dz, ww, hh in ((0, 0.010, 0.0045, 0.008), (-0.011, -0.012, 0.007, 0.0045), (0.011, -0.012, 0.007, 0.0045)):
            g.box(ww, 0.001, hh, (cx + dx, y + 0.0325, z + dz), "room_black", faces="Y")
        g.box(0.011, 0.005, 0.018, (cx + 0.024, y + 0.0335, z + 0.025), mat, c=0.002, faces="xXYzZ")
        if on[k % len(on)]:
            g.box(0.009, 0.0012, 0.004, (cx + 0.024, y + 0.0362, z + 0.031), "room_red", faces="Y")


def plug(g, x, z, y=0.0, mat="room_ivory"):
    g.box(0.046, 0.036, 0.05, (x, y + 0.032 + 0.018, z - 0.004), mat, c=0.008, faces="xXYzZ")
    return (x, y + 0.05, z - 0.03)


def switchbox(g, w=0.30, h=0.42, d=0.13, mat="room_metal_dark", lever=1, plate="switch", x=0.0, z=0.0, y=0.0):
    """Old cast switch fuse with a lever on its side."""
    with g.at(x, y, z):
        g.box(w, d * 0.72, h, (0, d * 0.36, h / 2), mat, c=0.012, faces="xXYzZ")
        g.box(w * 0.92, d * 0.28, h * 0.92, (0, d * 0.86, h / 2), mat, c=0.014, faces="xXYzZ")
        for sx in (-1, 1):
            for sz in (0.1, 0.9):
                g.bolt((sx * w * 0.40, d, h * sz), (0, 1, 0), 0.009, 0.007, "iron_dark")
            g.box(0.05, 0.008, 0.05, (sx * (w / 2 + 0.018), 0.004, h * 0.88), mat, c=0.002)
        s = 1 if lever > 0 else -1
        g.cyl(0.026, 0.035, (s * w / 2, d * 0.45, h * 0.55), 12, "iron_dark", axis=(s, 0, 0), c=0.004)
        g.box(0.016, 0.026, 0.15, (s * (w / 2 + 0.034), d * 0.45, h * 0.55 + 0.05), "iron_dark", c=0.004)
        g.ball(0.019, (s * (w / 2 + 0.034), d * 0.45, h * 0.55 + 0.135), 10, 6, "room_red")
        pic(g, plate, 0, h * 0.72, d + 0.001, w * 0.62)


def chain_links(g, p0, p1, w=0.022, r=0.0032, mat="metal_dark_rust", n=5, m=8):
    """Chain of real links, for things that are seen from close by."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    k = max(2, int(d.length / (w * 1.25)))
    F = frame(d)
    st = d.length / k
    for i in range(k):
        with g.at(m=Matrix.Translation(p0 + d * ((i + 0.5) / k)) @ F @ Matrix.Rotation(rad(90 * (i % 2)), 4, "Z")):
            a, b = w / 2, st * 0.5 + r * 1.6
            pts = [(a * math.cos(rad(q)), 0, (b - a) * (1 if 0 < q < 180 else -1) + a * math.sin(rad(q))) for q in [(j + 0.5) * 360 / m for j in range(m)]]
            g.tube(pts, r, n, mat, closed=True, wear=0.4)


def kitbox(g, k, w=0.38, d=0.25, h=0.055, at=(0, 0, 0), rz=0.0, show="long", rng=None, faces="xXYZ", standing=False):
    """One model kit lying at `at` (middle of its underside, front +Y). show: which side looks at us. standing: on its long side, lid
    toward us."""
    e = KITS[k % len(KITS)]
    if standing:
        W, H = (w, d) if show != "tall" else (d * 0.76, d)
        with g.at(at[0], at[1], at[2], rz=rz), g.part():
            y = h / 2
            q = [(W / 2, y, 0), (-W / 2, y, 0), (-W / 2, y, H), (W / 2, y, H)]
            _uvface(g, q, e["tall" if show == "tall" else "lid"], (0, 1, 0))
            s = e["short"]
            _uvface(g, [(-W / 2, -y, 0), (W / 2, -y, 0), (W / 2, -y, H), (-W / 2, -y, H)], _thin(s), (0, -1, 0))
            for sx in (-1, 1):
                _uvface(g, [(sx * W / 2, -y, 0), (sx * W / 2, y, 0), (sx * W / 2, y, H), (sx * W / 2, -y, H)], _thin(s), (sx, 0, 0))
            _uvface(g, [(W / 2, y, H), (-W / 2, y, H), (-W / 2, -y, H), (W / 2, -y, H)], e["long"], (0, 0, 1))
        return
    W, D = (w, d) if show == "long" else (d, w)
    fr, sd = (e["long"], e["short"]) if show == "long" else (e["short"], e["long"])
    with g.at(at[0], at[1], at[2], rz=rz), g.part():
        x, y = W / 2, D / 2
        if "Y" in faces:
            _uvface(g, [(x, y, 0), (-x, y, 0), (-x, y, h), (x, y, h)], fr, (0, 1, 0))
        if "y" in faces:
            _uvface(g, [(-x, -y, 0), (x, -y, 0), (x, -y, h), (-x, -y, h)], fr, (0, -1, 0))
        if "X" in faces:
            _uvface(g, [(x, -y, 0), (x, y, 0), (x, y, h), (x, -y, h)], sd, (1, 0, 0))
        if "x" in faces:
            _uvface(g, [(-x, y, 0), (-x, -y, 0), (-x, -y, h), (-x, y, h)], sd, (-1, 0, 0))
        if "Z" in faces:
            if show == "long":
                _uvface(g, [(x, y, h), (-x, y, h), (-x, -y, h), (x, -y, h)], e["lid"], (0, 0, 1))
            else:
                _uvface(g, [(-x, y, h), (-x, -y, h), (x, -y, h), (x, y, h)], e["lid"], (0, 0, 1))


def _thin(u):
    return [u[0], u[1], u[0] + (u[2] - u[0]) * 0.03, u[3]]


def _uvface(g, q, u, out):
    """Quad from its lower left corner, counter-clockwise as the viewer sees it."""
    g.face(q, "room_kits", [(u[0], u[1]), (u[2], u[1]), (u[2], u[3]), (u[0], u[3])], out=out, wear=0.25)


def stack(g, x0, x1, z0, h, d, rng, y=0.0, fill=0.92, first=0, rows=None, thick=(0.045, 0.075), lean=1.4):
    """Fills a shelf from x0 to x1 with piles of kits, spines to the front (y = where the spines begin, going back d)."""
    x = x0
    k = first
    while x < x1 - 0.2:
        mode = rng.random()
        run = rng.randrange(3, 8)
        if mode < 0.035:
            x += rng.uniform(0.04, 0.14)
            continue
        if mode < 0.20 and h > 0.24:                         # one lid toward us, leaning
            w = 0.38 * rng.uniform(0.85, 1.05)
            if x + w > x1:
                w = x1 - x
                if w < 0.2:
                    break
            for j in range(rng.randrange(1, 4), -1, -1):
                with g.at(x + w / 2, y - 0.05 - j * 0.056, z0, rx=8):
                    kitbox(g, k + rng.randrange(32), w, min(w * 0.66, h - 0.01) * (1 - 0.03 * j), 0.05, standing=True)
            x += w + rng.uniform(0.01, 0.03)
            continue
        show = "long" if rng.random() < 0.62 else "short"
        size = rng.choice((0.66, 0.84, 1.0, 1.0, 1.0, 1.12, 1.25))
        w0 = (0.38 if show == "long" else 0.25) * size
        if x + w0 > x1:
            show, size = "short", 0.8
            w0 = 0.20
            if x + w0 > x1:
                break
        lo, hi = (0.026, 0.040) if size < 0.8 else (0.060, 0.095) if size > 1.1 else thick
        z = 0.0
        b = (first + rng.randrange(4) * 8) if rng.random() < 0.75 else rng.randrange(32)
        top = h * (rng.uniform(0.80, 1.0) if rng.random() < fill else rng.uniform(0.3, 0.7))
        i = 0
        while True:
            t = rng.uniform(lo, hi)
            if z + t > top:
                break
            kk = (b // 8) * 8 + (b + i // rng.choice((1, 2, 2, 3))) % 8
            s = rng.uniform(0.94, 1.0)
            kitbox(g, kk, w0 * s if show == "long" else 0.36 * size, 0.25 * size if show == "long" else w0 * s, t,
                   (x + w0 / 2 + rng.uniform(-1, 1) * 0.006, y - (0.125 if show == "long" else 0.18) * size - rng.uniform(0, 0.02) - (0.10 if size < 0.8 and x % 0.1 < 0.03 else 0.0), z0 + z), rng.uniform(-lean, lean), show,
                   faces="xXYZ" if z + t * 2 > top else "xXY")
            z += t + 0.001
            i += 1
        x += w0 + rng.uniform(0.006, 0.035)
        k += run


def stack_with(g, x0, x1, z0, h, d, rng, y, fill, first, show, w=0.46):
    """The same with gaps for kits that show their lids (they come with the props); some more of them stand behind each."""
    x = x0
    for q in sorted(show):
        stack(g, x, q - w / 2, z0, h, d, rng, y, fill, first=first)
        for j in range(1, 4):
            with g.at(q + rng.uniform(-0.03, 0.03), y - 0.12 - j * 0.056, z0, rx=8):
                kitbox(g, first + rng.randrange(32), 0.38 * rng.uniform(0.8, 1.0), 0.24 * rng.uniform(0.85, 1.05), 0.05, standing=True)
        x = q + w / 2
    stack(g, x, x1, z0, h, d, rng, y, fill, first=first)


def carton(g, w, d, h, at=(0, 0, 0), rz=0.0, label=None, open_=False, rng=None, tape=True, lx=0.0, side=None):
    """Cardboard carton: folded edges, tape, somebody's handwriting."""
    rng = rng or random.Random(1)
    with g.at(at[0], at[1], at[2], rz=rz):
        t = 0.004
        with g.part(uvrand=True):
            sag = 0.006
            for sx, sy, W in ((0, 1, w), (0, -1, w), (1, 0, d), (-1, 0, d)):
                ax = (1, 0) if sx == 0 else (0, 1)
                for i in range(2):
                    a, b = -W / 2 + W * i / 2, -W / 2 + W * (i + 1) / 2

                    def p(q, z, e=0.0):
                        k = 1 - (2 * q / W) ** 2
                        o = sag * k * math.sin(math.pi * min(1, z / h)) + e
                        return (ax[0] * q + sx * (w / 2 + o), ax[1] * q + sy * (d / 2 + o), z)
                    for z0, z1 in ((0, h * 0.5), (h * 0.5, h)):
                        g.face([p(a, z0), p(b, z0), p(b, z1), p(a, z1)], "room_card", out=(sx, sy, 0), wear=0.4, smooth=False)
            if not open_:
                g.face([(-w / 2, -d / 2, h), (w / 2, -d / 2, h), (w / 2, d / 2, h), (-w / 2, d / 2, h)], "room_card", out=(0, 0, 1), wear=0.5)
        if open_:
            g.box(w - 0.012, d - 0.012, 0.004, (0, 0, h * 0.45), "room_black", faces="Z")
            for sx, sy, W, o in ((0, 1, w, d), (0, -1, w, d), (1, 0, d, w), (-1, 0, d, w)):
                a = rng.uniform(25, 75)
                Lf = o * 0.48
                e = (w / 2 if sx else d / 2)
                nx, ny = (sx, sy)
                tx, ty = (0, 1) if sx else (1, 0)
                c, s = math.cos(rad(a)), math.sin(rad(a))
                q0 = [(nx * e - tx * W / 2, ny * e - ty * W / 2, h), (nx * e + tx * W / 2, ny * e + ty * W / 2, h)]
                up = rng.choice((1, 1, -0.6))
                q1 = [(q[0] + nx * c * Lf + tx * k_ * 0.006, q[1] + ny * c * Lf + ty * k_ * 0.006, h + s * Lf * up * rng.uniform(0.95, 1.05)) for q, k_ in zip(q0, (1, -1))]
                g.face([q0[0], q0[1], q1[1], q1[0]], "room_card", wear=0.5)
                g.face([q0[1], q0[0], q1[0], q1[1]], "room_card", wear=0.5)
                for (s0, s1) in ((-1, 1),):
                    g.face([(-nx * 0 + q0[0][0] - nx * t, q0[0][1] - ny * t, h), (q0[1][0] - nx * t, q0[1][1] - ny * t, h), (q0[1][0] - nx * t, q0[1][1] - ny * t, h * 0.45), (q0[0][0] - nx * t, q0[0][1] - ny * t, h * 0.45)], "room_card", out=(-nx, -ny, 0))
        elif tape:
            g.box(w + 0.002, 0.05, 0.001, (0, 0, h + 0.0008), "room_tape", faces="Z")
            for sx in (-1, 1):
                g.box(0.0012, 0.05, 0.07, (sx * (w / 2 + 0.001), 0, h - 0.035), "room_tape", faces="X" if sx > 0 else "x")
        def on(name, x, z, pw, tilt, W, D):                          # follows the belly of the side it is on
            pa = ATLAS[name]
            ph = pw * pa["h"] / pa["w"]
            c_, s_ = math.cos(rad(tilt)), math.sin(rad(tilt))

            def f(u, v):
                X_, Z_ = (0.5 - u) * pw, (v - 0.5) * ph
                X_, Z_ = x + X_ * c_ + Z_ * s_, z - X_ * s_ + Z_ * c_
                return 0.006 * max(0.0, 1 - abs(2 * X_ / W)) * max(0.0, 1 - abs(2 * Z_ / h - 1))
            pic(g, name, x, z, D / 2 + 0.0018, pw, tilt, f, 6, 4)
        if label:
            a = ATLAS[label]
            q = min(a["w"], w * 0.86)
            q = min(q, h * 0.72 * a["w"] / a["h"])
            on(label, lx, h * 0.5, q, rng.uniform(-3, 3), w, d)
            if side:
                with g.at(rz=-90):
                    on(side, 0, h * 0.5, min(ATLAS[side]["w"], d * 0.8), rng.uniform(-3, 3), d, w)
        if h > 0.19 and w > 0.30:                                    # what the factory printed on it
            r2 = random.Random(int(w * 1e4) * 7 + int(h * 1e4) * 13 + int(at[0] * 1e3))
            for turn, W, D in ((0, w, d), (-90, d, w), (90, d, w)):
                q = r2.random()
                name = "print_up" if q < 0.32 else "print_glass" if q < 0.52 else "print_kits%d" % r2.randrange(3) if q < 0.86 else None
                if name is None:
                    continue
                pw = min(ATLAS[name]["w"] * 0.9, W * 0.42)
                ph = pw * ATLAS[name]["h"] / ATLAS[name]["w"]
                with g.at(rz=turn):
                    on(name, r2.choice((-1, 1)) * (W / 2 - pw / 2 - 0.022), ph / 2 + 0.018 if q < 0.9 and (turn == 0 or r2.random() < 0.6) else h - ph / 2 - 0.02, pw, 0.0, W, D)


def bottle(g, x, y, z, h=0.24, r=0.033, mat="room_bottle", tip=False, cap=None, label=None, n=12):
    pr = [(r * 0.90, 0.0), (r, h * 0.02), (r, h * 0.52), (r * 0.86, h * 0.62), (r * 0.42, h * 0.76), (r * 0.36, h * 0.96), (r * 0.42, h * 0.965), (r * 0.42, h)]
    with g.at(x, y, z, rx=88 if tip else 0):
        g.lathe(pr, n, mat)
        if label:
            g.lathe([(r * 1.012, h * 0.14), (r * 1.012, h * 0.42)], n, label)
        if cap:
            g.lathe([(r * 0.46, h * 0.965), (r * 0.46, h * 1.0), (0.001, h * 1.005)], n, cap)


def paint_pot(g, x, y, z, mat, lid="room_ivory", r=0.0125, h=0.032):
    with g.at(x, y, z):
        g.lathe([(r, 0.0), (r, h * 0.66)], 8, mat)
        g.lathe([(r * 1.06, h * 0.66), (r * 1.06, h), (0.0005, h)], 8, lid)


def tinlet(g, x, y, z, mat, rng, r=0.0165, h=0.034):
    """Tin of enamel: steel body with a band of its colour, a lid that has been prised off a few times."""
    with g.at(x, y, z, rz=rng.uniform(0, 360)):
        g.lathe([(r * 0.97, 0.0), (r, 0.0015), (r, h * 0.14)], 12, "steel")
        g.lathe([(r * 1.004, h * 0.14), (r * 1.004, h * 0.74)], 12, mat, wear=0.4)
        with g.at(0, 0, h * 0.74, ry=rng.choice((0, 0, 0, 5))):
            g.lathe([(r, 0), (r, h * 0.10), (r * 0.94, h * 0.13), (r * 1.05, h * 0.17), (r * 1.05, h * 0.24), (r * 0.92, h * 0.26), (r * 0.88, h * 0.20), (0.0005, h * 0.20)], 12, "steel", mats=["steel"] * 6 + [mat])


def files(g, x0, x1, z, d, rng, y=0.0, first=0):
    """Lever arch files from x0 to x1 with what is in them on the back; returns the number of the next one."""
    body = {"red": "room_red", "green": "room_green", "blue": "room_blue", "black": "room_black"}
    x, w, h = x0, 0.065, 0.250
    while x + w <= x1:
        n = first % 14
        tilt = rng.uniform(-0.5, 0.5)
        with g.at(x + w / 2, y - rng.uniform(0, 0.022), z, ry=tilt):
            g.box(w, d - 0.03, h, (0, -(d - 0.03) / 2, 0), body[FILES[n]], c=0.0015, base=True, faces="xXYZ", wear=0.8)
            pic(g, "file%d" % n, 0, h / 2, 0.0006, w - 0.001)
            g.box(w - 0.012, d - 0.05, 0.002, (0, -(d - 0.03) / 2, h - 0.004), "room_paper", faces="Z")
        x += w + 0.0025
        first += 1
    return first


FILES = ("red", "black", "green", "green", "green", "blue", "red", "black", "black", "black", "blue", "red", "blue", "green")       # colours of art_signs.SPINES


def books(g, x0, x1, z, d, rng, h=(0.21, 0.30), mats=("room_cloth2", "room_red", "room_green", "room_blue", "room_ivory", "room_card"), y=0.0, lean=True):
    """Row of spines from x0 to x1, going back d from y."""
    x = x0
    while x < x1 - 0.012:
        t = rng.uniform(0.012, 0.045)
        if x + t > x1:
            break
        hh = rng.uniform(*h)
        dd = d * rng.uniform(0.8, 1.0)
        with g.at(x + t / 2, y - dd / 2 - rng.uniform(0, 0.012), z, ry=rng.uniform(-1.5, 1.5) if lean else 0):
            g.box(t, dd, hh, (0, 0, 0), rng.choice(mats), c=min(0.002, t * 0.2), base=True, faces="xXYZ", wear=0.8)
        x += t + 0.001


def plank(g, p0, p1, w, t, mat="room_boards", up=(0, 0, 1), c=0.002, wear=0.8, k=None):
    """Board from p0 to p1 with exactly one board of the picture on it."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    Ln = d.length
    if mat != "room_boards":
        g.bar(p0, p1, w, t, mat, up, c=c, wear=wear)
        return
    rng = g.rng
    i = rng.randrange(len(SEAMS) - 1) if k is None else k % (len(SEAMS) - 1)
    a, b = SEAMS[i] + 0.006, SEAMS[i + 1] - 0.006
    off = rng.random() * 3
    with g.at(m=Matrix.Translation(p0) @ frame(d, up)), g.part():
        x, y = w / 2, t / 2

        def f(q, uv, out, wr=0.0):
            g.face(q, mat, uv, out=out, wear=wr)
        for sy in (1, -1):
            f([(-x + c, sy * y, 0), (x - c, sy * y, 0), (x - c, sy * y, Ln), (-x + c, sy * y, Ln)], [(a, off), (b, off), (b, off + Ln), (a, off + Ln)], (0, sy, 0))
            for sx in (1, -1):
                u = b if sx > 0 else a
                f([(sx * (x - c), sy * y, 0), (sx * x, sy * (y - c), 0), (sx * x, sy * (y - c), Ln), (sx * (x - c), sy * y, Ln)], [(u, off), (u, off), (u, off + Ln), (u, off + Ln)], (sx, sy, 0), wear)
        for sx in (1, -1):
            u = b if sx > 0 else a
            f([(sx * x, -y + c, 0), (sx * x, y - c, 0), (sx * x, y - c, Ln), (sx * x, -y + c, Ln)], [(u, off), (u - sx * 0.02, off), (u - sx * 0.02, off + Ln), (u, off + Ln)], (sx, 0, 0), 0.2)
        for z in (0, Ln):
            f([(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [(a, off), (b, off), (b, off + t), (a, off + t)], (0, 0, 1 if z else -1), 0.5)


def cushion(g, sx, sy, sz, at, mat, puff=0.03, n=6, r=0.035, seed=1, sink=0.0, piping=None):
    """Stuffed block with its middle at `at`: rounded edges, belly, a dent where people sit."""
    a, b, c = sx / 2, sy / 2, sz / 2

    def surf(ax, sg):
        o = [(0, 1, 2), (1, 2, 0), (2, 0, 1)][ax]
        H = (a, b, c)

        def f(u, v):
            q = [0, 0, 0]
            q[o[0]], q[o[1]], q[o[2]] = sg, u, v
            p = [q[i] * H[i] for i in range(3)]
            e = [max(0.0, abs(p[i]) - (H[i] - r)) for i in range(3)]
            m = math.sqrt(sum(k * k for k in e))
            if m > r:
                for i in range(3):
                    if e[i] > 0:
                        p[i] = math.copysign(H[i] - r + e[i] / m * r, p[i])
            k = (1 - u * u) * (1 - v * v)
            p[o[0]] += sg * puff * k
            if ax == 2 and sg > 0 and sink:
                p[2] -= sink * math.exp(-((p[0] / (a * 0.55)) ** 2 + (p[1] / (b * 0.6)) ** 2))
            w = 0.006 * kit.fbm((p[0] * 6 + seed * 3.1, p[1] * 6, p[2] * 6), 1.0, 2, seed)
            return (p[0] + at[0] + w, p[1] + at[1] + w, p[2] + at[2] + w)
        return f
    t = [-1, -1 + 2 * r / max(sx, sy, sz)] + [lerp(-0.86, 0.86, i / (n - 1)) for i in range(n)] + [1 - 2 * r / max(sx, sy, sz), 1]
    t = sorted(set(round(q, 4) for q in t))
    with g._auto(True):
        for ax in range(3):
            for sg in (-1, 1):
                g.grid(surf(ax, sg), t, t, mat, flip=sg < 0, wear=lambda u, v: 0.9 * max(0, max(abs(u), abs(v)) - 0.75) * 4)
    if piping:
        for sg in (-1, 1):
            pts = [(at[0] + x * (a - r * 0.3), at[1] + y * (b - r * 0.3), at[2] + sg * (c - r * 0.3)) for x, y in [(p[0], p[1]) for p in rrect(-1, -1, 1, 1, 0.12, 3)]]
            g.tube(pts, 0.006, 5, piping, closed=True)
