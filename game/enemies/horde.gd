class_name Horde
extends Node3D
## Every enemy on the map. The host does the thinking and decides who is dead. Each machine judges for itself what its
## own cars hit and what hits them, so nobody dies to something they did not see.

signal died(f: Foe, slot: int, flags: int)
signal struck(f: Foe, dmg: float, flags: int, slot: int)

const RISE_SECS := 0.95
const DIRECT := 22.0
const SNAP_EVERY := 8                  ## Physics ticks between pictures of the horde: 15 a second.
const LATE := 0.13                     ## How far behind the host the others see it.
const CELLS := 112
const STRAY := 2.0                     ## How far somebody may have got since the grid was made, in metres.
const CROWDED := 110                   ## From this many on everybody thinks a little less often.
const S := Foe.S
const KIND_BULLET := 0
const KIND_PELLETS := 1
const KIND_ROCK := 2
const KIND_DYNAMITE := 3
const KIND_ACID := 4
const KIND_PLASMA := 5
const KIND_ROCKET := 6
const KIND_BOULDER := 7

enum Ev { WINDUP, SHOT, LOB, BOOM, DEATH, BLINK, GRIP, RAY, RIDE, WORM }
## What somebody is winding up for.
enum How { BLOW, SHOOT, THROW, LEAP, BEAM, RAY, HOWL }

## A saucer's beam: how wide it is, where a car counts as having got away, for how long it holds on, how high it hangs.
const BEAM_WIDE := 3.1
const BEAM_OUT := 4.7
const BEAM_SECS := 4.2
const BEAM_LOOK := 1.8                 ## Seconds it goes on looking for somebody once the light is on.
const CHASE := 27.0                    ## So fast the light can follow somebody: whoever drives flat out is just quicker, whoever does not is not.
## Nobody ever turns up in another place than the one he has walked to. So whoever is far from everybody runs, however slow he
## is otherwise, and nobody is left standing about where nobody is.
const HURRY := 15.0
const FROM := 40.0                     ## From so far away on he begins to...
const ALL_OUT := 80.0                  ## ...and from here on it is as fast as he can.
const CUT_OFF := 26.0                  ## Somebody who is further away than this and driving off has a grey gliding after him,
const GLIDE := 25.0                    ## so fast.
const CLAMBER := 8.0                   ## How fast somebody gets over what he could not get round...
const SCALES := 12.0                   ## ...and up a wall.
const HOVER := 8.5
const HOVER_HIGH := 14.0
## A walker's heat ray: how long it burns, how fast it creeps after somebody, how wide it is where it lands.
## All or nothing: how close somebody has to be before he tries, for how long he keeps it up, how well he turns while doing it.
const LUNGE_FROM := 15.0
const LUNGE_SECS := 1.4
const LUNGE_TURN := 2.6
const HOWL_SECS := 2.5
const RAY_SECS := 3.2
const RAY_SPEED := 17.0                ## How fast it creeps after somebody at first...
const RAY_FAST := 34.0                 ## ...and in the end: quicker than a car without nitro.
const RAY_WIDE := 1.5

var foes: Dictionary[int, Foe] = {}
var list: Array[Foe] = []
var parts: Array[Foe] = []             ## What can be hit on the boss. Empty while there is none, or it is asleep.
var flow := Flow.new()
var view: HordeView
var riders: Riders
var burrow: Burrow
var folk: FloorFolk                    ## Those of act three. They think for themselves.
var data: MapData
## Set by the director: later waves and bigger groups are tougher.
var hp_scale := 1.0
var big_scale := 1.0                  ## The big ones on top of that: one or two people have nobody to share them with.
var dmg_scale := 1.0
var pace := 1.0                       ## How fast they are, next to what stands in the table of enemies.
var lead := Vector2(0.45, 1.0)        ## Where they shoot: 0 is where a car is, 1 is where it is going to be.
var bends := 0.0                      ## ...and how much of a turn they have seen through: see Car.soon.
var calm := false                      ## Between waves nobody attacks.

var _next := 1
var _tick := 0
var _turn := 0
var _head := PackedInt32Array()
var _link := PackedInt32Array()
var _in_grid: Array[Foe] = []          ## Whom the numbers in there mean. Not `list`: that one moves up whenever somebody dies.
var _feet := PackedVector3Array()      ## Where they stood then: x, z, and in between how thick they are.
var _widest := 0.0                     ## The thickest of them, from the middle to the side.
var _parked: Array[Car] = []           ## Cars slow enough to be walked round.
var _walkers: Array[Foe] = []          ## Those with legs one can run into.
var _coming: Array[Foe] = []           ## Those who are throwing themselves at somebody just now.
var worms: Array[Foe] = []             ## Those who are long, and mostly not where they stand.
var _ev := StreamPeerBuffer.new()
var _hits := StreamPeerBuffer.new()
var _flow_t := 0.0
var _crowd: Dictionary[int, int] = {}
var _ram_rest: Dictionary[int, float] = {}
var _ray := PhysicsRayQueryParameters3D.new()
var _bumped: Dictionary[int, float] = {}  ## Until when a car of mine is not rammed again.
var _strikes: Array[Array] = []        ## [time, foe id, slot] waiting to land on my cars
var _perched: Dictionary[int, float] = {} ## Per car: seconds on top of the table's edge.
var lunges := 0                        ## How often somebody has tried, for tests.
var _tries: Dictionary[int, float] = {}   ## Per car: when the next one may throw himself at it.
var _pounces: Dictionary[int, float] = {} ## ...and when the next of a pack may jump at it.


func _init() -> void:
	name = "Horde"
	_head.resize(CELLS * CELLS)
	_head.fill(-1)
	_ray.collision_mask = 1 | 4


func _ready() -> void:
	view = HordeView.new()
	view.horde = self
	add_child(view)
	riders = Riders.new()
	riders.horde = self
	add_child(riders)
	burrow = Burrow.new()
	burrow.horde = self
	add_child(burrow)
	folk = FloorFolk.make(self)
	add_child(folk)


## The same crowd as small as the table it stands on, while people stand round it. Or back again.
func lay_on_table(on: bool) -> void:
	view.lay_on_table(on)


func open(map: GameMap) -> void:
	clear()
	data = map.data
	flow.finish()
	flow = map.flow
	flow.fresh()


func clear() -> void:
	for f in list:
		if f.node:
			f.node.queue_free()
	foes.clear()
	list.clear()
	worms.clear()
	_head.fill(-1)
	_in_grid.clear()
	_walkers.clear()
	_coming.clear()
	burrow.clear()
	folk.clear()
	for f in parts:
		foes[f.id] = f
	_strikes.clear()
	_ram_rest.clear()
	for c: Car in Game.cars.all.values() if Game.cars else []:
		c.riders.clear()
	if view:
		view.clear()


func _exit_tree() -> void:
	flow.finish()


func count() -> int:
	return list.size()


# --- Coming and going -------------------------------------------------------------------------------------------------

## Host only. Everyone else hears about it from the next picture.
func spawn(id: String, at: Vector3, elite := false) -> Foe:
	var d := Content.enemies[id]
	var f := _make(_next, d, elite)
	_next = _next % 65000 + 1
	f.max_hp = health_of(d, elite) * (f.kind.more() if f.kind else 1.0)
	f.hp = f.max_hp
	if d.flies:
		f.alt = 45.0                            # Out of the sky, and not for a moment off the ground.
		at.y += f.alt
	f.pos = at
	f.show = at
	f.last_try = at
	f.state = S.RISE
	f.ready_at = Net.now() + RISE_SECS + randf_range(0.2, 1.0)
	f.side = 1.0 if randf() < 0.5 else -1.0
	f.wander = randf() * TAU
	var c := Game.cars.nearest_alive(at)
	if c:
		f.yaw = atan2(-(c.global_position.x - at.x), -(c.global_position.z - at.z))
	else:
		f.yaw = randf() * TAU
	f.show_yaw = f.yaw
	return f


## `elite`: a big one of a kind that is not big by nature.
func health_of(d: Content.EnemyDef, elite: bool) -> float:
	return d.hp * hp_scale * (3.2 if elite and not d.elite else 1.0) * (big_scale if elite or d.elite else 1.0)


func _make(id: int, d: Content.EnemyDef, elite: bool) -> Foe:
	var f := Foe.new()
	f.id = id
	f.def = d
	f.elite = elite or d.elite
	var r := fmod(id * 0.618034, 1.0)
	f.size = d.scale * lerpf(0.93, 1.09, r) * (1.35 if elite and not d.elite else 1.0)
	f.anim_t = r * 3.0
	f.kind = folk.kinds.get(d.brain)
	view.dress(f)
	foes[id] = f
	list.append(f)
	if f.digs:
		f.under = true
		worms.append(f)
	return f


func _drop(f: Foe) -> void:
	f.alive = false
	_unseat(f)
	foes.erase(f.id)
	list.erase(f)
	worms.erase(f)
	if f.node:
		f.node.queue_free()
		f.node = null


# --- Questions other systems ask ----------------------------------------------------------------------------------------

func _rebuild_grid() -> void:
	_head.fill(-1)
	_in_grid.assign(list)
	if _link.size() < _in_grid.size():
		_link.resize(_in_grid.size() + 32)
		_feet.resize(_link.size())
	_walkers.clear()
	_coming.clear()
	_widest = 0.0
	var now := Net.now()
	for i in _in_grid.size():
		var f := _in_grid[i]
		if f.state == S.LEAP or f.state == S.LUNGE or f.air_till > now:
			_coming.append(f)
		if f.digs:
			continue
		if f.strides:
			_walkers.append(f)
		if f.wide > _widest:
			_widest = f.wide
		_feet[i] = Vector3(f.pos.x, f.wide, f.pos.z)
		var p := f.show
		var c := clampi(int((p.z + 224.0) * 0.25), 0, CELLS - 1) * CELLS + clampi(int((p.x + 224.0) * 0.25), 0, CELLS - 1)
		_link[i] = _head[c]
		_head[c] = i


## Everybody alive within `r` of a point, measured to their edge.
func near(p: Vector3, r: float) -> Array[Foe]:
	var out: Array[Foe] = []
	var side := r + _widest + STRAY
	var x0 := clampi(int((p.x - side + 224.0) * 0.25), 0, CELLS - 1)
	var x1 := clampi(int((p.x + side + 224.0) * 0.25), 0, CELLS - 1)
	var z0 := clampi(int((p.z - side + 224.0) * 0.25), 0, CELLS - 1)
	var z1 := clampi(int((p.z + side + 224.0) * 0.25), 0, CELLS - 1)
	for z in range(z0, z1 + 1):
		for c in range(z * CELLS + x0, z * CELLS + x1 + 1):
			var i := _head[c]
			while i >= 0:
				var f := _in_grid[i]
				i = _link[i]
				var d := f.show - p
				d.y = maxf(absf(d.y + f.chest) - f.tall * 0.5, 0.0)
				var rr := r + f.wide
				if d.length_squared() < rr * rr and f.alive and f.doomed <= 0.0:
					out.append(f)
	for f in worms:
		if f.alive and not f.under and f.doomed <= 0.0 and f.core(p).distance_to(p) < r + f.radius():
			out.append(f)
	if not parts.is_empty():
		var f := _part_near(p, r)
		if f:
			out.append(f)
	return out


## Of somebody big only the closest piece counts: one bang is one hit, however many pieces it reaches.
func _part_near(p: Vector3, r: float) -> Foe:
	var b := parts[0].boss
	if p.distance_to(b.hub) > r + b.bulk:
		return null
	var best: Foe = null
	var bd := r
	for f in parts:
		if not f.alive or f.broad:
			continue
		var d := f.skin(p)
		if d < bd:
			bd = d
			best = f
	var skin := b.surface_near(p, bd)
	return best if skin.is_empty() else skin[1] as Foe


func nearest(p: Vector3, r: float, skip: Dictionary = {}) -> Foe:
	var best: Foe = null
	var bd := r * r
	for f in list:
		var d := Vector3(f.show.x, f.show.y + f.chest, f.show.z).distance_squared_to(p) if f.spine.is_empty() else f.core(p).distance_squared_to(p)
		if d < bd and f.alive and not f.under and f.doomed <= 0.0 and f.state != S.RISE and not skip.has(f.id):
			bd = d
			best = f
	if not parts.is_empty() and not parts.any(func(f: Foe) -> bool: return skip.has(f.id)):
		var f := _part_near(p, sqrt(bd))
		if f:
			best = f
	return best


