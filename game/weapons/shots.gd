class_name Shots
extends Node3D
## Everything that takes time to get where it is going: rockets, blades, dynamite, bullets from the other side.
## Every machine flies its own copy. Only the machine that owns the shooter decides what a player's shot hits, and only
## the machine that owns a car decides whether an enemy shot hits it.

class Shot:
	var kind := ""
	var pos := Vector3.ZERO
	var vel := Vector3.ZERO
	var grav := 0.0
	var life := 3.0
	var t := 0.0
	var size := 0.2
	var dmg := 0.0
	var aoe := 0.0
	var knock := 0.0
	var slot := -1
	var mine := false                ## This machine decides what it hits.
	var gun: Content.Gun
	var mk := 1
	var flags := 0
	var bounces := 0
	var pierce := 0
	var target: Foe
	var homing := 0.0
	var done: Dictionary = {}
	var spin := 0.0
	var roll := Vector3.RIGHT
	var trail := 0.0
	var to := Vector3.ZERO
	var fuse := -1.0
	var child := 0
	var stuck := false

## Something lying on the ground that keeps hurting: fire, glue, acid, molten glass.
class Zone:
	var kind := ""
	var pos := Vector3.ZERO
	var radius := 3.0
	var life := 4.0
	var dps := 5.0
	var slot := -1
	var mine := false
	var tick := 0.0
	var puff := 0.0

class Batch:
	var mm := MultiMesh.new()
	var node := MultiMeshInstance3D.new()
	var n := 0

const MESHES: Dictionary[String, String] = {"rocket": "rocket", "missile": "missile", "saw": "sawblade", "dynamite": "dynamite", "rock": "rock_thrown", "glob": "glob",
	"acid": "glob", "papers": "papers", "mortar": "mortar_shell", "nail": "nail", "wasp": "wasp", "coffin": "coffin"}
const CAP := 64

var shots: Array[Shot] = []
var zones: Array[Zone] = []
var _batches: Dictionary[String, Batch] = {}
var _ray := PhysicsRayQueryParameters3D.new()


func _init() -> void:
	name = "Shots"
	_ray.collision_mask = 1 | 4
	_ray.hit_back_faces = false


func _ready() -> void:
	var root: Node = null
	if ResourceLoader.exists("res://assets/guns/projectiles.glb"):
		root = (load("res://assets/guns/projectiles.glb") as PackedScene).instantiate()
	for k: String in MESHES:
		var b := Batch.new()
		b.mm.transform_format = MultiMesh.TRANSFORM_3D
		var n := root.find_child(MESHES[k], true, false) as MeshInstance3D if root else null
		b.mm.mesh = n.mesh if n else _stand_in(k)
		b.mm.instance_count = CAP
		b.mm.visible_instance_count = 0
		b.node.multimesh = b.mm
		b.node.custom_aabb = AABB(Vector3(-300, -80, -300), Vector3(600, 300, 600))
		b.node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		if k == "acid":
			b.node.material_override = _plain(Color(0.25, 0.6, 0.05), 0.0, 0.1, Color(0.2, 0.9, 0.05) * 0.8)
		elif k == "glob":
			b.node.material_override = _plain(Color(0.85, 0.8, 0.62), 0.0, 0.15)
		add_child(b.node)
		_batches[k] = b
	if root:
		root.free()


static func _plain(c: Color, metal: float, rough: float, glow := Color.BLACK) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.metallic = metal
	m.roughness = rough
	if glow != Color.BLACK:
		m.emission_enabled = true
		m.emission = glow
	return m


static func _stand_in(k: String) -> Mesh:
	var m: PrimitiveMesh
	match k:
		"saw":
			var c := CylinderMesh.new()
			c.top_radius = 0.35
			c.bottom_radius = 0.35
			c.height = 0.03
			m = c
			m.material = _plain(Color("b8bcc0"), 1.0, 0.25)
		"dynamite":
			var c := BoxMesh.new()
			c.size = Vector3(0.14, 0.14, 0.5)
			m = c
			m.material = _plain(Color("9c1a10"), 0.0, 0.6)
		"papers":
			var c := BoxMesh.new()
			c.size = Vector3(0.36, 0.02, 0.5)
			m = c
			m.material = _plain(Color("ddd3b8"), 0.0, 0.9)
		"rock":
			var c := SphereMesh.new()
			c.radius = 0.2
			c.height = 0.3
			c.radial_segments = 7
			c.rings = 4
			m = c
			m.material = _plain(Color("7a6248"), 0.0, 0.95)
		"glob", "acid":
			var c := SphereMesh.new()
			c.radius = 0.2
			c.height = 0.4
			c.radial_segments = 12
			c.rings = 6
			m = c
		_:
			var c := BoxMesh.new()
			c.size = Vector3(0.12, 0.12, 0.6)
			m = c
			m.material = _plain(Color("8a2a1a"), 0.1, 0.5)
	return m


