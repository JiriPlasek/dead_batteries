class_name Titles
## What is written next to the names when an act or an evening is over. Everybody gets exactly one, the one that fits best,
## with the number that earned it. The last one gets one that hurts a little. It is about the driving, never about the person.

const MOST := 1
const LEAST := -1

## id: [title, what it was for, what is counted, who gets it, from how much on, how good a joke it is, how the number is written].
## {n} is the number, {who} somebody else who had to do with it.
const FOR_ALL: Dictionary[String, Array] = {
	"nurse": ["NURSE", "{n} pick-ups. No invoice so far.", ScoreBoard.N.HELPS, MOST, 2.0, 1.45, "n"],
	"shield": ["HUMAN SHIELD", "{n} damage taken. Mostly with the face.", ScoreBoard.N.TAKEN, MOST, 180.0, 1.0, "n"],
	"dear": ["MOST EXPENSIVE DRIVER", "{n} spent. You could not tell by looking.", ScoreBoard.N.SPENT, MOST, 700.0, 0.95, "$"],
	"bookmaker": ["BOOKMAKER", "{n} made on other people's teeth.", ScoreBoard.N.WON, MOST, 1.0, 1.5, "$"],
	"charity": ["CHARITY", "{n} lost at the bookmaker's. He has children.", ScoreBoard.N.LOST, MOST, 1.0, 1.35, "$"],
	"disputes": ["DISPUTES DEPARTMENT", "{n} settled out of court. By hand.", ScoreBoard.N.FIGHTS, MOST, 1.0, 1.3, "n"],
	"pacifist": ["PACIFIST", "{n} kills. All of them accidents.", ScoreBoard.N.KILLS, LEAST, 0.0, 0.85, "n"],
	"vulture": ["VULTURE", "{n} finished off that somebody else had paid for.", ScoreBoard.N.STOLEN, MOST, 6.0, 1.15, "n"],
	"intern": ["UNPAID INTERN", "Did the work on {n}. Others signed for them.", ScoreBoard.N.LENT, MOST, 6.0, 1.1, "n"],
	"hit_and_run": ["HIT AND RUN", "{n} run over. Left no number.", ScoreBoard.N.RAMS, MOST, 12.0, 1.05, "n"],
	"smoking": ["NAKED FLAME", "{n} burnt. This is a no smoking table.", ScoreBoard.N.BURNT, MOST, 14.0, 1.1, "n"],
	"noise": ["NOISE COMPLAINT", "{n} blown up. The neighbours have written in.", ScoreBoard.N.BLASTS, MOST, 18.0, 1.0, "n"],
	"sick": ["SICK LEAVE", "{n} lying down. Fully paid.", ScoreBoard.N.LYING, MOST, 25.0, 1.1, "t"],
	"turtle": ["TURTLE", "{n} on the roof. The wheels go underneath.", ScoreBoard.N.ROOF, MOST, 9.0, 1.4, "t"],
	"sunday": ["SUNDAY DRIVER", "{n} driven. Saw a lot of the table.", ScoreBoard.N.DRIVEN, MOST, 2500.0, 0.8, "km"],
	"parked": ["PARKED LEGALLY", "{n} without moving. Had a ticket for it.", ScoreBoard.N.PARKED, MOST, 40.0, 1.2, "t"],
	"edge": ["FLAT EARTHER", "Found the edge {n}.", ScoreBoard.N.EDGE, MOST, 1.0, 1.5, "times"],
	"magpie": ["MAGPIE", "{n} picked up off the floor. Told nobody.", ScoreBoard.N.COINS, MOST, 250.0, 0.85, "$"],
	"stunts": ["STUNT DOUBLE", "{n} jumps with a name. Nobody was filming.", ScoreBoard.N.JUMPS, MOST, 2.0, 1.2, "n"],
	"big": ["COMPENSATING", "{n} of the big ones. No further questions.", ScoreBoard.N.BIG, MOST, 2.0, 1.1, "n"],
	"boss": ["EMPLOYEE RELATIONS", "{n} of {who}. There will be a meeting.", ScoreBoard.N.BOSS, MOST, 1.0, 1.0, "share"],
	"streak": ["SERIAL OFFENDER", "{n} in a row. Never looked up.", ScoreBoard.N.STREAK, MOST, 14.0, 1.0, "n"],
	"taxi": ["MINICAB", "{n} passengers. Not one of them paid.", ScoreBoard.N.RIDERS, MOST, 8.0, 1.15, "n"],
	"horn": ["TOWN CRIER", "{n} on the horn. They heard the first one.", ScoreBoard.N.HORN, MOST, 12.0, 1.3, "times"],
	"regular": ["REGULAR CUSTOMER", "Killed by {who} {n}. Same table as usual.", ScoreBoard.N.SAME, MOST, 2.0, 1.25, "times"],
	"no_claims": ["NO CLAIMS BONUS", "{n} times down. Drives as if it had to go back.", ScoreBoard.N.DOWNS, LEAST, 0.0, 0.7, "n"],
	"rich": ["DIES RICH", "{n} not spent. The undertaker takes cash.", ScoreBoard.N.SAVED, MOST, 500.0, 1.05, "$"],
}
## For where somebody ended up, when nothing else sticks out.
const NEARLY := ["NEARLY", "{n} points short. This will come up again."]
const MIDDLE: Dictionary[String, Array] = {
	"middle": ["MIDDLE MANAGEMENT", "{n} points. Was in meetings."],
	"fine": ["PERFECTLY ADEQUATE", "{n} points. No complaints. No letters either."],
	"witness": ["WITNESS", "{n} points. Saw everything, from a distance."],
	"spare": ["SPARE WHEEL", "{n} points. Good to know it was there."],
	"understudy": ["UNDERSTUDY", "{n} points. Knew all the lines. Nobody was ill."],
	"padding": ["PADDING", "{n} points. The average has to come from somewhere."],
	"beige": ["BEIGE", "{n} points. Goes with everything."],
	"lunch": ["PACKED LUNCH", "{n} points. Dependable. Slightly warm."],
}
## For the best...
const FIRST: Dictionary[String, Array] = {
	"carried": ["CARRIED THE LOT OF YOU", "{n} of all points. Has a bad back now."],
	"paint": ["BY A COAT OF PAINT", "{n} points ahead. Will mention it for years."],
	"bad_lot": ["BEST OF A BAD LOT", "{n} points. It was not enough, but it was more."],
	"insufferable": ["INSUFFERABLE", "{n} points. Nobody can talk to them until Thursday."],
	"technically": ["TECHNICALLY FIRST", "{n} points. The same as everybody else."],
}
## ...and for the last.
const LAST: Dictionary[String, Array] = {
	"there": ["WAS ALSO THERE", "{n} points. Attendance has been noted."],
	"ballast": ["BALLAST", "{n} points. Kept the table from blowing away."],
	"passenger": ["PASSENGER", "{n} points, with both hands on the wheel."],
	"reference": ["WORK EXPERIENCE", "{n} points. Dale will not be writing a reference."],
}
const LATE := ["TRAFFIC, APPARENTLY", "{n} points, and only here {who}."]
const GONE := ["LEFT EARLY", "{n} points. Said there was something on the stove."]
const MACHINES: Dictionary[String, Array] = {
	"appliance": ["APPLIANCE", "{n} points. Feels nothing."],
	"screensaver": ["SCREENSAVER", "{n} points. Came with the computer."],
	"till": ["SELF-CHECKOUT", "{n} points. Took somebody's job."],
	"trial": ["FREE TRIAL", "{n} points. Ends in thirty days."],
	"toaster": ["TOASTER", "{n} points. Also does crumpets."],
	"fridge": ["SMART FRIDGE", "{n} points. Listens to everything."],
	"hoover": ["ROBOT HOOVER", "{n} points. Got stuck under the sofa twice."],
}


