class_name Inspection
extends Node3D
## The Landlord has a look round the property. One red light out of his eye follows somebody and throws real shadows; when the time is
## up everything it can reach gets a whole house's electricity. Nobody is quick enough for that. Whoever stands in a shadow
## is safe, and that is the whole rule.
##
## The host says who, when, and for how long, and only if there is somewhere to hide. What the light reaches every machine sees
## for itself, and what it does to its own cars it settles itself, by the clock they share.

const DARK := 1.2                      ## Seconds from his windows going out to the light...
const MOVES_OFF := 1.5                 ## ...and so much more at the most if he has to get away from somebody first.
const CHARGE := 3.4                    ## The sound is cut to that.
const AFTER := 3.0                     ## His eye stays open, and sees nothing.
const AGAIN := 1.2                     ## From one shot to the next light, when he looks twice.
const CLOSE := 35.0                    ## Nearer than this no wall helps.
const FAR := 30.0                      ## Nobody has to go further than that to hide.
const WIDE := 24.0                     ## What the light covers round somebody.
const BESIDE := 2.0                    ## Who is so close to the line gets it as well.
const RED := Color(1.0, 0.05, 0.02)
const SWINGS := 0.6                    ## His eye can be so much higher or lower than he reckoned with.
const LOW := 3.2                       ## What is lower than this over a place lies there, and is no roof.
const SOLID := 1                       ## What the light does not get through, and what throws a shadow in it. Cars and crowds are on the other layer.

## Somebody he is looking at.
class Mark:
	var slot := 0
	var spot := Vector3.INF            ## Where they could hide.
	var charge := CHARGE
	var seen := true
	var end := Vector3.ZERO            ## Where the line from his eye ends: at the car, or at what is in the way.
	var aim := Vector3.INF             ## Where the light points.
	var lamp: SpotLight3D

var marks: Array[Mark] = []
var _lamps: Array[SpotLight3D] = []
var _ask := PhysicsRayQueryParameters3D.new()
var _pulse: AudioStreamPlayer
var _note: Note
var _shade := Shade.new()


func _init() -> void:
	name = "Inspection"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	top_level = true
	_ask.collision_mask = SOLID


func _ready() -> void:
	for i in 3:
		var l := lamp()
		add_child(l)
		_lamps.append(l)
	add_child(_shade)


func _exit_tree() -> void:
	_hush(0.0)
	if _note and is_instance_valid(_note):
		_note.queue_free()
	if _pulse and is_instance_valid(_pulse):
		_pulse.queue_free()


static func lamp() -> SpotLight3D:
	var l := SpotLight3D.new()
	l.light_color = RED
	l.light_energy = 0.0
	l.light_specular = 0.35
	l.light_volumetric_fog_energy = 0.55
	l.spot_attenuation = 0.2
	l.spot_angle_attenuation = 0.35
	l.shadow_enabled = true
	l.shadow_caster_mask = SOLID
	l.shadow_bias = 0.06
	l.shadow_normal_bias = 1.2
	l.shadow_blur = 0.7
	l.visible = false
	l.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	return l


# --- When --------------------------------------------------------------------------------------------------------------------

## In the move: `num` is the time until the light is on, `pts` two for everybody he looks at: [slot, seconds of light], where to hide.
static func shot_at(m: Boss.Move) -> float:
	return m.num + (m.pts[0].y if not m.pts.is_empty() else CHARGE)


## So many at once.
static func how_many(people: int) -> int:
	return 1 if people < 3 else (2 if people < 6 else 3)


# --- Is there somewhere to hide? (host) -----------------------------------------------------------------------------------------

## Who is going to be looked at from there, and where each of them can go: [[slot, seconds], spot, ...]. Empty: nobody has a chance,
## so he leaves it.
func plan(eye: Vector3, cars: Array, n: int) -> PackedVector3Array:
	var out := PackedVector3Array()
	for c: Car in cars:
		if out.size() >= n * 2:
			break
		var spot := shelter(eye, c)
		if spot != Vector3.INF:
			out.append(Vector3(c.slot, Difficulty.at().look_secs, 0.0))
			out.append(spot)
	return out


func blocked(eye: Vector3, at: Vector3) -> bool:
	_ask.from = eye
	_ask.to = at
	return not get_world_3d().direct_space_state.intersect_ray(_ask).is_empty()


## Nothing lies there. Inside of something it is dark as well, but whoever goes there stands on top of it.
func _open(p: Vector3) -> bool:
	_ask.from = p + Vector3.UP * LOW
	_ask.to = p + Vector3.UP * 0.4
	_ask.hit_from_inside = true
	var free := get_world_3d().direct_space_state.intersect_ray(_ask).is_empty()
	_ask.hit_from_inside = false
	return free


