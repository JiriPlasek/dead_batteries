"""Tools for soft things that are painted and built without Blender: noise, height maps, and a writer for .glb files with a
skeleton in them. numpy only. Everything in here is in the axes of the engine: x right, y up, -z in front, metres.
"""
import json
import math
import struct

import numpy as np

TAU = math.tau


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def srgb(h):
    """'8a4b3f' as floats, in the space pictures are saved in."""
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def over(c, colour, a):
    """Paints a colour over a picture (h, w, 3), as thick as a (h, w)."""
    a = np.clip(a, 0.0, 1.0)[..., None].astype(np.float32)
    c *= 1.0 - a
    c += np.asarray(colour, np.float32) * a
    return c


# --- Noise --------------------------------------------------------------------------------------------------------------------

def _grid(seed, n=64):
    return np.random.default_rng(seed).random((n, n, n), np.float32)


_grids = {}


def noise(p, freq, seed=0):
    """Smooth noise from 0 to 1 at places in space (..., 3)."""
    g = _grids.setdefault(seed % 7, _grid(seed % 7))
    q = np.asarray(p, np.float32) * np.asarray(freq, np.float32) + np.float32(seed * 11.37)
    i = np.floor(q).astype(np.int32)
    f = q - i
    f = f * f * (3 - 2 * f)
    i &= 63
    j = (i + 1) & 63
    x0, y0, z0 = i[..., 0], i[..., 1], i[..., 2]
    x1, y1, z1 = j[..., 0], j[..., 1], j[..., 2]
    fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    a = g[x0, y0, z0] * (1 - fx) + g[x1, y0, z0] * fx
    b = g[x0, y1, z0] * (1 - fx) + g[x1, y1, z0] * fx
    c = g[x0, y0, z1] * (1 - fx) + g[x1, y0, z1] * fx
    d = g[x0, y1, z1] * (1 - fx) + g[x1, y1, z1] * fx
    a = a * (1 - fy) + b * fy
    c = c * (1 - fy) + d * fy
    return a * (1 - fz) + c * fz


def fbm(p, freq, octaves=4, seed=0, gain=0.5):
    out, amp, total = 0.0, 1.0, 0.0
    freq = np.asarray(freq, np.float32)
    for k in range(octaves):
        out = out + noise(p, freq * 2.03 ** k, seed + k * 3 + 1) * amp
        total += amp
        amp *= gain
    return out / total


def ridges(p, freq, octaves=3, seed=0):
    """Thin branching lines: 1 on a line, falling to 0 beside it."""
    out, amp, total = 0.0, 1.0, 0.0
    for k in range(octaves):
        out = out + (1 - np.abs(noise(p, np.asarray(freq, np.float32) * 2.0 ** k, seed + k * 5 + 2) * 2 - 1)) * amp
        total += amp
        amp *= 0.5
    return out / total


def cells(p, freq, seed=0):
    """Distance to the nearest and the second nearest of points strewn in space, and a number per point."""
    q = np.asarray(p, np.float32) * np.asarray(freq, np.float32)
    i = np.floor(q).astype(np.int32)
    f = q - i
    r = np.random.default_rng(1000 + seed).random((32, 32, 32, 4), np.float32)
    one = np.full(q.shape[:-1], 9.0, np.float32)
    two = one.copy()
    who = np.zeros_like(one)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                o = np.array((dx, dy, dz), np.int32)
                c = r[(i[..., 0] + dx) & 31, (i[..., 1] + dy) & 31, (i[..., 2] + dz) & 31]
                d = np.sqrt(((o + c[..., :3] - f) ** 2).sum(-1))
                near = d < one
                two = np.where(near, one, np.minimum(two, d))
                who = np.where(near, c[..., 3], who)
                one = np.where(near, d, one)
    return one, two, who


def bump(h, mx, my, wrap=True, strength=1.0):
    """Normal map of heights h in metres. mx, my: metres a pixel is wide and high (numbers or arrays).
    Right is +x, up in the picture is +y, as Godot and glTF want it."""
    up, down = (np.roll(h, 1, 0), np.roll(h, -1, 0)) if wrap else (np.vstack([h[:1], h[:-1]]), np.vstack([h[1:], h[-1:]]))
    left, right = np.hstack([h[:, :1], h[:, :-1]]), np.hstack([h[:, 1:], h[:, -1:]])
    return -(right - left) / (2 * mx) * strength, -(up - down) / (2 * my) * strength


