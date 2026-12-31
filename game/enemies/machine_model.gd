class_name MachineModel
extends Node3D
## Enemies that are one model each: buggies, drones, saucers. Parts named rotor*, wheel*, turret and muzzle move.

const DIRS: Array[String] = ["res://assets/vehicles/%s.glb", "res://assets/characters/machines/%s.glb"]

var id := ""
var body: Node3D
var rotors: Array[Node3D] = []
var wheels: Array[Node3D] = []
var turret: Node3D
var tip: Node3D
var car: CarVisual
var beam: BeamCone                     ## Saucers have a light that lifts.
var loop: AudioStreamPlayer3D
var hums := ""                       ## What that is, for those who neither drive nor fly.
var over := false                      ## Shot down. It only falls now.
var _spin := 0.0
var _lean := Vector3.ZERO
var _v := Vector3.ZERO
var _smoke := 0.0
var _up := Vector3.UP
var _hold: AudioStreamPlayer3D


static func path(id_: String) -> String:
	for d in DIRS:
		if ResourceLoader.exists(d % id_):
			return d % id_
	return DIRS[1] % id_ if PartPack.exists(DIRS[1] % id_) else ""        # The finished game only has the joined one.


static func exists(id_: String) -> bool:
	return path(id_) != ""


static func make(id_: String) -> MachineModel:
	var p := path(id_)
	if p == "":
		return null
	var m: MachineModel = StriderModel.new() if id_ == "strider" else (BaitModel.new() if id_ == "bait" else (TeethModel.new() if id_ == "teeth" else MachineModel.new()))
	m.id = id_
	if id_ == "bait":
		m.body = BodyModel.make("res://assets/characters/machines/", id_)
	elif CarVisual.FACTORY.has(id_):
		m.car = CarVisual.make(id_)
		m.body = m.car
	else:
		m.body = PartPack.open(p)
		for mi in PartPack.pieces(m.body):
			for i in mi.mesh.get_surface_count():
				var k := PartPack.stuff(mi.mesh, i)
				if k == "parts":
					mi.set_surface_override_material(i, PartPack.material())
				elif CarVisual.PARTS.has(k):
					mi.set_surface_override_material(i, CarVisual.part_material(k))
	m.add_child(m.body)
	Outline.around(m.body, Outline.foe())
	Vfx.keep_marks_off(m.body)
	for n in m.body.find_children("*", "Node3D", true, false):
		var s := str(n.name).to_lower()
		if s.begins_with("rotor"):
			m.rotors.append(n)
		elif s.begins_with("wheel_") and m.car == null:
			m.wheels.append(n)
		elif s == "turret":
			m.turret = n
		elif s == "muzzle":
			m.tip = n
		elif s == "beam":
			m.beam = BeamCone.make(Color(0.32, 1.0, 0.24), 0.55, Horde.BEAM_WIDE, 46.0)
			m.beam.position = n.position
			m.add_child(m.beam)
	m.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	m.fit()
	return m


## For those with more moving parts than most.
func fit() -> void:
	pass


func _ready() -> void:
	loop = Sfx.loop3d(hums if hums != "" else ("enemy_car_loop" if car else ("saucer_loop" if beam else "drone_loop")), self)
	if beam:
		_hold = Sfx.loop3d("tractor_beam_loop", self)


## Out of order: no sound, no light, and no line round it any more.
func dead() -> void:
	over = true
	for l: AudioStreamPlayer3D in [loop, _hold]:
		if l:
			Sfx.level(l, 0.0)
	if beam:
		beam.reach(1.0, 0.0)
	Outline.around(body, null)


func muzzle(fallback: Vector3) -> Vector3:
	return tip.global_position if tip else fallback


func pose(f: Foe, data: MapData, dt: float) -> void:
	var fwd := Vector3(-sin(f.show_yaw), 0, -cos(f.show_yaw))
	_v = _v.lerp(f.vel, 1.0 - exp(-10.0 * dt))
	if f.def.flies:
		var l := Basis(Vector3.UP, f.show_yaw).inverse() * _v
		_lean = _lean.lerp(Vector3(clampf(l.z * 0.035, -0.5, 0.5), 0, clampf(-l.x * 0.035, -0.5, 0.5)), 1.0 - exp(-6.0 * dt))
		basis = Basis(Vector3.UP, f.show_yaw) * Basis.from_euler(_lean)
		position = f.show
		for r in rotors:
			r.rotate_y((3.6 if beam else 48.0) * dt)
	else:
		var g := data.height(f.show.x, f.show.z)
		var want := data.normal(f.show.x, f.show.z) if f.show.y < g + 0.4 else Vector3.UP
		_up = _up.lerp(want, 1.0 - exp(-9.0 * dt)).normalized()
		var r := fwd.cross(_up).normalized()
		basis = Basis(r, _up, _up.cross(-r).normalized() * -1.0)
		basis = Basis(r, _up, r.cross(_up))
		position = f.show
		_spin += _v.dot(fwd) / 0.45 * dt
		if car:
			for w in car.wheel_nodes:
				w.get_child(0).rotation.x = -_spin
			car._hurt = f.flash
			car._shade(&"hurt", f.flash)
			car._shade(&"damage", clampf(1.0 - f.hp / f.max_hp, 0.0, 1.0))
			car._shade(&"dirt", 0.7)
	scale = Vector3.ONE * f.size
	if beam:
		var on := f.state == Foe.S.WINDUP or f.state == Foe.S.STRIKE
		var want := (0.5 + 0.5 * clampf(f.t / f.def.windup, 0.0, 1.0) if f.state == Foe.S.WINDUP else (1.35 if f.grip >= 0 else 1.0)) if on else 0.0
		var k := move_toward(beam.power, want, dt * (2.4 if on else 5.0))
		beam.global_basis = Basis.IDENTITY
		beam.reach(maxf(beam.global_position.y - data.height(f.show.x, f.show.z) + 0.6, 1.5), k)
		Sfx.level(_hold, k * 0.8, 0.9 + (0.25 if f.grip >= 0 else 0.0))
	if loop:
		Sfx.level(loop, 0.9, 0.75 + _v.length() * 0.025)
	_smoke -= dt
	if f.hp < f.max_hp * 0.45 and _smoke < 0.0:
		_smoke = 0.09
		Game.vfx.smoke(f.centre(), 0.5, 0.25)
