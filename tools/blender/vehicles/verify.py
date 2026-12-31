"""Reads the finished .glb files the way an engine does (no Blender, none of the build code) and compares them with
the contract and with the json beside them.

  .cache/venv/Scripts/python.exe tools/blender/vehicles/verify.py [id ...] [--in=FOLDER]

Prints one line per model, then everything that is wrong with it. Exit code 1 if there is anything.
--in: a folder written by build.py --out=FOLDER, instead of game/assets.
"""
import json
import math
import os
import struct
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))

WHEELS = ["wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"]
CAR_EMPTIES = ["mount_roof", "mount_left", "mount_right", "mount_rear", "exhaust_l", "exhaust_r", "antenna",
               "headlight_l", "headlight_r"]


def numbered(name, n, parent=None):
    return {"%s_%d" % (name, i + 1): parent for i in range(n)}


CAR = {**{k: None for k in ["body"] + WHEELS + CAR_EMPTIES}}
#: What the contract asks for: node -> parent. A name in brackets is an addition of mine, listed in the report.
WANT = {
    "repo": CAR, "widowmaker": CAR, "fat_tony": CAR, "mr_drippy": CAR, "last_ride": CAR, "low_life": CAR, "rustler": CAR,
    "wreck": {"body": None},
    "buzzard": {"body": None, **numbered("rotor", 4), "muzzle": None},
    "abductor": {"body": None, "rotor_ring": None, "beam": None, "muzzle": None},
    "teeth": {"body": None, "jaw_upper": None, "key": None, "foot_l": None, "foot_r": None, "muzzle": None},
    "strider": {"body": None, "head": None, "muzzle": "head",
                **{"leg_%d_upper" % i: None for i in (1, 2, 3)},
                **{"leg_%d_lower" % i: "leg_%d_upper" % i for i in (1, 2, 3)},
                **{"leg_%d_foot" % i: "leg_%d_lower" % i for i in (1, 2, 3)}},
    "landlord": {"hull": None, "ring": None, "eye": None, **numbered("eye_lid", 6), **numbered("turret", 6),
                 **{"barrel_%d" % i: "turret_%d" % i for i in range(1, 7)},
                 **{"muzzle_%d" % i: "barrel_%d" % i for i in range(1, 7)},
                 **numbered("engine", 4), **numbered("hangar_door", 2), "(beam)": "eye", **numbered("(spawn)", 2)},
    "dustin": {"body": None, "bumper": None, "light_ring": None, "lid": None, "speaker": "lid", "cone_l": "lid", "cone_r": "lid",
               "strobe_l": "lid", "strobe_r": "lid", "leds": None, "battery": None, **numbered("knife", 8),
               "brush_l": None, "brush_r": None, "roller": None, "wheel_l": None, "wheel_r": None, "mouth": None,
               "(leds_speaker)": "lid", "(battery_spring)": None, "(knife_top)": "lid"},
    "landlord_col": {"hull_col": None, "ring_col": None},
    "(landlord_ramps)": {"ramps": None},
    "landlord_stamp": {"head": None, "rod": None, "rod_outer": None, "(gland)": None},
    "eviction_notice": {"sheet": None},
    "wheel_clamp": {"clamp": None},
    "wire_reel": {"reel": None},
    "tenants_furniture": {n: None for n in ("armchair", "fridge", "bath", "toilet", "television", "mattress")},
}
WANT = {k.strip("()"): {n.replace("(", "").replace(")", ""): p for n, p in v.items()} for k, v in WANT.items()}
TRIS = {**{c: (25000, 60000) for c in ("repo", "widowmaker", "fat_tony", "mr_drippy", "last_ride", "low_life", "rustler")},
        "landlord": (40000, 97500), "dustin": (30000, 70000),
        "landlord_col": (1, 2200), "landlord_stamp": (1, 6000), "eviction_notice": (1, 60), "wheel_clamp": (1, 900), "wire_reel": (1, 400)}
