"""Rebuild the vehicles and machines from the command line.

  python tools/blender/vehicles/build.py                 everything
  python tools/blender/vehicles/build.py repo fat_tony   some of it
  options: --no-render  skip the pictures in shots/vehicles
           --render     only the pictures
           --out=FOLDER trial build into another folder instead of game/assets, no pictures

Needs Blender 5.2 (set BLENDER to its path if it is somewhere else) and a python with
numpy, scipy and pillow for the contact sheets and for what is painted rather than built:
.cache/venv/Scripts/python.exe. Blender runs on a desktop of its own (tools/win), so that
nothing shows on the screen of whoever is working at the machine.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
HIDDEN = os.path.join(ROOT, ".cache", "bin", "hidden_run.exe")
SHOTS = os.path.join(ROOT, "shots", "vehicles")
WORK = os.path.join(ROOT, ".cache", "veh", "render")

# id: (script, or several one after the other, folder, preview options; "--then" starts a second set of pictures, for another pose)
# A script in PAINTED does not need Blender. None instead of the options: no pictures, or the ones this file makes itself.
CAR = ["--views", "front34,rear34,side,top,close"]
MACHINES = "characters/machines"
PAINTED = ("notice_page.py", "eviction_notice.py", "stamp_prints.py", "bait.py", "bait_ground.py")
SHIP = os.path.join(ROOT, "game", "assets", "characters", "machines", "landlord.glb")
MODELS = {
    "repo": ("car_repo.py", "vehicles", CAR + ["--paint", "0.36,0.09,0.02", "--accent", "0.75,0.68,0.52",
                                               "--close", "0.45,1.15,0.72,3.2,38,14"]),
    "widowmaker": ("car_widowmaker.py", "vehicles", CAR + ["--paint", "0.55,0.24,0.02", "--accent", "0.02,0.02,0.022",
                                                           "--close", "0.30,-0.95,0.85,3.0,128,24"]),
    "fat_tony": ("car_fat_tony.py", "vehicles", CAR + ["--paint", "0.30,0.02,0.018", "--accent", "0.62,0.54,0.38",
                                                       "--close", "0.45,1.75,1.45,3.4,32,10"]),
    "mr_drippy": ("car_mr_drippy.py", "vehicles", CAR + ["--paint", "0.42,0.16,0.17", "--accent", "0.62,0.56,0.44",
                                                         "--close", "0.35,1.55,1.35,4.0,30,12"]),
    "last_ride": ("car_last_ride.py", "vehicles", CAR + ["--paint", "0.012,0.011,0.013", "--accent", "0.60,0.52,0.36",
                                                         "--close", "0.10,-1.95,0.92,3.0,150,14"]),
    "low_life": ("car_low_life.py", "vehicles", CAR + ["--paint", "0.10,0.015,0.14", "--accent", "0.66,0.60,0.50",
                                                       "--close", "0.05,-0.25,0.95,3.2,150,40"]),
    "rustler": ("car_rustler.py", "vehicles", CAR + ["--paint", "0.105,0.070,0.038", "--rust", "0.150,0.030,0.008", "--accent", "0.195,0.012,0.006",
                                                     "--close", "0.0,1.40,0.95,3.2,28,14"]),
    "buzzard": ("machine_buzzard.py", MACHINES, ["--views", "front34,rear34,side,top,left34,close", "--close", "0.0,0.12,-0.06,2.1,-46,-16"]),
    "abductor": ("machine_abductor.py", MACHINES, ["--views", "front34,rear34,side,top,under,close", "--close", "0,0.05,0.70,2.6,14,10", "--ev", "0.6"]),
    "teeth": ("machine_teeth.py", MACHINES, ["--views", "front34,rear34,side,front,top,close", "--close", "0.12,0.35,0.85,1.9,22,8"]),
    "strider": ("machine_strider.py", MACHINES, ["--size", "900x900", "--views", "close", "--cam", "front34:32,12,1.1", "--cam", "rear34:215,14,1.1", "--cam", "side:90,3,1.1",
                                                  "--cam", "front:0,2,1.12", "--cam", "low:25,-14,1.1", "--close", "0,0.6,7.1,6.5,24,6"]),
    "landlord": ("machine_landlord.py", MACHINES, ["--size", "1300x800", "--views", "none", "--solid", "--low", "1.0", "--cam", "front34:32,-24,0.62",
                                                    "--cam", "high:35,28,0.60", "--cam", "side:0,2,0.72", "--cam", "under:0,-80,0.80",
                                                    "--at", "neon:0,20,3,26,0,-8", "--at", "belly:0,0,-7,24,40,-38"]),
    "landlord_col": ("landlord_col.py", MACHINES, ["--size", "1200x760", "--views", "none", "--low", "1.0", "--cam", "high:35,30,0.62", "--cam", "side:0,2,0.72",
                                                    "--cam", "top:0,88,0.80", "--cam", "under:0,-80,0.80"]),
    "landlord_ramps": ("landlord_ramps.py", MACHINES, ["--size", "1200x760", "--views", "none", "--cam", "alone:135,30,0.8",
                                                        "--then", "--size", "1200x760", "--views", "none", "--solid", "--put", SHIP + "@ramps", "--at", "left:-13,7,5,17,-62,30",
                                                        "--at", "sign:-12,11.2,4.5,8,-47,10", "--at", "right:14.5,-3,5,15,95,32"]),
    "landlord_stamp": ("landlord_stamp.py", MACHINES, ["--size", "1200x760", "--views", "none", "--low", "1.0", "--cam", "front34:-28,14,0.74", "--cam", "sole:0,-89.5,0.95",
                                                        "--at", "close:4.6,2.5,0.8,8,50,18",
                                                        "--then", "--size", "1200x760", "--views", "none", "--turn", "rod:0,1,0,42", "--turn", "rod_outer:0,1,0,42", "--turn", "gland:0,1,0,42",
                                                        "--stretch", "rod:1,1,9", "--stretch", "rod_outer:1,1,5", "--shift", "rod_outer:3.011,0,2.344", "--shift", "gland:3.011,0,2.344",
                                                        "--at", "leaning:1.5,0,3.6,22,160,12"]),
    "eviction_notice": (("notice_page.py", "eviction_notice.py"), MACHINES, ["--size", "1100x760", "--views", "none", "--cam", "front34:156,34,0.95", "--cam", "top:180,88,0.95",
                                                                              "--cam", "low:150,13,0.95", "--low", "1.0", "--cam", "under:160,-50,0.95"]),
    "wheel_clamp": ("wheel_clamp.py", MACHINES, ["--size", "1000x760", "--views", "none", "--at", "out:0.2,0,-0.1,4.6,75,8", "--at", "front34:0.2,0,-0.1,4.6,35,18",
                                                  "--at", "inside:0,0,-0.1,4.6,-60,10", "--at", "plate:0.6,0,0.0,2.4,70,12"]),
    "wire_reel": ("wire_reel.py", MACHINES, ["--size", "900x900", "--views", "none", "--at", "left:0,0,-0.6,3.6,35,15", "--at", "right:0,0,-0.6,3.6,130,8"]),
    "landlord_blades": ("landlord_blades.py", MACHINES, ["--size", "1300x700", "--views", "none", "--low", "0.6", "--cam", "above:-40,32,0.62", "--cam", "below:-40,-30,0.62",
                                                          "--at", "edge:-0.6,14.5,-0.3,11,-75,9", "--at", "root:0,8.6,0.2,7.5,-60,24", "--at", "hinge:0,2.2,0.6,8.5,-50,22",
                                                          "--at", "tip:0.3,17.3,0,7.5,55,16"]),
    "gas_bottle": ("gas_bottle.py", MACHINES, ["--size", "1000x1000", "--views", "none", "--at", "side:0,0,0,6.4,20,6", "--at", "diving:0,0,0,6.4,110,-28",
                                                "--at", "bell:0,0,1.1,2.4,50,42", "--at", "burner:0,0,-1.0,2.8,75,-35", "--at", "bill:0,0,-0.3,2.2,-15,4"]),
    "stamp_prints": ("stamp_prints.py", "fx", None),
    "bait": (("bait.py", "bait_ground.py"), MACHINES, None),                          # worm, stump and piece; mound and hole. Its pictures are taken in the game
    "tenants_furniture": ("tenants_furniture.py", MACHINES, None),                    # six things on top of each other; pictures from the game as well
    "dustin": ("machine_dustin.py", MACHINES, ["--size", "1300x800", "--views", "none", "--solid", "--cam", "front34:32,11,0.70", "--cam", "left34:-34,9,0.70",
                                                "--cam", "rear34:208,18,0.70", "--cam", "front:0,4,0.66", "--at", "speaker:0,3,6.3,17,-8,8", "--cam", "top:0,72,0.86",
                                                "--then", "--size", "1300x800", "--views", "none", "--solid", "--turn", "lid:1,0,0,57", "--shift", "battery:0,0,2.2",
                                                "--stretch", "battery_spring:1,1,6.5", "--cam", "open:-24,12,0.60", "--cam", "weak_spot:-28,42,0.42",
                                                "--then", "--size", "1300x800", "--views", "none", "--solid", "--low", "1.5", "--cam", "under:30,-38,0.70",
                                                "--then", "--size", "1300x800", "--views", "none", "--solid", "--night", "--glow", "2", "--cam", "night:24,8,0.70"]),
    "wreck": ("car_wreck.py", "vehicles", CAR + ["--paint", "0.074,0.069,0.058", "--rust", "0.112,0.030,0.009", "--accent", "0.12,0.12,0.115",
                                                 "--close", "0.35,-0.25,0.80,3.0,78,24"]),
}


def run(args):
    r = subprocess.run(args, capture_output=True, text=True, errors="replace")
    keep = [l for l in (r.stdout + r.stderr).splitlines()
            if l.startswith(("CAR", "MACHINE", "GUN", "PICKUP", "EXPORT", "  CHECK", "Traceback", "Error")) or "Error" in l or " line " in l]
    print("\n".join(l for l in keep if "HIP dynamic" not in l), flush=True)
    return r.returncode


def blender(script, *args):
    away = [HIDDEN, "-t", "3600"] if os.path.exists(HIDDEN) else []
    return run(away + [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, script), "--", *args])


def prints_sheet(folder):
    """The four ink prints as they look on something grey."""
    from PIL import Image
    s = Image.new("RGB", (2054, 1030), (84, 82, 79))
    for i, n in enumerate(("evicted", "overdue", "final", "denied")):
        im = Image.open(os.path.join(folder, "stamp_%s.png" % n))
        s.paste(im, (i % 2 * 1030, i // 2 * 518), im)
    s.save(os.path.join(SHOTS, "stamp_prints.png"))


def main():
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    ids = [a for a in sys.argv[1:] if not a.startswith("--")] or list(MODELS)
    os.makedirs(SHOTS, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    out = next((a[6:] for a in flags if a.startswith("--out=")), None)
    if out:
        os.environ["ASSETS_OUT"] = os.path.abspath(out)
        flags.add("--no-render")
        for q in {MODELS[i][1] for i in ids}:
            os.makedirs(os.path.join(os.path.abspath(out), q), exist_ok=True)
    failed = []
    for i in ids:
        scripts, folder, opts = MODELS[i]
        if "--render" not in flags:
            print("==", i, flush=True)
            for script in [scripts] if isinstance(scripts, str) else scripts:
                if script in PAINTED:
                    ok = run([sys.executable, os.path.join(HERE, script)] + (["--out=" + os.path.join(os.environ["ASSETS_OUT"], folder)] if out else []))
                else:
                    ok = blender(script, i)
                if ok != 0:
                    failed.append(i)
        if "--no-render" in flags:
            continue
        if opts is None:
            if i == "stamp_prints":
                prints_sheet(os.path.join(ROOT, "game", "assets", folder))
            continue
        glb = os.path.join(ROOT, "game", "assets", folder, i + ".glb")
        pre = os.path.join(WORK, i)
        views, sets = [], [[]]
        for o in opts:
            if o == "--then":
                sets.append([])
            else:
                sets[-1].append(o)
        for s in sets:
            if blender("preview.py", glb, pre, "--size", "1000x640", "--samples", "64", *s) != 0:
                failed.append(i)
            named = [s[n + 1].split(":")[0] for n, o in enumerate(s) if o in ("--cam", "--at")]
            views += [v for v in s[s.index("--views") + 1].split(",") if v not in named + ["none"]] + named
        subprocess.run([sys.executable, os.path.join(HERE, "sheet.py"), os.path.join(SHOTS, i + ".png"), i]
                       + ["%s_%s.png" % (pre, v) for v in views])
    if failed:
        print("FAILED:", *dict.fromkeys(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
