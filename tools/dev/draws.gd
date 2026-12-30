extends Node
## What the map's draw calls consist of: hides one kind of thing after the other.  --at=x,y,z --look=x,y,z


func _ready() -> void:
	var vp := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp, true)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Game.arena.open(0)
	var m := Game.arena.map
	var cam := Camera3D.new()
	cam.fov = 75.0
	cam.far = 1500.0
	get_tree().root.add_child(cam)
	cam.current = true
	var a := App.opt("at", "-60,5,6").split_floats(",")
	var b := App.opt("look", "60,0,0").split_floats(",")
	cam.look_at_from_position(Vector3(a[0], a[1], a[2]), Vector3(b[0], b[1], b[2]))
	Game.arena.cam.global_position = cam.global_position
	var kinds: Dictionary[String, Array] = {}
	var surf: Dictionary[String, int] = {}
	var all: Array[Node] = m.find_children("*", "GeometryInstance3D", true, false)
	for n in all:
		var g := n as GeometryInstance3D
		var up: Node = g
		while up.get_parent() != m and up.get_parent() != m.visual:
			up = up.get_parent()
		var k := "%s/%s" % [g.get_class(), str(up.name).rstrip("0123456789_@")]
		if g is MultiMeshInstance3D:
			k = "MultiMesh"
		if not kinds.has(k):
			kinds[k] = []
			surf[k] = 0
		kinds[k].append(g)
		var mesh: Mesh = (g as MeshInstance3D).mesh if g is MeshInstance3D else ((g as MultiMeshInstance3D).multimesh.mesh if g is MultiMeshInstance3D else null)
		surf[k] += mesh.get_surface_count() if mesh else 0
	await _wait(40)
	await _say(vp, "everything", 0, 0)
	var keys := kinds.keys()
	keys.sort_custom(func(x: String, y: String) -> bool: return surf[x] > surf[y])
	for k: String in keys.slice(0, int(App.opt("top", "14"))):
		for g: GeometryInstance3D in kinds[k]:
			g.visible = false
		await _wait(6)
		await _say(vp, "without " + k, kinds[k].size(), surf[k])
		for g: GeometryInstance3D in kinds[k]:
			g.visible = true
	get_tree().quit()


func _say(vp: RID, what: String, n: int, s: int) -> void:
	var c := 0.0
	var g := 0.0
	for i in 40:
		await get_tree().process_frame
		c += RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu()
		g += RenderingServer.viewport_get_measured_render_time_gpu(vp)
	var vis := RenderingServer.viewport_get_render_info(vp, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
	var sh := RenderingServer.viewport_get_render_info(vp, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
	print("%-46s n %4d surf %4d | visible %4d shadow %4d  cpu %.2f gpu %.2f" % [what, n, s, vis, sh, c / 40, g / 40])


func _wait(n: int) -> void:
	for i in n:
		await get_tree().process_frame