#: At most so many triangles in any one node.
EACH = {"tenants_furniture": 400}
#: The worm and what goes with it: soft, painted, one of them with bones. id: (mesh, material -> what its corners need, triangles at most).
SOFT_LOOK, SOIL_LOOK = ("POSITION", "NORMAL", "TEXCOORD_0"), ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0")
SOFT = {"bait": ("bait_body", {"body": SOFT_LOOK + ("JOINTS_0", "WEIGHTS_0")}, 9000), "bait_cut": ("bait_cut", {"body": SOFT_LOOK}, 1500),
        "bait_piece": ("bait_piece", {"body": SOFT_LOOK}, 3000), "bait_mound": ("bait_mound", {"bait_soil": SOIL_LOOK}, 700),
        "bait_hole": ("bait_hole", {"bait_soil": SOIL_LOOK, "bait_dark": SOIL_LOOK}, 600)}
WORM = ["b%d" % i for i in range(12)] + ["lobe_%d" % i for i in range(1, 6)] + ["hook_line_%d" % i for i in (1, 2, 3)]
MATERIALS = set("paint trim glass chrome rubber rim light_front light_rear plastic metal accent wood fabric glow paper red yellow "
                "copper brass white bone rust flesh plastic_green glass_clear led_strip strobe_glass battery_glow ink_wet".split())
#: Materials that are not one of the game's, and what their corners need instead of all four. The paper brings a picture of its own.
PLAIN = {"collision": ("POSITION", "NORMAL"), "eviction_notice": ("POSITION", "NORMAL", "TEXCOORD_0")}
PICTURES = {"eviction_notice": ["eviction_notice.jpg"]}
#: What cars bump into: nothing may get in there.
CLOSED = ("hull_col", "ring_col")

COMPONENT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    def __init__(self, path):
        raw = open(path, "rb").read()
        magic, version, length = struct.unpack_from("<4sII", raw, 0)
        assert magic == b"glTF" and version == 2 and length == len(raw), "broken container"
        at, chunks = 12, {}
        while at < length:
            n, kind = struct.unpack_from("<I4s", raw, at)
            chunks[kind] = raw[at + 8:at + 8 + n]
            at += 8 + n
        self.j = json.loads(chunks[b"JSON"])
        self.bin = chunks.get(b"BIN\0", b"")

    def read(self, index):
        a = self.j["accessors"][index]
        assert "sparse" not in a, "sparse accessor"
        v = self.j["bufferViews"][a["bufferView"]]
        t, w = np.dtype(COMPONENT[a["componentType"]]), WIDTH[a["type"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = v.get("byteStride", t.itemsize * w)
        rows = np.lib.stride_tricks.as_strided(np.frombuffer(self.bin, np.uint8, offset=start)[:1], (a["count"], t.itemsize * w), (stride, 1))
        out = np.frombuffer(rows.copy().tobytes(), t).reshape(a["count"], w)
        if a.get("normalized"):
            out = out.astype(np.float64) / np.iinfo(t).max
        return out


def matrix(n):
    if "matrix" in n:
        return np.array(n["matrix"], float).reshape(4, 4).T
    x, y, z, w = n.get("rotation", [0, 0, 0, 1])
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m = np.eye(4)
    m[:3, :3] = r * np.array(n.get("scale", [1, 1, 1]))
    m[:3, 3] = n.get("translation", [0, 0, 0])
    return m


def deck(p, F, r=0.08, room=0.35):
    """What a gun's foot finds: heights of the first surface met from above, on a circle round the mount."""
    out = []
    for i in range(12):
        x, z = p[0] + r * math.cos(i * math.pi / 6 + 0.1), p[2] + r * math.sin(i * math.pi / 6 + 0.1)
        a, b, c = F[:, 0], F[:, 1], F[:, 2]
        d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2])
        d = np.where(np.abs(d) < 1e-12, np.nan, d)
        u = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / d
        v = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / d
        w = 1 - u - v
        ok = (u >= 0) & (v >= 0) & (w >= 0)
        y = (u * a[:, 1] + v * b[:, 1] + w * c[:, 1])[ok] - p[1]
        y = y[y < room]
        out.append(y.max() if len(y) else -9.0)
    return np.array(out)


