extends Node
## Pictures of the room.  --people=ron,denise --views=name:x,y,z:x,y,z:fov[:focus];... or names from room.json
## [--clip=idle_controller] [--t=1.0] [--menu=main|lobby] [--off=lamp,...] [--nofog] [--noglow] [--dead]
const OUT := "C:/github/personal/dead_batteries/shots/dev/room_%s.jpg"


func _ready() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	Game.arena.open(0)
	var room := Game.room
	var crew := Game.crew
	crew.open_shop()
	if App.has("dead"):
		# The big one has fallen by the time we look up.
		Game.boss.hear("die", [Net.now(), Game.boss._start, Game.boss.yaw])
		for i in 420:
			await get_tree().process_frame
	room.enter()
	var who := App.opt("people", "ron,denise,kev,pat").split(",", false)
	for i in who.size():
		var q := crew.seat(i, who[i])
		q.base = App.opt("clip", "idle_controller")
		q.person.play(q.base, 0.0, 1.0, randf() * 2.0)
		q.look = Room.on_table(Vector3(randf_range(-60, 60), 0, randf_range(-60, 60)))
		if App.has("cars"):
			crew.park(i, Content.car_ids()[i])
	for l in App.opt("off").split(",", false):
		room.lamps[l].visible = false
	if App.has("nofog"):
		room.env.volumetric_fog_enabled = false
	if App.has("noglow"):
		room.env.glow_enabled = false
	for i in int(float(App.opt("t", "1.0")) * 60.0):
		await get_tree().process_frame
	room.cam.free = true
	for v in App.opt("views", "menu").split(";"):
		var a := v.split(":")
		if a.size() < 3:
			var w := room.view(a[0])
			room.cam.aim(w.at, w.to, w.fov)
		else:
			var at := a[1].split_floats(",")
			var to := a[2].split_floats(",")
			room.cam.aim(Vector3(at[0], at[1], at[2]), Vector3(to[0], to[1], to[2]), float(a[3]), float(a[4]) if a.size() > 4 else 0.0, a.size() > 4)
		for k in 24:
			await get_tree().process_frame
		await App.shot(OUT % a[0])
		print("%s: %d draws, %.2fM tris, gpu %.1f ms, video memory %.0f MB" % [a[0], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6,
			RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0])
	get_tree().quit()
