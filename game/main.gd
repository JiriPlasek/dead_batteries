class_name Main
extends Node
## Start-up and the order things happen in: the room with the menu, cars on the table, the drive, results, and back.

var arena := Arena.new()
var run := Run.new()
var driver := PlayerDriver.new()
var ui := CanvasLayer.new()
var hud := Hud.new()
var shop := ShopUi.new()
var spoils := SpoilsUi.new()
var board_ui := BoardUi.new()
var menu := Menu.new()
var chat := Chat.new()
var room := Room.new()
var crew := Crew.new()
var placing := Placing.new()
var fight := Fight.new()
var fight_ui := FightUi.new()
var finale := Finale.new()
var moods := Moods.new()
var _veil := TextureRect.new()             ## The last picture of where we were, fading away over where we are.
var _still := SubViewport.new()            ## Holds it. Stays on the graphics card, because fetching it from there takes too long.
var _veil_t := 0.0
var _veil_secs := 0.3
var _scene := 0                            ## Counts directed shots, so that an older one knows when it is no longer wanted.


func _init() -> void:
	Game.main = self


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for n: Node in [arena, run, driver, room, crew, placing, fight, finale, moods]:
		n.process_mode = Node.PROCESS_MODE_PAUSABLE
		add_child(n)
	driver.name = "Driver"
	driver.cam = arena.cam
	Game.driver = driver
	ui.name = "Ui"
	add_child(ui)
	_veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	_veil.stretch_mode = TextureRect.STRETCH_SCALE
	_veil.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_veil.visible = false
	_still.name = "Still"
	_still.disable_3d = true
	_still.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_still)
	var last := TextureRect.new()
	last.set_anchors_preset(Control.PRESET_FULL_RECT)
	last.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	last.stretch_mode = TextureRect.STRETCH_SCALE
	last.texture = get_viewport().get_texture()
	_still.add_child(last)
	_veil.texture = _still.get_texture()
	ui.add_child(_veil)
	ui.add_child(hud)
	ui.add_child(fight_ui)
	ui.add_child(shop)
	ui.add_child(spoils)
	ui.add_child(board_ui)
	ui.add_child(chat)
	ui.add_child(menu)
	hud.visible = false
	Net.session_ended.connect(go_home)
	Net.player_joined.connect(func(slot: int) -> void:
		if run.phase != Run.P.IDLE and Net.is_host():
			if Net.players[slot].bot:
				run.seat_bot(slot)
			else:
				run.catch_up(Net.players[slot].peer, slot))
	run.phase_changed.connect(func(p: int) -> void:
		# After the shop and the loot, which close by themselves when their time is up. Whatever comes next, somebody has to
		# hand the keys and the mouse back: nothing opens or closes when a boss has finished getting up.
		menu_changed()
		if p == Run.P.OVER:
			await get_tree().create_timer(3.2).timeout
			if run.phase == Run.P.OVER and Run.by_hand():
				await rise("over_table", finale.begin)
			if run.phase == Run.P.OVER:
				hud.visible = false
				menu.open(Menu.V.OVER))
	Sticky.look()
	if App.has("dev-script") and not App.has("full"):
		return
	await warm_up(0)
	if App.has("host"):
		menu._host()
	elif App.has("join"):
		menu.open(Menu.V.JOIN)
		menu._try_join(App.opt("join"))
	else:
		menu.open(Menu.V.MAIN)
	Sfx.music("menu")
	Sfx.dale("menu_welcome", 1, 60.0)


# --- Loading ----------------------------------------------------------------------------------------------------------------

const LAST_SEAT := 7
static var _kept: Array[Resource] = []


