"""Enemy machines: writing a model of several moving nodes, and the parts the machines share."""
import json
import math
import os
import random

import bpy  # noqa: F401
import numpy as np
from mathutils import Matrix

import kit as k
from kit import (Geo, TAU, PI, T, R, S, aim, bolt, box, catmull, circle, fillet, grid, inset2, join, lathe, lerp, place, plate, resample, rod, rrect,
                 sweep, tube, unit)

OUT = os.path.join(k.ASSETS, "characters", "machines")
NO = (False, False)

# Names the game had no entry for when this was written; their look is suggested in the json (same order as CarVisual.PARTS).
SUGGEST = {n: list(k.LOOK[n]) for n in ("rust", "flesh", "plastic_green")}
SUGGEST["paint"] = ["4b4a40", 0.1, 0.55, 0.0]

LIGHTS_NOTE = ("Lights that looked right on the model in the light of its act (world_sky.gd). at and looks_along are in the frame of parent, "
               "null is the model itself. With an angle it is a spotlight, without one it shines all round. noise_detail: what to multiply the "
               "noise positions of car_part.gdshader by, or its repeats show as a grid on something this big")


def light(name, at, colour, energy, reach, parent=None, looks_along=None, angle=None, specular=None):
    """Entry for "lights" in the json; positions in Godot axes."""
    q = {"name": name, "parent": parent, "at": [round(float(x), 4) for x in at], "looks_along": looks_along, "colour": colour, "energy": energy,
         "range": reach, "angle": angle, "specular": specular}
    return {a: b for a, b in q.items() if b is not None or a == "parent"}


