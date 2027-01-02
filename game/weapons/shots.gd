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
	var told := false                ## Acid: one has heard that it is coming down.
	var child := 0
	var stuck := false
	var big := 1.0                   ## Drawn this much larger than life.
	var path := PackedVector3Array() ## Where it has just been, oldest first.
	var tint := Color.WHITE
	var by := ""                     ## Which of them sent it.

## How a kind of thing looks on its way.
class Flair:
	var big := 1.0
	var tail := 0                    ## Points, sixty a second.
	var wide := 0.1
	var col := Color.WHITE
	var goo := false                 ## Smoke or slime instead of light.
	var dot := 0.0                   ## Glow at the head, or at the back end of things with a motor.

	static func of(big_: float, tail_: int, wide_: float, col_: Color, dot_ := 0.0, goo_ := false) -> Flair:
		var f := Flair.new()
		f.big = big_
		f.tail = tail_
		f.wide = wide_
		f.col = col_
		f.dot = dot_
		f.goo = goo_
		return f

## What lies on the ground is made of what its name says. Glue only holds on, that is not one of the four.
const GROUND: Dictionary[String, int] = {"fire": Element.FIRE, "molten": Element.FIRE, "acid": Element.ACID, "live": Element.ELECTRIC, "glue": Element.NONE}

## Something lying on the ground that keeps hurting: fire, glue, acid, molten glass, a line that is still live.
class Zone:
	var kind := ""
	var by := ""                     ## Whose it is, if it is one of theirs.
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
	"acid": "glob", "papers": "papers", "mortar": "mortar_shell", "nail": "nail", "wasp": "wasp", "coffin": "coffin",
	"plug": "", "blade": ""}
const MOTORS: Array[String] = ["rocket", "missile"]
## What the Landlord's tenants no longer need: what flies off it when it lands, and how that sounds.
const HOUSEHOLD := "res://assets/characters/machines/tenants_furniture.glb"
const TENANTS: Dictionary[String, Array] = {"armchair": ["wood", "crash_light"], "fridge": ["metal", "crash_heavy"], "bath": ["bone", "crash_heavy"],
	"toilet": ["bone", "bottle_smash"], "television": ["glass", "window_break"], "mattress": ["wood", "body_fall"]}
const CAP := 64
const ACID_SAYS := 0.6                 ## Seconds before it comes down one hears it.
const MAX_ZONES := 150

