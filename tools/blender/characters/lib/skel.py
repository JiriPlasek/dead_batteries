"""The skeletons. Bone names, hierarchy and axes follow Godot's humanoid profile:
Y runs along the bone; torso X = left, Z = forward; legs X = right, Z = forward;
arms (T-pose, palms down) X = back, Z = down for the left side. Mirrored bones mirror
exactly, so the same angle about X bends both sides the same way.

World is Blender style while building: X = character's right, Y = front, Z = up.
"""
import numpy as np

from .common import frame, norm

FINGERS = ["Index", "Middle", "Ring", "Little"]


def _hero():
    b = [("Root", None), ("Hips", "Root"), ("Spine", "Hips"), ("Chest", "Spine"), ("UpperChest", "Chest"),
         ("Neck", "UpperChest"), ("Head", "Neck"), ("Jaw", "Head"), ("LeftEye", "Head"), ("RightEye", "Head")]
    for s in ("Left", "Right"):
        b += [(s + "Shoulder", "UpperChest"), (s + "UpperArm", s + "Shoulder"), (s + "LowerArm", s + "UpperArm"),
              (s + "Hand", s + "LowerArm"), (s + "ThumbMetacarpal", s + "Hand"),
              (s + "ThumbProximal", s + "ThumbMetacarpal"), (s + "ThumbDistal", s + "ThumbProximal")]
        for f in FINGERS:
            b += [(s + f + "Proximal", s + "Hand"), (s + f + "Intermediate", s + f + "Proximal"),
                  (s + f + "Distal", s + f + "Intermediate")]
    for s in ("Left", "Right"):
        b += [(s + "UpperLeg", "Hips"), (s + "LowerLeg", s + "UpperLeg"), (s + "Foot", s + "LowerLeg"),
              (s + "Toes", s + "Foot")]
    return b


HERO = _hero()
HERO_NAMES = [n for n, _ in HERO]
HERO_IDX = {n: i for i, n in enumerate(HERO_NAMES)}
HERO_PARENT = np.array([-1 if p is None else HERO_IDX[p] for _, p in HERO])

# Crowd: same names, fewer bones. "Fingers" stands for the four fingers together.
CROWD = [("Hips", None), ("Spine", "Hips"), ("Chest", "Spine"), ("UpperChest", "Chest"), ("Neck", "UpperChest"),
         ("Head", "Neck"), ("Jaw", "Head")]
for _s in ("Left", "Right"):
    CROWD += [(_s + "Shoulder", "UpperChest"), (_s + "UpperArm", _s + "Shoulder"), (_s + "LowerArm", _s + "UpperArm"),
              (_s + "Hand", _s + "LowerArm"), (_s + "Fingers", _s + "Hand"), (_s + "Thumb", _s + "Hand")]
for _s in ("Left", "Right"):
    CROWD += [(_s + "UpperLeg", "Hips"), (_s + "LowerLeg", _s + "UpperLeg"), (_s + "Foot", _s + "LowerLeg"),
              (_s + "Toes", _s + "Foot")]
CROWD_NAMES = [n for n, _ in CROWD]
CROWD_IDX = {n: i for i, n in enumerate(CROWD_NAMES)}
CROWD_PARENT = np.array([-1 if p is None else CROWD_IDX[p] for _, p in CROWD])


def crowd_source(name):
    """Hero bone that a crowd bone takes its position and frame from."""
    for s in ("Left", "Right"):
        if name == s + "Fingers":
            return s + "MiddleProximal"
        if name == s + "Thumb":
            return s + "ThumbMetacarpal"
    return name


def hero_to_crowd(name):
    """Crowd bone that receives a hero bone's weights."""
    if name == "Root":
        return "Hips"
    if name.endswith("Eye"):
        return "Head"
    for s in ("Left", "Right"):
        if name.startswith(s):
            r = name[len(s):]
            if r.startswith("Thumb"):
                return s + "Thumb"
            for f in FINGERS:
                if r.startswith(f):
                    return s + "Fingers"
    return name


