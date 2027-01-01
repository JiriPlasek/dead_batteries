class_name HordeView
extends Node3D
## How the horde looks: walking, swinging, flying through the air, coming apart. Everybody runs this for themselves.

const FAR_FROM := 48.0
const MAX_BITS := 150
const MAX_BODIES := 64
const MAX_WRECKS := 10
const LIES := 6.0                    ## Seconds a wreck stays where it fell.
const NEON := Color(0.35, 1.0, 0.25)
const LEGS := 3.7                    ## So many times faster than they were made legs may go.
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
	var xf: Transform3D            ## Where it came to lie.
	var stuff := "flesh"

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
	var tumbled := false                 ## Has come to rest: from now on it turns about its middle, not about where its feet were.
	var t := 0.0
	var row_t := 0.0
	var clip: StringName = &"death_back"
	var gone := 0
	var joint := Vector3.ZERO
	var tint := 0.0
	var wet := true
	var tilt := Quaternion.IDENTITY
	var bled := false
	var stuff := "flesh"

## A machine that has had enough. It comes down first and goes up afterwards.
class Wreck:
	var node: MachineModel
	var from := Vector3.ZERO
	var vel := Vector3.ZERO
	var rest := Basis.IDENTITY           ## How it is going to lie there.
	var axis := Vector3.RIGHT
	var turns := 0.0
	var secs := 1.0                      ## Until it hits the ground.
	var size := 1.0
	var big := 1.0
	var t := 0.0
	var down := false
	var puff := 0.0

var horde: Horde
var bits: Array[Bit] = []
var bodies: Array[Body] = []
var wrecks: Array[Wreck] = []
var models: Dictionary[String, CrowdModel] = {}
var scenes: Dictionary[String, PackedScene] = {}
var _moan := 0.0
var _lifts := 0                      ## How often somebody here has been told how to get out of a beam.
var _snarl := 0.0                     ## Seconds before the next one is heard making up his mind.
var _on_table := false


func clear() -> void:
	bits.clear()
	bodies.clear()
	for w in wrecks:
		w.node.queue_free()
	wrecks.clear()
	for c in get_children():
		if c is BaitModel or c is BaitModel.Pit or c is BaitModel.Lump:
			c.queue_free()


## Figures on a table, 64 times smaller. What digs is under the table top then.
func lay_on_table(on: bool) -> void:
	_on_table = on
	transform = Transform3D(Basis.from_scale(Vector3.ONE * Room.SCALE), Vector3(0, Room.TABLE_Y, 0)) if on else Transform3D.IDENTITY
	_hide_diggers()


func _hide_diggers() -> void:
	for c in get_children():
		if c is BaitModel or c is BaitModel.Pit or c is BaitModel.Lump:
			(c as Node3D).visible = not _on_table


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
			add_child(m.shade)
			m.mat.set_shader_parameter("gut", {"flesh": Color(0.33, 0.012, 0.008), "slime": Color(0.12, 0.3, 0.03), "bug": Color(0.22, 0.24, 0.13),
				"plastic": Color(0.10, 0.22, 0.06), "bone": Color(0.4, 0.34, 0.24)}.get(f.def.stuff, Color(0.33, 0.012, 0.008)))
			# On the visitors, and on those who caught something from them, the bright green shines.
			m.mat.set_shader_parameter("neon", 2.6 if f.def.act == 1 else 0.0)
			m.mat.set_shader_parameter("toy", 1.0 if f.def.stuff == "plastic" else 0.0)
		f.model = models[pick]
		f.clip_of = &""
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

