"""Godot picks import settings per file. This sets the ones our naming scheme implies and drops the cached result so
the next import redoes them. Prints how many files changed.  python fix_imports.py <game dir>"""
import os
import re
import sys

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
        elif base.endswith(".glb"):
            want["nodes/use_name_suffixes"] = "false"
            want["nodes/use_node_type_suffixes"] = "false"
        # A file that was still being written when it got imported stays marked as broken for good. Give it another go.
        t = s.replace("valid=false\n", "")
        for k, v in want.items():
            t = re.sub(r"(?m)^" + re.escape(k) + r"=.*$", k + "=" + v, t)
        if t != s:
            open(p, "w", encoding="utf-8", newline="\n").write(t)
            changed += 1
print(changed)
