class_name Mower
extends Node3D
## Grounds maintenance: the Landlord stands up on the point of his belly, folds six blades out from under his rim, and mows. What
## there is to see of that and what it does to cars. Where he goes is decided in top_pilot.gd, and once it is decided it is never
## changed: the red carpet in front of him is where he is going to be.

const MODEL := "res://assets/characters/machines/landlord_blades.glb"
const BLADES := 6
const WIDE := 25.0                     ## From his middle to the tips of them. So wide is the carpet, and whoever is off it is safe.
const SHOWN := 1.35                    ## So many seconds ahead it lies there.
const UP := 1.8                        ## Until he runs.
const THROWS := 0.3                    ## Whoever is on him or under him is rid of him from here on...
const CLEAR := 31.0                    ## ...and comes down so far from his middle.
const DOWN := TopPilot.DOWN            ## Until he lies.
const LIES := 6.5                      ## And so long he lies there, half a second less every time...
const LIES_AT_LEAST := 4.5
const TURNS := 9.0                     ## Radians in a second.
const LEANS := 0.157                   ## Nine degrees, into a bend...
const KICKED := 0.27                   ## ...and a good deal more off a wall.
const TALL := 1.35                     ## The middle of the blades over the ground...
const OVER := 1.75                     ## ...so far over that the middle of a car is over them...
const BELOW := 2.2                     ## ...and so far under it they go over the car.
const COVER := 3.0                     ## Behind something taller than that one is safe.
const HURTS := 19.0                    ## Half a car.
const PEACE := 1.2
const LOSES_BELOW := 0.2               ## Below this they come off...
const LOSES_EVERY := 2.5               ## ...one after the other.
const KEEPS := 2

## One of his blades, on its own.
class Runaway:
	var t0 := 0.0                      ## When it sets off.
	var from := Vector2.ZERO
	var yaw := 0.0
	var far := 90.0
	var i := 0
	var node: Node3D
	var carpet: Carpet
	var buzz: AudioStreamPlayer3D
	var done: Dictionary[int, bool] = {}

	func place(t: float) -> Vector2:
		return from + TopWay.toward(yaw) * clampf((t - t0) * RUNS, 0.0, far)

const RUNS := 40.0                     ## m/s
const RUNAWAY := 5.0                   ## From its middle to its tips.
const WAITS := 0.75                    ## So long one sees where it is going to go.
const JUMPED := 1.5                    ## Wheels higher than this are over it.
const RUNAWAY_HURTS := 13.0            ## A third of a car.

var way := TopWay.new()
var boss: Landlord
var lost: Array[int] = []              ## The ones that are off.
var runaways: Array[Runaway] = []
var cuts: Dictionary[int, float] = {}  ## Until when nobody is cut again.
var _hub := Node3D.new()
var _arms: Array[Node3D] = []
var _carpet := Carpet.new(WIDE)
var _loop: AudioStreamPlayer3D
var _dust := 0.0
var _bumped_to := 0.0                  ## Up to here the walls have been heard.
var _thrown: Dictionary[int, bool] = {}
var _ask := PhysicsRayQueryParameters3D.new()


func _init() -> void:
	name = "Mower"
	top_level = true
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_ask.collision_mask = 1


func _ready() -> void:
	_hub.visible = false
	add_child(_hub)
	for i in BLADES:
		var arm := Node3D.new()
		arm.rotation.y = TAU * i / BLADES
		_hub.add_child(arm)
		var b := blade()
		b.position = Vector3(0.0, 0.0, -6.0)
		arm.add_child(b)
		_arms.append(b)
	add_child(_carpet)
	_loop = Sfx.loop3d("mower_loop", _hub, 6.0)
	Sfx.level(_loop, 0.0)
	Vfx.keep_marks_off(_hub)


## One blade with its arm: from the hinge at 6 m to the tip, along -z.
static func blade() -> Node3D:
	if PartPack.exists(MODEL):
		var n := PartPack.open(MODEL)
		return n
	var m := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = Vector3(2.2, 0.25, 19.0)
	b.material = Shots._plain(Color(0.45, 0.42, 0.40), 0.8, 0.45)
	m.mesh = b
	m.position = Vector3(0.0, 0.0, -9.5)
	var out := Node3D.new()
	out.add_child(m)
	return out