var shots: Array[Shot] = []
var zones: Array[Zone] = []
var _who: Array[Car] = []              ## Everybody who can be hit...
var _mids := PackedVector3Array()      ## ...and where, during this step.
## Meshes that are used one at a time: the finger, the hands.
var models: Dictionary[String, Mesh] = {}
var flair: Dictionary[String, Flair] = {
	"rocket": Flair.of(2.1, 9, 0.26, Color(1.0, 0.42, 0.08), 1.0),
	"missile": Flair.of(1.7, 10, 0.24, Color(1.0, 0.32, 0.08), 1.0),
	"mortar": Flair.of(2.0, 14, 0.24, Color(1.0, 0.4, 0.9), 1.1),
	"saw": Flair.of(1.75, 9, 0.34, Color(0.55, 0.8, 1.0), 0.0),
	"glob": Flair.of(1.9, 7, 0.17, Color(0.9, 0.84, 0.62), 0.0, true),
	"acid": Flair.of(1.7, 8, 0.2, Color(0.35, 1.0, 0.08), 0.7),
	"papers": Flair.of(1.8, 9, 0.12, Color(1.0, 0.9, 0.62), 0.0),
	"wasp": Flair.of(1.8, 9, 0.07, Color(1.0, 0.68, 0.05), 0.26),
	"dynamite": Flair.of(1.7, 8, 0.07, Color(1.0, 0.5, 0.12), 0.42),
	"rock": Flair.of(1.5, 5, 0.12, Color(0.55, 0.46, 0.36), 0.0, true),
	"plug": Flair.of(1.4, 10, 0.3, Color(0.5, 0.25, 1.0), 1.0),
	# Theirs always look the same, so that nobody has to think about whose it was.
	"bullet": Flair.of(1.0, 5, 0.2, Color(1.0, 0.1, 0.2), 0.62),
	"plasma": Flair.of(1.0, 6, 0.3, Color(0.5, 0.22, 1.0), 0.95),
}
var _batches: Dictionary[String, Batch] = {}
var _acid_t := -9.0                    ## When one last heard acid coming down, and where.
var _acid_at := Vector3.ZERO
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
		var n := root.find_child(MESHES[k], true, false) as MeshInstance3D if root and MESHES[k] != "" else null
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
		var f := root.find_child("finger", true, false) as MeshInstance3D
		if f:
			models["finger"] = f.mesh
		root.free()
	if ResourceLoader.exists("res://assets/guns/giant_hands.glb"):
		var hands := (load("res://assets/guns/giant_hands.glb") as PackedScene).instantiate()
		for k: String in ["point", "flat"]:
			var h := hands.find_child(k, true, false) as MeshInstance3D
			if h:
				models["hand_" + k] = h.mesh
		hands.free()
	if PartPack.exists(HOUSEHOLD):
		var flat := PartPack.open(HOUSEHOLD)
		for mi in PartPack.pieces(flat):
			var b := Batch.new()
			b.mm.transform_format = MultiMesh.TRANSFORM_3D
			b.mm.mesh = mi.mesh
			b.mm.instance_count = CAP
			b.mm.visible_instance_count = 0
			b.node.multimesh = b.mm
			b.node.material_override = PartPack.material()
			b.node.custom_aabb = AABB(Vector3(-300, -80, -300), Vector3(600, 300, 600))
			b.node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			add_child(b.node)
			_batches[String(mi.name)] = b
			flair[String(mi.name)] = Flair.of(1.0, 6, 0.1, Color(0.42, 0.38, 0.34), 0.0, true)
		flat.free()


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
		"plug":
			var c := CylinderMesh.new()
			c.top_radius = 0.46
			c.bottom_radius = 0.34
			c.height = 0.34
			m = c
			m.material = _plain(Color("0c0c0e"), 0.0, 0.45)
		"blade":
			return _crescent()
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


## Half a ring, sharp at the front. Lies flat, flies along -Z.
static func _crescent() -> Mesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 28
	for i in n:
		for q: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 0), Vector2i(1, 1), Vector2i(0, 1)]:
			var u := float(i + q.x) / n
			var a := lerpf(-1.25, 1.25, u)
			var r := lerpf(1.62 + 0.5 * absf(u - 0.5), 2.2, q.y)
			st.set_uv(Vector2(u, q.y))
			st.add_vertex(Vector3(sin(a) * r, 0.0, 1.5 - cos(a) * r))
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://vfx/blade.gdshader")
	mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	st.set_material(mat)
	return st.commit()


func clear() -> void:
	shots.clear()
	zones.clear()
	for c in get_children():
		if c is SkyFinger or c is Drain or c is SunSpot:
			c.queue_free()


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
	if kind == "mortar":
		s.tint = Color.from_hsv(randf(), 0.82, 1.0)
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


func zone(kind: String, p: Vector3, radius: float, life: float, dps: float, slot: int, mine: bool, by := "") -> void:
	if zones.size() > MAX_ZONES:
		zones.pop_front()
	var z := Zone.new()
	z.kind = kind
	z.by = by
	z.pos = p
	z.radius = radius
	z.life = life
	z.dps = dps
	z.slot = slot
	z.mine = mine
	zones.append(z)


# --- From the other side --------------------------------------------------------------------------------------------------------

## `splash`: how far from where it lands it still hurts. For the heavy ones.
func foe_shot(kind: int, from: Vector3, dir: Vector3, speed: float, dmg: float, late: float, by := "", splash := 0.0) -> void:
	var s := Shot.new()
	s.by = by
	s.aoe = splash
	s.kind = "plasma" if kind == Horde.KIND_PLASMA else "bullet"
	s.vel = dir * speed
	s.pos = from + s.vel * clampf(late, 0.0, 0.12)
	s.dmg = dmg
	s.life = 2.2
	s.size = 0.25
	shots.append(s)