def pack_normal(nx, ny):
    n = np.stack([nx, ny, np.ones_like(nx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n


def blur(a, r):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(a, r, mode=("wrap", "nearest"))


# --- Meshes -------------------------------------------------------------------------------------------------------------------

class Skin:
    """Triangles with pictures and bones on them. Points are added as they are drawn: a corner per (place, normal, uv)."""

    def __init__(self):
        self.v, self.n, self.t, self.j, self.w, self.f = [], [], [], [], [], []
        self.count = 0
        self.parts = {}

    def add(self, name, v, n, uv, joints, weights, faces):
        v = np.asarray(v, float).reshape(-1, 3)
        faces = np.asarray(faces, int).reshape(-1, 3)
        n = np.asarray(n, float).reshape(-1, 3)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        j = np.zeros((len(v), 4), np.uint8)
        w = np.zeros((len(v), 4), np.float32)
        joints = np.broadcast_to(np.asarray(joints), (len(v), np.asarray(joints).shape[-1]))
        weights = np.broadcast_to(np.asarray(weights, float), (len(v), np.asarray(weights).shape[-1]))
        j[:, :joints.shape[1]] = joints
        w[:, :weights.shape[1]] = weights
        w /= w.sum(1, keepdims=True)
        j[w <= 0] = 0
        # No triangles without area.
        a, b, c = v[faces[:, 0]], v[faces[:, 1]], v[faces[:, 2]]
        faces = faces[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-7]
        self.v.append(v)
        self.n.append(n)
        self.t.append(np.asarray(uv, float).reshape(-1, 2))
        self.j.append(j)
        self.w.append(w)
        self.f.append(faces + self.count)
        self.count += len(v)
        self.parts[name] = self.parts.get(name, 0) + len(faces)
        return self

    def joined(self):
        """Points that nothing uses are dropped and equal ones are merged."""
        v, n, t, j, w, f = (np.concatenate(q) for q in (self.v, self.n, self.t, self.j, self.w, self.f))
        key = np.concatenate([v.round(5), n.round(3), t.round(6), j, w.round(4)], 1)
        _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
        back = back.reshape(-1)
        f = back[f]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
        used = np.unique(f)
        at = np.full(len(first), -1)
        at[used] = np.arange(len(used))
        k = first[used]
        return v[k], n[k], t[k], j[k], w[k], at[f]

    def triangles(self):
        return sum(len(f) for f in self.f)


def face_normals(v, f):
    """Smooth normals of a mesh, every triangle counted by its angle."""
    v = np.asarray(v, float)
    f = np.asarray(f, int)
    n = np.zeros_like(v)
    # Points at the same place shade as one.
    _, idx = np.unique(v.round(5), axis=0, return_inverse=True)
    idx = idx.reshape(-1)
    s = np.zeros((idx.max() + 1, 3))
    p = v[f]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    for k in range(3):
        a, b = p[:, (k + 1) % 3] - p[:, k], p[:, (k + 2) % 3] - p[:, k]
        c = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12)
        np.add.at(s, idx[f[:, k]], fn * np.arccos(np.clip(c, -1, 1))[:, None])
    n = s[idx]
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def strip(a, b, closed=True):
    """Triangles between two rows of as many points, given by number; counter-clockwise when a lies below b and the rows run
    to the right."""
    a, b = np.asarray(a), np.asarray(b)
    a2, b2 = np.roll(a, -1), np.roll(b, -1)
    if not closed:
        a, b, a2, b2 = a[:-1], b[:-1], a2[:-1], b2[:-1]
    return np.concatenate([np.stack([a, a2, b2], 1), np.stack([a, b2, b], 1)])


def _pad(b, fill=b"\0"):
    return b + fill * (-len(b) % 4)


def write_glb(path, meshes, bones=None, materials=(), root="root"):
    """meshes: [{name, material, v, n, uv, (j, w), f, (parent), (at), (col)}]. One with j and w hangs in the skeleton.
    bones: [(name, parent or None, head, basis 3x3 in the model)]. materials: name -> glTF material without the name."""
    blob, views, acc = bytearray(), [], []

    def put(a, target, kind, comp, minmax=False, norm=False):
        a = np.ascontiguousarray(a)
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, **({"target": target} if target else {})})
        d = {"bufferView": len(views) - 1, "componentType": comp, "count": len(a), "type": kind}
        if minmax:
            d["min"], d["max"] = [float(x) for x in a.min(0)], [float(x) for x in a.max(0)]
        if norm:
            d["normalized"] = True
        blob.extend(a.tobytes())
        acc.append(d)
        return len(acc) - 1

    names = list(dict(materials))
    nodes, out = [{"name": root, "children": []}], []
    skin = None
    if bones:
        first = len(nodes)
        num = {b[0]: first + i for i, b in enumerate(bones)}
        world = {}
        for name, up, head, basis in bones:
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = basis, head
            world[name] = m
        for name, up, head, basis in bones:
            m = np.linalg.inv(world[up]) @ world[name] if up else world[name]
            n = {"name": name, "translation": [float(round(x, 6)) for x in m[:3, 3]]}
            q = quat(m[:3, :3])
            if abs(q[3]) < 1 - 1e-9:
                n["rotation"] = [float(x) for x in q]
            nodes.append(n)
        for name, up, *_ in bones:
            (nodes[num[up]] if up else nodes[0]).setdefault("children", []).append(num[name])
        inv = np.stack([np.linalg.inv(world[b[0]]).T for b in bones]).astype(np.float32)
        skin = {"joints": [num[b[0]] for b in bones], "skeleton": num[bones[0][0]],
                "inverseBindMatrices": put(inv.reshape(len(bones), 16), None, "MAT4", 5126)}
    for m in meshes:
        A = {"POSITION": put(m["v"].astype(np.float32), 34962, "VEC3", 5126, True),
             "NORMAL": put(m["n"].astype(np.float32), 34962, "VEC3", 5126),
             "TEXCOORD_0": put(m["uv"].astype(np.float32), 34962, "VEC2", 5126)}
        if "col" in m:
            c = np.round(np.clip(np.concatenate([m["col"], np.ones((len(m["col"]), 1))], 1), 0, 1) * 65535).astype(np.uint16)
            A["COLOR_0"] = put(c, 34962, "VEC4", 5123, norm=True)
        if "j" in m:
            A["JOINTS_0"] = put(m["j"].astype(np.uint8), 34962, "VEC4", 5121)
            A["WEIGHTS_0"] = put(m["w"].astype(np.float32), 34962, "VEC4", 5126)
        prims = []
        for mat, f in (m["f"].items() if isinstance(m["f"], dict) else [(m["material"], m["f"])]):
            big = len(m["v"]) > 65535
            prims.append({"attributes": A, "material": names.index(mat),
                          "indices": put(f.reshape(-1).astype(np.uint32 if big else np.uint16), 34963, "SCALAR", 5125 if big else 5123)})
        out.append({"name": m["name"], "primitives": prims})
        n = {"name": m["name"], "mesh": len(out) - 1}
        if "at" in m:
            n["translation"] = [float(x) for x in m["at"]]
        if "j" in m:
            n["skin"] = 0
        nodes.append(n)
        nodes[0]["children"].append(len(nodes) - 1)
    images, textures, mats = [], [], []
    for name, d in dict(materials).items():
        d = json.loads(json.dumps(d))
        for slot in (d.get("pbrMetallicRoughness", {}), d):
            for k, x in list(slot.items()):
                if k.endswith("Texture") and "file" in x:
                    if x["file"] not in images:
                        images.append(x["file"])
                        textures.append({"source": len(images) - 1, "sampler": 0})
                    slot[k] = {"index": images.index(x.pop("file")), **x}
        mats.append({"name": name, **d})
    j = {"asset": {"version": "2.0", "generator": "dead batteries fleshkit"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": nodes,
         "meshes": out, "materials": mats, "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    if skin:
        j["skins"] = [skin]
    if images:
        j["images"] = [{"uri": f, "mimeType": "image/png" if f.endswith(".png") else "image/jpeg"} for f in images]
        j["textures"], j["samplers"] = textures, [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    if any("KHR_materials_unlit" in m.get("extensions", {}) for m in mats):
        j["extensionsUsed"] = ["KHR_materials_unlit"]
    a, b = _pad(json.dumps(j, separators=(",", ":")).encode(), b" "), _pad(bytes(blob))
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(a) + 8 + len(b)))
        f.write(struct.pack("<I4s", len(a), b"JSON") + a + struct.pack("<I4s", len(b), b"BIN\0") + b)


def quat(r):
    """x, y, z, w of a rotation matrix."""
    t = np.trace(r)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = ((r[2, 1] - r[1, 2]) / s, (r[0, 2] - r[2, 0]) / s, (r[1, 0] - r[0, 1]) / s, s / 4)
    else:
        i = int(np.argmax(np.diag(r)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(max(1 + r[i, i] - r[j, j] - r[k, k], 1e-12)) * 2
        q = [0.0] * 4
        q[i], q[j], q[k], q[3] = s / 4, (r[j, i] + r[i, j]) / s, (r[k, i] + r[i, k]) / s, (r[k, j] - r[j, k]) / s
    q = np.array(q)
    return q / np.linalg.norm(q)


def posed(v, n, j, w, bones, turn):
    """The mesh with some bones turned: {name: 3x3 in the bone's own axes}."""
    names = [b[0] for b in bones]
    rest, now = {}, {}
    for name, up, head, basis in bones:
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = basis, head
        rest[name] = m
        r = np.eye(4)
        r[:3, :3] = turn.get(name, np.eye(3))
        local = np.linalg.inv(rest[up]) @ m if up else m
        now[name] = (now[up] if up else np.eye(4)) @ local @ r
    M = np.stack([now[k] @ np.linalg.inv(rest[k]) for k in names])
    S = np.einsum("vk,vkab->vab", w, M[j])
    p = np.einsum("vab,vb->va", S[:, :3, :3], v) + S[:, :3, 3]
    q = np.einsum("vab,vb->va", S[:, :3, :3], n)
    return p, q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9), now
