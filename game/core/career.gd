class_name Career
## What this player has made of it so far, every setting for itself: how many runs, how far, and whether they have ever got
## all the way. Kept in the profile under "career". Nothing that is played under house rules goes in here.
##
## How far somebody got is told in steps: five for every act, four waves and the boss.

const STEPS := 5                       ## Of an act.
const BOOK := "user://history.jsonl"   ## One line for every run, for finding out how hard it really is. It never leaves this computer.
const PAGES := 400


## {"runs", "wins", "best" (the furthest step, -1 for nowhere yet), "fast" (seconds of the quickest win)} for a setting.
static func of(id: String) -> Dictionary:
	var all: Dictionary = Profile.data.get_or_add("career", {})
	var d: Dictionary = all.get_or_add(id, {})
	for k: String in ["runs", "wins", "fast"]:
		d[k] = int(d.get(k, 0))
	d["best"] = int(d.get("best", -1))
	return d


static func wins(id: String) -> int:
	return int(of(id)["wins"])


## The hardest setting this player has ever got through, as it is shown to others: 0 for none that counts.
static func medal() -> int:
	for i in range(Difficulty.all.size() - 1, -1, -1):
		if Difficulty.all[i].counts and wins(Difficulty.all[i].id) > 0:
			return i
	return 0


## What is engraved on the trophy for a setting: {"name", "car", "people", "secs", "date"}, or nothing if there is none.
static func plate(id: String) -> Dictionary:
	var d := of(id)
	return d.get("first", {"name": str(Profile.data["name"]), "car": "", "people": 1, "secs": d["fast"], "date": ""}) if int(d["wins"]) > 0 else {}


## Steps that there are to be made before somebody has won.
static func goal() -> int:
	return Content.ACTS_BUILT * STEPS


## "Area 51½, wave 3" or "Nowhere, Arizona, Big Earl".
static func place(step: int) -> String:
	var act := step / STEPS % Content.ACTS_BUILT
	var a: Dictionary = Content.ACTS[act]
	return "%s, %s" % [a["name"], a["boss_name"] if step % STEPS == STEPS - 1 else "wave %d" % (step % STEPS + 1)]


static func in_words(level: Difficulty.Level) -> String:
	var d := of(level.id)
	var runs: int = d["runs"]
	var won: int = d["wins"]
	if runs == 0:
		return "You have not tried this one."
	var tries := "1 run" if runs == 1 else "%d runs" % runs
	if won == 0:
		return "%s, not beaten yet. Furthest: %s." % [tries, place(d["best"])]
	return "%s, beaten %s. Quickest: %d min." % [tries, "once" if won == 1 else "%d times" % won, ceili(int(d["fast"]) / 60.0)]


# --- Keeping it -----------------------------------------------------------------------------------------------------------------

## A run that was worth the name has begun. It counts from now on, whatever becomes of it: walking out is not a way of not losing.
static func begun(id: String) -> void:
	of(id)["runs"] += 1
	Profile.stat("runs", 1)


## How far this run has got. True when that is further than ever before.
static func reached(id: String, step: int) -> bool:
	var d := of(id)
	var more: bool = step > int(d["best"])
	d["best"] = maxi(step, d["best"])
	Profile.data["stats"]["best_act"] = maxi(int(Profile.data["stats"].get("best_act", 0)), step / STEPS + 1)
	return more


## ...and all the way. The first time goes on the plate, whatever they call themselves and drive later.
static func beaten(id: String, secs: float, car := "", people := 1) -> void:
	var d := of(id)
	d["wins"] += 1
	if not d.has("first"):
		d["first"] = {"name": str(Profile.data["name"]), "car": car, "people": people, "secs": roundi(secs), "date": Time.get_date_string_from_system()}
	d["fast"] = roundi(secs) if int(d["fast"]) <= 0 else mini(roundi(secs), d["fast"])
	Profile.stat("wins", 1)


## One more line for the book. When it gets too long the oldest go.
static func write_down(line: Dictionary) -> void:
	if App.is_test_run() and not App.has("book"):
		return
	var old: PackedStringArray = []
	if FileAccess.file_exists(BOOK):
		old = FileAccess.get_file_as_string(BOOK).split("\n", false)
	old.append(JSON.stringify(line))
	if old.size() > PAGES:
		old = old.slice(old.size() - PAGES)
	var f := FileAccess.open(BOOK, FileAccess.WRITE)
	if f == null:
		push_error("Could not write %s: %s" % [BOOK, error_string(FileAccess.get_open_error())])
		return
	f.store_string("\n".join(old) + "\n")
	f.close()
