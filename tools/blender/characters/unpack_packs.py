"""Unpacks the cached MakeHuman packs into .cache/dl/mh_<name>/x (data files only)."""
import pathlib, sys, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
DL = ROOT / ".cache" / "dl"
OK = {".obj", ".mhclo", ".mhmat", ".mhskel", ".mpfbskel", ".mhw", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp",
      ".thumb", ".target", ".gz", ".json", ".txt", ".md", ".proxy", ".bvh", ".mhpxy", ".meta", ".license", ""}

for d in sorted(DL.glob("mh_*")):
    out = d / "x"
    z = d / (d.name[3:] + ".zip")
    if out.exists() or not (d / ".done").exists():
        continue
    tmp = d / "x_tmp"
    n = skipped = 0
    with zipfile.ZipFile(z) as zf:
        for i in zf.infolist():
            if i.is_dir():
                continue
            p = pathlib.PurePosixPath(i.filename)
            if p.is_absolute() or ".." in p.parts or ":" in i.filename:
                skipped += 1
                continue
            if p.suffix.lower() not in OK:
                skipped += 1
                continue
            t = tmp.joinpath(*p.parts)
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(zf.read(i))
            n += 1
    tmp.rename(out)
    print(d.name, "files", n, "skipped", skipped)
