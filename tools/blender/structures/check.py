"""Look over the finished GLBs: names, materials, pictures, attributes, lettering that is mirrored or upside down, parts that
hang in the air, closed collision, where the visible surface and the collision disagree, and surfaces that show their back (the
game does not draw those). Reads the files as they are, so it also catches what the exporter did.

blender -b --factory-startup -P check.py -- [ids ...] [--only-backs]"""
import glob
import json
import os
import random
import re
import struct
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "structures")
MATS = json.load(open(os.path.join(ROOT, "game", "maps", "env_materials.json"), encoding="utf-8"))
MATS = MATS.get("materials", MATS)
NUM = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
DIM = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
# pictures that may face any way: tyre marks, road paint, tar, straw, door numbers hanging by one screw, and THIS SIDE UP, which is not
LAMP = re.compile(r"lamp_\d+_(flood|spot|warm|cool|green|red)$")
NO_COL = {"rim_lamp"}                           # drawn many times and out of reach
NO_TEXT = {"skid", "skid_dark", "road", "tar", "straw", "motel_numbers", "this_side"}


def load(path):
    b = open(path, "rb").read()
    assert b[:4] == b"glTF"
    n = struct.unpack("<I", b[12:16])[0]
    js = json.loads(b[20:20 + n])
    return js, b[20 + n + 8:]


def accessor(js, bin_, i):
    a = js["accessors"][i]
    v = js["bufferViews"][a["bufferView"]]
    t, k = np.dtype(NUM[a["componentType"]]), DIM[a["type"]]
    o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    st = v.get("byteStride") or t.itemsize * k
    if st == t.itemsize * k:
        return np.frombuffer(bin_, t, a["count"] * k, o).reshape(-1, k)
    return np.stack([np.frombuffer(bin_, t, k, o + st * j) for j in range(a["count"])])


def place(js):
    """Puts the world matrix (axes of the file) of every node into it as "world"."""
    N = js["nodes"]

    def own(n):
        m = np.eye(4)
        x, y, z, w = n.get("rotation", (0, 0, 0, 1))
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", (1, 1, 1)), float)
        m[:3, 3] = n.get("translation", (0, 0, 0))
        return m

    def walk(i, M):
        N[i]["world"] = M @ own(N[i])
        for c in N[i].get("children", []):
            walk(c, N[i]["world"])
    for i in set(range(len(N))) - {c for n in N for c in n.get("children", [])}:
        walk(i, np.eye(4))


def mesh(js, bin_, node):
    """Points in Blender axes, triangles, material of each triangle."""
    P, T, M, off = [], [], [], 0
    W = node.get("world", np.eye(4))
    for pr in js["meshes"][node["mesh"]]["primitives"]:
        p = accessor(js, bin_, pr["attributes"]["POSITION"]).astype(float) @ W[:3, :3].T + W[:3, 3]
        t = accessor(js, bin_, pr["indices"]).reshape(-1, 3).astype(int)
        P.append(np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1))
        T.append(t + off)
        M += [js["materials"][pr["material"]]["name"] if "material" in pr else ""] * len(t)
        off += len(p)
    return np.concatenate(P), np.concatenate(T), M


def lettering(js, bin_, node):
    """Pictures that read backwards, or stand on their head on a wall, seen from the side their faces look to."""
    area = {}
    for pr in js["meshes"][node["mesh"]]["primitives"]:
        name = js["materials"][pr["material"]]["name"] if "material" in pr else ""
        if not name.startswith("sign_") or name[5:] in NO_TEXT:
            continue
        p = accessor(js, bin_, pr["attributes"]["POSITION"]).astype(float)
        uv = accessor(js, bin_, pr["attributes"]["TEXCOORD_0"]).astype(float)
        t = accessor(js, bin_, pr["indices"]).reshape(-1, 3).astype(int)
        a, b = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]
        (u1, v1), (u2, v2) = (uv[t[:, 1]] - uv[t[:, 0]]).T, (uv[t[:, 2]] - uv[t[:, 0]]).T
        v1, v2 = -v1, -v2                        # in the file v runs down the picture
        n = np.cross(a, b)
        size = np.linalg.norm(n, axis=1) / 2
        turn = u1 * v2 - u2 * v1                 # which way round the three corners go in the picture
        up = (b * u1[:, None] - a * u2[:, None]) / np.where(turn == 0, 1, turn)[:, None]
        wall = np.abs(n[:, 1]) < 1.4 * size      # y is up in the file; flat lying pictures have no upside down
        q = area.setdefault(name, [0.0, 0.0, 0.0])
        q[0] += size.sum()
        q[1] += size[turn < 0].sum()
        q[2] += size[wall & (up[:, 1] < 0)].sum()
    out = []
    for name, (al, back, head) in sorted(area.items()):
        if back > 0.02 * al:
            out.append(f"{name} mirrored on {100 * back / al:.0f}% of {al:.1f} m2")
        if head > 0.02 * al:
            out.append(f"{name} upside down on {100 * head / al:.0f}% of {al:.1f} m2")
    return out


