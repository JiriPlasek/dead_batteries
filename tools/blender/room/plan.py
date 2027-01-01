"""The Room: where everything stands. One place for the numbers that the models, the light and the game share.

All numbers here are in the game's axes: x right, y up, z toward the front of the room, metres, origin on the floor under the
middle of the table. P() and box() turn them into Blender's axes (x, -z, y)."""

X = 6.4                          # inside faces of the side walls
ZB, ZF = -6.0, 10.6              # back wall, front wall
EAVES, RIDGE = 3.7, 5.2          # the ridge runs along z at x = 0
TRUSS = (-3.3, 0.0, 3.3, 6.6, 9.9)
TABLE = 3.70                     # outer faces of the box under the table
RIM = 3.664                      # outer faces of the rim, which is the game's


def P(x, y, z):
    return (x, -z, y)


def G(p):
    """Blender point to the game's axes."""
    return [round(float(p[0]), 4), round(float(p[2]), 4) + 0.0, round(float(-p[1]), 4) + 0.0]


# Openings: (x or z from, to, y from, to)
OFFICE = (-6.25, -5.40, 0.0, 2.04)           # back wall
WINDOW = (2.05, 4.45, 1.12, 2.50)            # back wall
FAN = (3.25, 3.22, 0.30)                     # back wall: middle x, y, radius
SHUTTER = (-1.90, 1.70, 0.0, 3.0)            # front wall
WICKET = (0.62, 1.42, 0.06, 1.98)            # the small door in the shutter

# What nobody walks through. id: (x0, x1, y0, y1, z0, z1)
SOLID = {
    "table": (-TABLE, TABLE, 0.0, 0.92, -TABLE, TABLE),
    "counter": (-5.45, -4.90, 0.0, 1.05, -5.40, -2.80),
    "safe": (-5.45, -4.90, 0.0, 0.92, -6.0, -5.46),
    "kit_shelves": (-4.70, 1.30, 0.0, 2.95, -6.0, -5.50),
    "step_ladder": (-1.35, -0.80, 0.0, 1.45, -5.48, -4.92),
    "radiator_back": (2.35, 4.15, 0.0, 0.86, -6.0, -5.84),
    "drinks_fridge": (4.72, 5.38, 0.0, 1.88, -6.0, -5.32),
    "mop_corner": (5.50, 6.40, 0.0, 1.2, -6.0, -5.50),
    "workbench": (5.65, 6.40, 0.0, 0.93, -4.35, -1.15),
    "paint_rack": (5.45, 5.95, 0.0, 1.72, -0.75, -0.25),
    "right_shelves": (5.92, 6.40, 0.0, 2.45, 0.30, 3.10),
    "kit_pile": (5.95, 6.30, 0.0, 0.50, 3.18, 3.66),
    "coin_machine": (5.72, 6.38, 0.0, 1.84, 4.90, 5.60),
    "extinguishers": (6.14, 6.40, 0.0, 0.75, 4.08, 4.48),
    "standard_lamp": (5.84, 6.20, 0.0, 1.70, 8.54, 8.90),
    "sofa": (5.42, 6.36, 0.0, 0.84, 6.20, 8.35),
    "crate_table": (4.66, 5.10, 0.0, 0.42, 6.85, 7.70),
    "pallets": (4.62, 6.30, 0.0, 1.35, 9.15, 10.55),
    "cartons_front": (2.35, 3.60, 0.0, 1.0, 10.06, 10.60),
    "stacked_chairs": (-2.78, -2.18, 0.0, 1.5, 10.03, 10.60),
    "stacked_stools": (-3.42, -2.98, 0.0, 1.2, 10.08, 10.53),
    "bar": (-4.82, -4.47, 0.0, 1.08, 5.10, 8.30),
    "sideboard": (-6.40, -5.95, 0.0, 0.90, 4.85, 6.55),
    "cartons_rack": (-6.40, -5.90, 0.0, 2.45, 1.90, 4.30),
    "display_case": (-6.40, -5.95, 0.0, 2.0, -2.15, -0.55),
    "radiator_left": (-6.40, -6.24, 0.0, 0.86, -0.15, 1.45),
    "waste_bin": (-4.83, -4.55, 0.0, 0.37, -5.36, -5.08),
    "bin_bag": (1.91, 2.34, 0.0, 0.52, 10.10, 10.60),
}

HORNS = (((-6.12, 3.06, -2.55), (1, -0.35, 0.55)), ((6.10, 3.02, 9.45), (-1, -0.38, -0.55)))        # where, looking where

# Single files. id: (file, x, y, z, yaw in degrees about y)
NODES = {
    "lamp": ("lamp.glb", 0.0, 3.66, 0.0, 0.0),
    "shutter_door": ("shutter_door.glb", WICKET[0], 0.06, ZF + 0.01, 0.0),
    "stool_a": ("stool_a.glb", -5.22, 0.0, 5.75, 20.0),
    "stool_b": ("stool_b.glb", -5.30, 0.0, 7.45, -35.0),
    "chair": ("chair.glb", 4.98, 0.0, 6.02, 205.0),
}

