class_name LandlordBody
extends Node3D
## What there is to see and to hear of the Landlord. Where he is and what he does with all of it is decided in landlord.gd.

const MODEL := "res://assets/characters/machines/landlord.glb"
const SOLIDS := "res://assets/characters/machines/landlord_col.glb"
const STAMP := "res://assets/characters/machines/landlord_stamp.glb"
const REEL := "res://assets/characters/machines/wire_reel.glb"
const RAMPS := "res://assets/characters/machines/landlord_ramps.glb"
const GREEN := Color("7dff3a")
const WARM := Color("ffd194")
const EYE_LIGHT := Color(1.0, 0.66, 0.26)
const EYE_LOW := Vector3(0.0, -10.2, 0.0)
## Where the reels are screwed onto his roofs, and the lines start.
const WIRES: Array[Vector3] = [Vector3(5.13, 6.87, -14.10), Vector3(-14.10, 6.13, -5.13), Vector3(-5.13, 7.00, 14.10), Vector3(14.10, 5.98, 5.13)]
const LIDS_OPEN := 1.75

class Gun:
	var turret: Node3D
	var barrel: Node3D
	var at := Vector3.ZERO             ## In the model, like everything here.
	var hinge := Vector3.ZERO
	var tip := Vector3.ZERO
	var out := 0.0                     ## Which way it looks when it looks outwards.
	var yaw := 0.0
	var pitch := -0.3
	var gone := false

var model: Node3D
var ring: Node3D
var eye: Node3D
var engines: Array[Node3D] = []
var guns: Array[Gun] = []
var lids: Array[Node3D] = []
var doors: Array[Node3D] = []
var beam: BeamCone                     ## The light that comes out of his eye...
var lift: BeamCone                     ## ...and the one the lodgers come down in.
var gape := 0.0                        ## How far the eye is open.
var lamps := 1.0                       ## How bright the windows are.
var burning := 1.0                     ## How well the boilers burn: all of them together.
var _mat: ShaderMaterial
var _cores: Array[OmniLight3D] = []
var _belly := OmniLight3D.new()
var _look := Vector2.ZERO
var _head: Node3D
var _rod: Node3D
var _tube: Node3D
var _gland: Node3D
var _wires: Array[MeshInstance3D] = []
var _snapped: Array[float] = []        ## When each of the wires went. INF: it holds.
var _hum: AudioStreamPlayer3D
var _hold: AudioStreamPlayer3D
var _shine := 0.0
var _marked := false
var _flash: Dictionary[Node3D, Array] = {}


static func exists() -> bool:
	return PartPack.exists(MODEL) and ResourceLoader.exists(SOLIDS)


func _init() -> void:
	name = "LandlordBody"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


func _ready() -> void:
	model = PartPack.open(MODEL)
	add_child(model)
	_mat = PartPack.material().duplicate() as ShaderMaterial
	_mat.set_shader_parameter("detail", 0.18)
	_mat.set_shader_parameter("grime_amount", 0.8)
	_make_reels()
	if PartPack.exists(RAMPS):
		model.add_child(PartPack.open(RAMPS))   # Boards from roof to roof, only to look at: the solid shape is there already.
	_paint(model)
	ring = model.find_child("ring", true, false)
	eye = model.find_child("eye", true, false)
	for i in range(1, 5):
		var e := model.find_child("engine_%d" % i, true, false) as Node3D
		engines.append(e)
		_flash[e] = _meshes(e)
		var l := OmniLight3D.new()
		l.light_color = GREEN
		l.omni_range = 19.0
		l.light_volumetric_fog_energy = 0.6
		l.position = e.position + Vector3(0.0, -3.4, 0.0)
		add_child(l)
		_cores.append(l)
	for i in range(1, 7):
		var g := Gun.new()
		g.turret = model.find_child("turret_%d" % i, true, false)
		g.barrel = g.turret.find_child("barrel_%d" % i, true, false)
		g.at = g.turret.position
		g.hinge = g.barrel.position
		g.tip = (g.barrel.find_child("muzzle_%d" % i, true, false) as Node3D).position
		g.out = atan2(-g.at.x, -g.at.z)
		g.yaw = g.out
		guns.append(g)
		_flash[g.turret] = _meshes(g.turret)
	for i in range(1, 7):
		lids.append(model.find_child("eye_lid_%d" % i, true, false))
	for i in range(1, 3):
		doors.append(model.find_child("hangar_door_%d" % i, true, false))
	_flash[eye] = _meshes(eye)
	_belly.light_color = WARM
	_belly.omni_range = 34.0
	_belly.position = Vector3(0.0, -14.0, 0.0)
	add_child(_belly)
	beam = BeamCone.make(EYE_LIGHT, 3.0, Landlord.BEAM_WIDE, 70.0)
	lift = BeamCone.make(GREEN, 2.2, 4.5, 40.0)
	for b: BeamCone in [beam, lift]:
		b.top_level = true
		add_child(b)
	_make_stamp()
	_make_wires()
	Vfx.keep_marks_off(self)
	_hum = Sfx.loop3d("boiler_hum_loop", self, 0.0)
	_hold = Sfx.loop3d("tractor_beam_loop", self, 6.0)
	glow(0.0)