## Builds an act and shows everything that can turn up in it for a moment behind the loading screen, so that nothing has
## to be fetched or compiled in the middle of a fight.
func warm_up(act: int) -> void:
	var load_ := Loader.new()
	ui.add_child(load_)
	await load_.step("Unfolding the table", 0.05)
	arena.open(act)
	await load_.step("Charging the cars", 0.35)
	var show: Array[Node] = []
	arena.cam.locked = true
	arena.cam.current = true
	var at := Vector3(-150, 0, -30)
	at.y = arena.map.data.height(at.x, at.z)
	arena.cam.look_at_from_position(at + Vector3(0, 6, 22), at + Vector3(0, 1, 0))
	var i := 0
	var guns: Array = Content.guns.keys().filter(func(g: String) -> bool: return not Content.guns[g].special)
	for id in Content.car_ids():
		var v := CarVisual.make(id)
		var b := Build.start(id)
		# Between them they carry every gun there is.
		for k in Build.SIDE_MOUNTS:
			if not guns.is_empty():
				b.add_gun(guns.pop_back(), k + 1)
		v.bolt(b)
		arena.add_child(v)
		v.global_position = at + Vector3(i * 4.0 - 10.0, 1.0, -4.0)
		show.append(v)
		i += 1
		await load_.step("Charging the cars", 0.35 + i * 0.04)
	await load_.step("Waking the locals", 0.62)
	i = 0
	arena.horde.calm = true
	for e in Content.enemy_list:
		if e.act == act and HordeView.has_look(e):
			for k in e.models.size():
				arena.horde.spawn(e.id, at + Vector3(i % 9 * 2.0 - 8.0, 0, i / 9 * 2.0), false)
				i += 1
	for f in arena.horde.worms:
		f.state = Foe.S.STRIKE
		(f.node as BaitModel).rehearse(f.show)
	if Game.boss:
		Game.boss.rehearse(at + Vector3(0, 2, 6))
	await load_.step("Testing the explosives", 0.8)
	Sfx.quiet_for(1.5)
	# A whole car, with all that belongs to one: engine, nitro, the circle round a dead one.
	var real := arena.cars.spawn(LAST_SEAT, Build.start("repo"), Transform3D(Basis.IDENTITY, at + Vector3(8, 1.5, 4)))
	real.boosting = true
	var ring := ReviveRing.make(real)
	arena.add_child(ring)
	var ice := HealLight.make(real)
	ice.always = true
	arena.add_child(ice)
	var sun := SunSpot.new()
	arena.add_child(sun)
	Drain.open(at + Vector3(-9, 0, 2), 6.0, 0.0, real, false)
	var cap := BottleCap.new()
	arena.add_child(cap)
	cap.show_at(at + Vector3(4, 2.5, 6))
	show.append_array([ring, ice, sun, cap] as Array[Node])
	arena.vfx.explosion(at, 4.0)
	arena.vfx.explosion(at + Vector3(6, 0, 0), 3.0, false, true)
	for stuff: String in ["flesh", "slime", "metal"]:
		arena.vfx.blood(at + Vector3.UP, Vector3.UP * 4.0, 12, stuff)
	for kind: String in ["rock", "wood", "metal", "meat", "bone", "glass", "slime", "plastic", "shell"]:
		arena.vfx.chunks(kind, at + Vector3.UP, Vector3.UP * 4.0, 2)
	arena.vfx.beam(at, at + Vector3.UP * 3.0, 0.2, Color.WHITE, 0.4)
	arena.vfx.warn(at, 3.0, 0.4)
	# The first tyre mark: a line on the ground's picture, one nobody can see.
	arena.paint.track(at, at + Vector3.RIGHT, 0.3, 0.0)
	arena.vfx.flame(at + Vector3.UP, 1.0)
	arena.vfx.flash(at + Vector3.UP, Vector3.UP, 1.0, Color.WHITE)
	arena.vfx.shock(at, 5.0, Color.WHITE)
	# One of everything that flies or lies about, so that the first of each in a fight costs nothing.
	i = 0
	for kind: String in Shots.MESHES:
		arena.shots.launch(kind, at + Vector3(i % 7 * 2.0 - 6.0, 4.0 + i / 7 * 1.5, 2.0), Vector3.UP * 0.4, 0, false, null, 1, 0.0, {"life": 9.0})
		i += 1
	for kind in Loot.Kind.size():
		arena.loot.show_one(kind as Loot.Kind, at + Vector3(kind * 2.0 - 4.0, 1.0, 5.0))
	arena.trails.leave(at + Vector3(-4, 2, 3), at + Vector3(4, 2, 3), 0.3, 0.3, Color(1.0, 0.6, 0.3, 0.2), 0.5)
	arena.trails.leave(at + Vector3(-4, 3, 3), at + Vector3(4, 3, 3), 0.3, 0.3, Color(0.6, 0.6, 0.6, 0.9), 0.5)
	arena.trails.tongue(at + Vector3(0, 2, 4), Vector3.UP, 2.0, Color(1.0, 0.6, 0.2), 0.4)
	var wave := GroundWave.new()
	wave.setup(at, Net.now(), 10.0, 7.0)
	arena.add_child(wave)
	shop.rehearse(true)
	for f in 14:
		sun.feed(at + Vector3(3, 0, 2), 3.0, 1.0)
		real.boosting = true
		await load_.step("Testing the explosives", 0.8 + f * 0.01)
	shop.rehearse(false)
	arena.cars.remove(LAST_SEAT)
	if Game.boss:
		Game.boss.rehearsed()
	for n in arena.shots.get_children():
		if n is Drain:
			show.append(n)
	for n in show:
		n.queue_free()
	if is_instance_valid(wave):
		wave.queue_free()
	arena.horde.clear()
	arena.shots.clear()
	arena.trails.clear()
	arena.loot.clear()
	# The room, with everybody in it who can turn up in it.
	await load_.step("Letting people in", 0.94)
	crew.open_shop()
	i = 0
	for id in Content.human_ids():
		crew.seat(i, id)
		i += 1
		await load_.step("Letting people in", 0.94 + i * 0.006)
	room.enter()
	room.cam.go(room.view("menu"), 0.0)
	# The same people the way they look from the table: as big as houses, and drawn with less. And see-through, because
	# somebody always stands in front of the camera.
	for s: int in crew.seats:
		crew.seats[s].person.distant(true)
	for f in 2:
		await load_.step("Hiding the evidence", 1.0)
	for s: int in crew.seats:
		crew.seats[s].person.distant(false)
		crew.seats[s].person.fade(0.5)
	for f in 2:
		await load_.step("Hiding the evidence", 1.0)
	for s: int in crew.seats:
		crew.seats[s].person.fade(0.0)
	fight.rehearse()
	var tag := Crew.tag()
	tag.text = "Dale"
	room.add_child(tag)
	tag.global_position = room.cam.global_transform * Vector3(0.0, 0.3, -2.0)
	Game.change.rehearse(true)
	placing.rehearse(true)
	finale.rehearse(true)
	for f in 6:
		await load_.step("Hiding the evidence", 1.0)
	tag.queue_free()
	Game.change.rehearse(false)
	placing.rehearse(false)
	finale.rehearse(false)
	fight.wipe()
	crew.empty()
	Early.let_go()
	Early.soon(Sfx.files())
	Early.soon(ItemCard.files())
	Early.soon(BoardUi.files())
	load_.done()
	print("ready after %.1f s" % (Time.get_ticks_msec() / 1000.0))