## The best thing to shoot from here: close, and not behind a wall. A gun on a roof cannot reach whoever hangs on the car
## under it: that is `mine`.
func target_for(from: Vector3, reach: float, facing := Vector3.ZERO, spread := -1.0, mine := -1) -> Foe:
	var best: Foe = null
	var bs := 1e9
	var far := reach + 24.0                 # Nobody is longer than that.
	for f in list:
		if f.show.distance_squared_to(from) > far * far:
			continue
		if not f.alive or f.under or f.doomed > 0.0 or (f.state == S.RISE and f.t < 0.5) or (mine >= 0 and f.rides == mine):
			continue
		var to := f.centre() - from
		var d := to.length()
		if d > reach:
			continue
		var s := d * (0.75 if f.elite else 1.0)
		if facing != Vector3.ZERO:
			var k := to.dot(facing) / maxf(d, 0.01)
			if k < spread:
				continue
			s *= 1.6 - k * 0.6
		if s < bs:
			bs = s
			best = f
	for f in parts:
		if not f.alive or f.broad:
			continue
		var to := f.show - from
		var d := maxf(to.length() - f.size, 0.1)
		if d > reach:
			continue
		# Goes for the soft spots.
		var s := d * (0.8 if f.def.stuff == "shell" else 0.45)
		if facing != Vector3.ZERO:
			var k := to.normalized().dot(facing)
			if k < spread:
				continue
			s *= 1.6 - k * 0.6
		if s < bs:
			bs = s
			best = f
	if best and not clear_line(from, best.centre()):
		return null
	return best


func clear_line(a: Vector3, b: Vector3) -> bool:
	_ray.from = a
	_ray.to = b
	return get_world_3d().direct_space_state.intersect_ray(_ray).is_empty()


## Every enemy along a line, nearest first: [distance, foe].
func along(from: Vector3, dir: Vector3, reach: float, pad := 0.0) -> Array[Array]:
	var out: Array[Array] = []
	# Only the squares the line goes over and those next to it, row by row.
	var side := pad + _widest + STRAY
	var ax := from.x + 224.0
	var az := from.z + 224.0
	var bx := ax + dir.x * reach
	var bz := az + dir.z * reach
	for z in range(clampi(int((minf(az, bz) - side) * 0.25), 0, CELLS - 1), clampi(int((maxf(az, bz) + side) * 0.25), 0, CELLS - 1) + 1):
		var xa := ax
		var xb := bx
		if absf(dir.z) > 0.02:
			# How far along the line this row begins and ends.
			var k0 := (z * 4.0 - side - az) / dir.z
			var k1 := (z * 4.0 + 4.0 + side - az) / dir.z
			xa += dir.x * clampf(minf(k0, k1), 0.0, reach)
			xb = ax + dir.x * clampf(maxf(k0, k1), 0.0, reach)
		var c0 := z * CELLS + clampi(int((minf(xa, xb) - side) * 0.25), 0, CELLS - 1)
		var c1 := z * CELLS + clampi(int((maxf(xa, xb) + side) * 0.25), 0, CELLS - 1)
		for c in range(c0, c1 + 1):
			var i := _head[c]
			while i >= 0:
				var f := _in_grid[i]
				i = _link[i]
				_on_line(f, from, dir, reach, pad, out)
	for f in worms:
		if f.spine.size() < 2:
			_on_line(f, from, dir, reach, pad, out)
		elif f.alive and not f.under and f.doomed <= 0.0:
			var at := _spine_along(f, from, dir, reach, pad)
			if at < reach:
				out.append([at, f])
	if not parts.is_empty():
		var got := _part_along(from, dir, reach, pad)
		if not got.is_empty():
			out.append(got)
	if out.size() > 1:
		out.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	return out


## Is he on the line? Then he goes on the list, with the distance.
func _on_line(f: Foe, from: Vector3, dir: Vector3, reach: float, pad: float, out: Array[Array]) -> void:
	var c := f.show
	c.y += f.mid
	var t := (c - from).dot(dir)
	if t < -1.0 or t > reach + 1.0:
		return
	var q := from + dir * t - c
	var r := f.wide + pad
	if q.x * q.x + q.z * q.z < r * r and absf(q.y) < f.half + pad and f.alive and not f.under and f.doomed <= 0.0:
		out.append([maxf(t - r * 0.7, 0.0), f])


## Where a line first touches somebody who is long and bent, in metres from its start. INF: nowhere.
func _spine_along(f: Foe, from: Vector3, dir: Vector3, reach: float, pad: float) -> float:
	var to := from + dir * reach
	var r := f.radius() * 0.8 + pad
	var best := INF
	for i in f.spine.size() - 1:
		var q := Geometry3D.get_closest_points_between_segments(from, to, f.spine[i], f.spine[i + 1])
		var off := q[0].distance_squared_to(q[1])
		if off < r * r:
			best = minf(best, maxf(from.distance_to(q[0]) - sqrt(r * r - off), 0.0))
	return best


## The first piece of the boss on a line.
func _part_along(from: Vector3, dir: Vector3, reach: float, pad: float) -> Array:
	var b := parts[0].boss
	var to := from + dir * (reach + 1.0)
	if Geometry3D.get_closest_point_to_segment(b.hub, from, to).distance_to(b.hub) > b.bulk + pad:
		return []
	var best: Foe = null
	var bd := reach + 0.5
	for f in parts:
		if not f.alive or f.broad:
			continue
		var q := Geometry3D.get_closest_points_between_segments(from, to, f.cap_a, f.cap_b)
		var r := f.size + pad
		var off := q[0].distance_squared_to(q[1])
		if off < r * r:
			var t := maxf(from.distance_to(q[0]) - sqrt(r * r - off), 0.0)
			if t < bd:
				bd = t
				best = f
	var skin := b.surface_along(from, dir, bd)
	if not skin.is_empty():
		return skin
	return [bd, best] if best else []


# --- Getting hurt -------------------------------------------------------------------------------------------------------

const HIT_BYTES := 13                ## One hit on the wire: id, damage, flags, what it is made of, direction, push, who.
const HOME_RUN := 165.0              ## The push of a Rounders Bat. Somebody of ordinary weight leaves at 13 m/s.


## Something of mine hit an enemy. It shows at once here; the host does the sums. True when this should have killed it.
func hit(f: Foe, dmg: float, flags: int, dir: Vector3, knock: float, slot: int) -> bool:
	if not f.alive or f.under or f.doomed > 0.0:
		return false
	# A riot shield stops whatever comes from the front, except things that go off.
	if f.def.brain == "shield" and flags & (Foe.BLAST | Foe.DOT | Foe.RAM | Foe.PIERCE_SHIELD) == 0 and f.stun <= 0.0:
		var face := Vector3(-sin(f.show_yaw), 0, -cos(f.show_yaw))
		if face.dot(-dir) > 0.45:
			dmg *= 0.18
			knock = 0.0
			view.clang(f, dir)
	if f.boss:
		dmg *= f.boss.worth(f) * f.boss.fed_up()
	if f.kind:
		dmg *= f.kind.worth(f, flags, dir)
	if flags & Foe.HOME:
		knock = maxf(knock, HOME_RUN)
	if slot >= 0:
		dmg *= HouseRules.of("dmg")
	dmg *= _soaked(f, flags)
	# What it shrugs off is taken away once, by whoever does the sums. Here it is only for the eye.
	var felt := dmg * f.lets_in(flags)
	# A scratch glints, a proper hit lights up.
	f.flash = maxf(f.flash, clampf(0.3 + 1.7 * felt / maxf(f.max_hp, 1.0), 0.3, 1.0) if flags & Foe.DOT == 0 else 0.2)
	f.last_hit = Net.now()
	struck.emit(f, felt, flags, slot)
	if multiplayer.is_server():
		_take(f, dmg, flags, dir, knock, slot)
		return not f.alive
	_hits.put_u16(f.id)
	_hits.put_half(dmg)
	_hits.put_u16(flags & 0xFFFF)
	_hits.put_u8(Element.of(flags))
	_hits.put_8(roundi(dir.x * 127.0))
	_hits.put_8(roundi(dir.y * 127.0))
	_hits.put_8(roundi(dir.z * 127.0))
	_hits.put_half(knock)
	_hits.put_u8(slot)
	if f.boss:
		return false
	f.hp -= felt
	if f.kind and f.kind.spared(f, flags, dir, knock):
		return false
	if f.hp <= 0.0:
		f.doomed = 0.9
		view.death(f, flags, dir, knock)
		return true
	return false


@rpc("any_peer", "call_remote", "reliable", 2)
func _hits_in(d: PackedByteArray) -> void:
	if not multiplayer.is_server():
		return
	var from := multiplayer.get_remote_sender_id()
	var i := StreamPeerBuffer.new()
	i.data_array = d
	while i.get_available_bytes() >= HIT_BYTES:
		var id := i.get_u16()
		var dmg := i.get_half()
		var flags := i.get_u16()
		var made := i.get_u8()
		var dir := Vector3(i.get_8() / 127.0, i.get_8() / 127.0, i.get_8() / 127.0)
		var knock := i.get_half()
		var slot := i.get_u8()
		var f: Foe = foes.get(id)
		if f == null or not is_finite(dmg) or not is_finite(knock) or not Net.players.has(slot) or Net.players[slot].peer != from:
			continue
		if made > Element.ELECTRIC:
			continue
		flags |= Element.hit(made)
		f.flash = maxf(f.flash, 0.7)
		dmg = clampf(dmg, 0.0, 20000.0) * _soaked(f, flags)
		if f.alive:
			struck.emit(f, dmg * f.lets_in(flags), flags, slot)
		_take(f, dmg, flags, dir, clampf(knock, 0.0, 200.0), slot)


## Host: the sums. `dmg` is what arrives, before anybody shrugs anything off: fires and wounds are as bad as the hit was.
func _take(f: Foe, dmg: float, flags: int, dir: Vector3, knock: float, slot: int) -> void:
	if not f.alive:
		return
	if f.boss:
		if slot >= 0:
			f.boss.take(f, dmg, flags, dir, slot)
		return
	var lost := dmg * f.lets_in(flags)          # What it sets off counts from the whole hit.
	Game.run.board.hurt(f, minf(lost, f.hp), slot)
	f.hp -= lost
	f.hit_by = slot
	if flags & Foe.IGNITE:
		f.burn = maxf(f.burn, 3.5)
		f.burn_dps = maxf(f.burn_dps * 0.6, 0.0) + maxf(dmg * 0.35, 6.0) * lasting(slot) * (f.kind.burns if f.kind else 1.0)
		f.burn_by = slot
	if flags & Foe.BLEED:
		f.bleed = 3.0
		f.bleed_dps = maxf(f.bleed_dps, 0.0) + dmg * 0.2 * lasting(slot)
		f.bleed_by = slot
	if flags & Foe.SLOW:
		f.slow = 2.2
	if flags & Foe.STUCK:
		f.stuck = 3.5
		var b: Build = Game.cars.builds.get(slot)
		if b and b.mark("glue_gun") >= 5:
			f.soaked = 3.5
	if flags & Foe.STUN:
		f.stun = maxf(f.stun, 1.1 if f.def.mass < 1.0 or f.def.brain == "stride" else 0.5)
	if flags & Foe.FREEZE:
		f.frost = maxf(f.frost, 3.2 if f.def.mass < 1.0 else 1.4)
	if f.kind and f.kind.spared(f, flags, dir, knock):
		return
	if f.hp <= 0.0 or (flags & Foe.EXECUTE and f.hp < f.max_hp * _finish_at(slot)):
		_kill(f, slot, flags, dir, knock)
		return
	if f.def.brain == "burrow":
		return                              # Pushing it gets nobody anywhere.
	var push := knock * 0.08 / maxf(f.def.mass, 0.05)
	if f.rides >= 0 and flags & (Foe.LIFT | Foe.STUN | Foe.FREEZE | Foe.BLAST | Foe.HOME):
		riders.let_go(f)
		f.state = S.MOVE
	if push > 0.4 and not f.def.flies and f.state != S.HELD:
		if push > 5.5 or flags & Foe.LIFT:
			throw(f, Vector3(dir.x, 0, dir.z).normalized() * minf(push, 26.0) + Vector3.UP * clampf(push * 0.45, 3.0, 12.0))
		else:
			f.vel += Vector3(dir.x, 0, dir.z) * push
	elif f.def.flies:
		f.vel += dir * minf(push, 14.0)


## How much worse fire and bleeding are when this car is behind them.
static func lasting(slot: int) -> float:
	var b: Build = Game.cars.builds.get(slot)
	return b.dot if b else 1.0


