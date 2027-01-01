class_name Rats
extends FloorKind
## A rat as big as a lorry. It took the trap and kept walking: that hangs on its tail now, and it swings it. It comes up
## through the lino, goes for whoever it sees and runs him down. On its left it sees nobody. Whoever gets there is
## lost to it, until it hurts: then it turns round to where that came from.

## What is told to everybody, with the time at which it happens: its teeth meet, the trap comes past its nose, it starts to
## run. And: it has lost somebody (which car: p.x), it has been hurt from where it sees nothing, it has run into a wall.
enum { BITE, SWING, RUN, LOST, HURT, WALL }

const UP_SECS := 1.35                  ## One hears it under the floor for so long before it comes through.
const OUT_SECS := 1.05                 ## So long until it stands there...
const DOWN_SECS := 0.95                ## ...and until it is gone again.
const SEES_LEFT := 0.6                 ## How far round to the left it still sees somebody, as an angle...
const SEES_RIGHT := 2.85               ## ...and to the right. With one eye.
const SEES_FAR := 75.0
const TURN := 1.5                      ## How fast it turns towards somebody it sees...
const TURN_SORE := 2.5                 ## ...towards whatever hurts it...
const TURN_LOOK := 0.85                ## ...when it is looking for somebody...
const TURN_RUN := 0.55                 ## ...and while it runs.
const WALK := 3.4
const TROT := 11.0
const PACE := 21.0                     ## How fast it runs at somebody.
const REACTS := 0.9                    ## Hurt from its blind side: seconds before it does anything about that.
const BITE_IN := 0.95                  ## Seconds from drawing back until the teeth meet.
const SWING_IN := 1.15                 ## ...from coiling up until the trap comes past its nose. On its right it is there earlier.
const RUN_IN := 0.75                   ## ...from crouching until it runs.
const TEETH := Vector3(0.0, 1.0, -5.9) ## Where the teeth meet, at its own size.
const ROUND := 7.9                     ## How far round its hips the trap gets...
const HIPS := 2.6                      ## ...and how far those are behind where it stands.
const SOFT := 1.5                      ## What a hit from the left is worth.
const LIMPS := 1.5                     ## Every third of its life it staggers for so long.
const FLANK := 1.15                    ## Half as wide as it is.
const LIES := 15.0
const EACH := 0.45                     ## So much more of it for everybody beyond the first: they all shoot at the same rat.
const EYE := Vector3(0.70, 2.36, -3.31)   ## The one it has left, at its own size...
const LOOKS := Vector3(0.92, 0.18, -0.36) ## ...and where that points.

## What only the host knows: what is going on in its head.
class Mind:
	var hp := 0.0
	var seen_at := 0.0
	var last := Vector3.ZERO           ## Where it has last seen somebody.
	var lost := false
	var lost_at := 0.0
	var pain := 0.0                    ## What it has taken from its blind side of late.
	var sore_at := -1.0                ## When it is going to do something about it. Below zero: nothing hurts.
	var sore := Vector3.ZERO           ## Where that came from.
	var bite := 0.0                    ## Not before then does it do these again.
	var swing := 0.0
	var run := 0.0
	var till := 0.0                    ## When what it is doing is over.
	var thirds := 0                    ## How often it has staggered.
	var far_since := 0.0
	var going := 0.0                   ## Seconds it has been trying to get somewhere and has not.
	var was := Vector3.ZERO

## What every machine knows, for itself.
class Shown:
	var state := -1
	var since := 0.0                   ## When it got into that state, here.
	var act := -1                      ## What it has announced last...
	var heard := 0.0
	var at := 0.0
	var done := false
	var got: Dictionary[int, bool] = {}     ## ...and which of my cars has had it already.
	var swung := 0.0                   ## How far the swing has been judged.
	var pitch := 0.0
	var roll := 0.0
	var high := 0.0
	var trap := Vector3.ZERO
	var mark := Vector3.INF            ## The scratch the trap leaves goes on from here.
	var foot := 0
	var said := false
	var burst := false
	var hole: RatHole                    ## Where it is about to come through.

## It fell the way it stood. Nobody carries that away.
class Carcass:
	var model: CrowdModel
	var xf := Transform3D.IDENTITY
	var size := 1.0
	var t := 0.0
	var tint := 0.0
	var wet := true
	var thud := false

var bites := 0                         ## For tests: how often it did these, and how often that hit one of the cars here.
var swings := 0
var runs := 0
var walls := 0
var bitten := 0
var swept := 0
var trampled := 0
var cleared := 0                       ## A car was in the way of the trap, only higher up.
var dead: Array[Carcass] = []
var _minds: Dictionary[int, Mind] = {}
var _looks: Dictionary[int, Shown] = {}
var _bumped: Dictionary[int, float] = {}
var _drags := Hums.new("trap_drag_loop", 2)
var _jumps := 0                        ## How often somebody here has been told what to do about these.
var _lost := 0
var _blind := 0
var _blind_at := -9.0


func _init() -> void:
	own_way = true


# --- On the host ------------------------------------------------------------------------------------------------------------------

