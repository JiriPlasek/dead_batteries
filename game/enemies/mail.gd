class_name Mail
extends Node3D
## Letters from the Landlord. They flutter down round people, lie there and glow, and whoever drives over one has read it.
## Every machine watches for itself who does, and settles what it does to its own cars.

const SHEET := "res://assets/characters/machines/eviction_notice.glb"
const LIES := 7.5                      ## Seconds until it goes off by itself.
const NEAR := 2.3
const BANG := 3.6

class Letter:
	var node: MeshInstance3D
	var from := Vector3.ZERO
	var to := Vector3.ZERO
	var n := Vector3.UP
	var t0 := 0.0                      ## Leaves then...
	var t1 := 0.0                      ## ...and lies there from then on.
	var side := Vector3.RIGHT
	var turn := 0.0
	var down := false

var letters: Array[Letter] = []
var _mesh: Mesh
var _look: Material
var _storm: AudioStreamPlayer3D        ## All that paper in the air.


func _init() -> void:
	name = "Mail"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


func _ready() -> void:
	if ResourceLoader.exists(SHEET):
		var root := (load(SHEET) as PackedScene).instantiate()
		var mi := root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
		_mesh = mi.mesh
		root.free()
	else:
		var q := PlaneMesh.new()
		q.size = Vector2(1.5, 2.1)
		_mesh = q


static func sheet() -> Node:
	return (load(SHEET) as PackedScene).instantiate() if ResourceLoader.exists(SHEET) else Node3D.new()


## One more, from there to there. Everybody posts the same ones.
func post(from: Vector3, to: Vector3, n: Vector3, t0: float, secs: float) -> void:
	var l := Letter.new()
	l.from = from
	l.to = to
	l.n = n
	l.t0 = t0
	l.t1 = t0 + secs
	l.turn = randf() * TAU
	l.side = Vector3.RIGHT.rotated(Vector3.UP, randf() * TAU)
	l.node = MeshInstance3D.new()
	l.node.mesh = _mesh
	l.node.layers = 2
	l.node.visible = false
	add_child(l.node)
	letters.append(l)
	if _storm == null:
		_storm = Sfx.loop3d("paper_storm", self, 0.0)
		_storm.position = from


func clear() -> void:
	for l in letters:
		l.node.queue_free()
	letters.clear()
	_hush()


func _hush() -> void:
	if _storm:
		_storm.queue_free()
		_storm = null


## Which way out of the post somebody is, for people who drive themselves.
func away_from(p: Vector3) -> Vector2:
	var out := Vector2.ZERO
	for l in letters:
		if l.down:
			var d := Vector2(p.x - l.to.x, p.z - l.to.z)
			if d.length() < 6.5:
				out += d.normalized() * (7.0 - d.length())
	return out.normalized() if out.length() > 0.5 else Vector2.ZERO


func _process(_dt: float) -> void:
	if letters.is_empty():
		_hush()
		return
	var now := Net.now()
	var mid := Vector3.ZERO
	var flying := 0
	for i in range(letters.size() - 1, -1, -1):
		var l := letters[i]
		if now < l.t0:
			continue
		l.node.visible = true
		if now < l.t1:
			_flutter(l, (now - l.t0) / (l.t1 - l.t0), now)
			mid += l.node.global_position
			flying += 1
			continue
		if not l.down:
			l.down = true
			l.node.global_transform = Transform3D(Basis(Quaternion(Vector3.UP, l.n)) * Basis(Vector3.UP, l.turn), l.to + l.n * 0.07)
			Game.vfx.dust(l.to, Vector3.UP, 0.9, 0.4, 0.4)
			Sfx.at("paper_shot", l.to, -14.0, 0.7)
		var left := l.t1 + LIES - now
		if left <= 0.0 or _trodden(l):
			_bang(l)
			letters.remove_at(i)
			continue
		# The last second it is in a hurry.
		var beat := 7.0 if left > 1.2 else 24.0
		var k := 0.5 + 0.5 * sin(now * beat + i)
		if Engine.get_process_frames() % 3 == i % 3:
			Game.trails.leave(l.to + Vector3.UP * 0.25, l.to + Vector3.UP * 0.26, 1.7 + k, 1.7 + k, Color(1.0, 0.13, 0.04, 0.0) * (0.25 + 0.55 * k), 0.09)
	if _storm:
		if flying > 0:
			_storm.global_position = mid / flying
		Sfx.level(_storm, minf(flying / 6.0, 1.0), 1.0)


## Sheets of paper take their time, and never the straight way.
func _flutter(l: Letter, k: float, now: float) -> void:
	var fall := k * k * (3.0 - 2.0 * k)
	var p := l.from.lerp(l.to, fall)
	p += (l.side * sin(k * 15.0 + l.turn) * 3.2 + l.side.cross(Vector3.UP) * cos(k * 11.0 + l.turn) * 2.0) * sin(PI * k)
	p.y += sin(PI * k) * 2.5
	var tilt := Basis(l.side, sin(k * 15.0 + l.turn) * 1.1) * Basis(Vector3.UP, now * 2.2 + l.turn)
	l.node.global_transform = Transform3D(tilt.slerp(Basis(Vector3.UP, l.turn), smoothstep(0.85, 1.0, k)), p)


func _trodden(l: Letter) -> bool:
	for c: Car in Game.cars.all.values():
		if c.alive and absf(c.global_position.y - l.to.y) < 1.6 and Vector2(c.global_position.x - l.to.x, c.global_position.z - l.to.z).length() < NEAR:
			return true
	return false


func _bang(l: Letter) -> void:
	l.node.queue_free()
	Game.vfx.explosion(l.to + Vector3.UP * 0.3, BANG)
	Sfx.at("paper_burst", l.to)
	if Game.boss:
		Game.boss.squash(l.to, BANG, 22.0, 9.0, 8.0, "letter")
