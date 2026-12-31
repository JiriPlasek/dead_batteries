"""Builds structures and photographs them.

  blender -b --factory-startup -P tools/blender/structures/build.py -- gas_station pool        build these, with preview
  ... -- all            everything                       ... -- --no-shots all      without previews
  ... -- --shots diner  only the preview of what is already built

Each module in this folder that has an IDS list is a builder: BUILD(id) returns a kit.Structure, SHOTS[id] says where the
camera and the car stand.
"""
import importlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import kit  # noqa: E402

ORDER = ["gas_station", "earl_plinth", "price_sign", "diner", "motel", "pool", "chapel", "trailer_home", "shack", "outhouse",
         "water_tower", "windpump",
         "bridge", "billboard", "billboard_ramp", "drive_in", "projector_booth", "speaker_post", "stunt_ramp", "loop", "ring_of_fire", "grandstand",
         "pipes", "railway", "plane_wreck", "quarry", "dump_truck", "roadside",
         "flyover", "showground", "car_transporter", "loose_things", "saloon",
         # Area 51½
         "hangar", "radar_dish", "silo", "ski_jump", "fuel_depot", "saucer", "moon_set", "helipad", "control_tower",
         "base_light", "base_yard", "base_vehicles", "base_odd", "rim_things",
         # The Floor: furniture
         "table_under", "bar_stool", "counter_kick", "dale_feet", "radiator", "box_fort", "wall_socket", "door_wedge", "lamp_foot"]


def modules():
    for n in ORDER:
        if os.path.exists(os.path.join(kit.HERE, n + ".py")):
            yield importlib.import_module(n)


def module_for(sid):
    for m in modules():
        if sid in m.IDS:
            return m
    raise SystemExit("no builder for " + sid)


def main(argv):
    import preview
    shots_only, no_shots = "--shots" in argv, "--no-shots" in argv
    ids = [a for a in argv if not a.startswith("--")]
    if ids == ["all"]:
        ids = [i for m in modules() for i in m.IDS]
    else:                       # the name of a module stands for everything it builds
        ids = [j for i in ids for j in (next((m.IDS for m in modules() if m.__name__ == i), None) or [i])]
    for sid in ids:
        m = module_for(sid)
        t = time.time()
        if not shots_only:
            kit.reset()
            rep = m.BUILD(sid).finish()
            rep["seconds"] = round(time.time() - t, 1)
            log = os.path.join(kit.SHOTS, "_work", "report.json")
            os.makedirs(os.path.dirname(log), exist_ok=True)
            data = json.load(open(log)) if os.path.exists(log) else {}
            data[sid] = rep
            json.dump(data, open(log, "w"), indent=1)
        if not no_shots:
            t = time.time()
            preview.run(sid, m.SHOTS[sid])
            print("TIME preview", round(time.time() - t, 1))


if __name__ == "__main__" and "--" in sys.argv:
    main(sys.argv[sys.argv.index("--") + 1:])
