"""Look development helper: runs several variants of one effect at low resolution and puts them under each other.
Used from throwaway scripts:  rows(["name", EffectSubclass], ..., path=..., frames=[...])"""
import numpy as np
from PIL import Image, ImageDraw

from fxlib import GREY, SAND, shade, srgb, tonemap


def strip(effect_cls, n, frames, bg, zoom=1):
    e = effect_cls(n)
    t, out, k = 0.0, [], 0
    e.steps = 0
    for i in range(max(frames) + 1):
        t = e.advance(t, e.time_of(i))
        if i in frames:
            f = e.shoot(t, i / (e.frames - 1), 2)
            bgc = bg[k % len(bg)] if isinstance(bg, list) else bg
            out.append(srgb(tonemap(shade(f, e.smoke_rgb, bgc))))
            k += 1
    e.f.close()
    return np.concatenate(out, 1)


def rows(variants, path, frames, n=128, bg=GREY, width=2000):
    parts = []
    for name, cls in variants:
        im = Image.fromarray((strip(cls, n, frames, bg) * 255).astype(np.uint8))
        ImageDraw.Draw(im).text((6, 4), name, fill=(255, 255, 120))
        parts.append(np.asarray(im))
    im = Image.fromarray(np.concatenate(parts, 0))
    if im.width > width:
        im = im.resize((width, im.height * width // im.width), Image.LANCZOS)
    im.save(path, quality=92)
    return path


def variant(base, **changes):
    """Subclass with some methods' dictionaries patched: settings=dict(...), look=dict(...), or plain class attributes."""
    st, lk = changes.pop("settings", None), changes.pop("look", None)

    class V(base):
        def settings(self, t, dt):
            s = super().settings(t, dt)
            if st:
                s.update({k: (v(self, t) if callable(v) else v) for k, v in st.items()})
            return s

        def look(self, t, x):
            s = super().look(t, x)
            if lk:
                s.update({k: (v(self, t, x) if callable(v) else v) for k, v in lk.items()})
            return s
    for k, v in changes.items():
        setattr(V, k, v)
    return V
