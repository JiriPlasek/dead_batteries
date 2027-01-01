"""Godot picks import settings per file. This sets the ones our naming scheme implies and drops the cached result so
the next import redoes them. Prints how many files changed.  python fix_imports.py <game dir>"""
import os
import re
import sys

# Godot leaves out keys it thinks nobody will miss. On these it is as much as ten centimetres, at the end of a tail or a leg.
EVERY_KEY = ("fly", "plastic_soldier_bazooka", "plastic_soldier_rifle", "rat", "roach", "spider")
AS_IT_IS = '{\n"nodes": {\n"PATH:AnimationPlayer": {\n"optimizer/enabled": false\n}\n}\n}'

root = sys.argv[1]
changed = 0
for d, _, files in os.walk(os.path.join(root, "assets")):
    for f in files:
        if not f.endswith(".import"):
            continue
        p = os.path.join(d, f)
        s = open(p, encoding="utf-8").read()
        want = {}
        base = f[:-7].lower()
        if base.endswith((".jpg", ".png")):
            if "_nor" in base:
                want["compress/normal_map"] = "1"
            if os.sep + "ui" in d or "/ui" in d:
                want["compress/mode"] = "0"
            if base.startswith(("light_", "glow_")) and os.path.basename(d) == "room":
                # Light painted on the walls: smooth ramps, so no blocks in it.
                want["compress/mode"] = "2"
                want["compress/high_quality"] = "true"
                want["mipmaps/generate"] = "true"
                want["detect_3d/compress_to"] = "0"
            if base == "silk.png":
                # Thin lines, and three channels that have nothing to do with each other.
                want["compress/high_quality"] = "true"
        elif base.endswith(".glb"):
            want["nodes/use_name_suffixes"] = "false"
            want["nodes/use_node_type_suffixes"] = "false"
        # A file that was still being written when it got imported stays marked as broken for good. Give it another go.
        t = s.replace("valid=false\n", "")
        if base[:-4] in EVERY_KEY and os.path.basename(d) == "crowd":
            t = t.replace("_subresources={}", "_subresources=" + AS_IT_IS)
        for k, v in want.items():
            t = re.sub(r"(?m)^" + re.escape(k) + r"=.*$", k + "=" + v, t)
        if t != s:
            open(p, "w", encoding="utf-8", newline="\n").write(t)
            changed += 1
print(changed)
