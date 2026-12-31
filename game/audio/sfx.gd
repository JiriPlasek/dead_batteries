extends Node
## Plays every sound and the music. Sounds are looked up by id in audio/sfx.json, so the rest of the game never deals
## with files. A sound that has not been delivered is simply silent.

const POOL_3D := 40
const POOL_2D := 14

class Def:
	var files: Array[String] = []
	var streams: Array[AudioStream] = []
	var db := 0.0
	var pitch_var := 0.05
	var max_voices := 6
	var range_m := 70.0
	var bus := "Sfx"
	var loop := false
	var last_t := -1.0
	var last_i := -1

var defs: Dictionary[String, Def] = {}
var _p3: Array[AudioStreamPlayer3D] = []
var _p2: Array[AudioStreamPlayer] = []
var _playing: Dictionary[Node, String] = {}
var _quiet := false

var _music: Array[AudioStreamPlayer] = []
var _music_i := 0
var _music_defs: Dictionary = {}
var _music_id := ""
var _music_n := 0
var _music_fade: Array[Tween] = [null, null]
var _amb: AudioStreamPlayer
var _amb_id := ""

var _voice: AudioStreamPlayer
var _voice_defs: Dictionary = {}
var _voice_q: Array[Dictionary] = []
var _voice_last: Dictionary[String, int] = {}
var _voice_cool: Dictionary[String, float] = {}
var _voice_until := 0.0
signal said(text: String, secs: float, who: String)       ## who: "" is Dale.
## The music makes room for something else that has a beat. Nothing to do with how loud somebody has set it.
static var step_back: AudioEffectAmplify


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_quiet = DisplayServer.get_name() == "headless"
	var all := _json("res://audio/sfx.json")
	for id: String in all:
		_add_def(id, all[id])
	_music_defs = _json("res://audio/music.json")
	_voice_defs = _json("res://audio/voice.json")
	# Lines nobody has recorded yet are still written on the tape.
	var written := _json("res://audio/dale_lines.json")
	for e: String in written:
		if not _voice_defs.has(e):
			_voice_defs[e] = (written[e] as Array).map(func(t: String) -> Dictionary: return {"text": t, "secs": 1.0 + t.length() * 0.055})
	for i in POOL_3D:
		var p := AudioStreamPlayer3D.new()
		p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
		p.attenuation_filter_cutoff_hz = 9000.0
		p.panning_strength = 0.8
		p.finished.connect(_done.bind(p))
		add_child(p)
		_p3.append(p)
	for i in POOL_2D:
		var p := AudioStreamPlayer.new()
		p.finished.connect(_done.bind(p))
		add_child(p)
		_p2.append(p)
	for i in 2:
		var m := AudioStreamPlayer.new()
		m.bus = "Music"
		m.volume_db = -60.0
		add_child(m)
		_music.append(m)
	_voice = AudioStreamPlayer.new()
	_voice.bus = "Voice"
	add_child(_voice)


var _json_cache: Dictionary[String, Dictionary] = {}
func _json(path: String) -> Dictionary:
	if not _json_cache.has(path):
		var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
		_json_cache[path] = v if v is Dictionary else {}
	return _json_cache[path]


func _add_def(id: String, j: Dictionary) -> void:
	var d := Def.new()
	for f: Variant in j.get("files", []):
		var p := str(f)
		d.files.append(p if p.begins_with("res://") else "res://assets/audio/sfx/" + p.get_file())
	d.db = float(j.get("db", 0.0))
	d.pitch_var = float(j.get("pitch_var", 0.05))
	d.max_voices = int(j.get("max_voices", 6))
	d.range_m = float(j.get("range_m", 70.0))
	d.loop = bool(j.get("loop", false))
	d.bus = {"ui": "Ui", "engine": "Engine", "voice": "Voice", "room": "Room"}.get(str(j.get("bus", "sfx")), "Sfx")
	defs[id] = d


## Every recording there is, except the music. What is heard first comes last.
func files() -> Array[String]:
	var out: Array[String] = []
	for e: String in _voice_defs:
		for j: Dictionary in _voice_defs[e]:
			if j.has("file"):
				out.append("res://assets/audio/voice/" + str(j["file"]).get_file())
	for id in defs:
		out.append_array(defs[id].files)
	return out


