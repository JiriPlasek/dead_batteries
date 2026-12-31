"""Paints the sky that hangs round a map: a scenic painter's night (area) or late afternoon (desert) on the plywood edge
of the table.

    ../../.cache/venv/Scripts/python.exe mural.py area|desert [preview.jpg]

One picture, four strips under each other, each a quarter of the way round (one side and the corner after it), seen from
inside from left to right, starting in the north-west. Everything is computed here, nothing is taken from anywhere.
What is painted in pale green is glow paint: the shader lets it shine. In the piece nobody finished, white stands for bare wood.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "../../game/assets/fonts/")
AROUND = 1609.0                 # Metres round the foot of the rim. GameMap measures it itself; this is only for the proportions.
WHO = sys.argv[1] if len(sys.argv) > 1 else "area"
DAY = WHO == "desert"
STRIP, HIGH, MARGIN = 8192, 512, 32
W = (STRIP - 2 * MARGIN) * 4     # The whole way round in pixels, without the margins.
H = HIGH
TOP, LOW = 31.5, 10.0            # What the picture covers, in metres along the curve of the wall from the ground up.
PX, PY = W / AROUND, H / (TOP - LOW)
rng = np.random.default_rng(1966 if DAY else 5150)

X = (np.arange(W) + 0.5) / PX                     # metres along
A = TOP - (np.arange(H) + 0.5) / PY               # metres up the wall


def lerp(a, b, k):
    return a + (b - a) * k


def step(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def line(scale, seed):
    """A soft random line round the table, 0..1, that meets itself."""
    seed += 5000 * DAY
    n = max(3, round(AROUND / scale))
    v = np.random.default_rng(seed).random(n)
    return ndimage.map_coordinates(v, [X / AROUND * n], order=3, mode="grid-wrap").astype(np.float32)


def field(sx, sy, seed, warp=None):
    seed += 5000 * DAY
    n = max(3, round(AROUND / sx))
    m = max(3, int(np.ceil((TOP - LOW) / sy)) + 3)
    v = np.random.default_rng(seed).random((m, n)).astype(np.float32)
    yy = (TOP - A)[:, None] / sy + 1.0
    xx = X[None, :] / AROUND * n
    yy = np.broadcast_to(yy, (H, W)); xx = np.broadcast_to(xx, (H, W))
    if warp is not None:
        yy = yy + warp[0] / sy; xx = xx + warp[1] / AROUND * n
    return ndimage.map_coordinates(v, [yy, xx], order=1, mode="grid-wrap").astype(np.float32)


def cloud_field(sx, sy, seed, octaves=5):
    out = 0; k = 1.0; tot = 0
    for o in range(octaves):
        out = out + field(sx / 2 ** o, sy / 2 ** o, seed + o) * k
        tot += k; k *= 0.55
    return out / tot


def strokes(angle, long, thin, seed, n=1024):
    """A tile full of brush hairs in one direction, about -1..1."""
    r = np.random.default_rng(seed).normal(size=(n, n))
    f = np.fft.fftfreq(n) * 2 * np.pi
    fx, fy = np.meshgrid(f, f)
    c, s = np.cos(angle), np.sin(angle)
    a = fx * c + fy * s; b = -fx * s + fy * c
    g = np.exp(-0.5 * ((a * long) ** 2 + (b * thin) ** 2)) - np.exp(-0.5 * ((a * long) ** 2 + (b * thin * 7) ** 2))
    t = np.real(np.fft.ifft2(np.fft.fft2(r) * g))
    t = t / (t.std() * 2.0)
    reps = (1, W // n + 1)
    return np.tile(np.tile(t, reps)[:, :W], (H // n + 1, 1))[:H].astype(np.float32)


def rgb(*c):
    return np.array(c, np.float32) / 255


def put(img, col, k):
    """Lays a colour (or a whole picture) over the picture."""
    k = k[..., None]
    img *= 1 - k
    img += col * k


print("brushes")
B_FLAT = strokes(0.05, 46, 1.3, 1)
B_CROSS = strokes(-0.42, 34, 1.4, 2)
B_UP = strokes(0.75, 30, 1.4, 3)
B_STEEP = strokes(1.25, 26, 1.3, 4)
patch = field(17, 6, 60)
SKY_HAIRS = np.where(patch < 0.40, B_FLAT, np.where(patch < 0.66, B_CROSS, B_UP * 0.8))
wob = ndimage.gaussian_filter(rng.normal(size=(H, W)).astype(np.float32), (2.2, 5.0)); wob /= wob.std()


def edge(h, soft=1.3, rough=1.0):
    """How much a pixel lies under the line h (metres up the wall), with the wobble of a hand and a brush."""
    d = (h[None, :] - A[:, None]) * PY + (B_CROSS * 1.8 + wob * 1.1) * rough
    return np.clip(d / soft + 0.5, 0, 1)


# --- The sky --------------------------------------------------------------------------------------------------------
print("sky")
glow = 0.55 + 0.9 * line(330, 11) * line(170, 12)
at = [31.5, 28.5, 25.0, 22.0, 19.5, 17.4, 15.5]
WARM = [(17, 27, 56), (24, 43, 80), (32, 66, 104), (48, 96, 120), (112, 122, 118), (198, 138, 92), (214, 126, 78)]
COLD = [(17, 27, 56), (22, 40, 76), (28, 58, 96), (38, 82, 112), (66, 108, 122), (110, 128, 126), (130, 130, 120)]
if DAY:
    WARM = [(58, 122, 170), (76, 146, 188), (106, 172, 200), (150, 196, 204), (206, 214, 188), (242, 212, 158), (244, 190, 130)]
    COLD = [(50, 112, 164), (66, 134, 182), (92, 160, 196), (128, 184, 206), (176, 206, 208), (212, 216, 196), (226, 208, 172)]
night, cold = [np.stack([np.interp(-A, [-a for a in at], [c[i] for c in cs]) for i in range(3)], -1) / 255 for cs in (WARM, COLD)]
# The painter mixed it in steps: bands that never quite meet.
img = np.zeros((H, W, 3), np.float32)
bend = (SKY_HAIRS * 5 + (field(26, 5, 21) - 0.5) * 60 + wob * 3)
rows = np.clip(np.arange(H)[:, None] + bend, 0, H - 1)
STEP = 19.0
q = (np.floor(rows / STEP) + step(0.30, 0.70, rows / STEP % 1.0)) * STEP
q = np.clip(q, 0, H - 1).astype(np.int32)
g = np.clip(glow, 0, 1)[None, :, None]
img[:] = lerp(cold[q], night[q], g)
img *= (1 + (0.075 if DAY else 0.13) * SKY_HAIRS + 0.06 * (field(9, 3, 31) - 0.5))[..., None]
img[..., 2] *= 1 + 0.05 * B_FLAT

print("clouds")
c = cloud_field(70, 6.5, 100)
hang = np.interp(-A, [-31.5, -29, -26, -21, -18], [0.0, 0.03, 0.05, 0.02, -0.08])[:, None]
dens = c + hang + (line(210, 13) - 0.5)[None, :] * 0.30 + SKY_HAIRS * 0.012
t = np.percentile(dens, 71)
body = step(t, t + 0.045, dens)
up = np.roll(dens, 9, 0); up[:9] = dens[:9]
lit = (dens - up) * 14 + SKY_HAIRS * 0.22
tone = rgb(44, 62, 92)[None, None] * (1 - step(-0.1, 0.35, lit))[..., None] + rgb(92, 116, 140)[None, None] * step(-0.1, 0.35, lit)[..., None]
tone = lerp(tone, rgb(176, 188, 186), step(0.55, 1.05, lit)[..., None])
under = np.interp(-A, [-24, -18], [0.0, 0.55])[:, None] * np.clip(glow, 0, 1)[None, :]
tone = lerp(tone, rgb(186, 116, 88), (under * (1 - step(0.2, 0.9, lit)))[..., None])
put(img, tone, body * (0.0 if DAY else 0.92))

# --- Things drawn with a brush: twice the size, then made smaller ---------------------------------------------------


class Sheet:
    """A piece of the wall to draw on, x0 metres along, y1 metres up at its upper edge. Units are metres."""

    def __init__(s, x0, y1, w, h, zoom=2):
        s.x0, s.y1, s.z = x0, y1, zoom
        s.w, s.h = int(w * PX), int(h * PY)
        s.im = Image.new("RGBA", (s.w * zoom, s.h * zoom), (0, 0, 0, 0))
        s.d = ImageDraw.Draw(s.im)

    def p(s, pts):
        return [((x - s.x0) * PX * s.z, (s.y1 - y) * PY * s.z) for x, y in pts]

    def poly(s, pts, col):
        s.d.polygon(s.p(pts), fill=col)

    def line(s, pts, col, wide):
        s.d.line(s.p(pts), fill=col, width=max(1, round(wide * PX * s.z)), joint="curve")

    def oval(s, x, y, rx, ry, col):
        a, b = s.p([(x - rx, y + ry), (x + rx, y - ry)])
        s.d.ellipse([a, b], fill=col)

    def text(s, x, y, words, high, col, font="PermanentMarker-Regular.ttf", turn=0.0, squeeze=1.0):
        """Middle of the words at x, y; high is the height of a capital letter in metres."""
        f = ImageFont.truetype(FONTS + font, 200)
        box = f.getbbox(words)
        cap = f.getbbox("H"); cap = cap[3] - cap[1]
        t = Image.new("RGBA", (box[2] - box[0] + 40, box[3] - box[1] + 40), col[:3] + (0,))
        ImageDraw.Draw(t).text((20 - box[0], 20 - box[1]), words, font=f, fill=col)
        k = high / cap * s.z
        t = t.resize((max(1, round(t.width * k * PX * squeeze)), max(1, round(t.height * k * PY))), Image.LANCZOS)
        if turn:
            t = t.rotate(turn, expand=True, resample=Image.BICUBIC)
        a = s.p([(x, y)])[0]
        s.im.alpha_composite(t, (max(0, round(a[0] - t.width / 2)), max(0, round(a[1] - t.height / 2))))

    def lay(s, on, hairs=0.10, rough=1.6, strength=1.0):
        im = s.im.resize((s.w, s.h), Image.LANCZOS)
        a = np.asarray(im).astype(np.float32) / 255
        x = np.arange(round(s.x0 * PX), round(s.x0 * PX) + s.w) % W
        y0 = round((TOP - s.y1) * PY)
        ys = np.arange(y0, y0 + s.h)
        ok = (ys >= 0) & (ys < H)
        # A hand shakes: the drawing is bent a little by the hairs of the brush.
        yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)
        yc = np.clip(ys, 0, H - 1)
        bx = B_CROSS[np.ix_(yc, x)] * rough; by = B_UP[np.ix_(yc, x)] * rough
        a = np.stack([ndimage.map_coordinates(a[..., k], [yy + by, xx + bx], order=1, mode="nearest") for k in range(4)], -1)
        sel = np.ix_(ys[ok], x)
        k = a[ok][..., 3:4] * strength
        col = a[ok][..., :3] / np.maximum(1e-3, 1.0)
        on[sel] = on[sel] * (1 - k) + col * (1 + hairs * SKY_HAIRS[sel][..., None]) * k


GLOW = (150, 246, 128, 255)
CHALK = (226, 222, 204, 255)
PENCIL = (46, 44, 52, 255)

print("stars")
if DAY:
    body[:] = 1.0                    # No sky is free for them.
stars = np.zeros((H, W, 4), np.uint8)
spim = Image.new("L", (W // 2, H), 0)          # painted at 1:1, in two halves because of its length
star_a = np.zeros((H, W), np.float32)
clear = 1 - body
n = 0
while n < (0 if DAY else 1500):
    x = rng.random() * AROUND; a = 20.5 + rng.random() ** 0.8 * 11.0
    i, j = int((TOP - a) * PY), int(x * PX) % W
    if clear[i, j] < 0.5:
        n += 0.2
        continue
    n += 1
    r = 0.9 + 2.3 * rng.random() ** 4
    ii, jj = np.mgrid[-5:6, -5:6]
    blot = np.clip(r - np.hypot(ii * 0.9, jj) + 0.5, 0, 1)
    r0, r1 = max(i - 5, 0), min(i + 6, H)
    star_a[np.ix_(np.arange(r0, r1), np.arange(j - 5, j + 6) % W)] = np.maximum(star_a[np.ix_(np.arange(r0, r1), np.arange(j - 5, j + 6) % W)], blot[r0 - i + 5:r1 - i + 5])
put(img, rgb(*GLOW[:3]), star_a * 0.95)


def five(sh, x, y, r, turn, col=GLOW):
    pts = []
    for k in range(10):
        a = turn + np.pi * k / 5
        q = r if k % 2 == 0 else r * 0.42
        q *= 1 + 0.10 * np.sin(k * 7 + x)
        pts.append((x + np.sin(a) * q, y + np.cos(a) * q))
    sh.poly(pts, col)


for k in range(0 if DAY else 74):
    x = rng.random() * AROUND; a = 22.5 + rng.random() * 8.0; r = 0.28 + 0.55 * rng.random() ** 2
    sh = Sheet(x - 1.5, a + 1.2, 3.0, 2.4, 3)
    five(sh, x, a, r, rng.random())
    sh.lay(img, rough=0.6)


def sign_in_the_sky(x, y, size, pts, links, name):
    """A constellation: stars, joined with chalk, and what the painter says it is."""
    sh = Sheet(x - size * 1.2, y + size * 0.95, size * 2.4, size * 1.9)
    p = [(x + a * size, y + b * size) for a, b in pts]
    for a, b in links:
        sh.line([p[a], p[b]], CHALK[:3] + (150,), 0.07)
    for i, (a, b) in enumerate(p):
        five(sh, a, b, 0.42 if i % 3 else 0.6, i * 1.3)
    sh.text(x, y - size * 0.72, name, 0.55, CHALK, turn=rng.random() * 5 - 2.5)
    sh.lay(img, rough=0.7)


def cumulus(x, y, w):
    """A fat cloud with a flat bottom, daub over daub from the top down."""
    sh = Sheet(x - w * 0.75, min(y + w * 0.62, TOP + 3), w * 1.5, w * 0.80)
    r_ = np.random.default_rng(int(x * 10))
    daubs = []
    for k in range(int(26 + w * 5)):
        q = np.clip(r_.normal(0, 0.24), -0.5, 0.5)
        e = (1 - (2 * q) ** 2) ** 0.8 * (0.74 + 0.26 * np.sin(q * 17 + x)) * 0.42
        h = r_.random() ** 0.8 * e
        daubs.append((h, q, (0.045 + 0.075 * r_.random()) * (0.55 + 0.6 * (1 - abs(2 * q)))))
    light, mid, shade = rgb(255, 249, 232), rgb(236, 222, 208), rgb(160, 172, 196)
    for h, q, r in sorted(daubs, reverse=True):
        cx, cy, r = x + q * w, y + h * w, r * w
        k = np.clip(1 - h / 0.21, 0, 1)
        c1 = lerp(lerp(light, mid, k), shade, k ** 2 * 0.85) * 255
        c0 = lerp(c1 / 255, shade, 0.50) * 255
        sh.oval(cx, cy, r, r * 0.86, tuple(int(v) for v in c0) + (255,))
        sh.oval(cx - r * 0.16, cy + r * 0.16, r * 0.80, r * 0.68, tuple(int(v) for v in c1) + (255,))
        if k < 0.6:
            sh.oval(cx - r * 0.30, cy + r * 0.34, r * 0.42, r * 0.32, tuple(int(v) for v in lerp(c1 / 255, light, 0.7) * 255) + (255,))
    sh.oval(x, y - w * 0.012, w * 0.47, w * 0.035, tuple(int(v) for v in shade * 250) + (255,))
    sh.lay(img, hairs=0.09, rough=2.4)


if DAY:
    print("day clouds")
    sun = AROUND * 0.75 + 60                 # A painted one, over the hills in the west.
    sh = Sheet(sun - 16, 31, 32, 22)
    for r, c in ((9.5, (250, 216, 150, 70)), (7.2, (252, 212, 132, 110)), (5.2, (254, 206, 112, 255)), (4.4, (255, 228, 150, 255))):
        sh.oval(sun, 21.5, r, r * 0.95, c)
    sh.lay(img, rough=1.6)
    spots = sorted(((i + 0.15 + 0.7 * rng.random()) * AROUND / 30, 21.5 + 7.5 * rng.random(), 9 + 34 * rng.random() ** 1.7) for i in range(30))
    for x, y, w in sorted(spots, key=lambda t: t[2]):
        if abs(x - sun) > 26:
            cumulus(x, y, w)

# --- The land -------------------------------------------------------------------------------------------------------
def rock(h, dark, light, seed, face=8.0, bands=0.0, soft=1.2):
    """A range under the line h, its folds lit from the right."""
    k = edge(h, soft)
    depth = np.maximum(h[None, :] - A[:, None], 0)
    lean = (depth * 0.9, (field(30, 12, seed + 5) - 0.5) * 16 + depth * 0.5)
    f1 = 1 - np.abs(field(face, 13, seed, lean) * 2 - 1)
    f2 = 1 - np.abs(field(face * 0.42, 6, seed + 1, lean) * 2 - 1)
    f = f1 * 0.68 + f2 * 0.32
    d = (np.roll(f, -5, 1) - np.roll(f, 5, 1)) * (9 / face) * 3.2
    l = d + (B_STEEP * 0.5 + B_UP * 0.5) * 0.24 + 0.32 * np.exp(-depth / 1.1)
    l = 0.34 * step(-0.32, -0.12, l) + 0.33 * step(0.02, 0.20, l) + 0.33 * step(0.34, 0.60, l)
    col = lerp(dark[None, None], light[None, None], l[..., None])
    if bands:
        st = field(400, 0.55, seed + 9, (np.broadcast_to((line(40, seed + 8) - 0.5)[None, :] * 1.5, (H, W)), np.zeros((H, W), np.float32)))
        col = col * (1 + bands * (st - 0.5))[..., None]
    col = col * (1 + 0.10 * B_STEEP)[..., None]
    put(img, col, k)
    return k


print("mountains")
far = 17.3 + 6.4 * line(120, 201) * (0.35 + 0.65 * line(44, 202)) + 1.7 * line(15, 203) + 0.6 * line(5, 204)
rock(far, *((rgb(122, 134, 166), rgb(196, 184, 186)) if DAY else (rgb(54, 78, 108), rgb(122, 142, 156))), 210, 11)
haze = np.exp(-((A - 17.0) / 1.7) ** 2)[:, None] * (0.25 + 0.45 * np.clip(glow, 0, 1))[None, :]
put(img, rgb(246, 214, 168) if DAY else rgb(196, 146, 112), np.broadcast_to(haze, (H, W)).copy())

mes = line(74, 221) * 0.62 + line(27, 222) * 0.38
high = 7.4 * step(0.50, 0.56, mes) + 2.6 * step(0.60, 0.635, mes) + 1.7 * step(0.36, 0.52, mes)
mesa = 15.9 + high * (0.72 + 0.4 * line(150, 223)) + 0.35 * line(4, 224) + 0.8 * line(19, 225)
rock(mesa, *((rgb(128, 58, 46), rgb(232, 142, 88)) if DAY else (rgb(52, 44, 66), rgb(158, 118, 108))), 230, 4.6, 0.36)
put(img, rgb(240, 186, 130) if DAY else rgb(150, 112, 100), np.broadcast_to(np.exp(-((A - 15.6) / 1.1) ** 2)[:, None] * 0.35, (H, W)).copy())

near = 14.2 + 3.0 * line(58, 241) ** 1.4 + 0.9 * line(13, 242) + 0.3 * line(3.2, 243)
rock(near, *((rgb(104, 62, 44), rgb(214, 148, 92)) if DAY else (rgb(28, 25, 40), rgb(92, 74, 76))), 250, 6.0)
floor_ = 13.1 + 0.8 * line(36, 261) + 0.15 * line(2.4, 262)
k = edge(floor_, 1.4)
put(img, (rgb(204, 146, 96) if DAY else rgb(70, 56, 56)) * (1 + (0.14 if DAY else 0.22) * B_FLAT + 0.35 * (field(7, 0.5, 263) - 0.5))[..., None], k)

print("things in it")
land = lambda x: float(np.interp(x % AROUND, X, np.maximum(near, floor_)))
# Poles with a wire, all the way round. Whoever painted them counted wrong once.
xs = []
x = 0.0
while x < AROUND - 12:
    xs.append(x + rng.random() * 1.0)
    x += 17.5
xs.append(xs[0] + AROUND)
pole = [(x, land(x) - 0.4, land(x) + 2.6) for x in xs]
for (x0, b0, t0), (x1, b1, t1) in zip(pole, pole[1:]):
    sh = Sheet(x0 - 1.5, max(t0, t1) + 1, x1 - x0 + 3, 6.0, 3)
    sag = [(lerp(x0, x1, q), lerp(t0, t1, q) - 1.1 * q * (1 - q) * 2) for q in np.linspace(0, 1, 14)]
    sh.line([(a, b - 0.15) for a, b in sag], (24, 22, 32, 235), 0.07)
    sh.line([(x0, b0), (x0 + 0.05, t0 + 0.25)], (24, 20, 28, 255), 0.22)
    sh.line([(x0 - 0.62, t0 - 0.1), (x0 + 0.62, t0 - 0.02)], (24, 20, 28, 255), 0.15)
    sh.line([(x0 + 0.09, b0), (x0 + 0.13, t0 + 0.2)], (124, 116, 120, 160), 0.05)
    sh.lay(img, rough=0.5)


def cactus(x, high_, b=None):
    b = land(x) - 0.5 if b is None else b
    sh = Sheet(x - 3, b + high_ + 1, 6, high_ + 1.6, 3)
    dark, lit_ = ((52, 78, 52, 255), (148, 170, 104, 255)) if DAY else ((22, 34, 34, 255), (92, 124, 108, 255))
    w = high_ * 0.13
    for col, off, wid in ((dark, 0, w), (lit_, w * 0.30, w * 0.16)):
        sh.line([(x + off, b), (x + off, b + high_ - w * 0.4)], col, wid)
        if col is dark:
            sh.oval(x, b + high_ - w * 0.5, w * 0.5, w * 0.5, col)
        for side, y0, up_ in ((-1, 0.38, 0.34), (1, 0.50, 0.30)):
            e = x + side * high_ * 0.21
            pts = [(x + off, b + high_ * y0), (e + off, b + high_ * (y0 + 0.03)), (e + off, b + high_ * (y0 + up_))]
            sh.line(pts, col, wid * 0.8)
            if col is dark:
                sh.oval(e, b + high_ * (y0 + up_), w * 0.4, w * 0.4, col)
                sh.oval(e, b + high_ * (y0 + 0.03), w * 0.4, w * 0.4, col)
    sh.lay(img, rough=0.8)


for k in range(58):
    cactus(rng.random() * AROUND, 1.6 + 2.6 * rng.random() ** 1.5)


def saucer(x, y, r, tilt=0.0, beam=None, name=""):
    sh = Sheet(x - r * 1.7 - 3, y + r * 1.0 + 0.6, r * 3.4 + 6, y - 12.0 + r + 1, 3)
    c_, s_ = np.cos(tilt), np.sin(tilt)
    at_ = lambda a, b: (x + a * c_ - b * s_, y + a * s_ + b * c_)
    if beam:
        sh.poly([at_(-r * 0.24, -r * 0.1), at_(r * 0.24, -r * 0.1), (x + r * 0.95, beam), (x - r * 0.95, beam)], (120, 214, 112, 120))
        sh.poly([at_(-r * 0.12, -r * 0.1), at_(r * 0.12, -r * 0.1), (x + r * 0.45, beam), (x - r * 0.45, beam)], (150, 246, 128, 130))
    ring = lambda rx, ry, dy, n=48: [at_(np.cos(q) * rx, np.sin(q) * ry + dy) for q in np.linspace(0, 2 * np.pi, n)]
    sh.poly(ring(r * 0.40, r * 0.42, r * 0.14), GLOW)
    sh.poly(ring(r * 0.15, r * 0.24, r * 0.26), (212, 255, 196, 255))
    sh.poly(ring(r, r * 0.26, 0), (58, 66, 84, 255))
    sh.poly([at_(np.cos(q) * r * 0.98, np.sin(q) * r * 0.24 + r * 0.035) for q in np.linspace(0.05, np.pi - 0.05, 30)] + [at_(-r * 0.7, r * 0.06), at_(r * 0.7, r * 0.06)], (146, 160, 170, 255))
    for q in np.linspace(-0.82, 0.82, 7):
        a, b = at_(q * r, -r * 0.08 - r * 0.10 * (1 - q * q))
        sh.oval(a, b, r * 0.06, r * 0.06, (246, 196, 96, 255))
    if name:
        sh.text(x, y - r * 0.62 if not beam else y + r * 0.86, name, 0.62, CHALK, turn=2)
    sh.lay(img, rough=0.9)


def cow(x, y, s):
    sh = Sheet(x - s * 2, y + s * 1.6, s * 4, s * 3.2, 4)
    c = (232, 226, 210, 255); d = (32, 28, 34, 255)
    sh.oval(x, y, s * 0.9, s * 0.42, c)
    for a in (-0.6, -0.4, 0.45, 0.65):
        sh.line([(x + a * s, y - 0.2 * s), (x + a * s * 1.25, y - 0.85 * s)], c, s * 0.14)
    sh.oval(x + s * 1.02, y + s * 0.30, s * 0.30, s * 0.22, c)
    sh.oval(x + s * 1.22, y + s * 0.24, s * 0.13, s * 0.12, (206, 146, 140, 255))
    sh.oval(x - s * 0.25, y + s * 0.12, s * 0.27, s * 0.2, d); sh.oval(x + s * 0.4, y - s * 0.06, s * 0.2, s * 0.17, d)
    sh.line([(x - s * 0.9, y + 0.1 * s), (x - s * 1.25, y + 0.5 * s)], c, s * 0.07)
    sh.lay(img, rough=0.5)


def note(x, y, words, high_=0.75, col=CHALK, font="PermanentMarker-Regular.ttf", turn=0.0, box=None):
    wide = max(len(w) for w in words) * high_ * 0.95 + 3
    sh = Sheet(x - wide / 2, y + high_ * 1.2, wide, len(words) * high_ * 1.75 + 2, 3)
    if box:
        w2 = max(len(w) for w in words) * high_ * (0.36 if "Anton" in font or "Barlow" in font else 0.42)
        sh.poly([(x - w2, y + high_ * 1.0), (x + w2, y + high_ * 1.05), (x + w2 * 1.01, y - (len(words) - 1) * high_ * 1.6 - high_ * 0.95), (x - w2 * 0.99, y - (len(words) - 1) * high_ * 1.6 - high_)], box)
    for i, w in enumerate(words):
        sh.text(x, y - i * high_ * 1.6, w, high_, col, font, turn)
    sh.lay(img, rough=0.6)


ridge = np.maximum(np.maximum(far, mesa), near)


def free(x0, x1, wide):
    """Where between x0 and x1 there is most sky for something this wide."""
    best = min(np.arange(x0 + wide / 2, x1 - wide / 2, 3.0), key=lambda x: ridge[(np.arange(int((x - wide / 2) * PX), int((x + wide / 2) * PX), 40)) % W].max())
    print("  free sky at %.0f (hills up to %.1f)" % (best, ridge[(np.arange(int((best - wide / 2) * PX), int((best + wide / 2) * PX), 40)) % W].max()))
    return best


SIDE = AROUND / 4                    # A strip: one side, then the corner after it.
north, east, south, west = 0.0, SIDE, SIDE * 2, SIDE * 3

if DAY:
    def bird(x, y, r, tilt=0.0):
        sh = Sheet(x - r * 1.5, y + r, r * 3, r * 2, 3)
        for side in (-1, 1):
            sh.line([(x + side * r * q, y + r * (0.55 * np.sin(q * 2.6) + side * tilt * q)) for q in np.linspace(0, 1, 9)], (44, 36, 40, 255), 0.16 * r)
        sh.lay(img, rough=0.4)


    def biplane(x, y, r, words):
        """Flies to the right, with something in tow."""
        long = len(words) * r * 0.40
        sh = Sheet(x - long - r * 4.2, y + r * 1.6, long + r * 6.4, r * 3.2, 3)
        red, dark, cream = (178, 52, 40, 255), (52, 34, 34, 255), (240, 228, 200, 255)
        top = [(x - r * 2.6 - long + q * long, y + r * (0.36 + 0.10 * np.sin(q * 9))) for q in np.linspace(0, 1, 30)]
        low = [(a, b - r * 0.78) for a, b in top]
        sh.poly(top + low[::-1], cream)
        sh.line([top[-1], (x - r * 1.5, y), low[-1]], dark, 0.06 * r)
        n_ = len(words)
        for i, c_ in enumerate(words):
            q = (i + 0.7) / (n_ + 0.4)
            if c_ != " ":
                sh.text(x - r * 2.6 - long + q * long, y + r * (-0.03 + 0.10 * np.sin(q * 9)), c_, r * 0.46, dark, "Anton-Regular.ttf")
        sh.poly([(x - r * 1.5, y + r * 0.10), (x + r * 0.9, y + r * 0.26), (x + r * 1.1, y), (x + r * 0.9, y - r * 0.26), (x - r * 1.4, y - r * 0.06)], red)
        sh.poly([(x - r * 1.55, y + r * 0.55), (x - r * 1.2, y + r * 0.10), (x - r * 1.5, y)], red)
        sh.poly([(x - r * 0.15, y + r * 0.72), (x + r * 0.75, y + r * 0.78), (x + r * 0.72, y + r * 0.64), (x - r * 0.15, y + r * 0.60)], red)
        sh.poly([(x - r * 0.25, y - r * 0.18), (x + r * 0.65, y - r * 0.12), (x + r * 0.62, y - r * 0.26), (x - r * 0.25, y - r * 0.32)], red)
        for a in (0.0, 0.55):
            sh.line([(x + a * r, y + r * 0.68), (x + a * r, y - r * 0.2)], dark, 0.05 * r)
        sh.oval(x + r * 0.05, y + r * 0.30, r * 0.13, r * 0.14, (226, 186, 150, 255))
        sh.oval(x + r * 0.42, y - r * 0.52, r * 0.16, r * 0.17, dark)
        sh.oval(x + r * 1.16, y, r * 0.05, r * 0.62, (90, 80, 76, 150))
        sh.lay(img, rough=0.6)


    INK = (72, 60, 58, 255)
    WHITE = (250, 246, 232, 255)
    biplane(free(north + 110, north + 330, 26) + 9, 27.0, 2.2, "COME HOME PAM")
    note(north + 330, 29.2, ["SKY: 2 COATS"], 0.8, INK)
    note(free(north + 10, north + 110, 16), 26.0, ["HILLS BY DALE.", "SKY BY SOMEBODY CHEAPER."], 0.62, INK)
    for k, (dx, dy, r) in enumerate(((0, 0, 1.0), (3.4, 1.3, 0.8), (6.0, -0.4, 0.7))):
        bird(east + 226 + dx, 27.6 + dy, r, 0.1 * (k - 1))
    note(east + 230, 25.4, ["BIRDS (3)"], 0.6, INK)
    note(east + 330, 28.8, ["PLEASE DO NOT DRIVE", "INTO THE HORIZON"], 0.95, (150, 44, 34, 255), "Anton-Regular.ttf")
    cumulus(south + 330, 24.0, 34)
    note(south + 330, 27.4, ["CLOUD 9", "(CLOSED)"], 0.95, (120, 128, 152, 255))
    note(south + 40, 28.6, ["REPEAT SKY x4"], 0.55, INK)
    biplane(west + 330, 27.4, 2.0, "OR SEND THE DRILL BACK")
    note(west + 60, 21.6, ["SUN"], 0.8, (176, 96, 40, 255))
    note(west + 60, 20.2, ["(NOT TO SCALE)"], 0.5, (176, 96, 40, 255))
else:
    # The corner the runway points at: what everybody sees first.
    saucer(north + 372, 26.0, 5.2, 0.10, name="WEATHER BALLOON")
    saucer(north + 214, 27.4, 2.6, -0.16)
    saucer(north + 226, 25.6, 1.8, -0.10)
    sign_in_the_sky(free(north + 60, north + 300, 13), 26.8, 5.0, [(-0.8, -0.35), (-0.8, 0.35), (0.62, 0.35), (0.62, 0.14), (0.82, 0.14), (0.82, -0.14), (0.62, -0.14), (0.62, -0.35)],
                    [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 0)], "BATTERY (EMPTY)")
    note(north + 305, 29.4, ["SKY ENDS HERE"], 0.9)
    note(north + 44, 24.4, ["MOUNTAINS: 40% OFF"], 0.62)

    saucer(east + 150, 27.0, 4.2, -0.05, beam=14.6)
    cow(east + 150.6, 20.4, 1.15)
    note(east + 164, 22.4, ["NOT A COW"], 0.62)
    sign_in_the_sky(free(east + 180, east + 350, 12), 26.6, 5.4,
                    [(-0.42, -0.62), (-0.48, -0.10), (-0.40, 0.12), (-0.22, 0.12), (-0.16, 0.10), (-0.14, 0.78), (0.04, 0.80), (0.08, 0.10), (0.24, 0.12), (0.38, 0.06), (0.62, -0.10), (0.52, -0.26), (0.36, -0.30), (0.26, -0.62)],
                    [(k, k + 1) for k in range(13)] + [(13, 0)], "ORION, PROBABLY")
    note(east + 352, 27.0, ["CLOUD", "(TEMPORARY)"], 0.72)

    sign_in_the_sky(free(south + 60, south + 200, 13), 26.8, 5.2, [(-0.95, 0.10), (-0.55, 0.16), (-0.18, 0.06), (0.16, 0.02), (0.30, 0.34), (0.72, 0.38), (0.86, 0.04), (0.60, -0.16)],
                    [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 3)], "THE BIG SPOON")
    note(south + 236, 27.6, ["PLEASE DO NOT DRIVE", "INTO THE HORIZON"], 0.95, (238, 206, 120, 255), "Anton-Regular.ttf")
    saucer(south + 338, 27.2, 3.4, 0.18, name="ALSO A BALLOON")
    note(south + 30, 24.0, ["REPEAT SKY x4"], 0.55)

    note(west + 58, 27.8, ["GLOW PAINT WAS", "ON OFFER"], 0.7, GLOW)
    saucer(west + 372, 26.8, 2.8, 0.08)

# --- The piece nobody finished ------------------------------------------------------------------------------------------
print("the piece nobody finished")
BARE = (south + 128.0, south + 192.0) if DAY else (west + 196.0, west + 268.0)
end = lambda s, k: s + (line(3.0, 300 + k)[:H] - 0.5) * 9
ys = np.arange(H)
l_ = BARE[0] + (ndimage.gaussian_filter1d(np.random.default_rng(71).random(H // 26 + 2), 0.6)[ys // 26] - 0.5) * 24 + np.random.default_rng(72).random(H) * 0.8
r_ = BARE[1] + (ndimage.gaussian_filter1d(np.random.default_rng(73).random(H // 26 + 2), 0.6)[ys // 26] - 0.5) * 24 + np.random.default_rng(74).random(H) * 0.8
hair = B_FLAT * 2.2
bare = np.clip((X[None, :] - l_[:, None] + hair) * 1.2 + 0.5, 0, 1) * np.clip((r_[:, None] - X[None, :] + hair) * 1.2 + 0.5, 0, 1)
put(img, np.ones(3, np.float32), bare)
mid = (BARE[0] + BARE[1]) / 2
sh = Sheet(BARE[0] - 6, 31.2, BARE[1] - BARE[0] + 12, 19.0, 2)
for gx in np.arange(BARE[0] - 4, BARE[1] + 5, 4.0):
    sh.line([(gx, 31), (gx, 12.5)], (104, 102, 108, 255), 0.05)
for gy in np.arange(13.0, 31.0, 4.0):
    sh.line([(BARE[0] - 5, gy), (BARE[1] + 5, gy)], (104, 102, 108, 255), 0.05)
hill = [(gx, 17.0 + 4.6 * np.interp(gx % AROUND, X, line(23, 401)) + 0.9 * np.interp(gx % AROUND, X, line(5, 402))) for gx in np.arange(BARE[0] - 4, BARE[1] + 4, 0.4)]
sh.line(hill, PENCIL, 0.12)
sh.line([(a, b - 2.0 - 0.8 * np.sin(a * 0.31)) for a, b in hill], (84, 82, 90, 255), 0.09)
RED = (176, 52, 40, 255)
if DAY:
    sh.text(mid - 13, 28.2, "TO DO", 1.05, PENCIL, turn=2)
    for i, (w_, ok) in enumerate((("HILLS", True), ("SKY", False), ("RING PAM", False))):
        y_ = 26.2 - i * 1.55
        sh.line([(mid - 18.0, y_ - 0.4), (mid - 18.0, y_ + 0.4), (mid - 17.0, y_ + 0.4), (mid - 17.0, y_ - 0.4), (mid - 18.0, y_ - 0.4)], PENCIL, 0.10)
        if ok:
            sh.line([(mid - 17.9, y_ + 0.05), (mid - 17.5, y_ - 0.35), (mid - 16.7, y_ + 0.75)], RED, 0.16)
        sh.text(mid - 12.2, y_, w_, 0.8, PENCIL, turn=1)
else:
    sh.text(mid - 9, 27.6, "SKY GOES HERE", 1.15, PENCIL, turn=2)
sh.text(mid + 15, 24.0, "RAN OUT OF BLUE", 0.72, RED, turn=-3)
sh.text(mid + 15, 22.7, "BACK MONDAY", 0.72, RED, turn=-3)
sh.text(mid - 22, 22.6, "HILL", 0.6, PENCIL, turn=4)
sh.text(mid - 1, 15.6, "HILL (SMALL)", 0.5, PENCIL, turn=-2)
# Trying the colours out.
for i, c_ in enumerate([(66, 134, 182), (106, 172, 200), (178, 206, 204), (242, 212, 158), (232, 142, 88), (128, 58, 46)] if DAY else [(24, 43, 80), (32, 66, 104), (48, 96, 120), (198, 138, 92), (158, 118, 108), GLOW[:3]]):
    gx = mid + 13 + (i % 3) * 2.6; gy = 28.4 - (i // 3) * 1.9
    sh.line([(gx - 0.9, gy), (gx - 0.2, gy + 0.3), (gx + 0.9, gy - 0.1)], c_ + (255,), 0.9)
sh.lay(img, hairs=0.0, rough=0.4)

# Runs of paint, and hands that were not dry.
for k in range(120):
    x = int(rng.random() * W); i = int((TOP - (18 + rng.random() * 12)) * PY); n = int((0.5 + 2.5 * rng.random() ** 2) * PY)
    if bare[min(i, H - 1), x] > 0.3 or i + n >= H - 2:
        continue
    col = img[i, x].copy() * (1.10 if k % 2 else 0.86)
    img[i:i + n, x:x + 2] = img[i:i + n, x:x + 2] * 0.45 + col * 0.55

img = np.clip(img, 0, 1)
out = np.zeros((HIGH * 4, STRIP, 3), np.uint8)
quarter = STRIP - 2 * MARGIN
for s in range(4):
    cols = np.arange(s * quarter - MARGIN, (s + 1) * quarter + MARGIN) % W
    out[s * HIGH:(s + 1) * HIGH] = (img[:, cols] * 255 + 0.5).astype(np.uint8)
name = WHO
where = os.path.join(HERE, "../../game/assets/textures/mural")
os.makedirs(where, exist_ok=True)
Image.fromarray(out).save(os.path.join(where, "mural_%s.jpg" % name), quality=90, subsampling=0)
print("bare from %.4f to %.4f of the way round" % (BARE[0] / AROUND, BARE[1] / AROUND))
if len(sys.argv) > 2:
    Image.fromarray(out).resize((STRIP // 4, HIGH), Image.LANCZOS).save(sys.argv[2], quality=88)
    big = Image.fromarray(out)
    for i, (x, y) in enumerate(((4100, 0), (5700, 512), (2500, 1024), (5900, 1536)) if DAY else ((6900, 0), (2700, 512), (3300, 1536), (4400, 1024))):
        big.crop((x, y, x + 1290, y + 512)).save(sys.argv[2].replace(".jpg", "_%d.jpg" % i), quality=90)

# --- Where the road hits the edge of the table: a tunnel, painted ----------------------------------------------------------
if DAY:
    print("tunnels")
    N, M = 2048, 22.0                              # pixels before it is made smaller, metres a cell is wide and high
    cells = []
    for which in range(2):
        r_ = np.random.default_rng(900 + which)
        im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        P = lambda x, y: ((x / M + 0.5) * N, (1 - y / M) * N)
        poly = lambda pts, c: d.polygon([P(*q) for q in pts], fill=c)
        arch = lambda w, foot, top, n=24: [(-w, foot)] + [(-w * np.cos(q), top - w + np.sin(q) * w) for q in np.linspace(0, np.pi, n)] + [(w, foot)]
        # Rock it goes into
        edge_ = [(np.cos(q) * (9.6 + 0.9 * r_.random()), 6.2 + np.sin(q) * (8.6 + 1.3 * r_.random())) for q in np.linspace(-0.55, np.pi + 0.55, 46)]
        poly([(-9.8, 0)] + [(a, max(b, 0)) for a, b in edge_[::-1]] + [(9.8, 0)], (150, 74, 54, 255))
        for k in range(190):
            a = r_.random() * 17 - 8.5; b = r_.random() * 13.5
            if (a / 9.0) ** 2 + ((b - 5) / 9.0) ** 2 < 1:
                q = 0.5 + 1.6 * r_.random()
                c = [(206, 116, 76), (226, 142, 92), (122, 58, 46), (176, 90, 62)][int(r_.random() * 4)]
                poly([(a, b), (a + q * 0.8, b + q * 0.5), (a + q * 0.6, b - q * 1.1), (a - q * 0.25, b - q * 0.7)], c + (255,))
        # The ring of stones
        ri, ro, y0 = 5.2, 6.9, 5.4
        stones = 13
        for i in range(stones):
            q0, q1 = np.pi * i / stones + 0.012, np.pi * (i + 1) / stones - 0.012
            t_ = 0.86 + 0.24 * r_.random()
            big = 0.55 if i == stones // 2 else 0.0
            poly([(np.cos(q) * (ro + big), y0 + np.sin(q) * (ro + big)) for q in np.linspace(q0, q1, 5)] + [(np.cos(q) * ri, y0 + np.sin(q) * ri) for q in np.linspace(q1, q0, 5)],
                 (int(206 * t_), int(188 * t_), int(158 * t_), 255))
        for side in (-1, 1):
            for i in range(4):
                t_ = 0.80 + 0.26 * r_.random()
                poly([(side * ri, i * 1.36), (side * ro, i * 1.36), (side * ro, i * 1.36 + 1.28), (side * ri, i * 1.36 + 1.28)], (int(202 * t_), int(184 * t_), int(154 * t_), 255))
        # Inside: dark, darker, and a bit of tomorrow at the end
        vx, vy = 0.25, 5.6
        for i in range(9):
            q = 1 - i / 9 * 0.86
            c = lerp(rgb(84, 62, 56), rgb(16, 13, 18), min(1, i / 5)) * 255
            pts = [(vx + (a - vx) * q, vy + (b - vy) * q) for a, b in arch(ri, 0.0, y0 + ri)]
            poly(pts, tuple(int(v) for v in c) + (255,))
        if which == 0:
            pts = [(vx + (a - vx) * 0.13, vy + (b - vy) * 0.13) for a, b in arch(ri, 0.0, y0 + ri)]
            poly(pts, (156, 208, 214, 255))
            poly([(vx - 0.66, vy - 0.73), (vx + 0.66, vy - 0.73), (vx + 0.66, vy - 0.35), (vx - 0.66, vy - 0.30)], (232, 176, 110, 255))
        else:
            for r, c in ((1.5, (120, 104, 72, 255)), (0.95, (214, 190, 120, 255)), (0.55, (255, 250, 222, 255))):      # Something is coming.
                d.ellipse([P(vx - r, vy + 0.2 + r), P(vx + r, vy + 0.2 - r)], fill=c)
        # The road, all the way in
        road = lambda w, q0, q1, off=0.0: [(vx + ((-w + off) - vx) * q0, vy * (1 - q0)), (vx + ((w + off) - vx) * q0, vy * (1 - q0)), (vx + ((w + off) - vx) * q1, vy * (1 - q1)), (vx + ((-w + off) - vx) * q1, vy * (1 - q1))]
        poly(road(4.9, 1.0, 0.13), (74, 70, 72, 255))
        for off in (-4.55, 4.55):
            poly(road(0.13, 1.0, 0.13, off), (226, 220, 200, 255))
        for off in (-0.24, 0.24):
            poly(road(0.10, 1.0, 0.13, off), (224, 170, 52, 255))
        # Lettering on the stones
        f = ImageFont.truetype(FONTS + "Anton-Regular.ttf", int(1.5 / M * N))
        poly([(-3.9, 13.0), (3.9, 13.15), (3.95, 15.0), (-3.85, 14.9)], (238, 226, 196, 255))
        w_ = "TUNNEL" if which == 0 else "TUNNEL (PAINTED)"
        if which == 1:
            f = ImageFont.truetype(FONTS + "Anton-Regular.ttf", int(0.92 / M * N))
        box = d.textbbox((0, 0), w_, font=f)
        a, b = P(0, 14.0)
        d.text((a - (box[0] + box[2]) / 2, b - (box[1] + box[3]) / 2), w_, font=f, fill=(70, 46, 40, 255))
        img_ = np.asarray(im).astype(np.float32) / 255
        # Painted by hand: everything is dragged along with the brush.
        hx = np.tile(strokes(1.15, 30, 1.4, 40 + which)[:, :1024], (1, 1)); hx = np.kron(np.tile(hx, (2, 1))[:1024], np.ones((2, 2), np.float32))
        hy = np.kron(np.tile(strokes(0.1, 36, 1.4, 50 + which)[:, :1024], (2, 1))[:1024], np.ones((2, 2), np.float32))
        yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
        img_ = np.stack([ndimage.map_coordinates(img_[..., k], [yy + hy * 3.4, xx + hx * 3.4], order=1, mode="nearest") for k in range(4)], -1)
        img_[..., :3] *= (1 + 0.10 * hx + 0.05 * hy)[..., None]
        im = Image.fromarray((np.clip(img_, 0, 1) * 255).astype(np.uint8))
        if which == 1:
            # Somebody tried. White is bare wood here as well.
            d = ImageDraw.Draw(im)
            cx, cy = 1.1, 3.3
            for k in range(26):
                q = r_.random() * 2 * np.pi; x0, y1 = cx + np.cos(q) * 1.5, cy + np.sin(q) * 1.0
                pts = [(x0, y1)]
                for j in range(5):
                    q += r_.normal(0, 0.35); x0 += np.cos(q) * (0.3 + 0.45 * r_.random()); y1 += np.sin(q) * (0.3 + 0.4 * r_.random()); pts.append((x0, y1))
                for (a, b), (a1, b1), wd in zip(pts, pts[1:], (7, 5, 4, 3, 2)):
                    d.line([P(a, b), P(a1, b1)], fill=(38, 30, 30, 255), width=wd)
            car = [(-1.5, -0.75), (-1.45, 0.05), (-1.15, 0.20), (-0.80, 0.95), (0.80, 0.98), (1.15, 0.22), (1.48, 0.05), (1.52, -0.75), (1.15, -0.80), (1.10, -1.15), (0.72, -1.15), (0.68, -0.80), (-0.66, -0.80), (-0.70, -1.14), (-1.08, -1.15), (-1.13, -0.80)]
            rag = []
            for (a, b), (a1, b1) in zip(car, car[1:] + car[:1]):
                for q in np.linspace(0, 1, 7)[:-1]:
                    rag.append((cx + lerp(a, a1, q) * 1.12 + r_.normal(0, 0.05), cy + lerp(b, b1, q) * 1.12 + r_.normal(0, 0.05)))
            d.polygon([P(*q) for q in rag], fill=(255, 255, 255, 255))
            d.polygon([P(cx + a * 0.93 + r_.normal(0, 0.04), cy + b * 0.93 + r_.normal(0, 0.04)) for a, b in car], fill=(30, 24, 22, 255))
            for off in (-0.95, 0.95):
                d.polygon([P(cx + off * 1.3 - 0.28, 0), P(cx + off * 1.3 + 0.28, 0), P(cx + off + 0.2, cy - 1.1), P(cx + off - 0.2, cy - 1.1)], fill=(26, 22, 24, 215))
            d.polygon([P(-5.3, 15.7), (P(5.2, 15.5)), P(5.3, 18.7), P(-5.2, 18.8)], fill=(34, 44, 44, 255))
            d.line([P(-5.3, 15.7), (P(5.2, 15.5)), P(5.3, 18.7), P(-5.2, 18.8), P(-5.3, 15.7)], fill=(196, 150, 98, 255), width=14)
            f = ImageFont.truetype(FONTS + "PermanentMarker-Regular.ttf", int(0.92 / M * N))
            t = Image.new("RGBA", (N, 420), (0, 0, 0, 0)); dt = ImageDraw.Draw(t)
            for i, w_ in enumerate(("DAYS SINCE", "SOMEBODY TRIED: 0")):
                box = dt.textbbox((0, 0), w_, font=f); dt.text((N / 2 - box[2] / 2, 20 + i * 100), w_, font=f, fill=(248, 240, 220, 255))
            t = t.rotate(1, resample=Image.BICUBIC)
            a, b = P(0, 18.4)
            im.alpha_composite(t, (0, int(b) - 30))
        cells.append(im.resize((1024, 1024), Image.LANCZOS))
    both = Image.new("RGBA", (2048, 1024))
    for i, c in enumerate(cells):
        both.paste(c, (i * 1024, 0))
    # Under the edge of the paint its colour goes on, so that smaller versions of the picture have no dark seam.
    a_ = np.asarray(both).astype(np.float32); solid = a_[..., 3] > 200
    near_ = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    a_[..., :3] = a_[..., :3][near_[0], near_[1]]
    Image.fromarray(a_.astype(np.uint8)).save(os.path.join(where, "mural_%s_extra.png" % name))
    if len(sys.argv) > 2:
        back = Image.new("RGB", (2048, 1024), (200, 140, 96)); back.paste(both, (0, 0), both)
        back.save(sys.argv[2].replace(".jpg", "_extra.jpg"), quality=90)
