class_name HordeView
extends Node3D
## How the horde looks: walking, swinging, flying through the air, coming apart. Everybody runs this for themselves.

const FAR_FROM := 48.0
const MAX_BITS := 150
const MAX_BODIES := 64
const S := Foe.S

## One torn-off part.
class Bit:
	var model: CrowdModel
	var part := 0
	var size := 1.0
	var row := 0.0
	var joint := Vector3.ZERO
	var pos := Vector3.ZERO
	var vel := Vector3.ZERO
	var rot := Quaternion.IDENTITY
	var axis := Vector3.RIGHT
	var spin := 0.0
	var t := 0.0
	var life := 6.0
	var tint := 0.0
	var wet := true
	var still := false

## Somebody who is mostly in one piece but not getting up.
class Body:
	var model: CrowdModel
	var size := 1.0
	var pos := Vector3.ZERO
	var vel := Vector3.ZERO
	var yaw := 0.0
	var rot := Quaternion.IDENTITY
	var axis := Vector3.RIGHT
	var spin := 0.0
	var tumble := false
	var t := 0.0
	var row_t := 0.0
	var gone := 0
	var joint := Vector3.ZERO
	var tint := 0.0
	var wet := true
	var tilt := Quaternion.IDENTITY
	var bled := false

var horde: Horde
var bits: Array[Bit] = []
var bodies: Array[Body] = []
var models: Dictionary[String, CrowdModel] = {}
var scenes: Dictionary[String, PackedScene] = {}
var _moan := 0.0


func clear() -> void:
	bits.clear()
	bodies.clear()


## Picks the looks for a new enemy.
func dress(f: Foe) -> void:
	var names := f.def.models
	var pick := ""
	for k in names.size():
		var n := names[(f.id + k) % names.size()]
		if CrowdModel.exists(n):
			pick = n
			break
	if pick != "":
		if not models.has(pick):
			var m := CrowdModel.fetch(pick)
			models[pick] = m
			add_child(m.near)
			add_child(m.far)
			m.mat.set_shader_parameter("gut", {"flesh": Color(0.33, 0.012, 0.008), "slime": Color(0.12, 0.3, 0.03), "bug": Color(0.32, 0.3, 0.06),
				"plastic": Color(0.10, 0.22, 0.06), "bone": Color(0.4, 0.34, 0.24)}.get(f.def.stuff, Color(0.33, 0.012, 0.008)))
		f.model = models[pick]
		return
	for n in names:
		f.node = MachineModel.make(n)
		if f.node:
			add_child(f.node)
			f.node.scale = Vector3.ONE * f.size
			return


## Fetches a look before anybody turns up in it.
static func learn(model: String) -> void:
	if CrowdModel.exists(model):
		CrowdModel.fetch(model)
	elif MachineModel.exists(model):
		MachineModel.make(model).free()


static func has_look(d: Content.EnemyDef) -> bool:
	for n in d.models:
		if CrowdModel.exists(n) or MachineModel.exists(n):
			return true
	return false


func _gore() -> int:
	return Settings.num("access/gore")


# --- Moments ---------------------------------------------------------------------------------------------------------------

func windup(f: Foe, secs: float) -> void:
	f.act = &"attack"
	if f.model and f.def.brain in ["shoot", "shield"] and f.model.anims.has(&"aim"):
		f.act = &"aim"
	elif f.model and f.def.brain in ["lob", "spit"] and f.model.anims.has(&"throw"):
		f.act = &"throw"
	f.anim = f.act
	f.anim_t = 0.0
	f.from_row = f.row
	f.mix = 1.0
	f.struck = false
	# When the time is up the blow lands or the stick leaves the hand.
	f.rate = 1.0 if f.act == &"aim" else _moment(f) / maxf(secs, 0.08)
	match f.def.brain:
		"boom":
			Sfx.at("bloater_gurgle", f.show)
		"shoot", "shield":
			Game.vfx.glint(f.centre() + Vector3(0, f.top() * 0.2, 0))
		"lob":
			Sfx.at("dynamite_fuse", f.show)
		_:
			if randf() < 0.45:
				Sfx.at({"flesh": "zombie_attack", "slime": "alien_chatter", "bug": "insect_screech"}.get(f.def.stuff, "zombie_attack"), f.show)


