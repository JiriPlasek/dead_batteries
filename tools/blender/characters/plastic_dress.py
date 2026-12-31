"""The man the plastic soldiers were cast from, dressed (Blender): bash run_blender.sh plastic_dress.py -> .cache/work/plastic_man.pkl
Only a source of shapes for plastic_sculpt.py: body, eyes, jacket, trousers, boots, helmet, and the skeleton."""
import pathlib
import pickle
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crowd_geo import *  # noqa

mh.init()
h = mh.Human(gender=1, age=0.46, muscle=0.74, weight=0.52, height=0.50, proportions=0.60,
             targets={"head/head-square": 0.7, "chin/chin-width-incr": 0.7, "chin/chin-prominent-incr": 0.5, "chin/chin-bones-incr": 0.4, "nose/nose-scale-vert-incr": 0.2, "nose/nose-hump-decr": 0.3,
                      "cheek/*-cheek-bones-incr": 0.6, "cheek/*-cheek-inner-decr": 0.4, "neck/neck-scale-horiz-incr": 0.5, "eyes/*-eye-push2-in": 0.4, "eyebrows/eyebrows-trans-down": 0.5, "mouth/mouth-scale-horiz-incr": 0.3, "mouth/mouth-angles-down": 0.5})
common_wear(h, teeth=None)
for n, a in (("shirt", "shirts02:elvs_male_shirt_untucked_bd1"), ("pants", "pants01:cortu_cargo_pants"), ("boots", "shoes03:mindfront_shoes_biker_boots_male"), ("helmet", "hats02:mrgreaterthan_m1_helmet")):
    h.wear(wardrobe(a), name=n)
P, J, T = rest(h)
for k, p in P.items():
    print(k, "verts", len(p.co), "tris", p.ntris(), "lo", p.co.min(0).round(3), "hi", p.co.max(0).round(3), "pieces", comp_ids(p).max() + 1)
pickle.dump((P, J, T), open(WORK / "plastic_man.pkl", "wb"), protocol=4)
