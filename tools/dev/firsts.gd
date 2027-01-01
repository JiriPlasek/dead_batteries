extends Node
## What makes the picture stand still the first time it happens? Does everything there is once, one thing after the other,
## right after a cold start, and writes down what the graphics card had to learn for it and how long that took.
## Whatever shows up here with "canvas", "surface" or "draw" belongs into Main.warm_up.
##   DEV_DATA=<folder with nothing but the shipped shader_cache> tools/dev/run.sh -t 1500 -r 1920x1080 tools/dev/firsts.gd --full [--acts=0,1] [--only=guns,boss]
##   Parts: place, car, guns, specials, items, foes, deaths, loot, rush, down, shop, boss, spoils, end, board
##   --who also names what was there to be seen for the first time (slower, so the times are worth less).
const WHAT: Array[String] = ["canvas", "mesh", "surface", "draw", "special"]
const MON: Array[int] = [Performance.PIPELINE_COMPILATIONS_CANVAS, Performance.PIPELINE_COMPILATIONS_MESH, Performance.PIPELINE_COMPILATIONS_SURFACE,
	Performance.PIPELINE_COMPILATIONS_DRAW, Performance.PIPELINE_COMPILATIONS_SPECIALIZATION]
const EARL: Array[String] = ["stomp", "kick", "punch", "lasso", "gun", "flick", "hat", "laugh"]
const LANDLORD: Array[String] = ["gas", "inspect", "carousel", "beam", "stamp", "mail", "doors", "shake"]

var me: Car
var _fire := false
var _t := 0
var _worst := 0.0
var _own := 0.0                        ## How much of the worst picture went by before anything was drawn: scripts, files, physics.
var _drawn := 0
var _over := 0.0
var _was: Array[int] = [0, 0, 0, 0, 0]
var _tex := 0
var _what := ""
var _bad := 0
var _lost := 0.0
var _only: PackedStringArray
var _who := false
var _known := {}                       ## Shader and form of mesh: has been there before.
var _keys := {}                        ## Material: its key.
var _new: Array[String] = []
var _look_in := 0
var _then := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = -1000
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 120
	_only = App.opt("only", "").split(",", false)
	_who = App.has("who")
	while not Game.main.menu.visible:
		if _who:
			_look_round()
		await get_tree().process_frame
	_new.clear()
	print("menu after %d ms, pipelines %s" % [Time.get_ticks_msec(), _count()])
	_t = Time.get_ticks_usec()
	RenderingServer.frame_pre_draw.connect(func() -> void: _drawn = Time.get_ticks_usec())
	Net.host(false)
	var acts := App.opt("acts", "0,1").split(",")
	for i in acts.size():
		await _act(int(acts[i]), i == 0)
	if _part("board"):
		await _board()
	print("FIRSTS %d things made it stand still, %.0f ms altogether; pipelines %s" % [_bad, _lost, _count()])
	get_tree().quit()


func _count() -> Array[int]:
	var out: Array[int] = []
	for m in MON:
		out.append(int(Performance.get_monitor(m as Performance.Monitor)))
	return out


func _tex_mb() -> int:
	return int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576)


## Everything that can be seen right now, by what it needs a shader for.
func _look_round() -> void:
	var todo: Array[Node] = [get_tree().root]
	while not todo.is_empty():
		var n: Node = todo.pop_back()
		var g := n as GeometryInstance3D
		if n is Node3D and not (n as Node3D).visible:
			continue
		todo.append_array(n.get_children())
		if g == null:
			continue
		var mesh: Mesh = null
		var over := g.material_override
		if g is MeshInstance3D:
			mesh = (g as MeshInstance3D).mesh
		elif g is MultiMeshInstance3D and (g as MultiMeshInstance3D).multimesh:
			mesh = (g as MultiMeshInstance3D).multimesh.mesh
		elif g is GPUParticles3D:
			mesh = (g as GPUParticles3D).draw_pass_1
		if g is Label3D:
			var id := "label %s %s | %d" % [(g as Label3D).billboard, (g as Label3D).shaded, (g as Label3D).outline_size]
			if not _known.has(id):
				_known[id] = true
				_new.append("%s   (%s)" % [id, str(g.get_path()).right(90)])
			continue
		if mesh == null:
			_see(g, over, "no mesh")
			continue
		for i in mesh.get_surface_count():
			var m := over
			if m == null and g is MeshInstance3D:
				m = (g as MeshInstance3D).get_active_material(i)
			if m == null:
				m = mesh.surface_get_material(i)
			var form := 0
			if mesh is ArrayMesh:
				form = (mesh as ArrayMesh).surface_get_format(i) & 0xffffffff
			while m:
				_see(g, m, "%x%s%s" % [form, " shadow" if g.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF else "", " many" if g is MultiMeshInstance3D else ""])
				m = m.next_pass
			if g.material_overlay:
				_see(g, g.material_overlay, "%x over" % form)