## The best glue goes in deep: whoever stands in it takes more from everything that is not glue itself. Host only, for
## everybody's hits.
static func _soaked(f: Foe, flags: int) -> float:
	return 1.3 if f.soaked > 0.0 and flags & Foe.DOT == 0 else 1.0


## A katana on the bonnet: below this share of their health, one ram is enough.
func _finish_at(slot: int) -> float:
	var b: Build = Game.cars.builds.get(slot)
	return Build.finish_at(b.fx("execute")) if b else 0.0


func throw(f: Foe, v: Vector3) -> void:
	if f.def.brain == "burrow":
		return
	if f.def.mass > 1.2:
		f.vel += v * 0.15
		return
	f.vel = v
	f.bowled.clear()
	if f.state != S.THROWN:
		f.state = S.THROWN
		f.t = 0.0


## Thrown off a car. It hurts, and whoever does not survive it goes on the driver's account.
func shaken_off(f: Foe, slot: int, dir: Vector3) -> void:
	var b: Build = Game.cars.builds.get(slot)
	_take(f, 26.0 * (b.flip if b else 1.0) * HouseRules.of("dmg"), Foe.RAM, dir, 0.0, slot)


func _kill(f: Foe, slot: int, flags: int, dir: Vector3, power: float) -> void:
	# What it still had on it can jump to others, and only the host knows.
	if f.burn > 0.0:
		flags |= Foe.IGNITE
	if f.bleed > 0.0:
		flags |= Foe.BLEED
	_ev.put_u8(Ev.DEATH)
	_ev.put_u16(f.id)
	_ev.put_8(slot)
	_ev.put_u16(flags & 0xFFFF)
	_ev.put_8(roundi(clampf(dir.x, -1, 1) * 127.0))
	_ev.put_8(roundi(clampf(dir.y, -1, 1) * 127.0))
	_ev.put_8(roundi(clampf(dir.z, -1, 1) * 127.0))
	_ev.put_u8(clampi(roundi(power * 3.0), 0, 255))
	_put_pos(f.pos)
	f.hp = 0.0
	f.alive = false
	if f.def.brain == "boom":
		_boom_event(f.pos + Vector3.UP * 0.8, f.def.reach, f.def.dmg * dmg_scale, 0)


## Host: everything goes, without rewards. End of a wave, end of a run.
func wipe() -> void:
	for f: Foe in list.duplicate():
		if f.alive:
			_kill(f, -1, Foe.DOT, Vector3.UP, 2.0)


# --- Messages -------------------------------------------------------------------------------------------------------------

func _put_pos(p: Vector3) -> void:
	_ev.put_16(roundi(clampf(p.x, -320, 320) * 100.0))
	_ev.put_16(roundi(clampf(p.y, -320, 320) * 100.0))
	_ev.put_16(roundi(clampf(p.z, -320, 320) * 100.0))


static func _get_pos(i: StreamPeerBuffer) -> Vector3:
	return Vector3(i.get_16() * 0.01, i.get_16() * 0.01, i.get_16() * 0.01)


func _boom_event(at: Vector3, radius: float, dmg: float, kind: int) -> void:
	_ev.put_u8(Ev.BOOM)
	_put_pos(at)
	_ev.put_half(radius)
	_ev.put_half(dmg)
	_ev.put_u8(kind)


@rpc("authority", "call_remote", "reliable", 2)
func _events(d: PackedByteArray) -> void:
	_play(d)


## Things that happened, on every machine including the host's.
func _play(d: PackedByteArray) -> void:
	var i := StreamPeerBuffer.new()
	i.data_array = d
	while i.get_available_bytes() > 0:
		match i.get_u8():
			Ev.WINDUP:
				var id := i.get_u16()
				var slot := i.get_8()
				var at := i.get_float()
				var how := i.get_u8()
				var f: Foe = foes.get(id)
				if f == null:
					continue
				view.windup(f, at - Net.now(), how)
				var c := Game.cars.get_car(slot)
				if c and c.mine:
					_strikes.append([at, id, slot])
			Ev.BLINK:
				var id := i.get_u16()
				var from := _get_pos(i)
				var to := _get_pos(i)
				var f: Foe = foes.get(id)
				if f:
					view.blinked(f, from, to)
			Ev.GRIP:
				var id := i.get_u16()
				var slot := i.get_8()
				var till := i.get_float()
				var f: Foe = foes.get(id)
				if f == null:
					continue
				var had := Game.cars.get_car(f.grip)
				if had and slot < 0:
					view.let_go(f, had, Net.now() > f.grip_till - 0.3)
				f.grip = slot
				f.grip_till = till
				var c := Game.cars.get_car(slot)
				if c:
					view.took_hold(f, c)
					if c.mine:
						c.hauler = f
			Ev.RIDE:
				var id := i.get_u16()
				var slot := i.get_8()
				var place := i.get_u8()
				var f: Foe = foes.get(id)
				var c := Game.cars.get_car(slot)
				if f == null or (c and f.seat == place and c.riders.has(f)):
					continue
				if f.rides >= 0:
					view.lost(f)
				_unseat(f)
				if c:
					f.rides = slot
					f.seat = place
					f.state = S.HELD
					f.t = 0.0
					f.gnaw = Riders.BITE
					c.riders.append(f)
					view.grabbed(f, c)
			Ev.WORM:
				var id := i.get_u16()
				var what := i.get_u8()
				var at := i.get_float()
				var p := _get_pos(i)
				var f: Foe = foes.get(id)
				if f and f.kind:
					f.kind.told(f, what, at, p)
				elif f:
					burrow.told(f, what, at, p)
			Ev.RAY:
				var id := i.get_u16()
				var slot := i.get_8()
				var at := i.get_float()
				var p := _get_pos(i)
				var f: Foe = foes.get(id)
				if f == null:
					continue
				f.ray_slot = slot
				f.ray_t0 = at
				f.ray_at = p
				f.ray_end = p
				f.ray_tick = 0.0
				view.took_aim(f, at - Net.now())
			Ev.SHOT:
				var id := i.get_u16()
				var kind := i.get_u8()
				var from := _get_pos(i)
				var dir := Vector3(i.get_16() / 32767.0, i.get_16() / 32767.0, i.get_16() / 32767.0)
				var speed := i.get_half()
				var dmg := i.get_half()
				var t := i.get_float()
				var f: Foe = foes.get(id)
				Game.shots.foe_shot(kind, from, dir, speed, dmg, Net.now() - t, f.def.id if f else "")
				if f:
					view.fired(f, from, dir, kind)
			Ev.LOB:
				var id := i.get_u16()
				var kind := i.get_u8()
				var from := _get_pos(i)
				var to := _get_pos(i)
				var secs := i.get_half()
				var dmg := i.get_half()
				var radius := i.get_half()
				var t := i.get_float()
				var f: Foe = foes.get(id)
				Game.shots.foe_lob(kind, from, to, secs, dmg, radius, Net.now() - t, 1.0, f.def.id if f else "")
				if f:
					view.threw(f)
			Ev.BOOM:
				var at := _get_pos(i)
				var radius := i.get_half()
				var dmg := i.get_half()
				Game.shots.foe_blast(at, radius, dmg, i.get_u8())
			Ev.DEATH:
				var id := i.get_u16()
				var slot := i.get_8()
				var flags := i.get_u16()
				var dir := Vector3(i.get_8() / 127.0, i.get_8() / 127.0, i.get_8() / 127.0)
				var power := i.get_u8() / 3.0
				var at := _get_pos(i)
				var f: Foe = foes.get(id)
				if f == null:
					continue
				f.pos = at
				if f.doomed <= 0.0:
					if not multiplayer.is_server():
						f.show = f.show.lerp(at, 0.5)
					view.death(f, flags, dir, power)
				_drop(f)
				died.emit(f, slot, flags)
			_:
				return


## Host: the big lamp of The Floor has gone out, or on again. Whoever has the switch calls this. Everybody sees what comes of it.
func lights(on: bool) -> void:
	folk.lights(on)


func tell_ride(f: Foe, slot: int, seat: int) -> void:
	_ev.put_u8(Ev.RIDE)
	_ev.put_u16(f.id)
	_ev.put_8(slot)
	_ev.put_u8(seat)


## Something that begins at a certain time in a certain place, for those with a file of their own: the worm and act three.
func tell_worm(f: Foe, what: int, at: float, p: Vector3) -> void:
	_ev.put_u8(Ev.WORM)
	_ev.put_u16(f.id)
	_ev.put_u8(what)
	_ev.put_float(at)
	_put_pos(p)


func _unseat(f: Foe) -> void:
	var c := Game.cars.get_car(f.rides) if f.rides >= 0 else null
	if c:
		c.riders.erase(f)
	f.rides = -1


# The boss comes and goes, this does not, so its messages always have an address.

func tell_boss(what: String, args: Array) -> void:
	_boss.rpc(what, args)


func tell_boss_to(peer: int, what: String, args: Array) -> void:
	_boss.rpc_id(peer, what, args)


@rpc("authority", "call_local", "reliable", 2)
func _boss(what: String, args: Array) -> void:
	if Game.boss:
		Game.boss.hear(what, args)


@rpc("authority", "call_remote", "unreliable", 3)
func _boss_state(d: PackedByteArray) -> void:
	if Game.boss:
		Game.boss.read_state(d)


func _send() -> void:
	if _ev.get_size() > 0:
		var d := _ev.data_array
		_ev = StreamPeerBuffer.new()
		if Net.online:
			_events.rpc(d)
		_play(d)
	if not Net.online or _tick % SNAP_EVERY != 0:
		return
	var o := StreamPeerBuffer.new()
	o.put_float(Net.now())
	o.put_u16(list.size())
	for f in list:
		o.put_u16(f.id)
		o.put_u8(f.def.index | (128 if f.elite and not f.def.elite else 0))
		o.put_16(roundi(clampf(f.pos.x, -234, 234) * 140.0))
		o.put_16(roundi(clampf(f.pos.y, -160, 160) * 200.0))
		o.put_16(roundi(clampf(f.pos.z, -234, 234) * 140.0))
		o.put_u8(roundi(fposmod(f.yaw, TAU) / TAU * 255.0))
		o.put_u8(f.state | (16 if f.burn > 0.0 else 0) | (32 if f.slow > 0.0 or f.stuck > 0.0 else 0) | (64 if f.frost > 0.0 else 0) | (128 if f.stun > 0.0 else 0))
		o.put_u8(clampi(ceili(f.hp / f.max_hp * 255.0), 0, 255))
		if o.get_size() > 1080:
			_picture.rpc(o.data_array)
			o = StreamPeerBuffer.new()
			o.put_float(Net.now())
			o.put_u16(list.size())
	_picture.rpc(o.data_array)


@rpc("authority", "call_remote", "unreliable", 3)
func _picture(d: PackedByteArray) -> void:
	if data == null:
		return
	var i := StreamPeerBuffer.new()
	i.data_array = d
	var t := i.get_float()
	i.get_u16()
	while i.get_available_bytes() >= 12:
		var id := i.get_u16()
		var type := i.get_u8()
		var p := Vector3(i.get_16() / 140.0, i.get_16() / 200.0, i.get_16() / 140.0)
		var yaw := i.get_u8() / 255.0 * TAU
		var bits := i.get_u8()
		var hp := i.get_u8() / 255.0
		var f: Foe = foes.get(id)
		if f == null:
			if (type & 127) >= Content.enemy_list.size():
				continue
			f = _make(id, Content.enemy_list[type & 127], type & 128 != 0)
			f.max_hp = health_of(f.def, type & 128 != 0)
			f.pos = p
			f.show = p
			f.show_yaw = yaw
			f.state = bits & 15
		if f.snaps.size() > 0 and f.snaps[f.snaps.size() - 1][0] >= t:
			continue
		f.seen = Net.now()
		var was := f.state
		f.state = (bits & 15) as Foe.S
		if f.state != was:
			f.t = 0.0
		f.burn = 0.5 if bits & 16 else 0.0
		f.slow = 0.5 if bits & 32 else 0.0
		f.frost = 0.5 if bits & 64 else 0.0
		f.stun = 0.5 if bits & 128 else 0.0
		f.hp = minf(f.hp, hp * f.max_hp) if Net.now() - f.last_hit < 0.3 else hp * f.max_hp
		f.snaps.append(PackedFloat32Array([t, p.x, p.y, p.z, yaw]))
		if f.snaps.size() > 8:
			f.snaps.pop_front()


# --- Every tick -------------------------------------------------------------------------------------------------------------

