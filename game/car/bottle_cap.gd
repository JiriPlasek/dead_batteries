class_name BottleCap
extends Node3D
## What the best driver wears: a crown cork, upside down and bent, on a piece of coat hanger over the roof. There is only
## one of it, so it has to fly from one car to the next. It asks the board by itself who it belongs to: whoever joins
## later sees it in the right place.

const MODEL := "res://assets/pickups/bottle_cap.glb"
const WIDE := 1.22                     ## Across, as everybody else sees it...
const MINE := 0.74                     ## ...and as I see my own, which stands right under the crosshair.
const GAP := 0.14                      ## Between the highest thing on the roof and the cap.
const BACK := 0.16                     ## So far behind the gun, which has to see something, too.
const LEAN := 0.20                     ## It leans back a little. Whoever drives behind can read what it says.
const STIFF := 120.0
const DAMP := 5.5

var slot := -1                         ## Who has it.
var _cap: Node3D
var _wire: MeshInstance3D
var _gold: ShaderMaterial
var _car: Car                          ## The one that has been measured...
var _gun: GunModel                     ## ...with this on the roof...
var _size := 0.0                       ## ...when it was this big.
var _foot := Vector3.ZERO              ## Where the wire begins, seen from the body of the car, in metres of the table.
var _top := 1.0                        ## The highest thing above that.
var _wide := WIDE
var _fly := 1.0                        ## 0 has just left, 1 is there.
var _secs := 1.0
var _from := Vector3.ZERO
var _spin := Quaternion.IDENTITY
var _sway := Vector2.ZERO
var _sway_v := Vector2.ZERO
var _press := 0.0                      ## The wire gives when it lands on it.
var _press_v := 0.0
var _vel := Vector3.ZERO


func _init() -> void:
	name = "BottleCap"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	process_priority = 40                    # After the cars, before the camera.
	visible = false


func _ready() -> void:
	_gold = CarVisual.part_material("brass").duplicate()
	_gold.set_shader_parameter("tint", Color("dd9d26"))
	_gold.set_shader_parameter("rough", 0.19)
	_cap = (load(MODEL) as PackedScene).instantiate() as Node3D
	add_child(_cap)
	for mi: MeshInstance3D in _cap.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			var k := PartPack.stuff(mi.mesh, i)
			mi.set_surface_override_material(i, _gold if k == "brass" else CarVisual.part_material(k))
	_wire = MeshInstance3D.new()
	_wire.mesh = _coat_hanger()
	_wire.material_override = CarVisual.part_material("metal")
	add_child(_wire)
	Vfx.keep_marks_off(self)


func _process(dt: float) -> void:
	var want := Game.run.board.crown if Game.run and Game.run.board else -1
	var car: Car = Game.cars.all.get(want)
	var look: CarVisual = Game.cars.visuals.get(want)
	if want < 0 or car == null or look == null or not look.is_visible_in_tree():
		visible = false
		if want < 0:
			slot = -1
		_fly = 1.0
		return
	if want != slot:
		_leave(want, car)
	if car != _car or absf(look.scale.x - _size) > 0.002 or (look.guns[0] if not look.guns.is_empty() else null) != _gun:
		_measure(car, look)
	visible = true
	_gold.set_shader_parameter("glow", 0.7 if Game.arena.sky.night or car.in_pipe else 0.07)
	var mine := want == Net.my_slot and Game.cam.target == car and not Game.cam.locked and Game.cam.current
	_wide = lerpf(_wide, MINE if mine else WIDE, 1.0 - exp(-7.0 * dt))

	# It hangs on the body, which leans in the bends.
	var body := car.get_global_transform_interpolated() * look.transform * look.body.transform
	var b := body.basis.orthonormalized()
	_swing(car, b, dt)
	var high := _top + GAP
	var back := BACK
	if mine:
		# The crosshair looks past the car at the height the camera hangs at, over its middle. It ends well below that,
		# and not in front of it, where the line comes down when I look at the ground.
		back = maxf(BACK, 0.25 - _foot.z)
		var eye := ChaseCam.MIDDLE + ChaseCam.HEIGHT + (car.def.size.y - 1.25 * CarModels.SIZE) * 0.8
		high = minf(high, eye - _foot.y - 0.30 - _wide * 0.24)
	high *= 1.0 + _press
	var bent := b * Basis.from_euler(Vector3(_sway.y, 0.0, _sway.x))
	var foot := body.origin + b * _foot
	var at := foot + bent * Vector3(0.0, high, back)
	var turn := bent * Basis.from_euler(Vector3(LEAN + _sway.y * 1.3, 0.0, _sway.x * 1.3))
	if _fly < 1.0:
		_fly = minf(1.0, _fly + dt / _secs)
		if _fly >= 1.0:
			_land(at)
		else:
			var far := _from.distance_to(at)
			at = _from.lerp(at, _fly) + Vector3.UP * (4.0 * clampf(2.6 + far * 0.12, 0.0, 13.0) * _fly * (1.0 - _fly))
			# Head over heels, and the right way up again at the end.
			turn = Basis(Quaternion(_spin.get_axis(), (1.0 - _fly) * _spin.get_angle() * 3.0)) * turn
	_cap.global_transform = Transform3D(turn.scaled(Vector3.ONE * _wide), at)
	_wire.visible = _fly >= 1.0
	if _wire.visible:
		var way := at - foot
		var side := b.x.cross(way).normalized()
		_wire.global_transform = Transform3D(Basis(way.cross(side).normalized(), way, side), foot)


