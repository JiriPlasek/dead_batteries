class_name SceneChange
extends Node3D
## Between two acts the table works like a stage: the old world goes down with everything on it, two shutters come out of
## the rim and close over the hole, and the next world comes up from under them. Everybody watches by the same clock. While
## the shutters are closed the host waits until the next world stands at every table, so nobody arrives before it does.

const OUT := 2.7                           ## Seconds until the camera is among the people and it can begin.
const PICKED_UP := 1.2                     ## By now everybody has taken their car off the table.
const SINK := 2.7
const SHUT_AT := OUT + 1.5
const SHUT := 1.35
const PATIENCE := 12.0                     ## The host waits this long for the slowest table, but not longer...
const HURRY := 5.0                         ## ...and after this long a table stops being gentle about it.
const OPEN := 1.35
const RAISE_AT := 0.35
const RAISE := 3.3
const LOOK := 1.1                          ## A moment to look at it before the hands come.
const DEEP := 27.0                         ## How far down, in the map's own metres. The tallest thing has to fit under the shutters.
const ABOVE := 92.0                        ## Whoever hangs on lines comes from up there, out of the dark over the lamp.
const SLOT_Y := 0.884                      ## Where in the rim the shutters come out.
const DIR := "res://assets/room/shutters/"

enum S { NONE, DOWN, UP }

var state := S.NONE
var _act := 0
var _t0 := 0.0
var _up := INF                             ## When it begins to come up. Set by the host.
var _stands_here := false                  ## The next world is on this table.
var _tables: Dictionary[int, bool] = {}    ## Host: the peers at whose table it stands.
var _since := 0.0                          ## When it stood at the host's own table.
var _halves: Array[MeshInstance3D] = []
var _hum: AudioStreamPlayer
var _done: Dictionary[String, bool] = {}
var _swapped := 0.0
var _lamp_from := 1.0
var _foil_from := Color.WHITE


func _init() -> void:
	name = "SceneChange"
	Game.change = self


func on() -> bool:
	return state != S.NONE


# --- Beginning and end --------------------------------------------------------------------------------------------------------

## Everywhere: the world on the table is about to be replaced by that of another act.
func begin(act: int, t0: float) -> void:
	_act = act
	_t0 = t0
	_up = INF
	_stands_here = false
	_tables.clear()
	_done.clear()
	state = S.DOWN
	Game.arena.prepare(act)
	_make()
	Game.main.rise("over_table")


## Somebody sat down in the middle of it. Their table has the next world on it already.
func join(act: int) -> void:
	_act = act
	_t0 = -INF
	_up = INF
	_done.clear()
	_done["swap"] = true
	state = S.DOWN
	_say_it_stands()


## Called off, or over.
func stop() -> void:
	if state == S.NONE:
		return
	state = S.NONE
	for h in _halves:
		h.visible = false
	if _hum:
		_hum.queue_free()
		_hum = null
	if Game.arena.map:
		Game.arena.map.sink(0.0)
		Game.arena.map.let_down(0.0)


## Host: it is up, and everybody has had a look.
func finished() -> bool:
	return state == S.UP and Net.now() > _up + RAISE_AT + RAISE + LOOK


# --- Whose table is ready -----------------------------------------------------------------------------------------------------

func _say_it_stands() -> void:
	_stands_here = true
	if multiplayer.is_server():
		_tables[1] = true
		_since = Net.now()
	else:
		_stands.rpc_id(1)


@rpc("any_peer", "call_remote", "reliable")
func _stands() -> void:
	_tables[multiplayer.get_remote_sender_id()] = true


func _everybody() -> bool:
	for s: int in Net.players:
		var p := Net.players[s]
		if not p.bot and not _tables.has(p.peer):
			return false
	return true


@rpc("authority", "call_local", "reliable")
func _raise(t: float) -> void:
	if state == S.NONE:
		return
	if not _stands_here:                     # This table stood still for so long that the others went on without it.
		if _first("cars"):
			Game.run.take_cars_off()
		_swap()
	_up = t
	state = S.UP


# --- What there is to see -----------------------------------------------------------------------------------------------------

func _make() -> void:
	if not _halves.is_empty():
		return
	for side: float in [-1.0, 1.0]:
		var o := MeshKit.Out.new()
		const HOLE := 3.52
		for k: Vector2 in [Vector2(0, -HOLE), Vector2(side * HOLE, -HOLE), Vector2(side * HOLE, HOLE), Vector2(0, HOLE)]:
			o.v.append(Vector3(k.x, 0.0, k.y))
			o.n.append(Vector3.UP)
			o.uv.append(k)
			o.c.append(Color.WHITE)
		o.tri(0, 1, 2)
		o.tri(0, 2, 3)
		var m := ShaderMaterial.new()
		m.shader = preload("res://room/shutters.gdshader")
		m.set_shader_parameter("side", side)
		m.set_shader_parameter("t_diff", Surfaces.tex("metal_plate_02", "diff"))
		m.set_shader_parameter("t_arm", Surfaces.tex("metal_plate_02", "arm"))
		m.set_shader_parameter("t_paint", load(DIR + "paint.png"))
		var mi := MeshInstance3D.new()
		mi.mesh = o.mesh(null, m)
		mi.position.y = SLOT_Y
		mi.custom_aabb = AABB(Vector3(-7.1, -0.1, -3.6), Vector3(14.2, 0.2, 7.2))
		mi.layers |= Room.LAYER | Room.LOOSE
		mi.visible = false
		add_child(mi)
		_halves.append(mi)


