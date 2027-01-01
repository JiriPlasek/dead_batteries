class_name HouseRules
## What the host may change about everybody's health and damage before a run, to find out what plays best. They travel with
## the list of who sits at the table: everybody has the same ones, and so has whoever sits down later.

const STEPS: Array[int] = [25, 50, 75, 100, 125, 150, 175, 200, 250, 300, 400]        ## Percent.
const WHAT: Dictionary[String, Array] = {
	"foe_hp": ["Enemy health", "Bosses too, with every part of them."],
	"foe_dmg": ["Enemy damage", "Everything that hurts a car, except walls and the floor."],
	"hp": ["Player health", "How much every car can take."],
	"dmg": ["Player damage", "Guns, specials, items and driving into people."]}

static var now: Dictionary[String, int] = {}          ## At this table, in percent. What is not in here is 100.
static var mine: Dictionary[String, int] = {}         ## What I set the last time I was the host, until the game is closed.


static func percent(k: String) -> int:
	return now.get(k, 100)


static func of(k: String) -> float:
	return now.get(k, 100) * 0.01


## Host: one step up or down.
static func turn(k: String, d: int) -> void:
	now[k] = STEPS[clampi(STEPS.find(percent(k)) + d, 0, STEPS.size() - 1)]
	if now[k] == 100:
		now.erase(k)
	mine = now.duplicate()


static func reset() -> void:
	now.clear()
	mine.clear()


## Host: the way I like it.
static func lay_out() -> void:
	now = mine.duplicate()
	for part: String in App.opt("rules").split(",", false):         # For measuring: --rules=foe_hp:150,dmg:75. There is a "wall" too.
		now[part.get_slice(":", 0)] = int(part.get_slice(":", 1))


## Guest: the way the host likes it.
static func take(d: Dictionary) -> void:
	now.clear()
	for k: String in WHAT:
		var v := int(d.get(k, 100))
		if v != 100 and STEPS.has(v):
			now[k] = v


## "Enemy health 150%, player damage 75%". Nothing when everything is as it comes out of the box.
static func in_words() -> String:
	var out: Array[String] = []
	for k: String in WHAT:
		if percent(k) != 100:
			out.append("%s %d%%" % [str(WHAT[k][0]) if out.is_empty() else str(WHAT[k][0]).to_lower(), percent(k)])
	return ", ".join(out)
