class_name Fighter
extends RefCounted
## One person in a brawl: where they stand, what they are in the middle of, and how much of them is left. Whoever owns a
## fighter decides for it; on every other machine the same clocks run and the news comes by wire.

enum S { READY, HIT, CHARGE, BLOCK, DODGE, HURT, DOWN, UP, OUT, WON }

const RADIUS := 0.29
const WALK := Vector3(2.0, 1.7, 1.45)      ## Forwards, sideways, backwards.
const LIE := 0.35                          ## On the floor before getting up.
const UP_SPEED := 1.5

## What a pair of hands wants right now, whoever they belong to.
class Wish:
	var move := Vector2.ZERO               ## x to the right, y forwards, as seen from this fighter's eyes.
	var punch := false                     ## Since the last tick.
	var punch_held := false
	var power := false                     ## Held.
	var kick := false
	var head := false
	var block := false                     ## Held.
	var dodge := false

	func rest() -> void:
		punch = false
		kick = false
		head = false
		dodge = false

var slot := 0
var who := "ron"
var title := ""
var group := 0
var person: Person
var size := 1.0
var owned := false                         ## This machine decides for it.
var peer := 1
var wish := Wish.new()
var bot: FightBot

var pos := Vector3.ZERO
var yaw := 0.0
var vel := Vector3.ZERO
var shove := Vector3.ZERO                  ## Being pushed about, dies down by itself.
var state := S.READY
var t := 0.0                               ## In this state, by this fighter's own clock.
var secs := 0.0
var move: Moves.Move
var power := 0.0
var landed := false
var step := -1                             ## Where in the ring of taps.
var step_t := 9.0                          ## Since the last tap landed or missed.
var again := false                         ## Another tap came while this one was on its way.
var thrown := 0.0                          ## Out of rhythm: so much longer until the next blow.
var row := 0                               ## Hit so many times without having had a chance to do something.
var up_t := 9.0                            ## Able to move since then.
var open_to := -9.0                        ## By everybody's clock: open until then.
var spoiled := false                       ## Was hit, as seen from here, before this blow of theirs arrived. So it does not any more.
var arms_t := 9.0                          ## Since the arms were last up.
var sharp := false                         ## This time they went up out of nowhere: that can be a parry.
var asked := ""                            ## What was asked for while nothing could be done, and how long ago.
var asked_t := 9.0
var way := Vector3.ZERO                    ## Of a dodge.
var hurt_clip := ""
var hurt_speed := 1.0

var hp := 100.0
var breath := 100.0
var breath_t := 0.0                        ## Since it was last needed.
var wear: Dictionary[String, float] = {}
var broken: Dictionary[String, bool] = {}
var target: Fighter
var freeze := 0.0
var crawl_until := 0.0                     ## By everybody's clock: something has just snapped.
var crawl_from := 0.0
var hits := 0
var stains := 0
var done_t := 0.0                          ## Since this fighter was out or had won.
var face := 0.0                            ## Which way to turn with the prize.

var net_pos := Vector3.ZERO
var net_vel := Vector3.ZERO
var net_yaw := 0.0
var net_t := 0.0
var _legs := ""
var _stride := 0.0


func alive() -> bool:
	return state != S.OUT and state != S.WON


## Somebody it would make sense to hit.
func standing() -> bool:
	return state not in [S.OUT, S.WON, S.DOWN, S.UP]


func crawling() -> bool:
	return Net.now() < crawl_until


## After a blow has landed: when the next thing can be done.
func rest() -> float:
	return (move.rest if move else 0.0) + thrown


## Has let go of everything they had and can not get their arms up yet. Now is the time to hit them.
func open() -> bool:
	return state == S.HIT and landed and move != null and move.rest + thrown >= 0.45 and t < move.at() + rest()


## How fast this fighter's own time goes by.
func rate() -> float:
	if freeze > 0.0:
		return 0.0
	return Moves.CRAWL if crawling() else 1.0


func tired() -> bool:
	return breath < Moves.SPENT


func fwd() -> Vector3:
	return Vector3(-sin(yaw), 0, -cos(yaw))