# Kits with their lids to the front, in gaps on the shelves. (shelf board, middle along the shelf in its own frame) -> which of props/
SHOW_BACK = {(4, 0.75): "kit_big_earl", (5, 1.52): "kit_petrol_station", (5, 2.90): "kit_saucer", (4, 3.45): "kit_repo", (3, 2.62): "kit_haul_truck", (5, 4.62): "kit_fat_tony", (4, 5.32): "kit_widowmaker", (3, 4.86): "kit_last_ride"}
SHOW_RIGHT = {(3, -0.72): "kit_big_earl", (2, -1.10): "kit_haul_truck", (2, -0.32): "kit_saucer", (3, 0.45): "kit_petrol_station", (2, 0.92): "kit_fat_tony", (1, -0.66): "kit_last_ride", (4, -1.12): "kit_widowmaker", (4, 0.30): "kit_mr_drippy", (1, 0.50): "kit_repo"}
BOARDS_BACK = (0.10, 0.52, 0.98, 1.42, 1.86, 2.28, 2.68)
BOARDS_RIGHT = (0.10, 0.52, 0.94, 1.36, 1.76, 2.15)

# The open floor: where they hit each other, and where the others stand and watch
FIGHT = (-4.2, 4.2, 4.3, 10.0)
WATCH = [(-4.35, 9.2), (4.3, 4.7), (4.15, 8.9), (-2.2, 4.12), (2.4, 4.12), (-4.2, 4.7), (1.6, 9.9), (-1.2, 9.95)]

# Where people stand: x, z, looking at (x, z)
STAND = {
    "table": [(-2.3, -4.05), (0.0, -4.05), (2.3, -4.05), (-4.05, -1.3), (-4.05, 1.6), (4.05, -1.3), (4.05, 1.6), (-1.25, 4.05)],
    "dale": (-5.75, -4.1),
}