func _physics_process(dt: float) -> void:
	if data == null:
		return
	# Sixty times a second is plenty for people on foot; only the cars run at the full 120.
	_tick += 1
	if _tick % 2 != 0:
		return
	dt *= 2.0
	if _tick % 4 == 0:
		_rebuild_grid()
	_land_strikes()
	_touch()
	_run_rays(dt)
	_squeeze(dt)
	_ram()
	if multiplayer.is_server():
		_host_tick(dt)
	elif _hits.get_size() > 0 and _tick % 4 == 0:
		_hits_in.rpc_id(1, _hits.data_array)
		_hits = StreamPeerBuffer.new()


func _host_tick(dt: float) -> void:
	_flow_t -= dt
	flow.poll()
	if _flow_t <= 0.0 and not flow.busy():
		_flow_t = 0.22
		var pts := PackedVector2Array()
		for c in Game.cars.alive_cars():
			pts.append(Vector2(c.global_position.x, c.global_position.z))
		flow.request(pts)
	if _tick % 60 == 0:
		_crowd.clear()
		for f in list:
			_crowd[f.target] = _crowd.get(f.target, 0) + 1
			f.far = Game.cars.nearest_alive(f.pos, 85.0) == null
		_over_the_edge(0.5)
	_parked.clear()
	for c: Car in Game.cars.all.values():
		if c.speed_total() <= 12.0:
			_parked.append(c)
	var now := Net.now()
	# Everybody thinks twenty times a second, in a big crowd fifteen times, and those far from any car half as often. The
	# picture runs ahead in between.
	var share := 3 if list.size() < CROWDED else 4
	_turn = (_turn + 1) % (share * 2)
	for i in range(_turn % share, list.size(), share):
		var f := list[i]
		if f.far and (i / share + _turn / share) % 2 == 0:
			continue
		_think(f, minf(now - f.thought, 0.2) if f.thought > 0.0 else dt * share, now)
		f.thought = now
	_send()


func _think(f: Foe, dt: float, now: float) -> void:
	if not f.alive:
		return
	f.t += dt
	_conditions(f, dt)
	if not f.alive:
		return
	if f.def.brain == "burrow":
		burrow.think(f, dt, now)
		return
	if f.pull != Vector3.ZERO:
		f.vel += f.pull * dt
		f.pull = Vector3.ZERO
	if f.over != Vector3.INF and f.state == S.MOVE and f.rides < 0 and f.frost <= 0.0 and f.stun <= 0.0:
		_clamber(f, dt)
		return
	if f.kind and f.kind.think(f, dt, now):
		return
	if f.grip >= 0 and (f.state != S.STRIKE or f.stun > 0.0 or f.frost > 0.0):
		_let_go(f, now)
	if f.rides >= 0:
		riders.carry(f)
		return
	if f.frost > 0.0 or f.stun > 0.0:
		if f.state != S.THROWN and f.state != S.RISE:
			if f.def.flies:
				_sink(f, dt)
				return
			f.vel = f.vel.move_toward(Vector3.ZERO, 30.0 * dt)
			_step(f, dt)
			return
	if (f.state == S.WINDUP or f.state == S.STRIKE) and f.def.brain in ["abduct", "stride"]:
		if f.def.brain == "abduct":
			_beam(f, dt, now)
		else:
			_aim_ray(f, dt, now)
		return
	match f.state:
		S.RISE:
			if f.def.flies:
				f.alt = lerpf(f.alt, 8.0, 1.0 - exp(-2.2 * dt))
				f.pos.y = data.height(f.pos.x, f.pos.z) + f.alt
				if f.alt < 12.0:
					_go(f, S.MOVE)
			elif f.t > RISE_SECS or f.def.brain == "drive" or f.def.pack:
				_go(f, S.MOVE)
		S.THROWN:
			_ballistic(f, dt)
		S.DOWN:
			f.vel = f.vel.move_toward(Vector3.ZERO, 22.0 * dt)
			_step(f, dt)
			if f.t > 0.75:
				_go(f, S.MOVE)
		S.WINDUP:
			f.vel = f.vel.move_toward(Vector3.ZERO, 26.0 * dt)
			_face_target(f, dt)
			_settle(f, dt)
			if now >= f.ready_at:
				_strike(f, now)
		S.STRIKE:
			f.vel = f.vel.move_toward(Vector3.ZERO, 26.0 * dt)
			_settle(f, dt)
			if f.t > 0.35:
				_go(f, S.MOVE)
		S.LEAP:
			_ballistic(f, dt)
		S.LUNGE:
			_lunge(f, dt, now)
		S.HELD:
			_go(f, S.MOVE)                      # Nobody told the others whom it holds on to, so it does not.
		_:
			_brain(f, dt, now)


func _go(f: Foe, s: Foe.S) -> void:
	f.state = s
	f.t = 0.0


func _conditions(f: Foe, dt: float) -> void:
	if f.burn > 0.0:
		f.burn -= dt
		var heat := f.burn_dps * dt * f.lets_in(Element.FIRE_HIT)
		Game.run.board.hurt(f, minf(heat, f.hp), f.burn_by)
		f.hp -= heat
		if f.hp <= 0.0:
			_kill(f, f.burn_by, Foe.DOT | Foe.IGNITE | Element.FIRE_HIT, Vector3.UP, 1.0)
			return
		if f.burn <= 0.0:
			f.burn_dps = 0.0
	if f.bleed > 0.0:
		f.bleed -= dt
		Game.run.board.hurt(f, minf(f.bleed_dps * dt, f.hp), f.bleed_by)
		f.hp -= f.bleed_dps * dt
		if f.hp <= 0.0:
			_kill(f, f.bleed_by, Foe.DOT | Foe.BLEED, Vector3.UP, 1.0)
			return
		if f.bleed <= 0.0:
			f.bleed_dps = 0.0
	f.slow = maxf(0.0, f.slow - dt)
	f.stuck = maxf(0.0, f.stuck - dt)
	f.soaked = maxf(0.0, f.soaked - dt)
	f.frost = maxf(0.0, f.frost - dt)
	f.stun = maxf(0.0, f.stun - dt)


# --- Moving about ----------------------------------------------------------------------------------------------------------

func _target(f: Foe, now: float) -> Car:
	if now > f.look_at or f.target < 0:
		f.look_at = now + randf_range(0.7, 1.3)
		var best: Car = null
		var bs := 1e9
		for c in Game.cars.alive_cars():
			var s := c.global_position.distance_to(f.pos) + float(_crowd.get(c.slot, 0)) * 0.35 - (8.0 if c.slot == f.target else 0.0)
			if s < bs:
				bs = s
				best = c
		f.target = best.slot if best else -1
	var got := Game.cars.get_car(f.target)
	if got and not got.alive:
		f.target = -1
		return null
	return got


## Distance from a point to the bodywork.
static func car_gap(c: Car, p: Vector3) -> float:
	var l := c.global_transform.affine_inverse() * p
	var h := c.def.size * 0.5
	var q := Vector3(maxf(absf(l.x) - h.x, 0.0), maxf(absf(l.y - h.y) - h.y, 0.0), maxf(absf(l.z) - h.z, 0.0))
	return q.length()


func _blocked_between(a: Vector3, b: Vector3) -> bool:
	var d := Vector2(b.x - a.x, b.z - a.z)
	var n := int(d.length() / 2.5)
	for i in range(1, n):
		var k := float(i) / n
		if data.is_blocked(a.x + d.x * k, a.z + d.y * k):
			return true
	return false


func _brain(f: Foe, dt: float, now: float) -> void:
	var c := _target(f, now)
	if c == null:
		_mill_about(f, dt)
		return
	var to := c.global_position - f.pos
	var flat := Vector2(to.x, to.z)
	var d := flat.length()
	var ready := now >= f.ready_at and not calm
	var gap := car_gap(c, f.pos + Vector3(0, minf(f.tall * 0.5, 1.0), 0)) if d < f.def.reach + 6.0 else d
	if f.def.lunge > 0.0 and ready and now > f.lunge_at and _dares(f, c, to, d, now, dt):
		return
	match f.def.brain:
		"walk", "run", "bite", "boom", "brute":
			if ready and gap < f.def.reach:
				_wind(f, c, now)
				return
			if ready and f.def.throws and d > 13.0 and d < 44.0 and randf() < 1.1 * dt and clear_line(f.pos + Vector3(0, f.top() * 0.95, 0), c.middle()):
				_wind(f, c, now, How.THROW)
				return
			if ready and f.def.brain != "boom" and d < 32.0 and absf(to.y) > 4.0 and c.speed_total() < 9.0 and randf() < 0.4 * dt \
					and data.out_of_reach(c.global_position):
				_throw_rock(f, c, now)
				return
			var weave := 0.0
			if f.def.brain == "run" and d > 8.0:
				weave = sin(now * 2.6 + f.id) * 0.55
			_travel(f, dt, c, flat, d, to.y, f.def.speed * (1.0 + 0.12 * sin(f.id * 1.7)) * (1.45 if f.mad else 1.0), weave)
		"shoot", "shield":
			var sees := d < f.def.reach and absf(to.y) < 24.0
			if f.def.blinks and now > f.blink_at and _comes_at(c, flat, d):
				# Two times out of three it saw that coming.
				f.blink_at = now + 1.5
				if randf() < 0.66 and _blink(f, c, now):
					return
			if ready and sees and clear_line(f.pos + Vector3(0, f.top() * 0.8, 0), c.middle()):
				_wind(f, c, now, How.SHOOT)
				return
			if f.def.brain == "shield" and d > 7.0:
				_travel(f, dt, c, flat, d, to.y, f.def.speed, 0.0)
			elif d < f.def.reach * 0.32:
				_wish(f, dt, -flat / maxf(d, 0.1) * f.def.speed)
				_face_target(f, dt)
			elif d < f.def.reach * 0.7:
				# Circle and look for a gap between shots.
				var side := Vector2(-flat.y, flat.x) / maxf(d, 0.1) * f.side
				if fmod(now + f.id, 7.0) < 0.05:
					f.side = -f.side
				_wish(f, dt, side * f.def.speed * 0.6)
				_face_target(f, dt)
			else:
				_travel(f, dt, c, flat, d, to.y, f.def.speed, 0.0)
		"lob", "spit":
			if ready and d < f.def.reach and d > 8.0:
				_wind(f, c, now, How.THROW)
				return
			if ready and f.def.brain == "spit" and gap < _arm(f):
				_wind(f, c, now)
				return
			if d < 14.0:
				_wish(f, dt, -flat / maxf(d, 0.1) * f.def.speed * 1.2)
			elif d < f.def.reach * 0.75:
				_wish(f, dt, Vector2(-flat.y, flat.x) / d * f.side * f.def.speed * 0.4)
				_face_target(f, dt)
			else:
				_travel(f, dt, c, flat, d, to.y, f.def.speed, 0.0)
		"leap":
			if ready and gap < _arm(f):
				_wind(f, c, now)
				return
			if f.def.pack:
				if _hunt(f, dt, c, flat, d, to.y, gap, ready, now):
					return
			elif ready and d > 3.0 and absf(to.y) < 7.0 and minf(gap, _gap_then(f, c, f.def.windup)) < f.def.reach:
				_wind(f, c, now, How.LEAP)
				return
			_travel(f, dt, c, flat, d, to.y, f.def.speed * (1.25 if f.mad else 1.0), sin(now * 3.1 + f.id) * 0.4)
		"drone":
			_fly_about(f, dt, c, to, d, now, ready)
			return
		"drive":
			_drive_about(f, dt, c, flat, d, now, ready)
			return
		"abduct":
			_stalk(f, dt, c, now, ready)
			return
		"stride":
			if ready and d < f.def.reach and d > 11.0 and clear_line(f.pos + Vector3(0, f.top() * 0.9, 0), c.middle()):
				_light_up(f, c, flat, d, now)
				return
			_travel(f, dt, c, flat, d, to.y, f.def.speed, 0.0)
		_:
			_travel(f, dt, c, flat, d, to.y, f.def.speed, 0.0)
	_step(f, dt)


## How far away somebody will be in a moment, if he goes on like this. Whoever only looks at where a car is jumps behind it.
func _gap_then(f: Foe, c: Car, secs: float) -> float:
	var to := c.global_position + c.soon(secs, bends) - f.pos
	return Vector2(to.x, to.z).length()


