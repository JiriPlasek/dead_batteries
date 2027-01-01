class_name ToyBodies
extends RefCounted
## What is left of a plastic soldier: a stiff thing that tips over, flies, clatters across the floor on its corners and comes
## to rest wherever it can lie. Or a puddle. Every machine throws its own.

const MOST := 36
const MASS_AT := Vector3(0.0, 0.8, 0.0)       ## The stand is thick: they balance low.
const HEAVE := 0.42                    ## How hard it is to turn one, for its size.
const SPRING := 0.42                   ## How much of a knock it gives back...
const GRIP := 0.45                     ## ...and how much the floor holds it.
const LIES := 13.0                     ## Seconds before the floor takes it back.
const MELTS := 1.5                     ## Seconds from standing to puddle.
const GOES_OUT := Vector2(2.6, 4.6)    ## From when until when it stops burning.

class Toy:
	var model: CrowdModel
	var row := 0.0
	var size := 1.0
	var pos := Vector3.ZERO              ## Where its weight is.
	var rot := Quaternion.IDENTITY
	var vel := Vector3.ZERO
	var spin := Vector3.ZERO             ## Which way round, and how fast.
	var corners := PackedVector3Array()  ## What it can stand or lie on, seen from its weight.
	var t := 0.0
	var quiet := 0.0
	var still := false
	var heard := 0.0
	var soft := 0.0
	var id := 0
	var puddle := false
	var puff := 0.0
	var tint := 0.0

var all: Array[Toy] = []
var furthest := 0.0                    ## For tests: how far the last one that lay still had flown.
var _from: Dictionary[Toy, Vector3] = {}


func clear() -> void:
	all.clear()
	_from.clear()


## It has been hit by something and is never going to get up again.
func knock(f: Foe, flags: int, dir: Vector3, power: float, soft: float) -> void:
	var b := _make(f, soft)
	var up := Vector3.UP
	var hard := flags & (Foe.RAM | Foe.BLAST | Foe.HOME) != 0
	var side := up.cross(Vector3(dir.x, 0.0, dir.z)).normalized() if absf(dir.x) + absf(dir.z) > 0.01 else Vector3.RIGHT
	if hard and power > 5.0:
		# It weighs nothing.
		b.vel = Vector3(dir.x, 0.0, dir.z).normalized() * minf(power * 0.55, 24.0) * randf_range(0.8, 1.15) + up * minf(3.0 + power * 0.18, 9.0) * randf_range(0.75, 1.2)
		b.spin = side * randf_range(6.0, 15.0) + Vector3(randf_range(-4, 4), randf_range(-9, 9), randf_range(-4, 4))
	else:
		b.vel = f.vel * 0.6 + dir * minf(1.0 + power * 0.25, 4.0) + up * randf_range(0.5, 1.8)
		b.spin = side * randf_range(1.6, 3.4) + up * randf_range(-2.5, 2.5)
	if f.state == Foe.S.THROWN:
		b.vel = f.vel * 0.8 + dir * minf(power * 0.4, 14.0) + up * 2.0
		b.rot = f.hang.basis.get_rotation_quaternion()
	Sfx.at("plastic_break", b.pos, 1.0)
	if Settings.num("access/gore") > 0:
		Game.vfx.chunks("plastic", b.pos, b.vel * 0.4 + up * 2.0, 3)
	_keep(b)


## In pieces: they come off where they were stuck on.
func shatter(f: Foe, dir: Vector3, power: float) -> void:
	var fling := dir * minf(power * 0.6, 24.0) + Vector3.UP * minf(3.0 + power * 0.18, 10.0)
	Sfx.at("plastic_break", f.centre(), 3.0, 0.9)
	Game.vfx.chunks("plastic", f.centre(), fling * 0.6, 7)
	for part in 6:
		Game.horde.view._tear(f, part, fling, 0.9 if f.frost > 0.0 else 0.0, false)


## Down to the floor, and out over it.
func melt(f: Foe, soft: float) -> void:
	var b := _make(f, soft)
	b.puddle = true
	b.still = true
	b.pos = f.show
	b.vel = Vector3.ZERO
	b.tint = 1.35
	var own := Sfx.has("plastic_melt")
	Sfx.at("plastic_melt" if own else "plastic_break", f.centre(), 0.0 if own else -2.0, 1.0 if own else 0.75)
	_keep(b)


