extends Node
## Drives a line on the real map and photographs it.  --line=town|canyon|pipe|quarry|rim  --car=repo

const LINES: Dictionary[String, Array] = {
	"town": [Vector3(-90, 1, 0), [Vector2(-40, 7), Vector2(15, 2), Vector2(60, -9.5), Vector2(105, -19), Vector2(170, -30)]],
	"canyon": [Vector3(-60, 0, -106), [Vector2(-20, -116), Vector2(40, -100), Vector2(80, -108), Vector2(100, -70), Vector2(150, -45), Vector2(125, 0), Vector2(156, 30), Vector2(150, 80)]],
	"pipe": [Vector3(-106, -11, 112), [Vector2(-94, 103), Vector2(-81, 94), Vector2(-45, 72), Vector2(8, 56), Vector2(62, 40), Vector2(100, 26), Vector2(124, 20)]],
	"quarry": [Vector3(-90, 1, 56), [Vector2(-104, 66), Vector2(-120, 90), Vector2(-160, 110), Vector2(-170, 140), Vector2(-120, 176), Vector2(-80, 130)]],
	"rim": [Vector3(-180, 1, 0), [Vector2(-214, -20), Vector2(-219, -70), Vector2(-214, -120), Vector2(-150, -150)]],
}


func _ready() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	Net.host(false)
	var a := Game.arena
	a.open(0)
	var names: PackedStringArray = App.opt("line", "town").split(",")
	for line in names:
		var L: Array = LINES[line]
		var pts: Array = L[1]
		var p: Vector3 = L[0]
		p.y = maxf(p.y, a.map.data.height(p.x, p.z) + 0.3) if line != "pipe" else -11.6
		var first: Vector2 = pts[0]
		var yaw := atan2(-(first.x - p.x), -(first.y - p.z))
		var c := a.cars.spawn(0, Build.start(App.opt("car", "repo")), Transform3D(Basis(Vector3.UP, yaw), p))
		a.cam.follow(c)
		a.cam.current = true
		Game.driver.car = null
		var i := 0
		var t := 0.0
		var next_shot := 1.0
		var n := 0
		var gpu := 0.0
		var frames := 0
		while i < pts.size() and t < 16.0:
			await get_tree().physics_frame
			t += 1.0 / 120.0
			var q: Vector2 = pts[i]
			var to := Vector2(q.x - c.global_position.x, q.y - c.global_position.z)
			if to.length() < 9.0:
				i += 1
				continue
			var want := atan2(-to.x, -to.y)
			var err := wrapf(want - c.global_basis.get_euler().y, -PI, PI)
			c.control.steer = clampf(-err * 2.2, -1.0, 1.0)
			c.control.throttle = 1.0
			c.control.boost = absf(err) < 0.25 and t > 1.0 and c.battery > 20.0
			c.control.slide = absf(err) > 0.9 and c.speed > 14.0
			var vy := atan2(-c.linear_velocity.x, -c.linear_velocity.z)
			a.cam.yaw = lerp_angle(a.cam.yaw, vy, 0.03)
			a.cam.pitch = lerpf(a.cam.pitch, -0.13, 0.05)
			frames += 1
			gpu += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
			if t > next_shot:
				next_shot += float(App.opt("every", "1.3"))
				await App.shot("C:/github/personal/dead_batteries/shots/dev/drive_%s_%d.jpg" % [line, n])
				print("%s %d t %.1f pos %.0v speed %.0f grounded %s up %.2f wheels %d" % [line, n, t, c.global_position, c.speed, c.grounded, c.global_basis.y.y, c.wheels_down])
				n += 1
		print("%s done in %.1fs, reached %d of %d, gpu %.1f ms avg" % [line, t, i, pts.size(), gpu / maxf(frames, 1)])
	get_tree().quit()
