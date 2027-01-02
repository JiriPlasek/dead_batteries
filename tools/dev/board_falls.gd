extends Node
## A car that has fallen off the table is in somebody's hand for a while. Their line in the corner has to stay, and so do
## their points and the cap; the cap is off the table with its car, back with it, and over the roof also when the car has grown.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 120 tools/dev/board_falls.gd --by-hand      without a window no pictures
## GUARDS ui/score_sheet.gd ui/hud.gd car/bottle_cap.gd room/placing.gd :: -t 120 --by-hand
const OUT := "../shots/dev/board_falls_%d.jpg"
var bad := 0
var _shots := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.by_steps = DisplayServer.get_name() == "headless"
	Game.arena.open(0)
	Net.host(false)
	for i in 3:
		Net.add_bot()
	Game.run.start(0)
	Game.main.menu.visible = false
	Game.main.menu_changed()
	Game.placing.hurry()
	await _until(func() -> bool: return Game.run.phase == Run.P.INTRO and not Game.room.shown and Game.cars.all.size() == 4, 25.0, "all cars are on the table")
	for s: int in Net.players:
		Net.players[s].bot = false
		Game.run.board.lines[s].bot = false
	Game.run._go(Run.P.WAVE, 0, 100.0)
	await _frames(60)
	var b := Game.run.board
	var ui := Game.main.board_ui
	var cap := Game.arena.get_node("BottleCap") as BottleCap
	b._add(0, ScoreBoard.N.DMG, 9000.0)
	await _until(func() -> bool: return b.crown == 0, 12.0, "the cap is mine")
	await _until(func() -> bool: return cap.visible and cap._fly >= 1.0, 3.0, "and sits on my car")
	print("   over the roof: %.2f, size %.2f" % [cap._cap.global_position.y - Game.my_car().global_position.y, Game.my_car().big])
	await _shot()
	Game.my_car().build.items["eat_me"] = 1
	Game.cars.tell_build(0)
	await _frames(90)
	print("   grown: over the roof: %.2f, size %.2f" % [cap._cap.global_position.y - Game.my_car().global_position.y, Game.my_car().big])
	_ok(absf(cap._size - Game.cars.visuals[0].scale.x) < 0.01, "measured again at %.2f" % cap._size)
	await _shot()
	print("-- somebody else is fetched back")
	Game.run._picked_up.rpc(1, Vector3(240.0, 0.0, 20.0), Net.now() + 6.0, Game.cars.builds[1].pack())
	await _frames(60)
	_ok(not Game.cars.all.has(1) and ui._slips.has(1), "their car is gone, their line is there")
	await _shot()
	var pts := b.lines[1].points()
	await _until(func() -> bool: return Game.cars.all.has(1), 12.0, "and they are back")
	_ok(b.lines[1].points() >= pts, "with their points (%d, %d)" % [pts, b.lines[1].points()])
	print("-- and I am")
	Game.my_car().place(Transform3D(Basis.IDENTITY, Vector3(247.0, 1.0, 31.0)))
	await _until(func() -> bool: return Game.placing.holding(0), 2.0, "it fell off and is in my hand")
	await _frames(200)
	_ok(b.crown == 0 and not cap.visible and ui._slips.has(0), "the cap is still mine, but nobody sees it")
	await _shot()
	Game.placing.puts[0].clicked = true
	await _until(func() -> bool: return Game.my_car() != null and not Game.room.shown, 5.0, "it is back and I am behind it")
	await _frames(30)
	_ok(cap.visible and cap._car == Game.my_car(), "and so is the cap")
	_ok(roundi(b.lines[0].act[ScoreBoard.N.EDGE]) == 1, "the edge was found once, for the titles")
	print("   over the roof: %.2f, size %.2f" % [cap._cap.global_position.y - Game.my_car().global_position.y, Game.my_car().big])
	await _shot()
	print("BOARD FALLS ", "all good" if bad == 0 else "%d bad" % bad)
	get_tree().quit()


func _shot() -> void:
	_shots += 1
	if DisplayServer.get_name() != "headless":
		await App.shot(ProjectSettings.globalize_path("res://").path_join(OUT % _shots).simplify_path())


func _ok(yes: bool, what: String) -> void:
	print("   ", "ok   " if yes else "BAD  ", what)
	if not yes:
		bad += 1


func _frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func _until(what: Callable, secs: float, words: String) -> void:
	var t := Net.now()
	while not what.call():
		if Net.now() - t > secs:
			_ok(false, words)
			return
		await get_tree().physics_frame
	_ok(true, "%s (%.1f s)" % [words, Net.now() - t])