## A place somebody can get to in time and that his eye does not reach from there. It has to be dark for the whole width of a car.
func shelter(eye: Vector3, c: Car) -> Vector3:
	var data := Game.arena.map.data
	var flow := Game.arena.map.flow
	var from := c.global_position
	var ahead := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z).limit_length(20.0) / 20.0
	var found: Array[Vector4] = []
	for r: float in [5.0, 8.0, 11.0, 15.0, 19.0, 24.0, 29.0]:
		for i in 16:
			var out := Vector3.RIGHT.rotated(Vector3.UP, TAU * (i + fmod(r, 2.0) * 0.5) / 16.0)
			var p := from + out * r
			p.y = data.height(p.x, p.z)
			if not data.inside(p.x, p.z, 24.0) or not flow.can_stand(p.x, p.z) or not flow.on_land(p.x, p.z) or data.is_blocked(p.x, p.z) or absf(p.y - from.y) > 7.0 or data.normal(p.x, p.z).y < 0.92:
				continue
			if not blocked(eye, p + Vector3.UP * 0.8):
				continue
			var side := (p - eye).cross(Vector3.UP).normalized() * 2.2
			if blocked(eye, p + side + Vector3.UP * 0.8) and blocked(eye, p - side + Vector3.UP * 0.8) and blocked(eye, p + Vector3.UP * 1.9) \
					and blocked(eye + Vector3.UP * SWINGS, p + Vector3.UP * 0.8) and blocked(eye + Vector3.DOWN * SWINGS, p + Vector3.UP * 0.8) and _open(p):
				found.append(Vector4(p.x, p.y, p.z, r * (1.25 - 0.35 * out.dot(ahead))))
	found.sort_custom(func(a: Vector4, b: Vector4) -> bool: return a.w < b.w)
	for f: Vector4 in found.slice(0, 10):
		var p := Vector3(f.x, f.y, f.z)
		if not blocked(from + Vector3.UP * 1.1, p + Vector3.UP * 1.1):
			return p
		var way := flow.way(from, p)
		var far := 0.0
		for k in range(1, way.size()):
			far += way[k].distance_to(way[k - 1])
		if way.size() > 1 and far < 46.0 and Vector2(p.x, p.z).distance_to(way[way.size() - 1]) < 5.0:
			return p
	return Vector3.INF


# --- While he looks (everywhere) ----------------------------------------------------------------------------------------------

func begin(m: Boss.Move) -> void:
	marks.clear()
	for i in m.pts.size() / 2:
		var k := Mark.new()
		k.slot = int(m.pts[i * 2].x)
		k.charge = m.pts[i * 2].y
		k.spot = m.pts[i * 2 + 1]
		if i < _lamps.size():
			k.lamp = _lamps[i]
		marks.append(k)


func stop() -> void:
	marks.clear()
	for l in _lamps:
		l.visible = false
	_shade.forget()
	_hush(0.0)
	_level(0.0)
	if _note:
		_note.visible = false


func on(slot: int) -> Mark:
	for k in marks:
		if k.slot == slot:
			return k
	return null


## Every frame. `u`: seconds into the move.
func run(m: Boss.Move, u: float, eye: Vector3, dt: float) -> void:
	var shot := shot_at(m)
	var light := smoothstep(m.num - 0.12, m.num, u) * (1.0 if u < shot else 0.0)
	var k := clampf((u - m.num) / maxf(shot - m.num, 0.1), 0.0, 1.0)
	var mine := false
	for w in marks:
		var c := Game.cars.get_car(w.slot)
		if u < shot:
			if c and is_instance_valid(c):
				w.aim = c.middle()
			if w.aim == Vector3.INF:
				continue
			_look_along(w, eye)
			_shine(w.lamp, eye, w.aim, light, k)
			if light > 0.0 and u < shot - 0.06:
				_line(w, eye, k, dt)
			mine = mine or w.slot == Net.my_slot and c and c.alive
		elif w.lamp and w.aim != Vector3.INF:
			# For a moment all of it is there to see, the way it was when he did it.
			var left := 1.0 - (u - shot) / 0.34
			_shine(w.lamp, eye, w.aim, maxf(left, 0.0) * 2.6, 1.0)
	_show_shade(m, u, shot, eye, k, light, dt)
	_hush(smoothstep(0.0, 0.8, u) * (1.0 - smoothstep(shot + 0.35, shot + 1.5, u)))
	_say(m, u, shot, mine)


