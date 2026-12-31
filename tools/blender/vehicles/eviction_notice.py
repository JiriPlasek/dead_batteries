"""One of the Landlord's letters as it comes down: eviction_notice.glb and eviction_notice.json. The picture on it comes from notice_page.py.

  .cache/venv/Scripts/python.exe tools/blender/vehicles/eviction_notice.py [--out=FOLDER]

No Blender needed for sixty triangles. Godot axes: the letter lies in XZ, printed side up, its top towards -z, its middle in the origin.
Folded in three like any letter; the folds are creases and the corners have not lain down again.
"""
import json
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notice_page as page  # noqa: E402

WIDE, LONG = 1.5, 2.1
OUT = page.OUT
THICK = 0.004  # between the two sides
#: the three panels of the letter, top to bottom: where their rows of corners are, measured down the page
PANELS = ((0.0, 1 / 6, 1 / 3), (1 / 3, 1 / 2, 2 / 3), (2 / 3, 1.0))
COLUMNS = (0.0, 1 / 3, 2 / 3, 1.0)


def slope(k, t):
    """How steep the page runs down the page there, in the panel k. The folds lie on the ground, the rest has sprung up again."""
    if k == 0:
        return -np.tan(np.radians(6.0 + 15.0 * (1 / 3 - t) * 3))
    if k == 1:
        return np.tan(np.radians(5.0)) * (1 / 2 - t) * 6
    return np.tan(np.radians(7.0 + 5.0 * (t - 2 / 3) * 3))


def height(k, s, t):
    """Metres over the ground, s across and t down the page."""
    n = 60
    q = PANELS[k][0] if k < 2 else 2 / 3
    if k == 0:
        q = 1 / 3
    u = q + (t - q) * (np.arange(n) + 0.5) / n
    h = sum(slope(k, i) for i in u) * (t - q) * LONG / n
    x, e = 2 * s - 1, abs(2 * t - 1)
    h += (0.040 + 0.020 * e) * x * x  # the long edges stand up a little
    h += 0.115 * max(x, 0) ** 2 * max(1 - 3 * t, 0) ** 2 + 0.075 * max(-x, 0) ** 2 * max(3 * t - 2, 0) ** 2  # two corners more than the others
    return h


def mesh():
    v, n, st, f = [], [], [], []
    for k, rows in enumerate(PANELS):
        at = len(v)
        for t in rows:
            for s in COLUMNS:
                e = 1e-4
                a, b = max(rows[0], t - e), min(rows[-1], t + e)
                dz = (height(k, s, b) - height(k, s, a)) / ((b - a) * LONG)
                dx = (height(k, s + e, t) - height(k, s - e, t)) / (2 * e * WIDE)
                v.append(((s - 0.5) * WIDE, height(k, s, t), (t - 0.5) * LONG))
                n.append(np.array((-dx, 1.0, -dz)) / np.hypot(np.hypot(dx, dz), 1.0))
                st.append((s, t))
        m = len(COLUMNS)
        for i in range(len(rows) - 1):
            for j in range(m - 1):
                a, b, c, d = at + i * m + j, at + i * m + j + 1, at + (i + 1) * m + j + 1, at + (i + 1) * m + j
                f += [(a, d, c), (a, c, b)] if (k == 0) == (j == 0) and k != 1 else [(a, d, b), (b, d, c)]
    v, n, st, f = np.array(v), np.array(n), np.array(st), np.array(f)
    v[:, 1] -= v[:, 1].min() - THICK
    assert (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 1] > 0).all()
    total = page.H + 8 + page.BACK
    front = np.column_stack([st[:, 0], st[:, 1] * page.H / total])
    # read from behind, left and right change places; in the picture the back lies on its side, its top to the left
    back = np.column_stack([st[:, 1], (page.H + 8 + st[:, 0] * page.BACK) / total])
    return np.vstack([v, v - n * THICK]), np.vstack([n, -n]), np.vstack([front, back]), np.vstack([f, f[:, ::-1] + len(v)])


def write(folder):
    v, n, uv, f = mesh()
    parts = [v.astype("<f4"), n.astype("<f4"), uv.astype("<f4"), f.reshape(-1).astype("<u2")]
    views, blob = [], b""
    for i, p in enumerate(parts):
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": p.nbytes, "target": 34963 if i == 3 else 34962})
        blob += p.tobytes() + b"\0" * (-p.nbytes % 4)
    acc = [{"bufferView": i, "componentType": 5123 if i == 3 else 5126, "count": int(p.size if i == 3 else len(p)), "type": ("VEC3", "VEC3", "VEC2", "SCALAR")[i]} for i, p in enumerate(parts)]
    acc[0]["min"], acc[0]["max"] = [float(q) for q in parts[0].min(0)], [float(q) for q in parts[0].max(0)]
    j = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "sheet", "mesh": 0}],
        "meshes": [{"name": "eviction_notice", "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
        "materials": [{"name": "eviction_notice", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": 0.86}}],
        "textures": [{"source": 0, "sampler": 0}], "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}],
        "images": [{"uri": "eviction_notice.jpg", "name": "eviction_notice", "mimeType": "image/jpeg"}],
        "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(blob)}],
    }
    text = json.dumps(j, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    path = os.path.join(folder, "eviction_notice.glb")
    with open(path, "wb") as o:
        o.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(text) + 8 + len(blob)))
        o.write(struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
    a, b = v.min(0), v.max(0)
    r = lambda q: [round(float(x), 4) for x in q]
    info = {
        "id": "eviction_notice", "size": r(b - a), "aabb": {"min": r(a), "max": r(b)}, "triangles": len(f),
        "nodes": [{"name": "sheet", "kind": "mesh", "parent": None, "origin": [0.0, 0.0, 0.0], "triangles": len(f)}],
        "materials": ["eviction_notice"], "texture": "eviction_notice.jpg",
        "note": "lies in XZ, printed side up, top of the page towards -z; each side has its own triangles, so the material needs no back faces. Lowest point y = 0, the corners stand up to %.2f" % b[1],
    }
    with open(os.path.join(folder, "eviction_notice.json"), "w", newline="\n") as o:
        json.dump(info, o, indent=1)
    print("MACHINE eviction_notice tris", len(f), "size", info["size"], os.path.getsize(path), "bytes")


if __name__ == "__main__":
    write(next((a[6:] for a in sys.argv if a.startswith("--out=")), OUT))