func windup(f: Foe, secs: float, how := 0) -> void:
	f.act = &"attack"
	if f.model:
		if how == Horde.How.SHOOT and f.model.anims.has(&"aim"):
			f.act = &"aim"
		elif how == Horde.How.THROW and f.model.anims.has(&"throw"):
			f.act = &"throw"
		elif how == Horde.How.BLOW and not f.model.swings.is_empty():
			f.act = f.model.swings.pick_random()
	f.anim = f.act
	f.anim_t = 0.0
	f.from_row = f.row
	f.mix = 1.0
	f.struck = false
	# When the time is up the blow lands or the stick leaves the hand.
	f.rate = 1.0 if f.act == &"aim" else _moment(f) / maxf(secs, 0.08)
	if how == Horde.How.HOWL and f.model and f.model.anims.has(&"howl"):
		f.act = &"howl"
		f.anim = f.act
		f.rate = f.model.anim(&"howl").z / maxf(secs, 0.5)
		Sfx.at(f.def.voice + "_howl", f.centre(), 3.0)
		return
	match f.def.brain:
		"boom":
			Sfx.at("bloater_gurgle", f.show)
		"shoot", "shield":
			Game.vfx.glint(f.centre() + Vector3(0, f.top() * 0.2, 0))
		"lob":
			Sfx.at("dynamite_fuse", f.show)
		"abduct":
			Sfx.at("ufo_beam_charge", f.show, -9.0, 1.7)
		"brute":
			Sfx.at("giant_groan" if how == Horde.How.THROW else "alien_chatter", f.centre(), -8.0 if how == Horde.How.THROW else 0.0, 1.5 if how == Horde.How.THROW else 0.7)
		_:
			if f.def.voice != "":
				Sfx.at(f.def.voice + "_growl", f.show, 2.0)
			elif randf() < 0.45 and f.def.stuff != "metal":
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
		Game.vfx.flash(from, dir, 0.7, Color(0.6, 0.35, 1.0))
		Sfx.at("alien_shot", from)
	else:
		Game.vfx.flash(from, dir, 0.8, Color(1.0, 0.7, 0.35))
		var own := f.def.voice + "_shot"
		Sfx.at("sheriff_shot" if kind == Horde.KIND_PELLETS else (own if Sfx.has(own) else "rifle_shot"), from)


func threw(f: Foe) -> void:
	f.anim = f.act
	f.anim_t = _moment(f)
	f.rate = 1.0
	if f.def.voice != "":
		Sfx.at(f.def.voice + "_rocket", f.centre(), 3.0)


## It was here. Now it is there.
func blinked(f: Foe, from: Vector3, to: Vector3) -> void:
	var up := Vector3(0, f.top() * 0.55, 0)
	for p: Vector3 in [from, to]:
		Game.vfx.light(p + up, NEON, 5.0, 9.0, 0.28)
		Game.vfx.shock(p, 2.6, Color(NEON, 0.9), 0.35)
		for i in 7:
			Game.vfx.ember(p + up * randf_range(0.3, 1.6), NEON, Vector3.UP * randf_range(1.0, 5.0))
	Game.trails.leave(from + up, to + up, 0.7, 0.12, Color(NEON, 0.0), 0.3)
	Sfx.at("zap", from, -4.0, 1.5)
	Sfx.at("alien_chatter", to, 2.0, 1.25)
	if multiplayer.is_server():
		f.show = to


## The beam has somebody.
func took_hold(f: Foe, c: Car) -> void:
	Sfx.at("switch_on", c.global_position)
	if c.slot == Net.my_slot and Game.hud:
		_lifts += 1
		if _lifts < 4:
			Game.hud.word(c.global_position + Vector3.UP * 3.2, "NITRO OR FLIP: OUT OF THE LIGHT!", NEON)


## `whole`: it had all the time it wanted and has seen enough.
func let_go(f: Foe, c: Car, whole: bool) -> void:
	if whole and c.alive and Game.hud:
		Game.hud.word(c.global_position + Vector3.UP * 2.6, ["REJECTED", "BATTERIES NOT INCLUDED", "NOT INTELLIGENT", "SEEN ONE ALREADY"].pick_random(), NEON)
	Sfx.at("power_cut" if whole else "zap", f.show, -12.0 if whole else -3.0, 1.6)


func took_aim(f: Foe, _secs: float) -> void:
	Sfx.at("rail_charge", eye(f), 4.0, 0.8)
	f.goal = f.show


## Where a machine's eye, gun or lamp is.
func eye(f: Foe) -> Vector3:
	var high := f.show + Vector3(0, f.top() * 0.9, 0)
	return (f.node as MachineModel).muzzle(high) if f.node is MachineModel else high