# Lamps. Energy is Godot's: a white wall one metre in front of a lamp of energy 1 shines with 1; falling with the square of the
# distance (omni_attenuation / spot_attenuation = 2). Blender's watts = energy * 4 * pi^2 (point, spot).
# id: kind, position, direction, colour (sRGB hex), energy, range, cone (half angle), group, extra
LAMPS = [
    dict(id="table", kind="spot", at=(0.0, 2.50, 0.0), dir=(0, -1, 0), colour="ffc98a", energy=16.0, range=9.0, cone=64.0, group=1, shadow=True, node="lamp", size=0.05),
    dict(id="table_spill", kind="omni", at=(0.0, 2.42, 0.0), dir=(0, -1, 0), colour="ffbf7c", energy=1.4, range=9.0, cone=180.0, group=1, shadow=False, node="lamp", size=0.4),
    dict(id="strip_1", kind="tube", at=(-1.9, 3.22, 6.1), dir=(0, -1, 0), along=(0, 0, 1), length=1.5, colour="dcf0dc", energy=9.0, range=9.0, cone=78.0, group=2, shadow=True, size=0.1),
    dict(id="strip_2", kind="tube", at=(1.9, 3.22, 6.1), dir=(0, -1, 0), along=(0, 0, 1), length=1.5, colour="dcf0dc", energy=6.0, range=9.0, cone=78.0, group=2, shadow=True, size=0.1),
    dict(id="strip_3", kind="tube", at=(-1.9, 3.22, 8.5), dir=(0, -1, 0), along=(0, 0, 1), length=1.5, colour="dcf0dc", energy=9.0, range=9.0, cone=78.0, group=2, shadow=True, size=0.1, flicker=True),
    dict(id="neon", kind="omni", at=(3.25, 1.85, -5.70), dir=(0, 0, 1), colour="ff4a3c", energy=0.8, range=4.5, cone=180.0, group=3, shadow=False, size=0.8),
    dict(id="street", kind="spot", at=(3.9, 3.8, -9.3), dir=(-0.10, -0.42, 0.90), colour="ffb066", energy=9.0, range=14.0, cone=34.0, group=3, shadow=True, size=0.15),
    dict(id="shelf_1", kind="spot", at=(-3.2, 3.02, -5.18), dir=(0, -0.86, 0.50), colour="ffcf92", energy=3.6, range=6.0, cone=72.0, group=3, shadow=False, size=0.5),
    dict(id="shelf_2", kind="spot", at=(-0.2, 3.02, -5.18), dir=(0, -0.86, 0.50), colour="ffcf92", energy=3.6, range=6.0, cone=72.0, group=3, shadow=False, size=0.5),
    dict(id="fridge", kind="spot", at=(5.05, 1.15, -5.28), dir=(0, -0.12, 1), colour="cfe4ff", energy=1.1, range=4.5, cone=70.0, group=3, shadow=False, size=0.4),
    dict(id="office", kind="spot", at=(-5.82, 1.55, -5.95), dir=(0.12, -0.15, 1), colour="ffd9a0", energy=0.7, range=4.5, cone=70.0, group=3, shadow=False, size=0.4),
    dict(id="case", kind="spot", at=(-6.02, 1.80, -1.35), dir=(0.55, -0.83, 0), colour="ffd39a", energy=2.2, range=4.0, cone=75.0, group=3, shadow=False, size=0.4),
    dict(id="wall_left", kind="spot", at=(-6.12, 2.52, 3.35), dir=(0.72, -0.62, -0.32), colour="ffc27c", energy=2.0, range=5.0, cone=70.0, group=3, shadow=False, size=0.12),
    dict(id="counter", kind="omni", at=(-5.20, 1.30, -4.52), dir=(0, -1, 0), colour="ffce8a", energy=0.45, range=3.0, cone=180.0, group=3, shadow=False, size=0.12),
    dict(id="bench", kind="spot", at=(5.80, 1.52, -3.35), dir=(0.12, -1, 0.05), colour="ffdca8", energy=1.3, range=3.2, cone=58.0, group=3, shadow=True, size=0.06),
    dict(id="ale", kind="omni", at=(6.14, 2.14, -0.52), dir=(-1, 0, 0), colour="ff9a3c", energy=0.8, range=4.5, cone=180.0, group=3, shadow=False, size=0.5),
    dict(id="sofa", kind="spot", at=(5.90, 2.92, 7.30), dir=(0.16, -1, 0), colour="ffc27c", energy=3.2, range=6.0, cone=74.0, group=3, shadow=False, size=0.12),
    dict(id="standard", kind="omni", at=(6.02, 1.54, 8.72), dir=(-1, 0, 0), colour="ffac5c", energy=1.5, range=6.0, cone=180.0, group=3, shadow=False, size=0.4),
    dict(id="mirror", kind="spot", at=(-6.20, 2.13, 5.70), dir=(0.22, -1, 0), colour="ffc27c", energy=1.2, range=4.5, cone=74.0, group=3, shadow=False, size=0.5),
    dict(id="cigs", kind="spot", at=(-6.10, 1.60, 7.10), dir=(1, -0.08, 0), colour="ff9a5a", energy=0.7, range=4.0, cone=78.0, group=3, shadow=False, size=0.6),
    dict(id="notices", kind="spot", at=(4.05, 2.42, 10.18), dir=(0, -0.86, 0.50), colour="ffc27c", energy=1.5, range=5.0, cone=70.0, group=3, shadow=False, size=0.12),
    dict(id="coin_machine", kind="spot", at=(5.68, 1.35, 5.25), dir=(-1, -0.1, 0), colour="ffb45a", energy=0.9, range=4.0, cone=75.0, group=3, shadow=False, size=0.4),
    dict(id="battery_box", kind="omni", at=(0.0, 0.60, 3.98), dir=(0, 0, 1), colour="a6ff3a", energy=0.13, range=2.4, cone=180.0, group=3, shadow=False, size=0.15),
    dict(id="darts", kind="spot", at=(-5.35, 2.52, 9.75), dir=(0, -0.68, 0.73), colour="ffe0b0", energy=1.6, range=3.0, cone=40.0, group=3, shadow=False, size=0.06),
]

for _q in LAMPS:                                   # their light on the room is baked, direct light too: in the game they are for people
    if _q["group"] == 3:
        _q["static"] = True

