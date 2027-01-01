class_name Boss
extends Node3D
## The big one at the end of an act. The host decides what it does next; every machine plays the same moves by the same
## clock and judges for itself what they do to its own cars. What can be hit on it are Foes like all the others, except
## that they belong to a body.

## A capsule that follows one bone. Most are covered by a plate that breaks; what is underneath is softer.
class Part:
	var id := ""
	var foe := Foe.new()
	var plate := true
	var hp := 1.0
	var max_hp := 1.0
	var broken := false
	var bone := -1
	var a := Vector3.ZERO              ## Ends of the capsule as seen from the bone.
	var b := Vector3.ZERO
	var r := 1.0
	var solid: AnimatableBody3D        ## What cars bounce off.
	var shape: CollisionShape3D
	var mesh: MeshInstance3D
	var low := 0.0                     ## Height above the ground last time, to tell a foot that is coming down.

## Something it does. Everything needed to play it is in here, so it looks the same everywhere.
class Move:
	var kind := "idle"
	var t0 := 0.0
	var secs := 1.0
	var tempo := 1.0
	var at := Vector3.ZERO             ## Where it stands when this begins...
	var yaw0 := 0.0                    ## ...and which way it faces, then and at the end.
	var yaw1 := 0.0
	var pts := PackedVector3Array()    ## A path, or places to hit.
	var num := 0.0

	func pack() -> Array:
		return [kind, t0, secs, tempo, at, yaw0, yaw1, pts, num]

	static func unpack(a: Array) -> Move:
		var m := Move.new()
		m.kind = str(a[0])
		m.t0 = float(a[1])
		m.secs = maxf(float(a[2]), 0.05)
		m.tempo = clampf(float(a[3]), 0.2, 4.0)
		m.at = a[4]
		m.yaw0 = float(a[5])
		m.yaw1 = float(a[6])
		m.pts = a[7]
		m.num = float(a[8])
		return m

## A ring running away over the ground. Be in the air when it gets to you.
class Wave:
	var at := Vector3.ZERO
	var t0 := 0.0
	var speed := 24.0
	var reach := 42.0
	var dmg := 15.0
	var past: Dictionary[int, bool] = {}

## A piece that came off.
class Loose:
	var node: MeshInstance3D
	var vel := Vector3.ZERO
	var axis := Vector3.RIGHT
	var spin := 0.0
	var mid := Vector3.ZERO            ## The middle of the piece as seen from its node.
	var flat := 0.5
	var t := 0.0
	var bounces := 0

const FIRST_ID := 65001
const STATE_EVERY := 14                ## Physics ticks between two reports on its health.
const SOLID := 8                       ## Only cars bump into this.
const BREATH := 0.62                   ## Of the rest he used to have. Hard is the norm.
const PATIENCE := 240.0                ## Seconds of this, and he has had enough of it...
const TEMPER := 0.6                    ## ...and everything between him and them gets so much worse with every further minute.
const DECK := 16                       ## What cars can drive on although it goes somewhere by itself. Shots don't see it.

var title := "Somebody"
var brief: Array[String] = ["BRING IT DOWN", "Break the shell. Shoot what's underneath."]       ## What there is to do, when it begins.
var awake := false
var dead := false
var hp := 1.0
var max_hp := 1.0
var parts: Array[Part] = []
var move := Move.new()
var pos := Vector3.ZERO                ## Host: where it is. Everywhere: where it should be shown.
var yaw := 0.0
var hub := Vector3.ZERO                ## The middle of everything that can be hit...
var bulk := 20.0                       ## ...and nothing of it is further away from there than this.
var quake := "wave"                    ## What it is called when somebody is knocked over by the ground: see Content.CULPRITS.
var crumbs := "shell"                  ## What it is made of, when it comes off.

var _waves: Array[Wave] = []
var _loose: Array[Loose] = []
var _dot := 0.0                        ## Damage from fires and wounds still to come.
var resists := Element.NONE            ## The one element it takes a quarter less from.
var shrugged := -9.0                   ## When it last did that to something of mine.
var _brittle := 0.0                    ## Cold plastic cracks.
var _t := 0.0                          ## Seconds into the move, in the move's own tempo.
var _was := -1.0
var _free := 0.0                       ## Host: when it may think of something new.
var _rise0 := 0.0
var _died := 0.0
var _half := false
var _fed_up := false
var _defs: Dictionary[String, Content.EnemyDef] = {}