func foe_lob(kind: int, from: Vector3, to: Vector3, secs: float, dmg: float, radius: float, late: float, big := 1.0, by := "", look := "") -> void:
	var s := Shot.new()
	s.by = by
	s.kind = look if _batches.has(look) else {Horde.KIND_DYNAMITE: "dynamite", Horde.KIND_ROCK: "rock", Horde.KIND_ACID: "acid", Horde.KIND_ROCKET: "rocket"}.get(kind, "rock")
	if kind == Horde.KIND_BOULDER:
		big = 4.5
	var left := maxf(secs - late, 0.15)
	s.grav = 22.0
	s.pos = from
	s.to = to
	s.vel = (to - from) / left + Vector3.UP * 11.0 * left
	s.life = left + (0.55 if kind == Horde.KIND_DYNAMITE else 0.05)
	s.fuse = s.life
	s.dmg = dmg
	s.aoe = radius
	s.big = big
	s.roll = Vector3(randf_range(-1, 1), 0.2, randf_range(-1, 1)).normalized()
	shots.append(s)
	if kind in [Horde.KIND_DYNAMITE, Horde.KIND_ROCKET, Horde.KIND_BOULDER]:
		Game.vfx.warn(to, radius, s.life)
	elif kind == Horde.KIND_ACID:
		Game.vfx.warn(to, radius, s.life, Color(0.45, 1.0, 0.15))


## Once for the whole line of it, wherever the first of it comes down.
func _say_acid(at: Vector3) -> void:
	var now := Net.now()
	if now - _acid_t < 0.5 and at.distance_to(_acid_at) < 16.0:
		return
	_acid_t = now
	_acid_at = at
	Sfx.at("acid_line", at)


## A blast that hurts everybody. Each machine looks after its own cars; the host also after the enemies in it.
func foe_blast(p: Vector3, radius: float, dmg: float, kind: int, by := "") -> void:
	if kind == 0:
		Game.vfx.explosion(p, radius * 0.62, false)
		Game.vfx.blood(p, Vector3.UP * 7.0, 40, "slime")
		Game.vfx.chunks("meat", p, Vector3.UP * 7.0, 14)
		Game.arena.stain(p, radius * 0.9, Vector3.ZERO, "flesh")
		Sfx.at("bloater_burst", p)
	else:
		Game.vfx.explosion(p, radius)
	_hurt_cars(p, radius, dmg, "blast", by if by != "" else ("bloater" if kind == 0 else ""))
	if multiplayer.is_server():
		for f in Game.horde.near(p, radius):
			var to := f.centre() - p
			Game.horde._take(f, dmg * 1.6, Foe.BLAST, (to.normalized() + Vector3.UP * 0.5).normalized(), 16.0, -1)


func _hurt_cars(p: Vector3, radius: float, dmg: float, cause: String, by := "", element := Element.NONE) -> void:
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive:
			continue
		var gap := Horde.car_gap(c, p)
		if gap < radius:
			var k := 0.35 + 0.65 * (1.0 - gap / radius)
			var dir := (c.middle() - p).normalized()
			Game.cars.who = by
			Game.cars.hurt(c.slot, dmg * k, p, cause, (dir + Vector3.UP * 0.7).normalized() * (6.0 + dmg * 0.22) * k, element)


# --- Flying ---------------------------------------------------------------------------------------------------------------------------