## Now he has got hold of the car.
func grabbed(f: Foe, c: Car) -> void:
	f.anim_t = 0.0
	f.from_row = f.row
	f.mix = 1.0
	if f.kind and f.kind.seated(f, c):
		return
	Sfx.at("grab_car" if Sfx.has("grab_car") else "crash_light", c.global_position, 2.0)
	if f.def.voice != "":
		Sfx.at(f.def.voice + "_bite", f.centre(), 3.0)
	Game.vfx.sparks(f.centre(), Vector3.UP, 8)
	if c.slot == Net.my_slot:
		Game.cam.shake(0.3)
		Inputs.rumble(0.7, 0.5, 0.25)
		if Game.hud:
			Game.hud.held_on()


## ...and has a bite of it.
func bit(f: Foe, c: Car) -> void:
	var tears := f.def.voice + "_bite" if f.def.voice != "" and randf() < 0.6 else "tear_metal"
	Sfx.at(tears if Sfx.has(tears) else "bullet_impact_metal", f.centre(), -3.0)
	Game.vfx.sparks(f.centre().lerp(c.middle(), 0.6), Vector3.UP, 4)
	if c.slot == Net.my_slot:
		Game.cam.shake(0.09)
		Inputs.rumble(0.25, 0.2, 0.1)


## Whatever the reason: it does not hang there any more.
func lost(f: Foe) -> void:
	if f.def.voice != "":
		Sfx.at(f.def.voice + "_yelp", f.centre())


## Off they go.
func shook(c: Car, n: int) -> void:
	Sfx.at("whoosh_flip" if Sfx.has("whoosh_flip") else "roadkill_thump", c.global_position, 0.0)
	Game.vfx.shock(c.global_position, 3.0, Color(0.9, 0.85, 0.7, 0.6), 0.3)
	if c.slot == Net.my_slot and Game.hud:
		Game.hud.shook_off(n)


func landed_blow(f: Foe, c: Car) -> void:
	Sfx.at("crash_light", c.global_position)
	Game.vfx.sparks(f.show.lerp(c.global_position, 0.7) + Vector3.UP * 0.8, (f.show - c.global_position).normalized(), 5)


func clang(f: Foe, dir: Vector3) -> void:
	var p := f.show + Vector3(-sin(f.show_yaw), 0, -cos(f.show_yaw)) * f.radius() + Vector3(0, f.top() * 0.55, 0)
	Game.vfx.sparks(p, -dir, 7)
	Sfx.at("ricochet", p)


func rammed(f: Foe, c: Car, closing: float, killed: bool, at := Vector3.INF) -> void:
	var p := at if at != Vector3.INF else f.centre().lerp(c.global_position + Vector3.UP * 0.7, 0.4)
	var mine := c.slot == Net.my_slot
	Sfx.at("roadkill_thump", p, clampf((closing - 25.0) * 0.12, -5.0, 3.0))
	if f.def.stuff == "metal":
		Game.vfx.sparks(p, c.linear_velocity.normalized(), 14)
		Sfx.at("crash_heavy", p)
	elif f.def.stuff == "plastic":
		Game.vfx.chunks("plastic", p, c.linear_velocity * 0.4 + Vector3.UP * 3.0, 5 if killed else 2)
	elif _gore() > 0:
		Game.vfx.blood(p, c.linear_velocity * 0.35 + Vector3.UP * 3.0, 12 if killed else 5, f.def.stuff)
	if killed and Game.cars.visuals.has(c.slot):
		Game.cars.visuals[c.slot].splash(0.10 if f.def.stuff not in ["metal", "plastic"] and _gore() > 0 else 0.0)
	if mine:
		Game.cam.shake(clampf(closing * 0.006, 0.08, 0.34))
		Inputs.rumble(0.3, clampf(closing * 0.02, 0.2, 0.9), 0.14)