func clear() -> void:
	shots.clear()
	zones.clear()


# --- From the players --------------------------------------------------------------------------------------------------------

## One projectile of a player's gun. `mine` on the shooter's machine only.
func launch(kind: String, from: Vector3, vel: Vector3, slot: int, mine: bool, gun: Content.Gun, mk: int, dmg: float, more := {}) -> Shot:
	var s := Shot.new()
	s.kind = kind
	s.pos = from
	s.vel = vel
	s.slot = slot
	s.mine = mine
	s.gun = gun
	s.mk = mk
	s.dmg = dmg
	s.aoe = gun.aoe if gun else 0.0
	s.knock = gun.knock if gun else 0.0
	s.life = 3.0
	s.roll = Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized()
	for k: String in more:
		s.set(k, more[k])
	shots.append(s)
	return s


## Hurts everything of theirs around a point. On the shooter's machine.
func blast(p: Vector3, radius: float, dmg: float, knock: float, slot: int, flags := 0, skip: Foe = null) -> int:
	var kills := 0
	for f in Game.horde.near(p, radius):
		if f == skip:
			continue
		var to := f.centre() - p
		var d := maxf(to.length() - f.radius(), 0.0)
		var k := clampf(1.0 - d / radius, 0.0, 1.0)
		k = 0.4 + 0.6 * k
		var dir := (to.normalized() + Vector3.UP * 0.55).normalized()
		if Arsenal.strike(slot, f, dmg * k, flags | Foe.BLAST, dir, knock * k * 2.4):
			kills += 1
	return kills


func zone(kind: String, p: Vector3, radius: float, life: float, dps: float, slot: int, mine: bool) -> void:
	if zones.size() > 90:
		zones.pop_front()
	var z := Zone.new()
	z.kind = kind
	z.pos = p
	z.radius = radius
	z.life = life
	z.dps = dps
	z.slot = slot
	z.mine = mine
	zones.append(z)


# --- From the other side --------------------------------------------------------------------------------------------------------

func foe_shot(kind: int, from: Vector3, dir: Vector3, speed: float, dmg: float, late: float) -> void:
	var s := Shot.new()
	s.kind = "plasma" if kind == Horde.KIND_PLASMA else "bullet"
	s.vel = dir * speed
	s.pos = from + s.vel * clampf(late, 0.0, 0.12)
	s.dmg = dmg
	s.life = 2.2
	s.size = 0.25
	shots.append(s)


func foe_lob(kind: int, from: Vector3, to: Vector3, secs: float, dmg: float, radius: float, late: float) -> void:
	var s := Shot.new()
	s.kind = {Horde.KIND_DYNAMITE: "dynamite", Horde.KIND_ROCK: "rock", Horde.KIND_ACID: "acid", Horde.KIND_ROCKET: "rocket"}.get(kind, "rock")
	var left := maxf(secs - late, 0.15)
	s.grav = 22.0
	s.pos = from
	s.to = to
	s.vel = (to - from) / left + Vector3.UP * 11.0 * left
	s.life = left + (0.55 if kind == Horde.KIND_DYNAMITE else 0.05)
	s.fuse = s.life
	s.dmg = dmg
	s.aoe = radius
	s.roll = Vector3(randf_range(-1, 1), 0.2, randf_range(-1, 1)).normalized()
	shots.append(s)
	if kind == Horde.KIND_DYNAMITE or kind == Horde.KIND_ROCKET:
		Game.vfx.warn(to, radius, s.life)
	elif kind == Horde.KIND_ACID:
		Game.vfx.warn(to, radius, s.life, Color(0.45, 1.0, 0.15))


