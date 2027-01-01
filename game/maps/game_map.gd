class_name GameMap
extends Node3D
## One act's map: everything you see (`visual`, which can also stand on the table in the room at 1/64 scale) and
## everything you hit (`solid`, always life size).

const CHUNK := 32
const CHUNKS := 14
const REGION := 75.0

const AWAY := -4000.0                    ## Where the solid half of a map waits until it is wanted.

signal _on_with_it

var id := ""
var data: MapData
var flow: Flow                           ## Who can walk where. Belongs to the map, because it takes a while to work out.
var grown := false                       ## Everything is there.
var slice := 0.0                         ## Milliseconds of every picture that may go into building. 0: all of it at once.
var visual := Node3D.new()
var solid := Node3D.new()
var ground := Node3D.new()
var fans: Array[Node3D] = []
var litter: Litter
var glass := Glass.new()
var lamps := Lamps.new()
var ground_mat: ShaderMaterial
var fx: Dictionary[String, PackedStringArray] = {}
var missing: Array[String] = []
var _shadows: Dictionary[String, ArrayMesh] = {}

var _arrays: Array[Array] = []
var _near: Array[GeometryInstance3D] = []
var _far: Array[GeometryInstance3D] = []
var _rim: MeshInstance3D
var _figure: Node3D
var _hums: Array[AudioStreamPlayer3D] = []               ## What can be heard on it, as long as somebody drives there.
var _on_table := false
var _since := 0
var _thread: Thread
var _worked: Dictionary[String, MeshKit.Out] = {}        ## Shapes that were worked out on another core.
var _pipe: Array[MeshKit.Out] = []                       ## The storm drain in pieces: inside, outside, inside, ...
var _groups: Dictionary[String, Array] = {}              ## Plants, rocks and rubbish that are drawn together.


func _init() -> void:
	name = "Map"
	visual.name = "Visual"
	solid.name = "Solid"
	solid.top_level = true               # What is hit stays life size and where it is, also while the rest stands on the table.
	lamps.name = "Lamps"
	add_child(lamps)
	add_child(visual)
	add_child(solid)
	visual.add_child(ground)
	visual.add_child(glass)


## The whole map, now.
static func build(id_: String) -> GameMap:
	var m := GameMap.new()
	m.id = id_
	m._grow()
	return m


## The same a little at a time, while something else is being played: `ms` out of every picture. Stays out of sight and out of
## reach until `appear`.
static func sprout(id_: String, under: Node3D, ms := 3.0) -> GameMap:
	var m := GameMap.new()
	m.id = id_
	m.name = "NextMap"
	m.slice = ms
	m.visual.visible = false
	m.glass.process_mode = Node.PROCESS_MODE_DISABLED
	m.solid.position.y = AWAY
	under.add_child(m)
	m._grow()
	return m


## Wanted now: whatever is still missing is built at once.
func appear() -> void:
	slice = 0.0
	while not grown:
		_on_with_it.emit()
	name = "Map"
	visual.visible = true
	solid.position.y = 0.0
	litter.process_mode = Node.PROCESS_MODE_INHERIT
	glass.process_mode = Node.PROCESS_MODE_INHERIT


func _grow() -> void:
	_since = Time.get_ticks_usec()
	if slice > 0.0:
		Early.ask(id)
		_thread = Thread.new()
		_thread.start(_work_out, Thread.PRIORITY_LOW)
		while slice > 0.0:
			var there := Early.there()         # Has to be asked again and again, or nothing is fetched.
			if there and not _thread.is_alive():
				break
			await _on_with_it
		_thread.wait_to_finish()
		_thread = null
	else:
		_work_out()
	await _build_ground()
	_build_rim()
	await _breathe()
	await _build_tunnel()
	await _build_structures()
	_build_rim_lamps()
	_build_beams()
	_build_embers()
	await _build_props()
	_worked.clear()
	_pipe.clear()
	_groups.clear()
	grown = true


## Everything that is only arithmetic. Touches nothing that can be seen or hit.
func _work_out() -> void:
	data = MapData.read(id)
	flow = Flow.new()
	flow.setup(data)
	_arrays.resize(CHUNKS * CHUNKS * 3)
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(_chunk, CHUNKS * CHUNKS, -1, slice <= 0.0))
	_worked["rim"] = _rim_shape().work_out()
	_pipe_shapes()
	_sort_props()


## Leaves the rest for the next picture when this one has had its share.
func _breathe() -> void:
	if slice > 0.0 and Time.get_ticks_usec() - _since > slice * 1000.0:
		await _on_with_it


func _exit_tree() -> void:
	if _thread:
		_thread.wait_to_finish()
		_thread = null


# --- Ground ---------------------------------------------------------------------------------------------------------

