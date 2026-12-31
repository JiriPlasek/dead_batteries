class_name Moves
## What people do to each other over a toy, and how long it takes. Times are those of the clips; `speed` hurries them.

class Move:
	var id := ""
	var clip := ""
	var speed := 1.0
	var impact := 0.2                      ## In the clip.
	var length := 0.6
	var reach := 1.1                       ## Metres between two people of normal size when it lands.
	var damage := 5.0
	var bone := 6.0                        ## Wear on whatever is under the skin there.
	var cost := 4.0                        ## Breath.
	var parts: Array[String] = ["nose"]    ## Where it may land.
	var stun := 0.30                       ## How long whoever got it can do nothing at all.
	var rest := 0.30                       ## After it has landed, until whoever did it can do the next thing. The other one answers in here.
	var push := 1.4                        ## Metres a second, away from whoever did it.
	var limb := ""                         ## What it is done with. Broken ones are no good at it.
	var fells := false
	var through := false                   ## Arms in front of the face do not help.
	var sound := "punch_light"
	var whoosh := "whoosh_light"
	var shake := 0.25
	var freeze := 0.05                     ## Both stand still this long when it lands. That is what a blow feels like.

	func at() -> float:
		return impact / speed

	func secs() -> float:
		return length / speed

## Tapping goes round this ring as long as the taps keep coming. One-two is quick, and whoever is hit by the one gets the
## two as well. After that every blow leaves a gap: `stun` ends about a quarter of a second before the next one can land, so
## that a person who has seen the last one can still get their arms up, step out or hit back. The last one leaves whoever
## did it standing there with nothing in front of them.
const RING: Array[String] = ["jab", "cross", "hook", "upper"]
const THROWN := 0.20                       ## Arms in the way, or thin air where somebody was: so much longer until the next one.
## Hit again before being able to do anything: the second one stuns a little less, and from the third on it hurts but does
## not stun any more, unless it was earned (a stagger lasts as long as it lasts). Or several people could hold one between
## them for as long as they like.
const ROW: Array[float] = [1.0, 0.8]
const WIDE := 0.9                          ## Hit while still busy with a blow that went into raised arms or into nothing: reels for this long.
const SPENT := 12.0                        ## With less breath than this it is no more than a slap: half as hard, and nobody
const SLAP := 0.5                          ## reels from it for long.
const HELD := 0.12                         ## A finger that stays on the button is this much slower than one that taps.
const FRESH := 0.2                         ## Being able to move for less than this does not count as a chance.
const ASK := 0.25                          ## A kick, a headbutt or a dodge asked for this shortly before one can move again is done then.
const DODGE_SECS := 0.46
const DODGE_SAFE := Vector2(0.03, 0.34)    ## From when to when nothing lands.
const PARRY := 0.20                        ## Arms up at the last moment...
const DOWN_BEFORE := 0.45                  ## ...if they were down for so long before. Flapping them about is not timing.
const CHARGE_SECS := 0.85
const BREAK_SECS := 1.35                   ## How long time crawls for two people when something snaps.
const CRAWL := 0.20
## How much of it there is before it gives.
const BONES: Dictionary[String, float] = {"nose": 26.0, "jaw": 42.0, "ribs": 31.0, "arm_l": 27.0, "arm_r": 27.0, "leg_l": 27.0, "leg_r": 27.0}
const NAMES: Dictionary[String, String] = {"nose": "NOSE", "jaw": "JAW", "ribs": "RIBS", "arm_l": "LEFT ARM", "arm_r": "RIGHT ARM", "leg_l": "LEFT LEG", "leg_r": "RIGHT LEG", "skull": "SKULL"}

static var all: Dictionary[String, Move] = {}


static func of(id: String) -> Move:
	if all.is_empty():
		_make()
	return all.get(id)


static func _make() -> void:
	_add("jab", "jab_l", 1.25, {"damage": 4.0, "bone": 5.0, "cost": 3.0, "parts": ["nose", "nose", "jaw"], "limb": "arm_l", "stun": 0.30, "rest": 0.07, "push": 1.0, "shake": 0.18})
	_add("cross", "cross_r", 1.25, {"damage": 6.0, "bone": 8.0, "cost": 4.0, "parts": ["jaw", "nose"], "limb": "arm_r", "stun": 0.30, "rest": 0.30, "push": 1.5, "shake": 0.28})
	_add("hook", "hook_l", 1.25, {"damage": 8.0, "bone": 11.0, "cost": 5.0, "parts": ["ribs", "jaw"], "limb": "arm_l", "stun": 0.33, "rest": 0.30, "push": 1.6, "sound": "punch_heavy", "shake": 0.38, "freeze": 0.07})
	_add("upper", "uppercut", 1.15, {"damage": 11.0, "bone": 16.0, "cost": 8.0, "parts": ["jaw"], "limb": "arm_r", "stun": 0.6, "rest": 0.52, "push": 2.4, "sound": "punch_heavy", "whoosh": "whoosh_heavy", "shake": 0.6, "freeze": 0.10})
	_add("heavy", "heavy_release", 1.1, {"damage": 26.0, "bone": 34.0, "cost": 16.0, "parts": ["jaw", "nose", "ribs"], "limb": "arm_r", "stun": 0.5, "rest": 0.55, "push": 4.2, "sound": "punch_heavy", "whoosh": "whoosh_heavy", "shake": 1.0, "freeze": 0.14, "fells": true})
	_add("kick", "kick_low", 1.2, {"damage": 9.0, "bone": 14.0, "cost": 9.0, "parts": ["leg_l"], "limb": "leg_r", "stun": 0.36, "rest": 0.45, "push": 0.9, "sound": "kick_leg", "whoosh": "whoosh_heavy", "shake": 0.4, "freeze": 0.08})
	_add("head", "headbutt", 1.15, {"damage": 10.0, "bone": 17.0, "cost": 14.0, "parts": ["nose"], "stun": 0.45, "rest": 0.50, "push": 2.0, "through": true, "sound": "headbutt", "whoosh": "whoosh_heavy", "shake": 0.6, "freeze": 0.10})
	# Thrown by somebody who has nothing better to do.
	_add("bottle", "", 1.0, {"damage": 6.0, "bone": 0.0, "cost": 0.0, "parts": ["skull"], "stun": 0.7, "push": 1.6, "sound": "bottle_smash", "shake": 0.5})


static func _add(id: String, clip: String, speed: float, more: Dictionary) -> void:
	var m := Move.new()
	m.id = id
	m.clip = clip
	m.speed = speed
	var d := Person.facts(clip)
	m.impact = float(d.get("impact", 0.2))
	m.length = float(d.get("length", 0.6))
	m.reach = float(d.get("reach_m", 1.1))
	for k: String in more:
		if k == "parts":
			m.parts.assign(more[k])
		else:
			m.set(k, more[k])
	all[id] = m