# --- Between screens -----------------------------------------------------------------------------------------------------

## Changes what there is to see at once and lets the old picture fade away over the new one.
func cut(change: Callable, secs := 0.3) -> void:
	change.call()
	if DisplayServer.get_name() == "headless":
		return
	# It is drawn before the window is, so what it copies is still the picture before this one.
	_still.size = get_window().size
	_still.render_target_update_mode = SubViewport.UPDATE_ONCE
	_veil.modulate.a = 1.0
	_veil.visible = true
	_veil_t = secs
	_veil_secs = secs


func _process(dt: float) -> void:
	if _veil_t > 0.0:
		# The first picture of the new place may take a moment. The fading waits for it.
		_veil_t -= minf(dt, 0.04)
		var k := clampf(_veil_t / _veil_secs, 0.0, 1.0)
		_veil.modulate.a = k * k * (3.0 - 2.0 * k)
		if _veil_t <= 0.0:
			_veil.visible = false
	if _look_t > 0.0:
		_look_t -= dt
		if _look_t <= 0.0 and run.phase == Run.P.IDLE and menu.visible:
			_home_view()


var _look_t := 0.0


## The room behind the menu: who stands there, and with which car.
func scenery() -> void:
	if not Run.by_hand() or run.phase not in [Run.P.IDLE, Run.P.OVER] or not menu.visible:
		return
	if run.phase == Run.P.OVER:
		return
	if not room.shown:
		to_room("menu")
	if Net.players.is_empty():
		crew.regulars(str(Profile.data["human"]), str(Profile.data["car"]), Profile.data["worn"])
	else:
		crew.from_players()
		for s: int in Net.players:
			var p := Net.players[s]
			crew.park(s, p.car, p.worn)
			crew.rest(s, "idle_controller" if p.ready or p.peer == 1 and not p.bot else ["arms_folded", "idle_stand"][s % 2])
	crew.tags = menu.view == Menu.V.LOBBY
	if _look_t <= 0.0:
		_home_view()


