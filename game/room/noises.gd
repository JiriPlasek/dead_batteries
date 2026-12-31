class_name RoomNoises
extends Node3D
## What the room sounds like when nobody says anything: the fridge, two neon signs, strip lights, rain on the high window.
## One of the strip lights has been on its way out for years.

const HUMS: Array[Array] = [
	["fridge_hum_loop", Vector3(5.05, 0.9, -5.4)],
	["neon_buzz_loop", Vector3(3.25, 1.85, -5.7)],
	["neon_buzz_loop", Vector3(6.14, 2.14, -0.52)],
	["strip_light_hum_loop", Vector3(-1.9, 3.2, 6.1)],
	["strip_light_hum_loop", Vector3(1.9, 3.2, 8.5)],
	["room_rain_loop", Vector3(3.3, 2.5, -5.9)],
]
## When the four recordings of the dying lamp click. With every click it comes back on for a moment.
const CLICKS: Array[Array] = [[0.0, 0.17, 0.52], [0.0, 0.08, 0.13, 0.61], [0.0, 0.36], [0.0, 0.05, 0.29, 0.34, 0.83]]
const DARK := 0.05                         ## Seconds before each click during which it is off.

var _loops: Array[AudioStreamPlayer3D] = []
var _next := 6.0
var _which := -1
var _t := 0.0
var _creaked := 0.0


func _ready() -> void:
	for h in HUMS:
		var p := Sfx.loop3d(h[0], self)
		p.position = h[1]
		_loops.append(p)
	Net.player_joined.connect(func(slot: int) -> void:
		if Game.room.shown and Game.crew.seats.has(slot):
			Sfx.at("chair_scrape", Crew.over(Game.crew.seats[slot].s, -0.2, 0.1), -4.0))


## With the picture: silent while we are down on the table.
func on(yes: bool) -> void:
	for p in _loops:
		Sfx.level(p, 1.0 if yes else 0.0)
	if yes:
		Sfx.amb("amb_room")


func _process(dt: float) -> void:
	var room := Game.room
	if not room.shown:
		return
	_creaked -= dt
	if _which < 0:
		_next -= dt
		if _next <= 0.0:
			_next = randf_range(16.0, 55.0)
			_which = randi() % CLICKS.size()
			_t = -DARK
			Sfx.at_nth("strip_light_flicker", _which, (room.lamps["strip_3"] as Light3D).position if room.lamps.has("strip_3") else Vector3(0, 3, 8), 0.0, DARK)
		return
	_t += dt
	var clicks := CLICKS[_which]
	var lit := 1.0
	for c: float in clicks:
		if _t > c - DARK and _t < c:
			lit = 0.12
	if _t > float(clicks[-1]):
		_which = -1
		lit = 1.0
	room.flicker(lit if Settings.on("access/flashes") else 1.0)


## The big lamp got a push.
func creak(v: float) -> void:
	if v >= 0.03 and _creaked <= 0.0:
		_creaked = 2.5
		Sfx.at("lamp_swing", Game.room.lamp.position - Vector3.UP * 0.4, linear_to_db(clampf(v / 0.08, 0.3, 1.2)))
