class_name MeshKit
## Builds surfaces by dragging a cross-section along a line: the table rim, storm drains, tracks.

class Out:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var c := PackedColorArray()
	var i := PackedInt32Array()
	var _arrays := []
	var _faces := PackedVector3Array()

	func mesh(into: ArrayMesh = null, mat: Material = null) -> ArrayMesh:
		var m := into if into else ArrayMesh.new()
		if i.is_empty():
			return m
		if _arrays.is_empty():
			work_out()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, _arrays)
		if mat:
			m.surface_set_material(m.get_surface_count() - 1, mat)
		return m

	## The slow part, for whoever wants to have it done on another core beforehand. Nothing may be added afterwards.
	func work_out() -> Out:
		_arrays.resize(Mesh.ARRAY_MAX)
		_arrays[Mesh.ARRAY_VERTEX] = v
		_arrays[Mesh.ARRAY_NORMAL] = n
		_arrays[Mesh.ARRAY_TEX_UV] = uv
		_arrays[Mesh.ARRAY_COLOR] = c
		_arrays[Mesh.ARRAY_INDEX] = i
		_arrays[Mesh.ARRAY_TANGENT] = _tangents()
		_faces = faces()
		return self

	func _tangents() -> PackedFloat32Array:
		var acc := PackedVector3Array()
		acc.resize(v.size())
		for k in range(0, i.size(), 3):
			var a := i[k]
			var b := i[k + 1]
			var d := i[k + 2]
			var e1 := v[b] - v[a]
			var e2 := v[d] - v[a]
			var u1 := uv[b] - uv[a]
			var u2 := uv[d] - uv[a]
			var r := u1.x * u2.y - u2.x * u1.y
			if absf(r) < 1e-9:
				continue
			var t := (e1 * u2.y - e2 * u1.y) / r
			acc[a] += t
			acc[b] += t
			acc[d] += t
		var out := PackedFloat32Array()
		out.resize(v.size() * 4)
		for k in v.size():
			var t := acc[k] - n[k] * n[k].dot(acc[k])
			t = t.normalized() if t.length_squared() > 1e-12 else n[k].cross(Vector3.UP).normalized()
			out[k * 4] = t.x
			out[k * 4 + 1] = t.y
			out[k * 4 + 2] = t.z
			out[k * 4 + 3] = -1.0
		return out

	func join(other: Out) -> void:
		var base := v.size()
		v.append_array(other.v)
		n.append_array(other.n)
		uv.append_array(other.uv)
		c.append_array(other.c)
		for k in other.i:
			i.append(base + k)

	## One triangle, turned so that it is seen from the side its normals point to.
	func tri(a: int, b: int, d: int) -> void:
		if (v[b] - v[a]).cross(v[d] - v[a]).dot(n[a] + n[b] + n[d]) > 0.0:
			i.append_array([a, d, b])
		else:
			i.append_array([a, b, d])

	func faces() -> PackedVector3Array:
		if not _faces.is_empty():
			return _faces
		var f := PackedVector3Array()
		f.resize(i.size())
		for k in i.size():
			f[k] = v[i[k]]
		return f


## frames: Transform3D with x = across, y = up, origin on the line. profile: points across/up, listed so that the
## visible side is on the left when walking from the first point to the last with the frame's -z ahead.
## `run`: how far along the line the first frame is, when this is only a piece of it.
static func sweep(frames: Array[Transform3D], profile: PackedVector2Array, normals: PackedVector2Array, closed: bool,
		skip := Callable(), shade := Callable(), run := 0.0) -> Out:
	var o := Out.new()
	var pl := PackedFloat32Array()
	pl.resize(profile.size())
	for k in range(1, profile.size()):
		pl[k] = pl[k - 1] + profile[k].distance_to(profile[k - 1])
	var np := profile.size()
	for f in frames.size():
		var t := frames[f]
		if f > 0:
			run += t.origin.distance_to(frames[f - 1].origin)
		for k in np:
			o.v.append(t * Vector3(profile[k].x, profile[k].y, 0.0))
			o.n.append((t.basis * Vector3(normals[k].x, normals[k].y, 0.0)).normalized())
			o.uv.append(Vector2(pl[k], run))
			o.c.append(shade.call(k, run) if shade.is_valid() else Color(1, 0, 0.5))
	var nf := frames.size()
	for f in (nf if closed else nf - 1):
		var g := (f + 1) % nf
		for k in np - 1:
			var a := f * np + k
			var b := g * np + k
			if skip.is_valid() and skip.call((o.v[a] + o.v[b + 1]) * 0.5):
				continue
			o.tri(a, a + 1, b)
			o.tri(a + 1, b + 1, b)
	return o


