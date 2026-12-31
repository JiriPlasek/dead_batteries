extends Node
## What the rehearsal of the next act costs on a graphics card that has never seen it: builds the next map right after the
## start and says which pieces were in sight for the first time when the picture stood still.
##   DEV_DATA=$PWD/.cache/cold6 tools/dev/run.sh -t 400 -r 1920x1080 tools/dev/rehearse.gd --full [--act=1] [--over=60] [--room]
##   --room: while people sit at the table instead of driving


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	while not Game.main.menu.visible:
		await get_tree().process_frame
	Game.main.menu.close()
	Net.host(false)
	Game.run.start(0)
	while Game.run.phase != Run.P.INTRO and not App.has("room"):
		if Game.placing.puts.has(0):
			Game.placing.puts[0].clicked = true
		await get_tree().process_frame
	for i in 90:
		await get_tree().process_frame
	if App.has("room"):
		for p: Placing.Put in Game.placing.puts.values():
			p.until += 100.0
	var s := (load("C:/github/personal/dead_batteries/tools/dev/stalls.gd") as GDScript).new() as Node
	s.set(&"over", float(App.opt("over", "60")))
	s.set(&"note", _told)
	add_child(s)
	var t := Time.get_ticks_msec()
	Game.arena.prepare(int(App.opt("act", "1")))
	while not Game.arena.prepared(int(App.opt("act", "1"))):
		await get_tree().process_frame
	print("REHEARSE ready after %.1f s" % ((Time.get_ticks_msec() - t) / 1000.0))
	for i in 20:
		await get_tree().process_frame
	get_tree().quit()


func _told() -> String:
	var r := Game.main.get_node_or_null("Rehearsal") as Rehearsal
	if r == null:
		return "no rehearsal, looks to learn %d" % Game.arena._looks.size()
	var out := "todo %d, on %d;" % [r._todo.size(), r._on.size()]
	for o: Array in r._on:
		if int(o[1]) == Rehearsal.SOAK or int(o[1]) == 0:
			var g: GeometryInstance3D = o[0]
			out += "  %s %s" % ["SHOWN" if int(o[1]) else "new", g.name]
			var mesh: Mesh = (g as MeshInstance3D).mesh if g is MeshInstance3D else (g as MultiMeshInstance3D).multimesh.mesh
			for i in mesh.get_surface_count():
				var m: Material = g.material_override
				if m == null and g is MeshInstance3D:
					m = (g as MeshInstance3D).get_surface_override_material(i)
				if m == null:
					m = mesh.surface_get_material(i)
				if m is ShaderMaterial:
					out += " [%s]" % (m as ShaderMaterial).shader.resource_path.get_file()
				elif m is BaseMaterial3D:
					var b := m as BaseMaterial3D
					out += " [std t%d c%d s%d %s]" % [b.transparency, b.cull_mode, b.shading_mode, b.resource_path.get_file().left(24)]
	return out
