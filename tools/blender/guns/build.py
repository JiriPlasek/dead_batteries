"""Rebuild the guns, projectiles, special modules and pickups from the command line.

  python tools/blender/guns/build.py                       everything (about a quarter of an hour)
  python tools/blender/guns/build.py nail_gun coin crate   some of it
  options: --no-render  skip the pictures in shots/guns and shots/pickups
           --render     only the pictures (three plain views; the sheets of BY_HAND were put together differently and are
                        only replaced when you name the model)
           --out=FOLDER trial build into another folder instead of game/assets, no pictures

Every file is imported again and checked against the asset contract afterwards (verify.py).
Needs Blender 5.2 (set BLENDER to its path if it is somewhere else), the fonts in .cache/dl/fonts and, for the
painted ones (medkit, banknote, blister_pack) and the contact sheets, a python with numpy, scipy and pillow in .cache/venv.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
WORK = os.path.join(ROOT, ".cache", "guns", "render")

GUNS = ["nail_gun", "staple_gun", "boomstick", "glue_gun", "bottle_rockets", "hairspray_torch", "saw_launcher", "soldering_beam", "jumper_cables",
        "coat_hanger_railgun", "firework_mortar", "the_finger", "magnifying_glass", "divorce_papers", "plughole", "wasp_nest", "projectiles", "giant_hands",
        "special_rockets", "special_blades", "special_stomper", "special_freezer", "special_coffin", "special_subwoofer"]
PICKUPS = ["coin", "battery_aa", "battery_d", "battery_9v", "coin_big", "banknote", "crate", "crate_legendary", "wrench_heal", "medkit", "blister_pack", "transmitter"]
BY_HAND = {"projectiles", "giant_hands", "medkit", "banknote", "crate", "crate_legendary", "blister_pack", "transmitter"}
SCRIPT = {"coin": "pickups_small", "battery_aa": "pickups_small", "battery_d": "pickups_small", "battery_9v": "pickups_more", "coin_big": "pickups_more"}


def blender(script, *args):
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "-t", "4", "-P", os.path.join(HERE, script), "--", *args], capture_output=True, text=True, errors="replace")
    keep = [l for l in (r.stdout + r.stderr).splitlines()
            if l.startswith(("GUN", "PICKUP", "HAND", "MEDKIT", "NOTE", "PACK", "VERIFY", "Traceback", "Error", "SystemExit")) or ("Error" in l and "HIPEW" not in l)]
    print("\n".join(keep), flush=True)


def main():
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    named = [a for a in sys.argv[1:] if not a.startswith("--")]
    ids = named or GUNS + PICKUPS
    out = next((a[6:] for a in flags if a.startswith("--out=")), None)
    if out:
        os.environ["ASSETS_OUT"] = os.path.abspath(out)
        flags.add("--no-render")
    assets = os.environ.get("ASSETS_OUT") or os.path.join(ROOT, "game", "assets")
    os.makedirs(WORK, exist_ok=True)
    for i in ids:
        folder = "guns" if i in GUNS else "pickups"
        glb = os.path.join(assets, folder, i + ".glb")
        if "--render" not in flags:
            print("==", i, flush=True)
            blender(SCRIPT.get(i, i) + ".py", *([i] if i in SCRIPT else []))
            blender("verify.py", glb)
        if "--no-render" not in flags and (named or i not in BY_HAND):
            blender("preview.py", WORK, glb, "--size", "900x700", "--samples", "40", "--views", "front34,rear34,side")
            os.makedirs(os.path.join(ROOT, "shots", folder), exist_ok=True)
            subprocess.run([sys.executable, os.path.join(HERE, "sheet.py"), os.path.join(ROOT, "shots", folder, i + ".png"), i, "3", "760"]
                           + [os.path.join(WORK, "%s_%s.png" % (i, v)) for v in ("front34", "rear34", "side")])


if __name__ == "__main__":
    main()