## Seconds into its attack at which it counts.
static func _moment(f: Foe) -> float:
	if f.model == null:
		return 0.5
	return f.model.events.get(f.act, f.model.anim(f.act).z * 0.5)


func fired(f: Foe, from: Vector3, dir: Vector3, kind: int) -> void:
	if f.act == &"aim" or f.act == &"shoot":
		f.act = &"shoot"
		f.anim_t = 0.0
		f.from_row = f.row
		f.mix = 0.5
	else:
		f.anim_t = maxf(f.anim_t, _moment(f))
	f.anim = f.act
	f.rate = 1.0
	if f.node is MachineModel:
		from = (f.node as MachineModel).muzzle(from)
	if kind == Horde.KIND_PLASMA:
		Game.vfx.flash(from, dir, 0.7, Color(0.3, 1.0, 0.4))
		Sfx.at("alien_shot", from)
	else:
		Game.vfx.flash(from, dir, 0.8, Color(1.0, 0.7, 0.35))
		Sfx.at("sheriff_shot" if kind == Horde.KIND_PELLETS else "rifle_shot", from)


func threw(f: Foe) -> void:
	f.anim = f.act
	f.anim_t = _moment(f)
	f.rate = 1.0


func landed_blow(f: Foe, c: Car) -> void:
	Sfx.at("crash_light", c.global_position)
	Game.vfx.sparks(f.show.lerp(c.global_position, 0.7) + Vector3.UP * 0.8, (f.show - c.global_position).normalized(), 5)


func clang(f: Foe, dir: Vector3) -> void:
	var p := f.show + Vector3(-sin(f.show_yaw), 0, -cos(f.show_yaw)) * f.radius() + Vector3(0, f.top() * 0.55, 0)
	Game.vfx.sparks(p, -dir, 7)
	Sfx.at("ricochet", p)


func rammed(f: Foe, c: Car, closing: float, killed: bool) -> void:
	var p := f.centre().lerp(c.global_position + Vector3.UP * 0.7, 0.4)
	var mine := c.slot == Net.my_slot
	Sfx.at("roadkill_thump", p, clampf((closing - 25.0) * 0.12, -5.0, 3.0))
	if f.def.stuff == "metal":
		Game.vfx.sparks(p, c.linear_velocity.normalized(), 14)
		Sfx.at("crash_heavy", p)
	elif _gore() > 0:
		Game.vfx.blood(p, c.linear_velocity * 0.35 + Vector3.UP * 3.0, 12 if killed else 5, f.def.stuff)
	if killed and Game.cars.visuals.has(c.slot):
		Game.cars.visuals[c.slot].splash(0.10 if f.def.stuff != "metal" and _gore() > 0 else 0.0)
	if mine:
		Game.cam.shake(clampf(closing * 0.006, 0.08, 0.34))
		Inputs.rumble(0.3, clampf(closing * 0.02, 0.2, 0.9), 0.14)


