class_name Trails
extends Node3D
## Strips and dots of light that are told anew every frame. Whatever flies draws its own tail here, and a thousand of
## them cost two draw calls. Runs last, after everybody has said what they want drawn.

const STRIPS := 1600
const DOTS := 420
const SIZE_S := 20
const SIZE_D := 16
const TONGUES := 48

## Light that stays where it was for a moment: shot lines, muzzle tongues, the coil of the railgun.
class Left:
	var a := Vector3.ZERO
	var b := Vector3.ZERO
	var wa := 0.1
	var wb := 0.1
	var col := Color.WHITE
	var grow := 1.0
	var coil := 0.0
	var power := 1.0
	var left := 0.2
	var secs := 0.2

var _s := PackedFloat32Array()
var _d := PackedFloat32Array()
var _sn := 0
var _dn := 0
var _sm := MultiMesh.new()
var _dm := MultiMesh.new()
var _left: Array[Left] = []
var _tm := MultiMesh.new()
var _tongues: Array[Left] = []


func _init() -> void:
	name = "Trails"
	process_priority = 200


func _ready() -> void:
	_s.resize(STRIPS * SIZE_S)
	_d.resize(DOTS * SIZE_D)
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	for e: Array in [[_sm, STRIPS, true, "trail"], [_dm, DOTS, false, "dot"], [_tm, TONGUES, false, "tongue"]]:
		var mm: MultiMesh = e[0]
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = e[2]
		mm.mesh = q
		mm.instance_count = e[1]
		mm.visible_instance_count = 0
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		var m := ShaderMaterial.new()
		m.shader = load("res://vfx/%s.gdshader" % e[3])
		if e[3] == "tongue":
			m.set_shader_parameter("book", load("res://assets/fx/muzzle.png"))
		mi.material_override = m
		mi.custom_aabb = AABB(Vector3(-400, -100, -400), Vector3(800, 500, 800))
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		add_child(mi)
	Vfx.keep_marks_off(self)


## One piece of a tail. ta and tb: which way it runs at either end. ka, kb: how strong. col.a above 0.5: smoke or goo, not light.
func strip(a: Vector3, b: Vector3, ta: Vector3, tb: Vector3, wa: float, wb: float, ka: float, kb: float, col: Color) -> void:
	if _sn >= STRIPS:
		return
	var i := _sn * SIZE_S
	_sn += 1
	_s[i] = b.x
	_s[i + 1] = ta.x
	_s[i + 2] = tb.x
	_s[i + 3] = a.x
	_s[i + 4] = b.y
	_s[i + 5] = ta.y
	_s[i + 6] = tb.y
	_s[i + 7] = a.y
	_s[i + 8] = b.z
	_s[i + 9] = ta.z
	_s[i + 10] = tb.z
	_s[i + 11] = a.z
	_s[i + 12] = col.r
	_s[i + 13] = col.g
	_s[i + 14] = col.b
	_s[i + 15] = col.a
	_s[i + 16] = wa
	_s[i + 17] = wb
	_s[i + 18] = ka
	_s[i + 19] = kb


func dot(p: Vector3, size: float, col: Color) -> void:
	if _dn >= DOTS:
		return
	var i := _dn * SIZE_D
	_dn += 1
	_d[i] = size
	_d[i + 1] = 0.0
	_d[i + 2] = 0.0
	_d[i + 3] = p.x
	_d[i + 4] = 0.0
	_d[i + 5] = size
	_d[i + 6] = 0.0
	_d[i + 7] = p.y
	_d[i + 8] = 0.0
	_d[i + 9] = 0.0
	_d[i + 10] = size
	_d[i + 11] = p.z
	_d[i + 12] = col.r
	_d[i + 13] = col.g
	_d[i + 14] = col.b
	_d[i + 15] = col.a


