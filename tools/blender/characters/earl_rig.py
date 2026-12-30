"""Big Earl: proportions, bones, and the pose he was cast in. The rest pose of the GLB is the statue itself, so the
shell only shows hairline cracks until he moves. Motions are posed on the shared human skeleton (lib.anim) with his
proportions; his own bones are a subset of it, some joints welded."""
import pickle

from lib.common import *  # noqa
from lib import anim, moves, skel
from lib.anim import CR, I, N, REST_Q
from lib.moves import Pose

HAND_SCALE = 1.22
SIDES = (("Left", -1, "l"), ("Right", 1, "r"))
# Earl's bone -> bone of the shared skeleton
BONES = [("hips", "Hips"), ("spine", "Spine"), ("chest", "Chest"), ("neck", "Neck"), ("head", "Head"), ("jaw", "Jaw")]
PARENT = {"hips": None, "spine": "hips", "chest": "spine", "neck": "chest", "head": "neck", "jaw": "head"}
for _s, _, _x in SIDES:
    for a, b, p in (("clavicle", "Shoulder", "chest"), ("upper_arm", "UpperArm", "clavicle"), ("forearm", "LowerArm", "upper_arm"), ("hand", "Hand", "forearm"),
                    ("thumb", "ThumbMetacarpal", "hand"), ("thumb_2", "ThumbDistal", "thumb"), ("index", "IndexProximal", "hand"), ("index_2", "IndexIntermediate", "index"),
                    ("fingers", "RingProximal", "hand"), ("fingers_2", "RingIntermediate", "fingers"), ("thigh", "UpperLeg", "hips"), ("shin", "LowerLeg", "thigh"), ("foot", "Foot", "shin")):
        BONES.append(("%s_%s" % (a, _x), _s + b))
        PARENT["%s_%s" % (a, _x)] = p if p in ("chest", "hips") else "%s_%s" % (p, _x)
NAMES = [a for a, _ in BONES]
HERO = dict(BONES)


def base():
    return pickle.load(open(WORK / "earl_base.pkl", "rb"))


_b = None


def joints():
    """Joint positions in the shared rest pose."""
    global _b
    _b = _b or base()
    M = _b["J"]
    J = {n: np.asarray(M[n], float).copy() for n in N}
    d = lambda n: CR[I[n]][:, 1]
    J.update(Root=np.zeros(3), Hips=np.array([0, -0.004, 0.845]), Spine=np.array([0, -0.012, 0.935]), Chest=np.array([0, -0.010, 1.065]), UpperChest=np.array([0, -0.012, 1.170]),
             Neck=np.array([0, -0.014, 1.362]), Head=np.array([0, 0.006, 1.478]))
    k = HEAD_SCALE
    for n in ("Jaw", "LeftEye", "RightEye"):
        J[n] = J["Head"] + (M[n] - M["Head"]) * k
    for s, sg, _ in SIDES:
        J[s + "Shoulder"] = np.array([sg * 0.040, 0.0, 1.300])
        J[s + "UpperArm"] = np.array([sg * 0.205, -0.006, 1.302])
        J[s + "LowerArm"] = J[s + "UpperArm"] + d(s + "UpperArm") * 0.262
        J[s + "Hand"] = J[s + "LowerArm"] + d(s + "LowerArm") * 0.232
        for n in N:
            if n.startswith(s) and any(q in n for q in ("Thumb", "Index", "Middle", "Ring", "Little")):
                J[n] = J[s + "Hand"] + (M[n] - M[s + "Hand"]) * HAND_SCALE
        J[s + "UpperLeg"] = np.array([sg * 0.090, -0.004, 0.805])
        J[s + "LowerLeg"] = J[s + "UpperLeg"] + d(s + "UpperLeg") * 0.350
        f = J[s + "LowerLeg"] + d(s + "LowerLeg") * 0.360
        f[2] = 0.095
        J[s + "Foot"] = f
        t = d(s + "Toes")
        J[s + "Toes"] = f + np.array([t[0], t[1], 0]) * 0.130 + [0, 0, -0.068]
    return J


HEAD_SCALE = 1.20
# boot, from the ankle: heel, ball, tip along the foot
HEEL, BALL, TIP = -0.080, 0.130, 0.192


def skeleton():
    J = joints()
    sole = {}
    for s, _, _ in SIDES:
        t = CR[I[s + "Toes"]][:, 1]
        f = J[s + "Foot"] * [1, 1, 0]
        sole[s] = (f + t * HEEL, f + t * BALL, f + t * TIP)
    return anim.Skeleton(J, sole)


SK = skeleton()
WELD = ["UpperChest", "LeftToes", "RightToes"] + [s + "ThumbProximal" for s in ("Left", "Right")]


OPEN = dict(per={"Index": (4, 8, 5), "Middle": (6, 10, 6), "Ring": (6, 10, 6), "Little": (6, 10, 6)}, thumb=(-12, 4, 2))


def hands(p, side, per, thumb, spread=1.0):
    return p.fingers(side, anim.finger_pose(per_finger=per, thumb=thumb, spread=spread))


def statue():
    """Howdy. Feet where the plinth has its base plates."""
    p = Pose(sk=SK)
    p.hips(x=0.0, y=-0.004, z=0.8455, pitch=0)
    p.spine(0, 0, 0).head(0, 0, 0)
    p.foot("Left", -0.1218 - 0.012, 0.114, yaw=5).foot("Right", 0.1218 + 0.012, 0.114, yaw=-6)
    p.add(RightShoulder=(0, 0, 6))
    p.hand("Right", (0.282, 0.080, 0.165), (0.75, -0.25, -1.0), (0.13, 0.04, 1.0), (-0.10, 1.0, 0.0))
    p.hand("Left", (0.000, 0.146, -0.340), (-1.0, -0.55, 0.05), (0.34, 0.06, -0.94), (0.30, -0.95, 0.05))
    hands(p, "Right", {"Index": (2, 10, 6), "Middle": (6, 12, 8), "Ring": (8, 13, 8), "Little": (9, 13, 8)}, (-14, 4, 4), 1.0)
    hands(p, "Left", {"Index": (26, 40, 24), "Middle": (32, 46, 28), "Ring": (36, 48, 30), "Little": (38, 48, 30)}, (-6, 6, 6), 0.35)
    return p


ST = statue()
_Q, _P = ST.c.world(SK)
SQ = {n: _Q[0, I[n]] for n in N}  # world rotations and joints of the statue
SR = {n: mat_from_q(_Q[0, I[n]]) for n in N}
SP = {n: _P[0, I[n]] for n in N}


def frames():
    """Rest frames of Earl's own bones (without gun and cig)."""
    return [SR[HERO[b]] for b in NAMES], [SP[HERO[b]] for b in NAMES]


if __name__ == "__main__":
    for n in N:
        if not any(k in n for k in ("Middle", "Little")):
            print("%-22s %s  y %s" % (n, np.round(SP[n], 3), np.round(SR[n][:, 1], 2)))
    sl = SK.sole_world(_Q, _P, "Left")[0], SK.sole_world(_Q, _P, "Right")[0]
    print("soles", np.round(sl, 3))