# --- How he stands ------------------------------------------------------------------------------------------------------------

## How high his middle is over the ground when he leans so far: on the point of his belly, and from a certain angle on his rim.
static func stands(lean: float) -> float:
	var out := Rim.high(lean)
	for u in Landlord.UNDER:
		out = maxf(out, u.x * sin(lean) - u.y * cos(lean))
	return out


## The ground under something as big as him: [how high, which way is up].
static func ground(at: Vector2) -> Array:
	var d := Game.arena.map.data
	const R := 15.0
	var e := d.height(at.x + R, at.y)
	var w := d.height(at.x - R, at.y)
	var s := d.height(at.x, at.y + R)
	var n := d.height(at.x, at.y - R)
	var mid := (d.height(at.x + 3.0, at.y) + d.height(at.x - 3.0, at.y) + d.height(at.x, at.y + 3.0) + d.height(at.x, at.y - 3.0)) * 0.25
	return [maxf(mid, (e + w + s + n) * 0.25), Vector3((w - e) / (2.0 * R), 1.0, (n - s) / (2.0 * R)).normalized()]


## How far he has turned, so many seconds into it.
static func turned(u: float) -> float:
	return TURNS * (u * u / (2.0 * UP) if u < UP else u - UP * 0.5)


## The same while he runs down.
static func ran_down(u: float) -> float:
	var k := minf(u, DOWN)
	return TURNS * (k - k * k / (2.0 * DOWN))


static func _tilt(to: Vector3, lean: float) -> Basis:
	var flat := Vector3(to.x, 0.0, to.z)
	return Basis(Vector3.UP.cross(flat.normalized()).normalized(), lean) if flat.length() > 0.001 and lean > 0.0001 else Basis.IDENTITY


static func _upright(up: Vector3) -> Basis:
	return _tilt(up, acos(clampf(up.y, -1.0, 1.0)))


## Spinning, `t` by the clock. `own`: how far he has turned.
func spins(t: float, own: float) -> Transform3D:
	var at := way.place(t)
	var g := ground(at)
	var a := way.push(t)
	var k := a.length()
	# A bend at full speed pushes him with 55 m/s², a wall with much more than that.
	var lean := minf(k / 55.0 * LEANS, KICKED)
	var b := _tilt(Vector3(a.x, 0.0, a.y), lean) * _upright(g[1])
	return Transform3D(b * Basis(Vector3.UP, own), Vector3(at.x, g[0], at.y) + b.y * 10.27)


## The blades hang level with the ground, whichever way he leans.
func _blades_at(t: float, own: float) -> Transform3D:
	var at := way.place(t)
	var g := ground(at)
	return Transform3D(_upright(g[1]) * Basis(Vector3.UP, own), Vector3(at.x, g[0], at.y) + (g[1] as Vector3) * TALL)


## Standing up from where he lies, and falling over there. k: 0 lying, 1 on his point.
static func rises(m: Boss.Move, k: float, own: float) -> Transform3D:
	var lean := Rim.REST * (1.0 - k)
	var side := Vector3.UP.cross(Rim.toward(m.yaw1)).normalized()
	return Transform3D(Basis(side, lean) * Basis(Vector3.UP, own), m.at + Vector3.UP * (stands(lean) - Rim.SUNK * (1.0 - k)))


## Running down: round and round, each time further over.
func falls(m: Boss.Move, t: float, u: float) -> Transform3D:
	var own := boss.own_turn(t)
	if u >= DOWN:
		return Rim.about(m.at, m.yaw1, Rim.REST, m.yaw0, Rim.SUNK)
	var k := u / DOWN
	var at := way.place(t) if way.last() and way.last().last else Vector2(m.at.x, m.at.z)
	var g := ground(at)
	var lean := Rim.REST * pow(k, 2.4)
	var phi := m.yaw1 - (1.0 - k) * (1.0 - k) * 9.0
	var b := _tilt(Rim.toward(phi), lean)
	var upright := Basis.IDENTITY.slerp(_upright(g[1]), 1.0 - smoothstep(0.3, 1.0, k))
	var xf := Transform3D(b * upright * Basis(Vector3.UP, own), Vector3(at.x, g[0], at.y) + Vector3.UP * (stands(lean) - Rim.SUNK * smoothstep(0.85, 1.0, k)))
	return spins(t, own).interpolate_with(xf, smoothstep(0.0, 0.5, u)) if u < 0.5 and way.last() and way.last().last else xf