## Drags straight pieces of a cross-section along a line, with hard edges between them. pieces: [from, to] in across/up; the side
## that is seen is on the left when walking from the one to the other with the frame's -z ahead. UVs are in metres.
static func extrude(frames: Array[Transform3D], pieces: Array, shade: Callable) -> Out:
	var o := Out.new()
	var run := PackedFloat32Array([0.0])
	for f in range(1, frames.size()):
		run.append(run[f - 1] + frames[f].origin.distance_to(frames[f - 1].origin))
	var u := 0.0
	for k in pieces.size():
		var a: Vector2 = pieces[k][0]
		var b: Vector2 = pieces[k][1]
		var side := (b - a).orthogonal().normalized() * -1.0
		var base := o.v.size()
		for f in frames.size():
			var t := frames[f]
			var nn := (t.basis * Vector3(side.x, side.y, 0.0)).normalized()
			var col: Color = shade.call(k, run[f])
			for q: Vector2 in [a, b]:
				o.v.append(t * Vector3(q.x, q.y, 0.0))
				o.n.append(nn)
				o.uv.append(Vector2(u + (0.0 if q == a else a.distance_to(b)), run[f]))
				o.c.append(col)
		for f in frames.size() - 1:
			var i0 := base + f * 2
			o.tri(i0, i0 + 1, i0 + 2)
			o.tri(i0 + 1, i0 + 3, i0 + 2)
		u += a.distance_to(b)
	return o


## Closes one end of something dragged along a line.
static func cap(o: Out, at: Transform3D, ring: PackedVector2Array, start: bool, col: Color) -> void:
	var base := o.v.size()
	var nn := at.basis.z.normalized() * (1.0 if start else -1.0)
	for q in ring:
		o.v.append(at * Vector3(q.x, q.y, 0.0))
		o.n.append(nn)
		o.uv.append(q)
		o.c.append(col)
	var t := Geometry2D.triangulate_polygon(ring)
	for k in range(0, t.size(), 3):
		o.tri(base + t[k], base + t[k + 1], base + t[k + 2])


## A flat band lying on the line, from x0 to x1 across, `y` above it.
static func strip(o: Out, frames: Array, x0: float, x1: float, y: float, u: Vector2, v: Array, col: Color) -> void:
	var base := o.v.size()
	for f in frames.size():
		var t: Transform3D = frames[f]
		for k in 2:
			o.v.append(t * Vector3(x0 if k == 0 else x1, y, 0.0))
			o.n.append(t.basis.y.normalized())
			o.uv.append(Vector2(u.x if k == 0 else u.y, float(v[f])))
			o.c.append(col)
	for f in frames.size() - 1:
		var i0 := base + f * 2
		o.tri(i0, i0 + 1, i0 + 2)
		o.tri(i0 + 1, i0 + 3, i0 + 2)


## A place on a line of frames that stand about a metre apart, `s` metres from its start.
static func along(frames: Array[Transform3D], s: float) -> Transform3D:
	for f in frames.size() - 1:
		var d := frames[f].origin.distance_to(frames[f + 1].origin)
		if s <= d or f == frames.size() - 2:
			return frames[f].interpolate_with(frames[f + 1], clampf(s / maxf(d, 0.001), 0.0, 1.0))
		s -= d
	return frames[0]


## A rounded square around the table, clockwise seen from above. x points outwards.
static func ring_frames(half: float, corner: float, step := 7.0, arc_step := 4.0) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	var s := half - corner
	for side in 4:
		var rot := Basis(Vector3.UP, -side * PI * 0.5)
		# North side runs from west to east; outwards is -z.
		var n := int(ceil(2.0 * s / step))
		for k in n:
			var p := Vector3(-s + 2.0 * s * k / n, 0.0, -half)
			out.append(Transform3D(Basis(rot * Vector3(0, 0, -1), Vector3.UP, rot * Vector3(-1, 0, 0)), rot * p))
		var m := int(ceil(90.0 / arc_step))
		for k in m:
			var a := PI * 0.5 * k / m
			var o := Vector3(sin(a), 0.0, -cos(a))
			var q := Vector3(s, 0.0, -s) + o * corner
			out.append(Transform3D(Basis(rot * o, Vector3.UP, rot * Vector3(-cos(a), 0, -sin(a))), rot * q))
	return out


static func path_frames(pts: PackedVector3Array) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	for i in pts.size():
		var d := (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		var right := d.cross(Vector3.UP).normalized()
		var up := right.cross(d).normalized()
		out.append(Transform3D(Basis(right, up, -d), pts[i]))
	return out
