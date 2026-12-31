class_name Moods
extends Node
## What the people round the table make of it all. Everybody watches their own car; a hand goes to a forehead when it is
## wrecked, arms go up when a friend gets it going again, and a wave that is over is a reason to drink. Every machine
## decides for itself who does what: it is only theatre.

const TURN_EVERY := 0.4                    ## Seconds between two looks at where the car has got to.

var _t := 0.0
var _next: Dictionary[int, float] = {}     ## When somebody gets bored next.
var _slammed := -99.0


func _init() -> void:
	name = "Moods"


func _ready() -> void:
	Game.cars.went_down.connect(_on_down)
	Game.cars.came_back.connect(_on_back)
	Game.run.phase_changed.connect(_on_phase)


## Nobody acts while there is a fight on or a car in the hand.
func _free(q: Crew.Seat) -> bool:
	return q.person != null and not Game.crew.lent and not q.bending


func _process(dt: float) -> void:
	_t += dt
	if _t < TURN_EVERY or Game.crew.lent:
		return
	_t = 0.0
	var on := Game.run.playing()
	for s: int in Game.crew.seats:
		var q := Game.crew.seats[s]
		if not _free(q):
			continue
		if not on:
			q.look = Vector3.INF
			continue
		var c := Game.cars.get_car(s)
		if c == null:
			c = _nearest(q)
		q.look = Room.on_table(c.global_position) if c else (Vector3(0, 0.7, 0) if Game.change.on() else Vector3.INF)
		_next[s] = float(_next.get(s, randf_range(6.0, 25.0))) - TURN_EVERY
		if _next[s] <= 0.0:
			_next[s] = randf_range(14.0, 45.0)
			if s >= Crew.GUESTS:
				Game.crew.act(s, ["drink", "drink", "point", "cheer"].pick_random())


## Whoever only watches, watches what happens in front of them.
func _nearest(q: Crew.Seat) -> Car:
	var best: Car
	var at := Room.off_table(Crew.way(q.s).origin)
	for c: Car in Game.cars.all.values():
		if c.alive and (best == null or c.global_position.distance_squared_to(at) < best.global_position.distance_squared_to(at)):
			best = c
	return best


func _on_down(slot: int, _cause: String) -> void:
	var q: Crew.Seat = Game.crew.seats.get(slot)
	if q and _free(q):
		if randf() < 0.45:
			_slam(q)
		else:
			_later(slot, "facepalm", 0.25)
	for s: int in Game.crew.seats:
		if s != slot and randf() < (0.5 if s >= Crew.GUESTS else 0.15):
			_later(s, "point", randf_range(0.4, 1.2))


func _on_back(slot: int) -> void:
	_later(slot, "cheer", 0.1)


func _on_phase(p: int) -> void:
	match p:
		Run.P.SHOP:
			_everybody(["cheer", "drink", "cheer", "", ""])
		Run.P.BOSS:
			_everybody(["point", "facepalm", "point", ""])
		Run.P.SPOILS:
			_everybody(["cheer", "cheer", "cheer", "drink"])
		Run.P.OVER:
			_everybody(["cheer", "cheer"] if Game.run.won else ["facepalm", "facepalm", "slam_table", ""])


func _everybody(what: Array) -> void:
	for s: int in Game.crew.seats:
		var clip: String = what.pick_random()
		if clip != "":
			_later(s, clip, randf_range(0.1, 1.1))


func _later(slot: int, clip: String, secs: float) -> void:
	await get_tree().create_timer(secs).timeout
	var q: Crew.Seat = Game.crew.seats.get(slot)
	if q == null or not _free(q):
		return
	if clip == "slam_table":
		_slam(q)
		return
	Game.crew.act(slot, clip)
	if clip == "drink" and Game.room.shown:
		Sfx.at("beer_open", Crew.over(q.s, 0.1, 1.2), -5.0)


## A fist on the edge of the world.
func _slam(q: Crew.Seat) -> void:
	Game.crew.act(q.slot, "slam_table")
	if Time.get_ticks_msec() * 0.001 - _slammed < 8.0:
		return
	_slammed = Time.get_ticks_msec() * 0.001
	await get_tree().create_timer(0.43).timeout
	if not is_instance_valid(q.person) or Game.run.phase == Run.P.IDLE:
		return
	if Game.crew.big:
		Game.cam.shake(0.22)
		Sfx.at("fist_on_table_far", Room.off_table(Crew.over(q.s, Crew.RIM_IN, Room.RIM_Y)), 0.0)
	elif Game.room.shown:
		Game.room.bump(0.05)
		Sfx.at("fist_on_table", Crew.over(q.s, Crew.RIM_IN, Room.RIM_Y))
