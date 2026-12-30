"""glow.png, spark.png and ring.png: plain maths, no simulation.  python sprites_basic.py"""
import numpy as np

from fxlib import SHOTS, blackbody, noise2, quantize, save_png, smoothstep, srgb, tonemap


def glow(n=256):
    """Bright small core on a wide skirt, like bloom in a lens. Windowed so the last pixel ring is exactly 0."""
    c = (np.arange(n) + 0.5) / n * 2 - 1
    r = np.hypot(*np.meshgrid(c, c))
    window = np.clip(1 - r * 1.012, 0, 1)
    window = window * window * (3 - 2 * window)
    v = 0.62 * np.exp(-(r / 0.16) ** 2) + 0.38 / (1 + (r / 0.20) ** 2) ** 1.15
    v = v * window
    v = v / v.max()
    # one shared dither for all channels: hides the 8-bit steps when the sprite is metres wide
    rng = np.random.default_rng(1)
    x = v * 255 + (rng.random(v.shape) - 0.5) * (v > 0)
    q = np.clip(np.round(x), 0, 255).astype(np.uint8)
    q[126:130, 126:130] = np.maximum(q[126:130, 126:130], 254)
    q[0], q[-1], q[:, 0], q[:, -1] = 0, 0, 0, 0
    return np.repeat(q[..., None], 4, 2)


def spark(w=256, h=64, ss=4):
    """Flies to +X: hottest just behind the head, long thinning tail."""
    x = (np.arange(w * ss) + 0.5) / (w * ss)
    y = ((np.arange(h * ss) + 0.5) / (h * ss) * 2 - 1)[:, None]
    head, x0, x1 = 0.74, 0.035, 0.965
    t = np.where(x < head, (x - x0) / (head - x0), (x1 - x) / (x1 - head))
    t = np.clip(t, 0, 1)
    env = np.where(x < head, t ** 1.25, 1 - (1 - t) ** 2.2)            # tail fades slowly, head ends quickly
    width = 0.045 + 0.30 * np.where(x < head, t ** 0.9, np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)))
    # a real spark flickers as it burns: gentle variation along the streak
    n = noise2((8, w * ss), (2, 9), 5, 3)[4]
    env = env * (1 + 0.16 * n * (1 - smoothstep(0.62, 0.74, x)))
    core = np.exp(-(y / (width * 0.42)) ** 2)
    skirt = np.exp(-np.abs(y / (width * 0.95)) ** 1.6)
    edge = smoothstep(1.0, 0.72, np.abs(y))
    a = np.clip((0.70 * core + 0.42 * skirt) * env * 1.05, 0, 1) * edge
    g = np.clip(0.30 + 0.72 * core * np.clip(env, 0, 1) ** 0.6 + 0.18 * skirt * env, 0, 1)
    out = np.zeros((h, w, 4), np.float32)
    f = lambda v: np.broadcast_to(v, (h * ss, w * ss)).reshape(h, ss, w, ss).mean((1, 3))
    out[..., 3] = f(a)
    out[..., 1] = f(g * a) / np.maximum(out[..., 3], 1e-4)
    out[..., 1] = np.where(out[..., 3] > 0.004, out[..., 1], 0.30)
    # G falls to 0 with the streak as well, so the sprite can also be added without alpha
    out[..., 1] *= smoothstep(0.0, 0.05, out[..., 3])
    return out


def ring(n=512, ss=3):
    m = n * ss
    c = (np.arange(m) + 0.5) / m * 2 - 1
    X, Y = np.meshgrid(c, c)
    r, ang = np.hypot(X, Y), np.arctan2(Y, X)
    u = (ang / (2 * np.pi)) % 1.0
    k = 4096
    # periodic wobble of radius, strength and thickness round the ring
    def loop(cells, seed, octv):
        v = noise2((4, k), (2, cells), seed, octv, periodic=(False, True))[1]
        return np.interp(u * k, np.arange(k + 1), np.append(v, v[0]))
    R = 0.845 + 0.011 * loop(5, 11, 3) + 0.0035 * loop(26, 12, 4)
    thick = 0.105 * (1 + 0.45 * loop(7, 13, 4))
    gain = np.clip(0.80 + 0.34 * loop(9, 14, 5), 0.30, 1.05)
    d = R - r                                                         # > 0 inside
    front = smoothstep(-0.010, 0.006, d)                              # crisp pressure front
    inner = np.exp(-np.clip(d, 0, None) / np.maximum(thick * 0.42, 1e-3)) * smoothstep(0.42, 0.0, d)
    cw = 0.0105 * np.clip(1 + 0.75 * loop(17, 16, 4), 0.35, 2.2)      # the crest itself swells and thins
    crest = np.exp(-((d - 0.012) / cw) ** 2) * np.clip(1 + 0.55 * loop(33, 17, 4), 0.15, 1.6)
    # faint radial streaks trailing inwards from the front
    streak = 1 + 0.35 * loop(150, 15, 3) * smoothstep(0.0, 0.05, d)
    a = front * (0.62 * inner * np.clip(streak, 0.3, 1.8) + 0.48 * crest) * gain
    a = a * smoothstep(0.985, 0.90, r)
    a = np.clip(a / np.percentile(a[a > 0.2], 99.5), 0, 1)
    a = a.reshape(n, ss, n, ss).mean((1, 3))
    out = np.ones((n, n, 4), np.float32)
    out[..., 3] = np.where(a < 0.002, 0, a)
    return out


if __name__ == "__main__":
    g, s, r = glow(), spark(), ring()
    save_png(g, "glow.png")
    save_png(quantize(s), "spark.png")
    save_png(quantize(r), "ring.png")
    # preview: glow and spark as added light, ring as pale dust
    page = np.zeros((560, 1680, 3), np.float32)
    page[:, :840], page[:, 840:] = (0.18, 0.18, 0.18), (0.62, 0.43, 0.26)
    gf = g.astype(np.float32) / 255
    for x0 in (0, 840):
        page[20:276, x0 + 20:x0 + 276] += gf[..., 3:4] * np.array([6.0, 3.0, 1.0])
        page[330:394, x0 + 20:x0 + 276] += blackbody(s[..., 1]) * s[..., 3:4]
        page[420:436, x0 + 20:x0 + 276] += (blackbody(s[..., 1]) * s[..., 3:4])[24:40]
        a = r[..., 3:4]
        page[24:536, x0 + 310:x0 + 822] = page[24:536, x0 + 310:x0 + 822] * (1 - a * 0.8) + np.array([0.95, 0.85, 0.72]) * a * 0.8
    from PIL import Image
    Image.fromarray((srgb(tonemap(page)) * 255).astype(np.uint8)).save(SHOTS + "/basic.png")
    print("glow border max", g[0].max(), g[:, 0].max(), "centre", g[127:129, 127:129, 3])
    print("ring border alpha", quantize(r)[:12, :, 3].max(), "spark border alpha", quantize(s)[[0, -1], :, 3].max(), quantize(s)[:, [0, -1], 3].max())