## A blast that hurts everybody. Each machine looks after its own cars; the host also after the enemies in it.
func foe_blast(p: Vector3, radius: float, dmg: float, kind: int) -> void:
	if kind == 0:
		Game.vfx.explosion(p, radius * 0.62, false)
		Game.vfx.blood(p, Vector3.UP * 7.0, 40, "slime")
		Game.vfx.chunks("meat", p, Vector3.UP * 7.0, 14)
		Game.arena.stain(p, radius * 0.9, Vector3.ZERO, "flesh")
		Sfx.at("bloater_burst", p)
	else:
		Game.vfx.explosion(p, radius)
	_hurt_cars(p, radius, dmg, "blast")
	if multiplayer.is_server():
		for f in Game.horde.near(p, radius):
			var to := f.centre() - p
			Game.horde._take(f, dmg * 1.6, Foe.BLAST, (to.normalized() + Vector3.UP * 0.5).normalized(), 16.0, -1)


func _hurt_cars(p: Vector3, radius: float, dmg: float, cause: String) -> void:
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive:
			continue
		var gap := Horde.car_gap(c, p)
		if gap < radius:
			var k := 0.35 + 0.65 * (1.0 - gap / radius)
			var dir := (c.global_position + Vector3.UP * 0.5 - p).normalized()
			Game.cars.hurt(c.slot, dmg * k, p, cause, (dir + Vector3.UP * 0.7).normalized() * (6.0 + dmg * 0.22) * k)


# --- Flying ---------------------------------------------------------------------------------------------------------------------------

func _physics_process(dt: float) -> void:
	if Game.arena == null or Game.arena.map == null or Engine.get_physics_frames() % 2 != 0:
		return
	dt *= 2.0
	for i in range(shots.size() - 1, -1, -1):
		var s := shots[i]
		s.t += dt
		s.life -= dt
		if s.homing > 0.0:
			_steer(s, dt)
		s.vel.y -= s.grav * dt
		var next := s.pos + s.vel * dt
		var over := false
		if s.slot < 0:
			over = _foe_step(s, next)
		else:
			over = _my_step(s, next, dt)
		if over or s.life <= 0.0:
			if not over:
				_expire(s)
			shots.remove_at(i)
	_run_zones(dt)


func _steer(s: Shot, dt: float) -> void:
	if s.target == null or not s.target.alive or s.target.doomed > 0.0:
		s.target = Game.horde.target_for(s.pos, 60.0, s.vel.normalized(), -0.2) if fmod(s.t, 0.2) < dt else null
	if s.target:
		var want := (s.target.centre() - s.pos).normalized()
		var sp := s.vel.length()
		var dir := s.vel / maxf(sp, 0.01)
		s.vel = dir.slerp(want, clampf(s.homing * dt, 0.0, 1.0)).normalized() * sp if dir.dot(want) > -0.99 else want * sp


func _world(a: Vector3, b: Vector3) -> Dictionary:
	_ray.from = a
	_ray.to = b
	return get_world_3d().direct_space_state.intersect_ray(_ray)


func _foe_step(s: Shot, next: Vector3) -> bool:
	if s.fuse >= 0.0:
		# Lobbed: goes off when its time is up, wherever it lies by then.
		if s.life <= 0.0:
			_burst(s)
			return true
		if not s.stuck:
			var hit := _world(s.pos, next)
			if not hit.is_empty() and s.t > 0.15:
				if s.kind != "dynamite":
					s.pos = hit["position"]
					_burst(s)
					return true
				s.pos = (hit["position"] as Vector3) + (hit["normal"] as Vector3) * 0.12
				s.vel = Vector3.ZERO
				s.grav = 0.0
				s.stuck = true
				s.life = minf(s.life, 0.6)
			else:
				s.pos = next
		if s.kind == "dynamite" and randf() < 0.4:
			Game.vfx.sparks(s.pos + Vector3.UP * 0.2, Vector3.UP, 1)
		return false
	for c: Car in Game.cars.all.values():
		if not c.alive:
			continue
		var mid := c.global_position + c.global_basis.y * c.def.size.y * 0.5
		if mid.distance_squared_to(next) > 16.0:
			continue
		var q := Geometry3D.get_closest_point_to_segment(mid, s.pos, next)
		if Horde.car_gap(c, q) < s.size:
			if c.mine:
				Game.cars.hurt(c.slot, s.dmg, s.pos - s.vel.normalized() * 6.0, "bullet", s.vel.normalized() * 0.4)
			Game.vfx.sparks(q, -s.vel.normalized(), 4, Color(0.4, 1.0, 0.5) if s.kind == "plasma" else Color(1.0, 0.62, 0.25))
			Sfx.at("bullet_impact_metal", q)
			return true
	var hit := _world(s.pos, next)
	if not hit.is_empty():
		Game.vfx.impact(hit["position"], hit["normal"])
		Sfx.at("bullet_impact_dirt", hit["position"], -6.0)
		return true
	s.pos = next
	return false