func _streams(d: Def) -> Array[AudioStream]:
	if d.streams.is_empty():
		for f in d.files:
			if ResourceLoader.exists(f):
				var s: AudioStream = load(f)
				if d.loop:
					s = looped(s)
				d.streams.append(s)
	return d.streams


static func looped(s: AudioStream) -> AudioStream:
	if s is AudioStreamOggVorbis:
		(s as AudioStreamOggVorbis).loop = true
	elif s is AudioStreamWAV:
		var w := s as AudioStreamWAV
		w.loop_mode = AudioStreamWAV.LOOP_FORWARD
		w.loop_begin = 0
		w.loop_end = int(w.get_length() * w.mix_rate)
	return s


func _pick(d: Def) -> AudioStream:
	var s := _streams(d)
	if s.is_empty():
		return null
	var i := randi() % s.size()
	if s.size() > 1 and i == d.last_i:
		i = (i + 1) % s.size()
	d.last_i = i
	return s[i]


func _voices(id: String) -> int:
	var n := 0
	for k: Node in _playing:
		if _playing[k] == id:
			n += 1
	return n


func _done(p: Node) -> void:
	_playing.erase(p)


## A sound in the world.
var _hold_until := 0.0


## Nothing new makes a sound for a moment. Used while effects are tried out behind the loading screen.
func quiet_for(secs: float) -> void:
	_hold_until = Time.get_ticks_msec() * 0.001 + secs


func has(id: String) -> bool:
	return defs.has(id)


func at(id: String, pos: Vector3, db := 0.0, pitch := 1.0) -> void:
	if Time.get_ticks_msec() * 0.001 < _hold_until:
		return
	if _quiet or not defs.has(id):
		return
	var d: Def = defs[id]
	var now := Time.get_ticks_msec() * 0.001
	if now - d.last_t < 0.018:
		return
	var cam := get_viewport().get_camera_3d()
	if cam and cam.global_position.distance_squared_to(pos) > d.range_m * d.range_m * 2.2 or _voices(id) >= d.max_voices:
		return
	var s := _pick(d)
	if s == null:
		return
	d.last_t = now
	for p in _p3:
		if not p.playing:
			p.stream = s
			p.bus = d.bus
			p.volume_db = d.db + db
			p.pitch_scale = maxf(0.05, pitch * randf_range(1.0 - d.pitch_var, 1.0 + d.pitch_var))
			p.unit_size = d.range_m * 0.16
			p.max_distance = d.range_m * 1.5
			p.global_position = pos
			p.reset_physics_interpolation()
			p.play()
			_playing[p] = id
			return


## One particular recording in the world, a moment from now.
func at_nth(id: String, i: int, pos: Vector3, db := 0.0, after := 0.0) -> void:
	if after > 0.0:
		await get_tree().create_timer(after).timeout
	if _quiet or not defs.has(id):
		return
	var d: Def = defs[id]
	var s := _streams(d)
	if s.is_empty():
		return
	for p in _p3:
		if not p.playing:
			p.stream = s[clampi(i, 0, s.size() - 1)]
			p.bus = d.bus
			p.volume_db = d.db + db
			p.pitch_scale = 1.0
			p.unit_size = d.range_m * 0.16
			p.max_distance = d.range_m * 1.5
			p.global_position = pos
			p.reset_physics_interpolation()
			p.play()
			_playing[p] = id
			return


## A sound without a place: interface, and things that happen to you.
func ui(id: String, db := 0.0, pitch := 1.0) -> void:
	if _quiet or not defs.has(id):
		return
	var d: Def = defs[id]
	var now := Time.get_ticks_msec() * 0.001
	if now - d.last_t < 0.012 or _voices(id) >= d.max_voices:
		return
	var s := _pick(d)
	if s == null:
		return
	d.last_t = now
	for p in _p2:
		if not p.playing:
			p.stream = s
			p.bus = d.bus
			p.volume_db = d.db + db
			p.pitch_scale = maxf(0.05, pitch * randf_range(1.0 - d.pitch_var, 1.0 + d.pitch_var))
			p.play()
			_playing[p] = id
			return


