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
scrape_loop supersonic battery_empty_click horn_a horn_b horn_c horn_d horn_e horn_f horn_g horn_h servo_twitch switch_on car_place_on_table:4 car_death jumpstart_loop jumpstart_done
shot_nail:3 shot_shotgun:3 shot_staple:3 shot_rocket:3 torch_loop shot_glue:3 shot_saw:3 beam_loop zap:3 rail_charge rail_shot mortar_shot finger_descend finger_squash lens_burn_loop paper_shot
plughole_loop wasps_loop explosion_small:3 explosion_medium:3 explosion_big:3 bullet_impact_dirt:3 bullet_impact_metal:3 bullet_impact_flesh:3 ricochet:3 special_ready missile_fly_loop freeze_blast
shatter_ice bass_drop coffin_open
zombie_idle:6 zombie_attack:4 zombie_death:6 sprinter_scream:3 bloater_gurgle bloater_burst gib_splat:6 bone_crunch:6 roadkill_thump:6 rifle_shot dynamite_fuse enemy_car_loop drone_loop alien_chatter:5
alien_death:4 alien_shot saucer_loop tractor_beam_loop insect_skitter_loop insect_squash:5 insect_screech toy_soldier_shout chatter_teeth_loop fly_buzz_loop rat_squeal sheriff_shot giant_step:4 giant_laugh
stamp_land:2 stamp_peel:2
zapper_zap:5 zapper_hum_loop spark_plug_hit:3 taxi_meter_start:2 taxi_meter_tick:4 taxi_meter_paid:2 breakdown_cover:2 loyalty_stamp:2 loyalty_cashback
till_bell:2 till_loop till_step:6 till_land:3 till_hop:3 till_drawer:4 till_tick till_gone till_spring:2 till_break:2 till_bits:5
mattress_spring:4 weightless_throw:3 weightless_hum_loop
vulture_cry:3 vulture_dive:2 vulture_hit:3 vulture_growl:4 vulture_yelp:3
bills_loop bills_turn:3 bills_hit:5 bills_tear:5
watch_loop watch_focus:2 watch_caught watch_lost:2 sky_horn sky_scream:2
giant_groan giant_fall ufo_hum_loop ufo_beam_charge ufo_beam_fire vacuum_loop vacuum_rev vacuum_beep knife_scrape vacuum_powerdown
trap_drag_loop rat_step:5
dustin_knives_out:2 dustin_slash:4 dustin_charge:2 dustin_ram:2 dustin_wave:4 dustin_suck_loop dustin_spit:3
dustin_lid_open:2 dustin_lid_close:2 dustin_battery_loop dustin_battery_hit:4
dustin_count:2 dustin_thud:3 dustin_chew:2 dustin_unplug car_battery_zap:2
board_sheet:3 board_strip:3 board_mvp:2 board_title:4 board_up:3 board_down:3
coin_pickup:8 board_cap:3 board_cap_land:3 cash_big battery_pickup crate_land crate_open_drum crate_tick reveal_common reveal_uncommon reveal_rare reveal_epic reveal_legendary buy sell cant_afford reroll lock upgrade_bolt ui_hover
ui_click ui_back ui_open ui_close wave_start wave_clear countdown_tick countdown_go boss_intro_sting boss_dead vote_cast vote_clash level_up combo_up headline_sting defeat_sting victory_sting ping
whoosh_light:4 whoosh_heavy:3 punch_light:6 punch_heavy:5 kick_leg:4 headbutt:4 block_hit:4 bone_break:5 xray_zoom body_fall:3 grunt_m:6 grunt_f:6 pain_m:5 pain_f:5 ko_bell round_bell crowd_cheer:4
crowd_gasp:4 bottle_smash:3 bottle_throw bottle_hit heartbeat_loop
ash_tap:3 ash_land:4 ash_burn_loop
beer_wave_loop beer_fizz_loop beer_hit:3 fire_out:4
happy_bell:2 neon_on neon_off happy_tune
after_the_bell:2 flat_warn flat_loop flat_over:2 dent:3 dent_out:2 level_turn:3 trophy_down:2
mains_sag:3 mains_back dark_loop lighter_strike:3 lighter_light:2 lighter_flame_loop
neon_buzz_loop fridge_hum_loop lamp_swing:4 chair_scrape beer_open table_bump table_rattle:2 sneeze_giant sneeze_gale:2 bottle_set:2 bottle_tip:2 liquid_spill power_cut table_creak table_collapse scenery_rise_loop cat_meow_giant
punch_jaw:4 punch_ribs:4 punch_nose:4 block_arms:4 parry_clang:4 kick_shin:4 bone_break_nose:4 bone_break_jaw:4 bone_break_ribs:4 bone_break_arm:4 bone_break_leg:4 bone_break_skull:3
body_fall_concrete:4 bottle_break:4 brawl_bell_go brawl_bell_over
crowd_ooh:3 crowd_boo:4 crowd_chant_loop footstep_concrete:6 footstep_wood:6 car_set_down:4 car_switch_click:4 car_motor_start:4 strip_light_hum_loop strip_light_flicker:4 camera_rise camera_dive
wire_snap:3 wire_creak:2 stamp_out:2 stamp_hit:3 stamp_back:2 paper_storm paper_burst:3 boiler_blow:2 estate_rattle:2 estate_fall rim_wub:4 shutter_open shutter_close eye_open eye_close window_break:3
ink_splat:3 clamp_on:2 spat_out:2 boiler_hum_loop silo_lift_loop
horde_scream:2 posse_horn rush_drums_loop rush_over lunge_snarl:5 coyote_howl:3 coyote_growl:3 coyote_bite:4 coyote_yelp:3 coyote_pant_loop
roach_growl:3 roach_bite:3 roach_yelp:3 spider_growl:3 spider_bite:3 spider_yelp:3
roach_scatter:2 spider_thread:3 spider_drop:3 web_hit:3 web_tear:3
rat_growl:3 rat_bite:3 rat_yelp:3 rat_trap_snap:3 plastic_shot:3 plastic_rocket:3 plastic_break:3
teeth_windup:3 teeth_bite:3 teeth_yelp:3 fly_yelp:3
trap_sweep:2 rat_sniff:3 boards_burst:2 lino_heave:2 lino_burst:2
teeth_rundown:2 teeth_key:4 fly_dart:4 fly_land:3 fly_bite:3
rifles_up:3 plastic_hit:5 plastic_clatter:5 plastic_melt:2
worm_rumble_loop worm_burst:2 worm_lunge:3 worm_bite:2 worm_hiss:2 worm_die:2 worm_squelch:4 worm_dive:2 grab_car:4 tear_metal:5 heart_car_loop bet_placed:2 bet_lost
fist_on_table:4 fist_on_table_far:3 tooth:4 tooth_tick:6 tooth_on_table:4 bullet_casing_drop:6 glass_tinkle:6 bone_xray:3 slowmo_in slowmo_out blood_drip_wood:5 cloth_rustle:5 stumble:4 controller_drop:4 car_pickup_from_box:4 room_rain_loop
down_siren blast_door gate_shut turret_servo turret_sees turret_shot:4 tins_fall:3 tin_hit:4 pusher_loop down_wire_snap:2 wire_blast:2 mine_tick:2 mine_blast:3 press_hiss:2 press_slam:3 lights_die lights_back flood_loop next_please air_low round_door_roll ram_burst:2 switch_hit side_door_up:2
gas_launch:3 gas_fly_loop gas_lock:2 gas_hit:3 inspect_open inspect_charge inspect_shot inspect_hit_wall:2 inspect_seen_loop
mower_out mower_up mower_loop mower_cut:3 mower_wall:3 mower_down mower_blade:2 mower_blade_loop
duster_engine_loop duster_bell:3 duster_creak:2 duster_cough:3 duster_oil_loop duster_hiss duster_spray_loop duster_prop:2 duster_band duster_line duster_dive duster_plough duster_wing:2 duster_reel
intern_beep_punch intern_beep_lift intern_beep_both intern_beep_coffee intern_beep_help intern_beep_no intern_beep_yes intern_count intern_boot intern_step:4 intern_servo:3 intern_hatch:2 intern_bump:2 intern_power_down intern_hum_loop intern_servo_loop intern_swing:2 intern_punch:2 intern_tug:3 intern_lift intern_drop:3 intern_coffee intern_spin intern_page:3 intern_boom intern_eject intern_chute intern_land intern_run:4 intern_caught intern_gone
 rats_sniff:3 rats_gather rats_growl:4 rats_bite:4 rats_order:2 rats_aye:3 rats_carried:2 rats_gallop_loop rats_wall:2 rats_hit:4 rats_objection:2 rats_spin_loop rats_gnaw_loop rats_snap rats_pounce:2 rats_land:2 rats_hurt:4 rats_die:2 rats_over
