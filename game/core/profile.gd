extends Node
## What a player keeps between sessions. Written to a temporary file first and swapped in, with the previous good save
## kept next to it, so a crash or a power cut in the middle of saving can never cost more than the last change.

signal changed

const PATH := "user://profile.json"
const BACKUP := "user://profile.backup.json"
const VERSION := 1

var data: Dictionary = {}
## Set when the main save was damaged and the backup was used, so the menu can say so.
var recovered := false


static func fresh() -> Dictionary:
	return {
		"version": VERSION, "name": "", "xp": 0, "caps": 0, "packs": 1, "car": "repo", "human": "ron",
		"owned": ["paint_factory", "wheel_stock", "topper_none", "glow_none", "horn_a"],
		"worn": {"paint": "paint_factory", "wheel": "wheel_stock", "topper": "topper_none", "glow": "glow_none", "horn": "horn_a"},
		"seen_tips": [], "pity": 0,
		# So that a host knows who comes back after being cut off. Nobody else gets to see it.
		"ticket": Crypto.new().generate_random_bytes(8).hex_encode(),
		"stats": {"runs": 0, "wins": 0, "kills": 0, "fights": 0, "fights_won": 0, "bones": 0, "best_act": 0, "earned": 0, "seconds": 0},
	}


func _ready() -> void:
	data = _load()
	if str(data["name"]) == "":
		data["name"] = random_name()
	if not App.is_test_run():
		save()


static func random_name() -> String:
	var a: Array[String] = ["Damp", "Divorced", "Uninsured", "Off-brand", "Expired", "Suspicious", "Banned", "Regional", "Reduced", "Part-time"]
	var b: Array[String] = ["Gary", "Linda", "Nige", "Sandra", "Keith", "Maureen", "Clive", "Tracey", "Barry", "Brenda"]
	return a.pick_random() + " " + b.pick_random()


func _load() -> Dictionary:
	for p: String in [PATH, BACKUP]:
		var got := read_save(p)
		if not got.is_empty():
			recovered = p == BACKUP and FileAccess.file_exists(PATH)
			return merge_defaults(got)
	return fresh()


## Returns an empty dictionary when the file is missing, cut short, edited or damaged.
static func read_save(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var text := FileAccess.get_file_as_string(path)
	var nl := text.find("\n")
	if nl < 0 or text.substr(0, nl) != text.substr(nl + 1).md5_text():
		return {}
	var v: Variant = JSON.parse_string(text.substr(nl + 1))
	return v if v is Dictionary else {}


## Fills in anything an older save does not have yet and drops nothing it does have.
static func merge_defaults(got: Dictionary) -> Dictionary:
	var out := fresh()
	for k: String in got:
		if out.get(k) is Dictionary and got[k] is Dictionary:
			(out[k] as Dictionary).merge(got[k] as Dictionary, true)
		else:
			out[k] = got[k]
	out["version"] = VERSION
	return out


static func write_save(path: String, backup: String, d: Dictionary) -> Error:
	var body := JSON.stringify(d)
	var tmp := path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		return FileAccess.get_open_error()
	f.store_string(body.md5_text() + "\n" + body)
	f.flush()
	f.close()
	if read_save(tmp).is_empty():
		return ERR_FILE_CORRUPT
	if not read_save(path).is_empty():
		DirAccess.copy_absolute(ProjectSettings.globalize_path(path), ProjectSettings.globalize_path(backup))
	return DirAccess.rename_absolute(ProjectSettings.globalize_path(tmp), ProjectSettings.globalize_path(path))


func save() -> void:
	if App.is_test_run():
		return
	var err := write_save(PATH, BACKUP, data)
	if err != OK:
		push_error("Could not save the profile: %s" % error_string(err))
	changed.emit()


func stat(k: String, add: int) -> void:
	var s: Dictionary = data["stats"]
	s[k] = int(s.get(k, 0)) + add


func owns(id: String) -> bool:
	return (data["owned"] as Array).has(id)


func grant(id: String) -> bool:
	if owns(id):
		return false
	(data["owned"] as Array).append(id)
	return true


static func level_for(xp: int) -> int:
	return int(floor(sqrt(float(xp) / 120.0))) + 1


static func xp_for(level: int) -> int:
	return 120 * (level - 1) * (level - 1)
