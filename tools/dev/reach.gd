extends Node
## Can everybody reach the table? Prints where hips, shoulder and hand end up for near and far places, for each of the regulars.
##   GODOT_ARGS="--headless --fixed-fps 60" tools/dev/run.sh tools/dev/reach.gd [--people=ron,pat] [--eyes]


func _ready() -> void:
	Game.arena.open(0)
	Net.host(false)
	Game.room.build()
	Game.room.enter()
	var who := Content.human_ids()
	if App.has("people"):
		who.assign(App.opt("people").split(","))
	for id in who:
		Game.crew.empty()
		var q := Game.crew.seat(0, id, 0)
		q.bending = true
		q.base = "place_hand"
		q.person.play(q.base, 0.0)
		if App.has("eyes"):
			q.eyes = true
		for depth: float in [Placing.NEAR, 1.2, Placing.FAR]:
			for y: float in [Placing.HOVER, 0.02]:
				q.hand = Crew.over(q.s, depth, Room.TABLE_Y + y)
				for i in 90:
					await get_tree().process_frame
				var w := Crew.way(q.s)
				var s := ""
				for b: String in ["Hips", "RightUpperArm", "RightHand", "LeftHand", "Head", "LeftFoot"]:
					var p := w.affine_inverse() * q.person.spot(b)
					s += "  %s %.2f/%.2f/%.2f" % [b, -p.z, p.y, p.x]
				print("%-12s depth %.2f high %.2f  bow %.2f lie %.2f  miss %.3f%s" % [id, depth, y, q.bow, q.lie, q.miss, s])
	get_tree().quit()
