class_name SkyFinger
extends Node3D
## A finger from above. Then two. Then the whole hand. Every machine shows it; the shooter's machine decides who was under it.

const HIGH := 85.0
const DIVE := 0.18                 ## Seconds for the last stretch down.
const PRESS := 0.26
const LEAVE := 0.6
const SIZE := 1.15
const UNDER := 0.7                 ## Whoever is right under it gets this share on top of what everybody around gets.
const HAND := 1.35                 ## The whole hand hits this much harder.

var at := Vector3.ZERO
var secs := 0.62
var radius := 6.5
var dmg := 0.0
var knock := 18.0
var flags := 0
var slot := -1
var mine := false
var hand := false
var foe: Foe
var _t := 0.0
var _down := false
var _body := MeshInstance3D.new()
var _shade := Decal.new()
static var _dark: GradientTexture2D


static func poke(p: Vector3, r: float, damage: float, push: float, c: Car, f: Foe, after: float, whole: bool, dir: Vector3, more := 0) -> void:
	var s := SkyFinger.new()
	s.at = p
	s.radius = r
	s.dmg = damage
	s.knock = push
	s.flags = more
	s.slot = c.slot
	s.mine = c.mine
	s.foe = f
	s.secs = after
	s.hand = whole and Game.shots.models.has("hand_flat")
	Game.shots.add_child(s)
	s.global_position = p
	# The arm belongs to somebody standing behind the shooter.
	s.rotation = Vector3(0.0, atan2(-dir.x, -dir.z), 0.0)
	if s.hand:
		# Straight from behind, the forearm hides everything it belongs to.
		s.rotation.y += 1.15 if sin(p.x * 3.1 + p.z) > 0.0 else -1.15
	s._body.rotation = Vector3(sin(p.x * 1.7) * 0.10 + 0.08, 0.0, sin(p.z * 2.3) * 0.14)


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var m := "hand_flat" if hand else "hand_point"
	if not Game.shots.models.has(m):
		m = "finger"
	_body.mesh = Game.shots.models.get(m)
	# The old finger is built around its middle, the hands stand on their lowest point.
	_body.position.y = HIGH
	_body.scale = Vector3.ONE * SIZE * (1.35 if m == "finger" else 1.0)
	_body.visible = false
	_body.extra_cull_margin = 40.0
	add_child(_body)
	if _dark == null:
		var g := Gradient.new()
		g.set_color(0, Color(0, 0, 0, 0.85))
		g.set_color(1, Color(0, 0, 0, 0.0))
		_dark = GradientTexture2D.new()
		_dark.gradient = g
		_dark.fill = GradientTexture2D.FILL_RADIAL
		_dark.fill_from = Vector2(0.5, 0.5)
		_dark.fill_to = Vector2(0.98, 0.5)
		_dark.width = 128
		_dark.height = 128
	_shade.texture_albedo = _dark
	_shade.size = Vector3(1, 8, 1)
	_shade.cull_mask = 1
	add_child(_shade)
	Game.vfx.warn(at, radius, secs, Color(1.0, 0.85, 0.45))
	Sfx.at("finger_descend", at, 1.0, 1.05 / maxf(secs, 0.3))


func _process(dt: float) -> void:
	_t += dt
	if foe and foe.alive and not foe.boss and _t < secs - DIVE:
		# It can still correct itself a little on the way.
		var want := foe.show + foe.vel * (secs - _t)
		want.y = Game.ground(want)
		if want.distance_to(at) < 7.0:
			at = at.move_toward(want, 9.0 * dt)
			global_position = at
	var k := clampf(_t / secs, 0.0, 1.0)
	var foot := _foot()
	if _t < secs:
		var d := clampf((_t - (secs - DIVE)) / DIVE, 0.0, 1.0)
		_body.visible = d > 0.0
		_body.position.y = foot + HIGH * (1.0 - d * d)
		_shade.size = Vector3(1.0, 1.0, 1.0) * lerpf(2.0, 7.0 if not hand else 13.0, k)
		_shade.size.y = 8.0
		_shade.modulate.a = k * 0.9
	else:
		if not _down:
			_down = true
			_land()
		var since := _t - secs
		if since < PRESS:
			_body.position.y = foot - 0.35 * sin(minf(since / PRESS, 1.0) * PI * 0.5)
		else:
			var u := (since - PRESS) / LEAVE
			_body.position.y = foot - 0.35 + HIGH * u * u
			_shade.modulate.a = clampf(0.9 - u * 1.6, 0.0, 1.0)
			if u >= 1.0:
				queue_free()


func _foot() -> float:
	return 3.0 * SIZE * 1.35 if _body.mesh == Game.shots.models.get("finger") else 0.0


func _land() -> void:
	var p := at
	Sfx.at("finger_squash", p, 3.0)
	Sfx.at("slam_impact", p)
	Game.vfx.explosion(p, minf(radius * 0.62, 8.0), false, true)
	Game.vfx.shock(p, radius * 1.2, Color(1.0, 0.86, 0.62), 0.5)
	Game.vfx.chunks("rock", p, Vector3.UP * 7.0, 12)
	Game.cam.shake(0.9 if hand else 0.65, p)
	for c: Car in Game.cars.all.values():
		# Nobody at this table squashes a friend's car. It does hop, though.
		var gap := Horde.car_gap(c, p)
		if c.mine and c.alive and gap < radius * 0.6:
			var out := c.global_position - p
			out.y = 0.0
			c.shove((Vector3.UP * 5.5 + out.normalized() * 5.0) * sqrt(c.def.mass))
	if not mine:
		return
	for f in Game.horde.near(p, 5.5 if hand else 2.2):
		Arsenal.strike(slot, f, dmg * UNDER, Foe.BLAST | Foe.PIERCE_SHIELD, Vector3.DOWN, 24.0)
	Game.shots.blast(p + Vector3.UP * 0.4, radius, dmg, knock, slot, Foe.LIFT | flags)
