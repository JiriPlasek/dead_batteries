extends Node
## A row of poses of one crowd model, for finding the right moment of a clip without the graphics card.
##   GODOT_ARGS="--headless --fixed-fps 120" bash tools/dev/run.sh -t 120 tools/dev/poses.gd --id=spider [--clips=jump,attack] [--n=8] [--down] [--side]
## Then: python tools/dev/sketch.py poses_spider_jump ...
## --down: head down, as on a thread. --side: seen from the side.

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.host(false)
	Game.run.start(2)
	for i in 60:
		await get_tree().physics_frame
	var sketch: GDScript = load("C:/github/personal/dead_batteries/.cache/wt/enemies/tools/dev/sketch.gd")
	var id := App.opt("id", "spider")
	var m := CrowdModel.fetch(id)
	Game.horde.view.models[id] = m
	Game.horde.wipe()
	var clips := App.opt("clips", ",".join(m.anims.keys())).split(",")
	var n := int(App.opt("n", "8"))
	var gap := float(App.opt("gap", "3.4"))
	var mid := Vector3(0.0, Game.arena.map.data.height(0.0, 0.0) + (4.0 if App.has("down") else 0.0), 0.0)
	for c in clips:
		var a := m.anim(StringName(c))
		m.begin()
		var secs := ""
		for i in n:
			var k := float(i) / maxf(n - 1.0, 1.0)
			var b := Basis(Vector3.UP, float(App.opt("yaw", "0.6")) + PI)
			if App.has("side"):
				b = Basis(Vector3.UP, PI * 0.5)
			var p := mid + Vector3((i % 4 - 1.5) * gap, -(i / 4) * gap * 0.0, (i / 4) * -gap * 1.2)
			if App.has("down"):
				b = b * Basis(Vector3.RIGHT, -PI * 0.5)
				p.y += (i / 4) * gap * 0.5
			m.add(Transform3D(b, p), Color(1, 0, 0, 0), Color(a.x + k * a.y, 0, 0, 0), false)
			secs += " %.2f" % (k * a.z)
		var eye := mid + Vector3(0.0, 2.6 + gap * 0.4, gap * 2.6)
		sketch.call("take", "poses_%s_%s" % [id, c], Transform3D(Basis.looking_at(mid + Vector3(0, 0.6, -gap * 0.5) - eye), eye), 55.0)
		print("%s: seconds%s" % [c, secs])
	get_tree().quit()
