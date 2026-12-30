"""Big Earl, step 1 (Blender): a caricatured head with a fixed grin and a pair of thick hands, as raw material for the sculpt.
bash run_blender.sh earl_base.py"""
import pathlib
import pickle
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import hero, mh  # noqa

SYS = pack("makehuman_system_assets")
MACRO = dict(gender=1, age=0.60, muscle=0.80, weight=0.72, height=0.60, proportions=0.6)
TARGETS = {"head/head-square": 0.8, "head/head-rectangular": 0.4, "chin/chin-width-incr": 1.0, "chin/chin-prominent-incr": 0.9, "chin/chin-bones-incr": 0.8, "chin/chin-cleft-incr": 1.0,
           "chin/chin-height-incr": 0.55, "cheek/*-cheek-bones-incr": 0.55, "cheek/*-cheek-volume-incr": 0.35, "nose/nose-volume-incr": 0.35, "nose/nose-scale-vert-incr": 0.25,
           "nose/nose-width1-incr": 0.5, "nose/nose-point-up": 0.2, "mouth/mouth-scale-horiz-incr": 0.8, "mouth/mouth-laugh-lines-in": 0.8, "mouth/mouth-dimples-in": 0.6,
           "eyebrows/eyebrows-trans-forward": 0.5, "eyes/*-eye-scale-incr": 0.45, "ears/*-ear-scale-incr": 0.25, "neck/neck-scale-horiz-incr": 0.6,
           "hands/*-hand-scale-incr": 0.8, "hands/*-hand-fingers-diameter-incr": 1.0}
REST = {"mouth-corner-puller": 1.0, "mouth-open": 0.32, "mouth-upward-retraction": 0.35, "mouth-depression-retraction": 0.25, "eyebrows-left-up": 0.55, "eyebrows-right-up": 0.55,
        "eye-left-opened-up": 0.35, "eye-right-opened-up": 0.35}

mh.init()
h = mh.Human(targets=TARGETS, **MACRO)
h.face(REST)
h.wear(SYS / "eyes/low-poly/low-poly.mhclo", "Eyes", "eyes")
h.wear(SYS / "teeth/teeth_shape01/teeth_shape01.mhclo", "Teeth", "teeth")
P, J, T = h.parts()
J, T, R = mh.to_canonical_rest(P, J, T)
P["body"].hide[:] = False
eyes = {s: hero.sphere_fit(P["eyes"].co[P["eyes"].co[:, 0] * sg > 0]) for s, sg in (("Left", -1), ("Right", 1))}
pickle.dump(dict(body=P["body"], teeth=P["teeth"], eyes=eyes, J=J, T=T), open(WORK / "earl_base.pkl", "wb"), protocol=4)
print("earl base:", len(P["body"].co), "verts, height %.3f" % P["body"].co[:, 2].max(), "eyes", eyes)
