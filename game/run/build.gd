class_name Build
## What one player has bolted on during this run, and the numbers that come out of it.

const MK_DMG: Array[float] = [1.0, 1.28, 1.6, 1.95, 2.35]
const MK_RATE: Array[float] = [1.0, 1.04, 1.08, 1.12, 1.16]
const MAX_MK := 5
const SIDE_MOUNTS := 3
## The gun you aim yourself does the work. The others help: they never miss, never blink and never stop.
const MAIN_DMG := 1.35
const SIDE_DMG := 0.5
const SIDE_RATE := 0.5
const SLAM_AGAIN := 0.5                ## What a second thing that makes the car heavy is worth, once it can slam at all.
const SMALLEST := 0.6
const BIGGEST := 1.6

class Mount:
	var id := ""
	var mk := 1

	func def() -> Content.Gun:
		return Content.guns[id]

var car := "repo"
## 0 is the gun you aim. 1 to 3 shoot by themselves.
var guns: Array[Mount] = []
var items: Dictionary[String, int] = {}
var special := ""

var max_hp := 120.0
var size := 1.0                        ## How much bigger or smaller the car is than it was built.
var armour := 0.0
var battery := 100.0
var speed := 1.0
var accel := 1.0
var turn := 1.0
var air := 1.0
var jump := 1.0
var dmg := 1.0
var rate := 1.0
var crit := 0.05
var crit_mult := 2.0
var special_rate := 1.0
var aoe := 1.0
var knock := 1.0
var ram := 1.0
var flip := 1.0
var slam := 1.0
var magnet := 1.0
var cash := 1.0
var price := 1.0
var crate := 1.0
var dot := 1.0
var boost_cost := 1.0
var _fx: Dictionary[String, float] = {}


static func start(car_id: String) -> Build:
	var b := Build.new()
	b.car = car_id if Content.cars.has(car_id) else "repo"
	var c := Content.cars[b.car]
	var m := Mount.new()
	m.id = c.gun
	b.guns.append(m)
	b.special = c.special
	b.recompute()
	return b


## The summed value of a special effect over all copies, 0 when nothing provides it.
func fx(key: String) -> float:
	return _fx.get(key, 0.0)


func count(item: String) -> int:
	return items.get(item, 0)


func add_item(id: String) -> void:
	items[id] = count(id) + 1
	if id == "receipt":
		for other: String in items.keys():
			if Content.items[other].rarity == Content.Rarity.COMMON:
				items[other] += 1
	recompute()


## Where a newly bought gun would go: an upgrade of one you have, a free mount, or -1 when something must be replaced.
func slot_for_gun(id: String) -> int:
	var at := upgrade_at(id)
	if at >= 0:
		return at
	return guns.size() if guns.size() < 1 + SIDE_MOUNTS else -1


## The mount that already carries this gun and could still be improved, or -1.
func upgrade_at(id: String) -> int:
	for i in guns.size():
		if guns[i].id == id and guns[i].mk < MAX_MK:
			return i
	return -1


## How far the best one of a kind has got. 0: there is none.
func mark(id: String) -> int:
	var best := 0
	for m in guns:
		if m.id == id:
			best = maxi(best, m.mk)
	return best


func has_gun(id: String) -> bool:
	for m in guns:
		if m.id == id:
			return true
	return false


func add_gun(id: String, slot: int) -> void:
	if slot < guns.size() and slot >= 0 and guns[slot].id == id:
		guns[slot].mk = mini(guns[slot].mk + 1, MAX_MK)
	else:
		var m := Mount.new()
		m.id = id
		if slot >= 0 and slot < guns.size():
			guns[slot] = m
		elif guns.size() < 1 + SIDE_MOUNTS:
			guns.append(m)
	recompute()


## Swap which gun you aim yourself.
func promote(slot: int) -> void:
	if slot > 0 and slot < guns.size():
		var m := guns[0]
		guns[0] = guns[slot]
		guns[slot] = m


func sell_value(slot: int) -> int:
	return int(guns[slot].def().price * 0.4 * guns[slot].mk)