## Whoever is meant sees which of the shadows are good enough, a moment before the light is on already: he is nearly where he is going to
## look from by then, and they have to set off.
func _show_shade(m: Boss.Move, u: float, shot: float, eye: Vector3, soon: float, light: float, dt: float) -> void:
	var c := Game.my_car()
	if on(Net.my_slot) == null or c == null or not c.alive or u > shot + 0.3:
		_shade.visible = false
		return
	var k := smoothstep(m.num - 0.6, m.num - 0.25, u) * lerpf(0.45, 1.0, smoothstep(m.num - 0.1, m.num + 0.15, u)) * (1.0 - smoothstep(shot, shot + 0.3, u))
	_shade.look(eye, c.global_position, c.def.size.y * 0.5 + 0.15, k, soon, light, dt)


## Everything else gets darker, so that red is the only light and black the only dark.
func _hush(k: float) -> void:
	if Game.arena and is_instance_valid(Game.arena):
		Game.arena.sky.hush(k)


## Does he see them?
func _look_along(w: Mark, eye: Vector3) -> void:
	_ask.from = eye
	_ask.to = w.aim
	var hit := get_world_3d().direct_space_state.intersect_ray(_ask)
	w.seen = hit.is_empty()
	w.end = w.aim if w.seen else hit["position"]


func _shine(l: SpotLight3D, eye: Vector3, at: Vector3, how: float, k: float) -> void:
	if l == null:
		return
	l.visible = how > 0.01
	if not l.visible:
		return
	var d := at - eye
	var far := d.length()
	l.global_transform = Transform3D(Basis.looking_at(d / maxf(far, 0.1), Vector3.UP if absf(d.y) < far * 0.98 else Vector3.RIGHT), eye)
	l.spot_range = far + WIDE * 2.2
	l.spot_angle = clampf(rad_to_deg(atan(WIDE / maxf(far, 1.0))), 14.0, 48.0)
	l.light_energy = how * (8.0 + 9.0 * k * k)


## From his eye to the car, or to whatever is in the way. It gets thicker.
func _line(w: Mark, eye: Vector3, k: float, dt: float) -> void:
	Game.vfx.beam(eye, w.end, 0.05 + 0.15 * k * k, Color(1.0, 0.07, 0.03), 0.03, 0.06 * k)
	Game.trails.dot(eye, 2.0 + 6.0 * k, RED)
	if not w.seen:
		Game.trails.dot(w.end, 0.5 + 1.6 * k, Color(1.0, 0.25, 0.08))
		if randf() < dt * (10.0 + 50.0 * k):
			Game.vfx.sparks(w.end, (eye - w.end).normalized(), 1)
			Game.vfx.smoke(w.end, 0.8, 0.3)


# --- The shot -----------------------------------------------------------------------------------------------------------------

## Everywhere, once: everything between his eye and the car.
func fire(eye: Vector3) -> void:
	var saw := false
	var struck: Dictionary[int, bool] = {}
	for w in marks:
		if w.aim == Vector3.INF:
			continue
		var c := Game.cars.get_car(w.slot)
		if c:
			w.aim = c.middle()
		_look_along(w, eye)
		if c == null or not c.alive:
			continue
		saw = saw or w.seen
		_flash(w, eye)
		if w.seen and not struck.has(w.slot):
			struck[w.slot] = true
			_take(c, eye)
		for o: Car in Game.cars.all.values():
			if o == c or struck.has(o.slot) or not o.mine or not o.alive:
				continue
			var q := Geometry3D.get_closest_point_to_segment(o.middle(), eye, w.end)
			if q.distance_to(o.middle()) < BESIDE and not blocked(eye, o.middle()):
				struck[o.slot] = true
				_take(o, eye)
	Sfx.at("inspect_shot", eye, 6.0)
	Sfx.dale("ll_seen" if saw else "ll_hidden", 2, 8.0)


func _take(c: Car, eye: Vector3) -> void:
	var away := c.global_position - eye
	away.y = 0.0
	Game.cars.hurt(c.slot, c.full_hp() * Difficulty.at().look_takes, eye, "inspection", away.normalized() * 16.0 + Vector3.UP * 13.0, Element.ELECTRIC)
	if c.slot == Net.my_slot:
		Game.cam.shake(1.0)
		Inputs.rumble(1.0, 1.0, 0.6)