## The boss of an act, asleep, or nobody when there is no body for it yet.
static func make(act: int) -> Boss:
	match str(Content.ACTS[act]["boss"]):
		"earl":
			if Earl.exists():
				return Earl.new()
		"landlord":
			if Landlord.exists():
				return Landlord.new()
	return null


## Everything one gets to see of the boss of an act, for showing it to the graphics card before he turns up.
static func looks(act: int) -> Array[Node]:
	match str(Content.ACTS[act]["boss"]):
		"landlord":
			if Landlord.exists():
				return Landlord.pieces()
	return []


func _init() -> void:
	name = "Boss"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


func _exit_tree() -> void:
	if Game.boss == self:
		Game.boss = null
	if Game.horde:
		for p in parts:
			Game.horde.foes.erase(p.foe.id)
		Game.horde.parts.clear()


# --- What the others ask ------------------------------------------------------------------------------------------------------

func share() -> float:
	return clampf(hp / max_hp, 0.0, 1.0)


func plates() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for p in parts:
		if p.plate:
			out.append(0.0 if p.broken else clampf(p.hp / p.max_hp, 0.02, 1.0))
	return out


## Seconds into its entrance when the name appears.
func name_at() -> float:
	return 2.0


func wake_secs() -> float:
	return 5.0


## Everywhere: the entrance begins.
func wake(t0: float) -> void:
	_rise0 = t0
	_t = -1.0
	_was = -1.0


## Between the first crack and the first punch.
func rising() -> bool:
	return _rise0 > 0.0 and not awake and not dead


## Everywhere: the entrance is over.
func fight() -> void:
	awake = true
	# The second time round the table everybody has twice the guns.
	# A team does far more damage per car than one car alone, who has to dodge everything himself.
	var n := by_heads()
	max_hp = toughness() * n[clampi(Net.players.size(), 1, n.size()) - 1] * (1.0 + 0.9 * Game.run.stage) * Difficulty.at().boss_hp * HouseRules.of("foe_hp")
	hp = max_hp
	for p in parts:
		p.max_hp = max_hp * plate_share(p)
		p.hp = p.max_hp
		Game.horde.foes[p.foe.id] = p.foe
		Game.horde.parts.append(p.foe)
		if p.solid:
			p.solid.collision_layer = SOLID
	_free = Net.now() + 0.8


## Health against one player.
func toughness() -> float:
	return 12000.0


## How long it gets its breath back between two things it does, next to what stands in its own tables.
static func breath() -> float:
	return BREATH * Difficulty.at().boss_rest


## How many times stronger it is for so many people. Eight are not twice as good as four, and how much they get in each other's
## way depends on who they are fighting. Measured: with these a fight takes about as long for all of them.
func by_heads() -> Array[float]:
	return [1.4, 2.0, 3.2, 4.4, 5.3, 6.2, 6.9, 7.5]


## What his own blows are multiplied with. Among several people there is always one to pick up the others, and everything he does
## is meant for one of them: so that one has to feel it.
func together() -> Array[float]:
	return [1.3, 1.95, 2.5, 2.65, 2.8, 2.9, 2.85, 2.85]


static func sting() -> float:
	if Game.boss == null:
		return Game.horde.dmg_scale
	var t := Game.boss.together()
	return Game.horde.dmg_scale * t[clampi(Net.players.size(), 1, t.size()) - 1] * Game.boss.fed_up()


## For how many minutes this has been going on for too long. By the clock everybody shares.
func too_long() -> float:
	return maxf(0.0, Net.now() - since() - PATIENCE) / 60.0 if awake and not dead else 0.0


## When the fight began.
func since() -> float:
	return Game.run.starts


## What everything is multiplied with once he has had enough of it: what he does to them, and what they do to him. Nobody should
## have to shoot at somebody for a quarter of an hour, and nobody should be able to sit it out.
func fed_up() -> float:
	return 1.0 + TEMPER * too_long()


func plate_share(_p: Part) -> float:
	return 0.05


## What a hit on this piece is worth.
func worth(f: Foe) -> float:
	var p := parts[f.part]
	if not p.plate:
		return 0.55
	return 1.65 if p.broken else 1.0


## For a body that is more than a few capsules: the first solid thing on a line, as [distance, foe]. Or nothing.
func surface_along(_from: Vector3, _dir: Vector3, _reach: float) -> Array:
	return []