func think(f: Foe, dt: float, now: float) -> bool:
	var m: Mind = _minds.get(f.id)
	if m == null:
		m = Mind.new()
		m.hp = f.hp
		_minds[f.id] = m
	_feel(f, m, now, dt)
	match f.state:
		S.RISE:
			_come_out(f, m, dt, now)
			return true
		S.FLAT:
			f.vel = Vector3.ZERO
			if f.t > DOWN_SECS + 0.4:
				var c := Game.cars.nearest_alive(f.pos)
				f.beat = -1
				horde.come_up(f, _place(c.global_position if c else f.pos, 24.0, 44.0, f.pos))
			return true
		S.THROWN, S.DOWN:
			horde._go(f, S.MOVE)           # Nobody throws that about.
	if f.frost > 0.0 or f.stun > 0.0:
		if f.state != S.MOVE:
			horde._go(f, S.MOVE)
		_go_on(f, f.yaw, 0.0, dt, 60.0)
		return true
	if f.hp < f.max_hp * (2 - m.thirds) / 3.0 and m.thirds < 2:
		m.thirds += 1
		m.till = now + LIMPS
		horde._go(f, S.SPENT)
		folk.tell(f, HURT, now)
	match f.state:
		S.SPENT:
			_go_on(f, f.yaw, 0.0, dt, 30.0)
			if now > m.till:
				horde._go(f, S.MOVE)
		S.WINDUP:
			_go_on(f, f.yaw, 0.0, dt, 40.0)
			_turn_to(f, _ahead(f, 0.5), 1.5, dt)
			if now > m.till:
				m.till = now + clampf(flat(m.last - f.pos).length() + 14.0, 18.0, 48.0) / PACE
				horde._go(f, S.AIM)
		S.AIM:
			_run(f, m, dt, now)
		S.STRIKE:
			_go_on(f, f.yaw, 0.0, dt, 50.0)
			if f.how == BITE and now < m.till - 1.25:
				_turn_to(f, _ahead(f, 0.3), 1.7, dt)
			if now > m.till:
				horde._go(f, S.MOVE)
		_:
			_walk(f, m, dt, now)
	return true


## Out of the floor: first of all somewhere where it fits.
func _come_out(f: Foe, m: Mind, dt: float, now: float) -> void:
	if f.beat < 0:
		f.beat = 0
		var c := Game.cars.nearest_alive(f.pos)
		if not _roomy(f.pos):
			var p := _place(c.global_position if c else f.pos, 24.0, 44.0, f.pos)
			f.pos = p
			f.show = p
			f.last_try = p
			f.snaps.clear()
		if c:
			f.yaw = _yaw_to(f.pos, c.global_position)
			f.show_yaw = f.yaw
	f.vel = Vector3.ZERO
	if f.t > UP_SECS + OUT_SECS * 0.55:
		_go_on(f, f.yaw, 5.0, dt, 99.0)
	if f.t > UP_SECS + OUT_SECS:
		m.seen_at = now
		m.lost = false
		m.far_since = now
		m.was = f.pos
		m.run = now + 0.9
		f.ready_at = now + 0.6
		horde._go(f, S.MOVE)


func _place(near: Vector3, r0: float, r1: float, else_: Vector3) -> Vector3:
	for i in 16:
		var p := horde.spot_near(near, r0, r1)
		if p != Vector3.INF and _roomy(p):
			return p
	return else_


## It is as long as a lorry, and it takes the floor with it.
func _roomy(p: Vector3) -> bool:
	var data := horde.data
	if data.normal(p.x, p.z).y < 0.94:
		return false
	for i in 12:
		var q := flat(p) + Vector2.from_angle(TAU * i / 6.0) * (2.2 if i < 6 else 4.4)
		if data.is_blocked(q.x, q.y) or data.is_hole(q.x, q.y) or absf(data.height(q.x, q.y) - p.y) > 0.9:
			return false
	return horde.clear_line(p + Vector3.UP * 0.5, p + Vector3.UP * 5.0)


static func _yaw_to(from: Vector3, to: Vector3) -> float:
	return atan2(-(to.x - from.x), -(to.z - from.z))


## Where that is, seen from it: nought is straight ahead, to its left is above that.
static func bearing(at: Vector3, yaw: float, p: Vector3) -> float:
	return wrapf(_yaw_to(at, p) - yaw, -PI, PI)


static func blind(b: float) -> bool:
	return b > SEES_LEFT or b < -SEES_RIGHT


## Whom it sees. The closest, and rather the one it is after already.
func _whom(f: Foe) -> Car:
	var best: Car = null
	var bs := SEES_FAR
	for c in Game.cars.alive_cars():
		var d := c.global_position.distance_to(f.pos)
		if d < SEES_FAR and not blind(bearing(f.pos, f.yaw, c.global_position)):
			d -= 10.0 if c.slot == f.target else 0.0
			if d < bs:
				bs = d
				best = c
	if best:
		f.target = best.slot
	return best


## What hurts, and does that come from where it sees nothing?
func _feel(f: Foe, m: Mind, now: float, dt: float) -> void:
	m.pain = maxf(0.0, m.pain - f.max_hp * 0.02 * dt)
	var lost := m.hp - f.hp
	m.hp = f.hp
	if lost <= 0.0 or f.hit_by < 0:
		return
	var by := Game.cars.get_car(f.hit_by)
	if by == null or not blind(bearing(f.pos, f.yaw, by.global_position)):
		return
	m.pain += lost
	m.sore = by.global_position
	if m.sore_at < 0.0 and lost > f.max_hp * 0.001:
		m.sore_at = now + REACTS
		folk.tell(f, HURT, now)


func _walk(f: Foe, m: Mind, dt: float, now: float) -> void:
	var c := _whom(f)
	# Somebody in front of it keeps it busy. But not for ever, when it hurts like that on the other side.
	var sore := m.sore_at > 0.0 and now > m.sore_at and (c == null or m.pain > f.max_hp * 0.05)
	if sore:
		if _turn_on(f, m, dt, now):
			return
	elif c:
		m.seen_at = now
		m.last = c.global_position
		m.lost = false
		if m.pain <= 0.0:
			m.sore_at = -1.0
		_after(f, m, c, dt, now)
		return
	if Game.cars.alive_cars().is_empty():
		_go_on(f, f.yaw, 0.0, dt, 12.0)
		return
	if not m.lost:
		# For a moment it goes on to where that was.
		_go_to(f, m, m.last, TROT * 0.6, TURN, dt, now)
		if now > m.seen_at + 0.45:
			m.lost = true
			m.lost_at = now
			folk.tell(f, LOST, now, Vector3(f.target, 0.0, 0.0))
		return
	var t := now - m.lost_at
	if t < 1.7:
		_go_on(f, f.yaw, 0.0, dt, 20.0)     # It listens, and tries the air.
	elif t < 9.0:
		# All the way round, the way its good eye goes first.
		_go_on(f, f.yaw - TURN_LOOK * dt, WALK * 0.55, dt, 12.0)
	else:
		# Down again, and up where they are. There is always a way under the floor.
		horde._go(f, S.FLAT)


