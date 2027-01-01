class_name Shop
extends RefCounted
## What lies on the counter for one player, what it costs and what happens when they point at it. No pictures in here:
## ui/shop_ui.gd shows it to people, the host uses it directly for bots. Runs on the machine that owns the car.

signal changed

class Offer:
	var kind := "item"                ## gun or item
	var id := ""
	var price := 0
	var sold := false
	var kept := false

	func rarity() -> Content.Rarity:
		return Content.guns[id].rarity if kind == "gun" else Content.items[id].rarity

const OFFERS := 5
const GUN_SHARE := 0.30                ## How often an offer is a gun. There can be none on the counter, or five.
const AGAIN := 0.35                    ## How often it is one you already have, when there is one that rare. Five of a kind should be a plan, not a miracle.
const LUCK := 0.35                     ## Luck helps, but not much: 100% of it is worth less than coming back one visit later.
const NEW_TRICK := 3                    ## By how much more often the thing that lets a car slam turns up as long as it cannot.
const CLIMB := 0.17
const REPAIR := 90.0                   ## For a whole car, on the first visit.
const CRATE_BASE := 80.0
const CRATE_CLIMB := 0.6               ## By how much each crate makes the next one dearer.

var slot := -1
var visit := -1                        ## How many shops this player has been to.
var offers: Array[Offer] = []
var rerolls := 0
var free := 0
var rng := RandomNumberGenerator.new()


func _init(slot_: int, seed_: int) -> void:
	slot = slot_
	rng.seed = seed_


func build() -> Build:
	return Game.cars.builds.get(slot)


func money() -> int:
	return Game.run.money_of(slot)


# --- What things cost -------------------------------------------------------------------------------------------------

## Everything gets dearer as the night goes on. Dale calls it atmosphere.
func inflation() -> float:
	return 1.0 + CLIMB * visit


func _round(v: float) -> int:
	return maxi(5, roundi(v / 5.0) * 5)


func price_for(kind: String, id: String) -> int:
	var b := build()
	if kind == "gun":
		var base := float(Content.guns[id].price)
		var at := owned(id)
		if at >= 0:
			base *= 0.75 + 0.3 * b.guns[at].mk
		return _round(base * inflation() * b.price)
	return _round(Content.items[id].price * inflation() * b.price)


func reroll_price() -> int:
	if free > 0:
		return 0
	return _round((25.0 + 10.0 * visit) * pow(1.6, rerolls) * build().price)


## Every crate somebody has bought makes the next one dearer, faster each time and for the rest of the evening. Bolt Cutters
## take the edge off the price and off the climb. Without a few of them nobody can live off crates.
## `after`: what it will cost once so many more have been bought.
func crate_price(after := 0) -> int:
	var k := build().crate
	return _round(CRATE_BASE * inflation() * k * pow(1.0 + CRATE_CLIMB * k, int(Game.run.boxes.get(slot, 0)) + after) * build().price)


func repair_price() -> int:
	var c := Game.cars.get_car(slot)
	if c == null:
		return 0
	# Of a car without dents: they are beaten out as well.
	var gone := 1.0 - clampf(c.hp / maxf(c.full_hp(), 1.0), 0.0, 1.0)
	return _round(REPAIR * Difficulty.at().repair * gone * inflation() * build().price) if gone > 0.01 else 0


# --- What is on offer -------------------------------------------------------------------------------------------------

func quality() -> float:
	return 0.15 + 0.32 * visit + LUCK * build().fx("luck")


## How many crates out of a hundred hold what, common to legendary.
func crate_odds() -> Array[float]:
	var w := Content.crate_weights(quality())
	var sum := 0.0
	for x in w:
		sum += x
	for i in w.size():
		w[i] *= 100.0 / sum
	return w


## The same in words. Nobody is promised anything.
func crate_words() -> String:
	var parts: Array[String] = []
	var w := crate_odds()
	for r in w.size():
		if w[r] > 0.0:
			parts.append("%s%% %s" % [String.num(w[r], 0 if w[r] >= 9.5 else 1), Content.RARITY_NAMES[r].to_lower()])
	return ", ".join(parts) + "."


## Which mount already carries this gun and could still be improved, or -1.
func owned(id: String) -> int:
	return build().upgrade_at(id)