class Rig:
    """Collects nodes in world coordinates and writes <id>.glb and <id>.json."""

    def __init__(self, name, rays=40, reach=0.7):
        self.name, self.rays, self.reach = name, rays, reach
        self.parts, self.empties, self.order = {}, {}, []

    def part(self, name, geo, at=(0, 0, 0), parent=None, shade=(), reach=None, rays=None, gain=1.0, grime=None, turn=0.0, uv=None):
        """A mesh node. shade: names of the parts that also cast ambient shade on it (rest pose). grime: see kit.finish.

        turn: rest rotation of the node about the vertical in degrees, so that a hinge lies along its own X axis.
        uv: see kit.finish; gets the points in world coordinates of the rest pose.
        """
        self.parts[name] = dict(geo=geo, at=np.asarray(at, float), parent=parent, shade=tuple(shade), reach=reach or self.reach,
                                rays=rays or self.rays, gain=gain, grime=grime, turn=turn, uv=uv)
        self.order.append(name)

    def empty(self, name, at, parent=None, d=(0, 1, 0), up=(0, 0, 1)):
        """An attachment point whose front (Blender +Y, Godot -Z) looks along d."""
        self.empties[name] = dict(at=np.asarray(at, float), parent=parent, d=d, up=up)
        self.order.append(name)

    def at(self, name):
        return self.parts[name]["at"] if name in self.parts else self.empties[name]["at"]

    def write(self, folder=None, materials=None, extra=None):
        folder = folder or OUT
        obs, tris = {}, {}
        for n, p in self.parts.items():
            geo, block, dirt, uv = p["geo"], None, p["grime"], p["uv"]
            if p["shade"]:
                block = join([self.parts[s]["geo"] for s in p["shade"]])
            if p["turn"]:  # model in the turned frame
                q = T(*p["at"]) @ R("z", -p["turn"]) @ T(*-p["at"])
                geo, block = geo.xf(q), None if block is None else block.xf(q)
                b = np.linalg.inv(q)
                if uv is not None:
                    uv = lambda v, b=b, f=p["uv"]: f(v @ b[:3, :3].T + b[:3, 3])
                if dirt is not None:
                    dirt = lambda v, m, b=b, f=p["grime"]: f(v @ b[:3, :3].T + b[:3, 3], m @ b[:3, :3].T)
            if block is not None:
                block.v = block.v - p["at"]
            obs[n] = k.finish(n, geo, p["rays"], p["reach"], blockers=block, origin=p["at"], ao_gain=p["gain"], grime=dirt, uv_of=uv)
            tris[n] = k.tri_count(obs[n])
        for n, e in self.empties.items():
            y = unit(e["d"])
            u = np.asarray(e["up"], float)
            if abs(float(y @ unit(u))) > 0.98:
                u = np.array((0.0, 1.0, 0.0))
            z = unit(u - (u @ y) * y)
            m = np.stack([np.cross(y, z), y, z], 1)
            obs[n] = k.empty(n, (0, 0, 0), rot=Matrix(m.tolist()).to_quaternion())
        for n, ob in obs.items():
            q = self.parts.get(n) or self.empties[n]
            par = q["parent"]
            ob.location = q["at"] - (self.at(par) if par else 0)
            if par:
                assert not self.parts[par].get("turn"), "children of turned nodes are not handled"
                ob.parent = obs[par]
            if q.get("turn"):
                ob.rotation_euler = (0, 0, k.rad(q["turn"]))
        path = os.path.join(folder, self.name + ".glb")
        k.export(path, list(obs.values()))
        allv = np.vstack([p["geo"].v for p in self.parts.values()])
        a, b = allv.min(0), allv.max(0)
        r = lambda v: [round(float(x), 4) for x in v]
        names = sorted({m for p in self.parts.values() for m in p["geo"].m})
        info = {
            "id": self.name,
            "size": r((b[0] - a[0], b[2] - a[2], b[1] - a[1])),
            "aabb": {"min": r((a[0], a[2], -b[1])), "max": r((b[0], b[2], -a[1]))},
            "triangles": sum(tris.values()),
            "origins": "in the space of the whole model at rest, also for children; looks_along is the local -z of an empty",
            "nodes": [{"name": n, "kind": "mesh" if n in tris else "empty", "parent": (self.parts.get(n) or self.empties[n])["parent"],
                       "origin": k.godot(self.at(n)), **({"triangles": tris[n]} if n in tris else {"looks_along": k.godot(unit(self.empties[n]["d"]))}),
                       **({"rotation_y_degrees": round(self.parts[n]["turn"], 3)} if n in tris and self.parts[n]["turn"] else {})} for n in self.order],
            "materials": names,
        }
        sug = {m: v for m, v in {**SUGGEST, **(materials or {})}.items() if m in names}
        if sug:
            info["material_hints"] = sug
        info.update(extra or {})
        with open(os.path.join(folder, self.name + ".json"), "w", newline="\n") as f:
            json.dump(info, f, indent=1)
        print("MACHINE", self.name, "tris", info["triangles"], "size", info["size"], {n: t for n, t in tris.items()})
        return info


# --------------------------------------------------------------------------
# shared parts
# --------------------------------------------------------------------------
def square_tube(p0, p1, w, h=None, b=0.18, mat="metal", up=(0, 0, 1), wear=0.8, caps=True):
    """Box section between two points with small rounded corners."""
    h = h or w
    q = min(w, h) * b
    pr = [(-w / 2 + q, -h / 2), (w / 2 - q, -h / 2), (w / 2, -h / 2 + q), (w / 2, h / 2 - q), (w / 2 - q, h / 2), (-w / 2 + q, h / 2),
          (-w / 2, h / 2 - q), (-w / 2, -h / 2 + q)]
    return sweep([p0, p1], pr, up=up, mat=mat, ang=50, wear=wear, caps=caps)


def band(r, w, t, n=24, mat="metal", b=0.3, wear=1.0):
    """Flat strap round a cylinder of radius r about Z, centred, without its hidden inside."""
    c = t * b
    return lathe([(r - t * 0.3, -w / 2), (r + t - c, -w / 2), (r + t, -w / 2 + c), (r + t, w / 2 - c), (r + t - c, w / 2), (r - t * 0.3, w / 2)], n, mat,
                 caps=NO, ang=40, wear=wear)


