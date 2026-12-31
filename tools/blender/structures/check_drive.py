"""Compare what the player sees with what the wheels feel: on every surface that is driven on, the height of the visible mesh
against the height of the collision, over a grid. Differences are in metres, square to the surface; plus = visible lies higher.

blender -b --factory-startup -P check_drive.py -- [ids ...]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from mathutils import Vector

import check

# id: [(name, x0, x1, y0, y1, height to look down from)]
AREAS = {
    "quarry_conveyor": [("belt", -1.55, 1.55, -13.5, 13.8, 30)],
    "quarry_crusher": [("roof left", -4.7, -0.8, -8.2, 0.6, 30), ("roof right", 0.8, 4.7, -8.2, 0.6, 30), ("hall", -1.8, 1.8, -7.9, 0.2, 7.5), ("chute", -1.6, 1.6, 0.6, 10.6, 6.0)],
    "dump_truck": [("bed", -2.2, 2.2, -6.8, 3.2, 9)],
    "boxcar": [("floor", -1.2, 1.2, -6.2, 6.2, 2.4), ("roof", -1.4, 1.4, -6.5, 6.5, 9)],
    "flat_car": [("deck", -1.3, 1.3, -6.4, 6.4, 9)],
    "billboard_ramp": [("ramp", -6.3, 6.3, -5.5, 6.0, 12)],
    "drive_in": [("screen", -12, 12, -15.5, 12.5, 30)],
    "stunt_ramp": [("ramp", -2.8, 2.8, -4.5, 4.7, 9)],
    "stunt_ramp_big": [("ramp", -3.8, 3.8, -7.8, 7.9, 12)],
    "bridge_a": [("deck", -4.9, 4.9, -3.0, 25.0, 12)],
    "bridge_b": [("deck", -4.9, 4.9, -3.0, 25.0, 12)],
    "motel": [("roof long", -20.0, 10.0, -11.0, -2.0, 9), ("roof ramp", 10.2, 22.0, -11.0, -2.0, 9), ("floor 6", 2.2, 5.8, -10.5, -2.5, 2.5)],
    "gas_station": [("roof", -6.5, 6.5, -9.0, -0.8, 20), ("canopy", -7.5, 7.5, -0.5, 8.8, 20), ("bay", -2.2, 2.2, -9.0, -0.6, 3.0), ("forecourt", -2.8, 2.8, 0.5, 10.5, 3.0)],
    "diner": [("roof", -8.5, 8.5, -2.2, 2.2, 20)],
    "chapel": [("floor", -1.8, 1.8, -6.5, 5.5, 2.0), ("roof", -3.3, 3.3, -5.0, 1.5, 20)],
    "trailer_home_a": [("roof", -6.0, 6.0, -1.3, 1.3, 9), ("porch", 0.0, 2.0, 1.75, 4.0, 1.4)],
    "trailer_home_b": [("roofs", -6.0, 6.0, -1.3, 1.3, 9), ("gap", -1.6, 1.6, -2.2, 2.2, 1.0)],
    "shack": [("roof", -2.7, 2.7, -4.5, 2.6, 9)],
    "projector_booth": [("roof", -3.0, 3.0, -1.6, 3.4, 9), ("strip", -1.4, 1.4, -5.1, -1.0, 9)],
    "plane_body": [("floor", -1.6, 1.6, -6.4, 6.4, 3.0), ("top", -1.5, 1.5, -6.0, 6.0, 12), ("sheet front", -1.6, 1.6, 6.9, 9.7, 3.0), ("sheet back", -1.6, 1.6, -9.7, -6.9, 3.0)],
    "plane_wing": [("top", -1.0, 1.0, -5.9, 5.4, 9)],
    "plane_nose": [("floor", -1.2, 1.2, -4.0, -2.2, 3), ("sheet", -1.2, 1.2, -7.4, -4.7, 3)],
    "plane_tail": [("floor", -1.2, 1.2, 1.6, 4.8, 3), ("sheet", -1.2, 1.2, 5.4, 8.3, 3)],
    "pipe_straight": [("floor", -2, 2, -7.8, 7.8, 5), ("top", -2, 2, -7.8, 7.8, 20)],
    "pipe_window": [("floor", -2, 2, -7.8, 7.8, 5), ("top", -2, 2, -7.8, 7.8, 20)],
    "pipe_mouth": [("floor", -3, 3, 0.1, 7.6, 5)],
    "pool": [("bowl", -14, 14, -8, 8, 5)],
    "loop": [("run in", -8.4, -0.6, -17, 16, 1.2), ("run out", 0.6, 8.4, -17, 16, 1.2)],
    "earl_plinth": [("top", -3.8, 3.8, -3.8, 3.8, 9)],
    "grandstand": [("ramp", -5.6, -0.4, -2.6, 2.6, 9)],
    "rail_track": [("track", -1.2, 1.2, -5.9, 5.9, 3)],
    "tank_car": [("top", -0.4, 0.4, -4.4, 4.4, 9)],
    "car_transporter": [("ride", -1.62, 1.62, -6.0, 6.95, 9)],
    "table_under": [("cat ramp", -5.4, 5.4, -75.5, -38.7, 20), ("plank", 6.6, 12.6, -75.5, -14.2, 25), ("hammock", 6.2, 13.0, -11.0, 30.0, 25), ("long bar", -2.2, 2.2, -38, 38, 12)],
    "bar_stool": [("seat", -7.5, 7.5, -30.4, -15.5, 20)],
    "counter_kick": [("ramp", -54.6, -40.1, -34.2, 0.2, 14), ("rail", -60.5, 65.5, 5.05, 5.95, 14)],
    "radiator": [("gutter, outer wheels", -44.0, 44.0, -19.62, -19.44, 9.0), ("gutter, inner wheels", -44.0, 44.0, -18.56, -18.38, 9.0), ("tin", 60.0, 77.0, -21.4, -18.4, 9.0), ("tin left", -77.0, -60.0, -21.4, -18.4, 9.0)],
    "box_fort": [("upper", -16.4, -2.8, -49.5, 0.1, 14), ("lower", 3.2, 16.8, -34.5, 18.0, 6.5), ("third box", 4.2, 15.8, 20.0, 43.4, 7.2), ("roof", 2.8, 17.2, -26.5, -3.5, 20), ("roof 3", 4.0, 16.0, 30.5, 40.0, 30)],
    "door_wedge": [("ramp", -3.3, 3.3, -7.2, 7.2, 8)],
    "lamp_foot": [("foot", -9.6, 9.6, -9.6, 9.6, 12)],
    "flyover_break": [("road", -4.9, 4.9, -0.29, 0.45, 3)],
    "flyover_break_b": [("road", -4.9, 4.9, -0.29, 0.45, 3)],
}


def drive(sid):
    js, b = check.load(os.path.join(check.OUT, sid + ".glb"))
    check.place(js)
    nodes = {n["name"]: n for n in js["nodes"] if "mesh" in n}
    vis = [check.mesh(js, b, n) for k, n in nodes.items() if not k.endswith("_col")]
    P = np.concatenate([p for p, _, _ in vis])
    off = np.cumsum([0] + [len(p) for p, _, _ in vis])
    T = np.concatenate([t + o for (_, t, _), o in zip(vis, off)])
    mats = [k for _, _, m in vis for k in m]
    p2, t2, _ = check.mesh(js, b, nodes[sid + "_col"])
    A, B = check.tree(P, T), check.tree(p2, t2)
    down = Vector((0, 0, -1))
    for name, x0, x1, y0, y1, z in AREAS[sid]:
        d, far, one = [], [], 0
        for x in np.linspace(x0, x1, 41):
            for y in np.linspace(y0, y1, 61):
                h, q = A.ray_cast(Vector((x, y, z)), down), B.ray_cast(Vector((x, y, z)), down)
                if h[0] is None or q[0] is None:
                    one += (h[0] is None) != (q[0] is None)
                    continue
                d.append((h[0].z - q[0].z) * abs(q[1].z))
                if abs(d[-1]) > 0.03:
                    far.append((round(d[-1], 2), mats[h[2]], round(float(x), 1), round(float(y), 1), round(q[0].z, 2)))
        d = np.array(d)
        print(f"DRIVE {sid} {name}: median {np.median(d):+.3f}, 5% {np.percentile(d, 5):+.3f}, 95% {np.percentile(d, 95):+.3f}, "
              f"over 3 cm {100 * np.mean(np.abs(d) > 0.03):.1f}%, only one of the two {one}", far[::max(1, len(far) // 5)][:6])


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for sid in a or AREAS:
        drive(sid)


if __name__ == "__main__":
    main()