func _see(g: GeometryInstance3D, m: Material, form: String) -> void:
	if m == null:
		return
	var id := m.get_instance_id()
	if not _keys.has(id):
		_keys[id] = _key(m)
	var k := str(_keys[id]) + " | " + form
	if not _known.has(k):
		_known[k] = true
		_new.append("%s   (%s)" % [k, str(g.get_path()).right(90)])


func _key(m: Material) -> String:
	if m is ShaderMaterial:
		var s := (m as ShaderMaterial).shader
		return "own " + (s.resource_path.get_file() if s and s.resource_path != "" else "made in code")
	var key := ""
	var d: Material = ORMMaterial3D.new() if m is ORMMaterial3D else StandardMaterial3D.new()
	for p in m.get_property_list():
		if int(p.type) in [TYPE_INT, TYPE_BOOL] and int(p.usage) & PROPERTY_USAGE_STORAGE and str(p.name) != "render_priority":
			var a: Variant = m.get(str(p.name))
			if a != d.get(str(p.name)):
				key += "%s=%s " % [p.name, a]
	return key + m.resource_path.get_file()


func _fight_now() -> String:
	var f := Game.fight
	var fx := f.fx
	var out := "phase %d, drops %d, bits %d, marks %d, stains %d, pools %d, xray %s, puffs %s" % [f.phase, fx._drops.size(), fx._bits.size(), fx._marks, fx._stains.size(), fx._pools.size(), f.xray._mesh, fx._puffs.emitting if fx._puffs else "-"]
	for x: Fighter in f.all.values():
		out += " | %s hp %.0f faded %.2f broken %s" % [x.who, x.hp, x.person.faded, ",".join(PackedStringArray(x.broken.keys()))]
	return out


func _process(_dt: float) -> void:
	_look_in -= 1
	if _who and _look_in <= 0:
		_look_in = 6
		_look_round()
	var now := Time.get_ticks_usec()
	var ms := (now - _t) / 1000.0
	_t = now
	var here := _fight_now() if _who and Game.fight and Game.fight.on() else ""
	if ms > 800.0 and _who:
		print("   %.0f ms: before %s\n            after  %s" % [ms, _then, here])
	_then = here
	if ms > _worst:
		_worst = ms
		_own = (_drawn - (now - ms * 1000.0)) / 1000.0
	if ms > 34.0:
		_over += ms
	if me and is_instance_valid(me) and me.alive:
		var f := Game.horde.nearest(me.global_position, 90.0)
		if f:
			me.control.aim = f.centre()
		else:
			me.control.aim = me.global_position - me.global_basis.z * 30.0 + Vector3.UP
		me.control.fire = _fire


## Does something, looks at it for a while, and says what it cost.
func _step(what: String, does: Callable, secs := 0.7) -> void:
	_was = _count()
	_tex = _tex_mb()
	_worst = 0.0
	_over = 0.0
	_what = what
	_new.clear()
	if does.is_valid():
		await does.call()
	var until := Time.get_ticks_msec() + int(secs * 1000.0)
	while Time.get_ticks_msec() < until:
		await get_tree().process_frame
	var c := _count()
	var learnt: Array[String] = []
	for i in 5:
		if c[i] != _was[i]:
			learnt.append("%s %d" % [WHAT[i], c[i] - _was[i]])
	var hard := c[0] - _was[0] + c[2] - _was[2] + c[3] - _was[3]
	if hard > 0 or _over > 0.0:
		_bad += 1
		_lost += _over
		print("%-28s worst %5.0f ms (%5.0f before drawing), %5.0f ms over  %-52s textures %+d MB%s" % [what, _worst, _own, _over, ", ".join(learnt), _tex_mb() - _tex, "   <-- learnt at the wrong time" if hard > 0 else ""])
		if hard > 0:
			for k in _new:
				print("        ", k)