func _physics_process(dt: float) -> void:
	if Game.arena == null or Game.arena.map == null or Engine.get_physics_frames() % 2 != 0:
		return
	dt *= 2.0
	_who.clear()
	_mids.clear()
	for c: Car in Game.cars.all.values():
		if c.alive:
			_who.append(c)
			_mids.append(c.middle())
	for i in range(shots.size() - 1, -1, -1):
		var s := shots[i]
		s.t += dt
		s.life -= dt
		if s.kind == "acid" and not s.told and s.life < ACID_SAYS:
			s.told = true
			_say_acid(s.to)
		if s.homing > 0.0:
			_steer(s, dt)
		var look: Flair = flair.get(s.kind)
		if look and look.tail > 0 and not s.stuck:
			s.path.append(s.pos)
			if s.path.size() > look.tail:
				s.path.remove_at(0)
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
		s.target = Game.horde.target_for(s.pos, 60.0, s.vel.normalized(), -0.8) if fmod(s.t, 0.2) < dt else null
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
	for i in _mids.size():
		if _mids[i].distance_squared_to(next) > 16.0:
			continue
		var c := _who[i]
		var q := Geometry3D.get_closest_point_to_segment(_mids[i], s.pos, next)
		if Horde.car_gap(c, q) < s.size:
			if c.mine:
				Game.cars.who = s.by
				Game.cars.hurt(c.slot, s.dmg, s.pos - s.vel.normalized() * 6.0, s.kind, s.vel.normalized() * 0.4, Element.ELECTRIC if s.kind == "plasma" else Element.NONE)
			Game.vfx.sparks(q, -s.vel.normalized(), 4, Color(0.75, 0.55, 1.0) if s.kind == "plasma" else Color(1.0, 0.62, 0.25))
			Sfx.at("bullet_impact_metal", q)
			return true
	var hit := _world(s.pos, next)
	if not hit.is_empty():
		if s.aoe > 0.0:
			_splash(s, hit["position"])
			return true
		Game.vfx.impact(hit["position"], hit["normal"])
		Sfx.at("bullet_impact_dirt", hit["position"], -6.0)
		return true
	s.pos = next
	return false


## Where a heavy bolt lands the ground goes up with it.
func _splash(s: Shot, p: Vector3) -> void:
	Game.vfx.shock(p, s.aoe, Color(0.62, 0.36, 1.0), 0.3)
	Game.vfx.sparks(p, Vector3.UP, 7, Color(0.75, 0.55, 1.0))
	Game.vfx.dust(p, Vector3.UP * 2.5, 0.9, 0.5, 0.5)
	Sfx.at("bullet_impact_dirt", p, -2.0)
	for c in _who:
		if not c.mine or not c.alive:
			continue
		var gap := Horde.car_gap(c, p)
		if gap < s.aoe:
			Game.cars.who = s.by
			Game.cars.hurt(c.slot, s.dmg * (1.0 - 0.6 * gap / s.aoe), p, s.kind, (c.middle() - p).normalized() * 1.5 + Vector3.UP, Element.ELECTRIC if s.kind == "plasma" else Element.NONE)


func _burst(s: Shot) -> void:
	if TENANTS.has(s.kind):
		var bits: String = TENANTS[s.kind][0]
		Game.vfx.explosion(s.pos, s.aoe * 0.7, false, true)
		Game.vfx.chunks(bits, s.pos, Vector3.UP * 6.0, 12)
		if s.kind in ["armchair", "mattress"]:
			Game.vfx.dust(s.pos + Vector3.UP, Vector3.UP * 3.0, 3.4, 0.7, 1.2)
		elif s.kind == "television":
			Game.vfx.sparks(s.pos, Vector3.UP, 14)
		Sfx.at("slam_impact", s.pos, -5.0, 1.1)
		Sfx.at(TENANTS[s.kind][1], s.pos, 3.0, randf_range(0.7, 0.85))
		_hurt_cars(s.pos, s.aoe, s.dmg, "rock", s.by)
		return
	match s.kind:
		"rock":
			if s.big > 1.0:
				Game.vfx.explosion(s.pos, s.aoe * 0.8, false, true)
				Sfx.at("slam_impact", s.pos, -4.0)
			else:
				Game.vfx.impact(s.pos, Vector3.UP)
			Game.vfx.chunks("rock", s.pos, Vector3.UP * (2.0 + s.big), 3 + int(s.big))
			_hurt_cars(s.pos, s.aoe, s.dmg, "rock", s.by)
		"acid":
			Game.vfx.blood(s.pos, Vector3.UP * 5.0, 14, "slime")
			Sfx.at("gib_splat", s.pos)
			_hurt_cars(s.pos, s.aoe, s.dmg, "acid", s.by, Element.ACID)
			zone("acid", s.pos, s.aoe, 5.0, s.dmg * 0.5, -1, true, s.by)
		_:
			foe_blast(s.pos, s.aoe, s.dmg, 1, s.by)