func _burst(s: Shot) -> void:
	match s.kind:
		"rock":
			Game.vfx.impact(s.pos, Vector3.UP)
			Game.vfx.chunks("rock", s.pos, Vector3.UP * 2.0, 3)
			_hurt_cars(s.pos, s.aoe, s.dmg, "rock")
		"acid":
			Game.vfx.blood(s.pos, Vector3.UP * 5.0, 14, "slime")
			Sfx.at("gib_splat", s.pos)
			_hurt_cars(s.pos, s.aoe, s.dmg, "acid")
			zone("acid", s.pos, s.aoe, 5.0, s.dmg * 0.5, -1, true)
		_:
			foe_blast(s.pos, s.aoe, s.dmg, 1)


func _my_step(s: Shot, next: Vector3, dt: float) -> bool:
	var dir := s.vel.normalized()
	var step := s.pos.distance_to(next)
	# Enemies in the way
	if s.mine and s.kind != "hole":
		for h: Array in Game.horde.along(s.pos, dir, step, s.size):
			var f: Foe = h[1]
			if s.done.has(f.id) or (f.state == Foe.S.RISE and f.t < 0.3):
				continue
			s.done[f.id] = true
			var p := s.pos + dir * float(h[0])
			if s.aoe > 0.0:
				s.pos = p
				_expire(s, f)
				return true
			Arsenal.strike(s.slot, f, s.dmg, s.flags, dir, s.knock)
			if s.kind == "wasp":
				if s.child > 0:
					s.target = null
					s.child -= 1
					s.done.clear()
					s.vel = -s.vel * 0.6 + Vector3.UP * 5.0
					return false
				return true
			s.pierce -= 1
			if s.pierce < 0:
				return true
	var hit := _world(s.pos, next)
	if not hit.is_empty():
		var n: Vector3 = hit["normal"]
		var p: Vector3 = hit["position"]
		if s.bounces > 0:
			s.bounces -= 1
			s.pos = p + n * 0.1
			s.vel = s.vel.bounce(n) * 0.92
			s.done.clear()
			if s.kind == "saw":
				Game.vfx.sparks(p, n, 9)
				Sfx.at("ricochet", p, -4.0)
				# Bounces towards somebody, if there is somebody.
				if s.mine:
					var f := Game.horde.target_for(s.pos, 32.0)
					if f:
						s.vel = (f.centre() - s.pos).normalized() * s.vel.length()
			return false
		s.pos = p + n * 0.15
		_expire(s, null, n)
		return true
	s.pos = next
	# Trails
	s.trail -= dt
	if s.trail <= 0.0:
		match s.kind:
			"rocket", "missile":
				s.trail = 0.022
				Game.vfx.smoke(s.pos - dir * 0.5, 0.42, 0.4, Color(0.42, 0.4, 0.38), dir * 2.0)
				Game.vfx.ember(s.pos - dir * 0.4, Color(1.0, 0.6, 0.2), -dir * 5.0)
			"mortar":
				s.trail = 0.02
				Game.vfx.ember(s.pos, Color(0.9, 0.4, 1.0), Vector3.ZERO)
			"papers":
				s.trail = 0.1
				Game.vfx.ember(s.pos, Color(0.95, 0.9, 0.7))
			_:
				s.trail = 1.0
	return false


## The end of a player's projectile: a bang, a puddle, or nothing at all.
func _expire(s: Shot, on: Foe = null, n := Vector3.UP) -> void:
	if s.slot < 0:
		return
	var g := s.gun
	match s.kind:
		"rocket", "missile", "mortar", "papers", "coffin":
			Game.vfx.explosion(s.pos, s.aoe * (0.7 if s.kind == "papers" else 0.85), true)
			if s.kind == "mortar":
				for i in 26:
					Game.vfx.ember(s.pos, Color.from_hsv(randf(), 0.7, 1.0), Vector3(randf_range(-1, 1), randf_range(-0.3, 1), randf_range(-1, 1)).normalized() * randf_range(6.0, 16.0))
			if s.mine:
				if on:
					Arsenal.strike(s.slot, on, s.dmg, s.flags | Foe.BLAST, s.vel.normalized() + Vector3.UP * 0.3, s.knock * 1.4)
				blast(s.pos, s.aoe, s.dmg * 0.85, s.knock, s.slot, s.flags, on)
			if s.child > 0:
				for i in s.child:
					var a := TAU * i / s.child + randf()
					launch(s.kind, s.pos + n * 0.4, Vector3(cos(a), 1.1, sin(a)) * 8.0 + n * 3.0, s.slot, s.mine, g, 1, s.dmg * 0.35, {"aoe": s.aoe * 0.55, "grav": 22.0, "life": 0.7, "knock": s.knock * 0.4})
		"glob":
			Sfx.at("gib_splat", s.pos, -6.0)
			zone("glue", s.pos, s.aoe, 4.5, s.dmg * 0.4, s.slot, s.mine)
			if on and s.mine:
				Arsenal.strike(s.slot, on, s.dmg, s.flags | Foe.STUCK, s.vel.normalized(), 0.0)
		"saw", "nail":
			Game.vfx.sparks(s.pos, n, 6)