## A tail through a row of points, oldest first, ending at the thing itself.
func path(pts: PackedVector3Array, head: Vector3, wide: float, col: Color, strength := 1.0) -> void:
	var n := pts.size()
	if n == 0:
		return
	var before := (pts[1] if n > 1 else head) - pts[0]
	for i in n:
		var a := pts[i]
		var b := pts[i + 1] if i + 1 < n else head
		var after := (pts[i + 2] if i + 2 < n else head) - b if i + 1 < n else b - a
		var d := b - a
		if d.length_squared() < 0.0001:
			continue
		var tb := (d.normalized() + after.normalized()) if after != Vector3.ZERO else d
		var u0 := float(i) / n
		var u1 := float(i + 1) / n
		strip(a, b, before, tb, wide * u0, wide * u1, u0 * strength, u1 * strength, col)
		before = tb


## Stays and fades.
func leave(a: Vector3, b: Vector3, wa: float, wb: float, col: Color, secs: float, grow := 1.0, coil := 0.0, power := 1.0) -> void:
	if _left.size() > 220:
		_left.pop_front()
	var l := Left.new()
	l.a = a
	l.b = b
	l.wa = wa
	l.wb = wb
	l.col = col
	l.secs = secs
	l.left = secs
	l.grow = grow
	l.coil = coil
	l.power = power
	_left.append(l)


## Fire out of a barrel.
func tongue(p: Vector3, dir: Vector3, long: float, col: Color, secs := 0.06) -> void:
	if _tongues.size() >= TONGUES:
		_tongues.pop_front()
	var l := Left.new()
	l.a = p
	l.b = dir * long
	l.wa = randf_range(0.75, 1.1) * long * (1.0 if randf() < 0.5 else -1.0)
	l.wb = float(randi() % 8)
	l.col = col
	l.secs = secs
	l.left = secs
	_tongues.append(l)


func clear() -> void:
	_left.clear()
	_tongues.clear()
	_sn = 0
	_dn = 0


func _process(dt: float) -> void:
	for i in range(_left.size() - 1, -1, -1):
		var l := _left[i]
		l.left -= dt
		if l.left <= 0.0:
			_left.remove_at(i)
			continue
		var k := l.left / l.secs
		var g := lerpf(l.grow, 1.0, k)
		if l.coil > 0.0:
			_coil(l, k)
			continue
		var d := l.b - l.a
		strip(l.a, l.b, d, d, l.wa * g, l.wb * g, k * l.power, k * l.power, l.col)
	var tn := 0
	for i in range(_tongues.size() - 1, -1, -1):
		var l := _tongues[i]
		var k := l.left / l.secs
		_tm.set_instance_transform(tn, Transform3D(Basis(l.b * lerpf(1.15, 0.8, k), Vector3(l.wa, l.wb, sqrt(k)), Vector3.BACK), l.a))
		_tm.set_instance_color(tn, l.col)
		tn += 1
		l.left -= dt
		if l.left <= 0.0:
			_tongues.remove_at(i)
	_tm.visible_instance_count = tn
	if _sn > 0:
		_sm.buffer = _s
	_sm.visible_instance_count = _sn
	if _dn > 0:
		_dm.buffer = _d
	_dm.visible_instance_count = _dn
	_sn = 0
	_dn = 0


## A corkscrew around a line that opens up as it fades.
func _coil(l: Left, k: float) -> void:
	var d := l.b - l.a
	var len_ := minf(d.length(), 90.0)
	if len_ < 1.0:
		return
	d = d.normalized()
	var side := d.cross(Vector3.UP).normalized() if absf(d.y) < 0.95 else Vector3.RIGHT
	var up := side.cross(d)
	var r := l.coil * (0.35 + 1.0 - k)
	var n := mini(roundi(len_ * 1.6), 110)
	var last := l.a
	var was := d
	for i in n:
		var u := float(i + 1) / n
		var ang := u * len_ * 1.35 + (1.0 - k) * 2.0
		var fan := minf(u * 12.0, 1.0) * r
		var p := l.a + d * len_ * u + (side * cos(ang) + up * sin(ang)) * fan
		var t := p - last
		strip(last, p, was, t, l.wa, l.wa, k * (1.0 - u * 0.6), k * (1.0 - u * 0.6), l.col)
		last = p
		was = t