## ...and the nearest bit of it within reach, the same way.
func surface_near(_p: Vector3, _reach: float) -> Array:
	return []


## How heavy things are close to it. 1: as everywhere.
func weight(_p: Vector3) -> float:
	return 1.0


## Something it does that takes hold of cars in the air. Gives back how fast the car goes from now on.
func pull(_c: Car, v: Vector3, _at: Vector3, _dt: float) -> Vector3:
	return v


## For people who drive themselves: which way out from under it, or ZERO while there is no need to.
func keep_off(_c: Car) -> Vector2:
	return Vector2.ZERO


## For people who drive themselves: where they had better be for the next few seconds, or INF when it does not matter.
func shelter(_c: Car) -> Vector3:
	return Vector3.INF


## It looks after the music of its fight itself, because that follows what it does.
func has_a_score() -> bool:
	return false


## For people who drive themselves: no closer than this to the middle of it.
func berth() -> float:
	return 0.0


## For people who drive themselves: is something about to come along that has to be jumped over?
func should_jump(c: Car) -> bool:
	var now := Net.now()
	for w in _waves:
		var d := Vector2(c.global_position.x - w.at.x, c.global_position.z - w.at.z).length()
		var left := (d - (now - w.t0) * w.speed) / w.speed
		if d < w.reach and left > 0.05 and left < 0.26:
			return true
	return false


# --- Messages -----------------------------------------------------------------------------------------------------------------

## Host: everybody plays this from now on.
func tell(what: String, args: Array) -> void:
	Game.horde.tell_boss(what, args)


## Everywhere, also on the host.
func hear(what: String, args: Array) -> void:
	match what:
		"move":
			begin(Move.unpack(args))
		"plate":
			if int(args[0]) < parts.size():
				_break(parts[int(args[0])], args[1])
		"bare":
			# This one was off before we got here: nothing falls, nothing bleeds.
			if int(args[0]) < parts.size():
				var p := parts[int(args[0])]
				if p.mesh:
					p.mesh.visible = false
				_break(p, Vector3.ZERO)
		"wave":
			ripple(args[0], float(args[1]), float(args[2]), float(args[3]), float(args[4]))
		"die":
			awake = true
			dead = true
			hp = 0.0
			_died = float(args[0])
			pos = args[1]
			yaw = float(args[2])
			Game.horde.parts.clear()
			for p in parts:
				if p.solid:
					p.solid.collision_layer = 0
			died()
		"half":
			Sfx.dale("boss%d_half" % (Game.run.act + 1), 2, 5.0)
		_:
			heard(what, args)


## Things only one kind of boss says.
func heard(_what: String, _args: Array) -> void:
	pass


## Host: for somebody who comes in half way.
func catch_up(peer: int) -> void:
	if not awake:
		return
	for i in parts.size():
		if parts[i].broken:
			Game.horde.tell_boss_to(peer, "bare", [i])
	if dead:
		Game.horde.tell_boss_to(peer, "die", [_died, pos, yaw])
	else:
		Game.horde.tell_boss_to(peer, "move", move.pack())
	Game.horde._boss_state.rpc_id(peer, _state())


func _state() -> PackedByteArray:
	var o := StreamPeerBuffer.new()
	o.put_float(max_hp)
	o.put_u16(roundi(share() * 65535.0))
	for p in parts:
		o.put_u8(0 if p.broken else clampi(ceili(p.hp / p.max_hp * 255.0), 1, 255))
	return o.data_array


func read_state(d: PackedByteArray) -> void:
	if not awake or dead or d.size() < 6 + parts.size():
		return
	var i := StreamPeerBuffer.new()
	i.data_array = d
	max_hp = maxf(i.get_float(), 1.0)
	hp = i.get_u16() / 65535.0 * max_hp
	for p in parts:
		p.max_hp = max_hp * plate_share(p)
		p.hp = i.get_u8() / 255.0 * p.max_hp


# --- Being hit ----------------------------------------------------------------------------------------------------------------