func _my_step(s: Shot, next: Vector3, dt: float) -> bool:
	if s.kind == "blade":
		# Comes down to knee height and stays there, whatever the ground does.
		var low := Game.ground(next) + 0.9
		next.y = maxf(low, move_toward(next.y, low, 30.0 * dt))
	var dir := s.vel.normalized()
	var step := s.pos.distance_to(next)
	# Enemies in the way
	if s.mine and s.kind != "plug":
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
			var dead := Arsenal.strike(s.slot, f, s.dmg, s.flags, dir, s.knock)
			if s.kind == "blade":
				Game.vfx.blood(p, dir * 6.0 + Vector3.UP * 2.0, 8, f.def.stuff)
				Sfx.at("gib_splat", p, -6.0)
				continue
			if s.kind == "wasp":
				if dead and s.mk >= 5:
					# It stings once. Otherwise a crowd would turn into wasps.
					launch("wasp", p + Vector3.UP * 0.5, Vector3(randfn(0.0, 1.0), 1.2, randfn(0.0, 1.0)).normalized() * s.vel.length(), s.slot, true, s.gun, s.mk, s.dmg,
						{"homing": 9.0, "life": 4.0, "size": 0.5, "child": 0})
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
				s.trail = 0.024
				Game.vfx.smoke(s.pos - dir * 0.9, 0.6, 0.5, Color(0.5, 0.48, 0.46), dir * 3.0)
				Game.vfx.sparks(s.pos - dir * 0.7, -dir * 1.5, 1, Color(1.0, 0.55, 0.15))
			"mortar":
				s.trail = 0.016
				Game.vfx.sparks(s.pos, -dir * 0.3, 1, s.tint)
				Game.vfx.ember(s.pos, s.tint, Vector3.ZERO)
			"saw":
				s.trail = 0.03
				if s.pos.y - Game.ground(s.pos) < 0.9:
					Game.vfx.sparks(s.pos - Vector3.UP * 0.2, -dir + Vector3.UP, 2)
			"glob":
				s.trail = 0.035
				Game.vfx.goo(s.pos, s.vel * 0.25)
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
				Game.vfx.star(s.pos, s.tint, s.aoe)
			if s.mine:
				if on:
					Arsenal.strike(s.slot, on, s.dmg, s.flags | Foe.BLAST, s.vel.normalized() + Vector3.UP * 0.3, s.knock * 1.4)
				blast(s.pos, s.aoe, s.dmg * 0.85, s.knock, s.slot, s.flags, on)
			for i in s.child:
				# These are for the people around. Whoever had the big one lets them pass.
				var a := TAU * i / s.child + randf()
				var small := launch(s.kind, s.pos + n * 0.4, Vector3(cos(a), 1.1, sin(a)) * 8.0 + n * 3.0, s.slot, s.mine, g, 1, s.dmg * 0.35, {"aoe": s.aoe * 0.55, "grav": 22.0, "life": 0.7, "knock": s.knock * 0.4})
				if on:
					small.done[on.id] = true
		"glob":
			Sfx.at("gib_splat", s.pos, -6.0)
			Game.vfx.blood(s.pos, n * 5.0, 12, "glue")
			zone("glue", s.pos, s.aoe, 4.5, s.dmg * 0.4, s.slot, s.mine)
			if on and s.mine:
				Arsenal.strike(s.slot, on, s.dmg, s.flags | Foe.STUCK, s.vel.normalized(), 0.0)
		"saw", "nail", "blade":
			Game.vfx.sparks(s.pos, n, 6)
		"plug":
			var c := Game.cars.get_car(s.slot)
			if c:
				Drain.open(Vector3(s.pos.x, Game.ground(s.pos), s.pos.z), s.aoe, s.dmg, c, s.mk >= 5)
		"rock":
			Game.vfx.impact(s.pos, n)
			Game.vfx.chunks("rock", s.pos, n * 2.5, 2)
			Sfx.at("block_hit", s.pos, -6.0)
			if s.mine:
				if on:
					Arsenal.strike(s.slot, on, s.dmg, s.flags, s.vel.normalized(), s.knock)
				blast(s.pos, s.aoe, s.dmg * 0.5, s.knock, s.slot, s.flags, on)
		"dynamite":
			Game.vfx.explosion(s.pos, s.aoe * 0.85)
			if s.mine:
				blast(s.pos, s.aoe, s.dmg, s.knock, s.slot, s.flags)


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
				"live":
					# Forks run over the ground from one spot to the next.
					z.puff = 0.07
					var b := randf() * TAU
					var q := z.pos + Vector3(cos(b), 0.0, sin(b)) * z.radius * randf_range(0.5, 1.0)
					q.y = maxf(Game.ground(q), z.pos.y - 0.6) + 0.12
					Game.vfx.beam(p, q, 0.12, Color(0.45, 0.8, 1.0), 0.10, 0.8)
					Game.vfx.sparks(p, Vector3.UP, 1, Color(0.7, 0.9, 1.0))
				"molten":
					z.puff = 0.05
					Game.vfx.ember(p, Color(1.0, 0.6, 0.2))
				"acid":
					z.puff = 0.06
					Game.vfx.smoke(p, 0.7, 0.28, Color(0.25, 0.5, 0.08), Vector3.UP * 0.5)
				"glue":
					z.puff = 0.2
					Game.vfx.blood(p, Vector3.UP, 1, "glue")
		z.tick -= dt
		if z.tick > 0.0:
			continue
		z.tick = 0.25
		if z.slot < 0:
			for c: Car in Game.cars.all.values():
				if c.mine and c.alive and Horde.car_gap(c, z.pos) < z.radius:
					Game.cars.who = z.by
					Game.cars.hurt(c.slot, z.dps * 0.25, z.pos, z.kind, Vector3.ZERO, GROUND[z.kind])
					# Fire burns. What eats at the tyres holds them, too.
					if z.kind == "acid" and c.build.fx("hazmat") <= 0.0:
						c.slowed = maxf(c.slowed, 0.5)
		elif z.mine:
			var fl := Foe.DOT | Element.hit(GROUND[z.kind])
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
		var look: Flair = flair.get(s.kind)
		var big := s.big
		if look:
			big *= look.big
			var c := look.col if s.kind != "mortar" else s.tint
			var back := s.vel.normalized() * (0.36 * big) if s.kind in MOTORS else Vector3.ZERO
			if look.tail > 0:
				Game.trails.path(s.path, p - back, look.wide * s.big, Color(c, 1.0 if look.goo else 0.0))
			if look.dot > 0.0:
				Game.trails.dot(p - back, look.dot * s.big * randf_range(0.88, 1.12), c)
			if s.kind == "plasma":
				# A lightning bolt that is going somewhere: forks play round it and earth themselves in the air.
				if randf() < dt * 45.0:
					var side := Vector3(randfn(0.0, 0.5), randfn(0.0, 0.5), randfn(0.0, 0.5))
					Game.vfx.beam(p, p - s.vel.normalized() * randf_range(0.6, 1.8) + side, 0.10, Color(0.8, 0.65, 1.0), 0.07, 0.8)
				continue
			if s.kind == "bullet":
				continue
		var b: Batch = _batches.get(s.kind, _batches["nail"])
		if b.n >= CAP:
			continue
		s.spin += dt * (38.0 if s.kind == "saw" else 9.0)
		var basis_ := Basis.IDENTITY
		if s.kind == "saw":
			basis_ = Basis(Vector3.UP, s.spin)
		elif s.kind == "plug":
			basis_ = Basis(s.roll, sin(s.spin * 0.5) * 0.7)
		elif TENANTS.has(s.kind):
			basis_ = Basis(s.roll, s.spin * 0.45)
		elif s.kind in ["dynamite", "rock", "coffin", "papers", "glob", "acid"] and not s.stuck:
			basis_ = Basis(s.roll, s.spin)
		elif s.vel.length_squared() > 0.01:
			var d := s.vel.normalized()
			basis_ = Basis.looking_at(d, Vector3.UP if absf(d.y) < 0.98 else Vector3.RIGHT)
		b.mm.set_instance_transform(b.n, Transform3D(basis_.scaled(Vector3.ONE * big) if big != 1.0 else basis_, p))
		b.n += 1
	for k: String in _batches:
		var b := _batches[k]
		b.mm.visible_instance_count = b.n
		b.node.visible = b.n > 0