# --- What it does to cars -----------------------------------------------------------------------------------------------------

## Every tick, for the cars of this machine. `u`: seconds into the move.
func touch(kind: String, t: float, u: float) -> void:
	if kind == "mow" and u >= THROWS and u < UP:
		_rid_of(t)
	if kind == "mow" and u >= UP or kind == "dizzy" and u < DOWN - 0.1:
		_cut(t)
	_cut_by_runaways(t)


## Nobody is hurt when he gets up, and nobody stays there.
func _rid_of(t: float) -> void:
	var at := way.place(t)
	for c: Car in Game.cars.all.values():
		if not c.mine or _thrown.has(c.slot):
			continue
		var off := Vector2(c.global_position.x, c.global_position.z) - at
		if off.length() > WIDE + 2.0 or c.global_position.y > boss.pos.y + 22.0 or c.in_pipe:
			continue
		_thrown[c.slot] = true
		var out := off.normalized() if off.length() > 0.5 else Vector2.RIGHT.rotated(randf() * TAU)
		var far := CLEAR - off.length()
		# As high as it takes to get there.
		var secs := clampf(far / 27.0, 0.55, 1.15)
		var high := maxf(c.global_position.y - Game.ground(c.global_position), 0.0)
		var up := 11.0 * secs - high / secs
		c.shove(Vector3(out.x, 0.0, out.y) * (far / secs) - Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z) + Vector3.UP * (maxf(up, 3.0) - c.linear_velocity.y), Vector3(randf_range(-2, 2), randf_range(-2, 2), randf_range(-2, 2)))
		Game.vfx.dust(c.global_position, Vector3(out.x, 0.5, out.y) * 9.0, 2.6, 0.7)
		Sfx.at("whoosh_heavy", c.global_position)


## Where a car is, as he sees it: [how far from his middle, how high over the plane of his blades].
func sees(c: Car, t: float) -> Vector2:
	var at := way.place(t)
	var g := ground(at)
	var d := c.middle() - (Vector3(at.x, g[0], at.y) + (g[1] as Vector3) * TALL)
	var h := d.dot(g[1])
	return Vector2((d - (g[1] as Vector3) * h).length(), h)


func reaches(c: Car, t: float) -> bool:
	var s := sees(c, t)
	if s.x > WIDE or s.y < -BELOW:
		return false
	if s.y > OVER:
		# Over the blades there is still him.
		var high := s.y + TALL - 10.27
		if s.x > 23.0 or high < Landlord._line(Landlord.UNDER, s.x) or high > Landlord._line(Landlord.ABOVE, s.x):
			return false
	var at := way.place(t)
	_ask.from = c.middle() + Vector3.UP * (COVER - 0.8)
	_ask.to = Vector3(at.x, float(ground(at)[0]) + COVER, at.y)
	return get_world_3d().direct_space_state.intersect_ray(_ask).is_empty()


func _cut(t: float) -> void:
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive or float(cuts.get(c.slot, 0.0)) > t or not reaches(c, t):
			continue
		cuts[c.slot] = t + PEACE
		var at := way.place(t)
		var hub := Vector3(at.x, c.global_position.y, at.y)
		var off := c.global_position - hub
		off.y = 0.0
		var out := off.normalized() if off.length() > 0.3 else Vector3.RIGHT.rotated(Vector3.UP, randf() * TAU)
		# Outwards, and the way they turn.
		var push := (out * 0.72 + Vector3.UP.cross(out) * 0.7) * 30.0 + Vector3.UP * 9.0
		_gash(c, hub, HURTS, push)