func _part(what: String) -> bool:
	return _only.is_empty() or _only.has(what)


func _secs(s: float) -> void:
	await get_tree().create_timer(s, true, true).timeout


func _phase(p: int, at_most := 40.0) -> void:
	var until := Time.get_ticks_msec() + int(at_most * 1000.0)
	while Game.run.phase != p and Time.get_ticks_msec() < until:
		await get_tree().process_frame


func _front(d: float, side := 0.0) -> Vector3:
	var b := me.global_basis
	var f := Vector3(-b.z.x, 0, -b.z.z).normalized()
	return Game.arena.map.data.on_ground(me.global_position.x + f.x * d - f.z * side, me.global_position.z + f.z * d + f.x * side)


func _crowd(id: String, n: int, d := 14.0) -> void:
	for i in n:
		Game.horde.spawn(id, _front(d + i % 2 * 3.0, (i - n * 0.5) * 2.6), false)


func _reset(at := Vector3.INF) -> void:
	Game.horde.calm = true
	Game.horde.wipe()
	Game.shots.clear()
	_fire = false
	me = Game.my_car()
	me.control.clear()
	if not me.alive:
		Game.cars.revive(me.slot, 1.0)
	Game.cars.heal(me.slot, 9999.0)
	if at != Vector3.INF:
		me.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(at.x, at.z) + Vector3.UP * 0.8), Vector3.ZERO)
	Game.cam.follow(me)


func _act(act: int, first: bool) -> void:
	print("--- act %d" % (act + 1))
	var run := Game.run
	if first and act > 0:
		# As in a whole evening: built, and shown to the graphics card, while the act before it still stands. Or everything there is
		# in it turns up here as new.
		Game.arena.prepare(act, 25.0)
		while not Game.arena.prepared(act) and Time.get_ticks_msec() < 180000:
			await get_tree().process_frame
	if first:
		await _step("sit down, hands out", func() -> void:
			run.start(act)
			await _phase(Run.P.PLACE), 2.5)
	await _step("put the car down", func() -> void:
		if Game.placing.puts.has(Net.my_slot):
			Game.placing.puts[Net.my_slot].clicked = true
		await _phase(Run.P.INTRO), 2.0)
	while Game.my_car() == null:
		await get_tree().process_frame
	Game.driver.car = null
	me = Game.my_car()
	run.stage = act
	await _step("first wave begins", func() -> void: run._go(Run.P.WAVE, act * Run.WAVES, 99999.0), 1.5)
	var here := Vector3(-60, 0, -20) if act == 0 else Vector3(-60, 0, 60)
	_reset(here)
	await _secs(1.0)
	if _part("car"):
		await _car(here)
	if _part("guns") and act == 0:
		await _guns(here)
	if _part("specials") and act == 0:
		await _specials(here)
	if _part("items") and act == 0:
		await _items(here)
	if _part("foes"):
		await _foes(act, here)
	if _part("loot"):
		await _loot(here)
	if _part("rush"):
		_reset(here)
		await _step("a rush", func() -> void: run.rush.begin(_front(60.0)), 5.0)
		await _step("a rush is over", func() -> void: run.rush.over(100), 1.5)
	if _part("down"):
		_reset(here)
		await _step("my car goes down", func() -> void: Game.cars.hurt(me.slot, 9999.0, _front(5.0), "blast"), 2.0)
		await _step("and gets up", func() -> void: Game.cars.revive(me.slot, 0.5), 1.0)
	if _part("shop"):
		await _shop(act)
	if _part("boss"):
		await _boss(act, here)
	if _part("spoils"):
		await _spoils()
	else:
		await _step("the table changes", func() -> void:
			run._go(Run.P.SPOILS, run.wave, 5.0)
			await _secs(4.0)
			run.act_done()
			await _phase(Run.P.PLACE, 40.0), 2.0)