## `power`: how hard. Above 20 or so there is not much left to bury.
func death(f: Foe, flags: int, dir: Vector3, power: float) -> void:
	var at := f.show
	var mid := f.centre()
	var gore := _gore()
	if f.node:
		_scrap(f, dir, power)
		return
	if f.model == null:
		return
	var frozen := f.frost > 0.0 or flags & Foe.FREEZE != 0
	var burnt := f.burn > 0.0 and flags & Foe.DOT != 0
	var burst := (power >= 19.0 or frozen) and (flags & (Foe.RAM | Foe.BLAST | Foe.EXECUTE) != 0 or frozen) or f.def.brain == "boom"
	var wet := gore > 0 and not frozen
	var tint := 0.9 if frozen else (1.6 if burnt else 0.0)
	var fling := dir * minf(power * 0.55, 24.0) + Vector3.UP * minf(2.0 + power * 0.16, 9.0)
	var idle := {"flesh": "zombie_death", "slime": "alien_death", "bug": "insect_squash", "plastic": "toy_soldier_shout"}
	Sfx.at(idle.get(f.def.stuff, "zombie_death"), mid)
	if frozen:
		Sfx.at("shatter_ice", mid)
		Game.vfx.ice(mid, 14)
	elif burst:
		Sfx.at("gib_splat", mid)
		if randf() < 0.5:
			Sfx.at("bone_crunch", mid)
	if wet:
		Game.vfx.blood(mid, fling * 0.45, 26 if burst else 9, f.def.stuff)
		Game.arena.stain(at, (2.6 if burst else 1.5) * f.size, dir if power > 9.0 else Vector3.ZERO, f.def.stuff)
	if burst and (gore > 0 or frozen):
		var few := gore == 1 and not frozen
		for p in 6:
			if few and p > 1:
				break
			_tear(f, p, fling, tint, wet)
		if wet and not few:
			Game.vfx.chunks("meat" if f.def.stuff == "flesh" else "slime", mid, fling, 5)
		return
	var b := Body.new()
	b.model = f.model
	b.size = f.size
	b.pos = at
	b.yaw = f.show_yaw
	b.vel = fling * (0.75 if flags & (Foe.RAM | Foe.BLAST) else 0.32)
	b.tint = tint
	b.wet = wet
	if power > 6.5 and flags & (Foe.RAM | Foe.BLAST):
		b.tumble = true
		b.axis = Vector3.UP.cross(dir).normalized() if absf(dir.y) < 0.95 else Vector3.RIGHT
		b.axis = (b.axis + Vector3(randf_range(-0.6, 0.6), randf_range(-0.6, 0.6), randf_range(-0.6, 0.6))).normalized()
		b.spin = randf_range(4.0, 9.0) * (1.0 if randf() < 0.8 else -1.0)
		b.pos = mid
		b.vel.y = maxf(b.vel.y, 4.0)
		b.rot = Quaternion(Basis(Vector3.UP, f.show_yaw)) * Quaternion(Vector3.RIGHT, PI * 0.5)
	else:
		# Knocked over backwards: turn so that falling back means falling away from what hit it.
		if dir.length() > 0.3 and power > 1.5:
			b.yaw = atan2(dir.x, dir.z)
	if gore == 2 and not burnt:
		if flags & Foe.CRIT and randf() < 0.75:
			b.gone |= 2
			_tear(f, 1, fling + Vector3.UP * 4.0, tint, wet)
			Game.vfx.blood(mid + Vector3.UP * f.top() * 0.35, Vector3.UP * 5.0, 10, f.def.stuff)
			Sfx.at("gib_splat", mid)
		elif power > 5.0:
			for p in range(1, 6):
				if randf() < 0.22:
					b.gone |= 1 << p
					_tear(f, p, fling, tint, wet)
	b.joint = f.model.joint(0, _last_row(f.model, &"death_back"))
	bodies.append(b)
	if bodies.size() > MAX_BODIES:
		bodies.pop_front()


func _last_row(m: CrowdModel, a: StringName) -> float:
	var v := m.anim(a)
	return v.x + v.y


func _tear(f: Foe, part: int, fling: Vector3, tint: float, wet: bool) -> void:
	var b := Bit.new()
	b.model = f.model
	b.part = part
	b.size = f.size
	b.row = f.row
	b.joint = f.model.joint(part, f.row)
	b.rot = Quaternion(Vector3.UP, f.show_yaw)
	b.pos = f.show + b.rot * b.joint * f.size
	b.vel = fling * randf_range(0.55, 1.15) + Vector3(randf_range(-1, 1), randf_range(0.2, 1.3), randf_range(-1, 1)) * (4.5 if part > 0 else 2.0)
	b.axis = Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized()
	b.spin = randf_range(5.0, 17.0)
	b.life = randf_range(5.0, 8.0)
	b.tint = tint
	b.wet = wet
	bits.append(b)
	if bits.size() > MAX_BITS:
		bits.pop_front()