def floating(P, T, mats, A, reach=0.03, step=0.12):
    """Parts that touch neither the ground nor anything that stands on it: (gap, size, material, middle)."""
    q = np.unique(np.round(P, 4), axis=0, return_inverse=True)[1].reshape(-1)[T]
    up = list(range(int(q.max()) + 1))

    def root(i, up):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for a, b, c in q.tolist():
        a, b, c = root(a, up), root(b, up), root(c, up)
        up[b] = a
        up[root(c, up)] = a
    part = np.array([root(int(a), up) for a in q[:, 0]])                # one number for each piece in one skin
    ids, part = np.unique(part, return_inverse=True)
    link = list(range(len(ids) + 1))                                     # the last one is the ground
    tris = [[] for _ in ids]
    for i, k in enumerate(part):
        tris[k].append(i)

    def spots(k):
        for i in tris[k]:
            c = P[T[i]]
            yield c.mean(0)
            for a, b in ((0, 1), (1, 2), (2, 0)):
                n = max(1, int(np.linalg.norm(c[b] - c[a]) / step))
                for j in range(n):
                    yield c[a] + (c[b] - c[a]) * j / n
    near = {}                                                            # what comes closest to each piece, for those that touch nothing
    for k in range(len(ids)):
        seen = set()
        for w in spots(k):
            if w[2] < 0.03:
                link[root(k, link)] = root(len(ids), link)
            for h in A.find_nearest_range(Vector(w), reach * 8):
                o = part[h[2]]
                if o == k or o in seen:
                    continue
                if h[3] <= reach:
                    seen.add(o)
                    link[root(k, link)] = root(int(o), link)
                elif h[3] < near.get((k, o), 9.0):
                    near[k, o] = h[3]
    groups = {}
    for k in range(len(ids)):
        groups.setdefault(root(k, link), []).append(k)
    big = max(groups, key=lambda g: sum(len(tris[k]) for k in groups[g]))
    out = []
    for g, ks in groups.items():
        if g in (big, root(len(ids), link)):
            continue
        f = [i for k in ks for i in tris[k]]
        c = P[T[f]].reshape(-1, 3)
        inside = set(ks)
        gap = min([d for (a, b), d in near.items() if (a in inside) != (b in inside)] + [max(float(c[:, 2].min()), 0.0) if c[:, 2].min() < reach * 8 else 9.0])
        out.append((round(gap, 3), round(float(np.linalg.norm(c.max(0) - c.min(0))), 2), mats[f[0]], tuple(round(float(x), 2) for x in (c.max(0) + c.min(0)) / 2)))
    return sorted(out, reverse=True)


def tree(p, t):
    return BVHTree.FromPolygons([tuple(q) for q in p], [tuple(q) for q in t.tolist()])


def ups(bvh, x, y, top, lo, flat=0.6):
    """Heights of all upward looking surfaces on a vertical line."""
    out, z = [], top
    for _ in range(40):
        h = bvh.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)), z - lo)
        if h[0] is None:
            break
        if h[1].z > flat:
            out.append(h[0].z)
        z = h[0].z - 0.004
    return out


