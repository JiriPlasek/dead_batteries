extends Node
## His music in two parts, in numbers: does the second one begin on a bar line, at the same moment for everybody, and is he
## back to what everybody gets when there is none? If his own are not there, two other pieces stand in for them, in memory only.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 300 tools/dev/score.gd
## GUARDS enemies/landlord_score.gd audio/sfx.gd :: -t 300
const Score := preload("res://enemies/landlord_score.gd")

var bad := 0
var real: Array[Dictionary] = []       ## His own, if they are there.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(3)
	Net.by_steps = true
	for id in Score.IDS:
		real.append(Sfx.music_info(id))
	print("his own pieces: ", "there" if Score.available() else "still being made")
	_lines()
	# One piece only, and none: nothing of that may stop the fight.
	for id in Score.IDS:
		Sfx._music_defs.erase(id)
	var boss := await _fight()
	_ok(not boss.has_a_score() and boss._score == null and Sfx._music_id == "boss2", "without his pieces: %s" % Sfx._music_id)
	_put_on(0, "dustin_1")
	boss = await _fight()
	await _drop(boss)
	await _secs(4.0)
	_ok(Sfx._music_id == "landlord_1" and boss._score.part == 0, "with the first one only it goes on: %s" % Sfx._music_id)
	_put_on(1, "dustin_2")
	var bar: float = 240.0 / float(Sfx.music_info(Score.IDS[0])["bpm"])
	for i in 3:
		boss = await _fight()
		await _secs(randf_range(0.5, 9.0))
		_ok(Sfx._music_id == "landlord_1" and boss._score.part == 0 and absf(boss._score.started - Game.run.starts) < 0.001, "in the air: %s, since the fight began" % Sfx._music_id)
		await _drop(boss)
		var fell := boss.move.t0
		_ok(boss._score.change >= fell and boss._score.change < fell + bar + 0.01, "he lets go, and the next bar is %.2f s later (they are %.2f s long)" % [boss._score.change - fell, bar])
		var at := boss._score.change
		while boss._score.part == 0 and Net.now() < at + 1.0:
			await get_tree().process_frame
		_ok(Sfx._music_id == "landlord_2" and absf(Net.now() - at) < 0.05 and boss._score.started == at, "then it is %s, %.3f s after the line" % [Sfx._music_id, Net.now() - at])
		# Somebody who sits down at any time from here on or before.
		var off := 0.0
		for k in 200:
			var s := Score.new()
			var now := Game.run.starts + randf() * 200.0
			s.begin(Game.run.starts, now, fell if now >= fell else INF)
			if now < fell:
				s.drop(fell)
			s.tick(maxf(now, at + randf() * 30.0))
			off = maxf(off, absf(s.started - at) + absf(s.part - 1))
		_ok(off == 0.0, "the same moment for two hundred people who come in whenever they like")
	_ok(boss._score != null, "he has it until he dies")
	boss.hp = 0.0
	boss._check()
	await _secs(0.3)
	_ok(boss.dead and boss._score == null and Sfx._music_id == "", "then there is silence")
	await _secs(9.0)
	_ok(Sfx._music_id != "landlord_1" and Sfx._music_id != "landlord_2", "and it does not come back: '%s'" % Sfx._music_id)
	for i in 2:
		if real[i].is_empty():
			Sfx._music_defs.erase(Score.IDS[i])
		else:
			Sfx._music_defs[Score.IDS[i]] = real[i]
	print("SCORE ", "%d PROBLEMS" % bad if bad else "all good")
	get_tree().quit(1 if bad else 0)


func _ok(yes: bool, what: String) -> void:
	print("   ok  " if yes else "   BAD ", what)
	bad += 0 if yes else 1


func _secs(s: float) -> void:
	for i in roundi(s * 120.0):
		await get_tree().physics_frame


func _put_on(i: int, instead: String) -> void:
	Sfx._music_defs[Score.IDS[i]] = (Sfx._music_defs[instead] as Dictionary).duplicate(true) if real[i].is_empty() else real[i]


## Against counting bars one by one through the whole piece and its loop.
func _lines() -> void:
	var off := 0.0
	var late := 0.0
	for k in 400:
		var bpm := randf_range(70.0, 190.0)
		var bar := 240.0 / bpm
		var first := randf_range(0.0, 1.0) if k % 2 else 0.0
		var j := {"bpm": bpm, "beats_per_bar": 4, "first_beat": first, "loop_start": first + bar * (2 + randi() % 8), "loop_end": first + bar * (20 + randi() % 60)}
		if k % 3 == 0:
			j.erase("beats_per_bar")
			j.erase("first_beat")
			j["loop_start"] = bar * 4
			j["loop_end"] = bar * 40
			first = 0.0
		var from := randf_range(100.0, 2000.0)
		var at := from + randf_range(0.0, 300.0)
		var got := Score.next_bar(j, from, at)
		var p := Sfx.loop_position(j, got - from)
		var bars := (p - first) / bar
		off = maxf(off, absf(bars - roundf(bars)) * bar)
		late = maxf(late, (got - at) / bar)
		if got < at - 0.0001:
			late = INF
	_ok(off < 0.003 and late < 1.01, "the next bar is always a bar line (%.4f s off) and never more than one bar away (%.2f)" % [off, late])


## From the beginning, up to where he can be fought.
func _fight() -> Landlord:
	if Game.run.phase != Run.P.IDLE:
		Game.main.go_home("")
		await _secs(0.5)
	Game.run.set_physics_process(true)
	Net.host(false)
	Net.add_bot()
	Game.run.start(1)
	await _secs(1.5)
	Game.driver.car = null
	Game.horde.calm = true
	Game.horde.wipe()
	Game.run._go(Run.P.RISE, 7, 0.05)
	while Game.run.phase != Run.P.BOSS:
		await get_tree().physics_frame
	var boss := Game.boss as Landlord
	boss._free = INF
	boss._pest = INF
	Game.run.set_physics_process(false)
	await _secs(0.2)
	Game.run.set_physics_process(false)
	return boss


func _drop(boss: Landlord) -> void:
	while boss.move.kind != "fall":
		for c: Car in Game.cars.all.values():
			c.hp = c.full_hp()
			c.battery = 100.0
		boss._come_down()
		boss._free = INF
		await _secs(0.2)
		while boss.move.kind in ["glide", "gas", "mail"] and boss._since(Net.now()) < boss.move.secs:
			await get_tree().physics_frame