# --- Puddles and fires --------------------------------------------------------------------------------------------------------------------

func _run_zones(dt: float) -> void:
	for i in range(zones.size() - 1, -1, -1):
		var z := zones[i]
		z.life -= dt
		if z.life <= 0.0:
			zones.remove_at(i)
			continue
		z.puff -= dt
		if z.puff <= 0.0:
			var a := randf() * TAU
			var r := sqrt(randf()) * z.radius
			var p := z.pos + Vector3(cos(a) * r, 0.0, sin(a) * r)
			p.y = maxf(Game.ground(p), z.pos.y - 0.6) + 0.15
			match z.kind:
				"fire":
					z.puff = 0.09 / maxf(z.radius * 0.5, 0.6)
					Game.vfx.flame(p, randf_range(0.6, 1.1))
				"molten":
					z.puff = 0.05
					Game.vfx.ember(p, Color(1.0, 0.6, 0.2))
				"acid":
					z.puff = 0.06
					Game.vfx.smoke(p, 0.7, 0.28, Color(0.25, 0.5, 0.08), Vector3.UP * 0.5)
				"glue":
					z.puff = 0.2
					Game.vfx.blood(p, Vector3.UP, 1, "bug")
		z.tick -= dt
		if z.tick > 0.0:
			continue
		z.tick = 0.25
		if z.slot < 0:
			for c: Car in Game.cars.all.values():
				if c.mine and c.alive and Horde.car_gap(c, z.pos) < z.radius and c.build.fx("hazmat") <= 0.0:
					Game.cars.hurt(c.slot, z.dps * 0.25, z.pos, z.kind)
					c.slowed = maxf(c.slowed, 0.5)
		elif z.mine:
			var fl := Foe.DOT
			if z.kind == "fire" or z.kind == "molten":
				fl |= Foe.IGNITE
			elif z.kind == "glue":
				fl |= Foe.STUCK
			for f in Game.horde.near(z.pos, z.radius):
				if not f.def.flies:
					Game.horde.hit(f, z.dps * 0.25, fl, Vector3.ZERO, 0.0, z.slot)


# --- Drawing -------------------------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	for k: String in _batches:
		_batches[k].n = 0
	var ahead := (Engine.get_physics_frames() % 2 + Engine.get_physics_interpolation_fraction()) / Engine.physics_ticks_per_second
	for s in shots:
		var p := s.pos + s.vel * ahead
		match s.kind:
			"bullet":
				var d := s.vel.normalized()
				Game.vfx.beam(p, p - d * 1.7, 0.16, Color(1.0, 0.55, 0.2), 0.001)
				continue
			"plasma":
				var d := s.vel.normalized()
				Game.vfx.beam(p, p - d * 1.1, 0.5, Color(0.3, 1.0, 0.35), 0.001)
				continue
		var b: Batch = _batches.get(s.kind, _batches["nail"])
		if b.n >= CAP:
			continue
		s.spin += dt * (38.0 if s.kind == "saw" else 9.0)
		var basis_ := Basis.IDENTITY
		if s.kind == "saw":
			basis_ = Basis(Vector3.UP, s.spin)
		elif s.kind in ["dynamite", "rock", "coffin", "papers", "glob", "acid"] and not s.stuck:
			basis_ = Basis(s.roll, s.spin)
		elif s.vel.length_squared() > 0.01:
			var d := s.vel.normalized()
			basis_ = Basis.looking_at(d, Vector3.UP if absf(d.y) < 0.98 else Vector3.RIGHT)
		b.mm.set_instance_transform(b.n, Transform3D(basis_, p))
		b.n += 1
	for k: String in _batches:
		var b := _batches[k]
		b.mm.visible_instance_count = b.n
		b.node.visible = b.n > 0