## One particular variation, for rising scales: coins, combos.
func step(id: String, i: int, db := 0.0) -> void:
	if _quiet or not defs.has(id):
		return
	var s := _streams(defs[id])
	if s.is_empty():
		return
	for p in _p2:
		if not p.playing:
			p.stream = s[clampi(i, 0, s.size() - 1)]
			p.bus = defs[id].bus
			p.volume_db = defs[id].db + db
			p.pitch_scale = 1.0
			p.play()
			_playing[p] = id
			return


## A looping sound attached to something. The caller drives volume and pitch and frees it.
func loop3d(id: String, parent: Node, db := 0.0) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	parent.add_child(p)
	if _quiet or not defs.has(id):
		return p
	var d: Def = defs[id]
	var s := _pick(d)
	if s == null:
		return p
	p.stream = looped(s)
	p.bus = d.bus
	p.volume_db = d.db + db
	p.unit_size = d.range_m * 0.16
	p.max_distance = d.range_m * 1.5
	p.attenuation_filter_cutoff_hz = 12000.0
	p.set_meta("base_db", d.db + db)
	if p.is_inside_tree():
		p.play(randf() * s.get_length())
	else:
		p.autoplay = true                    # A map that is still being built.
	return p


func loop2d(id: String, parent: Node, db := 0.0) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	parent.add_child(p)
	if _quiet or not defs.has(id):
		return p
	var d: Def = defs[id]
	var s := _pick(d)
	if s == null:
		return p
	p.stream = looped(s)
	p.bus = d.bus
	p.volume_db = d.db + db
	p.set_meta("base_db", d.db + db)
	p.play(randf() * s.get_length())
	return p


## Sets a loop's loudness as a 0..1 amount on top of its own level, and switches it off when silent.
static func level(p: Node, amount: float, pitch := 1.0) -> void:
	if p == null or not is_instance_valid(p):
		return
	var db := float(p.get_meta("base_db", 0.0)) + linear_to_db(maxf(amount, 0.0001))
	p.set("volume_db", db)
	p.set("pitch_scale", maxf(0.02, pitch))
	p.set("stream_paused", amount < 0.004)


# --- Music ---------------------------------------------------------------------------------------------------------

## 0: as always. 1: right in the background.
static func behind(k: float) -> void:
	if step_back:
		step_back.volume_db = -11.0 * clampf(k, 0.0, 1.0)


func music_info(id: String) -> Dictionary:
	return _music_defs.get(id, {})


static func loop_position(j: Dictionary, seconds: float) -> float:
	var end := float(j["loop_end"])
	if seconds < end:
		return maxf(seconds, 0.0)
	var start := float(j["loop_start"])
	return start + fposmod(seconds - end, end - start)


func _music_path(j: Dictionary) -> String:
	return "res://assets/audio/music/" + str(j.get("file", "")).get_file()


func prepare_music(id: String, keep: Array[Resource]) -> void:
	var path := _music_path(music_info(id))
	if not _quiet and ResourceLoader.exists(path):
		Early.fetch(path, func(st: Resource) -> void: keep.append(st))


## Crossfades to a track. Variants ("act1_b") are picked at random. `from`: so many seconds into it.
func music(id: String, fade := 1.6, from := 0.0, on_beat := false) -> void:
	if id == _music_id and not on_beat:
		return
	_music_id = id
	_music_n += 1
	_fade_out(_music_i, fade)
	_music_i = 1 - _music_i
	if _music_fade[_music_i]:
		_music_fade[_music_i].kill()
	var p := _music[_music_i]
	p.stop()
	if _quiet or id == "":
		return
	var pool: Array[String] = []
	for k: String in _music_defs:
		if k == id or k == id + "_b" or k == id + "_c":
			pool.append(k)
	if pool.is_empty():
		return
	var j: Dictionary = _music_defs[pool.pick_random()]
	var path := _music_path(j)
	if not ResourceLoader.exists(path):
		return
	Early.fetch(path, _music_there.bind(_music_n, j, fade, from, Time.get_ticks_msec(), on_beat))


