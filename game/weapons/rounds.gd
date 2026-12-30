class_name Rounds
extends Node3D
## What comes out of the guns that shoot straight: nails, staples, shot. Who is hit is settled when the trigger is pulled,
## but it happens when the thing gets there, and what has died in the meantime is flown past.

class Sort:
	var mesh: Mesh
	var big := 1.0
	var speed := 125.0
	var tail := 5.0                  ## Metres of light behind it.
	var wide := 0.1
	var dot := 0.4
	var spin := 0.0                  ## Turns about its own axis ...
	var tumble := 0.0                ## ... or end over end.
	var sticks := 0.0                ## How far it goes into the ground, as a share of its length. 0: it does not stay.
	var line := 0.0                  ## Seconds a thin line of smoke stays behind.
	var glow := 0.0                  ## Seconds the way it took keeps glowing.
	var col := Color.WHITE
	var mm := MultiMesh.new()
	var n := 0
	var held := MultiMesh.new()      ## The ones that are stuck in something.
	var held_xf: Array[Transform3D] = []
	var held_t := PackedFloat32Array()
	var next := 0

class Round:
	var look: Sort
	var by: Arsenal
	var gun: Content.Gun
	var from := Vector3.ZERO
	var pos := Vector3.ZERO
	var dir := Vector3.FORWARD
	var end := Vector3.ZERO
	var speed := 125.0
	var gone := 0.0
	var line: Array[Array] = []       ## Who is in the way: enemy, and where on it.
	var world := {}
	var dmg := 0.0
	var flags := 0
	var pierce := 0
	var col := Color.WHITE
	var tail := 0.0
	var spin := 0.0
	var over := false

const CAP := 200
const HELD := 140
const HELD_SECS := 16.0

var rounds: Array[Round] = []
var looks: Dictionary[String, Sort] = {}


func _init() -> void:
	name = "Rounds"


func _ready() -> void:
	var nail := Sort.new()
	nail.mesh = _from_file("nail")
	nail.big = 2.5
	nail.speed = 115.0
	nail.tail = 9.5
	nail.wide = 0.24
	nail.dot = 0.8
	nail.glow = 0.11
	nail.col = Color(1.0, 0.47, 0.06)
	nail.spin = 30.0
	nail.sticks = 0.3
	_add("nail_gun", nail)
	var staple := Sort.new()
	staple.mesh = _staple()
	staple.big = 1.25
	staple.speed = 105.0
	staple.tail = 6.0
	staple.wide = 0.17
	staple.dot = 0.55
	staple.glow = 0.07
	staple.col = Color(0.22, 0.58, 1.0)
	staple.tumble = 26.0
	staple.sticks = 0.45
	_add("staple_gun", staple)
	var pellet := Sort.new()
	var ball := SphereMesh.new()
	ball.radius = 0.075
	ball.height = 0.15
	ball.radial_segments = 8
	ball.rings = 4
	pellet.mesh = ball
	pellet.speed = 125.0
	pellet.tail = 6.0
	pellet.wide = 0.2
	pellet.dot = 0.6
	pellet.line = 0.3
	pellet.col = Color(1.0, 0.36, 0.06)
	_add("boomstick", pellet)


func _add(id: String, l: Sort) -> void:
	var steel := Shots._plain(Color(0.72, 0.72, 0.74), 0.9, 0.34)
	for mm: MultiMesh in [l.mm, l.held]:
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = l.mesh
		mm.instance_count = CAP if mm == l.mm else HELD
		mm.visible_instance_count = 0
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = steel
		mi.custom_aabb = AABB(Vector3(-300, -80, -300), Vector3(600, 300, 600))
		mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
	looks[id] = l


static func _from_file(part: String) -> Mesh:
	var p := "res://assets/guns/projectiles.glb"
	if ResourceLoader.exists(p):
		var root := (load(p) as PackedScene).instantiate()
		var n := root.find_child(part, true, false) as MeshInstance3D
		var m: Mesh = n.mesh if n else null
		root.free()
		if m:
			return m
	var b := BoxMesh.new()
	b.size = Vector3(0.06, 0.06, 0.35)
	return b


## Points first.
static func _staple() -> Mesh:
	var st := SurfaceTool.new()
	for e: Array in [[Vector3(0.42, 0.045, 0.045), Vector3(0, 0, 0.14)], [Vector3(0.045, 0.045, 0.32), Vector3(-0.19, 0, 0)], [Vector3(0.045, 0.045, 0.32), Vector3(0.19, 0, 0)]]:
		var b := BoxMesh.new()
		b.size = e[0]
		st.append_from(b, 0, Transform3D(Basis.IDENTITY, e[1]))
	return st.commit()


func clear() -> void:
	rounds.clear()
	for l: Sort in looks.values():
		l.held_xf.clear()
		l.held_t.clear()
		l.next = 0
		l.n = 0
		l.mm.visible_instance_count = 0
		l.held.visible_instance_count = 0