def closest(p, a, b, c):
    """Distance from the point to the nearest of the triangles (a, b, c)."""
    ab, ac, ap = b - a, c - a, p - a
    n = np.cross(ab, ac)
    nn = (n * n).sum(1)
    real = nn > 1e-18  # triangles without area only have edges
    nn = np.maximum(nn, 1e-18)
    v = (np.cross(ap, ac) * n).sum(1) / nn
    w = (np.cross(ab, ap) * n).sum(1) / nn
    inside = real & (v >= 0) & (w >= 0) & (v + w <= 1)
    best = np.where(inside, np.abs((ap * n).sum(1)) / np.sqrt(nn), np.inf)
    for s, e in ((a, b), (b, c), (c, a)):
        d = e - s
        t = np.clip(((p - s) * d).sum(1) / np.maximum((d * d).sum(1), 1e-20), 0, 1)
        best = np.minimum(best, np.linalg.norm(p - (s + d * t[:, None]), axis=1))
    return best.min()


def part_volumes(F):
    """Signed volume of every connected piece of a mesh, measured from its own middle."""
    q = np.unique(F.reshape(-1, 3).round(4), axis=0, return_inverse=True)[1].reshape(-1, 3)
    n = q.max() + 1
    from scipy.sparse import coo_matrix  # only here: Blender's own python has no scipy, and landlord_col.py and landlord_ramps.py read models with this file
    from scipy.sparse.csgraph import connected_components
    label = connected_components(coo_matrix((np.ones(2 * len(q)), (np.r_[q[:, 0], q[:, 1]], np.r_[q[:, 1], q[:, 2]])), (n, n)), directed=False)[1][q[:, 0]]
    k = label.max() + 1
    middle = np.stack([np.bincount(label, F[:, :, i].mean(1), k) for i in range(3)], 1) / np.bincount(label, minlength=k)[:, None]
    f = F - middle[label][:, None]
    return np.bincount(label, np.einsum("ij,ij->i", f[:, 0], np.cross(f[:, 1], f[:, 2])) / 6, k)


def blocked(o, way, F, near, half=20):
    """Share of the rays round the direction `way` that meet the model itself before `near`."""
    way = np.asarray(way, float) / np.linalg.norm(way)
    x = np.cross(way, (0, 1, 0) if abs(way[1]) < 0.9 else (1, 0, 0))
    x /= np.linalg.norm(x)
    y = np.cross(x, way)
    D = [way]
    for k in (1, 2, 3):
        t = math.radians(half) * k / 3
        D += [way * math.cos(t) + math.sin(t) * (x * math.cos(p) + y * math.sin(p)) for p in np.arange(10) * math.pi / 5]
    a, e, f = F[:, 0], F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]
    n = 0
    for d in D:
        h = np.cross(d, f)
        det = (e * h).sum(1)
        det = np.where(np.abs(det) < 1e-14, np.nan, det)
        u = ((o - a) * h).sum(1) / det
        q = np.cross(o - a, e)
        v, t = (d * q).sum(1) / det, (f * q).sum(1) / det
        n += bool(((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < near)).any())
    return n / len(D)


