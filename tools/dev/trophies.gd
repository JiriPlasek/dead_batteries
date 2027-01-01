extends Node
## Somebody has won. What that leaves behind in the room, seen from where people will see it, and what it costs.
##   tools/dev/run.sh -t 170 -r 1920x1080 tools/dev/trophies.gd --by-hand [--won=norm,worse] [--views=main,lobby,near,...] [--foil=desert,area,floor]
##   [--name="Damp Tracey"] [--car=repo] [--people=4] [--cost] [--at=norm:0.6:3.59:20;worse:...]
## Views: main and lobby with the menu over them, bare_main and bare_lobby without it, near, plate (near_worse, plate_worse), and the
## cameras of a fight: fight_left, fight_right, fight_low, fight_table. held, held_worse: a free one where the winner stands for the
## photograph, in the light of that moment, with the cup's reflections (--level=9). --cost: milliseconds with and without them. --at: tries other places. --later: wins it in front
## of everybody instead of before the start, and tells how long the room stood still for it. --full: goes through the real loading
## screen and says whether the graphics card still has to learn anything when they are first seen (--won= for the same without them).
## Nothing of this is saved: a test run never writes the profile.
const OUT := "../shots/dev/trophy_%s%s.jpg"
const LEARNED: Array[int] = [Performance.PIPELINE_COMPILATIONS_CANVAS, Performance.PIPELINE_COMPILATIONS_MESH, Performance.PIPELINE_COMPILATIONS_SURFACE,
	Performance.PIPELINE_COMPILATIONS_DRAW, Performance.PIPELINE_COMPILATIONS_SPECIALIZATION]


func _ready() -> void:
	if App.has("full"):
		await _start()
		get_tree().quit()
		return
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	var m := Game.main
	var out := ProjectSettings.globalize_path("res://").path_join(OUT).simplify_path()
	m.arena.open(0)
	m.crew.open_shop()
	Profile.data["name"] = App.opt("name", "Damp Tracey")
	if not App.has("later"):
		_win()
	var t0 := Time.get_ticks_usec()
	m.room.build()
	print("room built in %.0f ms, %d of them in it, their files %s" % [(Time.get_ticks_usec() - t0) / 1000.0, m.room.trophies.all.size(), "read" if ResourceLoader.has_cached(Trophies.MODEL) or ResourceLoader.has_cached(Trophies.BALL) else "not touched"])
	if App.has("later"):
		m.room.enter()
		await _later()
	for a in App.opt("at").split(";", false):
		var q := a.split(":")
		var t: Node3D = m.room.trophies.all.get(q[0])
		if t:
			t.position = Vector3(float(q[1]), Room.RIM_Y, float(q[2]))
			t.rotation.y = PI + deg_to_rad(float(q[3]))
	for foil in App.opt("foil", "desert").split(","):
		for v in App.opt("views", "main,lobby").split(","):
			await _look(v)
			var lamp := Room.lamp_for(foil)
			m.room.table_lamp(lamp[0], lamp[1])
			await get_tree().create_timer(2.4, true, false, true).timeout
			while not m.room.cam.free and not m.room.cam.there():
				await get_tree().process_frame
			for i in 12:
				await get_tree().process_frame
			await App.shot(out % [v, "" if foil == "desert" else "_" + foil])
			if App.has("cost"):
				await _cost(v)
	get_tree().quit()


func _start() -> void:
	Profile.data["name"] = App.opt("name", "Damp Tracey")
	if not App.has("later"):
		_win()
	var m := Game.main
	while not m.menu.visible:
		await get_tree().process_frame
	print("menu after %d ms, %d of them there, the card has learned %d things" % [Time.get_ticks_msec(), m.room.trophies.all.size(), _learned()])
	if App.has("later"):
		await _later()
	for v in App.opt("views", "main,lobby").split(","):
		var was := _learned()
		await _look(v)
		var worst := 0.0
		for i in 180:
			var t0 := Time.get_ticks_usec()
			await get_tree().process_frame
			worst = maxf(worst, (Time.get_ticks_usec() - t0) / 1000.0)
		print("%s: %d more, longest picture %.1f ms" % [v, _learned() - was, worst])


