"""Small glTF binary reader and writer. The writer takes numpy data in Blender axes
(Z up, front +Y) and writes Y up, front -Z. No images are ever embedded."""
import base64
import json
import pathlib
import struct

import numpy as np

from .common import B2G, mat_from_q, q_continuous, q_from_mat, q_mul, q_slerp, to_gltf

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Writer:
    def __init__(self, name):
        self.g = {"asset": {"version": "2.0", "generator": "dead_batteries character tools"}, "scene": 0,
                  "scenes": [{"name": name, "nodes": [0]}], "nodes": [{"name": name, "children": []}], "accessors": [],
                  "bufferViews": [], "buffers": [], "meshes": [], "materials": [], "skins": [], "animations": []}
        self.bin = bytearray()

    def acc(self, a, kind, target=None, minmax=False, normalized=False):
        a = np.ascontiguousarray(a)
        ct = {np.dtype(v): k for k, v in CT.items()}[a.dtype]
        while len(self.bin) % 4:
            self.bin.append(0)
        bv = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": a.nbytes}
        if target:
            bv["target"] = target
        self.bin += a.tobytes()
        self.g["bufferViews"].append(bv)
        n = a.size // NC[kind]
        d = {"bufferView": len(self.g["bufferViews"]) - 1, "componentType": ct, "count": n, "type": kind}
        if normalized:
            d["normalized"] = True
        if minmax:
            b = a.reshape(n, -1)
            d["min"], d["max"] = [float(x) for x in b.min(0)], [float(x) for x in b.max(0)]
        self.g["accessors"].append(d)
        return len(self.g["accessors"]) - 1

    def material(self, name, double_sided=False, cutout=False):
        for i, m in enumerate(self.g["materials"]):
            if m["name"] == name:
                return i
        m = {"name": name, "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.8}}
        if double_sided:
            m["doubleSided"] = True
        if cutout:
            m["alphaMode"] = "MASK"
        self.g["materials"].append(m)
        return len(self.g["materials"]) - 1

    def skeleton(self, names, parents, Rw, Pw):
        """Rw (n,3,3), Pw (n,3): rest frames in Blender world axes. Returns skin index."""
        n = len(names)
        R = np.einsum("ij,njk->nik", B2G, Rw)
        P = to_gltf(Pw)
        base = len(self.g["nodes"])
        q = np.empty((n, 4))
        for i in range(n):
            p = parents[i]
            if p < 0:
                r, t = R[i], P[i]
            else:
                r, t = R[p].T @ R[i], R[p].T @ (P[i] - P[p])
            q[i] = q_from_mat(r)
            if q[i, 3] < 0:
                q[i] = -q[i]
            self.g["nodes"].append({"name": names[i], "translation": [float(x) for x in np.round(t, 7)],
                                    "rotation": [float(x) for x in q[i]]})
        for i in range(n):
            if parents[i] >= 0:
                self.g["nodes"][base + parents[i]].setdefault("children", []).append(base + i)
            else:
                self.g["nodes"][0]["children"].append(base + i)
        ibm = np.zeros((n, 4, 4), np.float32)
        for i in range(n):
            ibm[i, :3, :3] = R[i].T
            ibm[i, :3, 3] = -R[i].T @ P[i]
            ibm[i, 3, 3] = 1
        a = self.acc(ibm.transpose(0, 2, 1).astype(np.float32), "MAT4")
        self.g["skins"].append({"name": "skin", "joints": list(range(base, base + n)), "inverseBindMatrices": a,
                                "skeleton": base + int(np.nonzero(np.asarray(parents) < 0)[0][0])})
        self.bone_base, self.parents, self.names = base, np.asarray(parents), list(names)
        return len(self.g["skins"]) - 1

    def mesh(self, name, prims, skin=None, parent=0, node_extra=None):
        """prims: list of dicts co, no, uv, tri and optional ta (n,4), joints (n,4), weights (n,4), material (name), ..."""
        out = []
        for p in prims:
            at = {"POSITION": self.acc(to_gltf(p["co"]).astype(np.float32), "VEC3", 34962, True),
                  "NORMAL": self.acc(to_gltf(p["no"]).astype(np.float32), "VEC3", 34962)}
            if p.get("ta") is not None:
                t = np.concatenate([to_gltf(p["ta"][:, :3]), p["ta"][:, 3:4]], 1)
                at["TANGENT"] = self.acc(t.astype(np.float32), "VEC4", 34962)
            if p.get("uv") is not None:
                uv = np.stack([p["uv"][:, 0], 1.0 - p["uv"][:, 1]], -1)
                at["TEXCOORD_0"] = self.acc(uv.astype(np.float32), "VEC2", 34962)
            if p.get("uv2") is not None:  # two plain numbers per vertex, v is not turned over
                at["TEXCOORD_1"] = self.acc(p["uv2"].astype(np.float32), "VEC2", 34962)
            if p.get("col") is not None:  # linear
                c = np.asarray(p["col"], float)
                c = np.concatenate([c, np.ones((len(c), 1))], 1) if c.shape[1] == 3 else c
                at["COLOR_0"] = self.acc(np.round(c.clip(0, 1) * 255).astype(np.uint8), "VEC4", 34962, normalized=True)
            if p.get("joints") is not None:
                at["JOINTS_0"] = self.acc(p["joints"].astype(np.uint8), "VEC4", 34962)
                at["WEIGHTS_0"] = self.acc(p["weights"].astype(np.float32), "VEC4", 34962)
            tri = np.asarray(p["tri"])
            idx = tri.astype(np.uint16 if len(p["co"]) < 65535 else np.uint32).ravel()
            pr = {"attributes": at, "indices": self.acc(idx, "SCALAR", 34963)}
            if p.get("material"):
                pr["material"] = self.material(p["material"], p.get("double_sided", False), p.get("cutout", False))
            if p.get("morphs"):
                pr["targets"] = [{"POSITION": self.acc(to_gltf(d).astype(np.float32), "VEC3", 34962, True),
                                  **({"NORMAL": self.acc(to_gltf(dn).astype(np.float32), "VEC3", 34962)} if dn is not None else {})} for _, d, dn in p["morphs"]]
            out.append(pr)
        m = {"name": name, "primitives": out}
        if prims[0].get("morphs"):
            m["extras"] = {"targetNames": [k for k, _, _ in prims[0]["morphs"]]}
            m["weights"] = [0.0] * len(prims[0]["morphs"])
        self.g["meshes"].append(m)
        nd = {"name": name, "mesh": len(self.g["meshes"]) - 1}
        if skin is not None:
            nd["skin"] = skin
        nd.update(node_extra or {})
        self.g["nodes"].append(nd)
        self.g["nodes"][parent].setdefault("children", []).append(len(self.g["nodes"]) - 1)

    def animation(self, name, fps, lrot, hips=None, hips_bone="Hips", trans=None):
        """lrot (f, bones, 4): local rotations as written to the nodes (see local_rotations).
        hips (f,3): translation of the hips bone, Blender axes, relative to its parent's rest frame handled by the caller.
        trans: {bone: (f,3)} local translations of other bones, in their parent's frame."""
        f = len(lrot)
        ti = self.acc((np.arange(f) / fps).astype(np.float32), "SCALAR", None, True)
        sm, ch = [], []
        for i in range(lrot.shape[1]):
            q = q_continuous(lrot[:, i])
            rest = np.asarray(self.g["nodes"][self.bone_base + i]["rotation"])
            if np.abs(np.sign(q[0] @ rest) * q - rest).max() < 3e-5:
                # Godot drops a track that never leaves the rest pose, and whoever samples one clip after the other then keeps
                # the pose of the clip before. A hundredth of a degree nobody sees keeps the track.
                q[0] = q_mul(q[0], np.array([1e-4, 0, 0, 1.0]))
            if np.abs(q - q[0]).max() < 1e-6:
                t1 = self._t01(f, fps)
                sm.append({"input": t1, "output": self.acc(q[[0, -1]].astype(np.float32), "VEC4"), "interpolation": "LINEAR"})
            else:
                sm.append({"input": ti, "output": self.acc(q.astype(np.float32), "VEC4"), "interpolation": "LINEAR"})
            ch.append({"sampler": len(sm) - 1, "target": {"node": self.bone_base + i, "path": "rotation"}})
        if hips is not None:
            sm.append({"input": ti, "output": self.acc(np.asarray(hips, np.float32), "VEC3"), "interpolation": "LINEAR"})
            ch.append({"sampler": len(sm) - 1, "target": {"node": self.bone_base + self.names.index(hips_bone), "path": "translation"}})
        for b, v in (trans or {}).items():
            v = np.asarray(v, np.float32)
            still = np.abs(v - v[0]).max() < 1e-6
            sm.append({"input": self._t01(f, fps) if still else ti, "output": self.acc(v[[0, -1]] if still else v, "VEC3"), "interpolation": "LINEAR"})
            ch.append({"sampler": len(sm) - 1, "target": {"node": self.bone_base + self.names.index(b), "path": "translation"}})
        self.g["animations"].append({"name": name, "samplers": sm, "channels": ch})

    def _t01(self, f, fps):
        k = ("t01", f, fps)
        self.__dict__.setdefault("_c", {})
        if k not in self._c:
            self._c[k] = self.acc(np.array([0, (f - 1) / fps], np.float32), "SCALAR", None, True)
        return self._c[k]

    def save(self, path):
        g = {k: v for k, v in self.g.items() if not (isinstance(v, list) and not v)}
        while len(self.bin) % 4:
            self.bin.append(0)
        g["buffers"] = [{"byteLength": len(self.bin)}]
        j = json.dumps(g, separators=(",", ":")).encode()
        j += b" " * (-len(j) % 4)
        path = pathlib.Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".glb.tmp")
        with open(tmp, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(self.bin)))
            f.write(struct.pack("<II", len(j), 0x4E4F534A) + j)
            f.write(struct.pack("<II", len(self.bin), 0x004E4942) + bytes(self.bin))
        tmp.replace(path)
        return path


