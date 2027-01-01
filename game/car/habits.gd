class_name Habits
extends RefCounted
## What a car does by itself because its card says so, and the few things from the shop that heal: somebody gives out ice cream,
## somebody counts the dead, somebody shows off, somebody gets paid. Everybody at the table has the same clock and sees the same
## cars, so every machine works out the same and looks after its own ones.
## tools/dev/promises.gd holds all of it to the words on the cards.

const REACH := 18.0                    ## Mr Drippy: as far as his light falls (HealLight)...
const HIGH := 10.0                     ## ...and so far up or down.
const AID := 0.4                       ## Health a second for everybody in it...
const OWN := 0.2                       ## ...and for the van itself.
const TOLL := 40                       ## Last Ride: so many kills, and the next special is free.
const FLIP := 8.0                      ## Low Life: battery for a flip...
const TRICK := 10.0                    ## ...and for every further whole turn that ends on the wheels.
const BAILIFF := 1.2                   ## The Repo: what elites and bosses pay.
const GULP := 3.0                      ## Other People's Petrol: seconds until there is some more.
const DROPS := 3                       ## Garden Sprinkler: every third kill waters...
const SPRAY := 20.0                    ## ...everybody this close to the car.
const TUNE := 12.0                     ## The van plays its tune when somebody begins to get better in its light, and again after so long.
const COL := Color(0.30, 1.0, 0.72)    ## Whatever heals has this colour. Nothing else has.

var busy: Dictionary[int, float] = {}               ## Per van: when somebody last got better in its light...
var served: Dictionary[int, float] = {}             ## ...and when that last came to a whole point of health.
var _tune: Dictionary[int, float] = {}
var _owed: Dictionary[int, float] = {}              ## Per car: what it got out of a van since the last whole one.
var _last := 0.0
var _gulp: Dictionary[int, float] = {}
var _drops: Dictionary[int, int] = {}


func _init() -> void:
	Game.cars.spawned.connect(_on_spawned)


func clear() -> void:
	busy.clear()
	served.clear()
	_tune.clear()
	_owed.clear()
	_gulp.clear()
	_drops.clear()


## What heals by itself does so all the time: in a fight, between two waves, in the shop. Everybody looks after the cars that live
## with them, and sees what the others get.
func watch() -> void:
	var now := Net.now()
	var dt := clampf(now - _last, 0.0, 0.5) if _last > 0.0 else 0.0
	_last = now
	for c: Car in Game.cars.all.values():
		if not c.alive or c.hp >= c.max_hp():
			_owed.erase(c.slot)
			continue
		var light := _light(c)
		if light > 0.0:
			_serve(c, light * dt, now)
		if c.mine:
			Game.cars.heal(c.slot, (light + c.build.fx("brew")) * dt, true)


## Health a second that a car gets without doing anything for it.
static func rate(c: Car) -> float:
	return _light(c) + c.build.fx("brew") if c.alive else 0.0


# --- Mr Drippy --------------------------------------------------------------------------------------------------------------

static func is_van(c: Car) -> bool:
	return c.build.car == "mr_drippy" and c.alive


static func within(c: Car, van: Car) -> bool:
	var d := c.global_position - van.global_position
	return absf(d.y) < HIGH and Vector2(d.x, d.z).length() < REACH


## Two vans do not do twice as much, but each is a friend of the other.
static func _light(c: Car) -> float:
	var most := 0.0
	for van: Car in Game.cars.all.values():
		if is_van(van) and (van == c or within(c, van)):
			most = maxf(most, OWN if van == c else AID)
	return most


## A number for every whole point, and a flash of the light it came out of.
func _serve(c: Car, gets: float, now: float) -> void:
	var whole := float(_owed.get(c.slot, 0.0)) + gets >= 1.0
	_owed[c.slot] = float(_owed.get(c.slot, 0.0)) + gets - (1.0 if whole else 0.0)
	for van: Car in Game.cars.all.values():
		if is_van(van) and (van == c or within(c, van)):
			var quiet := now - float(_tune.get(van.slot, -99.0))
			if quiet > TUNE or quiet > TUNE * 0.5 and now - float(busy.get(van.slot, -99.0)) > 3.0:
				_tune[van.slot] = now
				Sfx.at("heal_chime", van.global_position)
			busy[van.slot] = now
			if whole:
				served[van.slot] = now
	if whole and Game.hud:
		Game.hud.word(c.global_position + Vector3.UP * 3.0, "+1", COL, 30)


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
	Sfx.at("petrol_sip", c.global_position)
	Game.cars.heal(c.slot, c.build.fx("siphon"))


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