## Behind the loading screen.
func rehearse(on_: bool) -> void:
	_make()
	_shutters(0.4 if on_ else 0.0)


func _shutters(k: float) -> void:
	for h in _halves:
		h.visible = k > 0.001
		(h.mesh.surface_get_material(0) as ShaderMaterial).set_shader_parameter("shut", k)


## True once.
func _first(what: String) -> bool:
	if _done.has(what):
		return false
	_done[what] = true
	return true


## Slow, quick, and with a jolt at the end, the way a motor and two chains do it.
static func _haul(t: float) -> float:
	t = clampf(t, 0.0, 1.0)
	return lerpf(smoothstep(0.0, 1.0, t), t, 0.45)


func _process(_dt: float) -> void:
	if state == S.NONE:
		return
	var now := Net.now()
	var t := now - _t0
	if state == S.DOWN and _t0 > 0.0:
		_going_down(t)
	elif state == S.UP:
		_coming_up(now - _up)
	if _stands_here and _t0 > 0.0:
		# The lamp gets another foil while there is nothing to see but the shutters.
		var to := Room.lamp_for(Game.arena.map.id)
		var k := smoothstep(0.0, 1.5, t - _swapped)
		Game.room.table_lamp(lerpf(_lamp_from, to[0], k), _foil_from.lerp(to[1], k))
	if multiplayer.is_server() and state == S.DOWN and _stands_here and (_everybody() or now > _since + PATIENCE):
		_raise.rpc(now + 0.3)


func _going_down(t: float) -> void:
	var arena := Game.arena
	if t > PICKED_UP and _first("cars"):
		Game.run.take_cars_off()
	if t < OUT:
		return
	if _first("down"):
		_rumble(true)
		Sfx.at("table_creak", Vector3(0, 0.8, 0), 3.0, 0.8)
		Game.room.bump(0.05)
	var k := _haul((t - OUT) / SINK)
	if not _stands_here:
		arena.map.sink(DEEP * k)
		_shake(k)
	if t > SHUT_AT and _first("shutters"):
		Sfx.at("whoosh_heavy", Vector3(0, SLOT_Y, 0), 4.0, 0.6)
		Game.room.cam.go(RoomCam.View.of(Vector3(1.5, 2.75, 4.1), Vector3(0.0, 0.70, 0.15), 50.0), 3.0)
	var shut := _haul((t - SHUT_AT) / SHUT)
	_shutters(shut)
	if shut >= 1.0 and _first("closed"):
		Sfx.at("crate_land", Vector3(0, SLOT_Y, 0), 6.0, 0.7)
		Game.room.bump(0.04)
		Game.room.cam.shake(0.35)
	if shut >= 1.0 and k >= 1.0 and _first("still"):
		_rumble(false)
	if t > SHUT_AT + SHUT + 0.25 and not _stands_here:
		if arena.next:
			arena.next.slice = 16.0
		if arena.prepared(_act) or t > SHUT_AT + SHUT + HURRY:
			_swap()


## Under the closed shutters nobody sees how it is done.
func _swap() -> void:
	_lamp_from = Game.room.lamp_level
	_foil_from = Game.room.lamp_tone
	Game.arena.open(_act)
	Game.loot.lay_out(Game.arena.map.data)
	Game.arena.map.sink(DEEP)
	Game.arena.map.let_down(ABOVE)
	_swapped = Net.now() - _t0
	Sfx.at("switch_on", Game.room.lamp.position, 6.0, 0.8)
	_say_it_stands()


func _coming_up(t: float) -> void:
	if t < 0.0:
		return
	var here := _t0 > 0.0                    # Whoever came later has seen it standing all along.
	if _first("open"):
		if here:
			_rumble(true)
			Sfx.at("whoosh_heavy", Vector3(0, SLOT_Y, 0), 4.0, 0.7)
			Game.room.cam.go(RoomCam.View.of(Vector3(-2.35, 1.62, 3.55), Vector3(0.55, 0.62, -0.55), 46.0), RAISE + 0.8)
		Sfx.music("act%d" % (_act + 1), 3.0)
	if not here:
		return
	_shutters(1.0 - _haul(t / OPEN))
	var k := _haul((t - RAISE_AT) / RAISE)
	Game.arena.map.sink(DEEP * (1.0 - k))
	Game.arena.map.let_down(ABOVE * (1.0 - smoothstep(0.0, 1.0, (t - RAISE_AT - 0.5) / (RAISE + 0.4))))
	_shake(k)
	if t > RAISE_AT + 1.0 and _first("dale"):
		Sfx.dale("act%d_start" % (_act + 1), 2, 5.0)
	if k >= 1.0 and _first("up"):
		_rumble(false)
		Sfx.at("crate_land", Vector3(0, 0.6, 0), 6.0, 0.55)
		Game.room.bump(0.07)
		Game.room.cam.shake(0.5)


## A motor from a garage door and two chains. It has never been serviced.
func _shake(k: float) -> void:
	if k > 0.0 and k < 1.0 and Game.room.shown:
		Game.room.cam.shake(0.05)


func _rumble(yes: bool) -> void:
	if yes and _hum == null:
		_hum = Sfx.loop2d("scenery_rise_loop", self, -3.0)
	elif not yes and _hum:
		var p := _hum
		_hum = null
		var t := create_tween()
		t.tween_property(p, "volume_db", -60.0, 0.5)
		t.tween_callback(p.queue_free)