func _gash(c: Car, from: Vector3, hurts: float, push: Vector3) -> void:
	Game.cars.hurt(c.slot, hurts * Boss.sting(), from, "mower", push)
	c.shove(Vector3.ZERO, Vector3(randf_range(-4, 4), randf_range(-6, 6), randf_range(-4, 4)))
	var at := c.global_position + Vector3.UP * 0.5
	Sfx.at("mower_cut", at, 4.0)
	Game.vfx.sparks(at, push.normalized(), 22)
	Game.vfx.chunks("metal", at, push * 0.3 + Vector3.UP * 4.0, 10)
	if c.slot == Net.my_slot:
		Game.cam.shake(0.9)
		Inputs.rumble(1.0, 1.0, 0.35)


func _cut_by_runaways(t: float) -> void:
	for r in runaways:
		if t < r.t0 or t > r.t0 + r.far / RUNS:
			continue
		var at := r.place(t)
		for c: Car in Game.cars.all.values():
			if not c.mine or not c.alive or r.done.has(c.slot) or Vector2(c.global_position.x, c.global_position.z).distance_to(at) > RUNAWAY:
				continue
			var high := c.global_position.y - Game.ground(c.global_position)
			if high > JUMPED or high < -2.0:
				continue
			r.done[c.slot] = true
			var w := TopWay.toward(r.yaw)
			_gash(c, Vector3(at.x, c.global_position.y, at.y), RUNAWAY_HURTS, Vector3(w.x, 0.0, w.y) * 17.0 + Vector3.UP * 8.0)


# --- For people who drive themselves ------------------------------------------------------------------------------------------

## Off the carpet, for somebody who has seen it a moment ago. ZERO: this car is not going to be on it.
func away(c: Car, t: float, late: float) -> Vector2:
	var p := Vector2(c.global_position.x, c.global_position.z)
	for r in runaways:
		if t < r.t0 - WAITS + late or t > r.t0 + r.far / RUNS:
			continue
		var w := TopWay.toward(r.yaw)
		var off := p - r.place(t)
		if off.dot(w) > -3.0 and absf(off.cross(w)) < RUNAWAY + 2.0 and off.length() < 46.0:
			return w.orthogonal() * (1.0 if off.dot(w.orthogonal()) >= 0.0 else -1.0)
	if way.pieces.is_empty() or t > way.end() + 0.1:
		return Vector2.ZERO
	var v := Vector2(c.linear_velocity.x, c.linear_velocity.z)
	var near := way.nearest(p, t, minf(t + SHOWN - late, way.end()), 0.09)
	var soon := way.nearest(p + v * 0.45, t, minf(t + SHOWN - late, way.end()), 0.09)
	if minf(near.x, soon.x) > WIDE + 3.5:
		return Vector2.ZERO
	# Sideways, to whichever side it is less far: and its own speed counts for where it is.
	var when := t + near.y
	var go := way.pace(when)
	go = go.normalized() if go.length() > 1.0 else TopWay.toward(way.on(when).heading(when))
	var off2 := p + v * 0.35 - way.place(when)
	var side := go.orthogonal()
	var s := 1.0 if off2.dot(side) >= 0.0 else -1.0
	var out := side * s
	# He is there already: straight away from him.
	if near.y < 0.05:
		out = (off2.normalized() + out).normalized()
	var to := p + out * (WIDE + 6.0)
	if MapData.up_the_edge(to.x, to.y) > -6.0 and MapData.up_the_edge(to.x, to.y) > MapData.up_the_edge(p.x, p.y):
		out = -out if absf(off2.dot(side)) < 9.0 else (out + go).normalized()
	return out


func jumps(c: Car, t: float) -> bool:
	for r in runaways:
		if t < r.t0 - 0.1 or t > r.t0 + r.far / RUNS:
			continue
		var w := TopWay.toward(r.yaw)
		var off := Vector2(c.global_position.x, c.global_position.z) - r.place(t)
		var left := (off.dot(w) - RUNAWAY - 1.5) / (RUNS - Vector2(c.linear_velocity.x, c.linear_velocity.z).dot(w))
		if absf(off.cross(w)) < RUNAWAY + 1.2 and left > 0.0 and left < 0.16:
			return true
	return false


