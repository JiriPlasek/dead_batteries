extends Node
## News that arrives too early: somebody has bolted something on, and here their car is not on the table yet. It has to be on it later.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh tools/dev/early_build.gd --by-hand
var bad := 0


func _ready() -> void:
	Net.host(false)
	Net.add_bot()
	Game.run.start(0)
	while Game.run.phase != Run.P.PLACE and Game.run.phase != Run.P.INTRO:
		await get_tree().process_frame
	var slots: Array[int] = []
	slots.assign(Net.players.keys())
	for s in slots:
		_ok(Game.cars.get_car(s) == null, "no car of %d on the table yet" % s)
		var b := Game.run.first_build(s)
		b.add_item("eat_me")
		b.add_item("airbag")
		Game.cars._build(s, b.pack())
	while Game.cars.all.size() < slots.size():
		for s in slots:
			if Game.placing.puts.has(s):
				Game.placing.puts[s].clicked = true
		await get_tree().process_frame
	for s in slots:
		var c := Game.cars.get_car(s)
		_ok(c.build.items.size() == 2, "%d has both things on: %s" % [s, c.build.items])
		_ok(c.build.car == Net.players[s].car, "and sits in the right car, %s" % c.build.car)
	Game.cars._build(6, Build.start("repo").pack())
	_ok(not Game.run._kept.has(6), "nothing is kept for an empty chair")
	print("EARLY %s" % ("%d PROBLEMS" % bad if bad else "all good"))
	get_tree().quit(1 if bad else 0)


func _ok(yes: bool, what: String) -> void:
	bad += 0 if yes else 1
	print("  %s %s" % ["ok " if yes else "BAD", what])
