class_name Nerve
extends RefCounted
## A battery is charged by fighting, and it goes flat by running away. Whoever has not hurt anybody for a while, with enough of
## them about, loses first the battery and then the car, bit by bit, until they hit something again. It does not matter where
## they are: on a roof, down the drain or at the other end of the table. Every machine looks after its own cars.

const ENOUGH := 6                      ## With fewer of them left nobody is running away from anything.
const WARN := 3.0                      ## Seconds beforehand in which it says so.
const DRAIN := 30.0                    ## Battery a second.
const HURT := 0.05                     ## Share of the health a second once the battery is empty.
const EVERY := 0.5
const BIG_ONE := 2.0                   ## A boss is not always within reach. So it takes so many times as long.
const CAUSE := "flat"
const BIG_GAIN := 500.0                ## Battery that somebody gets who takes a whole boss apart on their own, all in all.
const DEEP := 5.0                      ## After so many seconds in a pipe there is no signal any more. Nobody gets to them down there, so shooting out of it does not count either.

var quiet: Dictionary[int, float] = {} ## Per car: seconds since it last hurt somebody.
var _under: Dictionary[int, float] = {} ## ...and for how long it has been in a pipe.
var _next: Dictionary[int, float] = {}
var _whine: AudioStreamPlayer          ## My own car while it runs out.
var _said := 99                        ## The last second that was counted down.


func _init() -> void:
	Game.horde.struck.connect(_on_struck)


func clear() -> void:
	quiet.clear()
	_under.clear()
	_next.clear()
	_hush()


func _on_struck(f: Foe, dmg: float, flags: int, slot: int) -> void:
	# What is still burning was set on fire a while ago.
	if slot < 0 or dmg <= 0.0 or flags & Foe.DOT != 0 or no_signal(slot):
		return
	quiet[slot] = 0.0
	# There is not much to kill while a boss is about, so that one pays by the piece.
	if f.boss:
		var c := Game.cars.get_car(slot)
		if c and c.mine and c.alive:
			c.charge(minf(dmg, f.boss.max_hp) / f.boss.max_hp * BIG_GAIN * Net.players.size())


## Seconds until a car begins to go flat. Below zero: for how long it has been.
func left(slot: int) -> float:
	return Difficulty.at().nerve * (BIG_ONE if Game.boss and Game.boss.awake else 1.0) - float(quiet.get(slot, 0.0))


func going(slot: int) -> bool:
	return left(slot) <= 0.0


func no_signal(slot: int) -> bool:
	return float(_under.get(slot, 0.0)) > DEEP


func watch(dt: float) -> void:
	var on := Game.run.fighting() and not Game.horde.calm and not (Game.boss and Game.boss.dead) and Game.horde.count() >= ENOUGH
	for c: Car in Game.cars.all.values():
		if not c.mine:
			continue
		_under[c.slot] = float(_under.get(c.slot, 0.0)) + dt if c.in_pipe else 0.0
		if not on or not c.alive or c.safe > 0.0:
			quiet[c.slot] = 0.0
			c.going_flat = false
			continue
		quiet[c.slot] = float(quiet.get(c.slot, 0.0)) + dt
		c.going_flat = going(c.slot)
		if not c.going_flat:
			continue
		c.battery_free = 0.0
		c.battery = maxf(0.0, c.battery - DRAIN * dt)
		if c.battery > 0.0 or Net.now() < float(_next.get(c.slot, 0.0)):
			continue
		_next[c.slot] = Net.now() + EVERY
		Game.vfx.sparks(c.global_position + Vector3.UP * 0.6, Vector3.UP, 7, Color(1.0, 0.45, 0.15))
		Game.cars.hurt(c.slot, c.full_hp() * HURT * EVERY, c.global_position, CAUSE)
	_listen()


## Three beeps, and then one hears it going.
func _listen() -> void:
	var me := Game.my_car()
	var t := ceili(left(Net.my_slot)) if me and me.alive else 99
	if t < _said and t > 0 and t <= WARN:
		Sfx.ui("flat_warn")
	_said = t
	if me and me.going_flat:
		if _whine == null:
			_whine = Sfx.loop2d("flat_loop", Game.run)
			Sfx.dale("going_flat", 1, 60.0)
	elif _whine:
		_hush()
		if me and me.alive:
			Sfx.ui("flat_over")


func _hush() -> void:
	if _whine:
		_whine.queue_free()
		_whine = null
