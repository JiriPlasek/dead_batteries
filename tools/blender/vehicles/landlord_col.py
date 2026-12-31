"""What cars bump into and drive on when they are up on the Landlord: two closed plain meshes, hull_col and ring_col.

Same origin, axes and scale as hull and ring in landlord.glb, and the same numbers: they come from machine_landlord.py.
What stands on him is solid as well: machine_landlord.py leaves it in landlord_roofs.SOLID while it builds, and here it is put on top.
The roofs of the inner row are one track without steps. The gap between the ring and the hull is closed by a rim of the hull
that goes in under the ring's roof.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
import landlord_roofs as lr  # noqa: E402
import machine_landlord as ml  # noqa: E402
from kit import Geo, R, T, TAU, box, join, lathe, rad  # noqa: E402
from machineparts import OUT  # noqa: E402

DECK = ml.DECK + 0.02
ROOF = 2.42  # of the ring

# --------------------------------------------------------------------------
# the ring
# --------------------------------------------------------------------------
RING_N, RING_IN = 28, 18.95
RING_FLAT, RING_EDGE = 21.28, 22.32


def ring():
    """Annulus. The parapet is a slope of tar up to its top, which falls away outwards: on a level one a car is left sitting with its wheels
    in the air, and against an upright one nobody would be thrown off when he shakes himself."""
    r0 = RING_IN / math.cos(math.pi / RING_N) + 0.005  # so that the flat sides of the hole stay clear of the hull's
    out = [(r0, -2.12), (22.0, -1.70), (23.0, -0.45), (23.0, 0.0), (RING_EDGE, 2.20), (22.10, 2.64), (21.80, 2.74), (RING_FLAT, ROOF), (r0, ROOF)]
    return join([lathe(out, RING_N, "collision", closed=True)] + lr.SOLID["ring"])


# --------------------------------------------------------------------------
# the inner row
# --------------------------------------------------------------------------
ROW_IN, ROW_OUT, ROW_FOOT = 13.35, 16.6, 16.85
RADII = (ROW_IN, 14.6, 15.7, ROW_OUT)
FLAT = (-0.145, -0.035, 0.06, 0.04)  # flat roofs rise outwards


def flat(h):
    return tuple(h + q for q in FLAT)


def gable(top):
    """Pitched roof with its ridge at `top`, planed off just under the ridge."""
    return (top - 0.50, top - 0.14, top - 0.14, top - 0.62)


#: Angle in degrees (0 = +x, 90 = front), roof there; straight in between. Where the houses differ in height or are missing
#: (120 to 150, 270 to 300) this is a gangway: landlord_ramps.glb is what can be seen of it.
ROW = [
    (0, flat(5.53)), (15, flat(5.53)), (30, flat(5.53)),
    (37.5, gable(5.30)), (52.5, gable(5.30)),
    (60, flat(5.67)), (75, flat(5.67)), (90, flat(5.67)), (105, flat(5.67)), (120, flat(5.67)),
    (134, flat(5.16)), (148, flat(4.64)), (155, flat(4.60)), (167.5, flat(5.46)),
    (180, gable(6.56)), (195, gable(6.56)), (210, gable(6.56)),
    (225, flat(6.07)), (240, flat(5.80)), (255, flat(5.80)), (270, flat(5.80)), (285, flat(5.66)), (300, flat(5.53)), (315, flat(5.53)), (330, flat(5.53)),
    (343, flat(4.58)), (347, flat(4.58)),
]
#: Where a tower block stands so close that a car would only get its wheels caught in between, the roof goes on to its wall.
CLOSE = {37.5: 12.75, 52.5: 12.9, 134: 13.0, 148: 12.4, 155: 12.4, 167.5: 13.0, 343: 12.4, 347: 12.9}


def row():
    v, f, n = [], [], len(ROW)
    for a, h in ROW:
        c, s = math.cos(rad(a)), math.sin(rad(a))
        r0 = CLOSE.get(a, ROW_IN)
        # counter-clockwise in (radius, height)
        pr = [(r0, DECK - 0.1), (ROW_FOOT, DECK - 0.1)] + list(zip((r0,) + RADII[1:], h))[::-1]
        v += [(r * c, r * s, z) for r, z in pr]
    m = len(v) // n
    for i in range(n):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            c, d = (i + 1) % n * m + (j + 1) % m, (i + 1) % n * m + j
            f.append((a, d, c, b))
    return Geo(v, f, "collision")


# --------------------------------------------------------------------------
# deck, belly, eye
# --------------------------------------------------------------------------
def turned(rows, turn=0.0):
    """Closed shell through rings (radius, height, points) given from the bottom to the top. Their numbers of points may differ."""
    v, ids = [], []
    for r, z, n in rows:
        n = 1 if r <= 0 else n
        ids.append([len(v) + i for i in range(n)])
        v += [(r * math.cos(TAU * i / n + turn), r * math.sin(TAU * i / n + turn), z) for i in range(n)]
    f = []
    for lo, hi in zip(ids, ids[1:]):
        na, nb = len(lo), len(hi)
        if na == nb:
            f += [(lo[i], lo[(i + 1) % na], hi[(i + 1) % nb], hi[i]) for i in range(na)]
            continue
        if na == 1 or nb == 1:
            f += [(lo[0], hi[(j + 1) % nb], hi[j]) for j in range(nb)] if na == 1 else [(lo[i], lo[(i + 1) % na], hi[0]) for i in range(na)]
            continue
        i = j = 0
        while i + j < na + nb:  # always the shorter of the two possible diagonals
            if j == nb or (i < na and (i + 1) / na <= (j + 1) / nb):
                f.append((lo[i % na], lo[(i + 1) % na], hi[j % nb]))
                i += 1
            else:
                f.append((lo[i % na], hi[(j + 1) % nb], hi[j % nb]))
                j += 1
    if len(ids[0]) > 1:
        f.append(tuple(ids[0][::-1]))
    if len(ids[-1]) > 1:
        f.append(tuple(ids[-1]))
    return Geo(v, f, "collision")


STREET, KERB, RIM_TOP = 17.2, (17.9, 2.28), (19.36, 2.39)


def disc():
    a, b = 18, 30
    q = 1 / math.cos(math.pi / a) * 0.5 + 0.5  # corners of the coarse rings stand out as far as their sides fall short
    rows = [(0, -10.27, 1), (1.9, -9.90, a), (3.85, -8.45, a), (4.85, -6.20, a), (7.9, -5.45, a), (14.3, -4.42, a), (15.3, -2.97, a), (18.3, -2.36, a),
            (RIM_TOP[0], RIM_TOP[1], b), (KERB[0], KERB[1], b), (STREET, DECK, b)]
    return turned([(r * (q if n == a else 1), z, n) for r, z, n in rows])


# --------------------------------------------------------------------------
# tower blocks
# --------------------------------------------------------------------------
NAMES = ("sea_view", "billboard", "east", "west", "rear")


def blocks():
    """[(name, matrix of its roof, width, depth, height above the deck)]"""
    out = []
    for name, (x, y, w, d, ns, turn, _) in zip(NAMES, ml.BLOCKS):
        foot = ml.FOOT + (ml.SH if ns == 5 else 0)
        h = foot + ns * ml.SH - 0.04
        out.append((name, T(x, y, ml.DECK + h) @ R("z", turn), w, d, h))
    return out


def on_roofs():
    """The big boxes that stand on the roofs. The rest of what is solid up there is in lr.SOLID; aerials, washing, lamps and small dishes can be driven through."""
    tw, sl, bk, lf, rr = (b[1] for b in blocks())
    b = lambda M, x, y, sx, sy, h, turn=0.0: box(sx, sy, h + 0.1, mat="collision", at=(0, 0, h / 2 - 0.05)).xf(M @ T(x, y, 0) @ R("z", turn))
    g = [b(tw, -1.6, -1.2, 2.6, 2.2, 1.5), b(tw, 2.2, -1.6, 1.7, 1.7, 2.6), b(sl, 0.3, 1.52, 8.6, 0.34, 3.4),
         b(bk, -1.2, 0.8, 2.2, 1.8, 1.35), b(lf, 2.0, 0.0, 2.6, 2.0, 1.5), b(rr, -3.15, 0.0, 1.8, 1.6, 1.25), b(rr, 3.25, 0.2, 1.5, 1.2, 1.0)]
    c = lathe([(1.08, -0.1), (0.80, 9.9)], 6, "collision").xf(T(-7.4, -8.2, ml.DECK), R("y", -2.2), R("x", 1.4))
    return g + [c]


def hull():
    return join([disc(), row()] + [box(w, d, h + 0.1, mat="collision", at=(0, 0, -(h + 0.1) / 2)).xf(M) for _, M, w, d, h in blocks()] + on_roofs() + lr.SOLID["hull"])


# --------------------------------------------------------------------------
# output
# --------------------------------------------------------------------------
def mesh(name, geo):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in geo.v], [], geo.f)
    me.materials.append(k.get_material("collision"))
    me.validate(verbose=True)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export(path, obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False, export_image_format="NONE",
                              export_vertex_color="NONE", export_normals=True, export_texcoords=False, export_animations=False, export_skins=False, export_morph=False)
    print("EXPORT", path, os.path.getsize(path) // 1024, "KB")


def tipping(path):
    """How high his origin is above flat ground when he leans on it, by tilt, measured on the finished model without what is gone by then."""
    from verify import Glb, matrix

    g = Glb(path)
    N = g.j["nodes"]
    par = {c: i for i, n in enumerate(N) for c in n.get("children", [])}
    world = lambda i: world(par[i]) @ matrix(N[i]) if i in par else matrix(N[i])
    part = {}
    for i, n in enumerate(N):
        if "mesh" in n:
            m = world(i)
            v = np.concatenate([g.read(p["attributes"]["POSITION"]).astype(float) for p in g.j["meshes"][n["mesh"]]["primitives"]])
            what = n["name"].split("_")[0]
            part.setdefault({"barrel": "turret", "hangar": "hull"}.get(what, what), []).append(v @ m[:3, :3].T + m[:3, 3])
    way = lambda t: np.array([(math.sin(t) * math.cos(a), -math.cos(t), math.sin(t) * math.sin(a)) for a in np.linspace(0, TAU, 90, endpoint=False)])
    low = {n: np.concatenate(v) for n, v in part.items()}
    reach = lambda n, t: (low[n] @ way(rad(t)).T).max(0)  # one value for each side he can lean to
    table = []
    for t in (0, 5, 10, 15, 20, 22, 24, 25, 26, 27, 28, 30, 35, 40, 45, 50, 55, 60, 70, 80, 90):
        h = {n: reach(n, t) for n in ("hull", "ring", "eye")}
        top = np.maximum.reduce(list(h.values()))
        table.append([t, round(float(top.mean()), 2), max(h, key=lambda n: h[n].mean())])
    turrets = max(t for t in range(20, 80) if (reach("turret", t) > reach("ring", t)).any())
    boilers = max(t for t in range(20, 80) if (reach("engine", t) > reach("ring", t)).any())
    return table, turrets, boilers


def build(name="landlord_col"):
    k.reset()
    ml.hull(), ml.ring()  # for lr.SOLID
    print("   on top:", {n: (len(q), sum(g.tris() for g in q)) for n, q in lr.SOLID.items()})
    obs = [mesh("hull_col", hull()), mesh("ring_col", ring())]
    path = os.path.join(OUT, name + ".glb")
    export(path, obs)
    tris = {o.name: k.tri_count(o) for o in obs}
    r3 = lambda q: [round(float(x), 3) + 0.0 for x in q]
    towers = []
    for (n, M, w, d, h), (x, y, _, _, _, turn, _) in zip(blocks(), ml.BLOCKS):
        towers.append({"name": n, "centre": r3((x, ml.DECK + h / 2, -y)), "half": r3((w / 2, h / 2, d / 2)), "rotation_y_degrees": turn, "roof": round(ml.DECK + h, 3)})
    mid = lambda h: round(float(np.interp(15.0, RADII, h)), 2)
    info = {
        "id": name,
        "about": "Collision for landlord.glb: hull_col goes with hull, ring_col turns with ring. Metres, Godot axes. An angle a is the direction (cos a, 0, -sin a): 0 = +x, 90 = his front.",
        "triangles": sum(tris.values()),
        "nodes": [{"name": n, "kind": "mesh", "parent": None, "origin": [0.0, 0.0, 0.0], "triangles": t} for n, t in tris.items()],
        "ring_roof": {"height": ROOF, "inner_radius": RING_IN, "outer_radius": 21.75,
                      "note": "flat from 18.95 to 21.28, a slope up the parapet from there, 0.32 high at 21.8, and a wall from 22.3"},
        "inner_roof": {"height": 5.5, "inner_radius": ROW_IN, "outer_radius": ROW_OUT,
                       "note": "goes up and down with the houses, 4.6 to 6.4; profile = [angle, height in the middle of the roof], straight in between",
                       "profile": [[a, mid(h)] for a, h in ROW]},
        "street": {"height": DECK, "inner_radius": ROW_FOOT, "outer_radius": STREET, "note": "from here a kerb up to the ring's roof, over the gap"},
        "yard": {"height": DECK, "radius": ROW_IN},
        "towers": towers,
        "chimney": {"foot": r3((-7.4, ml.DECK, 8.2)), "height": 9.9, "radius": 1.0},
    }
    table, turrets, boilers = tipping(os.path.join(OUT, "landlord.glb"))
    info["rim"] = {"radius": 22.98, "height": -0.46, "note": "the outermost edge: what he stands on when he leans by more than 54 degrees"}
    info["rim_low"] = {"radius": 22.07, "height": -1.77, "note": "lower edge of the ring: what he stands on between 27 and 54 degrees"}
    info["tipping"] = {
        "about": "tilt in degrees, height of his origin above the flat ground, what touches it. Boilers, turrets and barrels are not counted.",
        "table": table, "rest_tilt": 26.5,
        "note": "at 26 to 27 degrees he lies on the ring and on the belly at once: he cannot get flatter than that, and the eye is still clear of the ground. "
                "Turrets reach the ground first when he leans by less than %d degrees, boilers below %d." % (turrets + 1, boilers + 1)}
    with open(path[:-4] + ".json", "w", newline="\n") as fh:
        json.dump(info, fh, indent=1)
    print("MACHINE", name, "tris", info["triangles"], tris)


if __name__ == "__main__":
    build()