## A track has come from the disk. Unless something else is wanted by now, it begins, as far in as it would be if it had come
## at once.
func _music_there(st: AudioStream, n: int, j: Dictionary, fade: float, from: float, asked: int, on_beat: bool) -> void:
	if n != _music_n or _music_id == "":
		return
	if st is AudioStreamOggVorbis:
		(st as AudioStreamOggVorbis).loop = bool(j.get("loop", true))
		(st as AudioStreamOggVorbis).loop_offset = float(j.get("loop_start", 0.0))
	var p := _music[_music_i]
	p.process_mode = Node.PROCESS_MODE_PAUSABLE if on_beat else Node.PROCESS_MODE_INHERIT
	p.stream = st
	var db := float(j.get("db", 0.0)) - 6.0
	var elapsed := (Time.get_ticks_msec() - asked) * 0.001
	if on_beat:
		p.volume_db = db
		p.play(loop_position(j, from + elapsed))
		return
	p.volume_db = -40.0
	p.play(from + elapsed if from > 0.0 else 0.0)
	_music_fade[_music_i] = create_tween()
	_music_fade[_music_i].tween_property(p, "volume_db", db, fade * 0.7).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)


func _fade_out(i: int, fade: float) -> void:
	if _music_fade[i]:
		_music_fade[i].kill()
	var t := create_tween()
	t.tween_property(_music[i], "volume_db", -60.0, fade)
	t.tween_callback(_music[i].stop)
	_music_fade[i] = t


## The sound of the place itself, under everything else.
func amb(id: String, fade := 2.0) -> void:
	if id == _amb_id:
		return
	_amb_id = id
	if _amb:
		var t := create_tween()
		t.tween_property(_amb, "volume_db", -60.0, fade)
		t.tween_callback(_amb.queue_free)
		_amb = null
	if id == "" or _quiet or not defs.has(id):
		return
	_amb = loop2d(id, self)
	_amb.bus = "Sfx"
	var loud := _amb.volume_db
	_amb.volume_db = -50.0
	create_tween().tween_property(_amb, "volume_db", loud, fade)


# --- Dale ----------------------------------------------------------------------------------------------------------

## Dale says something about `event`. Low priority lines are dropped when he is already talking; nothing repeats soon.
## Lines with one of the words in `not_this` do not fit what has happened.
func dale(event: String, priority := 1, cooldown := 20.0, not_this := PackedStringArray()) -> void:
	var now := Time.get_ticks_msec() * 0.001
	if now < float(_voice_cool.get(event, -1.0)):
		return
	var pool: Array = _voice_defs.get(event, [])
	if not not_this.is_empty():
		pool = pool.filter(func(j: Dictionary) -> bool:
			for w in not_this:
				if str(j.get("text", "")).contains(w):
					return false
			return true)
	if pool.is_empty():
		return
	if (talking() or not _voice_q.is_empty()) and priority < 2:
		return
	_voice_cool[event] = now + cooldown
	var i := randi() % pool.size()
	if pool.size() > 1 and i == int(_voice_last.get(event, -1)):
		i = (i + 1) % pool.size()
	_voice_last[event] = i
	if priority >= 3:
		hush()
	_voice_q.append(pool[i])


## One line in particular, and at once: for what has to happen on the word.
func say(event: String, which: int) -> void:
	var pool: Array = _voice_defs.get(event, [])
	if which >= pool.size():
		return
	hush()
	_voice_cool[event] = Time.get_ticks_msec() * 0.001 + 8.0
	_voice_last[event] = which
	_voice_q.append(pool[which])


func talking() -> bool:
	return _voice.playing or Time.get_ticks_msec() * 0.001 < _voice_until


func hush() -> void:
	_voice.stop()
	_voice_until = 0.0
	_voice_q.clear()


func _process(_dt: float) -> void:
	if not _voice_q.is_empty() and not talking():
		var j: Dictionary = _voice_q.pop_front()
		_voice_until = Time.get_ticks_msec() * 0.001 + float(j.get("secs", 2.5))
		var path := "res://assets/audio/voice/" + str(j.get("file", "")).get_file()
		said.emit(str(j.get("text", "")), float(j.get("secs", 2.5)), str(j.get("who", "")))
		if not _quiet and ResourceLoader.exists(path):
			_voice.stream = load(path)
			_voice.play()