def clusters(pts, step, least=0.6):
    """Neighbouring samples with a similar difference: (area, difference, x, y, z)."""
    todo = {(round(x / step), round(y / step), round(z / 0.8)): (x, y, z, d) for x, y, z, d in pts}
    out = []
    while todo:
        k, first = todo.popitem()
        st, got = [k], [first]
        while st:
            a, b, c = st.pop()
            for da in (-1, 0, 1):
                for db in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        q = (a + da, b + db, c + dc)
                        if q in todo:
                            got.append(todo.pop(q))
                            st.append(q)
        area = len(got) * step * step
        if area >= least:
            g = np.array(got)
            out.append((round(area, 1), round(float(np.median(g[:, 3])), 3), *(round(float(q), 1) for q in g[:, :3].mean(0))))
    return sorted(out, reverse=True)


def backs(A, B, mats, lo, hi, n=40000, seed=1):
    """Look around from random places a car could be at. A hit on the back of a face is fine if the front of another one lies
    right behind it; otherwise the player would look through the thing. Returns the share of bad looks and where they are."""
    rng = random.Random(seed)
    m = 7.0
    up = Vector((0, 0, 1))
    bad, seen, tries = {}, 0, 0
    while seen < n and tries < n * 6:
        tries += 1
        o = Vector((rng.uniform(lo[0] - m, hi[0] + m), rng.uniform(lo[1] - m, hi[1] + m), rng.uniform(0.5, max(hi[2], 3) + 5) if rng.random() < 0.6 else rng.uniform(0.5, 3.0)))
        if A.find_nearest(o, 0.5)[0] is not None:
            continue
        k, p = 0, o.copy()                       # inside the collision?
        while k < 60:
            h = B.ray_cast(p, up)
            if h[0] is None:
                break
            k, p = k + 1, h[0] + up * 0.001
        if k % 2:
            continue
        for _ in range(6):
            t = Vector((rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1]), rng.uniform(max(lo[2], 0.0), hi[2])))
            d = (t - o).normalized()
            h = A.ray_cast(o, d)
            if h[0] is None or h[0].z < 0.02:
                continue
            seen += 1
            if h[1].dot(d) <= 0 or mats[h[2]].startswith("sign_"):
                continue
            q = A.ray_cast(h[0] + d * 0.0005, d)
            if q[0] is not None and q[1].dot(d) < 0 and (q[0] - h[0]).length * abs(h[1].dot(d)) < 0.03:
                continue
            c = (round(h[0].x / 1.0), round(h[0].y / 1.0), round(h[0].z / 1.0), mats[h[2]])
            bad.setdefault(c, []).append(h[0])
    out = sorted(((len(v), k[3], tuple(round(q, 1) for q in sum(v, Vector()) / len(v))) for k, v in bad.items()), reverse=True)
    return 100 * sum(q[0] for q in out) / max(seen, 1), out