heal_chime:3 petrol_sip:3 roof_over:3 acid_line:3 saucer_lock:2
tins_creak tins_tip tins_topple:4 tins_join:2 tins_open:2 tins_wakes tins_roll_loop tins_ram:2 tins_climb:2 tins_wind:2 tins_coil:2 tins_squeeze:2 tins_hit:3 tins_off:3 tins_hiss:2 tins_burst:3 tins_spit:3 tins_splat:3 tins_tear tins_last tins_swell tins_whistle_loop tins_finale
moth_loop moth_wind_up:2 moth_beat:2 moth_shake:2 moth_dust_loop moth_hit:3 moth_dies moth_lands
whoosh_flip:3 table_jolt fan_loop
""".split():
    k, _, n = line.partition(":")
    WANT[k] = int(n or 1)
# Cue lengths are on the game clock. Check the decoded files, including
# any padding or trimming introduced by the encoder and the final fades.
TIMED = dict(heal_chime=1.2, petrol_sip=.5, roof_over=.5, acid_line=.7, saucer_lock=.6)
TIMED.update(dict(tins_creak=0.8, tins_tip=0.5, tins_topple=0.7, tins_join=0.25, tins_open=0.9, tins_wakes=2.2,
                  tins_roll_loop=5, tins_ram=0.9, tins_climb=1.4, tins_wind=1.25, tins_coil=1.5, tins_squeeze=0.9,
                  tins_hit=0.5, tins_off=0.8, tins_hiss=1.3, tins_burst=1.3, tins_spit=0.4, tins_splat=0.5,
                  tins_tear=1.8, tins_last=0.7, tins_swell=2.15, tins_whistle_loop=3.5, tins_finale=3))
TIMED.update(dict(moth_loop=5.4, moth_wind_up=1.05, moth_beat=1.2, moth_shake=1.1, moth_dust_loop=4, moth_hit=1.4,
                  moth_dies=2.5, moth_lands=2))
TIMED.update(dict(whoosh_flip=.5, table_jolt=1.6, fan_loop=2*np.pi))
TIMED.update(dict(press_hiss=.4, press_slam=.5, down_wire_snap=.35, wire_blast=.9, flood_loop=6))
WARNINGS = {"acid_line", "saucer_lock", "press_hiss", "down_wire_snap"}
WARNINGS.update(["tins_ram", "tins_climb", "tins_wind", "tins_coil", "tins_hiss", "tins_swell"])
WARNINGS.update(["moth_wind_up", "moth_beat", "moth_shake"])
# these are meant to begin quietly
SLOW = {"rail_charge", "finger_descend", "ufo_beam_charge", "xray_zoom", "sneeze_giant", "giant_fall", "table_collapse", "crate_open_drum", "coffin_open", "vacuum_rev", "table_creak", "crowd_cheer",
        "crowd_gasp", "crowd_ooh", "crowd_boo", "camera_rise", "camera_dive", "slowmo_in", "slowmo_out", "bloater_gurgle", "zombie_idle", "nitro_start", "jumpstart_done", "supersonic", "slam_dive", "wire_creak", "estate_fall", "estate_rattle",
        "horde_scream", "posse_horn", "coyote_howl", "worm_lunge", "worm_hiss", "worm_dive"}
# voices and scrapes take a moment to open up
SOFT = {"horn_g", "zombie_attack", "zombie_death", "alien_chatter", "knife_scrape", "sprinter_scream", "grunt_m", "grunt_f", "pain_m", "pain_f", "cloth_rustle"}
# started together with another sound, so they wait this long (s) for it
LEAD = {"car_motor_start": 0.05, "horde_scream": 1.3}
# the moment (s) in the file at which the game wants something to happen
MOMENT = {"estate_fall": 2.40, "wire_snap": 0.045, "worm_lunge": 0.30, "worm_die": 1.75}
# separate ticks laid out on a circle: silence against tick is not a bad join
SPARSE = {"insect_skitter_loop", "chatter_teeth_loop", "heartbeat_loop", "heart_car_loop", "coyote_pant_loop", "rush_drums_loop"}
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


# Also check the decoded seams as they cross the listener at each pitch limit.
PITCH_LIMITS = {"tins_roll_loop": (7, 15), "tins_whistle_loop": (6, 18),
                "moth_loop": (5, 15), "moth_dust_loop": (5, 15), "fan_loop": (5, 15), "flood_loop": (5, 15)}


def pitched_seams(x, name, rates):
    from scipy.signal import resample_poly
    for rate in rates:
        y = resample_poly(x, 10, rate, padtype="wrap")
        label = f"{name} at {rate/10:g}x"
        seam_report(y, label, "sfx")
        if "-v" in sys.argv:
            print("  %-36s %.2f RMS sample differences" % (label, abs(y[-1]-y[0]) / np.std(np.diff(y))))


# A sample peak in the first 10 ms can be just a click. Check that the body
# arrives with it. Short blows can decay and a string of catches can have gaps.
BLOWS = {"tins_topple", "tins_join", "tins_open", "tins_squeeze", "tins_hit", "tins_off",
         "tins_burst", "tins_spit", "tins_splat", "tins_tear", "tins_finale",
         "moth_hit", "moth_lands", "table_jolt", "press_slam", "wire_blast"}


def rms40(x):
    """dB relative to the strongest complete 40 ms window, stepping one sample."""
    n = round(.04 * dsp.SR)
    energy = np.cumsum(np.r_[0., x.astype(np.float64) ** 2])
    power = (energy[n:] - energy[:-n]) / n
    db = 10 * np.log10(power + 1e-14)
    return db - db.max()


def body_report(k, base, x):
    def at(ms):
        # The window centred at 20 ms starts at sample zero.
        return round((ms - 20) * dsp.SR / 1000)

    a = rms40(x)
    if "-v" in sys.argv:
        # Match the review's 10 ms grid for display. Test between steps too.
        grid = a[::round(.010 * dsp.SR)]
        grid = grid - grid.max()
        times = (20, 40, 60, 80, 100, 120, 170, 220, 320)
        row = " ".join(str(round(grid[(t-20)//10])) for t in times if at(t) < len(a))
        print(f"  {base:26s} RMS40 dB @ 20/40/60/80/100/120/170/220/320 ms: {row}")
    if k not in WARNINGS and k not in BLOWS:
        return
    # The saucer relay is deliberately separate from the light locking on.
    follow = a[at(140):at(220)+1].max() if k == "saucer_lock" else a[at(60)]
    if a[0] - follow > 6:
        fault(base, "first 40 ms stand %.1f dB above the body" % (a[0] - follow))
    if k == "moth_beat":
        # A sharp paper crack must not disguise a late rush of air.
        for band, level in (("full", a), ("below 280 Hz", rms40(dsp.lp(x, 280, 4)))):
            peak = 20 + np.argmax(level) * 1000 / dsp.SR
            early = level[at(40)]
            floor = level[at(40):at(250)+1].min()
            if early < -3 or floor < -6 or peak >= 120:
                fault(base, f"{band} RMS40 at 40 ms {early:.1f} dB, low to 250 ms {floor:.1f} dB, peak {peak:.1f} ms")
    if k in {"moth_wind_up", "tins_hiss"}:
        gap = a[0] - a[at(40):at(140)+1].min()
        if gap > 3:
            fault(base, "opening tick %.1f dB above the following 100 ms" % gap)
    if k in {"acid_line", "tins_wind", "tins_hiss", "moth_shake"}:
        # Preserve the measured dips of the accepted sweep, winding and tremolo.
        limit = {"acid_line_3.wav": 6.5, "tins_wind_1.wav": 8, "moth_shake_1.wav": 9}.get(base, 6)
        floor = a[:at(300)+1].min()
        if floor < -limit:
            fault(base, f"RMS40 drops to {floor:.1f} dB by 300 ms (limit -{limit} dB)")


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
            if k == "happy_tune":
                if sr != 44100 or x.shape != (30*sr, 2) or info.subtype != "PCM_16" or not v["loop"]:
                    fault(base, "expected 30 s stereo PCM for loop2d")
                elif (np.max(abs(x[:int(.02*sr)])) < .05 or np.max(abs(x[-100:])) > .001
                      or abs(dsp.loud_mean(x)+v["db"]+16) > .5 or np.max(abs(x)) >= .97):
                    fault(base, "check downbeat, release, loudness and peak")
                continue
            if sr != 44100 or info.channels != 1:
                fault(base, "format %d Hz %d ch" % (sr, info.channels))
            pk = float(np.max(np.abs(x)))
            if k in TIMED:
                if len(x) != round(sr * TIMED[k]) or v["pitch_var"] != 0:
                    fault(base, "expected %.3f s at fixed pitch" % TIMED[k])
                elif sr == dsp.SR and x.ndim == 1:
                    body_report(k, base, x)
                if k in WARNINGS and np.argmax(abs(x)) >= sr * .01:
                    fault(base, "warning peak outside the first 10 ms")
            if pk > 10 ** (-0.3 / 20) and not v["loop"]:
                fault(base, "peak %.2f dBFS" % dsp.peak_db(x))
            if abs(float(np.mean(x))) > 0.004:
                fault(base, "dc %.4f" % np.mean(x))
            if v["loop"]:
                loops += 1
                if info.subtype != "VORBIS":
                    fault(base, "not vorbis")
                r = seam_report(x, base, "sfx")
                if k in PITCH_LIMITS:
                    pitched_seams(x, base, PITCH_LIMITS[k])
                if "-v" in sys.argv:
                    print("  %-26s jump %.2f  step %.1f (lim %.1f)  hf %+.0f" % ((base,) + r))
                continue
            if info.subtype != "PCM_16":
                fault(base, info.subtype)
            env = np.abs(x)
            first = int(np.argmax(env > pk * 10 ** (-26 / 20))) - int(LEAD.get(k, 0) * sr)
            if first > (0.10 if k == "sneeze_gale" else 0.06 if k in SOFT else 0.02) * sr and k not in SLOW:
                fault(base, "starts after %.0f ms" % (1000 * first / sr))
            if first < 0:
                fault(base, "starts %.0f ms too early" % (-1000 * first / sr))
            if k in MOMENT:
                a = max(0, int((MOMENT[k] - 0.10) * sr))
                part = dsp.env_db(x, 1.0)[a:a + int(0.20 * sr)]
                when = (a + int(np.argmax(part > np.max(part) - 3))) / sr
                if abs(when - MOMENT[k]) > 0.007:
                    fault(base, "its moment is at %.3f s, not %.3f" % (when, MOMENT[k]))
                if "-v" in sys.argv:
                    print("  %-26s moment at %.4f s, asked for %.3f" % (base, when, MOMENT[k]))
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
    for k in ("amb_desert", "amb_alien_night", "amb_floor", "amb_room",
              "amb_shelter", "amb_sublevel", "amb_skirting"):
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


def voice():
    """Dale and the Landlord: every line there, right text, right length, same loudness, nothing cut off, understood by the
    recogniser, and marked with whose voice it is."""
    import make_voice as mv
    f = os.path.join(J, "voice.json")
    js = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    lines = json.load(open(mv.LINES, encoding="utf-8"))
    state = json.load(open(mv.STATE, encoding="utf-8")) if os.path.exists(mv.STATE) else {}
    n = total = secs = 0
    lo, hi, worst = 99.0, -99.0, 1.0
    for e, ls in lines.items():
        have = {o["text"]: o for o in js.get(e, [])}
        for i, t in enumerate(ls):
            id = "%s_%d" % (e, i + 1)
            o = have.get(t)
            if not o:
                fault(id, "not made yet: " + t)
                continue
            p = os.path.join(A, "voice", o["file"])
            if not os.path.exists(p):
                fault(id, "file missing")
                continue
            n += 1
            total += os.path.getsize(p)
            x, sr = sf.read(p, dtype="float32", always_2d=True)
            if sr != 44100 or x.shape[1] != 1:
                fault(id, "format")
            x = x[:, 0].astype(np.float64)
            secs += len(x) / sr
            if abs(o["secs"] - len(x) / sr) > 0.01:
                fault(id, "secs %.2f but the file is %.2f s" % (o["secs"], len(x) / sr))
            l = mv.active(x)
            lo, hi = min(lo, l), max(hi, l)
            dustin = e.startswith("dv_")
            if dustin and (not 1 <= len(x) / sr <= 4 or np.abs(x[:441]).max() > 0.01):
                fault(id, "Dustin duration or onset")
            if abs(l - (-15.0 if dustin else mv.LL["lufs"] if mv.landlord(e) else mv.LUFS)) > 0.8:
                fault(id, "%.1f LUFS" % l)
            if np.abs(x).max() > 0.95:
                fault(id, "peak %.2f" % np.abs(x).max())
            if np.abs(x[-441:]).max() > 0.01:
                fault(id, "cut off at the end")
            if (o.get("who") == "landlord") != mv.landlord(e) or (o.get("who") == "dustin") != dustin:
                fault(id, "who: %s" % o.get("who"))
            s = state.get(id, {})
            worst = min(worst, s.get("alike", 0))
            if s.get("alike", 0) < mv.PASS:
                fault(id, "recogniser heard: %s   for: %s" % (s.get("heard"), t))
            # talking speed: something is wrong with a line that is far too short or long for its words
            # Dustin has only a short lead and tail, without the PA effects.
            q = (len(x) / sr - (0.08 if dustin else 0.7)) / max(1, len(t))
            if not 0.035 < q < 0.21:
                fault(id, "%.2f s for %d letters" % (len(x) / sr, len(t)))
    for e in js:
        if e not in lines:
            fault(e, "in voice.json but no longer in dale_lines.json")
    print("voice: %d of %d lines, %d events, %.0f s, %.1f MB, %.1f to %.1f LUFS, worst recognised %.2f" % (n, sum(map(len, lines.values())), len(js), secs, total / 1e6, lo, hi, worst))


def on_beat(k, e, m):
    """The last boss moves to the beat: is the json true? Bars, loop points, and every kick against the grid."""
    import grid
    P = 60 / e["bpm"]
    B = P * e["beats_per_bar"]
    first = e["first_beat"]
    bars = (e["loop_end"] - first) / B
    if abs(bars - round(bars)) * B > 0.0005:
        fault(k, "loop_end is %.4f bars after the first beat" % bars)
    ls = (e["loop_start"] - first) / B
    if abs(ls - round(ls)) * B > 0.0005:
        fault(k, "loop_start is %.4f bars after the first beat" % ls)
    at = [b for b, _ in e["sections"]]
    if at[0] != 1 or at != sorted(set(at)) or at[-1] > round(bars) or {n for _, n in e["sections"]} - {"intro", "build", "drop", "break", "outro"}:
        fault(k, "sections wrong: %s" % e["sections"])
    if len(e["kicks"]) != round(bars) * e["beats_per_bar"]:
        fault(k, "kicks has %d letters for %d bars" % (len(e["kicks"]), round(bars)))
    for x, y, t in e.get("words", []):
        if not (0 <= x < y <= e["loop_end"] + 0.05 and t.strip()):
            fault(k, "words wrong: %s" % [x, y, t])
    i = np.array([j for j, c in enumerate(e["kicks"]) if c == "x"])
    text = "%.2f bpm, %d bars, loop from bar %d, %d kicks" % (e["bpm"], round(bars), round(ls) + 1, len(i))
    for band in ("attack", "body"):
        lag, q, tpl = grid.fit(grid.curve(m, band), first + i * P)
        ok = (q > 0.85) & np.isfinite(lag)
        if ok.sum() < 12:
            continue
        start = grid.start(tpl)
        off = lag[ok] + (start if band == "attack" else 0)
        drift = np.polyfit(i[ok], lag[ok], 1)[0] * len(e["kicks"])
        text += "; %s of %d kicks: %s%.2f ms rms, worst %.2f, drift %.2f ms" % (band, ok.sum(), "start %.1f ms after the grid, " % start if band == "attack" else "", lag[ok].std(), np.abs(lag[ok]).max(), drift)
        if band == "attack" and (np.abs(off).max() > 5 or abs(drift) > 2):
            fault(k, "kicks up to %.1f ms off the grid" % np.abs(off).max())
    return text


def contrast(k, e, x):
    """The last boss is as loud as a club, but only in the drops: these at -9.5 LUFS, the pauses at least 8 dB below,
    nothing above -1 dB between the samples."""
    import music_lab as lab
    B = 60 / e["bpm"] * e["beats_per_bar"] * 44100
    ends = [b for b, _ in e["sections"][1:]] + [int(round(len(x) / B)) + 1]
    lv = {}
    for name in ("drop", "break"):
        y = [x[int((a - 1) * B): int((b - 1) * B)] for (a, n), b in zip(e["sections"], ends) if n == name]
        lv[name] = lab.lufs(np.concatenate(y))[0]
    tp = dsp.true_peak_db(x)
    if abs(lv["drop"] + 9.5) > 0.5:
        fault(k, "drops at %.1f LUFS" % lv["drop"])
    if lv["drop"] - lv["break"] < 8:
        fault(k, "breaks only %.1f dB below the drops" % (lv["drop"] - lv["break"]))
    if tp > -0.95:
        fault(k, "true peak %.2f dB" % tp)
    return "drops %.1f LUFS, breaks %.1f LUFS, true peak %.2f dB" % (lv["drop"], lv["break"], tp)


def on_bell(m, bell):
    """Where the clear hit closest to `bell` really starts, and how much louder the second after it is."""
    import music_lab as lab
    a = int((bell - 1.0) * dsp.SR)
    o = np.convolve(lab.onsets(m[a: a + 2 * dsp.SR]), np.ones(8), "full")      # everything that starts within 8 ms counts together
    o = o[700:1300]
    i = np.nonzero(o > 0.45 * o.max())[0]                                  # a fill before it may be as hard: the clear hit closest to the bell
    near = i[np.argmin(np.abs(i - 309))]
    i = 700 + max(0, near - 12) + int(np.argmax(o[max(0, near - 12): near + 13]))
    lv = [10 * np.log10(np.mean(v ** 2) + 1e-9) for v in (m[a: a + dsp.SR], m[a + dsp.SR: a + 2 * dsp.SR])]
    return bell - 1.0 + (i - 7) * 44 / dsp.SR, lv[1] - lv[0]


MUSIC = "menu act1 boss1 act2 boss2 act3 boss3 shop brawl victory defeat".split()


def music_tone(x, sr=dsp.SR):
    """Band shares and the change in approximate K-weighted energy on a speaker starting at 200 Hz."""
    from scipy import fft
    n = fft.next_fast_len(max(len(x), sr), real=True)
    power = np.zeros(n // 2 + 1)
    for ch in x.T:  # Sum channel energies so wide sounds count too.
        power += np.abs(fft.rfft(ch, n)) ** 2
    power[0] *= .5
    if n % 2 == 0:
        power[-1] *= .5

    # Pool into 1 Hz bins before weighting. Frequencies above 8 kHz still count towards the total.
    p = np.add.reduceat(power, np.ceil(np.arange(sr // 2) * n / sr).astype(int))
    bands = np.add.reduceat(p, [0, 60, 120, 250, 500, 1000, 2000, 4000, 8000])[:-1]
    shares = 10 * np.log10((bands + 1e-20) / (p.sum() + 1e-20))

    # Ungated estimate for the speaker comparison, separate from the LUFS check.
    # A two-pole high-pass at 38 Hz and a roughly +4 dB high shelf at 1.5 kHz.
    f = np.arange(len(p)) + .5
    weighted = p / (1 + (38 / f) ** 4) * (1 + 1.5 / (1 + (1500 / f) ** 4))
    delta = 10 * np.log10((weighted[200:].sum() + 1e-20) / (weighted.sum() + 1e-20))
    return shares, delta


def music_tone_table(rows):
    print("Music tone, loops only (whole track for one-shots). Band energy shares in dB.")
    print("HP200 is the change in approximate K-weighted level with everything below 200 Hz removed.")
    print("  %-12s %7s %7s %7s %7s %7s %7s %7s %7s %8s" %
          ("track", "0-60", "60-120", "120-250", "250-500", "500-1k", "1k-2k", "2k-4k", "4k-8k", "HP200"))
    for k, licence, bands, delta in rows:
        old = k in ("down", "down_boss", "boss3", "boss3_fast", "dustin_1", "dustin_2", "dustin_3")
        warn = licence == "own work" and not old and delta < -9.5
        print("  %-12s %s %8.1f%s" % (k, " ".join("%7.1f" % b for b in bands), delta,
                                     "  WARNING loses more than 9.5 dB" if warn else ""))


def music():
    """Loudness, format, and what happens when the player jumps from the end back to loop_start."""
    import music_lab as lab
    f = os.path.join(J, "music.json")
    js = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    total = 0
    tones = []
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
        if "sections" in e:
            boss = contrast(k, e, x)
        elif abs(i + e["db"] + 16) > 0.5:
            fault(k, "%.1f LUFS with its db" % (i + e["db"]))
        if pk + max(e["db"], 0) > -0.3:
            fault(k, "peak %.1f" % pk)
        if abs(e["loop_end"] - len(x) / sr) > 0.001:
            fault(k, "loop_end %.4f but the file ends at %.4f" % (e["loop_end"], len(x) / sr))
        m = x.mean(axis=1).astype(np.float64)
        n = int(0.1 * sr)
        r = 20 * np.log10(np.sqrt(np.mean(m[: len(m) // n * n].reshape(-1, n) ** 2, axis=1)) + 1e-9)
        first = float(np.nonzero(r > r.max() - 40)[0][0] * 0.1)
        if first > (e.get("bell", 1.0) - 0.6 if "bell" in e else 0.4):     # before the bell the room may hold its breath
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
            if abs(lev[1] - lev[0]) > 4 and "sections" not in e:      # from a drop into a break it is meant to
                fault(k, "level changes by %.1f dB over the join" % (lev[1] - lev[0]))
        else:
            s = 0
            text = "plays once, last 50 ms at %.0f dB" % (20 * np.log10(np.sqrt(np.mean(m[-2205:] ** 2)) + 1e-9))
            if np.abs(m[-441:]).max() > 0.004:
                fault(k, "cut off at the end")
        if len(low) and low[0] * 0.1 > 1 and low[0] < len(r) - 15:
            text += "  (silent at %.1f s)" % (low[0] * 0.1)
        print("  %-9s %6.1f s  %.1f LUFS  range %4.1f  peak %5.1f  %s" % (k, len(x) / sr, i, lra, pk, text), flush=True)
        if "bell" in e:
            t, up = on_bell(m, e["bell"])
            print("            the band comes in at %.3f s, %+.1f dB against the second before" % (t, up), flush=True)
            if abs(t - e["bell"]) > 0.012:
                fault(k, "the band misses the bell by %.0f ms" % (1000 * (t - e["bell"])))
        if "sections" in e:
            print("            " + boss, flush=True)
            print("            " + on_beat(k, e, m), flush=True)
        elif k.startswith("boss3"):
            fault(k, "the game needs its beat, there is none in the json")
        tones.append((k, e.get("licence"), *music_tone(x[s:], sr)))
    music_tone_table(tones)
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