func _paint(n: Node3D) -> void:
	for mi: MeshInstance3D in _meshes(n):
		for i in mi.mesh.get_surface_count():
			var k := PartPack.stuff(mi.mesh, i)
			if k == "parts":
				mi.set_surface_override_material(i, _mat)
			elif CarVisual.PARTS.has(k):
				mi.set_surface_override_material(i, CarVisual.part_material(k))
		mi.set_instance_shader_parameter(&"dirt", 0.0)


static func _meshes(n: Node3D) -> Array:
	var out: Array = PartPack.pieces(n)
	if n is MeshInstance3D and n not in out:
		out.append(n)
	return out


## The thin red line round what is worth shooting at.
func _line(n: Node3D, yes: bool) -> void:
	for mi: MeshInstance3D in _flash.get(n, []):
		mi.material_overlay = Outline.foe() if yes else null


func mark(yes: bool) -> void:
	_marked = yes
	for e in engines:
		_line(e, yes)
	for g in guns:
		_line(g.turret, yes)
	_line(eye, yes and gape > 0.4)


## The shapes one can drive on: [the house, the ring round it].
static func decks() -> Array[Deck]:
	var out: Array[Deck] = []
	var root := (load(SOLIDS) as PackedScene).instantiate()
	for n: String in ["hull_col", "ring_col"]:
		out.append(Deck.of((root.find_child(n, true, false) as MeshInstance3D).mesh))
	root.free()
	return out


# --- Parts that move ----------------------------------------------------------------------------------------------------------

func place(xf: Transform3D, turned: float) -> void:
	global_transform = xf
	ring.rotation.y = turned


## 0: shut. 1: wide open, and everything in there can be seen.
func open_eye(k: float) -> void:
	var was := gape
	gape = k
	for l in lids:
		l.rotation.x = LIDS_OPEN * smoothstep(0.0, 1.0, k)
	if (was > 0.4) != (k > 0.4):
		_line(eye, _marked and k > 0.4)


func look_at_place(p: Vector3, dt: float) -> void:
	var d := (global_transform.affine_inverse() * p - eye.position).normalized() if p != Vector3.INF else Vector3.DOWN
	var want := Vector2(clampf(d.z, -0.35, 0.35), clampf(-d.x, -0.35, 0.35))
	_look = _look.lerp(want, 1.0 - exp(-5.0 * dt))
	eye.rotation = Vector3(-_look.x, 0.0, -_look.y)


func open_door(i: int, k: float) -> void:
	doors[i].rotation.x = maxf(1.6 * smoothstep(0.0, 1.0, k), _shoved if i == 0 else 0.0)


## Turns a gun towards a place, as quickly as it can.
func aim(i: int, p: Vector3, dt: float, quick := 3.4) -> void:
	var g := guns[i]
	if g.gone:
		return
	var d := global_basis.inverse() * (p - global_transform * (g.at + g.hinge))
	g.yaw = rotate_toward(g.yaw, atan2(-d.x, -d.z), quick * dt)
	g.pitch = move_toward(g.pitch, clampf(atan2(d.y, Vector2(d.x, d.z).length()), -1.35, 0.35), quick * 0.7 * dt)
	g.turret.rotation.y = g.yaw
	g.barrel.rotation.x = g.pitch