## Round to where it hurts. True: it is still at it.
func _turn_on(f: Foe, m: Mind, dt: float, now: float) -> bool:
	if not horde.calm and now > m.swing and now > f.ready_at and flat(m.sore - _hips(f)).length() < ROUND * f.size + 0.6:
		m.sore_at = -1.0
		m.pain = 0.0
		_swing(f, m, now)
		return true
	var b := bearing(f.pos, f.yaw, m.sore)
	if absf(b) < 0.3:
		m.sore_at = -1.0
		m.pain = 0.0
		m.lost = true
		m.lost_at = now
		return false
	_go_on(f, f.yaw + clampf(b, -TURN_SORE * dt, TURN_SORE * dt), 0.8, dt, 20.0)
	return true


## It has somebody.
func _after(f: Foe, m: Mind, c: Car, dt: float, now: float) -> void:
	var d := flat(c.global_position - f.pos).length()
	var b := bearing(f.pos, f.yaw, c.global_position)
	var high := c.global_position.y - f.pos.y
	if now > f.ready_at and not horde.calm and absf(high) < 5.0:
		if now > m.swing and flat(c.global_position - _hips(f)).length() < ROUND * f.size + 0.4 and (absf(b) > 0.7 or now < m.bite):
			_swing(f, m, now)
			return
		if now > m.bite and absf(b) < 0.5 and d < 8.3 * f.size:
			_bite(f, m, now)
			return
		if now > m.run and d > 15.0 and d < 46.0 and absf(b) < 0.4 and _free(f, f.yaw + b, minf(d, 24.0)):
			runs += 1
			m.till = now + RUN_IN
			m.run = now + randf_range(5.0, 7.5)
			horde._go(f, S.WINDUP)
			folk.tell(f, RUN, now + RUN_IN)
			return
	_go_to(f, m, c.global_position, 0.0 if d < 5.5 * f.size else (WALK if d < 10.0 else TROT), TURN, dt, now)
	if d > SEES_FAR - 10.0:
		if now > m.far_since + 5.0:
			horde._go(f, S.FLAT)
	else:
		m.far_since = now


func _bite(f: Foe, m: Mind, now: float) -> void:
	bites += 1
	m.till = now + BITE_IN + 0.85
	m.bite = m.till + randf_range(0.8, 1.8)
	f.ready_at = m.till + 0.3
	f.how = BITE
	horde._go(f, S.STRIKE)
	folk.tell(f, BITE, now + BITE_IN)


func _swing(f: Foe, m: Mind, now: float) -> void:
	swings += 1
	m.till = now + SWING_IN + 0.95
	m.swing = m.till + randf_range(2.2, 3.8)
	f.ready_at = m.till + 0.5
	f.how = SWING
	horde._go(f, S.STRIKE)
	folk.tell(f, SWING, now + SWING_IN)


func _hips(f: Foe) -> Vector3:
	return f.pos + Vector3(sin(f.yaw), 0.0, cos(f.yaw)) * HIPS * f.size


## Where the car it is after is going to be.
func _ahead(f: Foe, secs: float) -> Vector3:
	var c := Game.cars.get_car(f.target)
	return c.global_position + c.linear_velocity * secs if c else f.pos - Vector3(sin(f.yaw), 0.0, cos(f.yaw))


func _turn_to(f: Foe, p: Vector3, how_fast: float, dt: float) -> void:
	f.yaw = rotate_toward(f.yaw, _yaw_to(f.pos, p), how_fast * dt)


## Straight on, more or less, over whatever is there.
func _run(f: Foe, m: Mind, dt: float, now: float) -> void:
	var c := Game.cars.get_car(f.target)
	if c and c.alive and absf(bearing(f.pos, f.yaw, c.global_position)) < 0.9:
		_turn_to(f, _ahead(f, 0.35), TURN_RUN, dt)
		m.seen_at = now
		m.last = c.global_position
	var wall := not _free(f, f.yaw, 4.8 * f.size)
	var was := f.pos
	_go_on(f, f.yaw, PACE, dt, 48.0)
	if f.t > 0.3 and (wall or flat(f.pos - was).length() < PACE * dt * 0.25):
		walls += 1
		f.vel = Vector3.ZERO
		m.till = now + LIMPS
		horde._go(f, S.SPENT)
		folk.tell(f, WALL, now)
	elif now > m.till:
		f.ready_at = now + 0.7
		horde._go(f, S.MOVE)


## By the way that is there for somebody that big.
func _go_to(f: Foe, m: Mind, p: Vector3, pace: float, turn: float, dt: float, now: float) -> void:
	var to := flat(p - f.pos)
	var yaw := atan2(-to.x, -to.y)
	if to.length() > 9.0 and horde._blocked_between(f.pos, p):
		var dir := horde.flow.dir(f.pos.x, f.pos.z)
		if dir != Vector2.ZERO:
			yaw = atan2(-dir.x, -dir.y)
	if pace > 0.0:
		for off: float in [0.0, 0.4, -0.4, 0.8, -0.8, 1.25, -1.25]:
			if _free(f, yaw + off, 7.0):
				yaw += off
				break
	var b := wrapf(yaw - f.yaw, -PI, PI)
	_go_on(f, f.yaw + clampf(b, -turn * dt, turn * dt), pace * (1.0 if absf(b) < 0.7 else 0.35), dt, 16.0)
	# It cannot get there on its feet.
	if pace > 0.0 and f.slow <= 0.0 and f.stuck <= 0.0 and now > m.going + 3.0:
		if m.going > 0.0 and flat(f.pos - m.was).length() < 2.0:
			horde._go(f, S.FLAT)
		m.going = now
		m.was = f.pos
	elif pace <= 0.0:
		m.going = now
		m.was = f.pos