## A pack does not queue up. It goes round you, runs along when you drive, and the one you are not looking at jumps first.
## True when that is all for this time.
func _hunt(f: Foe, dt: float, c: Car, flat: Vector2, d: float, dy: float, gap: float, ready: bool, now: float) -> bool:
	if f.howls and f.t > 0.6:
		f.howls = false
		_wind(f, c, now, How.HOWL, HOWL_SECS)
		return true
	var way := flat / maxf(d, 0.1)
	var seen := Vector2(-c.global_basis.z.x, -c.global_basis.z.z).dot(-way)
	if ready and gap < f.def.reach and d > 3.0 and absf(dy) < 7.0 and now > _pounces.get(c.slot, -9.0) \
			and (seen < 0.35 or c.speed_total() < 5.0) and c.riders.size() < Riders.room(c):
		_pounces[c.slot] = now + randf_range(0.5, 1.0)
		_wind(f, c, now, How.LEAP)
		return true
	if d > 17.0 or absf(dy) > 5.0 or _blocked_between(f.pos, c.global_position):
		return false
	if fmod(now + f.id * 1.7, 5.0) < 0.05:
		f.side = -f.side
	var v := (Vector2(-way.y, way.x) * f.side + way * clampf((d - 9.0) * 0.22, -0.9, 0.9)).normalized() * f.def.speed * 0.72
	_wish(f, dt, (v + Vector2(c.linear_velocity.x, c.linear_velocity.z) * 0.55).limit_length(f.def.speed * 1.15))
	_step(f, dt)
	return true


## Close enough, nothing in between, and not everybody at once: now or never.
func _dares(f: Foe, c: Car, to: Vector3, d: float, now: float, dt: float) -> bool:
	var from := LUNGE_FROM * (1.0 + (f.def.lunge - 13.0) * 0.03)
	if d > from or d < 3.0 or absf(to.y) > 2.2 or now < _tries.get(c.slot, -9.0) or c.riders.size() >= Riders.room(c):
		return false
	if randf() > (5.0 if f.mad else 2.4) * dt or _blocked_between(f.pos, c.global_position):
		return false
	# The more of them there are, the more often one tries it.
	_tries[c.slot] = now + randf_range(0.35, 0.8) / (1.0 + 0.12 * minf(_crowd.get(c.slot, 0), 25.0)) * (0.5 if f.mad else 1.0)
	lunges += 1
	f.lunge_end = now + LUNGE_SECS
	f.yaw = atan2(-to.x, -to.z)
	_go(f, S.LUNGE)
	return true


## He runs for where the car is going to be, faster than he looks, and cannot turn well while he does it.
func _lunge(f: Foe, dt: float, now: float) -> void:
	var c := Game.cars.get_car(f.target)
	var done := c == null or not c.alive or calm or now > f.lunge_end
	if not done:
		var to := c.global_position - f.pos
		var secs := minf(Vector2(to.x, to.z).length() / f.def.lunge, 0.7)
		var at := to + c.linear_velocity * secs * 0.9
		var fwd := Vector2(-sin(f.yaw), -cos(f.yaw))
		f.yaw = rotate_toward(f.yaw, atan2(-at.x, -at.z), LUNGE_TURN * dt)
		var v := Vector2(f.vel.x, f.vel.z).move_toward(fwd * f.def.lunge * (0.5 if f.slow > 0.0 or f.stuck > 0.0 else 1.0), 70.0 * dt)
		f.vel.x = v.x
		f.vel.z = v.y
		done = f.t > 0.4 and Vector2(to.x, to.z).dot(fwd) < -1.5
		if f.def.brain == "boom" and car_gap(c, f.pos + Vector3.UP) < 2.6:
			_wind(f, c, now)
			f.ready_at = now + 0.22
			return
	if done:
		# Missed. He needs a moment.
		f.lunge_at = now + randf_range(2.6, 5.5) * (0.5 if f.mad else 1.0)
		f.ready_at = maxf(f.ready_at, now + 0.7)
		f.vel *= 0.4
		_go(f, S.MOVE)
		return
	_step(f, dt)


func _mill_about(f: Foe, dt: float) -> void:
	f.wander += randf_range(-1.0, 1.0) * dt
	var v := Vector2.from_angle(f.wander) * f.def.speed * 0.25
	if f.def.flies:
		f.vel = f.vel.lerp(Vector3(v.x, 0, v.y), 1.0 - exp(-2.0 * dt))
		f.pos += f.vel * dt
		return
	_wish(f, dt, v)
	_step(f, dt)


func _travel(f: Foe, dt: float, c: Car, flat: Vector2, d: float, dy: float, spd: float, weave: float) -> void:
	var dir := Vector2.ZERO
	if d < DIRECT and absf(dy) < 4.0 and not _blocked_between(f.pos, c.global_position):
		dir = flat / maxf(d, 0.01)
	else:
		dir = flow.dir(f.pos.x, f.pos.z)
		if dir == Vector2.ZERO:
			dir = flat / maxf(d, 0.01)
	if weave != 0.0:
		dir = dir.rotated(weave)
	if d < 1.2:
		dir = Vector2.ZERO
	spd = maxf(spd, lerpf(spd, HURRY, smoothstep(FROM, ALL_OUT, d)))
	if f.def.blinks and d > CUT_OFF and c.speed_total() > 15.0 and flat.dot(Vector2(c.linear_velocity.x, c.linear_velocity.z)) > 0.0:
		spd = maxf(spd, GLIDE)
	_wish(f, dt, dir * spd)
	# Going nowhere for a while: straight over it, then.
	f.stuck_t += dt
	if f.stuck_t > 1.6:
		if f.pos.distance_squared_to(f.last_try) < 1.0 and d > 9.0 and f.stuck <= 0.0 and f.slow <= 0.0:
			f.strikes += 1
			f.side = -f.side
			f.vel += Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * spd
			if f.strikes >= 2:
				f.strikes = 0
				_climb_on(f)
		else:
			f.strikes = 0
		f.last_try = f.pos
		f.stuck_t = 0.0


## Whatever it is that he cannot get round, he goes over it to where the way goes on.
func _climb_on(f: Foe) -> void:
	var p := flow.way_on(f.pos.x, f.pos.z)
	if p.is_finite():
		f.over = data.on_ground(p.x, p.y)


## Straight there, over everything. A wall takes as long as it is high.
func _clamber(f: Foe, dt: float) -> void:
	var to := Vector2(f.over.x - f.pos.x, f.over.z - f.pos.z)
	var d := to.length()
	if d > 50.0 or d < 0.3 and absf(data.height(f.pos.x, f.pos.z) - f.pos.y) < 0.3:
		f.over = Vector3.INF
		f.last_try = f.pos
		f.stuck_t = 0.0
		f.vel = Vector3.ZERO
		return
	var way := to / maxf(d, 0.01)
	var was := f.pos
	var k := (0.5 if f.slow > 0.0 else 1.0) * (0.22 if f.stuck > 0.0 else 1.0) * pace
	var high := SCALES * k * dt
	var step := minf(CLAMBER * k * dt, d) / 4.0
	for i in 4:
		var x := f.pos.x + way.x * step
		var z := f.pos.z + way.y * step
		var ground := data.height(x, z) if not data.is_hole(x, z) else maxf(f.over.y, f.pos.y)
		var rise := ground - f.pos.y
		f.pos.y += clampf(rise, -high, high)
		if absf(rise) > high:
			break                               # Hangs on the wall, and goes on from there.
		high -= absf(rise)
		f.pos.x = x
		f.pos.z = z
	f.vel = (f.pos - was) / maxf(dt, 0.001)
	if d > 0.3:
		f.yaw = rotate_toward(f.yaw, atan2(-way.x, -way.y), 9.0 * dt)


## Host: out of the ground somewhere else. For those who have gone into it before everybody's eyes.
func come_up(f: Foe, at: Vector3) -> void:
	f.pos = at
	f.show = at
	f.last_try = at
	f.vel = Vector3.ZERO
	f.over = Vector3.INF
	f.snaps.clear()
	f.ready_at = maxf(f.ready_at, Net.now() + RISE_SECS + 0.2)
	_go(f, S.RISE)


const CLIMBS: Array[String] = ["walk", "run", "leap", "bite", "boom", "shoot", "lob", "spit"]
const CLIMB_AFTER := 2.0
const CLIMB_EVERY := 1.5
const BELOW := 32.0                    ## So near to somebody up there they have to be, flat on the map.


## Host: nobody walks up on the edge of the table, and it is not to be a place to sit things out either. Whoever stays there for
## more than a moment sees those who have gathered below climb up the wall to him, a few at a time.
func _over_the_edge(dt: float) -> void:
	for c in Game.cars.alive_cars():
		if calm or not data.on_ledge(c.global_position):
			_perched.erase(c.slot)
			continue
		var before: float = _perched.get(c.slot, 0.0)
		_perched[c.slot] = before + dt
		if before + dt < CLIMB_AFTER or int((before + dt - CLIMB_AFTER) / CLIMB_EVERY) == int((before - CLIMB_AFTER) / CLIMB_EVERY) and before >= CLIMB_AFTER:
			continue
		var up := 0
		var come: Array[Foe] = []
		for f in list:
			if not f.alive or f.boss or f.elite or f.rides >= 0 or f.state != S.MOVE or f.def.brain not in CLIMBS:
				continue
			if not data.on_ledge(f.pos):
				if f.over == Vector3.INF and Vector2(f.pos.x - c.global_position.x, f.pos.z - c.global_position.z).length() < BELOW:
					come.append(f)
				elif f.over != Vector3.INF and f.over.y > MapData.LEDGE - 1.5:
					up += 1
			elif f.pos.distance_to(c.global_position) < 40.0:
				up += 1
		come.sort_custom(func(a: Foe, b: Foe) -> bool: return a.pos.distance_squared_to(c.global_position) < b.pos.distance_squared_to(c.global_position))
		for i in mini(come.size(), mini(4, 12 - up)):
			var at := MapData.on_the_edge(come[i].pos, 20.5)
			at.y = data.height(at.x, at.z)
			come[i].target = c.slot
			come[i].mad = true
			come[i].over = at


## Host: this one has got lost, and everybody is waiting. It is not anybody's kill.
func send_home(f: Foe) -> void:
	push_warning("%s got lost at %s" % [f.def.id, f.pos])
	_kill(f, -1, Foe.DOT, Vector3.UP, 2.0)


## Where somebody aims who shoots at a car that is so many seconds away for his bullet.
func _ahead_of(c: Car, secs: float) -> Vector3:
	return c.middle() + c.soon(secs * randf_range(lead.x, lead.y), bends)


## A place on foot-friendly ground at some distance from a point, from which that point can be walked to.
func spot_near(p: Vector3, r0: float, r1: float) -> Vector3:
	for i in 24:
		var a := randf() * TAU
		var r := randf_range(r0, r1)
		var x := p.x + cos(a) * r
		var z := p.z + sin(a) * r
		if data.inside(x, z, 20.0) and flow.can_stand(x, z) and flow.reachable(x, z) and not data.is_blocked(x, z) and not data.is_hole(x, z):
			return data.on_ground(x, z)
	return Vector3.INF


func _wish(f: Foe, dt: float, v: Vector2) -> void:
	var k := 1.0
	if f.slow > 0.0:
		k = 0.5
	if f.stuck > 0.0:
		k = 0.22
	v *= k * pace
	var cur := Vector2(f.vel.x, f.vel.z)
	cur = cur.move_toward(v, (10.0 + f.def.speed * 3.0) * dt)
	f.vel.x = cur.x
	f.vel.z = cur.y
	if v.length_squared() > 0.3:
		f.yaw = rotate_toward(f.yaw, atan2(-v.x, -v.y), 9.0 * dt)


func _face_target(f: Foe, dt: float) -> void:
	var c := Game.cars.get_car(f.target)
	if c:
		f.yaw = rotate_toward(f.yaw, atan2(-(c.global_position.x - f.pos.x), -(c.global_position.z - f.pos.z)), 8.0 * dt)