## Host: the sums. Everything counts towards the end, wherever it lands; plates decide how much.
func take(f: Foe, dmg: float, flags: int, dir: Vector3, slot: int) -> void:
	if dead or not awake:
		return
	var p := parts[f.part]
	if flags & Foe.FREEZE:
		_brittle = 3.0
	if _brittle > 0.0 and not p.broken:
		dmg *= 1.35
	var dot := _dot
	if flags & Foe.DOT == 0:
		if flags & Foe.IGNITE:
			_dot += dmg * 0.25 * Horde.lasting(slot) * f.lets_in(Element.FIRE_HIT)
		if flags & Foe.BLEED and p.broken:
			_dot += dmg * 0.3 * Horde.lasting(slot)
	dmg *= f.lets_in(flags)                     # What it sets off counts from the whole hit.
	Game.run.board.hurt_boss(minf(dmg, hp), slot, _dot - dot)
	hp -= dmg
	f.hit_by = slot
	if p.plate and not p.broken:
		p.hp -= dmg
		if p.hp <= 0.0:
			tell("plate", [f.part, dir])
			broke(p)
	_check()


func _check() -> void:
	if not _half and hp < max_hp * 0.5:
		_half = true
		tell("half", [])
	if hp <= 0.0 and not dead:
		hp = 0.0
		var g := grave()
		tell("die", [Net.now(), g[0], g[1]])


## Host: where it is going to lie, and which way.
func grave() -> Array:
	return [pos, yaw]


## Host: a plate came off. A moment to wince, and something to pick up.
func broke(_p: Part) -> void:
	pass


## Everywhere: the end of it.
func died() -> void:
	pass


## How fast this spot of it is going, when all of it goes somewhere at once.
func pace_at(_p: Vector3) -> Vector3:
	return Vector3.ZERO


## A car ran into it at speed.
func rammed(f: Foe, c: Car, closing: float, at: Vector3) -> void:
	var mine := c.slot == Net.my_slot
	Sfx.at("crash_heavy", at, clampf((closing - 25.0) * 0.12, -6.0, 3.0), 0.8)
	Game.vfx.dust(at, Vector3.UP, 1.4, 0.6)
	if parts[f.part].broken:
		Game.vfx.blood(at, -c.linear_velocity * 0.2 + Vector3.UP * 3.0, 16, "flesh")
		Sfx.at("gib_splat", at)
	else:
		Game.vfx.chunks("shell", at, -c.linear_velocity * 0.15 + Vector3.UP * 3.0, clampi(int(closing * 0.25), 3, 12))
	if mine:
		Game.cam.shake(clampf(closing * 0.012, 0.15, 0.6))
		Inputs.rumble(0.5, clampf(closing * 0.025, 0.3, 1.0), 0.2)


## Everywhere: the plate goes, what lives underneath is showing.
func _break(p: Part, dir: Vector3) -> void:
	if p.broken or not p.plate:
		return
	p.broken = true
	p.hp = 0.0
	p.foe.def = _def("guts")
	if p.mesh and p.mesh.visible:
		var l := Loose.new()
		l.node = _cast(p)
		add_child(l.node)
		l.node.top_level = true
		l.node.global_transform = _cast_at(p)
		var box := p.mesh.get_aabb()
		l.mid = box.get_center()
		l.flat = minf(box.size.x, minf(box.size.y, box.size.z)) * 0.5 * l.node.global_basis.get_scale().x
		var out := (p.foe.show - middle())
		out.y = 0.0
		l.vel = out.normalized() * randf_range(5.0, 9.0) + Vector3.UP * randf_range(6.0, 11.0) - dir * 3.0
		l.axis = Vector3(randf_range(-1, 1), randf_range(-0.4, 0.4), randf_range(-1, 1)).normalized()
		l.spin = randf_range(1.6, 3.6)
		_loose.append(l)
		p.mesh.visible = false
	if awake and not dead and dir != Vector3.ZERO:
		_open(p)


## Everywhere: what that looks and sounds like.
func _open(p: Part) -> void:
	var at := p.foe.show
	Game.vfx.chunks("shell", at, Vector3.UP * 4.0, 26)
	Game.vfx.blood(at, Vector3.UP * 4.0, 30, "flesh")
	for i in 8:
		Game.vfx.dust(at + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * p.r, Vector3.UP * 2.0, 2.4, 0.7, 0.9)
	Game.vfx.light(at, Color(1.0, 0.7, 0.4), 5.0, 18.0, 0.25)
	Sfx.at("crash_heavy", at, 4.0, 0.6)
	Sfx.at("gib_splat", at, 3.0, 0.7)
	Game.cam.shake(0.45, at)


## What of it there is to see on the table while people stand round it: the way it is standing or lying right now, without
## life. In the map's own metres.
func figure() -> Node3D:
	return null