## `power`: how hard. Above 20 or so there is not much left to bury.
func death(f: Foe, flags: int, dir: Vector3, power: float) -> void:
	if f.kind and f.kind.fell(f, flags, dir, power):
		return
	var at := f.show
	var mid := f.centre()
	var gore := _gore()
	if f.node:
		_scrap(f, flags, dir, power)
		return
	if f.model == null:
		return
	var frozen := f.frost > 0.0 or flags & Foe.FREEZE != 0
	var burnt := f.burn > 0.0 and flags & Foe.DOT != 0
	var home := flags & Foe.HOME != 0        # In one piece, and a long way.
	var burst := (power >= 19.0 or frozen) and (flags & (Foe.RAM | Foe.BLAST | Foe.EXECUTE) != 0 and not home or frozen) or f.def.brain == "boom"
	var wet := gore > 0 and not frozen
	var tint := 0.9 if frozen else (1.6 if burnt else 0.0)
	var fling := dir * minf(power * 0.55, 24.0) + Vector3.UP * minf(2.0 + power * 0.16, 9.0)
	var idle := {"flesh": "zombie_death", "slime": "alien_death", "bug": "insect_squash", "plastic": "toy_soldier_shout"}
	Sfx.at(f.def.voice + "_yelp" if f.def.voice != "" else str(idle.get(f.def.stuff, "zombie_death")), mid)
	if f.def.stuff == "bug":
		Sfx.at("insect_squash", mid)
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
			Game.vfx.chunks({"flesh": "meat", "bug": "wood"}.get(f.def.stuff, "slime"), mid, fling, 5)
		return
	var b := Body.new()
	b.model = f.model
	b.size = f.size
	b.pos = at
	b.yaw = f.show_yaw
	b.vel = fling * (0.75 if flags & (Foe.RAM | Foe.BLAST | Foe.HOME) else 0.32)
	b.tint = tint
	b.wet = wet
	b.stuff = f.def.stuff
	var high := f.def.flies or at.y > horde.data.height(at.x, at.z) + 1.5
	if high or power > 6.5 and flags & (Foe.RAM | Foe.BLAST | Foe.HOME):
		b.tumble = true
		b.axis = Vector3.UP.cross(dir).normalized() if absf(dir.y) < 0.95 else Vector3.RIGHT
		b.axis = (b.axis + Vector3(randf_range(-0.6, 0.6), randf_range(-0.6, 0.6), randf_range(-0.6, 0.6))).normalized()
		b.spin = randf_range(4.0, 9.0) * (1.0 if randf() < 0.8 else -1.0)
		b.pos = mid
		if high:
			b.vel += f.vel * 0.6           # It drops out of the air, going on the way it was going.
		else:
			b.vel.y = maxf(b.vel.y, 4.0)
		b.rot = (f.hang.basis.get_rotation_quaternion() if f.state == S.HANG else Quaternion(Vector3.UP, f.show_yaw)) * f.model.lying().inverse()
	else:
		# Whoever was running goes on in the same direction, only no longer on its feet. The rest is knocked over backwards:
		# turned so that falling back means falling away from what hit it.
		var pace := Vector3(f.vel.x, 0.0, f.vel.z)
		if f.model.anims.has(&"death_front") and pace.length() > 6.5:
			b.clip = &"death_front"
			b.vel = pace * 0.8
		elif dir.length() > 0.3 and power > 1.5:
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
	b.stuff = f.def.stuff
	bits.append(b)
	if bits.size() > MAX_BITS:
		bits.pop_front()


func _scrap(f: Foe, flags: int, dir: Vector3, power: float) -> void:
	var m := f.node as MachineModel
	f.node = null
	if m == null:
		return
	if m is BaitModel:
		(m as BaitModel).die(dir, flags, power)
		return
	m.dead()
	Game.vfx.explosion(f.centre(), 1.4 + f.radius() * 0.7, true)
	Game.vfx.chunks("metal", f.centre(), dir * power * 0.4 + Vector3.UP * 6.0, 8)
	var w := Wreck.new()
	w.node = m
	w.size = f.size
	w.big = f.radius()
	w.from = f.show
	var data := horde.data
	if m is StriderModel:
		# Its knees give in. What happens after that is up to them.
		w.secs = 1.25
		(m as StriderModel).give_in(dir)
	else:
		var over := f.def.flies
		w.vel = Vector3(f.vel.x, 0.0, f.vel.z) * 0.6 + dir * minf(power * 0.25, 8.0)
		w.vel.y = randf_range(1.0, 3.0) if over else randf_range(7.0, 11.0)
		# When and where it comes down, so that it can be the right way round by then.
		w.secs = 0.2
		while w.secs < 4.0:
			var q := w.from + w.vel * w.secs + Vector3.DOWN * 11.0 * w.secs * w.secs
			if q.y < data.height(q.x, q.z) + w.big * (0.25 if over else 0.05):
				break
			w.secs += 0.03
		var end := w.from + w.vel * w.secs
		var up := data.normal(end.x, end.z)
		var lies := Quaternion(Vector3.UP, up) * Quaternion(Vector3.UP, f.show_yaw + randf_range(-0.9, 0.9))
		# A saucer digs its edge in, a drone lies on its side, a car ends on its roof as often as not.
		lies *= Quaternion(Vector3.RIGHT, randf_range(0.25, 0.45)) if over and w.big > 1.6 else Quaternion(Vector3.FORWARD, (PI if randf() < 0.5 else 0.0) if not over else randf_range(0.8, 1.7))
		w.rest = Basis(lies)
		w.axis = (Vector3.UP.cross(w.vel).normalized() + Vector3(randf_range(-0.4, 0.4), randf_range(-0.4, 0.4), randf_range(-0.4, 0.4))).normalized() if w.vel.length() > 0.5 else Vector3.RIGHT
		w.turns = (0.35 if w.big > 1.6 else 1.6) * w.secs if over else float(roundi(randf_range(1.0, 2.0)))
	wrecks.append(w)
	if wrecks.size() > MAX_WRECKS:
		(wrecks.pop_front() as Wreck).node.queue_free()