func _scrap(f: Foe, dir: Vector3, power: float) -> void:
	Game.vfx.explosion(f.centre(), 2.2 + f.radius(), true)
	Game.vfx.chunks("metal", f.centre(), dir * power * 0.4 + Vector3.UP * 6.0, 10)
	Sfx.at("explosion_medium" if f.def.mass > 0.5 else "explosion_small", f.centre())


# --- Every frame --------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	if horde.data == null:
		return
	var host := multiplayer.is_server()
	var now := Net.now()
	var cam := get_viewport().get_camera_3d()
	var eye := cam.global_position if cam else Vector3.ZERO
	var look := -cam.global_basis.z if cam else Vector3.FORWARD
	for m: CrowdModel in models.values():
		m.begin()
	for f: Foe in horde.list:
		if host:
			var k := 1.0 - exp(-22.0 * dt)
			f.show = f.show.lerp(f.pos + f.vel * clampf(now - f.thought, 0.0, 0.12), k)
			f.show_yaw = lerp_angle(f.show_yaw, f.yaw, k)
		else:
			_replay(f, now - Horde.LATE, dt)
		if f.doomed > 0.0:
			f.doomed -= dt
			if f.doomed <= 0.0:
				f.hp = maxf(f.hp, 1.0)
			continue
		_animate(f, dt, eye, look)
	if not host:
		for i in range(horde.list.size() - 1, -1, -1):
			var f := horde.list[i]
			if now - f.seen > 1.2 and f.seen > 0.0:
				horde._drop(f)
	_run_bodies(dt, eye, look)
	_run_bits(dt, eye, look)
	for m: CrowdModel in models.values():
		m.finish()
	_moan -= dt
	if _moan < 0.0 and not horde.list.is_empty():
		_moan = randf_range(0.25, 0.8)
		var f: Foe = horde.list.pick_random()
		if f.show.distance_squared_to(eye) < 1600.0 and f.model:
			match f.def.stuff:
				"flesh":
					Sfx.at("sprinter_scream" if f.def.brain == "run" and randf() < 0.4 else "zombie_idle", f.centre())
				"slime":
					Sfx.at("alien_chatter", f.centre())
				"plastic":
					Sfx.at("toy_soldier_shout", f.centre())


func _replay(f: Foe, t: float, dt: float) -> void:
	var n := f.snaps.size()
	if n == 0:
		return
	var a := f.snaps[0]
	var b := f.snaps[n - 1]
	for i in range(n - 1, 0, -1):
		if f.snaps[i - 1][0] <= t:
			a = f.snaps[i - 1]
			b = f.snaps[i]
			break
	var span := maxf(b[0] - a[0], 0.001)
	var k := clampf((t - a[0]) / span, 0.0, 1.35)
	var pa := Vector3(a[1], a[2], a[3])
	var pb := Vector3(b[1], b[2], b[3])
	f.t += dt
	if pa.distance_squared_to(pb) > 100.0:
		f.show = pb
		return
	f.show = pa.lerp(pb, k)
	f.vel = (pb - pa) / span
	f.show_yaw = lerp_angle(a[4], b[4], minf(k, 1.0))


