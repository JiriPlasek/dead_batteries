"""Draws the game's icon: a battery that has had enough.  make_icon.py <out.png> <out.ico>"""
import sys
import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 1024
PAPER, INK, RED, AMBER = (226, 217, 196), (18, 16, 13), (214, 52, 28), (243, 178, 48)
random.seed(4)


def rounded(size, box, r):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
    return m


def draw(stripes):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    tile = rounded((S, S), (24, 24, S - 24, S - 24), 150)
    bg = Image.new("RGB", (S, S), AMBER)
    d = ImageDraw.Draw(bg)
    # Hazard paint, worn off. Left out of the smallest sizes, where it is only noise.
    for i in range(-10, 14 if stripes else -10):
        x = i * 190
        d.polygon([(x, S), (x + 95, S), (x + 95 + S, 0), (x + S, 0)], fill=INK)
    grain = Image.effect_noise((S, S), 70).filter(ImageFilter.GaussianBlur(1.2))
    bg = ImageChops.multiply(bg, Image.merge("RGB", [grain.point(lambda v: min(255, 150 + v // 2))] * 3))
    im.paste(bg, (0, 0), tile)

    # The battery, standing up, dented, with one red cell left.
    bat = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    b = ImageDraw.Draw(bat)
    b.rounded_rectangle((402, 120, 622, 230), 26, fill=PAPER)
    b.rounded_rectangle((252, 196, 772, 904), 74, fill=PAPER)
    b.rounded_rectangle((306, 250, 718, 850), 40, fill=INK)
    # Crosses for eyes, and the last of the charge for a mouth.
    for cx in (420, 604):
        for sx in (-1, 1):
            b.line((cx - 54 * sx, 366, cx + 54 * sx, 474), fill=PAPER, width=38)
    b.rounded_rectangle((348, 690, 676, 808), 18, fill=RED)
    for x in (430, 512, 594):
        b.line((x, 690, x, 808), fill=INK, width=16)
    bat = bat.rotate(9, resample=Image.BICUBIC, center=(512, 512))
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 190), (0, 0), bat.getchannel("A"))
    shadow = ImageChops.offset(shadow.filter(ImageFilter.GaussianBlur(16)), 14, 24)
    clip = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    clip.paste(shadow, (0, 0), tile)
    im.alpha_composite(clip)
    im.alpha_composite(bat)
    return im


big, plain = draw(True), draw(False)
big.resize((256, 256), Image.LANCZOS).save(sys.argv[1])
sizes = [256, 128, 64, 48, 32, 24, 16]
all_ = [(big if n > 40 else plain).resize((n, n), Image.LANCZOS) for n in sizes]
all_[0].save(sys.argv[2], sizes=[(n, n) for n in sizes], append_images=all_[1:])