func _run_wrecks(dt: float) -> void:
	for i in range(wrecks.size() - 1, -1, -1):
		var w := wrecks[i]
		w.t += dt
		var walker := w.node as StriderModel
		if not w.down:
			var k := clampf(w.t / w.secs, 0.0, 1.0)
			if walker:
				walker.fold(k, dt)
			else:
				var p := w.from + w.vel * w.t + Vector3.DOWN * 11.0 * w.t * w.t
				w.node.basis = Basis(w.axis, (1.0 - k) * -w.turns * TAU) * w.rest.scaled(Vector3.ONE * w.size)
				w.node.position = p
			w.puff -= dt
			if w.puff < 0.0:
				w.puff = 0.035
				Game.vfx.flame(w.node.position + Vector3.UP * w.big * 0.5, 0.5 + w.big * 0.35)
				Game.vfx.smoke(w.node.position + Vector3.UP * w.big * 0.7, 0.6 + w.big * 0.4, 0.45)
			if k >= 1.0:
				w.down = true
				w.t = 0.0
				var at := w.node.position + Vector3.UP * 0.4
				Game.vfx.explosion(at, 2.0 + w.big * 1.1, true)
				Game.vfx.chunks("metal", at, Vector3.UP * (6.0 + w.big), 8 + int(w.big * 5.0))
				Sfx.at("crash_heavy", at, 2.0, 0.8 if w.big > 2.0 else 1.1)
				Game.arena.scorch(at, 1.0 + w.big * 1.1)
			continue
		w.puff -= dt
		if w.puff < 0.0 and w.t < LIES - 1.5:
			w.puff = 0.11
			Game.vfx.smoke(w.node.position + Vector3.UP * w.big * 0.6 + Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * w.big * 0.5, 0.7 + w.big * 0.3, 0.4)
			if randf() < 0.7 - w.t / LIES * 0.6:
				Game.vfx.flame(w.node.position + Vector3.UP * w.big * 0.35 + Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * w.big * 0.5, 0.5 + w.big * 0.25)
		if w.t > LIES:
			w.node.position.y -= dt * (0.8 + w.big * 0.7)
			if w.t > LIES + 2.2:
				w.node.queue_free()
				wrecks.remove_at(i)


