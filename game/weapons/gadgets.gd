class_name Gadgets
extends Node3D
## Items that do something by themselves: the gnome on the roof, mousetraps, missiles on a timer, knives going round.
## Every machine runs them for every car, so everybody sees them; only the car's own machine decides what they hit.

const TRAP_EVERY := 0.42
const TRAP_LIFE := 16.0
const TRAPS_MAX := 14
const GNOME_EVERY := 2.2
const MISSILES_EVERY := 7.0
const KNIFE_AT := 3.3

class Trap:
	var node: MeshInstance3D
	var pos := Vector3.ZERO
	var t := 0.0
	var gone := -1.0                   ## Seconds since it went off.
	var axis := Vector3.RIGHT

var car: Car
var vis: CarVisual
var boom_at := 0.0                     ## Earl's boot needs a moment between kicks.

var _traps: Array[Trap] = []
var _trap_t := 0.0
var _trail_t := 0.0
var _aura_t := 0.0
var _puff_t := 0.0
var _volley := 0
var _volley_t := 0.0
var _last_volley := -1
var _gnome: Node3D
var _gnome_yaw := 0.0
var _gnome_t := 1.0
var _gnome_throw := 0.0
var _gnome_n := 0
var _lean := Vector2.ZERO
var _knives: Array[MeshInstance3D] = []
var _turn := 0.0
var _cut: Dictionary[int, float] = {}


static func make(c: Car, v: CarVisual) -> Gadgets:
	var g := Gadgets.new()
	g.name = "Gadgets"
	g.car = c
	g.vis = v
	return g


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	car.flipped.connect(func(dir: Vector3) -> void:
		if car.mine and car.build.fx("blade_flip") > 0.0:
			Game.cars.tell_blade(car.slot, car.middle(), dir))
	refit()


func _exit_tree() -> void:
	for t in _traps:
		if is_instance_valid(t.node):
			t.node.queue_free()


## The build changed: put on what is new, take off what is gone.
func refit() -> void:
	var b := car.build
	if (b.fx("gnome") > 0.0) != (_gnome != null):
		if _gnome:
			_gnome.queue_free()
			_gnome = null
		else:
			_gnome = _prop("garden_gnome", 1.15)
			var at: Node3D = vis.mounts.get("mount_roof")
			if at:
				at.add_child(_gnome)
				_gnome.position = Vector3(0.0, -0.05, 0.92)
			else:
				vis.body.add_child(_gnome)
	var want := int(b.fx("orbit"))
	while _knives.size() > want:
		(_knives.pop_back() as MeshInstance3D).queue_free()
	while _knives.size() < want:
		var k := _prop("fish_knife", 2.5)
		k.top_level = true
		add_child(k)
		_knives.append(k)


## A scanned thing, so and so long, standing on its base.
static func _prop(id: String, long: float) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	m.mesh = Props.mesh(id)
	if m.mesh:
		var bb := m.mesh.get_aabb()
		m.scale = Vector3.ONE * (long / maxf(maxf(bb.size.x, bb.size.y), maxf(bb.size.z, 0.001)))
	return m


func _physics_process(dt: float) -> void:
	if car == null or Game.horde.data == null or (Engine.get_physics_frames() + car.slot) % 2 != 0:
		return
	dt *= 2.0
	var b := car.build
	if b == null:
		return
	if car.alive:
		if b.fx("trail") > 0.0:
			_burn_rubber(b, dt)
		if b.fx("traps") > 0.0:
			_lay_traps(b, dt)
		if b.fx("auto_missiles") > 0.0:
			_think_missiles(b, dt)
		if b.fx("aura_burn") > 0.0:
			_smoulder(b, dt)
		if _gnome:
			_gnome_thinks(b, dt)
		if not _knives.is_empty():
			_carve(b, dt)
	if not _traps.is_empty():
		_mind_traps(b, dt)


# --- Burnt Rubber ---------------------------------------------------------------------------------------------------------

func _burn_rubber(b: Build, dt: float) -> void:
	_trail_t -= dt
	if not car.sliding or not car.grounded or absf(car.sideways) < 4.0 or _trail_t > 0.0:
		return
	_trail_t = 0.10
	var p := car.global_position + car.global_basis.z * car.def.size.z * 0.34
	if absf(p.y - Game.ground(p)) > 2.5:
		return
	p.y = Game.ground(p)
	Game.shots.zone("fire", p, 1.6, 2.6, 17.0 * b.fx("trail") * b.dmg, car.slot, car.mine)


# --- Mousetraps ------------------------------------------------------------------------------------------------------------