func _build_ground() -> void:
	ground_mat = ShaderMaterial.new()
	ground_mat.shader = preload("res://maps/terrain.gdshader")
	for k: String in ["m_normal", "m_splat", "m_masks"]:
		ground_mat.set_shader_parameter(k, ImageTexture.create_from_image({"m_normal": data.slopes, "m_splat": data.splat, "m_masks": data.masks}[k]))
		await _breathe()
	# Distance from the road and along it; on a map with a runway the same two numbers once more for that.
	var two := data.road.size() == MapData.N * MapData.N * 2
	ground_mat.set_shader_parameter("m_road", ImageTexture.create_from_image(
		Image.create_from_data(MapData.N, MapData.N, false, Image.FORMAT_RGF if two else Image.FORMAT_RGBAF, data.road.to_byte_array())))
	await _breathe()
	var lines := "res://maps/%s/lines.png" % data.id
	if ResourceLoader.exists(lines):
		ground_mat.set_shader_parameter("m_lines", load(lines))
		ground_mat.set_shader_parameter("lines_on", 1.0)
	var look: Dictionary = GROUND.get(data.id, GROUND["desert"])
	for k: String in look:
		if look[k] is Array:
			var set_: String = look[k][0]
			ground_mat.set_shader_parameter(k + "_d", Surfaces.tex(set_, "diff"))
			ground_mat.set_shader_parameter(k + "_n", Surfaces.tex(set_, "nor"))
			ground_mat.set_shader_parameter(k + "_a", Surfaces.tex(set_, "arm"))
			ground_mat.set_shader_parameter(k + "_tint", Color(str(look[k][1])))
			await _breathe()
		else:
			ground_mat.set_shader_parameter(k, look[k])
	var ranges: Array[Vector2] = [Vector2(0, 88), Vector2(88, 190), Vector2(190, 0)]
	for i in CHUNKS * CHUNKS:
		for l in 3:
			var arr: Array = _arrays[i * 3 + l]
			if (arr[Mesh.ARRAY_INDEX] as PackedInt32Array).is_empty():
				continue
			var mesh := ArrayMesh.new()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			var mi := MeshInstance3D.new()
			mi.mesh = mesh
			mi.material_override = ground_mat
			mi.visibility_range_begin = ranges[l].x
			mi.visibility_range_end = ranges[l].y
			mi.extra_cull_margin = 1.0
			mi.set_meta("range", ranges[l])
			mi.set_meta("lod", l)
			ground.add_child(mi)
			_near.append(mi)
		await _breathe()
	_arrays.clear()

	var body := _body(solid, "Ground")
	var shape := HeightMapShape3D.new()
	shape.map_width = MapData.N
	shape.map_depth = MapData.N
	shape.map_data = data.solid_h
	var cs := CollisionShape3D.new()
	cs.shape = shape
	body.add_child(cs)
	await _breathe()


const FLUSH: Array[String] = ["runway_light"]                ## Let into the ground: nothing to bump into.

## The sky painted on the edge of the table (tools/maps/mural.py). bare: from where to where nobody finished it, glow: how
## much the glow paint shines, lamps: so many light it from the top edge, extra_at: two painted tunnels where the road ends.
const MURAL: Dictionary[String, Dictionary] = {
	"desert": {"bare": Vector2(0.5796, 0.6193), "extra_at": Vector2(0.8811, 0.3361)},
	"area": {"bare": Vector2(0.8718, 0.9166), "glow": 1.5, "lamps": 44.0},
}
const GROUND: Dictionary[String, Dictionary] = {
	"desert": {
		"sand": ["gravelly_sand", "d9d2c4"], "gravel": ["dry_ground_rocks", "d8cfc0"], "mud": ["mud_cracked_dry_03", "ddd6c8"],
		"dirt": ["sandy_gravel_02", "cfc4b2"], "yard": ["dirty_concrete", "b9ad9a"], "cliff": ["cliff_side", "e6cdb8"],
		"road": ["asphalt_02", "8f8a84"], "desat": 0.5, "wash": Color(0.80, 0.72, 0.60),
	},
	"area": {
		"sand": ["gravelly_sand", "cfcabf"], "gravel": ["dry_ground_rocks", "c4bfb6"], "mud": ["mud_cracked_dry_03", "e2ded4"],
		"dirt": ["sandy_gravel_02", "b9b0a2"], "yard": ["concrete_floor_worn_001", "a8a59c"], "cliff": ["rock_boulder_cracked", "b8b0a4"],
		"road": ["asphalt_02", "77767a"], "desat": 0.6, "wash": Color(0.72, 0.70, 0.66), "strata": 0.0,
		"runway_on": 1.0, "slab": 6.0, "wet": 1.0, "ember": 1.0, "paint_colour": Color(0.70, 0.52, 0.10),
	},
	"floor": {
		"sand": ["concrete_floor_worn_001", "a39a86"], "gravel": ["gravelly_sand", "d9d2c4"], "mud": ["dirty_concrete", "8a9488"],
		"dirt": ["sandy_gravel_02", "8d8579"], "yard": ["dirty_concrete", "7d7466"], "cliff": ["concrete_floor_worn_001", "8a8a84"],
		"road": ["asphalt_02", "77767a"], "desat": 0.2, "wash": Color(0.80, 0.76, 0.68), "strata": 0.0, "road_on": 0.0,
	},
}


## Fills the arrays of the three detail levels of one chunk. Runs on worker threads.
func _chunk(index: int) -> void:
	var cx := (index % CHUNKS) * CHUNK
	var cz := (index / CHUNKS) * CHUNK
	for l in 3:
		var step: int = [1, 2, 4][l]
		var n := CHUNK / step + 1
		var v := PackedVector3Array()
		var nr := PackedVector3Array()
		var idx := PackedInt32Array()
		var hole := PackedByteArray()
		v.resize(n * n)
		nr.resize(n * n)
		hole.resize(n * n)
		for z in n:
			for x in n:
				var gi := (cz + z * step) * MapData.N + cx + x * step
				var k := z * n + x
				v[k] = Vector3(cx + x * step - MapData.HALF, data.h[gi], cz + z * step - MapData.HALF)
				nr[k] = data.normals[gi]
				hole[k] = data.holes[gi]
		for z in n - 1:
			for x in n - 1:
				var a := z * n + x
				if hole[a] + hole[a + 1] + hole[a + n] + hole[a + n + 1] > 0:
					continue
				idx.append_array([a, a + 1, a + n, a + 1, a + n + 1, a + n])
		# Skirts hide the seams between detail levels.
		for side in 4:
			var base := v.size()
			for k in n:
				var src: int = [k, (n - 1) * n + k, k * n, k * n + n - 1][side]
				v.append(v[src] - Vector3(0, 1.6, 0))
				nr.append(nr[src])
			for k in n - 1:
				var p: int = [k, (n - 1) * n + k, k * n, k * n + n - 1][side]
				var q: int = [k + 1, (n - 1) * n + k + 1, (k + 1) * n, (k + 1) * n + n - 1][side]
				if hole[p] + hole[q] > 0:
					continue
				if side == 0 or side == 3:
					idx.append_array([p, base + k, q, q, base + k, base + k + 1])
				else:
					idx.append_array([p, q, base + k, q, base + k + 1, base + k])
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = v
		a[Mesh.ARRAY_NORMAL] = nr
		a[Mesh.ARRAY_INDEX] = idx
		_arrays[index * 3 + l] = a


