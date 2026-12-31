class_name Rush
extends Node
## Now and then they all come at once, from one side. One hears it before one sees it: a horn, a scream, drums. The
## director decides when and where; this is what every machine shows and plays of it.

const WARN := 3.4                      ## Seconds between the horn and the first of them.
const LONG := 26.0                     ## After that whoever is left of them is an ordinary enemy again.
const WIDE := 17.0                     ## Half the length of their front.
const DRUMS := 2.4                     ## After the horn and into the hole the scream leaves: a second later they are there.
const WORDS: Array[Array] = [["HERE THEY COME", "All of them. From over there."], ["COMPANY", "Quite a lot of it."], ["DINNER BELL", "You are the dinner."],
	["THEY HEARD YOU", "It was the horn. It is always the horn."], ["RUSH HOUR", "Nobody is going to work."]]

var at := Vector3.INF                  ## Where they come from. INF: nobody is coming.
var since := 0.0
var _drums: AudioStreamPlayer
var _loud := 0.0
var _said := 0
var _told := true


func _init() -> void:
	name = "Rush"


func on() -> bool:
	return at != Vector3.INF


## Host: here they come.
func begin(from: Vector3) -> void:
	_begin.rpc(from, Net.now())


## Host: that was them. Nothing for those who were saved by the bell.
func over(bonus: int) -> void:
	_over.rpc(bonus)


@rpc("authority", "call_local", "reliable", 2)
func _begin(from: Vector3, t0: float) -> void:
	at = from
	since = t0
	_said += 1
	_told = false
	Sfx.ui("posse_horn")
	Sfx.at("horde_scream", from + Vector3.UP * 2.0)
	if Game.hud:
		var w := WORDS[_said % WORDS.size()]
		Game.hud.title(str(w[0]), str(w[1]), Look.RED)


@rpc("authority", "call_local", "reliable", 2)
func _over(bonus: int) -> void:
	if not on():
		return
	at = Vector3.INF
	if bonus <= 0:
		return
	Sfx.ui("rush_over" if Sfx.has("rush_over") else "wave_clear", -3.0)
	Sfx.dale("rush_over", 1, 40.0)
	if Game.hud:
		Game.hud.note("Still here   +$%d" % bonus, Look.GREEN)


## The wave is over, or the evening.
func stop() -> void:
	at = Vector3.INF


func _process(dt: float) -> void:
	var t := Net.now() - since
	var beat := on() and t > DRUMS
	_loud = 1.0 if beat else move_toward(_loud, 0.0, dt * 0.6)
	if beat and _drums == null:
		_drums = Sfx.loop2d("rush_drums_loop", self)
		if _drums.stream:
			_drums.play(clampf(t - DRUMS, 0.0, 8.0) if t < 9.0 else 0.0)
	if _drums:
		Sfx.level(_drums, _loud)
		if _loud <= 0.0:
			_drums.queue_free()
			_drums = null
	Sfx.behind(maxf(_loud, 0.6 if on() else 0.0))
	if on() and not _told and t > 2.8:
		_told = true
		Sfx.dale("rush_1", 1, 40.0, PackedStringArray([] if Game.run.act == 0 else ["desert"]))
	if not on() or Game.horde.data == null:
		return
	# The ground gives them away.
	if t < WARN + 1.5:
		var c := Game.my_car()
		if c == null:
			return
		var way := at - c.global_position
		way.y = 0.0
		var side := way.normalized().cross(Vector3.UP)
		if randf() < dt * 45.0:
			var p := at + side * randf_range(-WIDE, WIDE) + way.normalized() * randf_range(-4.0, 6.0)
			Game.vfx.dust(Game.horde.data.on_ground(p.x, p.z), Vector3.UP * randf_range(2.0, 5.0) - way.normalized() * 3.0, randf_range(2.0, 4.0), 1.6, 0.5)
		if randf() < dt * 6.0:
			Game.cam.shake(0.05 * clampf(t / WARN, 0.2, 1.0))