# --- Every frame --------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	if horde.data == null:
		return
	var host := multiplayer.is_server()
	var now := Net.now()
	var cam := get_viewport().get_camera_3d()
	var eye := cam.global_position if cam else Vector3.ZERO
	var look := -cam.global_basis.z if cam else Vector3.FORWARD
	if _on_table:
		eye = Room.off_table(eye)
		_hide_diggers()
	for m: CrowdModel in models.values():
		m.begin()
	var k := 1.0 - exp(-22.0 * dt)
	for f: Foe in horde.list:
		var on := Game.cars.get_car(f.rides) if f.rides >= 0 else null
		if on:
			_ride(f, on, now, dt)
		elif host:
			f.show = f.show.lerp(f.pos + f.vel * clampf(now - f.thought, 0.0, 0.12), k)
			f.show_yaw = lerp_angle(f.show_yaw, f.yaw, k)
		else:
			_replay(f, now - Horde.LATE, dt)
		if f.doomed > 0.0:
			f.doomed -= dt
			if f.doomed <= 0.0:
				f.hp = maxf(f.hp, 1.0)
				if f.model == null and f.node == null:
					dress(f)                 # The host says it is still in one piece.
			continue
		_animate(f, dt, eye, look)
		if f.ray_slot >= 0:
			_ray(f, dt)
	if not host:
		for i in range(horde.list.size() - 1, -1, -1):
			var f := horde.list[i]
			if now - f.seen > 1.2 and f.seen > 0.0:
				horde._drop(f)
	_run_bodies(dt, eye, look)
	horde.folk.bodies(dt, eye, look)
	_run_bits(dt, eye, look)
	_run_wrecks(dt)
	for m: CrowdModel in models.values():
		m.finish()
	_moan -= dt
	if _moan < 0.0 and not horde.list.is_empty():
		_moan = randf_range(0.25, 0.8)
		var f: Foe = horde.list.pick_random()
		if f.show.distance_squared_to(eye) < 1600.0 and f.model:
			match f.def.stuff:
				"flesh":
					if f.def.voice != "":
						Sfx.at(f.def.voice + "_growl", f.centre())
					else:
						Sfx.at("sprinter_scream" if f.def.brain == "run" and randf() < 0.4 else "zombie_idle", f.centre())
				"slime":
					Sfx.at("alien_chatter", f.centre())


## The heat ray: a thin line first, then the real thing, and what it leaves on the ground.
func _ray(f: Foe, dt: float) -> void:
	var t := Net.now() - f.ray_t0
	var from := eye(f)
	var to := f.ray_end
	if t < 0.0:
		var k := clampf(1.0 + t / f.def.windup, 0.0, 1.0)
		if fmod(-t * (6.0 + 10.0 * k), 1.0) < 0.72:
			Game.vfx.beam(from, to, 0.05 + 0.05 * k, Color(1.0, 0.25, 0.1), 0.03)
		Game.trails.dot(to + Vector3.UP * 0.1, 0.5 + 0.5 * k, Color(1.0, 0.25, 0.08) * (0.5 + k))
		Game.trails.dot(from, 0.6 + 1.6 * k * k, Color(1.0, 0.45, 0.12) * (0.4 + 1.6 * k))
		return
	var burn := minf(t * 8.0, 1.0) * clampf((Horde.RAY_SECS - t) * 6.0, 0.0, 1.0)
	Game.vfx.beam(from, to, 0.95 * burn, Color(1.0, 0.3, 0.05), 0.03, 0.05)
	Game.vfx.beam(from, to, 0.32 * burn, Color(1.0, 0.85, 0.6), 0.03)
	Game.trails.dot(from, 2.6 * burn, Color(1.0, 0.5, 0.15))
	Game.trails.dot(to, 4.5 * burn, Color(1.0, 0.42, 0.1))
	if randf() < dt * 40.0:
		Game.vfx.flame(to, randf_range(0.6, 1.2), Vector3.UP * 2.0)
		Game.vfx.sparks(to, Vector3.UP, 2)
	if randf() < dt * 14.0:
		Game.vfx.light(to + Vector3.UP * 0.8, Color(1.0, 0.45, 0.12), 6.0, 13.0, 0.12)
	# The ground remembers where it went.
	if f.goal.distance_squared_to(to) > 1.7:
		f.goal = to
		if absf(to.y - Game.ground(to)) < 1.0:
			Game.arena.scorch(to, 1.15)
			Game.shots.zone("fire", to, 0.9, 1.8, 14.0 * horde.dmg_scale, -1, false, f.def.id)