func _body(parent: Node3D, n: String) -> StaticBody3D:
	var b := StaticBody3D.new()
	b.name = n
	b.collision_layer = 1
	b.collision_mask = 0
	var pm := PhysicsMaterial.new()
	pm.friction = 0.25
	pm.bounce = 0.1
	b.physics_material_override = pm
	parent.add_child(b)
	return b


static func _tri_shape(faces: PackedVector3Array) -> CollisionShape3D:
	var s := ConcavePolygonShape3D.new()
	s.backface_collision = true
	s.set_faces(faces)
	var cs := CollisionShape3D.new()
	cs.shape = s
	return cs


# --- Rim ------------------------------------------------------------------------------------------------------------

func _rim_shape() -> MeshKit.Out:
	var r := 16.0
	var prof := PackedVector2Array()
	var nor := PackedVector2Array()
	for k in 25:
		var a := PI * 0.5 * k / 24.0
		prof.append(Vector2(sin(a) * r, r - cos(a) * r))
		nor.append(Vector2(-sin(a), cos(a)))
	for p: Vector2 in [Vector2(16.0, 21.4), Vector2(16.25, 22.1), Vector2(16.9, 22.5), Vector2(25.5, 22.5), Vector2(26.2, 22.1), Vector2(26.5, 21.4), Vector2(26.5, -14.0)]:
		prof.append(p)
	for q: Vector2 in [Vector2(-1, 0.1), Vector2(-0.75, 0.6), Vector2(-0.1, 1), Vector2(0.1, 1), Vector2(0.75, 0.6), Vector2(1, 0.1), Vector2(1, 0)]:
		nor.append(q.normalized())
	return MeshKit.sweep(MeshKit.ring_frames(MapData.HALF - r, 32.0), prof, nor, true, Callable(),
		func(k: int, _s: float) -> Color: return Color(lerpf(0.75, 1.0, clampf(k / 14.0, 0.0, 1.0)), 0.0, 0.5))


func _build_rim() -> void:
	var out := _worked["rim"]
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://maps/rim.gdshader")
	var look: Dictionary = GROUND.get(data.id, GROUND["desert"])
	mat.set_shader_parameter("sand_d", Surfaces.tex(look["sand"][0], "diff"))
	mat.set_shader_parameter("sand_n", Surfaces.tex(look["sand"][0], "nor"))
	mat.set_shader_parameter("sand_tint", Color(str(look["sand"][1])))
	mat.set_shader_parameter("wood_d", Surfaces.tex("plywood", "diff"))
	mat.set_shader_parameter("wood_n", Surfaces.tex("plywood", "nor"))
	mat.set_shader_parameter("wood_a", Surfaces.tex("plywood", "arm"))
	if MURAL.has(data.id):
		var around := 0.0
		for p: Vector2 in out.uv:
			around = maxf(around, p.y)
		mat.set_shader_parameter("mural", load("res://assets/textures/mural/mural_%s.jpg" % data.id))
		mat.set_shader_parameter("mural_on", 1.0)
		mat.set_shader_parameter("around", around)
		for k: String in MURAL[data.id]:
			mat.set_shader_parameter(k, MURAL[data.id][k])
		if MURAL[data.id].has("extra_at"):
			mat.set_shader_parameter("extra", load("res://assets/textures/mural/mural_%s_extra.png" % data.id))
	_rim = MeshInstance3D.new()
	_rim.name = "Rim"
	_rim.mesh = out.mesh(null, mat)
	visual.add_child(_rim)
	_body(solid, "RimBody").add_child(_tri_shape(out.faces()))


## The lamps somebody has clamped to the top edge so that the painted sky can be seen at night. What they throw on it is in
## rim.gdshader, which has to know their number.
func _build_rim_lamps() -> void:
	var n := int(MURAL.get(data.id, {}).get("lamps", 0.0))
	if n == 0:
		return
	var model: Node3D = (load("res://assets/structures/rim_lamp.glb") as PackedScene).instantiate()
	Surfaces.dress(model)
	var src := model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _dressed(src)
	mm.instance_count = n
	var foot := BoxShape3D.new()
	foot.size = Vector3(1.9, 0.9, 3.6)
	var body := _body(solid, "RimLamps")
	for i in n:
		var at := _on_the_edge((i + 0.5) / n)
		mm.set_instance_transform(i, at)
		var cs := CollisionShape3D.new()
		cs.shape = foot
		cs.transform = at * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.45, 1.9))
		body.add_child(cs)
	var mi := MultiMeshInstance3D.new()
	mi.name = "RimLamps"
	mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_rim.add_child(mi)                      # Belongs to the edge: stays up when the rest sinks into the table.
	model.free()


## A mesh that wears what was put over it.
static func _dressed(from: MeshInstance3D) -> Mesh:
	var m := from.mesh.duplicate() as Mesh
	for i in m.get_surface_count():
		var over := from.get_surface_override_material(i)
		if over:
			m.surface_set_material(i, over)
	return m


## In front of one of the tunnels that are only painted on the wall?
func painted_road(p: Vector3) -> bool:
	var at: Vector2 = MURAL.get(data.id, {}).get("extra_at", Vector2(-1.0, -1.0))
	for share: float in [at.x, at.y]:
		if share >= 0.0:
			var q := _on_the_edge(share).origin
			if Vector2(p.x - q.x, p.z - q.z).length() < 26.0:
				return true
	return false


## Somebody has been round between two waves and put everything back.
func tidy() -> void:
	litter.tidy()
	glass.tidy()


