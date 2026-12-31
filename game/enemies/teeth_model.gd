class_name TeethModel
extends MachineModel
## Wind-up teeth: the upper jaw, the key and both feet are pieces of their own. What they do follows from what the host says
## and from the clock, so everybody sees the same hop at the same moment.

const FROM := 9.0                      ## So high up somebody dropped them.
const WIDE := 0.52                     ## How far the mouth goes, in radians.
const CLICK := 0.24                    ## Seconds from click to click while the key turns.
const LOOSE := 5.0                     ## Seconds the pieces lie about.
const MOST := 6

class Piece:
	var node: Node3D
	var pos := Vector3.ZERO
	var rot := Quaternion.IDENTITY
	var vel := Vector3.ZERO
	var axis := Vector3.RIGHT
	var spin := 0.0
	var low := 0.3                       ## How far its middle is from the floor when it lies.
	var mid := Vector3.ZERO              ## ...and where that is, seen from where it is fixed.

var jaw: Node3D
var key: Node3D
var feet: Array[Node3D] = []
var _open := 0.0
var _turned := 0.0
var _to_turn := 0.0
var _clicks := -1
var _was := Foe.S.RISE
var _t := 0.0                          ## Seconds in the present state, on this machine.
var _shake := 0.0
var _hurt := -1.0
var _worn := -1.0
var _cold := -1.0
var _hot := -1.0
var _pieces: Array[Piece] = []
var _data: MapData
var _dead_t := 0.0
var _burn_t := 0.0
var _size := 1.0

static var _broken: Array[TeethModel] = []


func fit() -> void:
	hums = "chatter_teeth_loop"
	jaw = body.find_child("jaw_upper", true, false)
	key = body.find_child("key", true, false)
	for n: String in ["foot_l", "foot_r"]:
		feet.append(body.find_child(n, true, false))


func _ready() -> void:
	set_process(false)                 # Only what is left of it moves by itself.