func recompute() -> void:
	var c := Content.cars[car]
	var sum: Dictionary[String, float] = {}
	var armour_left := 1.0
	var grown := 1.0
	for id: String in items:
		var it := Content.items[id]
		var n := items[id] if it.cap == 0 else mini(items[id], it.cap)
		for k: String in it.mods:
			if k == "armour":
				armour_left *= pow(1.0 - float(it.mods[k]), n)
			elif k == "size":
				grown *= pow(1.0 + float(it.mods[k]), n)
			else:
				sum[k] = sum.get(k, 0.0) + float(it.mods[k]) * n
	_fx = sum
	var pc := func(k: String, low := 0.1) -> float: return maxf(low, 1.0 + sum.get(k, 0.0) / 100.0)
	size = clampf(grown, SMALLEST, BIGGEST)
	max_hp = maxf(20.0, (c.hp + sum.get("hp", 0.0)) * pc.call("hp%", 0.2)) * HouseRules.of("hp")
	armour = minf(1.0 - armour_left, 0.65)
	battery = c.battery * pc.call("battery%")
	speed = c.speed * minf(pc.call("speed%"), 1.7)
	accel = c.accel * pc.call("accel%")
	turn = c.turn
	air = c.air
	jump = minf(pc.call("jump%"), 2.2)
	dmg = pc.call("dmg%")
	rate = minf(pc.call("rate%"), 4.0)
	crit = 0.05 + sum.get("crit", 0.0)
	crit_mult = 2.0 + maxf(0.0, crit - 1.0)
	special_rate = pc.call("special%")
	aoe = minf(pc.call("aoe%"), 2.6)
	knock = pc.call("knock%")
	ram = pc.call("ram%") * (2.0 if car == "fat_tony" else 1.0)
	flip = pc.call("flip%")
	slam = pc.call("slam%") * (1.0 + SLAM_AGAIN * maxf(0.0, sum.get("slam", 0.0) - 1.0))
	magnet = minf(pc.call("magnet%"), 5.0)
	cash = pc.call("cash%")
	price = clampf(1.0 + sum.get("price%", 0.0) / 100.0, 0.4, 1.0)
	crate = clampf(1.0 + sum.get("crate%", 0.0) / 100.0, 0.25, 1.0)
	dot = pc.call("dot%")
	boost_cost = clampf(1.0 + sum.get("boost_cost%", 0.0) / 100.0, 0.25, 1.0)