## It cannot go sideways: always the way it is facing.
func _go_on(f: Foe, yaw: float, pace: float, dt: float, grip: float) -> void:
	f.yaw = wrapf(yaw, -PI, PI)
	pace *= (0.5 if f.slow > 0.0 else 1.0) * (0.3 if f.stuck > 0.0 else 1.0)
	var fwd := Vector2(-sin(f.yaw), -cos(f.yaw))
	var v := fwd * move_toward(maxf(flat(f.vel).dot(fwd), 0.0), pace, grip * dt)
	f.vel = Vector3(v.x, 0.0, v.y)
	var y := f.pos.y
	var s := f.state
	horde._step(f, dt)
	if f.state == S.THROWN:
		# Down a step. It simply goes on.
		f.state = s
		f.pos.y = move_toward(y, horde.data.height(f.pos.x, f.pos.z), 16.0 * dt)


## Is there nothing in the way for so far, as wide as it is?
func _free(f: Foe, yaw: float, far: float) -> bool:
	var data := horde.data
	var fwd := Vector2(-sin(yaw), -cos(yaw))
	var side := Vector2(-fwd.y, fwd.x) * FLANK * f.size * 0.85
	var n := maxi(ceili(far / 1.6), 2)
	for i in n:
		var k := lerpf(far, 2.0, float(i) / n)
		for s: float in [-1.0, 1.0]:
			var q := flat(f.pos) + fwd * k + side * s
			if data.is_blocked(q.x, q.y) or data.is_hole(q.x, q.y) or not data.inside(q.x, q.y, 14.0):
				return false
	return true


# --- Everywhere -------------------------------------------------------------------------------------------------------------------

func _look(f: Foe) -> Shown:
	var l: Shown = _looks.get(f.id)
	if l == null:
		l = Shown.new()
		l.since = Net.now()
		l.high = f.show.y
		_looks[f.id] = l
	return l


func told(f: Foe, what: int, at: float, p: Vector3) -> void:
	var l := _look(f)
	var now := Net.now()
	match what:
		BITE, SWING, RUN:
			l.act = what
			l.heard = now
			l.at = at
			l.done = false
			l.swung = 0.0
			l.got.clear()
			Sfx.at("rat_growl", f.centre(), 3.0, 1.12 if what == RUN else 0.95)
			if what == SWING:
				var hips := f.show + Vector3(sin(f.show_yaw), 0.0, cos(f.show_yaw)) * HIPS * f.size
				hips.y = horde.data.height(hips.x, hips.z)
				Game.vfx.warn(hips, ROUND * f.size, at - now + 0.25)
				_say(hips, ROUND * f.size + 2.0, "JUMP!", Color(1.0, 0.3, 0.15))
		LOST:
			Sfx.at("rat_sniff", f.spine[0] if not f.spine.is_empty() else f.centre(), 4.0)
			if int(p.x) == Net.my_slot and _lost < 3 and Game.hud:
				_lost += 1
				Game.hud.word(f.show + Vector3.UP * 4.6, "LOST YOU", Color(0.75, 0.95, 0.6))
		HURT:
			Sfx.at("rat_squeal", f.centre(), 3.0)
		WALL:
			var nose := f.show + Vector3(-sin(f.show_yaw), 0.35, -cos(f.show_yaw)) * 4.6 * f.size
			Sfx.at("crash_heavy", nose, 4.0, 0.7)
			Sfx.at("rat_yelp", nose, 2.0)
			Game.cam.shake(0.5, nose)
			for i in 9:
				Game.vfx.dust(nose + Vector3(randf_range(-1.6, 1.6), randf_range(-0.8, 1.4), randf_range(-1.6, 1.6)), Vector3(randf_range(-3, 3), randf_range(0, 3), randf_range(-3, 3)), 1.9, 0.5, 1.1)


func _say(p: Vector3, near: float, text: String, col: Color) -> void:
	var c := Game.my_car()
	if _jumps < 4 and c and c.alive and Game.hud and flat(c.global_position - p).length() < near:
		_jumps += 1
		Game.hud.word(c.global_position + Vector3.UP * 2.2, text, col)


func more() -> float:
	return 1.0 + EACH * (Net.players.size() - 1)


## A hit from the left it does not see coming.
func worth(f: Foe, flags: int, dir: Vector3) -> float:
	if flags & Foe.DOT or flat(dir).length() < 0.05:
		return 1.0
	var b := wrapf(atan2(dir.x, dir.z) - f.show_yaw, -PI, PI)
	if b < SEES_LEFT or b > 2.8:
		return 1.0
	var now := Net.now()
	if _blind < 3 and now > _blind_at + 5.0 and Game.hud:
		_blind += 1
		_blind_at = now
		Game.hud.word(f.show + Vector3.UP * 4.6, "BLIND SIDE", Color(1.0, 0.82, 0.35))
	return SOFT


