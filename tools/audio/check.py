"""Measures everything in game/assets/audio against what was promised. Nobody listens here; this only finds the faults
that numbers can find.   python -I tools/audio/check.py [sfx] [ambience] [music] [voice]"""
import json
import os
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402

A = os.path.join(dsp.ROOT, "game", "assets", "audio")
J = os.path.join(dsp.ROOT, "game", "audio")
# id: least number of variations asked for
WANT = {}
for line in """
motor_loop motor_load_loop tyre_gravel_loop tyre_skid_loop tyre_hard_loop nitro_start nitro_loop nitro_end jump double_jump flip land_soft land_hard slam_dive slam_impact crash_light crash_heavy
scrape_loop supersonic battery_empty_click horn_a horn_b horn_c horn_d horn_e horn_f horn_g horn_h servo_twitch switch_on car_place_on_table car_death jumpstart_loop jumpstart_done
shot_nail:3 shot_shotgun:3 shot_staple:3 shot_rocket:3 torch_loop shot_glue:3 shot_saw:3 beam_loop zap:3 rail_charge rail_shot mortar_shot finger_descend finger_squash lens_burn_loop paper_shot
plughole_loop wasps_loop explosion_small:3 explosion_medium:3 explosion_big:3 bullet_impact_dirt:3 bullet_impact_metal:3 bullet_impact_flesh:3 ricochet:3 special_ready missile_fly_loop freeze_blast
shatter_ice bass_drop coffin_open
zombie_idle:6 zombie_attack:4 zombie_death:6 sprinter_scream:3 bloater_gurgle bloater_burst gib_splat:6 bone_crunch:6 roadkill_thump:6 rifle_shot dynamite_fuse enemy_car_loop drone_loop alien_chatter:5
alien_death:4 alien_shot saucer_loop tractor_beam_loop insect_skitter_loop insect_squash:5 insect_screech toy_soldier_shout chatter_teeth_loop fly_buzz_loop rat_squeal sheriff_shot giant_step:4 giant_laugh
giant_groan giant_fall ufo_hum_loop ufo_beam_charge ufo_beam_fire vacuum_loop vacuum_rev vacuum_beep knife_scrape vacuum_powerdown
coin_pickup:8 cash_big battery_pickup crate_land crate_open_drum crate_tick reveal_common reveal_uncommon reveal_rare reveal_epic reveal_legendary buy sell cant_afford reroll lock upgrade_bolt ui_hover
ui_click ui_back ui_open ui_close wave_start wave_clear countdown_tick countdown_go boss_intro_sting boss_dead vote_cast vote_clash level_up combo_up headline_sting defeat_sting victory_sting ping
whoosh_light:4 whoosh_heavy:3 punch_light:6 punch_heavy:5 kick_leg:3 headbutt block_hit:4 bone_break:5 xray_zoom body_fall:3 grunt_m:6 grunt_f:6 pain_m:5 pain_f:5 ko_bell round_bell crowd_cheer:3
crowd_gasp bottle_smash:3 bottle_throw bottle_hit heartbeat_loop
neon_buzz_loop fridge_hum_loop lamp_swing chair_scrape beer_open table_bump sneeze_giant liquid_spill power_cut table_creak table_collapse scenery_rise_loop cat_meow_giant
""".split():
    k, _, n = line.partition(":")
    WANT[k] = int(n or 1)
# these are meant to begin quietly
SLOW = {"rail_charge", "finger_descend", "ufo_beam_charge", "xray_zoom", "sneeze_giant", "giant_fall", "table_collapse", "crate_open_drum", "coffin_open", "vacuum_rev", "table_creak", "crowd_cheer",
        "crowd_gasp", "bloater_gurgle", "zombie_idle", "nitro_start", "jumpstart_done", "supersonic", "slam_dive"}
# voices and scrapes take a moment to open up
SOFT = {"horn_g", "zombie_attack", "zombie_death", "alien_chatter", "knife_scrape", "sprinter_scream", "grunt_m", "grunt_f", "pain_m", "pain_f"}
# separate ticks laid out on a circle: silence against tick is not a bad join
SPARSE = {"insect_skitter_loop", "chatter_teeth_loop", "heartbeat_loop"}
bad = []


def fault(name, text):
    bad.append((name, text))