# --- What there is to see (everywhere) ----------------------------------------------------------------------------------------

## A new spin: all his blades are there again, and the way begins where he lies.
func wind_up(m: Boss.Move) -> void:
	way.pieces = way.pieces.filter(func(p: TopWay.Piece) -> bool: return p.t0 >= m.t0 - 0.01)
	lost.clear()
	_thrown.clear()


func stop() -> void:
	_carpet.visible = false
	Sfx.level(_loop, 0.0)
	for r in runaways:
		_drop(r)
	runaways.clear()


## Everywhere: one of them has had enough of him.
func off(t0: float, i: int, from: Vector2, yaw: float, far: float) -> void:
	if i not in lost:
		lost.append(i)
	if Net.now() > t0 + far / RUNS:
		return
	var r := Runaway.new()
	r.t0 = t0
	r.i = i
	r.from = from
	r.yaw = yaw
	r.far = far
	runaways.append(r)
	if Net.now() > t0:
		return
	var at := Vector3(from.x, 0.0, from.y)
	at.y = Game.ground(at) + 1.0
	Sfx.at("mower_blade", at, 6.0)
	Game.vfx.sparks(at, Vector3.UP, 24)
	Game.vfx.explosion(at, 3.0, false, true)


## For somebody who has just come in: that one is off him, and where it runs if it still does.
func news_of(i: int) -> Array:
	for r in runaways:
		if r.i == i:
			return [r.t0, i, r.from, r.yaw, r.far]
	return [0.0, i, Vector2.ZERO, 0.0, 1.0]


func _drop(r: Runaway) -> void:
	for n: Node in [r.node, r.carpet]:
		if n:
			n.queue_free()


func run(now: float, dt: float, kind: String, u: float) -> void:
	_runaways(now, dt)
	if kind not in ["mow", "dizzy", "keel"] or way.pieces.is_empty():
		_carpet.visible = false
		_hub.visible = false
		Sfx.level(_loop, 0.0)
		return
	var mows := kind == "mow"
	var out := smoothstep(0.25, 1.3, u) if mows else 1.0
	_hub.visible = out > 0.01
	var level := _blades_at(now, 0.0)
	var with_him := boss.body.global_transform * Transform3D(Basis.IDENTITY, Vector3(0.0, -10.27 + TALL, 0.0))
	var own := boss.own_turn(now)
	level.basis = level.basis * Basis(Vector3.UP, own)
	# Lying there they go with him, in the ground on one side and up in the air on the other.
	var k := 1.0 - smoothstep(0.2, 1.3, u) if mows else smoothstep(0.6, 1.0, u / DOWN)
	_hub.global_transform = level if k <= 0.0 else with_him if k >= 1.0 else level.interpolate_with(with_him, k)
	for i in _arms.size():
		var a := _arms[i]
		a.visible = i not in lost
		# Hinged at the hub: they come round one after the other.
		var w := smoothstep(0.0, 0.6, clampf(out * 1.5 - i * 0.1, 0.0, 1.0))
		a.rotation.y = (1.0 - w) * 2.2
	var spin := clampf(u / UP, 0.0, 1.0) if mows else clampf(1.0 - u / DOWN, 0.0, 1.0)
	if kind == "keel":
		# Going round at full speed when it got him, or still on his way up.
		spin = clampf((Landlord.KEEL - u) / DOWN, 0.0, 1.0) if boss.move.num <= 0.0 else 0.0
	Sfx.level(_loop, spin, hum(spin, boss.share()))
	var shows := smoothstep(0.1, 0.5, u) if mows else 1.0 if kind == "dizzy" and u < DOWN - 0.05 else 0.0
	_carpet.roll_out(way.ahead(now, SHOWN, Carpet.SPOTS) if shows > 0.0 else PackedVector2Array(), shows)
	_throw_up(now, dt, spin)
	_bump(now)


## The less there is left of him, the harder he runs. Running down it goes to half of that.
static func hum(spin: float, left: float) -> float:
	return lerpf(0.5, 1.3 - 0.3 * left, spin)