## What copies of one item come to, in words: how it reads, what its number is multiplied with, and where it stops.
const SUMS: Dictionary[String, Array] = {
	"hp": ["%+d health", 1.0, 1e9], "hp%": ["%+d%% health", 1.0, 1e9], "battery%": ["%+d%% battery size", 1.0, 1e9], "speed%": ["%+d%% speed", 1.0, 70.0],
	"accel%": ["%+d%% acceleration", 1.0, 1e9], "rate%": ["%+d%% fire rate", 1.0, 300.0], "dmg%": ["%+d%% damage", 1.0, 1e9], "cash%": ["%+d%% cash", 1.0, 1e9],
	"crit": ["%+d%% critical hit chance", 100.0, 1e9], "ram%": ["%+d%% ram damage", 1.0, 1e9], "jump%": ["%+d%% jump height", 1.0, 120.0],
	"magnet%": ["%+d%% pickup range", 1.0, 400.0], "armour": ["take %d%% less damage", 100.0, 65.0], "special%": ["specials recharge %d%% faster", 1.0, 1e9], "aoe%": ["%+d%% blast size", 1.0, 160.0],
	"wave_heal": ["heal %d%% at the start of a wave", 100.0, 100.0], "bleed": ["%d%% chance to cause bleeding", 100.0, 100.0], "ignite": ["%d%% chance to set them on fire", 100.0, 100.0],
	"kill_boom": ["%d%% chance to explode", 100.0, 100.0], "arc": ["arcs to %d enemies", 1.0, 1e9], "ram_heal": ["ram kills heal %d", 1.0, 1e9], "crate%": ["crates cost %d%% less", -1.0, 75.0],
	"dodge": ["%d%% chance to ignore a hit", 100.0, 40.0], "last_stand": ["%d%% less damage when it gets tight", 100.0, 60.0], "flip%": ["flips hit %d%% harder", 1.0, 1e9],
	"flip_batt": ["%d battery per hit", 1.0, 1e9], "special_haste": ["%+d%% fire rate after a special", 100.0, 1e9], "full_power": ["%+d%% damage on a full battery", 100.0, 1e9],
	"spree": ["%+d%% fire rate for each kill", 100.0, 1e9], "interest": ["%d%% interest", 100.0, 1e9], "marked": ["%+d%% damage to those near you", 100.0, 1e9], "knock%": ["%+d%% knockback", 1.0, 1e9],
	"auto_missiles": ["%d rockets at a time", 1.0, 1e9], "stun_wave": ["%d%% chance to stun", 100.0, 100.0], "special_charges": ["%d more charges", 1.0, 1e9], "air_dmg": ["%+d%% damage in the air", 100.0, 1e9],
	"lives": ["%d times per act", 1.0, 1e9], "airbag": ["%d times per wave", 1.0, 1e9], "headlight": ["%+d%% damage in your headlights", 100.0, 1e9], "price%": ["everything costs %d%% less", -1.0, 60.0],
	"free_rerolls": ["%d free rerolls per shop", 1.0, 1e9], "hoard": ["%+d%% damage for every $100", 100.0, 1e9], "echo": ["the second shot does %d%%", 100.0, 1e9], "rent": ["$%d extra for each kill", 1.0, 1e9],
	"orbit": ["%d blades", 1.0, 1e9], "boost_cost%": ["nitro costs %d%% less", -1.0, 75.0], "slam%": ["slams hit %d%% harder", 1.0, 1e9], "luck": ["%+d%% luck", 100.0, 1e9],
	"trail": ["the fire does %d damage a second", 17.0, 1e9], "traps": ["%d damage for each trap", 62.0, 1e9], "blade_flip": ["the blade wave does %d damage", 75.0, 1e9],
	"aura_burn": ["%d damage a second to everybody near you", 1.0, 1e9], "ram_boom": ["explosions of %d damage", 1.0, 1e9], "batt_regen": ["%d battery a second", 1.0, 1e9],
	"dot%": ["fire and bleeding do %d%% more", 1.0, 1e9], "share_heal": ["every third kill heals %d", 1.0, 1e9],
	"siphon": ["%d health at a time", 1.0, 1e9]}


## What `n` copies of a thing do, in numbers. Empty for things that only work once.
static func together(id: String, n: int) -> String:
	var it := Content.items[id]
	var copies := n if it.cap == 0 else mini(n, it.cap)
	var parts: Array[String] = []
	for k: String in it.mods:
		var words := _says(k, float(it.mods[k]), copies)
		if words != "":
			parts.append(words)
	return ", ".join(parts)


static func _says(k: String, each: float, n: int) -> String:
	# Whatever does not simply add up.
	match k:
		"armour":
			return "take %d%% less damage" % roundi(minf(1.0 - pow(1.0 - each, n), 0.65) * 100.0)
		"size":
			return "%+d%% size" % roundi((clampf(pow(1.0 + each, n), SMALLEST, BIGGEST) - 1.0) * 100.0)
		"slam":
			return "slams hit %d%% harder" % roundi(SLAM_AGAIN * (n - 1) * 100.0) if n > 1 else "press %s in the air to slam down" % Inputs.label(&"use")
		"execute":
			return "ramming finishes anything below %d%% health" % roundi(finish_at(each * n) * 100.0)
		"bull":
			return "at nitro speed, ram for %d%% more and take %d%% less damage" % [60 * n, roundi((1.0 - bull_hide(n)) * 100.0)]
		"tenth":
			return "every 10th shot hits %d times as hard" % (1 + roundi(each * n))
		"brew":
			return "heal %.1f health a second" % (each * n)
		"gnome":
			return "he throws something every %.1f seconds" % (Gadgets.GNOME_EVERY / n)
		"landing":
			return "a shock wave%s when you land" % _times(n)
		"bowling":
			return "knocked enemies hurt each other%s" % _times(n)
		"tipsy":
			return "the car pulls to one side%s" % _times(mini(n, 3))
		"drag":
			return "nitro drags in everybody within %s" % Units.far(tow_reach(n))
		"air_jumps":
			return "jump as often as you like" + (", each jump %d%% harder" % (20 * (n - 1)) if n > 1 else "")
		"hazmat":
			return "fire and acid do nothing to you"
		"float":
			return "fall slower while holding jump"
		"contagion":
			return "whoever you kill passes them on"
	if not SUMS.has(k):
		return ""
	return str(SUMS[k][0]) % roundi(clampf(each * n * float(SUMS[k][1]), -float(SUMS[k][2]), float(SUMS[k][2])))