func _animate(f: Foe, dt: float, eye: Vector3, look: Vector3) -> void:
	f.flash = maxf(0.0, f.flash - dt * 7.0)
	if f.node:
		(f.node as MachineModel).pose(f, horde.data, dt)
		return
	var m := f.model
	if m == null:
		return
	var sp := Vector2(f.vel.x, f.vel.z).length()
	var want := f.anim
	var hold := f.frost > 0.0
	match f.state:
		S.WINDUP, S.STRIKE:
			want = f.act
		S.THROWN, S.DOWN:
			want = &"hit"
		S.LEAP:
			want = &"jump" if m.anims.has(&"jump") else &"run"
		_:
			if f.anim == f.act and f.act != &"aim" and f.anim_t < m.anim(f.act).z * 0.92 and f.t < 0.6:
				want = f.act
			elif sp > 0.5:
				want = &"run" if sp > 6.5 and m.anims.has(&"run") else &"walk"
			else:
				want = &"idle"
	if want != f.anim:
		f.from_row = f.row
		f.mix = 1.0
		f.anim = want
		if want == f.act or want == &"hit":
			f.anim_t = 0.0
	var a := m.anim(want)
	if want == &"walk" or want == &"run":
		f.rate = clampf(sp / ((1.5 if want == &"walk" else 5.0) * f.size), 0.5, 3.1) * (a.z if a.z > 0.0 else 1.0) / maxf(a.z, 0.1)
	elif want == &"idle" or want == &"hit":
		f.rate = 1.0
	if not hold:
		f.anim_t += dt * f.rate
	f.mix = maxf(0.0, f.mix - dt * 7.0)
	var loop := want == &"walk" or want == &"run" or want == &"idle" or want == &"aim"
	var ph := fposmod(f.anim_t / a.z, 1.0) if loop else clampf(f.anim_t / a.z, 0.0, 1.0)
	f.row = a.x + ph * a.y

	var to := f.show - eye
	var d := to.length()
	if d > 270.0 or (d > 34.0 and to.dot(look) < 0.0):
		return
	var b := Basis(Vector3.UP, f.show_yaw)
	var p := f.show
	if f.state == S.RISE and not f.def.flies:
		var k := clampf(f.t / Horde.RISE_SECS, 0.0, 1.0)
		p.y -= f.top() * (1.0 - k) * 1.05
		b = b * Basis(Vector3.RIGHT, (1.0 - k) * -0.35)
		if randf() < dt * 22.0:
			Game.vfx.dirt(Vector3(f.show.x, horde.data.height(f.show.x, f.show.z) + 0.1, f.show.z), Vector3.UP * 3.0, 2)
	elif f.state == S.THROWN or f.state == S.DOWN:
		var lean := clampf(f.t * 5.0, 0.0, 1.0) if f.state == S.THROWN else clampf(1.0 - f.t / 0.75, 0.0, 1.0)
		var roll := f.t * 7.0 if f.state == S.THROWN and f.t < 1.0 else 1.4
		b = b * Basis(Vector3.RIGHT, roll * lean)
		p.y += sin(lean * PI * 0.5) * 0.5 * f.size
	elif f.stun > 0.0:
		b = b * Basis(Vector3.FORWARD, sin(Net.now() * 21.0 + f.id) * 0.10)
	if f.def.brain == "boom" and f.state == S.WINDUP:
		b = b.scaled(Vector3.ONE * (1.0 + 0.22 * clampf(f.t / f.def.windup, 0.0, 1.0) + sin(f.t * 60.0) * 0.02))
	var hurt := clampf(1.0 - f.hp / maxf(f.max_hp, 1.0), 0.0, 1.0)
	var heat := 0.0
	if f.burn > 0.0:
		heat = 1.45
		if randf() < dt * 9.0 and d < 80.0:
			Game.vfx.flame(f.centre(), 0.5 * f.size)
	elif f.frost > 0.0:
		heat = 0.95
	if f.elite and not f.def.elite and randf() < dt * 5.0 and d < 70.0:
		Game.vfx.ember(f.centre(), Color(1.0, 0.35, 0.1))
	m.add(Transform3D(b.scaled(Vector3.ONE * f.size), p), Color(1.0, f.flash, heat, hurt + (4.0 if f.state == S.DOWN else (2.0 if f.elite else 0.0))), Color(f.row, f.from_row, f.mix, f.gone), d > FAR_FROM)