static func yaw_to(d: Vector3) -> float:
	return atan2(-d.x, -d.z)


## Can the head go on hitting with that?
func fit(limb: String) -> bool:
	return limb == "" or not broken.has(limb)


func pace() -> float:
	var k := 1.0
	if broken.has("leg_l") or broken.has("leg_r"):
		k *= 0.62
	if tired():
		k *= 0.8
	return k


func set_state(s: S, length := 0.0) -> void:
	state = s
	t = 0.0
	secs = length
	landed = false
	if s != S.HIT:
		move = null
	if s in [S.HURT, S.DOWN, S.OUT]:
		again = false
		step = -1


# --- Every tick, on every machine ------------------------------------------------------------------------------------------------

func tick(dt: float, f: Fight) -> void:
	if freeze > 0.0:
		freeze -= dt
		return
	var k := dt * rate()
	t += k
	step_t += k
	breath_t += k
	up_t += k
	arms_t = 0.0 if state == S.BLOCK else arms_t + k
	asked_t += k
	if state in [S.OUT, S.WON]:
		done_t += dt
	if breath_t > 0.6 and state not in [S.OUT, S.HURT]:
		breath = minf(100.0, breath + k * (26.0 if not broken.has("ribs") else 13.0) * (0.45 if state == S.BLOCK else 1.0))
	if owned:
		_decide(k, f)
	else:
		_follow(dt)
	_pass(f)
	if open():
		open_to = Net.now()


## What ends by itself, ends at the same time everywhere.
func _pass(f: Fight) -> void:
	match state:
		S.HIT:
			if not landed and t >= move.at():
				landed = true
				step_t = 0.0
				if owned:
					f.strike(self)
			# A blow that was seen coming ends here and now.
			if state == S.HIT and t >= maxf(move.secs(), move.at() + rest()):
				_free()
		S.DODGE:
			if t >= Moves.DODGE_SECS:
				_free()
		S.HURT:
			if t >= secs:
				_free()
				up_t = 0.0
		S.DOWN:
			if t >= secs:
				set_state(S.UP, 1.833 / UP_SPEED)
				Sfx.at("cloth_rustle", pos + Vector3.UP * 0.4, -2.0)
				person.play("get_up", 0.1, UP_SPEED)
		S.UP:
			if t >= secs:
				_free()
				up_t = 0.0


func _free() -> void:
	set_state(S.READY)
	_legs = ""


# --- The owner's side ---------------------------------------------------------------------------------------------------------------

func _decide(k: float, f: Fight) -> void:
	if bot:
		bot.think(k, f)
	var d := target.pos - pos if target else fwd()
	d.y = 0.0
	var gap := d.length()
	var turn := 0.0
	var want := Vector3.ZERO
	var side := Vector3(cos(yaw), 0, -sin(yaw))
	match state:
		S.READY, S.BLOCK, S.CHARGE:
			turn = 10.0
			var m := wish.move.limit_length()
			want = fwd() * m.y * (WALK.x if m.y > 0.0 else WALK.z) + side * m.x * WALK.y
			want *= pace() * (1.0 if state == S.READY else 0.5)
			_orders(f)
		S.HIT:
			if not landed:
				turn = 7.0
				# A step into it. People do not hit thin air when they can help it.
				if target and move and gap > 0.01:
					var ideal := move.reach * (size + target.size) * 0.5 * 0.96
					var need := clampf(gap - ideal, -0.25, 0.85)
					want = d / gap * need / maxf(move.at() - t, 0.05)
					want = want.limit_length(5.0)
			else:
				again = again or wish.punch
				if t >= move.at() + rest():
					_orders(f)
			if not landed and wish.punch:
				again = true
		S.HURT:
			# Nothing can be done yet, but what is asked for now is not forgotten. Taps are not kept: whoever only
			# taps has to tap again.
			if wish.dodge or wish.head or wish.kick:
				asked = "dodge" if wish.dodge else ("head" if wish.head else "kick")
				asked_t = 0.0
		S.DODGE:
			want = way * 4.6 * size * (1.0 - smoothstep(0.12, Moves.DODGE_SECS, t))
		S.WON:
			yaw = rotate_toward(yaw, face, 5.0 * k)
	if turn > 0.0 and gap > 0.05:
		yaw = rotate_toward(yaw, yaw_to(d) if target else yaw, turn * k)
	vel = vel.lerp(want, 1.0 - exp(-k * (22.0 if state in [S.HIT, S.DODGE] else 13.0)))
	pos += (vel + shove) * k
	shove = shove.lerp(Vector3.ZERO, 1.0 - exp(-k * 7.0))
	f.keep_inside(self)
	wish.rest()