func _home_view() -> void:
	var want := "lobby" if menu.view == Menu.V.LOBBY else "menu"
	if want != _at_view:
		_at_view = want
		room.spotlight(Vector3.ZERO, Vector3.ONE, 0.0)
		room.cam.go(room.view(want), 1.8, 0.1)


var _at_view := ""


## In the menu: a close look at what has just been changed, and after a while back to everybody.
func look_at_me(what: String) -> void:
	var q: Crew.Seat = crew.seats.get(Net.my_slot if Net.players.has(Net.my_slot) else 0)
	if q == null or not room.shown:
		return
	_look_t = 7.0
	_at_view = what
	if what == "person":
		var tall := q.person.size * 1.62
		room.cam.go(RoomCam.View.of(Crew.over(q.s, 1.62, tall - 0.06, 0.42), Crew.over(q.s, 0.0, tall - 0.27, 0.10), 38.0, 1.6), 0.9, 0.05)
		room.spotlight(Crew.over(q.s, 1.5, tall + 0.7, -0.9), Crew.over(q.s, 0.0, tall - 0.2), 1.3)
	else:
		room.cam.go(RoomCam.View.of(Crew.over(q.s, Crew.RIM_IN - 0.115, Room.RIM_Y + 0.048, 0.085), Crew.over(q.s, Crew.RIM_IN + 0.02, Room.RIM_Y + 0.010, 0.0), 34.0, 0.15), 0.9, 0.05)
		room.spotlight(Crew.over(q.s, Crew.RIM_IN - 0.25, Room.RIM_Y + 0.38, 0.30), Crew.over(q.s, Crew.RIM_IN, Room.RIM_Y), 1.6, 0.03)


## The room, seen from one of its known places.
func to_room(view: String, secs := 1.6) -> void:
	_scene += 1
	_at_view = view
	_look_t = 0.0
	room.spotlight(Vector3.ZERO, Vector3.ONE, 0.0)
	if room.shown:
		room.cam.go(room.view(view), secs, 0.15)
		return
	cut(func() -> void:
		room.enter()
		room.cam.go(room.view(view), 0.0))


## Whatever was being shown is no longer wanted: somebody else has the camera now.
func new_scene() -> void:
	_scene += 1


## Among the people at once, for use inside a cut.
func among(view: String) -> void:
	_scene += 1
	_at_view = view
	room.enter()
	room.spotlight(Vector3.ZERO, Vector3.ONE, 0.0)
	room.cam.go(room.view(view), 0.0)


## More than one of us wants the same thing: up out of the table, to where the people are.
func to_fight() -> void:
	spoils.shut()
	crew.from_players(true)
	menu_changed()
	rise("whole_room")


## Everybody round the table with their car in their hand.
func to_placing() -> void:
	_scene += 1
	room.spotlight(Vector3.ZERO, Vector3.ONE, 0.0)
	menu.close()
	hud.visible = false
	crew.from_players(true)
	crew.unpark()
	crew.tags = true
	placing.glide = room.shown
	if not room.shown:
		cut(func() -> void: room.enter())
	menu_changed()


