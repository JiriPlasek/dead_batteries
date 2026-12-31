extends Node
## Deals the titles for every possible company, thousands of times: does everybody get exactly one, is it written out to the
## end, and how often does each of them come up?
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 100 tools/dev/titles.gd [--rounds=60]


func _ready() -> void:
	seed(int(App.opt("seed", "1")))
	Net.host(false)
	Game.run.start(0)
	await get_tree().physics_frame
	var N := ScoreBoard.N
	var seen := {}
	var dealt := 0
	var bad := 0
	var twice := 0
	for people in range(1, 9):
		for bots in range(0, 9 - people):
			for away in range(0, 3):
				for r in int(App.opt("rounds", "60")):
					var all: Array[ScoreBoard.Line] = []
					var here: Array[ScoreBoard.Line] = []
					var gone: Array[ScoreBoard.Line] = []
					var sums: Dictionary[ScoreBoard.Line, PackedFloat64Array] = {}
					# Some evenings nobody does anything out of the ordinary, or anything at all.
					var dull := [0.0, 0.05, 0.4, 1.0][r % 4] as float
					for i in people + bots + away:
						var l := ScoreBoard.Line.new()
						l.slot = i
						l.bot = i >= people and i < people + bots
						l.since = [0, 0, 0, 3, 101][randi() % 5]
						for x in N.COUNT:
							l.act[x] = floorf(randf() * dull * [3.0, 40.0, 900.0][randi() % 3])
						if randf() < 0.3:
							l.killers["Big Earl"] = randi() % 6
						sums[l] = l.act
						all.append(l)
						if i < people:
							here.append(l)
						elif not l.bot:
							gone.append(l)
					here.sort_custom(func(a: ScoreBoard.Line, b: ScoreBoard.Line) -> bool: return ScoreBoard.points_of(sums[a]) > ScoreBoard.points_of(sums[b]))
					var got := Titles.deal(all, here, gone, sums, r % 2 == 1, r % 3 == 0)
					var ids := {}
					for l in all:
						if people == 1 and l == here[0]:
							continue                                # Alone there is nobody to be better than.
						var t: Array = got.get(l, ["", 0.0, ""])
						var m := ScoreBoard.Merit.new()
						m.title = str(t[0])
						m.value = float(t[1])
						m.who = str(t[2])
						var words := Titles.reason(m)
						dealt += 1
						seen[Titles.title(m.title)] = int(seen.get(Titles.title(m.title), 0)) + 1
						if Titles.title(m.title) == "" or words == "" or "{" in words or "  " in words:
							bad += 1
							if bad < 12:
								print("BAD: %d people, %d machines, %d gone: '%s' '%s'" % [people, bots, away, m.title, words])
						if ids.has(m.title) and not l in gone:
							twice += 1
						ids[m.title] = true
	# One of a thing is not several of them.
	for d: Dictionary in [Titles.FOR_ALL, Titles.FIRST, Titles.LAST, Titles.MIDDLE, Titles.MACHINES, {"nearly": Titles.NEARLY, "late": Titles.LATE, "gone": Titles.GONE}]:
		for id: String in d:
			var t: Array = d[id]
			if id == "no_claims" or (t.size() > 4 and float(t[4]) > 1.0):
				continue                                        # That is only for people who have none, or a good many.
			var m := ScoreBoard.Merit.new()
			m.title = id
			m.value = 1.0
			var words := Titles.reason(m)
			if words.begins_with("1 ") and (words.begins_with("1 points") or words.begins_with("1 kills") or "All of them" in words):
				bad += 1
				print("BAD: one is not several: '%s'" % words)
	var list := seen.keys()
	list.sort_custom(func(a: String, b: String) -> bool: return seen[a] > seen[b])
	print("TITLES %d dealt, %d bad, %d twice in one company, %d different ones" % [dealt, bad, twice, seen.size()])
	print(", ".join(list.map(func(t: String) -> String: return "%s %d" % [t, seen[t]])))
	get_tree().quit()
