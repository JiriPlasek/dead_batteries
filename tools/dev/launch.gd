extends Node
## How the first seconds of a run feel: speed and frame time, printed every quarter of a second.  Needs --full.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	while Game.main.menu.view != Menu.V.MAIN:
		await get_tree().process_frame
	await get_tree().create_timer(1.0).timeout
	var e := InputEventKey.new()
	e.physical_keycode = KEY_ENTER
	e.keycode = KEY_ENTER
	e.pressed = true
	Input.parse_input_event(e)
	await get_tree().process_frame
	e = e.duplicate()
	e.pressed = false
	Input.parse_input_event(e)
	while Game.run.phase != Run.P.INTRO:
		await get_tree().process_frame
	var w := InputEventKey.new()
	w.physical_keycode = KEY_W
	w.keycode = KEY_W
	w.pressed = true
	Input.parse_input_event(w)
	var me := Game.my_car()
	var t0 := Time.get_ticks_usec()
	var next := 0.0
	var last := t0
	var worst := 0.0
	var n := 0
	var ph := Engine.get_physics_frames()
	while true:
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		worst = maxf(worst, (now - last) * 0.001)
		last = now
		n += 1
		var t := (now - t0) * 1e-6
		if t >= next:
			print("%.2f s  %5.1f m/s  y %.2f  grounded %s  frames %d  worst %.0f ms  physics steps %d" % [t, me.speed, me.global_position.y, me.grounded, n, worst, Engine.get_physics_frames() - ph])
			next += 0.25
			worst = 0.0
			n = 0
			ph = Engine.get_physics_frames()
		if t > 4.0:
			break
	get_tree().quit()