func _run_bodies(dt: float, eye: Vector3, look: Vector3) -> void:
	var data := horde.data
	for i in range(bodies.size() - 1, -1, -1):
		var b := bodies[i]
		b.t += dt
		if b.t > 16.0 or (b.t > 7.0 and bodies.size() > MAX_BODIES * 0.7):
			b.pos.y -= dt * 0.35
			if b.t > 18.5:
				bodies.remove_at(i)
				continue
		var g := data.height(b.pos.x, b.pos.z)
		var a := b.model.anim(&"death_back")
		var row := a.x + a.y
		var xf: Transform3D
		if b.tumble:
			b.vel.y -= 22.0 * dt
			b.pos += b.vel * dt
			b.rot = (Quaternion(b.axis, b.spin * dt) * b.rot).normalized()
			if b.pos.y < g + 0.28 and b.vel.y < 0.0:
				b.pos.y = g + 0.28
				if b.vel.length() > 7.0:
					b.vel = Vector3(b.vel.x * 0.6, -b.vel.y * 0.32, b.vel.z * 0.6)
					b.spin *= 0.7
					if b.wet and not b.bled:
						b.bled = true
						Game.arena.stain(b.pos, 1.3, b.vel, "flesh")
					Sfx.at("body_fall", b.pos, -8.0)
				else:
					# Comes to rest on its back, lined up with the slope.
					b.tumble = false
					b.row_t = 99.0
					var fwd := b.rot * Vector3.UP
					b.yaw = atan2(fwd.x, fwd.z)
					b.pos.y = g
					b.vel *= 0.5
					if b.wet:
						Game.arena.stain(b.pos, 1.6, Vector3.ZERO, "flesh")
			xf = Transform3D(Basis(b.rot).scaled(Vector3.ONE * b.size), b.pos) * Transform3D(Basis.IDENTITY, -b.joint)
		else:
			b.row_t += dt * 1.25
			row = a.x + clampf(b.row_t / a.z, 0.0, 1.0) * a.y
			b.vel = b.vel.move_toward(Vector3.ZERO, 14.0 * dt)
			b.pos.x += b.vel.x * dt
			b.pos.z += b.vel.z * dt
			if b.t < 7.0:
				b.pos.y = g
			var n := data.normal(b.pos.x, b.pos.z)
			var want := Quaternion(Vector3.UP, n) if n.y < 0.999 else Quaternion.IDENTITY
			b.tilt = b.tilt.slerp(want, 1.0 - exp(-6.0 * dt))
			xf = Transform3D(Basis(b.tilt) * Basis(Vector3.UP, b.yaw).scaled(Vector3.ONE * b.size), b.pos)
		var to := b.pos - eye
		var d := to.length()
		if d > 160.0 or (d > 20.0 and to.dot(look) < 0.0):
			continue
		b.model.add(xf, Color(1.0, 0.0, b.tint, 4.42 if b.wet else 4.15), Color(row, 0.0, 0.0, b.gone), d > 34.0)


func _run_bits(dt: float, eye: Vector3, look: Vector3) -> void:
	var data := horde.data
	for i in range(bits.size() - 1, -1, -1):
		var b := bits[i]
		b.t += dt
		if b.t > b.life:
			bits.remove_at(i)
			continue
		var g := data.height(b.pos.x, b.pos.z) + 0.10
		if not b.still:
			b.vel.y -= 22.0 * dt
			b.pos += b.vel * dt
			b.rot = (Quaternion(b.axis, b.spin * dt) * b.rot).normalized()
			if b.wet and randf() < dt * 14.0:
				Game.vfx.drip(b.pos, b.vel * 0.3)
			if b.pos.y < g:
				b.pos.y = g
				if absf(b.vel.y) > 3.0:
					if b.wet and randf() < 0.6:
						Game.arena.stain(b.pos, 0.7, b.vel, "flesh")
					b.vel = Vector3(b.vel.x * 0.55, -b.vel.y * 0.34, b.vel.z * 0.55)
					b.spin *= 0.6
				else:
					b.vel = Vector3(b.vel.x * 0.8, 0.0, b.vel.z * 0.8)
					b.spin *= 0.8
					if b.vel.length_squared() < 0.3:
						b.still = true
		elif b.t > b.life - 1.0:
			b.pos.y -= dt * 0.4
		var to := b.pos - eye
		var d := to.length()
		if d > 90.0 or to.dot(look) < -2.0:
			continue
		var xf := Transform3D(Basis(b.rot).scaled(Vector3.ONE * b.size), b.pos) * Transform3D(Basis.IDENTITY, -b.joint)
		b.model.add(xf, Color(1.0, 0.0, b.tint, 4.55 if b.wet else 4.2), Color(b.row, 0.0, 0.0, 64 + b.part), false)