## Behind the loading screen: shows for a moment what only turns up later in the fight.
func rehearse(_at: Vector3) -> void:
	pass


func rehearsed() -> void:
	pass


## The middle of the body, for things that fly away from it.
func middle() -> Vector3:
	return pos


## A copy of a plate that is not tied to the skeleton any more.
func _cast(p: Part) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = p.mesh.mesh
	for i in m.mesh.get_surface_count():
		m.set_surface_override_material(i, p.mesh.get_active_material(i))
	m.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	return m


func _cast_at(p: Part) -> Transform3D:
	return p.mesh.global_transform


func _def(kind: String) -> Content.EnemyDef:
	if not _defs.has(kind):
		var d := Content.EnemyDef.new()
		d.id = "boss"
		d.name = title
		d.stuff = "shell" if kind == "shell" else "flesh"
		d.height = 0.0
		d.radius = 1.0
		d.mass = 60.0
		d.elite = true
		d.brain = "boss"
		_defs[kind] = d
	return _defs[kind]


func add_part(id: String, bone: int, a: Vector3, b: Vector3, r: float, plate: bool, mesh: MeshInstance3D = null) -> Part:
	var p := Part.new()
	p.id = id
	p.bone = bone
	p.a = a
	p.b = b
	p.r = r
	p.plate = plate
	p.mesh = mesh
	p.foe.id = FIRST_ID + parts.size()
	p.foe.boss = self
	p.foe.part = parts.size()
	p.foe.def = _def("shell")
	p.foe.elite = true
	p.foe.size = r
	p.foe.state = Foe.S.MOVE
	p.solid = AnimatableBody3D.new()
	p.solid.sync_to_physics = false
	p.solid.collision_layer = SOLID | 4
	p.solid.collision_mask = 0
	p.solid.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	p.shape = CollisionShape3D.new()
	var c := CapsuleShape3D.new()
	c.radius = r
	c.height = a.distance_to(b) + r * 2.0
	p.shape.shape = c
	p.solid.add_child(p.shape)
	add_child(p.solid)
	p.solid.top_level = true
	parts.append(p)
	return p


## Where a bone is in the world.
func bone_at(_bone: int) -> Transform3D:
	return global_transform


func _follow() -> void:
	hub = pos + Vector3.UP * 8.5
	for p in parts:
		var xf := bone_at(p.bone)
		var a := xf * p.a
		var b := xf * p.b
		p.foe.cap_a = a
		p.foe.cap_b = b
		p.foe.show = (a + b) * 0.5
		p.foe.pos = p.foe.show
		p.foe.flash = maxf(0.0, p.foe.flash - 0.1)
		var up := (b - a)
		up = up.normalized() if up.length() > 0.02 else Vector3.UP
		var side := up.cross(Vector3.RIGHT if absf(up.x) < 0.9 else Vector3.FORWARD).normalized()
		p.solid.global_transform = Transform3D(Basis(side, up, side.cross(up)), p.foe.show)
		# A boot on its way down does not push cars through the table; what it does to them is settled elsewhere.
		var low := minf(a.y, b.y) - p.r - Game.ground(p.foe.show)
		p.shape.disabled = dead or (low < 3.0 and low < p.low - 0.02) or (low > 0.9 and low < 3.0)
		p.low = low


# --- What it does to cars -----------------------------------------------------------------------------------------------------

## Something heavy came down here.
func squash(at: Vector3, radius: float, dmg: float, out: float, up: float, cause: String, element := Element.NONE) -> void:
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive:
			continue
		var d := c.global_position - at
		if absf(d.y) > 4.5:
			continue
		d.y = 0.0
		var gap := maxf(d.length() - c.def.size.z * 0.35, 0.0)
		if gap > radius:
			continue
		var k := 1.0 - 0.5 * gap / radius
		var away := d.normalized() if d.length() > 0.1 else Vector3.RIGHT.rotated(Vector3.UP, randf() * TAU)
		Game.cars.hurt(c.slot, dmg * sting() * k, at, cause, away * out * k + Vector3.UP * up * k, element)


## Everywhere: a ring sets off over the ground.
func ripple(at: Vector3, t0: float, speed: float, reach: float, dmg: float) -> void:
	var w := Wave.new()
	w.at = at
	w.t0 = t0
	w.speed = speed
	w.reach = reach
	w.dmg = dmg
	_waves.append(w)
	var g := GroundWave.new()
	g.setup(at, t0, speed, reach)
	Game.arena.add_child(g)