## Down behind my own car: a run has started, or we came after our car.
func to_table() -> void:
	_scene += 1
	menu.close()
	if room.shown:
		cut(func() -> void: room.leave(), 0.22)
	if Run.by_hand():
		crew.from_players(true)
		crew.tags = false
		crew.unpark()
		for q in Net.players:
			crew.rest(q, "idle_controller")
	var c := Game.my_car()
	if c:
		arena.cam.follow(c)
	arena.cam.current = true
	arena.cam.locked = run.phase == Run.P.RISE and Game.boss != null         # Then he has the camera.
	hud.visible = true
	Sfx.amb(str(Content.ACTS[run.act].get("amb", "amb_desert")))
	menu_changed()


## The directed part is over: back behind the car.
func end_scene() -> void:
	if run.playing():
		arena.cam.locked = false


## Up and out of the table, until the people come into the picture. Returns once we are among them. `then` takes over
## there instead of the view.
func rise(view := "over_table", then := Callable()) -> void:
	_scene += 1
	var mine := _scene
	if room.shown:
		if then.is_valid():
			cut(then)
		else:
			room.cam.go(room.view(view), 1.4)
		return
	var cam := arena.cam
	cam.locked = true
	var from := cam.global_transform
	var fov := cam.fov
	var at := run.last_place()
	var over := at + Vector3(from.basis.z.x, 0.0, from.basis.z.z).normalized() * 46.0 + Vector3.UP * 72.0
	var to := Transform3D(Basis.looking_at(at - over), over)
	var t := 0.0
	Sfx.ui("camera_rise")
	while t < 1.0 and mine == _scene:
		await get_tree().process_frame
		if get_tree().paused:
			continue
		t = minf(1.0, t + get_process_delta_time() / 1.15)
		var k := t * t * (2.2 - 1.2 * t)
		cam.global_transform = Transform3D(Basis(from.basis.get_rotation_quaternion().slerp(to.basis.get_rotation_quaternion(), smoothstep(0.0, 1.0, t))), from.origin.lerp(to.origin, k))
		cam.fov = lerpf(fov, 60.0, k)
	if mine != _scene:
		return
	cut(func() -> void:
		room.enter()
		if then.is_valid():
			then.call()
			return
		room.cam.free = true
		room.cam.global_transform = Transform3D(to.basis, Room.on_table(to.origin))
		room.cam.fov = 60.0
		room.cam.go(room.view(view), 1.7))
	crew.tags = not then.is_valid()


func go_home(reason: String) -> void:
	_unpause()
	Net.leave()
	run.stop()
	hud.visible = false
	to_room("menu")
	menu.open(Menu.V.JOIN if Net.lost and reason != "" else Menu.V.MAIN)
	Net.lost = false
	if reason != "":
		menu.say(reason)
	Sfx.music("menu")


## The run is over or was called off, the table stays: same people, time to pick cars.
func go_lobby() -> void:
	_unpause()
	run.stop()
	hud.visible = false
	to_room("lobby")
	menu.open(Menu.V.LOBBY)
	Sfx.music("menu")


func pause() -> void:
	if not Net.online:
		get_tree().paused = true
		Net.hold(true)
	menu.open(Menu.V.PAUSE)


func resume() -> void:
	_unpause()
	menu.close()


func _unpause() -> void:
	get_tree().paused = false
	Net.hold(false)


## The menu opened or closed: who has the mouse, and does the car listen?
func menu_changed() -> void:
	var free := not menu.visible and not chat.typing() and not shop.is_open() and not spoils.is_open() and run.phase != Run.P.IDLE
	var driving := free and not room.shown and run.phase != Run.P.RISE
	driver.active = driving
	arena.cam.enabled = driving
	hud.visible = run.phase != Run.P.IDLE and menu.view not in [Menu.V.OVER, Menu.V.SETTINGS, Menu.V.CREDITS]
	if App.has("dev-script") and not App.has("full"):
		return
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if free else Input.MOUSE_MODE_VISIBLE


func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed(&"pause") and not menu.visible and run.playing():
		get_viewport().set_input_as_handled()
		pause()


func _notification(what: int) -> void:
	# Somebody rang the doorbell. A solo game waits.
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and not App.is_test_run() and menu and not menu.visible and run.playing() and not Net.online:
		pause()
	elif what == NOTIFICATION_WM_CLOSE_REQUEST and run:
		run.walk_out()