def seam_report(x, name, kind):
    """Is the join different from any other moment of the same sound?"""
    m = x if x.ndim == 1 else x.mean(axis=1)
    n = len(m)
    d = np.abs(np.diff(m))
    jump = abs(float(m[0] - m[-1]))
    top = float(np.percentile(d, 99.9)) + 1e-6
    b = int(0.05 * dsp.SR)
    k = n // b
    e = 10 * np.log10(np.mean(m[: k * b].reshape(k, b) ** 2, axis=1) + 1e-10)
    steps = np.abs(np.diff(e))
    ends = abs(10 * np.log10(np.mean(m[-b:] ** 2) + 1e-10) - 10 * np.log10(np.mean(m[:b] ** 2) + 1e-10))
    lim = max(1.5, float(np.percentile(steps, 98)) * 1.25)
    # brightness jump: energy above 6 kHz right at the join against the same everywhere else
    ring = np.concatenate([m[-4096:], m[:4096]])
    hf = dsp.hp(ring, 6000)
    here = 20 * np.log10(np.max(np.abs(hf[4096 - 64:4096 + 64])) + 1e-7)
    allhf = dsp.hp(m, 6000)
    q = np.max(np.abs(allhf[: len(allhf) // 128 * 128].reshape(-1, 128)), axis=1)
    usual = 20 * np.log10(np.percentile(q, 99.8) + 1e-7)
    if jump > 1.5 * top:
        fault(name, "join jumps %.4f, usual step %.4f" % (jump, top))
    if ends > lim and name.rsplit("_", 1)[0] not in SPARSE:
        fault(name, "level step at the join %.1f dB, usual up to %.1f" % (ends, lim))
    if here > usual + 3 and here > -60:
        fault(name, "click at the join: %.0f dB above 6 kHz, usual %.0f" % (here, usual))
    return jump / top, ends, lim, here - usual


def sfx():
    js = json.load(open(os.path.join(J, "sfx.json"), encoding="utf-8"))
    names = set()
    total = 0
    loops = 0
    for k, least in WANT.items():
        if k not in js:
            fault(k, "missing")
        elif len(js[k]["files"]) < least:
            fault(k, "%d variations, %d asked for" % (len(js[k]["files"]), least))
    for k, v in js.items():
        if k not in WANT and not k.startswith("amb_"):
            fault(k, "not in the contract")
        for f in v["files"]:
            path = f.replace("res://", os.path.join(dsp.ROOT, "game") + os.sep).replace("/", os.sep)
            base = os.path.basename(path)
            names.add(base)
            if not os.path.exists(path):
                fault(base, "file missing")
                continue
            if k.startswith("amb_"):
                continue
            total += os.path.getsize(path)
            info = sf.info(path)
            x, sr = sf.read(path, dtype="float32")
            if sr != 44100 or info.channels != 1:
                fault(base, "format %d Hz %d ch" % (sr, info.channels))
            pk = float(np.max(np.abs(x)))
            if pk > 10 ** (-0.3 / 20) and not v["loop"]:
                fault(base, "peak %.2f dBFS" % dsp.peak_db(x))
            if abs(float(np.mean(x))) > 0.004:
                fault(base, "dc %.4f" % np.mean(x))
            if v["loop"]:
                loops += 1
                if info.subtype != "VORBIS":
                    fault(base, "not vorbis")
                r = seam_report(x, base, "sfx")
                if "-v" in sys.argv:
                    print("  %-26s jump %.2f  step %.1f (lim %.1f)  hf %+.0f" % ((base,) + r))
                continue
            if info.subtype != "PCM_16":
                fault(base, info.subtype)
            env = np.abs(x)
            first = int(np.argmax(env > pk * 10 ** (-26 / 20)))
            if first > (0.06 if k in SOFT else 0.02) * sr and k not in SLOW:
                fault(base, "starts after %.0f ms" % (1000 * first / sr))
            tail = float(np.max(env[-int(0.002 * sr):]))
            if tail > pk * 10 ** (-40 / 20):
                fault(base, "ends at %.0f dB" % (20 * np.log10(tail / pk)))
    on_disk = {f for f in os.listdir(os.path.join(A, "sfx")) if not f.endswith(".import")}
    for f in sorted(on_disk - names):
        fault(f, "not used by sfx.json")
    n = len([f for f in names if not f.startswith("amb_")])
    print("sfx: %d ids, %d files (%d loops), %.1f MB" % (len([k for k in js if not k.startswith("amb_")]), n, loops, total / 1e6))


def ambience():
    d = os.path.join(A, "ambience")
    js = json.load(open(os.path.join(J, "sfx.json"), encoding="utf-8"))
    total = 0
    for k in ("amb_desert", "amb_alien_night", "amb_floor", "amb_room"):
        p = os.path.join(d, k + ".ogg")
        if not os.path.exists(p):
            fault(k, "missing")
            continue
        if k not in js:
            fault(k, "not in sfx.json")
        x, sr = sf.read(p, dtype="float32", always_2d=True)
        total += os.path.getsize(p)
        if sr != 44100 or x.shape[1] != 2:
            fault(k, "format")
        if not 30 <= len(x) / sr <= 90:
            fault(k, "%.0f s" % (len(x) / sr))
        r = [seam_report(x[:, c], k + "." + "lr"[c], "amb") for c in (0, 1)]
        print("  %-18s %.1f s  %.1f LUFS  peak %.1f  join: jump %.2f %.2f  step %.1f %.1f dB (usual up to %.1f)"
              % (k, len(x) / sr, dsp.loud_mean(x), dsp.peak_db(x), r[0][0], r[1][0], r[0][1], r[1][1], max(r[0][2], r[1][2])))
    print("ambience: %.1f MB" % (total / 1e6))


MUSIC = "menu act1 boss1 act2 boss2 act3 boss3 shop brawl victory defeat".split()


def music():
    """Loudness, format, and what happens when the player jumps from the end back to loop_start."""
    import music_lab as lab
    f = os.path.join(J, "music.json")
    js = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    total = 0
    for k in MUSIC:
        if k not in js:
            fault(k, "no music")
    for k, e in js.items():
        p = os.path.join(A, "music", e["file"])
        if not os.path.exists(p):
            fault(k, "file missing")
            continue
        total += os.path.getsize(p)
        x, sr = sf.read(p, dtype="float32", always_2d=True)
        if sr != 44100 or x.shape[1] != 2:
            fault(k, "format")
        miss = [q for q in ("file", "bpm", "loop_start", "loop_end", "db", "title", "author", "licence", "url") if q not in e]
        if miss:
            fault(k, "json lacks " + ", ".join(miss))
        i, lra = lab.lufs(x)
        pk = dsp.peak_db(x)
        if abs(i + e["db"] + 16) > 0.5:
            fault(k, "%.1f LUFS with its db" % (i + e["db"]))
        if pk + max(e["db"], 0) > -0.3:
            fault(k, "peak %.1f" % pk)
        if abs(e["loop_end"] - len(x) / sr) > 0.001:
            fault(k, "loop_end %.4f but the file ends at %.4f" % (e["loop_end"], len(x) / sr))
        m = x.mean(axis=1).astype(np.float64)
        n = int(0.1 * sr)
        r = 20 * np.log10(np.sqrt(np.mean(m[: len(m) // n * n].reshape(-1, n) ** 2, axis=1)) + 1e-9)
        first = float(np.nonzero(r > r.max() - 40)[0][0] * 0.1)
        if first > 0.4:
            fault(k, "starts with %.1f s of near silence" % first)
        low = np.nonzero(r < r.max() - 50)[0]
        text = ""
        if e.get("loop", True):
            s = int(round(e["loop_start"] * sr))
            if (len(x) - s) / sr < 30:
                fault(k, "loop of only %.0f s" % ((len(x) - s) / sr))
            if s < len(x) - sr and r[-1] < r.max() - 50:
                fault(k, "silent end inside a loop")
            c = 0.0
            for ch in (0, 1):  # a click: the step at the join and the crackle above 6 kHz, against the piece itself
                y = x[:, ch].astype(np.float64)
                d = np.abs(np.diff(y))
                jump = abs(y[s] - y[-1]) / (np.percentile(d, 99.9) + 1e-6)
                ring = np.concatenate([y[-4096:], y[s:s + 4096]])
                hf = np.abs(dsp.hp(ring, 6000))
                here = hf[4096 - 40:4096 + 40].max()
                q = np.abs(dsp.hp(y, 6000))
                usual = np.percentile(q[: len(q) // 80 * 80].reshape(-1, 80).max(axis=1), 99.5)
                c = max(c, jump, here / (usual + 1e-6))
            if c > 1.3:
                fault(k, "click at the join (%.1f times the usual)" % c)
            # does the beat keep walking over the join?
            w = 8 * sr
            loop = np.concatenate([m[-w:], m[s:s + w]])
            b, bpm = lab.beats(loop, None if not e["bpm"] else e["bpm"] * (1 if e["bpm"] > 95 else 2))
            gap = np.diff(b)
            at = np.argsort(np.abs((b[1:] + b[:-1]) / 2 - 8.0))[:3]
            med = float(np.median(gap))
            off = float(np.max(np.abs(gap[at] - med))) * 1000
            usual = float(np.percentile(np.abs(gap - med), 90)) * 1000
            lev = [10 * np.log10(np.mean(v ** 2) + 1e-9) for v in (m[-2 * sr:], m[s:s + 2 * sr])]
            text = "loop %6.1f s  click %.2f  beat off by %2.0f ms (elsewhere up to %2.0f)  level %+.1f dB" % ((len(x) - s) / sr, c, off, usual, lev[1] - lev[0])
            if off > max(35, 1.6 * usual):
                fault(k, "the beat stumbles by %.0f ms at the join" % off)
            if abs(lev[1] - lev[0]) > 4:
                fault(k, "level changes by %.1f dB over the join" % (lev[1] - lev[0]))
        else:
            text = "plays once, last 50 ms at %.0f dB" % (20 * np.log10(np.sqrt(np.mean(m[-2205:] ** 2)) + 1e-9))
            if np.abs(m[-441:]).max() > 0.004:
                fault(k, "cut off at the end")
        if len(low) and low[0] * 0.1 > 1 and low[0] < len(r) - 15:
            text += "  (silent at %.1f s)" % (low[0] * 0.1)
        print("  %-9s %6.1f s  %.1f LUFS  range %4.1f  peak %5.1f  %s" % (k, len(x) / sr, i, lra, pk, text), flush=True)
    print("music: %d tracks, %.1f MB" % (len(js), total / 1e6))


def main():
    what = [a for a in sys.argv[1:] if not a.startswith("-")] or ["sfx", "ambience", "music", "voice"]
    for w in what:
        fn = globals().get(w)
        if fn:
            fn()
    for n, t in bad:
        print("  FAULT %-28s %s" % (n, t))
    print("%d faults" % len(bad))


if __name__ == "__main__":
    main()