def blade(secs, mat="metal", wear=1.0):
    """Propeller blade along +X. secs: (x, chord, thickness, pitch in degrees, sweep y). Leading edge towards +Y when the pitch is 0."""
    out = []
    for x, c, t, a, sw in secs:
        ca, sa = math.cos(k.rad(a)), math.sin(k.rad(a))
        p = [(c * 0.5, 0.0), (c * 0.18, t * 0.62), (-c * 0.28, t * 0.45), (-c * 0.5, 0.0), (-c * 0.28, -t * 0.18), (c * 0.18, -t * 0.34)]
        out.append([(x, sw + y * ca - z * sa, y * sa + z * ca) for y, z in p])
    return k.loft(out, mat=mat, ang=50, wear=wear)


def flat(g):
    """Only the faces of lettering that are seen."""
    return g.filter(lambda c, n: n[2] > 0.5)


def bend(g, r0, z0, lean=0.0, a0=0.0):
    """Wrap a wall that was modelled flat (x right, y up, z out) round the vertical axis. lean: degrees it overhangs."""
    c, s = math.cos(k.rad(lean)), math.sin(k.rad(lean))

    def fn(v):
        r, a = r0 + v[:, 1] * s + v[:, 2] * c, a0 + v[:, 0] / r0
        return np.stack([r * np.cos(a), r * np.sin(a), z0 + v[:, 1] * c - v[:, 2] * s], 1)

    out = g.warp(fn)
    for i, q in enumerate(g.n):  # shading that was given by hand turns along
        if q is not None:
            t = a0 + g.v[list(g.f[i]), 0] / r0
            e = np.stack([np.cos(t), np.sin(t), 0 * t], 1)
            q = np.asarray(q, float)
            out.n[i] = q[:, :1] * np.stack([-np.sin(t), np.cos(t), 0 * t], 1) + (q[:, 1:2] * s + q[:, 2:3] * c) * e + (q[:, 1:2] * c - q[:, 2:3] * s) * (0, 0, 1)
    return out


def quad(x0, x1, y0, y1, z, mat, wear=0.0):
    return Geo([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], mat, 40, wear)


def slab(x0, x1, y0, y1, z0, z1, mat, wear=0.5):
    """Box on a wall without its hidden back."""
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return Geo(v, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, 40, wear)


def course(x0, x1, y0, y1, z0, z1, mat, n=4, wear=0.4):
    """A slab() in n lengths, so that it can follow a curved wall."""
    xs = np.linspace(x0, x1, n + 1)
    v = [(x, y, z) for x in xs for y, z in ((y0, z0), (y0, z1), (y1, z1), (y1, z0))]
    f = [(4 * i + j, 4 * i + 4 + j, 4 * i + 5 + j, 4 * i + 1 + j) for i in range(n) for j in range(3)] + [(0, 1, 2, 3), (4 * n + 3, 4 * n + 2, 4 * n + 1, 4 * n)]
    return Geo(v, f, mat, 40, wear)


def hoop(r, w, t=0.0, n=20, mat="metal", wear=0.6):
    """Cheap band round Z: only its outer face, or a square edge as well if t > 0."""
    pr = [(r, -w / 2), (r, w / 2)] if t <= 0 else [(r, -w / 2), (r + t, -w / 2), (r + t, w / 2), (r, w / 2)]
    return lathe(pr, n, mat, caps=NO, ang=40, wear=wear)


def noise3(p, seed=0):
    """Smooth value noise, 0..1, at points (n, 3)."""
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = np.zeros(len(p))
    for c in range(8):
        o = np.array((c & 1, c >> 1 & 1, c >> 2 & 1))
        q = i + o
        h = (q[:, 0] * 73856093) ^ (q[:, 1] * 19349663) ^ (q[:, 2] * 83492791) ^ (seed * 2654435761 + 97)
        h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
        out += ((h ^ (h >> 16)) & 0xFFFF) / 65535.0 * np.prod(np.where(o == 1, f, 1 - f), axis=1)
    return out