## One step on the ground: keeps apart from others, out of cars and out of walls.
func _step(f: Foe, dt: float) -> void:
	var push := Vector2.ZERO
	var r := f.wide
	var px := f.pos.x
	var pz := f.pos.z
	var cx := clampi(int((px + 224.0) * 0.25), 1, CELLS - 2)
	var cz := clampi(int((pz + 224.0) * 0.25), 1, CELLS - 2)
	for row in range((cz - 1) * CELLS + cx - 1, (cz + 1) * CELLS + cx, CELLS):
		for c in range(row, row + 3):
			var i := _head[c]
			while i >= 0:
				var at := _feet[i]
				var o := _in_grid[i]
				i = _link[i]
				var want := (r + at.y) * 1.15
				if absf(at.x - px) > want + 0.6 or absf(at.z - pz) > want + 0.6:
					continue
				var dx := px - o.pos.x
				var dz := pz - o.pos.z
				var dd := dx * dx + dz * dz
				if dd < want * want and o != f and o.state != S.THROWN and o.alive:
					var dl := sqrt(dd)
					if dl < 0.02:
						dx = f.side * 0.1
						dl = 0.1
					var w := (want - dl) / dl * clampf(o.def.mass / f.def.mass, 0.25, 1.0)
					push.x += dx * w
					push.y += dz * w
	if push != Vector2.ZERO:
		push = push.limit_length(5.0 * dt) if push.length() * 0.4 > 5.0 * dt else push * 0.4
	for c in _parked:
		var dx := px - c.global_position.x
		var dz := pz - c.global_position.z
		if dx * dx + dz * dz > 25.0 or absf(c.global_position.y - f.pos.y) > 3.0:
			continue
		var l := c.global_transform.affine_inverse() * f.pos
		var h := c.def.size * 0.5
		var ox := h.x + r - absf(l.x)
		var oz := h.z + r - absf(l.z)
		if ox > 0.0 and oz > 0.0:
			var out := Vector3(signf(l.x) * ox, 0, 0) if ox < oz else Vector3(0, 0, signf(l.z) * oz)
			out = c.global_basis * out
			push += Vector2(out.x, out.z) * 0.5
	var nx := f.pos.x + f.vel.x * dt + push.x
	var nz := f.pos.z + f.vel.z * dt + push.y
	if not _open(f, nx, nz):
		if _open(f, nx, pz):
			nz = pz
			f.vel.z *= 0.3
		elif _open(f, px, nz):
			nx = px
			f.vel.x *= 0.3
		elif not _open(f, px, pz):
			pass                                # Already inside something: let it walk out.
		else:
			nx = px
			nz = pz
	f.pos = _kept(f, nx, nz)
	var g := data.height(f.pos.x, f.pos.z)
	if g < f.pos.y - 1.6 and f.state == S.MOVE:
		f.vel.y = 0.0
		f.state = S.THROWN                      # Walked off a ledge.
		f.t = 1.0
		return
	f.pos.y = g


## Kept on the table: as far up the bend at its edge as feet find a hold. Or on top of that edge, for as long as there is
## somebody to get at up there. After that they come down the way things come down.
func _kept(f: Foe, x: float, z: float) -> Vector3:
	var p := Vector3(x, f.pos.y, z)
	if f.pos.y < MapData.LEDGE - 1.5 or not data.on_ledge(f.pos):
		return MapData.held(p, MapData.FOOT + MapData.WALKS)
	var far := MapData.up_the_edge(x, z)
	var c := Game.cars.get_car(f.target)
	var least := 17.6 if c and data.on_ledge(c.global_position) else 0.0
	return p if far >= least and far <= 25.2 else MapData.on_the_edge(p, clampf(far, least, 25.2))


func _open(f: Foe, x: float, z: float) -> bool:
	if data.is_blocked(x, z) or data.is_hole(x, z):
		return false
	var rise := data.height(x, z) - f.pos.y
	return rise < 1.1 or rise < 1.6 * Vector2(x - f.pos.x, z - f.pos.z).length()


## Megaphone: whoever flies takes the others along. On the host.
func _bowl(f: Foe) -> void:
	var b: Build = Game.cars.builds.get(f.hit_by)
	var sp := f.vel.length()
	if b == null or b.fx("bowling") <= 0.0 or sp < 6.0:
		return
	for o in near(f.pos + Vector3.UP * 0.7, f.radius() + 0.8):
		if o == f or o.boss or not o.alive or f.bowled.has(o.id):
			continue
		f.bowled[o.id] = true
		o.bowled[f.id] = true
		var dir := (o.pos - f.pos).normalized() * 0.5 + f.vel / sp
		_take(o, sp * 2.6 * b.fx("bowling") * clampf(f.def.mass / 0.08, 1.0, 4.0) * HouseRules.of("dmg"), Foe.RAM, dir.normalized(), sp * 5.0, f.hit_by)
		f.vel *= 0.86


func _ballistic(f: Foe, dt: float) -> void:
	if f.hit_by >= 0 and f.state == S.THROWN:
		_bowl(f)
	f.vel.y -= 22.0 * dt
	var nx := f.pos.x + f.vel.x * dt
	var nz := f.pos.z + f.vel.z * dt
	if data.is_blocked(nx, nz) and f.pos.y < data.height(nx, nz) + 4.0:
		f.vel.x *= -0.3
		f.vel.z *= -0.3
		nx = f.pos.x
		nz = f.pos.z
	f.pos = MapData.held(Vector3(nx, f.pos.y, nz), data.open_to(f.pos.y + 0.4))
	f.pos.y += f.vel.y * dt
	var g := data.height(f.pos.x, f.pos.z)
	if f.pos.y <= g:
		f.pos.y = g
		if MapData.up_the_edge(f.pos.x, f.pos.z) > MapData.WALKS - 1.0 and g < MapData.LEDGE - 1.5:
			f.vel = f.vel.slide(data.normal(f.pos.x, f.pos.z))      # Nothing to hold on to up here: it slides down the bend.
			return
		var leap := f.state == S.LEAP
		var fall := -f.vel.y
		f.vel.y = 0.0
		if leap:
			_go(f, S.MOVE)
			f.vel *= 0.4
			return
		if fall > 13.0:
			Game.run.board.hurt(f, minf((fall - 13.0) * 4.0, f.hp), f.hit_by)
			f.hp -= (fall - 13.0) * 4.0
			if f.hp <= 0.0:
				_kill(f, f.hit_by, Foe.RAM, Vector3.UP, 6.0)
				return
		if f.t >= 1.0 and fall < 9.0:
			_go(f, S.MOVE)
		else:
			f.vel *= 0.55
			_go(f, S.DOWN)


# --- Attacking -------------------------------------------------------------------------------------------------------------

## How far from the bodywork its own blows still land. For most `reach` says it; for jumpers that is how far they jump,
## for the others how far they shoot.
static func _arm(f: Foe) -> float:
	return f.def.reach if f.def.brain in ["walk", "run", "bite", "boom", "brute", "drone"] else f.radius() + 1.1


func _wind(f: Foe, c: Car, now: float, how := How.BLOW, secs := 0.0) -> void:
	_go(f, S.WINDUP)
	f.how = how
	f.ready_at = now + (secs if secs > 0.0 else f.def.windup)
	# Only blows that land by touching are judged by the car's owner. The rest arrive as things that fly.
	_blow(f, c.slot if how == How.BLOW and f.def.brain != "boom" else -1, f.ready_at, how)


func _blow(f: Foe, slot: int, at: float, how: int) -> void:
	_ev.put_u8(Ev.WINDUP)
	_ev.put_u16(f.id)
	_ev.put_8(slot)
	_ev.put_float(at)
	_ev.put_u8(how)


func _strike(f: Foe, now: float) -> void:
	_go(f, S.STRIKE)
	f.ready_at = now + f.def.cooldown * randf_range(0.8, 1.25)
	var c := Game.cars.get_car(f.target)
	if c == null:
		return
	if f.how == How.HOWL:
		_go(f, S.MOVE)
		f.ready_at = now + 0.5
		return
	if f.how == How.BLOW and f.def.brain != "boom":
		return
	var hand := f.pos + Vector3(-sin(f.yaw), 0, -cos(f.yaw)) * (0.6 * f.size) + Vector3(0, f.top() * 0.72, 0)
	if f.model and f.model.muzzle != Vector3.ZERO:
		hand = f.pos + Basis(Vector3.UP, f.yaw) * f.model.muzzle * f.size
	var aim := c.middle()
	match f.def.brain:
		"brute":
			hand = f.pos + Vector3(0, f.top() * 1.05, 0)
			var secs := clampf(0.75 + hand.distance_to(aim) * 0.026, 0.95, 1.8)
			_lob(f, KIND_BOULDER, hand, _lead(c, secs, 0.75), secs, f.def.dmg * 0.75, 3.6, now)
		"shoot":
			var d := hand.distance_to(aim)
			# Whoever drives straight on gets it. Whoever does not, mostly does not.
			aim = _ahead_of(c, minf(d / f.def.shot_speed, 0.9))
			var kind := KIND_BULLET
			if f.def.stuff == "slime":
				kind = KIND_PLASMA
			_shoot(f, kind, hand, aim, 0.042, now)
			if f.strikes % 3 != 2:
				f.ready_at = now + 0.42
				f.strikes += 1
			else:
				f.strikes = 0
		"shield":
			for i in 5:
				_shoot(f, KIND_PELLETS, hand, aim, 0.085, now)
		"lob":
			var d := hand.distance_to(aim)
			var secs := clampf(0.7 + d * 0.032, 0.9, 1.8)
			_lob(f, KIND_ROCKET if f.def.stuff == "plastic" else KIND_DYNAMITE, hand, _lead(c, secs, randf_range(0.6, 0.95)), secs, f.def.dmg, 6.5, now)
		"spit":
			# A line of it across the way: jump over it, brake, or turn off.
			var v := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z)
			var across := (v if v.length() > 6.0 else Vector3(aim.x - hand.x, 0.0, aim.z - hand.z)).normalized().cross(Vector3.UP)
			var secs := clampf(0.9 + hand.distance_to(aim) * 0.009, 1.05, 1.4)
			for i in 5:
				_lob(f, KIND_ACID, hand, _lead(c, secs, 1.0, across * (i - 2) * 4.3), secs + absi(i - 2) * 0.07, f.def.dmg, 3.2, now)
		"leap":
			var secs := clampf(Vector2(aim.x - f.pos.x, aim.z - f.pos.z).length() / f.def.spring, 0.3, 1.0)
			var to := aim + c.soon(secs * (0.7 if f.def.spring < 20.0 else 0.95), bends) - f.pos
			var flat := Vector2(to.x, to.z) / secs
			if f.def.spring > 20.0:
				flat = flat.limit_length(f.def.spring * 1.4)
			f.vel = Vector3(flat.x, clampf(to.y / secs + 11.0 * secs, 3.0, 17.0), flat.y)
			_go(f, S.LEAP)
		"boom":
			_kill(f, -1, Foe.BLAST, Vector3.UP, 20.0)


func _lead(c: Car, secs: float, how_much: float, off := Vector3.ZERO) -> Vector3:
	var p := MapData.held(c.global_position + c.soon(secs * how_much, bends) + off, data.open_to(c.global_position.y))
	p.y = maxf(data.height(p.x, p.z), c.global_position.y - 2.0) if absf(c.global_position.y - data.height(p.x, p.z)) < 12.0 else c.global_position.y
	return p


func _shoot(f: Foe, kind: int, from: Vector3, aim: Vector3, spread: float, now: float) -> void:
	var dir := (aim - from).normalized()
	dir = (dir + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * spread).normalized()
	_ev.put_u8(Ev.SHOT)
	_ev.put_u16(f.id)
	_ev.put_u8(kind)
	_put_pos(from)
	_ev.put_16(roundi(dir.x * 32767.0))
	_ev.put_16(roundi(dir.y * 32767.0))
	_ev.put_16(roundi(dir.z * 32767.0))
	_ev.put_half(f.def.shot_speed)
	_ev.put_half((f.def.shot_dmg if f.def.shot_dmg > 0.0 else f.def.dmg) * dmg_scale * (0.45 if kind == KIND_PELLETS else 1.0))
	_ev.put_float(now)


func _lob(f: Foe, kind: int, from: Vector3, to: Vector3, secs: float, dmg: float, radius: float, now: float) -> void:
	_ev.put_u8(Ev.LOB)
	_ev.put_u16(f.id)
	_ev.put_u8(kind)
	_put_pos(from)
	_put_pos(to)
	_ev.put_half(secs)
	_ev.put_half(dmg * dmg_scale)
	_ev.put_half(radius)
	_ev.put_float(now)


## For cars that think a roof is a safe place.
func _throw_rock(f: Foe, c: Car, now: float) -> void:
	_go(f, S.STRIKE)
	f.ready_at = now + 3.0
	var hand := f.pos + Vector3(0, f.top() * 0.9, 0)
	var secs := clampf(hand.distance_to(c.global_position) * 0.045, 0.7, 1.5)
	_lob(f, KIND_ROCK, hand, c.global_position + c.soon(secs * 0.7, bends), secs, 7.0, 1.6, now)