def check(path):
    bad, notes = [], []
    id_ = os.path.splitext(os.path.basename(path))[0]
    g = Glb(path)
    j = g.j
    side = json.load(open(path[:-4] + ".json", encoding="utf-8"))
    want = WANT[id_]

    # The container: nothing but meshes and empties.
    own = PICTURES.get(id_, [])
    for k in ("images", "textures", "cameras", "skins", "animations"):
        if j.get(k) and not (own and k in ("images", "textures")):
            bad.append("has %d %s" % (len(j[k]), k))
    if [q.get("uri") for q in j.get("images", [])] != own:
        bad.append("pictures: %s" % [q.get("uri", "inside of the file") for q in j.get("images", [])])
    for q in own:
        if not os.path.exists(os.path.join(os.path.dirname(path), q)):
            bad.append("no such picture: " + q)
    ext = set(j.get("extensionsUsed", []))
    if "KHR_lights_punctual" in ext:
        bad.append("has lights")
    if j.get("extensionsRequired"):
        bad.append("needs " + ", ".join(j["extensionsRequired"]))
    if len(j.get("scenes", [])) != 1:
        bad.append("%d scenes" % len(j.get("scenes", [])))

    # The tree.
    nodes = j["nodes"]
    names = [n.get("name", "?") for n in nodes]
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i
    if len(set(names)) != len(names):
        bad.append("names used twice: %s" % sorted({n for n in names if names.count(n) > 1}))
    for n in sorted(set(want) - set(names)):
        bad.append("node missing: " + n)
    for n in sorted(set(names) - set(want)):
        bad.append("node not in the contract: " + n)
    for i, n in enumerate(names):
        p = names[parent[i]] if i in parent else None
        if n in want and want[n] != p:
            bad.append("%s hangs on %s, should be on %s" % (n, p, want[n]))
    roots = set(j["scenes"][0]["nodes"])
    if roots != {i for i in range(len(nodes)) if i not in parent}:
        bad.append("nodes outside of the scene")

    def world(i):
        m = matrix(nodes[i])
        return world(parent[i]) @ m if i in parent else m

    at = {names[i]: world(i) for i in range(len(nodes))}
    turned = {n["name"]: n.get("rotation_y_degrees", 0) for n in side.get("nodes", [])}
    looks = {n["name"]: n["looks_along"] for n in side.get("nodes", []) if "looks_along" in n}
    for n, m in at.items():
        s = np.linalg.norm(m[:3, :3], axis=0)
        if abs(s - 1).max() > 1e-4 or np.linalg.det(m[:3, :3]) < 0:
            bad.append("%s is scaled or mirrored: %s" % (n, s.round(4)))
        if n in looks:
            if np.abs(-m[:3, 2] - looks[n]).max() > 1e-3:
                bad.append("%s looks along %s, json says %s" % (n, -m[:3, 2].round(3), looks[n]))
            continue
        a = math.radians(turned.get(n, 0))
        r = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        if abs(m[:3, :3] - r).max() > 1e-3:
            bad.append("%s is turned, and not as its json says" % n)

    # Origins against the json.
    said = {n["name"]: n["origin"] for n in side.get("nodes", [])}
    said.update(side.get("wheel_centres", {}))
    said.update(side.get("mounts", {}))
    for n, o in said.items():
        if n not in at:
            bad.append("json lists %s, the model has no such node" % n)
        elif np.abs(at[n][:3, 3] - o).max() > 1.1e-3:
            bad.append("%s is at %s, json says %s" % (n, at[n][:3, 3].round(4), o))
    for n in names:
        if said and n not in said and n != "body":
            bad.append("json does not list " + n)

    # Meshes.
    tris, points, used, faces = {}, {}, set(), {}
    folded = flat = 0
    folded_area = area_all = 0.0
    for i, n in enumerate(nodes):
        if "mesh" not in n:
            continue
        name, m = names[i], at[names[i]]
        V, T, C = [], [], []
        for p in j["meshes"][n["mesh"]]["primitives"]:
            A = p["attributes"]
            if p.get("mode", 4) != 4 or "indices" not in p:
                bad.append("%s: not an indexed triangle list" % name)
                continue
            if "material" not in p:
                bad.append("%s: a part without material" % name)
                continue
            mat = j["materials"][p["material"]]["name"]
            used.add(mat)
            miss = [k for k in PLAIN.get(mat, ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0")) if k not in A]
            if miss:
                bad.append("%s/%s has no %s" % (name, mat, ", ".join(miss)))
                continue
            v, nor = (g.read(A[k]).astype(np.float64) for k in ("POSITION", "NORMAL"))
            uv = g.read(A["TEXCOORD_0"]).astype(np.float64) if "TEXCOORD_0" in A else np.zeros((len(v), 2))
            col = g.read(A["COLOR_0"]).astype(np.float64) if "COLOR_0" in A else np.ones((len(v), 3))
            t = g.read(p["indices"]).reshape(-1, 3).astype(np.int64)
            for what, arr in (("positions", v), ("normals", nor), ("uv", uv), ("colours", col)):
                if not np.isfinite(arr).all():
                    bad.append("%s/%s: %s are not numbers" % (name, mat, what))
            if t.max() >= len(v):
                bad.append("%s/%s: index out of range" % (name, mat))
                continue
            if abs(np.linalg.norm(nor, axis=1) - 1).max() > 2e-2:
                bad.append("%s/%s: normals are not unit length" % (name, mat))
            if col.min() < 0 or col.max() > 1:
                bad.append("%s/%s: colour outside of 0 to 1" % (name, mat))
            if mat == "led_strip" and (uv[:, 0].min() < -1e-3 or uv[:, 0].max() > 1.001):
                bad.append("%s: led_strip runs from %.3f to %.3f" % (name, uv[:, 0].min(), uv[:, 0].max()))
            fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
            area = np.linalg.norm(fn, axis=1) / 2
            against = ((nor[t].sum(1) * fn).sum(1) < 0) & (area > 1e-9)
            folded += int(against.sum())
            folded_area += area[against].sum()
            area_all += area.sum()
            flat += int((area < 1e-10).sum())
            T.append(t + sum(len(x) for x in V))
            V.append(v)
            C.append(col[:, :3])
        V, T, C = np.concatenate(V), np.concatenate(T), np.concatenate(C)
        tris[name] = len(T)
        W = V @ m[:3, :3].T + m[:3, 3]
        points[name] = W
        faces[name] = W[T]
        if name in ("body", "hull"):
            r, gr, b = C[:, 0], C[:, 1], C[:, 2]
            if np.percentile(r, 2) > 0.75 or np.percentile(r, 90) < 0.7:
                bad.append("%s: openness looks wrong, 2%% %.2f, 90%% %.2f" % (name, np.percentile(r, 2), np.percentile(r, 90)))
            if not 0.02 < (gr > 0.4).mean() < 0.6:
                bad.append("%s: %d %% of the points are worn edges" % (name, 100 * (gr > 0.4).mean()))
            if len(np.unique(b.round(3))) < 10:
                bad.append("%s: only %d different values in blue" % (name, len(np.unique(b.round(3)))))
            notes.append("open %.2f-%.2f worn %d%%" % (np.percentile(r, 2), np.percentile(r, 90), 100 * (gr > 0.4).mean()))

    for m in sorted(used - MATERIALS - {"landlord_col": {"collision"}, "eviction_notice": {"eviction_notice"}}.get(id_, set())):
        bad.append("unknown material " + m)
    extra = [m["name"] for m in j.get("materials", []) if m["name"] not in used]
    if extra:
        bad.append("materials that nothing uses: %s" % extra)

    # Numbers against the json.
    total = sum(tris.values())
    if total != side["triangles"]:
        bad.append("%d triangles, json says %d" % (total, side["triangles"]))
    if "triangles_body" in side and tris["body"] != side["triangles_body"]:
        bad.append("body %d triangles, json says %d" % (tris["body"], side["triangles_body"]))
    for n in side.get("nodes", []):
        if n["kind"] == "mesh" and tris.get(n["name"]) != n["triangles"]:
            bad.append("%s %s triangles, json says %d" % (n["name"], tris.get(n["name"]), n["triangles"]))
        if n["kind"] == "empty" and n["name"] in tris:
            bad.append("%s should be empty" % n["name"])
    lo, hi = TRIS.get(id_, (0, 1e9))
    if not lo <= total <= hi:
        bad.append("%d triangles, asked for %d to %d" % (total, lo, hi))
    for n, t in tris.items():
        if t > EACH.get(id_, 1e9):
            bad.append("%s: %d triangles, at most %d" % (n, t, EACH[id_]))
    P = np.concatenate(list(points.values()))
    size = P.max(0) - P.min(0)
    said_size = side.get("total_size", side.get("size"))
    if said_size and np.abs(size - said_size).max() > 2e-3:
        bad.append("measures %s, json says %s" % (size.round(4), said_size))
    if "body_aabb" in side:
        B = points["body"]
        if max(np.abs(B.min(0) - side["body_aabb"]["min"]).max(), np.abs(B.max(0) - side["body_aabb"]["max"]).max()) > 2e-3:
            bad.append("body box %s %s differs from the json" % (B.min(0).round(4), B.max(0).round(4)))
    if "aabb" in side and max(np.abs(P.min(0) - side["aabb"]["min"]).max(), np.abs(P.max(0) - side["aabb"]["max"]).max()) > 2e-3:
        bad.append("box %s %s differs from the json" % (P.min(0).round(4), P.max(0).round(4)))
    if "materials" in side and set(side["materials"]) != used:
        bad.append("json materials differ: %s" % sorted(set(side["materials"]) ^ used))

    # Parts must have their skin on the outside: the signed volume says so. Many have no back where nobody sees it, which
    # spoils the sum over a whole mesh when it is spread wide, or that over its pieces: one of the two has to be right.
    for n, f in faces.items():
        o = f.reshape(-1, 3).mean(0)
        vol = np.einsum("ij,ij->i", f[:, 0] - o, np.cross(f[:, 1] - o, f[:, 2] - o)).sum() / 6
        if max(vol, part_volumes(f).sum()) <= 0:
            bad.append("%s: volume %.4f, inside out?" % (n, vol))

    # What is solid has one side only in the game. Whatever comes from outside must meet that side first, or it goes in and stays in.
    # What stands on the roofs has no underside, so the edges say nothing: shoot at it from all round.
    solid = [faces[n] for n in CLOSED if n in faces]
    if solid:
        A = np.concatenate(solid).astype(float)
        rng = np.random.default_rng(1)
        to = np.repeat(A, 4, axis=0)
        w = rng.dirichlet((1, 1, 1), len(to))
        to = np.einsum("ij,ijk->ik", w, to)
        way = rng.normal(size=to.shape)
        way /= np.linalg.norm(way, axis=1)[:, None]
        start = to + way * 60
        U, V = A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]
        N = np.cross(U, V)
        wrong = []
        for s, d in zip(start, -way):
            h = np.cross(d, V)
            det = np.einsum("ij,ij->i", U, h)
            det[np.abs(det) < 1e-12] = np.nan
            r = s - A[:, 0]
            u = np.einsum("ij,ij->i", r, h) / det
            k = np.cross(r, U)
            v = k @ d / det
            t = np.einsum("ij,ij->i", V, k) / det
            t = np.where((u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0), t, np.inf)
            i = int(np.argmin(t))
            if np.isfinite(t[i]) and N[i] @ d > 0 and np.sort(t)[1] - t[i] > 1e-3:
                wrong.append((s + d * t[i]).round(1).tolist())
        if len(wrong) > 0.001 * len(to):
            bad.append("solid from the wrong side in %d of %d places, as at %s" % (len(wrong), len(to), wrong[:6]))

    # What leaves an empty (light, shots) must not run into the model's own lamp glass or barrel straight away.
    A, near = np.concatenate(list(faces.values())), 0.05 * size.max()
    out = [(n, m[:3, 3], -m[:3, 2]) for n, m in at.items() if n not in faces and n.startswith(("headlight", "muzzle", "beam", "mouth"))]
    for q in side.get("lights", []):
        if q["parent"] is not None and q["parent"] not in at:
            bad.append("light %s hangs on %s, which does not exist" % (q["name"], q["parent"]))
            continue
        m = at[q["parent"]] if q["parent"] else np.eye(4)
        o = m[:3, :3] @ q["at"] + m[:3, 3]
        if "looks_along" in q:
            out.append(("light " + q["name"], o, m[:3, :3] @ q["looks_along"]))
        elif closest(o, A[:, 0], A[:, 1], A[:, 2]) < 0.15:
            bad.append("light %s touches the model" % q["name"])
    for n, o, way in out:
        share = blocked(o, way, A, near)
        if share > 0.25:
            bad.append("%s: %d %% of what leaves it runs into the model within %.2f" % (n, 100 * share, near))

    # Cars: wheels round their axles and on the ground, mounts on something solid, front at -z.
    if "wheel_fl" in want and not set(want) - set(names):
        for w in WHEELS:
            q = points[w] - at[w][:3, 3]
            r = np.hypot(q[:, 1], q[:, 2]).max()
            told = side.get("wheel_radii", {}).get(w, side["wheel_radius"])
            if abs(r - told) > 4e-3:
                bad.append("%s: radius %.4f, json says %.4f" % (w, r, told))
            off = np.abs(q.max(0) + q.min(0))[1:].max() / 2
            if off > 0.012:
                bad.append("%s: turns %.3f off its middle" % (w, off))
            if abs(points[w][:, 1].min()) > 0.012:
                bad.append("%s: lowest point %.3f, not on the ground" % (w, points[w][:, 1].min()))
        if not (at["wheel_fl"][0, 3] < 0 < at["wheel_fr"][0, 3] and at["wheel_fl"][2, 3] < 0 < at["wheel_rl"][2, 3]):
            bad.append("the wheels are at the wrong corners")
        F = faces["body"]
        for e in CAR_EMPTIES:
            if e.startswith("mount"):  # the plates have a hole for the pivot, so look at the plate round it
                h = deck(at[e][:3, 3], F)
                if (np.abs(h) < 0.006).sum() < 8 or h.max() > 0.006:  # some of the brackets have drilled holes
                    bad.append("%s: no flat plate round it: %s" % (e, h.round(3)))
                continue
            d = closest(at[e][:3, 3], F[:, 0], F[:, 1], F[:, 2])
            if d > (0.03 if e == "antenna" else 0.12):
                bad.append("%s floats %.3f from the body" % (e, d))
        for e in ("headlight_l", "headlight_r"):
            if at[e][2, 3] > -0.8:
                bad.append("%s is not at the front" % e)
        if abs(size[2] - (4.4 if id_ == "fat_tony" else 4.2)) > 0.02:
            bad.append("%.3f long" % size[2])

    print("%-10s %6d triangles  %6.3f x %6.3f x %6.3f  %2d nodes  %2d materials  folded %d (%.4f m2 of %.0f)  empty %d  %s%s"
          % (id_, total, *size, len(nodes), len(used), folded, folded_area, area_all, flat, " ".join(notes),
             "  ext " + ",".join(sorted(ext)) if ext else ""))
    for b in bad:
        print("     !! " + b)
    return not bad


def check_soft(path):
    """The worm, its remains, its mound and its hole."""
    bad = []
    id_ = os.path.splitext(os.path.basename(path))[0]
    mesh, looks, most = SOFT[id_]
    g = Glb(path)
    j, side = g.j, json.load(open(path[:-4] + ".json", encoding="utf-8"))
    names = [n["name"] for n in j["nodes"]]
    if len(set(names)) != len(names):
        bad.append("names used twice")
    for k in ("cameras", "animations"):
        if j.get(k):
            bad.append("has " + k)
    if len(j["meshes"]) != 1 or [n["name"] for n in j["nodes"] if "mesh" in n] != [mesh]:
        bad.append("meshes: %s" % [n["name"] for n in j["nodes"] if "mesh" in n])
    # What it is painted with, in the file and in the json, lies beside it.
    told = [q for m in side["materials"].values() for k, q in m.items() if k in ("diff", "nor", "arm")] if isinstance(side["materials"], dict) else []
    if sorted(told) != sorted(q["uri"] for q in j.get("images", [])):
        bad.append("pictures %s, json says %s" % ([q["uri"] for q in j.get("images", [])], told))
    for q in told:
        if not os.path.exists(os.path.join(os.path.dirname(path), q)):
            bad.append("no such picture: " + q)
    P, F, folded, area_all, total, used = [], [], 0.0, 0.0, 0, set()
    for p in j["meshes"][0]["primitives"]:
        mat = j["materials"][p["material"]]["name"]
        used.add(mat)
        A = p["attributes"]
        miss = [k for k in looks.get(mat, ()) if k not in A]
        if mat not in looks or miss:
            bad.append("material %s, without %s" % (mat, miss))
            continue
        v, nor, uv = (g.read(A[k]).astype(np.float64) for k in SOFT_LOOK)
        t = g.read(p["indices"]).reshape(-1, 3).astype(np.int64)
        if not all(np.isfinite(q).all() for q in (v, nor, uv)) or t.max() >= len(v):
            bad.append(mat + ": broken numbers")
            continue
        if abs(np.linalg.norm(nor, axis=1) - 1).max() > 2e-2:
            bad.append(mat + ": normals are not unit length")
        if mat == "body" and (uv.min() < 0 or uv.max() > 1):
            bad.append("uv from %.3f to %.3f" % (uv.min(), uv.max()))
        if "JOINTS_0" in A:
            joints, w = g.read(A["JOINTS_0"]), g.read(A["WEIGHTS_0"]).astype(np.float64)
            if joints.max() >= len(j["skins"][0]["joints"]) or abs(w.sum(1) - 1).max() > 1e-3 or w.min() < 0:
                bad.append("weights are wrong")
        fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        area = np.linalg.norm(fn, axis=1) / 2
        folded += area[((nor[t].sum(1) * fn).sum(1) < 0) & (area > 1e-9)].sum()
        area_all += area.sum()
        total += len(t)
        P.append(v)
        F.append(v[t])
    if used != set(looks):
        bad.append("materials %s" % sorted(used))
    if total != side["triangles"] or total > most:
        bad.append("%d triangles, json says %d, at most %d" % (total, side["triangles"], most))
    if folded > 0.01 * area_all:
        bad.append("%.2f of %.2f m2 look the other way than their corners" % (folded, area_all))
    P, F = np.concatenate(P), np.concatenate(F)
    if max(np.abs(P.min(0) - side["aabb"]["min"]).max(), np.abs(P.max(0) - side["aabb"]["max"]).max()) > 2e-3:
        bad.append("box %s %s differs from the json" % (P.min(0).round(3), P.max(0).round(3)))
    o = F.reshape(-1, 3).mean(0)
    if max(np.einsum("ij,ij->i", F[:, 0] - o, np.cross(F[:, 1] - o, F[:, 2] - o)).sum(), part_volumes(F).sum()) <= 0:
        bad.append("inside out?")
    bones = []
    if id_ == "bait":
        skin = j["skins"][0]
        bones = [names[i] for i in skin["joints"]]
        if bones != WORM or [b["name"] for b in side["bones"]] != WORM:
            bad.append("bones: %s" % bones)
        up = {c: i for i, n in enumerate(j["nodes"]) for c in n.get("children", [])}

        def world(i):
            m = matrix(j["nodes"][i])
            return world(up[i]) @ m if i in up else m

        inv = g.read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        for i, b, q in zip(skin["joints"], side["bones"], inv):
            m = world(i)
            if np.abs(m[:3, 3] - b["at"]).max() > 1e-3 or np.abs(m @ q - np.eye(4)).max() > 1e-4:
                bad.append("bone %s is not where it should be" % b["name"])
            if b["parent"] != (names[up[i]] if up[i] in skin["joints"] else None):
                bad.append("bone %s hangs on %s" % (b["name"], names[up[i]]))
        for k, q in side["points"].items():
            if q["bone"] not in WORM:
                bad.append("point %s on %s" % (k, q["bone"]))
        for i in range(12):
            if np.abs(np.array(side["bones"][i]["at"]) - (0, 10.0 / 12 * i, 0)).max() > 1e-3:
                bad.append("b%d is at %s" % (i, side["bones"][i]["at"]))
    print("%-10s %6d triangles  %6.3f x %6.3f x %6.3f  %2d bones  %2d materials  folded %.4f m2 of %.0f" % (id_, total, *(P.max(0) - P.min(0)), len(bones), len(used), folded, area_all))
    for b in bad:
        print("     !! " + b)
    return not bad


if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    base = next((os.path.abspath(a[5:]) for a in sys.argv if a.startswith("--in=")), os.path.join(ROOT, "game", "assets"))
    folders = [os.path.join(base, "vehicles"), os.path.join(base, "characters", "machines")]
    good = True
    for id_ in [*WANT, *SOFT]:
        if want and id_ not in want:
            continue
        path = next((p for p in (os.path.join(d, id_ + ".glb") for d in folders) if os.path.exists(p)), None)
        if path is None:
            print("%-10s !! no such file" % id_)
            good = False
            continue
        good = (check_soft if id_ in SOFT else check)(path) and good
    print("ALL GOOD" if good else "NOT GOOD")
    sys.exit(0 if good else 1)