static func _times(n: int) -> String:
	return "" if n <= 1 else (" twice as hard" if n == 2 else " %d times as hard" % n)


## True when one more of these would do nothing for somebody who already has `have`.
static func wasted(id: String, have: int) -> bool:
	var it := Content.items[id]
	return (it.cap > 0 and have >= it.cap) or (id != "receipt" and have > 0 and together(id, have + 1) == together(id, have))


## What one more of these comes to for somebody who already has `have`.
static func again(id: String, have: int) -> String:
	if wasted(id, have):
		return "Another one does nothing: %d is all a car can use." % have
	return ("With this one: " if have > 0 else "A second one: ") + ("another copy of every common item you own" if id == "receipt" else together(id, have + 1)) + "."


## True when this car can come down like something heavy: it takes a thing from the shop, or a dead boss's.
func slams() -> bool:
	return fx("slam") > 0.0


## Below which share of their health a ram finishes them: 30% with one katana, 45% with two.
static func finish_at(sum: float) -> float:
	return minf(0.15 + sum * 0.5, 0.6)


## What is left of a hit at nitro speed.
static func bull_hide(n: float) -> float:
	return pow(0.7, n)


static func tow_reach(n: float) -> float:
	return 11.0 + 5.0 * (n - 1.0)


## What a gun does to one target in a second on this car, luck and shields aside.
func per_second(slot: int) -> int:
	return worth(guns[slot].id, guns[slot].mk, slot == 0)


## Damage a second to one person who gets everything this gun has. tools/dev/cards.gd holds the guns to it.
func worth(id: String, mk: int, main: bool) -> int:
	var g := Content.guns[id]
	return roundi(g.dmg * full(g, mk) * MK_DMG[mk - 1] * quick(g, mk) * dmg * rate * (MAIN_DMG if main else SIDE_DMG * SIDE_RATE))


## Shots a second, for a car with nothing that makes it faster.
static func quick(g: Content.Gun, mk: int) -> float:
	return g.rate * MK_RATE[mk - 1] * (1.25 if g.id == "staple_gun" and mk >= 3 else 1.0)


## What one shot comes to for whoever gets all of it, in units of the gun's damage. A beam is counted cold.
static func full(g: Content.Gun, mk: int) -> float:
	match g.kind:
		"pellets":
			# Both barrels: of three waits between two shots one is hardly there.
			var step := 1.0 / quick(g, mk)
			return g.at_once(mk) * (3.0 * step / (2.0 * step + Arsenal.AGAIN) if mk >= 5 else 1.0)
		"finger":
			return (1.0 + SkyFinger.UNDER) * (SkyFinger.HAND if mk >= 5 else 1.0)
	return g.at_once(mk)


func pack() -> Dictionary:
	var g: Array = []
	for m in guns:
		g.append([m.id, m.mk])
	return {"c": car, "g": g, "i": items.duplicate(), "s": special}


static func unpack(d: Dictionary) -> Build:
	var b := Build.new()
	b.car = str(d.get("c", "repo"))
	for g: Array in d.get("g", []):
		if Content.guns.has(str(g[0])):
			var m := Mount.new()
			m.id = str(g[0])
			m.mk = clampi(int(g[1]), 1, MAX_MK)
			b.guns.append(m)
	for k: String in d.get("i", {}):
		if Content.items.has(k):
			b.items[k] = int(d["i"][k])
	b.special = str(d.get("s", ""))
	b.recompute()
	return b
