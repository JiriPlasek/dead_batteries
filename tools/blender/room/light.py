"""Makes the light pictures for the game of what bake.py measured: noise out, holes and seams filled, packed into 8 bit.

usage: python -I light.py        reads .cache/room_env/bake/*.npy and charts.npz, writes game/assets/room/light_a.png and glow_a.png and
                                 the `bake` part of room.json
light_a.png: brightness of groups 1, 2, 3 in R, G, B as sqrt(L / max). glow_a.png: group 3 in its real colours, sqrt(colour / max)."""
import ctypes as C
import json
import os
import sys
import time

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(ROOT, ".cache", "room_env")
ROOM = os.environ.get("ROOM_OUT") or os.path.join(ROOT, ".cache", "room_env", "stage")
DLL = "C:/Program Files/Blender Foundation/Blender 5.2/blender.shared"
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)
GAIN = {1: 5.0, 2: 4.5, 3: 1.0}        # more than nature gives: it stands in for the even grey light a game would have instead


class Denoiser:
    """Intel's Open Image Denoise, the copy that comes with Blender."""

    def __init__(s):
        os.environ["PATH"] = DLL.replace("/", "\\") + ";" + os.environ["PATH"]          # it looks for its other half there
        os.add_dll_directory(DLL)
        s.d = d = C.WinDLL(os.path.join(DLL, "OpenImageDenoise.dll").replace("/", "\\"), winmode=0)
        for n in ("oidnNewDevice", "oidnNewFilter"):
            getattr(d, n).restype = C.c_void_p
        d.oidnNewDevice.argtypes = [C.c_int]
        d.oidnCommitDevice.argtypes = d.oidnCommitFilter.argtypes = d.oidnExecuteFilter.argtypes = d.oidnReleaseFilter.argtypes = [C.c_void_p]
        d.oidnNewFilter.argtypes = [C.c_void_p, C.c_char_p]
        d.oidnSetSharedFilterImage.argtypes = [C.c_void_p, C.c_char_p, C.c_void_p, C.c_int] + [C.c_size_t] * 5
        d.oidnSetFilterBool.argtypes = [C.c_void_p, C.c_char_p, C.c_bool]
        d.oidnGetDeviceError.argtypes = [C.c_void_p, C.POINTER(C.c_char_p)]
        s.dev = d.oidnNewDevice(1)                                   # processor
        d.oidnCommitDevice(s.dev)
        s.check()

    def check(s):
        m = C.c_char_p()
        if s.d.oidnGetDeviceError(s.dev, C.byref(m)):
            raise SystemExit("denoiser: %s" % m.value)

    def __call__(s, img, albedo, normal):
        h, w = img.shape[:2]
        keep = [np.ascontiguousarray(q, np.float32) for q in (img, albedo, normal)] + [np.zeros((h, w, 3), np.float32)]
        f = s.d.oidnNewFilter(s.dev, b"RT")
        for n, q in zip((b"color", b"albedo", b"normal", b"output"), keep):
            s.d.oidnSetSharedFilterImage(f, n, q.ctypes.data, 3, w, h, 0, 0, 0)
        s.d.oidnSetFilterBool(f, b"hdr", True)
        s.d.oidnSetFilterBool(f, b"cleanAux", True)
        s.d.oidnCommitFilter(f)
        s.check()
        s.d.oidnExecuteFilter(f)
        s.check()
        s.d.oidnReleaseFilter(f)
        return keep[3]


def main():
    t = time.time()
    q = np.load(os.path.join(WORK, "charts.npz"))
    x, y, w, h = (q[k] for k in "xywh")
    raw = {g: np.load(os.path.join(WORK, "bake", "%d.npy" % g)) for g in (1, 2, 3)}
    N = raw[1].shape[0]
    k = N / int(q["N"])
    x0, y0 = np.floor(x * k).astype(int), np.floor(y * k).astype(int)
    x1, y1 = np.ceil((x + w) * k).astype(int), np.ceil((y + h) * k).astype(int)
    ident = np.full((N, N), -1, np.int32)
    for i, (a, b, c, d) in enumerate(zip(x0.tolist(), y0.tolist(), x1.tolist(), y1.tolist())):
        ident[b:d, a:c] = i
    rng = np.random.default_rng(1)
    col = rng.random((len(x) + 1, 3)).astype(np.float32) * .8 + .1
    nrm = rng.normal(size=(len(x) + 1, 3)).astype(np.float32)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    alb, nor = col[ident], nrm[ident]
    small = (w * h * k * k < 90)[np.maximum(ident, 0)] & (ident >= 0)
    dn = Denoiser()
    on = raw[1][..., 3] > 0
    hole = ~on
    near = ndi.distance_transform_edt(hole, return_distances=False, return_indices=True)
    out, groups = {}, {}
    for g, a in raw.items():
        rgb = np.maximum(a[..., :3], 0)
        rgb = rgb[near[0], near[1]]                                  # holes take what lies next to them
        lim = np.percentile(rgb[on].max(1), 99.97)
        rgb = np.minimum(rgb, lim)
        c = dn(rgb, alb, nor)
        # tiny pieces: one brightness for all of it
        n = np.bincount(ident[small & on], minlength=len(x))
        for i in range(3):
            m = np.bincount(ident[small & on], rgb[..., i][small & on], len(x)) / np.maximum(1, n)
            c[..., i] = np.where(small, m[np.maximum(ident, 0)], c[..., i])
        c = np.maximum(c, 0)[near[0], near[1]]
        out[g] = c
        L = c @ LUM
        top = float(np.percentile(L[on], 99.9))
        mean = c[on].sum(0) / max(1e-9, L[on].sum())
        groups[str(g)] = {"max": round(top * GAIN[g], 4), "gain": GAIN[g], "colour": [round(float(v), 4) for v in mean]}
        print("group", g, groups[str(g)], "median %.4f" % np.median(L[on]), "%.0f s" % (time.time() - t))

    def write(name, a, top):
        v = np.sqrt(np.clip(a / top, 0, 1)) * 255
        v += rng.random(v.shape, np.float32) - .5                    # a little noise instead of steps
        Image.fromarray(np.clip(np.rint(v), 0, 255).astype(np.uint8)[::-1]).save(os.path.join(ROOM, name), optimize=False, compress_level=6)
        print(name, os.path.getsize(os.path.join(ROOM, name)) // 1024, "KB")
    write("light_a.png", np.stack([out[g] @ LUM for g in (1, 2, 3)], -1), np.array([groups[str(g)]["max"] / GAIN[g] for g in (1, 2, 3)], np.float32))
    top = float(np.percentile(out[3][on].max(1), 99.9))
    write("glow_a.png", out[3], top)
    p = os.path.join(ROOM, "room.json")
    d = json.load(open(p, encoding="utf-8"))
    d["bake"] = {"about": "light on a white surface = max * texel^2 * colour, added to the real lamps of groups 1 and 2. glow: group 3 in its own colours, max * texel^2, instead of the third channel.",
                 "atlases": {"a": "light_a.png"}, "groups": groups, "glow": {"a": "glow_a.png", "max": round(top, 4)}}
    d["state"] = "baked"
    with open(p + ".part", "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=1)
        f.write("\n")
    os.replace(p + ".part", p)
    print("done in %.0f s" % (time.time() - t))


if __name__ == "__main__":
    main()