# ---------------------------------------------------------------- MakeHuman "default" rig -> hero bones
def mh_bone_to_hero(b):
    side = {"L": "Left", "R": "Right"}.get(b.rsplit(".", 1)[-1] if "." in b else "", "")
    n = b.rsplit(".", 1)[0] if side else b
    if n in ("root", "pelvis", "spine05"):
        return "Hips"
    if n == "spine04":
        return "Spine"
    if n == "spine03":
        return "Chest"
    if n in ("spine02", "breast"):
        return "UpperChest" if n == "spine02" else "UpperChest"
    if n == "spine01":
        return "UpperChest"
    if n in ("neck01", "neck02"):
        return "Neck"
    if n in ("clavicle", "shoulder01"):
        return side + "Shoulder"
    if n in ("upperarm01", "upperarm02"):
        return side + "UpperArm"
    if n in ("lowerarm01", "lowerarm02"):
        return side + "LowerArm"
    if n == "wrist" or n.startswith("metacarpal"):
        return side + "Hand"
    if n.startswith("finger"):
        k, j = int(n[6]), int(n[8])
        if k == 1:
            return side + ["ThumbMetacarpal", "ThumbProximal", "ThumbDistal"][j - 1]
        return side + FINGERS[k - 2] + ["Proximal", "Intermediate", "Distal"][j - 1]
    if n in ("upperleg01", "upperleg02"):
        return side + "UpperLeg"
    if n in ("lowerleg01", "lowerleg02"):
        return side + "LowerLeg"
    if n == "foot":
        return side + "Foot"
    if n.startswith("toe"):
        return side + "Toes"
    if n == "eye":
        return side + "Eye"
    if n == "jaw" or n.startswith("tongue"):
        return "Jaw"
    if n in ("special04", "oris04", "oris03", "oris05", "oris06", "oris07") or n.startswith("oris"):
        # upper lip follows the skull, lower lip and mouth corners the jaw
        return {"oris05": "Head", "oris06": "Head", "oris07": "Jaw", "oris01": "Jaw", "oris02": "Jaw",
                "oris04": "Head", "oris03": "Head"}.get(n, "Head")
    return "Head"


def joints_from_mh(bones):
    """bones: {mh name: (head, tail)} in build space. Returns {hero bone: head} plus tails for the leaves."""
    h = lambda n: np.asarray(bones[n][0], float)
    t = lambda n: np.asarray(bones[n][1], float)
    J, T = {}, {}
    J["Root"] = np.zeros(3)
    J["Hips"] = h("spine05")
    J["Spine"] = h("spine04")
    J["Chest"] = h("spine03") * 0.35 + t("spine03") * 0.65
    J["UpperChest"] = h("spine01") * 0.8 + h("spine02") * 0.2
    J["Neck"] = h("neck01")
    J["Head"] = h("head")
    T["Head"] = t("head")
    J["Jaw"] = h("jaw")
    T["Jaw"] = t("jaw")
    for s, m in (("Left", ".L"), ("Right", ".R")):
        J[s + "Eye"] = h("eye" + m)
        T[s + "Eye"] = t("eye" + m)
        J[s + "Shoulder"] = h("clavicle" + m)
        J[s + "UpperArm"] = h("upperarm01" + m)
        J[s + "LowerArm"] = h("lowerarm01" + m)
        J[s + "Hand"] = h("wrist" + m)
        for k, nm in ((1, "Metacarpal"), (2, "Proximal"), (3, "Distal")):
            J[s + "Thumb" + nm] = h("finger1-%d%s" % (k, m))
        T[s + "ThumbDistal"] = t("finger1-3" + m)
        for i, f in enumerate(FINGERS):
            for k, nm in ((1, "Proximal"), (2, "Intermediate"), (3, "Distal")):
                J[s + f + nm] = h("finger%d-%d%s" % (i + 2, k, m))
            T[s + f + "Distal"] = t("finger%d-3%s" % (i + 2, m))
        J[s + "UpperLeg"] = h("upperleg01" + m)
        J[s + "LowerLeg"] = h("lowerleg01" + m)
        J[s + "Foot"] = h("foot" + m)
        J[s + "Toes"] = 0.5 * (h("toe2-1" + m) + h("toe3-1" + m))
        T[s + "Toes"] = 0.5 * (t("toe2-3" + m) + t("toe3-3" + m))
    return J, T