## A new visit: what was kept stays, the rest is new.
func open() -> void:
	visit = maxi(visit + 1, Game.run.wave)     # Whoever comes late pays what everybody pays.
	rerolls = 0
	free = int(build().fx("free_rerolls"))
	_deal()


func reroll() -> bool:
	var p := reroll_price()
	if money() < p:
		return false
	if free > 0:
		free -= 1
	else:
		Game.run.spend(slot, p)
		rerolls += 1
	_deal()
	return true


func _deal() -> void:
	var old := offers
	offers = []
	var there: Dictionary[String, bool] = {}
	for o in old:
		if o.kept and not o.sold:
			there[o.id] = true
	for i in OFFERS:
		if i < old.size() and old[i].kept and not old[i].sold:
			offers.append(old[i])
			continue
		var o := Offer.new()
		for t in 24:
			_roll(o)
			if not there.has(o.id):
				break
		there[o.id] = true
		o.price = price_for(o.kind, o.id)
		offers.append(o)
	changed.emit()


## How rare it is comes first, and then what it is.
func _roll(o: Offer) -> void:
	var r := Content.roll_rarity(rng, quality())
	o.kind = "gun" if rng.randf() < GUN_SHARE else "item"
	if o.kind == "gun":
		if rng.randf() < AGAIN:
			var mine: Array[String] = []
			for m in build().guns:
				if m.mk < Build.MAX_MK and m.def().rarity == r:
					mine.append(m.id)
			if not mine.is_empty():
				o.id = mine[rng.randi() % mine.size()]
				return
		o.id = _one_of(_guns(r))
		if o.id != "":
			return
		o.kind = "item"
	o.id = _one_of(_items(r, build()))
	if o.id == "":
		o.id = "tape"


func _one_of(pool: Array[String]) -> String:
	return "" if pool.is_empty() else pool[rng.randi() % pool.size()]


static func _guns(r: Content.Rarity) -> Array[String]:
	return Content.gun_ids(r).filter(func(id: String) -> bool: return GunModel.exists(id))


## Without what this car can no longer make use of. What teaches it something new turns up more often until it has it.
static func _items(r: Content.Rarity, b: Build) -> Array[String]:
	var out: Array[String] = Content.item_ids(r).filter(func(id: String) -> bool:
		return not Perks.LATER.has(id) and (Content.items[id].cap == 0 or b.count(id) < Content.items[id].cap))
	if not b.slams():
		for id: String in out.duplicate():
			if Content.items[id].mods.has("slam"):
				for i in NEW_TRICK - 1:
					out.append(id)
	return out


static func roll_item(r: RandomNumberGenerator, q: float, b: Build, at_least := Content.Rarity.COMMON) -> String:
	for t in 20:
		var pool := _items(Content.roll_rarity(r, q, at_least), b)
		if not pool.is_empty():
			return pool[r.randi() % pool.size()]
	return "tape"


# --- Buying -----------------------------------------------------------------------------------------------------------

## Where a gun would go. -1: every mount is taken, something has to come off first.
func place_for(id: String) -> int:
	var at := owned(id)
	return at if at >= 0 else build().slot_for_gun(id)


func can_pay(o: Offer) -> bool:
	return not o.sold and money() >= o.price


## `at` says which gun comes off when all mounts are full. True when it was bought.
func buy(o: Offer, at := -1) -> bool:
	if not can_pay(o):
		return false
	if o.kind == "gun":
		var to := place_for(o.id)
		if to < 0:
			if at < 0:
				return false
			to = at
	Game.run.spend(slot, o.price)
	o.sold = true
	o.kept = false
	give(o.kind, o.id, at)
	# Prices of the rest can change: discounts, or the same gun one mark further on.
	for x in offers:
		if not x.sold:
			x.price = price_for(x.kind, x.id)
	changed.emit()
	return true


## Bolts something on, wherever it came from. Returns the mount for guns, -1 for items or when there was no room.
func give(kind: String, id: String, at := -1) -> int:
	var b := Build.unpack(build().pack())
	var to := -1
	if kind == "gun":
		to = place_for(id)
		if to < 0:
			to = at
			if to < 0:
				return -1
			Game.run.spend(slot, -b.sell_value(to))
		b.add_gun(id, to)
	else:
		b.add_item(id)
	_wear(b)
	return to