func _car(here: Vector3) -> void:
	_reset(here)
	var c := me.control
	await _step("full throttle", func() -> void: c.throttle = 1.0, 1.2)
	await _step("nitro", func() -> void:
		me.battery = 100.0
		c.boost = true, 0.8)
	c.boost = false
	await _step("drift", func() -> void:
		c.slide = true
		c.steer = 1.0, 0.9)
	c.slide = false
	c.steer = 0.0
	await _step("jump, flip, land", func() -> void:
		c.jump = true
		c.jump_pressed = true
		await _secs(0.2)
		c.pitch = -1.0
		c.jump_pressed = true, 1.6)
	c.clear()
	me.build.items["manhole"] = 1
	Game.cars.tell_build(me.slot)
	await _secs(0.3)
	await _step("slam", func() -> void:
		me.place(Transform3D(Basis.IDENTITY, me.global_position + Vector3.UP * 16.0), Vector3.ZERO)
		await _secs(0.1)
		c.use_pressed = true, 1.6)
	await _step("horn", func() -> void: Game.cars.tell_ping(me.slot, _front(20.0)), 0.5)
	await _step("backwards", func() -> void: c.throttle = -1.0, 0.8)
	c.clear()


func _guns(here: Vector3) -> void:
	for g in Content.guns:
		if Content.guns[g].special:
			continue
		_reset(here)
		var b := Build.start(me.build.car)
		b.guns.clear()
		b.add_gun(g, 0)
		await _step("gun %s goes on" % g, func() -> void:
			Game.cars.builds[me.slot] = b
			Game.cars.tell_build(me.slot), 0.4)
		_crowd("shambler", 6)
		await _secs(0.9)
		await _step("gun %s fires" % g, func() -> void: _fire = true, 1.6)


func _specials(here: Vector3) -> void:
	for id in Content.car_ids():
		_reset(here)
		await _step("car %s" % id, func() -> void:
			Game.cars.builds[me.slot] = Build.start(id)
			me = Game.cars.spawn(me.slot, Game.cars.builds[me.slot], me.global_transform)
			Game.driver.car = null
			Game.cam.follow(me), 0.6)
		_crowd("shambler", 6, 9.0)
		await _secs(0.9)
		await _step("special of %s" % id, func() -> void: Game.cars.tell_special(me.slot, _front(12.0)), 2.6)


func _items(here: Vector3) -> void:
	_reset(here)
	var ids: Array = Content.items.keys()
	for from in range(0, ids.size(), 12):
		_reset(here)
		var some := ids.slice(from, from + 12)
		await _step("items %d to %d" % [from, from + some.size() - 1], func() -> void:
			var b := Build.start("repo")
			b.add_gun("boomstick", 1)
			b.add_gun("bottle_rockets", 2)
			for it: String in some:
				b.add_item(it)
			Game.cars.builds[me.slot] = b
			Game.cars.tell_build(me.slot)
			_crowd("shambler", 12, 10.0)
			await _secs(1.0)
			_fire = true
			me.control.throttle = 1.0
			await _secs(1.4)
			me.control.jump = true
			me.control.jump_pressed = true
			await _secs(0.25)
			me.control.pitch = -1.0
			me.control.jump_pressed = true
			await _secs(1.2)
			Game.cars.hurt(me.slot, 30.0, _front(4.0), "blow")
			_crowd("sprinter", 6, 9.0), 2.0)
	Game.cars.builds[me.slot] = Build.start("repo")
	Game.cars.tell_build(me.slot)


func _foes(act: int, here: Vector3) -> void:
	for e in Content.enemy_list:
		if e.act != act or not HordeView.has_look(e):
			continue
		_reset(here)
		await _step("%s turns up" % e.id, func() -> void: Game.horde.spawn(e.id, _front(22.0), false), 1.2)
		await _step("%s attacks" % e.id, func() -> void:
			Game.horde.calm = false
			Game.horde.spawn(e.id, _front(11.0), false)
			for i in 5:
				await _secs(1.0)
				Game.cars.heal(me.slot, 999.0), 0.5)
		await _step("%s dies three ways" % e.id, func() -> void:
			var k := 0
			for how: int in [0, Foe.IGNITE, Foe.BLAST, Foe.FREEZE | Foe.BLAST]:
				Game.horde.wipe()
				Game.horde.spawn(e.id, _front(12.0, k * 2.0), false)
				await _secs(1.0)
				for f in Game.horde.near(me.global_position, 60.0):
					if how == Foe.IGNITE:
						Game.horde._take(f, 1.0, how, Vector3.UP, 1.0, me.slot)
						await _secs(0.5)
					if f.alive:
						Game.horde._take(f, 99999.0, how, Vector3(0, 0.6, -1), 22.0 if how & Foe.BLAST else 3.0, me.slot)
				await _secs(0.6)
				k += 1, 0.8)