## Off to somebody else. If nobody had it, or not a car that is still there, it comes from above.
func _leave(to: int, car: Car) -> void:
	var here := car.global_position
	_from = _cap.global_position if visible and slot >= 0 else here + Vector3(0.0, 26.0, 0.0)
	var far := _from.distance_to(here)
	_secs = clampf(0.75 + far * 0.005, 0.85, 1.5)
	_fly = 0.0
	_spin = Quaternion(Vector3(randf_range(-1.0, 1.0), randf_range(-0.3, 0.3), randf_range(-1.0, 1.0)).normalized() if far > 0.1 else Vector3.RIGHT, TAU * 0.5)
	if visible and slot >= 0:
		Game.vfx.sparks(_from, Vector3.UP * 3.0, 8, Color(1.0, 0.78, 0.3))
	slot = to
	_sway = Vector2.ZERO
	_sway_v = Vector2.ZERO
	_vel = car.linear_velocity


func _land(at: Vector3) -> void:
	_press_v = -2.6
	_sway_v = Vector2(randf_range(-4.0, 4.0), randf_range(-3.0, 3.0))
	Game.vfx.sparks(at, Vector3.UP * 4.0, 14, Color(1.0, 0.78, 0.3))
	Game.vfx.star(at + Vector3.UP * 0.3, Color(1.0, 0.8, 0.35), 1.1)
	Sfx.at("board_cap_land", at)


## A cap on the end of a wire is never quite still.
func _swing(car: Car, b: Basis, dt: float) -> void:
	dt = minf(dt, 0.05)
	var v := car.linear_velocity
	var a := ((v - _vel) / maxf(dt, 0.001)).limit_length(60.0) * b
	_vel = v
	var pull := Vector2(a.x, -a.z) * 0.36
	if not car.alive:
		pull += Vector2(26.0, -18.0)                     # It has seen better days.
	# In two steps: it swings faster than some people's pictures change.
	for i in 2:
		_sway_v += (pull - _sway * STIFF - _sway_v * DAMP) * dt * 0.5
		_sway = (_sway + _sway_v * dt * 0.5).limit_length(0.55)
		_press_v += (-_press * 260.0 - _press_v * 9.0) * dt * 0.5
		_press = clampf(_press + _press_v * dt * 0.5, -0.45, 0.25)


## Where the wire goes in, and how high it has to be to clear the gun, the load on the roof and whatever is on the aerial.
func _measure(car: Car, look: CarVisual) -> void:
	_car = car
	_gun = look.guns[0] if not look.guns.is_empty() else null
	var inv := look.body.global_transform.affine_inverse()
	var k := look.scale.x
	_size = k
	var mount := look.mounts.get("mount_roof") as Node3D
	_foot = (inv * mount.global_position if mount else Vector3(0.0, look.meshes[0].get_aabb().end.y, 0.0)) * k
	_top = 0.0
	var all: Array[MeshInstance3D] = []
	all.append_array(look.meshes)
	if _gun:
		all.append_array(_gun.meshes)
	for mi in all:
		if not is_instance_valid(mi) or not mi.is_inside_tree():
			continue
		var box := (inv * mi.global_transform) * mi.get_aabb()
		# Only what is somewhere near the middle of the roof: an exhaust next to it does no harm.
		var mid := box.get_center() * k - _foot
		if absf(mid.x) < 0.5 and mid.z > -0.9 and mid.z < 1.1:
			_top = maxf(_top, box.end.y * k - _foot.y)


## For the rehearsal behind the loading screen: shows one, without anybody wearing it.
func show_at(at: Vector3) -> void:
	set_process(false)
	visible = true
	_cap.global_transform = Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * WIDE), at)
	_wire.global_position = at - Vector3.UP


## A coat hanger that somebody has straightened by hand and wound round the foot of the gun. One metre long.
static func _coat_hanger() -> ArrayMesh:
	var path := PackedVector3Array()
	for i in 19:
		var a := TAU * 2.4 * i / 18.0
		path.append(Vector3(sin(a) * 0.062, 0.02 + 0.09 * i / 18.0, cos(a) * 0.062))
	for p: Vector3 in [Vector3(0.050, 0.20, 0.010), Vector3(0.018, 0.34, -0.020), Vector3(-0.020, 0.50, -0.012), Vector3(-0.026, 0.66, 0.012), Vector3(0.004, 0.82, 0.016), Vector3(0.0, 0.93, 0.0), Vector3(0.0, 1.0, 0.0)]:
		path.append(p)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const SIDES := 6
	var last := path.size() - 1
	for i in path.size():
		var way := (path[mini(i + 1, last)] - path[maxi(i - 1, 0)]).normalized()
		var x := way.cross(Vector3.FORWARD if absf(way.z) < 0.9 else Vector3.RIGHT).normalized()
		var y := way.cross(x)
		for k in SIDES + 1:
			var a := TAU * k / SIDES
			var n := x * cos(a) + y * sin(a)
			st.set_normal(n)
			st.set_uv(Vector2(float(k) / SIDES, i * 0.05))
			st.set_color(Color(1.0, 0.25, 0.5))
			st.add_vertex(path[i] + n * 0.013)
	for i in last:
		for k in SIDES:
			var a := i * (SIDES + 1) + k
			var c := a + SIDES + 1
			for j: int in [a, a + 1, c, a + 1, c + 1, c]:
				st.add_index(j)
	return st.commit()