func _make(f: Foe, soft: float) -> Toy:
	var b := Toy.new()
	b.model = f.model
	b.row = f.row
	b.size = f.size
	b.soft = soft
	b.id = f.id
	b.rot = Quaternion(Vector3.UP, f.show_yaw)
	b.pos = f.show + b.rot * MASS_AT * f.size
	b.tint = 1.2 if f.burn > 0.0 else (0.9 if f.frost > 0.0 else 0.0)
	# Its two stands, its head, the end of what it carries, and its back: as it stands there at this moment.
	for k: String in ["LeftFoot", "RightFoot"]:
		var foot := f.model.limb(k, f.row)
		b.corners.append((Vector3(foot.x, maxf(foot.y - 0.05, 0.0), foot.z + 0.16) - MASS_AT) * f.size)
		b.corners.append((Vector3(foot.x, maxf(foot.y - 0.05, 0.0), foot.z - 0.16) - MASS_AT) * f.size)
	var head := f.model.limb("Head", f.row)
	b.corners.append((head + Vector3(0.0, 0.14, 0.0) - MASS_AT) * f.size)
	b.corners.append((head + Vector3(0.0, -0.2, 0.28) - MASS_AT) * f.size)
	var arm := f.model.limb("Weapon", f.row)
	var hand := f.model.limb("RightHand", f.row)
	b.corners.append((arm + (arm - hand).limit_length(0.5) - MASS_AT) * f.size)
	b.corners.append((f.model.limb("LeftLowerArm", f.row) - MASS_AT) * f.size)
	var chest := f.model.limb("UpperChest", f.row)
	b.corners.append((chest + Vector3(0.0, 0.0, 0.17) - MASS_AT) * f.size)
	b.corners.append((chest + Vector3(0.0, 0.0, -0.24) - MASS_AT) * f.size)
	return b


func _keep(b: Toy) -> void:
	_from[b] = b.pos
	all.append(b)
	if all.size() > MOST:
		_from.erase(all.pop_front())


## Everything, once a picture.
func run(data: MapData, dt: float, eye: Vector3, look: Vector3) -> void:
	for i in range(all.size() - 1, -1, -1):
		var b := all[i]
		b.t += dt
		b.heard = maxf(0.0, b.heard - dt)
		if b.t > LIES:
			b.pos.y -= dt * 0.3
			if b.t > LIES + (1.5 if b.puddle else 3.0):
				_from.erase(b)
				all.remove_at(i)
				continue
		elif not b.still:
			# Twice a picture, or a fast one goes through the floor before anybody notices.
			_move(b, data, minf(dt, 0.05) * 0.5)
			_move(b, data, minf(dt, 0.05) * 0.5)
		var to := b.pos - eye
		var d := to.length()
		if d > 160.0 or (d > 20.0 and to.dot(look) < 0.0):
			continue
		var xf: Transform3D
		if b.puddle:
			xf = _flow_away(b, data, dt)
		else:
			var r := Basis(b.rot)
			if b.soft > 0.0:
				r = sagged(r, b.soft, b.id)
			xf = Transform3D(r.scaled(Vector3.ONE * b.size), b.pos)
			xf.origin -= xf.basis * MASS_AT
		var heat := b.tint
		if heat > 1.0:
			heat = 1.0 + (heat - 1.0) * clampf((GOES_OUT.y - b.t) / (GOES_OUT.y - GOES_OUT.x), 0.0, 1.0)
			if heat < 1.02:
				heat = 0.0
		b.model.add(xf, Color(1.0, 0.0, heat, 4.0 + (lerpf(0.12, 0.99, minf(b.t / MELTS, 1.0)) if b.puddle else 0.12)), Color(b.row, 0.0, 0.0, 0.0), d > 34.0)