func pose(f: Foe, data: MapData, dt: float) -> void:
	_data = data
	var kind := f.kind as Teeth
	var now := Net.now() - (0.0 if multiplayer.is_server() else Horde.LATE)
	if f.state != _was:
		_changed(f, kind)
	_t += dt
	var up := 0.0                          # How high it is over where it stands...
	var nod := 0.0                         # ...and how far it leans, back being more.
	var roll := 0.0
	var open := 0.05
	var kick := 0.0
	var noise := 0.0
	var pitch := 1.0
	match f.state:
		Foe.S.RISE:
			# Down from wherever, one bounce, and there it stands.
			var a := clampf(_t / 0.6, 0.0, 1.0)
			var b := clampf((_t - 0.6) / 0.33, 0.0, 1.0)
			up = FROM * (1.0 - a * a) if a < 1.0 else 4.0 * b * (1.0 - b) * 0.8
			nod = (1.0 - a) * 4.4 - 0.5 * sin(b * PI)
			roll = sin(b * PI) * 0.35
			open = 0.3 * absf(sin(_t * 17.0))
		Foe.S.SPENT:
			_wind_up(f, kind)
			var last := smoothstep(Teeth.WIND - 0.7, Teeth.WIND, _t)
			# The spring runs out: slower and slower, and then nothing.
			var gone := clampf(_t / 0.9, 0.0, 1.0)
			open = lerpf(0.4 * absf(sin(_t * 26.0 * (1.0 - 0.6 * gone))), WIDE * 0.86, gone * gone)
			open = lerpf(open, 0.12 + 0.2 * absf(sin(_t * 40.0)), last)
			nod = -0.10 * gone + _shake * 0.05
			roll = 0.05 * gone + sin(_t * 47.0) * 0.05 * last
			noise = 1.0 - gone if _t < 0.9 else 0.0
			pitch = 1.0 - 0.45 * gone
		Foe.S.WINDUP:
			var k := clampf(_t / f.def.windup, 0.0, 1.0)
			nod = 0.42 * k + sin(_t * 60.0) * 0.03
			open = lerpf(0.1, WIDE, k)
			noise = 0.7
			pitch = 1.3
		Foe.S.LEAP:
			nod = clampf(f.vel.y * 0.03, -0.4, 0.4)
			open = WIDE if _t < 0.32 else 0.0
			kick = 0.8
			noise = 0.8
			pitch = 1.35
		Foe.S.HELD:
			# It will not let go, and it goes on chewing.
			open = 0.10 + 0.22 * maxf(sin(now * TAU / Riders.BITE + f.id), 0.0)
			kick = sin(now * 24.0) * 0.6
			noise = 0.75
			pitch = 1.2
		Foe.S.THROWN, Foe.S.DOWN:
			open = 0.25 + 0.2 * sin(_t * 30.0) * maxf(1.0 - _t, 0.0)
		_:
			var left := clampf((f.due - now) / 1.4, 0.0, 1.0) if f.due > 0.0 else 1.0
			var x := fposmod(Teeth.beat_at(f, now), 1.0)
			var u := clampf((x - Teeth.TOUCH) / (1.0 - Teeth.TOUCH), 0.0, 1.0)
			up = 4.0 * u * (1.0 - u) * (0.45 + 0.4 * fposmod(f.id * 0.37 + floorf(Teeth.beat_at(f, now)) * 0.618, 1.0)) * (0.55 + 0.45 * left)
			nod = cos(u * PI) * 0.22
			roll = sin(floorf(Teeth.beat_at(f, now)) * 2.4 + f.id) * 0.16 * sin(u * PI)
			kick = -cos(u * PI) * 0.7
			open = 0.05 + 0.34 * absf(sin(now * 27.0 * (0.55 + 0.45 * left) + f.id))
			noise = 1.0
			pitch = 0.75 + 0.45 * left
			_turned -= 9.0 * left * dt
	_open = lerpf(_open, open, 1.0 - exp(-45.0 * dt))
	_shake = move_toward(_shake, 0.0, dt * 9.0)
	_turned = move_toward(_turned, _to_turn, dt * 13.0) if f.state == Foe.S.SPENT else _turned
	jaw.rotation.x = _open
	key.rotation.x = _turned
	for i in 2:
		feet[i].rotation.x = kick * (1.0 if i == 0 else 0.8)
	if f.rides >= 0:
		basis = f.hang.basis.orthonormalized() * Basis(Vector3.RIGHT, nod + 0.12 * _open)
		position = f.show + Vector3(0.0, f.tall * 0.55, 0.0) - f.hang.basis.orthonormalized().y * f.tall * 0.55
	elif f.state == Foe.S.THROWN or f.state == Foe.S.DOWN:
		var spin := 9.0 if f.state == Foe.S.THROWN else 0.0
		if spin > 0.0:
			f.hang.basis = Basis(Vector3(cos(f.id * 2.4), 0.2, sin(f.id * 2.4)).normalized(), _t * spin) * Basis(Vector3.UP, f.show_yaw)
		var stand := Quaternion(Vector3.UP, f.show_yaw)
		var q := f.hang.basis.get_rotation_quaternion().slerp(stand, 0.0 if spin > 0.0 else smoothstep(0.25, 0.65, _t))
		var mid := Vector3.UP * f.tall * 0.45
		basis = Basis(q)
		position = f.show + mid - basis * mid
	else:
		_up = _up.lerp(data.normal(f.show.x, f.show.z), 1.0 - exp(-9.0 * dt)).normalized()
		basis = Basis(Quaternion(Vector3.UP, _up)) * Basis(Vector3.UP, f.show_yaw) * Basis(Vector3.RIGHT, nod) * Basis(Vector3.BACK, roll)
		position = f.show + Vector3.UP * up * f.size
	scale = Vector3.ONE * f.size
	if loop:
		Sfx.level(loop, noise, pitch)
	_colours(f, dt)


## The state has changed since the last picture.
func _changed(f: Foe, kind: Teeth) -> void:
	match f.state:
		Foe.S.SPENT:
			_t = Teeth.FIRST if _was == Foe.S.RISE else 0.0
			_clicks = int((_t - 1.0) / CLICK)
			_to_turn = _turned
			if _was != Foe.S.RISE:
				Sfx.at("teeth_rundown", f.centre(), 2.0)
				if kind:
					kind.stopped(f)
			else:
				Sfx.at("crate_land", f.show, -4.0, 1.5)
				Game.vfx.dust(f.show, Vector3.UP, 1.4, 0.45)
		Foe.S.WINDUP:
			_t = 0.0
			Sfx.at("teeth_windup", f.centre(), 2.0)
		Foe.S.LEAP:
			_t = 0.0
		Foe.S.HELD:
			_t = 0.0
			_open = 0.0
		_:
			_t = 0.0
	_was = f.state


## Click, click, click, a little higher each time.
func _wind_up(f: Foe, _kind: Teeth) -> void:
	var n := int((_t - 1.0) / CLICK) if _t > 1.0 else -1
	if n > _clicks and _t < Teeth.WIND:
		_clicks = n
		_to_turn = _turned + 0.95
		_shake = 1.0
		var k := (_t - 1.0) / (Teeth.WIND - 1.0)
		var own := Sfx.has("teeth_key")
		Sfx.at("teeth_key" if own else "battery_empty_click", f.centre(), 1.0 if own else -4.0, (0.9 if own else 0.6) + 0.55 * k)