func tick(dt: float) -> void:
	if mine.is_empty() and _looks.is_empty():
		return
	var now := Net.now()
	for f in mine:
		var l := _look(f)
		if f.state != l.state:
			l.state = f.state
			l.since = now
			l.said = false
			l.burst = false
		var age := now - l.since
		f.under = f.state == S.RISE and age < UP_SECS or f.state == S.FLAT and age > DOWN_SECS * 0.6
		_settle(f, l, dt)
		var xf := _stands(f, l, now)
		var b := xf.basis.scaled(Vector3.ONE * f.size)
		if f.model:
			f.spine = PackedVector3Array([xf.origin + b * f.model.limb("Head", f.row), xf.origin + b * f.model.limb("Chest", f.row),
				xf.origin + b * f.model.limb("Belly", f.row), xf.origin + b * f.model.limb("Hips", f.row)])
			l.trap = xf.origin + b * f.model.limb("Trap", f.row)
		if f.state == S.RISE:
			_rising(f, l, now, age)
		elif f.state == S.FLAT and not l.burst and age > 0.35:
			l.burst = true
			_break_open(f.show, f.show_yaw, f.size, 0.7, null)
		if f.under or f.doomed > 0.0:
			continue
		if f.stun <= 0.0 and f.frost <= 0.0 and (f.state == S.STRIKE or f.state == S.MOVE):
			if l.act == SWING and l.swung < 1.2:
				_sweep(f, l, xf, now)
			elif l.act == BITE and not l.done and now >= l.at:
				l.done = true
				_snap(f, xf)
		_bodywork(f, l, now, dt)
		if f.state != S.RISE and f.state != S.FLAT:
			_feet(f, l)
			_drag(f, l, dt)
	for id: int in _looks.keys():
		if not horde.foes.has(id):
			_looks.erase(id)
			_minds.erase(id)


## It is so long that it does not stand on a point but on a line.
func _settle(f: Foe, l: Shown, dt: float) -> void:
	var data := horde.data
	var fwd := Vector2(-sin(f.show_yaw), -cos(f.show_yaw)) * f.size
	var at := flat(f.show)
	var front := data.height(at.x + fwd.x * 2.4, at.y + fwd.y * 2.4)
	var back := data.height(at.x - fwd.x * 3.4, at.y - fwd.y * 3.4)
	if absf(front - back) > 4.5:
		front = f.show.y
		back = f.show.y                     # One end of it is over the edge of something.
	var right := data.height(at.x - fwd.y, at.y + fwd.x)
	var left := data.height(at.x + fwd.y, at.y - fwd.x)
	var k := 1.0 - exp(-9.0 * dt)
	l.pitch = lerpf(l.pitch, atan2(front - back, 5.8 * f.size), k)
	l.roll = lerpf(l.roll, clampf(atan2(right - left, 2.0 * f.size), -0.4, 0.4), k)
	l.high = lerpf(l.high, (front * 3.4 + back * 2.4) / 5.8, k)


## Where it stands, and how. Coming out of the floor, and going back in, it does so nose first.
func _stands(f: Foe, l: Shown, now: float) -> Transform3D:
	var b := Basis(Vector3.UP, f.show_yaw) * Basis(Vector3.RIGHT, l.pitch) * Basis(Vector3.BACK, l.roll)
	var p := Vector3(f.show.x, l.high, f.show.z)
	if f.state == S.RISE:
		var k := clampf((now - l.since - UP_SECS) / OUT_SECS, 0.0, 1.0)
		var up := 0.95 * (1.0 - smoothstep(0.3, 0.92, k))
		var way := 1.0 - pow(1.0 - clampf(k / 0.72, 0.0, 1.0), 2.0)
		b = b * Basis(Vector3.RIGHT, up)
		p += b.z * 6.6 * f.size * (1.0 - way)
	elif f.state == S.FLAT:
		var k := clampf((now - l.since) / DOWN_SECS, 0.0, 1.0)
		b = b * Basis(Vector3.RIGHT, -0.75 * smoothstep(0.0, 0.4, k))
		p += Vector3.UP * sin(minf(k / 0.35, 1.0) * PI) * 1.1 * f.size - b.z * 13.0 * f.size * pow(k, 2.0)
	return Transform3D(b, p)


func lie(f: Foe, _xf: Transform3D, _dt: float) -> Transform3D:
	return _stands(f, _look(f), Net.now())


# --- Up through the floor ---------------------------------------------------------------------------------------------------------

func _rising(f: Foe, l: Shown, now: float, age: float) -> void:
	var p := f.show
	if age > 0.15 and not l.said:
		l.said = true
		Game.vfx.warn(p, 3.6 * f.size, UP_SECS - age)
		_say(p, 9.0, "MOVE!", Color(1.0, 0.3, 0.15))
		Sfx.at("rat_growl", p, 0.0, 0.62)
		Sfx.at("lino_heave", p)
		l.hole = _hole(p, f.show_yaw, f.size, UP_SECS - age)
	if age < UP_SECS:
		if is_instance_valid(l.hole) and l.hole.position.distance_squared_to(p) > 0.04:
			l.hole.put(horde.data.on_ground(p.x, p.z), horde.data.normal(p.x, p.z), f.show_yaw)      # It has found a better place in the last moment.
		if age > 0.15 and randf() < 0.45:
			# The floor rises, and dust comes out of the cracks.
			var q := p + Vector3(randf_range(-2, 2), 0.1, randf_range(-3, 3)) * f.size
			Game.vfx.dust(q, Vector3.UP * randf_range(1.0, 3.5), 0.8, 0.4, 0.6)
			if randf() < 0.3:
				Game.vfx.chunks("rock", q, Vector3.UP * 3.0, 1)
			Game.cam.shake(0.035, p)
		return
	if not l.burst:
		l.burst = true
		_break_open(p, f.show_yaw, f.size, 1.0, l.hole)
		Sfx.at("rat_squeal", p, 3.0, 0.8)
		if now - l.since > UP_SECS + 0.5:
			return                              # Somebody who has only just come does not get hurt by it.
		for c: Car in Game.cars.all.values():
			if not c.mine or not c.alive:
				continue
			var off := c.global_position - p
			var d := flat(off).length()
			if d < 3.6 * f.size and absf(off.y) < 3.0:
				off.y = 0.0
				Game.cars.hurt(c.slot, f.def.dmg * 0.6 * horde.dmg_scale, p, f.def.id, (off.normalized() * 6.0 + Vector3.UP * 11.0) * sqrt(c.def.mass))
				c.shove(Vector3.ZERO, Vector3(randf_range(-3, 3), 0.0, randf_range(-3, 3)))