# --------------------------------------------------------------------------
# riveted sheet metal
# --------------------------------------------------------------------------
def prof_normals(pr):
    """Outward 2D normals of an (r, z) profile that goes up."""
    pr = np.asarray(pr, float)
    d = unit(np.diff(pr, axis=0))
    n = np.stack([d[:, 1], -d[:, 0]], 1)
    return unit(np.vstack([n[:1], n[:-1] + n[1:], n[-1:]]))


def shingles(prof, n, m=3, start=0.0, lap=0.010, mats=("metal",), over=0.06, wear=0.6, skip=(), ang=50, back=0.0):
    """Turned shape made of n overlapping sheets, each tucked under the end of the one before. Profile as for lathe."""
    pr = np.asarray(prof, float)
    nr = prof_normals(pr)
    k_ = len(pr)
    out = []
    for i in range(n):
        if i in skip:
            continue
        a0 = start + TAU * i / n
        v = []
        for u in range(m + 1):
            a = a0 + TAU / n * (1 + over) * u / m
            q = pr + nr * (lap * u / m)
            v += [(r * math.cos(a), r * math.sin(a), z) for r, z in q]
        a = a0 + TAU / n * (1 + over)
        v += [(r * math.cos(a), r * math.sin(a), z) for r, z in pr - nr * (0.004 + back)]
        f = [(u * k_ + j, (u + 1) * k_ + j, (u + 1) * k_ + j + 1, u * k_ + j + 1) for u in range(m + 1) for j in range(k_ - 1)]
        out.append(Geo(v, f, mats[i % len(mats)], ang, wear))
    return join(out)