func _lay_traps(_b: Build, dt: float) -> void:
	_trap_t -= dt
	if not car.boosting or not car.grounded or car.in_pipe or _trap_t > 0.0:
		return
	_trap_t = TRAP_EVERY
	var p := car.global_position + car.global_basis.z * (car.def.size.z * 0.5 + 0.9)
	p.y = Game.ground(p)
	var t := Trap.new()
	t.node = _prop("mousetrap", 2.3)
	t.node.top_level = true
	add_child(t.node)
	t.pos = p
	var n := Game.normal(p)
	var fwd := -car.global_basis.z
	var side := fwd.cross(n).normalized()
	if side.length() < 0.1:
		side = Vector3.RIGHT
	var s := t.node.scale.x
	t.node.global_transform = Transform3D(Basis(side, n, side.cross(n)).scaled(Vector3.ONE * s), p + n * 0.02)
	t.axis = side
	_traps.append(t)
	if _traps.size() > TRAPS_MAX:
		(_traps.pop_front() as Trap).node.queue_free()
	Sfx.at("switch_on", p, -10.0, 1.6)


func _mind_traps(b: Build, dt: float) -> void:
	for i in range(_traps.size() - 1, -1, -1):
		var t := _traps[i]
		t.t += dt
		if t.gone >= 0.0:
			t.gone += dt
			var h := 9.0 * t.gone - 16.0 * t.gone * t.gone
			t.node.global_position = t.pos + Vector3.UP * maxf(h, 0.05)
			t.node.rotate(t.axis, dt * 15.0 if h > 0.05 else 0.0)
			if t.gone > 0.9:
				t.node.queue_free()
				_traps.remove_at(i)
			continue
		if t.t > TRAP_LIFE:
			t.node.queue_free()
			_traps.remove_at(i)
			continue
		if t.t < 0.25:
			continue
		var near := Game.horde.near(t.pos + Vector3.UP * 0.4, 1.35)
		if near.is_empty() or near[0].def.flies:
			continue
		t.gone = 0.0
		Sfx.at("block_hit", t.pos, 2.0, 1.5)
		Sfx.at("bone_break", t.pos, -2.0)
		Game.vfx.sparks(t.pos + Vector3.UP * 0.5, Vector3.UP, 8)
		Game.vfx.dust(t.pos + Vector3.UP * 0.2, Vector3.UP * 2.0, 1.2, 0.5, 0.4)
		if car.mine:
			for f in near:
				Arsenal.strike(car.slot, f, 62.0 * b.fx("traps"), Foe.STUN | Foe.BLEED | Foe.PIERCE_SHIELD | Foe.BLAST, Vector3.UP, 7.0)


# --- Missile Brain ---------------------------------------------------------------------------------------------------------------

func _think_missiles(b: Build, dt: float) -> void:
	# Everybody's clock says the same, so everybody sees them leave together.
	var n := int((Net.now() + car.slot * 0.83) / MISSILES_EVERY)
	if n != _last_volley:
		if _last_volley >= 0 and Game.horde.nearest(car.global_position, 75.0) != null:
			_volley = int(b.fx("auto_missiles"))
			_volley_t = 0.0
		_last_volley = n
	if _volley <= 0:
		return
	_volley_t -= dt
	if _volley_t > 0.0:
		return
	_volley_t = 0.11
	_volley -= 1
	# Each one picks somebody else, as long as there is somebody else.
	var seen := {}
	var f: Foe = null
	for i in _volley + 1:
		var o := Game.horde.nearest(car.global_position, 75.0, seen)
		if o == null:
			break
		f = o
		seen[o.id] = true
	if f == null:
		return
	var from := car.global_position + car.global_basis.y * (car.def.size.y + 0.4)
	var dir := (car.global_basis * Vector3(randf_range(-0.5, 0.5), 1.0, randf_range(-0.3, 0.5))).normalized()
	Game.shots.launch("missile", from, dir * 38.0 + car.linear_velocity * 0.4, car.slot, car.mine, null, 1, 34.0, {"homing": 7.5, "life": 3.4, "aoe": 3.6 * b.aoe, "knock": 6.0, "target": f})
	Game.vfx.flash(from, dir, 0.5, Color(1.0, 0.7, 0.4))
	Sfx.at("shot_rocket", from, -4.0, 1.25)


# --- Earl's Last Smoke -----------------------------------------------------------------------------------------------------------------