## A place on the top edge of the table, so far (0..1) of the way round, clockwise from the north-west corner. -Z looks in.
static func _on_the_edge(share: float) -> Transform3D:
	const CORNER := 32.0
	var foot := MapData.HALF - 16.0
	var side := 2.0 * (foot - CORNER)
	var quarter := side + PI * 0.5 * CORNER
	var s := fposmod(share, 1.0) * 4.0 * quarter
	var turn := Basis(Vector3.UP, -PI * 0.5 * floorf(s / quarter))
	var q := fmod(s, quarter)
	var out := Vector3(0, 0, -1)
	var p := Vector3(q - side * 0.5, 0.0, -foot)
	if q > side:
		var a := (q - side) / CORNER
		out = Vector3(sin(a), 0.0, -cos(a))
		p = Vector3(side * 0.5, 0.0, -side * 0.5) + out * CORNER
	p += out * 16.9
	p.y = 22.5
	return Transform3D(turn * Basis(Vector3.UP.cross(out), Vector3.UP, out), turn * p)


# --- Shafts of light ------------------------------------------------------------------------------------------------

## What lifts a car that drives into it (Car._lifted does the lifting).
func _build_beams() -> void:
	for b: Dictionary in data.beams:
		var tall := float(b["y1"]) - float(b["y0"])
		var cone := BeamCone.make(Color(0.30, 0.78, 1.0), float(b["r"]), float(b["r"]), 26.0)
		cone.name = "Beam"
		cone.position = Vector3(float(b["x"]), float(b["y1"]), float(b["z"]))
		cone.reach(tall, 1.0)
		visual.add_child(cone)
		lamps.add(cone.lamp)
		var low := OmniLight3D.new()
		low.light_color = Color(0.30, 0.78, 1.0)
		low.light_energy = 5.0
		low.omni_range = 16.0
		low.omni_attenuation = 1.2
		low.position = Vector3(cone.position.x, float(b["y0"]) + 2.2, cone.position.z)
		visual.add_child(low)
		lamps.add(low)
		var hum := Sfx.loop3d("silo_lift_loop", low, 0.0)
		if hum:
			_hums.append(hum)


## Where the ground still glows in its cracks it throws some of that on whoever drives over it.
func _build_embers() -> void:
	if not (GROUND.get(data.id, GROUND["desert"]) as Dictionary).has("ember"):
		return
	var hot: Array[Vector3] = []               # x, z, how badly it is burnt
	for z in range(8, MapData.N - 8, 4):
		for x in range(8, MapData.N - 8, 4):
			var b := data.masks.get_pixel(x, z).b
			if b > 0.50:
				hot.append(Vector3(x - MapData.HALF, z - MapData.HALF, b))
	hot.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.z > b.z)
	var lit: Array[Vector2] = []
	for h in hot:
		var p := Vector2(h.x, h.y)
		if lit.size() >= 22 or lit.any(func(q: Vector2) -> bool: return q.distance_to(p) < 17.0):
			continue
		lit.append(p)
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.36, 0.12)
		l.light_energy = 3.6 * h.z
		l.light_specular = 0.25
		l.light_volumetric_fog_energy = 0.5
		l.omni_range = 19.0
		l.omni_attenuation = 0.9
		l.distance_fade_enabled = true
		l.distance_fade_begin = 110.0
		l.distance_fade_length = 40.0
		l.position = data.on_ground(p.x, p.y) + Vector3.UP * 2.0
		visual.add_child(l)
		lamps.add(l)


# --- Storm drain ----------------------------------------------------------------------------------------------------

## The pipe in pieces of about fifty metres, so that not all of it is drawn when its mouth is in the picture.
func _pipe_shapes() -> void:
	if not data.layout.has("tunnel"):
		return
	var t: Dictionary = data.layout["tunnel"]
	var r := float(t["radius"])
	var w: Array = t["window"]
	var fl := data._nearest_in_tunnel(Vector2(w[0], w[1]), 1e12).z
	var pts := PackedVector3Array()
	var total := data.tunnel_s[data.tunnel_s.size() - 1]
	var n := int(total / 1.2)
	for i in n + 1:
		pts.append(data.tunnel_pos(total * i / n) + Vector3(0, r, 0))
	var frames := MeshKit.path_frames(pts)
	var inner := PackedVector2Array()
	var inner_n := PackedVector2Array()
	var outer := PackedVector2Array()
	var outer_n := PackedVector2Array()
	for k in 49:
		var a := TAU * k / 48.0 - PI * 0.5
		inner.append(Vector2(cos(a), sin(a)) * r)
		inner_n.append(-Vector2(cos(a), sin(a)))
	for k in 33:
		var a := -TAU * k / 32.0 + PI * 0.5
		outer.append(Vector2(cos(a), sin(a)) * (r + 0.5))
		outer_n.append(Vector2(cos(a), sin(a)))
	var win := Vector3(w[0], fl + r * 2.0, w[1])
	var skip := func(p: Vector3) -> bool:
		var d := Vector2(p.x - win.x, p.z - win.z)
		return p.y > fl + r * 1.15 and d.length() < 4.6 + sin(d.angle() * 5.0) * 0.45 + sin(d.angle() * 11.0) * 0.25
	var grime := func(k: int, s: float) -> Color:
		var low := 0.5 - 0.5 * sin(TAU * k / 48.0 - PI * 0.5)
		return Color(clampf(1.05 - low * 0.55 - 0.18 * absf(sin(s * 0.41)), 0.2, 1.0), 0.0, fposmod(s * 0.13, 1.0))
	var step := 42
	for from in range(0, frames.size() - 1, step):
		var part: Array[Transform3D] = []
		part.assign(frames.slice(from, mini(from + step + 1, frames.size())))
		var run := total * from / n
		_pipe.append(MeshKit.sweep(part, inner, inner_n, false, skip, grime, run).work_out())
		_pipe.append(MeshKit.sweep(part, outer, outer_n, false, skip, Callable(), run).work_out())


