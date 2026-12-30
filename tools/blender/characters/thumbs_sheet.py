"""Contact sheet of asset thumbnails, to choose assets by eye.
Usage: python -I thumbs_sheet.py out.jpg pack [pack ...] [--sub clothes]"""
import pathlib, sys
from PIL import Image, ImageDraw
ROOT = pathlib.Path(__file__).resolve().parents[3]
args = sys.argv[1:]
sub = None
if "--sub" in args:
    i = args.index("--sub"); sub = args[i + 1]; del args[i:i + 2]
out, packs = args[0], args[1:]
S = 170
cells = []
for p in packs:
    base = ROOT / ".cache" / "dl" / ("mh_" + p) / "x"
    for th in sorted(base.rglob("*.thumb")):
        if sub and sub not in th.parts:
            continue
        nfaces = 0
        obj = next(iter(th.parent.glob("*.obj")), None)
        if obj:
            with open(obj, errors="ignore") as f:
                nfaces = sum(1 for l in f if l.startswith("f "))
        tex = max((im for im in th.parent.iterdir() if im.suffix.lower() in (".png", ".jpg", ".jpeg")), key=lambda q: q.stat().st_size, default=None)
        ts = ""
        if tex:
            try:
                ts = "%dx%d" % Image.open(tex).size
            except Exception:
                ts = "?"
        cells.append((th, "%s f%d t%s" % (th.stem, nfaces, ts)))
cols = 8
rows = (len(cells) + cols - 1) // cols
im = Image.new("RGB", (cols * S, rows * (S + 24)), (40, 40, 40))
d = ImageDraw.Draw(im)
for k, (th, name) in enumerate(cells):
    x, y = (k % cols) * S, (k // cols) * (S + 24)
    try:
        t = Image.open(th).convert("RGBA")
        bg = Image.new("RGBA", t.size, (90, 90, 90, 255)); bg.alpha_composite(t)
        t = bg.convert("RGB"); t.thumbnail((S - 4, S - 4))
        im.paste(t, (x + 2, y + 2))
    except Exception as e:
        d.text((x + 4, y + 40), "ERR", fill=(255, 0, 0))
    d.text((x + 3, y + S - 2), name[:30], fill=(255, 255, 160))
    d.text((x + 3, y + S + 9), name[30:60], fill=(255, 255, 160))
im.save(out, quality=88)
print(len(cells), im.size)