func _flash(w: Mark, eye: Vector3) -> void:
	var at := w.end
	Game.vfx.beam(eye, at, 2.6, Color(1.0, 0.16, 0.08), 0.42, 0.5)
	Game.vfx.beam(eye, at, 1.1, Color(1.0, 0.85, 0.75), 0.24, 0.2)
	for i in 3:
		Game.vfx.beam(eye + Vector3(randf_range(-2, 2), 0.0, randf_range(-2, 2)), at, 0.35, Color(1.0, 0.4, 0.3), randf_range(0.2, 0.5), 2.4)
	Game.vfx.light(at + (eye - at).normalized() * 2.0, Color(1.0, 0.25, 0.15), 16.0, 46.0, 0.5)
	Game.vfx.explosion(at, 4.5, true, true)
	Game.cam.shake(0.8, at)
	if not w.seen:
		# Whatever they are hiding behind had it coming.
		var out := (eye - at).normalized()
		Game.vfx.chunks("rock", at, out * 9.0 + Vector3.UP * 4.0, 22)
		Game.vfx.sparks(at, out, 26)
		for i in 6:
			Game.vfx.smoke(at, 3.0, 0.5, Color(0.12, 0.11, 0.10), out * 4.0)
			Game.vfx.ember(at, Color(1.0, 0.45, 0.12), out * 5.0)
		Sfx.at("inspect_hit_wall", at, 4.0)


# --- On the screen ------------------------------------------------------------------------------------------------------------

func _level(k: float) -> void:
	if _pulse == null and k > 0.0:
		_pulse = Sfx.loop2d("inspect_seen_loop", Game.hud)
	if _pulse:
		Sfx.level(_pulse, k)


func _say(m: Boss.Move, u: float, shot: float, mine: bool) -> void:
	var w := on(Net.my_slot)
	_level(1.0 if mine and w and w.seen and u > m.num and u < shot - 0.08 else 0.0)
	if Game.hud == null:
		return
	if _note == null:
		_note = Note.new()
		Game.hud.add_child(_note)
	_note.visible = not marks.is_empty() and u < shot + 0.9
	_note.left = shot - u
	_note.charge = shot - m.num
	_note.mine = w != null
	_note.seen = w.seen if w else false
	_note.who = ""
	for o in marks:
		if Net.players.has(o.slot):
			_note.who += (" AND " if _note.who != "" else "") + str(Net.players[o.slot].name).to_upper()
	_note.queue_redraw()


## What it says while he looks at somebody.
class Note extends Control:
	var left := 0.0
	var charge := CHARGE
	var mine := false
	var seen := true
	var who := ""

	func _init() -> void:
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var c := Game.my_car()
		var run := Game.run
		if run == null or run.phase != Run.P.BOSS or Game.main.shop.is_open() or Game.room.shown:
			return
		var s := Settings.pct("access/hud_scale") * size.y / 1080.0
		# Right under what is left of him, and out of the way of the car and of what comes towards it. A title goes first.
		var mid := Vector2(size.x * 0.5, (150.0 if not Game.hud.title_shown() else 322.0) * s)
		if left <= 0.0:
			return
		if not mine or c == null or not c.alive:
			Look.write(self, s, Look.big, mid, "INSPECTION: " + who, 34, Look.PAPER, 1)
			Look.write(self, s, Look.semi, mid + Vector2(0.0, 30.0 * s), "Do not stand next to them.", 24, Look.PAPER, 1)
			return
		var on_ := left < charge
		Look.write(self, s, Look.big, mid, "INSPECTION", 30, Look.PAPER, 1)
		if not on_:
			_plate(s, mid, "GET BEHIND SOMETHING", Look.AMBER, Look.INK, -1.0)
		elif seen:
			_plate(s, mid, "HE CAN SEE YOU", Look.RED.lerp(Color.WHITE, 0.22 * maxf(sin(left * 14.0), 0.0)), Color.WHITE, left / charge)
		else:
			_plate(s, mid, "OUT OF SIGHT", Look.GREEN, Look.INK, left / charge)

	## Red words on red light cannot be read, so the plate has the colour. What is left of the time runs out along its foot.
	func _plate(s: float, mid: Vector2, words: String, col: Color, ink: Color, k: float) -> void:
		var tall := roundi(50.0 * s)
		var wide := maxf(Look.big.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, tall).x + 52.0 * s, 380.0 * s)
		var r := Rect2(mid.x - wide * 0.5, mid.y + 12.0 * s, wide, 60.0 * s)
		draw_rect(r.grow(3.0 * s), Color(0.03, 0.028, 0.025, 0.85))
		draw_rect(r, Color(col, 0.94))
		Look.write(self, s, Look.big, Vector2(mid.x, r.position.y + 48.0 * s), words, 50, ink, 1, 0.0)
		if k >= 0.0:
			Look.bar(self, s, Rect2(r.position.x, r.end.y + 6.0 * s, wide, 9.0 * s), clampf(k, 0.0, 1.0), Look.PAPER)