func _colours(f: Foe, dt: float) -> void:
	var worn := roundf(clampf(1.0 - f.hp / maxf(f.max_hp, 1.0), 0.0, 1.0) * 20.0) / 20.0
	var hurt := roundf(f.flash * 16.0) / 16.0
	var cold := 0.8 if f.frost > 0.0 else 0.0
	var hot := 0.6 if f.burn > 0.0 else 0.0
	if worn != _worn or hurt != _hurt or cold != _cold or hot != _hot:
		_worn = worn
		_hurt = hurt
		_cold = cold
		_hot = hot
		for mi in PartPack.pieces(body):
			mi.set_instance_shader_parameter(&"damage", worn)
			mi.set_instance_shader_parameter(&"hurt", hurt)
			mi.set_instance_shader_parameter(&"frost", cold)
			mi.set_instance_shader_parameter(&"heat", hot)
	if f.burn > 0.0:
		_burn_t -= dt
		if _burn_t < 0.0:
			_burn_t = 0.1
			Game.vfx.flame(f.centre(), 0.6 * f.size)


# --- The end of it ----------------------------------------------------------------------------------------------------------------

## The spring lets go, and everything goes where it likes.
func burst(data: MapData, dir: Vector3, power: float) -> void:
	_data = data
	dead()
	# As big as the map is, also while somebody looks at it as a small one on a table.
	var into := (get_parent() as Node3D).global_transform.affine_inverse()
	var at := position + basis.y * 0.6
	Sfx.at("teeth_yelp", at, 3.0)
	Sfx.at("plastic_break", at, 2.0, 0.8)
	Game.vfx.chunks("plastic", at, dir * power * 0.25 + Vector3.UP * 5.0, 6)
	Game.vfx.chunks("metal", at, Vector3.UP * 6.0, 3)
	Game.vfx.shock(position, 2.6, Color(0.9, 0.85, 0.8, 0.6), 0.3)
	var push := Vector3(dir.x, 0.0, dir.z) * minf(power * 0.45, 15.0)
	var lower := body.find_child("body", true, false) as Node3D
	for n: Node3D in [jaw, key, feet[0], feet[1], lower if lower and lower != body else null]:
		if n == null:
			continue
		var p := Piece.new()
		p.node = n
		p.mid = _middle(n)
		var xf := (into * n.global_transform).orthonormalized()
		p.rot = xf.basis.get_rotation_quaternion()
		p.pos = xf * (p.mid * scale.x)
		var light := n != lower
		p.vel = push * randf_range(0.7, 1.3) + Vector3(randf_range(-1, 1), 0.0, randf_range(-1, 1)) * (6.0 if light else 2.0) + Vector3.UP * (randf_range(6.0, 11.0) if light else 4.0)
		p.axis = Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized()
		p.spin = randf_range(7.0, 16.0) if light else randf_range(2.0, 5.0)
		p.low = (0.28 if n == jaw else (0.36 if n == lower else 0.12)) * scale.x
		_pieces.append(p)
	_size = scale.x
	_broken.append(self)
	if _broken.size() > MOST:
		var old: TeethModel = _broken.pop_front()
		if is_instance_valid(old):
			old.queue_free()
	set_process(true)


## The next floor is a clean one.
static func sweep_up() -> void:
	for m in _broken:
		m.queue_free()


static func _middle(n: Node3D) -> Vector3:
	var mi := n as MeshInstance3D
	return mi.get_aabb().get_center() if mi else Vector3.ZERO


func _exit_tree() -> void:
	_broken.erase(self)


func _process(dt: float) -> void:
	_dead_t += dt
	var map := (get_parent() as Node3D).global_transform
	for p in _pieces:
		if _dead_t > LOOSE:
			p.pos.y -= dt * 0.5
		elif p.spin > 0.0 or p.vel.length_squared() > 0.05:
			p.vel.y -= 22.0 * dt
			p.pos += p.vel * dt
			p.rot = (Quaternion(p.axis, p.spin * dt) * p.rot).normalized()
			var g := _data.height(p.pos.x, p.pos.z) + p.low
			if p.pos.y < g:
				p.pos.y = g
				if p.vel.y < -2.5:
					var own := Sfx.has("plastic_clatter")
					Sfx.at("plastic_clatter" if own else "plastic_break", p.pos, clampf(-15.0 - p.vel.y, -14.0, -4.0), randf_range(0.8, 1.0) if own else 1.4)
				p.vel = Vector3(p.vel.x * 0.62, -p.vel.y * 0.36 if p.vel.y < -2.0 else 0.0, p.vel.z * 0.62)
				p.spin = p.spin * 0.6 if p.spin > 1.2 else 0.0
		p.node.global_transform = map * Transform3D(Basis(p.rot).scaled(Vector3.ONE * _size), p.pos - Basis(p.rot) * (p.mid * _size))
	if _dead_t > LOOSE + 1.6:
		queue_free()