func _loot(here: Vector3) -> void:
	for k in Loot.Kind.size():
		_reset(here)
		await _step("loot %s" % Loot.Kind.find_key(k), func() -> void:
			Game.loot.drop(k as Loot.Kind, _front(9.0))
			await _secs(1.0)
			Game.cars.hurt(me.slot, 20.0, _front(3.0), "blow")
			me.battery = 10.0
			me.control.throttle = 1.0, 1.4)
		me.control.throttle = 0.0


func _shop(act: int) -> void:
	var run := Game.run
	_reset()
	for s: int in run.earned:
		run.earned[s] = 9000
	run.crates[me.slot] = 1
	await _step("the shop opens", func() -> void: run._go(Run.P.SHOP, run.wave, 9999.0), 3.0)
	var ui := Game.main.shop
	if ui == null or ui.shop == null:
		print("no shop?")
		return
	await _step("looking at the cards", func() -> void:
		for i in 6:
			ui._look_at(i)
			await _secs(0.25), 0.2)
	await _step("buying something", func() -> void:
		for i in 5:
			if ui.shop.offers[i].kind == "item":
				ui._buy(i)
				break, 1.5)
	await _step("another deal", func() -> void: ui._do_reroll(), 1.5)
	await _step("opening a crate", func() -> void: ui._crate_pressed(), 5.0)
	await _step("closing the shop", func() -> void:
		if ui._choice.visible:
			ui._close_choice()
		ui.shut()
		run._go(Run.P.WAVE, act * Run.WAVES + 1, 99999.0), 1.5)


func _boss(act: int, here: Vector3) -> void:
	var run := Game.run
	_reset(here)
	var b := Game.boss
	if b == null:
		print("no boss?")
		return
	await _step("the boss wakes up", func() -> void:
		run._go(Run.P.RISE, act * Run.WAVES + 3, b.wake_secs())
		await _phase(Run.P.BOSS, 60.0), 1.0)
	Game.horde.calm = true
	for k in EARL if act == 0 else LANDLORD:
		await _step("boss: %s" % k, _move.bind(b, k), 0.3)
	await _step("boss: plates and parts", func() -> void:
		for i in 4:
			var p := b.parts[mini(i * 3, b.parts.size() - 1)]
			Game.horde._take(p.foe, b.max_hp, 0, Vector3.UP, 1.0, me.slot)
			b.hp = maxf(b.hp, b.max_hp * 0.8)
			await _secs(0.5), 1.0)
	if act == 1:
		await _step("boss: comes down", func() -> void:
			b.set(&"_free", 0.0)
			(b as Landlord)._come_down()
			await _until_he([b.move.kind, "glide", "fall"], b, 30.0), 0.0)
		await _step("boss: stands up and mows", func() -> void:
			await _secs(6.0), 0.0)
		await _step("boss: loses his blades", func() -> void:
			b.hp = b.max_hp * 0.12
			await _secs(6.0), 0.0)
		await _step("boss: runs down and lies there", func() -> void:
			await _until_he(["mow", "dizzy", "keel"], b, 30.0), 0.5)
	else:
		await _step("boss: on his knees", func() -> void:
			b.hp = b.max_hp * 0.2
			b.set(&"_free", 0.0)
			for i in 12:
				_alive()
				await _secs(1.0), 0.5)
	await _step("the boss dies", func() -> void:
		b.hp = 0.0
		b.call(&"_check")
		await _phase(Run.P.SPOILS, 40.0), 3.0)


