class_name Decks
## Road that hangs in the air: a concrete motorway deck, dragged along a line from the map's layout.
## The broken ends and the piers are models; this is everything between them.

const HALF := 5.5                      ## Outer edge.
const ROAD := 5.0                      ## Where the parapet begins.
const TALL := 0.85                     ## Parapet.
const SLAB := 0.4
const BEAM_X := 2.8
const BEAM_W := 0.8                    ## Half the width of one of the two girders.
const DEEP := 1.5                      ## Everything below the road.


## One deck. `d`: pts = [[x, y, z], ...] about a metre apart, fallen = lies with one end on the ground.
static func build(d: Dictionary, visual: Node3D, body: StaticBody3D, seed_: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 700 + seed_
	var pts := PackedVector3Array()
	for p: Array in d["pts"]:
		pts.append(Vector3(p[0], p[1], p[2]))
	var frames := MeshKit.path_frames(pts)
	var total := 0.0
	for i in pts.size() - 1:
		total += pts[i].distance_to(pts[i + 1])
	var fallen: bool = d.get("fallen", false)

	var under := _under()
	var side := MeshKit.extrude(frames, under, func(k: int, s: float) -> Color:
		var low := 0.45 if k >= 2 and k <= under.size() - 3 else 0.62
		return Color(clampf(low + 0.2 * sin(s * 0.9 + k * 1.7) * sin(s * 0.31 + k), 0.1, 1.0), 0.35, fposmod(s * 0.21 + k * 0.37, 1.0)))
	var ring := PackedVector2Array([Vector2(-HALF, 0.0), Vector2(HALF, 0.0)])
	for q: Array in under:
		ring.append(q[1])
	ring.remove_at(ring.size() - 1)
	MeshKit.cap(side, frames[0], ring, true, Color(0.7, 0.6, 0.4))
	MeshKit.cap(side, frames[frames.size() - 1], ring, false, Color(0.7, 0.6, 0.6))

	var top := MeshKit.extrude(frames, [[Vector2(-HALF, 0.0), Vector2(HALF, 0.0)]], func(_k: int, s: float) -> Color:
		return Color(0.88 + 0.12 * sin(s * 0.7) * sin(s * 0.23 + 1.0), 0.15, 0.5 + 0.5 * sin(s * 0.13 + seed_)))

	# The parapets, with pieces missing here and there.
	var wall := MeshKit.Out.new()
	for sgn: float in [-1.0, 1.0]:
		var s := 0.0
		while s < total - 0.5:
			var long := rng.randf_range(7.0, 13.0) if not fallen else rng.randf_range(3.0, 6.5)
			var hole := rng.randf_range(1.2, 3.4) if rng.randf() < (0.35 if not fallen else 0.8) else 0.0
			var e := minf(s + long, total)
			if total - e < 1.6:
				e = total
			_parapet(wall, frames, sgn, int(round(s)), int(round(e)))
			s = e + hole

	var mesh := side.mesh(null, Surfaces.get_material("concrete_dirty"))
	mesh = top.mesh(mesh, Surfaces.get_material("asphalt"))
	if not wall.i.is_empty():
		mesh = wall.mesh(mesh, Surfaces.get_material("concrete"))
	mesh = _joints(frames, total, seed_).mesh(mesh, Surfaces.get_material("iron_dark"))
	mesh = _lines(frames, total).mesh(mesh, Surfaces.get_material("sign_road"))
	if not fallen:
		mesh = _skids(frames, total, rng).mesh(mesh, Surfaces.get_material("sign_skid_dark"))
	var mi := MeshInstance3D.new()
	mi.name = "Deck"
	mi.mesh = mesh
	visual.add_child(mi)
	for o: MeshKit.Out in [side, top, wall]:
		if not o.i.is_empty():
			body.add_child(GameMap._tri_shape(o.faces()))


## From the right edge of the road down, along below and up on the left. Pairs of points.
static func _under() -> Array:
	var p: Array[Vector2] = [Vector2(HALF, 0.0), Vector2(HALF, -SLAB)]
	for x: float in [BEAM_X, -BEAM_X]:
		p.append_array([Vector2(x + BEAM_W, -SLAB), Vector2(x + BEAM_W * 0.86, -DEEP), Vector2(x - BEAM_W * 0.86, -DEEP), Vector2(x - BEAM_W, -SLAB)])
	p.append_array([Vector2(-HALF, -SLAB), Vector2(-HALF, 0.0)])
	var out := []
	for i in p.size() - 1:
		out.append([p[i], p[i + 1]])
	return out


static func _parapet(o: MeshKit.Out, frames: Array[Transform3D], sgn: float, from: int, to: int) -> void:
	to = mini(to, frames.size() - 1)
	if to - from < 1:
		return
	var ring := PackedVector2Array([Vector2(ROAD, 0.0), Vector2(ROAD + 0.09, 0.28), Vector2(ROAD + 0.2, TALL), Vector2(HALF, TALL), Vector2(HALF, 0.0)])
	var segs := []
	for i in ring.size() - 1:
		segs.append([ring[i], ring[i + 1]] if sgn > 0.0 else [Vector2(-ring[i + 1].x, ring[i + 1].y), Vector2(-ring[i].x, ring[i].y)])
	if sgn < 0.0:
		for i in ring.size():
			ring[i].x = -ring[i].x
	var part: Array[Transform3D] = []
	part.assign(frames.slice(from, to + 1))
	var e := MeshKit.extrude(part, segs, func(k: int, s: float) -> Color:
		return Color(clampf(0.72 + 0.28 * sin(s * 1.3 + k + from), 0.2, 1.0), 0.75, fposmod((s + from) * 0.17, 1.0)))
	MeshKit.cap(e, part[0], ring, true, Color(0.55, 0.9, 0.3))
	MeshKit.cap(e, part[part.size() - 1], ring, false, Color(0.55, 0.9, 0.3))
	o.join(e)


static func _joints(frames: Array[Transform3D], total: float, seed_: int) -> MeshKit.Out:
	var o := MeshKit.Out.new()
	var s := 5.0 + fposmod(seed_ * 3.7, 4.0)
	while s < total - 2.0:
		MeshKit.strip(o, [MeshKit.along(frames, s - 0.07), MeshKit.along(frames, s + 0.07)], -ROAD, ROAD, 0.008, Vector2(0, 10), [0.0, 0.14], Color(0.4, 0.2, 0.5))
		s += 12.0
	return o


## Double yellow in the middle, white at both edges, worn through; the picture is laid there and back again.
static func _lines(frames: Array[Transform3D], total: float) -> MeshKit.Out:
	var o := MeshKit.Out.new()
	for l: Array in [[0.0, 0.31, 0.0, 0.62, 0.0], [-4.65, 0.15, 0.66, 0.96, 0.4], [4.65, 0.15, 0.66, 0.96, 0.7]]:
		var s := 0.15
		while s < total - 0.9:
			var e := minf(s + 0.8, total - 0.3)
			var v := []
			for q: float in [s, e]:
				var t: float = q / 8.0 + float(l[4])
				v.append(t)
			var n := floorf(float(v[0]) + 1e-6)
			var a := float(v[0]) - n
			var b := minf(float(v[1]) - n, 1.0)
			if int(n) % 2 == 1:
				a = 1.0 - a
				b = 1.0 - b
			MeshKit.strip(o, [MeshKit.along(frames, s), MeshKit.along(frames, e)], float(l[0]) - float(l[1]), float(l[0]) + float(l[1]), 0.012,
				Vector2(l[2], l[3]), [a, b], Color(1, 0, 0.5))
			s = e
	return o


static func _skids(frames: Array[Transform3D], total: float, rng: RandomNumberGenerator) -> MeshKit.Out:
	var o := MeshKit.Out.new()
	var long := minf(12.0, total - 1.5)
	var x := rng.randf_range(-2.6, 2.6)
	var at := []
	var v := []
	for k in 13:
		at.append(MeshKit.along(frames, total - 0.4 - long + long * k / 12.0))
		v.append(k / 12.0)
	MeshKit.strip(o, at, x - 1.0, x + 1.0, 0.018, Vector2(0, 1), v, Color(1, 0, 0.5))
	return o