func _build_tunnel() -> void:
	if not data.layout.has("tunnel"):
		return
	var t: Dictionary = data.layout["tunnel"]
	var r := float(t["radius"])
	var w: Array = t["window"]
	var fl := data._nearest_in_tunnel(Vector2(w[0], w[1]), 1e12).z         # The floor under the window in its roof.
	var lit: Color = TUNNEL_LIGHT.get(data.id, TUNNEL_LIGHT["desert"])
	var total := data.tunnel_s[data.tunnel_s.size() - 1]
	var win := Vector3(w[0], fl + r * 2.0, w[1])
	var body := _body(solid, "TunnelBody")
	for i in range(0, _pipe.size(), 2):
		var mesh := _pipe[i].mesh(null, Surfaces.inside("concrete_dirty"))
		mesh = _pipe[i + 1].mesh(mesh, Surfaces.get_material("concrete"))
		var mi := MeshInstance3D.new()
		mi.name = "Tunnel%d" % (i / 2)
		mi.mesh = mesh
		visual.add_child(mi)
		await _breathe()
		for o: MeshKit.Out in [_pipe[i], _pipe[i + 1]]:
			body.add_child(_tri_shape(o.faces()))
			await _breathe()
	for c: Dictionary in data.layout.get("collars", []):
		_collar(Transform3D(Basis(Vector3.UP, deg_to_rad(float(c["yaw"]))), Vector3(c["x"], fl + r, c["z"])), r + 0.45, float(c["top"]) - fl - r, float(c["front"]))
		await _breathe()
	var gy := data.height(win.x + 6.0, win.z)
	var circle := PackedVector2Array()
	for i in 40:
		var ang := TAU * i / 40.0
		circle.append(Vector2(win.x, win.z) + Vector2(cos(ang), sin(ang)) * 4.55)
	_apron(circle, gy + 0.04, 2.3, fl + r * 1.55, "concrete_cracked")
	var k := 14.0
	while k < total - 8.0:
		var p := data.tunnel_pos(k)
		var l := OmniLight3D.new()
		l.position = p + Vector3(0, r * 2.0 - 0.9, 0)
		l.light_color = lit
		l.light_energy = 13.0
		l.omni_range = 23.0
		l.omni_attenuation = 0.75
		l.distance_fade_enabled = true
		l.distance_fade_begin = 90.0
		l.distance_fade_length = 40.0
		visual.add_child(l)
		lamps.add(l)
		var bulb := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.35, 0.12, 1.5)
		bulb.mesh = bm
		bulb.material_override = Surfaces.get_material("lamp_warm" if lit.r > lit.b else "lamp_cool")
		bulb.position = p + Vector3(0, r * 2.0 - 0.16, 0)
		bulb.rotation.y = atan2(data.tunnel_pos(k + 1.0).x - p.x, data.tunnel_pos(k + 1.0).z - p.z)
		visual.add_child(bulb)
		k += 26.0


const TUNNEL_LIGHT: Dictionary[String, Color] = {"desert": Color(1.0, 0.72, 0.42), "area": Color(0.70, 0.95, 1.0)}


## A block of concrete around the pipe, from the back of its headwall (front, in metres) to where the earth begins, and a slab
## behind it over the cut in the terrain. Local z is the way through.
func _collar(at: Transform3D, r: float, top: float, front: float) -> void:
	var o := MeshKit.Out.new()
	var hx := 9.25
	var lo := -r - 1.4
	var n := 56
	# The hill is on the side where the ground is higher.
	var a4 := at * Vector3(0, 0, 4.0)
	var b4 := at * Vector3(0, 0, -4.0)
	var hill := 1.0 if data.height(a4.x, a4.z) > data.height(b4.x, b4.z) else -1.0
	var face := {hill: 0.7, -hill: front}
	# Spokes from the hole to the edge, four of them exactly into the corners.
	var spokes: Array[float] = []
	for i in n:
		spokes.append(TAU * i / n)
	for c: Vector2 in [Vector2(hx, top), Vector2(-hx, top), Vector2(-hx, lo), Vector2(hx, lo)]:
		spokes.append(fposmod(c.angle(), TAU))
	spokes.sort()
	spokes.append(TAU)
	n = spokes.size() - 1
	for side: float in [1.0, -1.0]:
		var base := o.v.size()
		for i in n + 1:
			var a := spokes[i]
			var d := Vector2(cos(a), sin(a))
			var k := minf(hx / maxf(absf(d.x), 0.001), (top if d.y > 0.0 else -lo) / maxf(absf(d.y), 0.001))
			for q: Vector2 in [d * r, d * k]:
				o.v.append(Vector3(q.x, q.y, float(face[side]) * side))
				o.n.append(Vector3(0, 0, side))
				o.uv.append(q)
				o.c.append(Color(0.65 if q.length() < r + 0.1 else 0.95, 0.4, 0.5))
		for i in n:
			var b := base + i * 2
			if side > 0.0:
				o.i.append_array([b, b + 2, b + 1, b + 1, b + 2, b + 3])
			else:
				o.i.append_array([b, b + 1, b + 2, b + 1, b + 3, b + 2])
	var zp := float(face[1.0])
	var zm := -float(face[-1.0])
	# The top and both ends.
	for e: Array in [[Vector3(-hx, top, zp), Vector3(hx, top, zp), Vector3(hx, top, zm), Vector3(-hx, top, zm), Vector3.UP],
			[Vector3(hx, top, zp), Vector3(hx, lo, zp), Vector3(hx, lo, zm), Vector3(hx, top, zm), Vector3.RIGHT],
			[Vector3(-hx, top, zm), Vector3(-hx, lo, zm), Vector3(-hx, lo, zp), Vector3(-hx, top, zp), Vector3.LEFT]]:
		var base2 := o.v.size()
		for k in 4:
			var p: Vector3 = e[k]
			o.v.append(p)
			o.n.append(e[4])
			o.uv.append(Vector2(p.x + p.z, p.z if (e[4] as Vector3).y > 0.5 else p.y))
			o.c.append(Color(1, 0.8, 0.5))
		o.i.append_array([base2, base2 + 2, base2 + 1, base2, base2 + 3, base2 + 2])
	var mi := MeshInstance3D.new()
	mi.name = "Collar"
	mi.mesh = o.mesh(null, Surfaces.get_material("concrete_panel"))
	mi.transform = at
	visual.add_child(mi)
	var body := _body(solid, "CollarBody")
	body.transform = at
	body.add_child(_tri_shape(o.faces()))
	_collar_slab(at, hx, hill)