func muzzle(i: int) -> Vector3:
	var g := guns[i]
	return global_transform * (g.at + Basis(Vector3.UP, g.yaw) * (g.hinge + Basis(Vector3.RIGHT, g.pitch) * g.tip))


## What is hit lights up. `what`: an engine, a turret or the eye.
func flash(what: Node3D, k: float) -> void:
	for mi: MeshInstance3D in _flash.get(what, []):
		mi.set_instance_shader_parameter(&"hurt", k)


# --- Light --------------------------------------------------------------------------------------------------------------------

func glow(dt: float) -> void:
	_shine = move_toward(_shine, lamps, dt * 3.0) if dt > 0.0 else lamps
	_mat.set_shader_parameter("lamps", _shine)
	var t := Time.get_ticks_msec() * 0.001
	for i in 4:
		var on := engines[i].visible and burning > 0.0
		_cores[i].visible = on
		if on:
			_cores[i].light_energy = 5.0 * burning * (0.86 + 0.14 * sin(t * (23.0 + i * 3.1) + i))
	_belly.visible = _shine > 0.05
	_belly.light_energy = 5.0 * _shine
	Sfx.level(_hum, burning * 0.9, 0.7 + 0.25 * burning)


## Lying there, he looks at people with the light on. `at`: in the air in front of his eye.
func stare(at: Vector3) -> void:
	_belly.position = global_transform.affine_inverse() * at
	_belly.light_color = EYE_LIGHT
	_belly.omni_range = 26.0
	_belly.light_energy = 9.0 * _shine * gape


## The light out of his eye, straight down whichever way he leans.
func shine(k: float, down_to: float) -> void:
	beam.global_transform = Transform3D(Basis.IDENTITY, global_transform * EYE_LOW)
	beam.reach(maxf(beam.global_position.y - down_to + 0.5, 1.5), k)
	Sfx.level(_hold, k, 0.72)


func shine_lift(k: float, from: Vector3, down_to: float) -> void:
	lift.global_transform = Transform3D(Basis.IDENTITY, from)
	lift.reach(maxf(from.y - down_to + 0.5, 1.5), k)


# --- The stamp ----------------------------------------------------------------------------------------------------------------

func _make_stamp() -> void:
	if not ResourceLoader.exists(STAMP):
		return
	var root := PartPack.open(STAMP)
	_head = root.find_child("head", true, false)
	_rod = root.find_child("rod", true, false)
	_tube = root.find_child("rod_outer", true, false)
	_gland = root.find_child("gland", true, false)
	for n: Node3D in [_head, _rod, _tube, _gland]:
		if n:
			n.get_parent().remove_child(n)
			n.owner = null
			n.top_level = true
			add_child(n)
			_paint(n)
			n.visible = false
	root.free()
	for mi: MeshInstance3D in _meshes(_head):
		mi.material_overlay = Outline.foe()


const NECK := 3.9                      ## Where the ball is that the rod turns in, over the sole.
const HOUSED := 4.5                    ## So much of the rod is still inside of him.
var _shoved := 0.0                     ## How far the rod pushes the front door open.

## Hangs out of the front door, its foot at `foot`. Up in the door it is not there at all.
func hang_stamp(door: Vector3, foot: Vector3, yaw: float, out: bool) -> void:
	if _head == null:
		return
	for n: Node3D in [_head, _rod, _tube, _gland]:
		if n:
			n.visible = out
	_shoved = 0.0
	if not out:
		return
	# The head hangs level from the ball in its collar, however far the rod leans: it has to land flat.
	var flat := Basis(Vector3.UP, yaw)
	var neck := foot + Vector3.UP * NECK
	var up := Vector3(door.x, maxf(door.y, neck.y + 2.0), door.z) - neck
	var far := up.length()
	up /= far
	far += HOUSED
	var side := (flat.x - up * up.dot(flat.x)).normalized()
	var b := Basis(side, up, side.cross(up))
	_head.global_transform = Transform3D(flat, foot)
	# The rod slides out of a tube that comes half of the way with it.
	var sleeve := far * 0.5
	if _rod:
		_rod.global_transform = Transform3D(b * Basis.from_scale(Vector3(1.0, far, 1.0)), neck)
	if _tube:
		_tube.global_transform = Transform3D(b * Basis.from_scale(Vector3(1.0, sleeve, 1.0)), neck + up * (far - sleeve))
	if _gland:
		_gland.global_transform = Transform3D(b, neck + up * (far - sleeve))
	# The door hangs from the outer edge of its opening, right in the way of a rod that leans outwards: it is pushed up.
	var d := global_basis.inverse() * up
	var lean := atan2(d.z, d.y)
	_shoved = minf(lean + acos(clampf((2.18 * cos(lean) - 0.49 * sin(lean) - 0.9) / 4.5, -1.0, 1.0)), 2.3)


