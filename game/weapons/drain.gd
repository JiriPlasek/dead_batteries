class_name Drain
extends Node3D
## The Plughole: the table turns out to have one. Everything light goes round, in and down.

const SECS := 2.6
const MOUTH := 0.19                ## How much of the radius is hole.

var at := Vector3.ZERO
var radius := 11.0
var dmg := 30.0
var slot := -1
var mine := false
var burst := false
var _t := 0.0
var _tick := 0.0
var _bits := 0.0
var _mat := ShaderMaterial.new()
var _disc := MeshInstance3D.new()
var _rim := MeshInstance3D.new()
var _loop: AudioStreamPlayer3D
var _ate := 0
static var _grid: ArrayMesh


static func open(p: Vector3, r: float, damage: float, c: Car, bursts: bool) -> void:
	var d := Drain.new()
	d.at = p
	d.radius = r
	d.dmg = damage
	d.slot = c.slot
	d.mine = c.mine
	d.burst = bursts
	Game.shots.add_child(d)
	if c.mine:
		Game.cars.tell_pull(p, r, SECS)


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	global_position = at
	_disc.mesh = _polar()
	_mat.shader = preload("res://vfx/drain.gdshader")
	_mat.set_shader_parameter("heights", Game.vfx.heights)
	_mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	_mat.set_shader_parameter("at", at)
	_mat.set_shader_parameter("mouth", MOUTH)
	_mat.set_shader_parameter("dust", Game.vfx.dust_colour().darkened(0.25))
	_disc.material_override = _mat
	_disc.top_level = true
	_disc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_disc.custom_aabb = AABB(at - Vector3(radius, 30.0, radius), Vector3(radius * 2.0, 60.0, radius * 2.0))
	add_child(_disc)
	_disc.global_transform = Transform3D.IDENTITY
	var t := TorusMesh.new()
	t.inner_radius = 0.86
	t.outer_radius = 1.0
	t.rings = 40
	t.ring_segments = 10
	_rim.mesh = t
	_rim.material_override = CarVisual.part_material("chrome")
	var n := Game.normal(at)
	_rim.basis = Basis(Quaternion(Vector3.UP, n))
	add_child(_rim)
	_loop = Sfx.loop3d("plughole_loop", self)


static func _polar() -> ArrayMesh:
	if _grid:
		return _grid
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 72
	var rows := 14
	for i in n + 1:
		for k in rows + 1:
			st.set_uv(Vector2(float(i) / n, float(k) / rows))
			st.set_normal(Vector3.UP)
			st.add_vertex(Vector3.ZERO)
	for i in n:
		for k in rows:
			var a := i * (rows + 1) + k
			for q: int in [a, a + 1, a + rows + 1, a + 1, a + rows + 2, a + rows + 1]:
				st.add_index(q)
	_grid = st.commit()
	return _grid


func _process(dt: float) -> void:
	_t += dt
	var on := smoothstep(0.0, 0.28, _t) * (1.0 - smoothstep(SECS - 0.22, SECS, _t))
	if _t >= SECS:
		_shut()
		return
	_mat.set_shader_parameter("radius", radius * (0.55 + 0.45 * on))
	_mat.set_shader_parameter("fade", on)
	_mat.set_shader_parameter("t", _t)
	var mouth := radius * MOUTH * on
	_rim.scale = Vector3(1.0, 0.8, 1.0) * maxf(mouth * 1.02, 0.01)
	_rim.position = Vector3.UP * 0.05
	Sfx.level(_loop, on, 0.9 + _t * 0.12)
	Game.vfx.light(at + Vector3.UP * 1.4, Color(0.62, 0.35, 1.0), 2.4 * on, radius, 0.08)
	# Loose stuff on its way in.
	_bits += dt * 46.0
	while _bits > 1.0:
		_bits -= 1.0
		var a := randf() * TAU
		var r := radius * sqrt(randf_range(0.12, 1.0))
		var p := at + Vector3(cos(a), 0.0, sin(a)) * r
		p.y = Game.ground(p) + 0.3
		var way := (Vector3(-cos(a), 0.0, -sin(a)) * 0.8 + Vector3(-sin(a), 0.0, cos(a)) * 1.1) * (5.0 + 9.0 * (1.0 - r / radius))
		Game.vfx.dust(p, way, randf_range(0.6, 1.3), 0.5, 0.5)
		if randf() < 0.14:
			Game.vfx.chunks("rock", p, way * 0.6 + Vector3.UP, 1)
	_swallow(dt, mouth)
	_tick -= dt
	if _tick > 0.0:
		return
	_tick = 0.2
	for f in Game.horde.near(at + Vector3.UP * 0.5, radius * 0.95):
		if f.boss or not f.alive:
			continue
		var d := Vector2(f.show.x - at.x, f.show.z - at.z).length()
		if not mine:
			continue
		if d < mouth + 1.0 and f.def.mass <= 1.2:
			if Arsenal.strike(slot, f, dmg * 3.0, Foe.PIERCE_SHIELD, Vector3.DOWN, 0.5):
				_ate += 1
		else:
			Arsenal.strike(slot, f, dmg * 0.22, Foe.DOT | Foe.PIERCE_SHIELD, Vector3.ZERO, 0.0)
	if mine and Game.boss and Game.boss.awake:
		for f in Game.horde.near(at + Vector3.UP * 0.5, radius * 0.6):
			if f.boss:
				Arsenal.strike(slot, f, dmg * 0.9, Foe.PIERCE_SHIELD, Vector3.DOWN, 0.0)


## Bodies and what used to be bodies go down too.
func _swallow(dt: float, mouth: float) -> void:
	var v := Game.horde.view
	for b in v.bodies:
		_drag(b.pos, dt, mouth, func(p: Vector3) -> void: b.pos = p)
	for b in v.bits:
		_drag(b.pos, dt, mouth, func(p: Vector3) -> void: b.pos = p)


func _drag(p: Vector3, dt: float, mouth: float, put: Callable) -> void:
	var to := Vector2(at.x - p.x, at.z - p.z)
	var d := to.length()
	if d > radius * 0.8 or absf(p.y - at.y) > 6.0:
		return
	var way := to / maxf(d, 0.05)
	var turn := Vector2(-way.y, way.x)
	var go := (way * 0.75 + turn * 0.55) * (4.0 + 14.0 * (1.0 - d / radius)) * dt
	p.x += go.x
	p.z += go.y
	if d < mouth:
		p.y -= dt * 9.0
	put.call(p)


func _shut() -> void:
	Game.vfx.shock(at, radius * 0.5, Color(0.7, 0.5, 1.0), 0.3)
	Game.vfx.dust(at + Vector3.UP * 0.4, Vector3.UP * 3.0, 2.4, 0.7, 0.8)
	Sfx.at("slam_impact", at, -5.0, 1.5)
	if burst:
		# It all comes back up.
		Game.vfx.explosion(at + Vector3.UP * 0.6, radius * 0.6, true)
		Game.vfx.blood(at + Vector3.UP, Vector3.UP * 14.0, 40, "flesh")
		Game.vfx.chunks("meat", at + Vector3.UP, Vector3.UP * 15.0, 16)
		Sfx.at("gib_splat", at)
		if mine:
			Game.shots.blast(at + Vector3.UP * 0.4, radius * 0.75, dmg * 4.0 + _ate * 12.0, 16.0, slot, Foe.LIFT)
	queue_free()
