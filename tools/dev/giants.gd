extends Node
## The people round the table as whoever drives sees them.  --by-hand [--bots=3]
const OUT := "C:/github/personal/dead_batteries/shots/dev/giants_%s.jpg"


func _ready() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	Game.arena.open(0)
	Game.room.build()
	Net.host(false)
	for i in int(App.opt("bots", "3")):
		Net.add_bot()
	Game.run.start(0)
	Game.main.menu.visible = false
	Game.placing.until = Net.now()
	for i in 260:
		await get_tree().process_frame
	Game.horde.calm = true
	print("phase %d, big %s, seats %d" % [Game.run.phase, Game.crew.big, Game.crew.seats.size()])
	var cam := Game.arena.cam
	cam.locked = true
	var k := 0
	for s: int in Game.crew.seats:
		var q := Game.crew.seats[s]
		var at := Room.off_table(Crew.way(q.s).origin)
		var from := at * 0.45
		from.y = Game.ground(from) + 4.0
		cam.global_transform = Transform3D(Basis.looking_at((at + Vector3.UP * 62.0) - from), from)
		cam.fov = 72.0
		for i in 10:
			await get_tree().process_frame
		await App.shot(OUT % ("%d_%s" % [k, q.person.id]))
		if k == 0:
			for clip: String in ["cheer", "facepalm", "slam_table", "point", "drink"]:
				Game.crew.act(s, clip)
				for i in 28:
					await get_tree().process_frame
				await App.shot(OUT % ("0_" + clip))
				for i in 60:
					await get_tree().process_frame
		k += 1
	var vp := get_viewport().get_viewport_rid()
	print("gpu %.1f ms, tris %.2fM" % [RenderingServer.viewport_get_measured_render_time_gpu(vp), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6])
	get_tree().quit()
