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
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import common as K  # noqa: E402
import kit  # noqa: E402
import plan as L  # noqa: E402

DIR = os.path.join(kit.ROOT, "game", "assets", "room", "props")
RIM, BAR, SIDE, CRATE, COUNTER, BENCH = 0.92, 1.081, 0.861, 0.417, 1.051, 0.931

# id, x, y, z, yaw, then what turns it over: pitch about its own x, roll about its own z (degrees)
PLACE = [
    # rim of the table, front right: what the menu looks across
    ("mug_kaput", 2.62, RIM, 3.585, 140), ("ashtray_cigarette", 2.86, RIM, 3.58, 200), ("cigarette_packet_open", 3.02, RIM, 3.575, 100), ("lighter", 3.14, RIM, 3.60, 30),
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
    ("beer_crate_empty", -6.12, 0.0, 8.62, 86), ("beer_crate", -6.11, 0.262, 8.63, 93), ("beer_crate", -6.13, 0.0, 9.10, 82), ("beer_bottle", -5.90, 0.0, 8.36, 0), ("beer_bottle_b", -5.86, 0.0, 8.30, 0), ("tin_pils_crushed", -5.72, 0.008, 9.35, 60),
    # crate table and sofa
    ("pizza_box_open", 4.90, CRATE, 7.05, 82), ("tin_pils", 4.74, CRATE, 7.30, 0), ("tin_pils_crushed", 4.79, CRATE, 7.42, 130), ("ashtray_full", 4.95, CRATE, 7.44, 0), ("cigarette_packet", 5.03, CRATE, 7.33, 60),
    ("beer_bottle", 4.80, CRATE, 7.60, 0), ("plastic_cup", 5.02, CRATE, 7.60, 0), ("crisps_open", 5.72, 0.462, 6.62, 200), ("tin_deputy", 5.36, 0.0, 8.44, 0), ("tin_pils_crushed", 5.12, 0.0, 6.60, 0), ("plastic_cup_crushed", 5.22, 0.0, 8.02, 70),
    ("pizza_box", 5.55, 0.0, 8.72, 12),
    # fruit machine, front corner
    ("plastic_cup", 6.02, 1.842, 5.08, 0), ("tin_deputy", 6.10, 1.842, 5.22, 0), ("ashtray_full", 5.96, 1.842, 5.42, 0), ("vending_cup", 2.55, 0.0, 10.36, 0),
    # Dale's counter
    ("letter_solicitor", -5.302, COUNTER, -4.346, 92), ("mug_kaput", -5.345, COUNTER + 0.004, -4.385, 250), ("ashtray_cigarette", -4.965, COUNTER, -4.140, 40), ("cigarette_packet", -5.105, COUNTER, -4.105, 62), ("beer_mat", -4.99, COUNTER, -4.745, 0), ("tin_overtime", -4.99, COUNTER + 0.003, -4.745, 0),
    # bench
    ("mug_kaput", 5.76, BENCH, -2.56, 200), ("tin_overtime", 5.86, BENCH, -4.22, 0), ("tin_overtime", 5.93, BENCH, -4.16, 0), ("ashtray_full", 5.79, BENCH, -3.28, 0),
    # here and there
    ("mug_bowls", 2.99, 0.761, -5.912, 160), ("vending_cup", 3.93, 0.761, -5.912, 0), ("mug_tape", -6.312, 0.761, 0.30, 90), ("vending_cup", -6.312, 0.761, 1.02, 0), ("tin_pils", 6.08, 0.0, 4.72, 0),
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
    yield ("kit_fat_tony", 5.70, 0.47, 8.005, 7)
    # the bench: a kit on the go
    yield lid(info, "kit_repo", 6.20, BENCH + 0.001, -1.70, 90, 14)
    for q in (("cutting_mat", 5.93, 0.0, -2.00, 94), ("kit_open", 5.98, 0.0025, -1.92, 78), ("scalpel", 5.80, 0.0025, -2.10, 40), ("glue_tube", 5.79, 0.0025, -1.90, 205), ("glue_bottle", 5.90, 0.0025, -2.17, 20),
              ("sprue_orange", 6.03, 0.0, -2.185, 100), ("brush_jar", 6.17, 0.0, -2.33, 60), ("paint_pots", 5.86, 0.0, -2.36, 30), ("paint_pot_open", 5.77, 0.0, -2.25, 120), ("brush", 5.72, 0.0, -2.12, 80), ("paint_pot_2", 5.74, 0.0, -1.74, 0),
              ("paint_pot_3", 5.78, 0.0, -1.70, 0), ("decal_sheet", 5.76, 0.0, -1.58, 70), ("spray_can", 6.24, 0.0, -1.35, 0), ("spray_can", 6.165, 0.0, -1.325, 90), ("soldering_iron", 6.10, 0.0, -3.47, 95), ("instruction_sheet", 5.84, 0.0, -1.46, 98)):
        yield (q[0], q[1], BENCH + q[2], q[3], q[4])
    # somebody was painting at the table; the amplifier is warm enough for a mug
    for q in (("paint_pot_open", 2.02, RIM, 3.585, 160), ("brush", 1.90, RIM, 3.60, 15), ("paint_pot_1", 2.12, RIM, 3.60, 0), ("mug_tape", -5.325, COUNTER + 0.231, -3.455, 215), ("paint_pots", -4.935, COUNTER, -3.30, 150), ("glue_bottle", -4.925, COUNTER, -3.385, 30)):
        yield q
    yield ("kit_telegraph_pole", 5.44, 0.0, 9.03, 86)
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
    yield ("till", -5.195, COUNTER, -4.98, 90)
    yield ("pa_microphone", -5.235, COUNTER, -4.16, 90)
    yield ("cell_aa_old", -4.905, COUNTER, -3.80, 0)
    yield ("ledger", -5.045, COUNTER, -4.440, 91)
    yield ("jar_divorce", -4.935, COUNTER, -3.660, -84)
    yield ("crt_monitor", -5.19, COUNTER + 0.083, -2.985, -14)
    yield ("radio", -6.315, 1.711, -4.56, -90)                       # on Dale's shelf, and the fan above
    yield ("desk_fan", -6.277, 2.111, -3.67, -72)
    yield ("photo_wedding", -6.315, 1.711, -4.205, -84)
    yield ("bin_full", -4.69, 0.0, -5.22, -135)                      # his in tray, and what missed it
    for q in (("paper_wad_1", -4.50, -5.03, 30), ("paper_wad_2", -4.67, -4.95, 140), ("paper_wad_3", -4.40, -5.23, 250)):
        yield (q[0], q[1], 0.0, q[2], q[3])
    # what the club never won, behind glass
    for q in (("cup_2008", -6.19, -1.97, -96), ("cup_2009", -6.13, -1.50, -86), ("cup_2020", -6.12, -1.22, -94)):
        yield (q[0], q[1], 1.3855, q[2], q[3])
    yield ("first_aid_box", -4.645, BAR, 6.61, -92)
    yield ("leads_tangle", 1.19, 0.0, 3.80, 181)
    yield ("bin_bag", 2.125, 0.0, 10.35, 80)
    yield ("dart", -4.85, 0.0, 10.20, 37)
    # what came through the flap in the door, and what did not get any further than the safe
    yield ("envelope_brown", 1.16, 0.0, 10.38, 24)
    yield ("envelope_white", 0.93, 0.0, 10.30, -13)
    yield ("post_pile", -5.170, 0.772, -5.74, -78)


# Paper, boards and labels: id, a point in front of the place, the way to it, a turn about it (degrees, clockwise as one looks at it).
# They go flat onto whatever is there. What was made to lie on a table hangs by its upper edge; on something level the third
# direction says where the top of the letters points.
LEFT, RIGHT, BACK, FRONT, DOWN = (-1, 0, 0), (1, 0, 0), (0, 0, -1), (0, 0, 1), (0, -1, 0)
STICK = [
    ("board_honours", (-5.6, 2.47, 6.965), LEFT, 0.0), ("poster_race", (-5.9, 1.80, 10.02), LEFT, 1.2), ("sheet_rules", (-5.8, 1.68, 4.47), LEFT, -1.5),
    ("sign_lean", (-5.8, 1.465, -2.50), LEFT, 1.6), ("cutting_gazette", (-6.0, 1.70, -5.64), LEFT, 3.0), ("sign_bingo", (-6.0, 2.74, -4.15), LEFT, -1.0),
    ("invoice_batteries", (-6.0, 1.965, -2.835), LEFT, 2.5), ("bill_final", (-6.0, 1.955, -2.585), LEFT, -2.0),
    ("poster_kaput", (5.9, 1.93, 9.42), RIGHT, -1.0), ("sign_battery", (5.9, 1.74, 4.43), RIGHT, 0.5), ("poster_desert", (5.9, 1.80, -4.93), RIGHT, 1.8),
    ("notice_cat", (4.40, 1.42, -5.66), RIGHT, -2.5),
    ("label_live", (2.46, 1.42, 10.2), FRONT, -2.0), ("label_fuse", (3.00, 1.402, 10.2), FRONT, 1.5),
    ("label_shelf", (-5.29, 1.45, -3.60), DOWN, 0.0, (-0.72, 0, -0.69)), ("label_hot", (5.4, 0.903, -3.47), RIGHT, 1.0),
    ("label_spare", (5.4, 0.836, -1.90), RIGHT, -1.5), ("label_pat", (5.4, 0.836, -2.30), RIGHT, 2.0), ("label_wet", (-6.0, 0.62, -2.46), LEFT, 2.0),
    ("label_load", (5.6, 0.222, 3.44), RIGHT, 1.0),
    ("fish_case", (5.42, 1.98, 10.0), FRONT, 0.8), ("dart_wall", (-4.665, 2.10, 10.0), FRONT, 0.0), ("dart_wall", (-5.8, 1.545, 9.50), LEFT, 35.0),
]


def prices():
    """Stickers on the kits that show their lids, never two alike next to each other."""
    rng = random.Random(12)
    x0, x1, _, _, z0, z1 = L.SOLID["kit_shelves"]
    out = [((x1 - q, L.BOARDS_BACK[k], -5.2), BACK) for k, q in sorted(L.SHOW_BACK)]
    x0, x1, _, _, z0, z1 = L.SOLID["right_shelves"]
    out += [((5.5, L.BOARDS_RIGHT[k], (z0 + z1) / 2 - q), RIGHT) for k, q in sorted(L.SHOW_RIGHT)]
    for i, ((x, y, z), d) in enumerate(out):
        if i % 6 == 5:
            continue
        s = rng.choice((-1, 1)) * rng.uniform(0.095, 0.112)
        yield ("price_" + "acbac"[i % 5], (x + (s if d is BACK else 0), y + rng.uniform(0.032, 0.045), z + (s if d is RIGHT else 0)), d, rng.uniform(-9, 9))


def tree(obs):
    """All triangles of some objects, to throw rays at."""
    V, F, n = [], [], 0
    for me, mw in obs:
        me.calc_loop_triangles()
        v = np.zeros(len(me.vertices) * 3, np.float32)
        t = np.zeros(len(me.loop_triangles) * 3, np.int32)
        me.vertices.foreach_get("co", v)
        me.loop_triangles.foreach_get("vertices", t)
        m = np.array(mw, np.float32)
        V.append(v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        F.append(t.reshape(-1, 3) + n)
        n += len(me.vertices)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())


def flat_on(bv, q, lying):
    """Matrix that puts a thing on the surface its ray meets."""
    pid, p, d, turn = q[:4]
    p, d = Vector((p[0], -p[2], p[1])), Vector((d[0], -d[2], d[1])).normalized()
    hit, n = bv.ray_cast(p, d, 3.0)[:2]
    if hit is None:
        raise SystemExit("nothing there for " + pid)
    n = -n if n.dot(d) > 0 else n
    up = Vector((q[4][0], -q[4][2], q[4][1])) if len(q) > 4 else Vector((0, 0, 1))
    up = (up - n * up.dot(n)).normalized()
    right = n.cross(up)
    m = (Matrix((right, -up, n)) if lying else Matrix((right, n, up))).transposed()
    print("STICK %-18s x %.3f y %.3f z %.3f  from %.2f m" % (pid, hit.x, hit.z, -hit.y, (hit - p).length))
    return Matrix.Translation(hit + n * 0.0004) @ Matrix.Rotation(-math.radians(turn), 4, n) @ m.to_4x4()


def main():
    kit.reset()
    info = {p["id"]: p for p in json.load(open(os.path.join(DIR, "props.json"), encoding="utf-8"))["props"]}
    lib, missing, made, placed = {}, set(), [], []
    zones = []
    for f in ("shell", "fit", "table", "counter", "shelves", "backwall", "left", "right", "fight", "corner", "wall_l", "wall_r"):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(K.WORK, f + ".glb"))
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.type == "MESH":
                zones.append((o.data, o.matrix_world.copy()))
            bpy.data.objects.remove(o, do_unlink=True)
    bv = None
    for q in PLACE + list(kits(info)) + STICK + list(prices()):
        pid = q[0]
        stuck = isinstance(q[1], tuple)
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
        if stuck:
            if bv is None:                                           # everything that stands is there by now
                bv = tree(zones + [(o.data, o.matrix_world) for o in made])
            m = flat_on(bv, q, info[pid]["mount"] != "hangs")
            x, y, z = m.translation.x, m.translation.z, -m.translation.y
            yaw, pitch = math.degrees(m.to_euler("XYZ").z), 0.0
        else:
            x, y, z, yaw = q[1:5]
            pitch, roll = (tuple(q[5:]) + (0.0, 0.0))[:2]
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
