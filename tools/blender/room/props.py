"""Puts the small things (game/assets/room/props, made by somebody else) where people left them. What has not arrived yet is left out.

  blender -b --factory-startup -P props.py        writes .cache/room_env/props.glb and props_placed.json for room.json"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "structures")]
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402

import common as K  # noqa: E402
import kit  # noqa: E402
import plan as L  # noqa: E402

DIR = os.path.join(kit.ROOT, "game", "assets", "room", "props")
RIM, BAR, SIDE, CRATE, COUNTER, BENCH = 0.92, 1.081, 0.861, 0.417, 1.051, 0.931

# id, x, y, z, yaw, then what turns it over: pitch about its own x, roll about its own z (degrees)
PLACE = [
    # rim of the table, front right: what the menu looks across
    ("mug_kaput", 2.62, RIM, 3.585, 140), ("ashtray_cigarette", 2.86, RIM, 3.58, 200), ("cigarette_packet_open", 3.02, RIM, 3.575, 100), ("lighter", 2.99, RIM, 3.62, 30),
    ("beer_bottle", -2.72, RIM, 3.58, 20), ("tin_overtime", -2.60, RIM, 3.60, 70), ("beer_mat_tab", 0.98, RIM, 3.58, 12), ("tin_pils", 0.98, RIM + 0.003, 3.58, 60),
    ("mug_tape", 3.58, RIM, 2.55, 40), ("beer_bottle_b", -3.58, RIM, 2.75, 10), ("ashtray_full", -3.585, RIM, 0.12, 0), ("cigarette_packet", -3.58, RIM, 0.30, 60),
    ("tin_deputy", 3.58, RIM, 0.10, 100), ("bottle_caps", 3.58, RIM, 0.30, 0), ("mug_bowls", -1.15, RIM, -3.58, 210), ("tin_deputy_flat", 1.10, RIM, -3.59, 0), ("plastic_cup", 1.24, RIM, -3.57, 0),
    # the bar
    ("beer_bottle", -4.60, BAR, 5.36, 30), ("beer_bottle_b", -4.71, BAR, 5.47, 190), ("plastic_cup", -4.57, BAR, 5.74, 0), ("ashtray_full", -4.67, BAR, 6.10, 0), ("cigarette_ends", -4.58, BAR, 6.19, 40),
    ("cigarette_packet_open", -4.60, BAR, 6.32, 65), ("lighter", -4.72, BAR, 6.36, 120), ("beer_mat", -4.60, BAR, 6.96, 20), ("beer_bottle", -4.60, BAR + 0.003, 6.96, 250), ("whisky_bottle", -4.73, BAR, 7.08, 100),
    ("plastic_cup", -4.59, BAR, 7.17, 0), ("crisps_open", -4.64, BAR, 7.42, 74), ("tin_deputy", -4.71, BAR, 7.66, 200), ("tin_deputy_flat", -4.57, BAR, 7.71, 40), ("beer_mat_tab", -4.63, BAR, 7.88, 60),
    ("beer_bottle_b", -4.72, BAR, 8.00, 140), ("beer_bottle", -4.61, BAR, 8.10, 60), ("bottle_caps", -4.56, BAR, 7.98, 10), ("plastic_cup_crushed", -4.70, BAR, 5.92, 40),
    # sideboard under the mirror
    ("whisky_bottle", -6.23, SIDE, 5.50, 100), ("whisky_bottle", -6.13, SIDE, 5.59, 70), ("beer_bottle", -6.26, SIDE, 5.70, 90), ("beer_bottle_b", -6.20, SIDE, 5.78, 80), ("vending_cup_stack", -6.08, SIDE, 5.74, 0),
    ("vending_cup", -6.05, SIDE, 5.86, 30), ("mug_bowls", -6.12, SIDE, 6.00, 250), ("ashtray_cigarette", -6.10, SIDE, 6.18, 120), ("tin_pils", -6.25, SIDE, 6.10, 90), ("tin_pils", -6.24, SIDE, 6.19, 60), ("crisps_onion", -6.16, SIDE, 6.38, 80),
    # crates by the darts
    ("beer_crate_empty", -6.12, 0.0, 8.62, 86), ("beer_crate", -6.11, 0.262, 8.63, 93), ("beer_crate", -6.13, 0.0, 9.10, 82), ("beer_bottle", -5.90, 0.0, 8.36, 0), ("beer_bottle_b", -5.86, 0.0, 8.30, 0), ("tin_pils_crushed", -5.72, 0.0, 9.35, 60),
    # crate table and sofa
    ("pizza_box_open", 4.90, CRATE, 7.05, 82), ("tin_pils", 4.74, CRATE, 7.30, 0), ("tin_pils_crushed", 4.79, CRATE, 7.42, 130), ("ashtray_full", 4.95, CRATE, 7.44, 0), ("cigarette_packet", 5.03, CRATE, 7.33, 60),
    ("beer_bottle", 4.80, CRATE, 7.60, 0), ("plastic_cup", 5.02, CRATE, 7.60, 0), ("crisps_open", 5.72, 0.462, 6.62, 200), ("tin_deputy", 5.36, 0.0, 8.44, 0), ("tin_pils_crushed", 5.12, 0.0, 6.60, 0), ("plastic_cup_crushed", 5.22, 0.0, 8.02, 70),
    ("pizza_box", 5.90, 0.0, 9.02, 12),
    # fruit machine, front corner
    ("plastic_cup", 6.02, 1.842, 5.08, 0), ("tin_deputy", 6.10, 1.842, 5.22, 0), ("ashtray_full", 5.96, 1.842, 5.42, 0), ("vending_cup", 2.55, 0.0, 10.36, 0),
    # Dale's counter
    ("mug_kaput", -5.30, COUNTER, -4.33, 250), ("ashtray_cigarette", -5.13, COUNTER, -3.93, 40), ("cigarette_packet", -5.06, COUNTER, -4.05, 30), ("tin_overtime", -5.02, COUNTER, -4.72, 0), ("beer_mat", -5.0, COUNTER, -3.92, 0),
    # bench
    ("mug_kaput", 5.76, BENCH, -2.56, 200), ("tin_overtime", 5.86, BENCH, -4.22, 0), ("tin_overtime", 5.93, BENCH, -4.16, 0), ("ashtray_full", 5.79, BENCH, -3.28, 0),
    # here and there
    ("mug_bowls", 2.78, 0.761, -5.912, 160), ("vending_cup", 3.93, 0.761, -5.912, 0), ("mug_tape", -6.312, 0.761, 0.30, 90), ("vending_cup", -6.312, 0.761, 1.02, 0), ("tin_pils", 6.08, 0.0, 4.72, 0),
]


def lid(info, pid, x, y, z, yaw, lean=8.0):
    """A kit on its long edge, lid to the front; (x, z) is where the lower edge of the lid stands."""
    if pid not in info:
        return (pid, x, y, z, yaw)
    _, h, d = info[pid]["size"]
    a, b = math.sin(math.radians(lean)), math.cos(math.radians(lean))
    back = a * d / 2 + b * h
    return (pid, x + math.sin(math.radians(yaw)) * back, y + b * d / 2, z + math.cos(math.radians(yaw)) * back, yaw, lean - 90.0)


def pile(info, ids, x, y, z, yaw, seed=1):
    """Kits lying on each other, biggest below, none of them quite straight."""
    rng = random.Random(seed)
    for pid in ids:
        if pid in info:
            yield (pid, x + rng.uniform(-0.012, 0.012), y, z + rng.uniform(-0.012, 0.012), yaw + rng.uniform(-7, 7))
            y += info[pid]["size"][1] + 0.0005


def kits(info):
    x0, x1, _, _, z0, z1 = L.SOLID["kit_shelves"]
    for (k, q), pid in L.SHOW_BACK.items():
        yield lid(info, pid, x1 - q, L.BOARDS_BACK[k] - 0.006, L.ZB + 0.418, 180)
    x0, x1, _, _, z0, z1 = L.SOLID["right_shelves"]
    for (k, q), pid in L.SHOW_RIGHT.items():
        yield lid(info, pid, x0 + 0.035, L.BOARDS_RIGHT[k] + 0.001, (z0 + z1) / 2 - q, 90)
    yield from pile(info, ("kit_big_earl", "kit_haul_truck", "kit_petrol_station", "kit_tank_wagon", "kit_saucer", "kit_fat_tony"), 6.11, 0.0, 3.42, 92, 3)
    yield from pile(info, ("kit_petrol_station", "kit_last_ride", "kit_widowmaker"), 2.655, 0.765, 10.36, 4, 5)
    yield from pile(info, ("kit_tank_wagon", "kit_low_life"), 5.84, 1.033, 9.96, -8, 6)
    yield ("kit_fat_tony", 5.74, 0.47, 7.94, 104)
    # the bench: a kit on the go
    yield lid(info, "kit_repo", 6.20, BENCH + 0.001, -1.70, 90, 14)
    for q in (("cutting_mat", 5.93, 0.0, -2.00, 94), ("kit_open", 5.98, 0.0025, -1.92, 78), ("scalpel", 5.80, 0.0025, -2.10, 40), ("glue_tube", 5.79, 0.0025, -1.90, 205), ("glue_bottle", 5.90, 0.0025, -2.17, 20),
              ("sprue_orange", 6.03, 0.0025, -2.14, 100), ("brush_jar", 6.17, 0.0, -2.33, 60), ("paint_pots", 5.86, 0.0, -2.36, 30), ("paint_pot_open", 5.77, 0.0, -2.25, 120), ("brush", 5.72, 0.0, -2.12, 80), ("paint_pot_2", 5.74, 0.0, -1.74, 0),
              ("paint_pot_3", 5.78, 0.0, -1.70, 0), ("decal_sheet", 5.76, 0.0, -1.58, 70), ("spray_can", 6.24, 0.0, -1.44, 0), ("spray_can", 6.17, 0.0, -1.38, 90), ("soldering_iron", 6.10, 0.0, -3.47, 95), ("instruction_sheet", 5.84, 0.0, -1.46, 98)):
        yield (q[0], q[1], BENCH + q[2], q[3], q[4])
    # somebody was painting at the table; the amplifier is warm enough for a mug
    for q in (("paint_pot_open", 2.02, RIM, 3.585, 160), ("brush", 1.90, RIM, 3.60, 15), ("paint_pot_1", 2.12, RIM, 3.60, 0), ("mug_tape", -5.33, COUNTER + 0.231, -3.62, 200), ("paint_pots", -5.02, COUNTER, -4.44, 150), ("glue_bottle", -5.03, COUNTER, -4.24, 30)):
        yield q
    yield ("kit_telegraph_pole", 5.60, 0.0, 8.98, 64)
    # finished cars behind glass, the names toward the room
    for i, k in enumerate(("low_life", "fat_tony", "repo", "widowmaker", "mr_drippy", "last_ride")):
        yield ("car_case_" + k, -6.045, 0.985, -1.35 + (-0.56, -0.34, -0.12, 0.12, 0.34, 0.56)[i], -90 + (3, -2, 4, -3, 2, -4)[i])
    # the bench under its two lamps
    for q in (("model_half", 5.90, -3.02, 62), ("model_primer", 6.03, -2.84, 112), ("wheel_lid", 5.82, -2.80, 80), ("charger_pack", 6.17, -2.62, 84), ("magnifier_lamp", 6.20, -2.10, 66), ("charger_aa", 6.12, -3.86, 96), ("transmitter_cradle", 6.16, -4.18, 78),
              ("cell_d", 5.98, -2.60, 0), ("cell_aa", 5.93, -3.80, 30), ("cell_aa", 5.95, -3.77, 80)):
        yield (q[0], q[1], BENCH, q[2], q[3])
    # out of the box and onto the rim, to see whether they still have something in them
    yield ("cells_pile", -0.24, RIM, 3.585, 168)
    yield ("cell_d_old", 0.10, RIM, 3.60, 30)
    yield ("cell_aa_old", 0.17, RIM, 3.57, 0)
    # Dale's end of the hall
    yield ("pa_amplifier", -5.255, COUNTER, -3.44, 90)
    yield ("cell_aa_old", -5.01, COUNTER, -4.04, 0)


def main():
    kit.reset()
    info = {p["id"]: p for p in json.load(open(os.path.join(DIR, "props.json"), encoding="utf-8"))["props"]}
    lib, missing, made, placed = {}, set(), [], []
    for q in PLACE + list(kits(info)):
        pid, x, y, z, yaw = q[:5]
        pitch, roll = (tuple(q[5:]) + (0.0, 0.0))[:2]
        f = os.path.join(DIR, pid + ".glb")
        if pid not in lib:
            if not os.path.exists(f):
                missing.add(pid)
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=f)
            new = [o for o in bpy.data.objects if o not in before]
            lib[pid] = [(o.data, o.matrix_world.copy()) for o in new if o.type == "MESH"]
            for o in new:
                bpy.data.objects.remove(o, do_unlink=True)
        elif pid in missing:
            continue
        m = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")
        for me, mw in lib[pid]:
            c = me.copy()
            o = bpy.data.objects.new(pid, c)
            o.matrix_world = m @ mw
            bpy.context.scene.collection.objects.link(o)
            made.append(o)
        placed.append({"id": pid, "at": [round(x, 3), round(y, 3), round(z, 3)], "yaw": round(yaw, 1), "pitch": round(pitch, 1)})
    for o in made:
        o.data.transform(o.matrix_world)
        o.matrix_world.identity()
        for a in list(o.data.color_attributes):
            o.data.color_attributes.remove(a)
        at = o.data.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="CORNER")
        at.data.foreach_set("color", np.tile(np.array([0.86, 0.0, 0.5, 1.0], np.float32), len(o.data.loops)))
        o.data.uv_layers[0].name = "UVMap"
    for o in bpy.context.scene.objects:
        o.select_set(o in made)
    bpy.context.view_layer.objects.active = made[0]
    bpy.ops.object.join()
    ob = made[0]
    ob.name = ob.data.name = "props"
    kit.OUT = K.WORK
    kit.export("props", [ob])
    json.dump(placed, open(os.path.join(K.WORK, "props_placed.json"), "w"))
    print("PROPS", len(placed), "placed,", len(set(info) - {p["id"] for p in placed}), "kinds not used:", sorted(set(info) - {p["id"] for p in placed}), "missing:", sorted(missing), kit.tris(ob), "tris")


if __name__ == "__main__":
    main()