static func _find(id: String) -> Array:
	match id:
		"nearly":
			return NEARLY
		"late":
			return LATE
		"gone":
			return GONE
	for d: Dictionary in [FOR_ALL, FIRST, LAST, MIDDLE, MACHINES]:
		if d.has(id):
			return d[id]
	return ["", ""]


static func title(id: String) -> String:
	return str(_find(id)[0])


## What it was for, with the number in it.
static func reason(m: ScoreBoard.Merit) -> String:
	var t := _find(m.title)
	var kind := str(t[6]) if t.size() > 6 else ("percent" if m.title == "carried" else "n")
	var words := str(t[1])
	if roundi(m.value) == 1 and kind == "n":
		words = words.replace("{n} points", "{n} point").replace("{n} kills. All of them accidents.", "{n} kill. It was an accident.")
	return words.format({"n": number(m.value, kind), "who": m.who})


static func number(v: float, kind := "n") -> String:
	match kind:
		"$":
			return "$" + thousands(roundi(v))
		"t":
			return "%d seconds" % roundi(v) if v < 60.0 else "%d:%02d" % [int(v) / 60, int(v) % 60]
		"km":
			return "%.1f miles" % (v / 1609.34) if Units.imperial() else "%.1f km" % (v / 1000.0)
		"share", "percent":
			return "%d%%" % roundi(v)
		"times":
			return ["not at all", "once", "twice"][roundi(v)] if v < 2.5 else "%s times" % thousands(roundi(v))
	return thousands(roundi(v))


