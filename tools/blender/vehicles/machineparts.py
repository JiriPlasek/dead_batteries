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

OUT = os.path.join(k.ROOT, "game", "assets", "characters", "machines")
NO = (False, False)

# Names the game had no entry for when this was written; their look is suggested in the json (same order as CarVisual.PARTS).
SUGGEST = {n: list(k.LOOK[n]) for n in ("rust", "flesh", "plastic_green")}
SUGGEST["paint"] = ["4b4a40", 0.1, 0.55, 0.0]


class Rig:
    """Collects nodes in world coordinates and writes <id>.glb and <id>.json."""

    def __init__(self, name, rays=40, reach=0.7):
        self.name, self.rays, self.reach = name, rays, reach
        self.parts, self.empties, self.order = {}, {}, []

    def part(self, name, geo, at=(0, 0, 0), parent=None, shade=(), reach=None, rays=None, gain=1.0, grime=None):
        """A mesh node. shade: names of the parts that also cast ambient shade on it (rest pose). grime: see kit.finish."""
        self.parts[name] = dict(geo=geo, at=np.asarray(at, float), parent=parent, shade=tuple(shade), reach=reach or self.reach,
                                rays=rays or self.rays, gain=gain, grime=grime)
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
            bl = [self.parts[s]["geo"].v - p["at"] for s in p["shade"]]
            block = None
            if bl:
                block = join([self.parts[s]["geo"] for s in p["shade"]])
                block.v = np.vstack(bl)
            obs[n] = k.finish(n, p["geo"], p["rays"], p["reach"], blockers=block, origin=p["at"], ao_gain=p["gain"],
                             grime=p["grime"])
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
                ob.parent = obs[par]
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
            "nodes": [{"name": n, "kind": "mesh" if n in tris else "empty", "parent": (self.parts.get(n) or self.empties[n])["parent"],
                       "origin": k.godot(self.at(n)), **({"triangles": tris[n]} if n in tris else {})} for n in self.order],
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