## Four at the table: places, the crown, the delivery note, the best of a wave and of an act, and the picture at the end.
func _board() -> void:
	print("--- the scoreboard")
	var run := Game.run
	var main := Game.main
	var people := (load(App.opt("dev-script").get_base_dir().path_join("board_people.gd")) as GDScript).new() as RefCounted
	for i in 3:
		Net.add_bot()
	while Game.my_car() == null:
		if Game.placing.puts.has(Net.my_slot):
			Game.placing.puts[Net.my_slot].clicked = true
		await _secs(0.2)
	await _secs(2.0)
	Game.driver.car = null
	_reset()
	run.set_physics_process(false)
	run.set_process(false)
	run.board.set_physics_process(false)
	await _step("places, and the crown", func() -> void:
		people.call(&"company", 4)
		run.phase = Run.P.WAVE, 4.0)
	await _step("somebody else has the crown", func() -> void: run.board.crowned.emit(1, 0), 4.0)
	await _step("the delivery note", func() -> void: Input.action_press(&"team"), 1.5)
	await _step("its other side", func() -> void:
		Input.action_press(&"ready")
		await _secs(0.15)
		Input.action_release(&"ready"), 1.5)
	Input.action_release(&"team")
	await _step("the best of a wave", func() -> void:
		run.starts = Net.now()
		run.phase = Run.P.SHOP
		run.board._best_of_wave(), 4.0)
	await _step("MVP", func() -> void:
		run.phase = Run.P.SPOILS
		run.spoils.state = Spoils.S.PARTY
		run.board._judge(false), 6.0)
	await _step("the picture at the end", func() -> void:
		run.won = true
		run.lasted = 1931.0
		run.wave = 7
		run.phase = Run.P.OVER
		run.board._send()
		run.board._judge(true)
		Game.crew.from_players(true)
		main.cut(func() -> void:
			Game.room.enter()
			main.finale.begin())
		main.menu.open(Menu.V.OVER), 6.0)


func _alive() -> void:
	Game.cars.heal(me.slot, 9999.0)
	if not me.alive:
		Game.cars.revive(me.slot, 1.0)


## As long as he is busy with one of these.
func _until_he(busy: Array[String], b: Boss, secs: float) -> void:
	var until := Time.get_ticks_msec() + int(secs * 1000.0)
	while b.move.kind in busy and Time.get_ticks_msec() < until:
		_alive()
		await _secs(0.2)


func _move(b: Boss, k: String) -> void:
	_alive()
	b.set(&"_free", INF)
	b.go(k, me)
	if k == "inspect" and b.move.kind != k:            # Nowhere to hide around here: that is not what this is about.
		b._do(k, Inspection.DARK + Inspection.CHARGE + Inspection.AFTER, 0.3, PackedVector3Array([Vector3(me.slot, Inspection.CHARGE, 0.0), me.global_position]), Inspection.DARK, 1.0)
	b.set(&"_free", INF)
	var t1 := b.move.t0 + b.move.secs / b.move.tempo + 0.2
	while Net.now() < t1:
		_alive()
		await get_tree().process_frame


## The loot, a quarrel over it, and the way to the next act.
func _spoils() -> void:
	var run := Game.run
	if run.phase != Run.P.SPOILS:
		await _step("the boss is dead", func() -> void: run.boss_died()
			, 2.0)
	await _step("the vote", func() -> void:
		var until := Time.get_ticks_msec() + 60000
		while run.spoils.state != Spoils.S.VOTE and Time.get_ticks_msec() < until:
			await get_tree().process_frame, 2.0)
	await _step("on the way to the fight", func() -> void:
		run.spoils._vote(Net.my_slot, maxi(run.spoils.dale, 0), true)
		var until := Time.get_ticks_msec() + 40000
		while Game.fight.phase != Fight.F.GO and run.phase == Run.P.SPOILS and Time.get_ticks_msec() < until:
			await get_tree().process_frame, 0.5)
	if Game.fight.on():
		Game.fight.me().bot = FightBot.new(Game.fight.me(), 0.9, 0.9)
		await _step("the fight", func() -> void:
			var until := Time.get_ticks_msec() + 100000
			while Game.fight.phase == Fight.F.GO and Time.get_ticks_msec() < until:
				await get_tree().process_frame, 2.0)
	await _step("the table changes", func() -> void:
		await _phase(Run.P.CHANGE, 40.0)
		await _phase(Run.P.PLACE, 60.0), 2.0)
