"""Who they are: body, face and resting expression of the playable people and Dale (MakeHuman parameters)."""

CAUC, AFRO = dict(caucasian=1.0, african=0.0, asian=0.0), dict(caucasian=0.12, african=0.88, asian=0.0)

WHO = {
    # huge, divorced, drives a lorry
    "ron": dict(
        macro=dict(gender=1, age=0.76, muscle=0.58, weight=1.0, height=0.66, proportions=0.40),
        targets={"head/head-fat-incr": 0.35, "neck/neck-double-incr": 0.5, "head/head-square": 0.7, "nose/nose-volume-incr": 0.7, "nose/nose-scale-horiz-incr": 0.5, "eyes/*-eye-bag-incr": 0.55,
                 "eyes/*-eye-scale-decr": 0.35, "eyebrows/eyebrows-trans-down": 0.5, "eyebrows/eyebrows-trans-forward": 0.5, "cheek/*-cheek-volume-incr": 0.5, "ears/*-ear-scale-incr": 0.35,
                 "stomach/stomach-pregnant-incr": 0.95, "torso/measure-shoulder-dist-incr": 0.8, "torso/torso-scale-horiz-incr": 0.5, "torso/torso-scale-depth-incr": 0.55, "torso/measure-waist-circ-incr": 0.45, "hands/*-hand-scale-incr": 0.55,
                 "hands/*-hand-fingers-diameter-incr": 0.6, "arms/*-lowerarm-muscle-incr": 0.6, "arms/*-lowerarm-fat-incr": 0.3, "neck/neck-scale-horiz-incr": 0.6, "chin/chin-width-incr": 0.5},
        rest={"eyebrows-left-down": 0.35, "eyebrows-right-down": 0.25, "mouth-depression": 0.25, "eye-left-slit": 0.15}, asym=(11, 0.32), teeth="teeth_shape03",
        skin=("middleage_caucasian_male", "old_caucasian_male", 0.35)),
    # fourteen hours into a twelve-hour shift
    "denise": dict(
        macro=dict(gender=0, age=0.63, muscle=0.42, weight=0.64, height=0.50, proportions=0.45, cup=0.55, firmness=0.35),
        targets={"head/head-oval": 0.5, "head/head-fat-incr": 0.2, "eyes/*-eye-bag-incr": 0.75, "eyes/*-eye-corner2-down": 0.55, "eyes/*-eye-eyefold-down": 0.45, "mouth/mouth-angles-down": 0.18,
                 "cheek/*-cheek-trans-down": 0.2, "nose/nose-point-up": 0.25, "nose/nose-width2-incr": 0.25, "chin/chin-jaw-drop-incr": 0.25, "neck/neck-double-incr": 0.25, "hip/hip-scale-horiz-incr": 0.3,
                 "eyebrows/eyebrows-angle-down": 0.25, "mouth/mouth-upperlip-volume-decr": 0.3},
        rest={"eye-left-slit": 0.45, "eye-right-slit": 0.50, "eyebrows-left-inner-up": 0.25, "eyebrows-right-inner-up": 0.2, "mouth-depression": 0.08}, asym=(6, 0.20), teeth="teeth_shape02",
        skin=("middleage_caucasian_female", "old_caucasian_female", 0.35)),
    # has forgiven worse than this
    "father_mike": dict(
        macro=dict(gender=1, age=0.90, muscle=0.42, weight=0.62, height=0.55, proportions=0.42),
        targets={"head/head-oval": 0.35, "head/head-fat-incr": 0.25, "nose/nose-volume-incr": 0.55, "nose/nose-scale-horiz-incr": 0.3, "nose/nose-point-up": 0.2, "eyebrows/eyebrows-trans-forward": 0.35,
                 "cheek/*-cheek-volume-incr": 0.25, "cheek/*-cheek-trans-down": 0.35, "eyes/*-eye-bag-incr": 0.5, "eyes/*-eye-corner2-down": 0.45, "ears/*-ear-scale-incr": 0.7, "ears/*-ear-lobe-incr": 0.5,
                 "ears/*-ear-wing-incr": 0.3, "neck/neck-double-incr": 0.35, "chin/chin-cleft-incr": 0.3, "mouth/mouth-scale-horiz-incr": 0.3, "mouth/mouth-upperlip-volume-decr": 0.4,
                 "forehead/forehead-scale-vert-incr": 0.35, "eyes/*-eye-eyefold-angle-down": 0.4, "stomach/stomach-pregnant-incr": 0.2},
        rest={"eyebrows-left-inner-up": 0.35, "eyebrows-right-inner-up": 0.35, "mouth-corner-puller": 0.15, "eye-right-slit": 0.2}, asym=(23, 0.25), teeth="teeth_shape04",
        skin=("old_caucasian_male", "middleage_caucasian_male", 0.25)),
    # was going to be very rich
    "kev": dict(
        macro=dict(gender=1, age=0.53, muscle=0.24, weight=0.22, height=0.52, proportions=0.35),
        targets={"head/head-invertedtriangular": 0.6, "head/head-fat-decr": 0.35, "eyes/*-eye-bag-incr": 0.65, "eyes/*-eye-scale-incr": 0.35, "nose/nose-scale-vert-incr": 0.4, "nose/nose-point-width-decr": 0.3,
                 "nose/nose-hump-incr": 0.35, "ears/*-ear-wing-incr": 0.75, "ears/*-ear-scale-incr": 0.35, "chin/chin-prominent-decr": 0.5, "chin/chin-height-decr": 0.2, "mouth/mouth-upperlip-volume-decr": 0.35, "mouth/mouth-lowerlip-volume-decr": 0.3,
                 "neck/neck-scale-horiz-decr": 0.5, "neck/neck-scale-vert-incr": 0.35, "neck/neck-trans-forward": 0.4, "cheek/*-cheek-inner-decr": 0.7, "torso/torso-vshape-decr": 0.4},
        rest={"eyebrows-left-inner-up": 0.55, "eyebrows-right-inner-up": 0.45, "eye-left-slit": 0.2, "mouth-part-later": 0.25}, asym=(31, 0.35), teeth="teeth_shape05",
        skin=("young_caucasian_male", "middleage_caucasian_male", 0.30)),
    # 31 fights, 27 wins, chartered
    "svetlana": dict(
        macro=dict(gender=0.06, age=0.60, muscle=0.80, weight=0.52, height=0.715, proportions=0.55, cup=0.35, firmness=0.6),
        targets={"head/head-square": 0.35, "cheek/*-cheek-bones-incr": 0.75, "cheek/*-cheek-inner-decr": 0.4, "nose/nose-hump-incr": 0.35, "nose/nose-width1-incr": 0.55, "nose/nose-width2-incr": 0.35,
                 "nose/nose-compression-compress": 0.35, "eyes/*-eye-scale-decr": 0.15, "eyes/*-eye-corner2-up": 0.35, "chin/chin-width-incr": 0.35, "chin/chin-prominent-incr": 0.25, "chin/chin-bones-incr": 0.4,
                 "torso/measure-shoulder-dist-incr": 0.5, "torso/torso-muscle-dorsi-incr": 0.4, "neck/neck-scale-horiz-incr": 0.35, "hands/*-hand-scale-incr": 0.35, "eyebrows/eyebrows-trans-down": 0.3,
                 "asym/asym-nose-1-l": 0.75, "asym/asym-nose-3-r": 0.5, "mouth/mouth-lowerlip-volume-incr": 0.2},
        rest={"eyebrows-left-down": 0.25, "eyebrows-right-down": 0.25, "eye-left-slit": 0.25, "eye-right-slit": 0.25, "mouth-compression": 0.15}, asym=(41, 0.18), teeth="teeth_shape01",
        skin=("middleage_caucasian_female", "old_caucasian_female", 0.25)),
    # knows a man
    "terry": dict(
        macro=dict(gender=1, age=0.80, muscle=0.36, weight=0.26, height=0.46, proportions=0.35),
        targets={"head/head-triangular": 0.25, "head/head-fat-decr": 0.65, "cheek/*-cheek-inner-decr": 0.8, "cheek/*-cheek-bones-incr": 0.6, "nose/nose-point-down": 0.4, "nose/nose-hump-incr": 0.5,
                 "nose/nose-scale-depth-incr": 0.25, "nose/nose-width2-decr": 0.4, "eyes/*-eye-bag-incr": 0.8, "eyes/*-eye-scale-decr": 0.3, "eyes/*-eye-trans-in": 0.35, "chin/chin-triangle": 0.4,
                 "chin/chin-prominent-incr": 0.3, "neck/neck-scale-horiz-decr": 0.4, "neck/neck-double-incr": 0.2, "ears/*-ear-scale-incr": 0.45, "mouth/mouth-scale-horiz-incr": 0.35, "forehead/forehead-temple-decr": 0.35},
        rest={"mouth-corner-puller": 0.22, "eye-left-slit": 0.4, "eye-right-slit": 0.25, "eyebrows-right-extern-up": 0.45, "eyebrows-left-down": 0.2}, asym=(47, 0.35), teeth="teeth_shape05",
        skin=("old_caucasian_male", "middleage_caucasian_male", 0.40)),
    # 1998 world champion, 1:10 electric
    "marcus": dict(
        macro=dict(gender=1, age=0.63, muscle=0.66, weight=0.60, height=0.54, proportions=0.55, race=AFRO),
        targets={"head/head-oval": 0.3, "head/head-square": 0.3, "eyes/*-eye-bag-incr": 0.35, "cheek/*-cheek-bones-incr": 0.35, "forehead/forehead-scale-vert-incr": 0.2, "chin/chin-width-incr": 0.35,
                 "chin/chin-prominent-incr": 0.2, "nose/nose-width3-incr": 0.2, "ears/*-ear-scale-decr": 0.2, "stomach/stomach-pregnant-incr": 0.15, "neck/neck-scale-horiz-incr": 0.35,
                 "torso/measure-shoulder-dist-incr": 0.35},
        rest={"eyebrows-left-down": 0.15, "mouth-compression": 0.15, "eye-right-slit": 0.15, "eye-left-slit": 0.15}, asym=(53, 0.25), teeth="teeth_shape01",
        skin=("skins02:mindfront_skin_male_african_middleage", "middleage_african_male", 0.35)),
    # brought biscuits
    "pat": dict(
        macro=dict(gender=0, age=0.97, muscle=0.36, weight=0.62, height=0.42, proportions=0.35, cup=0.6, firmness=0.1),
        targets={"head/head-round": 0.5, "head/head-fat-incr": 0.25, "neck/neck-double-incr": 0.55, "cheek/*-cheek-volume-incr": 0.35, "cheek/*-cheek-trans-down": 0.3, "eyes/*-eye-bag-incr": 0.4,
                 "eyes/*-eye-eyefold-down": 0.4, "eyes/*-eye-eyefold-angle-down": 0.35, "nose/nose-volume-incr": 0.35, "nose/nose-point-up": 0.15, "mouth/mouth-scale-horiz-decr": 0.15, "mouth/mouth-upperlip-volume-decr": 0.5,
                 "mouth/mouth-lowerlip-volume-decr": 0.3, "ears/*-ear-lobe-incr": 0.6, "ears/*-ear-scale-incr": 0.4, "torso/torso-trans-forward": 0.25, "neck/neck-trans-forward": 0.45, "chin/chin-jaw-drop-incr": 0.3},
        rest={"mouth-corner-puller": 0.25, "eye-left-slit": 0.25, "eye-right-slit": 0.25, "eyebrows-left-inner-up": 0.2, "eyebrows-right-inner-up": 0.2}, asym=(61, 0.22), teeth="teeth_shape02",
        skin=("old_caucasian_female", None, 0.0)),
    # it is his shop
    "dale": dict(
        macro=dict(gender=1, age=0.86, muscle=0.32, weight=0.74, height=0.43, proportions=0.30),
        targets={"head/head-round": 0.65, "head/head-fat-incr": 0.45, "neck/neck-double-incr": 0.75, "stomach/stomach-pregnant-incr": 0.5, "nose/nose-volume-incr": 0.45, "nose/nose-scale-depth-incr": 0.2,
                 "nose/nose-width3-incr": 0.3, "eyes/*-eye-bag-incr": 0.65, "eyes/*-eye-scale-decr": 0.2, "eyes/*-eye-eyefold-down": 0.35, "ears/*-ear-scale-incr": 0.5, "ears/*-ear-lobe-incr": 0.4,
                 "forehead/forehead-scale-vert-incr": 0.1, "head/head-scale-vert-decr": 0.35, "head/head-scale-horiz-incr": 0.30, "mouth/mouth-angles-down": 0.2, "mouth/mouth-lowerlip-volume-incr": 0.2, "chin/chin-prominent-decr": 0.3, "torso/torso-vshape-decr": 0.5,
                 "neck/neck-trans-forward": 0.3},
        rest={"eyebrows-left-inner-up": 0.2, "eyebrows-left-down": 0.3, "eyebrows-right-down": 0.35, "mouth-depression": 0.12, "eye-left-slit": 0.2, "eye-right-slit": 0.2}, asym=(67, 0.28), teeth="teeth_shape04",
        skin=("old_caucasian_male", None, 0.0)),
}


def skin_files(cid):
    """(photo, second photo or None, mix)."""
    from crowd_paint import skin_png
    a, b, m = WHO[cid]["skin"]
    f = lambda n: None if n is None else skin_png(n.split(":")[-1])
    return f(a), f(b), m
