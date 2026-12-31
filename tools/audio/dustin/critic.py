"""A borrowed opinion: Audiobox Aesthetics (Meta, CC BY 4.0) was trained on people rating music from 1 to 10.
PQ production quality, PC production complexity, CE content enjoyment, CU content usefulness. It hears mono at 16 kHz, so it knows
nothing about the picture between the speakers or about the top octave. Only for comparing versions with each other.

.cache/venv_critic/Scripts/python.exe tools/audio/dustin/critic.py file[@from-to] ... [--hop 10] [--json out.json]"""
import json
import math
import os
import re
import sys

os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
D = os.path.join(ROOT, ".cache", "dl", "aesthetics")
AXES = ("PQ", "PC", "CE", "CU")
torch.set_num_threads(6)


def load():
    from audiobox_aesthetics.model.aes import AesMultiOutput
    from safetensors.torch import load_file
    c = json.load(open(os.path.join(D, "config.json")))
    m = AesMultiOutput(**c)
    miss = m.load_state_dict(load_file(os.path.join(D, "model.safetensors")), strict=False)
    if miss.missing_keys or miss.unexpected_keys:
        raise SystemExit("weights do not fit: %s" % (miss,))
    return m.eval(), c["target_transform"]


def windows(path, a, b, hop):
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    x = x.mean(axis=1)[int(a * sr): int(b * sr) if b else None]
    from scipy.signal import resample_poly
    k = math.gcd(sr, 16000)
    x = resample_poly(x, 16000 // k, sr // k).astype(np.float32)
    n = 160000
    out = []
    for i in range(0, max(1, len(x) - n // 2), int(hop * 16000)):
        w = np.zeros(n, dtype=np.float32)
        s = x[i: i + n]
        w[: len(s)] = s
        out.append((a + i / 16000, w, len(s)))
    return out


def main():
    try:
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)
    except Exception:  # noqa: BLE001
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    hop = float(a[a.index("--hop") + 1]) if "--hop" in a else 10.0
    dest = a[a.index("--json") + 1] if "--json" in a else None
    files = [f for i, f in enumerate(a) if not f.startswith("--") and (i == 0 or a[i - 1] not in ("--hop", "--json"))]
    model, tt = load()
    res = {}
    for f in files:
        m = re.match(r"(.*)@([\d.]+)-([\d.]+)$", f)
        path, t0, t1 = (m[1], float(m[2]), float(m[3])) if m else (f, 0.0, None)
        rows = []
        for t, w, n in windows(path, t0, t1, hop):
            mask = torch.zeros((1, 1, len(w)), dtype=torch.bool)
            mask[..., :n] = True
            with torch.inference_mode():
                p = model({"wav": torch.from_numpy(w)[None, None], "mask": mask})
            rows.append((t, n / 160000) + tuple(float(p[k].squeeze()) * tt[k]["std"] + tt[k]["mean"] for k in AXES))
        r = np.array(rows)
        avg = (r[:, 2:] * r[:, 1:2]).sum(axis=0) / r[:, 1].sum()
        res[f] = {"mean": dict(zip(AXES, avg.round(3).tolist())), "windows": r.round(3).tolist()}
        print("%-44s %s   per window (PQ PC CE): %s" % (os.path.basename(path)[:34] + (f[len(path):]), "  ".join("%s %.2f" % (k, v) for k, v in zip(AXES, avg)),
              "  ".join("%.0fs %.1f %.1f %.1f" % (q[0], q[2], q[3], q[4]) for q in rows)[:900]), flush=True)
    if dest:
        json.dump(res, open(dest, "w"), indent=1)


if __name__ == "__main__":
    main()