func _hole(p: Vector3, yaw: float, size: float, heaves: float) -> RatHole:
	var h := RatHole.make(horde.data.on_ground(p.x, p.z), horde.data.normal(p.x, p.z), yaw, size, heaves)
	horde.view.add_child(h)
	return h


## Upwards when it comes out, and down when it goes back: then nothing stands up afterwards.
func _break_open(p: Vector3, yaw: float, size: float, much: float, hole: RatHole) -> void:
	p.y = horde.data.height(p.x, p.z)
	Sfx.at("lino_burst" if Sfx.has("lino_burst") else "boards_burst", p, 3.0 * much, 1.0 if much > 0.9 else 1.15)
	Game.vfx.chunks("rock", p + Vector3.UP * 0.4, Vector3.UP * 12.0 * much, int(20 * much))
	Game.vfx.shock(p, 6.0 * size, Color(0.62, 0.55, 0.46, 0.4), 0.5)
	for i in int(14 * much):
		var out := Vector3.RIGHT.rotated(Vector3.UP, TAU * i / 14.0)
		Game.vfx.dust(p + out * 1.8 * size, out * randf_range(3.0, 7.0) + Vector3.UP * randf_range(1.0, 5.0), 2.0, 0.5, 1.2)
	Game.cam.shake(0.6 * much, p)
	(hole if is_instance_valid(hole) else _hole(p, yaw, size, 0.0)).burst(much < 0.9)
	if horde.multiplayer.is_server():
		_send_flying(p, 3.0 * size, Vector3.UP * 11.0, 20.0)


## Host: whoever is small and in the way.
func _send_flying(p: Vector3, r: float, v: Vector3, dmg: float) -> void:
	for o in horde.near(p, r):
		if o.boss or o.kind == self or o.def.mass > 0.6 or o.rides >= 0 or o.def.flies or o.state == S.THROWN or o.state == S.RISE:
			continue
		var out := o.pos - p
		out.y = 0.0
		horde.throw(o, v + out.normalized() * 4.0)
		horde._take(o, dmg * horde.hp_scale, Foe.RAM, v.normalized(), 8.0, -1)


# --- What it does to a car of mine ----------------------------------------------------------------------------------------------------

## How far the clip of the turn has got. It coils up slowly; from then on it is as fast as it was made.
func _turned(l: Shown, now: float) -> float:
	var go := l.at - 0.5                   # From here on: 0.2 s into the clip.
	if now < go:
		return 0.2 * smoothstep(0.0, 1.0, (now - l.heard) / maxf(go - l.heard, 0.05))
	return 0.2 + now - go


## The same for the bite: it draws back for 0.4 s of the clip, and the teeth meet at 0.7.
func _bitten(l: Shown, now: float) -> float:
	var go := l.at - 0.3
	if now < go:
		return 0.4 * smoothstep(0.0, 1.0, (now - l.heard) / maxf(go - l.heard, 0.05))
	return 0.4 + now - go


func _sweep(f: Foe, l: Shown, xf: Transform3D, now: float) -> void:
	var a := f.model.anim(&"attack2")
	var b := xf.basis.scaled(Vector3.ONE * f.size)
	var t0 := l.swung
	var t1 := _turned(l, now)
	l.swung = t1
	if t0 < 0.05 and t1 >= 0.05:
		Sfx.at("trap_sweep" if Sfx.has("trap_sweep") else "whoosh_heavy", f.centre(), 4.0)
	if t1 < 0.42 or t0 > 1.12:
		return
	var from := xf.origin + b * f.model.limb("Trap", a.x + a.y * t0 / a.z)
	for i in range(1, 5):
		var p := xf.origin + b * f.model.limb("Trap", a.x + a.y * lerpf(t0, t1, i * 0.25) / a.z)
		var way := p - from
		way.y = 0.0
		from = p
		if way.length() < 0.02:
			continue
		way = way.normalized()
		for c: Car in Game.cars.all.values():
			if not c.mine or not c.alive or l.got.has(c.slot) or Horde.car_gap(c, Vector3(p.x, c.middle().y, p.z)) > 0.95 * f.size:
				continue
			l.got[c.slot] = true
			# Whoever is in the air when it comes past only hears it.
			if c.global_position.y > p.y + 0.3 * f.size:
				cleared += 1
				continue
			if c.global_position.y < p.y - 4.0:
				continue
			swept += 1
			Sfx.at("rat_trap_snap", c.global_position, 4.0)
			Game.vfx.sparks(c.middle(), way + Vector3.UP * 0.5, 22)
			Game.vfx.chunks("wood", c.middle(), way * 8.0 + Vector3.UP * 3.0, 4)
			Game.cars.hurt(c.slot, f.def.dmg * 0.9 * horde.dmg_scale, p, f.def.id, (way * 15.0 + Vector3.UP * 6.5) * sqrt(c.def.mass))
			c.shove(Vector3.ZERO, Vector3(0.0, randf_range(4.0, 7.0) * (1.0 if randf() < 0.5 else -1.0), 0.0))
			if c.slot == Net.my_slot:
				Game.cam.shake(0.5)
				Inputs.rumble(1.0, 1.0, 0.4)
	if horde.multiplayer.is_server():
		_send_flying(from, 1.1 * f.size, (from - f.show).normalized() * 12.0 + Vector3.UP * 7.0, 14.0)


