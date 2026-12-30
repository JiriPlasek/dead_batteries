"""Contact sheet of Poly Haven thumbnails, for choosing assets by eye.
usage: python -I contact_sheet.py out.png cols size id1 id2 ..."""
import io, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw

out, cols, size, ids = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".cache", "thumbs")
os.makedirs(cache, exist_ok=True)

def get(i):
    p = os.path.join(cache, i + ".png")
    if not os.path.exists(p):
        u = f"https://cdn.polyhaven.com/asset_img/thumbs/{i}.png?width=256&height=256"
        r = urllib.request.Request(u, headers={"User-Agent": "asset-fetch-script/1.0"})
        try:
            data = urllib.request.urlopen(r, timeout=30).read()
            open(p, "wb").write(data)
        except Exception as e:
            print("fail", i, e)
            return i, None
    try:
        return i, Image.open(p).convert("RGB")
    except Exception:
        return i, None

with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(get, ids))
rows = (len(ids) + cols - 1) // cols
sheet = Image.new("RGB", (cols * size, rows * (size + 14)), (20, 20, 20))
d = ImageDraw.Draw(sheet)
for n, (i, im) in enumerate(res):
    x, y = (n % cols) * size, (n // cols) * (size + 14)
    if im:
        im.thumbnail((size - 4, size - 4))
        sheet.paste(im, (x + 2, y + 2))
    d.text((x + 3, y + size - 1), i[:26], fill=(230, 230, 200))
sheet.save(out)