## Won while everybody is looking at the room.
func _later() -> void:
	for i in 90:
		await get_tree().process_frame
	_win()
	var was := _learned()
	var rack := Game.room.trophies
	var t0 := Time.get_ticks_usec()
	rack.refresh()
	print("the call took %.1f ms" % ((Time.get_ticks_usec() - t0) / 1000.0))
	var since := t0
	var there := 0
	var longest: PackedFloat32Array = [0.0, 0.0]
	while there < 30:
		var t := Time.get_ticks_usec()
		await get_tree().process_frame
		var i := mini(there, 1)
		longest[i] = maxf(longest[i], (Time.get_ticks_usec() - t) / 1000.0)
		if rack.all.size() == App.opt("won", "norm,worse").split(",", false).size():
			if there == 0:
				print("there after %.0f ms" % ((Time.get_ticks_usec() - since) / 1000.0))
			there += 1
	print("longest picture until then %.1f ms, in the 30 after it %.1f ms; %d things learned" % [longest[0], longest[1], _learned() - was])


func _learned() -> int:
	var n := 0
	for k: Performance.Monitor in LEARNED:
		n += int(Performance.get_monitor(k))
	return n


func _win() -> void:
	for id in App.opt("won", "norm,worse").split(",", false):
		var d := Career.of(id)
		d["runs"] = 19
		d["wins"] = 1
		d["fast"] = 2454
		if App.has("car") or App.has("people"):
			d["first"] = {"name": str(Profile.data["name"]), "car": App.opt("car"), "people": int(App.opt("people", "1")), "secs": 2454.0, "date": "2027-01-02"}


func _look(v: String) -> void:
	var m := Game.main
	match v:
		"main", "bare_main":
			if not Net.players.is_empty():
				Net.leave()
			m.menu.open(Menu.V.MAIN)
		"lobby", "bare_lobby":
			if Net.players.is_empty():
				Net.host(false)
				Net.online = false
				for i in int(App.opt("bots", "4")):
					Net.add_bot()
			m.menu.open(Menu.V.LOBBY)
		"held", "held_worse":
			m.room.enter()
			m.menu.close()
			var id := "worse" if v.ends_with("worse") else "norm"
			var f := Trophies.figure(id, Career.plate(id))
			m.room.add_child(f)
			f.global_position = Finale.SPOT + Vector3(0.0, 1.70, 0.0)
			f.rotation = Vector3(0.10, PI + 0.25, 0.06)
			m.room.dim(1, 0.55)
			m.room.dim(2, 0.40)
			var metal: ShaderMaterial = f.get_meta("metal")
			metal.set_shader_parameter("t_room", load(Finale.BALL))
			metal.set_shader_parameter("level", float(App.opt("level", "9")))
			m.room.cam.free = true
			m.room.cam.aim(f.global_position + Vector3(0.05, 0.14, 0.62), f.global_position + Vector3.UP * 0.10, 30.0)
			get_tree().create_timer(3.5).timeout.connect(f.queue_free)
		_:
			m.room.enter()
			m.menu.close()
			if v.begins_with("near") or v.begins_with("plate"):
				# One of them, from so many centimetres away: near, near_worse, plate, plate_worse.
				var t: Node3D = m.room.trophies.all[v.get_slice("_", 1) if v.contains("_") else m.room.trophies.all.keys()[0]]
				var ahead := -t.global_basis.z
				var mid := t.global_position + Vector3.UP * (0.10 if v.begins_with("near") else 0.03)
				m.room.cam.free = true
				m.room.cam.aim(mid + ahead * (0.55 if v.begins_with("near") else 0.20) + Vector3.UP * (0.10 if v.begins_with("near") else 0.03), mid, 30.0)
			else:
				m.room.cam.go(m.room.view(v), 0.0)
	m.menu.modulate.a = 0.0 if v.begins_with("bare_") else 1.0


func _cost(v: String) -> void:
	var vp := get_viewport().get_viewport_rid()
	var got: Array[PackedFloat32Array] = [[], []]
	var draws: Array[int] = [0, 0]
	# Turn and turn about, so that whatever else the computer is doing falls on both.
	for k in 12:
		for on in 2:
			Game.room.trophies.visible = on == 1
			for i in 12:
				await get_tree().process_frame
			for i in 20:
				await get_tree().process_frame
				got[on].append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
			draws[on] = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	got[0].sort()
	got[1].sort()
	print("%s: %.2f ms on the card without, %.2f ms with them (the middle of %d pictures); %d and %d draws" % [v, got[0][got[0].size() / 2], got[1][got[1].size() / 2], got[0].size(), draws[0], draws[1]])
