extends Node
## Writes down what the game finds of everything it knows by name: enemies, bosses, cars, guns, items, sounds, what stands on the
## maps, and every file the scripts mention. Run once from the project and once from a finished package, the two lists have to
## be the same: tools/release/compare.sh does that. (The package holds many models only in their joined form.)
##   --out=<file>  --paths=<file with one path a line>

var _out: PackedStringArray = []


func _ready() -> void:
	for e in Content.enemy_list:
		if e.act >= Content.ACTS_BUILT:
			continue                       # Left out on purpose: tools/release/leave_out.txt.
		_say("enemy %d %s" % [e.act, e.id], HordeView.has_look(e))
	for act in Content.ACTS_BUILT:
		var b := Boss.make(act)
		_say("boss %d" % act, b != null)
		if b:
			b.free()
		var d := Director.new()
		for wave in 4:
			d.begin(act, act * 4 + wave, wave, 2)
			var who: Array[String] = []
			for e: Content.EnemyDef in d._pool:
				who.append(e.id)
			_out.append("wave %d.%d: %s" % [act, wave, " ".join(who)])
	if LandlordBody.exists():
		var l := LandlordBody.new()
		add_child(l)
		_say("the Landlord's stamp", l._head != null)
		l.queue_free()
	for id in Content.cars:
		_say("car %s" % id, PartPack.exists("res://assets/vehicles/%s.glb" % id))
	for id in Content.guns:
		_say("gun %s" % id, PartPack.exists("res://assets/guns/%s.glb" % id))
		_say("icon %s" % id, ResourceLoader.exists("res://assets/icons/%s.png" % id))
	for id in Content.items:
		_say("icon %s" % id, ResourceLoader.exists("res://assets/icons/%s.png" % id))
	var lost := 0
	var all := Sfx.files()
	for f in all:
		if not ResourceLoader.exists(f):
			lost += 1
	_out.append("sounds: %d, of them missing: %d" % [all.size(), lost])
	for act in Content.ACTS_BUILT:
		_map(str(Content.ACTS[act]["id"]))
	var list := App.opt("paths")
	if list != "":
		for p in FileAccess.get_file_as_string(list).split("\n", false):
			var q := p.strip_edges()
			if not q.contains("%") and not q.begins_with("res://.godot"):
				_say("file %s" % q, ResourceLoader.exists(q) or FileAccess.file_exists(q) or PartPack.exists(q) or DirAccess.dir_exists_absolute(q))
	var f := FileAccess.open(App.opt("out", "user://inside.txt"), FileAccess.WRITE)
	f.store_string("\n".join(_out) + "\n")
	f.close()
	print("INSIDE %d lines" % _out.size())
	get_tree().quit()


func _say(what: String, there: bool) -> void:
	_out.append("%s %s" % ["yes" if there else "NO ", what])


## Everything that stands on a map, grows there or can be knocked over.
func _map(id: String) -> void:
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://maps/%s/layout.json" % id))
	var seen: Dictionary[String, bool] = {}
	for s: Dictionary in j.get("structures", []):
		seen["res://assets/structures/%s.glb" % s["id"]] = true
	for s: Array in j.get("litter", []):
		seen["res://assets/structures/%s.glb" % s[0]] = true
	for s: Array in j.get("props", []):
		var p := str(s[0]).get_slice(":", 0)
		seen["res://assets/props/%s/%s.glb" % [p, p]] = true
	for k in seen:
		_say("on %s: %s" % [id, k.get_file()], ResourceLoader.exists(k))
	_say("sky of %s" % id, ResourceLoader.exists("res://assets/textures/mural/mural_%s.jpg" % id))