## Hands and feet: what is asked for, if there is breath for it.
func _orders(f: Fight) -> void:
	var w := wish
	if asked != "":
		if asked_t < Moves.ASK:
			w.dodge = w.dodge or asked == "dodge"
			w.head = w.head or asked == "head"
			w.kick = w.kick or asked == "kick"
		asked = ""
	if w.dodge and breath >= 12.0 and pace() > 0.7:
		var m := w.move if w.move.length() > 0.3 else Vector2(0, -1)
		f.act(self, "dodge", m.normalized())
		return
	if state == S.CHARGE:
		if w.block:
			f.act(self, "block")
		elif not w.power:
			f.act(self, "heavy", Vector2(clampf(t / Moves.CHARGE_SECS, 0.15, 1.0), 0.0))
		return
	if w.head and breath >= 10.0:
		f.act(self, "head")
		return
	if w.kick and breath >= 8.0 and fit("leg_r"):
		f.act(self, "kick")
		return
	if state == S.BLOCK:
		if not w.block and t > 0.12:
			f.act(self, "open")
		return
	if w.block:
		f.act(self, "block")
		return
	if w.power and breath >= 12.0:
		f.act(self, "charge")
		return
	if (w.punch or again or w.punch_held and (state != S.READY or t > Moves.HELD)) and state in [S.READY, S.HIT]:
		again = false
		step = (step + 1) % Moves.RING.size() if step_t < 0.55 and step >= 0 else 0
		f.act(self, Moves.RING[step])


# --- Everybody else's side -------------------------------------------------------------------------------------------------------------

func hear(p: Vector3, v: Vector3, y: float) -> void:
	net_pos = p
	net_vel = v
	net_yaw = y
	net_t = 0.0


func _follow(dt: float) -> void:
	net_t += dt
	var to := net_pos + net_vel * minf(net_t, 0.15)
	if pos.distance_to(to) > 1.5:
		pos = to
	var old := pos
	pos = pos.lerp(to, 1.0 - exp(-dt * 16.0))
	yaw = lerp_angle(yaw, net_yaw, 1.0 - exp(-dt * 16.0))
	vel = vel.lerp((pos - old) / maxf(dt, 0.001), 1.0 - exp(-dt * 12.0))


# --- What it looks like ------------------------------------------------------------------------------------------------------------------

## Starts something. The same call everywhere; `late` is how long ago it really began.
func begin(what: String, extra: Vector2, late := 0.0) -> void:
	late = clampf(late, 0.0, 0.2)
	spoiled = false
	match what:
		"block":
			sharp = arms_t > Moves.DOWN_BEFORE
			set_state(S.BLOCK)
			person.play("block", 0.06, 1.6)
		"open":
			_free()
			person.play("fight_idle", 0.12)
		"charge":
			set_state(S.CHARGE)
			person.play("heavy_charge", 0.08, 0.7 / Moves.CHARGE_SECS)
		"dodge":
			set_state(S.DODGE)
			breath = maxf(0.0, breath - 14.0)
			breath_t = 0.0
			way = (Vector3(cos(yaw), 0, -sin(yaw)) * extra.x + fwd() * extra.y).normalized()
			person.play("dodge_b" if absf(extra.x) < 0.5 else ("dodge_r" if extra.x > 0.0 else "dodge_l"), 0.05, 0.533 / Moves.DODGE_SECS, late)
			Sfx.at("cloth_rustle", pos + Vector3.UP, 0.0)
		_:
			var m := Moves.of(what)
			if m == null or m.clip == "":
				return
			thrown = 0.0
			set_state(S.HIT)
			move = m
			power = clampf(extra.x, 0.0, 1.0) if what == "heavy" else 0.0
			breath = maxf(0.0, breath - m.cost)
			breath_t = 0.0
			person.play(m.clip, 0.05, m.speed, late * m.speed)
			t = late
			Sfx.at(m.whoosh, pos + Vector3.UP * 1.3, -2.0)
			if m.damage > 7.0 and randf() < 0.5:
				voice("grunt")