# What group 3 is made of when its light is baked: the bulbs and tubes where they really are. id: kind, at, dir, colour, energy, then cone
# (spot), length and along (tube), size. Glowing glass (neon, slime, lit panels) shines by itself: GLOW is the energy of all its
# surfaces together, or a factor on what the material says.
BAKED = [
    dict(kind="spot", at=(3.9, 3.8, -9.3), dir=(-0.10, -0.42, 0.90), colour="ffb066", energy=9.0, cone=34.0, size=0.12),
    dict(kind="spot", at=(3.95, 3.75, -9.3), dir=(-0.1, -1, 0.25), colour="ffb066", energy=5.0, cone=80.0, size=0.15),
    dict(kind="tube", at=(-3.2, 3.045, -5.19), dir=(0, -0.90, 0.30), along=(1, 0, 0), length=1.52, colour="ffcf92", energy=4.0, size=0.06),
    dict(kind="tube", at=(-0.2, 3.045, -5.19), dir=(0, -0.90, 0.30), along=(1, 0, 0), length=1.52, colour="ffcf92", energy=4.0, size=0.06),
    dict(kind="tube", at=(-6.015, 1.845, -1.35), dir=(-0.42, -0.9, 0), along=(0, 0, 1), length=1.40, colour="ffd39a", energy=1.5, size=0.03),
    dict(kind="spot", at=(-6.10, 2.575, 3.35), dir=(0.30, -0.95, -0.12), colour="ffc27c", energy=2.4, cone=72.0, size=0.05),
    dict(kind="spot", at=(5.86, 1.475, -3.09), dir=(-0.10, -0.95, -0.15), colour="ffdca8", energy=1.5, cone=66.0, size=0.04),
    dict(kind="spot", at=(6.095, 1.255, -2.147), dir=(0.30, -0.95, 0.13), colour="ffe2b4", energy=0.22, cone=76.0, size=0.07),         # ring of the magnifier
    dict(kind="omni", at=(-5.055, 1.165, -3.29), dir=(0, -1, 0), colour="ff9a3c", energy=0.035, size=0.05),                            # valves of the amplifier
    dict(kind="omni", at=(-5.00, 1.531, -5.015), dir=(0, -1, 0), colour="a6ff3a", energy=0.03, size=0.05),                              # window of the till
    dict(kind="tube", at=(-5.331, 1.335, -4.56), dir=(0, -1, 0), along=(0, 0, 1), length=0.18, colour="ffce8a", energy=0.7, size=0.03),
    dict(kind="omni", at=(-5.331, 1.64, -4.56), dir=(0, -1, 0), colour="b8e08a", energy=0.06, size=0.05),
    dict(kind="spot", at=(5.90, 2.79, 7.30), dir=(0.34, -0.94, 0), colour="ffc27c", energy=2.2, cone=70.0, size=0.05),
    dict(kind="spot", at=(5.90, 2.79, 6.28), dir=(0.34, -0.94, 0), colour="ffc27c", energy=2.2, cone=70.0, size=0.05),
    dict(kind="omni", at=(6.02, 1.52, 8.72), dir=(0, -1, 0), colour="ffac5c", energy=1.1, size=0.05),
    dict(kind="tube", at=(-6.23, 2.095, 5.70), dir=(-0.30, -0.95, 0), along=(0, 0, 1), length=0.58, colour="ffc27c", energy=1.3, size=0.03),
    dict(kind="tube", at=(-6.23, 2.98, 6.965), dir=(-0.34, -0.94, 0), along=(0, 0, 1), length=0.34, colour="ffc27c", energy=0.75, size=0.03),
    dict(kind="spot", at=(4.05, 2.375, 10.16), dir=(0, -0.90, 0.44), colour="ffc27c", energy=1.7, cone=68.0, size=0.05),
    dict(kind="tube", at=(5.88, 2.60, -5.935), dir=(0, -0.30, 0.95), along=(1, 0, 0), length=0.41, colour="8078ff", energy=1.4, size=0.03),      # the fly killer
    dict(kind="tube", at=(5.42, 2.275, 10.24), dir=(0, -0.90, 0.42), along=(1, 0, 0), length=0.50, colour="ffc27c", energy=0.55, size=0.03),      # over the pike
    dict(kind="spot", at=(-5.35, 2.468, 9.815), dir=(0, -0.72, 0.69), colour="ffe0b0", energy=1.8, cone=52.0, size=0.04),
]
GLOW = {"neon_red": 1.1, "room_neon_amber": 0.9, "room_glow_fridge": 1.0, "room_glow_uv": 0.02, "room_glow_green": 0.10, "room_glow_amber": 0.05, "room_glow_red": 0.007, "room_shade": 0.35, "room_frost": 0.25, "room_shade_green": 0.03}

# Good places for the camera: position, what it looks at, vertical field of view
CAMERAS = {
    "menu": ((3.4, 1.95, 6.4), (-0.6, 0.6, -0.6), 50),
    "lobby": ((-0.16, 1.75, 7.3), (1.10, 0.95, -1.2), 42),       # Right of the beer there are trophies one day.
    "over_table": ((2.9, 3.05, 4.3), (-0.2, 0.55, -0.4), 48),
    "dale": ((-3.35, 1.55, -2.75), (-5.75, 1.42, -4.15), 38),
    "battery_box": ((0.62, 1.12, 5.05), (0.0, 0.60, 3.70), 40),
    "fight_left": ((-3.7, 1.72, 4.9), (0.9, 0.95, 8.2), 58),
    "fight_right": ((3.9, 1.85, 9.3), (-1.2, 0.9, 6.3), 58),
    "fight_low": ((0.6, 0.42, 9.7), (-0.2, 1.25, 5.2), 60),
    "fight_table": ((0.0, 2.35, 3.9), (0.0, 0.75, 8.0), 62),
    "whole_room": ((-4.55, 2.75, 9.85), (0.9, 0.6, -0.6), 58),
}