static func thousands(v: int) -> String:
	var s := str(absi(v))
	var i := s.length() - 3
	while i > 0:
		s = s.insert(i, ",")
		i -= 3
	return ("-" if v < 0 else "") + s


## Host: who gets what. `all` is everybody, machines too; `people` those who can win, best first; `away` who went home.
## Comes back as line -> [id, number, somebody else's name].
static func deal(all: Array[ScoreBoard.Line], people: Array[ScoreBoard.Line], away: Array[ScoreBoard.Line], sums: Dictionary[ScoreBoard.Line, PackedFloat64Array], evening: bool, won: bool) -> Dictionary:
	var out := {}
	var boss := 0.0
	var total := 0.0
	for l in all:
		boss += sums[l][ScoreBoard.N.BOSS]
		total += maxf(0.0, ScoreBoard.points_of(sums[l]))
	var taken := {}
	for l in all:
		var p := maxf(0.0, ScoreBoard.points_of(sums[l]))
		if l.bot:
			var id := _another(MACHINES.keys(), l, taken)
			taken[id] = true
			out[l] = [id, p, ""]
		elif away.has(l):
			out[l] = ["gone", p, ""]
	if people.size() < 2:
		return out                               # Alone there is nobody to be better than.
	# The best and the last have theirs coming.
	var top := people[0]
	var tp := maxf(0.0, ScoreBoard.points_of(sums[top]))
	var next := maxf(0.0, ScoreBoard.points_of(sums[people[1]]))
	if tp <= 0.0:
		out[top] = ["technically", 0.0, ""]
	elif evening and not won:
		out[top] = ["bad_lot", tp, ""]
	elif total > 0.0 and tp / total >= (0.6 if people.size() == 2 else 0.42):
		out[top] = ["carried", tp / total * 100.0, ""]
	elif tp - next < maxf(tp * 0.05, 40.0):
		out[top] = ["paint", tp - next, ""]
	else:
		out[top] = ["insufferable", tp, ""]
	var low: ScoreBoard.Line = people.back()
	var lp := maxf(0.0, ScoreBoard.points_of(sums[low]))
	if _came_late(low, evening):
		out[low] = ["late", lp, ScoreBoard.since_words(low.since)]
	else:
		out[low] = [_another(LAST.keys(), low), lp, ""]
	var rest: Array[ScoreBoard.Line] = people.slice(1, -1)
	while not rest.is_empty():
		var bid := _best_bid(rest, people, sums, taken, boss, evening)
		if bid.is_empty():
			break
		out[bid[0]] = [bid[1], bid[2], bid[3]]
		taken[bid[1]] = true
		rest.erase(bid[0])
	for l: ScoreBoard.Line in rest:
		var p := maxf(0.0, ScoreBoard.points_of(sums[l]))
		if l == people[1] and tp > p:
			out[l] = ["nearly", tp - p, ""]
		else:
			var id := _another(MIDDLE.keys(), l, taken)
			taken[id] = true
			out[l] = [id, p, ""]
	return out