func voice(kind: String, db := 0.0) -> void:
	var f: bool = str(Content.HUMANS[who][2]) == "f" if Content.HUMANS.has(who) else false
	Sfx.at(kind + ("_f" if f else "_m"), pos + Vector3.UP * 1.5, db)


## Knocked about: which clip, how fast, for how long.
func reel(clip: String, length: float, s := S.HURT) -> void:
	set_state(s, length)
	hurt_clip = clip
	hurt_speed = person.body.secs(clip) / maxf(length, 0.05) if s == S.HURT else 1.0
	person.play(clip, 0.05, clampf(hurt_speed, 0.7, 2.2))
	if clip == "stagger":
		Sfx.at("stumble", pos, -2.0)
	_legs = ""


## The feet, when nothing more important is going on.
func pose(dt: float) -> void:
	person.position = pos
	person.rotation.y = yaw
	person.rate = rate()
	if state == S.HIT and landed and move:
		# Thrown out of rhythm: the arm comes back slowly, and everybody can see that there is nothing in front of them.
		var ends := move.at() + rest()
		if ends > move.secs():
			person.rate *= (move.secs() - move.at()) / (ends - move.at())
	var b := Vector2(vel.dot(Vector3(cos(yaw), 0, -sin(yaw))), vel.dot(fwd()))
	person.over_w = 0.0
	_stride += b.length() * dt * rate()
	if _stride > 0.58 * size:
		_stride = 0.0
		Sfx.at("footstep_concrete", pos, -9.0)
	if state not in [S.READY, S.BLOCK, S.CHARGE]:
		return
	var legs := "fight_idle"
	var v := b.length()
	if v > 0.25:
		if absf(b.x) > absf(b.y):
			legs = "fight_walk_r" if b.x > 0.0 else "fight_walk_l"
		else:
			legs = "fight_walk_f" if b.y > 0.0 else "fight_walk_b"
	if state != S.READY and person.clip() in ["block", "heavy_charge"] and (v <= 0.25 or t < 0.12):
		if state == S.BLOCK and t > 0.2:
			person.rate = 0.0
		return
	if legs != _legs or person.clip() != legs:
		_legs = legs
		person.play(legs, 0.14)
	if legs != "fight_idle":
		person.rate = rate() * clampf(v / (0.86 * size), 0.6, 2.4)
	if state == S.BLOCK:
		person.busy("block", 0.3, 1.0)
	elif state == S.CHARGE:
		person.busy("heavy_charge", t * 0.7 / Moves.CHARGE_SECS if t < Moves.CHARGE_SECS else 0.7 + fposmod(t - Moves.CHARGE_SECS, 0.8), 1.0)


## Where something is on this body, in the world.
func part_at(part: String) -> Vector3:
	var b := person.body
	var f := fwd()
	match part:
		"nose":
			return b.spot("Head") + (f * 0.115 + Vector3.UP * 0.055) * size
		"jaw":
			return b.spot("Head") + (f * 0.085 - Vector3.UP * 0.01) * size
		"skull":
			return b.spot("Head") + Vector3.UP * 0.12 * size
		"ribs":
			return b.spot("Chest") + (f * 0.12 - Vector3(cos(yaw), 0, -sin(yaw)) * 0.08) * size
		"arm_l":
			return b.spot("LeftLowerArm").lerp(b.spot("LeftHand"), 0.5)
		"arm_r":
			return b.spot("RightLowerArm").lerp(b.spot("RightHand"), 0.5)
		"leg_l":
			return b.spot("LeftUpperLeg").lerp(b.spot("LeftLowerLeg"), 0.75)
		"leg_r":
			return b.spot("RightUpperLeg").lerp(b.spot("RightLowerLeg"), 0.75)
	return b.spot("Chest")