func _run_waves(now: float) -> void:
	for i in range(_waves.size() - 1, -1, -1):
		var w := _waves[i]
		var r := (now - w.t0) * w.speed
		if r > w.reach + 2.0:
			_waves.remove_at(i)
			continue
		for c: Car in Game.cars.all.values():
			if not c.mine or not c.alive or w.past.has(c.slot):
				continue
			var d := c.global_position - w.at
			var flat := Vector2(d.x, d.z).length()
			if flat > r + 0.6:
				continue
			w.past[c.slot] = true
			if r - flat > 4.0:
				continue
			# Wheels on the ground, or as good as: that includes the pipe under it.
			var high := c.global_position.y - Game.ground(c.global_position)
			if c.in_pipe and c.grounded or high > -1.0 and high < 1.5:
				var away := Vector3(d.x, 0, d.z).normalized()
				Game.cars.hurt(c.slot, w.dmg * sting() * (1.0 - 0.4 * r / w.reach), w.at, quake, away * 7.0 + Vector3.UP * 9.0)


# --- Every tick ---------------------------------------------------------------------------------------------------------------

func _physics_process(dt: float) -> void:
	if Engine.get_physics_frames() % 2 != 0 or Game.arena.map == null:
		return
	dt *= 2.0
	_follow()
	var now := Net.now()
	_run_waves(now)
	if not _fed_up and too_long() > 0.0:
		_fed_up = true
		Sfx.dale("boss_fed_up", 2, 30.0)
		if Game.hud:
			Game.hud.title("%s HAS HAD ENOUGH" % title.to_upper(), "From here on everything hurts more. Him as well.", Look.RED)
	if not awake or not multiplayer.is_server():
		return
	if dead:
		_after(now)
		return
	_brittle = maxf(0.0, _brittle - dt)
	if _dot > 0.0:
		var bit := minf(_dot, (_dot / 2.5 + 4.0) * dt)
		_dot -= bit
		Game.run.board.burnt_boss(minf(bit, hp))
		hp -= bit
		_check()
	if Engine.get_physics_frames() % STATE_EVERY == 0 and Net.online:
		Game.horde._boss_state.rpc(_state())
	if dead or Game.run.phase != Run.P.BOSS:
		return
	if now >= _free:
		think(now)
	else:
		during(now)


## Host: what next?
func think(_now: float) -> void:
	pass


## Host: while it is busy.
func during(_now: float) -> void:
	pass


## Host: it is over. Give people time to look at it, then the prizes.
func _after(now: float) -> void:
	if now > _died + bury_secs() and Game.run.phase == Run.P.BOSS:
		Game.run.boss_died()


func bury_secs() -> float:
	return 5.0


## Everywhere: start playing a move.
func begin(m: Move) -> void:
	move = m
	_was = -1.0
	_t = 0.0


## True once, when the move gets to this moment.
func beat(at: float) -> bool:
	return _t >= at and _was < at


func _run_loose(dt: float) -> void:
	for i in range(_loose.size() - 1, -1, -1):
		var l := _loose[i]
		l.t += dt
		if l.t > 26.0:
			l.node.queue_free()
			_loose.remove_at(i)
			continue
		var n := l.node
		if l.t > 23.0:
			n.global_position.y -= dt * 1.2
			continue
		if l.bounces >= 4:
			continue
		var mid := n.global_transform * l.mid
		l.vel.y -= 22.0 * dt
		var next := mid + l.vel * dt
		var g := Game.ground(next) + l.flat
		if next.y < g and l.vel.y < 0.0:
			next.y = g
			l.bounces += 1
			if l.vel.y < -3.0:
				Sfx.at("crash_light", next, 0.0, 0.7)
				Game.vfx.chunks(crumbs, next, Vector3.UP * 3.0, 5)
				for k in 5:
					Game.vfx.dust(next, Vector3(randf_range(-3, 3), 0.5, randf_range(-3, 3)), 1.6, 0.6)
			l.vel = Vector3(l.vel.x * 0.5, -l.vel.y * 0.28, l.vel.z * 0.5)
			l.spin *= 0.45
		var turn := Quaternion(l.axis, l.spin * dt)
		n.global_basis = Basis(turn) * n.global_basis
		n.global_position += next - n.global_transform * l.mid
