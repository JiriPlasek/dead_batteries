"""shots/fx/engine_notes.png: how the flipbooks look with the formulas of the game's puff shader, for two decisions that are not in the textures.

    top     fire_loop with the shader's present heat ramp, and with the ramp written in fx.json when the heat is added instead of blended
    bottom  the explosions as they are, and after DXT5, which is what the present import setting (compress/high_quality=false) makes of them

An approximation (desert light, AgX curve without glow), good for comparing, not for judging final brightness."""
import numpy as np
from PIL import Image, ImageDraw

from fxlib import SHOTS, blackbody, load_png, smoothstep, srgb, unpack

SUN, SKY = np.array([1.0, 0.80, 0.58]) * 3.3 * 0.42, np.array([0.78, 0.63, 0.49]) * 0.85 * 0.85      # desert, from world_sky.gd
SIDE, HIGH = 0.55, 0.60                                      # where the sun is, seen from the camera
GROUND, SKYLINE = np.array([0.454, 0.184, 0.096]), np.array([0.50, 0.56, 0.65])


def agx(c, exposure=1.02):
    """AgX as in Godot's tone mapper, then the contrast and saturation of the desert look."""
    a = np.array([[0.544908, 0.373779, 0.081385], [0.140440, 0.754110, 0.105434], [0.088827, 0.178877, 0.732250]])
    b = np.array([[1.964551, -0.855858, -0.108867], [-0.299322, 1.326451, -0.027084], [-0.164368, -0.238225, 1.402665]])
    lo, hi = -12.47393, 4.02607
    x = (np.clip(np.log2(np.maximum(np.maximum(c * exposure, 0) @ a.T, 1e-10)), lo, hi) - lo) / (hi - lo)
    y = 0.021 * x + 4.0111 * x ** 2 - 25.682 * x ** 3 + 70.359 * x ** 4 - 74.778 * x ** 5 + 27.069 * x ** 6
    out = srgb(np.maximum(y, 0) ** 2.4 @ b.T)
    out = np.clip((out - 0.5) * 1.16 + 0.5, 0, 1)
    g = out.mean(-1, keepdims=True)
    return np.clip(g + (out - g) * 1.10, 0, 1)


def smoke(t, col):
    lit = t[..., 0] * (0.35 + 0.65 * HIGH) + t[..., 2] * SIDE * 0.8
    return np.asarray(col) * (SKY * (0.5 + 0.5 * t[..., :1]) + SUN * lit[..., None])


def ramp_now(h):
    h = h[..., None]
    return np.array([1.0, 0.32, 0.05]) * smoothstep(0.02, 0.45, h) + np.array([0.6, 0.7, 0.22]) * smoothstep(0.35, 0.85, h) + np.array([0.2, 0.5, 0.9]) * smoothstep(0.75, 1.0, h)


def puff(t, col, alpha, bg, heat):
    a = np.clip(t[..., 3:] * alpha, 0, 1)
    return (smoke(t, col) + ramp_now(t[..., 1]) * t[..., 1:2] * heat) * a + bg * (1 - a)


def puff_added(t, col, alpha, bg):
    a = np.clip(t[..., 3:] * alpha, 0, 1)
    return smoke(t, col) * a + blackbody(t[..., 1]) + bg * (1 - a)


# ---------------------------------------------------------------- DXT5
def _colours(block):
    """BC1 of (m, 16, 3) values 0..255: two end points on the main axis, improved twice by least squares."""
    m = block.mean(1, keepdims=True)
    d = block - m
    cov, v = np.einsum("mki,mkj->mij", d, d), np.ones((len(block), 3)) * [0.9, 1.0, 0.7]
    for _ in range(8):
        v = np.einsum("mij,mj->mi", cov, v)
        v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    p = np.einsum("mki,mi->mk", d, v)
    e = [m[:, 0] + v * p.max(1)[:, None], m[:, 0] + v * p.min(1)[:, None]]
    for step in range(3):
        a, b = [np.round(np.clip(q, 0, 255) / 255 * [31, 63, 31]) / [31, 63, 31] * 255 for q in e]
        pal = np.stack([a, b, (2 * a + b) / 3, (a + 2 * b) / 3], 1)
        idx = ((block[:, :, None] - pal[:, None]) ** 2).sum(-1).argmin(-1)
        w = np.array([1.0, 0.0, 2 / 3, 1 / 3])[idx]
        aa, bb, ab = (w * w).sum(1), ((1 - w) ** 2).sum(1), (w * (1 - w)).sum(1)
        x, y, det = np.einsum("mk,mki->mi", w, block), np.einsum("mk,mki->mi", 1 - w, block), aa * bb - ab * ab
        ok, det = (det > 1e-6)[:, None], np.maximum(det, 1e-6)[:, None]
        e = [np.where(ok, (x * bb[:, None] - y * ab[:, None]) / det, e[0]), np.where(ok, (y * aa[:, None] - x * ab[:, None]) / det, e[1])]
    return np.take_along_axis(pal, idx[..., None].repeat(3, -1), 1)


def dxt5(img):
    h, w = img.shape[:2]
    b = np.round(img * 255).reshape(h // 4, 4, w // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4)
    lo, hi = b[..., 3].min(1, keepdims=True), b[..., 3].max(1, keepdims=True)
    al = np.round(lo + (hi - lo) * np.round((b[..., 3] - lo) / np.maximum(hi - lo, 1) * 7) / 7)
    o = np.concatenate([_colours(b[..., :3]), al[..., None]], -1)
    return (o.reshape(h // 4, w // 4, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(h, w, 4) / 255).astype(np.float32)


if __name__ == "__main__":
    y = np.linspace(0, 1, 256)[:, None, None]
    bg = np.broadcast_to(np.where(y < 0.42, SKYLINE, GROUND), (256, 256, 3))
    W, rows = 2048, []

    def row(text, parts):
        im = Image.fromarray((np.concatenate(parts, 1) * 255).astype(np.uint8))
        im = im.resize((W, im.height * W // im.width), Image.LANCZOS if im.width > W else Image.BICUBIC)
        ImageDraw.Draw(im).text((8, 6), text, fill=(0, 0, 0))
        rows.append(np.asarray(im))

    fire, col = unpack(load_png("fire_loop.png"), 8, 8), (0.12, 0.10, 0.09)
    ks = range(0, 64, 8)
    row("fire_loop, shader as it is: ramp x heat_power 5, alpha blended", [agx(puff(fire[k], col, 0.9, bg, 5.0)) for k in ks])
    row("fire_loop, ramp from fx.json (9 G^3, 6 G^4.5, 2.5 G^7), heat added", [agx(puff_added(fire[k], col, 0.9, bg)) for k in ks])
    parts = []
    for name, k, c in (("explosion_a", 12, (0.22, 0.19, 0.17)), ("explosion_b", 14, (0.20, 0.17, 0.15))):
        img = load_png(name + ".png")
        for v in (img, dxt5(img)):
            parts.append(np.kron(agx(puff(unpack(v, 8, 8)[k], c, 1.0, np.broadcast_to(GROUND, (256, 256, 3)), 7.0))[64:192, 64:192], np.ones((4, 4, 1))))
    row("explosion_a frame 12: original, after DXT5            explosion_b frame 14: original, after DXT5", parts)
    Image.fromarray(np.concatenate(rows, 0)).save(f"{SHOTS}/engine_notes.png")
    print(f"{SHOTS}/engine_notes.png")
