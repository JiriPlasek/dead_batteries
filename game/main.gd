class_name Main
extends Node
## Start-up and the order things happen in: menu, lobby, map, results, and back.

## Where the menu's camera and the parked car stand, in map metres: car x, z, heading; camera angle, distance, height.
const PARKED := {"car": Vector3(30.0, 6.0, 0.6), "cam": Vector3(-0.55, 11.2, 2.0)}

var arena := Arena.new()
var run := Run.new()
var driver := PlayerDriver.new()
var ui := CanvasLayer.new()
var hud := Hud.new()
var shop := ShopUi.new()
var spoils := SpoilsUi.new()
var menu := Menu.new()
var chat := Chat.new()
var _show: CarVisual
var _show_key := ""
var _t := 0.0


func _init() -> void:
	Game.main = self


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for n: Node in [arena, run, driver]:
		n.process_mode = Node.PROCESS_MODE_PAUSABLE
		add_child(n)
	driver.name = "Driver"
	driver.cam = arena.cam
	Game.driver = driver
	ui.name = "Ui"
	add_child(ui)
	ui.add_child(hud)
	ui.add_child(shop)
	ui.add_child(spoils)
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
		if p == Run.P.OVER:
			await get_tree().create_timer(3.2).timeout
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
	Sfx.amb("amb_desert")
	Sfx.dale("menu_welcome", 1, 60.0)


# --- Loading ----------------------------------------------------------------------------------------------------------------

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
	for id in Content.car_ids():
		var v := CarVisual.make(id)
		v.bolt(Build.start(id))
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
	await load_.step("Testing the explosives", 0.8)
	Sfx.quiet_for(0.5)
	arena.vfx.explosion(at, 4.0)
	arena.vfx.explosion(at + Vector3(6, 0, 0), 3.0, false, true)
	for stuff: String in ["flesh", "slime", "metal"]:
		arena.vfx.blood(at + Vector3.UP, Vector3.UP * 4.0, 12, stuff)
	for kind: String in ["rock", "wood", "metal", "meat", "bone", "glass", "slime", "plastic", "shell"]:
		arena.vfx.chunks(kind, at + Vector3.UP, Vector3.UP * 4.0, 2)
	arena.vfx.beam(at, at + Vector3.UP * 3.0, 0.2, Color.WHITE, 0.4)
	arena.vfx.warn(at, 3.0, 0.4)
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
	for f in 14:
		await load_.step("Testing the explosives", 0.8 + f * 0.014)
	for n in show:
		n.queue_free()
	if is_instance_valid(wave):
		wave.queue_free()
	arena.horde.clear()
	arena.shots.clear()
	arena.trails.clear()
	arena.loot.clear()
	await load_.step("Hiding the evidence", 1.0)
	load_.done()


# --- Between screens -----------------------------------------------------------------------------------------------------

## A run has started (or we sat down in the middle of one).
func on_table() -> void:
	_drop_show()
	menu.close()
	hud.visible = true
	arena.cam.locked = false


## The directed part is over: back behind the car.
func end_scene() -> void:
	if run.playing():
		arena.cam.locked = false


func go_home(reason: String) -> void:
	_unpause()
	Net.leave()
	run.stop()
	hud.visible = false
	menu.open(Menu.V.MAIN)
	if reason != "":
		menu.say(reason)
	Sfx.music("menu")


## The run is over or was called off, the table stays: same people, time to pick cars.
func go_lobby() -> void:
	_unpause()
	run.stop()
	hud.visible = false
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
	var driving := not menu.visible and not chat.typing() and not shop.is_open() and not spoils.is_open() and run.phase not in [Run.P.IDLE, Run.P.RISE]
	driver.active = driving
	arena.cam.enabled = driving
	hud.visible = run.phase != Run.P.IDLE and menu.view not in [Menu.V.OVER, Menu.V.SETTINGS, Menu.V.CREDITS]
	if App.has("dev-script") and not App.has("full"):
		return
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if driving or (run.phase == Run.P.RISE and not menu.visible) else Input.MOUSE_MODE_VISIBLE
	if run.phase == Run.P.IDLE and menu.visible:
		show_car()


func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed(&"pause") and not menu.visible and run.playing():
		get_viewport().set_input_as_handled()
		pause()


func _notification(what: int) -> void:
	# Somebody rang the doorbell. A solo game waits.
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and not App.is_test_run() and menu and not menu.visible and run.playing() and not Net.online:
		pause()


# --- The parked car behind the menu ----------------------------------------------------------------------------------------

func show_car() -> void:
	if arena.map == null or run.phase != Run.P.IDLE:
		return
	var id := str(Profile.data["car"])
	var key := id + JSON.stringify(Profile.data["worn"])
	if key != _show_key or _show == null:
		_drop_show()
		_show_key = key
		_show = CarVisual.make(id, Profile.data["worn"])
		_show.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		_show.bolt(Build.start(id))
		_show.add_headlights(30.0)
		_show.set_headlights(3.0)
		arena.add_child(_show)
		var at: Vector3 = PARKED["car"]
		var n := arena.map.data.normal(at.x, at.y)
		var b := Basis(Vector3.UP, at.z)
		b = Basis(b.x, n, b.z).orthonormalized()
		_show.global_transform = Transform3D(b, Vector3(at.x, arena.map.data.height(at.x, at.y) + 0.42, at.y))
	arena.cam.locked = true
	arena.cam.current = true


func _drop_show() -> void:
	if _show:
		_show.queue_free()
	_show = null
	_show_key = ""


func _process(dt: float) -> void:
	if _show == null or not arena.cam.locked:
		return
	_t += dt
	var c: Vector3 = PARKED["cam"]
	var a := c.x + sin(_t * 0.13) * 0.16
	var o := _show.global_position
	var eye := o + Vector3(sin(a), 0.0, cos(a)) * c.y + Vector3.UP * (c.z + sin(_t * 0.17) * 0.12)
	arena.cam.fov = 46.0
	# The car sits right of the middle: the left third belongs to the words.
	var look := (o + Vector3.UP * 0.9 - eye).normalized()
	arena.cam.global_transform = Transform3D(Basis.looking_at(look.rotated(Vector3.UP, 0.02).rotated(look.cross(Vector3.UP).normalized(), 0.05)), eye)