## Goes where the car goes. What can be hit of him is where he is seen, however far he leans.
func _ride(f: Foe, c: Car, now: float, dt: float) -> void:
	if not multiplayer.is_server():
		f.t += dt
	f.hang = c.get_global_transform_interpolated() * Riders.place(f, c, now)
	f.hang.origin += c.global_basis.y * 0.0
	# From the leap to his place takes a moment.
	var mid := f.hang * Vector3(0, f.top() * 0.55, 0) - Vector3(0, f.top() * 0.55, 0)
	f.show = f.show.lerp(mid, clampf(f.t * 8.0, 0.15, 1.0))
	f.show_yaw = atan2(f.hang.basis.z.x, f.hang.basis.z.z)
	f.vel = c.linear_velocity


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
	var sp := sqrt(f.vel.x * f.vel.x + f.vel.z * f.vel.z)
	var want := f.anim
	var own := f.kind.clip(f, sp, dt) if f.kind else &""
	match f.state:
		S.MOVE, S.RISE, S.FROZEN:
			if f.anim == f.act and f.act != &"aim" and f.t < 0.6 and f.anim_t < m.anim(f.act).z * 0.92:
				want = f.act
			elif sp > 0.5:
				want = &"run" if m.hurries(sp / f.size, f.anim == &"run") else &"walk"
			else:
				want = &"idle"
		S.WINDUP, S.STRIKE:
			want = f.act
		S.THROWN, S.DOWN:
			want = &"hit"
		S.LEAP:
			want = &"jump" if m.anims.has(&"jump") else &"run"
		S.LUNGE:
			want = &"run"
			if f.anim != &"run" or f.mix <= 0.0 and f.t < dt * 1.5:
				_makes_up_his_mind(f)
		S.HELD:
			want = &"cling" if m.anims.has(&"cling") else &"attack"
			f.act = want
	if own != &"":
		want = own
	if want != f.anim:
		f.from_row = f.row
		f.mix = 1.0
		f.anim = want
		if want == f.act or want == &"hit" or want == &"jump":
			f.anim_t = 0.0
	if f.clip_of != want:
		f.clip_of = want
		f.clip = m.anim(want)
	var a := f.clip
	var loop := true
	if own != &"":
		# It has said itself how fast.
		loop = f.rides >= 0 or own == &"walk" or own == &"run" or own == &"idle" or own == &"aim"
	elif want == &"walk" or want == &"run":
		# As fast as the ground goes by. Only so far: legs that cannot be seen any more look worse than feet that slide.
		f.rate = clampf(sp / ((m.pace_walk if want == &"walk" else m.pace_run) * f.size), 0.4, LEGS)
	elif want == &"idle":
		f.rate = 1.0
	elif want == &"hit" or want == &"jump":
		f.rate = 1.0
		loop = f.rides >= 0
	elif f.rides >= 0:
		f.rate = 1.15 + 0.1 * sin(f.id)
	else:
		loop = want == &"aim"
	if f.frost <= 0.0:
		f.anim_t += dt * f.rate
	f.mix = maxf(0.0, f.mix - dt * 7.0)
	f.row = a.x + (fposmod(f.anim_t / a.z, 1.0) if loop else clampf(f.anim_t / a.z, 0.0, 1.0)) * a.y

	var p := f.show
	var to := p - eye
	var d := to.length()
	# Behind the camera, or well beside what it can see. Close up they still throw a shadow into the picture.
	if d > 270.0 or (d > 34.0 and to.dot(look) < d * 0.2):
		return
	var b := Basis(Vector3.UP, f.show_yaw)
	if f.rides >= 0:
		b = f.hang.basis.orthonormalized()
		p = f.show + Vector3(0, f.tall * 0.55, 0) - b.y * f.tall * 0.55
	elif f.state == S.LUNGE:
		b = b * Basis(Vector3.RIGHT, -0.34 * clampf(f.t * 6.0, 0.0, 1.0))
	elif f.state == S.RISE and not f.def.flies and not (f.kind and f.kind.own_way):
		var k := clampf(f.t / Horde.RISE_SECS, 0.0, 1.0)
		p.y -= f.tall * (1.0 - k) * 1.05
		b = b * Basis(Vector3.RIGHT, (1.0 - k) * -0.35)
		if f.pos.y > MapData.LEDGE - 1.5 and horde.data.on_ledge(f.show):
			if randf() < dt * 9.0:
				Game.vfx.dust(f.show, Vector3.UP, 0.7, 0.4, 0.5)      # Over the edge, hand over hand. There is no earth up here.
		elif randf() < dt * 22.0:
			Game.vfx.dirt(Vector3(f.show.x, horde.data.height(f.show.x, f.show.z) + 0.1, f.show.z), Vector3.UP * 3.0, 2)
	elif f.state == S.THROWN or f.state == S.DOWN:
		var lean := clampf(f.t * 5.0, 0.0, 1.0) if f.state == S.THROWN else clampf(1.0 - f.t / 0.75, 0.0, 1.0)
		var roll := f.t * 7.0 if f.state == S.THROWN and f.t < 1.0 else 1.4
		b = b * Basis(Vector3.RIGHT, roll * lean)
		p.y += sin(lean * PI * 0.5) * 0.5 * f.size
	elif f.stun > 0.0:
		b = b * Basis(Vector3.FORWARD, sin(Net.now() * 21.0 + f.id) * 0.10)
	if f.kind:
		var lies := f.kind.lie(f, Transform3D(b, p), dt)
		b = lies.basis
		p = lies.origin
	if f.state == S.WINDUP and f.def.brain == "boom":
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
	m.add(Transform3D(b.scaled(Vector3.ONE * f.size), p), Color(1.0, f.flash, heat, hurt + (4.0 if f.state == S.DOWN else (2.0 if f.elite else 0.0))), Color(f.row, f.from_row, f.mix, f.gone), d > (FAR_FROM if f.tall < 3.0 else FAR_FROM * 1.6))


