extends RefCounted
## The Landlord's music in two parts: one while he is in the air, and the other from the first bar after he lets go. Every machine works out
## the same bar from the moment he fell by the clock they share, so nobody has to be told, and whoever joins in the middle only
## has to know when that was.

const IDS: Array[String] = ["landlord_1", "landlord_2"]

var part := 0
var started := 0.0                     ## When the part that is playing began, by the clock everybody shares.
var change := INF                      ## When the next one begins.
var _keep: Array[Resource] = []


static func available() -> bool:
	return not Sfx.music_info(IDS[0]).is_empty()


## `t0`: when the fight began. `fell`: when he let go, if he has.
func begin(t0: float, now: float, fell := INF) -> void:
	part = 0
	started = t0
	change = INF
	_keep.clear()
	if fell < INF:
		drop(fell)
	if now < change:
		_play(now)
		if not Sfx.music_info(IDS[1]).is_empty():
			Sfx.prepare_music(IDS[1], _keep)
	else:
		tick(now)


## He has let go. That happens once.
func drop(fell: float) -> void:
	if part == 0 and change == INF and not Sfx.music_info(IDS[1]).is_empty():
		change = next_bar(Sfx.music_info(IDS[0]), started, fell)


func tick(now: float) -> void:
	if now >= change:
		part = 1
		started = change
		change = INF
		_play(now)


## The first bar line at or after `at` in a track that began at `from`. The lines are where they are in the file: it goes back to the
## beginning of its loop, and nobody promises that this is a whole number of bars after the start.
static func next_bar(j: Dictionary, from: float, at: float) -> float:
	var bar := 60.0 * float(j.get("beats_per_bar", 4)) / maxf(float(j.get("bpm", 120.0)), 1.0)
	var first := float(j.get("first_beat", 0.0))
	var end := float(j["loop_end"])
	var t := maxf(at, from)
	for i in 3:
		var p: float = Sfx.loop_position(j, t - from)
		var line := first + ceilf((p - first) / bar - 0.0001) * bar
		if line <= end + 0.001:
			return t + line - p
		t += end - p + 0.0001
	return t


func _play(now: float) -> void:
	Sfx.music(IDS[part], 0.05, now - started, true)