func _smoulder(b: Build, dt: float) -> void:
	var r := 7.0 * sqrt(b.aoe)
	var p := car.global_position
	_puff_t -= dt
	if _puff_t <= 0.0:
		_puff_t = 0.05
		var a := randf() * TAU
		var q := p + Vector3(cos(a), 0.0, sin(a)) * r * sqrt(randf_range(0.25, 1.0))
		q.y = maxf(Game.ground(q), p.y - 2.0) + 0.2
		Game.vfx.smoke(q, randf_range(0.7, 1.4), 0.20, Color(0.55, 0.54, 0.52), Vector3.UP * 1.2 + car.linear_velocity * 0.2)
		if randf() < 0.6:
			Game.vfx.ember(q, Color(1.0, 0.42, 0.1), Vector3.UP * 1.5)
	_aura_t -= dt
	if _aura_t > 0.0 or not car.mine:
		return
	_aura_t = 0.5
	for f in Game.horde.near(p + Vector3.UP * 0.6, r):
		Arsenal.strike(car.slot, f, b.fx("aura_burn") * 0.5, Foe.IGNITE | Foe.DOT | Element.FIRE_HIT, Vector3.ZERO, 0.0)


# --- Garden Gnome ----------------------------------------------------------------------------------------------------------------------

func _gnome_thinks(b: Build, dt: float) -> void:
	_gnome_t -= dt
	if _gnome_t > 0.0:
		return
	var from := _gnome.global_position + Vector3.UP * 0.9
	var f := Game.horde.target_for(from, 38.0)
	if f == null:
		_gnome_t = 0.3
		return
	_gnome_t = GNOME_EVERY / maxf(b.fx("gnome"), 1.0) / minf(b.rate, 2.0)
	_gnome_n += 1
	var at := f.centre()
	var secs := clampf(from.distance_to(at) / 30.0, 0.3, 1.3)
	at += f.vel * secs * 0.9
	_gnome_yaw = atan2(-(at.x - from.x), -(at.z - from.z))
	_gnome_throw = 1.0
	# Every fourth is not a rock.
	var bang := _gnome_n % 4 == 0
	Game.shots.launch("dynamite" if bang else "rock", from, (at - from) / secs + Vector3.UP * 11.0 * secs, car.slot, car.mine, null, 1, 60.0 if bang else 30.0,
		{"grav": 22.0, "life": secs + 0.4, "aoe": (4.5 if bang else 1.9) * b.aoe, "knock": 11.0 if bang else 7.0, "flags": 0 if bang else Foe.STUN, "big": 1.7 if bang else 2.0, "size": 0.35})
	Sfx.at("whoosh_light", from, -6.0, 1.3)


# --- The Good Knives -----------------------------------------------------------------------------------------------------------------------

func _carve(b: Build, dt: float) -> void:
	if not car.mine:
		return
	var now := Net.now()
	for i in _knives.size():
		var p := _knife_at(i)
		for f in Game.horde.near(p, 1.0):
			if _cut.get(f.id, 0.0) > now:
				continue
			_cut[f.id] = now + 0.4
			var out := (p - car.global_position).normalized()
			Arsenal.strike(car.slot, f, 26.0, Foe.BLEED | Foe.PIERCE_SHIELD, (out + Vector3.UP * 0.2).normalized(), 5.0)
			Sfx.at("knife_scrape", p, -4.0)
	if _cut.size() > 200:
		_cut.clear()


func _knife_at(i: int) -> Vector3:
	var a := _turn + TAU * i / _knives.size()
	return car.global_position + Vector3(cos(a), 0.0, sin(a)) * KNIFE_AT + Vector3.UP * 0.75


# --- Showing it ------------------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	_turn = fmod(_turn + dt * 5.4, TAU)
	for i in _knives.size():
		var k := _knives[i]
		k.visible = car.alive
		var p := _knife_at(i)
		var a := _turn + TAU * i / _knives.size()
		var along := Vector3(-sin(a), 0.0, cos(a))
		var out := Vector3(cos(a), 0.0, sin(a))
		var s := k.scale.x
		k.global_transform = Transform3D(Basis(out, along, out.cross(along)).scaled_local(Vector3.ONE * s), p)
	if _gnome and _gnome.is_inside_tree():
		_gnome_throw = maxf(0.0, _gnome_throw - dt * 3.2)
		# He leans against the way the car goes, the way anybody would.
		var v := car.global_basis.inverse() * car.linear_velocity
		_lean = _lean.lerp(Vector2(clampf(v.x * 0.035, -0.4, 0.4), clampf(-v.z * 0.006, -0.3, 0.3)), 1.0 - exp(-6.0 * dt))
		var up := (_gnome.get_parent() as Node3D).global_basis.orthonormalized().inverse()
		var face := (up * Vector3(-sin(_gnome_yaw), 0.0, -cos(_gnome_yaw)))
		var yaw := atan2(face.x, face.z)
		var s := _gnome.scale.x
		var swing := sin(_gnome_throw * PI) * 0.55
		_gnome.basis = (Basis.from_euler(Vector3(_lean.y, 0.0, -_lean.x)) * Basis(Vector3.UP, lerp_angle(_gnome.rotation.y, yaw, 1.0 - exp(-12.0 * dt))) * Basis(Vector3.RIGHT, swing)).scaled(Vector3.ONE * s)