## One hears that before one sees it.
func _makes_up_his_mind(f: Foe) -> void:
	var now := Net.now()
	if now < _snarl:
		return
	_snarl = now + 0.22
	var id: String = {"slime": "alien_chatter", "bug": "insect_screech"}.get(f.def.stuff, "sprinter_scream")
	Sfx.at("lunge_snarl" if Sfx.has("lunge_snarl") else id, f.centre(), 1.0, f.def.speed * 0.004 + randf_range(0.9, 1.1))
	Game.vfx.dust(f.show, Vector3.UP * 1.5, 0.8, 0.5, 0.4)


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
		var a := b.model.anim(b.clip)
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
						Game.arena.stain(b.pos, 1.3, b.vel, b.stuff)
					Sfx.at("body_fall", b.pos, -8.0)
				else:
					# Comes to rest on its back, lined up with the slope, the way round that is nearest.
					b.tumble = false
					b.tumbled = true
					b.row_t = 99.0
					b.yaw = 2.0 * atan2(b.rot.y, b.rot.w)
					b.tilt = (b.rot * Quaternion(Vector3.UP, b.yaw).inverse()).normalized()
					b.pos.y = g
					b.vel *= 0.5
					if b.wet:
						Game.arena.stain(b.pos, 1.6, Vector3.ZERO, b.stuff)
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
			b.tilt = b.tilt.slerp(want, 1.0 - exp(-(11.0 if b.tumbled else 6.0) * dt))
			xf = Transform3D(Basis(b.tilt) * Basis(Vector3.UP, b.yaw).scaled(Vector3.ONE * b.size), b.pos)
			if b.tumbled:
				xf = Transform3D(xf.basis, b.pos + Vector3.UP * b.joint.y * b.size) * Transform3D(Basis.IDENTITY, -b.joint)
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
		if not b.still:
			var g := data.height(b.pos.x, b.pos.z) + 0.10
			b.vel.y -= 22.0 * dt
			b.pos += b.vel * dt
			b.rot = (Quaternion(b.axis, b.spin * dt) * b.rot).normalized()
			if b.wet and randf() < dt * 14.0:
				Game.vfx.drip(b.pos, b.vel * 0.3, b.stuff)
			if b.pos.y < g:
				b.pos.y = g
				if absf(b.vel.y) > 3.0:
					if b.wet and randf() < 0.6:
						Game.arena.stain(b.pos, 0.7, b.vel, b.stuff)
					b.vel = Vector3(b.vel.x * 0.55, -b.vel.y * 0.34, b.vel.z * 0.55)
					b.spin *= 0.6
				else:
					b.vel = Vector3(b.vel.x * 0.8, 0.0, b.vel.z * 0.8)
					b.spin *= 0.8
					if b.vel.length_squared() < 0.3:
						b.still = true
			b.xf = Transform3D(Basis(b.rot).scaled(Vector3.ONE * b.size), b.pos) * Transform3D(Basis.IDENTITY, -b.joint)
		elif b.t > b.life - 1.0:
			b.pos.y -= dt * 0.4
			b.xf.origin.y -= dt * 0.4
		var to := b.pos - eye
		var d := to.length_squared()
		if d > 8100.0 or to.dot(look) < -2.0:
			continue
		b.model.add(b.xf, Color(1.0, 0.0, b.tint, 4.55 if b.wet else 4.2), Color(b.row, 0.0, 0.0, 64 + b.part), false)