## A blow lands when its time comes, if the car on my screen is still in reach of the enemy on my screen.
func _land_strikes() -> void:
	if _strikes.is_empty():
		return
	var now := Net.now() - (0.0 if multiplayer.is_server() else LATE)
	for i in range(_strikes.size() - 1, -1, -1):
		var s: Array = _strikes[i]
		if now < float(s[0]):
			continue
		_strikes.remove_at(i)
		var f: Foe = foes.get(s[1])
		var c := Game.cars.get_car(s[2])
		if f == null or c == null or not f.alive or f.doomed > 0.0 or not c.alive or f.stun > 0.0 or f.frost > 0.0 or f.state == S.THROWN:
			continue
		if f.def.brain == "drive":
			# They hunt in packs and arrive together. One bump at a time is plenty.
			if now < _bumped.get(c.slot, -9.0):
				continue
			_bumped[c.slot] = now + 0.9
		if car_gap(c, f.show + Vector3(0, minf(f.top() * 0.5, 1.0), 0)) < _arm(f) + 0.7:
			_land(f, c, 14.0 if f.def.brain == "brute" else 1.6)


func _land(f: Foe, c: Car, push: float) -> void:
	var dir := c.global_position - f.show
	dir.y = 0.0
	Game.cars.hurt(c.slot, f.def.dmg * dmg_scale * (1.6 if f.elite and not f.def.elite else 1.0), f.centre(), f.def.id, dir.normalized() * push)
	view.landed_blow(f, c)
	if f.kind:
		f.kind.landed(f, c)


## Whoever throws himself at a car hurts it by touching it on the way, not at an appointed time. If he can, he holds on.
func _touch() -> void:
	var now := Net.now()
	var late := 0.05 if multiplayer.is_server() else LATE + 0.05
	var mine: Array[Car] = []
	for c: Car in Game.cars.all.values():
		if c.mine and c.alive:
			mine.append(c)
	for f in _coming:
		if f.rides >= 0:
			continue
		if f.state == S.LEAP or f.state == S.LUNGE and f.def.brain != "boom":
			if now > f.air_till:
				f.bit = false
			f.air_till = now + late
		elif now > f.air_till:
			continue
		if f.bit or not f.alive or f.doomed > 0.0 or f.stun > 0.0 or f.frost > 0.0:
			continue
		for c in mine:
			if f.show.distance_squared_to(c.global_position) < 64.0 and car_gap(c, f.show + Vector3(0, minf(f.tall * 0.5, 1.0), 0)) < f.wide + 0.45 and not _runs_over(c, f):
				f.bit = true
				# Who gets hold of the car does his harm from there. Who does not has at least hit it.
				if not riders.grab(f, c):
					_land(f, c, 3.5)
				break


## Whoever is in front of a car that comes at him has other worries than holding on to it.
func _runs_over(c: Car, f: Foe) -> bool:
	if c.flipping > 0.0:
		return true
	var l := c.global_transform.affine_inverse() * f.centre()
	return c.speed > 10.0 and f.def.mass < 0.5 and l.z < -c.def.size.z * 0.5 and absf(l.x) < c.def.size.x * 0.5 + 0.25


# --- Being run over ----------------------------------------------------------------------------------------------------------

## What the speed at which a car runs into somebody is worth: 33 at 28 m/s, 127 on nitro. Whoever wants more than the small
## fry out of it has to put something on the front.
const RAM := 0.042
const RAM_BIG := 0.05                    ## Into a boss.
const FLIP_HIT := 32.0

func _ram() -> void:
	var now := Net.now()
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive:
			continue
		var v := c.linear_velocity
		var sp := v.length()
		if sp < 6.0 and c.flipping <= 0.0:
			continue
		var inv := c.global_transform.affine_inverse()
		var half := c.def.size * 0.5
		for f in near(c.global_position + Vector3(0, half.y, 0), half.z + 0.4):
			if f.boss or f.def.brain == "stride" or f.rides == c.slot and c.flipping <= 0.0:
				continue                   # Those have their own way of being run into: see below. And nobody runs over his own passengers.
			if f.kind and not f.kind.solid(f):
				continue
			var mid := f.core(c.global_position + Vector3(0, half.y, 0))
			var l := inv * mid
			var r := f.radius() + 0.3
			if absf(l.x) > half.x + r or absf(l.z) > half.z + r or absf(l.y - half.y) > half.y + (f.top() * 0.5 if f.spine.is_empty() else r):
				continue
			var key := f.id * 8 + c.slot
			if float(_ram_rest.get(key, -9.0)) > now:
				continue
			var n := mid - (c.global_position + Vector3(0, half.y, 0))
			n.y *= 0.4
			n = n.normalized()
			var rel := v - f.vel
			var closing := maxf(rel.dot(n), sp * 0.55)
			if closing < 7.0 and c.flipping <= 0.0:
				continue
			_ram_rest[key] = now + 0.35
			var dmg := RAM * closing * closing * c.build.ram * sqrt(c.def.mass)
			var flags := Foe.RAM
			if c.flipping > 0.0:
				dmg = maxf(dmg, 14.0) + FLIP_HIT * c.build.flip
				flags |= Foe.LIFT
			if c.build.fx("execute") > 0.0:
				flags |= Foe.EXECUTE
			var heavy := clampf(f.def.mass / c.def.mass, 0.0, 3.0)
			var dir := (v.normalized() + n * 0.5 + Vector3.UP * 0.35).normalized()
			var killed := hit(f, dmg, flags, dir, closing * (1.1 if heavy < 0.5 else 0.7), c.slot)
			view.rammed(f, c, closing, killed)
			Perks.rammed(c, f.centre())
			if heavy > 0.5 and not killed:
				c.shove(-n * closing * 0.55 * minf(heavy, 1.4) * sqrt(c.def.mass) + Vector3.UP * 1.5)
			else:
				c.shove(-v * minf(0.04 * (0.6 + heavy * 5.0), 0.25) * sqrt(c.def.mass))
		for f in _walkers:
			if f.alive and f.doomed <= 0.0 and f.show.distance_squared_to(c.global_position) < 90.0:
				_trip(c, f, v, now)
		if not parts.is_empty():
			_ram_part(c, v, now)
	if _tick % 600 == 0:
		_ram_rest.clear()


## A walker is only in the way where its legs are. Hit one hard enough and it has to look where it puts the others.
func _trip(c: Car, f: Foe, v: Vector3, now: float) -> void:
	var legs := f.node as StriderModel
	var key := f.id * 8 + c.slot
	if legs == null or float(_ram_rest.get(key, -9.0)) > now:
		return
	var at := legs.leg_at(c)
	if at == Vector3.INF:
		return
	var n := at - c.middle()
	n.y *= 0.2
	n = n.normalized()
	var closing := maxf(v.dot(n), v.length() * 0.5)
	if closing < 8.0:
		return
	_ram_rest[key] = now + 0.6
	var flags := Foe.RAM
	if closing > 19.0 or c.flipping > 0.0:
		flags |= Foe.STUN
	var killed := hit(f, RAM * 1.7 * closing * closing * c.build.ram * sqrt(c.def.mass) + (FLIP_HIT * c.build.flip if c.flipping > 0.0 else 0.0), flags, n, closing, c.slot)
	view.rammed(f, c, closing, killed, at)
	Perks.rammed(c, at)
	c.shove((-n * closing * 0.6 + Vector3.UP * 2.0) * sqrt(c.def.mass))


## Head first into somebody seventeen metres tall. He notices. So do you.
func _ram_part(c: Car, v: Vector3, now: float) -> void:
	var mid := c.global_position + c.global_basis.y * c.def.size.y * 0.5
	var best: Foe = null
	var bd := 0.35
	var at := Vector3.ZERO
	for f in parts:
		if not f.alive or f.broad:
			continue
		var q := Geometry3D.get_closest_point_to_segment(mid, f.cap_a, f.cap_b)
		var gap := car_gap(c, q) - f.size
		if gap < bd:
			bd = gap
			best = f
			at = q
	if best == null or float(_ram_rest.get(best.id * 8 + c.slot, -9.0)) > now:
		return
	var n := (at - mid).normalized()
	var closing := (v - best.boss.pace_at(at)).dot(n)
	if closing < 8.0:
		return
	for f in parts:
		_ram_rest[f.id * 8 + c.slot] = now + 0.5
	var dmg := RAM_BIG * closing * closing * c.build.ram * sqrt(c.def.mass)
	var flags := Foe.RAM
	if c.flipping > 0.0:
		dmg = dmg * 1.3 + 24.0 * c.build.flip
	hit(best, dmg, flags, n, closing, c.slot)
	best.boss.rammed(best, c, closing, at - n * best.size)
	Perks.rammed(c, at - n * best.size)
	c.shove((-n * closing * 0.75 + Vector3.UP * 2.5) * sqrt(c.def.mass))


# --- Things that fly or drive ----------------------------------------------------------------------------------------------------

func _fly_about(f: Foe, dt: float, c: Car, to: Vector3, d: float, now: float, ready: bool) -> void:
	var ang := now * 0.5 * f.side + f.id
	var hold := maxf(f.def.reach * 0.55, 4.0)
	var spot := c.global_position + Vector3(cos(ang) * hold, 0, sin(ang) * hold)
	var floor_y := data.height(f.pos.x, f.pos.z)
	spot.y = maxf(maxf(c.global_position.y, data.height(spot.x, spot.z)) + 5.0 + sin(now * 0.9 + f.id) * 1.5, floor_y + 3.5)
	var bite := f.def.reach < 8.0
	if bite and ready:
		spot = c.global_position + Vector3(0, 0.9, 0)
		if car_gap(c, f.pos) < f.def.reach:
			_wind(f, c, now)
			return
	var want := (spot - f.pos)
	want = want.limit_length(1.0) * f.def.speed * pace * clampf(want.length() / 9.0, 0.15, 1.0)
	if f.slow > 0.0:
		want *= 0.5
	f.vel = f.vel.lerp(want, 1.0 - exp(-2.6 * dt))
	f.pos += f.vel * dt
	f.pos.y = maxf(f.pos.y, floor_y + 1.2)
	f.pos = MapData.held(f.pos, data.open_to(f.pos.y - 1.0) - 1.5)
	f.yaw = rotate_toward(f.yaw, atan2(-to.x, -to.z), 5.0 * dt)
	if not bite and ready and d < f.def.reach and clear_line(f.pos, c.middle()):
		_shoot(f, KIND_BULLET, f.pos + Vector3(-sin(f.yaw), -0.2, -cos(f.yaw)) * 0.9, _ahead_of(c, d / f.def.shot_speed), 0.05, now)
		f.strikes += 1
		f.ready_at = now + (0.12 if f.strikes % 5 != 0 else f.def.cooldown * randf_range(0.9, 1.4))


func _drive_about(f: Foe, dt: float, c: Car, flat: Vector2, d: float, now: float, ready: bool) -> void:
	# Comes in for a ram, overshoots, turns round and does it again, shooting on the way.
	var fwd := Vector2(-sin(f.yaw), -cos(f.yaw))
	var goal := flat + Vector2(c.linear_velocity.x, c.linear_velocity.z) * clampf(d / 40.0, 0.0, 0.8)
	var ahead := fwd.dot(goal.normalized())
	if f.goal != Vector3.ZERO:
		var g := Vector2(f.goal.x - f.pos.x, f.goal.z - f.pos.z)
		if g.length() < 10.0 or f.t > 3.2:
			f.goal = Vector3.ZERO
			f.t = 0.0
		else:
			goal = g
	elif d < 9.0 and ahead < 0.3:
		var out := fwd.rotated(randf_range(-0.6, 0.6)) * 38.0
		f.goal = Vector3(clampf(f.pos.x + out.x, -185, 185), 0, clampf(f.pos.z + out.y, -185, 185))
		f.t = 0.0
	var way := goal.normalized()
	if d > 30.0 or _blocked_between(f.pos, f.pos + Vector3(fwd.x, 0, fwd.y) * 14.0):
		var fl := flow.dir(f.pos.x, f.pos.z)
		if fl != Vector2.ZERO:
			way = fl if d > 30.0 else (way + fl).normalized()
	var want := atan2(-way.x, -way.y)
	var spd := Vector2(f.vel.x, f.vel.z).length()
	f.yaw = rotate_toward(f.yaw, want, clampf(spd / 9.0, 0.4, 2.1) * dt)
	fwd = Vector2(-sin(f.yaw), -cos(f.yaw))
	var turn := absf(angle_difference(f.yaw, want))
	var top := f.def.speed * pace * (0.5 if turn > 1.0 else 1.0) * (0.5 if f.slow > 0.0 else 1.0)
	spd = move_toward(spd, top, 16.0 * dt)
	var v := fwd * spd
	var nx := f.pos.x + v.x * dt
	var nz := f.pos.z + v.y * dt
	if data.is_blocked(nx, nz) or data.is_hole(nx, nz) or data.height(nx, nz) - f.pos.y > 1.4:
		f.yaw += 1.8 * dt * f.side * 4.0
		spd *= 0.3
		f.strikes += 1
		if f.strikes > 40:
			f.strikes = 0
			_climb_on(f)
			return
		v = -fwd * 4.0
		nx = f.pos.x
		nz = f.pos.z
	f.pos = MapData.held(Vector3(nx, f.pos.y, nz), MapData.FOOT + 9.0)
	f.vel = Vector3(v.x, 0, v.y)
	var g2 := data.height(f.pos.x, f.pos.z)
	f.climb = f.climb - 22.0 * dt if f.pos.y > g2 + 0.15 else 0.0
	f.pos.y = maxf(g2, f.pos.y + f.climb * dt)
	if ready and d < 42.0 and d > 5.0 and clear_line(f.pos + Vector3.UP * 1.9, c.middle()):
		_shoot(f, KIND_BULLET, f.pos + Vector3.UP * 1.9, _ahead_of(c, d / 80.0), 0.05, now)
		f.wander += 1.0
		f.ready_at = now + (0.13 if int(f.wander) % 7 != 0 else f.def.cooldown)
	if now > f.look_at - 0.5 and car_gap(c, f.pos + Vector3.UP * 0.8) < 1.6 and spd > 11.0 and f.climb == 0.0 and now > f.stuck_t:
		f.stuck_t = now + 1.2
		_blow(f, c.slot, now, How.BLOW)


