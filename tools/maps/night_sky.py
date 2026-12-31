"""The night over Area 51 and a half: the photographed sky with its brown town glow turned into the blue the moon would make.

  ../../.cache/venv/Scripts/python.exe night_sky.py [--look]      (from tools/maps)

Reads game/assets/skies/rogland_clear_night.hdr (Greg Zaal, Poly Haven, CC0), writes game/assets/skies/area_night.hdr.
"""
import os
import sys

import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
SKIES = os.path.join(HERE, "..", "..", "game", "assets", "skies")


@njit(cache=True)
def _unpack(buf, at, w, h):
    out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        if not (buf[at] == 2 and buf[at + 1] == 2 and buf[at + 2] < 128):
            for x in range(w):                       # Not packed.
                for c in range(4):
                    out[y, x, c] = buf[at]
                    at += 1
            continue
        at += 4
        for c in range(4):
            x = 0
            while x < w:
                n = int(buf[at])
                at += 1
                if n > 128:
                    n -= 128
                    v = buf[at]
                    at += 1
                    for _ in range(n):
                        out[y, x, c] = v
                        x += 1
                else:
                    for _ in range(n):
                        out[y, x, c] = buf[at]
                        at += 1
                        x += 1
    return out


@njit(cache=True)
def _pack(px, out):
    h, w = px.shape[0], px.shape[1]
    n = 0
    for y in range(h):
        out[n] = 2
        out[n + 1] = 2
        out[n + 2] = w >> 8
        out[n + 3] = w & 255
        n += 4
        for c in range(4):
            x = 0
            while x < w:
                run = 1
                while x + run < w and run < 127 and px[y, x + run, c] == px[y, x, c]:
                    run += 1
                if run >= 4:
                    out[n] = 128 + run
                    out[n + 1] = px[y, x, c]
                    n += 2
                    x += run
                    continue
                start = x
                while x < w and x - start < 128:
                    same = 1
                    while x + same < w and same < 4 and px[y, x + same, c] == px[y, x, c]:
                        same += 1
                    if same >= 4:
                        break
                    x += 1
                out[n] = x - start
                n += 1
                for i in range(start, x):
                    out[n] = px[y, i, c]
                    n += 1
    return n


def read(path):
    raw = np.fromfile(path, np.uint8)
    head = bytes(raw[:400])
    at = head.index(b"\n\n") + 2
    end = head.index(b"\n", at)
    _, h, _, w = head[at:end].split()
    e = _unpack(raw, end + 1, int(w), int(h))
    return e[..., :3].astype(np.float32) * np.exp2(e[..., 3:].astype(np.float32) - 136.0)


def write(path, rgb):
    top = np.maximum(rgb.max(axis=-1), 1e-32)
    m, ex = np.frexp(top)
    k = (m * 256.0 / top)[..., None]
    px = np.zeros(rgb.shape[:2] + (4,), np.uint8)
    px[..., :3] = np.clip(rgb * k, 0, 255)
    px[..., 3] = np.clip(ex + 128, 0, 255)
    px[top < 1e-30] = 0
    out = np.zeros(px.size * 2, np.uint8)
    n = _pack(px, out)
    with open(path, "wb") as f:
        f.write(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n" % px.shape[:2])
        f.write(out[:n].tobytes())


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def main():
    sky = read(os.path.join(SKIES, "rogland_clear_night.hdr"))
    h, w, _ = sky.shape
    lum = sky @ np.array([0.25, 0.60, 0.15], np.float32)
    up = np.linspace(1.0, -1.0, h, dtype=np.float32)[:, None]          # 1 overhead, 0 on the horizon
    print("lum by height:", [round(float(np.median(lum[int(h * a)])), 4) for a in (0.05, 0.2, 0.35, 0.45, 0.49, 0.52, 0.7)])
    print("r/b by height:", [round(float(np.median(sky[int(h * a), :, 0] / np.maximum(sky[int(h * a), :, 2], 1e-6))), 2) for a in (0.05, 0.2, 0.35, 0.45, 0.49, 0.52, 0.7)])
    warm = (sky[..., 0] - sky[..., 2]) / np.maximum(lum, 1e-6)
    k = smooth(-0.80, 0.10, warm) * 0.88
    low = smooth(0.55, 0.0, up)
    tint = np.stack([0.50 + 0.06 * low, 0.98 + 0.05 * low, 1.90 - 0.30 * low], axis=-1).astype(np.float32)
    tint = tint / (tint @ np.array([0.25, 0.60, 0.15], np.float32))[..., None]
    out = sky + (lum[..., None] * tint - sky) * k[..., None]
    # The haze between the stars darker, the Milky Way brighter. The hills stay as they are.
    out *= np.where(lum > 0.12, np.clip(lum / 0.36, 0.4, 3.0) ** 0.6, 1.0)[..., None]
    write(os.path.join(SKIES, "area_night.hdr"), out)
    back = read(os.path.join(SKIES, "area_night.hdr"))
    print("written, worst difference", float(np.abs(back - out).max() / out.max()))
    if "--look" in sys.argv:
        from PIL import Image
        os.makedirs(os.path.join(HERE, "..", "..", "shots", "maps"), exist_ok=True)
        both = np.concatenate([sky[::4, ::4], out[::4, ::4]], axis=0)
        s = float(np.percentile(lum, 99.0))
        img = np.clip(both / s * 0.8, 0, 1) ** (1 / 2.2)
        Image.fromarray((img * 255).astype(np.uint8)).save(os.path.join(HERE, "..", "..", "shots", "maps", "night_sky.jpg"), quality=90)


main()
