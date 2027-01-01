class_name Difficulty
## How hard the evening is. The host picks it in the lobby, everybody at the table plays the same one, and it stays until they
## are back in the lobby. Every number that is not the same on all of them is in here. See docs/DIFFICULTY.md.
##
## The middle one is what the game is made for: the curves in Director are its curves, and the others are told in shares of them.

class Level:
	var id := ""                       ## For the book. Never changes, whatever the name does.
	var name := ""
	var word := ""                     ## How hard, in a word.
	var says := ""
	var counts := true                 ## Winning on it is worth a trophy.

	# Them
	var foe_hp := 1.0
	var foe_dmg := 1.0
	var boss_hp := 1.0
	var boss_rest := 1.0               ## How long a boss waits between two things he does.
	var look_secs := 3.4               ## How long the Landlord has to look at somebody before it happens...
	var look_takes := 0.9              ## ...and how much of a whole car it takes then.
	var crowd := 1.0                   ## How many at once, and how quickly the next ones come.
	var pace := 1.0                    ## How fast they are on their feet and wheels.
	var lead := Vector2(0.8, 1.1)      ## Where they shoot: 0 is where the car is, 1 where it will be.
	var bends := 0.85                  ## How much of a turn they count on. 0: driving in circles is enough to be missed by everybody.
	var anger := 1.0                   ## How fast what is left at the end of a wave gets worse.

	# You
	var cash := 1.0
	var medkits := 1.0
	var scarce := true                 ## While a boss is awake no medkit comes back: what lies on the table then is all there is.
	var repair := 1.0                  ## What the shop takes for it.
	var spares := Vector2i(1, 0)       ## Spare batteries per act, for when nobody is left to help: for somebody alone, and for more.
	var revive_secs := 4.0             ## In the circle, the first time...
	var tired := 0.25                  ## ...and by so much longer with every dent after that.
	var revive_hp := 0.35
	var dent := 0.10                   ## What going down takes off the most a car can have, until it is repaired.
	var nerve := 9.0                   ## Seconds without hurting anybody before the battery goes flat.

const EASY := 0
const NORM := 1
const WORSE := 2

static var all: Array[Level] = []
static var now := NORM                 ## At this table.


static func _static_init() -> void:
	var easy := Level.new()
	easy.id = "easy"
	easy.name = "STABILISERS"
	easy.word = "Easy"
	easy.says = "Fewer of them, softer, with spare batteries for everybody. Winning here counts as practice."
	easy.counts = false
	easy.foe_hp = 0.52
	easy.foe_dmg = 0.55
	easy.boss_hp = 0.7
	easy.boss_rest = 1.4
	easy.look_secs = 4.6
	easy.look_takes = 0.6
	easy.crowd = 0.85
	easy.pace = 0.88
	easy.lead = Vector2(0.45, 1.0)
	easy.bends = 0.0
	easy.anger = 0.5
	easy.cash = 1.25
	easy.medkits = 2.0
	easy.scarce = false
	easy.repair = 0.6
	easy.spares = Vector2i(2, 1)
	easy.revive_secs = 3.0
	easy.revive_hp = 0.5
	easy.tired = 0.0
	easy.dent = 0.0
	easy.nerve = 16.0
	var norm := Level.new()
	norm.id = "norm"
	norm.name = "DEAD BATTERIES"
	norm.word = "Hard. This is the normal one"
	norm.says = "About one run in twenty gets all the way. The other nineteen are for learning how."
	var worse := Level.new()
	worse.id = "worse"
	worse.name = "NO REFUNDS"
	worse.word = "Worse"
	worse.says = "More of them, quicker, and no spare batteries at all. Nobody asked for this. It's here anyway."
	worse.foe_hp = 1.25
	worse.foe_dmg = 1.25
	worse.boss_hp = 1.15
	worse.boss_rest = 0.8
	worse.look_takes = 1.0
	worse.crowd = 1.12
	worse.pace = 1.08
	worse.lead = Vector2(0.9, 1.05)
	worse.bends = 1.0
	worse.anger = 1.5
	worse.cash = 0.9
	worse.medkits = 0.6
	worse.repair = 1.25
	worse.spares = Vector2i(0, 0)
	worse.revive_secs = 5.0
	worse.revive_hp = 0.25
	worse.tired = 0.35
	worse.dent = 0.15
	worse.nerve = 7.0
	all = [easy, norm, worse]


## The one this table plays.
static func at() -> Level:
	return all[now]


## Two and more have each other.
static func spares() -> int:
	return at().spares.x if Net.players.size() < 2 else at().spares.y


static func index_of(id: String) -> int:
	for i in all.size():
		if all[i].id == id:
			return i
	return NORM


## Host: what this player chose the last time. Somebody who has never chosen plays the normal one.
static func lay_out() -> void:
	now = index_of(App.opt("level", str(Profile.data.get("level", all[NORM].id))))


## Host: one further up or down.
static func turn(d: int) -> void:
	now = clampi(now + d, 0, all.size() - 1)
	Profile.data["level"] = at().id
	Profile.save()


## Guest: the one the host has chosen.
static func take(i: int) -> void:
	now = clampi(i, 0, all.size() - 1)