## Where it is told to be, on the ground or in the air.
func _settle(f: Foe, dt: float) -> void:
	if not f.def.flies:
		_step(f, dt)
		return
	f.pos += f.vel * dt
	f.pos.y = maxf(f.pos.y, data.height(f.pos.x, f.pos.z) + 1.0)


## Out cold and nothing under it.
func _sink(f: Foe, dt: float) -> void:
	f.vel.x = move_toward(f.vel.x, 0.0, 9.0 * dt)
	f.vel.z = move_toward(f.vel.z, 0.0, 9.0 * dt)
	f.vel.y -= 15.0 * dt
	f.pos += f.vel * dt
	var low := data.height(f.pos.x, f.pos.z) + f.radius() * 0.35
	if f.pos.y < low:
		f.pos.y = low
		f.vel = Vector3(f.vel.x * 0.6, 0.0, f.vel.z * 0.6)


# --- Visitors --------------------------------------------------------------------------------------------------------------------

## Is this car about to be on top of somebody? `flat` points from him to the car.
func _comes_at(c: Car, flat: Vector2, d: float) -> bool:
	if d < 4.5:
		return true
	var closing := -Vector2(c.linear_velocity.x, c.linear_velocity.z).dot(flat) / maxf(d, 0.1)
	return closing > 11.0 and d / closing < 0.5


## Here one moment, a few steps further the next: out of the way of a car that was about to hit him, and only then.
func _blink(f: Foe, c: Car, now: float) -> bool:
	for i in 12:
		var a := randf() * TAU
		var r := randf_range(12.0, 19.0)
		var x := f.pos.x + cos(a) * r
		var z := f.pos.z + sin(a) * r
		if not data.inside(x, z, 16.0) or data.is_blocked(x, z) or data.is_hole(x, z) or not flow.can_stand(x, z) or not flow.reachable(x, z):
			continue
		if Vector2(x - c.global_position.x, z - c.global_position.z).length() < 10.0:
			continue
		var to := data.on_ground(x, z)
		_ev.put_u8(Ev.BLINK)
		_ev.put_u16(f.id)
		_put_pos(f.pos)
		_put_pos(to)
		f.pos = to
		f.last_try = to
		f.vel = Vector3.ZERO
		f.snaps.clear()
		f.blink_at = now + randf_range(5.0, 8.0)
		f.ready_at = maxf(f.ready_at, now + 0.6)
		_face_target(f, 9.0)
		return true
	return false


## Anywhere it wants to go, at its own height over whatever is below.
func _hover(f: Foe, dt: float, want: Vector3, high: float, over := -99.0) -> void:
	if f.slow > 0.0:
		want *= 0.5
	var under := maxf(data.height(f.pos.x, f.pos.z), over)
	want.y = clampf((under + high - f.pos.y) * 1.8, -8.0, 7.0)
	f.vel = f.vel.lerp(want, 1.0 - exp(-2.6 * dt))
	f.pos = MapData.held(f.pos + f.vel * dt, data.open_to(f.pos.y - 2.0) - f.wide)
	f.pos.y = maxf(f.pos.y, under + 3.0)
	if Vector2(want.x, want.z).length_squared() > 4.0:
		f.yaw = rotate_toward(f.yaw, atan2(-want.x, -want.z), 2.4 * dt)


## How high the thing is that this car stands on, as long as the car stands on it.
func _roof(c: Car) -> float:
	return c.global_position.y if c.grounded else -99.0


## The saucer: hangs itself over somebody who is not looking up.
func _stalk(f: Foe, dt: float, c: Car, now: float, ready: bool) -> void:
	var to := c.global_position - f.pos
	to.y = 0.0
	var lead := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z) * clampf(to.length() / 18.0, 0.0, 1.3)
	if ready:
		to += lead
	else:
		# Between two tries it goes round at a distance.
		var a := now * 0.45 * f.side + f.id
		to += Vector3(cos(a), 0.0, sin(a)) * 19.0
	var away := to.length()
	var want := to.limit_length(1.0) * clampf(away * 1.6, 0.0, f.def.speed * (1.7 if away > 28.0 else 1.0))
	if ready and away < 40.0:
		# It keeps up with whom it wants: what counts is how fast it is coming closer.
		want = (want + Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z) * 0.9).limit_length(f.def.speed * 2.3)
	_hover(f, dt, want, HOVER, _roof(c) if away < 9.0 else -99.0)
	if ready and away < 4.0 and absf(f.pos.y - c.global_position.y) < 14.0 and c.safe <= 0.0:
		_wind(f, c, now, How.BEAM)


## Its light is on: first it looks for somebody, then it has somebody.
func _beam(f: Foe, dt: float, now: float) -> void:
	var c := Game.cars.get_car(f.grip if f.grip >= 0 else f.target)
	if c == null or not c.alive or calm:
		_beam_off(f, now)
		return
	var to := Vector3(c.global_position.x - f.pos.x, 0.0, c.global_position.z - f.pos.z)
	if f.state == S.WINDUP or f.grip < 0:
		var with_it := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z)
		_hover(f, dt, (with_it + (to * 2.4).limit_length(9.5)).limit_length(CHASE), HOVER, _roof(c) if to.length() < 9.0 else -99.0)
		if f.state == S.WINDUP:
			if now >= f.ready_at:
				_go(f, S.STRIKE)
				f.ready_at = now + BEAM_LOOK
			return
		for o in Game.cars.alive_cars():
			var off := Vector2(o.global_position.x - f.pos.x, o.global_position.z - f.pos.z).length()
			var down := f.pos.y - o.global_position.y
			if off < BEAM_WIDE and down > 0.5 and down < 17.0 and o.safe <= 0.0 and not _held(o.slot):
				_hold(f, o.slot, now + BEAM_SECS)
				return
		if now > f.ready_at:
			_beam_off(f, now)
		return
	if now > f.grip_till or to.length() > BEAM_OUT + 1.6 or f.pos.y - c.global_position.y > 19.0:
		_beam_off(f, now)
		return
	# Off with it, away from its friends.
	var dir := Vector3(-sin(f.wander), 0.0, -cos(f.wander))
	for o in Game.cars.alive_cars():
		if o != c:
			var from := f.pos - o.global_position
			from.y = 0.0
			dir += from.normalized() * 1.5
	_hover(f, dt, dir.normalized() * 5.0, HOVER_HIGH)


## What a lift costs: half a second at a time, on the machine whose car it is.
func _squeeze(dt: float) -> void:
	for f in list:
		if f.grip < 0:
			continue
		var c := Game.cars.get_car(f.grip)
		if c == null or not c.mine or c.hauler != f:
			continue
		f.ray_tick -= dt
		if f.ray_tick <= 0.0:
			f.ray_tick = 0.5
			Game.cars.hurt(c.slot, f.def.dmg * 0.5 * dmg_scale, f.show, f.def.id)


func _held(slot: int) -> bool:
	return list.any(func(o: Foe) -> bool: return o.grip == slot)


func _hold(f: Foe, slot: int, till: float) -> void:
	f.grip = slot
	f.grip_till = till
	_ev.put_u8(Ev.GRIP)
	_ev.put_u16(f.id)
	_ev.put_8(slot)
	_ev.put_float(till)


func _let_go(f: Foe, now: float) -> void:
	if f.grip >= 0:
		_hold(f, -1, now)
		f.ready_at = now + f.def.cooldown * randf_range(0.8, 1.25)


func _beam_off(f: Foe, now: float) -> void:
	_let_go(f, now)
	f.ready_at = now + f.def.cooldown * randf_range(0.8, 1.25)
	f.side = -f.side
	_go(f, S.MOVE)


## The walker stops, looks at somebody, and a thin line appears.
func _light_up(f: Foe, c: Car, flat: Vector2, d: float, now: float) -> void:
	_go(f, S.WINDUP)
	f.ready_at = now + f.def.windup
	var short := flat / maxf(d, 0.1) * minf(d * 0.4, 9.0)
	_ev.put_u8(Ev.RAY)
	_ev.put_u16(f.id)
	_ev.put_8(c.slot)
	_ev.put_float(f.ready_at)
	_put_pos(c.global_position - Vector3(short.x, 0.0, short.y))


func _aim_ray(f: Foe, dt: float, now: float) -> void:
	f.vel = f.vel.move_toward(Vector3.ZERO, 14.0 * dt)
	var c := Game.cars.get_car(f.target)
	if c:
		f.yaw = rotate_toward(f.yaw, atan2(-(c.global_position.x - f.pos.x), -(c.global_position.z - f.pos.z)), 0.9 * dt)
	_step(f, dt)
	if f.state == S.WINDUP and now >= f.ready_at:
		_go(f, S.STRIKE)
	if f.ray_slot < 0 and (f.state == S.STRIKE or now > f.ready_at + 0.1):
		_go(f, S.MOVE)
		f.ready_at = now + f.def.cooldown * randf_range(0.8, 1.3)


## Heat rays creep after their car on every machine by themselves. Whether it burns is decided where that car is driven.
func _run_rays(dt: float) -> void:
	var now := Net.now()
	for f in list:
		if f.ray_slot < 0:
			continue
		var t := now - f.ray_t0
		var c := Game.cars.get_car(f.ray_slot)
		if t > RAY_SECS or not f.alive or f.doomed > 0.0 or f.stun > 0.0 or f.frost > 0.0 or c == null or not c.alive:
			f.ray_slot = -1
			continue
		var goal := c.global_position
		if t < 0.0:
			# While it is only a line it stays a few metres short, so that there is something to run away from.
			var back := f.show - goal
			back.y = 0.0
			goal += back.limit_length(7.0)
		var to := goal - f.ray_at
		to.y = 0.0
		f.ray_at += to.limit_length((lerpf(RAY_SPEED, RAY_FAST, clampf(t / 1.8, 0.0, 1.0)) if t >= 0.0 else 30.0) * dt)
		f.ray_at.y = lerpf(data.height(f.ray_at.x, f.ray_at.z), c.global_position.y, clampf(1.3 - to.length() / 7.0, 0.0, 1.0))
		var eye := view.eye(f)
		_ray.from = eye
		_ray.to = f.ray_at + (f.ray_at - eye).normalized() * 1.5
		var hit := get_world_3d().direct_space_state.intersect_ray(_ray)
		f.ray_end = f.ray_at if hit.is_empty() else hit["position"]
		if t < 0.0:
			continue
		f.ray_tick -= dt
		if f.ray_tick <= 0.0:
			f.ray_tick = 0.15
			_burn_along(f, eye)


func _burn_along(f: Foe, eye: Vector3) -> void:
	var back := (eye - f.ray_end).normalized()
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive:
			continue
		var burnt := car_gap(c, f.ray_end) < RAY_WIDE
		for k in range(1, 5):
			burnt = burnt or car_gap(c, f.ray_end + back * k * 1.4) < 0.6
		if burnt:
			Game.cars.hurt(c.slot, f.def.shot_dmg * dmg_scale, eye, f.def.id, Vector3(-back.x, 0.0, -back.z).normalized() * 1.2 + Vector3.UP * 0.6, Element.FIRE)
	if multiplayer.is_server():
		for o in near(f.ray_end, RAY_WIDE):
			if o != f and not o.boss and o.def.mass < 2.0:
				_take(o, 15.0 * hp_scale, Foe.IGNITE | Element.FIRE_HIT, Vector3.UP * 0.3, 0.0, -1)