## Follows the ground a hand's breadth above it, from the headwall to where the terrain is whole again.
func _collar_slab(at: Transform3D, hx: float, hill: float) -> void:
	var o := MeshKit.Out.new()
	var nx := 24
	var depth := [0.5, 1.6, 2.7, 3.8, 4.9, 5.4]
	for j in depth.size():
		for i in nx + 1:
			var u := lerpf(-hx, hx, i / float(nx))
			var w: float = depth[j]
			var p := at * Vector3(u, 0.0, w * hill)
			# Next to the headwall the terrain already dives into the trench: carry on with the height behind that.
			var q := at * Vector3(u, 0.0, maxf(w, 3.4) * hill)
			p.y = maxf(data.height(p.x, p.z), data.height(q.x, q.z)) + 0.12
			if j == depth.size() - 1 or i == 0 or i == nx:
				p.y -= 0.45
			o.v.append(p)
			o.n.append(data.normal(q.x, q.z))
			o.uv.append(Vector2(u, w))
			o.c.append(Color(0.95 if j < 4 else 0.7, 0.6, 0.5))
	for j in depth.size() - 1:
		for i in nx:
			var a := j * (nx + 1) + i
			var b := a + nx + 1
			if hill > 0.0:
				o.i.append_array([a, a + 1, b, a + 1, b + 1, b])
			else:
				o.i.append_array([a, b, a + 1, a + 1, b, b + 1])
	var mi := MeshInstance3D.new()
	mi.name = "CollarSlab"
	mi.mesh = o.mesh(null, Surfaces.get_material("concrete_cracked"))
	visual.add_child(mi)
	_body(solid, "CollarSlabBody").add_child(_tri_shape(o.faces()))


## A paved edge around a hole in the ground: hides the ragged border and gives the wheels something flat.
func _apron(outline: PackedVector2Array, y: float, width: float, down_to: float, mat: String) -> void:
	var o := MeshKit.Out.new()
	var n := outline.size()
	var c := Vector2.ZERO
	for p in outline:
		c += p / n
	var run := 0.0
	for i in n + 1:
		var p := outline[i % n]
		var d := (outline[(i + 1) % n] - outline[(i + n - 1) % n]).normalized()
		var out := Vector2(d.y, -d.x)
		if out.dot(p - c) < 0.0:
			out = -out
		if i > 0:
			run += p.distance_to(outline[(i + n - 1) % n])
		var w := width * (1.0 + 0.16 * sin(i * 2.3) + 0.1 * sin(i * 5.1))
		var rows: Array[Array] = [[p, down_to, -out, 0.0, 0.3], [p, y, -out, y - down_to, 0.8], [p, y, Vector2.ZERO, 0.0, 0.8], [p + out * w, y, Vector2.ZERO, w, 1.0], [p + out * (w + 0.7), y - 0.55, out, w + 0.9, 0.7]]
		for r: Array in rows:
			var q: Vector2 = r[0]
			var nn: Vector2 = r[2]
			o.v.append(Vector3(q.x, r[1], q.y))
			o.n.append(Vector3.UP if nn == Vector2.ZERO else Vector3(nn.x, 0.2, nn.y).normalized())
			o.uv.append(Vector2(run, r[3]))
			o.c.append(Color(r[4], 0.5, 0.5))
	var ccw := not Geometry2D.is_polygon_clockwise(outline)
	for i in n:
		for k: int in [0, 2, 3]:
			var a := i * 5 + k
			var b := a + 5
			if ccw:
				o.i.append_array([a, a + 1, b, a + 1, b + 1, b])
			else:
				o.i.append_array([a, b, a + 1, a + 1, b, b + 1])
	var mi := MeshInstance3D.new()
	mi.name = "Apron"
	mi.mesh = o.mesh(null, Surfaces.get_material(mat))
	visual.add_child(mi)
	_body(solid, "ApronBody").add_child(_tri_shape(o.faces()))


# --- Structures -----------------------------------------------------------------------------------------------------

func _build_structures() -> void:
	var shapes: Dictionary[String, Array] = {}
	var decks: Array = data.layout.get("decks", [])
	for i in decks.size():
		Decks.build(decks[i], visual, _body(solid, "DeckBody"), i)
		await _breathe()
	for m: Dictionary in data.layout.get("mouths", []):
		await _place({"id": m.get("id", "pipe_mouth"), "x": m["x"], "y": m["y"], "z": m["z"], "yaw": m["yaw"]}, shapes)
	for s: Dictionary in data.layout.get("structures", []):
		await _place(s, shapes)
	_build_wires()
	await _breathe()
	litter = Litter.new()
	litter.name = "Litter"
	visual.add_child(litter)
	litter.process_mode = Node.PROCESS_MODE_DISABLED if slice > 0.0 else Node.PROCESS_MODE_INHERIT
	await litter.fill(data, lamps, _breathe)


## What hangs between the telegraph poles: poles with the same number are joined in the order they stand in the list.
func _build_wires() -> void:
	var path := "res://assets/structures/telegraph_pole.json"
	if not FileAccess.file_exists(path):
		return
	var tied: Array = (JSON.parse_string(FileAccess.get_file_as_string(path)) as Dictionary)["insulators"]
	var lines: Dictionary[int, Array] = {}
	for s: Dictionary in data.layout.get("structures", []):
		if s["id"] == "telegraph_pole" and s.get("wire") != null:
			var x := float(s["x"])
			var z := float(s["z"])
			(lines.get_or_add(int(s["wire"]), []) as Array).append(Transform3D(Basis(Vector3.UP, deg_to_rad(float(s["yaw"]))), Vector3(x, float(s["y"]) if s.get("y") != null else data.height(x, z), z)))
	var o := MeshKit.Out.new()
	for l: int in lines:
		var poles: Array = lines[l]
		for i in poles.size() - 1:
			for k in tied.size():
				var q := Vector3(tied[k][0], tied[k][1], tied[k][2])
				_wire(o, (poles[i] as Transform3D) * q, (poles[i + 1] as Transform3D) * q)
	if o.v.is_empty():
		return
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.05, 0.045, 0.04)
	mat.roughness = 0.7
	var mi := MeshInstance3D.new()
	mi.name = "Wires"
	mi.mesh = o.mesh(null, mat)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	visual.add_child(mi)


