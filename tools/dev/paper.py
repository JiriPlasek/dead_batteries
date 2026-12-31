"""Paints what paper.gd has written down, on the processor.
usage: .cache/venv/Scripts/python.exe tools/dev/paper.py out_folder file.json [file.json ...]
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

S = 2                                    # So many times finer than the screen, and shrunk at the end.
_fonts, _pics = {}, {}


def font(path, size):
    k = (path, size)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(path, size)
    return _fonts[k]


def pic(path):
    if path not in _pics:
        _pics[path] = Image.open(path).convert("RGBA")
    return _pics[path]


def lay(canvas, mask, at, c):
    """One colour through a mask."""
    if mask.width < 1 or mask.height < 1:
        return
    a = c[3]
    if a < 1.0:
        mask = mask.point(lambda v: int(v * a + 0.5))
    canvas.paste(tuple(int(max(0, min(1, v)) * 255 + 0.5) for v in c[:3]), at, mask)


def shape(canvas, draw, pts, c):
    """Paints with a small mask that is as large as the thing."""
    x0 = math.floor(min(p[0] for p in pts)) - 2
    y0 = math.floor(min(p[1] for p in pts)) - 2
    x1 = math.ceil(max(p[0] for p in pts)) + 3
    y1 = math.ceil(max(p[1] for p in pts)) + 3
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, canvas.width), min(y1, canvas.height)
    if x1 <= x0 or y1 <= y0:
        return
    m = Image.new("L", (x1 - x0, y1 - y0), 0)
    draw(ImageDraw.Draw(m), [(p[0] - x0, p[1] - y0) for p in pts])
    lay(canvas, m, (x0, y0), c)


def warp(canvas, im, to, tint, solid=None):
    """A picture (or, with `solid`, a mask) through a matrix: `to` maps its pixels to the canvas."""
    a, b, c, d, e, f = to
    w, h = im.size
    pts = [(a * x + c * y + e, b * x + d * y + f) for x, y in ((0, 0), (w, 0), (w, h), (0, h))]
    x0, y0 = max(0, math.floor(min(p[0] for p in pts)) - 1), max(0, math.floor(min(p[1] for p in pts)) - 1)
    x1, y1 = min(canvas.width, math.ceil(max(p[0] for p in pts)) + 2), min(canvas.height, math.ceil(max(p[1] for p in pts)) + 2)
    det = a * d - b * c
    if x1 <= x0 or y1 <= y0 or abs(det) < 1e-9:
        return
    ia, ib, ic, id_ = d / det, -b / det, -c / det, a / det
    ie, if_ = -(ia * e + ic * f), -(ib * e + id_ * f)
    # Much smaller than it is: shrink it first, or it crawls.
    k = math.hypot(a, b)
    if k < 0.6 and solid is None:
        n = (max(1, round(w * k)), max(1, round(h * k)))
        im = im.resize(n, Image.LANCZOS)
        return warp(canvas, im, (a * w / n[0], b * w / n[0], c * h / n[1], d * h / n[1], e, f), tint)
    part = im.transform((x1 - x0, y1 - y0), Image.AFFINE, (ia, ic, ia * (x0 + 0.5) + ic * (y0 + 0.5) + ie - 0.0, ib, id_, ib * (x0 + 0.5) + id_ * (y0 + 0.5) + if_ - 0.0), Image.BICUBIC)
    if solid is not None:
        lay(canvas, part, (x0, y0), solid)
        return
    r, g, bl, al = part.split()
    if min(tint[:3]) < 1.0:
        r, g, bl = (ch.point(lambda v, t=t: int(v * t)) for ch, t in zip((r, g, bl), tint))
    if tint[3] < 1.0:
        al = al.point(lambda v: int(v * tint[3] + 0.5))
    canvas.paste(Image.merge("RGB", (r, g, bl)), (x0, y0), al)


def paint(d):
    W, H = (int(v) for v in d["size"])
    if os.path.isfile(d["back"]):
        b = Image.open(d["back"]).convert("RGB")
        k = max(W / b.width, H / b.height)
        b = b.resize((round(b.width * k), round(b.height * k)), Image.LANCZOS)
        x, y = (b.width - W) // 2, (b.height - H) // 2
        canvas = b.crop((x, y, x + W, y + H)).resize((W * S, H * S), Image.BICUBIC)
    else:
        canvas = Image.new("RGB", (W * S, H * S), (52, 46, 40))
    for o in d["ops"]:
        a, b, c, dd, e, f = o["m"]
        a, b, c, dd, e, f = a * S, b * S, c * S, dd * S, e * S, f * S
        at = lambda p: (a * p[0] + c * p[1] + e, b * p[0] + dd * p[1] + f)
        k = math.hypot(a, b)
        kind = o["k"]
        if kind == "rect":
            x, y, w, h = o["r"]
            q = [at(p) for p in ((x, y), (x + w, y), (x + w, y + h), (x, y + h))]
            if o["f"]:
                shape(canvas, lambda dr, p: dr.polygon(p, fill=255), q, o["c"])
            else:
                wide = max(1, round(max(o["w"], 1.0) * k))
                shape(canvas, lambda dr, p: dr.line(p + [p[0], p[1]], fill=255, width=wide, joint="curve"), q, o["c"])
        elif kind == "fill":
            shape(canvas, lambda dr, p: dr.polygon(p, fill=255), [at(p) for p in o["p"]], o["c"])
        elif kind == "poly":
            wide = max(1, round(max(o["w"], 1.0) * k))
            q = [at(p) for p in o["p"]]
            m = wide
            box = [(min(p[0] for p in q) - m, min(p[1] for p in q) - m), (max(p[0] for p in q) + m, max(p[1] for p in q) + m)]
            shape(canvas, lambda dr, p: dr.line(p[2:], fill=255, width=wide, joint="curve"), box + q, o["c"])
        elif kind == "pic":
            im = pic(o["t"])
            x, y, w, h = o["r"]
            sx, sy, sw, sh = o["s"]
            if (sx, sy, sw, sh) != (0, 0, im.width, im.height):
                im = im.crop((round(sx), round(sy), round(sx + sw), round(sy + sh)))
            kx, ky = w / im.width, h / im.height
            o0 = at((x, y))
            warp(canvas, im, (a * kx, b * kx, c * ky, dd * ky, o0[0], o0[1]), o["c"])
        elif kind == "text":
            size = max(1, round(o["s"] * k))
            fo = font(o["f"], size)
            rim = round(o["o"] * k * 0.5)
            words = o["t"]
            if o["l"] > 0:
                while words and fo.getlength(words) > o["l"] * k * 1.01 + 2:
                    words = words[:-1]
            if not words:
                continue
            bb = fo.getbbox(words, anchor="ls", stroke_width=rim)
            m = Image.new("L", (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), 0)
            ImageDraw.Draw(m).text((2 - bb[0], 2 - bb[1]), words, font=fo, fill=255, anchor="ls", stroke_width=rim, stroke_fill=255)
            p = at(o["p"])
            ca, sa = a / k, b / k
            ox, oy = bb[0] - 2, bb[1] - 2
            if abs(sa) < 1e-4:
                lay(canvas, m, (round(p[0] + ox), round(p[1] + oy)), o["c"])
            else:
                warp(canvas, m, (ca, sa, -sa, ca, p[0] + ca * ox - sa * oy, p[1] + sa * ox + ca * oy), None, o["c"])
    return canvas.resize((W, H), Image.LANCZOS)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for f in sys.argv[2:]:
        im = paint(json.load(open(f, encoding="utf-8")))
        n = os.path.join(out, os.path.splitext(os.path.basename(f))[0] + ".jpg")
        im.save(n, quality=92)
        print(n, im.size)