func _snap(f: Foe, xf: Transform3D) -> void:
	var p := xf * (TEETH * f.size)
	Sfx.at("rat_bite", p, 3.0)
	var hit := false
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive or Horde.car_gap(c, p) > 1.35 * f.size or c.global_position.y > p.y + 2.0 * f.size:
			continue
		hit = true
		bitten += 1
		var way := -xf.basis.z
		way.y = 0.0
		Game.vfx.sparks(c.middle(), Vector3.UP, 18)
		Game.cars.hurt(c.slot, f.def.dmg * horde.dmg_scale, f.show, f.def.id, (way.normalized().rotated(Vector3.UP, randf_range(-0.7, 0.7)) * 9.0 + Vector3.UP * 6.0) * sqrt(c.def.mass))
		c.shove(Vector3.ZERO, Vector3(randf_range(-2, 2), randf_range(-5, 5), 0.0))
		if c.slot == Net.my_slot:
			Inputs.rumble(0.9, 1.0, 0.35)
	if not hit:
		# Into the floor instead.
		p.y = horde.data.height(p.x, p.z)
		Game.vfx.chunks("rock", p + Vector3.UP * 0.2, Vector3.UP * 5.0, 5)
		Game.vfx.dust(p, Vector3.UP * 2.0, 1.6, 0.45, 0.8)


## It is as solid as a lorry: nobody drives through it, and whoever is in front of it when it runs has a problem.
func _bodywork(f: Foe, l: Shown, now: float, _dt: float) -> void:
	if f.spine.size() < 4:
		return
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive or c.global_position.distance_squared_to(f.show) > 180.0:
			continue
		var mid := c.middle()
		if c.global_position.y > f.show.y + 3.2 * f.size:
			continue
		var q := f.core(Vector3(mid.x, f.show.y + 2.0 * f.size, mid.z))
		var out := mid - q
		out.y = 0.0
		var deep := FLANK * f.size - Horde.car_gap(c, Vector3(q.x, mid.y, q.z))
		if deep <= 0.0:
			continue
		out = out.normalized() if out.length() > 0.05 else c.global_basis.x
		var pace := f.vel
		pace.y = 0.0
		if f.state == S.AIM and pace.length() > 9.0 and flat(mid - f.spine[2]).dot(flat(pace)) > 0.0 and now > _bumped.get(c.slot * 100000 + f.id, -9.0):
			_bumped[c.slot * 100000 + f.id] = now + 1.3
			trampled += 1
			var side := pace.normalized().cross(Vector3.UP) * (1.0 if out.dot(pace.normalized().cross(Vector3.UP)) >= 0.0 else -1.0)
			Sfx.at("crash_heavy", mid, 3.0, 0.85)
			Game.vfx.sparks(mid, pace.normalized() + Vector3.UP, 20)
			Game.cars.hurt(c.slot, f.def.dmg * 0.9 * horde.dmg_scale, f.show, f.def.id, (pace.normalized() * 13.0 + side * 9.0 + Vector3.UP * 7.0) * sqrt(c.def.mass))
			c.shove(Vector3.ZERO, Vector3(randf_range(-3, 3), randf_range(-6, 6), randf_range(-3, 3)))
			if c.slot == Net.my_slot:
				Inputs.rumble(1.0, 1.0, 0.5)
			continue
		var into := (c.linear_velocity - pace).dot(out)
		c.shove(out * (maxf(-into, 0.0) * 0.5 + minf(deep, 1.0) * 1.6) * sqrt(c.def.mass))
	if horde.multiplayer.is_server() and f.state == S.AIM and f.vel.length() > 9.0:
		_send_flying(f.spine[0] + Vector3.DOWN * f.size, 1.5 * f.size, f.vel * 0.6 + Vector3.UP * 8.0, 16.0)


# --- What one sees and hears of it -----------------------------------------------------------------------------------------------------

func clip(f: Foe, speed: float, _dt: float) -> StringName:
	var l := _look(f)
	var now := Net.now()
	if f.frost > 0.0:
		return f.anim
	match f.state:
		S.RISE, S.FLAT:
			f.rate = 2.2
			return &"run"
		S.WINDUP:
			# Down on its elbows.
			f.act = &""
			f.rate = 0.0
			f.anim_t = 0.42 * smoothstep(0.0, RUN_IN * 0.7, now - l.since)
			return &"attack"
		S.STRIKE:
			f.act = &""
			f.rate = 0.0
			if l.act == SWING and now < l.at + 1.1:
				f.anim_t = _turned(l, now)
				return &"attack2"
			if l.act == BITE and now < l.at + 0.95:
				f.anim_t = _bitten(l, now)
				return &"attack"
			f.rate = 1.0
			return &"idle"
		S.AIM:
			f.rate = clampf(speed / (f.model.pace_run * f.size), 0.5, HordeView.LEGS)
			return &"run"
		S.SPENT:
			f.rate = 1.0
			return &"hit" if now - l.since < 0.55 else &"idle"
	return &""


## Every foot that comes down.
func _feet(f: Foe, l: Shown) -> void:
	if f.clip_of != &"run" and f.clip_of != &"walk":
		return
	var n := int(f.anim_t / maxf(f.clip.z, 0.1) * 4.0)
	if n == l.foot:
		return
	l.foot = n
	var pace := flat(f.vel).length()
	if pace < 1.0:
		return
	var p := f.spine[1 if n % 2 == 0 else 3]
	p.y = f.show.y
	Sfx.at("rat_step" if Sfx.has("rat_step") else "body_fall", p, -9.0 + minf(pace, 20.0) * 0.6, randf_range(0.9, 1.1))
	if pace > 14.0:
		Game.cam.shake(0.07, p)
		Game.vfx.dust(p, Vector3.UP * 1.5, 1.3, 0.4, 0.6)