def check(sid, step=0.25, only_backs=False):
    bad = []
    js, bin_ = load(os.path.join(OUT, sid + ".glb"))
    for k in ("images", "textures", "cameras", "animations", "skins"):
        if js.get(k):
            bad.append(f"has {k}")
    if "KHR_lights_punctual" in js.get("extensionsUsed", []):
        bad.append("has lights")
    place(js)
    nodes = {n["name"]: n for n in js["nodes"] if "mesh" in n}
    if sid not in nodes or (sid + "_col" not in nodes and sid not in NO_COL):
        bad.append(f"nodes {sorted(nodes)}")
    lamps = [n["name"] for n in js["nodes"] if "mesh" not in n]
    bad += [f"empty {q}" for q in lamps if not LAMP.match(q)]
    if sum(bool(LAMP.match(q)) for q in lamps) > (6 if sid == "hangar_a" else 4):
        bad.append(f"{len(lamps)} lamps")
    bad += [f"{k} has no {k}_col: the game makes its collision from what one sees" for k in nodes if not k.endswith("_col") and k + "_col" not in nodes and sid not in NO_COL]
    for n in nodes.values():
        if "scale" in n or "matrix" in n or (("translation" in n or "rotation" in n) and n["name"] in (sid, sid + "_col")):
            bad.append(f"transform on {n['name']}")
        if n["name"].endswith("_col"):
            continue
        for pr in js["meshes"][n["mesh"]]["primitives"]:
            for a in ("NORMAL", "TEXCOORD_0", "COLOR_0"):
                if a not in pr["attributes"]:
                    bad.append(f"{n['name']} lacks {a}")
        bad += lettering(js, bin_, n)
    for m in js.get("materials", []):
        n = m["name"]
        if n.startswith("sign_"):
            if not os.path.exists(os.path.join(OUT, "signs", n[5:] + ".png")):
                bad.append(f"no picture for {n}")
        elif n not in MATS:
            bad.append(f"unknown material {n}")
    vis = [mesh(js, bin_, n) for k, n in nodes.items() if not k.endswith("_col")]
    P = np.concatenate([a for a, _, _ in vis])
    off = np.cumsum([0] + [len(a) for a, _, _ in vis])
    T = np.concatenate([t + o for (_, t, _), o in zip(vis, off)])
    if sid + "_col" not in nodes:
        print("CHECK", sid, "| tris", len(T), "| no collision |", "; ".join(bad) or "ok")
        return bad
    p2, t2, _ = mesh(js, bin_, nodes[sid + "_col"])
    if np.isnan(P).any() or np.isnan(p2).any():
        bad.append("NaN")
    # closed: every edge of the welded collision is used by an even number of triangles
    q = np.unique(np.round(p2, 4), axis=0, return_inverse=True)[1].reshape(-1)[t2]
    e = np.sort(np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]]), 1)
    e = e[e[:, 0] != e[:, 1]]
    odd = int((np.unique(e, axis=0, return_counts=True)[1] % 2).sum())
    A, B = tree(P, T), tree(p2, t2)
    share, where = backs(A, B, [k for _, _, m in vis for k in m], P.min(0), P.max(0))
    print("CHECK", sid, "| backs", f"{share:.2f}%", where[:9])
    print("CHECK", sid, "| in the air", floating(P, T, [k for _, _, m in vis for k in m], A)[:12])
    if only_backs:
        print("CHECK", sid, "|", "; ".join(bad) or "ok")
        return bad
    lo, hi = np.minimum(P.min(0), p2.min(0)), np.maximum(P.max(0), p2.max(0))
    step = max(step, max(hi[0] - lo[0], hi[1] - lo[1]) / 160)
    sink, ghost, same, tot = [], [], 0, 0
    for x in np.arange(lo[0] + step * 0.37, hi[0], step):
        for y in np.arange(lo[1] + step * 0.41, hi[1], step):
            a = ups(A, x, y, hi[2] + 0.5, max(lo[2] - 0.5, -30))
            b = ups(B, x, y, hi[2] + 0.5, max(lo[2] - 0.5, -30))
            for z in b:
                if z < -0.12 and lo[2] > -1.7:
                    continue                    # feet in the ground
                tot += 1
                d = min(((q_ - z) for q_ in a), key=abs, default=9.0)
                if abs(d) <= 0.03:
                    same += 1
                else:
                    ghost.append((x, y, z, max(-1.0, min(1.0, d))))
            for z in a:
                d = min(((z - q_) for q_ in b), key=abs, default=9.0)
                if abs(d) > 0.03 and z > 0.05:
                    sink.append((x, y, z, max(-1.0, min(1.0, d))))
    print("CHECK", sid, "| tris", len(T), len(t2), "| odd edges", odd, "| floor match", f"{100 * same / max(tot, 1):.0f}%", "|", "; ".join(bad) or "ok")
    print("   collision without surface (area, visible minus collision, x, y, z):", clusters(ghost, step)[:7])
    print("   surface without collision (area, visible minus collision, x, y, z):", clusters(sink, step)[:7])
    return bad


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ids = [q for q in a if not q.startswith("--")] or sorted(os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(OUT, "*.glb")))
    n = sum(bool(check(i, only_backs="--only-backs" in a)) for i in ids)
    used = set()
    for f in glob.glob(os.path.join(OUT, "*.glb")):
        used |= {m["name"][5:] for m in load(f)[0].get("materials", []) if m["name"].startswith("sign_")}
    have = {os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(OUT, "signs", "*.png"))}
    print("SIGNS used", len(used), "| drawn but not used on any structure:", sorted(have - used), "| missing:", sorted(used - have))
    print("DONE", len(ids), "structures,", n, "with problems")


if __name__ == "__main__":
    main()