## Which title sticks out most among those who have none yet: [line, id, number, somebody else]. Empty: none does.
static func _best_bid(rest: Array[ScoreBoard.Line], people: Array[ScoreBoard.Line], sums: Dictionary[ScoreBoard.Line, PackedFloat64Array], taken: Dictionary, boss: float, evening: bool) -> Array:
	var got := []
	var most := 0.0
	for id: String in FOR_ALL:
		if taken.has(id):
			continue
		var d: Array = FOR_ALL[id]
		var what := int(d[2])
		var sign := float(d[3])
		# It says "most", so nobody may have more, whoever has a title already.
		var first: ScoreBoard.Line = null
		var v1 := -INF
		var v2 := -INF
		for l in people:
			var v := _value(l, what, sums, evening) * sign
			if v > v1:
				v2 = v1
				v1 = v
				first = l
			elif v > v2:
				v2 = v
		if first == null or not rest.has(first) or (sign > 0.0 and v1 < float(d[4])):
			continue
		v1 *= sign
		v2 *= sign
		if v1 == v2:
			continue
		var fit := float(d[5]) * (0.6 + 0.4 * clampf(absf(v1 - v2) / maxf(maxf(v1, v2), 0.001), 0.0, 1.0))
		if id == "no_claims" and v1 > 0.0:
			continue
		# The same joke twice is half a joke.
		fit *= pow(0.6, int(first.had.get(id, 0)))
		if fit > most:
			most = fit
			var who := ""
			var n := v1
			if what == ScoreBoard.N.BOSS:
				n = v1 / maxf(boss, 1.0) * 100.0
				who = str(Content.ACTS[Game.run.act]["boss_name"])
				if evening:
					who = "everybody in charge"
			elif what == ScoreBoard.N.SAME:
				who = _killer(first, evening)
			got = [first, id, n, who]
	return got if most > 0.55 else []


static func _value(l: ScoreBoard.Line, what: int, sums: Dictionary[ScoreBoard.Line, PackedFloat64Array], evening: bool) -> float:
	if what == ScoreBoard.N.SAME:
		var by := l.killers_eve if evening else l.killers
		var n := 0
		for k: String in by:
			n = maxi(n, by[k])
		return n
	return sums[l][what]


static func _killer(l: ScoreBoard.Line, evening: bool) -> String:
	var by := l.killers_eve if evening else l.killers
	var who := ""
	for k: String in by:
		if who == "" or by[k] > by[who]:
			who = k
	return who


## In this act, or in the evening.
static func _came_late(l: ScoreBoard.Line, evening: bool) -> bool:
	if l.since <= 0:
		return false
	var r := Game.run
	if evening:
		return true
	return l.since == 100 + r.act or (l.since < 100 and l.since > r.stage * Run.WAVES + 1)


## One of these that this person has had least often, and nobody else today. If there are none left, two people share one:
## nobody goes home without.
static func _another(ids: Array, l: ScoreBoard.Line, taken := {}) -> String:
	var least := 99
	var good: Array[String] = []
	var free := ids.filter(func(k: String) -> bool: return not taken.has(k))
	for id: String in (ids if free.is_empty() else free):
		var n := int(l.had.get(id, 0))
		if n < least:
			least = n
			good.clear()
		if n == least:
			good.append(id)
	return good.pick_random() if not good.is_empty() else ""
