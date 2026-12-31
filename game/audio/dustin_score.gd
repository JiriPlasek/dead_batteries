extends RefCounted

const LEAD := 0.15

var phase := 1
var started := 0.0
var pending := 0
var switch_at := 0.0
var bpm := 0.0
var _sheet: Dictionary
var _keep: Array[Resource] = []


static func available() -> bool:
	for i in range(1, 4):
		if Sfx.music_info("dustin_%d" % i).is_empty():
			return false
	return true


func begin(start_time: float, now: float, snapshot: Array = []) -> void:
	phase = 1
	started = start_time
	pending = 0
	switch_at = 0.0
	_keep.clear()
	if not snapshot.is_empty():
		phase = int(snapshot[0])
		started = float(snapshot[1])
		pending = int(snapshot[2])
		switch_at = float(snapshot[3])
	if pending > 0 and now >= switch_at:
		tick(now)
	else:
		_play(now)
	for i in range(phase + 1, 4):
		Sfx.prepare_music("dustin_%d" % i, _keep)


func pack() -> Array:
	return [phase, started, pending, switch_at]


func request(share: float, now: float) -> int:
	if share <= 0.0 or (pending > 0 and switch_at < now + LEAD):
		return 0
	var target := 3 if share <= 1.0 / 3.0 else 2 if share <= 2.0 / 3.0 else 1
	return target if target > maxi(phase, pending) else 0


func downbeat(now: float) -> float:
	var bar := 60.0 * float(_sheet["beats_per_bar"]) / bpm
	return started + ceilf((now + LEAD - started) / bar) * bar


func queue(target: int, at: float) -> void:
	if target > maxi(phase, pending) and target <= 3:
		pending = target
		switch_at = at


func tick(now: float) -> void:
	if pending > 0 and now >= switch_at:
		phase = pending
		started = switch_at
		pending = 0
		switch_at = 0.0
		_play(now)


func _play(now: float) -> void:
	var id := "dustin_%d" % phase
	_sheet = Sfx.music_info(id)
	bpm = float(_sheet["bpm"])
	Sfx.music(id, 0.03, now - started, true)


func beat(now: float) -> float:
	return Sfx.loop_position(_sheet, now - started) * bpm / 60.0