## `line` comes from Horde.along: distance and enemy, nearest first. `world` is what the ray hit behind them, if anything.
func fire(by: Arsenal, g: Content.Gun, from: Vector3, dir: Vector3, end: Vector3, world: Dictionary, line: Array[Array], dmg: float, flags: int, pierce: int) -> void:
	var r := Round.new()
	r.look = looks.get(g.id, looks["nail_gun"])
	r.by = by
	r.gun = g
	r.from = from
	r.pos = from
	r.dir = dir
	r.end = end
	r.world = world
	r.dmg = dmg
	r.flags = flags
	r.pierce = pierce
	r.col = Color(1.0, 0.16, 0.03) if flags & Foe.IGNITE else r.look.col
	r.speed = r.look.speed * randf_range(0.86, 1.1)
	r.spin = randf() * TAU
	for h in line:
		var f: Foe = h[1]
		r.line.append([f, from + dir * float(h[0]) - _place(f)])
		if r.line.size() > pierce + 3:
			break
	rounds.append(r)


static func _place(f: Foe) -> Vector3:
	return (f.cap_a + f.cap_b) * 0.5 if f.boss else f.show


func _process(dt: float) -> void:
	for l: Sort in looks.values():
		l.n = 0
	for i in range(rounds.size() - 1, -1, -1):
		var r := rounds[i]
		if r.over:
			r.tail -= r.speed * dt
			if r.tail <= 0.0:
				rounds.remove_at(i)
				continue
		else:
			r.tail = minf(r.tail + r.speed * dt, r.look.tail)
			r.spin += dt * (r.look.spin + r.look.tumble)
			_fly(r, r.speed * dt)
		_draw(r)
	for l: Sort in looks.values():
		l.mm.visible_instance_count = l.n
		_run_held(l, dt)


func _fly(r: Round, go: float) -> void:
	while go > 0.0:
		var f: Foe = null
		while not r.line.is_empty():
			f = r.line[0][0]
			if f.alive and f.doomed <= 0.0:
				break
			r.line.remove_at(0)
			f = null
		var aim: Vector3 = _place(f) + r.line[0][1] if f else r.end
		var to := aim - r.pos
		var d := to.length()
		if d > 0.02 and to.dot(r.dir) > 0.0:
			r.dir = to / d
		else:
			d = 0.0                       # It has walked past me.
		if d > go:
			r.pos += r.dir * go
			r.gone += go
			return
		r.gone += d
		r.pos = aim
		go -= d
		if f:
			r.line.remove_at(0)
			if is_instance_valid(r.by):
				r.by.arrive(r, f, aim)
			r.pierce -= 1
			if r.pierce < 0:
				r.over = true
		else:
			r.over = true
			if not r.world.is_empty() and is_instance_valid(r.by):
				r.by.arrive_world(r)
				_stick(r)
		if r.over:
			if r.look.glow > 0.0:
				Game.trails.leave(r.from, r.pos, 0.02, 0.07, Color(r.col, 0.0), r.look.glow, 0.4, 0.0, 0.7)
			if r.look.line > 0.0:
				Game.trails.leave(r.from, r.pos, 0.012, 0.03, Color(0.62, 0.56, 0.5, 1.0), r.look.line, 2.4, 0.0, 0.35)
			return


func _draw(r: Round) -> void:
	var l := r.look
	Game.trails.strip(r.pos - r.dir * r.tail, r.pos, r.dir, r.dir, l.wide * 0.15, l.wide, 0.0, 1.0, Color(r.col, 0.0))
	if r.over:
		return
	Game.trails.dot(r.pos, l.dot, Color(r.col, 1.0))
	if l.n < CAP:
		l.mm.set_instance_transform(l.n, Transform3D(_lie(r).scaled(Vector3.ONE * l.big), r.pos))
		l.n += 1


func _lie(r: Round) -> Basis:
	var b := Basis.looking_at(r.dir, Vector3.UP if absf(r.dir.y) < 0.98 else Vector3.RIGHT)
	if r.look.tumble > 0.0:
		return b * Basis(Vector3.RIGHT, r.spin)
	return b * Basis(Vector3.BACK, r.spin)


## Stays in the wood, the sand or the sheet metal for a while.
func _stick(r: Round) -> void:
	var l := r.look
	if l.sticks <= 0.0 or not r.world.has("normal"):
		return
	var o: Variant = r.world.get("collider")
	if not is_instance_valid(o) or (o as Object).has_method(&"shot_at"):
		return                            # Things that fall over would leave it hanging in the air.
	var b := Basis.looking_at(r.dir, Vector3.UP if absf(r.dir.y) < 0.98 else Vector3.RIGHT) * Basis.from_euler(Vector3(randf_range(-0.35, 0.35), randf_range(-0.35, 0.35), r.spin))
	var xf := Transform3D(b.scaled(Vector3.ONE * l.big), r.pos - r.dir * (0.5 - l.sticks) * 0.35 * l.big)
	if l.held_xf.size() < HELD:
		l.held_xf.append(xf)
		l.held_t.append(HELD_SECS)
	else:
		l.held_xf[l.next] = xf
		l.held_t[l.next] = HELD_SECS
	l.held.set_instance_transform(l.next, xf)
	l.next = (l.next + 1) % HELD
	l.held.visible_instance_count = l.held_xf.size()


func _run_held(l: Sort, dt: float) -> void:
	for i in l.held_t.size():
		if l.held_t[i] <= 0.0:
			continue
		l.held_t[i] -= dt
		if l.held_t[i] < 0.6:
			var k := maxf(l.held_t[i] / 0.6, 0.001)
			l.held.set_instance_transform(i, Transform3D(l.held_xf[i].basis.scaled(Vector3.ONE * k), l.held_xf[i].origin))