## The gun that makes room when nobody says which: the cheapest of those that aim by themselves. Never the one you aim.
func least() -> int:
	var b := build()
	var at := -1
	for i in range(1, b.guns.size()):
		if at < 0 or b.sell_value(i) < b.sell_value(at):
			at = i
	return at


## For prizes when there is nobody to ask.
func squeeze_in(kind: String, id: String) -> void:
	give(kind, id, least())


## Dale has it instead, and pays what he always pays.
func cash_in(kind: String, id: String) -> void:
	var o := Offer.new()
	o.kind = kind
	o.id = id
	Game.run.spend(slot, -scrap_value(o))
	changed.emit()


func sell(at: int) -> bool:
	var b := Build.unpack(build().pack())
	if at < 0 or at >= b.guns.size() or b.guns.size() < 2:
		return false
	Game.run.spend(slot, -b.sell_value(at))
	b.guns.remove_at(at)
	_wear(b)
	changed.emit()
	return true


## Swaps the gun you aim with one that aims itself.
func promote(at: int) -> void:
	var b := Build.unpack(build().pack())
	if at <= 0 or at >= b.guns.size():
		return
	b.promote(at)
	_wear(b)
	changed.emit()


func _wear(b: Build) -> void:
	var c := Game.cars.get_car(slot)
	var before := c.max_hp() if c else 0.0
	Game.cars.builds[slot] = b
	Game.cars.tell_build(slot)
	if c and c.max_hp() > before and c.alive:
		c.hp = minf(c.hp + c.max_hp() - before, c.max_hp())


func repair() -> bool:
	var p := repair_price()
	var c := Game.cars.get_car(slot)
	if c == null or p <= 0 or money() < p:
		return false
	Game.run.spend(slot, p)
	c.dents = 0
	c.hp = c.max_hp()
	changed.emit()
	return true


# --- Crates -------------------------------------------------------------------------------------------------------------

func buy_crate() -> bool:
	var p := crate_price()
	if money() < p:
		return false
	Game.run.boxes[slot] = int(Game.run.boxes.get(slot, 0)) + 1
	Game.run.crates[slot] = int(Game.run.crates.get(slot, 0)) + 1
	Game.run.spend(slot, p)
	changed.emit()
	return true


## Takes one crate off the pile and says what was in it. Nothing is bolted on yet.
func open_crate() -> Offer:
	if int(Game.run.crates.get(slot, 0)) <= 0:
		return null
	Game.run.crates[slot] -= 1
	Game.run.spend(slot, 0)                   # So that everybody knows there is one less.
	var o := Offer.new()
	var r := Content.pick_rarity(rng, Content.crate_weights(quality()))
	o.kind = "gun" if rng.randf() < GUN_SHARE else "item"
	o.id = _one_of(_guns(r) if o.kind == "gun" else _items(r, build()))
	if o.id == "":
		o.kind = "item"
		o.id = roll_item(rng, quality(), build(), Content.Rarity.UNCOMMON)
	o.price = scrap_value(o)
	return o


static func scrap_value(o: Offer) -> int:
	var base := Content.guns[o.id].price if o.kind == "gun" else Content.items[o.id].price
	return maxi(5, roundi(base * 0.4 / 5.0) * 5)


# --- People who cannot read ---------------------------------------------------------------------------------------------

## A bot goes shopping: opens its crates, improves what it has, then buys the best thing it can afford.
func shop_like_a_bot() -> void:
	while int(Game.run.crates.get(slot, 0)) > 0:
		var o := open_crate()
		if o and (o.kind == "item" or place_for(o.id) >= 0):
			give(o.kind, o.id)
		elif o:
			Game.run.spend(slot, -o.price)
	var c := Game.cars.get_car(slot)
	if c and c.hp < c.full_hp() * 0.6:
		repair()
	for round_ in 3:
		var best: Offer = null
		var score := 0.0
		for o in offers:
			if not can_pay(o) or (o.kind == "gun" and place_for(o.id) < 0):
				continue
			var s := 1.0 + o.rarity() * 0.8 + rng.randf()
			if o.kind == "gun":
				s += 1.6 if owned(o.id) >= 0 else 0.9
			if s > score:
				score = s
				best = o
		if best:
			buy(best)
		elif money() > reroll_price() * 4 and round_ < 2:
			reroll()
