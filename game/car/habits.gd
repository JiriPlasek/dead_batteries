class_name Habits
extends RefCounted
## What a car does by itself because its card says so, and the few things from the shop that heal: somebody gives out ice cream,
## somebody counts the dead, somebody shows off, somebody gets paid. Everybody at the table has the same clock and sees the same
## cars, so every machine works out the same and looks after its own ones.
## tools/dev/promises.gd holds all of it to the words on the cards.

const REACH := 18.0                    ## Mr Drippy: as far as his light falls (HealLight)...
const HIGH := 10.0                     ## ...and so far up or down.
const EVERY := 3.0                     ## Seconds between two helpings.
const GIVES := 0.01                    ## Share of its health that a car gets with each.
const KEEPS := 3                       ## The van itself only gets every third one.
const TOLL := 40                       ## Last Ride: so many kills, and the next special is free.
const FLIP := 8.0                      ## Low Life: battery for a flip...
const TRICK := 10.0                    ## ...and for every further whole turn that ends on the wheels.
const BAILIFF := 1.2                   ## The Repo: what elites and bosses pay.
const SIP := 6.0                       ## Pot of Tea: seconds from one sip to the next.
const GULP := 4.0                      ## Other People's Petrol: seconds until there is some more.
const DROPS := 3                       ## Garden Sprinkler: every third kill waters...
const SPRAY := 20.0                    ## ...everybody this close to the car.
const COL := Color(0.30, 1.0, 0.72)    ## Whatever heals has this colour. Nothing else has.

var served: Dictionary[int, float] = {}             ## Per car: when it last got something out of the van.
var _beat := -1
var _sip := -1
var _gulp: Dictionary[int, float] = {}
var _drops: Dictionary[int, int] = {}


func _init() -> void:
	Game.cars.spawned.connect(_on_spawned)


func clear() -> void:
	served.clear()
	_gulp.clear()
	_drops.clear()


## Is there anything to be afraid of? Nobody gets well by driving in circles round the last three of them.
static func in_fight() -> bool:
	var b := Game.boss
	return Game.run.fighting() and not Game.horde.calm and not (b and b.dead) and (Game.horde.count() >= Nerve.ENOUGH or b != null and b.awake)


func watch() -> void:
	var beat := floori(Net.now() / EVERY)
	var sip := floori(Net.now() / SIP)
	if beat == _beat and sip == _sip:
		return
	var fight := in_fight()
	if beat != _beat:
		if fight and _beat >= 0:
			_serve(beat)
		_beat = beat
	if sip != _sip:
		if fight and _sip >= 0:
			for c: Car in Game.cars.all.values():
				if c.mine and not c.going_flat and c.build.fx("brew") > 0.0:
					Game.cars.heal(c.slot, c.max_hp() * c.build.fx("brew") * SIP / 60.0)
		_sip = sip


# --- Mr Drippy --------------------------------------------------------------------------------------------------------------

static func is_van(c: Car) -> bool:
	return c.build.car == "mr_drippy" and c.alive and not c.going_flat


static func within(c: Car, van: Car) -> bool:
	var d := c.global_position - van.global_position
	return absf(d.y) < HIGH and Vector2(d.x, d.z).length() < REACH


## Two vans do not do twice as much, but each is a friend of the other.
func _serve(beat: int) -> void:
	for c: Car in Game.cars.all.values():
		if not c.alive or c.going_flat or c.hp >= c.max_hp() - 0.01:
			continue
		var gets := false
		for van: Car in Game.cars.all.values():
			if is_van(van) and (beat % KEEPS == 0 if van == c else within(c, van)):
				gets = true
				served[van.slot] = Net.now()
		if not gets:
			continue
		if Game.hud:
			Game.hud.word(c.global_position + Vector3.UP * 3.0, "+%d" % maxi(1, roundi(c.max_hp() * GIVES)), COL, 30)
		Game.cars.heal(c.slot, c.max_hp() * GIVES)


# --- Last Ride --------------------------------------------------------------------------------------------------------------

## Where the car lives. It waits with the next one until this one is used.
static func toll(c: Car) -> void:
	var a := c.arsenal
	if a == null or a.gift:
		return
	a.toll += 1
	if a.toll < TOLL:
		return
	a.toll = 0
	a.gift = true
	if c.slot == Net.my_slot:
		Sfx.ui("special_ready")
		if Game.hud:
			Game.hud.word(c.global_position + Vector3.UP * 2.2, "ON THE HOUSE", Look.AMBER)


# --- Low Life ---------------------------------------------------------------------------------------------------------------

func _on_spawned(slot: int) -> void:
	var c := Game.cars.get_car(slot)
	if c == null or not c.mine or c.build.car != "low_life":
		return
	c.flipped.connect(func(_dir: Vector3) -> void: _show_off(c, FLIP))
	c.landed.connect(func(_fall: float, _drop: float) -> void:
		var n := whole_turns(c.turned)
		if n > 0:
			_show_off(c, TRICK * n))


## How often it has gone all the way round, about whichever axis. Nearly is good enough.
static func whole_turns(t: Vector3) -> int:
	return floori(absf(t.x) / TAU + 0.12) + floori(absf(t.y) / TAU + 0.12) + floori(absf(t.z) / TAU + 0.12)


static func _show_off(c: Car, amount: float) -> void:
	if not c.alive or c.going_flat:
		return
	var had := c.battery
	c.charge(amount)
	if c.slot == Net.my_slot and Game.hud and c.battery - had >= 1.0:
		Game.hud.word(c.global_position + Vector3.UP * 2.0, "+%d" % roundi(c.battery - had), Look.GREEN, 30)


# --- The Repo ---------------------------------------------------------------------------------------------------------------

## What a boss pays more when somebody at the table has come to collect.
static func bailiff() -> float:
	for s: int in Net.players:
		var b := Game.run.build_of(s)
		if b and b.car == "repo":
			return BAILIFF
	return 1.0


# --- From the shop ----------------------------------------------------------------------------------------------------------

## Somebody was hit, where the car lives.
func siphon(c: Car, f: Foe) -> void:
	if not c.alive or c.hp >= c.max_hp() or Net.now() < float(_gulp.get(c.slot, 0.0)):
		return
	_gulp[c.slot] = Net.now() + GULP
	Game.vfx.beam(f.centre(), c.global_position + Vector3.UP * 0.8, 0.14, COL, 0.22, 0.25)
	Game.cars.heal(c.slot, c.max_hp() * c.build.fx("siphon"))


## Runs on every machine for everybody who dies. So a friend at another computer gets wet as well.
func on_died(slot: int) -> void:
	var c := Game.cars.get_car(slot)
	if c == null or c.build.fx("share_heal") <= 0.0:
		return
	_drops[slot] = int(_drops.get(slot, 0)) + 1
	if _drops[slot] < DROPS:
		return
	_drops[slot] = 0
	for o: Car in Game.cars.all.values():
		if o.mine and o.alive and o.global_position.distance_to(c.global_position) < SPRAY:
			Game.cars.heal(o.slot, c.build.fx("share_heal"))