AIM = {"Hips": "Spine", "Spine": "Chest", "Chest": "UpperChest", "UpperChest": "Neck", "Neck": "Head"}
for _s in ("Left", "Right"):
    AIM.update({_s + "Shoulder": _s + "UpperArm", _s + "UpperArm": _s + "LowerArm", _s + "LowerArm": _s + "Hand",
                _s + "Hand": _s + "MiddleProximal", _s + "ThumbMetacarpal": _s + "ThumbProximal",
                _s + "ThumbProximal": _s + "ThumbDistal", _s + "UpperLeg": _s + "LowerLeg",
                _s + "LowerLeg": _s + "Foot", _s + "Foot": _s + "Toes"})
    for _f in FINGERS:
        AIM.update({_s + _f + "Proximal": _s + _f + "Intermediate", _s + _f + "Intermediate": _s + _f + "Distal"})


def bone_dir(name, J, T):
    if name in AIM:
        return norm(J[AIM[name]] - J[name])
    return norm(T[name] - J[name])


def _left_frames(J, T):
    """Rest orientation for centre and left bones, from joint positions of a symmetric human."""
    fwd, up, left = np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), np.array([-1.0, 0, 0])
    R = {"Root": np.stack([left, up, fwd], -1)}
    for b in ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head"):
        R[b] = R["Root"].copy()  # torso bones stand straight up: easy to pose, no hidden lean
    R["Jaw"] = frame(bone_dir("Jaw", J, T), left)
    R["LeftEye"] = frame(fwd, -left)
    s = "Left"
    R[s + "Shoulder"] = frame(bone_dir(s + "Shoulder", J, T), fwd)
    ua, la = bone_dir(s + "UpperArm", J, T), bone_dir(s + "LowerArm", J, T)
    hinge = norm(np.cross(la, ua))  # +Z turns the forearm towards the front
    if hinge[2] > 0:
        hinge = -hinge
    R[s + "UpperArm"] = frame(ua, np.cross(ua, hinge))
    R[s + "LowerArm"] = frame(la, np.cross(la, hinge))
    hd = bone_dir(s + "Hand", J, T)
    across = norm(J[s + "LittleProximal"] - J[s + "IndexProximal"])  # index -> little = back in T-pose = +X
    R[s + "Hand"] = frame(hd, across)
    for f in FINGERS:
        for k in ("Proximal", "Intermediate", "Distal"):
            R[s + f + k] = frame(bone_dir(s + f + k, J, T), R[s + "Hand"][:, 0])
    # thumb: X is its own curl axis
    a, b = bone_dir(s + "ThumbProximal", J, T), bone_dir(s + "ThumbDistal", J, T)
    curl = norm(np.cross(a, b) + 0.35 * norm(np.cross(a, R[s + "Hand"][:, 2])))
    for k in ("ThumbMetacarpal", "ThumbProximal", "ThumbDistal"):
        R[s + k] = frame(bone_dir(s + k, J, T), curl)
    R[s + "UpperLeg"] = frame(bone_dir(s + "UpperLeg", J, T), -left)
    R[s + "LowerLeg"] = frame(bone_dir(s + "LowerLeg", J, T), -left)
    ft = J[s + "Toes"] - J[s + "Foot"]
    flat = norm(np.array([ft[0], ft[1], 0.0]))
    R[s + "Foot"] = frame(norm(ft), np.cross(up, -flat))
    R[s + "Toes"] = frame(flat, np.cross(up, -flat))
    return R


def _mirror(R):
    M = np.diag([-1.0, 1.0, 1.0])
    return np.stack([-(M @ R[:, 0]), M @ R[:, 1], M @ R[:, 2]], -1)


def canonical_frames(J, T):
    R = _left_frames(J, T)
    for n in list(R):
        if n.startswith("Left"):
            R["Right" + n[4:]] = _mirror(R[n])
    return R
