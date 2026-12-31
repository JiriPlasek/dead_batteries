extends Node
## Films putting the cars on the table, from my own eyes and from outside.  --by-hand [--bots=3] [--eyes] [--close] [--car=repo] [--human=ron]
const OUT := "C:/github/personal/dead_batteries/shots/dev/hands_%s.jpg"
var shots := 0


func _ready() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	Profile.data["human"] = App.opt("human", "ron")
	Profile.data["car"] = App.opt("car", "repo")
	Game.arena.open(0)
	Game.room.build()
	Net.host(false)
	for i in int(App.opt("bots", "3")):
		Net.add_bot()
	Game.run.start(0)
	Game.main.menu.visible = false
	Game.run.ends = Net.now() + 60.0
	Game.placing.until = Net.now() + 60.0
	for i in 40:
		await get_tree().process_frame
	await _shot("0_start")
	var p := Game.placing.puts[Net.my_slot]
	for step: Array in [["1_near", 0.25, -0.2], ["2_far", -0.6, 0.6], ["3_side", 1.2, -0.1]]:
		for i in 45:
			Game.placing._shove(p, float(step[1]) / 45.0, float(step[2]) / 45.0)
			await get_tree().process_frame
		for i in 20:
			await get_tree().process_frame
		await _shot(step[0])
		var q: Crew.Seat = Game.crew.seats[Net.my_slot]
		print("   bow %.2f lie %.2f hand %s wrist %s spot %s" % [q.bow, q.lie, q.hand, q.person.spot("RightHand"), p.spot])
	if App.has("side"):
		var q: Crew.Seat = Game.crew.seats[Net.my_slot]
		Game.placing.set_process(false)
		q.person.headless(false)
		var a := Crew.over(q.s, 1.4, 1.75, 2.0)
		Game.room.cam.free = true
		Game.room.cam.aim(a, Crew.over(q.s, 0.8, 0.9), 50.0)
		for i in 10:
			await get_tree().process_frame
		await _shot("4_side")
		Game.placing.set_process(true)
	p.clicked = true
	if App.has("close"):
		# Slowly, and from close by: is the finger on the switch when it clicks?
		var q: Crew.Seat = Game.crew.seats[Net.my_slot]
		Engine.time_scale = 0.12
		var i := 0
		while p.t < 1.3 and Game.placing.puts.has(Net.my_slot):
			await get_tree().process_frame
			if p.t > i * 0.06:
				await _shot("close_%02d" % i)
				print("t %.2f flick %.2f miss %.4f" % [p.t, q.flick, q.miss])
				i += 1
		get_tree().quit()
		return
	for f in 24:
		for i in 6:
			await get_tree().process_frame
		await _shot("5_down%02d" % f)
	var c := Game.my_car()
	print("car stands %.3f above the ground, phase %d, cars %d" % [c.global_position.y - Game.ground(c.global_position), Game.run.phase, Game.cars.all.size()])
	for i in 100:
		await get_tree().process_frame
	await _shot("6_later")
	print("phase %d, cars %d, waiting %d" % [Game.run.phase, Game.cars.all.size(), Game.placing.waiting()])
	get_tree().quit()


func _shot(n: String) -> void:
	await App.shot(OUT % n)
	shots += 1