## One wire, three-sided, hanging through a little.
func _wire(o: MeshKit.Out, a: Vector3, b: Vector3) -> void:
	const N := 10
	const R := 0.028
	var sag := a.distance_to(b) * 0.018
	var side := (b - a).cross(Vector3.UP).normalized()
	var up := side.cross(b - a).normalized()
	for i in N + 1:
		var t := i / float(N)
		var p := a.lerp(b, t) - Vector3.UP * 4.0 * sag * t * (1.0 - t)
		for k in 3:
			var n := side * cos(TAU * k / 3.0) + up * sin(TAU * k / 3.0)
			o.v.append(p + n * R)
			o.n.append(n)
			o.uv.append(Vector2(k / 3.0, t))
			o.c.append(Color.WHITE)
	var base := o.v.size() - (N + 1) * 3
	for i in N:
		for k in 3:
			var a0 := base + i * 3 + k
			var b0 := base + i * 3 + (k + 1) % 3
			o.tri(a0, b0, a0 + 3)
			o.tri(b0, b0 + 3, a0 + 3)


func _place(s: Dictionary, shapes: Dictionary[String, Array]) -> void:
	var id := str(s["id"])
	var x := float(s["x"])
	var z := float(s["z"])
	var y := float(s["y"]) if s.get("y") != null else (data.height(x, z) if MapData.up_the_edge(x, z) < 0.0 else data.earth(x, z))
	var at := Transform3D(Basis(Vector3.UP, deg_to_rad(float(s.get("yaw", 0.0)))) * Basis(Vector3.RIGHT, deg_to_rad(float(s.get("pitch", 0.0)))), Vector3(x, y, z))
	var path := "res://assets/structures/%s.glb" % id
	if not ResourceLoader.exists(path):
		if not missing.has(id):
			missing.append(id)
		return
	var n: Node3D = (load(path) as PackedScene).instantiate()
	n.transform = at
	n.name = "%s_%d" % [id, visual.get_child_count()]
	await _breathe()
	if not shapes.has(id):
		shapes[id] = await _shapes_of(n)
	for c in n.find_children("*_col", "MeshInstance3D", true, false):
		c.free()
	Surfaces.dress(n)
	lamps.take(n)
	glass.take(n)
	await _breathe()
	if s.has("ad"):
		var picture := "sign_" + str(s["ad"]) if s["ad"] is String else "sign_ad_%d" % int(s["ad"])
		for c in n.find_children("*", "MeshInstance3D", true, false):
			var mi := c as MeshInstance3D
			for i in mi.mesh.get_surface_count():
				var m := mi.mesh.surface_get_material(i)
				if m and m.resource_name.begins_with("sign_ad_"):
					mi.set_surface_override_material(i, Surfaces.get_material(picture))
	var big: bool = false
	for c in n.find_children("*", "GeometryInstance3D", true, false):
		var g := c as GeometryInstance3D
		big = big or g.get_aabb().size.length() > 9.0
	for c in n.find_children("*", "GeometryInstance3D", true, false):
		var g := c as GeometryInstance3D
		if not big:
			g.visibility_range_end = 190.0
			g.visibility_range_end_margin = 15.0
			g.set_meta("range", Vector2(0, 190))
			_near.append(g)
	var fan := n.find_child("fan", true, false)
	if fan:
		fans.append(fan)
	if not _shadows.has(id):
		_shadows[id] = await shadow_of(n, fan, _breathe)
	if _shadows[id]:
		var sh := MeshInstance3D.new()
		sh.name = "Shadow"
		sh.mesh = _shadows[id]
		sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		for c in n.find_children("*", "MeshInstance3D", true, false):
			if c != fan:
				(c as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if not big:
			sh.visibility_range_end = 190.0
			sh.visibility_range_end_margin = 15.0
			sh.set_meta("range", Vector2(0, 190))
			_near.append(sh)
		n.add_child(sh)
	visual.add_child(n)
	if not (shapes[id] as Array).is_empty():
		var body := _body(solid, n.name)
		body.transform = at
		body.set_meta("structure", id)
		for e: Array in shapes[id]:
			var cs := CollisionShape3D.new()
			cs.shape = e[0]
			cs.transform = e[1]
			body.add_child(cs)
			await _breathe()
	await _breathe()


## A structure in one piece and one material, only for its shadow. Otherwise each of its ten or twenty materials is drawn
## again for every distance the sun's shadows are split into.
static func shadow_of(root: Node3D, fan: Node, breathe: Callable) -> ArrayMesh:
	var v := PackedVector3Array()
	var idx := PackedInt32Array()
	for c in root.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		if mi == fan or mi.mesh == null:
			continue
		var t := mi.transform
		var p := mi.get_parent()
		while p != root and p is Node3D:
			t = (p as Node3D).transform * t
			p = p.get_parent()
		for i in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(i)
			if m and m.resource_name.begins_with("sign_") or mi.mesh.surface_get_primitive_type(i) != Mesh.PRIMITIVE_TRIANGLES:
				continue
			var a := mi.mesh.surface_get_arrays(i)
			var from := v.size()
			var pts: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			v.append_array(t * pts)
			if a[Mesh.ARRAY_INDEX] == null:
				for k in pts.size():
					idx.append(from + k)
			else:
				var ids: PackedInt32Array = a[Mesh.ARRAY_INDEX]
				if from > 0:
					for k in ids.size():
						ids[k] += from
				idx.append_array(ids)
			await breathe.call()
	if v.is_empty():
		return null
	var out := ArrayMesh.new()
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_INDEX] = idx
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return out