## Once for every wall, however long a picture takes, and nothing that is over for somebody who has just come.
func _bump(now: float) -> void:
	for p in way.pieces:
		if p.hit != Vector2.ZERO and p.t0 <= now and p.t0 > maxf(_bumped_to, now - 0.3):
			_bumped(p)
	_bumped_to = maxf(_bumped_to, now)


## Grass, dust and whatever else lay there.
func _throw_up(now: float, dt: float, spin: float) -> void:
	if spin < 0.1:
		return
	_dust += dt * 60.0 * spin
	while _dust > 1.0:
		_dust -= 1.0
		var a := randf() * TAU
		var o := Vector3(cos(a), 0.0, sin(a))
		var p := _hub.global_position + o * randf_range(17.0, WIDE)
		p.y = Game.ground(p) + 0.3
		var w := Vector3.UP.cross(o)
		Game.vfx.dust(p, w * 15.0 + o * 9.0 + Vector3.UP * randf_range(1.0, 5.0), 2.6, 0.6, 0.9)
		if randf() < 0.3:
			Game.vfx.chunks("rock", p, w * 12.0 + o * 8.0 + Vector3.UP * 7.0, 1)
		if Game.arena.map.data.is_blocked(p.x, p.z) and randf() < 0.5:
			Game.vfx.sparks(p + Vector3.UP, w + Vector3.UP * 0.4, 6)
	if Engine.get_process_frames() % 8 == 0:
		Game.arena.map.litter.blow(_hub.global_position, WIDE)
		Game.cam.shake(0.16 * spin, _hub.global_position)


func _bumped(p: TopWay.Piece) -> void:
	var at := Vector3(p.at.x - p.hit.x * 17.0, 0.0, p.at.y - p.hit.y * 17.0)
	at.y = Game.ground(at) + 6.0
	var back := Vector3(p.hit.x, 0.4, p.hit.y)
	Sfx.at("mower_wall", at, 8.0)
	Game.vfx.sparks(at, back, 50)
	Game.vfx.explosion(at, 6.0, false, true)
	Game.vfx.chunks("rock", at, back * 11.0, 22)
	Game.vfx.chunks("metal", at, back * 9.0, 16)
	Game.cam.shake(0.9, at)


func _runaways(now: float, dt: float) -> void:
	for i in range(runaways.size() - 1, -1, -1):
		var r := runaways[i]
		if now > r.t0 + r.far / RUNS:
			var end := Vector3(r.place(now).x, 0.0, r.place(now).y)
			end.y = Game.ground(end) + 0.6
			Game.vfx.explosion(end, 3.5, false, true)
			Game.vfx.chunks("metal", end, Vector3.UP * 8.0, 14)
			_drop(r)
			runaways.remove_at(i)
			continue
		if r.node == null:
			r.node = Node3D.new()
			var b := blade()
			b.position = Vector3(0.0, 0.0, RUNAWAY)
			b.scale = Vector3.ONE * (RUNAWAY * 2.0 / 19.0)
			r.node.add_child(b)
			add_child(r.node)
			r.node.top_level = true
			Vfx.keep_marks_off(r.node)
			r.buzz = Sfx.loop3d("mower_blade_loop", r.node, 4.0)
			r.carpet = Carpet.new(RUNAWAY, 2.5)
			add_child(r.carpet)
		var at := r.place(now)
		var up := maxf(r.t0 - now, 0.0)
		r.node.global_transform = Transform3D(Basis(Vector3.UP, now * 17.0), Vector3(at.x, Game.ground(Vector3(at.x, 0.0, at.y)) + 0.7 + up * 3.0, at.y))
		var spots := PackedVector2Array()
		for k in Carpet.SPOTS:
			spots.append(r.place(now + 1.1 * k / (Carpet.SPOTS - 1)))
		r.carpet.roll_out(spots, 1.0)
		if now > r.t0 and randf() < dt * 60.0:
			var p := r.node.global_position
			Game.vfx.sparks(p + Vector3.DOWN * 0.5, Vector3.UP, 4)
			Game.vfx.dust(p, Vector3(randf_range(-4, 4), 3.0, randf_range(-4, 4)), 1.8, 0.6, 0.8)