# --- The wires he hangs from --------------------------------------------------------------------------------------------------

func _make_reels() -> void:
	if not PartPack.exists(REEL):
		return
	for i in WIRES.size():
		var r := PartPack.open(REEL)
		r.name = "reel_%d" % i
		r.transform = Transform3D(Basis(Vector3.UP, atan2(WIRES[i].x, WIRES[i].z)), WIRES[i])
		model.add_child(r)


func _make_wires() -> void:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = Color(0.62, 0.70, 0.80, 0.55)
	m.disable_fog = true
	var c := CylinderMesh.new()
	c.top_radius = 0.11
	c.bottom_radius = 0.11
	c.height = 1.0
	c.radial_segments = 5
	c.rings = 0
	c.cap_top = false
	c.cap_bottom = false
	c.material = m
	for i in WIRES.size():
		var w := MeshInstance3D.new()
		w.mesh = c
		w.top_level = true
		w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(w)
		_wires.append(w)
		_snapped.append(INF)


static func wire(w: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	var up := (b - a).normalized()
	var side := up.cross(Vector3.RIGHT).normalized()
	w.transform = Transform3D(Basis(side, up * a.distance_to(b), side.cross(up)), (a + b) * 0.5)


## `up`: the place they come from, high above. Whichever has snapped whips away.
func hang(up: Vector3, spread: float, now: float) -> void:
	for i in _wires.size():
		var w := _wires[i]
		var gone := now - _snapped[i]
		w.visible = gone < 0.5
		if not w.visible:
			continue
		var top := up + Vector3(WIRES[i].x, 0.0, WIRES[i].z).normalized() * spread
		var low := global_transform * WIRES[i]
		if gone > 0.0:
			low = low.lerp(top, minf(gone * 2.2, 0.98)) + Vector3(sin(gone * 60.0 + i), 0.0, cos(gone * 47.0)) * 3.0
		wire(w, low, top)


## Where the i-th line is tied to the roof.
func wire_at(i: int) -> Vector3:
	return global_transform * WIRES[i]


func snap(i: int, now: float) -> void:
	if _snapped[i] < INF:
		return
	_snapped[i] = now
	var at := global_transform * WIRES[i]
	Sfx.at("wire_snap", at, 8.0)
	Game.vfx.sparks(at, Vector3.UP, 10, Color(0.8, 0.9, 1.0))


func let_go() -> void:
	for i in _wires.size():
		_snapped[i] = -INF
		_wires[i].visible = false


# --- Coming apart -------------------------------------------------------------------------------------------------------------

func lose_engine(i: int) -> void:
	engines[i].visible = false
	_cores[i].visible = false


func lose_gun(i: int) -> void:
	guns[i].gone = true
	guns[i].turret.visible = false


## Nobody is home any more.
func dark() -> void:
	lamps = 0.0
	burning = 0.0
	Sfx.level(_hold, 0.0)
	mark(false)


## A copy without life, for the table in the room.
func still(xf: Transform3D, hanging: bool, up: float) -> Node3D:
	var out := Node3D.new()
	out.name = "Figure"
	var f := model.duplicate(0) as Node3D
	f.transform = xf
	for mi: MeshInstance3D in _meshes(f):
		mi.material_overlay = null
	out.add_child(f)
	if hanging:
		out.set_meta("hangs", true)
		for i in WIRES.size():
			var w := MeshInstance3D.new()
			w.mesh = _wires[i].mesh
			w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			wire(w, xf * WIRES[i], Vector3(xf.origin.x, up, xf.origin.z) + Vector3(WIRES[i].x, 0.0, WIRES[i].z).normalized() * 9.0)
			out.add_child(w)
	return out