## Collision from everything called "<object>_col". What a model leaves out of that is there to be driven through: the glass
## of the control tower, the sails of the wind pump. Models without any such piece are as solid as they look.
func _shapes_of(root: Node3D) -> Array:
	var out := []
	var all: Dictionary[String, MeshInstance3D] = {}
	var told := false
	for c in root.find_children("*", "MeshInstance3D", true, false):
		all[str(c.name)] = c
		told = told or str(c.name).ends_with("_col")
	for k: String in all:
		if told and not k.ends_with("_col") or k in FLUSH:
			continue
		var mi := all[k]
		if mi.mesh == null:
			continue
		var s := ConcavePolygonShape3D.new()
		s.backface_collision = true
		s.set_faces(mi.mesh.get_faces())
		var t := mi.transform
		var p := mi.get_parent()
		while p != root and p is Node3D:
			t = (p as Node3D).transform * t
			p = p.get_parent()
		out.append([s, t])
		await _breathe()
	return out


# --- Plants, rocks, rubbish --------------------------------------------------------------------------------------------

## Which of them stand close enough together to be drawn in one go.
func _sort_props() -> void:
	var density := Settings.pct("video/density")
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for p: Array in data.layout.get("props", []):
		if int(p[6]) == 0 and rng.randf() > density:
			continue
		var key := "%s|%d|%d" % [p[0], floori((float(p[1]) + 225.0) / REGION), floori((float(p[3]) + 225.0) / REGION)]
		if not _groups.has(key):
			_groups[key] = []
		_groups[key].append(p)


func _build_props() -> void:
	var solid_body := _body(solid, "Rocks")
	var hulls: Dictionary[String, Shape3D] = {}
	for key: String in _groups:
		var id := key.get_slice("|", 0).get_slice(":", 0)
		var v := int(key.get_slice("|", 0).get_slice(":", 1))
		var near := Props.mesh(id, v, false)
		var far := Props.mesh(id, v, true)
		if near == null:
			if not missing.has(id):
				missing.append(id)
			continue
		await _breathe()
		var list: Array = _groups[key]
		var centre := Vector3((key.get_slice("|", 1).to_int() + 0.5) * REGION - 225.0, 0.0, (key.get_slice("|", 2).to_int() + 0.5) * REGION - 225.0)
		centre.y = data.height(centre.x, centre.z)
		var xf: Array[Transform3D] = []
		for p: Array in list:
			var pos := Vector3(p[1], p[2], p[3])
			var b := Basis(Vector3.UP, deg_to_rad(float(p[4])))
			var nrm := data.normal(pos.x, pos.z)
			if id.contains("rock") or id.contains("boulder") or id.contains("branches") or id.contains("trunk"):
				b = Basis(Quaternion(Vector3.UP, nrm)) * b
			var t := Transform3D(b.scaled(Vector3.ONE * float(p[5])), pos)
			xf.append(t)
			if int(p[6]) == 1:
				if not hulls.has(id):
					hulls[id] = Props.hull(id, v)
				if hulls[id]:
					var cs := CollisionShape3D.new()
					cs.shape = hulls[id]
					cs.transform = t
					solid_body.add_child(cs)
					await _breathe()
		var reach := 78.0 if id.contains("shrub") or id.contains("branches") or id.contains("rocks") else 110.0
		var limit := 235.0 if id.contains("shrub") or id.contains("branches") else 0.0
		_near.append(_multi(near, xf, centre, 0.0, reach))
		_far.append(_multi(far if far else near, xf, centre, reach, limit))
		await _breathe()


func _multi(mesh: Mesh, xf: Array[Transform3D], centre: Vector3, from: float, to: float) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = xf.size()
	for i in xf.size():
		mm.set_instance_transform(i, Transform3D(xf[i].basis, xf[i].origin - centre))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.position = centre
	mi.visibility_range_begin = from
	mi.visibility_range_end = to
	mi.set_meta("range", Vector2(from, to))
	if from > 0.0:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	visual.add_child(mi)
	return mi


# --- Standing on the table --------------------------------------------------------------------------------------------

## The same scenery, seen by people. Distances shrink with the scale, so the light versions are forced on.
func set_table_mode(on: bool) -> void:
	_on_table = on
	for g in _near:
		var r: Vector2 = g.get_meta("range")
		if g.has_meta("lod"):
			g.visible = not on or int(g.get_meta("lod")) == 1
		elif g is MultiMeshInstance3D:
			g.visible = not on
		g.visibility_range_begin = 0.0 if on else r.x
		g.visibility_range_end = 0.0 if on else r.y
	for g in _far:
		var r: Vector2 = g.get_meta("range")
		g.visibility_range_begin = 0.0 if on else r.x
		g.visibility_range_end = 0.0 if on else r.y
	ground_mat.set_shader_parameter("metres", 64.0 if on else 1.0)
	lamps.shrink(Room.SCALE if on else 1.0)
	if litter:
		litter.process_mode = Node.PROCESS_MODE_DISABLED if on else Node.PROCESS_MODE_INHERIT
	glass.process_mode = Node.PROCESS_MODE_DISABLED if on else Node.PROCESS_MODE_INHERIT


## The boss, the way he stands on the table while people look at it. Nobody while cars are driving round the real one.
## One that hangs from something does not go down with the ground: see let_down.
func put_figure(f: Node3D) -> void:
	if _figure:
		_figure.queue_free()
	_figure = f
	if f:
		(self as Node3D if f.has_meta("hangs") else visual).add_child(f)


## Whoever hangs over the table on lines is so many of the map's metres higher up than he should be.
func let_down(higher: float) -> void:
	if _figure and _figure.has_meta("hangs"):
		_figure.position.y = higher


## Everything but the wooden edge goes down by so many of its own metres.
func sink(depth: float) -> void:
	visual.position.y = -depth
	if _rim:
		_rim.position.y = depth


func _process(dt: float) -> void:
	if not grown:
		_since = Time.get_ticks_usec()
		_on_with_it.emit()
		return
	for f in fans:
		f.rotate_object_local(Vector3.FORWARD, dt * 1.4)
	for p in _hums:
		p.stream_paused = _on_table or not visual.is_visible_in_tree()