## A stiff body on its corners. All of its weight counts as if it sat in a ball: nobody can tell.
func _move(b: Toy, data: MapData, dt: float) -> void:
	b.vel.y -= 22.0 * dt
	var next := b.pos + b.vel * dt
	if data.is_blocked(next.x, next.z) and next.y < data.height(next.x, next.z) + 4.0 or not data.inside(next.x, next.z, 2.0):
		_clack(b, Vector2(b.vel.x, b.vel.z).length())
		b.vel.x *= -0.4
		b.vel.z *= -0.4
		b.spin = -b.spin * 0.7
		next = b.pos + b.vel * dt
	b.pos = next
	var w := b.spin.length()
	if w > 0.001:
		b.rot = (Quaternion(b.spin / w, w * dt) * b.rot).normalized()
	var deep := 0.0
	var touching := 0
	var heave := HEAVE * b.size * b.size
	for c in b.corners:
		var r := b.rot * c
		var p := b.pos + r
		var ground := data.height(p.x, p.z)
		if p.y > ground + 0.02:
			continue
		touching += 1
		deep = maxf(deep, ground - p.y)
		var at := b.vel + b.spin.cross(r)
		if at.y >= 0.0:
			continue
		if at.y < -2.5:
			_clack(b, -at.y)
		var arm := r.cross(Vector3.UP)
		var push := -at.y * (1.0 + (SPRING if at.y < -1.2 else 0.0)) / (1.0 + arm.length_squared() / heave)
		var slide := Vector3(at.x, 0.0, at.z)
		var v := slide.length()
		var hit := Vector3.UP * push
		if v > 0.01:
			var way := slide / v
			hit -= way * minf(GRIP * push, v / (1.0 + r.cross(way).length_squared() / heave))
		b.vel += hit
		b.spin += r.cross(hit) / heave
	b.pos.y += deep * 0.6
	if touching > 0:
		# The slower it is, the less it feels like going on rocking.
		var slow := b.vel.length_squared() < 0.5 and b.spin.length_squared() < 1.2
		b.spin *= 1.0 - (5.0 if slow else 1.1) * dt
		if touching >= 2 and slow:
			b.quiet += dt
			if b.quiet > (0.2 if touching > 2 else 0.6):
				b.still = true
				furthest = Vector2(b.pos.x - _from[b].x, b.pos.z - _from[b].z).length() if _from.has(b) else 0.0
		else:
			b.quiet = 0.0
	b.spin = b.spin.limit_length(26.0)


## Hard and hollow, on a wooden floor.
func _clack(b: Toy, speed: float) -> void:
	if b.heard > 0.0:
		return
	b.heard = 0.09
	var own := Sfx.has("plastic_clatter")
	Sfx.at("plastic_clatter" if own else "plastic_break", b.pos, clampf(-16.0 + speed * 0.9, -16.0, -3.0), randf_range(0.95, 1.15) if own else randf_range(1.25, 1.6))


func _flow_away(b: Toy, data: MapData, dt: float) -> Transform3D:
	var k := clampf(b.t / MELTS, 0.0, 1.0)
	var down := k * k * (3.0 - 2.0 * k)
	var high := lerpf(1.0 - b.soft * 0.55, 0.045, down)
	var broad := lerpf(1.0 + b.soft * 0.3, 1.5, down)
	var r := sagged(Basis(b.rot), b.soft * (1.0 - down), b.id, 0.0)
	var up := data.normal(b.pos.x, b.pos.z)
	r = r.scaled(Vector3(broad, high, broad) * b.size)
	if up.y < 0.999:
		r = Basis(Quaternion(Vector3.UP, up)) * r
	if b.t < 3.2:
		b.puff -= dt
		if b.puff < 0.0:
			b.puff = 0.07
			var some := Vector3(randf_range(-0.5, 0.5) * broad, 0.15 + 1.4 * high * randf(), randf_range(-0.5, 0.5) * broad)
			if randf() < 1.0 - b.t / 3.4:
				Game.vfx.flame(b.pos + some, 0.42 * b.size)
			Game.vfx.smoke(b.pos + some + Vector3.UP * 0.4, 0.55, 0.5, Color(0.035, 0.035, 0.04))
			if b.t < MELTS:
				Game.vfx.drip(b.pos + some + Vector3.UP * 0.3, Vector3.ZERO, "plastic")
	return Transform3D(r, b.pos + Vector3.UP * 0.015)


## How somebody stands who has been too warm: shorter, thicker, and not quite straight any more.
static func sagged(b: Basis, k: float, id: int, lean := 1.0) -> Basis:
	var a := id * 2.4
	var bent := Basis(Vector3(cos(a), 0.0, sin(a)), 0.42 * k * lean) * b
	return bent * Basis.from_scale(Vector3(1.0 + 0.3 * k, 1.0 - 0.55 * k, 1.0 + 0.3 * k))
