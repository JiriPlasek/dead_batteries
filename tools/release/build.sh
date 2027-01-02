#!/bin/sh
# Builds, tries out and zips a release for Windows.   tools/release/build.sh [--quick] [--on <version>]
# The zip lands in builds/, the unpacked game in builds/<version>/. --quick skips the try-out.
# --on 0.4.1 makes a small update instead, for those who have the whole 0.4.1: one file with everything that has changed since,
# to be put next to the game (game/core/early.gd reads it). builds/0.4.1 has to be exactly what was published.
set -e
cd "$(dirname "$0")/../.."
QUICK=""; ON=""
while [ $# -gt 0 ]; do case "$1" in --quick) QUICK=1; shift;; --on) ON="$2"; shift 2;; *) echo "what is $1?"; exit 1;; esac; done
G="${GODOT:-$HOME/AppData/Local/Programs/Godot/4.7.2/Godot_v4.7.2-stable_win64_console.exe}"
V=$(sed -n 's/^config\/version="\(.*\)"/\1/p' game/project.godot)
echo "Dead Batteries $V${ON:+, an update for $ON}"
[ -z "$ON" ] || [ -f "builds/$ON/DeadBatteries.pck" ] || { echo "builds/$ON is not there"; exit 1; }
[ "$ON" != "$V" ] || { echo "an update needs a version of its own (game/project.godot)"; exit 1; }
python3 tools/credits.py
tools/dev/bake.sh | grep "baked\|joined\|ERROR" | grep -v "leaked\|still in use" || true
tools/dev/check.sh full | grep "^CHECK"
python3 - <<'PY'
import glob, os, re, subprocess
rows = [l.split(None, 1) for l in open("tools/release/leave_out.txt", encoding="utf-8") if l.strip() and l[0] != "#"]
made = {os.path.basename(f)[:-4] for f in glob.glob("game/assets/packed/*.scn")}
for f in sorted(sum((glob.glob("game/assets/%s/*.glb" % d) for d in ("vehicles", "guns", "characters/machines", "pickups")), [])):
    f = f.replace(os.sep, "/")[5:]
    if os.path.basename(f)[:-4] in made and not any(f.startswith(r[0].rstrip("*")) for r in rows):
        rows.append([f, "joined: assets/packed"])
# Somebody may be working on the next release while this one is built: what is not committed does not ship.
new = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "-z", "game/assets"], capture_output=True, check=True).stdout.decode("utf-8")
new = sorted(f[5:] for f in new.split("\0") if f and not f.endswith((".import", ".uid")))
print("  not committed, left out: %d files %s" % (len(new), " ".join(new[:6])))
p = "game/export_presets.cfg"
s = open(p, encoding="utf-8").read()
s = re.sub(r'exclude_filter=".*"', 'exclude_filter="%s"' % ",".join([r[0] for r in rows] + new), s)
open(p, "w", encoding="utf-8", newline="\n").write(s)
for r in rows:
    print("  left out: %-46s %s" % (r[0], r[1].strip()))
PY
W="builds/$V"
rm -rf "$W"; mkdir -p "$W"
P="$(cygpath -m "$PWD")"
if [ -z "$ON" ]; then
	set -- --export-release Windows "$P/$W/DeadBatteries.exe"
else
	U="$W/DeadBatteries.$ON-update.pck"
	ln "builds/$ON/DeadBatteries.exe" "builds/$ON/DeadBatteries.pck" "$W/"
	set -- --export-patch Windows "$P/$U" --patches "$P/builds/$ON/DeadBatteries.pck"
fi
.cache/bin/hidden_run.exe -t 900 "$(cygpath -w "$G")" --headless --path "$P/game" "$@" > .cache/export.log 2>&1 || true
grep -E "ERROR|error" .cache/export.log | grep -v "leaked\|resources still in use" | head -20 || true
grep "shaders shipped" .cache/export.log || echo "  NO SHADERS SHIPPED: tools/release/warm.sh first"
[ -f "$W/DeadBatteries.exe" ] && [ -f "$W/DeadBatteries.pck" ] && [ -f "${U:-$W/DeadBatteries.pck}" ] || { echo "EXPORT FAILED"; exit 1; }
tools/release/compare.sh "$W" || { echo "THE FINISHED GAME MISSES SOMETHING"; exit 1; }
[ -n "$ON" ] || .cache/venv/Scripts/python.exe tools/release/brand_exe.py "$(cygpath -w "$PWD/$W/DeadBatteries.exe")" game/icon.ico "$V" "Dead Batteries"
cp CREDITS.md "$W/"
sed "s/@VERSION@/$V/" tools/release/readme.txt | sed 's/$/\r/' > "$W/README.txt"
ls -l "$W" | awk 'NR>1 {printf "  %7.1f MB  %s\n", $5 / 1048576, $9}'
if [ -z "$QUICK" ]; then
	# A player's first start: empty profile, the real exe, no developer switches.
	rm -rf .cache/fresh; mkdir -p .cache/fresh
	# It has to leave by itself: a killed game writes no log.
	APPDATA="$(cygpath -w "$PWD/.cache/fresh")" .cache/bin/hidden_run.exe -t 150 "$(cygpath -w "$PWD/$W/DeadBatteries.exe")" --audio-driver Dummy --quit-after 300 > .cache/fresh/out.log 2>&1 || true
	L=$(find .cache/fresh -name "godot.log" | head -1)
	[ -z "$ON" ] || grep "^update: " "$L" || echo "THE UPDATE WAS NOT TAKEN"
	echo "first start: $(grep "ready after" "$L" 2>/dev/null || echo NEVER READY), $(grep -cE "ERROR" "$L" 2>/dev/null || true) errors in ${L:-NO LOG}"
	grep -E "ERROR" -A3 "$L" 2>/dev/null | head -20 || true
	find .cache/fresh -type f | grep -v shader_cache | sed 's/^/  wrote /'
fi
Z="builds/DeadBatteries-$V-windows.zip"
[ -z "$ON" ] || Z="builds/DeadBatteries-$V-update-for-$ON.zip"
rm -f "$Z"
.cache/venv/Scripts/python.exe - "$Z" "$V" "$W" "$ON" <<'PY'
import os, sys, zipfile
out, v, src, on = sys.argv[1:5]
how = """DEAD BATTERIES %s, UPDATE\r
\r
Only for people who have the whole %s.\r
Put DeadBatteries.%s-update.pck into the folder of the game, next to DeadBatteries.exe. That is all.\r
If there is an older file of that name, replace it. Bottom right in the menu it says %s when it has worked.\r
Everybody at the table needs the same version.\r
""" % (v, on, on, v)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    if on:
        z.write("%s/DeadBatteries.%s-update.pck" % (src, on), "DeadBatteries.%s-update.pck" % on)
        z.write("%s/CREDITS.md" % src, "CREDITS.md")
        z.writestr("HOW TO UPDATE.txt", how)
    else:
        for f in sorted(os.listdir(src)):
            z.write(os.path.join(src, f), "DeadBatteries-%s/%s" % (v, f))
print("  %.1f MB  %s" % (os.path.getsize(out) / 1048576, out))
PY