def world_to_local(names, parents, Rw):
    """World rotations (f, n, 3, 3) in Blender axes -> local quaternions for the glTF nodes."""
    R = np.einsum("ij,fnjk->fnik", B2G, Rw)
    out = np.empty(R.shape[:2] + (4,))
    for i, p in enumerate(parents):
        r = R[:, i] if p < 0 else np.einsum("fji,fjk->fik", R[:, p], R[:, i])
        out[:, i] = q_from_mat(r)
    return out


# ---------------------------------------------------------------- reading
def load(path):
    path = pathlib.Path(path)
    if path.suffix.lower() == ".glb":
        b = path.read_bytes()
        jl = struct.unpack_from("<I", b, 12)[0]
        g = json.loads(b[20:20 + jl])
        bufs = [b[28 + jl:]] if len(b) > 20 + jl else []
    else:
        g = json.load(open(path))
        bufs = []
        for x in g["buffers"]:
            u = x["uri"]
            bufs.append(base64.b64decode(u.split(",", 1)[1]) if u.startswith("data:") else (path.parent / u).read_bytes())
    return g, bufs


def accessor(g, bufs, i):
    a = g["accessors"][i]
    dt, nc = CT[a["componentType"]], NC[a["type"]]
    if "bufferView" not in a:
        return np.zeros((a["count"], nc), dt)
    bv = g["bufferViews"][a["bufferView"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    size = np.dtype(dt).itemsize * nc
    st = bv.get("byteStride", size)
    raw = np.frombuffer(bufs[bv["buffer"]], np.uint8, count=st * (a["count"] - 1) + size, offset=off)
    if st == size:
        r = raw.view(dt).reshape(a["count"], nc)
    else:
        r = np.stack([raw[k * st:k * st + size] for k in range(a["count"])]).copy().view(dt).reshape(a["count"], nc)
    if a.get("normalized"):
        r = r / np.iinfo(dt).max
    return r


def sample_clips(path, fps=30.0, only=None):
    """All animations as world matrices. Returns (joint names, parents, rest world 4x4, {clip: (f, n, 4, 4)}), glTF axes."""
    g, bufs = load(path)
    nodes = g["nodes"]
    par = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
    joints = g["skins"][0]["joints"]
    order, seen = [], set()

    def visit(i):
        if i in seen:
            return
        if i in par:
            visit(par[i])
        seen.add(i)
        order.append(i)
    for j in joints:
        visit(j)

    def trs(n):
        if "matrix" in n:
            m = np.array(n["matrix"], float).reshape(4, 4).T
            s = np.linalg.norm(m[:3, :3], axis=0)
            return m[:3, 3], q_from_mat(m[:3, :3] / s), s
        return (np.array(n.get("translation", [0, 0, 0]), float), np.array(n.get("rotation", [0, 0, 0, 1]), float),
                np.array(n.get("scale", [1, 1, 1]), float))

    def compose(t, q, s):
        m = np.zeros(t.shape[:-1] + (4, 4))
        m[..., :3, :3] = mat_from_q(q) * s[..., None, :]
        m[..., :3, 3] = t
        m[..., 3, 3] = 1
        return m
    rest = {}
    for i in order:
        m = compose(*trs(nodes[i]))
        rest[i] = rest[par[i]] @ m if i in par else m
    clips = {}
    for a in g.get("animations", []):
        if only and a["name"] not in only:
            continue
        dur = max(g["accessors"][s["input"]]["max"][0] for s in a["samplers"])
        f = int(round(dur * fps)) + 1
        tt = np.minimum(np.arange(f) / fps, dur)
        tr = {}
        for c in a["channels"]:
            s = a["samplers"][c["sampler"]]
            k = accessor(g, bufs, s["input"])[:, 0].astype(float)
            v = accessor(g, bufs, s["output"]).astype(float)
            if s.get("interpolation") == "CUBICSPLINE":
                v = v.reshape(len(k), 3, -1)[:, 1]
            hi = np.clip(np.searchsorted(k, tt, side="right"), 1, max(len(k) - 1, 1)) if len(k) > 1 else np.zeros(f, int)
            lo = np.maximum(hi - 1, 0)
            u = np.clip((tt - k[lo]) / np.maximum(k[hi] - k[lo], 1e-9), 0, 1) if len(k) > 1 else np.zeros(f)
            if s.get("interpolation") == "STEP":
                u = np.zeros(f)
            if c["target"]["path"] == "rotation":
                val = q_slerp(v[lo], v[hi], u)
            elif c["target"]["path"] in ("translation", "scale"):
                val = v[lo] + (v[hi] - v[lo]) * u[:, None]
            else:
                continue
            tr[(c["target"]["node"], c["target"]["path"])] = val
        W = {}
        for i in order:
            t, q, s = trs(nodes[i])
            t = tr.get((i, "translation"), np.broadcast_to(t, (f, 3)))
            q = tr.get((i, "rotation"), np.broadcast_to(q, (f, 4)))
            s = tr.get((i, "scale"), np.broadcast_to(s, (f, 3)))
            m = compose(t, q, s)
            W[i] = W[par[i]] @ m if i in par else m
        clips[a["name"]] = np.stack([W[j] for j in joints], 1)
    names = [nodes[j]["name"] for j in joints]
    ji = {j: k for k, j in enumerate(joints)}
    parents = []
    for j in joints:
        p = par.get(j)
        while p is not None and p not in ji:
            p = par.get(p)
        parents.append(ji[p] if p is not None else -1)
    return names, np.array(parents), np.stack([rest[j] for j in joints]), clips
