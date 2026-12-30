class_name MeshKit
## Builds surfaces by dragging a cross-section along a line: the table rim, storm drains, tracks.

class Out:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var c := PackedColorArray()
	var i := PackedInt32Array()

	func mesh(into: ArrayMesh = null, mat: Material = null) -> ArrayMesh:
		var m := into if into else ArrayMesh.new()
		if i.is_empty():
			return m
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = v
		a[Mesh.ARRAY_NORMAL] = n
		a[Mesh.ARRAY_TEX_UV] = uv
		a[Mesh.ARRAY_COLOR] = c
		a[Mesh.ARRAY_INDEX] = i
		a[Mesh.ARRAY_TANGENT] = _tangents()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		if mat:
			m.surface_set_material(m.get_surface_count() - 1, mat)
		return m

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

	func faces() -> PackedVector3Array:
		var f := PackedVector3Array()
		f.resize(i.size())
		for k in i.size():
			f[k] = v[i[k]]
		return f


## frames: Transform3D with x = across, y = up, origin on the line. profile: points across/up, listed so that the
## visible side is on the left when walking from the first point to the last with the frame's -z ahead.
static func sweep(frames: Array[Transform3D], profile: PackedVector2Array, normals: PackedVector2Array, closed: bool,
		skip := Callable(), shade := Callable()) -> Out:
	var o := Out.new()
	var pl := PackedFloat32Array()
	pl.resize(profile.size())
	for k in range(1, profile.size()):
		pl[k] = pl[k - 1] + profile[k].distance_to(profile[k - 1])
	var run := 0.0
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
			o.i.append_array([a, a + 1, b, a + 1, b + 1, b])
	return o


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