def on_prof(prof, t, a, off=0.0):
    """Point and normal on a turned shape; t runs 0..1 along the profile."""
    pr = np.asarray(prof, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
    nr = prof_normals(pr)
    q = t * s[-1]
    p = np.array([np.interp(q, s, pr[:, i]) for i in (0, 1)])
    w = unit(np.array([np.interp(q, s, nr[:, i]) for i in (0, 1)]))
    p = p + w * off
    e = np.array((math.cos(a), math.sin(a)))
    return np.r_[e * p[0], p[1]], np.r_[e * w[0], w[1]]


def stud(r=0.014, h=None, mat="metal", n=6):
    """Cheapest rivet that still catches the light: a smooth-shaded cone reads as a small dome."""
    h = r * 0.6 if h is None else h
    return k._cached(("stud", r, h, mat, n), lambda: lathe([(r, -h * 0.15), (0, h)], n, mat, caps=NO, ang=180, wear=0.5))


def studs(pts, r=0.014, mat="metal", n=6, h=None):
    """Rivets on (point, normal) pairs."""
    g = stud(r, h, mat, n)
    return join([place(g, p, d) for p, d in pts])


# --------------------------------------------------------------------------
# girders, joints, hydraulics
# --------------------------------------------------------------------------
def lattice(p0, p1, w0, w1, bays, up=(0, 0, 1), chord=0.03, brace=0.016, mats=("metal",), brace_mat=None, nb=3, caps=False, flat=1.0):
    """Four-legged mast between two points. w0, w1: width at each end; mats: one per bay, repeating."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    M = aim(p1 - p0, up, p0)
    ln = float(np.linalg.norm(p1 - p0))
    P = lambda s, c: (M @ np.r_[c[0] * lerp(w0, w1, s) / 2, c[1] * lerp(w0, w1, s) / 2 * flat, s * ln, 1])[:3]
    cs = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    g = []
    for b in range(bays):
        s0, s1 = b / bays, (b + 1) / bays
        m = mats[b % len(mats)]
        for i, c in enumerate(cs):
            g.append(tube([P(s0, c), P(s1, c)], chord, 4, mat=m, caps=caps, ang=30, wear=0.6, up=M[:3, 1]))
            c2 = cs[(i + 1) % 4]
            a, z = (c, c2) if (b + i) % 2 else (c2, c)
            g.append(tube([P(s0, a), P(s1, z)], brace, nb, mat=brace_mat or m, caps=False, ang=60, wear=0.3))
            if b:
                g.append(tube([P(s0, c), P(s0, c2)], brace, nb, mat=brace_mat or m, caps=False, ang=60, wear=0.3))
    return join(g)


def drum(at, axis, r, w, n=16, mat="metal", bolts=6, cap=0.55, dark="trim"):
    """Heavy joint: bearing housing along an axis with bolted end caps on both sides."""
    g = [lathe([(r, -w / 2 + r * 0.06), (r, w / 2 - r * 0.06)], n, mat, caps=NO, wear=0.5)]
    end = [lathe([(r, w / 2 - r * 0.06), (r * 0.94, w / 2), (r * 0.80, w / 2), (r * 0.76, w / 2 - r * 0.07), (r * cap, w / 2 - r * 0.07), (r * cap, w / 2 + r * 0.10),
                  (r * (cap - 0.08), w / 2 + r * 0.16), (0, w / 2 + r * 0.16)], n, mat, caps=NO, wear=0.7)]
    for i in range(bolts):
        a = TAU * (i + 0.5) / bolts
        q = r * 0.42 if cap > 0.6 else r * (cap + 0.80) / 2
        end.append(place(bolt(r * 0.075, None, mat), (q * math.cos(a), q * math.sin(a), w / 2 - r * 0.07), (0, 0, 1)))
    end = join(end)
    g += [end, end.xf(R("x", 180))]
    return join(g).xf(aim(axis, (0, 0, 1), at))


def hubcap(at, axis, r, h, n=10, bolts=5, mat="metal"):
    """Outer end of a joint: a bolted cover standing h off the point, the inside left open."""
    g = [lathe([(r, -h * 0.8), (r, 0), (r * 0.92, h * 0.35), (r * 0.62, h * 0.35), (r * 0.52, h), (0, h)], n, mat, caps=NO, ang=40, wear=0.6)]
    for i in range(bolts):
        a = TAU * (i + 0.5) / bolts
        g.append(place(bolt(r * 0.085, None, mat), (r * 0.77 * math.cos(a), r * 0.77 * math.sin(a), h * 0.35)))
    return join(g).xf(aim(axis, (0, 0, 1), at))


def ram(p0, p1, r, ext=0.42, n=10, mat="metal", rod_mat="chrome", ends=True):
    """Hydraulic cylinder from p0 with its polished rod reaching p1. ext: share of the length that is rod."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    ln = float(np.linalg.norm(p1 - p0))
    b = ln * (1 - ext)
    g = [lathe([(0, r * 0.3), (r * 0.9, r * 0.3), (r, r * 0.5), (r, b - r * 0.6), (r * 1.14, b - r * 0.55), (r * 1.14, b), (r * 0.6, b + r * 0.12)], n, mat, caps=NO, wear=0.5),
         lathe([(r * 0.52, b), (r * 0.52, ln - r * 0.4)], max(6, n - 3), rod_mat, caps=NO, ang=180, wear=0.0)]
    if ends:
        eye = lathe([(r * 0.8, -r * 0.55), (r * 0.8, r * 0.55)], 9, mat, wear=0.5)
        g += [eye.xf(R("x", 90)), eye.xf(T(0, 0, ln), R("x", 90))]
    return join(g).xf(aim(p1 - p0, (0, 0, 1), p0))


def hull2(c0, r0, c1, r1, n=7, waist=None):
    """Outline round two circles in the plane (a connecting rod). waist: half width half-way, if narrower."""
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float)
    d = unit(c1 - c0)
    a = math.atan2(d[1], d[0])
    p = [c0 + r0 * np.array((math.cos(a + t), math.sin(a + t))) for t in np.linspace(PI / 2, 3 * PI / 2, n)]
    m = (c0 + c1) / 2
    e = np.array((-d[1], d[0]))
    if waist:
        p.append(m - e * waist)
    p += [c1 + r1 * np.array((math.cos(a + t), math.sin(a + t))) for t in np.linspace(-PI / 2, PI / 2, n)]
    if waist:
        p.append(m + e * waist)
    return np.array(p)
