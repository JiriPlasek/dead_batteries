extends Node
## Plays through the menus the way a person would, with real key presses.  Needs --full.
const OUT := "C:/github/personal/dead_batteries/shots/dev/"
var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var t0 := Time.get_ticks_msec()
	await _until(func() -> bool: return Game.main.menu.view == Menu.V.MAIN, 90.0, "the title appears")
	print("title after %.1f s" % ((Time.get_ticks_msec() - t0) * 0.001))
	await _secs(1.0)
	await App.shot(OUT + "flow_title.jpg")
	_key(KEY_ENTER)
	await _until(func() -> bool: return Game.run.phase == Run.P.INTRO, 10.0, "Enter on PLAY ALONE starts a run")
	_ok(not Game.main.menu.visible, "the menu is gone")
	_ok(Input.mouse_mode == Input.MOUSE_MODE_CAPTURED, "the mouse belongs to the game")
	var me := Game.my_car()
	_hold(KEY_W, true)
	await _secs(2.0)
	_ok(me.speed > 15.0, "W drives (%.0f m/s)" % me.speed)
	await App.shot(OUT + "flow_drive.jpg")
	_hold(KEY_SHIFT, true)
	await _secs(0.8)
	_ok(me.boosting and me.speed > 30.0, "Shift is nitro (%.0f m/s)" % me.speed)
	_hold(KEY_SHIFT, false)
	var y := me.global_position.y
	_key(KEY_SPACE)
	await _secs(0.35)
	_ok(not me.grounded and me.global_position.y > y + 0.6, "Space jumps")
	_key(KEY_SPACE)
	await _secs(0.15)
	_ok(me.flipping > 0.0, "Space again with W flips")
	await _secs(1.5)
	_hold(KEY_W, false)
	_mouse(MOUSE_BUTTON_LEFT, true)
	await _secs(0.4)
	_ok(me.control.fire, "left mouse fires")
	_mouse(MOUSE_BUTTON_LEFT, false)
	var stock := me.arsenal.special_stock
	_mouse(MOUSE_BUTTON_RIGHT, true)
	await _secs(0.2)
	_mouse(MOUSE_BUTTON_RIGHT, false)
	_ok(me.arsenal.special_stock < stock, "right mouse uses the special")
	var yaw := Game.cam.yaw
	var m := InputEventMouseMotion.new()
	m.screen_relative = Vector2(200, 0)
	m.relative = Vector2(200, 0)
	Input.parse_input_event(m)
	await _secs(0.1)
	_ok(absf(angle_difference(yaw, Game.cam.yaw)) > 0.1, "the mouse turns the camera")
	# Pause
	_key(KEY_ESCAPE)
	await _secs(0.3)
	_ok(get_tree().paused and Game.main.menu.view == Menu.V.PAUSE, "Escape pauses a solo game")
	var now := Net.now()
	var left := Game.run.left()
	await _secs(1.0)
	_ok(absf(Net.now() - now) < 0.001 and absf(Game.run.left() - left) < 0.001, "the clock stops too")
	await App.shot(OUT + "flow_pause.jpg")
	_key(KEY_ESCAPE)
	await _secs(0.3)
	_ok(not get_tree().paused and not Game.main.menu.visible, "Escape again carries on")
	_ok(Net.now() - now < 1.0, "and no time was lost")
	# Into a wave with a break in it
	Game.run._go(Run.P.WAVE, 0, 6.0)
	await _until(func() -> bool: return Game.run.phase == Run.P.BREAK, 10.0, "the wave ends in a break")
	await _secs(2.0)
	_ok(me.build.guns.size() >= 2 or me.build.guns[0].mk >= 2, "Dale gave me a gun: %s" % str(me.build.guns.map(func(g: Build.Mount) -> String: return g.id + str(g.mk))))
	await App.shot(OUT + "flow_gift.jpg")
	_key(KEY_R)
	await _until(func() -> bool: return Game.run.phase == Run.P.WAVE and Game.run.wave == 1, 4.0, "R cuts the break short")
	# Off the table
	me.place(Transform3D(Basis.IDENTITY, Vector3(300, 10, 0)))
	await _secs(0.1)
	_ok(me.global_position.x > 280.0, "pushed off the table")
	await _until(func() -> bool: return absf(me.global_position.x) < 225.0 and me.grounded, 8.0, "falling off the table brings the car back")
	await App.shot(OUT + "flow_back.jpg")
	# Dying alone: one spare, then the end
	me.safe = 0.0
	Game.cars.hurt(0, 9999.0, Vector3.ZERO, "test")
	_ok(not me.alive, "enough damage kills the battery")
	await _secs(1.0)
	await App.shot(OUT + "flow_dead.jpg")
	await _until(func() -> bool: return me.alive, 6.0, "the spare battery gets fitted")
	me.safe = 0.0
	Game.cars.hurt(0, 9999.0, Vector3.ZERO, "test")
	await _until(func() -> bool: return Game.run.phase == Run.P.OVER, 6.0, "the second time it is over")
	await _until(func() -> bool: return Game.main.menu.view == Menu.V.OVER, 6.0, "the results appear")
	await _secs(0.5)
	await App.shot(OUT + "flow_over.jpg")
	_key(KEY_ENTER)
	await _until(func() -> bool: return Game.run.phase == Run.P.INTRO and Game.my_car() != null and Game.my_car().alive, 8.0, "AGAIN starts another run")
	await _secs(1.0)
	_ok(Game.horde.count() == 0 and Game.run.money_of(0) == 0, "with a clean table")
	Game.main.go_home("Test.")
	await _secs(0.5)
	_ok(Game.main.menu.view == Menu.V.MAIN and Game.cars.all.is_empty() and Net.players.is_empty(), "leaving goes back to the title")
	# Bots
	Game.main.menu.open(Menu.V.MAIN)
	await _secs(0.3)
	_key(KEY_DOWN)
	await _secs(0.1)
	_key(KEY_ENTER)
	await _secs(0.4)
	_ok(Game.main.menu.view == Menu.V.LOBBY and Net.players.size() == 4, "PLAY WITH BOTS sits down with three bots")
	_key(KEY_ENTER)
	await _until(func() -> bool: return Game.run.phase == Run.P.INTRO and Game.cars.all.size() == 4, 8.0, "START puts four cars on the table")
	me = Game.my_car()
	Game.run._go(Run.P.WAVE, 0, 60.0)
	await _secs(3.0)
	me.safe = 0.0
	Game.cars.hurt(0, 9999.0, Vector3.ZERO, "test")
	await _until(func() -> bool: return me.alive, 40.0, "a bot comes to jump-start me")
	await App.shot(OUT + "flow_bots.jpg")
	print("FLOW ", "%d PROBLEMS" % bad if bad else "all good")
	get_tree().quit(1 if bad else 0)


func _ok(v: bool, what: String) -> void:
	print("  ok   " if v else "  BAD  ", what)
	bad += 0 if v else 1


func _until(f: Callable, secs: float, what: String) -> void:
	var t := 0.0
	while t < secs:
		if f.call():
			_ok(true, "%s (%.1f s)" % [what, t])
			return
		await get_tree().process_frame
		t += get_process_delta_time()
	_ok(false, what)


func _secs(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout


func _hold(k: Key, down: bool) -> void:
	var e := InputEventKey.new()
	e.keycode = k
	e.physical_keycode = k
	e.pressed = down
	Input.parse_input_event(e)


func _key(k: Key) -> void:
	_hold(k, true)
	await get_tree().create_timer(0.06, true, false, true).timeout
	_hold(k, false)


func _mouse(b: MouseButton, down: bool) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = b
	e.pressed = down
	e.position = Vector2(700, 400)
	Input.parse_input_event(e)