## The trap goes where the tail goes, and that is mostly over the floor.
func _drag(f: Foe, l: Shown, dt: float) -> void:
	var g := horde.data.height(l.trap.x, l.trap.z)
	if l.trap.y - g > 0.75 * f.size:
		l.mark = Vector3.INF
		return
	if l.mark == Vector3.INF or l.mark.distance_squared_to(l.trap) > 36.0:
		l.mark = l.trap
		return
	var way := l.trap - l.mark
	way.y = 0.0
	if way.length() < 0.7:
		return
	if Game.arena.paint:
		var side := way.normalized().cross(Vector3.UP) * 0.42 * f.size
		for s: float in [-1.0, 1.0]:
			Game.arena.paint.track(l.mark + side * s, l.trap + side * s, 0.2, 0.35)
	l.mark = l.trap
	var pace := flat(f.vel).length()
	if pace > 6.0 and randf() < 0.55:
		Game.vfx.sparks(Vector3(l.trap.x, g + 0.1, l.trap.z), way.normalized() * -0.6 + Vector3.UP * 0.6, 3)
	if randf() < 0.35:
		Game.vfx.dust(Vector3(l.trap.x, g + 0.1, l.trap.z), Vector3.UP, 0.9, 0.35, 0.7)


func draw(_dt: float) -> void:
	if mine.is_empty() and _looks.is_empty():
		return
	_drags.share(folk, mine, 90.0, _scrape)
	var now := Net.now()
	for f in mine:
		if f.model and not f.under and f.state != S.SPENT and f.stun <= 0.0 and f.frost <= 0.0:
			_shine(f, now)


## The eyes of a rat shine red when a light falls into them. One of them does.
func _shine(f: Foe, now: float) -> void:
	var xf := _stands(f, _look(f), now)
	var b := xf.basis.scaled(Vector3.ONE * f.size)
	var p := xf.origin + b * f.model.spot("Head", EYE, f.row)
	var out := (xf.origin + b * f.model.spot("Head", EYE + LOOKS, f.row) - p).normalized()
	var to := Game.cam.global_position - p
	var k := smoothstep(0.02, 0.35, out.dot(to.normalized())) * (1.0 - smoothstep(80.0, 120.0, to.length()))
	if k > 0.0:
		Game.trails.dot(p, (0.4 if f.state == S.AIM or f.state == S.WINDUP else 0.25) * f.size, Color(1.0, 0.13, 0.05, 1.0) * k)


func _scrape(f: Foe) -> Vector2:
	var pace := flat(f.vel).length()
	if f.under or f.state == S.RISE or pace < 0.6:
		return Vector2(0.0, 1.0)
	return Vector2(clampf(pace / 9.0, 0.25, 1.0), 0.8 + minf(pace, 22.0) * 0.018)


# --- The end of it ------------------------------------------------------------------------------------------------------------------------

## Too big to come apart, unless it is frozen. It lies down, and that takes a while.
func fell(f: Foe, flags: int, dir: Vector3, power: float) -> bool:
	if f.model == null or f.frost > 0.0 or flags & Foe.FREEZE:
		return false
	var burnt := f.burn > 0.0 and flags & Foe.DOT != 0
	var l := _look(f)
	Sfx.at("rat_squeal", f.centre(), 5.0, 0.85)
	Sfx.at("rat_yelp", f.centre(), 3.0, 0.8)
	if f.under or f.state == S.RISE:
		_look(f).state = -1
		return true
	var c := Carcass.new()
	c.model = f.model
	c.size = f.size
	c.xf = _stands(f, l, Net.now())
	c.tint = 1.6 if burnt else 0.0
	c.wet = horde.view._gore() > 0
	if c.wet:
		Game.vfx.blood(f.centre(), dir * minf(power * 0.3, 8.0) + Vector3.UP * 4.0, 26, f.def.stuff)
		Game.arena.stain(f.show, 2.6 * f.size, Vector3.ZERO, f.def.stuff)
	dead.append(c)
	return true


func bodies(dt: float, eye: Vector3, look: Vector3) -> void:
	for i in range(dead.size() - 1, -1, -1):
		var c := dead[i]
		c.t += dt
		if c.t > LIES:
			c.xf.origin.y -= dt * 1.1 * c.size
			if c.t > LIES + 2.6:
				dead.remove_at(i)
				continue
		if not c.thud and c.t > 0.78:
			c.thud = true
			var p := c.xf.origin
			Sfx.at("body_fall", p, 6.0, 0.6)
			Sfx.at("giant_step", p, -4.0)
			Game.cam.shake(0.5, p)
			for k in 12:
				var out := Vector3.RIGHT.rotated(Vector3.UP, TAU * k / 12.0)
				Game.vfx.dust(p + c.xf.basis.z * randf_range(-3.5, 3.5) + out * 1.6, out * 4.0 + Vector3.UP * 1.2, 1.9, 0.45, 1.3)
			if c.wet:
				Game.arena.stain(p - c.xf.basis.x * 1.4, 2.4, Vector3.ZERO, "flesh")
		var a := c.model.anim(&"death_back")
		var d := c.xf.origin.distance_to(eye)
		if d > 200.0 or d > 30.0 and (c.xf.origin - eye).dot(look) < 0.0:
			continue
		c.model.add(Transform3D(c.xf.basis.scaled(Vector3.ONE * c.size), c.xf.origin), Color(1.0, 0.0, c.tint, 4.42 if c.wet else 4.15),
			Color(a.x + clampf(c.t / a.z, 0.0, 1.0) * a.y, 0.0, 0.0, 0.0), d > 60.0)


func clear() -> void:
	_minds.clear()
	_looks.clear()
	_bumped.clear()
	dead.clear()
	_drags.quiet()
	for n in horde.view.get_children() if horde.view else []:
		if n is RatHole:
			n.queue_free()                   # The next floor has none.
	RatHole.forget()
